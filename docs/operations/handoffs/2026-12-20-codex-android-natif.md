# DEV-044 · Jade pour Android 2.0.0

Relevé du 20 décembre 2026. Codex, réalisation et vérification. Base `origin/develop` à `2fbbf922f781f5613883c02b60c29649f100fab7`. Travail isolé sur `feat/jade-android-native-v2` pour intégration dans `develop`. La version de livraison s’identifie par le manifeste 2.0.0, code 3, du commit portant cette passation. Aucune promotion de `main`.

## Échanges accessibles

Relevé partiel du fil courant. Les extraits sont cités, les actions de l’assistant sont résumées. Les heures individuelles des messages ne sont pas disponibles. Le relevé omet les identifiants privés, les sorties des outils et les échanges sans rapport. Il complète la [décision précédente](2026-12-16-codex-android-jade.md#échanges-accessibles).

1. **Utilisateur.** Après essai de l’APK signée, signale les menus inertes dans Config, des blocages au changement de pièce et un plein écran incomplet. « Je veux d'ailleurs une appli mobile android native qui ne reprends et ne dépends pas de la webview. » Il veut retrouver ses usages habituels sans saisir de code de connexion dans l’application.
2. **Assistant.** Identifie le couplage des vues Android à la page mobile et demande l’autorisation d’obtenir le SDK Cubism Java sous licence pour rendre r21 directement sur Android.
3. **Utilisateur.** « Oui, j’accepte les licences Live2D et j’autorise le téléchargement du SDK Java ».
4. **Assistant.** Remplace le client hybride, garde les API et l’accès du navigateur, puis vérifie les parcours sur émulateur et l’installation de la mise à jour privée.

## Périmètre et décisions

- **DEV-044, en cours.** Même paquet et même lignée de signature. Les quatre vues, les panneaux de détail, les gestes, le son et les rendus sont natifs. Le téléphone associe chaque réponse à son fil. La PWA et l’ancienne intégration web restent disponibles sur le serveur pour les utilisateurs existants.
- **REC-069, à valider.** Le téléphone Android associé sur le PC bénéficie de l’accès direct par Tailscale. Le PC n’envoie pas son secret à l’application. La reconnaissance repose sur le pair du propriétaire et ne constitue pas une attestation de l’APK. Le navigateur conserve son accès Authenticator.
- **OPS-018, en cours.** Le lien stable privé dessert le paquet signé en flux avec empreinte, HEAD et reprise. Le PC fournit le même paquet depuis Config. Le téléchargement de la version Android ne change pas la branche du PC. Les versions antérieures et le magasin de signature restent hors Git.

## Réalisation

- Dans `android/jade/`, retrait du pont `assets/session.js`. Les clics ouvrent des vues Android avec un état de chargement, de résultat ou d’erreur. Les réglages dialoguent avec les API du salon et du contrôleur PyCharm.
- La surface du modèle reste en place pendant la sélection d’un décor. Le chargement s’exécute hors du fil de l’interface. Seule la dernière sélection peut remplacer la pièce courante. La caméra et Filament prennent le relais en AR. Le plein écran adapte les commandes à la rotation et aux découpes du téléphone.
- En Live, l’écoute locale conserve 280 ms de début de parole puis attend la connexion WebRTC. Le micro et le tampon sont arrêtés dans l’ordre avant de libérer la piste. Cette séquence corrige un arrêt natif reproduit lors de la fermeture. Un refus du serveur libère le micro avant une nouvelle tentative. L’envoi d’un texte coupe le Live. Une réponse écrite en cours peut encore arriver si l’utilisateur change d’application.
- `tools/jade_android_pair.py`, `mobile_access.py`, `mobile_android.py` et `mobile_gateway.py` portent le jumelage, les tickets et la livraison. Redémarrer aussi le contrôleur séparé une première fois pour que ses routes reconnaissent les tickets Android. L’export de test emporte le script de jumelage pour tester la sélection du téléphone sur données fictives. Les licences et dépendances de compilation restent dans le cache privé. L’APK contient les notices utiles.

## Passe de validation

| Parcours | Résultat observé |
|---|---|
| Accès et mise à jour | Tests du pair associé, refus des autres clients, révocation, accès du navigateur, téléchargements complet et partiel. Sur émulateur Android 13 x86-64, installation du fichier 1.0.0 distribué puis mise à jour 2.0.0 sans désinstallation. Empreintes des deux fichiers vérifiées, même identifiant Android conservé. |
| Contenu du fichier signé | Un DEX, zéro référence WebView, aucun fichier HTML, JS ou CSS. Modèles 2D et 3D, 21 mouvements r21, trois décors et 96 paysages. Huit bibliothèques réparties entre ARM64 et x86-64. Aucun hôte de la simulation. |
| Scène | Rendu Cubism r21, coiffure, choix du modèle, neuf changements de pièce consécutifs, plein écran portrait et paysage, météo simulée et placement 3D sur caméra virtuelle. Le même processus reste actif. |
| Commandes | Configuration native, réglage Discord, consultation des dépenses, contexte, bilans, catalogue des branches, carnet, chat, réponse, rappel et report sur serveur local de test. Aucune écriture Git distante depuis le banc. |
| Voix et texte | Voix classique simulée. Correspondant WebRTC local avec audio synthétique dans les deux sens. Refus HTTP 429 suivi de quatre appels réussis, avec appuis rapides. Envoi écrit depuis le Live puis passage sur l’accueil Android avant une réponse différée de quatre secondes. Transcription et réponse visibles au retour. Couper puis rétablir la liaison permet une reconnexion sans code. |
| Régression | Tests Java de destination, du tampon audio et du déplacement. Suite locale Python de 1 416 tests, dont 13 ignorés, sans échec. Les 49 tests de la passerelle ont réussi après ajout de la reprise du téléchargement. Les 100 références graphiques ont été contrôlées sans erreur. Sur l’export isolé, 70 tests de passerelle et publication, dont un ignoré, sans échec. |

Les parcours connectés ont utilisé une compilation de test isolée, un serveur local avec les API Jade et des données fictives. Le paquet signé a été vérifié séparément pour l’installation, le lancement sans accès au réseau privé et l’ouverture du carnet local. Aucun appel payant ni prise de son réelle. Le dossier temporaire de test et ses paramètres de réseau ne font pas partie du paquet distribué.

## Recette restante

1. Sur le téléphone associé avec Tailscale, ouvrir `/android/Jade.apk`, mettre à jour et vérifier l’ouverture directe sur r21. Fermer puis rouvrir Jade sans code.
2. Contrôler les réglages, un changement de pièce en conversation et le plein écran en portrait et paysage sur le Redmi. Tester une réponse classique et un appel Live avec le vrai micro, le haut-parleur puis un casque Bluetooth.
3. Vérifier la reprise en données mobiles, les notifications avec les restrictions de batterie, le suivi AR sur sol réel et la localisation. La capture audio s’arrête quand l’application quitte le premier plan. La continuité vocale en arrière-plan reste dans DEV-044.

Les cartes restent ouvertes sur ces points. [Installation et dépannage](../../../android/jade/README.md) · [Guide utilisateur](../../handbook/USER_GUIDE.md) · [Contrat technique](../../handbook/TECHNICAL.md) · [Journal](../CHANGELOG.md).
