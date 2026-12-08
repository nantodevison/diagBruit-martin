"""Résumé du socle « état des connaissances », injecté dans PROMPT_SYSTEME pour que le LLM
propose la colonne `verdict` (Confirme / Nuance / Contredit / Sujet absent du socle).

Voir docs/etape-5-conception-technique.md, Décision 3. Le résumé est généré depuis le YAML
validé (socle/etat-connaissances.yaml) plutôt que recopié à la main : une révision du socle
se répercute ainsi d'elle-même dans le prompt. On n'en garde que ce qui sert à juger un
document (nom de l'effet, niveau de preuve, « en bref », chiffres clés), soit quelques
centaines de mots au lieu des ~700 lignes du fichier.

Le texte ne dépend que du fichier : il est identique pour tous les appels d'un run, ce qui
préserve le cache de prompt.
"""
from pathlib import Path

import yaml

CHEMIN_SOCLE = Path(__file__).resolve().parents[1] / "socle" / "etat-connaissances.yaml"


def _une_ligne(texte: str) -> str:
    """Les blocs YAML repliés (>-) peuvent garder des retours à la ligne : on les aplatit."""
    return " ".join(str(texte).split())


def resume_socle(chemin: Path = CHEMIN_SOCLE) -> str:
    with open(chemin, encoding="utf-8") as f:
        socle = yaml.safe_load(f)

    niveaux = {cle: v["libelle"] for cle, v in socle["niveaux_de_preuve"].items()}
    lignes = [f"Socle version {socle['version']}, revise le {socle['date_revision']}.", ""]

    lignes.append("Effets etablis (domaine_sante entre crochets) :")
    for effet in socle["effets"]:
        lignes.append(f"- {effet['nom']} [{effet['etiquette_notion']}] : "
                      f"{niveaux[effet['niveau_preuve']]}.")
        for sous_effet in effet.get("sous_effets", []):
            lignes.append(f"  - {sous_effet['nom']} : {niveaux[sous_effet['niveau_preuve']]}.")
        lignes.append(f"  En bref : {_une_ligne(effet['en_bref'])}")
        # Ajouté le 08/12/2026 (carte #250) : la justification du niveau de preuve dit ce
        # que le socle sait SOURCE PAR SOURCE (« preuves faibles pour la route et les
        # éoliennes »…). Sans elle, le LLM jugeait « Sujet absent du socle » une étude sur
        # la gêne due aux éoliennes, alors que le socle en parle.
        if effet.get("justification_niveau"):
            lignes.append(f"  Preuves : {_une_ligne(effet['justification_niveau'])}")
        for chiffre in effet.get("chiffres_cles", []):
            lignes.append(f"  Chiffre : {_une_ligne(chiffre['texte'])}")

    # Ajouté le 08/12/2026 (carte #250) : les valeurs guides de l'OMS, une par source. Elles
    # servent aussi à dire au LLM de quelles sources le socle parle : une étude sur une
    # source absente de cette liste relève de « Sujet absent du socle ».
    guides = socle["valeurs_guides_oms_2018"]["valeurs"]
    lignes += ["", "Valeurs guides de l'OMS (2018), par source de bruit :"]
    for guide in guides:
        if "valeur" in guide:  # valeur rédigée (loisirs), sans Lden ni Lnight
            niveau = guide["valeur"]
        else:
            nuit = (f"{guide['lnight_db']} dB Lnight" if guide.get("lnight_db")
                    else "pas de valeur de nuit (preuves trop faibles)")
            niveau = f"{guide['lden_db']} dB Lden, {nuit}"
        lignes.append(f"- {guide['source_bruit']} : {niveau} (recommandation {guide['force']}).")

    # Ajouté le 08/12/2026 (socle 1.2) : les sources émergentes, que l'OMS ne couvre pas
    # mais dont le socle dit l'état des connaissances (les pompes à chaleur). Une étude sur
    # l'une d'elles se compare à cet état, au lieu de ressortir « Sujet absent du socle ».
    emergentes = socle.get("sources_emergentes", [])
    if emergentes:
        lignes += ["", "Sources de bruit emergentes (preuves encore faibles) :"]
        for source in emergentes:
            lignes.append(f"- {source['nom']} [source_bruit : {source['source_bruit']}] : "
                          f"{_une_ligne(source['etat'])}")

    lignes += ["", "Sources de bruit dont le socle parle : "
               + ", ".join([guide["source_bruit"] for guide in guides]
                           + [source["nom"] for source in emergentes]) + "."]

    encadre = socle["encadre_a_ne_pas_confondre"]
    lignes += ["", f"Encadre [{encadre['etiquette_notion']}] — {encadre['titre']} : "
               f"{_une_ligne(encadre['texte'])}"]

    lignes += ["", "Pistes emergentes (non concluantes a ce jour) :"]
    for piste in socle["pistes_emergentes"]:
        lignes.append(f"- {piste['nom']} [{piste['etiquette_notion']}] : {_une_ligne(piste['etat'])}")

    lignes += ["", "Themes volontairement hors du socle : "
               + ", ".join(f"{t['nom']} [{t['etiquette_notion']}]" for t in socle["themes_hors_socle"])
               + "."]
    return "\n".join(lignes)


if __name__ == "__main__":
    # Pour relire le résumé tel que le LLM le verra : python -m etape2_recherche_extraction.resume_socle
    print(resume_socle())
