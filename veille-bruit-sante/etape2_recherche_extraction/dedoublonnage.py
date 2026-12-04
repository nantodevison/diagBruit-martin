"""Phase 3 (etape 2) — dédoublonnage interne au run.

Les fonctions de normalisation d'ici sont réutilisées telles quelles par l'étape 3
(dédoublonnage contre l'existant, etape-3-conception-technique.md, Décision 1) pour garantir
qu'une même étude produit toujours la même clé de comparaison des deux côtés.
"""
import re
from typing import Optional

from rapidfuzz import fuzz

SEUIL_SIMILARITE_TITRE = 90


def normaliser_doi(doi_url: Optional[str]) -> str:
    if not doi_url:
        return ""
    return (
        doi_url.lower()
        .removeprefix("https://doi.org/")
        .removeprefix("http://doi.org/")
        .strip("/")
    )


def normaliser_titre(titre: Optional[str]) -> str:
    if not titre:
        return ""
    return re.sub(r"[^\w\s]", "", titre.lower()).strip()


def titres_similaires(titre_a: str, titre_b: str) -> bool:
    if not titre_a or not titre_b:
        return False
    return fuzz.ratio(titre_a, titre_b) >= SEUIL_SIMILARITE_TITRE


def dedoublonner(etudes: list[dict], etiquette: str = "[etape2][dedoublonnage]") -> list[dict]:
    """Dédoublonnage interne au run. Appelé deux fois (Décision 11 de
    etape-2-conception-technique.md) : sur les sources brutes, avant l'extraction payante,
    puis sur les études extraites, en filet de sécurité (le titre extrait par le LLM peut
    différer un peu du titre brut). `etiquette` distingue les deux passages dans le journal.

    Entre deux doublons, on garde :
    1. celui du canal API scientifiques (métadonnées structurées, DOI systématique —
       Décision 5) ;
    2. à canal égal, celui dont le résumé brut est le plus long, pour donner plus de
       matière à l'extraction (cas typique : même article chez OpenAlex et Europe PMC).
    Après l'extraction, `resume_brut` n'existe plus : seul le critère 1 joue."""
    etudes_triees = sorted(
        etudes,
        key=lambda e: (e.get("canal") != "api", -len(e.get("resume_brut") or "")),
    )

    retenues: list[dict] = []
    doi_vus: set[str] = set()
    titres_vus: list[str] = []

    for etude in etudes_triees:
        doi = normaliser_doi(etude.get("doi_url"))
        titre = normaliser_titre(etude.get("titre"))

        # Chaque doublon écarté est journalisé : rien n'est écarté sans trace
        # (docs/workflow-veille.md).
        if doi and doi in doi_vus:
            print(f"{etiquette} doublon (meme DOI/URL) ecarte : '{etude.get('titre', '?')}'")
            continue
        if any(titres_similaires(titre, t) for t in titres_vus):
            print(f"{etiquette} doublon (titre similaire) ecarte : '{etude.get('titre', '?')}'")
            continue

        retenues.append(etude)
        if doi:
            doi_vus.add(doi)
        titres_vus.append(titre)

    return retenues
