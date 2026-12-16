# Recette du premier modèle 3D de Jade

## Rejouer l’import et les mesures

Depuis la racine du dépôt, installer les dépendances du [visualiseur](../viewer) avec son fichier de verrouillage. Le banc de recette utilise le même paquet Three.js et importe le GLB dans une scène indépendante. L’affichage a lieu dans Chromium local, hors de la PWA. La caméra physique, les capteurs, le micro et les services de Jade sont inutiles pour cette mesure.

```powershell
npm.cmd ci --prefix jade-modeling/3d/viewer --cache D:\Codex\caches\npm
npm.cmd install --prefix D:\Codex\tools\jade-ar-qa --cache D:\Codex\caches\npm --ignore-scripts --no-audit --no-fund --save-exact gltf-validator@2.0.0-dev.3.10 playwright-core@1.66.0
$env:NODE_PATH = 'D:\Codex\tools\jade-ar-qa\node_modules'
$chromium = 'D:\Codex\caches\playwright\chromium_headless_shell-1228\chrome-headless-shell-win64\chrome-headless-shell.exe'
node jade-modeling/3d/qa/controle-glb.cjs jade-modeling/3d/model/jade.glb D:\Codex\tmp\jade-ar-qa-20261211\rendu $chromium
```

Le dernier argument du banc accepte aussi le chemin d’un Chromium installé. Pour éprouver un nouvel export, passer à cette même commande le fichier animé créé par le [pont de mouvement](../motion) et choisir un dossier de sortie distinct. Le rapport `khronos.json` contient les problèmes avec leur sévérité et leur emplacement. Le rapport `review.json` associe l’empreinte du fichier aux dimensions au repos en mètres, aux appels de dessin dans la vue cadrée, aux résultats du lecteur d’animations et aux versions réellement utilisées. Les six vues de base montrent la géométrie réimportée sous un éclairage fixe. La face et les deux trois-quarts partagent le même cadrage orthographique. Le profil, le dos et le plein pied complètent la revue. Les noms gauche/droite indiquent la position de la caméra dans le repère du modèle. [Validateur glTF de Khronos](https://github.com/KhronosGroup/glTF-Validator)

## Tester l’ancrage du salon AR

Le test de présence projette une pièce fixe à partir de positions connues. Le worker reçoit les pixels et les axes de la caméra. Les positions réelles restent dans le test. La recette Chromium utilise la passerelle, le service worker, les scripts livrés et le GLB de Jade. Le navigateur reçoit une caméra de synthèse.

```powershell
node --test tests/mobile_ar_lite_core_test.js tests/mobile_ar_lite_lifecycle_test.js tests/mobile_ar_lite_presence_test.js
$env:CHROMIUM_PATH = $chromium
$env:JADE_AR_QA_GPU = 'd3d11'
node tests/mobile_ar_lite_browser.cjs D:\Codex\tmp\jade-ar-presence
```

Le test écrit `approche.png` sans recadrage entre les trois vues, `face-profil-dos-profil.png`, `distances.json` et `metrics.json`. Comparer les hauteurs de silhouette et les coordonnées de la caméra pendant tout le trajet. Une ancre inchangée peut masquer une caméra bloquée. Sous Linux, la CI emploie le rendu logiciel sans la variable `JADE_AR_QA_GPU`.

### Banc indépendant sur images filmées

Le banc facultatif lit les [archives TUM RGB-D de Freiburg 1](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download) avec Python, NumPy et Pillow. Conserver les archives hors du dépôt. [Les paramètres publiés](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats) servent à rectifier les images couleur. La référence fournit les axes, l’horodatage et la hauteur initiale. Chaque position suivante reste réservée à l’évaluation. Chaque image manquée après le premier placement est évaluée avec la dernière position retenue. Ni profondeur de référence, ni recalage après coup. L’absence de mouvement simulé peut produire une petite erreur sur la séquence de rotation même si le suivi échoue. Toujours lire le nombre de mesures et la plus longue perte en parallèle.

```powershell
$captures = Get-ChildItem -LiteralPath $dossierTUM -Filter 'rgbd_dataset_freiburg1_*.tgz' |
    Where-Object { $_.BaseName -match '_(floor|room|xyz|rpy|desk)$' }
$fichiers = $captures.FullName
python jade-modeling/3d/qa/mesure-suivi-piece.py --stride 3 @fichiers
```

Pour reproduire le contrôle avec accéléromètre, `$dossierTUM` désigne le répertoire des archives, `$arpet` le dépôt AR Pet à la révision `25c1d49` et `$mesures` un répertoire neuf en dehors des dépôts. Le script de préparation d’AR Pet utilise les rotations et les données inertielles de `rpy` pour étalonner le capteur du banc. Ces données restent propres au banc. Le salon fonctionne sans cet outil.

```powershell
python "$arpet/tools/prepare-imu.py" --calibration "$dossierTUM/rgbd_dataset_freiburg1_rpy.tgz" --directory $mesures @fichiers
python jade-modeling/3d/qa/mesure-suivi-piece.py --stride 3 --imu-dir $mesures @fichiers
```

Les [résultats, limites et gestes sur le Redmi](../../../docs/operations/handoffs/2026-12-16-codex-jade-presence-ar.md) distinguent la précision du banc de celle du téléphone.

## Deux lectures du prototype

| Lecture indépendante de la création | Épreuve | Ce que l’on cherche |
| --- | --- | --- |
| Direction artistique, face | Aligner les centres des iris et l’échelle de la tête du rendu avec le [portrait de référence](../../reports/Jade_portrait_frontal_mobile_develop_990dfbe.png). Regarder ensuite les deux images côte à côte à taille téléphone. | Proportions de la frange, écarts entre les yeux et longueur du menton cohérents. Iris lumineux, nez minuscule, ligne de bouche discrète. Silhouette des oreilles, dégradés, mèche du sommet et pointes blanches reconnaissables. |
| Direction artistique, volume | Faire orbiter la caméra, tête immobile, à −35°, de face, puis à +35°. Comparer les deux portraits avec la [planche approuvée](../../reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png). Observer ensuite les profils et le dos. | Le nez reste discret. La joue masque naturellement l’œil éloigné. Cheveux, oreilles et cou présentent leur volume. Relever les contours multiples, ouvertures et textures réfléchies ou étirées. La planche montre deux expressions différentes, aussi les lettres A/B se jugent en mouvement. |
| Rendu mobile, géométrie | Ouvrir le GLB seul, charger ses images intégrées, mesurer sa boîte au repos et cadrer le corps en entier. Compter les appels de dessin réellement observés et regarder les chevilles et le bas du vêtement. | Deux chaussures au niveau du plan de sol, échelle nominale 1,30 m héritée du POC à confirmer avec le propriétaire. Relever tout écart brut dû aux contours transparents ou au volume. Pas de ressource externe manquante. |
| Animation, transfert | Jouer les motions réelles par nom. Comparer repos, premier accent, maintien et retour avec les courbes d’origine. Pour chaque clip, le banc relève le plus grand déplacement par rapport à t=0 sur 16 intervalles et jusqu’à 64 sommets par mesh. | Un changement mesurable de la peau ou d’une pièce visible. Le test numérique attrape une armature animée dans le vide. L’observation des côtés, des intensités et de la composition exige les images du geste. Tester Enjouée A (clin), Curieuse A (relais d’oreilles), Surprise A/B et respiration. |
| Jeu en parole | Enchaîner parole faible et forte, silence interne, interruption puis retour au repos. Regarder les yeux, la bouche et les oreilles pendant une rotation de tête authentique. | Iris non écrasé, fermeture complète et réouverture lisse, lèvres jointes au silence, maintien des intentions selon la [conduite des vingt variantes](../../CONDUITE_20_VARIANTES.md). Rejouer avec les deux coiffures une fois livrées. |
| AR Lite sur le téléphone du propriétaire | Placer au sol sur texture identifiable, comparer les pieds à un repère physique. Rester fixe 30–60 s. Déplacer le téléphone de 2–10 cm, monter/descendre, tourner puis revenir. Masquer un instant, retrouver la scène. Essayer AR OFF et retour en pleine réponse. | Distinguer mouvement de caméra, placement monde et animation locale. Relever glissement et relocalisation, disponibilité du son et arrêt caméra/capteurs. Mesurer temps d’image médian et P95, durée de l’essai et chauffe sur cet appareil. La [procédure du POC](../../../docs/operations/handoffs/2026-12-10-chatgpt-jade-3d-ar-lite-poc.md) fixe le scénario de comparaison. |

Les rotations du banc testent l’apparence de Jade lorsqu’on tourne autour d’elle. Pour vérifier une rotation anatomique, utiliser une caméra immobile et faire tourner l’os de tête pendant le clip. Pour vérifier un ancrage, utiliser le téléphone avec le modèle posé. Ces trois épreuves ont des causes de mouvement et des critères différents.

Le GLB animé ajoute cinq captures à des instants tirés des clés r21. À 0,40 s sur `Playful_A`, l’œil droit anatomique est fermé alors que l’autre reste ouvert. À 0,48 s sur `Curious_A`, l’oreille droite est en action et la gauche au repos. À 1,28 s c’est l’oreille gauche qui porte le geste. Sur `Surprised_A` à 0,40 s les oreilles sont levées, sur `Surprised_B` à 0,47 s elles se replient légèrement. La [motion originale du clin](../../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/mobile/Jade_playful_A_clin.motion3.json) et la [motion du relais](../../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/mobile/Jade_curious_A_relais.motion3.json) fournissent les côtés et les temps attendus.

## Portée des outils AR

Le téléphone cible de la branche utilise l’AR Lite. L’exemple WebXR Hit Test illustre une autre méthode de placement, sur des appareils qui exposent les intersections de surfaces. Pour Android Scene Viewer, Google indique une animation lue, l’absence de morph targets dans son profil et une unité glTF d’un mètre. Ces contraintes s’appliquent à ce lecteur. Un éventuel fichier USDZ destiné à Quick Look sur iOS se contrôlerait à part sur iPhone ou iPad. [Exemple WebXR de placement sur une surface](https://immersive-web.github.io/webxr-samples/hit-test.html) · [Profil Android Scene Viewer](https://developers.google.com/ar/develop/scene-viewer) · [Galerie Apple Quick Look](https://developer.apple.com/quick-look-gallery/)

## Comparer les volumes au dessin de profil et de dos

Le banc Chromium produit aussi trois images orthographiques en pied sur fond transparent et quatre captures intermédiaires à 60°, 120°, 240° et 300°. Avec les paquets Python Pillow et NumPy, la commande suivante compare la [planche de travail](../art/jade-profil-dos.png) à l’alpha réellement rendu par Three.js. Le script produit une planche annotée et un JSON de mesures.

```powershell
python jade-modeling/3d/qa/mesure-silhouettes.py D:\Codex\tmp\jade-ar-qa-20261211\rendu D:\Codex\tmp\jade-ar-qa-20261211\rendu
```

Le masque garde les pixels d’alpha ≥ 128. Sur le dessin, un filtre médian 3 × 3 et la composante connexe traversant la taille ôtent les poussières isolées du détourage. Sur le GLB tous les pixels ainsi rendus participent à la mesure. Chaque vue est calée en hauteur du point visible le plus haut de la mèche au-dessous de la semelle. La translation horizontale aligne le milieu de l’emprise des chaussures entre 97 et 99 % de cette hauteur. La largeur et la position médianes de l’enveloppe extérieure sont relevées ligne par ligne sur quatre bandes. Mesurées depuis le sommet, elles couvrent 10–18 % de la hauteur pour le crâne avec les cheveux et les oreilles, 33–38 % pour le torse habillé, 52–60 % pour la jupe et 88–93 % pour les chevilles. La position des bras ou des mèches peut contribuer aux largeurs. Les deux chevilles contribuent à la mesure de dos.

Le second profil utilise le miroir du seul profil disponible sur le dessin. Les longueurs sont exprimées en pourcentage de la hauteur totale de chaque vue. Comparer les écarts en points de pourcentage puis observer la peinture sur les vues intermédiaires. Le tracé rouge sur le rendu restitue l’enveloppe du dessin au même sol et à la même hauteur.

Pour surveiller l’occultation de l’œil sur les profils stricts, le JSON indique aussi la largeur de la zone bleu saturé dans une fenêtre située sur l’avant du visage (`iris_blue_width`). Le seuil et la fenêtre sont identiques pour le GLB et le dessin. La mesure sert à retrouver une perte d’iris entre deux exports. Le fichier `iris.json` consigne les groupes de colonnes bleues de chaque portrait. Un contrôle visuel recherche les iris surnuméraires, puis vérifie la fermeture de l’œil dans les clips. L’inspection en gros plan vérifie que le bleu appartient bien à un seul œil en place et que ses contours, le nez et la joue restent lisibles.

## Comparer la commande 2D, le pont et les pixels du GLB

Utiliser le modèle mobile r21 du dépôt, un Core Cubism local et l’outil de rendu des ArtMeshes présent dans l’atelier 2D. Le dossier de sortie peut être placé sous `D:\Codex\tmp`. En plus de Pillow et NumPy, reprendre les dépendances de l’outil de rendu natif de l’atelier. L’option `--motion` choisit le pont de mouvement associé à la révision testée. Laisser le pont actuel piloter le premier modèle empêcherait de séparer les changements du rig et du transfert.

Pour reconstituer la référence sur Windows, extraire le code de l’ancien pont du commit `ef7f623` dans un dossier temporaire et faire matérialiser son objet Git LFS. Le SHA-256 du GLB à retenir est `3b231aab84801c4cd5d53f70ac2708f9b8b9f2d0aa4e72a8b2b5acb7e843725b`.

```powershell
$work = 'D:\Codex\tmp\jade-ar-comparaison'
$avant = Join-Path $work 'avant'
$apres = Join-Path $work 'apres'
New-Item -ItemType Directory -Force $avant | Out-Null
git archive --format=zip --output="$avant\pont.zip" ef7f623 jade-modeling/3d/motion
Expand-Archive -LiteralPath "$avant\pont.zip" -DestinationPath $avant -Force
python -c "import pathlib,subprocess,sys; p=subprocess.check_output(['git','show','ef7f623:jade-modeling/3d/model/jade.glb']); b=subprocess.check_output(['git','lfs','smudge'],input=p) if p.startswith(b'version https://git-lfs') else p; pathlib.Path(sys.argv[1]).write_bytes(b)" "$avant\jade.glb"
Get-FileHash -LiteralPath "$avant\jade.glb"
$atelier = 'D:\Codex\projects\Jade AI Streamer Project\tools'
$core = 'D:\SteamLibrary\steamapps\common\VTube Studio\VTube Studio_Data\Plugins\x86_64\Live2DCubismCore.dll'
$qa = 'jade-modeling/3d/qa'
python "$qa/jeu-parametres.py" "$avant\jade.glb" $avant --motion "$avant\jade-modeling\3d\motion" --native-tools $atelier --core $core
node "$qa/controle-glb.cjs" "$avant\epreuve.glb" "$avant\glb" $chromium "$avant\epreuve.json"
python "$qa/jeu-parametres.py" jade-modeling/3d/model/jade.glb $apres
node "$qa/controle-glb.cjs" "$apres\epreuve.glb" "$apres\glb" $chromium "$apres\epreuve.json"
python "$qa/mesure-parametres.py" $avant $apres "$apres\comparaison"
```

Le jeu comprend 26 états frontaux, dont un repos, les quatre directions extrêmes du regard, neuf couples d’ouverture et forme de bouche, les refus indépendants ou conjoints, la frange gauche et droite, la mèche du sommet, les pointes arrière et la pose de parole combinée. Les portraits du MOC3 sont rasterisés depuis ses ArtMeshes avec leurs textures et leur clipping. Une copie du GLB reçoit ces mêmes commandes dans un clip temporaire. Le test supplémentaire de parole tourne aussi la caméra de ±35°. Les six détails sous la conduite des clips sont capturés sur le GLB complet au même instant avec le détail actif puis désactivé. L’import du fichier livré se contrôle séparément avec la première commande de ce document, sans le clip de diagnostic.

Le fichier `mesures-parametres.json` rapporte un écart visible lorsqu’au moins un canal RGB diffère de plus de huit valeurs sur 255. Pour le regard, il calcule le déplacement du centre du bleu saturé et le rapporte à la distance entre les iris de l’image au repos. Pour la bouche, comparer chaque forme à une ouverture strictement identique. Pour l’identité visuelle, le script recale les deux centres des iris et mesure l’écart absolu moyen sur une fenêtre du visage et une fenêtre de frange. Les deux valeurs sont sensibles au cadrage, au rééchantillonnage et à la texture. La mesure de couture recherche, à cadrage constant, les lignes de la tempe et de la nuque où au moins douze pixels voisins ont un même saut vertical de luminance supérieur à 20. Les reflets peints peuvent aussi répondre au critère.
