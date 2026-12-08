"""Phase 2 (etape 2) — extraction structurée, un appel API par étude candidate.

Voir etape-2-conception-technique.md, Décision 4. Utilise `client.messages.parse` (sorties
structurées via Pydantic) : la réponse est garantie conforme au schéma par construction,
sans prompt "réponds en JSON" ni parsing défensif.
"""
import time
from typing import List, Literal, Optional

from anthropic import Anthropic
from pydantic import BaseModel

from etape1_base_notion.creer_base_notion import (
    OPTIONS_DOMAINE_SANTE, OPTIONS_PERTINENCE, OPTIONS_SENS_CONCLUSION, OPTIONS_SOURCE_BRUIT,
    OPTIONS_TYPE_DOCUMENT, OPTIONS_URL_SOURCE, OPTIONS_VERDICT,
)
from etape2_recherche_extraction.perimetre import SOURCES_PERIMETRE, texte_perimetre
from etape2_recherche_extraction.resume_socle import resume_socle

MODELE = "claude-sonnet-5"

# Plafond de tokens par réponse. La réflexion (thinking), active par défaut sur Sonnet 5,
# compte dans ce plafond : à 1 500, une réflexion longue coupait la réponse et
# parsed_output revenait vide. On ne paie que les tokens réellement produits, un plafond
# plus haut ne coûte donc rien en soi (corrigé le 03/12/2026).
MAX_TOKENS = 8000
# Une ligne de progression toutes les N sources extraites (et à la dernière).
PAS_PROGRESSION = 10

# Tarifs de claude-sonnet-5 en dollars par million de tokens (relevés le 03/12/2026), pour
# afficher le coût de l'extraction en fin de run. À mettre à jour si le modèle change.
PRIX_ENTREE, PRIX_SORTIE = 2.00, 10.00
PRIX_CACHE_LU, PRIX_CACHE_ECRIT = 0.20, 2.50


class ReponseVide(Exception):
    """La réponse ne contient pas de sortie structurée exploitable (souvent : coupée au
    plafond MAX_TOKENS). Pas de nouvelle tentative : elle serait payée et donnerait très
    probablement le même résultat."""

DomaineSante = Literal[OPTIONS_DOMAINE_SANTE]  # type: ignore[valid-type]
SourceBruit = Literal[OPTIONS_SOURCE_BRUIT]  # type: ignore[valid-type]
TypeDocument = Literal[OPTIONS_TYPE_DOCUMENT]  # type: ignore[valid-type]
SensConclusion = Literal[OPTIONS_SENS_CONCLUSION]  # type: ignore[valid-type]
Verdict = Literal[OPTIONS_VERDICT]  # type: ignore[valid-type]
Pertinence = Literal[OPTIONS_PERTINENCE]  # type: ignore[valid-type]

# Garde-fou : chaque source du périmètre doit être une option de source_bruit, sinon le
# prompt parlerait d'une source que le LLM ne peut pas étiqueter (geste 3 oublié).
_inconnues = [s["source_bruit"] for s in SOURCES_PERIMETRE if s["source_bruit"] not in OPTIONS_SOURCE_BRUIT]
if _inconnues:
    raise ValueError(f"perimetre.py : {_inconnues} absent(s) de OPTIONS_SOURCE_BRUIT "
                     "(creer_base_notion.py) — voir la Décision 3 ter.")

_API_METIER, _CLAUDE_WEB_SEARCH, _CLAUDE_LLM = OPTIONS_URL_SOURCE


