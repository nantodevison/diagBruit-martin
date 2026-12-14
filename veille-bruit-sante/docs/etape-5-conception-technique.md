# Étape 5 — Conception technique : artefact de synthèse

*Rédigé et validé le 17/11/2026 par Martin Schoreisz. Fait suite au cadrage `etape-5-artefact-synthese-diagbruit.md` (validé le 30/09/2026) et au socle `socle/etat-connaissances.yaml` (v1.1, révisé le 17/11/2026). Les arbitrages faits lors de la validation sont résumés en fin de document.*

## Vue d'ensemble

```
lundi 6 h 17 UTC (cron hebdomadaire ; secours lundi 13 h 47 et mardi 6 h 41, Décision 8)
  ├─ semaine paire  : python main.py            (veille payante, Décision 5)
  └─ chaque semaine : python -m etape5_artefact.generer_page   (gratuit, Décision 6)
                        lit socle/etat-connaissances.yaml + base Notion
                        → site/index.html → GitHub Pages de diagBruit-martin
```

Ordre de réalisation proposé (chaque lot est utile seul) :
1. nettoyage de `domaine_sante` (Décisions 1 et 2) — prérequis du cadrage ;
2. colonnes `verdict`, `pertinence` et `piste_actualite` (Décisions 3, 3 bis, 3 ter et 4, révisées le 05/12/2026) ;
3. rythme de 15 jours et retrait du déclencheur `push` (Décision 5) ;
4. script de génération de la page (Décision 6) ;
5. publication : secrets, activation du cron, Pages (Décision 7, actions manuelles).

## Décision 1 — `domaine_sante` reprend la liste des effets du socle

Constat (export du 17/11/2026, 104 fiches) :
- la colonne contient **105 étiquettes différentes**, héritées des premiers runs où le LLM écrivait librement ; toutes sont déjà classées dans le socle (`alias_domaine_sante`, `alias_non_rattaches`) — aucune n'est inconnue ;
- la liste fermée utilisée par l'extraction depuis (`OPTIONS_DOMAINE_SANTE` : Cardiovasculaire, Sante mentale, Cognition, Metabolique, Sommeil, Enfant) **ne correspond pas au socle** : la **gêne**, effet démontré, n'y figure pas ; « Cognition » mêle apprentissages de l'enfant et démence ; « Enfant » désigne un public, pas un effet.

Nouvelle liste fermée, une option par entrée du socle :

| Option Notion | Entrée du socle | Rôle |
|---|---|---|
| `Cardiovasculaire` | effet `cardiovasculaire` | effet |
| `Sommeil` | effet `sommeil` | effet |
| `Gene` | effet `gene` | effet |
| `Enfant` | effet `apprentissage_enfant` | thème enfants : apprentissages, et tout autre effet étudié chez l'enfant (cumulable) |
| `Metabolique` | effet `metabolique` | effet |
| `Sante mentale` | effet `sante_mentale` | effet |
| `Auditif` | encadré `auditif` | encadré « À ne pas confondre » |
| `Cancer` | piste `cancer` | piste émergente |
| `Demence` | piste `demence` | piste émergente |
| `Grossesse` | thème hors socle `grossesse` | conservé, non affiché |
| `General` | — | document d'ensemble, sans effet précis (18 fiches) |

Les noms restent sans accents, comme les autres options du projet. La correspondance option ↔ entrée du socle est écrite **dans le socle** (champ `etiquette_notion` sur chaque effet, piste et thème) ; `OPTIONS_DOMAINE_SANTE` reste défini dans `creer_base_notion.py` (règle du projet : un seul endroit pour les options), et le script de génération **vérifie** au démarrage que les deux concordent, sinon il s'arrête avec un message clair.

**Pourquoi :** le cadrage demande que les options soient « alignées sur la liste des effets du socle » pour que le script fasse les comptes par effet. `General` évite de forcer un effet sur les rapports d'ensemble (AEE, lignes directrices OMS) ou de les laisser sans étiquette, ce qui les rendrait indiscernables d'un oubli. Une seule option `Enfant` regroupe l'effet « apprentissages » et le public enfants (décision du 17/11/2026) : c'est plus simple à trier, l'option existe déjà dans l'extraction, et le futur regard « Enfants » s'appuiera dessus.

**Conséquence acceptée :** le compte de nouveautés du bloc « Apprentissages chez l'enfant » inclut aussi les études sur d'autres effets chez l'enfant (par exemple la cohorte ELFE, santé mentale). Ces fiches portent aussi l'option de leur effet, donc elles comptent aussi dans ce bloc-là.

**Conséquences :**
- le `PROMPT_SYSTEME` change (définitions de `domaine_sante`) : le cache est invalidé une fois, puis se reconstitue ;
- les fiches déjà en base passent par le nettoyage (Décision 2) ;
- les anciennes options devenues inutiles sont retirées du schéma Notion, **après** le nettoyage des fiches.

## Décision 2 — Nettoyage des fiches existantes par script, sans LLM

