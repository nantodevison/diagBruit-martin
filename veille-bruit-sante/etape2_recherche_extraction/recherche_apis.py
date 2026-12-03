"""Phase 1a (etape 2) — recherche sur les API scientifiques structurées.

Voir etape-2-conception-technique.md, Décisions 2 et 9. Aucune clé n'est obligatoire :
Europe PMC n'en demande pas, et la clé gratuite d'OpenAlex (`OPENALEX_API_KEY`, facultative)
relève seulement la limite de requêtes. Un `User-Agent` identifiant le projet est envoyé.

Principes (Décision 9) :
- requêtes ciblées sur le bruit environnemental ET la santé (et non plus « noise health ») ;
- lecture de toutes les pages, jusqu'à un plafond par API, avec un message si le plafond
  est atteint : rien n'est laissé de côté sans trace ;
- les études sur le bruit au travail sont écartées AVANT l'extraction (payante), chacune
  journalisée avec son titre.
"""
import os
import re
import time
from datetime import date
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

USER_AGENT = "diagBruit-veille-bruit-sante/1.0 (mailto:contact@diagbruit.beta.gouv.fr)"
TIMEOUT_SECONDES = 90          # Europe PMC dépasse parfois 30 s sur une grosse requête
RESULTATS_PAR_PAGE = 200       # maximum accepté par OpenAlex
PLAFOND_PAR_API = 300          # garde-fou de coût : ~1 à 2 centimes d'extraction par étude
ATTENTE_MAX_429_SECONDES = 60  # attente maximale demandée par une API saturée (code 429)

# Expressions désignant le bruit environnemental (validées le 03/12/2026, carte Grist #263).
EXPRESSIONS_BRUIT = [
    "traffic noise", "road noise", "road traffic noise", "aircraft noise", "aviation noise",
    "railway noise", "transportation noise", "environmental noise", "community noise",
    "residential noise", "neighbourhood noise", "neighborhood noise", "night noise",
    "urban noise", "noise exposure", "noise annoyance", "noise burden",
    "wind turbine noise", "noise pollution",
]
# Termes de santé : au moins un doit figurer dans le titre ou le résumé.
TERMES_SANTE = [
    "health", "sleep", "cardiovascular", "hypertension", "blood pressure", "mortality",
    "diabetes", "obesity", "annoyance", "cognitive", "cognition", "depression", "anxiety",
    "mental health", "stroke", "dementia", "children",
]
# Bruit au travail : hors du périmètre de la veille. Cherché dans le TITRE seulement, car
# les résumés d'études environnementales citent souvent le bruit au travail comme facteur
# d'ajustement (le filtrer sur le résumé écarterait de bonnes études).
MOTIF_BRUIT_TRAVAIL = re.compile(
    r"\b(occupational|workplace|workers?|hearing protection|ear protection)\b", re.IGNORECASE
)


def _ou(termes: list[str]) -> str:
    """Assemble des termes en « A OR "B C" OR … » (guillemets autour des expressions)."""
    return " OR ".join(f'"{t}"' if " " in t else t for t in termes)


REQUETE_BRUIT = _ou(EXPRESSIONS_BRUIT)
REQUETE_SANTE = _ou(TERMES_SANTE)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=2, min=2, max=20))
def _lire_page(url: str, params: dict) -> dict:
    """Lit une page de résultats. En cas de code 429 (trop de requêtes), attend la durée
    indiquée par l'API (en-tête Retry-After, plafonnée) avant que `tenacity` ne réessaie."""
    reponse = requests.get(url, params=params, headers={"User-Agent": USER_AGENT},
                           timeout=TIMEOUT_SECONDES)
    if reponse.status_code == 429:
        try:
            attente = int(reponse.headers.get("Retry-After", "10"))
        except ValueError:
            attente = 10
        time.sleep(min(attente, ATTENTE_MAX_429_SECONDES))
    reponse.raise_for_status()
    return reponse.json()


def _journaliser_lecture(api: str, total: int, lus: int, interrompu: bool) -> None:
    """Dit toujours combien de résultats existaient et combien ont été lus."""
    message = f"[etape2][recherche_apis] {api} : {total} resultat(s), {lus} lu(s)"
    if interrompu:
        message += " — LECTURE INTERROMPUE par une erreur, la suite n'a pas ete lue"
    elif lus < total:
        message += (f" — PLAFOND ATTEINT ({PLAFOND_PAR_API}) : {total - lus} resultat(s) "
                    "non lu(s), a traiter par un run complementaire")
    print(message)


# --- OpenAlex ---------------------------------------------------------------------------

def _premier_auteur_openalex(travail: dict) -> str:
    auteurs = travail.get("authorships") or []
    if not auteurs:
        return ""
    premier = (auteurs[0].get("author") or {}).get("display_name", "")
    return f"{premier} et al." if len(auteurs) > 1 else premier


def _reconstituer_resume_openalex(travail: dict) -> str:
    """OpenAlex ne renvoie pas le résumé en clair mais un index inversé (position -> mot),
    pour des raisons de droits d'auteur sur les métadonnées d'éditeur."""
    index_inverse = travail.get("abstract_inverted_index")
    if not index_inverse:
        return ""
    positions: dict[int, str] = {}
    for mot, indices in index_inverse.items():
        for i in indices:
            positions[i] = mot
    return " ".join(positions[i] for i in sorted(positions))


def _vers_source_openalex(travail: dict) -> dict:
    source = ((travail.get("primary_location") or {}).get("source") or {})
    return {
        "canal": "api",
        "source_api": "openalex",
        "titre": travail.get("title") or "",
        "doi_url": travail.get("doi") or "",
        "annee": travail.get("publication_year"),
        "revue": source.get("display_name", ""),
        "resume_brut": _reconstituer_resume_openalex(travail),
        "auteurs": _premier_auteur_openalex(travail),
    }


