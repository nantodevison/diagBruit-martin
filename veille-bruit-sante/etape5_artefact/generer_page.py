"""Génère la page HTML publique de la veille : état des connaissances + « Retenus ».

    python -m etape5_artefact.generer_page          (depuis veille-bruit-sante/)

Voir docs/etape-5-conception-technique.md, Décision 6. En résumé :
1. lit le socle (socle/etat-connaissances.yaml) et refuse de générer s'il est en brouillon :
   rien n'est publié tant qu'il n'est pas validé ;
2. vérifie que les étiquettes `domaine_sante` du socle et de la base Notion concordent ;
3. lit la base Notion en LECTURE SEULE (rien n'est jamais écrit) ;
4. remplit le gabarit Jinja2 (etape5_artefact/gabarit.html) et écrit site/index.html.

Gratuit : aucun appel LLM. Tout le texte publié vient du socle validé ou des fiches cochées
`favori`, donc relues. Le dossier site/ est ignoré par Git : la page est publiée par le
workflow (lot 5), jamais commitée.

Ce qui est publié, et ce qui ne l'est pas (choix du 05/12/2026) :
- chiffres : ceux dont `verification` vaut `a_faire` ne sont jamais affichés ;
- les champs de travail du socle (`points_de_vigilance`, `attention`, `note`, `citation`,
  alias) restent internes : ce sont des consignes de rédaction, pas du contenu ;
- « Retenus » : favoris ajoutés depuis `date_revision` du socle (les plus anciens ont
  servi à le rédiger) ;
- comptes de nouveautés : fiches ajoutées depuis `date_revision` du socle, au cœur du
  périmètre (`pertinence` = Coeur diagBruit) ou retenues (ajout manuel, favori).
"""
import argparse
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path

import yaml
from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from notion_client import Client

from etape1_base_notion.creer_base_notion import OPTIONS_DOMAINE_SANTE, OPTIONS_SOURCE_BRUIT
from etape2_recherche_extraction.resume_socle import CHEMIN_SOCLE
from notion_utils import resoudre_data_source_id

DOSSIER_MODULE = Path(__file__).resolve().parent
SORTIE_PAR_DEFAUT = DOSSIER_MODULE.parent / "site" / "index.html"

# Option de domaine_sante sans entrée dans le socle : documents d'ensemble (Décision 1).
OPTION_GENERAL = "General"

# Les options Notion sont écrites sans accents (règle du projet) : on les remet pour
# l'affichage. Une valeur absente de ces tables s'affiche telle quelle.
LIBELLES_VERDICT = {
    "Confirme": "Confirme le socle",
    "Nuance": "Nuance le socle",
    "Contredit": "Contredit le socle",
    "Sujet absent du socle": "Sujet absent du socle",
}
LIBELLES_TYPE_DOCUMENT = {
    "Etude originale": "Étude originale",
    "Meta-analyse ou revue systematique": "Méta-analyse ou revue systématique",
    "Revue narrative ou editorial": "Revue narrative ou éditorial",
    "Rapport institutionnel": "Rapport institutionnel",
    "Communique ou page d'information": "Communiqué ou page d'information",
}
# Types de document qui relaient une étude plutôt que de l'apporter : le cadrage demande
# de les distinguer visuellement (« Ton »).
TYPES_RELAIS = {"Communique ou page d'information", "Revue narrative ou editorial"}
LIBELLES_ROLE_REFERENCE = {"reference": "Synthèse", "etude": "Étude", "relais": "Relais"}

MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre")
JOURS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")


class ErreurGeneration(Exception):
    """Arrêt volontaire, avec un message destiné à l'utilisateur (pas une erreur de code)."""


# ---------------------------------------------------------------------------------------
# Dates
# ---------------------------------------------------------------------------------------

def date_en_lettres(jour: date, avec_jour_semaine: bool = False) -> str:
    """2026-12-07 -> « 7 décembre 2026 » (ou « lundi 7 décembre 2026 »)."""
    texte = f"{jour.day} {MOIS[jour.month - 1]} {jour.year}"
    return f"{JOURS[jour.weekday()]} {texte}" if avec_jour_semaine else texte