Script `analyse_relecture/nettoyer_domaine_sante.py` :
- lit le socle et la base Notion ;
- pour chaque fiche, traduit chaque ancienne étiquette en option de la Décision 1 grâce aux alias du socle ; une étiquette « non rattachée » ne donne rien ; une fiche qui n'a plus aucun effet reçoit `General` ;
- ajoute `Enfant`, en plus de l'effet, quand une ancienne étiquette porte sur les enfants (enfant, infantile, scolaire, nouveau-nés, néonatal) ;
- conserve telle quelle, et signale, toute étiquette inconnue du socle (rien n'est retiré sans trace) ;
- **simulation par défaut** : écrit le tableau « avant → après » dans `analyse_relecture/export/nettoyage_domaine_sante.csv`, sans rien modifier ; `--appliquer` écrit dans Notion, uniquement la colonne `domaine_sante`, uniquement sur les fiches qui changent ;
- l'export CSV du jour sert de sauvegarde (anciennes étiquettes conservées hors de Notion).

**Simulation du 17/11/2026** : 104 fiches lues, 97 à modifier, aucune étiquette inconnue. Fiches par option après nettoyage : Cardiovasculaire 61, Sommeil 35, Sante mentale 35, Gene 27, Enfant 20 (17 sur les apprentissages, 3 autres dont la cohorte ELFE), General 18, Metabolique 10, Auditif 5, Cancer 2, Grossesse 2. Démence : 0 fiche, la piste ne s'appuie que sur le rapport AEE (étiqueté avec les autres effets).

**Appliqué le 17/11/2026** : 97 fiches modifiées, vérification à 0 fiche restante ; schéma réduit de 112 à 10 options. Deux pièges de l'API Notion rencontrés au passage :
- une liste d'options envoyée par `data_sources.update` est limitée à **100 éléments** ;
- l'API **ne renomme pas** une option (le changement de nom est ignoré sans erreur), et un nom d'option est reconnu **sans tenir compte de la casse** : écrire `Cancer` réutilisait l'ancienne option `cancer`. Correction : noter les fiches concernées, retirer l'option du schéma, puis réécrire ces fiches.

**Pourquoi :** les alias sont déjà validés dans le socle ; une règle simple suffit, un appel LLM n'apporterait rien (règle « Coût » du projet). La simulation permet de relire le résultat fiche par fiche avant d'écrire.

## Constat du 05/12/2026 — la qualité ne prédit plus le choix des favoris

*Révision des Décisions 3 et 4, après la relecture des fiches du run de contrôle (carte #293).*

Export du 05/12/2026 : 56 fiches du run de contrôle restent en base (les 20 autres, vides, ont été supprimées pendant la relecture). 30 sont cochées `favori` ; ce sont exactement les 30 auxquelles un fichier a été joint.

| Colonne | Valeur | Favoris |
|---|---|---|
| `priorite` | Haute | 20 / 35 (57 %, contre 81 % sur la base relue en septembre) |
| `priorite` | A examiner | 9 / 19 |
| `sens_conclusion` | Effet demontre | 23 / 39 |
| `type_document` | Meta-analyse ou revue systematique | 1 / 5 |

Les colonnes existantes mesurent la **qualité** de l'étude. Les fiches écartées le sont presque toutes pour une raison de **périmètre** : bruit auditif ou de loisirs, étude animale ou de mécanisme, source autre que les transports (drones, éoliennes, infrasons), bruit noyé parmi d'autres expositions (exposome, espaces verts). Rien ne mesure aujourd'hui cette dimension. Deux non-favoris s'expliquent autrement : un sujet trop pointu, et une mention du hasard dans `elements_probants` — la qualité garde donc un rôle, à côté du périmètre.

## Décision 3 — Colonne `verdict` : rapport au socle, proposée par le LLM à l'extraction

- Colonne Notion `verdict` (select) : `Confirme`, `Nuance`, `Contredit`, `Sujet absent du socle`.
- **Double rôle** (précisé le 05/12/2026) : il situe chaque document sur la page publique (lot 4), et il **signale ce qui doit faire réviser le socle**. Les favoris alimentent le socle : un favori qui `Nuance` ou `Contredit` le socle, ou qui porte sur un `Sujet absent du socle`, est candidat à sa prochaine révision.
- Nouveau champ `verdict: Optional[Verdict]` dans `EtudeExtraite`, **sans valeur par défaut** (règle « Schema is too complex »). Avec `pertinence` (Décision 3 bis), on passe de 3 à 5 champs optionnels : la marge reste confortable.
- Le LLM juge le document par rapport à un **résumé du socle** injecté dans `PROMPT_SYSTEME` : pour chaque effet, son nom, son niveau de preuve, son « en bref » et ses chiffres clés. Ce résumé est **généré depuis le YAML** au chargement du module (quelques centaines de mots, pas les 700 lignes du fichier). Il ne change qu'à une révision du socle : le cache de prompt reste efficace au sein d'un run.
- **Pas de rattrapage** sur les 104 fiches existantes : elles ont servi à rédiger le socle, un verdict n'y aurait pas de sens. La page compte les documents nouveaux depuis `date_revision` du socle, qui en sont tous pourvus.
- Le verdict est **validé pendant le tri** dans Notion, comme `priorite` : il informe, l'utilisateur corrige.

**Pourquoi :** c'est le seul appel LLM supplémentaire prévu par le cadrage (section « Coût »), et il se loge dans l'appel d'extraction existant (aucun appel de plus par étude). Coût estimé : le prompt système grossit d'environ 1 500 tokens, lus depuis le cache à 10 % du prix après le premier appel — négligeable devant le coût de la réflexion (thinking). *Constaté le 05/12/2026, avec `pertinence` : le prompt passe de 10 600 à 19 400 caractères (≈ +3 000 tokens, résumé du socle ≈ 1 500 et consignes ≈ 1 500), soit moins d'un dixième de centime de plus par fiche une fois en cache.*

## Décision 3 bis — Colonne `pertinence` : périmètre diagBruit, proposée par le LLM à l'extraction

*Ajoutée le 05/12/2026.*

- Colonne Notion `pertinence` (select), qui ne parle **que du périmètre** (l'effet étudié reste porté par `domaine_sante`, la qualité par `sens_conclusion` et `elements_probants`) :

| Valeur | Sens |
|---|---|
| `Coeur diagBruit` | source **dans le périmètre** (Décision 3 ter) ou bruit environnemental sans source précisée, et son effet sur la santé ; y compris les expériences chez l'humain et les **études de mécanisme**, même chez l'animal ou sous forme de revue |
| `Bruit parmi d'autres expositions` | le bruit n'est qu'un facteur parmi d'autres (exposome, pollution de l'air, espaces verts…), **sans résultat propre au bruit** |
| `Source hors perimetre` | source non couverte aujourd'hui (drones, infrasons d'une source hors liste, lieux de loisirs et écouteurs, hôpital, voisinage, industrie seule). *L'éolien en faisait partie jusqu'au 08/12/2026 (Décision 3 ter).* |

*Version initiale à quatre valeurs, avec `Mecanisme ou etude animale` ; ramenée à trois le 05/12/2026 après le premier test (voir « Validation du lot 2 ») : les études de mécanisme font partie du cœur, car elles expliquent comment le bruit agit sur la santé.*

- Les noms restent sans accents, comme les autres options du projet.
- Nouveau champ `pertinence: Optional[Pertinence]` dans `EtudeExtraite`, sans valeur par défaut, produit dans **le même appel** que `verdict` : aucun appel de plus par étude.
- `hors_perimetre` ne change pas : il écarte toujours, sans écrire de fiche, les cas sans aucun intérêt (bruit au travail, population non européenne, aucun lien bruit-santé, protocole sans résultats). `pertinence` classe les fiches **écrites**.
- Comme `priorite`, elle **informe** ; la case `favori` décide.
- ~~À trancher après la validation : n'accorder `priorite` = Haute qu'aux fiches `Coeur diagBruit`.~~ **Écarté le 05/12/2026** après mesure (voir « Validation du lot 2 ») : `priorite` ne change pas, la vue de tri se trie par `pertinence` puis `priorite`.

**Pourquoi :** voir le constat du 05/12/2026 : les colonnes de qualité ne séparent plus les favoris, et les fiches écartées le sont pour une raison de périmètre. Une première proposition mêlait effet et source (`Bruit auditif ou de loisirs`). Elle a été écartée, car elle aurait cessé d'être juste au premier élargissement du périmètre (Décision 3 ter) : une étude sur des acouphènes après des concerts serait passée de « hors sujet » à « au cœur du sujet ».

## Décision 3 ter — Un périmètre évolutif, défini à un seul endroit

*Ajoutée le 05/12/2026.*

diagBruit est mené de façon **agile** : de nouveaux sujets s'ajoutent au fil du projet, et l'outil de veille doit les suivre **sans refonte**. Le premier candidat est le **bruit de la musique amplifiée** (bars, salles, festivals), **vu du côté des riverains** (gêne, sommeil), et non du public des lieux.

- La liste des **sources du périmètre** est une **constante unique** (`SOURCES_PERIMETRE`), injectée dans `PROMPT_SYSTEME` pour définir `Coeur diagBruit`. Elle couvrait le bruit routier, ferroviaire et aérien ; l'éolien et les pompes à chaleur s'y ajoutent le 08/12/2026 (voir « Premier élargissement » ci-dessous).
- **Élargir le périmètre** se fait en quatre gestes, sans toucher à la conception (liste reprise dans le `CLAUDE.md` de la veille) :
  1. ajouter la source à `SOURCES_PERIMETRE`, avec sa population cible (riverains, public…) ;
  2. ajouter ses mots-clés de recherche (`recherche_apis.py`), sinon ses études n'arrivent que par hasard : une paire « source ET bruit » dans `SOURCES_ET_BRUIT` (le cas général, depuis le 08/12/2026), ou une expression figée dans `EXPRESSIONS_BRUIT` ;
  3. ajouter l'option correspondante à `OPTIONS_SOURCE_BRUIT`, puis au schéma Notion par la migration `python -m etape1_base_notion.creer_base_notion --completer-source-bruit` (elle tient compte des pièges des options Notion, Décision 2) ;
  4. vérifier que la consigne `hors_perimetre` de `PROMPT_SYSTEME` n'écarte pas la nouvelle exposition (aujourd'hui : « exposition environnementale et résidentielle »).
