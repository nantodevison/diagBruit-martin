"""Phase 2 (etape 3) — dédoublonnage contre l'existant.

Même logique à deux niveaux (DOI puis titre) que le dédoublonnage interne de l'étape 2,
réappliquée ici contre l'intégralité de l'historique de la base — voir
etape-3-conception-technique.md, Décision 2.

Depuis le 04/12/2026, `ecarter_deja_presents` sert deux fois (Décision 11 de
etape-2-conception-technique.md) : sur les sources brutes, avant l'extraction payante
(appelée par l'étape 2), puis sur les études extraites, juste avant l'écriture.
"""
from etape2_recherche_extraction.dedoublonnage import normaliser_doi, normaliser_titre, titres_similaires


def est_deja_present(etude: dict, doi_existants: set[str], titres_existants: list[str]) -> bool:
    doi = normaliser_doi(etude.get("doi_url"))
    if doi and doi in doi_existants:
        return True

    titre = normaliser_titre(etude.get("titre"))
    return any(titres_similaires(titre, t) for t in titres_existants)


def ecarter_deja_presents(
    etudes: list[dict], doi_existants: set[str], titres_existants: list[str], etiquette: str
) -> list[dict]:
    """Retourne les études absentes de Notion. Chaque étude écartée est journalisée avec
    son titre : rien n'est écarté sans trace (docs/workflow-veille.md)."""
    retenues = []
    for etude in etudes:
        if est_deja_present(etude, doi_existants, titres_existants):
            print(f"{etiquette} deja present dans Notion, ecarte : '{etude.get('titre', '?')}'")
        else:
            retenues.append(etude)
    return retenues
