# CLAUDE.md — Veille bruit & santé

Consignes de travail pour ce sous-projet. Le cadrage complet est dans
`docs/plan-veille-bruit-sante-diagbruit.md`, le détail de chaque étape dans
`docs/etape-N-*.md`, et le **schéma validé du workflow** (du scan à la mise à
disposition des favoris) dans `docs/workflow-veille.md` — à tenir à jour quand
le circuit change. Le **guide d'utilisation** de la base Notion (routine de
relecture, sens de chaque colonne, vues conseillées) est dans
`docs/guide-utilisateur.md` : toute colonne ajoutée ou modifiée doit y être
décrite.

## Objectif

Fournir un résumé des publications scientifiques récentes sur l'impact du bruit
sur la santé (populations européennes). Ce résumé doit permettre :
1. **d'identifier les contenus réellement nouveaux** — une nouvelle étude ou un
   nouveau rapport, et non une reprise (communiqué, article de presse, relais)
   d'une publication déjà connue ou ancienne ;
2. **de faciliter la compréhension** de ces articles scientifiques par un
   lecteur non spécialiste.

Toute évolution du pipeline (prompts, filtres, dédoublonnage) se juge à l'aune
de ces deux critères.

**Ce qui fait une publication importante** (critères de l'utilisateur, tirés de
sa relecture de la base — voir `analyse_relecture/analyse-2026-09-24.md`) :
- une conclusion claire, qui démontre ou infirme un impact du bruit sur la santé ;
- une source fiable et reconnue ;
- des explications (méthode, données) qui étayent cette conclusion.

Les **textes de référence anciens** (lignes directrices OMS, avis ANSES…) sont
conservés : ce sont des jalons qui contextualisent les nouveautés. Ils doivent
être distingués des nouveautés, pas écartés.

Les **favoris alimentent le socle** (`socle/etat-connaissances.yaml`) : un
favori qui nuance ou contredit le socle, ou qui porte sur un sujet qu'il ne
couvre pas, est candidat à sa prochaine révision (colonne `verdict`).

## Périmètre évolutif

diagBruit est mené de façon agile : de nouveaux sujets s'ajoutent au fil du
projet, et la veille doit les suivre **sans refonte**. Aujourd'hui, le
périmètre couvre l'impact sanitaire du **bruit des transports** (routier,
motos comprises, ferroviaire, aérien), de l'**éolien** et des **pompes à
chaleur** sur les riverains (ces deux derniers ajoutés le 08/12/2026).
Candidat envisagé : la **musique amplifiée, côté riverains** (pas le public
des lieux).

Élargir le périmètre, c'est quatre gestes (détail et conséquences :
`docs/etape-5-conception-technique.md`, Décision 3 ter) :
1. `SOURCES_PERIMETRE` : ajouter la source et sa population cible. Cette liste
   définit `Coeur diagBruit` (colonne `pertinence`) dans `PROMPT_SYSTEME` ;
2. `SOURCES_ET_BRUIT` (`recherche_apis.py`) : ajouter une paire « noms de la
   source ET mots de bruit » (ou une expression figée dans
   `EXPRESSIONS_BRUIT`) ;
3. `OPTIONS_SOURCE_BRUIT` (`creer_base_notion.py`), puis le schéma Notion par
   la migration `creer_base_notion --completer-source-bruit` ;
4. relire la consigne `hors_perimetre` de `PROMPT_SYSTEME`, pour qu'elle
   n'écarte pas la nouvelle exposition.

Ensuite, reprendre les fiches déjà classées `Source hors perimetre` qui
relèvent de la nouvelle source : elles ne se reclassent pas seules.

Tant que le socle ne dit rien d'une source, ses études ressortent en
`Sujet absent du socle`. Pour l'y faire entrer sans attendre une révision
d'ensemble : une entrée dans `sources_emergentes` du socle (citation
vérifiée dans le document, `version` incrémentée, `date_revision`
inchangée). Détail : Décision 3 ter, « Socle 1.2 ».

## Architecture