- **Conséquences d'un élargissement**, à accepter :
  - le prompt change, le cache est invalidé une fois ;
  - la recherche ramène plus de résultats, donc plus d'extractions payantes (dans la limite de `PLAFOND_PAR_API`) ;
  - les fiches déjà classées `Source hors perimetre` ne se reclassent pas seules : il faut les reprendre (requête Notion, ou passage payant ciblé) ;
  - en attendant une révision du socle, les études sur la nouvelle source ressortent en `Sujet absent du socle` : c'est le signal attendu (Décision 3).
- La musique amplifiée **n'est pas ajoutée dans le lot 2**. Elle le sera dans une tâche à part, une fois décidée par l'équipe.

**Pourquoi :** un périmètre écrit en dur dans les prompts et les listes obligerait à repenser la veille à chaque nouveau sujet. Le regrouper en une constante et une procédure courte rend l'évolution peu coûteuse et vérifiable, et le lot 2 n'est pas bloqué en attendant que l'équipe tranche.

### Premier élargissement — éolien, pompes à chaleur, motos (08/12/2026)

**Constat.** À la relecture des 19 fiches créées le 08/12/2026, Martin a corrigé `pertinence` sur trois sujets que l'équipe veut traiter : éoliennes, pompes à chaleur, motos. Le modèle n'avait pas mal jugé, il appliquait la consigne : l'éolien y était cité comme « hors périmètre », les pompes à chaleur n'étaient pas dans la liste, et une étude sur des motos le long de routes touristiques avait été rangée dans le « bruit de loisirs ».

**Décision.** Ces sujets entrent dans `Coeur diagBruit`, sans valeur de `pertinence` à part pour un « périmètre à venir » (plus simple, et ce sont déjà des favoris).

**Les quatre gestes, appliqués :**
1. `SOURCES_PERIMETRE` : ajout de `Eolien` et de `Pompes a chaleur` (riverains) ; les motos sont nommées dans `Routier`, y compris sur les routes fréquentées pour le loisir.
2. Mots-clés de recherche : d'abord quatre expressions figées (`wind turbine sound`, `wind farm noise`, `heat pump noise`, `motorcycle noise`), qui n'ajoutaient qu'un résultat en trois mois et demi. Remplacées le même jour par des paires « source ET bruit » (`SOURCES_ET_BRUIT`), voir « Recherche : des paires source ET bruit » ci-dessous.
3. `OPTIONS_SOURCE_BRUIT` et schéma Notion : les deux options sont créées par la nouvelle migration `--completer-source-bruit`, qui renvoie les options existantes avec les nouvelles (une liste envoyée à Notion remplace la précédente) et compare les noms sans tenir compte de la casse.
4. Consigne `hors_perimetre` : rien à changer (« exposition environnementale et résidentielle » couvre ces sources). La consigne de `pertinence` est réécrite : l'éolien sort de la liste « hors périmètre », et deux faux amis sont nommés (le trafic de loisir est du bruit routier ; les pompes à chaleur sont dans la liste bien que ce soit un bruit de voisinage).

