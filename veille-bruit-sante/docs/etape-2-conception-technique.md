# Étape 2 — Conception technique : recherche hebdomadaire et extraction structurée

*Document de cadrage technique, faisant suite à `etape-2-recherche-extraction-diagbruit.md` et à `etape-1-conception-technique.md`.*

## Point d'entrée du module

```python
# etape2_recherche_extraction/main.py (appelé par main.py à la racine)
def executer(date_depuis: date) -> list[dict]:
    """Retourne la liste des études trouvées et dédoublonnées, prêtes pour l'étape 3."""
```

`date_depuis` est calculée par `main.py` (Décision 3 de `etape-1-conception-technique.md`), jamais recalculée ici : ce module reste agnostique de la façon dont la date a été obtenue.

## Décision 1 — Deux fonctions de recherche indépendantes, résultats fusionnés ensuite

`recherche_apis.py` (canal API scientifiques) et `recherche_web.py` (canal `web_search`) sont deux fonctions sans dépendance l'une envers l'autre, chacune retournant une liste d'études au même format brut (avant extraction structurée). Le dédoublonnage interne (Décision 4) intervient seulement après, sur la liste fusionnée.

**Pourquoi les garder séparées plutôt qu'une seule fonction "recherche" qui déciderait en interne quel canal utiliser :** les deux canaux ont des modes d'échec complètement différents (une API REST classique contre un appel à l'API Anthropic avec outil serveur) — les mélanger dans une seule fonction rendrait la gestion d'erreur (Décision 5) illisible. Un canal en échec total ne doit jamais empêcher l'autre de produire des résultats.

## Décision 2 — Canal API scientifiques : OpenAlex en principal, Europe PMC en complément

Les deux API sont interrogées, sans clé obligatoire (clé OpenAlex facultative, voir
Décision 9). *Requêtes remplacées le 03/12/2026 — voir Décision 9 ; ci-dessous la version
d'origine, conservée pour l'historique :*

| API | Endpoint | Requête (version d'origine, abandonnée) |
|---|---|---|
| OpenAlex | `https://api.openalex.org/works` | `search=bruit+noise+health OR bruit+santé`, `filter=from_publication_date:{date_depuis},to_publication_date:{aujourd'hui}` |
| Europe PMC | `https://www.ebi.ac.uk/europepmc/webservices/rest/search` | `query=(noise OR bruit) AND (health OR santé) AND FIRST_PDATE:[{date_depuis} TO {aujourd'hui}]`, `format=json` |

**Pourquoi les deux plutôt qu'une seule :** OpenAlex a une couverture plus large (toutes disciplines, tous éditeurs indexés) mais un plein texte moins systématiquement disponible ; Europe PMC est spécialisé biomédical, avec accès au résumé structuré plus fiable pour cette thématique précise. Les deux remontent en partie les mêmes articles (normal, traité au dédoublonnage) mais chacun trouve aussi des articles absents de l'autre.

**Filtrage géographique — Europe :** aucune des deux API n'offre de filtre fiable "études portant sur une population européenne" (l'affiliation institutionnelle des auteurs n'indique pas la population étudiée). Le filtrage se fait donc **après coup, à l'extraction structurée** (Décision 3) : le prompt d'extraction demande explicitement au modèle de vérifier ce critère à partir du résumé, et une étude hors périmètre est écartée à ce stade plutôt qu'en amont. Point de vigilance retenu, à réévaluer si le volume d'études hors-périmètre s'avère trop élevé en usage réel.

Chaque appel utilise `requests` avec un en-tête `User-Agent` identifiant le projet (bonne pratique attendue par ces deux API, notamment pour l'accès à la "pool polie" d'OpenAlex, plus rapide). *Depuis le 03/12/2026, une clé OpenAlex facultative est prise en compte (Décision 9).*

## Décision 3 — Canal `web_search` : un seul appel, prompt daté explicitement

*Canal désactivé le 04/12/2026 — voir Décision 10.*

```python
from anthropic import Anthropic

client = Anthropic()
message = client.messages.create(
    model="claude-sonnet-5",
    max_tokens=4096,
    tools=[{
        "type": "web_search_20250305",
        "name": "web_search",
        "allowed_domains": domaines,  # liste à plat, chargée depuis config/domains_whitelist.yaml
    }],
    messages=[{
        "role": "user",
        "content": (
            f"Recherche les publications et rapports institutionnels sur le lien entre "
            f"bruit et santé, publiés entre le {date_depuis.isoformat()} et le "
            f"{date.today().isoformat()}, portant sur l'Europe ou des populations "
            f"européennes. Pour chaque source trouvée, indique son URL exacte."
        ),
    }],
)
```

`allowed_domains` est chargé une seule fois par run depuis `config/domains_whitelist.yaml` (aplati : toutes les catégories du fichier fusionnées en une seule liste de domaines, les catégories n'existant que pour la lisibilité humaine du fichier — voir son en-tête). La date est toujours injectée en toutes lettres dans le prompt (jamais "depuis la dernière fois"), conformément au point de vigilance retenu dans `plan-veille-bruit-sante-diagbruit.md`.

**Pourquoi un seul appel plutôt qu'un appel par domaine ou par catégorie :** `web_search` gère lui-même plusieurs recherches et itérations dans un seul appel (le modèle peut relancer l'outil plusieurs fois dans la même réponse) — le découper artificiellement en plusieurs appels multiplierait le coût sans gain de couverture, `allowed_domains` s'appliquant déjà à l'ensemble de la liste en une fois.

**Extraction du résultat :** la réponse de `web_search` mélange texte de synthèse et citations de sources (blocs `web_search_tool_result` dans `message.content`). Plutôt que de parser ce texte libre pour en extraire une liste structurée, ce premier appel sert uniquement à **identifier des URLs de sources pertinentes** ; l'extraction structurée proprement dite (titre, auteurs, résumé...) est déléguée à la Décision 4, un appel dédié par étude trouvée — voir "Pourquoi deux appels" ci-dessous.

## Décision 4 — Extraction structurée : un appel par étude, sorties structurées

Pour chaque étude retenue (des deux canaux confondus, avant dédoublonnage), un appel à l'API Anthropic avec **structured outputs** (`output_config.format`), sur le même principe que la classification de `poc-urbanisme-plu/etape2_analyse_reglements` (voir `poc-urbanisme-plu/docs/etape-2-conception-technique.md`, section "Appel de classification") : réponse garantie conforme au schéma par construction, sans prompt "réponds en JSON" ni parsing défensif.

Schéma de sortie — reprend exactement les colonnes de `etape-1-base-notion-diagbruit.md` :

```python
schema = {
    "type": "object",
    "properties": {
        "hors_perimetre": {"type": "boolean"},  # true si hors Europe ou hors thématique bruit/santé
        "titre": {"type": "string"},
        "auteurs": {"type": "string"},
        "annee": {"type": "integer"},
        "revue": {"type": "string"},
        "organisme": {"type": "string"},
        "doi_url": {"type": "string"},
        "domaine_sante": {"type": "array", "items": {"type": "string"}},
        "source_bruit": {"type": "array", "items": {"type": "string"}},
        "resume": {"type": "string"},
        "resultat_cle": {"type": "string"},
    },
    "required": ["hors_perimetre", "titre", "doi_url"],
}
```

**Correctif (constaté au premier run réel, hors cadrage initial) — `domaine_sante`/`source_bruit` doivent être des `Literal`, pas des `string` libres :** le premier essai a montré le modèle produire des valeurs libres et descriptives (ex. `"bruit environnemental (transport, aérien, routier, ferroviaire)"`) plutôt que de piocher dans la liste fermée documentée à l'étape 1 — en plus de s'écarter du contrat de données, ces valeurs contiennent des virgules, qu'un `select`/`multi_select` Notion refuse purement et simplement à l'écriture (voir `etape-3-conception-technique.md`, Décision 3). L'implémentation Pydantic (`etape2_recherche_extraction/extraction.py`) contraint donc ces deux champs à `List[Literal[...]]`, avec les mêmes valeurs que celles déclarées dans `etape1_base_notion/creer_base_notion.py` (`OPTIONS_DOMAINE_SANTE`/`OPTIONS_SOURCE_BRUIT`, importées plutôt que dupliquées) : les sorties structurées garantissent alors que le modèle ne peut renvoyer qu'une valeur de la liste fermée, par construction — pas seulement par consigne de prompt.

`hors_perimetre` porte le filtrage géographique/thématique évoqué en Décision 2 : une étude marquée `true` est écartée avant même d'atteindre le dédoublonnage — ses autres champs ne sont alors pas exploités. Le prompt transmet à l'API le contenu disponible pour l'étude (résumé OpenAlex/Europe PMC pour le canal API, ou l'URL + le contexte trouvé par `web_search` pour le canal web) et demande la rédaction du `resume` (2-3 phrases) et du `resultat_cle` à partir de ce contenu — jamais recopiés tels quels, conformément à `etape-2-recherche-extraction-diagbruit.md`.

**Point d'attention — `parsed_output` peut être vide :** `client.messages.parse()` ne garantit pas que `reponse.parsed_output` soit toujours renseigné (rencontré au premier run réel, sans qu'une exception ne soit levée) — le code vérifie explicitement ce cas et lève une erreur exploitée par la Décision 6 (échec isolé, étude écartée) plutôt que de laisser remonter un `AttributeError` sur `None`.

