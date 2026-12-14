# Guide d'utilisation de la veille bruit & santé

*Pour la personne qui relit la base Notion « Études ». Rédigé le 29/09/2026, mis à jour le
05/12/2026 (colonnes `pertinence`, `verdict` et `piste_actualite`). Le circuit technique
complet est décrit dans `workflow-veille.md`.*

En une phrase : chaque run cherche les nouvelles publications sur le bruit et la santé,
les résume et les classe par priorité dans Notion ; **ton rôle est de les relire, de cocher
celles qui comptent (`favori`) et de les marquer comme lues (`statut`)**.

## 1. Lancer le run

**Le run tourne seul tous les 15 jours** : GitHub Actions, dépôt `diagBruit-martin`, le
lundi à 6 h 17 UTC des semaines ISO paires (rendez-vous de secours le lundi à 13 h 47 et
le mardi à 6 h 41 si GitHub a sauté le premier ; un courriel de healthchecks.io prévient
si rien n'a abouti le mercredi). Le workflow `veille-bruit-sante.yml` peut aussi
être lancé à la main depuis l'onglet *Actions* (bouton *Run workflow*), ou en local :

```bash
cd veille-bruit-sante
.venv\Scripts\activate          # environnement Python du projet (voir README)
python main.py
```

- **Ce qu'il fait** : il cherche les publications **entrées dans les bases scientifiques**
  (OpenAlex, Europe PMC) depuis la date du dernier ajout dans la base, les résume, les
  qualifie et crée une fiche par nouvelle étude. Une étude peut donc avoir été publiée
  plusieurs semaines plus tôt : les bases mettent du temps à référencer les articles.
- **S'il s'arrête sur « RUN ANNULE »** (run rouge dans l'onglet *Actions*) : une des deux
  bases scientifiques était indisponible. Rien n'a été payé ni écrit, et rien n'est
  perdu : le run suivant reprendra la même période. Pour ne pas attendre quinze jours,
  relance-le à la main en cochant la case « veille ». La page publique n'est pas
  régénérée ce jour-là, la précédente reste en ligne.
- **Combien il coûte** : environ 2 à 3 centimes par étude trouvée (appels à l'API
  Anthropic). C'était 1 à 2 centimes avant le 05/12/2026 : juger chaque document par
  rapport au socle (colonnes `pertinence` et `verdict`) fait davantage réfléchir le modèle.
- **Ce qu'il affiche** : chaque document écarté l'est avec sa raison — `ecarte (hors
  perimetre)`, `doublon … ecarte`, `deja present dans Notion`, `echec`. Rien ne disparaît
  sans trace : en cas de doute sur une étude absente, c'est là qu'il faut regarder.

Pour un run automatique, ce journal est visible dans l'onglet *Actions* du dépôt GitHub.

## 2. Relire les nouvelles fiches (après chaque run)

1. Ouvre la vue **« À relire »** (voir section 4) : fiches au `statut` 🆕 Nouveau, triées
   par `pertinence`, puis par `priorite`.
2. Commence par les fiches **`Coeur diagBruit`**, Haute puis A examiner. Les fiches
   **`Source hors perimetre`** ou **`Bruit parmi d'autres expositions`** sont rarement des
   favoris : survole-les. Les fiches **Faible** aussi, sauf si `a_verifier` est coché
   (contenu illisible : la priorité ne veut alors rien dire).
3. Pour chaque fiche, lis `resume` et `resultat_cle` ; ouvre `doi_url` si tu as besoin de
   la source.
4. Si le document compte : **coche `favori`**. Si tu as le PDF, **dépose-le dans
   `fichier`** (un vrai fichier plutôt qu'un lien copié depuis ton navigateur : ces liens
   expirent).
5. Pour un favori, jette un œil au **`verdict`** : `Nuance`, `Contredit` ou `Sujet absent
   du socle` signalent un document qui pourrait faire réviser le socle (corrige-le si le
   modèle s'est trompé). Si le document peut faire une actualité pour l'équipe, coche
   **`piste_actualite`**.
6. **Passe `statut` à ✅ Lu**, favori ou non.

Tu as déposé des PDF ? Lance ensuite `python -m analyse_relecture.regenerer_resumes` : il
réécrit le résumé de ces fiches à partir du texte intégral (payant : lance d'abord
`--estimer`, gratuit, pour connaître le coût).

### Ajouter un document à la main

Tu peux créer une fiche toi-même (un rapport trouvé par ailleurs, par exemple) : remplis
`titre` et ce que tu connais (auteurs, année, organisme, lien), dépose le PDF dans
`fichier`, puis lance `python -m analyse_relecture.regenerer_resumes` pour obtenir le
résumé et la priorité. Le modèle a pour consigne de ne jamais écarter un document que tu as
retenu : s'il ne traite le bruit qu'en passant, le résumé le dira.

Tu n'as rien d'autre à faire : la case **`ajout_manuel`** est cochée automatiquement (au
début du run, ou en lançant `regenerer_resumes`, qui lit l'auteur de la fiche). Elle
garantit que ta fiche ne décale pas la recherche du run suivant.

### Ce que tes choix publient sur la page de synthèse

La page de synthèse (`python -m etape5_artefact.generer_page`, puis publiée sur GitHub
Pages) est **publique** : non référencée, mais lisible par qui a le lien.

- **Cocher `favori` publie la fiche** dans « Retenus », si elle a été ajoutée depuis la
  dernière révision du socle : titre, `resultat_cle`, `resume`, `type_document`,
  `verdict`, effets, lien vers l'étude et lien vers la fiche Notion (ce dernier ne
  s'ouvre que pour les membres de l'espace). Avant de cocher, vérifie que ces textes
  peuvent être lus par un tiers.
- **`piste_actualite`** fait remonter le favori en tête de « Retenus ».
- Chaque effet du socle affiche le **nombre de documents nouveaux** depuis la révision du
  socle : les fiches `Coeur diagBruit` (relues ou non), plus tes favoris et tes ajouts
  manuels.
- Rien d'autre de la base n'est publié : les fiches non retenues restent dans Notion.

## 3. Les colonnes de la base

Le script n'écrit **jamais** dans les colonnes que tu remplis toi-même (`favori`,
`statut`, `fichier`, `piste_actualite`).

### À lire — pour décider

| Colonne | Signification |
|---|---|
| `titre` | Titre de la publication. |
| `resume` | Résumé en 2-3 phrases, en français simple. |
| `resultat_cle` | Le résultat principal, avec son chiffre quand la source en donne un. |
| `pertinence` | Le document est-il au cœur du sujet de diagBruit ? **Coeur diagBruit** : bruit des transports (motos comprises), des éoliennes et des pompes à chaleur, ou bruit environnemental sans source précisée, et son effet sur la santé, y compris les expériences en laboratoire et les études de mécanisme, même chez l'animal. **Bruit parmi d'autres expositions** : le bruit est cité parmi d'autres facteurs (pollution, espaces verts…) sans résultat qui lui soit propre. **Source hors perimetre** : drones, lieux de loisirs et écouteurs, audition, paysages sonores, hôpital… Proposée par le modèle : elle t'informe, elle ne décide pas. Testée le 05/12/2026 sur le run de contrôle : `Coeur diagBruit` contenait 28 de tes 30 favoris ; puis le 08/12/2026, après l'ajout des éoliennes et des pompes à chaleur au périmètre : 6 favoris sur 6. |
| `verdict` | Ce que le document apporte par rapport au socle « état des connaissances » : **Confirme**, **Nuance** (précise, renforce ou limite), **Contredit**, **Sujet absent du socle**. Proposé par le modèle, à corriger si besoin pendant le tri. Il sert à la page de synthèse et signale les favoris qui pourraient faire réviser le socle. Vide si le contenu est insuffisant ou si le document ne conclut pas lui-même. |
| `priorite` | **Haute** : conclusion claire, source fiable, explications (population, méthode, chiffres) — la plupart des favoris sont là. **A examiner** : tout autre document de source reconnue, quel que soit son type (communiqué, revue narrative…). **Faible** : le reste, souvent faute de contenu lisible. Calculée automatiquement : elle t'informe, elle ne décide pas. |
| `nouveaute` | Voir l'encadré ci-dessous. |
| `a_verifier` | Le contenu n'a pas pu être lu correctement (PDF, page bloquée, page trop courte). Le résumé et la priorité sont peu fiables : jette un œil à la source. |
| `annee` | Année de publication. |
| `revue` / `organisme` | Où c'est publié (revue scientifique) ou qui le publie (OMS, ANSES, AEE…). |
| `doi_url` | Lien vers la source. |

> **`nouveaute` : que veut dire cette case ?**
> Elle est cochée quand le document a été **publié récemment** : son année de publication
> est celle de la date de départ du run, à 120 jours près. Le run cherche les documents
> *entrés* dans les bases scientifiques depuis son dernier passage, et une étude y entre
> parfois plusieurs mois après sa parution. Elle est décochée pour un document plus ancien que le run
> a retrouvé (souvent un texte de référence : lignes directrices OMS, avis ANSES…) ou dont
> l'année est inconnue.
> - Elle ne dit **pas** que le document apporte un angle nouveau à la thématique : aucune
>   colonne ne le dit aujourd'hui.
> - Elle n'est **pas** redondante avec `statut` : `statut` suit **ta** lecture (lu ou
>   non), `nouveaute` décrit **l'âge du document**. Un texte de 2009 retrouvé cette
>   semaine sera 🆕 Nouveau (pas encore lu) mais sans `nouveaute`.
> - Pour les fiches créées lors du premier run (août 2026, recherche sur 10 ans), la case
>   est cochée pour toute publication parue depuis 2016.

### À remplir par toi

| Colonne | Signification |
|---|---|
| `favori` | Ton choix : ce document compte. Les favoris alimenteront l'artefact de synthèse. |
| `statut` | 🆕 Nouveau (pas encore relu) → ✅ Lu. |
| `fichier` | Le texte intégral (PDF déposé de préférence), qui sert à régénérer le résumé. |
| `piste_actualite` | Ce favori peut faire une actualité pour l'équipe. Affiché dans la section « Retenus » de la page de synthèse. |

### Techniques — tu peux les masquer dans tes vues

| Colonne | Signification |
|---|---|
| `type_document` | Étude originale, méta-analyse ou revue systématique, revue narrative ou éditorial, rapport institutionnel, communiqué ou page d'information. Sert au calcul de la priorité. |
| `sens_conclusion` | Effet démontré, absence d'effet, non concluant, pas de conclusion propre. Sert au calcul de la priorité. |
| `elements_probants` | Ce qui étaye la conclusion : population, méthode, chiffres. Vide = rien de probant dans le contenu lu. |
| `reprise_de` | Pour un communiqué ou un commentaire : la publication d'origine qu'il relaie. Utile pour retrouver l'étude source. |
| `domaine_sante` | Effet de santé, aligné sur le socle « état des connaissances » (nettoyé le 17/11/2026) : Cardiovasculaire, Sommeil, Gene, Enfant, Metabolique, Sante mentale, Auditif, Cancer, Demence, Grossesse, et General pour un document d'ensemble sans effet précis. `Enfant` regroupe les apprentissages de l'enfant et toute étude menée chez l'enfant (cumulable avec l'effet concerné). Sert à rattacher chaque document à un effet de la page de synthèse : à corriger pendant le tri si besoin. |
| `source_bruit` | Source du bruit (routier, aérien, ferroviaire, industriel, éolien, pompes à chaleur). Pratique pour filtrer. Les fiches les plus anciennes (premier run, août 2026) portent encore d'anciennes étiquettes libres (« éoliennes », « trafic routier »…). |
| `url_source` | D'où vient le lien : API scientifique (fiable), recherche web, ou proposé par le modèle (à vérifier). Vide sur les fiches d'août 2026. |
| `url_not_real` | Le lien semble mort ou renvoie vers la page d'accueil du site. |
| `auteurs` | Premier auteur (et « et al. »). |
| `date_ajout` | Date de création de la fiche (automatique). Le run suivant cherche à partir de la plus récente, **fiches ajoutées à la main exceptées**. |
| `ajout_manuel` | Fiche créée à la main dans Notion, et non par le run. Cochée automatiquement (Notion enregistre qui a créé chaque fiche). Ces fiches sont ignorées pour calculer la date de départ du run suivant, et leur provenance est considérée comme reconnue pour la priorité, puisque tu les as choisies. |