# IMPORTANT — aucun champ n'a de valeur par défaut : tous sont « obligatoires » dans le
# schéma envoyé à l'API. Chaque champ optionnel (avec défaut) alourdit le schéma de sortie
# structurée, et l'API le refuse au-delà d'un seuil (erreur 400 « Schema is too complex »,
# constatée le 25/09/2026 à 15 champs optionnels, alors que 13 passaient). Le modèle renvoie
# donc explicitement "" / [] / null pour ce qui ne s'applique pas. Pour ajouter un champ :
# le déclarer sans défaut, et décrire dans PROMPT_SYSTEME la valeur attendue quand il est vide.
class EtudeExtraite(BaseModel):
    hors_perimetre: bool
    # Motif court d'exclusion, inscrit dans le journal du run : rien n'est écarté sans
    # trace (docs/workflow-veille.md). "" si l'étude est dans le périmètre.
    motif_exclusion: str
    # Contenu trop pauvre pour juger : l'étude est écrite avec a_verifier plutôt qu'exclue.
    contenu_insuffisant: bool
    titre: str
    auteurs: str
    annee: Optional[int]
    revue: str
    organisme: str
    doi_url: str
    domaine_sante: List[DomaineSante]
    source_bruit: List[SourceBruit]
    resume: str
    resultat_cle: str
    # Qualification (voir etape-2-conception-technique.md, Décision 7). Optional (null
    # autorisé) : une étude hors périmètre n'a pas à les remplir, et un Literal ne peut pas
    # être vide.
    type_document: Optional[TypeDocument]
    sens_conclusion: Optional[SensConclusion]
    elements_probants: str
    reprise_de: str
    # Artefact de synthèse (etape-5-conception-technique.md, Décisions 3 et 3 bis). Optional
    # pour la même raison que la qualification ; null si le contenu est insuffisant.
    pertinence: Optional[Pertinence]
    verdict: Optional[Verdict]


