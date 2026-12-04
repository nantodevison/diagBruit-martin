"""Point d'entrée de l'étape 3 — voir docs/etape-3-conception-technique.md."""
from notion_client import Client

from . import dedoublonnage_existant, ecriture, verification_url


def executer(
    etudes: list[dict], notion: Client, data_source_id: str,
    doi_existants: set[str], titres_existants: list[str],
) -> None:
    """Reçoit la liste dédoublonnée en interne (sortie de l'étape 2), écrit les nouvelles
    fiches. Un échec isolé d'écriture n'interrompt jamais le run (Décision 4).

    L'état de la base (`doi_existants`, `titres_existants`) est lu une seule fois par
    main.py et partagé avec l'étape 2 (Décision 11 de etape-2-conception-technique.md).
    Le contrôle ci-dessous reste utile : le titre extrait peut différer du titre brut."""
    etudes = dedoublonnage_existant.ecarter_deja_presents(
        etudes, doi_existants, titres_existants, "[etape3][dedoublonnage]")

    nb_creees = 0
    for etude in etudes:

        # Verifie l'URL seulement ici (pas plus tot dans le pipeline) : inutile de faire
        # une requete HTTP sur une etude qui sera de toute facon ecartee comme doublon.
        etude["url_not_real"] = not verification_url.url_pointe_vers_un_document(etude.get("doi_url", ""))

        try:
            ecriture.creer_fiche(notion, data_source_id, etude)
            nb_creees += 1
        except Exception as erreur:
            print(f"[etape3][ecriture] echec creation fiche pour '{etude.get('titre', '?')}' : {erreur}")

    print(f"[etape3] {nb_creees} nouvelle(s) fiche(s) creee(s) sur {len(etudes)} etude(s) recue(s).")
