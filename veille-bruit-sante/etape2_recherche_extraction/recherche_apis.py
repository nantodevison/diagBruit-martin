"""Phase 1a (etape 2) — recherche sur les API scientifiques structurées.

Voir etape-2-conception-technique.md, Décisions 2 et 9. Europe PMC ne demande pas de clé.
OpenAlex demande sa clé gratuite (`OPENALEX_API_KEY`) pour lire au-delà de la première page
de résultats (constaté le 08/12/2026) : sans elle, une recherche de plus de 200 résultats
est refusée (erreur 401) et le run s'annule (Décision 13). Un `User-Agent` identifiant le
projet est envoyé.

Principes (Décision 9) :
- requêtes ciblées sur le bruit environnemental ET la santé (et non plus « noise health ») ;
- lecture de toutes les pages, jusqu'à un plafond par API, avec un message si le plafond
  est atteint : rien n'est laissé de côté sans trace ;
- les études sur le bruit au travail sont écartées AVANT l'extraction (payante), chacune
  journalisée avec son titre.

Fenêtre de recherche (Décision 12) : on demande ce qui est ENTRÉ DANS L'API depuis le
dernier run, et non ce qui a été publié depuis. Une étude n'est indexée que des jours ou
des semaines après sa publication : filtrée sur sa date de publication, elle était invisible
au run qui couvrait cette date, puis exclue par tous les suivants.
"""
import os
import re
import time
from datetime import date, timedelta
from typing import Optional

import requests
from tenacity import retry, stop_after_attempt, wait_exponential

USER_AGENT = "diagBruit-veille-bruit-sante/1.0 (mailto:contact@diagbruit.beta.gouv.fr)"
TIMEOUT_SECONDES = 90          # Europe PMC dépasse parfois 30 s sur une grosse requête
RESULTATS_PAR_PAGE = 200       # maximum accepté par OpenAlex
PLAFOND_PAR_API = 300          # garde-fou de coût : ~1 à 2 centimes d'extraction par étude
ATTENTE_MAX_429_SECONDES = 60  # attente maximale demandée par une API saturée (code 429)
# OpenAlex ne sait filtrer sur la date d'entrée que dans ses offres payantes. On relit donc
# les publications des N derniers jours avant la date de départ, et on trie dans le code sur
# la date d'entrée (`created_date`), fournie gratuitement. 120 jours : le délai maximal
# mesuré entre publication et indexation était de 87 jours (08/12/2026, carte Grist #314).
RECUL_PUBLICATION_JOURS = 120
PLAFOND_LECTURE_OPENALEX = 2000  # garde-fou : lecture gratuite, mais pas sans fin