*Mise à jour du 03/12/2026 — cause probable et correction.* La réflexion (thinking),
active par défaut sur Sonnet 5, compte dans `max_tokens` : à 1 500, une réflexion longue
coupait la réponse (`stop_reason = max_tokens`). `max_tokens` passe à 8 000 (on ne paie que
les tokens produits). Une réponse vide lève `ReponseVide` et **n'est plus relancée** : la
boucle `tenacity` de `extraire()` est retirée, car elle repayait deux fois un appel qui
aurait très probablement échoué de la même façon. Les erreurs réseau, 429 et 529 restent
relancées par le SDK Anthropic lui-même (2 tentatives par défaut). Le coût estimé de
l'extraction est désormais affiché en fin d'étape (tarifs `PRIX_*` de `extraction.py`, à
mettre à jour si le modèle change). Versions des dépendances figées dans
`requirements.txt` : un run GitHub installait jusque-là la dernière version à chaque fois.

**Pourquoi un appel par étude plutôt qu'un appel unique qui structurerait toute la liste d'un coup :** un échec isolé (contenu insuffisant pour une étude donnée, timeout) ne fait perdre qu'une étude, jamais tout le lot de la semaine — cohérent avec la politique de gestion des erreurs retenue au projet (Décision 5). Le volume attendu (quelques études par semaine, voir `etape-3-integration-notion-diagbruit.md`) rend ce surcoût d'appels négligeable.

