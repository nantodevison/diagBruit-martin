"""Point d'entrée de l'étape 2 — voir docs/etape-2-conception-technique.md."""
from datetime import date

from etape3_integration_notion.dedoublonnage_existant import ecarter_deja_presents

from . import dedoublonnage, extraction, qualification, recherche_apis

# Canal web (recherche_web.py) désactivé depuis le 04/12/2026 — voir Décision 10 de
# docs/etape-2-conception-technique.md. Le module est conservé pour une refonte future.

ETIQUETTE_AVANT = "[etape2][avant extraction]"


def executer(date_depuis: date, doi_existants: set[str], titres_existants: list[str]) -> list[dict]:
    """Retourne la liste des études trouvées, dédoublonnées et qualifiées (priorite,
    nouveaute), prêtes pour l'étape 3.

    `doi_existants` / `titres_existants` : état de la base Notion, lu une seule fois par
    main.py. Ils servent à écarter, AVANT l'extraction payante, les sources déjà en base
    (Décision 11) ; l'étape 2 reçoit ces deux listes sans dépendre elle-même de Notion."""
    sources = recherche_apis.executer(date_depuis)
    nb_trouvees = len(sources)

    # Dédoublonnage avant l'extraction : chaque doublon évité est un appel payant en moins.
    sources = dedoublonnage.dedoublonner(sources, etiquette=ETIQUETTE_AVANT)
    sources = ecarter_deja_presents(sources, doi_existants, titres_existants, ETIQUETTE_AVANT)
    print(f"{ETIQUETTE_AVANT} {len(sources)} source(s) a extraire sur {nb_trouvees} trouvee(s)")

    etudes = extraction.executer(sources)
    # Filet de sécurité gratuit : le titre extrait peut différer un peu du titre brut.
    etudes = dedoublonnage.dedoublonner(etudes)
    return qualification.qualifier(etudes, date_depuis)