Projet **autonome** : aucune dépendance avec Dagster, dbt, FastAPI ni PostGIS.
Il lit et écrit uniquement dans une base Notion « Études », seule mémoire
persistante du projet (aucun fichier d'état local entre deux runs).

```
main.py  (point d'entrée unique, un run hebdomadaire)
  ├─ calcule la date de départ = date_ajout la plus récente dans Notion
  │    (ou aujourd'hui − 10 ans si la base est vide)
  ├─ lit une seule fois l'état de la base (DOI, titres), partagé par les 2 étapes
  ├─ étape 2 — etape2_recherche_extraction/
  │    recherche_apis.py   OpenAlex + Europe PMC (clé OpenAlex facultative),
  │                        requêtes bruit environnemental ET santé, toutes
  │                        les pages jusqu'à un plafond, bruit au travail
  │                        écarté (journalisé) avant l'extraction ; fenêtre
  │                        sur la date d'ENTRÉE dans l'API, pas de
  │                        publication (Décision 12)
  │    recherche_web.py    outil web_search d'Anthropic, limité à
  │                        config/domains_whitelist.yaml — DÉSACTIVÉ depuis
  │                        le 04/12/2026 (non appelé, Décision 10 de l'étape 2)
  │    (main.py)           AVANT l'extraction : doublons du run et sources déjà
  │                        dans Notion écartés (Décision 11), gratuitement
  │    extraction.py       1 appel Claude par source → EtudeExtraite (Pydantic),
  │                        progression journalisée toutes les 10 sources
  │    dedoublonnage.py    doublons internes au run (DOI puis titre ≈ 90 %),
  │                        appliqué avant puis après l'extraction
  │    qualification.py    règles Python → priorite (Haute / A examiner /
  │                        Faible), nouveaute
  └─ étape 3 — etape3_integration_notion/
       etat_existant.py / dedoublonnage_existant.py  doublons contre Notion
       verification_url.py  pose url_not_real (ne rejette jamais une étude)
       ecriture.py          création des fiches
```

- `etape5_artefact/` : page HTML publique (état des connaissances + « Retenus »),
  générée par `generer_page.py` depuis le socle et la base Notion, en **lecture seule**
  et sans LLM ; mise en forme dans `gabarit.html` (Jinja2), toutes les règles dans le
  script. Sortie `site/index.html`, ignorée par Git. Voir
  `docs/etape-5-conception-technique.md`, Décision 6.
- `etape1_base_notion/` : création **ponctuelle** de la base, jamais appelée
  par `main.py`. Les listes d'options (`OPTIONS_DOMAINE_SANTE`, etc.) y sont
  définies et réutilisées par `extraction.py` : les modifier à un seul endroit.
- `notion_utils.py` : résout `NOTION_DATABASE_ID` → `data_source_id` (API
  Notion ≥ 2025-09-03 : `data_sources.query`, plus de `databases.query`).
- `verifier_urls_existantes.py` : script ponctuel de revérification des URLs
  des fiches existantes, sans appel Anthropic.
- `analyse_relecture/` : outils d'analyse de la base relue à la main
  (`exporter_base.py` et `recuperer_contenus.py` gratuits,
  `tester_qualification.py` payant, `--estimer` d'abord). Sorties dans
  `analyse_relecture/export/`, ignoré par Git.

## Commandes

```bash
cd veille-bruit-sante
python -m venv .venv          # environnement dédié : ne pas installer en global
.venv\Scripts\activate        # (Windows) — source .venv/bin/activate ailleurs
pip install -r requirements.txt
cp .env.example .env          # ANTHROPIC_API_KEY, NOTION_API_KEY, NOTION_DATABASE_ID
                              # (+ OPENALEX_API_KEY, gratuite : sans elle, OpenAlex
                              #  refuse de lire plus de 200 résultats)

python main.py                               # run complet (étapes 2 + 3)
python verifier_urls_existantes.py           # revérifie les URLs en base
python -m etape5_artefact.generer_page       # page de synthèse -> site/index.html (gratuit)
python -m etape1_base_notion.creer_base_notion <id_page_parente>   # une seule fois
```

Pas de tests automatisés pour l'instant. Automatisation :
`.github/workflows/veille-bruit-sante.yml` : cron chaque lundi 6 h 17 UTC (heure non garantie par GitHub,
runs parfois abandonnés : deux rendez-vous de secours, lundi 13 h 47 et mardi 6 h 41, ne font rien
si le travail de la semaine a déjà abouti ; un signal à healthchecks.io, secret `HEALTHCHECK_URL`,
déclenche un courriel en cas d'échec ou d'absence — Décision 8 de l'étape 5), mais
`main.py` ne tourne que les **semaines ISO paires** (rythme de 15 jours, depuis le
04/12/2026) ; la page de synthèse est régénérée et publiée sur GitHub Pages **chaque
semaine** (job `deploiement`, seul à avoir les droits Pages). Un lancement manuel ne
publie que la page, **sauf si la case « veille » est cochée** (run payant). Plus de
déclenchement à chaque push sur `master` depuis le 03/12/2026.

## Règles de travail

- **Coût** : les appels Anthropic sont payants. Ne pas lancer `main.py` sans
  accord explicite ; ne jamais ajouter d'appel LLM là où une requête HTTP ou
  une règle simple suffit.
- **Ne jamais lire `.env`** (clés API).
- **Journaux publics** : sur ce dépôt public, les journaux de GitHub Actions sont
  lisibles par tous. Aucun message ne doit contenir d'identifiant Notion (base, data
  source) : voir `notion_utils._sans_avertissement_notion`.
- **Prompts datés** : toujours injecter les dates en toutes lettres, jamais de
  formulation relative (« depuis la dernière fois ») — un appel API n'a pas de
  mémoire d'un run à l'autre.
- **Cache de prompt** : `PROMPT_SYSTEME` (extraction.py) doit rester fixe et
  au-dessus de 1024 tokens pour que le cache s'active ; le log
  `cache_read_input_tokens` sert à le vérifier.
- **Schéma d'extraction** : les champs de `EtudeExtraite` n'ont pas de valeur
  par défaut — au-delà d'une quinzaine de champs optionnels, l'API renvoie une
  erreur 400 « Schema is too complex ». Tout nouveau champ suit cette règle.
- **Deux dédoublonnages distincts** (interne au run / contre Notion) partagent
  les fonctions de normalisation de `dedoublonnage.py` : ne pas les dupliquer.
- **Un échec isolé n'interrompt pas le run** (écriture d'une fiche, URL morte).
  **Exception : une API de recherche illisible annule le run avant l'extraction**
  (`RechercheIncomplete`, code de sortie 1, run GitHub rouge) — sinon la date de départ
  avancerait et les études de cette API seraient perdues (Décision 13 de l'étape 2).
  Rien n'est payé ni écrit ; relancer à la main, case « veille » cochée.
- **Rien n'est écarté silencieusement** : toute exclusion (échec, hors
  périmètre, doublon) est journalisée avec le titre et la raison ; un contenu
  trop pauvre est écrit avec `a_verifier` plutôt qu'exclu.
- **Fiches ajoutées à la main** : repérées automatiquement (`ajout_manuel`,
  via l'auteur Notion de la page), ignorées pour la date de départ du run,
  jamais classées hors périmètre par `regenerer_resumes` (document retenu
  par l'utilisateur). Un résumé vide ne remplace jamais un résumé existant.
- **Rappel avant précision** : l'utilisateur préfère trier plus de documents
  que manquer un favori potentiel. La `priorite` informe, la case `favori`
  (manuelle) décide.
- **Page publique** : n'y publier que du contenu validé (socle au statut `valide`,
  chiffres vérifiés, fiches cochées `favori`). Les champs de travail du socle
  (`points_de_vigilance`, `attention`, `note`, `citation`) ne sont jamais affichés.
  Tout chiffre du socle porte `mise_en_avant` (true ou false), sinon la génération
  s'arrête.
- Toute décision de conception est consignée dans le
  `docs/etape-N-conception-technique.md` concerné (format « Décision N — …
  **Pourquoi :** … »).

## Feuille de route

Commune à tout le dépôt : déclarée dans le `CLAUDE.md` racine (EPIC 37 « Veille-Santé »),
kanban et décisions dans le `FEUILLE_DE_ROUTE.md` racine.

## Points ouverts connus

- Run de contrôle réussi le 03/12/2026 (rattrapage depuis le 26/08) : 706 appels
  d'extraction, 6,35 $, 248 fiches dont 172 du canal web, toutes Faible et vides,
  mises à la corbeille le 04/12. Le canal web est désactivé depuis (Décision 10 de
  l'étape 2) ; le canal API seul a donné 76 fiches, dont 35 Haute.
- Exemples du `PROMPT_SYSTEME` marqués BROUILLON, à relire.
- Pas d'option `--limit` pour tester sur quelques études.
- Colonnes de qualification ajoutées à la base Notion le 24/09/2026. Pour toute
  autre base (test, recréation) : `creer_base_notion --ajouter-qualification
  <data_source_id>`, sinon toutes les écritures échouent.
- Coût de l'extraction : environ 2,5 centimes par étude depuis l'ajout de
  `pertinence` et `verdict` (05/12/2026), contre 1 à 2 centimes avant. L'essentiel
  est dû à la réflexion (thinking) de Sonnet 5, active par défaut, que le jugement
  par rapport au socle allonge (piste : carte #257). Le coût
  estimé est affiché en fin d'extraction (tarifs `PRIX_*` de `extraction.py`, à
  mettre à jour si `MODELE` change).
- Dépendances figées (`==`) dans `requirements.txt` : une montée de version se
  fait volontairement, en testant.
- Canal web (désactivé) : toutes les sources d'un run recevaient le même texte de
  contexte (la synthèse globale de `web_search`), sans contenu propre à chaque page.
  Le réactiver demande une refonte.
- Recherche API corrigée le 03/12/2026 (Décision 9 de l'étape 2) : jusque-là,
  50 résultats lus par API sans pagination, et aucun résumé Europe PMC transmis
  à l'extraction. Les fiches du premier run (août 2026, 10 ans) ne couvrent
  donc que le haut du classement de chaque API.
- Fenêtre de recherche corrigée le 08/12/2026 (Décision 12 de l'étape 2) : jusque-là,
  filtre sur la date de publication, alors que 30 à 40 % des études entrent dans les API
  plus de 15 jours après ; elles n'étaient jamais retrouvées. OpenAlex ne filtre sur la
  date d'entrée que dans ses offres payantes : le tri se fait dans le code, sur
  `created_date`, après lecture des 120 derniers jours de publication.
- Les études jugées hors périmètre ne sont pas mémorisées : si l'une réapparaît
  dans un run suivant, elle est extraite (payée) à nouveau. Rare en usage normal
  (seule la journée de jonction entre deux runs se recouvre).