## Décision 5 — Dédoublonnage interne : DOI normalisé, puis titre normalisé

```python
def normaliser_doi(doi_url: str) -> str:
    return doi_url.lower().removeprefix("https://doi.org/").removeprefix("http://doi.org/").strip("/")

def normaliser_titre(titre: str) -> str:
    return re.sub(r"[^\w\s]", "", titre.lower()).strip()
```

Deux études sont considérées identiques si leurs DOI normalisés sont égaux et non vides, sinon si leurs titres normalisés dépassent un seuil de similarité (`rapidfuzz.fuzz.ratio`, seuil retenu : 90). En cas de doublon entre les deux canaux, l'étude issue du canal API scientifiques est conservée en priorité (métadonnées structurées, DOI systématique) ; celle du canal web sert de repli si aucune des deux ne vient de ce canal.

**Pourquoi `rapidfuzz` plutôt qu'une égalité stricte de titre :** deux sources peuvent citer un même titre avec une ponctuation ou une casse légèrement différente (sous-titre tronqué, apostrophe typographique) — une égalité stricte laisserait passer des doublons évidents à l'œil humain.

## Décision 6 — Gestion des erreurs

Reprend la politique du projet (voir `etape-1-conception-technique.md`, posture, et `etape-3-integration-notion-diagbruit.md`) : `tenacity` (3 tentatives, délai exponentiel) sur chaque appel réseau individuel (un appel OpenAlex, un appel Europe PMC, l'appel `web_search`, un appel d'extraction). Un canal de recherche entièrement en échec après ses tentatives ne bloque pas l'autre — `executer()` retourne la liste construite à partir du ou des canaux qui ont fonctionné, avec un `print`/log signalant le canal en échec. Une étude dont l'extraction structurée échoue est écartée du run (journalisée), plutôt que transmise à l'étape 3 avec des champs incomplets.

*Modifié le 08/12/2026 : une API de recherche en échec annule désormais le run avant l'extraction, et le nombre de tentatives passe à 6 — voir Décision 13.*

## Décision 7 — Qualification : le LLM décrit, des règles Python décident

*Ajoutée le 24/09/2026, après la relecture manuelle de la base (voir
`analyse_relecture/analyse-2026-09-24.md`).*

L'utilisateur a défini ce qui fait une publication importante : une **conclusion claire**
(effet démontré ou infirmé), une **source fiable et reconnue**, des **explications qui
étayent** la conclusion. Les textes de référence anciens sont conservés mais distingués des
nouveautés.