# Instructions fixes, identiques a chaque appel du run — isolees du contenu variable de
# chaque source pour beneficier du cache de prompt (etape2_recherche_extraction, echange
# du 2026-08-28 sur le cout des appels Anthropic) : passees en `system` avec
# cache_control, elles ne sont facturees plein tarif qu'une fois par run, puis relues a
# ~10% du prix pour chaque etude suivante. Elles doivent rester au-dessus du seuil minimal
# de mise en cache du modele (1024 tokens pour Sonnet 5) pour que le cache s'active — voir
# le print de diagnostic dans executer(), qui rapporte cache_read_input_tokens a chaque
# run pour verifier que c'est bien le cas plutot que de le supposer.
#
# Le prompt est assemble en trois morceaux : les consignes generales, puis la section
# pertinence/verdict (construite depuis perimetre.py et le socle YAML), puis l'exemple.
# Tous trois sont fixes pendant un run : le cache reste efficace.
#
# BROUILLON — l'exemple et le contre-exemple ci-dessous sont a valider avant un run reel
# (echange du 2026-08-28) : ils illustrent le format attendu mais n'ont pas ete relus.
_PROMPT_CONSIGNES = """Tu extrais les metadonnees structurees d'une etude scientifique ou d'un \
rapport institutionnel candidat a une veille documentaire sur le lien entre bruit et sante.

## Critere hors_perimetre

Mets hors_perimetre a true si au moins une des conditions suivantes est vraie (dans ce cas \
les autres champs peuvent rester vides) :
- la population etudiee n'est pas europeenne et l'etude ne peut pas etre raisonnablement \
generalisee a des populations europeennes (climat, mode de vie, reglementation acoustique \
tres differents) ;
- il n'y a pas de lien direct et mesure entre une exposition au bruit et un effet sur la \
sante physique ou mentale — un article sur la seule mesure acoustique, sans volet \
sanitaire, est hors perimetre ;
- le document est un protocole d'etude ou d'essai clinique sans resultats — par exemple \
une fiche d'enregistrement ClinicalTrials.gov ou un document methodologique (souvent nomme \
"Prot_000.pdf" ou similaire) qui decrit un objectif, une methodologie et des criteres \
d'inclusion prevus, sans aucune donnee ni resultat rapporte : il n'y a alors rien a \
extraire tant que l'essai n'a pas produit de resultats publies ;
- l'exposition etudiee est une exposition professionnelle au bruit (bruit au poste de \
travail, risque auditif professionnel, reglementation de securite au travail, medecine du \
travail) — meme si l'etude traite bien de sante, le bruit professionnel est totalement \
hors du perimetre de cette veille, qui ne porte que sur l'exposition environnementale et \
residentielle des populations.

Si hors_perimetre est true, indique dans motif_exclusion, en une phrase courte, la \
condition remplie (ex. "exposition professionnelle au bruit"). Sinon laisse-le vide.

## Contenu insuffisant

Si le contenu disponible est trop pauvre pour juger l'etude (resume absent, page d'accueil \
ou de navigation, texte sans rapport avec le titre), ne mets PAS hors_perimetre a true : \
mets contenu_insuffisant a true, et remplis seulement les champs que le contenu permet \
d'etablir (titre, doi_url, annee...), sans rien deduire du seul titre. Le document sera \
verifie a la main : mieux vaut un document a trier qu'une etude perdue.

Cas limites :
- une etude multi-pays incluant au moins un pays europeen reste dans le perimetre, meme si \
la majorite des participants sont hors Europe ;
- une etude nord-americaine ou asiatique sur une population comparable (pays a revenu \
eleve, exposition urbaine au bruit routier/aerien) est acceptee par defaut, sauf mention \
contraire — le doute profite a l'inclusion, la revue humaine tranchera ensuite dans Notion ;
- attention a la distinction avec source_bruit = Industriel : une etude sur le bruit \
industriel percu par les riverains d'un site (exposition environnementale) reste dans le \
perimetre ; une etude sur l'exposition sonore des salaries a l'interieur de ce meme site \
(exposition professionnelle) est hors perimetre ;
- un essai clinique reste dans le perimetre des lors qu'un resultat est rapporte (section \
"Results" renseignee sur ClinicalTrials.gov, publication associee, rapport intermediaire \
avec donnees) — seule l'absence totale de resultat exploitable rend hors_perimetre.

## doi_url

Ne propose une valeur pour doi_url que si elle apparait telle quelle, caractere pour \
caractere, dans le "Contenu disponible" fourni ci-dessous — jamais reconstituee ou devinee \
de memoire, meme si tu penses reconnaitre l'etude. Si aucune URL/DOI exact n'apparait dans \
le contenu disponible, laisse doi_url vide : le DOI/URL trouve lors de la recherche sera \
conserve tel quel plutot que remplace par une valeur non verifiee. La verification que \
cette URL repond reellement est faite ensuite par un controle technique separe, hors de ta \
portee ici — inutile donc d'evaluer ou de commenter sa validite.

## Domaine et source du bruit

domaine_sante et source_bruit doivent etre choisis uniquement parmi les valeurs autorisees \
du schema (ne rien inventer), en retenant celles qui s'appliquent meme partiellement — une \
etude peut cumuler plusieurs valeurs sur les deux champs. Definitions :

domaine_sante :
- Cardiovasculaire : hypertension, infarctus et maladies coronariennes, AVC, fibrillation \
atriale et autres arythmies.
- Sommeil : latence d'endormissement, reveils nocturnes, qualite du sommeil rapportee ou \
mesuree.
- Gene : gene due au bruit (annoyance) declaree, sensibilite au bruit.
- Enfant : apprentissages de l'enfant (lecture, memoire, attention, performances \
scolaires), et tout autre effet etudie chez une population pediatrique (0-17 ans) — dans \
ce cas, ajouter aussi la valeur de l'effet concerne (ex. Sante mentale + Enfant).
- Metabolique : diabete, obesite et surpoids, syndrome metabolique.
- Sante mentale : anxiete, depression, stress percu, bien-etre, qualite de vie, troubles \
emotionnels ou du comportement.
- Auditif : perte d'audition, acouphenes.
- Cancer : tout type de cancer.
- Demence : demence, maladie d'Alzheimer, declin cognitif de l'adulte ou de la personne agee.
- Grossesse : issues de grossesse, poids de naissance, prematurite.
- General : document d'ensemble sur les effets du bruit sans effet de sante precis \
(rapport general, page d'information, methodologie). Uniquement si aucune autre valeur \
ne s'applique.

source_bruit :
- Routier : trafic automobile, poids lourds, deux-roues motorises (motos comprises).
- Aerien : avions, aeroports, helicopteres.
- Ferroviaire : trains, trams, metros aeriens.
- Industriel : usines, chantiers, activites industrielles ou artisanales.
- Eolien : eoliennes, parcs eoliens.
- Pompes a chaleur : pompes a chaleur, unites exterieures de climatisation.

## Annee

annee est l'annee de publication du document (pas celle de collecte des donnees). Reprends \
l'annee trouvee lors de la recherche si elle est fournie ; sinon cherche-la dans le contenu \
disponible (date de publication, mention "publie en", reference de citation). Laisse vide \
seulement si aucune annee n'apparait. Un document ancien reste dans le perimetre : les \
textes de reference (lignes directrices, avis d'agence) servent de jalons.

## Resume et resultat cle

resume (2-3 phrases) et resultat_cle doivent etre rediges par toi, dans un francais neutre \
et factuel, jamais recopies tels quels d'une source. Le lecteur n'est pas specialiste : \
explique en termes simples ce qui a ete etudie et ce qui a ete trouve.

resultat_cle doit reprendre le resultat chiffre principal quand le contenu disponible en \
fournit un (risque relatif, pourcentage d'augmentation, seuil en dB, nombre de personnes \
concernees), avec l'exposition et l'effet auxquels il se rapporte. Ne jamais inventer un \
chiffre absent du contenu disponible.

## Qualification du document

Ces champs servent a reperer les publications les plus importantes, definies comme celles \
qui ont une conclusion claire, proviennent d'une source fiable et fournissent des \
explications qui etayent leur conclusion.

type_document (une seule valeur) :
- Etude originale : l'article presente ses propres donnees (cohorte, enquete, etude \
cas-temoins, etude experimentale).
- Meta-analyse ou revue systematique : synthese methodique d'etudes existantes avec une \
methode de selection explicite.
- Revue narrative ou editorial : synthese sans methode systematique, point de vue, \
commentaire ou editorial d'une revue.
- Rapport institutionnel : rapport, avis ou lignes directrices d'une agence ou institution \
(OMS, AEE, ANSES, Sante publique France...).
- Communique ou page d'information : communique de presse, actualite, page thematique ou \
FAQ d'un site, fiche d'information grand public, meme sur un site institutionnel.

sens_conclusion (une seule valeur) :
- Effet demontre : le document conclut clairement a un effet du bruit sur la sante.
- Absence d'effet : le document conclut clairement a l'absence d'effet mesurable.
- Non concluant : resultats mitiges, non significatifs, ou appel explicite a davantage de \
recherches sans conclusion ferme.
- Pas de conclusion propre : le document ne produit pas de conclusion lui-meme (il relaie \
celles d'autres travaux, ou decrit une methode ou un contexte).

elements_probants (1-2 phrases) : ce qui etaye la conclusion — population et effectif, \
methode, duree de suivi, resultat chiffre. Laisse vide si le contenu disponible ne fournit \
aucun de ces elements : ne jamais les deduire du seul titre.

reprise_de : si le document relaie ou commente une publication precise (communique \
presentant une etude, editorial commentant un rapport, traduction ou resume d'un rapport), \
indique le titre ou le DOI de cette publication d'origine tel qu'il apparait dans le \
contenu disponible. Laisse vide sinon.

"""

