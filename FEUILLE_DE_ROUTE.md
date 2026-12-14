# Feuille de route — atelier diagBruit

<!--
Feuille de route de l'atelier (déclarée dans le CLAUDE.md racine).
Tâches ouvertes : kanban Grist (projet diagBruit), recopié ci-dessous par
taches.py — EPIC 37 « Veille-Santé » (veille-bruit-sante/), EPIC 44
« Urbanisme-PLU » (poc-urbanisme-plu/, tâches préfixées « PLU : »).
Puis un chapitre par fonctionnalité : historique de ce qui est fait et
décisions. Gardez-le court.
-->

<!-- début kanban : section régénérée par taches.py, ne pas modifier à la main -->
## Kanban (Grist)
_Projet « diagBruit » — EPIC 37 « Veille-Santé », EPIC 44 « Urbanisme-PLU » — lu le 2026-12-14 22:51_

### 🖐️ À faire
- [ ] #285 PLU : question à l'équipe de dev sur la séparation des géométries Box préprod/prod, et chargement du 067 en préprod pour l'ATIP (Haute, EPIC « Urbanisme-PLU »)
- [ ] #286 PLU : après les retours de l'ATIP, envoi et publication en prod, liens Legifrance (Haute, EPIC « Urbanisme-PLU »)
- [ ] #287 PLU : proposition automatique des slugs et contrôle dès la saisie (maillon faible) (Haute, EPIC « Urbanisme-PLU »)
- [ ] #257 Coût : tester effort low ou extraction sans thinking (Moyenne, EPIC « Veille-Santé »)
- [ ] #259 Repérer les reprises d'études déjà connues (Moyenne, EPIC « Veille-Santé »)
- [ ] #283 Évaluer le rattrapage 2016-2026 non couvert par le premier run (Moyenne, EPIC « Veille-Santé »)
- [ ] #288 PLU : étape 7, refuser le dépôt Box d'un fichier géométrie déjà présent (Moyenne, EPIC « Urbanisme-PLU »)
- [ ] #290 PLU : mesurer les sous-secteurs oubliés par zone_urba_auto, corriger g308 (Moyenne, EPIC « Urbanisme-PLU »)
- [ ] #298 Fiches vides (titre seul) : les signaler ou ne pas les extraire (Moyenne, EPIC « Veille-Santé »)
- [ ] #301 Extraction : rédiger resume et resultat_cle avec les accents (Moyenne, EPIC « Veille-Santé »)
- [ ] #323 Remplir pertinence et verdict sur les fiches antérieures au 08/12 (160, dont 88 favoris) (Moyenne, EPIC « Veille-Santé »)
- [ ] #255 Artefact v2 : regard transversal Enfants (Basse, EPIC « Veille-Santé »)
- [ ] #256 Diagnostiquer les 2 échecs d'extraction sur des pages Inserm (Basse, EPIC « Veille-Santé »)
- [ ] #258 Canal web : un contexte propre à chaque source (Basse, EPIC « Veille-Santé »)
- [ ] #261 Comparer favoris et non-favoris pour affiner le PROMPT_SYSTEME (Basse, EPIC « Veille-Santé »)
- [ ] #262 regenerer_resumes --estimer écrit ajout_manuel dans Notion (Basse, EPIC « Veille-Santé »)
- [ ] #289 PLU : vérifier l'occurrence 2_67239 (PADD, « axes routiers ») (Basse, EPIC « Urbanisme-PLU »)
- [ ] #291 PLU : documenter le décalage de la couche texte des PDF « modèle » (Basse, EPIC « Urbanisme-PLU »)
- [ ] #292 PLU : relire les titres et messages fixes (vocabulaire juridique) (Basse, EPIC « Urbanisme-PLU »)
- [ ] #322 Nettoyer les anciennes étiquettes de source_bruit dans Notion (39 options libres) (Basse, EPIC « Veille-Santé »)

### ♻️ En cours
- [ ] #353 Veille : fiabiliser le déclenchement planifié (crons de secours + healthchecks.io) (Haute, EPIC « Veille-Santé »)