L'extraction (Décision 4) remplit, dans le même appel, quatre champs descriptifs :
`type_document` et `sens_conclusion` (listes fermées, `Literal` comme `domaine_sante`),
`elements_probants` (texte, vide si le contenu ne fournit ni population, ni méthode, ni
chiffre) et `reprise_de` (publication d'origine quand le document relaie ou commente une
publication précise). Le module `qualification.py` en déduit ensuite, sans appel LLM :

- `priorite` (select, *modifié le 25/09/2026, voir Décision 8*) :
  - **Haute** = conclusion claire (« Effet demontre » ou « Absence d'effet ») ET source
    fiable (type étude originale / méta-analyse / rapport institutionnel, venant du canal
    API ou d'un domaine de `config/domains_whitelist.yaml`) ET `elements_probants` non vide ;
  - **A examiner** = tout autre document qualifié par le LLM (`sens_conclusion` renseigné)
    et de provenance reconnue, **quel que soit son type** ;
  - **Faible** = le reste (contenu insuffisant, provenance inconnue) ;
- `nouveaute` = année de publication ≥ année de début de la fenêtre de recherche
  (comparaison à l'année près, faute de date plus précise dans la plupart des sources).

**Pourquoi des règles Python plutôt qu'un « score de pertinence » demandé au LLM :** une
règle se lit, se discute et s'ajuste en une ligne ; elle se teste sur les fiches déjà
relues (`analyse_relecture/tester_qualification.py` compare `priorite` aux favoris
manuels, et recalcule les règles sans nouvel appel payant). Un score produit par le LLM serait opaque et pourrait juger avec assurance la
réputation d'une revue qu'il connaît mal.

**Pourquoi garder les reprises (communiqués, commentaires) au lieu de les écarter :**
choix de l'utilisateur — le communiqué est souvent plus lisible pour un non-spécialiste.
`reprise_de` permet de relier les deux fiches.

**Point d'attention — migration du schéma Notion :** les six colonnes correspondantes
doivent être ajoutées à une base existante **avant** le premier run qui les écrit
(`python -m etape1_base_notion.creer_base_notion --ajouter-qualification <data_source_id>`),
sinon chaque création de fiche échoue sur une propriété inconnue.

## Décision 8 — Priorité à 3 niveaux et rien d'écarté silencieusement

*Ajoutée le 25/09/2026. Schéma du circuit complet : `docs/workflow-veille.md`.*

**Priorité plutôt que case `candidat_favori`.** La première version posait une case
`candidat_favori` (règle Haute seule). Testée sur 78 fiches relues : précision 81 %, mais
rappel 60 % — 17 favoris manqués, dont des communiqués et revues narratives que
l'utilisateur veut pouvoir retenir. Son choix : **rappel avant précision** (mieux vaut plus
de documents à trier qu'un favori potentiel manqué), et une distinction nette entre ce qui
**informe** (la priorité, calculée) et ce qui **décide** (la case `favori`, cochée à la
main). `candidat_favori` est retirée de la base au profit de `priorite`. Mesuré sur les
mêmes fiches : Haute contient 81 % de favoris, Haute + A examiner retrouvent 93 % des
favoris.

**Rien n'est écarté sans trace.** Un document ne quitte le circuit qu'à trois endroits,
chacun journalisé avec son titre dans la sortie du run GitHub Actions :
- échec d'extraction (déjà journalisé, Décision 6) ;
- hors périmètre : le modèle renvoie un `motif_exclusion`, imprimé avec le titre ;
- doublon : dans le run (`dedoublonnage.py`) comme contre Notion (`etape3/main.py`).

Un contenu **trop pauvre pour juger** n'est plus une cause d'exclusion : le modèle renvoie
`contenu_insuffisant`, et l'étude est écrite avec la case `a_verifier` cochée (et
généralement la priorité Faible). Constaté au test : un favori (page AEE de 700
caractères) avait été écarté comme hors périmètre à cause de ce seul critère ; avec ce
changement, il est gardé avec `a_verifier` (vérifié le 25/09 sur les 8 fiches écartées du
test : 6 gardées, dont ce favori ; 2 écartées avec motif — bruit professionnel, bruit
hospitalier).

**Point d'attention — complexité du schéma de sortie structurée :** l'API refuse un
schéma trop complexe (erreur 400 « Schema is too complex »). Constaté en ajoutant
`motif_exclusion` et `contenu_insuffisant` : 15 champs optionnels (avec valeur par défaut)
étaient refusés, 13 passaient. Tous les champs de `EtudeExtraite` sont donc déclarés
**sans valeur par défaut** (obligatoires dans le schéma, `null` autorisé pour les
`Optional`) : le modèle renvoie explicitement une valeur vide. Tout nouveau champ doit
suivre cette règle.

## Décision 9 — Recherche API ciblée, lue en entier, sans le bruit au travail

*Ajoutée le 03/12/2026 (carte Grist #263), avant le run de contrôle.*

**Constat.** Les requêtes d'origine (Décision 2) étaient beaucoup trop larges : 39 580
résultats OpenAlex et 8 799 Europe PMC sur trois mois (test du 18/11), avec du hors-sujet
en tête. Seuls les 50 premiers de chaque API étaient lus, sans pagination ni message :
le premier run (août 2026, 10 ans de recherche) n'a donc vu que le haut du classement de
pertinence de chaque API, et rien ne le signalait. De plus, Europe PMC était interrogé au
format par défaut (`lite`), **qui ne contient pas le résumé** : l'extraction ne recevait
que le titre des études venues de cette API.

**Décisions.**
- **Requêtes : bruit environnemental ET santé.** 19 expressions de bruit (`"traffic
  noise"`, `"aircraft noise"`, `"aviation noise"`, `"night noise"`, `"noise burden"`,
  `"noise pollution"`…) croisées avec 17 termes de santé (`sleep`, `cardiovascular`,
  `annoyance`, `cognitive`, `children`…). Listes dans `recherche_apis.py`
  (`EXPRESSIONS_BRUIT`, `TERMES_SANTE`), validées par l'utilisateur.
  *Complété le 08/12/2026 par des paires « source ET bruit » (`SOURCES_ET_BRUIT`) pour
  l'éolien, les pompes à chaleur et les motos, dont les titres ne suivent pas une
  expression figée : voir `etape-5-conception-technique.md`, Décision 3 ter.*
- **Rôles complémentaires des deux API.** Europe PMC cherche le bruit dans le titre et le
  résumé (`TITLE_ABS`). OpenAlex le cherche **dans le titre seulement** (la santé reste
  cherchée dans le titre ou le résumé) et se limite à `type:article|review`.
- **Europe PMC au format `core`** : seul ce format renvoie le résumé.
- **Pagination complète avec plafond** (`PLAFOND_PAR_API = 300`) ; le journal donne
  toujours « N résultats, M lus », et signale un plafond atteint ou une lecture
  interrompue. Délai d'attente porté à 90 s ; code 429 : attente de la durée demandée
  par l'API (60 s au plus) puis nouvelle tentative.
- **Clé OpenAlex facultative** (`OPENALEX_API_KEY`, gratuite) : relève la limite de la
  recherche anonyme (erreurs 429 constatées le 18/11 et le 03/12).
  *Mise à jour du 08/12/2026 : la clé est devenue nécessaire en pratique. Sans elle,
  OpenAlex refuse de lire au-delà de la première page (erreur 401, « API key required for
  cursor paging ») : une recherche de plus de 200 résultats annule alors le run
  (Décision 13). Le code prévient quand la clé manque. La clé voyageant dans l'adresse de
  la requête, elle est masquée dans les messages d'erreur (`_sans_cle`), car une erreur
  HTTP recopie l'adresse entière dans le journal, public sur GitHub Actions.*
- **Bruit au travail écarté avant l'extraction**, par règle Python sur le **titre**
  (`occupational`, `workplace`, `worker(s)`, `hearing protection`, `ear protection`),
  chaque étude écartée journalisée avec son titre et le mot repéré.

**Pourquoi.**
- *Requêtes et rôles des API* : mesuré du 26/08 au 03/12/2026 sur 30 titres récents (et
  non les « plus pertinents » selon l'API, trop flatteurs) — Europe PMC titre + résumé :
  ~16/30 dans le sujet ; OpenAlex titre + résumé : ~10/30 (son moteur respecte mal les
  expressions entre guillemets : VIH, informatique quantique…) ; OpenAlex bruit dans le
  titre : ~15/30. Les études perdues par OpenAlex « titre seulement » ressortent en
  partie par Europe PMC, et la liste d'expressions a été enrichie (`night noise`,
  `noise burden`…) pour celles qu'il manquait.
- *Bruit au travail* : hors du périmètre de la veille (bruit environnemental, voir le
  socle) et ~20 % des résultats ; choix de l'utilisateur de ne pas payer leur
  extraction. Filtre sur le titre et non sur le résumé, car les études
  environnementales citent souvent le bruit au travail comme facteur d'ajustement.
  Filtre en Python plutôt que `NOT` dans la requête : une exclusion par la requête ne
  laisserait aucune trace (Décision 8). Prix accepté : quelques cas mixtes écartés
  (3 sur 53 au test du 03/12), repérables dans le journal.
- *Plafond* : garde-fou de coût (~1 à 2 centimes d'extraction par étude). Volume mesuré
  pour trois mois de rattrapage : 129 (OpenAlex) et 139 (Europe PMC), dont 48 titres
  communs, et 53 études écartées comme bruit au travail.

**Point d'attention.** Le dédoublonnage interne (Décision 5) et celui contre Notion
(étape 3) ont lieu **après** l'extraction : un article trouvé par les deux API, ou déjà
en base, est extrait (et payé) puis écarté. Piste d'économie non traitée ici.
*Traité le 04/12/2026 : voir Décision 11.*

## Décision 10 — Canal web désactivé (04/12/2026)

**Constat (run de contrôle du 03/12/2026, rattrapage depuis le 26/08/2026).**
- L'appel `web_search` a renvoyé environ 490 pages, contre 213 sources pour le canal API.
  La plage de dates demandée n'est pas respectée : des méta-analyses anciennes en sortent.
  Beaucoup de pages sont sans rapport avec le sujet (maladies des feuilles d'olivier,
  inspection de caténaires par drone…).
- Chaque page n'a reçu comme contenu que la synthèse générale de l'appel (Décision 3).
  L'extraction ne peut donc rien en dire de propre.
- Résultat : sur 706 appels d'extraction (6,35 $), environ 70 % concernaient le canal
  web, pour 172 fiches toutes en priorité Faible, toutes `a_verifier`, sans
  `type_document`. Le canal API a donné 76 fiches, dont 35 Haute et 20 À examiner.
- Les 172 fiches web ont été mises à la corbeille Notion le 04/12/2026, à la demande de
  l'utilisateur.

**Décision.** `etape2_recherche_extraction/main.py` n'appelle plus `recherche_web`. Le
module est conservé, sans être appelé, pour une refonte éventuelle.

**Pourquoi désactiver plutôt que filtrer :** filtrer en amont (pages déjà trouvées par les
API, pages sans contenu propre) laisserait un canal coûteux, pour un gain incertain. Un
canal web utile demande que chaque page ait son propre contenu (récupération de la page
elle-même, par exemple) : c'est une refonte, à décider séparément.

## Décision 11 — Dédoublonner avant l'extraction (04/12/2026)

**Constat.** Les deux dédoublonnages (interne au run, Décision 5 ; contre Notion,
Décision 2 de l'étape 3) avaient lieu après l'extraction : un article trouvé par
OpenAlex et Europe PMC, ou déjà en base, était extrait — donc payé — puis écarté.

**Décisions.**
1. `dedoublonner()` est appliqué aussi aux **sources brutes**, avant l'extraction. Les
   sources brutes ont déjà `titre`, `doi_url` et `canal`, au même format pour les deux
   API.
2. Les sources **déjà présentes dans Notion** sont écartées avant l'extraction, avec
   `ecarter_deja_presents()` (`etape3_integration_notion/dedoublonnage_existant.py`).
3. Les deux contrôles d'après l'extraction **restent**, gratuits, en filet de sécurité :
   le titre extrait par le LLM, celui écrit dans Notion, peut différer un peu du titre
   brut.
4. Chaque source écartée est journalisée (préfixe `[etape2][avant extraction]`), avec
   un total « N source(s) à extraire sur M trouvée(s) ».
5. Entre deux doublons du même canal, on garde la source au **résumé brut le plus
   long** (plus de matière pour l'extraction), et non plus simplement la première.

**Architecture.** L'état de la base est lu une seule fois par `main.py`, puis transmis
aux deux étapes. L'étape 2 reçoit deux listes (DOI, titres) sans dépendre elle-même de
Notion, et la base n'est lue qu'une fois par run.

**Pourquoi pas une lecture de Notion dans l'étape 2 :** elle aurait rendu l'étape 2
dépendante de Notion et fait lire la base deux fois par run.

**Mesure gratuite (04/12/2026, même fenêtre que le run de contrôle, depuis le 26/08) :**
214 sources trouvées, 35 doublons entre API et 76 déjà en base écartés, 103 sources à
extraire. Ces 103 sont surtout les études jugées hors périmètre le 03/12, qui ne sont
pas mémorisées (aucun état local entre deux runs) : en usage normal, la fenêtre de
recherche avance à chaque run et ce cas se limite à la journée de jonction.

## Décision 12 — Fenêtre de recherche sur la date d'indexation (08/12/2026)

*Carte Grist #314 ; répond aussi à la carte #260.*

**Constat.** Les runs des 07 et 08/12/2026 (recherche depuis le 03/12) ont renvoyé
0 résultat sur les deux API. Ce n'était pas un défaut de requête : la recherche filtrait
sur la **date de publication**, alors qu'une étude n'entre dans une API que des jours ou
des semaines après. Mesure du 08/12 sur les études publiées du 26/08 au 01/11/2026
(106 pour OpenAlex, 111 pour Europe PMC) :

| Délai entre publication et entrée dans l'API | OpenAlex | Europe PMC |
|---|---|---|
| Médiane | 1 jour | 5 jours |
| Plus de 15 jours | 30 % | 40 % |
| Plus de 30 jours | 25 % | 26 % |
| Maximum | 64 jours | 87 jours |

Une étude publiée le 20/11 et indexée le 06/12 était donc invisible au run du 03/12, puis
exclue par les runs suivants (publiée avant leur date de départ) : jamais retrouvée, sans
aucun signal. À l'inverse, 4 à 5 % des études sont indexées *avant* leur date de
publication officielle.

**Décisions.** La fenêtre porte sur la date d'**entrée dans l'API**, de la date de départ
(dernière `date_ajout` dans Notion, inchangée) à aujourd'hui.
- **Europe PMC** : `FIRST_IDATE` (première indexation) remplace `FIRST_PDATE`. Aucune
  borne sur la date de publication.
- **OpenAlex** : le filtre natif (`from_created_date`) est réservé aux offres payantes
  (erreur 403). On lit donc, gratuitement, les publications depuis `date_depuis` moins
  `RECUL_PUBLICATION_JOURS` (120 jours, pour un délai maximal mesuré de 87), sans borne
  haute, puis le code ne garde que celles dont `created_date` tombe dans la fenêtre. Une
  étude sans `created_date` lisible est gardée. Garde-fou de lecture :
  `PLAFOND_LECTURE_OPENALEX` (2 000), signalé dans le journal s'il est atteint.
- Le plafond d'extraction (`PLAFOND_PAR_API`) s'applique aux études retenues après ce tri.
- **`nouveaute`** : l'année de référence devient celle de `date_depuis` moins
  `RECUL_PUBLICATION_JOURS`, pour qu'une étude publiée en décembre et indexée en janvier
  reste une nouveauté.

**Pourquoi.**
- *Date d'indexation plutôt qu'un simple recul sur la date de publication* : relire à
  chaque run les 120 derniers jours ferait ré-extraire (payer) les études déjà jugées hors
  périmètre, qui ne sont pas mémorisées, et recréer les fiches supprimées à la main.
- *Pas de fichier de mémoire* : la base Notion reste la seule mémoire du projet.
- *Borne haute de publication retirée* : avec elle, une étude indexée avant sa date de
  publication serait écartée au premier run, puis exclue du suivant par sa date d'entrée.

**Limites connues.**
- Une étude dont le résumé est ajouté par l'API après son indexation, et qui ne
  correspond à la requête que par ce résumé, reste invisible.
- Journée de jonction (inchangé) : la date de départ est comprise dans la fenêtre, donc
  les études hors périmètre indexées ce jour-là sont extraites une seconde fois.
- OpenAlex : une étude indexée plus de 120 jours après sa publication n'est pas vue
  (Europe PMC, sans borne de publication, peut la rattraper).

**Essai gratuit (08/12/2026, depuis le 03/12).** OpenAlex : 151 publications lues,
0 entrée depuis le 03/12. Europe PMC : 4 études entrées depuis le 03/12, dont 1 écartée
(bruit au travail). L'ancienne fenêtre renvoyait 0 et 0.

**Runs du 08/12/2026 (en local).**
- *Run normal depuis le 03/12* : 3 sources extraites (0,07 $), 2 fiches créées, 1 écartée
  hors périmètre.
- *Rattrapage ponctuel* des études publiées avant le 26/08 mais entrées dans les API du
  26/08 au 02/12, que le run de contrôle ne pouvait pas voir : 48 résultats (22 OpenAlex,
  26 Europe PMC), 6 écartés pour bruit au travail, 9 doublons entre API, aucun déjà en
  base ; 33 sources extraites (0,57 $), 17 fiches créées, 16 écartées hors périmètre.
  Fait par un script hors dépôt, avec la même chaîne que `main.py`. La borne « publiées
  avant le 26/08 » évitait de repayer les études déjà jugées le 03/12.

**Tentatives de lecture.** Europe PMC répondait ce jour-là par intermittence « 503
Service Temporarily Unavailable », et 3 tentatives en 6 secondes échouaient toutes :
`_lire_page` fait désormais 5 tentatives espacées de 2 à 16 secondes, et laisse remonter
l'erreur d'origine (`reraise=True`) au lieu d'un `RetryError` muet sur la cause.
*(Porté à 6 tentatives le même jour : voir Décision 13.)*

## Décision 13 — Tout ou rien quand une API ne peut pas être lue (08/12/2026)

*Carte Grist #315. Revient sur un point de la Décision 6.*

**Constat.** La Décision 6 laissait un canal en échec ne pas bloquer l'autre : le run
continuait avec les résultats de l'API qui répondait. Or la date de départ du run suivant
se lit sur la fiche la plus récente de Notion (Décision 3 de l'étape 1) : dès qu'une API
crée des fiches, la date avance **pour les deux**. Les études de l'API en panne, sur la
période du run, n'étaient donc jamais retrouvées, et le run restait vert. Le 08/12/2026,
Europe PMC a répondu « 503 » à deux runs de suite.

**Décisions.**
- Si la lecture d'une API est interrompue par une erreur (dès la première page ou en
  cours de pagination), `recherche_apis.executer()` lève `RechercheIncomplete` au lieu de
  renvoyer les résultats de l'autre. Les deux API sont interrogées avant, pour que le
  journal donne l'état de chacune.
- `main.py` intercepte cette erreur **avant l'extraction** : rien n'est payé, rien n'est
  écrit dans Notion, la date de départ ne bouge pas. Il affiche « RUN ANNULE », avec la
  date d'où le prochain run reprendra, et sort avec le code 1 : le run GitHub passe au
  rouge. La page n'est pas régénérée ce jour-là, la précédente reste en ligne
  (comportement déjà prévu par le workflow).
- En contrepartie, `_lire_page` est plus patient : 6 tentatives, espacées de 2 à
  32 secondes (une minute en tout).
- Pour ne pas attendre le run suivant : relancer le workflow à la main, case « veille »
  cochée.

**Pourquoi.**
- *Tout ou rien plutôt qu'une date de départ par API* : il faudrait mémoriser, pour chaque
  API, la date de sa dernière lecture réussie. La base Notion est la seule mémoire du
  projet, et elle ne dit pas de quelle API vient une fiche ; une API qui ne crée aucune
  fiche pendant un mois garderait en outre une date ancienne, et ferait ré-extraire à
  chaque run les études hors périmètre.
- *Retarder plutôt que perdre* : c'est la règle « rien n'est écarté silencieusement ».
  Un run rouge se voit et se relance ; une étude perdue ne se voit pas.

**Limite connue, non traitée.** Le même mécanisme joue si un plafond est atteint
(`PLAFOND_PAR_API`, `PLAFOND_LECTURE_OPENALEX`) : les études non lues sont signalées dans
le journal, mais la date avance. Annuler le run ne conviendrait pas ici (le run suivant
buterait sur le même plafond). Loin d'être atteint en usage normal : une quinzaine de
jours représente quelques dizaines d'études, pour un plafond de 300.

**Essais gratuits (08/12/2026).** Panne d'Europe PMC simulée dans `main.py` : « RUN
ANNULE », code de sortie 1, ni extraction ni écriture appelées. Sans panne : recherche
inchangée.

## Dépendances retenues

- `anthropic` — `web_search` et extraction structurée.
- `requests` — OpenAlex, Europe PMC.
- `rapidfuzz` — comparaison de similarité de titres (dédoublonnage).
- `tenacity` — tentatives avec délai progressif.
- `pyyaml` — lecture de `config/domains_whitelist.yaml`.

## Prochaine étape

Étape 3 — intégration Notion : dédoublonnage contre l'existant et écriture des nouvelles fiches à partir de la liste produite par ce module.