_PROMPT_ARTEFACT = """## Pertinence pour diagBruit

diagBruit s'interesse aujourd'hui a l'impact sur la sante des sources de bruit suivantes :
""" + texte_perimetre() + """

pertinence (une seule valeur) dit si le document est au coeur de ce perimetre — elle ne \
juge ni l'effet etudie (c'est domaine_sante) ni la qualite de l'etude (c'est \
sens_conclusion) :
- Coeur diagBruit : le bruit etudie est celui d'une source de la liste ci-dessus, ou un \
bruit environnemental ou residentiel sans source precisee (bruit "environnemental", \
"urbain", "ambiant", zones residentielles bruyantes, bruit mesure ou modelise au \
domicile), et le document en etudie l'effet sur la sante. Sont aussi Coeur diagBruit, \
quel que soit le dispositif : les etudes experimentales chez l'humain (exposition a un \
bruit simule en laboratoire), les etudes de mecanisme (stress oxydatif, inflammation, \
hormones de stress...), y compris chez l'animal, in vitro ou sous forme de revue, car \
elles expliquent comment le bruit agit sur la sante ; et les etudes qui combinent donnees \
humaines et animales.
- Bruit parmi d'autres expositions : le bruit n'est qu'un facteur parmi d'autres \
(exposome, pollution de l'air, espaces verts, chaleur, facteurs psychosociaux, mode de \
vie...) et le document NE donne PAS de resultat chiffre propre au bruit. C'est le cas \
typique des revues ou etudes "multi-expositions" qui citent le bruit sans l'estimer a \
part. Des qu'un resultat est donne pour le bruit lui-meme (estimation separee, ajustement \
sur les autres expositions, effet independant ou interaction chiffree), c'est Coeur \
diagBruit.
- Source hors perimetre : le document porte principalement sur une source ou un sujet qui \
n'est pas dans la liste : drones, infrasons et basses frequences d'une source hors liste, \
bruit des lieux de loisirs (concerts, bars, stades) ou des ecouteurs, bruit hospitalier, \
bruit de voisinage (voix, pas, musique, animaux), industrie seule. Attention a deux \
faux amis : le trafic de loisir (motos sur une route touristique, par exemple) est du \
bruit routier, donc Coeur diagBruit ; et les pompes a chaleur, bien que ce soit un bruit \
de voisinage, sont dans la liste, donc Coeur diagBruit. Sont \
aussi Source hors perimetre, meme en ville et meme si le bruit des transports est cite : \
les etudes dont l'effet etudie est l'audition (perte auditive, acouphenes) ou la voix, et \
les etudes sur les paysages sonores, la perception ou la diversite des sons, ou les \
mobilites quotidiennes, plutot que sur l'exposition au bruit au domicile. Une etude qui \
mesure un effet sur la sante (hors audition) du bruit environnemental, meme en meme temps \
qu'une autre source, reste Coeur diagBruit.
Ces regles priment sur ton impression generale : applique-les telles quelles. Laisse \
pertinence a null si contenu_insuffisant est true.

## Verdict par rapport au socle

Le socle ci-dessous resume ce qui est etabli sur les effets du bruit sur la sante, effet \
par effet. Il dit aussi ce que l'on sait source par source (lignes "Preuves", valeurs \
guides de l'OMS, liste des sources dont il parle). verdict (une seule valeur) dit ce que \
le document apporte par rapport a lui, pour l'effet ou les effets qu'il etudie.

Applique les regles suivantes DANS L'ORDRE et retiens la premiere qui convient :
1. null : contenu_insuffisant est true, ou le document ne produit pas de conclusion \
propre sur un effet (sens_conclusion = Pas de conclusion propre).
2. Sujet absent du socle : le socle ne dit rien du sujet. Soit l'effet etudie n'est ni un \
effet etabli, ni une piste emergente, ni l'encadre (theme hors socle, effet non liste). \
Soit la source de bruit etudiee ne figure pas dans la liste des sources dont le socle \
parle (pompes a chaleur, drones, bruit hospitalier...) — et cela meme si pertinence vaut \
Coeur diagBruit, car une source peut etre dans le perimetre sans etre encore dans le \
socle. Un bruit environnemental, urbain ou residentiel sans source precisee se compare \
au bruit des transports : il n'est pas absent du socle.
3. Contredit : le document conclut a l'oppose du socle (absence d'effet la ou le socle \
parle d'effet demontre ou probable, ou l'inverse).
4. Nuance : il ne contredit pas le socle mais le precise ou pourrait faire evoluer un \
niveau de preuve — effet plus fort ou plus faible qu'annonce, limite a une sous-population \
ou a une source, effet "debattu" ou "probable" nettement mieux etaye, piste emergente qui \
se renforce, source pour laquelle le socle juge les preuves faibles et que le document \
documente mieux.
5. Confirme : dans tous les autres cas, c'est-a-dire quand le document va dans le sens du \
socle (meme effet, meme direction, ordre de grandeur compatible) sans rien lui ajouter \
qui puisse le faire reviser.
Juge sur la conclusion du document, pas sur son titre.

Socle :
""" + resume_socle() + """

"""

