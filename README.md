# Jade — un personnage virtuel capable de dialoguer

**Version de référence du 20 décembre 2026.** `main` reprend la version validée de Jade, avec l’application Android native et la lecture du Web en GPT-Live. Les développements et les recettes se poursuivent sur `develop`. [Maintenance des branches](docs/handbook/BRANCH_MAINTENANCE.md)

L’[architecture actuelle](docs/handbook/TECHNICAL.md) décrit le moteur, la mémoire et les flux audio. Les [diagrammes d’architecture](docs/architecture/README.md) donnent les repères et leurs dates.

**Pour les agents et la collaboration :** [AGENTS.md](AGENTS.md), [centre opérationnel](docs/operations/README.md), [passations actives](docs/operations/handoffs/README.md) et [historique](docs/history/README.md).

**Documentation du projet** · [installation depuis un poste neuf](docs/handbook/INSTALLATION.md), [Démo Express sans installation Python](docs/handbook/DEMO.md), [guide utilisateur de toutes les fonctions](docs/handbook/USER_GUIDE.md), [architecture et algorithmes](docs/handbook/TECHNICAL.md), [passation agents IA](docs/handbook/AI_HANDOFF.md), [état des fonctionnalités](docs/handbook/BRANCH_STATE.md).

**Travaux opérationnels et recettes en attente :** [backlog priorisé et file de reprise](docs/backlog/README.md) · [Definition of Done officielle](docs/backlog/DEFINITION_OF_DONE.md). Les agents y retrouvent les tâches réalisables et les validations réelles à effectuer.

