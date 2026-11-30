# Pilotage distant PyCharm Run et démarrage automatique Windows

**Statut :** contrôle multibranches intégré sur develop le 30/11 ; nouvelle recette Windows/Android à réaliser. Le redémarrage simple historique a été confirmé le 24/11.

## Architecture

- Une seule instance Jade : la configuration PyCharm « Jade - Discord mobile (test) » appelle toujours tools/jade_pycharm_runner.py, lequel garde la session Run ouverte, mais démarre le moteur en processus enfant avec les mêmes options Discord et mobile. Les points d'arrêt Debug dans le moteur ne sont plus conservés.
- Le parent écoute uniquement sur 127.0.0.1:8772, authentifié par JADE_DEPLOY_SUPERVISOR_TOKEN. Le redémarrage se fait dans la même session Run de PyCharm. Sous Windows, un Job Object rattache le moteur au parent pour éviter les orphelins après fermeture brutale de PyCharm.
- Mise à jour : choisir une branche publiée sur origin ; le contrôleur vérifie les refs et les fast-forwards, fetch avant arrêt, switch si nécessaire, merge ff-only sur la branche cible uniquement, sans autostash ni écrasement de fichiers ignorés, Git LFS et synchronisation Poetry si les dépendances changent. Le changement de branche refuse un checkout sale ou une branche locale cible divergente ; une mise à jour de la branche active conserve les modifications locales non conflictuelles. Aucun reset, stash, push ni fusion entre branches. Le succès est confirmé après ouverture de la passerelle mobile et vérification branche/SHA. Aucun rollback automatique garanti si migration SQLite ; sauvegarder la mémoire privée avant de tester une branche aux migrations différentes.
- Les sorties standard de Jade sont dupliquées dans PyCharm et dans le fichier privé jade-pycharm-console.log, avec rotation. Les journaux détaillés par session existants restent disponibles.
- Un contrôleur indépendant écoute sur 127.0.0.1:8771. Il propose statut, logs et deux commandes strictes. Avec Tailscale Serve, il est disponible à l'URL privée /control, même lorsque Jade est arrêtée. Il n'exécute pas de commandes shell transmises par le téléphone.
- Dans Config, l'application Android affiche le statut PyCharm Run, la branche active, le commit, les branches origin sélectionnables et les logs filtrables. Redémarrage simple de la branche active ou mise à jour/changement de la branche sélectionnée. L'administration reste exclusivement sur /control, pas sur les routes de Jade.

## Installation prévue sur le PC

1. Sauvegarder les changements locaux. Vérifier l'absence de toute autre instance Jade, en particulier l'ancien superviseur autonome. Ne pas déclencher une mise à jour si Codex ou un autre agent travaille actuellement sur le checkout PyCharm.
2. Après validation et intégration du code, double-cliquer sur **Installer-Jade-Control.cmd** depuis le clone officiel, avec le venv Python/Poetry et la configuration privée déjà en place.
3. L'installateur place uniquement des chemins (aucun jeton) dans D:\Jade\control\control.json, enregistre une tâche utilisateur « Jade Remote Control » déclenchée **à l'ouverture de session Windows**, sans durée maximum, avec reprise après plantage, et crée le raccourci bureau Jade Control.lnk. Le processus est lancé par pythonw.exe, sans console visible. Un double-clic sur le raccourci le relance manuellement.
4. L'installateur tente également la route privée Tailscale Serve /control vers 127.0.0.1:8771, sans supprimer la route / de la PWA actuelle. **Sous Windows, la commande Tailscale peut exiger un terminal administrateur** ; si l'opération échoue, l'installateur l'annonce. Ne pas utiliser Funnel.
5. Vérifier la tâche Windows (« En cours »), le port 8771 et la route HTTPS Tailscale. Sur le téléphone, ouvrir l'URL Tailscale existante suivie de /control ; saisir le même jeton que dans Jade. La page indépendante est accessible même si le moteur Jade est fermé.
6. Dans PyCharm, utiliser **Run**, et non Debug, sur « Jade - Discord mobile (test) ». Vérifier qu'après un redémarrage mobile la même console Run est toujours ouverte, que le nouveau PID correspond à un seul moteur et que les logs y continuent.
7. Tester redémarrage sans mise à jour, mise à jour fast-forward sur chaque branche, aller-retour develop/chantier, refus de checkout sale ou divergent, erreur Git, arrêt propre, crash, accès aux logs quand Jade est éteinte, verrouillage de session Windows et reconnexion complète. Un arrêt explicite de session Windows arrête les processus utilisateur ; le contrôleur revient à l'ouverture suivante.

## Limites importantes

- **Recette.** Le profil Run accepte toute branche nommée avec le correctif. Tester le changement, le redémarrage et les logs dans ce Run. Relever le SHA affiché après la mise à jour et le PID du moteur. Une commande de mise à jour du code et le redémarrage de Jade ont des résultats distincts.
- Le contrôleur ne démarre pas Jade lui-même ; il exige la session Run PyCharm. Cliquer sur le raccourci ne crée aucune connexion IA/Discord.
- Le filtre de secrets sur les logs est imparfait : l'accès doit rester privé et les journaux ne doivent jamais être publiés.
- Une mise à jour qui change profondément les dépendances Python, les assets ou le schéma de données peut encore exiger une intervention locale si la synchronisation échoue. La procédure ne promet pas de rollback automatique.
- La recette PC, Android, Tailscale, PowerShell, PyCharm et la santé réelle des connecteurs reste à réaliser avant toute validation fonctionnelle.

## Désinstallation du contrôleur

Exécuter `scripts/uninstall-jade-control.ps1` depuis PowerShell. Le script arrête/supprime la tâche planifiée et supprime le raccourci bureau créé par l'installateur. Le dépôt, les logs et les secrets ne sont pas supprimés ; inspecter séparément `tailscale serve status` avant de retirer une route `/control` éventuellement partagée.


## Premier chargement du contrôle multibranches

Arrêter le Run, mettre à jour develop localement, redémarrer la tâche planifiée Windows Jade Remote Control (l'ancien processus conserve son ancien code), puis relancer le Run. Le parent PyCharm conserve son code en mémoire pendant les changements de branche. La page /control est chargée en mémoire par le contrôleur au démarrage : elle reste disponible lorsqu'une branche ancienne est sélectionnée. La PWA et un nouveau Run suivent en revanche le code du checkout ; pour avoir le sélecteur et le lanceur déverrouillé de manière permanente sur une autre branche, y intégrer ce correctif. Le contrôleur ne peut pas lancer un Run fermé.

### Si seule la branche active apparaît

La liste des branches est interrogée depuis le parent PyCharm, qui dispose du même Git que la mise à jour. Si origin ne répond pas, le dernier fetch local est explicitement signalé ; une branche disparue sera refusée lors du fetch ciblé. Si la liste est indisponible, la sélection est désactivée et le message reste visible malgré l'actualisation du statut. Une ancienne version du contrôleur peut encore répondre au statut mais ne pas connaître /api/branches (404). Après pull sur develop et arrêt du Run, exécuter dans PowerShell :

```powershell
Stop-ScheduledTask -TaskName 'Jade Remote Control'
Start-ScheduledTask -TaskName 'Jade Remote Control'
```

Puis relancer le Run et rouvrir Config. Réinstaller le contrôleur redémarre aussi la tâche existante. Si l'erreur subsiste, relever le diagnostic du catalogue et vérifier `git ls-remote --heads origin` depuis le clone officiel. Ne pas publier de secrets ni d'URL privée.