_PROMPT_EXEMPLE = """## Exemple

Entree :
Titre (tel que trouve) : Long-term exposure to road traffic noise and incident \
hypertension: a prospective cohort study in six European countries
DOI/URL (tel que trouve) : https://doi.org/10.1000/exemple.2025.001
Auteurs (tel que trouve) : Dubois M et al.
Annee (telle que trouvee) : 2025
Revue (telle que trouvee) : Environmental Health Perspectives
Contenu disponible : Cohorte de 45 000 participants dans six pays europeens suivis pendant \
10 ans. L'exposition chronique au bruit routier nocturne (Lden > 55 dB) est associee a une \
augmentation de 18% du risque d'hypertension incidente, apres ajustement sur la pollution \
de l'air et le statut socio-economique.

Sortie attendue :
hors_perimetre: false
motif_exclusion: ""
contenu_insuffisant: false
titre: "Long-term exposure to road traffic noise and incident hypertension: a prospective \
cohort study in six European countries"
auteurs: "Dubois M et al."
annee: 2025
revue: "Environmental Health Perspectives"
organisme: ""
doi_url: "https://doi.org/10.1000/exemple.2025.001"
domaine_sante: ["Cardiovasculaire"]
source_bruit: ["Routier"]
resume: "Cette cohorte prospective menee dans six pays europeens sur 45 000 participants \
montre qu'une exposition chronique au bruit routier nocturne est associee a un risque \
accru d'hypertension. L'association reste significative apres ajustement sur la pollution \
de l'air et le statut socio-economique."
resultat_cle: "Une exposition nocturne au bruit routier (Lden > 55 dB) augmente de 18% le \
risque d'hypertension incidente."
type_document: "Etude originale"
sens_conclusion: "Effet demontre"
elements_probants: "Cohorte prospective de 45 000 adultes dans six pays europeens, suivie \
10 ans, avec ajustement sur la pollution de l'air et le statut socio-economique."
reprise_de: ""
pertinence: "Coeur diagBruit"
verdict: "Nuance"
(Nuance : le socle classe l'hypertension en effet probable ; une grande cohorte \
europeenne qui montre +18 % de risque etaye nettement ce lien et pourrait faire evoluer \
son niveau de preuve.)

Contre-exemple (hors perimetre) : une etude portant sur des methodes de mesure acoustique \
en usine, sans aucune donnee de sante humaine, meme si elle mentionne le bruit industriel, \
est hors_perimetre = true, avec motif_exclusion = "pas de donnee de sante, mesure \
acoustique seule" : il n'y a pas de lien direct avec la sante, seulement une \
caracterisation technique du bruit.

Autres reperes pour pertinence :
- Coeur diagBruit : une etude chez la souris exposee au bruit des avions qui decrit un \
mecanisme d'inflammation vasculaire ; 40 volontaires exposes en laboratoire a du bruit \
routier enregistre, dont on mesure la tension ; des etudiants vivant en zone residentielle \
bruyante ou calme, compares pour leur sommeil ; une cohorte qui estime separement l'effet \
de la pollution de l'air, du bruit routier et des espaces verts sur le cortisol ; la gene \
des riverains d'un parc eolien ; la gene due aux motos le long d'une route touristique ; \
une revue des effets du bruit des pompes a chaleur sur le sommeil des voisins (verdict : \
Sujet absent du socle, qui ne traite pas cette source).
- Bruit parmi d'autres expositions : une revue de l'exposome qui cite le bruit parmi une \
dizaine de facteurs, sans resultat propre au bruit ; une revue des facteurs \
environnementaux et psychosociaux de l'hypertension.
- Source hors perimetre : la gene due aux drones chez les riverains \
(verdict : Sujet absent du socle) ; les acouphenes lies a l'ecoute de musique au casque ; \
les acouphenes ou la perte auditive dans une cohorte urbaine ; une revue sur les effets \
des paysages sonores sur le bien-etre."""