**Pour découvrir Jade**, ouvre le [guide du salon mobile](docs/handbook/USER_GUIDE.md#7-application-android-privée-jade). Tu peux reprendre un dialogue sur un autre canal, demander à Jade de regarder un objet de la pièce et vérifier ses composants dans **Config → Bilans du PC**. Sur téléphone, [installe Jade pour Android](android/jade/README.md) depuis le salon. Le [carnet de secours chiffré](ops/jade-notes/README.md) reste facultatif. Les [19 axes et leurs priorités](docs/backlog/README.md) distinguent les fonctionnalités intégrées des validations encore attendues.

Le [catalogue des améliorations](docs/ameliorations/README.md) recense les idées à étudier.

**Démo immédiate Windows :** double-cliquer `Installer-Demo-Express.cmd` ou `Lancer-Demo-Express.cmd`. Démo **simulée** : aucune IA, aucune clé, aucun canal ni Live2D requis. **Produit réel :** installer/configurer tous les canaux puis utiliser le launcher unique `--all-channels`, voir les guides. 

![Jade en pied, avec jambes et chaussures](jade-modeling/assets/live2d/r21_professional_art/Jade_r21_fullbody_restoration_chroma_v2.png)

*Référence artistique en pied. Le [paquet r21](jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/LISEZMOI.md) contient les sources éditables et les ressources Live2D. La PWA et la fenêtre Windows utilisent la révision v50.1 et ses vingt mouvements d’intention.*

Jade est un projet expérimental de VTuber IA : un personnage 2D conçu pour
interagir par texte et par voix. Ce dépôt présente le moteur Python qui reçoit
les messages, prépare une réponse et peut la transmettre à des outils de
streaming. Le travail sur le personnage et son animation est mené séparément.

**Anniversaire officiel de Jade : 1er février 2025.** Date de référence fixée
par le propriétaire le 20 novembre 2026, à partir des plus anciens fichiers
locaux qu'il a retrouvés, datés du 1er février 2025. Il s'agit de la date
symbolique retenue pour Jade, et non d'une date de création Git vérifiée.

L’activation des fonctions sur le PC dépend des paramètres privés, des comptes et des dépendances installées.

## Ce que fait Jade

- Reçoit les échanges sur Discord, Twitch, le micro Windows, l’API HTTP locale, l’application Android native et le salon Web privé. Le launcher ouvre les connecteurs configurés dans une seule instance.
- Arbitre les tours en attente, sélectionne le contexte utile et dirige chaque réponse vers son canal.
- Utilise OpenAI pour le dialogue, la transcription et la synthèse. GPT-Live propose une conversation vocale directe sur Android, dans le salon Web et sur Discord. Le mode vocal classique reste disponible.
- [Lit les résultats Google, les pages Web dynamiques et les PDF](docs/handbook/USER_GUIDE.md#parcourir-le-web-avec-jade), compare des sources, surveille les pages choisies et examine les dépôts GitHub publics en lecture seule.
- Synchronise la bouche et les gestes avec la parole. Le r21 joue dix intentions avec deux variantes par intention. VTube Studio et OBS disposent de sorties dédiées.

```text
Discord / Twitch / HTTP / Android PWA ─────┐
Microphone / vocal → STT OpenAI ───────────┤
                                            ↓
                               File → Arbitre Jade
                                            ↓
                                  Dialogue + mémoire
                                            ↓
                      Réponse routée / TTS / avatar
```

Le dialogue dispose d’une interface backend interchangeable dans le code ; seul
le backend OpenAI et le backend de démonstration sont fournis actuellement.

## Essayer la démo sans clé API

La seule démonstration distribuée est désormais **Démo Express** (`demo/express/`),
simulée et sans clé API. Le moteur Jade complet et son renderer Live2D r21
restent disponibles dans `src/jade_runtime/` avec leurs prérequis normaux.

Prérequis : Python 3.11 et Poetry 2.2.1. Depuis la racine de cette copie :

```bash
poetry sync --only main
poetry run python main.py
```

Saisissez un message puis `/exit` pour quitter. La réponse porte le préfixe
« Mode démo » : c’est un comportement simulé, sans appel à un modèle distant.
Aucun microphone ni compte de service n’est nécessaire.

Pour lancer les vérifications hors ligne :

```bash
poetry run python -m unittest discover -s tests -v
poetry run python main.py --preflight
```

Le projet fournit un fichier de dépendances verrouillé `poetry.lock`. Installer
Poetry et les dépendances nécessite un accès au registre de paquets ; une fois
installées, la démo et les tests n’appellent pas de service IA distant.

## Affichage du modèle r21

La PWA ouvre Jade r21 par défaut. La fenêtre Windows `--avatar` charge les mêmes ressources. Seul le rendu Web demande le SDK JavaScript. [Inventaire du code](docs/handbook/BRANCH_STATE.md)

## Options et configuration privée

Le modèle, les connecteurs et les limites se configurent par environnement ou
par fichier privé sélectionné avec `JADE_SECRETS_FILE`. Les réglages non secrets
peuvent utiliser un profil de `config/profiles/`. Le prompt du personnage peut
être fourni séparément via `JADE_PROMPT_FILE` ou `JADE_ASSETS_ROOT` ; le prompt
du projet est inclus dans ce dépôt.

La démo console reste hors ligne. Pour le vrai fonctionnement sur Windows,
le launcher utilise `--all-channels` et active ensemble tous les supports
configurés ; le préflight bloque le démarrage si l'un des services obligatoires
manque. Cette exécution peut entraîner des frais OpenAI. Les anciens drapeaux
individuels restent disponibles pour le diagnostic et le développement, mais
ne constituent pas des profils de lancement utilisateur. Les extras Poetry
s'installent avec `poetry sync --only main -E all`. L'envoi Twitch requiert
`JADE_TWITCH_SEND=1` en plus du jeton et du salon.

Pour Twitch, un jeton utilisateur valide et le canal sont requis ; le nom du
bot est déduit du jeton si `TWITCH_BOT_LOGIN` est vide. La procédure pour obtenir
un jeton sans exposer les secrets est décrite dans [l'aide Twitch](docs/operations/reference/TWITCH-AUTH.md).
Le renouvellement automatique est facultatif et exige une sauvegarde GitHub
privée configurée ; ses garanties et limites sont détaillées dans cette aide.
Lorsque Discord vocal est connecté, certaines réponses vocales issues
d'autres sources peuvent être diffusées dans le salon actif. **Les réponses
locales privées (microphone du PC et API HTTP privée) ne doivent pas être
diffusées automatiquement dans Discord ou les sous-titres OBS publics.**
Le vocal ne demande ni liste de participants ni confirmation supplémentaire :
toute source entendue peut interagir, y compris un autre bot. Jade ignore sa
propre voix pour limiter les boucles. Le canal indiqué sert au raccordement
initial ; Jade peut être déplacée vers un autre salon. Une connexion vocale
Discord ne couvre qu'un salon à la fois par serveur. En texte, Jade traite
les messages reçus d'autres bots et de tous les salons, y compris les messages
privés ; elle ignore ses propres messages.

La lecture locale nécessite ffplay. Les segments vocaux destinés à la transcription
sont envoyés au fournisseur. L’interface HTTP reste liée à `127.0.0.1` ; un accès
depuis un autre appareil nécessite une solution sécurisée distincte.

Ne pas committer de clé API, jeton, enregistrement ou transcription privée.

## Sources 2D et Git LFS

Les sources du personnage sont dans `jade-modeling/`. Après clonage, installer
Git LFS puis lancer `git lfs pull` pour récupérer les ressources volumineuses.
Le contrôle d’intégrité s’exécute avec `python jade-modeling/verify_assets.py`.
Les documents de suivi du projet et l’index des conversations sont dans `docs/`.

## Launcher local pour Windows

Un [launcher Windows personnel](docs/operations/reference/LAUNCHER-WINDOWS-20261115.md) permet de choisir une branche et de lancer **tous les supports simultanément, sans choix de profil** : Discord vocal et écrit, Twitch, microphone local, HTTP local, application mobile privée, voix et avatar. Le moteur Jade arbitre les messages en attente, sans priorité fixe par support. Depuis le clone sur D:, exécuter `Installer-Launcher-Jade.cmd`, puis `D:\Jade\launcher\Lancer-Jade.cmd`. Il faut configurer tous les connecteurs dans la configuration privée ; un préflight incomplet bloque le démarrage plutôt que lancer un sous-ensemble invisible. Le démarrage peut facturer OpenAI. **Pour installer l'application Android avec l'aide de Codex : consulter le [guide opérationnel Windows + Android](docs/history/gpt6-jade/HANDOFF-CODEX-MOBILE-20261115.md)**. Il couvre Tailscale Serve sur le PC, les secrets privés, le SDK Web Live2D, la PWA Chrome, le diagnostic et les tests réels.

## Intentions, mémoire et recettes

Le dialogue classique propose une intention masquée avant la livraison. Le GPT-Live natif utilise les consignes de prosodie et déclenche les gestes à partir de la transcription. Le profil GPT-Live du propriétaire est Friponne. Le TTS classique utilise par défaut `shimmer` à 1,25× et un filtre de pitch optionnel. [Voix et utilisation](docs/handbook/USER_GUIDE.md#9-voix-et-intonations)

La mémoire SQLite privée v9 récupère la conversation récente par compte et salon. Jade peut rechercher tous ses souvenirs L1/L2/L3, y compris depuis un salon public, avec indication de leur origine. Le droit d’écrire ou de supprimer un souvenir dépend de l’identité. Les réglages de dialogue, la rétention et les commandes sont dans le manuel. [Mémoire et Core Memories](docs/handbook/USER_GUIDE.md#10-mémoire-persistante-et-core-memories)

Les neuf premières intentions ont été validées dans REC-053. Surprise les complète. Le cadrage Windows et la reprise sur réseau mobile sont suivis dans REC-067. [Backlog](docs/backlog/README.md)

## Audits historiques

Les audits et PR datés sont conservés dans [archives GPT-6/Jade](docs/history/gpt6-jade/). L'[audit du 16 novembre](docs/history/gpt6-jade/RECONCILIATION-CODE-CONFIG-DOCS-20261116.md) est un instantané ; l'état courant dépend du code et de [BRANCH_STATE.md](docs/handbook/BRANCH_STATE.md).
