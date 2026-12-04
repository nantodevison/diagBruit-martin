"""Point d'entrée de l'étape 2 — voir docs/etape-2-conception-technique.md."""
from datetime import date

from . import dedoublonnage, extraction, qualification, recherche_apis

# Canal web (recherche_web.py) désactivé depuis le 04/12/2026 — voir Décision 10 de
# docs/etape-2-conception-technique.md. Le module est conservé pour une refonte future.


def executer(date_depuis: date) -> list[dict]:
    """Retourne la liste des études trouvées, dédoublonnées et qualifiées (priorite,
    nouveaute), prêtes pour l'étape 3."""
    sources: list[dict] = []
    sources.extend(recherche_apis.executer(date_depuis))

    etudes = extraction.executer(sources)
    etudes = dedoublonnage.dedoublonner(etudes)
    return qualification.qualifier(etudes, date_depuis)
