# analyse_pnb_ampm

> Voir aussi le `CLAUDE.md` à la racine du repo pour les principes généraux de collaboration (rôles, priorité à la clarté, documentation, ne pas avancer seul en cas de doute).

## Objectif

Utiliser le **sonoscore de diagBruit** pour caractériser les **parcelles cadastrales** de la métropole d'**Aix-Marseille-Provence (AMPM)**, afin de déterminer si diagBruit peut permettre d'**anticiper la réalisation de constructions qui deviendront des Points Noirs du Bruit (PNB)**.

L'enjeu final est d'**alerter les services d'urbanisme et les constructeurs** en amont, pour qu'ils puissent modifier leurs projets de construction en conséquence (avant que le bâtiment ne devienne un PNB une fois construit).

Ce projet s'inscrit dans le cadre du projet diagBruit.

**Limite de périmètre connue** : l'API diagBruit ne couvre que le département 13 (Bouches-du-Rhône), alors qu'AMPM s'étend aussi sur le département 84 (Vaucluse). Les parcelles/bâtiments PNB situés côté Vaucluse ne peuvent donc pas être caractérisés par diagBruit et sont exclus de l'analyse (voir `plan_action.md`, étape 2, pour le détail du traitement de ces cas).

*(Statut : ce projet démarre. Les détails ci-dessous seront précisés et complétés au fur et à mesure des échanges avec Martin.)*

## Méthode de travail : vérification de cohérence avec l'objectif

Chaque fois que Martin fournit une nouvelle information sur le projet (données, contrainte, critère, précision...), la comparer à l'objectif décrit ci-dessus avant de l'intégrer :

- Si l'information est **absente des objectifs actuels** (ni mentionnée, ni déductible) : demander à Martin si elle doit être ajoutée au présent document.
- Si l'information **contredit** ce qui est déjà écrit ici : ne pas trancher seul, demander à Martin de clarifier avant de poursuivre.

## Données

Deux types de sources sont attendus :

- **Fichiers fournis par Martin** (CSV, Excel, GeoJSON...), déposés dans ce dossier ou un sous-dossier `data/` à créer.
- **Récupération via API / web** (ex. data.gouv.fr, ou autres sources ouvertes), selon les besoins de l'analyse — voir `budget/grist.py` à la racine pour un exemple de pattern d'appel API existant dans ce repo.

Les données brutes volumineuses ou sensibles ne doivent pas être commitées sans vérification (voir `.gitignore` à la racine).

## Livrables attendus

- Un **module Python réutilisable** (fonctions documentées, typées) pour les traitements (chargement, nettoyage, calculs sur les PNB).
- Des **notebooks Jupyter** qui utilisent ce module pour l'exploration, l'analyse et la restitution (visualisations, probablement avec `altair` comme dans `notebooks/budget.ipynb`).

## État d'avancement

Les 4 étapes prévues sont terminées (détail complet dans `plan_action.md`) :
- Étapes 1-2 : parcelles PNB rattachées à leurs bâtiments et caractérisées via l'API diagBruit (21 547 parcelles, `pnb_parcelles.py` + `diagbruit_api.py`).
- Étape 3 : analyse comparative confirmant la cohérence du sonoscore diagBruit — score PNB (8,46) > témoin exposé (4,10) > témoin non exposé (1,16), gradation nette avec le niveau de bruit cartographié (corrélation 0,66), 89 % des parcelles PNB auraient déclenché une alerte diagBruit avant construction (`analyse_pnb.py`).
- Étape 4 : restitution dans `notebooks/analyse_pnb_ampm.ipynb` — graphiques altair (distribution des scores, comparaisons, gradation) et **carte interactive** des parcelles PNB, rouge (alerte) / vert (pas d'alerte), fond de plan OSM atténué par un voile blanc, calques à cocher/décocher indépendamment. Générée par `carte_alerte()` dans `analyse_pnb.py` avec `folium` (pas altair, qui ne sait pas afficher de vrai fond de carte — voir le `CLAUDE.md` racine). Exportée aussi en HTML autonome (`data/Dataviz/carte_alerte.html`), utile car VS Code n'affiche pas toujours le JavaScript d'une carte folium dans la sortie d'un notebook.

## À faire préciser avec Martin

- Définition précise et critères d'un "Point Noir du Bruit" pour cette analyse.
- Sources de données exactes (fichiers à fournir, jeux de données data.gouv pertinents).
- Format et destinataire final des résultats (rapport, carte, tableau de bord...).
