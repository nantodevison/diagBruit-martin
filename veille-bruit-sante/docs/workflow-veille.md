# Workflow de la veille bruit & santé

*Validé le 25/09/2026, mis à jour le 30/09/2026 (cadrage de l'artefact, voir
`etape-5-artefact-synthese-diagbruit.md`) et le 03/12/2026 (recherche API, Décision 9 de
`etape-2-conception-technique.md`) et le 04/12/2026 (canal web désactivé, Décision 10 ; dédoublonnage avant
l'extraction, Décision 11) et le 05/12/2026 (`pertinence` et `verdict` proposés à
l'extraction, Décisions 3 et 3 bis de `etape-5-conception-technique.md`).
Décrit le circuit complet d'un document, du
scan tous les 15 jours jusqu'à sa mise à disposition. Les étapes en pointillés sont
décidées mais pas encore codées (voir `FEUILLE_DE_ROUTE.md` à la racine du dépôt).*

```mermaid
flowchart TD
    GA["⏰ Lancement tous les 15 jours<br/>GitHub Actions, lundi 6 h 17 UTC<br/>(secours lun. 13 h 47, mar. 6 h 41)<br/>signal healthchecks.io"] --> DATE["Date de départ<br/>= dernière date_ajout dans Notion"]
    DATE --> RECH{{"Recherche de documents"}}
    RECH -.-> WEB["Recherche web — désactivée le 04/12/2026<br/>web_search, domaines de la liste blanche"]
    RECH --> API["API scientifiques<br/>OpenAlex, Europe PMC<br/>bruit environnemental ET santé,<br/>études ENTRÉES dans l'API depuis la date de départ,<br/>toutes les pages (plafond 300 par API)"]
    API -->|"une API illisible<br/>après 6 tentatives"| ANNUL["⛔ Run annulé avant l'extraction<br/>rien de payé ni d'écrit, run rouge,<br/>la date de départ ne bouge pas"]
    WEB -.-> EXTR["Extraction par le LLM<br/>1 appel par document"]
    API --> TRAV{"Bruit au travail ?<br/>règle sur le titre, gratuite"}
    TRAV -->|oui| LOG0["📝 Journal : écarté + mot repéré"]
    TRAV -->|non| PREDEDUP{"Doublon ?<br/>dans le run, puis contre Notion<br/>avant l'extraction, gratuit"}
    PREDEDUP -->|oui| LOG3
    PREDEDUP -->|non| EXTR
    SOCLE["📘 Socle « état des connaissances »<br/>fichier du dépôt, validé à la main"] -->|"résumé du socle,<br/>dans le prompt"| EXTR
    PERIM["🎯 Périmètre diagBruit<br/>perimetre.py, évolutif"] --> EXTR

    EXTR -->|échec| LOG1["📝 Journal : échec + titre"]
    EXTR --> PERI{"Dans le périmètre ?"}
    PERI -->|"non : hors Europe, bruit professionnel,<br/>protocole sans résultat…"| LOG2["📝 Journal : écarté + raison"]
    PERI -->|"contenu insuffisant"| AVERIF["Mention « à vérifier »"]
    PERI -->|oui| DEDUP{"Doublon ?<br/>contrôle de sécurité<br/>sur le titre extrait"}
    AVERIF --> DEDUP
    DEDUP -->|oui| LOG3["📝 Journal : doublon"]
    DEDUP -->|non| QUALIF["Qualification automatique<br/>priorité Haute / À examiner / Faible<br/>nouveauté, reprise_de,<br/>pertinence et verdict (LLM)"]
    QUALIF --> URL["Vérification de l'URL<br/>url_not_real"]
    URL --> NOTION[("Base Notion « Études »<br/>statut 🆕 Nouveau")]

    NOTION --> ATRIER["🗂️ Vue Notion « À trier »<br/>documents non lus + aide du LLM"]
    ATRIER --> TRI["👤 Relecture manuelle dans Notion<br/>tri par pertinence puis priorité"]
    TRI -->|"coché favori"| FAV["⭐ Favori"]
    TRI -->|"non coché"| LU["✅ Lu, conservé en base"]
    FAV --> FICHIER["👤 Ajout du texte intégral<br/>colonne fichier, si trouvé"]
    FICHIER --> REGEN["Régénération du résumé<br/>à partir du texte intégral"]
    FAV --> RETENUS["📄 Page HTML — section « Retenus »<br/>pour l'équipe, piste d'actualité"]
    REGEN --> RETENUS
    SOCLE --> ETAT["📄 Page HTML — état des connaissances<br/>par effet sur la santé"]
    RETENUS -.->|"verdict : confirme / nuance /<br/>contredit / sujet absent"| ETAT
    FAV -->|"verdict nuance, contredit<br/>ou sujet absent"| REVISION["👤 Révision du socle<br/>à la main, par commit"]
    REVISION --> SOCLE

    classDef aFaire stroke-dasharray: 5 5
    class ATRIER,RETENUS,ETAT,WEB aFaire
```

## Principes

- **Rien n'est écarté silencieusement.** Un document ne quitte le circuit qu'à quatre
  endroits (bruit au travail repéré dans le titre avant l'extraction — ajouté le
  03/12/2026 —, échec d'extraction, hors périmètre, doublon), et chacun est inscrit dans le
  journal du run GitHub Actions avec le titre et la raison. Un contenu trop pauvre pour
  être jugé n'est pas exclu : il est écrit avec la mention « à vérifier ». Si l'une des
  deux API ne peut pas être lue, le run entier est annulé avant l'extraction (08/12/2026) :
  continuer avec une seule API ferait avancer la date de départ, et les études de l'autre
  seraient perdues sans trace.
- **La priorité informe, la case `favori` décide.** La priorité (Haute / À examiner /
  Faible) est calculée automatiquement pour ordonner la relecture ; seule la case
  `favori`, cochée à la main, traduit le choix de l'utilisateur.
- **Rappel avant précision.** Mieux vaut plus de documents à trier à la main que manquer
  un favori potentiel.
- **La fiche Notion reste la source unique.** Le résumé régénéré à partir du texte
  intégral remplace celui de la fiche ; l'artefact de synthèse s'appuie sur les fiches.