def prochaine_recuperation(aujourdhui: date) -> date:
    """Prochain lundi d'une semaine ISO paire, strictement après aujourd'hui.

    Même règle que le workflow (Décision 5) : la veille ne tourne que les semaines paires.
    « Strictement après » : la page générée le lundi d'un run annonce le run suivant."""
    jour = aujourdhui + timedelta(days=1)
    while jour.weekday() != 0 or jour.isocalendar().week % 2 != 0:
        jour += timedelta(days=1)
    return jour


# ---------------------------------------------------------------------------------------
# Socle
# ---------------------------------------------------------------------------------------

def lire_socle(chemin: Path = CHEMIN_SOCLE) -> dict:
    with open(chemin, encoding="utf-8") as f:
        socle = yaml.safe_load(f)
    if socle.get("statut") != "valide":
        raise ErreurGeneration(
            f"Le socle est au statut « {socle.get('statut')} » : rien n'est publié tant "
            "qu'il n'est pas validé (statut: valide dans socle/etat-connaissances.yaml).")
    return socle


def verifier_concordance(socle: dict) -> None:
    """Les options de domaine_sante (Notion) doivent être exactement les étiquettes du socle,
    plus `General`. Sinon un document serait compté au mauvais endroit, ou pas du tout."""
    etiquettes_socle = {e["etiquette_notion"] for e in socle["effets"]}
    etiquettes_socle.add(socle["encadre_a_ne_pas_confondre"]["etiquette_notion"])
    etiquettes_socle |= {p["etiquette_notion"] for p in socle["pistes_emergentes"]}
    etiquettes_socle |= {t["etiquette_notion"] for t in socle["themes_hors_socle"]}
    etiquettes_socle.add(OPTION_GENERAL)

    options_notion = set(OPTIONS_DOMAINE_SANTE)
    if etiquettes_socle != options_notion:
        raise ErreurGeneration(
            "Le socle et OPTIONS_DOMAINE_SANTE ne concordent plus (Décision 1).\n"
            f"  Seulement dans le socle : {sorted(etiquettes_socle - options_notion) or 'aucune'}\n"
            f"  Seulement dans OPTIONS_DOMAINE_SANTE : {sorted(options_notion - etiquettes_socle) or 'aucune'}")

    # Une source émergente du socle doit porter le nom d'une option de source_bruit : c'est
    # par ce nom que le modèle fait le lien entre une étude et ce que le socle en dit.
    inconnues = [s["source_bruit"] for s in socle.get("sources_emergentes", [])
                 if s["source_bruit"] not in OPTIONS_SOURCE_BRUIT]
    if inconnues:
        raise ErreurGeneration(
            f"Source(s) émergente(s) du socle absente(s) de OPTIONS_SOURCE_BRUIT : {inconnues}.")


def _texte(valeur) -> str:
    """Les blocs YAML repliés (>-) peuvent garder des retours à la ligne : on les aplatit."""
    return " ".join(str(valeur).split()) if valeur else ""


def _publiable(element: dict) -> bool:
    """Un chiffre ou un appui n'est publié que s'il a été vérifié dans sa source."""
    return element.get("verification") != "a_faire"


def _references(socle: dict, cles: list) -> list:
    """Clés de références -> fiches prêtes à afficher. Une clé inconnue arrête la
    génération : mieux vaut corriger le socle que publier un lien manquant."""
    resultat = []
    for cle in cles or []:
        if cle not in socle["references"]:
            raise ErreurGeneration(f"Référence « {cle} » citée dans le socle mais absente de sa section references.")
        ref = socle["references"][cle]
        resultat.append({
            "titre": ref["titre"],
            "organisme": ref.get("organisme"),
            "annee": ref.get("annee"),
            "role": LIBELLES_ROLE_REFERENCE.get(ref.get("role"), ""),
            "est_relais": ref.get("role") == "relais",
            "lien": ref["lien"],
        })
    return resultat


def _chiffres(socle_chiffres: list) -> tuple:
    """Sépare les chiffres vérifiés en « mis en avant » et « détail ».

    `mise_en_avant` est obligatoire : deviner une valeur par défaut a déjà mis en avant un
    chiffre que le socle jugeait fragile (le +7 % aérien, corrigé le 05/12/2026)."""
    avant, detail = [], []
    for chiffre in socle_chiffres or []:
        if "mise_en_avant" not in chiffre:
            raise ErreurGeneration(
                f"Chiffre sans « mise_en_avant » dans le socle : « {_texte(chiffre['texte'])[:80]}… »")
        if not _publiable(chiffre):
            continue
        element = {"texte": _texte(chiffre["texte"]), "presentation": _texte(chiffre.get("presentation"))}
        (avant if chiffre["mise_en_avant"] else detail).append(element)
    return avant, detail