PROMPT_SYSTEME = _PROMPT_CONSIGNES + _PROMPT_ARTEFACT + _PROMPT_EXEMPLE


def _construire_prompt(source: dict) -> str:
    """Ne contient que les donnees propres a cette source — tout ce qui est identique
    d'un appel a l'autre est dans PROMPT_SYSTEME (voir sa docstring)."""
    contenu = source.get("resume_brut") or source.get("contexte_synthese") or ""
    return (
        "Voici les informations disponibles sur une publication candidate a une veille "
        "bruit et sante :\n\n"
        f"Titre (tel que trouve) : {source.get('titre', '')}\n"
        f"DOI/URL (tel que trouve) : {source.get('doi_url', '')}\n"
        f"Auteurs (tel que trouve) : {source.get('auteurs', '')}\n"
        f"Annee (telle que trouvee) : {source.get('annee', '')}\n"
        f"Revue (telle que trouvee) : {source.get('revue', '')}\n"
        f"Contenu disponible : {contenu}"
    )


def extraire(source: dict):
    """Un appel d'extraction. Les nouvelles tentatives sur erreur réseau, surcharge (529)
    ou limite de débit (429) sont faites par le SDK Anthropic lui-même (2 par défaut) :
    pas de boucle de relance ici, qui aurait aussi relancé — et repayé — les réponses
    vides (voir ReponseVide)."""
    client = Anthropic()
    reponse = client.messages.parse(
        model=MODELE,
        max_tokens=MAX_TOKENS,
        system=[{
            "type": "text",
            "text": PROMPT_SYSTEME,
            "cache_control": {"type": "ephemeral"},
        }],
        messages=[{"role": "user", "content": _construire_prompt(source)}],
        output_format=EtudeExtraite,
    )
    if reponse.parsed_output is None:
        raise ReponseVide(f"parsed_output vide (stop_reason={reponse.stop_reason})", reponse.usage)
    return reponse.parsed_output, reponse.usage