# Expressions désignant le bruit environnemental (validées le 03/12/2026, carte Grist #263).
EXPRESSIONS_BRUIT = [
    "traffic noise", "road noise", "road traffic noise", "aircraft noise", "aviation noise",
    "railway noise", "transportation noise", "environmental noise", "community noise",
    "residential noise", "neighbourhood noise", "neighborhood noise", "night noise",
    "urban noise", "noise exposure", "noise annoyance", "noise burden",
    "wind turbine noise", "noise pollution",
]
# Sources du périmètre dont les titres ne suivent pas une expression figée (08/12/2026,
# élargissement du périmètre, voir perimetre.py). « wind turbine noise » ne trouve ni
# « noise from wind turbines » ni « wind turbine infrasound » : sur les publications depuis
# 2016, une vingtaine d'études de santé sur l'éolien échappaient ainsi à la recherche.
# Chaque ligne se lit : (un des noms de la source) ET (un des mots de bruit), dans
# n'importe quel ordre. « acoustic » n'est pas un mot de bruit ici : il ramenait surtout
# la surveillance des pales par émission acoustique.
SOURCES_ET_BRUIT = [
    (["wind turbine", "wind turbines", "wind farm", "wind farms"], ["noise", "sound", "infrasound"]),
    (["heat pump", "heat pumps"], ["noise", "sound"]),
    (["motorcycle", "motorcycles", "motorbike", "motorbikes"], ["noise"]),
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


# Requête de bruit : une des expressions figées, OU une des paires « source ET bruit ».
REQUETE_EXPRESSIONS = _ou(EXPRESSIONS_BRUIT)
REQUETE_BRUIT = " OR ".join(
    [REQUETE_EXPRESSIONS]
    + [f"(({_ou(sources)}) AND ({_ou(bruits)}))" for sources, bruits in SOURCES_ET_BRUIT]
)
REQUETE_SANTE = _ou(TERMES_SANTE)


class RechercheIncomplete(Exception):
    """Au moins une API n'a pas pu être lue en entier. Le run doit s'arrêter avant
    l'extraction : voir `executer` et la Décision 13."""


# 6 tentatives, espacées de 2, 4, 8, 16 puis 32 secondes (une minute de patience en tout) :
# Europe PMC répond par moments « 503 Service Temporarily Unavailable » plusieurs fois de
# suite (constaté le 08/12/2026, où 3 tentatives en 6 secondes échouaient toutes). Depuis
# la Décision 13, une lecture en échec annule le run : autant être patient avant.
# reraise=True : après la dernière tentative, c'est l'erreur d'origine qui remonte (par
# exemple « 503 Server Error »), et non un « RetryError » qui ne dit rien de la cause.
@retry(stop=stop_after_attempt(6), wait=wait_exponential(multiplier=2, min=2, max=60),
       reraise=True)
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


def _entre_dans_la_fenetre(travail: dict, date_depuis: date, date_jusqu_a: date) -> bool:
    """Vrai si le travail est entré dans OpenAlex entre les deux dates (bornes comprises).
    Sans date d'entrée lisible, on le garde : mieux vaut un doublon, écarté gratuitement
    avant l'extraction, qu'une étude perdue sans trace."""
    try:
        entree = date.fromisoformat((travail.get("created_date") or "")[:10])
    except ValueError:
        return True
    return date_depuis <= entree <= date_jusqu_a


def _sans_cle(erreur: Exception) -> str:
    """Texte d'une erreur, clé d'API masquée. La clé OpenAlex voyage dans l'adresse de la
    requête (`api_key=…`), et une erreur HTTP recopie cette adresse en entier : sans ce
    masque, la clé s'afficherait dans le journal, public sur GitHub Actions (08/12/2026)."""
    return re.sub(r"api_key=[^&\s]+", "api_key=***", str(erreur))


def _rechercher_openalex(date_depuis: date, date_jusqu_a: date) -> tuple[list[dict], bool]:
    """Retourne (sources, lecture interrompue par une erreur ?).

    Bruit cherché dans le TITRE seulement : dans le résumé, OpenAlex remontait trop de
    hors-sujet (bruit statistique, informatique…). Europe PMC, plus précis sur ce thème,
    garde la recherche dans le titre et le résumé — les deux se complètent (Décision 9).

    Fenêtre (Décision 12) : on lit les publications des `RECUL_PUBLICATION_JOURS` derniers
    jours avant `date_depuis`, sans borne haute (une étude peut être indexée avant sa date
    de publication officielle), puis on ne garde que celles entrées dans OpenAlex entre
    `date_depuis` et `date_jusqu_a`."""
    debut_publication = date_depuis - timedelta(days=RECUL_PUBLICATION_JOURS)
    params = {
        "filter": (
            f"title.search:({REQUETE_BRUIT}),"
            f"title_and_abstract.search:({REQUETE_SANTE}),"
            "type:article|review,"  # écarte jeux de données, code, fiches de revues…
            f"from_publication_date:{debut_publication.isoformat()}"
        ),
        "per_page": RESULTATS_PAR_PAGE,
        "cursor": "*",  # pagination par curseur : chaque réponse donne le curseur suivant
    }
    cle = os.environ.get("OPENALEX_API_KEY")
    if cle:
        params["api_key"] = cle
    else:
        # Sans clé, OpenAlex refuse la deuxième page (erreur 401) : autant le dire avant.
        print("[etape2][recherche_apis] OpenAlex : pas de cle OPENALEX_API_KEY, seule la "
              f"premiere page ({RESULTATS_PAR_PAGE} resultats) pourra etre lue")

    # 1. Lecture (gratuite) de toute la fenêtre de publication.
    travaux_lus: list[dict] = []
    total_fenetre, interrompu = 0, False
    while len(travaux_lus) < PLAFOND_LECTURE_OPENALEX:
        try:
            page = _lire_page("https://api.openalex.org/works", params)
        except Exception as erreur:
            print(f"[etape2][recherche_apis] OpenAlex : erreur de lecture : {_sans_cle(erreur)}")
            interrompu = True
            break
        total_fenetre = page.get("meta", {}).get("count", 0)
        travaux = page.get("results", [])
        travaux_lus.extend(travaux)
        params["cursor"] = page.get("meta", {}).get("next_cursor")
        if not travaux or not params["cursor"]:
            break  # dernière page atteinte

    # 2. Tri sur la date d'entrée dans OpenAlex.
    nouveaux = [t for t in travaux_lus if _entre_dans_la_fenetre(t, date_depuis, date_jusqu_a)]
    print(f"[etape2][recherche_apis] OpenAlex : {total_fenetre} publication(s) depuis le "
          f"{debut_publication.isoformat()}, {len(travaux_lus)} lue(s), dont {len(nouveaux)} "
          f"entree(s) dans OpenAlex depuis le {date_depuis.isoformat()}")
    if len(travaux_lus) < total_fenetre and not interrompu:
        print(f"[etape2][recherche_apis] OpenAlex : PLAFOND DE LECTURE ATTEINT "
              f"({PLAFOND_LECTURE_OPENALEX}) : {total_fenetre - len(travaux_lus)} "
              "publication(s) non examinee(s)")

    resultats = [_vers_source_openalex(t) for t in nouveaux[:PLAFOND_PAR_API]]
    _journaliser_lecture("OpenAlex", len(nouveaux), len(resultats), interrompu)
    return resultats, interrompu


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


def _rechercher_europe_pmc(date_depuis: date, date_jusqu_a: date) -> tuple[list[dict], bool]:
    """Retourne (sources, lecture interrompue par une erreur ?).

    Fenêtre (Décision 12) : `FIRST_IDATE` est la date de première indexation dans Europe
    PMC (et non `FIRST_PDATE`, la date de publication). Aucune borne sur la date de
    publication : un texte ancien nouvellement indexé ressort, distingué par `nouveaute`."""
    params = {
        "query": (
            f"TITLE_ABS:(({REQUETE_BRUIT}) AND ({REQUETE_SANTE})) AND "
            f"FIRST_IDATE:[{date_depuis.isoformat()} TO {date_jusqu_a.isoformat()}]"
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
    return resultats, interrompu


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
    """Retourne la liste brute des études ENTRÉES dans les deux API entre `date_depuis` et
    `date_jusqu_a` (aujourd'hui par défaut), sans les études sur le bruit au travail — voir
    etape-2-conception-technique.md, Décisions 12 et 13.

    Tout ou rien (Décision 13) : si une API n'a pas pu être lue en entier, lève
    `RechercheIncomplete` au lieu de renvoyer les résultats de l'autre. La date de départ
    du run suivant se lit sur la fiche la plus récente de Notion : des fiches créées à
    partir d'une seule API feraient avancer cette date pour les deux, et les études de
    l'API en panne ne seraient jamais retrouvées. Les deux API sont interrogées avant de
    lever l'erreur, pour que le journal donne l'état de chacune."""
    date_jusqu_a = date_jusqu_a or date.today()
    resultats: list[dict] = []
    api_en_echec: list[str] = []
    for nom, rechercher in (("OpenAlex", _rechercher_openalex),
                            ("Europe PMC", _rechercher_europe_pmc)):
        trouves, interrompu = rechercher(date_depuis, date_jusqu_a)
        resultats.extend(trouves)
        if interrompu:
            api_en_echec.append(nom)
    if api_en_echec:
        raise RechercheIncomplete(" et ".join(api_en_echec))
    return _ecarter_bruit_travail(resultats)
