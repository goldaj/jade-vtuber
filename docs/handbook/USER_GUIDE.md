# Guide utilisateur de toutes les fonctions : develop

**Documentation correspondant au runtime de develop.** [Installation](INSTALLATION.md), [démo Express](DEMO.md) et [état exact de cette branche](BRANCH_STATE.md). Le produit ne demande **jamais à l'utilisateur de choisir le support à activer** : le launcher démarre tous les canaux ensemble, Jade choisit l'ordre de traitement. Les drapeaux de services individuels demeurent dans le CLI pour les diagnostics, pas comme profils du launcher.

## Parcourir le Web avec Jade

Envoie un lien ou pose ta question normalement à l’écrit ou à la voix. Le lecteur tourne sur le PC, y compris si tu parles dans l’application Android ou en GPT-Live sur Discord. Le téléphone conserve l’application installée.

Quand la recherche et le lecteur sont actifs, Jade peut lire les encadrés affichés par Google, les valeurs d’un convertisseur et les liens proposés. Tu peux dire « Regarde sur Google combien fait un mile en kilomètres », puis « Ouvre la deuxième source ». Jade peut relire le résultat dans le même fil. Un site ouvert est distinct d’un extrait du moteur. Si Google est indisponible, le moteur configuré prend le relais. Pour réactiver Google après une demande de vérification, [suivre ces étapes sur le PC](INSTALLATION.md#vérification-google-sur-le-pc).

- « Ouvre cette page, va jusqu’à la fin et retrouve le paragraphe sur les remboursements. »
- « Lis ce PDF intégralement, dis-moi s’il manque des pages, puis résume les exceptions. » Pour reprendre, indique le même document et garde le même objectif dans le fil.
- « Vérifie ce chiffre sur deux sources et explique pourquoi elles divergent. »
- « Lis le graphique. Distingue les chiffres indiqués de ceux que tu estimes. »
- « Regarde ton code sur develop et propose une amélioration. Cite le commit, le fichier et les lignes. »
- « Surveille cette page toutes les six heures. » Puis « Qu’est-ce qui a changé ? » ou « Arrête de surveiller cette page. »

Une vérification peut prendre plusieurs secondes. Une étude intégrale consomme plus de jetons et peut nécessiter plusieurs échanges. Jade doit signaler ce qu’elle n’a pas pu lire. Le lecteur consulte des pages publiques et les dépôts GitHub publics. Aucun accès à ta session personnelle de navigateur. Les propositions de code restent dans la conversation. [Fonctionnement et limites](../architecture/LECTURE_WEB.md).

## 1. Démonstration immédiate, sans compte

Installer `Installer-Demo-Express.cmd` sur Windows, puis menu Démarrer → **Jade Demo Express**. Interface graphique, portrait dessiné et dialogues **simulés** ; aucun coût, voix, connexion ni données persistantes. Utilisation directe : `Lancer-Demo-Express.cmd`. Pour la simulation interne du vrai runtime, installer Python/Poetry et lancer `poetry run python main.py` (message « Mode démo »). Ces options sont des **démos**, pas une désactivation du multi-support dans le produit opérationnel.

## 2. Démarrer la vraie Jade sur Windows

Après préparation de tous les connecteurs et validation locale, ouvrir `D:\Jade\launcher\Lancer-Jade.cmd`, choisir **la branche Git**, cliquer **« Mettre à jour et lancer toute Jade »**. Le launcher fait fetch/fast-forward, LFS, vérification Poetry, préflight puis démarre **une instance** de `poetry run python main.py --all-channels`. Pas de profils Discord/micro/mobile, pas de priorité accordée à un canal. Utiliser **Ctrl+C** dans la console pour arrêter proprement. Si Jade refuse de démarrer, relever le préflight et réparer le connecteur indiqué, pas sélectionner un mode partiel.

Un launcher installé hors Git ne se met pas à jour tout seul : réinstaller une fois via `Installer-Launcher-Jade.cmd` après modification de ses scripts. Il cible le disque **D:** du PC propriétaire ; un clone tiers peut utiliser la Démo Express ou une installation Python sans launcher.

## 3. Dialoguer sur Discord écrit

Ajouter le bot sur un serveur avec permissions/intents appropriés, configurer le token privé, activer le moteur complet. Jade reçoit et traite les messages écrits accessibles, répond dans le canal source quand c'est pertinent. Le comportement spontané Discord textuel est réglable via `JADE_DISCORD_TEXT_AUTO_RATE` (défaut 20 %) et `JADE_DISCORD_TEXT_COOLDOWN_SECONDS` (défaut 180 s). Mention, appel direct, contenu et politique interviennent. Le taux d'intervention n'est **pas une priorité d'ordonnancement sur le mobile ou le micro**.

Vérifier dans Discord que les messages privés ne sont pas diffusés oralement dans un canal public. La connexion n'est pas une preuve d'autorisation de lire ou diffuser tout contenu.

## 4. Converser sur Discord vocal

Configurer un salon vocal initial `DISCORD_VOICE_CHANNEL`, les droits du bot, le transport Discord et FFmpeg. Depuis le 27/11, **un seul paramètre dans `src/jade_runtime/discord_config.py`** contrôle Discord : `DISCORD_ENABLED = True` active le texte et la voix dans le lancement habituel, avec choix automatique du moteur vocal ; `False` désactive complètement Discord. Redémarrer Jade après ce changement. `--all-channels` respecte aussi cet interrupteur.

Le vocal utilise Live tant que les dépenses API mensuelles globales restent sous le seuil : **50 EUR si le suivi est complet et suffisamment à jour, sinon 40 EUR avec un suivi estimé exploitable**. Les relevés standard conduisent normalement au seuil de 40 EUR. Au seuil, Jade revient au parcours classique STT → dialogue → TTS pour le reste du mois. Sans données essentielles de coûts, elle reste en classique et indique la raison dans les journaux. La collecte OpenAI emploie la clé d'administration déjà prévue par `JADE_OPENAI_ADMIN_KEY` ; la clé normale du dialogue seule ne suffit pas à lire ces dépenses. Le mobile garde son propre choix Live/classique et n'a aucun budget financier.

Dans l’application, ouvre **Config → Suivi Discord** pour voir les minutes GPT-Live relevées ce mois-ci sur Discord. Décoche **Activer GPT-Live sur Discord** pour fermer le Live et reprendre en voix classique à la prochaine prise de parole. Recoche pour laisser les règles de dépense et de disponibilité décider. Jade attend une interaction dans le salon vocal sans saluer automatiquement les arrivées.

En tête-à-tête, la parole peut être transmise directement au Live. En groupe, Jade conserve ses règles de participation et transcrit d'abord pour décider si elle doit intervenir ; ce parcours a donc une latence supérieure. Il n'est pas nécessaire de prononcer systématiquement « Jade » si les politiques du dialogue et du pont vocal autorisent la participation. Vérifier sur un vrai serveur la capture, les changements de canal, la lecture et le comportement à la déconnexion. Les canaux audio/écrit Discord partagent une identité contrôlée par le compte et la session ; un pseudo seul ne prouve pas cette identité. [Détails et recette restante](../architecture/DISCORD_LIVE.md).

Après que Jade a posé une question dans une discussion qui lui était adressée, la même personne peut répondre par une confirmation, une heure, un délai, une quantité ou un choix bref. Le tour doit être le suivant, dans les 12 secondes après la lecture vocale ou les 45 secondes après l’envoi écrit. « Demain à huit heures » fonctionne après « Pour quand ? ». La conversation spontanée garde sa probabilité de 20 %. Une résolution comme « C’est bon, j’ai trouvé » évite une nouvelle intervention spontanée.

## 5. Twitch : lecture et réponse écrite

Configurer `TWITCH_CHANNEL`, `TWITCH_TOKEN`, éventuellement `TWITCH_BOT_LOGIN`, et **`JADE_TWITCH_ENABLED=1`, `JADE_TWITCH_SEND=1`**. Jade lit les messages IRC du salon, sélectionne les messages auxquels répondre et envoie ses réponses avec une limitation de débit. L'activation d'un client IRC ne garantit pas l'envoi : vérifier OAuth, scope, token, profil du bot et ses droits réels. L'autorenouvellement est une configuration distincte documentée dans `docs/operations/reference/TWITCH-AUTH.md`.

## 6. Microphone et voix du PC

Le microphone local est considéré comme l'entrée du propriétaire Goldaj, à condition d'être employé dans l'environnement privé de son PC. Jade écoute et transcrit en OpenAI STT ; la synthèse vocale utilise OpenAI TTS avec sortie `JADE_AUDIO_OUTPUT=ffplay` pour le retour local. Vérifier le périphérique par défaut, les permissions Windows, les boucles d'écho et les droits du micro. La capture attend la fin de **sa propre réponse**, pas l'épuisement de toutes les conversations Twitch/Discord/mobile.

Un son entendu dans un canal privé ne doit pas être lu publiquement sur Discord ni injecté dans les sous-titres OBS en raison de l'activation simultanée des sorties.

## 7. Application Android privée Jade

**Mise à jour de Jade pour Android** · La 2.4.1 place **Chat** à côté d’**Accueil**, suivi de **Rappels** et de **Config**. La scène 2D utilise le r21 directement. [Choisir la coiffure et la tenue](#choisir-une-tenue). Depuis la 2.1.0, utilise **Config → Application → Mises à jour**. Depuis la 2.0.1, tu peux aussi télécharger le fichier dans **Config → Application** et l’ouvrir une dernière fois. Ensuite, ouvre **Config → Application → Mises à jour** et touche **Autoriser Jade** si nécessaire. Pour les versions suivantes, le bandeau de l’accueil propose l’installation directement. Sur Android 12 ou plus récent, l’option automatique prépare la mise à jour au repos sur un réseau non limité et demande l’installation quand tu quittes l’accueil pour une autre application. Android peut demander confirmation et fermer Jade. [Procédure et options](../../android/jade/README.md#mises-à-jour-depuis-jade).

**Sur Android**, connecte Tailscale sur le téléphone associé, ouvre le lien privé du PC terminé par `/android/Jade.apk` et choisis **Mettre à jour** ou **Installer**. Lance **Jade** depuis l’icône à la fleur. La version personnelle ouvre directement ta pièce sans demander de code. Touche deux fois la scène pour agrandir Jade ou en sortir. Le bouton cible recentre le modèle. En Live, le bleu foncé indique la veille entre deux prises de parole et le bleu clair un micro coupé. Vérifie ton profil Discord dans **Config → Comptes associés**. Le raccourci web reste facultatif. [Mode d’emploi et jumelage](../../android/jade/README.md).

Le PC doit faire tourner Jade. Tailscale Serve HTTPS dessert le service mobile local `127.0.0.1:8766`. Les paramètres privés sont `JADE_MOBILE_OWNER_LOGIN`, `JADE_MOBILE_PUBLIC_ORIGIN` et le jeton distinct `JADE_MOBILE_TOKEN` de 32 à 256 caractères. L’adresse préremplie dans l’APK personnel ne contient aucun jeton.

**Dans un navigateur**, [associe Authenticator sur le PC](ACCES_MOBILE.md) et coche **Rester connecté sur ce téléphone** pour éviter les recopies. L’application Android se connecte séparément. Dans les deux cas, le micro reste coupé à la connexion.

Sur **Accueil**, le sélecteur **Décor** et les demandes adressées à Jade permettent de changer de pièce sans couper la conversation. La chambre, la cuisine et le salon reprennent par leurs fenêtres les mêmes 96 paysages selon la saison, la météo et la lumière du moment. En l’absence d’observation ou si la météo est désactivée, l’illustration d’origine revient. **Animations du décor** suspend les mouvements du paysage sans enlever la météo.

Choisis **Dressing** ou dis à Jade « On va voir tes tenues sous les combles ? ». La pièce garde la lumière de son applique par tous les temps. Pour suspendre les particules qui flottent derrière Jade, décoche **Animations du décor** dans **Config**. La météo extérieure reste consultable.

Jade peut orienter le regard du r21 vers des objets de la pièce. Essaie « Regarde par la fenêtre », « Tu vois le jeu d’échecs ? » au salon, « Regarde les hortensias » en cuisine ou « Regarde le panier à couture » dans le dressing. Elle connaît la place des objets dessinés. Elle ne les identifie pas à la caméra. Son regard reste une orientation brève qui tient compte du zoom et du déplacement du modèle.

Tu peux aussi lui demander de [tenir le score d’une partie](PARTIES.md), [préparer un trajet, une playlist ou ouvrir la documentation sur le PC](ACCES_MOBILE.md#demandes-sur-le-pc-et-le-téléphone).

La PWA permet :
- **Texte** : rédiger/envoyer un message et voir la réponse ; session de discussion conservée pendant l'usage de la page.
- **Voix.** Le Live est sélectionné par défaut. Sur **Accueil** ou en **plein écran**, touche le micro pour l’activer ou le couper. La pastille de la scène est bleu clair quand le micro est coupé, bleu foncé quand Jade attend ta voix et rouge pendant la connexion ou l’échange. Elle affiche aussi « Live » sur Accueil. Dans **Config → Paramètres**, décocher **Mode Live** rétablit l’enregistrement pendant l’appui puis l’envoi au relâchement. Ton choix est enregistré.
- **Reprise du Live**. Si la fermeture précédente reste non confirmée, utilise **Réessayer** dans Config ou touche le micro sur Accueil. Quand Jade est disponible, touche le micro pour démarrer la capture.
- **Synthèse vocale** : case **Voix activée** dans Config, cochée au premier lancement. Couper la voix évite un TTS mobile inutile ; ce choix reste conservé après fermeture.
- **Réglages** · Coiffure, tenue, décor, voix, animations, secousses, notifications et filtre des logs sont sauvegardés automatiquement sur ce téléphone. Le choix Live est conservé par Jade. Rouvrir l’application ne réactive jamais le micro. Le bouton Décor et Recentrer occupent un bandeau au-dessus de la scène de l’Accueil.
- **Avatar.** Jade r21 s’affiche par défaut, debout dans les quatre pièces. Le SDK Web compatible et les assets Git LFS permettent le rendu Live2D. Si le modèle ne charge pas, la conversation reste utilisable.
- **Nouveau fil / plein écran** : nouveau contexte de dialogue mobile ou affichage agrandi.
- **Sécurité** : réseau privé Tailscale, identité utilisateur vérifiée et ticket temporaire ou jeton Bearer. Ne pas activer Funnel ni modifier le VPS Hyperliquid.

**La conversation nécessite le PC et Jade en marche.** Pour préparer un message ou un rappel pendant une coupure, active d’abord **Config → Carnet de secours** sur ce téléphone. Le [carnet chiffré](../../ops/jade-notes/README.md) fonctionne sur le VPS existant. Au retour du PC, ouvre le brouillon, relis-le et valide l’envoi ou le rappel.

### Lire une image sur le PC

1. Ouvre **Chat** et touche le dessin de paysage à gauche du micro. Choisis une capture ou une photo PNG, JPEG ou WebP de 12 Mo maximum. La croix retire l’image avant envoi.
2. Tu peux écrire ta question maintenant ou la laisser vide. Appuie sur **Envoyer**. Le téléphone prépare l’image et transmet un PNG réduit au PC. Le lecteur Windows indique le format, quelques couleurs et le texte qu’il a pu déchiffrer. Vérifie les noms et les chiffres. Recadre les petits caractères si besoin.
3. Pour demander une interprétation à Jade, touche **Préparer un message**. Relis et corrige l’extrait puis envoie le brouillon. Seul cet envoi volontaire déclenche une conversation normale, avec ses coûts et sa mémoire habituels. La première lecture reste locale et ne coupe pas le Live.

Le bouton apparaît sur le salon connecté à un PC Windows équipé du lecteur. Sur un navigateur sans conversion locale, privilégie un PNG RVB de moins de 1 Mo. Les objets, les visages et les scènes ne sont pas identifiés. Chaque image se traite séparément, sans caméra en continu.

### Lire les paroles de Jade

Coche **Config → Sous-titres de Jade** sur ton téléphone. Pendant la lecture, les phrases de Jade apparaissent dans la scène. La case est décochée au départ et le choix reste sur l’appareil.

La bulle reste au même endroit dans chaque pièce. Quand la réplique s’allonge, les dernières lignes restent visibles, dans la limite de cinq lignes. Dans le Dressing, les commandes passent devant la bulle. Replie le panneau avec le chevron pour la lire en entier, ou retrouve toute la réponse dans **Chat**.

Le rythme est approximatif. En Live, le texte doit être disponible pendant la lecture. Si une phrase arrive trop tard, consulte **Chat**. Les paroles du micro restent dans la conversation. L’arrêt du son ou du Live retire les sous-titres.

### Placer Jade dans ta pièce

1. Dans **Accueil**, touche **AR OFF** et donne accès à la caméra et aux capteurs. Vise une partie du sol avec des détails visibles.
2. Ajuste **Hauteur du téléphone** à la distance entre l’objectif et le sol. Touche l’endroit où poser ses pieds ou utilise **Replacer au centre**.
3. Déplace-toi doucement devant elle. Ses yeux suivent le téléphone, sa tête accompagne la parole et sa teinte s’adapte à la lumière. Tu peux passer derrière elle sans la faire pivoter.
4. Si le suivi se perd, recadre le sol autour de Jade. Les meubles restent visibles derrière elle, même quand ils devraient la cacher. **AR ON** rend la main au décor 2D et coupe la caméra. Au retour en AR, touche à nouveau le sol.

### Retrouver la réponse après une coupure

Dans **Chat → Dernier échange**, retrouve la dernière question et la réponse mobile enregistrées depuis moins de 24 h. Relire le texte ne lance ni micro ni nouvelle génération. Le brouillon reste en place. **Masquer** referme l’encart. Tu peux reprendre en écrivant ou en parlant comme d’habitude.

L’encart distingue le texte conservé, son envoi, sa réception par l’application et la fin de lecture signalée par le navigateur. Consulter l’encart de nouveau pour actualiser cette indication. Le téléphone peut être en sourdine. Après un redémarrage de Jade, seule la trace enregistrée reste disponible. Si la lecture Live a été interrompue, la transcription peut aller plus loin que ce que tu as entendu. Si le dernier tour est encore en cours d’enregistrement, referme puis rouvre l’encart. Vérifie la date avant de répéter une demande d’action. Cette vue n’affiche ni les pièces jointes ni les discussions d’un autre canal.

### Suivi du contexte

Dans **Config → Suivi du contexte**, choisir un échange ou appuyer sur **Actualiser**. Le menu garde les 40 dernières préparations depuis le démarrage de Jade, y compris les échanges Discord. Une prise de parole Live peut correspondre à l’ouverture d’une session et à une délégation distincte.

- **Répartition du contexte** compare ce qui était disponible et ce qui a été retenu. Les estimations par catégorie et les chiffres d’usage renvoyés par le fournisseur sont séparés.
- **Pourquoi ces choix ?** montre les guides et préférences, les souvenirs retenus et les raisons de mise à l’écart. Sur un souvenir disponible, choisir **Utile** ou **Peu utile**. Appuyer à nouveau sur le même bouton pour annuler. L’avis influence le rappel futur sans effacer le souvenir.
- En **Live**, les jauges en octets concernent l’ouverture. La durée et le prix estimé évoluent au fil des relevés. Une valeur indisponible ne signifie pas que le coût est nul.

[Comprendre les calculs et leurs limites](../architecture/GESTION_CONTEXTE.md)

### Bilans du PC

Dans **Config → Bilans du PC**, sélectionne **Diagnostic** pour connaître les composants raccordés, le nombre de conversations actives et le dernier état de l’avatar signalé par le navigateur. Un composant raccordé peut encore être déconnecté de son service. Pour connaître la connexion effective, demande par exemple « Est-ce que le vocal Discord est connecté en ce moment ? ».

Choisis **Mémoire et code** pour connaître le nombre de souvenirs par niveau et la révision Git installée. Le compteur de fichiers porte sur le sous-ensemble que Jade peut consulter. Les bilans du panneau n’envoient aucun message et ne font aucun appel à un modèle.

- **Actualiser** lit l’avancement. **Mettre en pause**, **Reprendre** et **Annuler** s’appliquent aux opérations encore en cours. Les contrôles rapides peuvent finir avant que les boutons apparaissent.
- **Tous les bilans** présente les dix plus récents. Si Jade redémarre, un bilan interrompu exige une reprise manuelle avant son échéance. Après expiration, lance un nouveau bilan.
- Tu peux aussi lui demander « Fais le bilan de ta mémoire et de ton code », puis « Où en est ton dernier bilan ? » sur un autre canal associé au même propriétaire, y compris en Live. Le dialogue utilise alors ses appels habituels. Le bilan ne crée aucune tâche récurrente.

## 8. Avatar Live2D Windows et affichage VTube Studio

Sous Windows, le profil PyCharm avec `--avatar` ou le lancement `--all-channels` ouvre Jade r21. Exécuter `git lfs pull` pour restaurer le modèle. Le rendu repose sur `live2d-py`, Pygame et OpenGL. VTube Studio reste une sortie distincte, facultative, avec ses propres raccourcis.

Les deux rendus utilisent les mêmes vingt mouvements. Quand un catalogue valide propose le r21, le téléphone migre une fois l’ancienne préférence du modèle. La coiffure, la voix et les choix manuels suivants sont conservés. [État du code](BRANCH_STATE.md)

### Choisir une tenue

Dans **Accueil → Décor → Dressing**, touche le petit cintre près de la penderie. En plein écran, les essayages s’ouvrent directement. La flèche à côté du nom range les commandes et rétablit ton cadrage. Les pièces que tu as choisies restent sur Jade.

| Rubrique | Choix |
| --- | --- |
| Tenue → Ensembles | Rappelle la robe verte, le style rétro, Cozy hiver, Rose poudré, la parure sauge ou Local si le PC le propose. |
| Tenue → Hauts et Bas | Choisis le haut puis le bas indépendamment. Les deux parties de chaque robe peuvent se porter séparément. |
| Tenue → Détails | Combine le gilet ou le cache-cœur avec la ceinture ou le nœud. Les collants et les socquettes sont indépendants. Le pantalon les masque sans les décocher. |
| Chaussures | Essaie les salomés menthe, les bottines noires, les chaussons, les ballerines roses ou les pieds nus. Le cadrage descend sur les pieds. |
| Coupe | Passe des Longs ébouriffés au Carré long ou inversement. |
| Barrettes | Garde la marguerite sauge ou rose sur les deux coupes, choisis **Sans barrette**, ou laisse **Avec la tenue** suivre l’ensemble. |
| Bijoux | Touche chaque bijou indépendamment. Deux coches indiquent que les boucles et la broche sont portées ensemble. Retouche un bijou pour l’enlever. |

**Pour porter la jupe brodée seule avec un autre haut**, choisis **Bas → Jupe brodée**. La sélection des autres pièces reste en place. Tu peux aussi dire « Mets le caraco ivoire avec la jupe brodée et la barrette sauge, garde tes chaussures ». Pour enlever la décoration sans changer de coupe, dis « Enlève ta barrette ».

**Pour essayer le pull avec les bottines**, choisis **Hauts → Pull crème**, **Bas → Culotte sauge**, puis **Chaussures → Bottines noires** et **Bijoux → Boucles rubis**. Ouvre **Détails** si tu veux ajouter le gilet ou enlever un accessoire. Une combinaison dépareillée apparaît comme **Tenue personnalisée** dans Config.

**Pour voir le mouvement du buste**, laisse Jade respirer quelques secondes dans la scène 2D. Déplace-la au doigt vers le haut puis relâche. Le tissu suit avec un léger retard, puis revient en place. La secousse du téléphone produit aussi cet effet si la réaction aux secousses est activée. Depuis la 2.7.2, le mouvement suit Jade quand elle change d’appui ou hoche la tête et fonctionne avec chaque haut, y compris la parure et Local.

**Pour la changer à la voix**, garde la scène 2D ouverte et parle normalement, au micro classique ou en Live. Tu peux aussi écrire dans Chat. À partir de Jade 2.7.0, l’application comprend les choix transmis par Jade dans toutes les pièces. Le panneau du Dressing peut rester fermé.

- « Garde ton pull, mets les bottines et ajoute les boucles sans retirer la broche. »
- « Remets juste la brassière » ou « Passe à la parure sauge » remplacent respectivement un haut ou l’ensemble.
- « Tu enlèverais le gilet ? » peut être une demande d’avis. « Oui, enlève-le » demande ensuite le changement. Le cœur seul ne l’applique jamais.
- « Essaie le carré aussi » utilise le sélecteur de coiffure existant.

Une pièce non mentionnée reste en place. Remplacer un ensemble reprend ses détails et ses accessoires automatiques. Jade peut utiliser la seule parure actuellement dessinée, complète ou dépareillée, et la variante **Local** quand elle est disponible. L’interrupteur **Config → Apparence → Local** garde ta préférence. Une demande acceptée par Jade précède le dessin effectif. Si tu choisis autre chose à la main entre-temps, ton choix prime.

**Pour lui demander son avis**, touche **Proposer à Jade** sous le nom, puis une miniature. La coche verte indique toujours ce que Jade porte. Le cœur rose marque ta proposition. Demande-lui par exemple « Tu les mettrais avec ta tenue actuelle ? ». Tu peux replier le panneau et continuer dans Chat. Touche la proposition pour la retirer, ou la miniature pour porter la pièce. Une suggestion ne commande aucun changement. Elle disparaît en quittant la pièce.

Tu peux aussi proposer de **retirer** un bijou ou un détail déjà coché. Le cœur apparaît à côté de la coche. Jade sait alors que tu envisages de l’enlever. La proposition disparaît quand tu touches la miniature pour faire le changement.

Pour donner son avis, **Jade peut voir les dessins** et consulter côte à côte sa tenue et la proposition, ou regarder un ensemble du catalogue. Ce sont des rendus de son r21 en pose neutre. L’application signale les choix sans filmer ton écran. Si la scène est masquée, Jade distingue le dernier aperçu de ce qui est actuellement visible. La description de **Local** appartient au dessin enregistré sur le PC. Sans fiche, elle ne déduit pas le dessin d’une autre tenue.

L’analyse visuelle utilise les services de conversation configurés sur le PC. À la demande du modèle, les rendus sélectionnés, y compris Local si concerné, peuvent être envoyés à OpenAI et compter dans le coût du tour. La lecture générale du modèle peut aussi joindre les rendus. Les données techniques seules et les messages sans consultation du modèle ne joignent aucune image du Dressing.

**Avec la tenue**, le premier cintre de Chaussures, remet les chaussures de l’ensemble. Les bijoux suivent d’abord l’ensemble. Dès que tu en touches un, ta sélection est conservée, même si tu changes d’ensemble. Le micro reste accessible pendant les essayages. La sélection par pièce est disponible dans le navigateur et dans Jade pour Android à partir de la 2.6.0.

Sur Android et dans le salon Web, ouvre **Config**. Tu accèdes directement à **Coiffure** et **Tenue** quand le r21 est chargé. Choisis **Longs ébouriffés** ou **Carré long** avec la tenue de ton choix. Tu peux aussi demander à Jade de changer de coiffure pendant la conversation.

Dans le salon Web et sur Android 2.9.5, le **Carré long** suit la tête. Les côtés du carré et le centre de la nuque reviennent à des rythmes différents. Déplace Jade de gauche à droite puis relâche-la pour voir les deux petites mèches sous les oreilles se détacher du reste de la coupe. La coupe fonctionne avec ou sans barrette.

La **Robe verte** est la tenue initiale. **Rose poudré** associe un cache-cœur rose à un caraco et une jupe ivoire. **Cozy hiver** associe un gilet sauge et un pantalon en flanelle. La **Robe rétro gothique** s’accompagne de collants, bottines et bijoux. **Sous-vêtements** correspond à la parure sauge à marguerites, pieds nus.

Depuis la 2.4.5, **Cozy hiver** inclut directement le mouvement du gilet. Ton choix de physique fait dans **Test dynamique** reste valable. [Voir les mouvements](../../android/jade/README.md#essayer-le-gilet-en-mouvement).

Le menu déroulant classe les tenues par nom, puis affiche **Sous-vêtements**. Si **Local** est coché et que le PC associé dispose d’une [variante compatible](../operations/handoffs/2026-12-20-codex-tenue-locale.md#installation-privée), **Local** apparaît tout en bas. Le téléphone reçoit la texture à la sélection et la conserve en mémoire pendant l’utilisation.

**Pour masquer Local**, décoche **Local** juste sous **Tenue** dans Config. Depuis la 2.6.1, ce réglage masque aussi Local dans **Ensembles**, **Hauts** et **Bas** du Dressing. Un essayage Local en cours s’arrête et Jade reprend sa dernière tenue publique. Android et le navigateur conservent chacun leur choix, activé par défaut. Réactiver l’option permet de choisir Local à nouveau sans changer automatiquement de tenue.

La dernière tenue publique choisie reste sur l’appareil après fermeture. Si le PC ne répond plus ou si un fichier requis disparaît, **Local** est masqué et la tenue précédente reprend la main en quelques secondes. Tu peux sélectionner **Local** de nouveau après reconnexion. Une tenue inconnue revient à la robe verte. La ligne Tenue apparaît une fois le modèle chargé. Elle est masquée pour Jade classique, les anciennes versions sans ce réglage et le mode 3D.

Dans **VTube Studio**, vérifie d’abord le profil installé. Ces raccourcis concernent le profil distinct `Jade_r21_v52`. La [version mobile](../../jade-modeling/MODEL_GUIDE.md#sources-actuelles) évolue séparément. Les actions **Tenue** et **Coiffure** sont disponibles dans les raccourcis du modèle, à associer aux touches de ton choix. Chaque action active une expression. Si tu désactives la dernière, un choix précédent peut réapparaître. [Détails de la parure et reproduction du lot](../operations/handoffs/2026-12-20-codex-parure-v52.md).

## 9. Voix et intonations

Sur mobile et Discord en GPT-Live, Jade suit les consignes de prosodie associées à la session. Le propriétaire a choisi **Friponne rapide** pour son installation. Un nouveau profil Live utilise Brise par défaut. Le chemin vocal classique utilise `shimmer` à 1,25×, avec pitch +2 demi-tons si FFmpeg dispose de Rubber Band.

Le dialogue classique produit une intention avant le texte, enlevée avant l’affichage, la voix et la mémorisation. L’intention aide le moteur de synthèse à jouer le ton. Écouter les répliques reste la façon de comparer le rendu effectif de chaque moteur.

## 10. Mémoire persistante et Core Memories

### Reprendre un sujet avec Jade

Tu peux revenir sur un sujet à l’écrit ou à la voix, y compris en GPT-Live, sans commande. Par exemple, Jade a proposé du vert pour des fanions, tu as retenu le violet et le nombre reste à fixer. Demande-lui « Pour les fanions, qu’est-ce qu’on a choisi et qu’est-ce qu’il nous reste à décider ? » Elle doit distinguer sa proposition du choix final et ne pas inventer de quantité.

- « On en était où ? » reprend le fil récent, sur les dernières 24 heures. Tu peux préciser le support, par exemple « On en était où en vocal sur Discord ? ».
- Avec le sujet, Jade peut retrouver des extraits sur sept jours, même si d’autres discussions ont eu lieu depuis. Au-delà, elle peut encore retrouver les souvenirs qu’elle a conservés.
- Si deux discussions se ressemblent, préciser le salon ou un détail suffit souvent. Jade doit signaler ce qu’elle ignore. Un pseudo commun ne suffit pas pour attribuer les propos de deux comptes à la même personne.

### Demander à Jade de retenir un souvenir (DEV-011)

Depuis le microphone, la PWA ou un canal de discussion autorisé, on peut demander en **langage naturel** à Jade de mémoriser un fait. Exemples, à dire ou écrire :

- « Jade, retiens que notre projet a commencé aujourd’hui. »
- « Jade, souviens-toi que nous avons trouvé une bonne idée. »
- « Jade, garde ce souvenir : nous avons terminé le prototype. »
- Même « Jade, ajoute à tes Core Memories : notre première conversation » crée **uniquement un souvenir ordinaire** ; Jade répond clairement qu’elle choisit elle-même ses Core Memories.

**Règle fondamentale :** une demande humaine, y compris celle de Goldaj, ne crée **jamais** une Core Memory profonde (`core_self` ou `core_relationship`). Jade seule en décide au travers de son mécanisme de curation autonome, selon la valeur réelle du dialogue, indépendamment de toute consigne de l’interlocuteur. Une demande de souvenir reconnue est enregistrée en SQLite dans `memories` avec `kind=ordinary`, **durée de conservation de 365 jours par défaut** et isolement selon le profil et le salon. L’opération est déterministe et ne dépend pas du modèle de conversation ; Jade ne confirme que si l’écriture en base réussit, avec signalement des doublons ou des échecs. Le contenu secret ou manifestement sensible à l’accès est refusé.

La mémoire du compte doit être active. Sur Discord, en serveur comme en message privé, elle s'active automatiquement lors des interactions admissibles pour les comptes identifiés ; sur Twitch il faut utiliser `!jade-memoire activer`. Le micro local et la PWA propriétaire partagent leur profil authentifié. Aucun surnom ne prouve une identité. Il n'existe plus de commande d'oubli global ni de blocage de réinscription Discord ; la suppression ciblée des Core Memories reste disponible.

**Consultation et suppression.** Jade peut consulter et restituer les souvenirs L1/L2/L3 avec leur provenance sur tous ses canaux. Les commandes `!jade-memoire autobiographie` et `!jade-memoire lister-core` consultent les Core existantes. Le propriétaire, identifié via le micro ou la PWA, peut les corriger avec `!jade-memoire supprimer-self <identifiant>` et `!jade-memoire supprimer-core <identifiant>`. Jade reste seule décisionnaire de la création d’une Core Memory.

Cette fonctionnalité suppose `JADE_MEMORY_ENABLED=1`. Toute valeur privée explicite `0` continue de désactiver la mémoire jusqu’à modification et redémarrage de Jade.


En mode réel, la mémoire SQLite **et sa curation** sont activées par défaut. Le fichier privé est placé hors du dépôt : `D:\\Jade\\private\\jade-memory.sqlite3` sous Windows si D: existe, sinon `~/.jade/jade-memory.sqlite3`. Le chemin est personnalisable avec `JADE_MEMORY_DB_PATH`. **Les valeurs explicites `0` dans le `.env` privé ou les variables du processus restent prioritaires** ; les retirer ou les changer pour retrouver les valeurs par défaut, puis redémarrer Jade. Le mode démo hors ligne ne crée pas de base. Les souvenirs ordinaires expirent après **365 jours**, contrairement aux Core Memories du niveau 3 qui ne subissent aucune purge temporelle. Le niveau 1 en base est purgé après **7 jours** et les reprises chargent intégralement les **24 dernières heures** par profil/salon. La première ouverture de l'ancienne base SQLite étend les expirations ordinaires existantes à 365 jours depuis leur date de création (sans restaurer les souvenirs déjà supprimés). Sur **Discord (serveur, vocal ou message privé)**, les comptes identifiés sont inscrits à la mémoire dès leur première interaction effectivement traitée : aucune commande d'activation nécessaire. Cette politique suppose que les participants, y compris les correspondants en MP, ont été informés de la conservation des échanges. **Twitch** conserve l'activation explicite via `!jade-memoire activer`. Tout compte vérifié peut utiliser `!jade-memoire etat`. La commande d'oubli global et le blocage de réinscription Discord ont été retirés. Le simple pseudo affiché ne vaut jamais preuve d'identité.

La lecture globale des souvenirs couvre tous les comptes et tous les salons. Jade peut se référer à un souvenir d’un autre canal et en préciser l’origine. La reprise automatique de l’historique d’une session sélectionne les tours récents de son compte et de son salon.

Pour **associer un compte Discord/Twitch au mobile**, envoyer `!jade-memoire identite` depuis le compte Discord à associer (MP ou serveur) ; sur Twitch, envoyer d'abord `!jade-memoire activer`, puis `!jade-memoire identite`. Dans la PWA privée, choisir la plateforme et coller l'ID numérique indiqué. Le mobile génère une commande `!jade-memoire confirmer [code]` à envoyer **depuis le compte Discord/Twitch correspondant**, dans les **5 minutes**. C'est le **code** qui expire, pas l'association confirmée : elle dure jusqu'à `!jade-memoire delier`. La liaison rapproche les profils d’écriture. La consultation globale reste disponible indépendamment de cette liaison.

Le microphone local et le client Android propriétaire authentifié peuvent retrouver le profil Goldaj commun. Le curation optionnelle par LLM peut générer un **appel supplémentaire** pour décider si un fait devient un souvenir ordinaire ou fondateur. Les souvenirs ne constituent pas une preuve objective que Jade a réellement « vécu » un événement. La sauvegarde/restauration SQLite se fait via `memory_transfer.py`, sans écraser un fichier existant. Plus d'informations dans `docs/history/gpt6-jade/HANDOFF-CODEX-MEMORY-20261115.md`.

## 11. Conversations unifiées et autobiographie

Discord vocal et son chat textuel natif partagent le contexte de la même session vérifiée. Une nouvelle session peut avoir une autre clé. Cette continuité de dialogue s’ajoute à la recherche globale de souvenirs par Jade.

### Notre histoire et les changements d’avis de Jade

Tu peux demander « Que sais-tu de nos débuts ? », « Quels jalons concernent tes anciennes versions ? » ou « Tu as toujours aimé le thé ? ». La réponse peut s’appuyer sur les événements classés, les souvenirs encore disponibles ou l’évolution des goûts. Une observation isolée ne suffit pas à prouver un changement durable.

Pour classer un souvenir déjà enregistré, indique à Jade ce qu’il représente et la date si tu la connais. Une année ou un mois suffisent. Elle peut aussi laisser la date inconnue. Distingue un fait, une anecdote et une interprétation. Tu peux demander de retirer le jalon sans effacer le souvenir. Le classement ne prolonge pas la conservation et n’impose aucune Core Memory. Un anniversaire dans la chronologie ne programme aucun rappel.

## 12. Arbitrage autonome entre tous les canaux

Tous les supports partagent une **file bornée**. Quand plusieurs conversations indépendantes attendent, Jade choisit l'identifiant du prochain tour selon contenu, attente et urgence **sans poids fixe pour Discord/Twitch/mobile/PC**. Elle préserve l'ordre d'un même fil et applique un repli FIFO si le modèle d'arbitrage échoue ou dépasse son délai, ainsi qu'une règle anti-attente trop longue. Cet arbitrage peut entraîner un coût API supplémentaire. Il ne génère pas plusieurs réponses en parallèle : le moteur exécute un tour à la fois et ne coupe pas un tour déjà commencé. La probabilité de réponse sur Discord n'est pas une priorité de service.

## 13. API HTTP locale et interface PC

Une API textuelle locale authentifiée existe distinctement de la PWA. Elle écoute `127.0.0.1:8765` par défaut, exige `JADE_HTTP_ENABLED=1` et `JADE_HTTP_TOKEN` (32+ caractères), avec endpoint `POST /message` et `Authorization: Bearer`. Le client HTML local peut servir au diagnostic sans ouvrir un port public. Le token HTTP **ne doit pas** être identique au token PWA. La réponse est dirigée vers l'appelant local et n'a pas à être diffusée automatiquement sur Discord.

## 14. Sous-titres OBS, supervision, arrêt et diagnostic

Les sous-titres temporaires sont écrits sur `JADE_SUBTITLE_PATH` et effacés à la fin de la lecture ; ne pas les confondre avec un archivage des conversations. Les réponses micro/HTTP privées ne doivent pas y être affichées lors d'une diffusion publique. Les journaux de conversation structurés peuvent contenir de la provenance et du texte : configurer leur accès et durée de conservation avec prudence.

En cas de panne : contrôler la console de lancement, les erreurs `--preflight --all-channels`, les connexions réelles, les périphériques et les tokens privés **sans les coller dans un ticket**. Sur Android, 403 signifie typiquement identité Serve, 401 jeton Bearer ; un rendu absent évoque SDK Web ou modèle LFS. Arrêter par `Ctrl+C`, pas par suppression forcée de toutes les tâches du PC. Voir [INSTALLATION.md](INSTALLATION.md) et [TECHNICAL.md](TECHNICAL.md).

## 15. Réactions émotionnelles du modèle r21

Le modèle debout joue dix intentions avec deux variantes chacune. À chaque réponse, Jade tire A ou B au hasard et garde le geste choisi jusqu’à la fin de la réplique. En vocal, le son pilote la bouche pendant que le visage joue son intention. [Voix et expressions sur mobile](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage)

Pour couper les réactions visuelles, régler `JADE_AVATAR_INTENT_ENABLED=0` dans la configuration privée. Redémarrer Jade, puis recharger la PWA. La prosodie, l’Idle et le mouvement de bouche continuent.

## Dialogue et fréquence des réponses

Le fichier `prompt_chat.txt` fournit la personnalité. Le modèle et ses réglages sont configurables. Le dialogue classique utilise par défaut GPT-6 Luna avec effort `low` et un plafond de 4 096 jetons pour le raisonnement et la réponse réunis.

À l’écrit comme à l’oral, y compris en Live, quelques mots peuvent suffire à Jade pour rebondir. Quand vous papotez, elle aime te chambrer et prendre le public à témoin. Elle laisse la chute faire son effet et garde son sérieux quand tu te confies. Elle privilégie une ou deux phrases et peut développer jusqu’à environ 240 mots quand tu le demandes ou que le sujet le mérite.

**Conversation individuelle :** Jade répond aux messages valides du propriétaire sur le micro PC, le mobile privé et l'API locale. Sur Discord texte/vocal et Twitch, le tête-à-tête est déterminé par les participants **observés** ; seul un participant humain actif -> réponse systématique. **En groupe :** sélection probabiliste des tours spontanés admissibles : 20 % sur Discord et 30 % sur Twitch, avec exceptions pour les interpellations explicites et les règles de commande, de suivi, de silence, de cooldown et de saturation. Twitch ne voit pas ses spectateurs silencieux via IRC. Le texte Discord maintient un historique des participants actifs du salon sur dix minutes.

**Conservation :** l'inscription est automatique pour les membres identifiés d'un serveur Discord qui échangent avec Jade, sans commande préalable ; Twitch requiert toujours `!jade-memoire activer` ; les MP Discord vérifiés sont inscrits automatiquement. La mémoire et sa curation sont activées par défaut sur le runtime réel, sauf paramètres privés contraires. Les réponses livrées sont conservées avec le message utilisateur **en texte intégral**, et non résumées, dans la base SQLite privée. Tous les échanges des **dernières 24 heures** d'un même profil et salon sont rechargés à la reprise d'une session, **sans plafond de nombre**. Les échanges complets sont supprimés de SQLite après **7 jours** ; l'historique éphémère hors SQLite reste borné. La purge se déclenche au démarrage et toutes les heures pendant le fonctionnement réel. La quantité de texte réinjectée peut toutefois dépasser les limites de contexte du modèle conversationnel lors de journées très chargées. Les messages publics auxquels Jade n'a pas répondu ne sont pas automatiquement archivés par cette fonction. La commande d'effacement global a été supprimée. Les commandes de suppression individuelle des Core Memories restent disponibles. `!jade-memoire delier` sépare les profils **sans effacer les données**. Les cas anciens où plusieurs comptes d'un même service sont liés peuvent nécessiter une séparation manuelle ; la suppression ne couvre pas les journaux console séparés.



## Sauvegardes et incidents (15/11/2026)

**Audit de référence** : [revue DevOps develop du 15 novembre 2026](../history/gpt6-jade/AUDIT-DEVOPS-DEVELOP-20261115.md). Les versions de schéma mémoire 1 à 9 sont prises en charge par la fonction d'export/import portable, sous réserve des tests du SHA exécuté. L'export ZIP est en clair et peut conserver des données même après leur suppression de Jade : garder les archives hors Git, appliquer une durée de conservation et vérifier les restaurations en environnement isolé. En cas de CI rouge, ne pas considérer la simple présence d'un fichier ou de sa documentation comme une fonctionnalité validée.

Les travaux futurs, sans doublon avec ce guide utilisateur, sont centralisés dans le [catalogue](../ameliorations/README.md).


## Association de comptes à la mémoire personnelle

Lorsque la mémoire est active (par défaut sur le runtime réel), le compte Discord de serveur est automatiquement inscrit lors de sa première interaction traitée ; pour Twitch, utiliser `!jade-memoire activer` ; les MP Discord sont automatiques. Demander ensuite son ID numérique avec `!jade-memoire identite`. Depuis **la PWA privée de Goldaj**, ouvrir « Associer un compte Discord / Twitch », saisir l'**ID numérique** du compte, puis copier la commande `!jade-memoire confirmer <code>` vers le chat **de ce même compte** dans les cinq minutes. La confirmation est à usage unique et liée à cet ID ; elle ne fusionne pas les historiques de salons indépendants. Sur un compte lié, `!jade-memoire delier` conserve les souvenirs mais sépare les profils ; la suppression individuelle des Core Memories demeure possible. Les données du propriétaire et des autres comptes restent distinctes. Voir [la passation technique du 16 novembre](../operations/handoffs/2026-11-16-chatgpt-pcm-memoire-mobile.md).


## REC-039 (ancienne DEV-032) : documents téléchargeables (mobile et Discord)

Sur demande explicite d'un utilisateur autorisé, Jade peut produire jusqu'à quatre fichiers par tour. Par défaut, **tous les utilisateurs Discord disposant d'un identifiant de transport vérifié** peuvent créer un document en MP, en salon écrit et dans un salon vocal, sans liaison de compte préalable. Le mode `JADE_DOCUMENT_ACCESS_MODE=all` est le défaut ; `owner` (Goldaj et comptes liés) et `allowlist` sont disponibles si une restriction est souhaitée, avec `JADE_DOCUMENT_ALLOWED_DISCORD_IDS` pour les identifiants autorisés. **Si l'environnement privé définit déjà une valeur explicite, elle prime sur ce défaut.** L'application mobile conserve son authentification privée. Aucun mécanisme de reconnaissance vocale supplémentaire n'est requis.

Par défaut : PDF pour lire, DOCX pour modifier, CSV/XLSX pour les tableaux, HTML pour du code/site sans langage précisé ; extensions explicites `.py`, `.js`, `.css`, `.json`, `.md` ou autres fichiers texte, et ZIP pour un site à plusieurs fichiers. Les pièces jointes sont de vrais fichiers ; leurs noms et boutons de téléchargement apparaissent dans la conversation écrite. En vocal PWA, Jade parle et affiche aussi la pièce jointe ; en vocal Discord, elle parle et poste le fichier dans le chat textuel du salon vocal. En MP Discord et salon écrit, le fichier est joint au message de réponse.

Les fichiers sont enregistrés dans un dossier privé hors Git (`JADE_DOCUMENT_DIR`, par défaut voisin de `JADE_MEMORY_DB_PATH`) et ne sont plus téléchargeables via Jade après **24 h**. Discord supprime automatiquement ses messages porteurs de fichiers au terme de leur conservation, si la connexion et ses permissions le permettent ; les copies déjà téléchargées ne peuvent pas être révoquées. Les pièces jointes mobile sont accessibles uniquement à travers la PWA Tailscale privée et un jeton Bearer. Pas de publication automatique d'informations privées dans les documents des salons publics. Ne pas soumettre des fichiers à exécuter directement depuis Jade.

**État :** implémentation achevée sur `develop`, [CI Linux/Windows verte](https://github.com/goldaj/jade-vtuber/actions/runs/45043574769), **REC-039 validée** pour les documents Web et Discord. Le projet dicté et son export DOCX relèvent séparément de REC-062. La taille bornée par le budget de sortie du modèle est voulue ; le PDF minimal sans Unicode complet est accepté pour cette version. [REC-039](../backlog/02-RECETTE.md) et [passation](../operations/handoffs/2026-11-22-chatgpt-dev032-documents.md).
