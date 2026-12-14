# Décisions — atelier diagBruit

<!--
Historique des décisions du projet, de la plus ancienne à la plus récente.
Les plus récentes sont dans FEUILLE_DE_ROUTE.md (« Décisions récentes ») ;
la compétence cloture-session déplace ici les plus anciennes, à la fin du
fichier. Ce fichier n'est pas lu en début de séance : le consulter par
recherche de mot-clé avant de revenir sur un choix.
Une ligne par décision : date — décision — raison en quelques mots.
-->

## Veille bruit-santé (`veille-bruit-sante/`)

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
