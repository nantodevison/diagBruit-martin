"""Périmètre de la veille : les sources de bruit qui intéressent diagBruit aujourd'hui.

C'est le SEUL endroit qui dit quelles sources sont « au cœur » de diagBruit. La liste est
injectée dans PROMPT_SYSTEME (extraction.py), où elle définit la valeur `Coeur diagBruit`
de la colonne `pertinence`.

diagBruit est mené de façon agile : le périmètre s'élargira au fil du projet (premier
candidat : la musique amplifiée, côté riverains). Élargir le périmètre, c'est quatre
gestes — voir docs/etape-5-conception-technique.md, Décision 3 ter, et le CLAUDE.md :
1. ajouter la source ici, avec sa population cible ;
2. ajouter ses mots-clés de recherche à SOURCES_ET_BRUIT (recherche_apis.py) ;
3. ajouter son option à OPTIONS_SOURCE_BRUIT (creer_base_notion.py), puis au schéma Notion
   (python -m etape1_base_notion.creer_base_notion --completer-source-bruit) ;
4. relire la consigne hors_perimetre de PROMPT_SYSTEME.

Changer cette liste change le prompt : le cache est invalidé une fois, au run suivant.

Historique :
- 05/12/2026 : routier, ferroviaire, aérien.
- 08/12/2026 : ajout de l'éolien et des pompes à chaleur, et précision sur les motos, après
  la relecture des fiches du jour (trois sujets que l'équipe veut traiter, et que le modèle
  classait hors périmètre en appliquant la consigne).
"""

# Chaque source : son option dans la colonne source_bruit (doit exister dans
# OPTIONS_SOURCE_BRUIT, c'est vérifié au chargement d'extraction.py), ce qu'elle recouvre,
# et la population dont la santé intéresse diagBruit.
SOURCES_PERIMETRE = (
    {
        "source_bruit": "Routier",
        # Les motos sont nommées : une étude sur des motos le long d'une route touristique
        # avait été rangée dans le « bruit de loisirs », hors périmètre (08/12/2026).
        "description": "trafic automobile, poids lourds, deux-roues motorises, motos "
                       "comprises, y compris sur les routes frequentees pour le loisir",
        "population": "riverains (exposition au domicile ou a l'ecole)",
    },
    {
        "source_bruit": "Ferroviaire",
        "description": "trains, trams, metros aeriens",
        "population": "riverains (exposition au domicile ou a l'ecole)",
    },
    {
        "source_bruit": "Aerien",
        "description": "avions, aeroports, helicopteres",
        "population": "riverains (exposition au domicile ou a l'ecole)",
    },
    {
        "source_bruit": "Eolien",
        "description": "eoliennes et parcs eoliens, y compris leurs basses frequences",
        "population": "riverains (exposition au domicile)",
    },
    {
        "source_bruit": "Pompes a chaleur",
        "description": "pompes a chaleur et unites exterieures de climatisation des "
                       "logements et batiments voisins",
        "population": "riverains et voisins (exposition au domicile)",
    },
)


def texte_perimetre() -> str:
    """Liste des sources du périmètre, rédigée pour le prompt (une ligne par source)."""
    return "\n".join(
        f"- {s['source_bruit']} ({s['description']}), pour les {s['population']} ;"
        for s in SOURCES_PERIMETRE
    )
