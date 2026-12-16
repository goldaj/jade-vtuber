# Jade pour Android

## Installer ou mettre à jour

1. Démarre Jade sur le PC avec le canal mobile, puis connecte le téléphone au même réseau Tailscale.
2. Sur le téléphone, ouvre le lien privé du salon terminé par `/#jade-install`. Connecte-toi si nécessaire. Le lien ouvre **Config → Jade pour Android**. Appuie sur **Télécharger Jade**.
3. Ouvre le fichier APK dans les téléchargements d’Android. Si Android le demande, autorise cette source pour l’installation. Choisis **Installer** ou **Mettre à jour**. Garde le compagnon 0.1.0 installé pendant la mise à jour.
4. Lance **Jade** depuis l’icône à la fleur. La version personnelle connaît l’adresse du PC. Après une première installation, identifie-toi dans l’application. Le navigateur et Jade conservent leurs connexions séparément. L’option **Rester connecté sur ce téléphone** évite la ressaisie.
5. Quand la scène et la conversation fonctionnent, tu peux retirer l’ancien raccourci web ou désinstaller l’ancienne application web. Garde l’application Android qui indique sa version en bas de **Config**.

Tu n’as besoin que de Jade pour les échanges. Le PC sert la scène, le modèle et la voix. Tailscale doit rester connecté. Les mises à jour suivantes sont accessibles en bas de **Config**. En cas de déménagement du serveur, utilise **Adresse du salon**. Le paquet générique demande cette adresse au premier lancement.

## Utilisation

- **Accueil** affiche Jade. Change de décor, recentre-la ou ouvre le plein écran. Maintiens le micro pour parler en mode classique. En Live, appuie une fois pour ouvrir le micro et une seconde pour le couper. Android demande la permission du micro au premier usage. L’appui long est à refaire après cette première autorisation.
- **Chat** propose la saisie, le micro, les images et les fichiers. Depuis une autre application, **Partager → Écrire à Jade** prépare ton texte. Il attend ton envoi. Un widget facultatif ouvre l’accueil, le chat ou les rappels.
- **Rappels** permet de créer, reporter, annuler ou confirmer un rappel. Dans **Config**, active **Rappels sur ce téléphone** pour les notifications Android. Toucher une notification ouvre le rappel. Confirmer sa lecture reste une action séparée.
- **Config** regroupe la voix, le Live, le modèle, la coiffure et les réglages habituels du salon. Les panneaux disponibles dépendent des services activés sur le PC. Les fonctions de caméra et de position demandent les autorisations d’Android quand elles en ont besoin.

Les échanges vocaux se font au premier plan. Changer d’onglet dans Jade garde la session. Quitter Jade ou verrouiller le téléphone arrête la capture. L’APK ne fournit ni modèle d’inférence local, ni conversation autonome hors ligne.

## Implémentation

L’application Java cible Android 35 à partir de l’API 26. Une seule activité gère la connexion, la navigation, les commandes, la liste de messages, l’édition des rappels, les réglages, le partage et les sélecteurs de fichiers. Le paquet et le certificat restent ceux du compagnon. Le [widget](https://developer.android.com/develop/ui/views/appwidgets) et le [partage Android](https://developer.android.com/training/sharing/receive) reviennent dans cette même activité.

La [WebView système](https://developer.android.com/develop/ui/views/layout/webapps/webview) conserve une scène, une session audio WebRTC et les panneaux spécialisés du salon, sans onglet externe. Garder Android System WebView à jour. Le port [WebMessagePort](https://developer.android.com/reference/android/webkit/WebMessagePort) relie les vues natives aux opérations du salon. Les permissions passent par [WebChromeClient](https://developer.android.com/reference/android/webkit/WebChromeClient). Les ressources Cubism et la configuration serveur restent sur le PC. Une version personnelle peut embarquer l’origine HTTPS, jamais le jeton. L’accès par jeton mémorisé utilise [Android Keystore](https://developer.android.com/privacy-and-security/keystore). La connexion Authenticator garde le mécanisme de confiance du salon.

Les notifications s’appuient sur les échéances mobiles synchronisées au premier plan, y compris les dernières 24 heures pour le rattrapage. La copie locale conserve les identifiants et les dates. [AlarmManager](https://developer.android.com/develop/background-work/services/alarms/schedule) programme la prochaine échéance sans exiger d’alarme exacte. Avec un jeton mémorisé, un travail périodique vérifie aussi le PC en arrière-plan. Android choisit le moment effectif. En connexion temporaire ou par Authenticator, rouvrir Jade pour récupérer les modifications faites ailleurs. La batterie et le réseau peuvent retarder une alerte.

## Construire

Avec le JDK 17, Android SDK 35 et les Build Tools 35.0.0, définir `JAVA_HOME` et `ANDROID_SDK_ROOT`. Depuis le dépôt sur Windows, lancer la vérification hors ligne.

```powershell
py -3.11 android/jade/build.py --sdk $env:ANDROID_SDK_ROOT --java-home $env:JAVA_HOME --work D:\Codex\tmp
```

Le script compile les ressources et le Java, inclut `assets/session.js`, lance les tests de destinations et vérifie le DEX, le manifeste et l’alignement. Voir les [commandes Android](https://developer.android.com/tools/aapt2) et la [signature APK](https://developer.android.com/tools/apksigner).

## Publier une mise à jour privée

Incrémenter `versionCode` et modifier `versionName` dans le manifeste. Depuis le compte Windows du propriétaire, renseigner l’origine HTTPS du salon dans la variable PowerShell `$salon`, sans chemin ni jeton, puis lancer la commande suivante.

```powershell
.\android\jade\Publish-Recette.ps1 -Sdk $env:ANDROID_SDK_ROOT -JavaHome $env:JAVA_HOME -Python (Get-Command python.exe).Source -Salon $salon
```

Conserver le magasin de signature et le mot de passe protégé par Windows dans le dossier privé. Ne jamais réinitialiser cette lignée. Le module refuse de publier avec une signature différente ou un numéro déjà utilisé. L’APK signé et son descripteur sont placés sous `android` dans le profil privé de Jade. Le nouveau descripteur remplace l’ancien après contrôle de la signature, de l’alignement et de la copie. Le serveur et le salon vérifient le SHA-256 du paquet. Pour revenir au code d’une version précédente sur un téléphone déjà mis à jour, le reconstruire avec un numéro supérieur. Les paquets signés restent hors du dépôt public.