def _rechercher_openalex(date_depuis: date, date_jusqu_a: date) -> list[dict]:
    """Bruit cherché dans le TITRE seulement : dans le résumé, OpenAlex remontait trop de
    hors-sujet (bruit statistique, informatique…). Europe PMC, plus précis sur ce thème,
    garde la recherche dans le titre et le résumé — les deux se complètent (Décision 9)."""
    params = {
        "filter": (
            f"title.search:({REQUETE_BRUIT}),"
            f"title_and_abstract.search:({REQUETE_SANTE}),"
            "type:article|review,"  # écarte jeux de données, code, fiches de revues…
            f"from_publication_date:{date_depuis.isoformat()},"
            f"to_publication_date:{date_jusqu_a.isoformat()}"
        ),
        "per_page": RESULTATS_PAR_PAGE,
        "cursor": "*",  # pagination par curseur : chaque réponse donne le curseur suivant
    }
    cle = os.environ.get("OPENALEX_API_KEY")
    if cle:
        params["api_key"] = cle

    resultats: list[dict] = []
    total, interrompu = 0, False
    while len(resultats) < PLAFOND_PAR_API:
        try:
            page = _lire_page("https://api.openalex.org/works", params)
        except Exception as erreur:
            print(f"[etape2][recherche_apis] OpenAlex : erreur de lecture : {erreur}")
            interrompu = True
            break
        total = page.get("meta", {}).get("count", 0)
        travaux = page.get("results", [])
        resultats.extend(_vers_source_openalex(t) for t in travaux)
        params["cursor"] = page.get("meta", {}).get("next_cursor")
        if not travaux or not params["cursor"]:
            break  # dernière page atteinte

    resultats = resultats[:PLAFOND_PAR_API]
    _journaliser_lecture("OpenAlex", total, len(resultats), interrompu)
    return resultats


# --- Europe PMC -------------------------------------------------------------------------

def _vers_source_europe_pmc(article: dict) -> dict:
    doi = article.get("doi", "")
    annee = article.get("pubYear") or (article.get("journalInfo") or {}).get("yearOfPublication")
    return {
        "canal": "api",
        "source_api": "europe_pmc",
        "titre": article.get("title", ""),
        "doi_url": f"https://doi.org/{doi}" if doi else "",
        "annee": int(annee) if annee else None,
        # Format « core » : le nom de la revue est dans journalInfo, plus dans journalTitle.
        "revue": ((article.get("journalInfo") or {}).get("journal") or {}).get("title", ""),
        "resume_brut": article.get("abstractText", ""),
        "auteurs": article.get("authorString", ""),
    }


def _rechercher_europe_pmc(date_depuis: date, date_jusqu_a: date) -> list[dict]:
    params = {
        "query": (
            f"TITLE_ABS:(({REQUETE_BRUIT}) AND ({REQUETE_SANTE})) AND "
            f"FIRST_PDATE:[{date_depuis.isoformat()} TO {date_jusqu_a.isoformat()}]"
        ),
        "format": "json",
        # « core » est indispensable : le format par défaut (« lite ») ne contient pas le
        # résumé, et l'extraction ne recevait alors que le titre (constaté le 03/12/2026).
        "resultType": "core",
        "pageSize": RESULTATS_PAR_PAGE,
        "cursorMark": "*",
    }

    resultats: list[dict] = []
    total, interrompu = 0, False
    while len(resultats) < PLAFOND_PAR_API:
        try:
            page = _lire_page("https://www.ebi.ac.uk/europepmc/webservices/rest/search", params)
        except Exception as erreur:
            print(f"[etape2][recherche_apis] Europe PMC : erreur de lecture : {erreur}")
            interrompu = True
            break
        total = page.get("hitCount", 0)
        articles = page.get("resultList", {}).get("result", [])
        resultats.extend(_vers_source_europe_pmc(a) for a in articles)
        curseur_suivant = page.get("nextCursorMark")
        # Europe PMC renvoie le même curseur quand il n'y a plus rien à lire.
        if not articles or not curseur_suivant or curseur_suivant == params["cursorMark"]:
            break
        params["cursorMark"] = curseur_suivant

    resultats = resultats[:PLAFOND_PAR_API]
    _journaliser_lecture("Europe PMC", total, len(resultats), interrompu)
    return resultats


# --- Filtre et point d'entrée -----------------------------------------------------------

def _ecarter_bruit_travail(sources: list[dict]) -> list[dict]:
    """Écarte les études sur le bruit au travail avant l'extraction, en journalisant chacune
    (titre + raison) : exclusion volontaire, jamais silencieuse (Décision 9)."""
    gardees = []
    for source in sources:
        correspondance = MOTIF_BRUIT_TRAVAIL.search(source["titre"])
        if correspondance:
            print(f"[etape2][recherche_apis] ecartee (bruit au travail, mot "
                  f"« {correspondance.group(0)} » dans le titre) : {source['titre']}")
        else:
            gardees.append(source)
    return gardees


def executer(date_depuis: date, date_jusqu_a: Optional[date] = None) -> list[dict]:
    """Retourne la liste brute des études trouvées sur les deux API, sans les études sur le
    bruit au travail. Un canal en échec n'empêche pas l'autre de produire des résultats —
    voir etape-2-conception-technique.md, Décision 6."""
    date_jusqu_a = date_jusqu_a or date.today()
    resultats: list[dict] = []
    resultats.extend(_rechercher_openalex(date_depuis, date_jusqu_a))
    resultats.extend(_rechercher_europe_pmc(date_depuis, date_jusqu_a))
    return _ecarter_bruit_travail(resultats)
