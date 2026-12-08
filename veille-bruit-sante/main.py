"""Point d'entrée unique du projet — enchaîne étape 2 (recherche/extraction) puis
étape 3 (intégration Notion) dans le même run. Voir docs/etape-1-conception-technique.md,
Décision 2 et 3.
"""
import os
import sys
from datetime import date

from dotenv import load_dotenv
from notion_client import Client

from etape2_recherche_extraction.main import executer as executer_etape2
from etape2_recherche_extraction.recherche_apis import RechercheIncomplete
from etape3_integration_notion.etat_existant import recuperer_etat_existant
from etape3_integration_notion.main import executer as executer_etape3
from notion_utils import marquer_ajouts_manuels, resoudre_data_source_id

DUREE_PREMIER_RUN_ANNEES = 10


def _calculer_date_depuis(notion: Client, data_source_id: str) -> date:
    """Date `date_ajout` la plus récente parmi les fiches créées par le run, ou aujourd'hui
    moins 10 ans si la base n'en contient aucune (premier run) — voir Décision 3.

    Les fiches ajoutées à la main (`ajout_manuel`) sont ignorées : sinon, une fiche créée
    aujourd'hui ferait partir la recherche d'aujourd'hui, et toute la période depuis le run
    précédent ne serait jamais cherchée, sans aucun signal."""
    reponse = notion.data_sources.query(
        data_source_id=data_source_id,
        filter={"property": "ajout_manuel", "checkbox": {"equals": False}},
        sorts=[{"property": "date_ajout", "direction": "descending"}],
        page_size=1,
    )
    resultats = reponse.get("results", [])
    if not resultats:
        aujourdhui = date.today()
        return aujourdhui.replace(year=aujourdhui.year - DUREE_PREMIER_RUN_ANNEES)

    date_ajout = resultats[0]["properties"]["date_ajout"]["created_time"]
    return date.fromisoformat(date_ajout[:10])


def main() -> None:
    load_dotenv()
    database_id = os.environ["NOTION_DATABASE_ID"]
    notion = Client(auth=os.environ["NOTION_API_KEY"])
    data_source_id = resoudre_data_source_id(notion, database_id)

    # Doit précéder le calcul de la date de départ, qui ignore ces fiches.
    nb_manuels = marquer_ajouts_manuels(notion, data_source_id)
    if nb_manuels:
        print(f"[main] {nb_manuels} fiche(s) ajoutee(s) a la main reperee(s) (ajout_manuel)")

    date_depuis = _calculer_date_depuis(notion, data_source_id)
    print(f"[main] recherche depuis le {date_depuis.isoformat()}")

    # Etat de la base lu une seule fois, partage par les deux etapes : l'etape 2 s'en sert
    # pour ne pas extraire (payer) une etude deja en base — Decision 11 de l'etape 2.
    doi_existants, titres_existants = recuperer_etat_existant(notion, data_source_id)

    try:
        etudes = executer_etape2(date_depuis, doi_existants, titres_existants)
    except RechercheIncomplete as erreur:
        # Tout ou rien (Décision 13 de l'étape 2) : l'erreur est levée avant l'extraction,
        # donc rien n'a été payé ni écrit. Le code de sortie 1 fait échouer le run GitHub.
        print(f"[main] RUN ANNULE : {erreur} n'a pas pu etre lu en entier. Rien n'a ete "
              f"extrait ni ecrit dans Notion. La date de depart ne bouge pas : le prochain "
              f"run reprendra depuis le {date_depuis.isoformat()}. Pour ne pas attendre, "
              "relancer le workflow a la main, case « veille » cochee.")
        sys.exit(1)
    print(f"[main] {len(etudes)} etude(s) retenue(s) apres extraction et dedoublonnage interne")

    executer_etape3(etudes, notion, data_source_id, doi_existants, titres_existants)


if __name__ == "__main__":
    main()