### ✅ Fait
- [x] #250 Artefact lot 2 : colonnes verdict et piste_actualite (Haute, EPIC « Veille-Santé »)
- [x] #252 Artefact lot 4 : script de génération de la page HTML (Jinja2) (Haute, EPIC « Veille-Santé »)
- [x] #253 Artefact lot 5 : publication sur GitHub Pages de diagBruit-martin (Haute, EPIC « Veille-Santé »)
- [x] #254 Run de contrôle de la veille de bout en bout (Haute, EPIC « Veille-Santé »)
- [x] #263 Corriger la recherche API (requêtes, pagination, clé OpenAlex) avant le run de contrôle (Haute, EPIC « Veille-Santé »)
- [x] #293 Relire les 76 fiches du run de contrôle (Haute, EPIC « Veille-Santé »)
- [x] #314 Recherche API : expliquer le zéro résultat brut sur une fenêtre courte (run du 07/12) (Haute, EPIC « Veille-Santé »)
- [x] #315 Recherche API : ne pas avancer la date de départ quand une API est en panne (Haute, EPIC « Veille-Santé »)
- [x] #321 Périmètre de la veille : éoliennes, pompes à chaleur, motos (Haute, EPIC « Veille-Santé »)
- [x] #251 Artefact lot 3 : run à 15 jours et retrait du déclencheur push (Moyenne, EPIC « Veille-Santé »)
- [x] #260 Vérifier l'écart date d'ajout Notion / date de publication OpenAlex (Moyenne, EPIC « Veille-Santé »)
- [x] #282 Dédoublonner avant l'extraction (économie) (Moyenne, EPIC « Veille-Santé »)

<!-- fin kanban -->

## Veille bruit-santé (`veille-bruit-sante/`)

### Où on en est (08/12/2026)
- La page de synthèse est publiée chaque lundi sur
  https://nantodevison.github.io/diagBruit-martin/ (non référencée). Le cron tourne
  (lundi 6 h 17 UTC), mais GitHub ne garantit pas l'heure : 12 h de retard constatées.