# ---------------------------------------------------------------------------------------
# Notion (lecture seule)
# ---------------------------------------------------------------------------------------

def lire_fiches(notion: Client, data_source_id: str) -> list:
    """Toutes les fiches de la base (pagination par curseur). Environ 200 fiches : une seule
    lecture complète est plus simple que plusieurs requêtes filtrées."""
    pages, curseur = [], None
    while True:
        reponse = notion.data_sources.query(data_source_id=data_source_id, start_cursor=curseur, page_size=100)
        pages.extend(reponse["results"])
        if not reponse.get("has_more"):
            return pages
        curseur = reponse.get("next_cursor")


def _propriete(page: dict, nom: str):
    """Valeur simple d'une propriété Notion (texte, option, liste d'options, case, date).
    Une colonne absente donne None : la page reste générable sur une base incomplète."""
    propriete = page["properties"].get(nom)
    if propriete is None:
        return None
    type_ = propriete["type"]
    valeur = propriete.get(type_)
    if type_ in ("title", "rich_text"):
        return "".join(morceau.get("plain_text", "") for morceau in valeur or []).strip()
    if type_ == "select":
        return (valeur or {}).get("name")
    if type_ == "multi_select":
        return [option["name"] for option in valeur or []]
    if type_ == "created_time":
        return datetime.fromisoformat(valeur.replace("Z", "+00:00")) if valeur else None
    return valeur  # checkbox, number, url


def simplifier_fiche(page: dict) -> dict:
    return {
        "titre": _propriete(page, "titre") or "(sans titre)",
        "annee": _propriete(page, "annee"),
        "organisme": _propriete(page, "organisme"),
        "revue": _propriete(page, "revue"),
        "type_document": _propriete(page, "type_document"),
        "domaines": _propriete(page, "domaine_sante") or [],
        "resume": _propriete(page, "resume"),
        "resultat_cle": _propriete(page, "resultat_cle"),
        "verdict": _propriete(page, "verdict"),
        "pertinence": _propriete(page, "pertinence"),
        "favori": bool(_propriete(page, "favori")),
        "piste_actualite": bool(_propriete(page, "piste_actualite")),
        "ajout_manuel": bool(_propriete(page, "ajout_manuel")),
        "date_ajout": _propriete(page, "date_ajout"),
        "lien_etude": _propriete(page, "doi_url"),
        "lien_notion": page.get("url"),
    }


def derniere_recuperation(fiches: list):
    """Date d'ajout la plus récente parmi les fiches créées par un run (même règle que
    main.py : une fiche ajoutée à la main ne dit rien du dernier run)."""
    dates = [f["date_ajout"] for f in fiches if not f["ajout_manuel"] and f["date_ajout"]]
    return max(dates).date() if dates else None


SIGNAUX_REVISION = ("Contredit", "Sujet absent du socle")


def selectionner_nouveautes(fiches: list, date_revision: date) -> list:
    """Documents nouveaux depuis la révision du socle.

    Ne comptent que les fiches au cœur du périmètre, ou retenues par l'utilisateur (ajoutées
    à la main, ou cochées `favori`) : sans ce filtre, une étude sur les éoliennes gonflerait
    le compte « Gêne ». Le choix de l'utilisateur compte aussi pour les fiches antérieures
    au lot 2, qui n'ont pas de `pertinence` (run de contrôle du 03/12/2026)."""
    return [f for f in fiches
            if f["date_ajout"] and f["date_ajout"].date() >= date_revision
            and (f["pertinence"] == "Coeur diagBruit" or f["ajout_manuel"] or f["favori"])]


def compter_par_etiquette(nouveautes: list) -> dict:
    """Pour chaque étiquette domaine_sante, nombre de documents nouveaux, dont « Contredit »
    et « Sujet absent du socle » (signaux de révision du socle, Décision 3). Une fiche à
    plusieurs étiquettes compte dans chacune (Décision 1)."""
    comptes = {}
    for fiche in nouveautes:
        for etiquette in fiche["domaines"]:
            compte = comptes.setdefault(etiquette, Counter())
            compte["total"] += 1
            if fiche["verdict"] in SIGNAUX_REVISION:
                compte[fiche["verdict"]] += 1
    return comptes


