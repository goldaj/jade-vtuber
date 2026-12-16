# Carnet de secours de Jade

Le PC reste maître de Jade, du modèle et de ses données. Le seul composant du VPS reçoit de petits brouillons chiffrés. Il ne fait aucun appel IA. Il ne conserve ni clé de fournisseur, ni jeton mobile, ni historique de conversation.

## Sur le téléphone

1. Pendant que Jade tourne, ouvrir **Config → Carnet de secours**. Choisir **Activer le secours sur ce téléphone**. Attendre « Prêt ». Répéter sur chaque appareil souhaité. Garder Tailscale actif.
2. Si le PC est inaccessible, rouvrir Jade à son adresse habituelle, sans paramètres. Le navigateur essayé donne jusqu’à 6,5 secondes au salon puis présente le carnet. Un refus d’accès du PC reste un refus. Le carnet exige encore Internet et le réseau privé.
3. Utiliser le jeton mobile habituel. Le navigateur calcule la preuve du carnet et chiffre les notes sur l’appareil. Le jeton ne part jamais vers le VPS. Saisir un message de 1 200 caractères au plus ou préciser une date pour un rappel de 180 caractères au plus. **Garder pour plus tard** conserve le brouillon. Une date seule ne déclenche aucune alerte.
4. Au retour du PC, choisir **Réessayer le salon**, se connecter puis rouvrir le carnet dans Config. **Reprendre dans le chat** ou **Préparer le rappel** recopie les champs. Vérifier la date, envoyer ou programmer dans Jade puis retirer la note du carnet. Rien ne s’exécute à la reconnexion.
5. Le carnet accepte 24 brouillons. Retirer les anciens avant de continuer. Si le serveur cède la priorité, réessayer ultérieurement sans fermer la page. Pour désactiver le secours ou mettre à jour les trois fichiers d’interface, retirer le secours de l’appareil puis le réactiver. Vider les données du navigateur les efface également, sans supprimer les notes distantes.

Les fonctions vocales, le modèle, la mémoire et les rappels actifs restent sur le PC. Aucune page de conversation, jeton ou réponse privée en cache. Les trois fichiers statiques de secours contiennent l’origine privée du carnet après installation, sans secret. Le VPS conserve des identifiants aléatoires et des enveloppes AES-GCM. Un nouvel envoi de la même opération reprend le même identifiant. Les 96 derniers identifiants retirés bloquent un rejeu, même après redémarrage du service. Une note conservée ne constitue jamais une consigne pour le moteur.

**Avant toute rotation volontaire du jeton mobile**, reprendre les notes à garder. Les clés d’accès et de chiffrement dépendent du jeton et du nom du relais. Une rotation du PC seule ne révoque pas le vérificateur de l’ancien carnet. Couper la route dédiée, changer les vérificateurs explicitement et réinstaller l’interface de secours sur les téléphones. Ne pas supprimer la base en supposant qu’une rotation conserve les accès.

## Exploitation et priorité

Le VPS existant est partagé. Les autres charges passent en premier. La tranche `jadenotes.slice` réunit le socket, l’interpréteur et la commande de publication privée. Quota total de 5 % d’un cœur, poids CPU et E/S de 1, priorité 19, mémoire haute à 52 Mio et maximum à 80 Mio, aucun swap, 32 tâches. La commande de route est indépendante du démon Tailscale partagé. Ses limites ne s’étendent pas au démon existant.

- Python ne tourne que pendant une visite et se libère après 12 s sans demande. Pas de calcul de modèle, d’entraînement, de tâche d’horloge, de synchronisation périodique ni de lecture des services voisins.
- À chaque requête authentifiée, laisser passer les autres usages si mémoire disponible sous 1 200 Mio, disque libre sous 2 Gio, charge à une minute atteignant le nombre de cœurs ou moyenne sur cinq minutes atteignant 80 % de ce nombre. Le client reçoit alors HTTP 503. La charge système est un indice de pression, distinct d’une mesure de consommation CPU.
- Pour **retirer immédiatement Jade du VPS** en préservant son état, exécuter `sudo systemctl disable --now jade-notes-route.service jade-notes.socket`, puis `sudo systemctl stop jade-notes.service`. Ne pas toucher au démon, aux autres routes, utilisateurs ou services. La commande réciproque est `sudo systemctl enable --now jade-notes.socket jade-notes-route.service`. Pour masquer le panneau du poste, retirer son seul fichier privé d’origine et relancer Jade. Le PC n’attend jamais le carnet pour démarrer ou converser.

## Première installation privée

N’utiliser qu’un hôte explicitement autorisé, avec systemd, contrôleurs cgroup v2, Python 3, Tailscale et HTTPS privé déjà opérationnels. Ne pas réserver de nouvelle infrastructure. La [documentation de Serve](https://tailscale.com/docs/features/tailscale-serve) précise les en-têtes d’identité. La [commande Serve](https://tailscale.com/docs/reference/tailscale-cli/serve) est maintenue au premier plan sur un port dédié. Aucun Funnel, aucun changement des routes existantes.

1. Relever sans les publier les ports privés déjà utilisés. Vérifier la marge hôte et l’absence de conflit sur 9443 et le socket local 19843. Les services existants restent prioritaires. Si un prérequis manque, laisser le carnet arrêté.
2. Dans un environnement local qui a déjà chargé les réglages privés du lanceur de Jade, lancer `python ops/jade-notes/install.py --install ALIAS_SSH ORIGINE_HTTPS_PRIVEE`. Le second argument désigne uniquement le nom HTTPS Tailscale du VPS suivi de `:9443`. Le script envoie le code du carnet, quatre unités et trois empreintes, jamais le fichier de configuration. Il refuse de remplacer une installation. Les paramètres privés restent hors du dépôt.
3. Vérifier `systemctl status jade-notes.socket jade-notes-route.service`, les quotas réels dans `/sys/fs/cgroup/jadenotes.slice` et les routes antérieures. Le programme utilise un utilisateur dynamique. Ses données sont sous `/var/lib/jade-notes`. La réponse à la première demande peut nécessiter quelques secondes de réveil.
4. Inscrire l’origine HTTPS seule dans `notebook-origin.txt` à côté de la configuration mobile **privée** du lanceur PyCharm, ou utiliser `JADE_NOTEBOOK_ORIGIN`. Redémarrer le lot validé, ouvrir le carnet depuis le mobile, tester une note jetable, sa reprise et son retrait. Si l’essai échoue, couper uniquement les deux unités activées et retirer le réglage privé. Conserver les données existantes.