- Recherche corrigée (#314, #315) : la veille lit ce qui **entre** dans les API depuis son
  dernier passage, et s'annule si une API est illisible. 19 fiches créées le 08/12
  (2 du run, 17 d'un rattrapage ponctuel), relues : 6 favoris.
- Périmètre élargi (#321) à l'éolien, aux pompes à chaleur et aux motos ; recherche par
  paires « source ET bruit » ; socle 1.2 avec la rubrique « sources émergentes ».
- Lot 2 clos (#250) : `pertinence` retrouve 6 favoris sur 6 ; `verdict` suit des règles
  ordonnées, et sa stabilité se mesure (8 fiches sur 10 identiques à consigne identique).
- Appels LLM du 08/12 (run, rattrapage, essais) : environ 2,1 $.

### Prochaines étapes
1. **Lundi 14/12 — page seule** (gratuit) : vérifier que l'encart « Pompes à chaleur » et
   les 6 nouveaux favoris apparaissent.
2. **Lundi 21/12 — premier run payant** avec le nouveau périmètre, la nouvelle recherche
   et le socle 1.2 : relire `pertinence` et `verdict` sur les fiches neuves. L'annulation
   « tout ou rien » n'a encore été vue qu'en local, jamais sur GitHub Actions.
3. **#323** : `pertinence` et `verdict` sont vides sur les 160 fiches d'avant le 08/12,
   dont 88 favoris affichés sur la page.
4. **#301** : accents dans `resume` et `resultat_cle` (visible sur la page publique).

En parallèle, selon le temps : #283 (rattrapage 2016-2026, avec une option ciblée sur les
trois nouvelles sources, environ 6 $), #257 (coût de l'extraction), #298 (fiches vides),
#322 (anciennes étiquettes de `source_bruit`), #258 (place du canal web, donc de la
littérature grise). #299 (musique amplifiée) attend la décision de l'équipe.

### Historique (fait)
<!-- Les tâches ouvertes sont suivies dans Grist (kanban ci-dessus) depuis le 18/11/2026. -->

#### Fiabilisation du pipeline et passage dans l'atelier
- 18/11–03/12 — Recherche API corrigée (#263) : requêtes resserrées, pagination
  jusqu'à un plafond, clé OpenAlex, résumés Europe PMC transmis à l'extraction.
- 03/12 — Run de contrôle (#254) depuis le 26/08 : 6,35 $, 76 fiches du canal API
  (dont 35 Haute) ; 172 fiches vides du canal web mises à la corbeille, canal désactivé.
- 04/12 — Doublons écartés avant l'extraction payante (#282) ; run une semaine ISO
  sur deux et plus de déclenchement par push (#251) ; progression journalisée.
- 04/12 — Import dans `diagBruit-martin` avec l'historique (PR #4), secrets recréés ;
  nettoyage du fork : secrets de la veille supprimés, branches et worktree locaux
  retirés, `main` local du clone de l'équipe recalé sur `upstream/main`.
- 07–08/12 — Premier run planifié jamais lancé à 6 h UTC : cron déplacé à 6 h 17, essai
  ponctuel parti avec 12 h de retard. Zéro résultat des API expliqué (#314, #260) : la
  recherche filtrait sur la date de publication, alors que 30 à 40 % des études sont
  indexées plus de 15 jours après. Fenêtre déplacée sur la date d'entrée dans l'API ;
  rattrapage des études perdues (17 fiches, 0,57 $). Run annulé si une API est illisible
  (#315). Clé OpenAlex masquée dans les messages d'erreur.
- 08/12 — Périmètre élargi (#321) après la relecture des 19 fiches : sources `Eolien` et
  `Pompes a chaleur`, motos nommées dans `Routier`, options créées dans Notion. Recherche
  par paires « source ET bruit » : sur l'éolien, 162 études attrapées sur 210 depuis 2016,
  au lieu de 101.

#### Artefact de synthèse (étape 5)
- 08/12 — Lot 2 clos (#250) : le résumé du socle transmis au modèle dit ce que l'on sait
  source par source, la consigne de `verdict` s'applique dans l'ordre, et
  `tester_qualification` mesure la stabilité. Socle 1.2 : rubrique `sources_emergentes`
  (pompes à chaleur, d'après une revue systématique de 2026), affichée dans « Pistes à
  suivre ».
- 05–06/12 — Lot 4 (#252) : `etape5_artefact/generer_page.py` + gabarit Jinja2, lecture
  seule de Notion ; 31 « Retenus », 31 nouveautés. Lot 5 (#253) : workflow à deux jobs,
  Pages activé, identifiant Notion retiré des journaux, actions Node 24 épinglées par
  SHA avec Dependabot.
- 05/12 — Relecture des fiches du run de contrôle (#293) : 30 favoris sur 56 restantes,
  20 fiches vides supprimées. Lot 2 (#250) : `pertinence` (3 valeurs) et `verdict`
  ajoutés à l'extraction, périmètre en une constante (`perimetre.py`), résumé du socle
  généré depuis le YAML ; trois tests sur 57 fiches (3,51 $) → `Coeur diagBruit`
  retrouve 28 favoris sur 30, avec 68 % de favoris ; migration Notion, cron réactivé.
- 30/09 — Cadrage → `docs/etape-5-artefact-synthese-diagbruit.md` ; support
  hybride (vue Notion « À trier » + page HTML publique sur GitHub Pages du fork).
- 30/09–02/10 — Socle « état des connaissances » rédigé puis validé (v1.0) →
  `veille-bruit-sante/socle/etat-connaissances.yaml` : 6 effets, encadré
  auditif, 2 pistes émergentes ; 27 chiffres vérifiés dans leur source.
  Revues OMS gêne et cognition ajoutées à la base Notion.
- 17/11 — Socle v1.1 : chiffre « ×3 à ×5 » de la revue OMS gêne vérifié (avion
  seulement ; c'est la cote d'être fortement gêné qui est multipliée). Fiche
  OMS cognition : `sens_conclusion` → « Effet demontre ».
- 17/11 — Conception technique validée →
  `veille-bruit-sante/docs/etape-5-conception-technique.md` (7 décisions, 5 lots).
- 17/11 — Lot 1, nettoyage de `domaine_sante` : 97 fiches modifiées, schéma
  Notion réduit de 112 à 10 options, `OPTIONS_DOMAINE_SANTE` et `PROMPT_SYSTEME`
  alignés sur le socle ; sauvegarde des anciennes étiquettes dans
  `analyse_relecture/export/etudes_2026-11-17_avant_nettoyage.csv`.

#### Veille et analyse de la relecture manuelle
- 24/09 — `veille-bruit-sante/CLAUDE.md` créé. Export de la base, comparaison
  favoris / non-favoris → `analyse_relecture/analyse-2026-09-24.md`.
- 24–25/09 — Qualification (type_document, sens_conclusion, elements_probants,
  reprise_de, nouveaute) puis `priorite` à 3 niveaux à la place de
  `candidat_favori` : Haute = 81 % de favoris, Haute + A examiner = 93 % des
  favoris retrouvés. Rien n'est plus écarté silencieusement (`a_verifier`).
- 25/09 — Qualification des 102 fiches existantes ; régénération des résumés
  à partir du texte intégral pour les 29 fiches avec fichier (7,46 $).
- 25/09 — Schéma du workflow → `veille-bruit-sante/docs/workflow-veille.md`.
- 29/09 — Case `ajout_manuel` cochée automatiquement, ignorée pour la date de
  départ du run.

### Décisions récentes
<!-- Une ligne par décision : date — décision — raison en quelques mots -->
- 2026-09-24 — Créer un CLAUDE.md dédié à la veille — le README et les docs
  existent, mais aucune consigne de travail n'est chargée automatiquement
  dans ce dossier.
- 2026-09-24 — Produire un artefact de synthèse en plus de la base Notion —
  revient sur le choix du cadrage (« pas de digest séparé ») : l'objectif
  inclut désormais de faciliter la compréhension des articles.
- 2026-09-24 — Le texte intégral (colonne `fichier`) sert à régénérer le
  résumé de la fiche Notion — la fiche reste la source unique, l'artefact de
  synthèse en profite automatiquement.
- 2026-09-24 — Critères d'un favori : conclusion claire (effet démontré ou
  infirmé), source fiable et reconnue, explications qui étayent — issus de
  la relecture manuelle de la base.
- 2026-09-24 — Textes de référence anciens conservés, mais distingués des
  nouveautés — ce sont des jalons qui contextualisent les nouveaux documents.
- 2026-09-24 — Article et communiqué qui le relaie : on garde les deux —
  pas de préférence, le lien entre les deux reste à établir.
- 2026-09-25 — Rappel avant précision : mieux vaut plus de documents à trier
  à la main que manquer silencieusement un favori potentiel.
- 2026-09-25 — Tous les types de documents (communiqués, revues narratives…)
  peuvent devenir candidats — plusieurs favoris manuels en font partie.
- 2026-09-25 — Priorité à 3 niveaux comme nouvel attribut automatique,
  distinct de la case `favori` — la priorité informe, la case traduit le
  choix de l'utilisateur. `candidat_favori` est retiré, devenu redondant.
- 2026-09-25 — Ne rien écarter silencieusement — conséquence directe du
  choix « rappel avant précision ».
- 2026-09-30 — Artefact en deux visions (état des connaissances fondé sur
  un socle validé ; sorties récentes « À trier » / « Retenus ») — deux
  usages et deux publics : le tri par le mainteneur, les actualités pour l'équipe.
- 2026-09-30 — Rythme de 15 jours, lundi 8 h (Paris), pour la veille comme
  pour l'artefact — fréquence jugée suffisante, coût réduit.
- 2026-09-30 — Support hybride : « À trier » en vue Notion, état des
  connaissances + « Retenus » en page HTML publique sur GitHub Pages du
  fork — rendu visuel pour le contenu validé, rien de non relu en public.
  *(Lieu remplacé le 04/12 : Pages de `diagBruit-martin`, voir plus bas.)*
- 2026-09-30 — La veille tourne sur le fork, pas sur le dépôt `betagouv` —
  secrets, planification et Pages au même endroit, sans droits d'organisation.
  *(Remplacé le 04/12 : la veille tourne dans `diagBruit-martin`.)*
- 2026-09-30 — Le socle décrit les effets sur la santé, pas les moyens d'y
  remédier — le contenu reste factuel ; les recommandations d'action (isolation,
  aménagement) n'y ont pas leur place.
- 2026-09-30 — Chiffres du socle vérifiés par script (téléchargement + recherche
  de texte, sans LLM), citation exacte conservée — une extraction LLM ne suffit
  pas : « 112 à 150 millions d'exposés » était introuvable dans le rapport AEE.
- 2026-10-02 — Les chiffres affichés concernent les gens (personnes touchées,
  hausse de risque) ; les chiffres de spécialiste (nombre d'études) restent
  internes — ton « compréhensible par un non-spécialiste ».
- 2026-10-02 — Effets auditifs en encadré « À ne pas confondre » plutôt qu'en
  effet du socle — effet le plus connu, mais rarement causé par le bruit des
  transports chez soi.
- 2026-10-02 — Grossesse retirée du socle, démence ajoutée en piste émergente —
  la seule source sur la grossesse mêle bruit professionnel et preuves très faibles.
- 2026-10-02 — Étude E3N (diabète) : chiffres du modèle principal (+8 % / +12 %),
  pas les +21 % de la fiche Notion — plus prudents, et ce sont ceux du résumé.
- 2026-11-17 — `domaine_sante` reprend la liste du socle, plus `General` pour les
  documents d'ensemble — la gêne manquait à l'ancienne liste fermée, et le
  script de la page doit compter les documents par effet.
- 2026-11-17 — Une seule option `Enfant` (apprentissages + public enfants) —
  plus simple à trier ; le compte du bloc « apprentissages » inclut donc les
  autres études chez l'enfant.
- 2026-11-17 — Retrait du déclencheur `push` du workflow — évite un run payant
  à chaque fusion ; le lancement manuel reste possible.
- 2026-11-17 — Regard « Enfants » reporté à la v2 de la page — publier plus tôt
  la lecture par effet.
- 2026-11-18 — Suivi des tâches dans Grist (projet diagBruit, EPIC 37) plutôt
  que dans ce fichier — kanban commun aux autres projets ; ce fichier garde
  l'historique et les décisions.
- 2026-11-18 — Corriger la recherche API avant tout run (carte #263) —
  requêtes trop larges (≈ 48 000 résultats sur 3 mois), 50 lus par API sans
  trace : un run maintenant marquerait la période depuis le 26/08 comme traitée.
- 2026-12-04 — Canal web désactivé (Décision 10 de l'étape 2) — au run de contrôle,
  70 % du coût d'extraction pour 172 fiches vides, mises à la corbeille Notion.
  Conséquence : la littérature grise (rapports OMS, ANSES, AEE…) n'est
  probablement plus captée ; place du canal web à arbitrer (#258).
- 2026-12-04 — Ordre retenu : relecture des 76 fiches du run de contrôle, lot 2
  (`verdict`, #250), activation du cron, puis lots 4 et 5 — toutes les nouvelles
  fiches doivent porter un verdict.
- 2026-12-04 — Une seule feuille de route pour le dépôt (CLAUDE.md et
  FEUILLE_DE_ROUTE.md racine, EPICs 37 et 44) — la veille et le POC PLU sont
  sur `main` ; deux déclarations obligeaient à préciser `--claude` à chaque appel.
- 2026-12-04 — La veille et le POC PLU quittent le fork du dépôt de l'équipe pour
  l'atelier `diagBruit-martin` (historique conservé) — produire des POC montrables
  sans les processus de production de l'équipe (CI, déploiements) ni polluer leur
  dépôt ; le fork ne sert plus qu'aux contributions.
- 2026-12-05 — Nouvelle colonne `pertinence` (périmètre diagBruit) à côté du `verdict`
  (rapport au socle) — sur le run de contrôle, les colonnes de qualité ne séparaient
  plus les favoris (57 % en Haute) ; les fiches écartées l'étaient pour leur sujet.
- 2026-12-05 — Les études de mécanisme (y compris chez l'animal ou en revue) font
  partie du cœur de diagBruit — elles expliquent comment le bruit agit sur la santé.
- 2026-12-05 — Périmètre évolutif, défini à un seul endroit (`SOURCES_PERIMETRE`,
  Décision 3 ter) — diagBruit est mené de façon agile ; premier candidat : la
  musique amplifiée côté riverains, dans une tâche à part (#299).
- 2026-12-05 — Les favoris alimentent le socle ; un `verdict` Nuance, Contredit ou
  Sujet absent signale un candidat à sa révision.
- 2026-12-05 — `priorite` inchangée (règle « Haute si Coeur diagBruit » écartée) et
  réglage de `pertinence` arrêté après trois tests — gain trop faible, et itérer sur
  les mêmes fiches serait du sur-ajustement ; le premier run réel jugera.
- 2026-12-05 — « Retenus » limité aux favoris ajoutés depuis la révision du socle — les
  plus anciens ont servi à le rédiger ; la page sert à proposer des actualités.
- 2026-12-05 — Liens publiés : l'étude, plus un lien discret vers la fiche Notion —
  utile à l'équipe ; titre et identifiant des pages Notion deviennent publics (accepté).
- 2026-12-05 — `mise_en_avant` obligatoire sur chaque chiffre du socle — une valeur par
  défaut mettait en avant le +7 % aérien jugé fragile.
- 2026-12-06 — Lancement manuel du workflow = page seule par défaut — tester sans payer.
- 2026-12-06 — Actions épinglées par SHA, mises à jour par Dependabot (mensuel) — le
  workflow manipule les clés Anthropic et Notion ; une étiquette de version peut être
  déplacée, pas une empreinte.
- 2026-12-08 — Cron à 6 h 17 UTC, et rien ne doit dépendre de l'heure exacte du run —
  GitHub retarde ou abandonne les runs planifiés à l'heure ronde.
- 2026-12-08 — Fenêtre de recherche sur la date d'entrée dans les API, et non sur la date
  de publication (Décision 12 de l'étape 2) — sinon les études indexées tard sont perdues
  sans trace.
- 2026-12-08 — Tout ou rien : une API illisible annule le run avant l'extraction
  (Décision 13) — continuer avec une seule API ferait avancer la date de départ.
- 2026-12-08 — Éolien, pompes à chaleur et motos entrent dans `Coeur diagBruit`, sans
  valeur à part pour un « périmètre à venir » — l'équipe veut traiter ces sujets, et ce
  sont déjà des favoris.
- 2026-12-08 — Mots-clés de recherche par paires « source ET bruit » pour les sources du
  périmètre — une expression figée manque « noise from wind turbines ».
- 2026-12-08 — Socle : une source peut y entrer seule, par la rubrique
  `sources_emergentes` ; `date_revision` est réservée aux révisions d'ensemble et
  `date_modification` note les ajouts ponctuels — déplacer `date_revision` aurait retiré
  de la page 31 des 37 favoris affichés.
- 2026-12-14 — Trois rendez-vous cron par semaine (lundi 6 h 17, lundi 13 h 47, mardi 6 h 41
  UTC) avec un garde-fou « déjà fait cette semaine », et un signal à healthchecks.io (courriel
  en cas d'échec ou d'absence) — GitHub a abandonné sans trace les runs des lundis 07/12 et
  14/12 ; seul un succès compte, pour que le rendez-vous suivant réessaie (Décision 8 de
  l'étape 5).

## Urbanisme PLU (`poc-urbanisme-plu/`)

<!-- Repris de poc-urbanisme-plu/FEUILLE_DE_ROUTE.md le 2026-12-04 ; tâches ouvertes
     dans Grist (EPIC 44, #285 à #292). -->

### Historique (fait)
- 10/11 — Étape 7, 067 hors Eurométropole : envoyé (Strapi préprod en brouillon,
  Notion, Box). Après nettoyage du 2026-11-13 : 398 alertes cohérentes dans les
  trois bases (audit préprod : 0 doublon, 0 absent).
- 16/11 — Un seul fichier géométrie par run : envoyé (Box = 1 fichier de 398 zones,
  Notion = 398 pages recréées — ne pas restaurer les anciennes depuis la corbeille, Strapi
  préprod = 398 mises à jour). Dagster passe (Senhao, 2026-11-17) ; branche fusionnée.
- 17/11 — Étape 8, 067 hors Eurométropole : 398 alertes publiées en préprod
  (375 et 316 testées une à une, puis les 396 autres ; 396/396 identiques au brouillon ;
  audit : 0 brouillon seul, 0 doublon, 0 publié sans brouillon). Prêt pour l'ATIP.

### Plus tard / idées
- Renforcer l'étape 2 : un en-tête ou un article de zone (« Art. 2-UC », « au5 ») doit
  empêcher le classement en `administrative` (point 5 de docs/diagnostic-portee-administrative-067.md).
- Réinjecter les corrections humaines accumulées (message_*_corrige) comme exemples de
  recalibrage du prompt pour les prochains départements (reporté, voir
  docs/etape-5-conception-technique.md).
- Faire cascader une correction d'occurrence vers une régénération de synthèse, si le besoin se
  confirme à l'usage (reporté, même document).

### Décisions récentes
<!-- Une ligne par décision : date — décision — raison en quelques mots -->
- 2026-11-17 — Les 28 fichiers géométrie de l'Eurométropole (Box 398163261000) ne sont pas
  regroupés — ils sont déjà en base.
- 2026-11-17 — Idée d'envois limités à l'étape 7 (`--ids`) abandonnée : depuis le fichier
  géométrie unique par run, un envoi partiel remplacerait sur Box le fichier complet par un
  fichier réduit. (L'option `--ids` de l'étape 8, qui ne touche pas Box, reste valable.)
- 2026-11-17 — Dagster ne suit pas les évolutions des fichiers Box : il est relancé à la main.
  Toute relance de l'étape 7 qui change les géométries doit donc être signalée à l'équipe de
  dev pour relancer Dagster.
- 2026-11-17 — Étape 8 : publication par PUT ?status=published à corps vide validée (version
  publiée identique au brouillon, front conforme sur 316 Hœrdt). Alerte de test à choisir près
  d'une grande route — le front n'affiche pas le PLU sans score de bruit (suivi par les devs).
- 2026-11-16 — Un seul .geojson par run (etape7_{dept}_geometries.geojson) au lieu d'un par
  zone, constitué à l'étape 7 (seule à connaître le slug final) ; zones, alertes Strapi et pages
  Notion restent une par zone, et chaque page Notion pointe vers ce fichier unique (un premier
  essai à un fichier par territoire a été abandonné le même jour). — Dagster traite
  les fichiers un par un et bloquait sur 398 ; une fois en base, la notion de fichier disparaît
  (l'alert_slug de chaque entité fait la jointure). Regroupement des zones elles-mêmes écarté.
- 2026-11-13 — Collision de casse : g303 (ZoneUA, « PAC et climatisation ») et g275
  (Secteur1AUe, « activités commerciales ») supprimés de Strapi préprod (à la main, le jeton n'a
  pas le droit delete), de Box et de l'export étape 6 (398 lignes) ; g358/g394 conservés, leurs
  pages Notion sont justes. Retirés de l'export seulement : une relance de generer_export.py
  les ferait revenir. Le journal etape7_067_insertions.csv garde leur trace. — Préférer perdre
  deux règles peu impactantes plutôt que risquer l'intégrité de bases qui ont une partie prod.
- 2026-11-13 — Étape 7 : recherche Notion par slug au caractère près (le filtre `equals` de
  Notion ignore la casse) et contrôle d'unicité des slugs sans tenir compte des majuscules —
  le 2026-11-10, ZoneUa/ZoneUA et Secteur1Aue/Secteur1AUe ont fusionné dans Notion.
- 2026-11-10 — Envoi complet du 067 plutôt qu'un lot test de 5 (décision prise avec l'équipe
  de dev). L'idée d'envois limités (`--ids`) est notée dans « Plus tard ».
- 2026-10-20 — Titre fixe « Aucune prescription bruit spécifique » → « Aucune disposition
  relative au bruit » (messages_fixes.py, etape5_067.gpkg, export étape 6 : 97 lignes) —
  « prescription » a un sens précis en urbanisme ; les titres fixes échappaient à la relecture.
- 2026-10-20 — Source/référence des cas sans document (obligatoires dans Strapi, vérifiées
  seulement à la publication) : RNU → Code de l'urbanisme / art. L111-1 à L111-35 et R111-1 à
  R111-64 ; absence GPU → Géoportail / « à date du » consultation étape 1 (25/08/2026) ; pas de
  référence bruit et non analysable → nom complet du document. Liens Legifrance : question
  posée à l'équipe de dev (option C).
- 2026-10-20 — Correctif étape 7 : contrôles bloquants sur l'export entier (format uid, unicité,
  géométrie, champs obligatoires, label), alert_slug écrit dans le .geojson local avant dépôt
  Box (option A : pas de copie modifiée silencieuse), recherche Strapi/Notion stricte, journal
  avec environnement et action, mode --audit en lecture seule.
- 2026-10-20 — Audit préprod/prod : 50 documents identiques, tous publiés avec brouillon, aucun
  doublon ; l'outil passe par l'API REST et n'envoie aucun id. Objectif : ne pas casser
  l'alignement prod/préprod.
- 2026-10-19 — Slugs : convention CamelCase pour le terme métier (tiret = séparateur) ; commune
  devant le terme en cas de répétition ; doublons g341 (de g337) et g403 (de g402) retirés de
  l'export étape 6 seulement (une relance de generer_export.py les ferait revenir).
- 2026-10-13 — Villé (géométrie 412, OAP p.69) : message corrigé du 2026-10-12 confirmé
  sur l'image du PDF (la règle bruit est une puce distincte de la partie Est), rien à modifier.
- 2026-10-13 — Slugs remplis automatiquement pour les cas sans contenu métier mono-commune,
  selon nature_zone : alert-{Territoire}-{Commune}{RNU|AbsenceGPU|PasDeReferenceBruit|
  DocNonAnalysable} — « prescription »/« recommandation » évités (sens précis en urbanisme).
- 2026-10-13 — Noms de territoire/commune réduits à A-Z a-z 0-9 dans le slug : le tiret est
  réservé au séparateur. Statuts de slug (vide, initialisé, automatisé, manuel) : seuls les
  manuels sont repris à la relance de generer_export.py.
- 2026-10-13 — Résolution de territoire : ne garder que la commune au nom exact (la recherche
  geo.api.gouv.fr est approximative, 36 lignes sans territoire sur le 067).
- 2026-10-12 — Ne pas fusionner Heiligenberg g193/g314, Lupstein g224/g353 et Munchhausen
  g298/g417 (avertissements de similarité) : règles distinctes sur une même zone (émergences
  acoustiques ou agricole vs « établissements de toute nature »), même logique que le 2026-09-29.
- 2026-10-12 — Portées administratives du 067 corrigées après vérification de chaque page sur
  l'image du PDF : 23 recalées sur leur zone (geometrie_origine = correction_portee), 7 rejetées
  (doublons, ou règle absente du 2AUh), 1 confirmée (Weitbruch g273) ; fusion Dorlisheim
  12_67101 / 7_67101 annulée (g175 → 1AU, g176 → UC). Preuves dans
  output/067_horsEurometropole/etape4_067_propositions_portee.csv.
- 2026-10-09 — Contrôle de portée (controle_portee.py) et rejet étendu à la couche
  geometries_administratives : la portée décidée par le LLM n'était plus contrôlée après l'étape 2.
- 2026-10-07 — La décision du 2026-09-29 de fusionner 12_67101 et 7_67101 est remise en cause :
  le PDF montre deux zones distinctes (7 = UC p.35, 12 = 1AU p.88), il faut les séparer, pas les
  fusionner.
- 2026-09-29 — Ne pas fusionner les occurrences 67188 (zones Ur/Uh/Uhe/Ue/Ut) ni 67308/67443 —
  le message actuel affiche déjà la zone concernée, une fusion ferait perdre cette distinction.
- 2026-09-29 — Fusionner uniquement 12_67101 et 7_67101 (étape 4) : citation de 7_67101 tronquée,
  mais le contenu "agricole" de son message vient bien de contexte_documentaire (pas une
  invention du LLM, vérifié après coup) — la fusion produit un message qui couvre les deux volets
  de l'article 2 (activités + agricole), plus complet que chaque message pris séparément.
- 2026-09-29 — Prompt caching + cache disque ajoutés à preparer_messages.py (étape 5) pour
  réduire le coût LLM (~-60 % mesuré sur le 067, cache lu dès le 2e appel).
