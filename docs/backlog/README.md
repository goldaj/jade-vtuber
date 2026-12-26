# Backlog opérationnel de Jade

## Reprise prioritaire

**26 décembre · DEV-101** — [Ordre des 24 gestes, six pilotes et conditions de recette](GESTUELLE.md).

Le tableau de [toutes les cartes](#vue-globale-ordonnée) conserve le rang et les cartes terminées. Pour choisir le prochain travail, vérifier le statut et les dépendances dans [DEV](01-DEVELOPPEMENT.md), [REC](02-RECETTE.md), [OPS](03-INSTALLATION-OPS.md) ou [ART](04-PRODUCTION-2D.md). Les lignes suivantes donnent un chemin de reprise au 22 décembre 2026. La demande courante du propriétaire passe en premier.

| Si la demande porte sur… | Premier travail utile | Point de contrôle |
| --- | --- | --- |
| Les dernières livraisons Android | REC-066 pour les sous-titres, REC-071 pour [les assemblages v60](../operations/handoffs/2026-12-22-codex-socquettes.md), [Rose poudré et les barrettes](../operations/handoffs/2026-12-22-codex-rose.md), le Dressing et la physique. Lire la [fiche de reprise](../operations/handoffs/2026-12-22-codex-reprise.md) avant de retoucher le modèle. | Distinguer version proposée et installée. Les essais physiques manquants ne justifient pas de réécrire les fonctions déjà intégrées. |
| Le prochain développement P0 | DEV-096. Examiner la fin de tour sur une pause suivie d’une reprise. Distinguer détection audio, transcription provisoire et délai de lecture. | Relier la preuve à REC-060. Préserver la fin des réponses de groupe. |
| La mémoire P0 | DEV-070 puis DEV-071. Qualifier les associations selon la personne, le projet et la nature du propos, puis vérifier les allusions ambiguës. | Réutiliser le classement de REC-057 et le fil de DEV-121. Contrôler les dépendances de DEV-071, dont DEV-066. |
| Une recette P0 en conditions réelles | REC-058 et REC-059 pour les règles et souvenirs à chaud. REC-060 pour les délais et annulations, REC-070 pour le volume. | Séparer classique et Live, téléphone et Discord. Ne pas rouvrir les validations acquises. |
| Le travail artistique P0 | ART-015 et ART-016. Relire le périmètre restant sur le corps et les dépendances de l’atelier. | [Source r21 active](../../jade-modeling/MODEL_GUIDE.md#sources-actuelles). Conserver les expressions acceptées. |

**Focus.** Limiter le travail parallèle à quelques cartes compatibles, trois à titre indicatif. Une carte commencée dans une session antérieure n’est pas automatiquement la tâche du jour. Avant toute clôture, appliquer la [Definition of Done](DEFINITION_OF_DONE.md).

**Validation propriétaire du 05/12/2026.** Expressions r21 validées sur téléphone et recette vocale terminée. **DEV-057 et REC-047 passent Done**. La phase corps d'ART-016 reste ouverte. [Développement](01-DEVELOPPEMENT.md#dev-057--intention-surprise-avec-parité-complète-p0) · [Recette vocale](02-RECETTE.md#rec-047--valider-la-continuité-de-jade-la-mémoire-et-les-outils-en-live-ancienne-dev-049) · [Production 2D](04-PRODUCTION-2D.md#art-016--expressions-et-animations-surprise-p0).

**Modèle de référence.** Le r21 est le seul modèle maintenu et recetté. Le r20 reste archivé. Depuis le 16/12, le lecteur Windows et le salon utilisent le r21 autonome. REC-067 poursuit la recette visuelle de DEV-001.

## Fil des conversations · 20 décembre 2026

[DEV-121](01-DEVELOPPEMENT.md) couvre la reprise d’un sujet et la distinction entre décision, proposition et question ouverte. [Exemples et limites de la reprise](../handbook/USER_GUIDE.md#reprendre-un-sujet-avec-jade) · [Passation](../operations/handoffs/2026-12-20-codex-fil-conversations.md). Les mesures plus larges de DEV-071 restent indépendantes.

## Lecture Web livrée le 20 décembre 2026

**Correctif Web également accepté sur develop à la version `675425b`.** Les [travaux complémentaires de DEV-112, DEV-113 et DEV-118](../operations/handoffs/2026-12-20-codex-contexte-web-dynamique.md) couvrent les refus de contexte, les pages dynamiques et les résultats Google dans les dialogues écrits et vocaux.

Les cartes DEV-111 à DEV-119 sont livrées. DEV-120 reste une évolution future pour les contributions Git. La [vue DEV](01-DEVELOPPEMENT.md#lecture-du-web) détaille les critères. [Journal et vérifications](../operations/handoffs/2026-12-20-codex-lecture-web.md). La recherche d’extraits REC-038 reste acquise. Le propriétaire a validé le fonctionnement du lecteur Web le 20 décembre 2026. [REC-072](02-RECETTE.md) est clôturée. La contribution Git par Jade reste à développer en DEV-120.

| Ordre | Résultat | Cartes d’origine |
| --- | --- | --- |
| P0 | Ouvrir une URL, restituer son contenu, passer au navigateur si nécessaire, dialoguer sur tous les supports | DEV-111 à 113 |
| P1 | Lire PDF et pages longues, naviguer, reprendre et comparer des sources, examiner les dépôts Git | DEV-114 à 116 |
| P2 | Interpréter des images, proposer une recherche locale, partager le lecteur par MCP et CLI, suivre les changements | DEV-117 à 119 |
| Futur | Proposer des modifications en branche et ouvrir des PR, y compris pour Jade | DEV-120 |

## Priorités du 16 décembre 2026

Le propriétaire a validé ces dix-neuf axes. Les cartes des [vues DEV](01-DEVELOPPEMENT.md), [ART](04-PRODUCTION-2D.md), [OPS](03-INSTALLATION-OPS.md) et [REC](02-RECETTE.md) portent seules le statut. Les références du tableau identifient le travail d’origine, y compris après un passage en REC. Le [journal de livraison](../operations/handoffs/2026-12-16-codex-evolution-jade.md) décrit le lot du 16 décembre.

| Ordre | Résultat pour Jade | Cartes d’origine |
| --- | --- | --- |
| P0 · 1 | Consulter ses règles et ses souvenirs tout juste confirmés en Live | REC-058, 059 et DEV-067 |
| P0 · 2 | Répondre dès la fin d’une phrase et terminer sa propre réponse | REC-060, 070, 068 et DEV-096 |
| P0 · 3 | Retrouver naturellement les souvenirs liés et pertinents | DEV-070, 071 |
| P1 · 4 | Développer ses choix, sa personnalité et son histoire | DEV-038, 059, 060, 065, 066 |
| P1 · 5 | Faire durer une émotion sans la figer | DEV-098 |
| P1 · 6 | Coordonner voix, regard, corps et intentions | DEV-097, 078, 079, 101 et REC-067 |
| P1 · 7 | Trouver sa place dans une conversation de groupe | DEV-076, 083 à 088 |
| P1 · 8 | Rester accessible indépendamment du PC | DEV-043 |
| P1 · 9 | S’occuper et faire évoluer son lieu de vie | DEV-063, 064 |
| P1 · 10 | Rester ancrée dans la pièce réelle | DEV-100 |
| P1 · 11 | Comprendre l’environnement et ses capacités | REC-061 et DEV-038, 031 |
| P1 · 12 | Ajuster l’effort de réflexion au besoin | DEV-099, 082 |
| P2 · 13 | Utiliser une application Android installable, résiliente et autonome | DEV-044, 107, REC-066, 069, OPS-018 |
| P2 · 14 | Accompagner les projets et faire des rapprochements | REC-062 à 065 |
| P2 · 15 | Agir sur le PC et le téléphone par les capacités disponibles | DEV-068, 069, 074, 077 |
| P2 · 16 | Varier les décors, les tenues et les poses | REC-071, ART-017 |
| P2 · 17 | Participer à une émission et à une partie | DEV-089, 090, 105 |
| P2 · 18 | Expliquer les coûts et ménager les ressources | DEV-104, 106 |
| P3 · 19 | Percevoir des scènes et mener des missions longues | DEV-033 à 035, 072, 073, 109, 110 |

**Exécution.** Commencer par les changements utiles que l’on peut vérifier avec l’existant. Pour chaque lot stable, sauvegarder le travail sur `develop`, vérifier les contrôles puis relancer une fois depuis PyCharm. Actualiser `main` uniquement sur demande explicite du propriétaire. Aucun nouveau coût, achat ou abonnement. La réouverture des sujets utiles lève les suspensions historiques dans cette limite. L’hébergement Jade reste conditionné à la capacité et à l’isolation sur le VPS existant. Les essais physiques sans matériel disponible restent à valider.

---

**Référence :** `goldaj/jade-vtuber` · branche `develop` · créé le 18 novembre 2026.
**Périmètre :** tâches identifiées pour livrer, installer, recetter et maintenir **la Jade déjà en chantier**. **Ne pas confondre** avec les [idées prospectives restantes](../ameliorations/README.md), qui restent un catalogue distinct, ni avec les archives historiques.


## Organisation retenue par le propriétaire

**Un backlog opérationnel unique et quatre vues de travail**, sans quatre listes indépendantes à synchroniser :

| Type | Vue | Objet | Nombre actuel |
| --- | --- | --- | ---: |
| `DEV` | [Développement](01-DEVELOPPEMENT.md) | Travaux de code, anomalies et développements déjà clôturés | 79 |
| `REC` | [Recette](02-RECETTE.md) | Acceptations des fonctionnalités codées, dont les anciennes cartes DEV déplacées | 71 |
| `OPS` | [Installation/Ops](03-INSTALLATION-OPS.md) | Préparer PC/Android, dépendances, comptes, sécurité, maintenance Git et passations | 17 |
| `ART` | [Production 2D](04-PRODUCTION-2D.md) | Finir le dessin/rig/physique/animations/export r21 | 17 |
| **Total** | | **Cartes uniques dans la vue priorisée. OPS-012 et REC-028 sont classées sans suite, hors vue** | **184** |

Le décompte porte sur les cartes canoniques uniques de la vue priorisée ; les rappels d’une carte dans les tableaux de preuves ne constituent pas des cartes supplémentaires.

**Definition of Done officielle :** [lire les règles de clôture](DEFINITION_OF_DONE.md). Toute carte n'est **Done** que si les cinq exigences sont satisfaites, dont validation explicite par **Codex (tous ses modèles et sous-agents) OU le propriétaire**, **au moins un des deux**. L'intervention humaine n'est plus obligatoire si Codex a validé. La présence du code ou d'une CI verte ne clôture pas à elle seule une recette physique.

Les sous-tâches de recette et les étapes matérielles restent séparées lorsqu'elles fournissent une preuve indépendante. Une anomalie constatée ouvre une carte `DEV` liée à `REC` ; pas de duplication du développement livré. Les fichiers thématiques sont **canoniques pour le détail et le statut de chaque carte** ; la présente vue fournit le classement global. Lorsqu'une carte change de priorité, mettre à jour le détail puis le rang ici.

**Règle simple du propriétaire (21/11/2026) :** si une fonctionnalité est déjà développée et que seule son acceptation reste à faire, une **seule carte REC** porte le statut `À valider`. Pas de double suivi DEV Done / REC À valider. Anciens identifiants : `DEV-011 → REC-026`, `DEV-015 → REC-027`, `DEV-016 → REC-028`, `DEV-017 → REC-029`, `DEV-018 → REC-030`, puis `DEV-053 → REC-053` le 27/11/2026. Les cartes DEV encore à développer, bloquées ou Done restent inchangées.

## Deux jalons produit

### A · Jade actuelle opérationnelle

Une instance `--all-channels` réellement utilisable, son, Discord écrit/vocal, Twitch, micro PC, accès HTTP local et PWA Android, mémoire selon l’identité du canal et rendu mobile r21, avec tests des audiences, des coupures, du coût et des limites constatées. **La finition artistique finale du r21 n’est pas bloquante pour ce jalon.** Le renderer Windows historique r20 reste présent sans maintenance ni recette ; son raccordement r21 est suivi dans DEV-001. Les suspensions de recette existantes restent applicables. Une preuve matérielle reste à collecter ; les fonctionnalités sont néanmoins codées dans `develop`.

### B · Jade visuellement aboutie

Modèle r21 plein pied utilisable, rig/physique, dix-huit motions de réponse déjà livrées, bundle exporté, intégration au runtime et calibration VTube Studio avec vérifications visuelles. Surprise ajoutera deux motions lors de sa réalisation. Le travail peut progresser en parallèle du jalon A ; ne jamais effacer ni dévaloriser les checkpoints natifs v30/v31.

## Priorisation : valeur métier et dépendances

**P0** = débloque l'usage réel de la version actuelle ou traite un risque immédiat de confidentialité/fiabilité. **P1** = fort impact sur les fonctions importantes ou livraison r21. **P2** = améliorations utiles mais non indispensables au jalon A, ainsi que l'entretien, la documentation, les démonstrations et la gouvernance.

Le tri vise d'abord l'utilisabilité, puis le nombre de canaux concernés, l'impact d'un échec, les dépendances et seulement ensuite l'effort. **Le rang est une proposition de séquencement, pas un planning de sprint ni une permission de passer outre les prérequis.** Une carte conditionnelle (`DEV-002`, `DEV-003`) n'est pas une preuve qu'un bug s'est produit.

## Vue globale ordonnée

### P0 · 38 tâches

| Rang | ID | Jalon | Tâche | Vue |
| ---: | --- | --- | --- | --- |
| 1 | DEV-111 | A | Ouvrir et structurer une URL | [DEV](01-DEVELOPPEMENT.md) |
| 2 | DEV-112 | A | Rendre avec Chromium à la demande | [DEV](01-DEVELOPPEMENT.md) |
| 3 | DEV-113 | A | Raccorder le lecteur à Jade | [DEV](01-DEVELOPPEMENT.md) |
| 4 | DEV-096 | Transverse | Adapter les fins de tour à la conversation | [DEV](01-DEVELOPPEMENT.md) |
| 5 | DEV-070 | Transverse | Associations entre souvenirs | [DEV](01-DEVELOPPEMENT.md) |
| 6 | DEV-071 | Transverse | Utilisation instinctive et naturelle des souvenirs | [DEV](01-DEVELOPPEMENT.md) |
| 7 | ART-015 | B | Refondre les visages expressifs manga pour chaque intention | [ART](04-PRODUCTION-2D.md#art-015--refonte-des-visages-expressifs-manga-pour-chaque-intention-p0) |
| 8 | ART-016 | B | Produire les expressions et animations Surprise A/B sur r21 | [ART](04-PRODUCTION-2D.md#art-016--expressions-et-animations-surprise-p0) |
| 9 | REC-058 | Transverse | Permettre à Jade de consulter ses règles de style pendant une session Live active | [REC](02-RECETTE.md) |
| 10 | REC-059 | Transverse | Rendre les nouvelles mémoires immédiatement accessibles dans la même session GPT-Live | [REC](02-RECETTE.md) |
| 11 | REC-060 | A | Harmoniser les deadlines TTS, lecture audio et annulation (LAT-10) | [REC](02-RECETTE.md) |
| 12 | REC-070 | Transverse | Augmenter fortement le volume de parole de Jade par traitement logiciel | [REC](02-RECETTE.md) |
| 13 | OPS-005 | A | Préparer la configuration privée de tous les connecteurs | [OPS](03-INSTALLATION-OPS.md) |
| 14 | OPS-007 | A | Préparer le chemin microphone et lecture audio | [OPS](03-INSTALLATION-OPS.md) |
| 15 | REC-001 | A | Démarrer Jade entière en une instance | [REC](02-RECETTE.md) |
| 16 | REC-004 | A | Microphone PC réel | [REC](02-RECETTE.md) |
| 17 | REC-005 | A | Isolation des sorties et confidentialité | [REC](02-RECETTE.md) |
| 18 | DEV-004 | A | Masquer les réponses privées dans les sous-titres OBS | [DEV](01-DEVELOPPEMENT.md) |
| 19 | DEV-057 | Transverse | Ajouter l’intention Surprise avec la même parité que les neuf intentions existantes | [DEV](01-DEVELOPPEMENT.md#dev-057--intention-surprise-avec-parité-complète-p0) |
| 20 | ART-013 | B | Animer les oreilles au souffle et selon les sept intentions | [ART](04-PRODUCTION-2D.md) |
| 21 | OPS-001 | A | Sécuriser l'état local avant intervention | [OPS](03-INSTALLATION-OPS.md) |
| 22 | OPS-002 | A | Mettre à jour develop et les assets LFS | [OPS](03-INSTALLATION-OPS.md) |
| 23 | OPS-003 | A | Installer/contrôler le socle Windows | [OPS](03-INSTALLATION-OPS.md) |
| 24 | OPS-004 | A | Installer/actualiser le launcher réel | [OPS](03-INSTALLATION-OPS.md) |
| 25 | OPS-006 | A | Exécuter la validation technique locale | [OPS](03-INSTALLATION-OPS.md) |
| 26 | OPS-008 | A | Préparer Discord texte/vocal et DAVE | [OPS](03-INSTALLATION-OPS.md) |
| 27 | REC-002 | A | Discord écrit et messages privés | [REC](02-RECETTE.md) |
| 28 | DEV-019 | A | Rétablir les conversations écrites privées Discord avec identité propre à chaque auteur | [DEV](01-DEVELOPPEMENT.md) |
| 29 | REC-003 | A | Discord vocal réel | [REC](02-RECETTE.md) |
| 30 | REC-026 | A | Demandes naturelles de souvenir et choix autonome L2/L3/Core par Jade | [REC](02-RECETTE.md) |
| 31 | REC-008 | A | Commandes silence/reprise et interruption | [REC](02-RECETTE.md) |
| 32 | REC-006 | A | PCM Discord progressif sous --all-channels | [REC](02-RECETTE.md) |
| 33 | REC-007 | A | Repli WAV et absence de double diffusion | [REC](02-RECETTE.md) |
| 34 | REC-009 | A | Arbitrage multi-conversations | [REC](02-RECETTE.md) |
| 35 | REC-010 | A | Latence et coût d'une session réelle | [REC](02-RECETTE.md) |
| 36 | DEV-003 | A | Supprimer la lecture locale du repli WAV Discord vocal | [DEV](01-DEVELOPPEMENT.md) |
| 37 | REC-034 | Transverse | Mesure de latence de bout en bout et coût par tour | [REC](02-RECETTE.md) |
| 38 | DEV-101 | B | Piloter volontairement la gestuelle en couches | [DEV](01-DEVELOPPEMENT.md) |

### P1 · 98 tâches

| Rang | ID | Jalon | Tâche | Vue |
| ---: | --- | --- | --- | --- |
| 39 | DEV-114 | A | Parcourir réellement toutes les sections et les PDF | [DEV](01-DEVELOPPEMENT.md) |
| 40 | DEV-115 | A | Approfondir et recouper | [DEV](01-DEVELOPPEMENT.md) |
| 41 | DEV-116 | A | Examiner des dépôts Git et proposer des changements | [DEV](01-DEVELOPPEMENT.md) |
| 42 | REC-072 | A | Écouter une lecture Web réelle sur Android puis Discord en GPT-Live | [REC](02-RECETTE.md) |
| 43 | DEV-097 | Transverse | Rendre les réponses expressives au fil de la phrase | [DEV](01-DEVELOPPEMENT.md) |
| 44 | DEV-076 | Transverse | Compréhension des interpellations et du moment d’intervenir en groupe | [DEV](01-DEVELOPPEMENT.md) |
| 45 | DEV-088 | Transverse | Sessions conversationnelles multicanales | [DEV](01-DEVELOPPEMENT.md) |
| 46 | DEV-060 | Transverse | Son évolution individuelle (ancienne NEW-37) | [DEV](01-DEVELOPPEMENT.md) |
| 47 | DEV-098 | Transverse | Faire évoluer l’humeur de Jade dans la durée | [DEV](01-DEVELOPPEMENT.md) |
| 48 | DEV-038 | Transverse | Conscience des capacités et initiative autonome de Jade (NEW-38) | [DEV](01-DEVELOPPEMENT.md) |
| 49 | DEV-099 | Transverse | Choisir la profondeur de réflexion et les outils utiles | [DEV](01-DEVELOPPEMENT.md) |
| 50 | DEV-078 | B | Abstraction du corps 2D et 3D | [DEV](01-DEVELOPPEMENT.md) |
| 51 | DEV-059 | B | Ses propres choix | [DEV](01-DEVELOPPEMENT.md) |
| 52 | DEV-063 | B | Les occupations | [DEV](01-DEVELOPPEMENT.md) |
| 53 | DEV-064 | B | Persistance du décor | [DEV](01-DEVELOPPEMENT.md) |
| 54 | DEV-065 | Transverse | Histoire commune de Jade et Goldaj | [DEV](01-DEVELOPPEMENT.md) |
| 55 | DEV-100 | B | Relier le corps 3D à la pièce réelle | [DEV](01-DEVELOPPEMENT.md) |
| 56 | DEV-043 | Transverse | Maintenir les fonctions de Jade sur un VPS quand le PC est éteint | [DEV](01-DEVELOPPEMENT.md#dev-043--service-jade-indépendant-du-pc) |
| 57 | DEV-086 | Transverse | Événements internes canoniques et versionnés (NRM-01 à 06) | [DEV](01-DEVELOPPEMENT.md) |
| 58 | DEV-087 | Transverse | Routeur centralisé des sorties (RTE-01) | [DEV](01-DEVELOPPEMENT.md) |
| 59 | DEV-089 | Transverse | Mode Stream classique Twitch écrit et Discord vocal | [DEV](01-DEVELOPPEMENT.md) |
| 60 | ART-012 | B | Importer, calibrer et recetter r21 dans VTube Studio | [ART](04-PRODUCTION-2D.md) |
| 61 | DEV-066 | Transverse | Identité indépendante du LLM | [DEV](01-DEVELOPPEMENT.md) |
| 62 | DEV-068 | Transverse | Configuration à chaud par Jade | [DEV](01-DEVELOPPEMENT.md) |
| 63 | DEV-069 | Transverse | Architecture des actions, permissions et approbations (NEW-06/08) | [DEV](01-DEVELOPPEMENT.md) |
| 64 | DEV-083 | Transverse | Orchestration des tours, diffusion et annulation (RTE-05/08) | [DEV](01-DEVELOPPEMENT.md) |
| 65 | DEV-085 | Transverse | Ignorer les entrées pendant une réponse classique ; Twitch oral | [DEV](01-DEVELOPPEMENT.md) |
| 66 | DEV-079 | Transverse | Abstraction de l’identité vocale | [DEV](01-DEVELOPPEMENT.md) |
| 67 | REC-036 | Transverse | Personnalité évolutive durable et contrôlée | [REC](02-RECETTE.md) |
| 68 | REC-056 | B | Valider le décor synchronisé sur Android | [REC](02-RECETTE.md#rec-056--ambiances-synchronisées-des-trois-pièces) |
| 69 | REC-054 | Transverse | Valider le lancement et le pilotage mobile sur toutes les branches origin | [REC](02-RECETTE.md) |
| 70 | REC-057 | Transverse | Vérifier le contexte et le rappel pondéré sur tous les canaux | [REC](02-RECETTE.md#rec-057--contexte-et-rappel-pondéré) |
| 71 | REC-061 | A | Donner à Jade accès à la position géographique exacte du téléphone | [REC](02-RECETTE.md) |
| 72 | REC-067 | B | Raccorder le r21 autonome aux lanceurs Windows et à la PWA | [REC](02-RECETTE.md) |
| 73 | REC-068 | Transverse | Tracer séparément destinations prévues, confirmations transport et fins de lecture audio | [REC](02-RECETTE.md) |
| 74 | DEV-090 | Transverse | Compatibilité du mode Stream avec GPT Live Discord | [DEV](01-DEVELOPPEMENT.md) |
| 75 | REC-012 | A | Twitch IRC réel | [REC](02-RECETTE.md) |
| 76 | DEV-006 | A | Décorréler VTS de la voix | [DEV](01-DEVELOPPEMENT.md) |
| 77 | REC-042 | A | Valider le vrai push-to-talk mobile | [REC](02-RECETTE.md) |
| 78 | REC-044 | A | Valider le socle Live, les accès privés et la configuration par canal | [REC](02-RECETTE.md) |
| 79 | REC-045 | A | Valider les arrêts Live, le kill Android et la clôture fournisseur | [REC](02-RECETTE.md) |
| 80 | REC-046 | A | Observer l’usage Live et mesurer coût, latence et batterie sans plafond mobile | [REC](02-RECETTE.md) |
| 81 | REC-047 | Transverse | Valider la continuité de Jade, la mémoire et les outils en Live | [REC](02-RECETTE.md) |
| 82 | REC-048 | A | Valider la capture Live, le pré-roll, les pauses et les interruptions sur Redmi | [REC](02-RECETTE.md) |
| 83 | REC-049 | A | Valider le chat, les documents, la lecture et les avatars en Live | [REC](02-RECETTE.md) |
| 84 | REC-050 | A | Valider Config ON/OFF et les transitions classique/Live | [REC](02-RECETTE.md) |
| 85 | REC-052 | A | Valider Friponne avec l’avatar r21 sur mobile et dans Discord Live | [REC](02-RECETTE.md#rec-052--voix-friponne-avec-lavatar-de-jade-ancienne-dev-041) |
| 86 | REC-031 | Transverse | Conscience unique et actions intercanaux autorisées | [REC](02-RECETTE.md) |
| 87 | REC-033 | Transverse | Préchargement mémoire déclenché par la présence autorisée | [REC](02-RECETTE.md) |
| 88 | REC-021 | A | Mémoire SQLite, Core et autobiographie | [REC](02-RECETTE.md) |
| 89 | DEV-012 | A | Rendre Jade consciemment actrice de ses écritures mémoire L2/L3 | [DEV](01-DEVELOPPEMENT.md) |
| 90 | REC-025 | A | Sauvegarde/restauration et suppression ciblée | [REC](02-RECETTE.md) |
| 91 | OPS-009 | A | Configurer Tailscale Serve privé | [OPS](03-INSTALLATION-OPS.md) |
| 92 | REC-014 | A | PWA Android texte et authentification | [REC](02-RECETTE.md) |
| 93 | OPS-010 | A | Installer les dépendances Live2D Web de la PWA | [OPS](03-INSTALLATION-OPS.md) |
| 94 | REC-019 | A | Avatar Web Android r20 | [REC](02-RECETTE.md) |
| 95 | REC-015 | A | PWA Android voix et micro | [REC](02-RECETTE.md) |
| 96 | REC-016 | A | PWA arrière-plan, connexion et réseau mobile | [REC](02-RECETTE.md) |
| 97 | REC-017 | A | TTS mobile désactivé | [REC](02-RECETTE.md) |
| 98 | OPS-011 | A | Préparer OAuth et authentification Twitch | [OPS](03-INSTALLATION-OPS.md) |
| 99 | REC-013 | A | API HTTP locale authentifiée | [REC](02-RECETTE.md) |
| 100 | REC-011 | A | Voix Étincelle et sept intentions | [REC](02-RECETTE.md) |
| 101 | REC-018 | A | Avatar r20 Windows en rendu réel | [REC](02-RECETTE.md) |
| 102 | REC-020 | A | Variantes d'intention A/B | [REC](02-RECETTE.md) |
| 103 | ART-014 | B | Valider les expressions et animations Triste et Colère | [ART](04-PRODUCTION-2D.md#art-014--expressions-et-animations-triste-et-colère-p1) |
| 104 | REC-053 | Transverse | Valider Triste et Colère et la non-régression des sept intentions sur r21 | [REC](02-RECETTE.md#rec-053--intentions-triste-et-colère-sur-r21-ancienne-dev-053) |
| 105 | REC-022 | A | Liaisons des comptes Discord/Twitch avec Goldaj | [REC](02-RECETTE.md) |
| 106 | REC-023 | A | Résilience des canaux et arrêt propre | [REC](02-RECETTE.md) |
| 107 | DEV-002 | A | Afficher le modèle r20 dans la PWA | [DEV](01-DEVELOPPEMENT.md) |
| 108 | ART-001 | B | Aligner la reprise Codex avec le v32 local et les MCP | [ART](04-PRODUCTION-2D.md) |
| 109 | ART-002 | B | Identifier et sécuriser les sources r20/r21 | [ART](04-PRODUCTION-2D.md) |
| 110 | ART-003 | B | Obtenir un atlas plein pied fidèle au v31 | [ART](04-PRODUCTION-2D.md) |
| 111 | ART-004 | B | Réparer les raccords cheveux, épaules, cou et vêtements | [ART](04-PRODUCTION-2D.md) |
| 112 | ART-005 | B | Corriger le clignement et les yeux | [ART](04-PRODUCTION-2D.md) |
| 113 | ART-006 | B | Finaliser tête, regard et rig du corps plein pied | [ART](04-PRODUCTION-2D.md) |
| 114 | ART-007 | B | Finaliser les physiques cheveux, oreilles et vêtements | [ART](04-PRODUCTION-2D.md) |
| 115 | ART-008 | B | Créer idle, expressions et règles de transitions r21 | [ART](04-PRODUCTION-2D.md) |
| 116 | ART-009 | B | Créer 14 motions corporelles originales | [ART](04-PRODUCTION-2D.md) |
| 117 | ART-010 | B | Réconcilier les sources éditables KRA/PSD avec le rig r21 | [ART](04-PRODUCTION-2D.md) |
| 118 | ART-011 | B | Créer le bundle r21 versionné et réutilisable | [ART](04-PRODUCTION-2D.md) |
| 119 | DEV-005 | A | Supprimer le TTS des réponses Discord/Twitch/HTTP écrites | [DEV](01-DEVELOPPEMENT.md) |
| 120 | DEV-007 | A | Partager le pool Realtime TTS entre PCM et WAV | [DEV](01-DEVELOPPEMENT.md) |
| 121 | DEV-008 | A | Mesurer les durées multi-canaux sans donnée privée | [DEV](01-DEVELOPPEMENT.md) |
| 122 | DEV-009 | A | Stabiliser le test micro de bout en bout avec Rubber Band installé (passation) | [DEV](01-DEVELOPPEMENT.md) |
| 123 | DEV-013 | ECO | Contexte 24 h sélectif et curation par lots (ECO-01/02/03) | [DEV](01-DEVELOPPEMENT.md) |
| 124 | DEV-014 | ECO | Repères de personnalité depuis souvenirs consentis (ECO-04) | [DEV](01-DEVELOPPEMENT.md) |
| 125 | REC-027 | ECO | Sélection sociale hybride facultative avec plafond USD de classification (ECO-05/06) | [REC](02-RECETTE.md) |
| 126 | REC-029 | ECO | WebSocket PCM montant / TTS sortant / sécurité et repli WAV (ECO-08/10) | [REC](02-RECETTE.md) |
| 127 | REC-030 | ECO | Interruption du flux mobile et évolution de la fin de prise (ECO-09) | [REC](02-RECETTE.md) |
| 128 | REC-038 | A | Recherche Internet autonome, contrôlée et fournisseur interchangeable | [REC](02-RECETTE.md) |
| 129 | DEV-027 | A | Suspendre réellement le rendu Live2D mobile lorsqu'il n'est pas visible | [DEV](01-DEVELOPPEMENT.md) |
| 130 | DEV-029 | A | Hystérésis du rendu Live2D mobile et reprise visuelle cohérente (VIS-07) | [DEV](01-DEVELOPPEMENT.md) |
| 131 | REC-041 | B | Valider le zoom et le déplacement tactile de Jade r21 | [REC](02-RECETTE.md) |
| 132 | DEV-054 | A | Activer Live par défaut sur mobile sans plafond financier et expliquer les indisponibilités | [DEV](01-DEVELOPPEMENT.md) |
| 133 | DEV-055 | A | Corriger le contrat d’ouverture Live et l’affichage de son arrêt | [DEV](01-DEVELOPPEMENT.md) |
| 134 | DEV-056 | Transverse | Horodater à la seconde toutes les mémoires et conserver ces dates lors de leur restitution à Jade | [DEV](01-DEVELOPPEMENT.md#dev-056--horodatage-à-la-seconde-de-toutes-les-mémoires-p1) |
| 135 | DEV-067 | Transverse | Apprentissage durable par corrections du propriétaire (NEW-18) | [DEV](01-DEVELOPPEMENT.md) |
| 136 | DEV-121 | Transverse | Garder le fil des conversations | [DEV](01-DEVELOPPEMENT.md) |

### P2 · 39 tâches

| Rang | ID | Jalon | Tâche | Vue |
| ---: | --- | --- | --- | --- |
| 137 | DEV-117 | B | Observer visuellement une page | [DEV](01-DEVELOPPEMENT.md) |
| 138 | DEV-118 | B | Fournisseur SearXNG facultatif, CLI et MCP | [DEV](01-DEVELOPPEMENT.md) |
| 139 | DEV-119 | B | Suivre les pages choisies | [DEV](01-DEVELOPPEMENT.md) |
| 140 | DEV-044 | A | Livrer une application mobile Android installable | [DEV](01-DEVELOPPEMENT.md#dev-044--application-android-installable) |
| 141 | DEV-074 | Transverse | Contrôle personnalisé du PC | [DEV](01-DEVELOPPEMENT.md) |
| 142 | DEV-077 | A | Contrôle personnalisé du téléphone | [DEV](01-DEVELOPPEMENT.md) |
| 143 | DEV-104 | Transverse | Chiffrer l’usage par fonctionnalité et par tour | [DEV](01-DEVELOPPEMENT.md) |
| 144 | DEV-105 | Transverse | Animer une partie ou une émission | [DEV](01-DEVELOPPEMENT.md) |
| 145 | DEV-106 | B | Adapter la charge du rendu aux appareils actifs | [DEV](01-DEVELOPPEMENT.md) |
| 146 | DEV-107 | Transverse | Maintenir le même fil après une panne ou un changement de réseau | [DEV](01-DEVELOPPEMENT.md) |
| 147 | DEV-031 | Transverse | Jade explique ses indisponibilités sans nouvelle génération IA | [DEV](01-DEVELOPPEMENT.md) |
| 148 | DEV-075 | Transverse | Portefeuille d’investissement virtuel autonome | [DEV](01-DEVELOPPEMENT.md) |
| 149 | DEV-080 | Transverse | Génération d’images à la demande | [DEV](01-DEVELOPPEMENT.md) |
| 150 | DEV-084 | Transverse | Concurrence et arbitrage des conversations (RTE-06/07) | [DEV](01-DEVELOPPEMENT.md) |
| 151 | DEV-082 | Transverse | Contrats de fournisseurs échangeables (ancien ARC-13, périmètre résiduel) | [DEV](01-DEVELOPPEMENT.md) |
| 152 | ART-017 | B | Préparer tenues, accessoires, postures et poses de mains | [ART](04-PRODUCTION-2D.md) |
| 153 | OPS-018 | Transverse | Distribuer les mises à jour et conserver une version de repli | [OPS](03-INSTALLATION-OPS.md) |
| 154 | REC-035 | Transverse | Compréhension des échanges de groupe et des destinataires | [REC](02-RECETTE.md) |
| 155 | REC-024 | A | Seule Démo Express distribuée | [REC](02-RECETTE.md) |
| 156 | REC-055 | B | Vérifier le Carré fleuri en conversation sur Android | [REC](02-RECETTE.md#rec-055--coiffure-r21-en-conversation) |
| 157 | REC-062 | Transverse | Mode incubation orale | [REC](02-RECETTE.md) |
| 158 | REC-063 | Transverse | Registre des prédictions | [REC](02-RECETTE.md) |
| 159 | REC-064 | Transverse | Connaissance en lecture seule de son code source | [REC](02-RECETTE.md) |
| 160 | REC-065 | Transverse | Relier les connaissances de plusieurs projets | [REC](02-RECETTE.md) |
| 161 | REC-066 | A | Sous-titres synchronisés des paroles de Jade dans l'application mobile (NEW-29) | [REC](02-RECETTE.md) |
| 162 | REC-069 | Transverse | Permettre une connexion mobile indépendante du PC | [REC](02-RECETTE.md) |
| 163 | REC-071 | B | Valider les ambiances des pièces, les essayages et les mouvements du r21 | [REC](02-RECETTE.md) |
| 164 | REC-032 | Transverse | Rappel et exploration globale des souvenirs pertinents | [REC](02-RECETTE.md) |
| 165 | OPS-015 | B | Étudier les redondances artistiques et outils inutiles | [OPS](03-INSTALLATION-OPS.md) |
| 166 | OPS-016 | Transverse | Vérifier secrets historiques, LFS, licences et provenance | [OPS](03-INSTALLATION-OPS.md) |
| 167 | OPS-014 | Transverse | Auditer les branches divergentes | [OPS](03-INSTALLATION-OPS.md) |
| 168 | OPS-013 | Transverse | Nettoyer les branches déjà intégrées | [OPS](03-INSTALLATION-OPS.md) |
| 169 | OPS-017 | Transverse | Réviser les protections de branches et fermer les passations | [OPS](03-INSTALLATION-OPS.md) |
| 170 | DEV-010 | B | Animer en calques indépendants le rideau, les ombres et la vapeur de la PWA | [DEV](01-DEVELOPPEMENT.md) |
| 171 | REC-037 | Transverse | Depuis Android : mettre à jour develop, redémarrer la session PyCharm Run et consulter ses logs | [REC](02-RECETTE.md) |
| 172 | REC-039 | A | Recetter les fichiers téléchargeables PWA et Discord, texte et voix (UX-19) | [REC](02-RECETTE.md) |
| 173 | DEV-036 | Transverse | Rappels persistants, Discord et notifications push Android | [DEV](01-DEVELOPPEMENT.md) |
| 174 | REC-040 | A | Recetter la navigation, les rappels, l'icône et la chambre immersive | [REC](02-RECETTE.md) |
| 175 | REC-051 | A | Valider le Live Discord automatique et la désactivation complète | [REC](02-RECETTE.md#rec-051--live-discord-automatique-et-interrupteur-global-ancienne-dev-052) |

### P3 · 9 tâches

| Rang | ID | Jalon | Tâche | Vue |
| ---: | --- | --- | --- | --- |
| 176 | DEV-120 | B | Préparer une contribution Git à partir d’une analyse | [DEV](01-DEVELOPPEMENT.md) |
| 177 | DEV-033 | A | Permettre à Jade de recevoir des images fixes (PER-01) | [DEV](01-DEVELOPPEMENT.md) |
| 178 | DEV-034 | A | Permettre à Jade de comprendre les contenus d'images (PER-02) | [DEV](01-DEVELOPPEMENT.md) |
| 179 | DEV-035 | A | Permettre à Jade de réagir à une image dans la conversation (PER-03) | [DEV](01-DEVELOPPEMENT.md) |
| 180 | DEV-072 | Transverse | Tâches longues en arrière-plan parallèles aux conversations (NEW-21) | [DEV](01-DEVELOPPEMENT.md) |
| 181 | DEV-109 | Transverse | Comprendre le mouvement à partir d’images utiles | [DEV](01-DEVELOPPEMENT.md) |
| 182 | DEV-110 | Transverse | Préparer un moteur local interchangeable | [DEV](01-DEVELOPPEMENT.md) |
| 183 | DEV-073 | Transverse | Création d’automatismes personnalisés | [DEV](01-DEVELOPPEMENT.md) |
| 184 | REC-043 | B | Valider la réaction de Jade r21 aux secousses | [REC](02-RECETTE.md) |

### Décisions classées sans suite (hors liste de priorisation)

**OPS-012 (P1, 22/11/2026)** : sauvegarde SQLite préalable aux migrations ou recettes mémoire **abandonnée sur décision du propriétaire**, sans reprise prévue à court terme. Les recettes automatisées REC-021/REC-025 ont été exécutées avec succès sur bases fictives, sans preuve d'une sauvegarde réelle de la base privée. La carte reste historiquement traçable dans la [vue OPS](03-INSTALLATION-OPS.md), mais n'est plus une tâche active et ne conditionne plus les recettes ouvertes.

**REC-028 (P1, 27/11/2026)**. Le propriétaire retire l’accueil automatique à l’entrée du salon Discord. Les observations du 21/11 restent dans la [vue REC](02-RECETTE.md).

## Workflow et statut canonique

**Règle de tri des recettes (décision propriétaire du 21/11/2026) :** automatisable → `À faire` / `En cours` puis preuves ; non automatisable dans l'environnement autorisé → **`À valider` directement** avec protocole manuel et limites renseignés. `À valider` n'affirme pas une recette réussie et ne vaut jamais `Done`. Les dépendances réellement bloquantes restent `Bloqué`. [Règle détaillée](DEFINITION_OF_DONE.md#application-par-type-de-carte).

La [Definition of Done officielle](DEFINITION_OF_DONE.md) est obligatoire sur **DEV, REC, OPS et ART**. La colonne **Statut** de chaque vue thématique est la **seule source de vérité opérationnelle du statut** ; ce tableau central est une vue de priorités. Chaque carte conserve aussi une *situation initiale* (à recetter, besoin de PC, conditionnelle, etc.), qui n'est pas son avancement.

| Statut | Règle |
| --- | --- |
| **À qualifier** | Fait matériel, périmètre ou anomalie encore à établir. |
| **À faire** | Travail recensé mais non démarré ; prérequis parfois manquants. |
| **En cours** | Réalisation ou tests réellement engagés. |
| **À valider** | Validation Codex **OU** propriétaire attendue ; pour les cartes `REC` non automatisables, **test manuel à exécuter** et décision attendue, sans prétendre disposer déjà des preuves. |
| **Bloqué** | Dépendance empêchant de progresser ou suspension explicite du propriétaire, avec cause et condition de reprise ; ne signifie pas échec. |
| **Done** | Cinq conditions de la [DoD](DEFINITION_OF_DONE.md) réunies, dont validation positive par au moins un des deux validateurs autorisés. |
| **Classée sans suite** | Cas devenu sans objet, abandonné ou non reproductible, avec justification ; ne vaut **pas** Done. |

**La revue Codex doit être une passe explicite, distincte de la réalisation.** Les modèles Terra/Astra/Sol et sous-agents sont des exécutants possibles de **Codex**, pas des validateurs séparés obligatoires. Une contre-revue indépendante est recommandée pour les cas sensibles, mais elle n'est pas imposée systématiquement. **ChatGPT en mode chat ne valide pas automatiquement une tâche à la place de Codex.**

Les statuts initiaux des 58 cartes sont ouverts : aucune n'est devenue Done lors de la création de cette règle. Les étiquettes de situation (`À recetter`, `À faire sur PC`, `Conditionnel`...) restent descriptives. Un défaut non reproduit se classe sans suite plutôt que d'inventer une réparation ; une fonction codée reste implémentée même quand sa carte REC est encore ouverte.

### Cartes, traçabilité et responsabilité

Chaque ligne contient un **ID stable** (`DEV-`, `REC-`, `OPS-`, `ART-`), une priorité, un jalon, un **statut**, la situation observée, le résultat attendu et les dépendances. Lorsqu'une carte est prise en charge, renseigner dans le document thématique ou la PR : responsable de réalisation, branche/SHA ou environnement, résultats et limites. **À la clôture**, la validation positive de **Codex OU du propriétaire** doit être traçable avec date et référence, via une [passation dédiée](../operations/handoffs/TEMPLATE.md) ou une PR explicitement liée à l'ID. Le validateur peut approuver plusieurs cartes en une seule passe en les nommant chacune. La vérification physique n'est pas déduite d'une CI hors ligne.

Les passations actives [entre agents](../operations/handoffs/README.md) servent à l'exécution et à la preuve, pas à maintenir un deuxième backlog. Les archives et anciennes PR sont des sources datées, non des demandes de travail automatiquement réactivées. Conserver `main` inchangée et le dépôt public ; aucune suppression de branche, activation de microphone ou modification privée sans contrôle/autorisation.

### Conditions de clôture adoptées

1. Réalisation complète selon les critères d'acceptation **applicables** à la carte.
2. Tests pertinents réellement exécutés, preuves et régressions concernées contrôlées.
3. Validation explicite par **Codex (modèle/sous-agent quelconque) OU le propriétaire**, au moins un des deux, dans une passe identifiable.
4. Intégration dans **`develop`** pour un changement de dépôt, ou application vérifiée sur le poste/service pertinent pour un travail local.
5. Traçabilité du statut, du validateur, des tests, des limites, des commits/PR et des guides affectés.

La DoD ne nécessite **ni une double validation, ni une validation humaine systématique, ni le merge vers `main`**. Les règles détaillées et les adaptations par type de tâche sont dans [DEFINITION_OF_DONE.md](DEFINITION_OF_DONE.md).

## Décision d'organisation

- **Backlog opérationnel** : ce dossier, les tâches engagées ou à recetter, les deux jalons, classement par valeur.
- **Catalogue des idées futures** : [docs/ameliorations](../ameliorations/README.md), sans création automatique de tickets de développement ou de recette.
- **Issue/PR GitHub** : à ouvrir quand une tâche est réellement prise en charge. Ne pas créer artificiellement des dizaines d'issues pour du travail non lancé.
- **Traçabilité des changements** : [AGENTS.md](../../AGENTS.md), [AGENT_COORDINATION.md](../operations/AGENT_COORDINATION.md), [CHANGELOG technique](../operations/CHANGELOG.md). Les modifications strictement documentaires ne nécessitent pas d'entrée de code inventée dans le changelog.

## Décisions antérieures à décembre

Les sections qui suivent conservent le contexte de novembre. Les files de reprise, branches et statuts cités ci-dessous correspondent aux dates indiquées. Pour agir aujourd’hui, revenir à la [reprise prioritaire](#reprise-prioritaire) et à la vue thématique de la carte.

<details>
<summary>Afficher les décisions et anciennes files de reprise</summary>

## Pointage de recette du chantier (30/11/2026)

[Checklist de recette du chantier](02-RECETTE.md#recette-du-chantier-architectural-sur-develop) : 6/31 validés, 25 restants sur develop. DEV-056 et DEV-067 Done. Les confirmations partielles DEV-038/069/071 et REC-047 ne valent pas clôture des cartes composites ; REC-022/032/053 restent Done, non-régressions reconfirmées. Les suspensions et les autres cartes restent inchangées.

**Arbitrage du 21/11/2026 :** les cartes exigeant le **microphone physique local du PC**, **Twitch** ou **OBS** sont suspendues en `Bloqué` jusqu'à nouvel ordre. Ce n'est **pas** une suspension générale des travaux sur Windows ni des tests Discord/Android/mémoire. Les sous-tests indépendants restent possibles ; les clôtures nominatives du 29/11 ci-dessous priment pour les seules cartes acceptées. [Passation](../operations/handoffs/2026-11-21-chatgpt-suspension-micro-twitch-obs.md).

**Recettes automatisées du 21/11/2026 :** `REC-021` et `REC-025` ont maintenant **des tests d'acceptation exécutés avec succès sous Linux et Windows**, [CI sur le SHA `955ca2e255`](https://github.com/goldaj/jade-vtuber/actions/runs/44947197393). **Mise à jour du 22/11/2026 :** les deux cartes sont maintenant **`Done` sur validation expresse du propriétaire**, avec réserves documentées ; aucune inspection nouvelle des archives privées n'est affirmée pour REC-025. La vue [REC](02-RECETTE.md#compte-rendu-des-recettes-automatiques-rec-021-et-rec-025-21-novembre-2026) décrit les preuves.

**Clôtures du 22/11/2026 :** `REC-021` (mémoire SQLite), `REC-025` (sauvegarde/restauration ciblée) et `REC-027` (sélection sociale hybride) sont **`Done`** par décision explicite du propriétaire. Réserves et preuves dans la [vue REC](02-RECETTE.md#clôture-propriétaire-du-22-novembre-2026--rec-021-rec-025-rec-027). `REC-020` (variantes d'intention A/B) a également été clôturée en **`Done`** sur validation explicite du propriétaire le 22/11/2026, [détails et réserves dans la vue REC](02-RECETTE.md#clôture-propriétaire-du-22-novembre-2026--rec-020).

**Recherche Internet Tavily (22/11) : REC-038 (P1) est `Done`**, après validation explicite du propriétaire attestant que Jade se connecte et recherche sur Internet. Les tests automatiques dédiés sont réussis ; les scénarios complémentaires non observés restent consignés comme réserves dans [la vue REC](02-RECETTE.md).

**Décision propriétaire du 29/11/2026 : suspendre DEV-033/034/035 (réception, lecture/compréhension et réaction aux images).** Fonction désactivée sur la branche identité, code et tests préservés ; aucune poursuite aujourd'hui, ni réactivation automatique. Reprise exclusivement sur nouvelle demande explicite du propriétaire. Ne pas étendre le lot 9, ni traiter sa suspension comme bloquant la validation des autres lots. Les travaux avatar, voix, mémoire, génération de documents et autres canaux ne sont pas suspendus. [Passation](../operations/handoffs/2026-11-29-chatgpt-suspension-perception.md).

**Décision propriétaire du 29/11/2026 : préparer le moteur DEV-072/073 pour une future IA locale, mais suspendre toute utilisation des missions/routines jusqu'à IA locale disponible et autorisation explicite.** Verrou source `MISSIONS_ENABLED=False`, aucun worker, lecture du registre, planification, admission ou démarrage automatique en production ; aucun outil modèle de missions actif. Conserver moteur, données éventuelles, contrats et tests synthétiques ; les rappels DEV-036 et conversations restent indépendants. Les préparatifs hors ligne sont autorisés, pas de déploiement, API, capture ou réactivation. [Passation](../operations/handoffs/2026-11-29-chatgpt-missions-locales-en-pause.md).

**Décision propriétaire du 29/11/2026 : reporter DEV-090 (compatibilité du mode Stream avec GPT-Live Discord).** Limitations du contrat fournisseur déjà étudiées : aucun tour texte Twitch attribué à sa vraie source avec sortie vocale native Discord unique et fin observable suffisamment prouvé. DEV-090 passe Bloqué et sort du périmètre de réalisation et de validation de la PR #60 ; ni annulation ni Done. Reprise uniquement après capacité démontrée et nouvel arbitrage explicite du propriétaire. Conserver DEV-089 Stream classique, y compris les gardes de transition (fermeture Live avant association, pas de double émission ni fallback implicite), les tests existants et la politique Discord 50/40 EUR ; GPT-Live mobile et Discord hors Stream restent inchangés. Aucun développement de contournement ni nouvelle recherche fournisseur dans ce lot. [Passation](../operations/handoffs/2026-11-29-chatgpt-stream-multicanal.md#arbitrage-propriétaire--report-dev-090).

**Décision propriétaire du 29/11/2026 (reprise suivante) : terminer d'abord la mémoire résiduelle NRM-07/08/11/13, puis les contrats techniques DEV-082/ARC-14/15/16/17 applicables.** Ne pas engager DEV-078/079 (incarnation portable) avant nouvel accord explicite. Perception, missions/routines et DEV-090 restent suspendues selon décisions précédentes. Pas d'appel payant, base personnelle, recette physique, fusion ni déploiement. Revue Codex distincte ultérieure.

**État de reprise confirmé le 29/11/2026 : mémoire résiduelle NRM-07/08/11/13 et développement engagé DEV-082/ARC-14/15/16/17 applicables livrés, CI complète Linux/Windows verte sur `7132f03`. Aucun correctif de ce lot à reprendre identifié.** Reste la revue/validation distincte et l'intégration autorisée ultérieure ; ne pas relancer ce développement ni engager DEV-078/079 sans nouvel arbitrage. Les extensions architecturales non engagées (nouveaux fournisseurs, hot-swap universel, nouveaux modules, recettes physiques) restent prospectives ; aucune suspension levée. [Passation](../operations/handoffs/2026-11-29-chatgpt-memoire-contrats-residuels.md).

## Validations et intention Surprise P0 — 29 novembre 2026

**Dix-neuf cartes sont clôturées sur décision explicite du propriétaire.** Les validations concernent REC-008/022/023/030/037/040/042/044/045/048/049/050/051/052, DEV-036 et OPS-006/015. **REC-010 et REC-046 sont annulées et passent Done à sa demande expresse** ; aucune campagne de coût, latence ou batterie n’est présentée comme exécutée. [Décision par carte et périmètre](../operations/handoffs/2026-11-29-chatgpt-validations-recettes-surprise.md).

**Surprise est ajoutée en P0 / À faire** : [DEV-057](01-DEVELOPPEMENT.md#dev-057--intention-surprise-avec-parité-complète-p0) pour le contrat, la voix et l’intégration ; [ART-016](04-PRODUCTION-2D.md#art-016--expressions-et-animations-surprise-p0) pour ses deux variantes r21 A/B. Même réalisation que les neuf intentions acceptées ; cible future de dix intentions et vingt motions de réponse. Le produit livré possède encore neuf intentions : cette demande est cadrée, pas implémentée.

**Reste de recette :** REC-024/035/036/047 sont À valider ; REC-001/004/005/012 restent Bloqué. Les validations distinctes DEV-028/031 et la recette intégrée ART-012 après DEV-001 restent ouvertes. Les clôtures ciblées ne lèvent pas les suspensions des autres cartes ; OPS-005/007 restent Bloqué.

## Validation du r21 livré — 29 novembre 2026

Le propriétaire considère **tout le r21 déjà présent sur `develop@bf71bab` comme testé et accepté**. Treize cartes passent en **Done** : **DEV-027, DEV-029, ART-001, ART-002, ART-003, ART-004, ART-006, ART-007, ART-008, ART-014, REC-041, REC-043 et REC-053**. Les anciennes clôtures sont conservées.

Le raccordement r21 autonome Windows **DEV-001** reste à développer ; **ART-012** conserve la recette intégrée de ce raccordement. **ART-015** reste Bloqué : la refonte faciale manga n’est pas livrée. **DEV-045** reste À faire : la coiffure alternative n’est pas produite ni raccordée, même si son image de référence est présente. Les recettes mixtes **REC-049/050/052** ont d’abord accepté leur partie r21 ; leur validation complémentaire Live/voix et leur clôture sont confirmées par le propriétaire le 29/11 dans la décision ci-dessus. [Audit, validation propriétaire et preuves](../operations/handoffs/2026-11-29-chatgpt-audit-statuts-validation-r21.md).

## Horodatage de toutes les mémoires — 29 novembre 2026

**[DEV-056](01-DEVELOPPEMENT.md#dev-056--horodatage-à-la-seconde-de-toutes-les-mémoires-p1), P1 / Done (validation propriétaire du 30/11) :** chaque nouvelle entrée N1/N2/N3 doit être horodatée à la seconde et Jade doit conserver cet accès lors de tout rappel, y compris l’ensemble des échanges N1 en classique et Live. Les pertes d’heure lors de leur restitution ont été traitées et la recette fonctionnelle acceptée. Pour le stock ancien, conserver les dates valides et laisser inconnues celles qui manquent, sans reconstitution ni migration complexe. [Cadrage et inventaire des recettes ouvertes](../operations/handoffs/2026-11-29-chatgpt-memoire-horodatage-recettes.md).

## Personnalisation et vie de Jade — arbitrage du 29 novembre 2026

Huit cartes nouvelles **À qualifier**, sans lancement de développement : DEV-058/059/060 en P1 (monde synchronisé, choix de Jade, évolution individuelle) ; DEV-061 à 065 en P2 (prédictions, incubation orale, occupations, persistance du décor et histoire commune). NEW-37 est transférée à DEV-060. Dix idées P3 et une P4 restent au [catalogue](../ameliorations/12-PERSONNALISATION-HISTOIRE-COMMUNE.md), sans doublon opérationnel. [Décisions, exclusions et périmètre](../operations/handoffs/2026-11-29-chatgpt-brainstorm-personnalisation-jade.md). Pas de PC d’inférence local nécessaire ; aucun appel LLM permanent en veille, ni dépense autorisée par cet arbitrage. Les dépendances d’hébergement et d’assets restent à qualifier.

## Autonomie, identité et incarnation — second arbitrage du 29 novembre 2026

34 évolutions acceptées : **9 P1, 10 P2, 9 P3, 6 P4**. 16 nouvelles cartes DEV-066 à 081 ; 3 cartes existantes enrichies (DEV-038, DEV-060, DEV-063) ; 15 entrées prospectives [AUT/INC](../ameliorations/13-AUTONOMIE-ET-INCARNATION-FUTURES.md). Transfert des anciennes NEW-06/08 vers DEV-069, NEW-18 vers DEV-067 et NEW-21 vers DEV-072. À l'arbitrage initial, tous les nouveaux DEV étaient À qualifier, aucun développement engagé ; la qualification ciblée du chantier identité et continuité cognitive ci-dessous actualise uniquement les cartes concernées. Les priorités précédentes DEV-058 à 065 et ART-015/016 sont conservées. [Arbitrage du 29/11](../operations/handoffs/2026-11-29-chatgpt-arbitrage-autonomie-incarnation.md).

## Chantier identité et continuité cognitive — préparation du 29 novembre 2026

Branche dédiée `feature/identite-continuite-cognitive` depuis `develop@021b405`, sans lancement de code. [Plan de développement et critères](PLAN-IDENTITE-CONTINUITE-COGNITIVE.md) · [Passation](../operations/handoffs/2026-11-29-chatgpt-identite-continuite-cognitive.md). Six DEV P1 existantes qualifiées et ARC-13 transférée en DEV-082 P2, sans duplication. Ordre interne : socle DEV-056 puis DEV-066 ; DEV-067 et DEV-070 ensuite ; DEV-071 et DEV-060 après leurs prérequis ; DEV-082 en incréments indépendants après le socle. Le statut canonique reste dans DEV. Aucun P0 ni arbitrage des autres chantiers n'est modifié. Pas de réalisation, dépense, migration locale effective ou modification des politiques existantes.

## Reprise prioritaire

**26 décembre · DEV-101** — [Ordre des 24 gestes, six pilotes et conditions de recette](GESTUELLE.md). de la refonte — décision propriétaire du 29/11 (mode Stream)

Sur la PR #60, le socle précédent est vert : [économique](https://github.com/goldaj/jade-vtuber/actions/runs/46296599862), [reconstruction Linux/Windows et exports isolés](https://github.com/goldaj/jade-vtuber/actions/runs/46296599881), [secrets](https://github.com/goldaj/jade-vtuber/actions/runs/46296599868) sur `bb2f480`. Aucune recette réelle ni intégration. Le séquencement initial était DEV-086 → DEV-087 → DEV-088 → DEV-089 → DEV-090. **Arbitrage actualisé du propriétaire : DEV-090 et le lot 9 perception sont hors périmètre de réalisation/validation de cette PR ; le lot 8 est limité aux fondations du moteur dormant, sans activation.** Continuer les résidus de DEV-086/087/088/089 classiques, l'incarnation portable, la modularisation, la supervision/sécurité et la mémoire structurée, puis l'audit global du périmètre retenu. Les travaux sous 7/10 et P0 existantes ne changent pas. [Plan détaillé](PLAN-STREAM-MULTICANAL.md). Le statut canonique reste dans DEV ; une seule nouvelle carte en cours pour démarrer. Les recettes physiques suspendues ne sont pas levées par cet accord de développement.

## Priorité du 29/11 : moteur d'orchestration et règle classique sans arriéré

PR #60, même branche : DEV-083/084 (RTE-05/06/07/08 transférés sans doublon), DEV-085 (nouvelle décision : Twitch oral et abandon des entrées reçues pendant un tour classique). DEV-072 reste la mission longue distincte, dépendant des nouveaux contrats. Ordre initial : orchestration d'abord ; refontes suivantes 9/10 puis 8/10 puis 7/10. Le séquencement Stream ci-dessus prime désormais ; pas d'engagement autonome inférieur à 7/10. Pas de nouvelle validation Codex intermédiaire ni fusion. [Passation](../operations/handoffs/2026-11-29-chatgpt-refonte-orchestration.md).

## Extension de la branche cognitive — 29 novembre 2026

Décision du propriétaire : enchaîner les chantiers conscience/contrôle (DEV-038/069/068/081) puis incarnation (DEV-078/079) sur la PR #60, revue Codex seulement après l'ensemble. Les cartes restent ouvertes sur la branche dédiée, aucune fusion develop/main. Les préparatifs DEV-072/073/074/058/059/064/065 ne constituent pas un lancement complet ; les autres cartes conservent leurs statuts. [Passation](../operations/handoffs/2026-11-29-chatgpt-conscience-controle-incarnation.md) · [Contrats futurs](../architecture/FUTURE_CHANTIER_BOUNDARIES.md).

## REPRISE PRIORITAIRE — validations du 22 novembre 2026

**Priorité P0 du 27 novembre 2026 — expressions faciales :** [ART-015](04-PRODUCTION-2D.md#art-015--refonte-des-visages-expressifs-manga-pour-chaque-intention-p0) reste en tête des P0 : un véritable visage manga par intention, des bascules extrêmement visibles façon trigger VTube Studio et une identité graphique continue. Le propriétaire autorise le report si les API ou applications nécessaires sont inaccessibles ; aucun accès natif Cubism, PSD2Live ou Turboism n’est disponible dans l’environnement de réalisation. Cette refonte est donc reportée, sans bloquer Triste/Colère et leur recette r21 dans ART-014 / REC-053. Le statut et les critères restent dans la vue ART. [Décision et livraison](../operations/handoffs/2026-11-27-chatgpt-intentions-r21-implementation.md).

**Reprise du Live mobile le 27/11 :** le lot `3d2f3ea` était publié et sa CI Linux/Windows verte. L’audit retrouve un défaut de format des permissions envoyées à OpenAI et un message de fin de réponse périmé ; correction suivie dans **DEV-055**. [Diagnostic et preuves](../operations/handoffs/2026-11-27-chatgpt-live-resume.md). Après validation du 29/11, REC-047 reste la seule recette ouverte du lot REC-044 à REC-050 ; REC-046 est annulée et Done. La demande suivante du propriétaire engage immédiatement Discord, suivi désormais en REC-051.

**Correction produit du 26/11 :** Live mobile activé par défaut, désactivable dans Profil, **sans budget financier mobile ni plafond quotidien**. Les critères initiaux contraires sont remplacés ci-dessous. Le seul seuil financier demandé est mensuel, global toutes API, et décide du moteur Discord : 50 EUR ou 40 EUR si le suivi est incomplet. [Correctif et preuves](../operations/handoffs/2026-11-26-chatgpt-live-mobile-default-no-budget.md). Le correctif est suivi dans **DEV-054** ; le suivi restant du lot est REC-047 après les décisions du 29/11.

**Priorité du 26 novembre 2026.** Le propriétaire valide le jeu mobile de Sérieuse et Enjouée et lance [ART-013](04-PRODUCTION-2D.md), P0, pour faire des oreilles une composante du jeu de Jade. Ce lot précède la reprise des dix variantes restantes.

**REC-031, REC-032, REC-033 et REC-034 sont `Done`**, après acceptation explicite du propriétaire. REC-032 l'était déjà à la suite de la validation mémoire ; REC-031/033/034 viennent d'être clôturées. Les limites documentées sont **acceptées pour cette version et ne sont pas déclarées corrigées**.

| Ordre | Ticket encore à valider | Vérification prioritaire |
| ---: | --- | --- |
| 1 | **REC-036** (P1) | Personnalité durable et cohérence entre sessions. |
| 2 | **REC-035** (P2) | Interventions en groupe, avec fils parallèles encore partiellement gérés. |
| En parallèle | **ART-016** (P0), **ART-012** | ART-016 conserve la phase corps après la validation mobile. ART-012 conserve la recette Windows après DEV-001. |

**NEW-20 est maintenant suivi dans DEV-031 (P2, En cours), pour des explications d'indisponibilité sans appel LLM supplémentaire.**

**DEV-032 (UX-19) → REC-039 (P2, Done le 22/11/2026)** : génération de fichiers mobile et Discord, en texte et vocal, intégrée sur `develop`. **Le propriétaire confirme explicitement après recette réelle que l'ensemble de l'US fonctionne**. Les deux parcours mobiles avaient été vérifiés avant le correctif ; les trois parcours Discord ont été acceptés globalement après activation du mode `all` par défaut. [Statut canonique REC-039](02-RECETTE.md). Aucun DEV-032 actif en parallèle. DEV-033/034/035 (PER-01/02/03, images) ont été partiellement développées sur PR #60 puis suspendues par décision du 29/11 ; voir la vue DEV. **NEW-16 (P2) est suivie dans [DEV-036](01-DEVELOPPEMENT.md), désormais Done** : rappels persistants, push Android et ouverture ciblée acceptés par le propriétaire le 29/11 ; l'idée n'est plus active dans le catalogue prospectif et les autres idées supprimées ne sont pas réintroduites.

**Lot vocal mobile — développement du 26/11 :** le code testé hors réseau dans `90ec0c7` est intégré sur `develop`, sur demande explicite du propriétaire pour son test mobile. La mise à jour develop `b4a85e8` et ses cartes DEV-053 / ART-014 sont conservées dans la fusion. **DEV-046/048/051/049/047/050/040 → REC-044/045/046/047/048/049/050**, sans doublon DEV/REC ; après décision du 29/11, REC-047 reste À valider et les autres cartes de ce lot sont Done, REC-046 par annulation. **DEV-041 → [REC-052](02-RECETTE.md#rec-052--voix-friponne-avec-lavatar-de-jade-ancienne-dev-041)** après le choix de Pétillante pour l’essai ; **DEV-052 → REC-051**, P2 : automatisme Discord désormais développé sur instruction du 27/11, sous 50 EUR ou 40 EUR si suivi incomplet, avec un interrupteur unique et sans effet sur le mobile. [Passation et preuves](../operations/handoffs/2026-11-26-chatgpt-live-mobile-implementation.md) · [Architecture du code](../architecture/LIVE_MOBILE.md).

**Transferts du 23/11 : DEV-037 (NEW-29, sous-titres mobiles, P2) et DEV-038 (NEW-38, autonomie fonctionnelle, P1) sont À qualifier, sans développement lancé. Les deux anciennes idées ont été retirées du catalogue actif.**

**Lot mobile du 26/11 :** [REC-041](02-RECETTE.md) (P1, ancienne DEV-042) est Done après validation propriétaire du zoom et du déplacement r21 le 29/11. [DEV-043](01-DEVELOPPEMENT.md#dev-043--service-jade-indépendant-du-pc) et [DEV-044](01-DEVELOPPEMENT.md#dev-044--application-android-installable) (P2) couvrent la continuité sur VPS et le client Android. [REC-043](02-RECETTE.md) (P3, ancienne UX-20) est Done après validation propriétaire de la réaction r21 aux secousses le 29/11. [Décisions et ordre proposé](../operations/handoffs/2026-11-26-codex-backlog-mobile.md)

**Visibilité, journaux et délais classiques.** La suspension du rendu hors champ et l’hystérésis sont présentes dans la PWA. Les traces de livraison précisent ce que chaque canal a confirmé. DEV-027 et DEV-029 sont Done après validation propriétaire du r21 livré le 29/11 ; DEV-028 conserve son suivi distinct des journaux multicanaux. L’harmonisation des délais classiques est suivie dans DEV-030.

**Microphone physique du PC, Twitch et OBS restent suspendus** dans leurs cartes concernées. [Décision et limites](../operations/handoffs/2026-11-22-validation-rec031-rec033-rec034.md).

**Intentions supplémentaires — développement du 27/11 :** **DEV-053 → [REC-053](02-RECETTE.md#rec-053--intentions-triste-et-colère-sur-r21-ancienne-dev-053)**, en **P1**, après implémentation de **Triste et Colère** : contrat commun, prosodie, représentations textuelles et intégration r21. [ART-014](04-PRODUCTION-2D.md#art-014--expressions-et-animations-triste-et-colère-p1) est Done pour les quatre motions originales A/B livrées sur le rig existant ; REC-053 est également Done après validation du propriétaire le 29/11. La campagne porte exclusivement sur **r21, neuf intentions et dix-huit variantes** ; r20 est conservé dans l’application sans maintenance ni tests, dans ce lot comme dans les suivants. Les contrôles techniques du lot ne constituaient pas une observation matérielle ; le propriétaire accepte le r21 livré le 29/11. La refonte faciale ART-015 est reportée faute d’accès natif. Statuts et critères dans les vues canoniques ; [réalisation, preuves et limites](../operations/handoffs/2026-11-27-chatgpt-intentions-r21-implementation.md).

**Mise à jour du 22/11 :** les anciennes DEV-021 à DEV-026 sont suivies en REC-031 à REC-036. **REC-031/032/033/034 sont Done** sur validation du propriétaire ; **REC-035/036 restent À valider**. DEV-020 est REC-037, désormais Done sur validation du propriétaire le 29/11. Les réserves acceptées n'ont pas été réparées par ce changement de statut.

</details>
