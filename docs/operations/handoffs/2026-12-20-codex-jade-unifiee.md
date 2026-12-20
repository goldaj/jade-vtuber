# Jade pour Android 2.2.0 · Intégration dans develop

## Échanges accessibles

Suite de la [conversation sur les tenues](2026-12-20-codex-tenues-live2d.md#échanges-accessibles) du 20 décembre 2026. Les heures de chaque message ne sont pas disponibles. Relevé partiel avec citations et réponses résumées. Les données de distribution privée, adresses, informations personnelles, clés, captures privées et sorties d’outils restent exclues.

- **Codex** · Après les essais des tenues dans le navigateur, sur PC et à la compilation, propose un hôte Android séparé pour le test du sélecteur.
- **Propriétaire** · « non il faut tout fusionner ensemble dans develop, tu ne fait pas une appli séparée », « on veut une seule appli », puis « et toutes les branches du projet jade doivent être misent dans develop ».
- **Codex** · Abandonne l’hôte séparé et rassemble la 2.1.0, les tenues et les historiques. Demande si le paquet doit être proposé sur le serveur, puisque Jade sait préparer son remplacement automatique.
- **Propriétaire** · « Oui, proposer la mise à jour dans Jade après les tests », puis « dès qu'on fait une nouvelle version, elle doit être mise sur develop, puis proposée dans l'application jade systématiquement ».
- **Codex** · Retient cet ordre dans [les instructions](../../../AGENTS.md). Conserve l’application signée et le service privé existant. La publication du paquet et la confirmation de son installation sur le téléphone sont deux étapes distinctes.

## Historique intégré

L’inventaire porte sur les branches locales du dépôt officiel et sur ses branches GitHub. `main` est déjà un ancêtre de `develop`. La [PR 80](https://github.com/goldaj/jade-vtuber/pull/80) ajoute [les mises à jour dans Jade et la lumière en AR](2026-12-20-codex-android-lumiere-maj.md) à la branche contenant [les tenues Live2D](2026-12-20-codex-tenues-live2d.md). Les deux modifications de `JadeSession` et de `SettingsPage` sont complémentaires. Les quatre conflits documentaires ont été résolus en gardant les deux séries de décisions.

Cinq anciens historiques locaux sont rattachés par `0fe7bfe`. L’arbre de `a56a93a` est resté identique à cette étape.

| Branche | Comparaison avant rattachement |
| --- | --- |
| `feat/r21-carre-long-fleuri` | `5be9d4d` et `0990f24` ont le même arbre. |
| `fix/jade-coiffure-langage-naturel` | `52997de` et `8c13173` ont le même arbre. |
| `feat/jade-dev058-monde-synchronise` | `bf800c2` et `00fa272` ont le même arbre. |
| `feat/jade-dev058-connaissance-meteo` | `3c8c587` et `f339af8` ont le même arbre. |
| `fix/r21-carre-raccords` | Entre `76a3040` et `77739fa`, seules la taille et la somme de contrôle du registre `SHA256SUMS.txt` diffèrent. Le registre de cette révision fait 12 874 octets. L’empreinte de `77739fa` est correcte. |

## Usage

Dans Jade, ouvrir **Config → Application → Mises à jour** depuis la 2.1.0 et installer la nouvelle version. Garder l’application en place. Dans **Config**, sélectionner **Jade actuelle (r21)** puis **Tenue**. Les trois tenues du modèle 2D et les deux coiffures sont indépendantes. La lumière de la pièce s’applique au modèle 3D en AR. Il garde sa propre tenue. Le détail des contrôles de la parure, de la robe et des poses fixes figure dans la [passation ART-017](2026-12-20-codex-tenues-live2d.md#vérification-distincte).

## Vérification séparée

- Huit suites Java réussies lors de la construction, dont l’éclairage, les gestes, le catalogue des tenues et l’installation. Les tests Python ciblés des modèles, des réglages, du mobile et de la distribution ont donné 97 réussites, 147 sous-tests réussis et un cas de lien symbolique ignoré sur le Windows du poste. Le contrôle des assets a validé 432 entrées de manifeste et 101 références dans trois paquets.
- Sur un émulateur Android 13 x86-64 hors ligne, installation de la 2.1.0 distribuée puis remplacement sur place par le paquet 2.2.0 signé de 77 595 574 octets. Un seul paquet Jade, identité de l’application et date de première installation conservées. Les deux versions ont démarré et l’empreinte de l’APK en place correspond à celle du candidat. L’installation par ADB sur cet émulateur n’évalue ni la connexion du téléphone associé, ni l’installation automatique sur ce téléphone.
- [Le contrôle de distribution](../../../android/jade/check_delivery.py) a relu l’offre du candidat, l’en-tête du fichier, deux réponses partielles dont la somme donne le paquet signé et les 37 fichiers r21 du paquet. Il fonctionne en mémoire sans ouvrir le salon ou imposer une session de test au propriétaire. [Les tests](../../../tests/test_jade_android_delivery.py) couvrent un fichier de taille impaire, une offre dépassée, un contenu altéré et une texture différente sous un même manifeste.

## Livraison

Version 2.2.0, code 7. Le numéro 2.1.1 est réservé aux essais de la version précédente. Conserver le certificat de la 2.1.0 et le paquet `fr.goldaj.jade.recette`. La [procédure de livraison](../../../android/jade/README.md#publier-une-mise-à-jour-privée) garde les fichiers signés dans le profil privé. Sur un téléphone déjà mis à jour, corriger en livrant une nouvelle version avec un code supérieur. Les vérifications de fonctionnement sur appareil réel restent ouvertes.

Le [commit d’intégration](https://github.com/goldaj/jade-vtuber/commit/e73180274a985d9825ad3ce76b2499e94e1f107f) a rejoint `develop` avant la publication du paquet. Les [quatre vérifications Windows et Linux](https://github.com/goldaj/jade-vtuber/actions/runs/50656373747) et le [contrôle des secrets](https://github.com/goldaj/jade-vtuber/actions/runs/50656373738) ont réussi. L’APK signée testée a été proposée dans Jade. Le contrôle relancé sur le profil servi a retrouvé la version 2.2.0, le code 7, les 37 fichiers et les deux parties de l’APK intactes. L’ancienne APK et son descripteur sont conservés. L’installation sur le téléphone du propriétaire reste à constater.

## Branches permanentes

- **Propriétaire** · « tu peux supprimer toutes les branches locales et distantes autres que main et develop. » Précise qu’il faut le faire immédiatement après leur fusion dans `develop`, une fois le travail en cours terminé.
- **Codex** · Relève trois branches de travail déjà intégrées dans le dépôt distinct de VTube Physics Lab et demande si la règle s’applique aussi au Lab.
- **Propriétaire** · « Oui, ne garder que main et develop dans les deux dépôts ».
- **Codex** · Après la livraison et les contrôles, vérifie chaque pointe dans `origin/develop` et détache quatre répertoires de travail sans modification de leur contenu. Supprime les six branches de travail locales et la branche distante de la PR 80 pour Jade. Supprime les trois branches de travail distantes du Lab. Les deux dépôts présentent ensuite uniquement `main` et `develop` en local et à distance. Les deux pointes de `main` sont inchangées. Les commits restent accessibles dans l’historique de `develop`.