**Essai (0,45 $, rien d'écrit dans Notion).** Extraction rejouée sur 18 des 19 fiches avec `tester_qualification --depuis 2026-12-08` : `Coeur diagBruit` retrouve les 6 favoris sur 6, et aucune fiche hors périmètre n'est un favori. Les trois sujets reçoivent la bonne source (`Eolien`, `Pompes a chaleur`, `Routier`).

**Limites connues :**
- **`verdict` ne suivait pas** : l'étude sur les éoliennes et celle sur les pompes à chaleur ressortaient en `Sujet absent du socle`, et le verdict paraissait instable. Traité le même jour, voir ci-dessous.
- **Les pompes à chaleur restaient `Sujet absent du socle`**, à juste titre : le socle n'en disait rien. Traité le même jour par le socle 1.2, voir « Socle 1.2 : les sources émergentes ».
- **Aucune fiche ancienne à reclasser** : `pertinence` et `verdict` sont vides sur les 160 fiches antérieures au 08/12/2026, dont 88 favoris (elles n'ont jamais été remplies rétroactivement). Carte Grist #323.
- **La colonne `source_bruit` de Notion garde 39 anciennes étiquettes libres** (« éoliennes », « bruit éolien », « trafic routier »…), qui datent d'avant la liste fermée ; 100 fiches sur 179 en portent. Un nettoyage sur le modèle de la Décision 2 les ramènerait aux six options. Carte Grist #322.

### Verdict : ce que le socle dit par source, règles ordonnées, mesure de stabilité (08/12/2026)

*Carte Grist #250.*

**Constat, sur les résultats d'essai déjà payés (69 fiches) :**
- `verdict` sait distinguer : les favoris se répartissent en 13 `Confirme`, 17 `Nuance` et 5 `Sujet absent du socle` ; les non-favoris en 5, 6 et 20.
- il est instable : sur 56 fiches passées plusieurs fois, 15 ont changé de verdict. Ce chiffre mélange deux causes, car la consigne avait changé entre les passages ;
- le résumé du socle transmis au modèle ne disait rien des sources : ni que les preuves sur la gêne sont « faibles pour la route et les éoliennes », ni les valeurs guides de l'OMS.

**Trois corrections :**
1. **`resume_socle.py`** ajoute, pour chaque effet, sa ligne « Preuves » (champ `justification_niveau` du socle), puis les valeurs guides de l'OMS et la liste des sources dont le socle parle. Le prompt passe de 22 200 à 25 500 caractères (environ 1 100 tokens de plus, lus depuis le cache après le premier appel).
2. **La consigne de `verdict`** devient une suite de règles à appliquer **dans l'ordre**, la première qui convient l'emporte : `null` (contenu insuffisant ou pas de conclusion propre), `Sujet absent du socle` (effet non listé, ou source absente de la liste des sources du socle, même si elle est dans le périmètre), `Contredit`, `Nuance`, puis `Confirme` par défaut. Les définitions ne changent pas ; seul l'ordre est imposé, pour que deux lectures du même document aboutissent à la même valeur.
3. **`tester_qualification.py`** enregistre avec chaque résultat l'**empreinte de la consigne** qui l'a produit, et son bilan mesure la **stabilité** : parmi les fiches passées au moins deux fois sous la même consigne, combien reçoivent la même valeur. `--rejouer tout` relance toutes les fiches déjà testées.

**Essai (0,76 $ en deux passages, rien d'écrit dans Notion), sur les fiches du 08/12/2026 :**
- `pertinence` : `Coeur diagBruit` retrouve les 6 favoris sur 6, aux deux passages ;
- l'étude sur les éoliennes passe en `Nuance` (le modèle lit maintenant ce que le socle en dit), celle sur les pompes à chaleur reste `Sujet absent du socle` ;
- **stabilité, à consigne identique, sur les 10 fiches `Coeur diagBruit`** : `verdict` identique pour 8 fiches, `pertinence` et `hors_perimetre` pour 9.

**Les deux fiches instables sont des cas limites**, pas des erreurs franches :
- une expérience en laboratoire (bruit urbain à 85-95 dB, stress accru, décision inchangée) oscille entre `Nuance` et `Sujet absent du socle` : le stress relève de la santé mentale, que le socle traite, mais pas la prise de décision ;
- une étude mêlant bruit au travail et hors travail, avec les acouphènes comme médiateur, est tantôt écartée (hors périmètre), tantôt gardée.

**Limite :** dix fiches ne font pas une statistique. La mesure est maintenant outillée ; elle se refait à faible coût (environ 2,5 centimes par fiche et par passage) sur un lot plus grand si un doute revient.

### Recherche : des paires « source ET bruit » (08/12/2026)

**Constat.** Les mots-clés de bruit étaient des expressions figées (`"wind turbine noise"`). Un titre qui dit « noise from wind turbines » ou « wind turbine infrasound » leur échappe. Mesure sur les publications depuis 2016, en comparant la recherche de la veille à une requête de référence large (la source et un mot de bruit dans le titre, plus un terme de santé) :

| Sujet | API | Référence | Attrapées avant | Attrapées après |
|---|---|---|---|---|
| Pompes à chaleur | OpenAlex | 5 | 3 | 4 |
| Pompes à chaleur | Europe PMC | 2 | 2 | 2 |
| Éolien | OpenAlex | 210 | 101 | 162 |
| Éolien | Europe PMC | 81 | 68 | 80 |
| Motos | OpenAlex | 13 | 8 | 13 |
| Motos | Europe PMC | 4 | 3 | 4 |

Parmi les études manquées sur l'éolien, une vingtaine relevaient de la veille (infrasons et gêne, sommeil, risque cardiovasculaire, enquêtes auprès des riverains).

**Décision.** `SOURCES_ET_BRUIT` (`recherche_apis.py`) ajoute à la requête, pour chaque source, la condition « un des noms de la source ET un des mots de bruit », dans n'importe quel ordre : `wind turbine(s)` ou `wind farm(s)` avec `noise`, `sound` ou `infrasound` ; `heat pump(s)` avec `noise` ou `sound` ; `motorcycle(s)` ou `motorbike(s)` avec `noise`. Le mot `acoustic` est laissé de côté : il ramenait surtout la surveillance des pales par émission acoustique. Les études encore manquées après correction sont de ce type.

**Coût.** Sur la recherche depuis le 26/08/2026, 2 sources de plus sur 213 : négligeable.

**Limites.**
- Les pompes à chaleur restent un sujet rare (5 publications en dix ans avec un terme de santé) : un run sans aucun résultat sur ce sujet est normal.
- La veille ne lit que ce qui **entre** dans les API depuis son dernier passage (Décision 12 de l'étape 2). Les études déjà publiées sur ces trois sujets ne remonteront pas d'elles-mêmes : il faudrait un rattrapage ciblé (carte Grist #283).

### Socle 1.2 : les sources émergentes (08/12/2026)

**Constat.** Le socle est organisé par effet. Une source n'y apparaît que par les valeurs guides de l'OMS, qui ne couvrent pas les pompes à chaleur : une étude sur cette source ressortait donc en `Sujet absent du socle`, quel que soit son contenu.

**Décision.** Nouvelle rubrique `sources_emergentes` dans `socle/etat-connaissances.yaml`, sur le modèle des `pistes_emergentes` mais pour une **source** : `id`, `source_bruit` (option Notion), `nom`, `etat`, `origine`, `verification`, `citation`, `references`. Première entrée : les pompes à chaleur, d'après la revue systématique de 2026 retenue en favori le 08/12/2026 (niveau de preuve faible). Les extraits cités ont été retrouvés mot pour mot dans le résumé de l'article (Europe PMC), par script.

- `resume_socle.py` transmet cette rubrique au modèle et ajoute la source à la liste de celles dont le socle parle ;
- `generer_page.py` et `gabarit.html` l'affichent dans « Pistes à suivre », si le texte est vérifié ;
- `generer_page.py` refuse une source émergente dont le nom n'est pas une option de `source_bruit`.

**`date_revision` ne bouge pas.** Cette date sert de frontière à la page : seuls les documents ajoutés après elle sont affichés dans « Retenus » et comptés comme nouveaux. La déplacer au 08/12/2026 aurait retiré de la page 31 des 37 favoris affichés (ceux ajoutés début décembre), qui n'ont pas encore été intégrés au socle. Elle est donc réservée aux révisions d'ensemble ; un ajout ponctuel incrémente `version` et met à jour le nouveau champ `date_modification`.

**Essai (0,22 $, rien d'écrit dans Notion).** L'étude sur les pompes à chaleur passe de `Sujet absent du socle` à `Confirme`, ce qui est attendu puisque le socle s'appuie sur elle. Les autres verdicts ne changent pas ; `Coeur diagBruit` retrouve toujours 6 favoris sur 6.

**Pour ajouter une autre source au socle :** une entrée dans `sources_emergentes`, sa référence dans `references`, la citation vérifiée dans le document, `version` incrémentée, le tout par commit.

## Décision 4 — Colonne `piste_actualite`, case manuelle

Case à cocher, jamais écrite par le script. Affichée dans la section « Retenus » de la page. Ajoutée avec `verdict` et `pertinence` par une nouvelle migration `creer_base_notion --ajouter-artefact <data_source_id>`, sur le modèle de `--ajouter-qualification`.

**Pourquoi :** même principe que `favori` : la décision revient au responsable du projet.

## Validation du lot 2, avant de réactiver le cron

*Ajoutée le 05/12/2026.*

- Rejouer l'extraction sur les **56 fiches du run de contrôle** avec `analyse_relecture/tester_qualification.py`, adapté aux deux nouveaux champs. Rien n'est écrit dans Notion.
- **Payant** : `--estimer` d'abord (gratuit), puis lancement complet après accord. L'ordre de grandeur est d'environ 1 $ (1 à 2 centimes par fiche).
- **Critère** (« rappel avant précision ») : `Coeur diagBruit` doit retrouver **au moins 27 des 30 favoris** (90 %), même s'il retient aussi des non-favoris. On mesure en même temps ce que donnerait « Haute seulement si `Coeur diagBruit` » (Décision 3 bis).
- `verdict` ne se mesure pas contre les favoris : il se relit sur quelques fiches.

**Premier test (05/12/2026, 57 fiches dont la fiche ajoutée à la main le 04/12, 31 favoris, 1,46 $)** :
- `Coeur diagBruit` : 25 fiches dont 20 favoris (80 %), mais seulement **20 favoris sur 30 retrouvés (67 %)** — critère non atteint ;
- simulation « Haute seulement si `Coeur diagBruit` » : 13 fiches dont 12 favoris (92 %) ;
- `verdict` : `Confirme` 12 fiches (83 % de favoris), `Nuance` 21 (67 %), `Sujet absent du socle` 20 (25 %), `Contredit` 0 ;
- **coût par fiche doublé** : ~0,025 $ au lieu de ~0,012 $, probablement par la réflexion (thinking) que demande le jugement par rapport au socle. Un run normal coûtera environ deux fois plus par fiche (voir #257).

Les 11 favoris manqués : 6 par des consignes trop strictes (4 sur un bruit environnemental non précisé classé hors périmètre, 1 expérience en laboratoire chez l'humain classée « mécanisme », 1 effet propre du bruit isolé classé « parmi d'autres expositions »), 2 études de mécanisme (dont une qui combine UK Biobank et la souris), 2 réellement hors périmètre (bruit hospitalier, revue de l'exposome), et 1 fiche écartée par la règle des populations non européennes.

**Corrections** : `Mecanisme ou etude animale` fusionné dans `Coeur diagBruit` (décision de Martin), consignes élargies au bruit environnemental non précisé et aux études qui isolent l'effet du bruit, en cas de doute `Coeur diagBruit`. Les 31 fiches non classées `Coeur diagBruit` sont rejouées (`--rejouer hors-coeur`). Limite à garder en tête : les nouveaux exemples du prompt s'inspirent des fiches manquées, les tests suivants sont donc probablement optimistes.

**Deuxième test (31 fiches rejouées, 0,84 $)** : 28 favoris sur 30 retrouvés (93 %), mais `Coeur diagBruit` regroupe 47 fiches sur 54 (60 % de favoris) : la colonne ne trie presque plus. Sur les 19 non-favoris au cœur, 5 sont des études de mécanisme (conforme à la décision), 5 sont au cœur du sujet mais écartées pour d'autres raisons (qualité, sujet trop pointu), et **9 sont des fuites** (audition, voix, paysages sonores, infrasons, mobilités, revues multi-expositions), dues à la consigne « en cas de doute, Coeur diagBruit », qui l'emportait sur les règles explicites. Sans ces fuites, le plafond est de 38 fiches et 74 % de favoris.

**Troisième test (47 fiches du cœur rejouées, 1,21 $)**, après retrait de la consigne « en cas de doute » et précision des cas hors périmètre (audition, voix, paysages sonores, mobilités) et multi-expositions :

| | 1er test | 2e test | **3e test** |
|---|---|---|---|
| Fiches `Coeur diagBruit` | 25 | 47 | **41** |
| Part de favoris parmi elles | 80 % | 60 % | **68 %** |
| Favoris retrouvés | 20 / 30 | 28 / 30 | **28 / 30 (93 %)** |

6 fuites sur 9 corrigées, sans perte de favori. Les deux favoris hors cœur (bruit hospitalier, revue de l'exposome) sont réellement hors périmètre. `verdict` : `Confirme` 76 % de favoris, `Nuance` 68 %, `Sujet absent du socle` 20 %, `Contredit` 0. Coût total des tests : 3,51 $.

**Conclusions (validées par Martin le 05/12/2026)** :
1. **Critère atteint, réglage arrêté** : itérer encore sur les mêmes 57 fiches serait du sur-ajustement ; le premier run réel, sur des fiches neuves, jugera.
2. **`priorite` inchangée** : la règle « Haute seulement si `Coeur diagBruit` » donnerait 24 fiches à 75 % de favoris contre 28 à 68 %, au prix d'un favori descendu en « A examiner ». Gain jugé trop faible face à la complexité ajoutée ; un tri ou un filtre sur `pertinence` dans la vue Notion suffit.
3. **Coût d'un run doublé** (~0,026 $ par fiche contre ~0,012 $), à reprendre avec #257 (effort réduit ou extraction sans réflexion).

## Décision 5 — Rythme de 15 jours : semaine ISO paire, et plus de déclencheur `push`

*Lot 3 réalisé : déclencheur `push` retiré le 03/12/2026, parité de semaine codée le
04/12/2026 dans `.github/workflows/veille-bruit-sante.yml` (étape « Semaine ISO
paire ? »). La génération de la page chaque semaine viendra avec le lot 4.*

- Le cron reste hebdomadaire (`17 6 * * 1`, décalé hors de l'heure ronde le 07/12/2026, doublé de deux rendez-vous de secours le 14/12/2026, Décision 8) : GitHub ne sait pas planifier « tous les 15 jours ».
- Une étape du workflow calcule le numéro de semaine ISO (`date +%V`) ; `main.py` ne tourne que **les semaines paires**. Un lancement manuel (`workflow_dispatch`) tourne toujours. *(Modifié le 05/12/2026, lot 5 : un lancement manuel ne lance la veille que si la case « veille » est cochée ; par défaut, il ne publie que la page.)*
- La génération de la page (Décision 6), gratuite, tourne **chaque semaine**, pour que les « Retenus » cochés entre deux runs apparaissent sans attendre.
- Le déclencheur `push` sur `main` est **retiré**.

**Pourquoi :** la parité de semaine est déterministe et ne demande aucun état (le projet n'a pas d'état local entre deux runs). L'autre piste, « ne rien faire si le dernier run date de moins de 14 jours » d'après `date_ajout` dans Notion, échoue quand un run ne trouve rien : la date n'avance pas et le run repartirait la semaine suivante. Les années à 53 semaines donnent une fois un écart de 3 semaines (semaine 53 impaire, puis semaine 1 impaire) : sans conséquence, la date de départ du run est calculée depuis Notion, aucune période n'est perdue. Le déclencheur `push` servait à la mise au point (`etape-4-conception-technique.md`, Décision 1) ; une fois la veille sur `main`, il lancerait un run payant à chaque fusion — c'est le point laissé ouvert dans la feuille de route.

## Décision 6 — Script de génération de la page

Module `etape5_artefact/generer_page.py`, lancé par `python -m etape5_artefact.generer_page` :
1. lit le socle ; **refuse de générer** si `statut` vaut `brouillon` (règle du socle : rien n'est publié tant qu'il n'est pas validé) ;
2. vérifie la concordance des options `domaine_sante` (Décision 1) ;
3. lit la base Notion (lecture seule) : fiches `favori` pour « Retenus », comptes par effet des documents ajoutés depuis `date_revision` (dont nombre de « Contredit » et « Sujet absent du socle ») ;
4. remplit un gabarit HTML (`etape5_artefact/gabarit.html`, avec **Jinja2**, seule dépendance ajoutée) et écrit `site/index.html` (dossier ignoré par Git) ;
5. la page contient `<meta name="robots" content="noindex">`, la date de la dernière récupération et celle de la prochaine, la mention « synthèse de veille, pas une expertise sanitaire » ; chaque document renvoie vers sa fiche Notion.

Ce que la page affiche (repris du cadrage) : encadré « À ne pas confondre » en tête, chiffres européens mis en avant, un bloc par effet (niveau de preuve, en bref, chiffres `mise_en_avant`, détail repliable, références, nombre de nouveautés), pistes émergentes, glossaire, puis « Retenus ». Le **regard transversal « Enfants »** (validé dans le cadrage le 02/10/2026) est **reporté à la version 2** de la page (décision du 17/11/2026, suivi dans `FEUILLE_DE_ROUTE.md`) : il s'appuiera sur l'option `Enfant`. Les chiffres dont `verification` vaut `a_faire` ne sont **pas affichés** (aujourd'hui : un seul appui de l'encadré auditif).

**Pourquoi :** une page statique se publie sans serveur, gratuitement, et Jinja2 sépare la mise en page (HTML) de la logique (Python), ce qui la rend plus facile à relire et à retoucher qu'un HTML construit par concaténation de chaînes. Aucun appel LLM : tout le texte vient du socle validé ou des fiches relues.

**Lot 4 réalisé le 05/12/2026 (carte #252).** Précisions apportées en le codant, validées par Martin :
- **« Retenus » = favoris ajoutés depuis `date_revision`** du socle, pistes d'actualité en tête, puis du plus récent au plus ancien (31 fiches au 05/12, contre 88 favoris en tout). Les favoris plus anciens ont servi à rédiger le socle, qui les résume déjà ; une page qui sert à proposer des actualités n'a pas à les relister.
- **Liens** : chaque document retenu renvoie vers l'étude (`doi_url`), plus un lien discret « Fiche Notion (équipe) ». Conséquence acceptée : le titre et l'identifiant des pages Notion sont publics (la fiche ne s'ouvre que pour les membres de l'espace).
- **Comptes de nouveautés** : fiches ajoutées depuis `date_revision`, `pertinence` = `Coeur diagBruit`, **ou** retenues par l'utilisateur (`favori`, `ajout_manuel`). Sans ce filtre, une étude sur les éoliennes gonflerait le compte « Gêne » ; le choix de l'utilisateur couvre les fiches antérieures au lot 2, sans `pertinence` (run de contrôle). Une fiche à plusieurs étiquettes compte dans chaque effet.
- **Jamais publiés** : `points_de_vigilance`, `attention`, `note`, `citation` et les alias du socle (consignes de rédaction internes). Publiés en plus de la liste ci-dessus : le tableau des valeurs guides OMS 2018 (indicateurs de diagBruit), la légende des niveaux de preuve.
- **`mise_en_avant` obligatoire** sur chaque chiffre du socle, sinon la génération s'arrête : une valeur par défaut « mis en avant » affichait en gras le +7 % aérien que le socle juge fragile. Les quatre chiffres qui n'en avaient pas l'ont reçu (marques d'affichage seules, socle toujours en v1.1).
- **Dates** : dernière récupération = `date_ajout` la plus récente hors ajouts manuels (règle de `main.py`) ; prochaine = prochain lundi de semaine ISO paire, strictement après le jour de génération (règle du workflow, Décision 5).
- **Hors lot 4** : l'appel du script dans le workflow et le déploiement sur Pages relèvent du lot 5 (Décision 7, carte #253).
- Constat : les textes de l'extraction (`resume`, `resultat_cle`) sont écrits sans accents, ce qui se voit sur la page publique ; correction proposée dans une carte à part.

## Décision 7 — Publication sur GitHub Pages du fork (actions manuelles)

*Mise à jour du 04/12/2026 : la veille a quitté le fork pour le dépôt personnel
`nantodevison/diagBruit-martin`, qui n'est pas un fork. Les actions ci-dessous s'y
appliquent ; l'adresse de la page devient `nantodevison.github.io/diagBruit-martin`.
Pas de fusion à faire (le code y est déjà sur `master`), et les tâches planifiées ne sont
pas désactivées par défaut : le workflow de la veille y est désactivé à la main jusqu'au
lot 2 (#250).*

Dans le workflow, après la génération : `actions/upload-pages-artifact` puis `actions/deploy-pages` (permissions `pages: write`, `id-token: write`). À faire à la main, une fois, sur `nantodevison/diagbruit.beta.gouv.fr` :
- fusionner la branche dans `main` du fork ;
- enregistrer les 3 secrets (ANTHROPIC_API_KEY, NOTION_API_KEY, NOTION_DATABASE_ID) ;
- activer les tâches planifiées (onglet Actions, désactivées par défaut sur un fork) ;
- Settings > Pages > Source : « GitHub Actions ».

**Pourquoi :** déjà décidé dans le cadrage (« Support », 30/09/2026) ; seule la mécanique est précisée ici.

**Lot 5 réalisé le 05/12/2026 (carte #253).** Sur `diagBruit-martin`, les secrets étaient déjà recréés (04/12) et le workflow actif ; il ne restait que le workflow et l'activation de Pages. Choix faits :
- **Deux jobs** : `veille` (veille les semaines paires, puis génération de la page chaque semaine, puis `upload-pages-artifact@v5`) et `deploiement` (`deploy-pages@v5`, environnement `github-pages`). Seul `deploiement` reçoit `pages: write` et `id-token: write` ; le reste du workflow n'a que `contents: read`.
- **Lancement manuel = page seule par défaut** (case « veille » à cocher pour le run payant) : on peut tester la publication sans payer, et un clic distrait ne coûte rien.
- **Si la veille échoue**, la page n'est pas régénérée : la version précédente reste en ligne, et l'échec se voit dans l'e-mail de GitHub.
- **Identifiant Notion dans les journaux** : la bibliothèque `notion_client` journalisait l'identifiant de la base (« Could not find database with ID… ») lors de la résolution data source / base, sans qu'il soit masqué (réécrit avec des tirets). Les journaux d'un dépôt public étant publics, `notion_utils.resoudre_data_source_id` essaie désormais le data source d'abord, coupe cet avertissement, et ses propres messages d'erreur ne citent plus l'identifiant. Aucun run n'avait encore eu lieu sur ce dépôt : rien n'a fuité.
- **Activation de Pages** (Settings > Pages > Source « GitHub Actions ») : faite à la main par Martin.
- **06/12/2026 — actions à jour et épinglées** : `checkout` v7 et `setup-python` v7 (Node 24, Node 20 n'étant plus maintenu) ; les quatre actions sont épinglées sur l'empreinte (SHA) de leur version, et `.github/dependabot.yml` propose les mises à jour une fois par mois, en une seule PR. `checkout` ne conserve plus le jeton GitHub (`persist-credentials: false`). **Pourquoi :** le workflow manipule les clés Anthropic et Notion ; une étiquette de version (`@v7`) peut être déplacée vers un autre code si le compte de l'éditeur est compromis (cas réel : `tj-actions/changed-files`, 2025), pas une empreinte.

## Décision 8 — Déclenchement fiabilisé : trois rendez-vous et un signal à healthchecks.io

*Conçue et validée par Martin le 14/12/2026.*

**Constat.** Le cron de GitHub ne garantit rien, et un run abandonné ne laisse aucune trace
(GitHub prévient d'un échec, jamais d'une absence) : lundi 07/12/2026 (6 h pile) et lundi
14/12/2026 (6 h 17), aucun run n'est parti ; un essai du 07/12 est parti avec 12 h de retard.

**Décision.**
- **Trois rendez-vous par semaine**, hors de l'heure ronde : lundi 6 h 17, lundi 13 h 47,
  mardi 6 h 41 (UTC), tous dans la même semaine ISO : la règle des semaines paires
  (Décision 5) est inchangée.
- **Job `controle`** en tête (seul droit : `actions: read`). Pour un run planifié, il cherche
  depuis le lundi 0 h UTC un run **réussi** qui est soit planifié (`event == schedule`), soit
  un lancement manuel « veille + page » ; s'il en trouve un, `veille` et `deploiement` sont
  sautés. Un lancement manuel n'est jamais bloqué.
- **Nom de run** (`run-name`) : `Run planifié`, `Lancement manuel : veille + page` ou
  `Lancement manuel : page seule`. Un run planifié est reconnu par son déclencheur et non par
  son nom, ce qui couvre aussi les runs antérieurs à ce changement.
- **Job `signal`** en fin de run, même après un échec (`always()`), seulement pour un run qui
  a travaillé (planifié non sauté, ou manuel avec la veille) : `curl` vers l'adresse de
  healthchecks.io si `deploiement` a réussi, vers `<adresse>/fail` sinon. Adresse dans le
  secret `HEALTHCHECK_URL` ; s'il manque, un avertissement est affiché et rien n'est envoyé.
- **Réglage du check healthchecks.io** : planning cron `17 6 * * 1`, fuseau UTC, tolérance
  2 jours. Courriel si rien n'est arrivé le mercredi 6 h 17 UTC, ou dès un `/fail`.

**Pourquoi :**
- *Seul un succès compte*, pour que le rendez-vous suivant réessaie : la panne la plus
  probable (une API illisible) est passagère, et le « tout ou rien » (Décision 13 de
  l'étape 2) annule alors le run avant l'extraction payante. Risque accepté : un échec
  *après* l'extraction ferait payer deux fois (1 à 2 $), signalé par `/fail`.
- *Un lancement manuel « page seule » ne compte pas* : un test gratuit ne doit pas empêcher
  la veille d'une semaine paire.
- *Aucune action tierce ajoutée* (seulement `gh` et `curl`, présents sur la machine de
  GitHub) : cohérent avec l'épinglage des actions (Décision 7, 06/12/2026).
- *Limites* : si les trois rendez-vous sont abandonnés, la veille ne tourne pas d'elle-même
  (le courriel du mercredi invite à la lancer à la main) ; le signal dit que le run a
  abouti, pas que son contenu est bon.

**Tests** : la recherche du job `controle` a été rejouée sur l'historique réel le 14/12/2026
(semaine du 07/12 : le run planifié du 08/12 est trouvé ; semaine du 14/12 : rien, le
lancement manuel « page seule » du soir n'est pas compté). Premier fonctionnement réel
attendu le lundi 21/12/2026.

## Arbitrages de la validation (17/11/2026)

1. **Options** : noms sans accents validés ; `Apprentissages enfant` et `Enfant` fusionnés en une seule option `Enfant` (thème enfants).
2. **`General`** retenu pour les documents d'ensemble.
3. **`Enfant`** reste une option de `domaine_sante`, pas une colonne séparée.
4. **Déclencheur `push`** retiré.
5. **Jinja2** retenu.
6. **Regard « Enfants »** reporté à la version 2 de la page.

## Arbitrages de la révision du lot 2 (05/12/2026)

1. **Deux colonnes LLM** : `verdict` (rapport au socle, pour la page et la révision du socle) et `pertinence` (périmètre, pour le tri).
2. **`pertinence` ne parle que du périmètre**, en trois valeurs après le premier test (les études de mécanisme sont au cœur) ; l'effet reste dans `domaine_sante`.
3. **Périmètre évolutif** : une constante unique et une procédure en quatre gestes. Premier candidat : la musique amplifiée, côté riverains, dans une tâche à part.
4. **Les favoris alimentent le socle** ; `verdict` signale les candidats à sa révision.
5. **`priorite` = Haute réservée à `Coeur diagBruit`** : écartée après la mesure (gain trop faible), `priorite` inchangée.
6. **Les études de mécanisme sont au cœur de diagBruit**, y compris chez l'animal ou en revue : elles expliquent comment le bruit agit.