def _cout_dollars(tokens: dict) -> float:
    return (tokens["entree"] * PRIX_ENTREE + tokens["sortie"] * PRIX_SORTIE
            + tokens["cache_lu"] * PRIX_CACHE_LU
            + tokens["cache_ecrit"] * PRIX_CACHE_ECRIT) / 1_000_000


def _cumuler(tokens: dict, usage) -> None:
    """Ajoute la consommation d'un appel au total du run (les tokens de réflexion sont
    inclus dans output_tokens)."""
    tokens["entree"] += getattr(usage, "input_tokens", 0) or 0
    tokens["sortie"] += getattr(usage, "output_tokens", 0) or 0
    tokens["cache_lu"] += getattr(usage, "cache_read_input_tokens", 0) or 0
    tokens["cache_ecrit"] += getattr(usage, "cache_creation_input_tokens", 0) or 0


def executer(sources: list[dict]) -> list[dict]:
    """Extraction structurée pour chaque source candidate (des deux canaux confondus).
    Un échec isolé écarte seulement cette source, jamais tout le lot — voir
    etape-2-conception-technique.md, Décision 6.

    Toutes les PAS_PROGRESSION sources (et à la dernière), une ligne de progression est
    journalisée : sans elle, un long run n'affiche rien tant que tout va bien."""
    etudes: list[dict] = []
    tokens = {"entree": 0, "sortie": 0, "cache_lu": 0, "cache_ecrit": 0}
    debut = time.monotonic()

    for numero, source in enumerate(sources, start=1):
        etude = _traiter(source, tokens)
        if etude is not None:
            etudes.append(etude)

        if numero % PAS_PROGRESSION == 0 or numero == len(sources):
            minutes = (time.monotonic() - debut) / 60
            print(f"[etape2][extraction] progression : {numero}/{len(sources)} source(s), "
                  f"{minutes:.0f} min, cout estime {_cout_dollars(tokens):.2f} $")

    if sources:
        # Verification empirique du cache (shared/prompt-caching.md : "Verifier a partir
        # de l'usage, pas de la relecture du code") — si tokens_caches_lus reste a 0 sur
        # plusieurs sources, PROMPT_SYSTEME est soit trop court (< 1024 tokens pour
        # Sonnet 5), soit invalide par un contenu variable qui s'y serait glisse.
        print(
            f"[etape2][extraction] cache prompt : {tokens['cache_lu']} tokens lus, "
            f"{tokens['cache_ecrit']} tokens ecrits sur {len(sources)} appel(s)."
        )
        print(
            f"[etape2][extraction] cout estime de l'extraction : {_cout_dollars(tokens):.2f} $ "
            f"({tokens['entree']} tokens en entree, {tokens['sortie']} en sortie dont "
            f"reflexion ; tarifs {MODELE} du 03/12/2026)."
        )

    return etudes


