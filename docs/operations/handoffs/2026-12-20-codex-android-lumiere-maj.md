# DEV-044 · Lumière en AR et mises à jour de Jade pour Android 2.1.0

## Échanges accessibles

Relevé du 20 décembre 2026. Synthèse des échanges de ce lot, sans horaire individuel disponible. Les échanges sur les gestes et l’ancrage figurent dans [la passation 2.0.1](2026-12-20-codex-android-gestes-live-ar.md). Les captures privées, données de liaison et paramètres de signature sont exclus.

- **Propriétaire** · L’application fonctionne, mais Jade paraît à l’ombre par rapport à la version web. La lumière de la pièce devrait marquer ses volumes et les plis en AR. L’application devrait installer les mises à jour, automatiquement si possible, sans chercher le fichier.
- **Codex** · J’ai comparé le rendu natif avant et après correction de la conversion d’affichage, puis testé la lumière directe, la lumière diffuse et l’ombre au sol. J’ai ajouté l’installation Android depuis Jade et reporté le remplacement automatique au départ de l’accueil. Les captures et les mesures sur émulateur ne valident pas encore le téléphone physique.

## Pourquoi le modèle paraissait sombre

Le modèle était peint pour un rendu sans éclairage. Dans le client natif, la désactivation du [traitement de sortie de Filament](https://github.com/google/filament/blob/v1.82.0/android/filament-android/src/main/java/com/google/android/filament/View.java#L1074-L1093) supprimait aussi la conversion pour l’écran. Un essai avec cette étape seule a éclairci les demi-teintes. `ArRenderer` utilise désormais la sortie PBR Neutral avec une légère compensation d’exposition. Les pixels de la caméra restent sur leur propre surface.

Pour que le relief réagisse à la pièce, [relight.py](../../../android/jade/relight.py) enlève [KHR_materials_unlit](https://github.com/KhronosGroup/glTF/tree/main/extensions/2.0/Khronos/KHR_materials_unlit) de huit matériaux dans la copie Android. Le trait translucide sous la mâchoire reste peint. Les normales de surfaces repliées au repos, en particulier la bouche, pointaient vers le haut et créaient une rupture dès que la source changeait de côté. Le conditionnement rapproche leur direction de la surface du visage et harmonise la jonction du cou et du torse. Le GLB partagé reste intact. Le test du véritable fichier contrôle les données binaires hors des normales autorisées, dont positions, coordonnées de texture, images et animations.

## Éclairage de la pièce

- `CameraLight` réutilise la session Camera2. Au plus une fois toutes les 115 ms, `LightProbe` échantillonne une grille de 24 × 16 points dans les plans YUV. La mesure combine les zones claires, les couleurs peu saturées, [l’exposition](https://developer.android.com/reference/android/hardware/camera2/CaptureResult#SENSOR_EXPOSURE_TIME), le gain et le capteur de luminosité disponibles. Le capteur côté écran apporte uniquement un indice ambiant. Les images restent sur le téléphone.
- L’estimation de la source tient compte du champ de vision, de la rotation et de la pose du téléphone. La dernière direction crédible hors champ est conservée au plus 20 secondes. `RoomLight` passe du repère de la pièce à celui de Jade, amortit les changements et conserve un éclairage diffus minimal. Une mesure incomplète peut ramener progressivement un rendu plus neutre.
- `ArLighting` réutilise une source directionnelle et une composante diffuse orientable à deux bandes. Les normales de chaque surface déterminent sa réponse, y compris côté ombre. `ContactShadow` garde deux contacts aux pieds et étire l’ombre douce à l’opposé de la source. Aucun déplacement de l’ancre. Pas de reconstruction HDR à 360°, d’ombres portées sur les meubles ni de dépendance à ARCore. L’exposition et la balance des blancs automatiques peuvent atténuer la réponse.

## Installation des versions suivantes

Une mise à niveau initiale est nécessaire depuis la 2.0.1. [Mode d’emploi](../../../android/jade/README.md#mises-à-jour-depuis-jade). Le même serveur privé fournit la version et le SHA-256. `JadeApi` et `ApkInstaller` reprennent un téléchargement interrompu dans le cache privé. Ils contrôlent notamment la réponse partielle, la taille, l’empreinte, le nom Android installé, la version annoncée, un code supérieur et le même certificat. Aucune URL de paquet tierce. Sur Android 13, la lecture du signataire de l’archive demande également le drapeau historique [GET_SIGNATURES](https://github.com/aosp-mirror/platform_frameworks_base/blob/android-13.0.0_r1/core/java/android/content/pm/PackageManager.java#L7451-L7456).

`AppUpdates` reçoit l’offre à la connexion, la revérifie au premier plan après 30 minutes et permet une recherche manuelle. L’option automatique, active par défaut dès Android 12, exige que l’utilisateur autorise Jade comme source. Elle prépare la session après 12 s de repos à l’accueil, sur réseau non limité. Une interaction, l’AR, un Live, un enregistrement, un message en cours, un brouillon ou une pièce jointe retardent le remplacement. Une rotation de l’écran ne déclenche pas l’installation. Le passage volontaire en arrière-plan depuis l’accueil au repos permet de soumettre la session préparée. Aucun service supplémentaire ne tourne à la fermeture de Jade.

Le système décide si [l’installation sans intervention est permise](https://developer.android.com/reference/android/content/pm/PackageInstaller.SessionParams#setRequireUserAction(int)). `InstallStatus` traite le retour de session. Si Android [demande confirmation](https://developer.android.com/reference/android/content/pm/PackageInstaller#STATUS_PENDING_USER_ACTION) en arrière-plan, le bandeau permet de reprendre depuis Jade. Le remplacement de l’APK complet peut fermer l’application. La prochaine ouverture réutilise les données installées.

## Vérification distincte

| Contrôle | Résultat observé |
| --- | --- |
| Android 13 x86-64, pièce virtuelle, cadrage identique | Moyenne des niveaux affichés sur 255 dans trois zones fixes, avant puis après. Cheveux 85 → 137, plis 139 → 180, peau du visage 217 → 218. La respiration peut légèrement décaler la pose. |
| Direction imposée de gauche puis de droite dans le banc de test | Pli gauche 194 → 167 et droit 163 → 189. Joue gauche 232 → 217 et droite 218 → 232. Réponses opposées. |
| Capteur virtuel de 10 → 180 → 1 200 → 12 lux | Zone de robe 173 → 179 → 183 → 173. Ombre de contact présente après placement tactile. Le banc de test contrôle aussi les entrées YUV, la teinte et le retour à l’ambiance. |
| Suivi de la pièce synthétique | Les 12 parcours web et Android passent avec les mêmes images qu’en 2.0.1. Écart maximal de position de 2,3 cm à l’approche et de 4,5 cm en orbite horizontale. Cas le plus difficile au-dessus de l’horizon, 11,6 cm et 7,49 px au maximum sur les images de suivi. |
| Téléchargement et installation avec des paquets de laboratoire | Reprise HTTP 206 après 1 114 112 octets, empreinte incorrecte et autre signature refusées. Autorisation de la source, annulation puis nouvelle tentative depuis le cache. Installation manuelle confirmée. Attente sur réseau limité, en AR et avec brouillon. Installation automatique réussie après retour en arrière-plan. |
| Paquets privés réels | Mise à niveau 2.0.1 → 2.1.0 par ADB sur émulateur, même date initiale d’installation, permission caméra conservée et démarrage hors ligne. Contrôle du service de téléchargement dans le processus de test avec le descripteur du PC, en-têtes et deux plages reconstituant le même fichier. Aucun essai depuis le téléphone associé. |

Les essais de direction imposée et d’installation des versions futures utilisent une variante de laboratoire et des données synthétiques. Aucun mode d’injection dans la version distribuée. Les sept suites Java sont lancées à la construction. Avec un JDK, `python -m unittest discover -s tests -p test_jade_android_light.py` reprend les deux suites sur l’éclairage et l’installation en plus des trois tests de conditionnement. Le test du GLB réel nécessite Git LFS. L’export isolé exclut Android. Sur 64 tests de passerelle et modèles mobiles, 63 ont réussi et un a été ignoré localement faute de prise en charge des liens symboliques. Vérification des 100 références d’assets sans anomalie. Rejouer les trajectoires selon [la procédure de la 2.0.1](2026-12-20-codex-android-gestes-live-ar.md#rejouer-les-mêmes-images-sur-les-deux-moteurs).

## Livraison privée et suite de la recette

APK 2.1.0, code 5, 75 658 084 octets, ARM64 et x86-64. Signature, continuité du certificat, alignement, empreinte et absence de WebView contrôlés. Le profil privé du PC propose la nouvelle version. La précédente reste conservée. Pour rétablir un ancien comportement sur un téléphone déjà mis à jour, reconstruire avec la même signature et un numéro supérieur.

**DEV-044 reste en cours.** Aucun Redmi relié à ADB pendant ces essais. Contrôler sur le téléphone le confort et la fluidité de la scène, les plis et le visage devant une fenêtre puis une lampe, un tour complet et la reprise de la caméra. Vérifier l’installation sur place puis l’autorisation propre à Jade. À la prochaine version signée, observer la décision d’Android sur le téléphone associé. L’association réelle et sa révocation restent en REC-069.
