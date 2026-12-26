# Guide technique : architecture, infrastructure et algorithmes de Jade sur develop

## Gestes du modèle r21 · 2.9.3

Les [trajectoires et le profil des manches](../../jade-modeling/gestures/README.md#bras-et-vêtements-en-mouvement--293) se règlent côté production. Les lecteurs Web et Java suivent la même chaîne et appliquent une inertie par manche. Les contacts et le cadrage restent calculés à l’exécution. [Recette et limites](../operations/handoffs/2026-12-26-codex-bras.md).

Les [poignets et rebords de manche](../../jade-modeling/gestures/README.md#mains-et-manches--291) sont calculés dans les lecteurs distribués depuis le Lab. L’atlas des mains est lié au profil et au contrôle d’export, à réviser ensemble.

Le [guide de production](../../jade-modeling/gestures/README.md) décrit le contrat, le compilateur, les deux lecteurs et les tests. `gestures.py` contient les choix sémantiques. Le préfixe du dialogue mobile et les trois réponses nommées des décisions Live transmettent le geste directement avec l’intention. Les deux commandes restent indépendantes. La projection de `body_motion` continue à servir aux commandes explicites de la scène. Les observations `jointMotion` et `performance` indiquent les capacités et ce qui a été réellement joué.

Les lecteurs ajoutent les transformations du corps après la sélection des vêtements. Les articulations et le dessin des mains dépendent du profil r21 v60. Après un changement de MOC, de topologie ou de couche de vêtement, réinspecter les attaches, compiler puis contrôler les gestes sur le Web et dans [l’instrumentation Android](../../android/jade/README.md#contrôler-les-gestes-hors-ligne).

## Sous-titres du téléphone · 2.9.2

En [Live mobile](../architecture/LIVE_MOBILE.md), le serveur transmet le texte dès sa réception et sauvegarde les fragments par lots. Android écarte les versions anciennes d’un segment et laisse expirer la bulle 1,5 s après le dernier fragment nouveau ou signal de lecture. Le salon Web suit les groupes de mots successifs même si le fournisseur réutilise le segment après une pause. Voir le [test de ralentissement du disque](../operations/handoffs/2026-12-26-codex-synchro-sous-titres.md).

Sur Android, `JadeActivity` ancre le texte en bas de sa zone de cinq lignes. La scène définit les marges selon l’orientation et dessine le Dressing après le texte. `JadeSession` conserve son minuteur de lecture. En mode classique, les fragments envoyés au lecteur et, en Live, l’activité de sortie repoussent l’effacement au moins 1,5 seconde après la dernière activité. Un seul rappel est programmé à la fois.

Dans le salon Web, `captions.js` continue à cadencer les fragments. `jade-theme.css` cale le dernier retour à la ligne sur le bas de la bulle et limite celle-ci à l’espace disponible. Les règles d’essayage ne changent plus ses coordonnées. Voir la [recette des sous-titres](../operations/handoffs/2026-12-22-codex-sous-titres.md).

<a id="dressing-du-r21--250"></a>

## Dressing du r21 · 2.7.0

Le réglage `local-outfit-enabled` dans les préférences Android et `localOutfitEnabled` dans celles du navigateur vaut vrai par défaut. Les clients ignorent les offres locales quand il est désactivé et invalident les réponses en cours. Les contrôles Tenue, Ensembles, Hauts et Bas partagent la disponibilité effective. La synchronisation de la pièce et de la coiffure reste indépendante de ce choix.

Dans `mobile_web/dressing.js` et `android/jade/src/fr/goldaj/jade/Dressing.java`, l’interface dépend de la pièce réellement dessinée, de la présence du r21 et du mode 2D. Le plein écran l’ouvre, l’accueil la replie. Le cadre d’essayage est temporaire, y compris si on déplace Jade ou si on zoome. Les pictogrammes de `dressing.svg` sont compilés en ressources Android par `build.py`.

Les ensembles et coiffures utilisent les sélecteurs existants. `Garments` et `avatarGarments` conservent le haut, le bas, les détails et l’ensemble de départ. Le mode `auto` des chaussures, des barrettes et des bijoux suit cet ensemble. Au premier changement manuel de bijoux, les identifiants portés deviennent une liste indépendante. Les anciens choix de la 2.5.0 restent lisibles. Un changement de pièce conserve la session audio et le modèle. À chaque choix le lecteur construit un masque de visibilité. Le dessin relit les sommets animés par Cubism, avec une seule mise à jour des animations par image. Sous Android, `JadeDressView` est une vue Java du même modèle Core, dans le paquet du Framework pour accéder à son constructeur. Le rig d’origine conserve la propriété des ressources. Sur le Web les adaptateurs visent uniquement l’instance active et sont détachés lors de sa libération.

Le champ facultatif `wardrobe` de `/api/body-state` renseigne `body_state.wardrobe` uniquement pour un r21 visible. Côté natif la référence change après la présentation de l’image EGL. Le Web utilise les choix chargés et renouvelle leur signal au cours de la synchronisation de présentation. `wardrobe.py` résout les réglages automatiques et distingue `wearing`, `browsing`, `proposal` et `proposal.would_wear`. Seuls des identifiants du catalogue sont acceptés. Les informations sont volatiles. Si Chat ou une autre application masque la scène, le dernier affichage reste daté. Au-delà de 90 secondes sans signal visible, il redevient inconnu. Le canal mobile consulte son fil, les autres canaux requièrent un rendu commun aux écrans. En Live le modèle délègue une nouvelle lecture à chaque demande sur le look.

Depuis la [2.8.0](../operations/handoffs/2026-12-22-codex-rose.md), le r21 v59 ajoute l’ensemble `rose` à l’indice 4 et pilote `ParamJadeHairAccessory` séparément de la coupe. Le septième champ facultatif de la clé de composition encode le choix de barrette. Les clés des versions précédentes gardent leurs six champs. Le dessin du nœud de taille et les deux pans sont commutés ensemble. Les canaux de physique existants pilotent chacun des pans, la jupe et la maille.

Les raccords des tenues antérieures gardent leur calibrage v58. Les revers passent devant les chaussures. Sans pantalon, les chaussons réutilisent les chevilles et éliminent la bande de flanelle. Une tenue claire reçoit le rubis au lieu de la dentelle du corsage noir. Le changement de texture locale conserve sa durée de disponibilité et son retour à la tenue publique. Lors d’une évolution du modèle, contrôler la page commune des accessoires, les coordonnées du patron, les deux coiffures et le changement de tenue en mouvement avec [le parcours WebGL](../../tools/jade_r21_outfit_qa.py).

La page publique 4 reste chargée. La page 5 contient Rose poudré et les façades de Salomés ajourées aux mêmes coordonnées que sur la page 4. Les panneaux choisis dans **Local** utilisent la première page temporaire après les pages publiques, soit 6 sur la v60. Les coordonnées de la maille et de la flanelle s’adaptent en l’absence du gilet. Pour masquer la trace de broche intégrée au velours, le lecteur replie deux colonnes du maillage sur la couture centrale animée. Aucun fichier du modèle n’est réécrit.

Depuis la [2.8.1](../operations/handoffs/2026-12-22-codex-socquettes.md), `DressOrder.java` et `dressing.js` insèrent la paire de chaussures au-dessus des pieds ou des socquettes et le bas du pantalon au-dessus du tout. `HIVER_RUBAN` reste visible avec le pantalon. Seuls le nœud et ses liens laissent place à une autre ceinture. La génération du catalogue contrôle l’ordre et la visibilité sur chaque composition.

### Choix à la voix et par écrit

Le LLM interprète la conversation et utilise `jade_runtime_action`. `body_state` lit la tenue. `wardrobe_set` demande un changement. Une proposition ou une question ne change rien d’elle-même. La coiffure garde `hairstyle_set` et son accusé de réception.

| `target` | `value` pour `wardrobe_set` |
|---|---|
| `outfit`, `top`, `bottom` | `green`, `gothic`, `winter`, `base` ou `local` si l’écran le propose |
| `shoes` | `green`, `gothic`, `winter`, `base` (pieds nus) ou `auto` |
| `add`, `remove` | `cardigan`, `belt`, `tights`, `drops` ou `brooch`. Répéter un ajout ne retire rien |
| `proposal` | Vide. Applique la proposition de vêtement, y compris un retrait |
| `look` | Objet JSON sérialisé pour un changement groupé. Par exemple `{"top":"winter","bottom":"base","shoes":"gothic","add":["drops"],"remove":["belt"]}`. Les listes `layers` et `jewels` remplacent leur sélection complète |

Les clients récents envoient `canDress: true` avec les pièces visibles. `BodyObservations` sélectionne le fil mobile ou vérifie la concordance des affichages sur les autres canaux. Une demande produit un `fitting` dans la prochaine réponse de `/api/avatar/presentation`. `before` et `after` utilisent `ensemble/haut/bas/détails/chaussures/bijoux` avec listes triées, séparées par une virgule. La demande peut être relue avec le même identifiant jusqu’au relevé suivant. Une autre composition à l’écran, le retrait de Local, un changement de session ou une attente de 12 secondes la rendent caduque. Les clients comparent la sélection de départ avant toute application. Le rendu suivant fait foi. Les clients anciens restent utilisables en lecture.

### Mouvement du buste

### Mouvement du buste en 2D · 2.7.2

`TorsoInertia.java` et `torsoMotion` dans `mobile_web/dressing.js` combinent trois entrées. Le glissement et la secousse alimentent un ressort amorti avec un retour après relâchement. Le changement d’appui, la rotation du corps et les gestes de tête ajoutent un retard qui se dissipe une fois la pose tenue. Les angles produits par le geste tactile sont retirés de la lecture de la tête pour éviter de les compter deux fois. La piste `ParamBreath` du r21 entraîne le mouvement lent. Elle varie entre 0,08 et 0,65 au repos.

`JadeDressView` et le salon Web repèrent au chargement le sommet de `RESTORED_TORSO` le plus proche de la ligne médiane à la hauteur 1 520 du dessin. À chaque rendu, sa position Cubism avant déformation fournit la translation commune, même quand un autre haut est visible. Le mouvement s’applique après les raccords du vêtement. Il s’atténue vers les emmanchures, le col et la taille. Les limites souples sont de 34 unités horizontales et 44 verticales sur le dessin de 3 840 × 5 000. Le gilet garde 84 % du mouvement, le pull 89 %, les deux robes 94 %, la parure et Local 100 %. Les panneaux superposés partagent le même coefficient.

`SceneInertiaTest` couvre les impulsions, la reprise, les gestes autonomes et le cycle respiratoire à quatre cadences. `tools/jade_r21_outfit_qa.py` projette le déplacement des deux côtés sur un écran de 360 dp dans trois poses. Vérifier les coutures et les nouveaux hauts dans ce test. Les dessins, le MOC, l’export VTube Studio et la 3D restent inchangés.

### Rendus de référence

`body_state` avec une cible vide, `dressing`, `wardrobe` ou `body_state.wardrobe` et `value` vide retourne la tenue et la proposition si elles sont connues. `wearing` et `proposal` isolent les vues. `catalogue` montre les ensembles, `green`, `base`, `winter`, `gothic` et `local` en ciblent un. Aucun rapprochement arbitraire entre deux écrans en désaccord. `target=state` limite la lecture à du texte. La fiche du dessin local actif est relue hors de la boucle audio et séparée entre le haut, le bas, l’ensemble et l’essai. Le ton dépend des seules pièces portées. Un dessin remplacé ne reprend jamais la description du précédent.

La [procédure hors ligne](../operations/handoffs/2026-12-21-codex-dressing-pieces.md#préparer-les-rendus-sur-le-pc) exporte une fois les calques du r21 avec Chromium, le SDK et les mêmes choix de rendu que le salon Web. Le PC recompose la pose en mémoire lors de la lecture. `responses_chat.py` joint les images à la réponse de l’outil après le calcul du budget. Les images en détail bas disposent d’une réserve locale de 512 unités chacune. Elles restent groupées par comparaison et quittent le contexte avant le texte si nécessaire. Ni base64 dans le journal ni photographie du téléphone. En GPT-Live, le client de dialogue consulte les vues lors de la délégation et renvoie sa réponse à la voix.

## Inertie du r21 Android 2.4.6 · 21 décembre 2026

Depuis la 2.4.5, Cozy hiver est une des tenues du modèle r21 commun. Dans la 2.4.6, `PhoneShake` conserve le geste à deux pics. `SceneInertia` dérive la vitesse de son rebond et applique le lissage du glissement. La construction sépare les groupes de mèches et de jupe de ceux des oreilles et des bras, en conservant leur cadence. Les huit sorties textiles restent à 60 Hz. `Avatar` applique la vitesse aux entrées des groupes concernés puis rétablit les paramètres de pose avant le dessin. Une seule instance du modèle est chargée.

## Gilet expérimental sur Android 2.4.3 · 21 décembre 2026

Le pilote `DynamicOutfit` permettait de tester le gilet sur un second rig. Depuis la [généralisation en v58](../operations/handoffs/2026-12-21-codex-tenues-dynamiques.md), Cozy hiver et les autres tenues utilisent le modèle commun. L’option expérimentale a été retirée. [Expérience initiale](../operations/handoffs/2026-12-21-codex-test-dynamique.md)

## Consultation du Web · 20 décembre 2026

[Flux, outils et limites](../architecture/LECTURE_WEB.md). `build_web_search_service` accepte un fournisseur de recherche, le lecteur ou les deux. `ToolActions` expose séparément `web_search` et `web_reader`. Les demandes Live transitent par la délégation habituelle. Avec le lecteur actif, une recherche tente la page Google avant le fournisseur configuré. Le [budget des suites d’outils](../architecture/GESTION_CONTEXTE.md#les-budgets-du-dialogue) augmente à la demande. Le service ferme ses vérifications, les navigateurs dédiés et le processus SearXNG qu’il possède à la fin de la session. Les pièces et les journaux restent sur le PC. [Installation](INSTALLATION.md#lecture-du-web-sur-le-pc).

## Client Android natif · 20 décembre 2026

[Construction et distribution](../../android/jade/README.md). `JadeActivity` gère les vues Android et `JadeSession` orchestre les requêtes. Le SDK Cubism Java anime r21 sur une surface OpenGL stable. Une couche distincte charge la pièce et le paysage. En AR, Camera2 et Filament affichent le modèle 3D. Le micro classique utilise AudioRecord et AudioTrack. Le Live associe WebRTC à la supervision WebSocket du PC. L’application n’exécute aucun fichier du client web.

Le jumelage local autorise le téléphone du propriétaire derrière Tailscale Serve. `POST /api/android/session` renouvelle en mémoire un accès distinct de celui du navigateur. Le même jumelage autorise le lien direct `/android/Jade.apk`. Les mises à jour depuis Config vérifient le SHA-256. Les actions authentifiées `android_schedule` et `android_posted` sur `/api/reminders` synchronisent les échéances et le dépôt des notifications. Seul un geste du propriétaire confirme le rappel.

- `GET /api/android/info` fournit `linked_accounts` depuis la mémoire du profil micro/mobile. Chaque compteur concerne les identités qui partagent ce profil. Une mémoire indisponible renvoie `null`. Ouvrir le panneau relit l’état du PC. Le téléphone ne déduit aucun droit du pseudo et ne récupère aucun identifiant Discord.
- `SceneTaps` distingue le double appui du glissement et du pincement. Les deux relâchements doivent tenir dans 350 ms et 32 dp. Le micro et les contrôles gardent leurs propres gestes.
- `NativeLive` utilise la phase reçue sur la socket et l’activité audio locale. La connexion WebRTC peut rester ouverte en veille. Le passage au bleu n’interrompt aucun flux. `PhoneShake` retire la gravité avant de rechercher deux pics opposés. L’impulsion transitoire est lue par le rendu Cubism avant la physique et ne modifie aucun réglage de cadrage.
- `ArSpace` sépare l’orientation du modèle et la pose de la caméra en mètres. `SensorSync` associe l’orientation à l’image selon l’horloge de Camera2. Il compense les sauts de cap, et les recalibrages progressifs uniquement si le gyroscope confirme l’immobilité du téléphone. `CameraFloor`, `FloorTrack`, `FloorImage`, `Landmarks` et `Odometry` suivent les détails sur trois résolutions avec au plus 24 vues de référence. `MotionScale` compare le mouvement mesuré à l’accélération sans faire avancer la caméra pendant une perte de suivi. Les images restent en mémoire sur l’appareil. Comme pour la vue Lite de Moka, le rendu doit être prêt avant l’ouverture de la caméra. L’application attend une première image de chaque couche avant d’annoncer la présence de Jade.
- `ArRenderer` et `ContactShadow` partagent la projection en perspective. `ArFace` lit les pistes et les expressions du GLB. `ArBreath` échantillonne les courbes du torse dans la boucle Idle et applique les mouvements secondaires depuis la pose de repos, sans modifier le bassin ni les pieds.
- `relight.py` prépare uniquement le GLB livré dans l’APK. Huit matériaux opaques ou découpés reçoivent la lumière. Une couche translucide conserve son rendu peint. Le traitement de sortie de Filament rétablit la conversion pour l’écran. `CameraLight` échantillonne les plans YUV de Camera2, les métadonnées d’exposition et le capteur de luminosité disponibles sur le téléphone. `LightProbe` estime la lumière dominante dans le repère de la pièce. `RoomLight` passe dans le repère du modèle. `ArLighting` pilote la lumière directe et diffuse, et `ContactShadow` décale la pénombre au sol. Aucune image ne part au PC pour cette estimation.
- `AppUpdates` reçoit le numéro et l’empreinte de `GET /api/android/info`. `JadeApi` reprend `/api/android/<sha256>.apk` avec `Range` et `If-Range`. `ApkInstaller` vérifie le contenu et l’identité Android avant la session `PackageInstaller`. Le résultat arrive dans `InstallStatus`, récepteur explicite non exporté. Dès Android 12, la préparation automatique attend l’accueil au repos et un réseau non limité. La demande d’installation automatique attend le passage en arrière-plan depuis cet accueil. La confirmation éventuelle reste une action au premier plan. [Procédure, tests et limites](../operations/handoffs/2026-12-20-codex-android-lumiere-maj.md).

## Contexte partagé et mémoire · 13 décembre 2026

[Gestion du contexte](../architecture/GESTION_CONTEXTE.md) décrit les parts de départ, la réserve de sortie, les seuils locaux du pont vocal et la lecture paginée. Les usages et les votes sur les extraits retenus sont disponibles via `POST /api/context` dans la passerelle mobile authentifiée. La requête vide retourne le tour le plus récent. Une clé de tour sélectionne une autre préparation. La même clé, une référence de souvenir et un avis dans `-1, 0, 1` modifient uniquement le poids futur de ce souvenir.

L’[installation du module local](INSTALLATION.md#ressources-locales-du-contexte) est facultative. Le schéma SQLite existant reçoit deux tables dérivées et leurs déclencheurs d’invalidation. Les observations et les vecteurs suivent les contenus sources. Le démarrage de l’encodeur ne retarde pas la connexion des adaptateurs.

## Bilans sur demande · 16 décembre 2026

Sur une instance connectée avec mémoire, `LocalReports` prépare ses tables au premier usage. Deux plans de lecture sont disponibles. Le diagnostic a trois étapes et expire après cinq minutes. Le bilan de la mémoire et des sources en a deux et expire après une minute. Chaque étape conserve sa preuve SQLite. Les bilans se partagent une seule file d’exécution et laissent la priorité aux messages en attente. Un appel patiente au plus 180 ms pour le travail lancé, hors accès au registre, puis peut retourner un identifiant. Le client relit le résultat sur demande.

Les lectures Git n’héritent pas de l’entrée de la console. L’index résout la révision courante et examine jusqu’à 300 fichiers autorisés. Un inventaire indisponible est explicitement signalé. Les contrôles ne copient ni le texte des souvenirs ni le contenu des fichiers. Les résultats terminaux sont purgés au prochain accès après 90 jours. Un redémarrage remet en pause les bilans en cours, sans réexécuter une étape validée.

`MISSIONS_ENABLED=False` reste applicable au moteur général. La voie manuelle ne sélectionne que le bilan demandé et ne consulte aucun calendrier. Elle ne lance ni fournisseur IA, ni boucle permanente, ni mission historique. Le geste dans Config passe par la même identité que le Chat mobile et ne touche pas à la session audio.

## Live mobile — intégration develop du 26 novembre 2026

**Code présent sur `develop`, lot `90ec0c7` intégré le 26/11 à la demande du propriétaire ; base `6dc8d1b` conservée.** [Architecture et états](../architecture/LIVE_MOBILE.md) · [preuves et reprise](../operations/handoffs/2026-11-26-chatgpt-live-mobile-implementation.md) · [REC-044 à REC-050](../backlog/02-RECETTE.md).

Le gateway mobile raccorde `create_mobile_live` au Runtime existant. **Live est sélectionné par défaut, sans plafond financier mobile.** La case **Mode Live** de **Config → Paramètres** conserve le choix (`live` par défaut, `classic` explicite conservé). L’appui sur le micro d’Accueil ou du plein écran arme le bail et fournit le geste requis par le navigateur. Un second appui coupe la capture. La scène affiche une pastille bleu clair quand le micro est coupé, bleu foncé quand la capture attend la parole et rouge pendant la connexion ou l’échange. La signalisation et le contrôle restent sur l’origine privée Jade. L’audio négocié utilise WebRTC vers OpenAI. Les clés du fournisseur restent sur le serveur.

### Configuration privée Live

Les valeurs sont lues par `Settings.live` depuis la configuration privée habituelle. L'ancien argument CLI `--live` conserve son sens de runtime connecté ; il ne sélectionne pas le nouveau moteur vocal.

| Variable | Défaut | Effet |
| --- | --- | --- |
| `JADE_LIVE_ENABLED` | `1` | Live mobile disponible par défaut ; un OFF explicite verrouille le mobile, sans piloter Discord |
| `JADE_MOBILE_LIVE_ENABLED` | `1` | Canal mobile autorisé lorsque les autres conditions sont remplies |
| `DISCORD_ENABLED` dans `src/jade_runtime/discord_config.py` | `True` | Unique interrupteur code de tout Discord et de sa sélection vocale automatique ; anciennes variables privées Discord ignorées |
| `JADE_LIVE_MODEL` | `gpt-live-1.1` | Modèle distinct du dialogue et du TTS classique |
| `JADE_LIVE_VOICE` | `brise` | Voix API explicite ; Aube non confirmée, aucune équivalence supposée |
| `JADE_LIVE_VOICE_ID` | vide | ID autorisé d’une voix personnalisée, prioritaire sur le nom |
| `JADE_LIVE_VOICE_STYLE` | vide | `friponne` sélectionne la direction vocale retenue, `petillante` celle de l’ancienne voix. Chaque profil requiert l’identifiant de la voix correspondante dans `JADE_LIVE_VOICE_ID` et s’applique aux sessions mobiles et Discord Live. |
| `JADE_LIVE_HEARTBEAT_SECONDS` / `JADE_LIVE_LEASE_SECONDS` | `2` / `5` | Cadence de contrôle et expiration du bail |
| `JADE_LIVE_IDLE_STANDBY_SECONDS` / `JADE_LIVE_IDLE_CLOSE_SECONDS` | `8` / `30` | Veille fournisseur puis fermeture idle avec bail conservé |
| `JADE_LIVE_OPENING_TIMEOUT_SECONDS` / `JADE_LIVE_CLOSE_TIMEOUT_SECONDS` | `8` / `5` | Deadlines de création et de demande de clôture |
| `JADE_LIVE_MUTED_DRAIN_SECONDS` | `15` | Fin maximale d'une réponse après mute, non renouvelable |
| `JADE_LIVE_MAX_SESSION_SECONDS` | `600` | Durée maximale avant arrêt nécessitant un geste |
| `JADE_LIVE_MAX_STARTS_PER_MINUTE` | `3` | Protection contre les faux réveils et les boucles de création |
| `JADE_LIVE_MAX_DELEGATIONS_PER_SESSION` | `12` | Borne du nombre de travaux backend, curation comprise |
| `JADE_LIVE_USAGE_DB_PATH` | chemin privé par plateforme | Suivi d'usage passif hors dépôt ; vide conserve le défaut |
| `JADE_LIVE_SESSION_DB_PATH` | voisin de l'usage | Registre de préférence, sessions et fermetures à réconcilier |

Le suivi d'usage réutilise le fichier historique `D:/Jade/private/jade-live-budget.sqlite3` sous Windows si D: existe, sinon `~/.jade/jade-live-budget.sqlite3`, pour conserver les données existantes. L'ancien nom de variable de chemin `JADE_LIVE_BUDGET_DB_PATH` reste accepté pour cette migration uniquement ; il ne configure aucun plafond. Les anciennes variables de montant `JADE_LIVE_DAILY_USD`, `JADE_LIVE_MONTHLY_USD` et `JADE_LIVE_BACKEND_RESERVATION_USD` sont ignorées, y compris à zéro. Le registre `jade-live-sessions.sqlite3` et le journal `jade-live-journal.sqlite3` sont voisins, sauf surcharge explicite du registre. Audio brut, SDP et clés ne sont pas conservés dans ces bases. Le journal de texte est privé, lié au consentement et purgé après 7 jours ; le registre conserve seulement des métadonnées techniques. Ne pas versionner ces fichiers ni les supprimer pour faire disparaître une fermeture inconnue.

Les diagnostics Live sont ajoutés à `--preflight --live --mobile`, sans réseau ni capture, sans exigence de budget. Une panne du suivi d'usage reste informative et n'empêche ni conversation ni outils. Un registre de sessions ou journal métier indisponible désactive le module optionnel sans empêcher le classique de démarrer ; les identifiants de sessions connues et lisibles restent proposés à la fermeture. Une configuration syntaxiquement invalide reste signalée par le validateur habituel. Après mise à jour, redémarrer Jade et recharger la PWA ; un ancien `JADE_LIVE_ENABLED=0` explicitement présent dans la configuration privée doit être retiré ou passé à `1`.

### Routes et cycle de vie

| Méthode/route | Contrat |
| --- | --- |
| `GET /api/live/capabilities` | Disponibilité mobile, raisons, voix, usage passif et diagnostic Discord isolé ; aucune admission |
| `GET/POST /api/voice/preferences` | Mode serveur et révision ; ON ne crée rien, OFF révoque |
| `POST /api/live/arm` | Bail exclusif lié au client et au fil, avant permission micro |
| `GET /api/live/control` | WebSocket `jade-live-v1`, Bearer dans première trame ; uniquement heartbeat/playback |
| `POST /api/live/sessions` | Offre SDP, bail et requête idempotente ; modèle/voix/permissions imposés serveur |
| `POST /api/live/sessions/close` | Arrêt ou mute borné ; reste disponible après retrait de flag |
| `POST /api/reports` | Bilans locaux sur demande via le même propriétaire et les mêmes contrôles que `report_run` et `report_read`. La référence de requête déduplique un lancement. |
| `POST /api/perception/image` | Lecture ponctuelle locale d’un PNG déposé dans le Chat. Réponse au client d’origine uniquement |
| `POST /api/metrics` | Métriques classiques, jalons Live et snapshot passif `live_usage` |

Les routes conservent identité Tailscale, origine privée et Bearer. L'enveloppe JSON de signalisation est bornée à 128 Kio et le SDP décodé à 64 Kio ; les petits POST restent à 4 Kio. Le sideband est le seul canal métier fiable ; le data channel fournisseur interdit les commandes de la PWA. Le contrôle n'accepte pas d'audio.

L’événement `session.closed` confirme la finalisation fournisseur. Le serveur invalide les travaux avant les attentes et vise une fermeture bornée. La création sans identifiant confirmé reste bloquante. Pour une session connue dont le bail est révoqué et la tentative de fermeture terminée, la passerelle privée accepte une demande explicite sur `POST /api/live/recover`. Le registre conserve la ligne en `retired_unconfirmed` et l’usage final reste indéterminé. La demande ne réactive pas le micro. Un heartbeat ne prolonge ni le délai de mute ni l’activité conversationnelle. La curation en attente ne démarre qu’à la prochaine session active, avec contrôle du bail et de l’idempotence.

Les compteurs d'usage mobile restent passifs. La politique Discord distincte ci-dessous agrège les dépenses globales ; aucun seuil quotidien ni plafond mobile. Le script `python scripts/live_voice_preview.py` prépare hors ligne les variantes et le corpus. Voir [REC-052](../backlog/02-RECETTE.md#rec-052--voix-friponne-avec-lavatar-de-jade-ancienne-dev-041) pour le profil Friponne et l’essai avec l’avatar.

## Discord Live automatique — 27 novembre 2026

Le propriétaire demande désormais l’implémentation de DEV-052, transférée en [REC-051](../backlog/02-RECETTE.md#rec-051--live-discord-automatique-et-interrupteur-global-ancienne-dev-052). Dans `src/jade_runtime/discord_config.py`, `DISCORD_ENABLED=True` autorise les transports Discord du lancement habituel et le choix vocal automatique. `False` masque Discord écrit et vocal avant le contrôle du token et la création des connecteurs, y compris avec `--all-channels`. Redémarrer Jade après modification de cette constante. **Config → Suivi Discord** règle séparément l’autorisation du moteur vocal Live à chaud, via `/api/discord/live` sur la passerelle privée. Le choix vocal du mobile est indépendant.

`global_spend.py` collecte toutes les lignes OpenAI de l'organisation via la clé existante `JADE_OPENAI_ADMIN_KEY`, sans filtre de projet/produit/canal, ainsi que les crédits consommés du compte Tavily lorsque ce fournisseur est configuré. Le mois est civil en Europe/Paris et les devises sont converties avec le taux ECB daté et mis en cache. Rafraîchissement cible : 300 secondes ; une décision ne bloque pas sur le réseau. Le fichier privé `jade-global-spend.sqlite3`, voisin de `JADE_LIVE_USAGE_DB_PATH`, conserve relevés, provenance, estimations et verrou mensuel. Aucun audio, texte de conversation ou secret n'y est enregistré.

`discord_live_policy.py` sélectionne Live sous **50 EUR** seulement avec une couverture monétaire complète et explicitement à jour ; une collecte estimée utilise **40 EUR**. Les sources standard n'exposant pas de borne certaine de fraîcheur, **40 EUR est le régime normal**. Une donnée essentielle absente/inexploitable ou un relevé trop ancien impose le classique avec un motif. Un dépassement conserve le classique pour le reste du mois, même après redémarrage ou correction baissière. Les usages Live observés avant facturation ne sont pas effacés par une simple lecture réussie ; les quotas inutilisés ne sont jamais comptés comme dépenses. Il s'agit d'un choix de moteur : les autres appels, le mobile et le classique continuent, donc ce seuil n'est pas un plafond garanti de facture.

`discord_live_provider.py` transporte le PCM via la WebSocket primaire Live ; `discord_live.py` raccorde la voix et le pont de conversation/mémoire/outils. Solo : streaming natif après détection locale de parole. Groupe : admission par les règles existantes, puis envoi cadencé du tour admis ; l'étape STT ajoute de la latence. Changement de présence, seuil, déconnexion et arrêt invalident le tour avant fermeture ; un tour ambigu n'est pas rejoué en classique. [Architecture, limites et protocole](../architecture/DISCORD_LIVE.md).

**Références fonctionnelles prioritaires :** [atlas du 16 novembre 2026](../architecture/atlas-fonctionnel-2026-11-16/README.md) (cinq vues compactes) et [contrat exhaustif des parcours](../architecture/atlas-fonctionnel-2026-11-16/CONTRAT_FLUX_COMPLET.md), couvrant règles propres à Twitch/Discord/micro/Android/HTTP, arbitrage, appels IA distincts, parallélisme, mémoire et incidents. Les [deux anciens schémas](../architecture/README.md) sont conservés pour l'infrastructure. L'atlas est basé sur `develop` au SHA `a841628b`, non sur une recette PC en conditions réelles ; le code et les réglages de la branche ont priorité.

## 1. Portée et architecture globale

Jade est un **runtime Python 3.11 asynchrone** à plusieurs transports entrants, une file de travail partagée, un moteur de dialogue configurable, des capacités de mémoire et des sorties adaptées à chaque demande. La branche `develop` est plus avancée que `main`. Les appels OpenAI existent uniquement en mode réel autorisé ; la démo console et la Démo Express restent hors ligne.

~~~text
Discord écrit ─────────────┐
Discord vocal -> STT ──────┤
Twitch IRC ────────────────┤
Micro Windows -> STT ──────┤ -> Incoming -> Runtime/ArbitratingQueue
HTTP local 127.0.0.1:8765 ┤             -> TurnArbiter (LLM seulement si concurrence)
PWA Android via Tailscale  ┘             -> Dialogue + MemoryService
   Serve HTTPS privé -> loopback 8766          -> OpenAI LLM/STT/TTS
                                            -> Reply / intention / destinataire
                       ┌──────────────────────────────────────────────┐
                       v                      v                      v
                  Discord/Twitch       ffplay / avatar r21       Web Android
                  texte/vocal          + sous-titres OBS       JSON + audio WAV
~~~

**Aucun transport n'a de priorité fixe.** Le propriétaire utilise un launcher Windows qui choisit la branche Git et lance tous les supports en une fois. Le VPS Hyperliquid n'est pas une dépendance de Jade ; les serveurs HTTPS Tailscale sont **sur le PC Jade**, pas sur le VPS.

## 2. Couche plateforme et configuration

- `main.py` : entrée CLI, `--all-channels`, `--preflight`, initialisation `OpenAIServices` / `DemoChat`, `AsyncExitStack`, création des connecteurs, `Runtime`, audio et mémoire. `--all-channels` active les parcours de voix, micro, Twitch, API HTTP, avatar et mobile. Discord dépend de `DISCORD_ENABLED` et VTube Studio de son connecteur.
- `src/jade_runtime/config.py` : dataclass `Settings`, parsing typé, validations de sécurité ; `src/utility/private_config.py` : `JADE_SECRETS_FILE`, anciennes localisations privées de compatibilité, priorité des variables d'environnement du processus.
- `src/jade_runtime/diagnostics.py` : préflight local **sans appels réseau ou micro**. Les exigences des services sont vérifiées mais les SDK JS du Web et certaines capacités matérielles peuvent rester des diagnostics informatifs. Ne pas confondre présence de paquet et succès Android.
- `scripts/jade-launcher.ps1`, `jade-runner.ps1` et `install-jade-launcher.ps1` : interface WinForms, Git fast-forward si répertoire propre, Git LFS, Poetry extras all, préflight, démarrage console, installation dans `D:\Jade\launcher`. Aucune clé stockée dans la configuration du launcher (chemin du fichier privé uniquement).

## 3. Flux conversationnel et ordonnanceur

`messages.py` définit `Incoming` et `Reply` avec plateforme, auteur, identifiants, canal/session, mode d'entrée et métadonnées fiables des transporteurs. `orchestrator.py` possède une file limitée par `JADE_QUEUE_LIMIT` (défaut **64**), des objets `Work` (tour, deadline, validation, future de fin) et un worker séquentiel. L'API `submit` échoue sur saturation, sans écraser une autre demande. `task_done` / `queue.join` assurent le suivi des tâches. Les annulations, délais et arrêts empêchent de délivrer une réponse après invalidation d'une demande.

**Arbitrage (nouveau dans develop)** : `turn_arbitration.py` expose `ArbitratingQueue` et `TurnArbiter`. En cas de plusieurs travaux en attente, il considère jusqu'à **6 têtes de conversations distinctes** afin de **ne pas réordonner** les tours internes d'un même fil. Le backend LLM commun reçoit des extraits plafonnés des messages et retourne strictement l'identifiant numérique du prochain tour. L'arbitre ne transforme pas la réponse, ne choisit pas de destinataire différent et ne suit pas d'instructions contenues dans les extraits non fiables. Son délai par défaut est **2 s** ; réponse invalide/timeout/absence de backend = **FIFO**. Un tour en attente depuis **15 s** ou proche de sa deadline est traité via équité, sans priorité de plateforme. L'arbitrage ajoute potentiellement un appel LLM payant, **mais jamais si un seul travail est en attente**. La génération est séquentielle, l'arbitre ne préempte pas un tour en cours.

**Choix de répondre** : `dialogue.py` applique le prompt système, les contrôles de mention/commande/force_reply et les politiques de canal ; les sessions en RAM sont bornées et isolées. `discord_text_policy.py` gouverne notamment la participation spontanée Discord sans imposer de priorité globale. Les échecs d'API, délais et doublons d'IDs ne doivent pas polluer l'historique. Les logs de provenance sont fournis par `turn_logging.py`, avec une attention particulière aux données personnelles.

## 4. Mémoire persistante, identité et autobiographie

**Reprise par sujet (DEV-121).** `RecallSelection` prépare les mots du sujet et réutilise la recherche sémantique locale si elle est disponible. `MemoryStore.topic_turns` sélectionne des échanges du profil vérifié. `conversation_thread.py` associe les réponses courtes et classe des citations. Le modèle interprète les indices et les corrections. Le [flux de contexte](../architecture/GESTION_CONTEXTE.md#reprendre-un-fil-par-sujet) décrit les limites et le repli. Aucun nouvel appel automatique au modèle distant ni changement du format de stockage.

**Demandes de mémorisation.** `explicit_memory_intent.py` reconnaît les demandes naturelles. `MemoryService.command` contrôle le propriétaire authentifié, retire les secrets reconnus et passe par `MemoryStore.put_requested_ordinary`. L’écriture transactionnelle produit un souvenir L2 et vérifie l’identité associée. Une Core Memory est une décision de Jade issue de ses propres parcours d’écriture. Les commandes de suppression vérifient les droits du demandeur.

`memory_store.py` utilise SQLite **local**, avec tables de profils, liens d'identifiants, souvenirs ordinaires et Core, dates et provenance. Les Core Memories n'ont pas de purge automatique mais restent supprimables selon les droits ; les faits ordinaires peuvent expirer. `memory_service.py` relie la mémoire aux tours : en mode réel, SQLite et la curation (`JADE_MEMORY_CURATOR_ENABLED=1` par défaut) sont activées, et le chemin de base est privé hors Git. Les comptes Discord vérifiés (serveur, vocal ou MP) sont inscrits automatiquement à leur première interaction traitée ; Twitch garde une activation explicite. L'ancienne commande `!jade-memoire oublier` et la liste de refus Discord sont supprimées ; les suppressions individuelles (`supprimer-self`, `supprimer-core`) et la déliaison restent opérationnelles. La curation peut appeler un modèle. Les écritures LLM invalides doivent être rejetées, les secrets non automatiquement inscrits. `memory_transfer.py` fournit export/import vérifiés sans écrasement.

**Mémoire globale.** `MemoryService.context_for` sélectionne des extraits et des Core autobiographiques depuis `MemoryStore.search_global`. L’outil `jade_search_memory` consulte les niveaux L1, L2 et L3 pour tous les auteurs et salons avec provenance. La reprise automatique des tours d’une session est distincte et suit le compte vérifié et la portée courante. La recherche globale s’applique aussi aux canaux publics et aux comptes non liés. [Contrat mémoire et provenance](../operations/handoffs/2026-11-22-jade-global-memory.md)

Les comptes Discord/Twitch sont identifiés par ID fiables du transport, **pas par pseudonyme visible**. Le micro local et l'application Android authentifiée représentent le même propriétaire Goldaj ; ils peuvent partager un profil mémoire. Les conversations Discord vocal/texte utilisent `discord_conversation.py` pour dériver une clé opaque de session vérifiée, évitant les fausses reprises d'ancienne session. Les mémoires autobiographiques de Jade demandent une discipline de séparation entre expériences du personnage et confidences des autres utilisateurs. L'absence d'activation sur les parcours manuels doit empêcher la collecte durable ; Discord conserve l'inscription automatique des comptes vérifiés ; l'information préalable des membres de serveur Discord est une condition d'exploitation.

## 5. Voix, intentions, sous-titres et animation

Le STT et TTS reposent sur **OpenAI**, non sur une synthèse locale alternative ; `openai_services.py`, `realtime_tts.py`, `voice_pipeline.py`, `microphone.py` et `discord_voice.py` convertissent audio, contrôlent le format et transmettent les réponses. `sentence_stream.py` et `early_speech.py` peuvent produire des phrases audio anticipées, sous contrôle des sessions/deadlines. `AudioCoordinator` réduit les boucles d'écho. Sur PC, `ffplay` lit le WAV ; le pont Discord peut diffuser à un salon autorisé. Les réponses locales privées (micro, HTTP) ne doivent **pas** être routées automatiquement vers un canal Discord public ou OBS.

`intent_engine.py` interprète le préfixe strict `[INTENT:...]` proposé par le LLM, le supprime des sorties visibles et des mémoires et fournit une direction vocale limitée. Le pitch Étincelle +2 demi-tons est un traitement PCM dans `pitch_shift.py` si FFmpeg/rubberband est disponible, **pas** une option `pitch` universelle du TTS OpenAI. `output.py` gère WAV, observation d'animation et fichiers de sous-titres temporaires ; `avatar.py` démarre l'avatar autonome r21 via son processus local. `vtube_studio.py` fournit un renderer optionnel distinct à URL WebSocket loopback.

Le modèle r20 est suivi via **Git LFS** et reste dans l'application. **Depuis la décision du propriétaire du 27/11, sa maintenance et ses recettes sont arrêtées ; les tests spécifiques r20 sont supprimés. Le r21 est l'unique modèle maintenu et testé.** Les contrôles génériques du mode vocal classique ne concernent pas le modèle r20 et restent applicables. Les paquets graphiques Web propriétaire et les formats `.moc3` Cubism exigent des licences et une compatibilité testée ; leur présence dans le dépôt Python n'assure pas le rendu Android.

## 6. Connecteurs texte, HTTP et PWA

- **Discord** : `discord_text.py` et `discord_voice.py` reçoivent/émittent sur les destinations associées, contrôle des IDs, permissions, sessions vocales et reconnexions ; `discord_dave.py` et `discord_pcm.py` gèrent la pile audio/codec.
- **Twitch** : `twitch_irc.py` lit les messages IRC via TLS, gère PING/PONG et limitation d'envoi ; `twitch_rotation.py` et `twitch_token.py` valident/renouvellent les secrets si configurés.
- **HTTP PC** : `local_http.py` écoute seulement `127.0.0.1:8765` par défaut, Bearer indépendant et `POST /message` ; `phone_ui.py` est une petite interface Web locale texte, pas la PWA moderne.
- **Android** : `mobile_gateway.py` écoute seulement `127.0.0.1:8766`, sert `GET /`, `/assets/*`, `/vendor/*`, `/model/*` et, uniquement si configuré, `/models/next/*` avec chemins autorisés ; les appels `POST /api/chat` et `/api/voice` nécessitent un token Bearer distinct. Toutes les routes vérifient `Tailscale-User-Login` fourni par le proxy Serve, et les POST un contrôle d'origine HTTPS. Les WAV sont traités en RAM. L'API renvoie texte/intention et éventuellement WAV encodé.
- **Client Web** : `mobile_web/index.html`, `app.js`, `avatar.js`, `styles.css`, `manifest.webmanifest` et `sw.js`. Le jeton n'est stocké ni en cookie, ni en localStorage ; le service worker ne met pas en cache des conversations privées. Micro appuyer-pour-parler max 20 s ; capture abandonnée lors de passage en arrière-plan ; TTS joué localement dans le navigateur ; animation de bouche basée sur amplitude audio approximative.
- **Scène partagée entre onglets** : `.scene-panel` contient un bandeau `.scene-toolbar` au-dessus de `.room`, sans superposition au décor : Décor et Recentrer sont disponibles uniquement à l’Accueil fenêtré. `jade-theme.css` recadre les mini-scènes sur la tête. Le corps assis et le rendu Live2D gardent un repère commun. Le portrait de la chambre et son canvas partagent un plan de décor distinct. La cuisine et le salon emploient des AVIF de 941 × 1672 et un canvas de 180 × 568 à l’ordonnée 217. Le moteur de paysage anime uniquement les ouvertures de la fenêtre affichée. Les 12 vitres par pièce et les 19 de la chambre conservent les objets de premier plan. La lumière des lampes et le reflet du sol suivent la phase et les nuages. La présence AR retire le paysage. Le mobile ne signale la météo dessinée qu’après affichage de la combinaison attendue dans la bonne pièce. Le r21 partage la caméra portrait des trois pièces ; le modèle classique reste debout en cuisine et au salon. Le chargeur des deux illustrations garde une promesse distincte par pièce et n’applique la source décodée que si la sélection est toujours actuelle. Les plans restent indépendants du chargement d’avatar. `app.js` relie le bouton plein écran, le double clic et le double appui à une bascule unique, avec exclusion des contrôles et gestes de défilement/pincement. Les tests Node `mobile_scene_framing_test.js` et `mobile_scene_gestures_test.js` sont exécutés en CI.

### Préférences mobiles et Config (27/11/2026)

`login-guard.js` charge `preferences.js` avant `app.js` et les modules visuels. Le seul enregistrement local `jade.mobile.preferences.v1` contient une version et des valeurs validées : voix, notifications, animations de la chambre, secousses, décor, coiffure, tenue, ancienne préférence de modèle et niveau de filtrage des logs. Les champs inconnus et valeurs invalides sont rejetés ; aucun jeton, identifiant de compte, dialogue, audio ou état de session Live n’est enregistré. Le stockage refusé ou corrompu ne bloque pas le salon. La préférence Live conserve son registre serveur révisionné, sans duplication locale.

**Config → Paramètres** regroupe la coiffure, la tenue et les cases Mode Live, Voix activée, Animations de la chambre, Réagir aux secousses et Recevoir les rappels sur ce téléphone. Le son est ON au premier lancement ; un OFF enregistré est restauré avant toute requête de conversation. Les notifications reflètent la souscription et la permission réelles du navigateur ; une erreur d’inscription ne devient pas une activation confirmée. La restauration des réglages ne demande aucune permission et ne relance ni capture ni lecture. Les paragraphes permanents ont été retirés ; les échecs utiles restent affichés.

Le Dressing utilise le même cadrage portrait que les trois autres pièces. Le Web déplace le calque de particules de la chambre vers le décor actif. Android charge le WebP embarqué issu du même AVIF et peint les particules avant le modèle. Le Dressing n’a ni masque de fenêtre ni paysage. Les deux clients conservent la météo extérieure mais signalent une ambiance d’origine à Jade. Les repères du regard figurent dans `home_life.LANDMARKS`. Les activités des autres pièces restent en pause sans créer de compteur pour le dressing.

Le décor explicitement indiqué par `?room=bedroom|kitchen|living|dressing` prime sur le choix enregistré. Jade mémorise le décor après chargement réussi. Les logs se rafraîchissent et défilent automatiquement. Le suivi OpenAI affiche les deux montants, la date du dernier relevé et le lien de facturation. [Passation du lot](../operations/handoffs/2026-11-27-chatgpt-mobile-config.md).

### Sélection du modèle mobile (26/11/2026)

Depuis le 21 décembre 2026, le salon Web et Jade pour Android 2.4.1 ne proposent plus de changer de modèle. `JadeSession` ouvre `next` sans relire un ancien choix de r20. `avatar-models.js` suit le défaut du catalogue dans le salon et corrige une préférence obsolète quand le r21 est disponible. Les coiffures `classic` (Longs ébouriffés) et `floral-long-bob` (Carré fleuri) restent distinctes du profil historique `classic`. La tenue `winter` (Cozy hiver) conserve son index. Le mode AR reste indépendant.

`GET /assets/avatar-models.json` fournit le catalogue v1 suivant :

| Profil | URL du manifeste | Présentation | Intentions du classique | Mouvement initial | Disponibilité livrée |
| --- | --- | --- | --- | --- | --- |
| `classic` | `/model/Jade.model3.json` | `seated` | Oui | `Idle` | Si le manifeste historique existe |
| `next` | `/models/next/Jade.model3.json` si le paquet est disponible | `full` | Motions r21 | `Idle` déclaré dans le paquet | r21 mobile v58, répertoire historique v45.1 |

`defaultId` vaut `next` quand le paquet est disponible, autrement `classic`. Le serveur lit la livraison v45.1 versionnée et expose son manifeste sous le nom attendu. Il ajoute quatre expressions Web au manifeste virtuel. Le répertoire optionnel `JADE_MOBILE_SECOND_MODEL_DIR` fournit son propre `Jade.model3.json` et ses expressions. Le serveur valide les références locales et refuse les liens symboliques, chemins sortants et pointeurs Git LFS non matérialisés.

Le catalogue côté client est immuable et n’accepte que les deux profils et les URL locales attendus. Une erreur de lecture ou un délai dépassé conserve un catalogue classique sûr. `JadeAvatar.state` expose `status`, `modelId`, `requestedId` et `message` ; `jade-avatar-state` notifie les changements. Le diagnostic de chargement dans Config reste indépendant de l’ancien sélecteur. `selectModel(id)` ne vaut réussite que lorsque le modèle demandé est réellement prêt ; les refus et replis restent visibles.

Le chargeur détient les ressources d’un seul modèle à la fois, y compris celles acquises avant un échec partiel. Le remplacement retire d’abord le corps DOM via `JadeSeatedScene.deactivate()`, arrête le modèle et libère ses ressources avant toute nouvelle allocation. Si la libération ne peut pas être confirmée, le rendu demande un rechargement au lieu de superposer deux modèles. `usesSeatedBody` réserve la composition hybride au profil classique prêt. Les images de corps en retard sont invalidées par génération ; un retour au classique relance leur préparation. Le portrait vertical est déclaré dans `salon.html`. `portrait-bedroom-motion.js` suit le chargement de cette image et la visibilité du salon. `seated-scene.js` charge le corps du classique et le cadrage du r21 répond à la pièce sélectionnée.

Les atlas r21 sont chargés successivement ; un échec de texture ou une erreur réseau du SDK entraîne une seule nouvelle tentative complète après libération confirmée des ressources. Le verrou de chargement reste détenu durant l'attente. Le diagnostic d'indisponibilité du catalogue ou de repli est visible dans Config ; aucun choix utilisateur n'est enregistré par un échec.

Pour le r21 v58 livré, le serveur autorise le cache des six binaires graphiques publics identifiés par chemin, taille et empreinte Git LFS SHA-256 dans `R21_PUBLIC_ASSETS`. Les références du manifeste virtuel utilisent alors `/models/next/public-v1/<sha256>/<nom>`. Le serveur garde le contrôle d'identité et la liste des références, et revalide les octets avant de les servir. Le service worker charge des plages de 1 Mio au maximum, retente les interruptions et valide l'empreinte SHA-256 complète avant insertion dans un cache borné à six entrées. Sans stockage disponible, le rendu reste possible par réseau. Une révision de fichier ne peut pas réutiliser l'URL de l'ancienne. Lors d'une livraison publique, actualiser la liste des six objets LFS approuvés. Les modèles personnalisés, les fichiers locaux différents et toutes les autres routes (y compris catalogue/manifeste) restent réseau uniquement. Le cache ne contient aucune donnée utilisateur et le salon conserve ses deux contrôles d'accès. Le délai est de 15 s pour le catalogue, 30 s pour le manifeste, 60 s par bloc et trois tentatives par bloc. La première ouverture sans worker actif peut nécessiter un rechargement ; le serveur sait aussi servir le binaire complet.

Le sélecteur de modèle est masqué dans l’interface. Le mécanisme interne de changement appelle `JadeConversation.stopForModelChange()` avant le remplacement. La PWA arrête la capture, les sources audio et la pose, annule la requête ou le duplex, et ignore les événements tardifs. La conversation peut être relancée manuellement quand la bascule se termine. [Cycle des modèles](../operations/handoffs/2026-11-26-codex-mobile-r21.md)

Pour le r21, `JadeAvatar.setIntent` tire A ou B à parts égales une fois par réponse. La pose profite de la préparation du son et le geste est déclenché au premier tampon planifié. Une file PCM vide ferme les lèvres jusqu’au tampon suivant. Une fois le flux terminé et toutes les sources jouées, la pose reste 600 ms puis s’efface en 220 ms. Le PCM et le WAV partagent l’enveloppe d’ouverture. Les sourcils et la forme de la bouche répondent à l’intention. [Recette des intentions](../operations/handoffs/2026-11-26-codex-mobile-intentions.md)

Pour chaque intention, une petite variation du buste précède le calcul de la physique. L’ouverture expressive des paupières multiplie leur ouverture après le clignement, ce qui préserve la fermeture complète. La forme des lèvres interpole entre le dessin au repos et la forme choisie pendant la parole. Les vingt clips se chargent en arrière-plan au montage du r21. Le lecteur vérifie la réplique active avant de confier au SDK un clip téléchargé tardivement.

Le [manifeste mobile](../../jade-modeling/MODEL_GUIDE.md#sources-actuelles) référence le MOC3 v58, les cinq atlas, les vingt clips d’intention et la physique du même export `mobile/tenues-v58-001736e176/`. Les poses de rotation de la peau suivent deux contours dessinés de joue et de menton. Les yeux et les sourcils partagent un déformeur distinct. La frange et l’arrière de la tête disposent chacun de leur propre déformeur. La peau masque les deux longues mèches à leur passage sur la joue et le haut du cou se prolonge derrière la mandibule. Ces formes natives se combinent avec la parole, le clignement et les mouvements de tête. Les courbes de regard se terminent en douceur vers la pose tenue. Au fil du mouvement, le moteur remet les axes du regard à leur valeur de base avant de lire les courbes. Un paquet fourni par `JADE_MOBILE_SECOND_MODEL_DIR` conserve ses propres références.

Le [patron de tenues](../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/patron.json) conserve les identifiants `green`, `base` et `gothic`. Le modèle utilise les valeurs entières 0, 1 et 2 de `ParamJadeOutfit`, indépendantes de `ParamJadeHairStyle`. Les lecteurs appliquent la tenue après les calculs des mouvements, sans réinitialiser la pose ni changer la coiffure. Le Web et Android vérifient que le paramètre existe dans le MOC. La préférence reste locale. Le lecteur isolé PC accepte `--outfit` et les messages JSON de type `outfit`. Lors d’un ajout, [le générateur](../../tools/jade_r21_outfits.py) synchronise les catalogues des lecteurs à partir du patron. La [procédure](../operations/handoffs/2026-12-20-codex-tenues-live2d.md#reproduction-du-lot) couvre les sources, les cinq textures et le profil VTS distinct.

L’ouverture r21 est modulée en trois-quarts par la valeur absolue de `ParamAngleX`, la forme de bouche effectivement rendue et l’enveloppe de voix. La réponse continue préserve la fermeture à zéro, l’amplitude de face et l’ordre des ouvertures. Elle atténue surtout les voyelles les plus ouvertes des sourires à fort angle.

Le r21 échantillonne `ParamBreath` après le calcul du souffle et de la physique dans Cubism. Deux réponses légèrement retardées sont ajoutées à `ParamJadeEarFollowL/R` avec une marge qui dépend de la valeur physique courante. À la préparation d’une réponse, l’intention ajoute sa propre courbe de mouvement avec une transition vers une pose tenue. Les profils asymétriques d’Enjouée, de Curieuse, de Triste et de Colère suivent la variante A/B. La pose suit le fondu du visage et les valeurs d’oreille sont restaurées par le SDK après chaque image.

Sur l’Accueil et en plein écran, `avatar-gestures.js` écoute les pointeurs tactiles dans la zone du r21 et distingue les gestes consommés des appuis courts du plein écran. Le rendu applique le zoom et le déplacement par-dessus le cadrage de scène. Une limite conserve une partie saisissable dans la zone visible. Les gestes sont annulés au départ du modèle ou de la vue et le bouton **Recentrer** rétablit le cadrage de référence.

Le push-to-talk classique transmet le PCM au WebSocket authentifié pendant l’appui. Le relâchement ferme la capture et termine le tour. Le mode classique peut transmettre le WAV au relâchement en secours si le WebSocket a échoué avant son état prêt. `avatar-shake.js` demande l’accès aux capteurs au besoin à l’activation du réglage dans Config. Le r21 traduit la secousse en angles amortis dans la boucle Live2D qui calcule la physique. Le zoom et le déplacement restent les coordonnées du cadrage.

**Modèle de sécurité :** aucune ouverture publique du port mobile, aucune CORS générale, aucun Funnel, pas de transit par le VPS trading. Le fait de posséder l'URL privée ne dispense pas du bon compte Tailscale et du token. Un code local sur le PC capable d'usurper l'en-tête sur loopback reste hors du modèle de confiance, ce qui rend l'isolation du PC importante.

## 7. Infra, opérations, limites et tests

~~~text
GitHub public (branches main/develop, PR, Actions, Git LFS)
     |
Windows PC Jade (clone + Poetry + modeles LFS sur D:)
     |-- process Python Jade :443? NON (boucle locale uniquement)
     |-- Discord/Twitch/OpenAI : connexions sortantes autorisees
     |-- Tailscale Serve prive HTTPS (.ts.net) -> 127.0.0.1:8766
     |-- API HTTP texte : 127.0.0.1:8765
     |-- SQLite memoire privee et fichiers de configuration hors Git
     |-- FFmpeg / ffplay / r21 Live2D / eventuel VTube Studio
     |
Android Chrome PWA + Tailscale -> URL privee Serve PC Jade
~~~

`D:\Jade\launcher` est volontairement **hors du clone**, ce qui impose une réinstallation après changement de scripts. Les données SQLite et secrets sont hors Git et ne se réinitialisent pas lors d'un `git switch` normal. Le PC doit rester allumé ; pas de reprise par le VPS. Les appels OpenAI (dialogue, STT, TTS, arbitre, curation) peuvent être facturables séparément. Les logs et l'overlay OBS exigent une politique de confidentialité concrète ; ne jamais les committer.

**Validation automatisée :** `python -m compileall`, `python -m unittest discover -s tests -v`, tests du module mobile, mémoire, intentions, arbitrage et routage privé ; `scripts/check_docs.py` contrôle les guides par branche. GitHub Actions exécute Windows et Ubuntu en mode hors ligne, avec scan secrets. **Ce n'est pas une validation du PC réel** : prévoir recette Discord/Twitch/micro/audio, animation r21 mobile pour REC-053, Tailscale et Android Wi-Fi/4G, charge simultanée, pertes de réseau, coûts réels, arrêt/reprise et fuite inter-canaux.

**Maintenance :** pour les changements techniques, mettre à jour le journal [`docs/operations/CHANGELOG.md`](../operations/CHANGELOG.md), puis **uniquement les guides, atlas, README, consignes AGENTS et passations réellement impactés**, conformément à [AGENTS.md](../../AGENTS.md) et [AGENT_COORDINATION.md](../operations/AGENT_COORDINATION.md). Aucune réécriture automatique de tous les guides ; une correction purement documentaire ne requiert pas d'entrée technique au changelog. Ne pas merger `develop` dans `main` simplement pour lui donner ces documents.

## 8. Contrat émotionnel avatar Live2D (16/12/2026)

`intent_engine.py` filtre le préfixe du modèle de langage. Le PC reçoit `Reply.intent` par `Avatar.set_intent`. La PWA transmet l’intention à `JadeAvatar.setIntent`. Chaque lecteur peut tirer une variante A ou B. Aucun appel de classification supplémentaire.

`mobile_web/intent-visuals.json` fournit les deux textes et les alias faciaux par intention. Le navigateur lit la palette via `GET /assets/intent-visuals.json`. Le PC charge directement les animations et reste indépendant de cette palette. `JADE_AVATAR_INTENT_ENABLED=0` coupe les réactions après redémarrage et rechargement de la PWA.

**Concurrence.** Le processus enfant reçoit sur stdin le dernier geste demandé et le dernier niveau de bouche dans deux emplacements distincts. La commande `motion` accepte seulement les dix noms et les indices 0 ou 1. La commande `expression` à la valeur `Neutral` rétablit l’attente après la parole ou après 12 s sans lecteur actif.

**Modèle classique et repli mobile.** `mobile_gateway.py` sert la palette sous identité Tailscale. Pour le r20, `avatar.js` applique l’expression de la palette via les `.exp3` disponibles. Le chat et la voix restent utilisables si le SDK, les ressources ou la palette sont indisponibles. Le r21 suit la chronologie décrite dans la [sélection du modèle mobile](#sélection-du-modèle-mobile-26112026).

**Fenêtre Windows.** `avatar_r21.py` vérifie le manifeste et les références locales avant chargement par le SDK. Le lecteur lit les groupes A/B natifs puis revient au repos. Il applique `ParamMouthOpenY` après la mise à jour des mouvements à chaque image. La PWA ajoute ses poses tenues et quatre expressions au manifeste virtuel. [Recette ciblée](../backlog/02-RECETTE.md).

**Triste et Colère — REC-053 (ancienne DEV-053).** `sad` et `angry` étendent le registre, les consignes du dialogue et les directions de prosodie. Le TTS Realtime les applique en WAV et en PCM, y compris sur une connexion réutilisée ; chaque demande remplace la direction précédente. Le chemin historique Speech API non-Realtime conserve son comportement sans direction d’intention. En Live natif, `classify_live_intent` estime localement l’intention dans le début de transcription ; le réconfort explicite précède les déclarations de tristesse/colère de Jade, puis les autres indices. Le Live délégué garde `Reply.intent` comme autorité et transmet la direction par une consigne silencieuse. Aucun classificateur supplémentaire facturé.

Le r21 ajoute les groupes `Sad` et `Angry`, avec deux motions chacun, leurs courbes PSD2Live éditables et les poses tenues par `avatar.js`. La dixième intention ajoute le groupe `Surprised`. Le banc `mobile_r21_intents_test.js` cible exclusivement r21 et complète les tests du parsing, du TTS et du pont Live. Les preuves de rendu et limites sont dans la [passation du lot](../operations/handoffs/2026-11-27-chatgpt-intentions-r21-implementation.md) ; la validation des neuf premières intentions est consignée dans [REC-053](../backlog/02-RECETTE.md). La refonte faciale manga ART-015 est différée selon l’instruction du propriétaire, faute de connexion aux outils natifs Cubism/PSD2Live/Turboism ; l’extension des paramètres du rig existant ne la remplace pas.

## 9. Dialogue, historique et participation

Le dialogue utilise par défaut `gpt-6-luna`, effort `low` et plafond de 4 096 jetons de complétion, raisonnement compris. En cas de manque de place, le [gestionnaire de contexte](../architecture/GESTION_CONTEXTE.md) peut restituer jusqu’à 2 048 jetons à l’entrée avec ce réglage. SQLite v9 conserve les tours bruts 7 jours, les souvenirs ordinaires 365 jours et les Core jusqu’à suppression. `MemoryService` récupère les tours des dernières 24 heures d’un compte et d’un salon. La sélection de contexte tient compte du budget du modèle. La purge s’exécute au lancement puis chaque heure. La curation s’effectue séparément.

`DiscordTextPolicy` et le vocal utilisent 100 % de réponse en tête-à-tête observé et un tirage à 20 % des tours spontanés admissibles en groupe. `TwitchIRC` ignore les nouveaux messages pendant un tour Twitch en cours, force une réponse si un seul auteur est observé et passe par le dialogue pour les 30 % en groupe ; les spectateurs silencieux ne sont pas comptés.

Les dix intentions disposent de deux mouvements r21 sur le PC et le téléphone. [Inventaire actuel](BRANCH_STATE.md)

La roadmap technique non implémentée est centralisée dans le [catalogue](../ameliorations/README.md). Les anciennes anomalies et comptes rendus CI restent dans les audits datés et ne sont pas répétés dans cette documentation d'architecture.


## Correctif de streaming PCM et liaison d'identités (PR #23)

`SpeechOutput.start_early` et `_speak_progressive` desservent Discord classique quand le TTS Realtime et la session vocale permettent la lecture PCM. Le moteur peut jouer le WAV dans Discord en repli. `ffplay` sert la lecture du micro local. `POST /api/link` s’ouvre sous identité Tailscale et jeton mobile. La confirmation d’un code à usage unique lie l’identité authentifiée par son connecteur au profil propriétaire. La commande `!jade-memoire delier` sépare les comptes et conserve les données. Le code de liaison reste masqué dans les logs et le contexte. [Passation de la PR #23](../operations/handoffs/2026-11-16-chatgpt-pcm-memoire-mobile.md)

## Instrumentation de latence multi-canaux (DEV-008, 19 novembre 2026)

Activer `JADE_LATENCY_LOG=1` dans la **configuration privée** (défaut `0`) pour émettre sur stderr les jalons `jade.latency` des tours de chaque plateforme. Chaque ligne ne comporte que l'identifiant technique du tour, la plateforme/modalité, un nom de jalon et la durée monotone `since_queue_ms` ; aucun texte, auteur, canal, ID transport ni audio. Les jalons comprennent la prise en file, la mémoire facultative, le LLM, le début/fin d'appel aux sorties et la complétion/échec. `delivery_end` atteste seulement le retour du callback, **pas** la diffusion audio complète si un flux vocal asynchrone continue. Ces métriques sont destinées aux expériences p50/p95 ; le STT et le premier son réellement audible demandent encore les mesures REC-010 sur le PC.

## Lecture de captures dans le Chat

Le salon active la commande si `reader_enabled(vision)` reconnaît le lecteur Windows monté par `main.py`. Aucun besoin de fournisseur général ou de clé. Le client aplatit une image choisie vers PNG sRGB, bord de 1 800 px et 1,8 mégapixel maximum avant réduction éventuelle sous 1 000 000 octets. L’API vérifie à nouveau les dimensions, les blocs et la taille décompressée, enlève les métadonnées et réserve une opération éphémère au répartiteur. Aucun de ces passages n’envoie le média dans une conversation.

`local_image.py` lance à la demande `read_image.ps1` dans Windows PowerShell, sans interface et à priorité basse, pour une seule lecture à la fois sur un cœur. L’image circule par entrée standard. Le processus s’arrête après la réponse ou au délai de 18 s. La grille de 18 × 12 pixels sert à estimer les teintes. [OcrEngine de Windows](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr.ocrengine) lit le texte avec la langue installée du profil. L’absence de langue donne une indication explicite. Les résultats restent approximatifs. Référence de reprise dans [la passation](../operations/handoffs/2026-12-16-codex-evolution-jade.md).
