# Jade pour Android · une application unique

Codex, 16 décembre 2026. DEV-044 sur `develop`, départ `c78bba2`. Le [journal du chantier général](2026-12-16-codex-evolution-jade.md) couvre la création du compagnon 0.1.0.

## Échanges accessibles

Extraits du fil en ordre chronologique, sans horodatage individuel fiable. Les adresses de connexion, identifiants, clés et sorties de commandes sont exclus. Le reste des échanges anciens relève de l’[index des conversations](../../history/conversations/INDEX.md).

- **Utilisateur** — « Passe moi ici le lien pour télécharger la nouvelle appli du coup »
- **Assistant** — Renvoi vers le panneau Android du salon et présentation de l’installation de la version 0.1.0.
- **Utilisateur** — « Je comprends pas, t'as pas fait une nouvelle appli Android native ? Je dois télécharger un nouveau truc ou pas ? Je dois continuer à utiliser l'ancien lien ou pas ? Je dois télécharger un apk ou pas ? »
- **Assistant** — Précision sur le rôle du compagnon qui passait la main au navigateur. Proposition de poursuivre le développement du client installé.
- **Utilisateur** — « Non mais je comprends rien là. Fait moi une apk signé et fait en sorte que je n'ai qu'une seule appli en Android native. Concentre toi sur ça pour le moment. Arrête toi quand c'est suffisant, permettant les mêmes utilisations que sur l'actuel »
- **Assistant** — Conserver le nom de paquet et la signature, réunir les usages courants et la scène animée dans l’application installée.

## Critères

Une installation privée, mise à niveau du compagnon, aucun passage obligé dans le navigateur à l’usage, conservation du salon actuel sur les autres appareils. Rester compatible avec les mêmes services, le même caractère, la même voix et les mêmes modèles. Les limites matérielles doivent rester explicites.

## Ce qui change

- Même paquet `fr.goldaj.jade.recette`, code 2, version 1.0.0, lignée de signature de 0.1.0. L’ancienne icône du compagnon ouvre maintenant directement Jade. Le raccourci de l’application web, s’il existe, est indépendant et peut être retiré à la main.
- L’activité Android contient l’accès, les quatre onglets, les commandes de scène et de micro, les rappels, le chat, les sélecteurs de fichiers et les réglages. Le partage apporte un brouillon et le widget ouvre la même activité. L’adresse est préremplie dans la distribution personnelle. Le dépôt ne contient ni adresse privée, ni paquet signé, ni jeton.
- Une WebView conserve le rendu Cubism, WebGL, le transport vocal, l’AR et les écrans spécialisés du salon. Elle évite une seconde session au changement d’onglet. Les réponses et le modèle dépendent toujours du service du PC. Les échanges vocaux requièrent le premier plan.
- Notifications locales sur demande et synchronisation des échéances mobiles avec le PC. Le reçu de notification n’acquitte pas le rappel. Un changement de date invalide le reçu antérieur.
- Le salon donne accès à l’installation via le fragment `#jade-install`. Le serveur authentifié et l’interface vérifient le même fichier. [Guide d’installation et de construction](../../../android/jade/README.md).

## Contrôles et limites

- Compilation Android 35, destinations autorisées, vérification de l’alignement et signature v2. Le certificat correspond à celui du compagnon. Le téléchargement depuis le panneau après authentification simulée produit le même SHA-256 que le fichier signé.
- Le serveur de test isolé sert les ressources r21 et le moteur Cubism du poste, avec des échanges fictifs. L’APK de test est distinct de la distribution personnelle, configuré pour la boucle locale et signé avec une clé jetable. Aucun appel de test à un modèle payant.
- Le premier essai à ressources réduites a signalé un retard à la connexion et des blocages de l’interface système de l’émulateur. Le stockage de connexion est maintenant asynchrone. La caméra d’accueil a reçu une hauteur de secours pour les WebView sans unité CSS `cqh`. Les réglages avancés ont leur propre surface et la saisie garde plus de place pour les messages.
- Sur le Redmi restent à confirmer le micro réel, l’écoute Live et classique, le Bluetooth, la caméra AR, les déplacements réseau, la reprise et la ponctualité des notifications en veille. Aucun changement de branche principale, aucun service supplémentaire sur le VPS.

## Vérifications avant publication

80 tests Python réussis sur le mobile, les rappels, la passerelle Live et le cadrage portrait. Les suites JavaScript du Live, des préférences et de Config sont vertes. Le navigateur de test ouvre directement le panneau Android et télécharge la version annoncée. L’émulateur Android 13 a affiché le r21 animé en plein écran et dans les onglets, reçu un partage en brouillon, échangé un message avec un fournisseur simulé et affiché un rappel. L’essai de l’APK de distribution consiste à installer le paquet 0.1.0 puis le 1.0.0 avec conservation des données et à vérifier le paquet unique. La distribution privée doit suivre la mise à jour du service mobile, qui fournit les commandes communes.
