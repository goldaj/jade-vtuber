# Jade sur Android · recette privée

## Installer sur le téléphone

1. Garde Tailscale actif. Ouvre l’application web de Jade et connecte-toi comme d’habitude.
2. Dans **Config → Jade pour Android**, touche **Télécharger Jade pour Android**. Ouvre dans les téléchargements le fichier dont le nom contient la version annoncée. L’installation se fait avec l’installateur Android.
3. Reviens dans **Config → Jade pour Android → Copier l’adresse du salon**. Dans la nouvelle application **Jade**, colle l’adresse et touche **Enregistrer et ouvrir**. Seule l’adresse privée en HTTPS est attendue. N’ajoute ni code ni jeton à l’adresse.
4. Si le navigateur te le demande, ouvre le salon avec [Authenticator](../../docs/handbook/ACCES_MOBILE.md) ou le jeton du PC. Garde le même navigateur par défaut pour retrouver la connexion mémorisée.
5. Pour installer une mise à jour, télécharge la nouvelle version au même endroit et ouvre-la. Garde l’application installée et ses réglages. La signature de recette et le nom de paquet restent identiques.

L’application web reste utilisable seule. Si le téléchargement n’est pas proposé, le poste n’a pas encore publié de version privée à cet emplacement. Une page déjà ouverte peut avoir besoin d’être rechargée.

## Raccourcis, partage et limites

- **Accueil** ouvre le salon. **Écrire un message**, **Mes rappels** et **Configuration** ouvrent directement la bonne vue après connexion.
- **Widget**. Maintiens le doigt sur le fond d’écran Android, choisis les widgets et ajoute **Jade**. Les trois raccourcis ne font aucun travail périodique.
- **Partager**. Dans une autre application, sélectionne un texte ou un lien et choisis **Partager → Jade**. Relis le brouillon, puis touche **Copier et ouvrir Chat**. Dans le salon, **Coller dans le brouillon** demande l’accès au presse-papiers uniquement à cet instant. Si le navigateur refuse, utilise le collage manuel. Tu valides toi-même l’envoi. Un message déjà commencé est préservé. Le chat accepte 1 200 caractères.
- **Réseau et voix**. Le PC sert la conversation et l’avatar. Le navigateur conserve le micro, les autorisations, les notifications web et les capacités de rendu déjà disponibles. Le test d’Android doit couvrir les raccourcis, la mise à jour, le changement de réseau, les rappels, l’audio Bluetooth et la mise en veille sur le Redmi. Les appels en arrière-plan et les notifications interactives natives restent ouverts.

## Construction

Le compagnon de recette cible Android 35 à partir de l’API 26. Il utilise les [onglets personnalisés du navigateur](https://developer.android.com/develop/ui/views/layout/webapps/overview-of-android-custom-tabs) avec ouverture HTTPS normale si le navigateur n’en propose pas. Le [partage Android](https://developer.android.com/training/sharing/receive) reçoit du texte brut, le [widget](https://developer.android.com/develop/ui/views/appwidgets) utilise les actions du système. L’APK ne contient ni adresse privée, ni SDK Cubism, ni modèle, ni permission de capture. Le projet web reste l’implémentation unique du salon.

Avec le JDK 17, la plateforme Android 35 et les Build Tools 35.0.0 installés, définir `JAVA_HOME` et `ANDROID_SDK_ROOT`. Depuis le dépôt sur Windows, lancer la vérification hors ligne suivante.

```powershell
py -3.11 android/jade/build.py --sdk $env:ANDROID_SDK_ROOT --java-home $env:JAVA_HOME --work D:\Codex\tmp
```

Le script compile les ressources et le Java, lance les tests de destinations et vérifie le DEX, le manifeste et l’alignement. Aucun émulateur ni téléchargement Gradle requis. [Commandes Android](https://developer.android.com/tools/aapt2) et [signature APK](https://developer.android.com/tools/apksigner).

## Publier une mise à jour privée

Le premier paquet de recette existe déjà sur le poste du propriétaire. **Ne pas réinitialiser sa signature.** Pour une mise à jour, augmenter `versionCode` et modifier `versionName` dans le manifeste, puis lancer depuis PowerShell sur le même compte Windows.

```powershell
.\android\jade\Publish-Recette.ps1 -Sdk $env:ANDROID_SDK_ROOT -JavaHome $env:JAVA_HOME -Python (Get-Command python.exe).Source
```

Le mode `-Initialize` est réservé à la toute première installation d’une nouvelle lignée de signature. Le magasin et le mot de passe protégé par Windows restent dans le dossier privé de signature, à conserver ensemble avec leur profil Windows. Le module refuse de publier avec une signature différente ou un numéro déjà utilisé. L’APK signé et son descripteur sont placés sous `android` dans le profil privé de Jade. Le nouveau descripteur remplace l’ancien une fois la signature, l’alignement et la copie vérifiés. Pour revenir au code d’une version précédente sur un téléphone déjà mis à jour, le reconstruire avec un numéro supérieur.

La passerelle vérifie l’empreinte au téléchargement et le salon la contrôle avant de proposer le fichier. Les paquets privés restent hors du dépôt public. L’APK n’embarque pas de clé de signature privée.