# ---------------------------------------------------------------------------------------
# Assemblage des données du gabarit
# ---------------------------------------------------------------------------------------

def _nouveautes(comptes: dict, etiquette: str) -> dict:
    compte = comptes.get(etiquette, Counter())
    return {"total": compte["total"], "contredit": compte["Contredit"],
            "absent": compte["Sujet absent du socle"]}


def preparer_contexte(socle: dict, fiches: list, aujourdhui: date) -> dict:
    """Tout ce que la page affiche, déjà trié et filtré : le gabarit ne fait que mettre en
    forme (aucune règle métier dans le HTML)."""
    niveaux = socle["niveaux_de_preuve"]
    date_revision = date.fromisoformat(str(socle["date_revision"]))
    nouveautes = selectionner_nouveautes(fiches, date_revision)
    comptes = compter_par_etiquette(nouveautes)

    effets = []
    for effet in socle["effets"]:
        avant, detail = _chiffres(effet.get("chiffres_cles"))
        effets.append({
            "id": effet["id"],
            "nom": effet["nom"],
            "niveau": effet["niveau_preuve"],
            "niveau_libelle": niveaux[effet["niveau_preuve"]]["libelle"],
            "sous_effets": [{"nom": s["nom"], "terme_technique": s.get("terme_technique"),
                             "niveau": s["niveau_preuve"],
                             "niveau_libelle": niveaux[s["niveau_preuve"]]["libelle"]}
                            for s in effet.get("sous_effets", [])],
            "en_bref": _texte(effet["en_bref"]),
            "pourquoi_important": _texte(effet.get("pourquoi_important")),
            "justification": _texte(effet.get("justification_niveau")),
            "chiffres_avant": avant,
            "chiffres_detail": detail,
            "references": _references(socle, effet.get("references")),
            "nouveautes": _nouveautes(comptes, effet["etiquette_notion"]),
        })

    encadre = socle["encadre_a_ne_pas_confondre"]
    pistes = [{"nom": p["nom"], "etat": _texte(p["etat"]),
               "references": _references(socle, p.get("references")),
               "nouveautes": _nouveautes(comptes, p["etiquette_notion"])}
              for p in socle["pistes_emergentes"]]
    # Sources de bruit émergentes (socle 1.2) : même présentation que les pistes, sans
    # compte de nouveautés (ceux-ci se font par effet, pas par source). Comme pour les
    # chiffres, rien n'est publié tant que le texte n'a pas été vérifié dans sa source.
    sources_emergentes = [{"nom": s["nom"], "etat": _texte(s["etat"]),
                           "references": _references(socle, s.get("references"))}
                          for s in socle.get("sources_emergentes", []) if _publiable(s)]

    # Libellé affiché pour chaque étiquette domaine_sante d'une fiche (avec accents).
    noms_domaines = {e["etiquette_notion"]: e["nom"] for e in socle["effets"]}
    noms_domaines[encadre["etiquette_notion"]] = "Audition"
    noms_domaines |= {p["etiquette_notion"]: p["nom"] for p in socle["pistes_emergentes"]}
    noms_domaines |= {t["etiquette_notion"]: t["nom"] for t in socle["themes_hors_socle"]}
    noms_domaines[OPTION_GENERAL] = "Général"

    # Retenus : favoris ajoutés depuis la révision du socle (décision du 05/12/2026) ; les
    # plus anciens ont servi à rédiger le socle, qui les résume déjà. Les pistes d'actualité
    # d'abord, puis du plus récent au plus ancien.
    favoris = [f for f in fiches
               if f["favori"] and f["date_ajout"] and f["date_ajout"].date() >= date_revision]
    favoris.sort(key=lambda f: f["date_ajout"], reverse=True)
    favoris.sort(key=lambda f: not f["piste_actualite"])  # tri stable : l'ordre par date est conservé
    retenus = [{
        **f,
        "type_libelle": LIBELLES_TYPE_DOCUMENT.get(f["type_document"], f["type_document"]),
        "est_relais": f["type_document"] in TYPES_RELAIS,
        "verdict_libelle": LIBELLES_VERDICT.get(f["verdict"], f["verdict"]),
        "verdict_alerte": f["verdict"] in ("Nuance", "Contredit", "Sujet absent du socle"),
        "domaines_libelles": [noms_domaines.get(d, d) for d in f["domaines"]],
        "source": " — ".join(str(x) for x in (f["organisme"] or f["revue"], f["annee"]) if x),
    } for f in favoris]

    derniere = derniere_recuperation(fiches)
    chiffres_europe = [c for c in socle["chiffres_europe"] if _publiable(c)]

    return {
        "socle_version": socle["version"],
        "date_revision": date_en_lettres(date_revision),
        "date_generation": date_en_lettres(aujourdhui),
        "derniere_recuperation": date_en_lettres(derniere) if derniere else "inconnue",
        "prochaine_recuperation": date_en_lettres(prochaine_recuperation(aujourdhui), avec_jour_semaine=True),
        "niveaux": [{"cle": cle, "libelle": n["libelle"], "definition": _texte(n["definition"])}
                    for cle, n in niveaux.items()],
        "encadre": {
            "titre": encadre["titre"],
            "texte": _texte(encadre["texte"]),
            "references": _references(socle, encadre.get("references")),
        },
        "chiffres_europe_avant": [c for c in chiffres_europe if c.get("mise_en_avant")],
        "chiffres_europe_detail": [c for c in chiffres_europe if not c.get("mise_en_avant")],
        "valeurs_guides": [v for v in socle["valeurs_guides_oms_2018"]["valeurs"] if _publiable(v)],
        "valeurs_guides_source": _references(socle, [socle["valeurs_guides_oms_2018"]["source"]])[0],
        "effets": effets,
        "pistes": pistes,
        "sources_emergentes": sources_emergentes,
        "glossaire": [{"terme": terme, "definition": _texte(definition)}
                      for terme, definition in socle["glossaire"].items()],
        "retenus": retenus,
        "nb_pistes_actualite": sum(1 for r in retenus if r["piste_actualite"]),
        "nb_nouveautes": len(nouveautes),
        "nb_signaux_revision": sum(1 for f in nouveautes if f["verdict"] in SIGNAUX_REVISION),
    }