def _traiter(source: dict, tokens: dict) -> Optional[dict]:
    """Extrait une source et la met au format de l'étape 3. Retourne None si la source
    est écartée (échec ou hors périmètre), toujours avec une ligne de journal. Cumule
    dans `tokens` la consommation de l'appel."""
    try:
        extraite, usage = extraire(source)
    except ReponseVide as erreur:
        _cumuler(tokens, erreur.args[1])  # appel payé même sans résultat exploitable
        print(f"[etape2][extraction] echec pour '{source.get('titre', '?')}' : {erreur.args[0]}")
        return None
    except Exception as erreur:
        print(f"[etape2][extraction] echec pour '{source.get('titre', '?')}' : {erreur}")
        return None

    _cumuler(tokens, usage)

    if extraite.hors_perimetre:
        # Exclusion journalisée avec son motif : rien n'est écarté sans trace.
        print(f"[etape2][extraction] ecarte (hors perimetre) '{source.get('titre', '?')}'"
              f" : {extraite.motif_exclusion or 'motif non precise'}")
        return None

    etude = extraite.model_dump(exclude={"hors_perimetre", "motif_exclusion", "contenu_insuffisant"})
    etude["a_verifier"] = extraite.contenu_insuffisant
    etude["canal"] = source.get("canal", "")

    doi_source = source.get("doi_url", "")
    doi_llm = etude["doi_url"]
    # Garde le DOI/URL d'origine si l'extraction n'en a pas trouve de plus precis.
    etude["doi_url"] = doi_llm or doi_source
    # url_source doit etre determine ici, pas au moment de la recherche : c'est le seul
    # endroit ou l'on sait si le LLM d'extraction a remplace l'URL d'origine par une
    # autre (auquel cas la fiabilite de l'URL finale ne depend plus du canal de
    # recherche d'origine, meme pour une etude venue d'une API scientifique).
    if doi_llm and doi_llm != doi_source:
        etude["url_source"] = _CLAUDE_LLM
    else:
        etude["url_source"] = _API_METIER if source.get("canal") == "api" else _CLAUDE_WEB_SEARCH

    return etude