## 4. Les vues Notion à créer une fois

Dans Notion, sur la base « Études » : **+ Ajouter une vue** → Tableau, puis réglage des
filtres, du tri et des colonnes affichées (menu `···` → *Propriétés*).

| Vue | Filtre | Tri | Colonnes affichées |
|---|---|---|---|
| **À relire** | `statut` = 🆕 Nouveau | `pertinence` (Coeur → hors périmètre), puis `priorite` (Haute → Faible) | les colonnes « À lire » et « À remplir » |
| **À vérifier** | `a_verifier` coché | `date_ajout` décroissante | `titre`, `doi_url`, `fichier`, `resume` |
| **Favoris** | `favori` coché | `annee` décroissante | `titre`, `resume`, `resultat_cle`, `nouveaute`, `revue`/`organisme` |

Astuce : pour trier `priorite` dans l'ordre Haute → A examiner → Faible, range les options
dans cet ordre dans les réglages de la colonne, puis trie par cette colonne. Même chose
pour `pertinence` : Coeur diagBruit → Bruit parmi d'autres expositions → Source hors
perimetre.

## 5. Et ensuite

Les favoris servent à deux choses :
- une **synthèse** (artefact) destinée à faciliter la compréhension des publications
  importantes : en cours de réalisation, voir `FEUILLE_DE_ROUTE.md` à la racine du dépôt ;
- la **révision du socle** « état des connaissances » (`socle/etat-connaissances.yaml`) :
  les favoris dont le `verdict` est `Nuance`, `Contredit` ou `Sujet absent du socle` sont
  les candidats à la prochaine révision.

Le périmètre de la veille évoluera avec celui de diagBruit (par exemple, la musique
amplifiée côté riverains) : voir la section « Périmètre évolutif » du `CLAUDE.md` de la
veille.