def rendre_page(contexte: dict) -> str:
    environnement = Environment(
        loader=FileSystemLoader(DOSSIER_MODULE),
        # Échappe tout texte inséré : le contenu des fiches Notion ne peut pas injecter de HTML.
        autoescape=True,
        # Une variable mal nommée dans le gabarit arrête la génération au lieu d'afficher un vide.
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    return environnement.get_template("gabarit.html").render(**contexte)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sortie", type=Path, default=SORTIE_PAR_DEFAUT,
                        help=f"fichier HTML à écrire (par défaut : {SORTIE_PAR_DEFAUT})")
    args = parser.parse_args()

    try:
        socle = lire_socle()
        verifier_concordance(socle)
    except ErreurGeneration as erreur:
        sys.exit(f"[generer_page] ARRÊT : {erreur}")

    load_dotenv()
    notion = Client(auth=os.environ["NOTION_API_KEY"])
    data_source_id = resoudre_data_source_id(notion, os.environ["NOTION_DATABASE_ID"])
    fiches = [simplifier_fiche(page) for page in lire_fiches(notion, data_source_id)]

    try:
        contexte = preparer_contexte(socle, fiches, date.today())
    except ErreurGeneration as erreur:
        sys.exit(f"[generer_page] ARRÊT : {erreur}")

    args.sortie.parent.mkdir(parents=True, exist_ok=True)
    args.sortie.write_text(rendre_page(contexte), encoding="utf-8")

    print(f"[generer_page] {len(fiches)} fiche(s) lue(s) dans Notion")
    print(f"[generer_page] Retenus : {len(contexte['retenus'])} favori(s), "
          f"dont {contexte['nb_pistes_actualite']} piste(s) d'actualité")
    print(f"[generer_page] Nouveautés depuis le {contexte['date_revision']} : {contexte['nb_nouveautes']} "
          f"document(s) au cœur du périmètre, dont {contexte['nb_signaux_revision']} signal(aux) de révision du socle")
    print(f"[generer_page] Page écrite : {args.sortie}")


if __name__ == "__main__":
    main()
