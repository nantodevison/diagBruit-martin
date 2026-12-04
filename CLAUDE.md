# CLAUDE.md — atelier diagBruit de Martin

Dépôt personnel de travail autour de diagBruit (https://diagbruit.beta.gouv.fr).

## Objet

Un **atelier** : produire des preuves de concept (POC) et des analyses que l'on peut
montrer à l'équipe de développement de diagBruit, **sans embarquer les processus propres
à la production de l'équipe** (CI dagster/dbt, déploiements Scalingo) et **sans polluer
leur dépôt** (`betagouv/diagbruit.beta.gouv.fr`).

Chaque projet est autonome : son dossier, son environnement Python, ses dépendances, son
`.env`, son `CLAUDE.md` quand il en a un.

| Dossier | Contenu |
|---|---|
| `veille-bruit-sante/` | Veille scientifique automatisée bruit & santé → base Notion « Études » (voir son `CLAUDE.md`) |
| `poc-urbanisme-plu/` | POC : règles bruit des PLU → alertes diagBruit (Strapi, Notion, géométries Box) (voir son `CLAUDE.md`) |
| `budget/`, `notebooks/budget.ipynb` | Suivi budgétaire du projet |
| `industrialisation_perf/`, `notebooks/indus_perf.ipynb` | Mesures de performance du diagnostic avant industrialisation |
| `acousting_sourcing/` | Recherche de sources de données acoustiques par département |

`veille-bruit-sante/` et `poc-urbanisme-plu/` ont été importés le 04/12/2026 depuis le
fork `nantodevison/diagbruit.beta.gouv.fr`, avec leur historique Git.

## Relation avec le dépôt de l'équipe

- **Lire leur code à jour** : clone local `App/diagbruit.beta.gouv.fr` (remote `upstream`
  = dépôt betagouv), mis à jour par `git pull` avant de s'appuyer dessus.
- **Contribuer** : uniquement par le fork `nantodevison/diagbruit.beta.gouv.fr`, sur une
  branche partie de `upstream/main` à jour, puis PR vers betagouv. Jamais depuis ce dépôt.
- **Embarquer un POC chez l'équipe** (le PLU, si l'équipe le décide) : PR depuis le fork,
  en adaptant le projet à leurs conventions à ce moment-là.

## Règles de travail

- **Ne jamais lire un `.env`** ni afficher une clé d'API.
- **Dépôt public** : aucun identifiant (document Grist, base Notion, dossier Box…) écrit
  en clair dans un fichier versionné ; il va dans le `.env` (`env:NOM` côté configuration).
- **Workflows GitHub Actions** : seulement ceux des projets de l'atelier (aujourd'hui, le
  cron de la veille). Un workflow payant (appel LLM) n'est jamais déclenché par un `push`.

## Feuille de route
<!-- Lu par les compétences etat-des-lieux et cloture-session. Seule déclaration du
     dépôt : les CLAUDE.md des projets n'en ont pas (sinon taches.py demande --claude). -->
source: grist                      # grist | fichier | aucune
serveur: https://grist.numerique.gouv.fr
document: env:GRIST_KANBAN_DOC_ID  # identifiant gardé dans le .env (dépôt public)
table: Taches
projet: 14                         # diagBruit
epics_suivis: 37, 44               # 37 Veille-Santé, 44 Urbanisme-PLU
qui_par_defaut: 20                 # Martin Schoreisz
statuts_ouverts: 🖐️ À faire, ♻️ En cours
statuts_termines: ✅ Fait, ❌ Annulé, 🗃️ Archivé
