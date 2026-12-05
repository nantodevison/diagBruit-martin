"""Outils Notion partagés : résolution database_id -> data_source_id, et repérage des
fiches ajoutées à la main (marquer_ajouts_manuels).

Depuis la mise à jour de l'API Notion (version 2025-09-03), une base ("database") peut
contenir plusieurs "data sources" ; le schéma de colonnes et les pages vivent sur le data
source, pas directement sur la base — `databases.query` n'existe plus dans le SDK,
`data_sources.query` le remplace, et la création d'une page attend un `data_source_id` en
parent, pas un `database_id`.

Ce projet ne crée jamais qu'un seul data source par base (voir
`etape1_base_notion/creer_base_notion.py`) : NOTION_DATABASE_ID reste l'identifiant que
l'utilisateur copie depuis l'URL Notion. En pratique, selon la façon dont on copie cette
URL dans l'interface Notion, l'identifiant obtenu est parfois celui de la base, parfois
déjà celui de son data source (constaté à l'usage, pas documenté par Notion) — la
résolution accepte donc les deux plutôt que d'exiger que l'utilisateur distingue les deux
notions à chaque fois.
"""
import logging
from contextlib import contextmanager

from notion_client import Client
from notion_client.errors import APIErrorCode, APIResponseError

# Erreurs qui veulent dire « ce n'est pas ce type d'objet » (et non une panne ou un refus).
_PAS_CE_TYPE = (APIErrorCode.ObjectNotFound, APIErrorCode.ValidationError)


@contextmanager
def _sans_avertissement_notion():
    """Coupe les avertissements de la bibliothèque notion_client le temps d'un essai.

    Quand un essai échoue, la bibliothèque journalise « Could not find database with ID:
    <identifiant> ». Sur GitHub Actions, les journaux d'un dépôt public sont PUBLICS, et
    l'identifiant n'y est pas masqué (Notion le réécrit avec des tirets, ce n'est plus la
    valeur exacte du secret). Constaté le 05/12/2026, avant le premier run automatique."""
    journal = logging.getLogger("notion_client")
    niveau_precedent = journal.level
    journal.setLevel(logging.ERROR)
    try:
        yield
    finally:
        journal.setLevel(niveau_precedent)


def resoudre_data_source_id(notion: Client, identifiant: str) -> str:
    """Accepte un identifiant de data source ou de base, et renvoie le data_source_id.

    On essaie d'abord le data source (c'est ce que contient NOTION_DATABASE_ID aujourd'hui),
    puis la base. Aucun message, même en cas d'échec, ne reprend l'identifiant : voir
    _sans_avertissement_notion."""
    with _sans_avertissement_notion():
        try:
            notion.data_sources.retrieve(data_source_id=identifiant)
            return identifiant
        except APIResponseError as erreur:
            if erreur.code not in _PAS_CE_TYPE:
                raise
        try:
            base = notion.databases.retrieve(database_id=identifiant)
        except APIResponseError as erreur:
            if erreur.code not in _PAS_CE_TYPE:
                raise
            # « from None » : la trace de l'erreur Notion, qui cite l'identifiant, n'est pas affichée.
            raise RuntimeError(
                "NOTION_DATABASE_ID ne désigne ni une base ni un data source Notion accessible "
                "à l'intégration (vérifier l'identifiant et le partage de la base).") from None

    data_sources = base.get("data_sources") or []
    if not data_sources:
        raise RuntimeError("Aucun data source trouvé dans la base Notion désignée par NOTION_DATABASE_ID.")
    return data_sources[0]["id"]


def marquer_ajouts_manuels(notion: Client, data_source_id: str) -> int:
    """Coche `ajout_manuel` sur toute fiche créée à la main dans Notion, c'est-à-dire par
    quelqu'un d'autre que l'intégration du script. Notion enregistre l'auteur de chaque
    page (`created_by`) : la détection est automatique, l'utilisateur n'a rien à cocher.

    N'écrit que la colonne `ajout_manuel`, et seulement quand elle n'est pas déjà cochée.
    Retourne le nombre de fiches nouvellement marquées. Voir etape-1-conception-technique.md,
    Décision 3 (date de départ de la recherche)."""
    id_integration = notion.users.me()["id"]
    nb_marquees, curseur = 0, None
    while True:
        reponse = notion.data_sources.query(
            data_source_id=data_source_id, start_cursor=curseur, page_size=100,
            filter={"property": "ajout_manuel", "checkbox": {"equals": False}},
        )
        for page in reponse["results"]:
            if page["created_by"]["id"] != id_integration:
                notion.pages.update(page_id=page["id"], properties={"ajout_manuel": {"checkbox": True}})
                nb_marquees += 1
        if not reponse.get("has_more"):
            return nb_marquees
        curseur = reponse.get("next_cursor")
