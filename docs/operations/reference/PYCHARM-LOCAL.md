# Tester Jade dans PyCharm sur le PC Windows

Ces configurations servent aux tests et au débogage ; le lancement autonome existant reste la méthode de production. Ne lancer qu'une seule instance de Jade à la fois : fermer la production avant un test PyCharm, et inversement.

1. Ouvrir dans PyCharm le clone officiel `D:\Codex\projects\jade-officiel-public-20261102`, sur la branche Git à tester (une branche nommée, pas HEAD détachée). Les configurations visent l'interpréteur `D:\Codex\caches\venvs\jade-runtime-d-20261114\Scripts\python.exe` ; si PyCharm ne le reconnaît pas, l'ajouter comme interpréteur existant dans les paramètres du projet et le sélectionner.
2. Choisir **Jade - verification locale (sans connexion)** et cliquer sur Exécuter. Le préflight vérifie les dépendances et la configuration, sans appel réseau ni connexion Discord. Il utilise le même verrou que la production.
3. Pour l'essai réel, arrêter toute instance Jade, puis choisir **Jade - Discord mobile (test)** et choisir **Run**. L'onglet affiche la conversation et les messages techniques. Les points d’arrêt du parent ne suivent pas le moteur enfant. Voir le [pilotage depuis le téléphone et le repli](REMOTE-PYCHARM-CONTROL-20261123.md#reprendre-la-version-précédente-de-develop). Un onglet **Jade - erreurs** est prévu pour les avertissements/erreurs Python dans `D:\Codex\private\jade-runtime\logs\jade-pycharm-diagnostics.log`. Ces essais utilisent Discord et OpenAI et peuvent facturer les appels.
4. Arrêter l'exécution avec le bouton Stop de PyCharm avant de relancer la production autonome.

Le lanceur [jade_pycharm_runner.py](../../../tools/jade_pycharm_runner.py) retrouve uniquement sur ce PC les fichiers privés déjà utilisés par le lanceur autonome pour les identifiants, Tailscale et le mobile. Aucun mot de passe ni jeton ne figure dans les configurations `.run`. Si les fichiers privés ont changé d'emplacement, configurer localement `JADE_SECRETS_FILE` et/ou `JADE_PYCHARM_PRIVATE_DIR` dans la configuration personnelle PyCharm, sans enregistrer de secret dans le projet. `JADE_FFMPEG_DIR`, `JADE_TAILSCALE_DIR` et `JADE_MOBILE_VENDOR_DIR` permettent aussi d'adapter les dossiers installés.

Les configurations partagées ont été préparées pour le format Python de PyCharm ; leur reconnaissance par la version installée doit encore être vérifiée dans l'interface. Le mutex et le contrôle des anciens processus protègent les méthodes de lancement connues, sans garantir la détection d'un programme tiers lancé avec des arguments différents.

Le journal technique est limité à trois fichiers d'environ 5 Mo et exclut les événements du logger de conversation ; les exceptions peuvent néanmoins contenir des informations sensibles. Il n'intercepte pas les sorties natives qui n'utilisent pas le module Python `logging` ; elles restent visibles dans la console Run/Debug. Si l'onglet dédié n'apparaît pas sur PyCharm 2022.3, l'ajouter dans les options de logs de la configuration en indiquant le chemin ci-dessus.


## Changement expérimental du 23 novembre 2026 (hors develop)

Sur la branche feat/jade-pycharm-remote-control-20261123, le profil PyCharm « Jade - Discord mobile (test) » ouvre une session Run **persistante** propriétaire du moteur. Le moteur est exécuté comme enfant de cette session et peut être relancé par le contrôleur Windows depuis Android, mais le débogage Python direct de cet enfant n'est plus disponible. Le profil préflight reste indépendant.

Le contrôleur est lancé par une tâche utilisateur au logon Windows via pythonw.exe, sans console, avec raccourci manuel. Son port privé 8771 et la route Tailscale /control restent accessibles même si Jade est en cours de redémarrage. L'ancien superviseur de clone distinct n'est plus utilisé depuis l'application. [Procédure complète](REMOTE-PYCHARM-CONTROL-20261123.md). **Tests PC à réaliser avant merge.**


## Configuration personnelle « discord & mobile » (pilotage depuis le téléphone)

Le propriétaire utilise **discord & mobile**, et non « Jade - Discord mobile (test) ». Cette configuration était restée sur `main.py` après la livraison du contrôle distant : Jade fonctionnait, mais le contrôleur Windows (8771) ne trouvait aucun gestionnaire PyCharm (8772). La session PyCharm doit désormais lancer le parent persistant **dans cette même configuration**, plutôt que lancer `main.py` directement.

Dans **Run > Edit Configurations > discord & mobile** :

- **Script path** : `D:\Codex\projects\jade-officiel-public-20261102\tools\jade_pycharm_runner.py` (remplace uniquement `main.py`).
- **Parameters** : `--live --discord --discord-voice --voice --mobile` (**conserver** ces cinq paramètres, sans ajout implicite de `--avatar`).
- **Working directory** : `D:\Codex\projects\jade-officiel-public-20261102` (inchangé).
- **Python interpreter** : conserver l'interpréteur Poetry déjà sélectionné, y compris s'il est différent de l'interpréteur du profil de test.
- **Environment variables** : conserver les variables existantes, notamment `JADE_SECRETS_FILE`, sans copier le jeton en clair dans le dépôt.
- Démarrer avec **Run**, pas Debug. Arrêter toute ancienne instance `main.py` avant le premier redémarrage.

`tools/jade_pycharm_runner.py` accepte désormais les drapeaux de `main.py`. Quand ils sont explicitement fournis, il les transmet à la vérification préalable et au moteur relancé, tout en préservant les réglages d'exécution de la configuration personnelle. Sans paramètre, le profil partagé historique conserve ses options prédéfinies. Le contrôleur indépendant (tâche Windows) ne démarre pas Jade : il s'adresse au parent PyCharm par HTTP authentifié sur `127.0.0.1:8772`.

Après lancement, contrôler `Get-NetTCPConnection -State Listen -LocalPort 8771,8772` et réactualiser l'onglet Profil de l'application. **8771 seul** = service Windows présent mais parent PyCharm absent ou non démarré. Les paramètres peuvent générer des appels facturés ; les tests hors ligne n'ouvrent aucun canal réel.

> Note : les instructions historiques du début de ce document sur les points d'arrêt Debug concernent l'ancien lancement direct. Le contrôle distant actuel nécessite le Run persistant et ne conserve pas les breakpoints dans l'enfant Jade. La configuration locale discord & mobile est gérée dans PyCharm sur le PC et ne peut pas être modifiée depuis un simple push GitHub.


## Sélection multibranche (30/11/2026)

Le lanceur accepte toute branche Git nommée contenant ce correctif. Pour le premier chargement, arrêter Jade, mettre à jour develop dans PyCharm, relancer le contrôleur Windows (tâche Jade Remote Control) puis le Run habituel. Config mobile permet ensuite de choisir une branche origin et de la mettre à jour avant redémarrage. Pour tester une branche ancienne directement dans un nouveau Run, lui intégrer le correctif au préalable. Aucun changement de paramètres privés ou des drapeaux du Run. Voir [le guide du contrôle](REMOTE-PYCHARM-CONTROL-20261123.md).
