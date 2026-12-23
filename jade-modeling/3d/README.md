# Jade en trois dimensions · modèle de travail provisoire

Cet atelier conserve la version éditable de Jade 3D. Le lecteur d'atelier et le salon AR ouvrent le même GLB animé. Dans le salon, toucher le sol place Jade à l'endroit choisi. Marcher autour d'elle permet d'inspecter son visage, sa silhouette et les détails de dos. Les dessins de face et de trois-quarts approuvés restent les références artistiques. [Salon AR, fonctionnement et recette](../../docs/operations/handoffs/2026-12-11-codex-salon-ar-jade.md) · [Recherches et tutoriels](RECHERCHE.md) · [Reprise des volumes et des mouvements](../../docs/operations/handoffs/2026-12-11-codex-jade-3d-deuxieme-passe.md)

## Voir Jade

![Jade, du dessin de référence au modèle animé](qa/jade-portrait.png)

[Tour en portrait et en pied](qa/jade-rotation.webp) · [Avant et après](qa/jade-avant-apres.jpg) · [Deux trois-quarts](qa/jade-trois-quarts.jpg) · [Plongée et contre-plongée](qa/jade-angles.jpg) · [Expressions](qa/jade-expressions.jpg) · [Silhouette](qa/jade-en-pied.jpg) · [Détails](qa/jade-details.jpg) · [Cadrage mobile](qa/jade-mobile.jpg) · [Salon sur sol simulé](qa/jade-salon.png)

Cette version du 16 décembre rapproche la lecture en volume de la peinture de Jade r21. Le nez reste discret, les cils ferment sur le dessin d’origine et la bouche s’articule sur la joue. Les pointes, les étages du dos et l’intérieur des oreilles ont leurs propres surfaces. Le bas de la robe, les doigts et les souliers sont visibles sur tout le tour. La caméra fait le tour de Jade pendant qu’elle respire sur place. [Conception, tests et limites](../../docs/operations/handoffs/2026-12-16-codex-jade-portrait-ar.md)

La [finition de la robe](../../docs/operations/handoffs/2026-12-16-codex-jade-doublure.md) relie la doublure à la ceinture. La pièce intérieure et les deux jambes forment un seul maillage continu dans `lowerBody | paint`. Dans Blender, le groupe **Culotte** sélectionne le tissu. Les groupes de taille, de bords, de gousset et de marguerite isolent chaque détail. La jupe est indépendante.

Sous Windows, double-cliquer sur **[Ouvrir-Jade-3D.cmd](Ouvrir-Jade-3D.cmd)**. Au premier lancement sur un autre poste, installer Python, Node avec npm et récupérer les objets Git LFS. L’atelier ouvre un serveur sur la boucle locale. Fermer sa console à la fin de la revue.

1. Choisir **Comparer avec la 2D**. Commencer de face, puis choisir **Parole à gauche** ou **Sourire à droite**. Ces trois boutons placent le dessin et la sculpture tête entière à la même échelle. La tête s’oriente dans le repère du corps, sans tourner les pieds. La lecture se met en pause pour permettre l’examen de la pose.
2. Glisser sur le modèle, pincer ou utiliser la molette. Passer de **Portrait** à **En pied** ou choisir un cadrage de détail. Vérifier les profils et le dos avec les boutons d’angle.
3. Choisir une **Expression** puis activer **Parole simulée**. Mettre la lecture en pause pour tourner autour de la même pose. **Capture** enregistre un PNG du modèle sur fond transparent.

Pour une revue sur un autre PC sans serveur, on peut produire un seul fichier HTML avec le GLB, les trois dessins et le lecteur embarqués. Le consulter dans un navigateur compatible WebGL 2. La caméra et le micro restent inutilisés.

```powershell
git lfs pull --include="jade-modeling/3d/model/jade.glb,jade-modeling/reports/Jade_portrait_frontal_mobile_develop_990dfbe.png,jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png"
npm.cmd ci --prefix jade-modeling/3d/viewer --cache D:\Codex\caches\npm --ignore-scripts
npm.cmd run build:review --prefix jade-modeling/3d/viewer -- D:\Codex\tmp\Jade-3D-Atelier.html
```

### Jalons précédents

Ces images conservent le rendu de leur date pour suivre l’évolution du travail.

La [respiration sur place](qa/souffle.webp) compare deux cycles à vitesse réelle. Lors de cette étape, le tissu se soulève au-dessus de la ceinture. La tête accompagne légèrement les épaules. Le bassin, la jupe et les semelles restent au même endroit, y compris pendant une réplique. La [planche des trois angles](qa/souffle-angles.jpg) montre aussi la nouvelle ouverture des manches et la continuité du motif derrière les bras. [Construction, mesures et essai sur téléphone](../../docs/operations/handoffs/2026-12-15-codex-jade-respiration-ar.md)

La première retouche des cheveux porte sur les pointes entre les sourcils. Comparer les mèches de face et dans les deux trois-quarts, puis regarder leur retard pendant un mouvement de tête. [Dessin et avant/après](qa/frange-details.png) · [Frange en mouvement](qa/frange-parole.webp) · [Tête entière et profils](qa/frange-rotation.jpg) · [Construction et recette](../../docs/operations/handoffs/2026-12-11-codex-jade-frange-ar.md)

La [revue de la joue et du coin de la bouche](../../docs/operations/handoffs/2026-12-11-codex-jade-joue-ar.md) montre la nouvelle sculpture au repos et en parole. [Gros plan avant/après](qa/joue-trois-quarts.png) · [Dessin, têtes entières et profils](qa/joue-rotation.jpg)

La [revue des yeux au trois-quarts](../../docs/operations/handoffs/2026-12-11-codex-jade-yeux-ar.md) compare le dessin et l'orbite du modèle dans le moteur du téléphone, à caméra et pose identiques pour les vues 3D.

La [revue du visage en perspective](../../docs/operations/handoffs/2026-12-11-codex-jade-mandibule-ar.md) présente la correction de la mâchoire et du menton sur le modèle de travail. [Avant et après en plongée](qa/visage-plongee.jpg) · [Dessin de référence et vues complémentaires](qa/visage-angles.jpg)

Les [quatre captures du tour dans le salon AR](qa/salon-ar-tour.png) montrent le modèle de face, des deux profils et de dos. La [vue de l'accueil mobile](qa/salon-ar-accueil.png) situe le placement tactile et le microphone. Le sol est celui de la recette synthétique du téléphone.

Le [tour complet en six secondes](review/rotation.webp) montre le modèle au repos dans le lecteur. La [recette de sculpture du profil](qa/PASSE_3.md) compare cette version aux dessins et à la deuxième passe, en profil strict, tête tournée sur un buste fixe et en pied. Les [captures des mouvements du visage à la deuxième passe](qa/details-mouvements.jpg) documentent le transfert initial du MOC3 au GLB. [Passation à Sol](../../docs/operations/handoffs/2026-12-11-codex-jade-3d-profil.md)

## Sources

| Fichier | Usage |
| --- | --- |
| [jade.blend](model/jade.blend) | Source Blender avec armature, formes de visage et peinture embarquée. Travailler sur une copie pour conserver les retouches manuelles. |
| [jade.glb](model/jade.glb) | Modèle autonome avec texture, squelette et 21 clips. Le salon et le lecteur de l'atelier ouvrent ce fichier. |
| [Atlas principal](art/paint.png), [atlas des mouvements du visage](art/motion-paint.png) et [sections du modèle](art/profiles.json) | Entrées reproductibles du constructeur. Les valeurs de profondeur et les parties cachées sont définies dans [build_model.py](art/build_model.py). Le [rig de détail](art/motion_rig.py) projette les formes et les déplacements natifs sur le volume. |
| [Inventaire de référence](reference/r21-channels.json) | MOC mobile v60, 157 maillages et 62 paramètres. Les 21 animations utilisent 30 paramètres. Voir la [comparaison avec la v50.1](RECHERCHE.md#faire-passer-un-mouvement-du-r21-en-trois-dimensions). |
| [Transfert des mouvements](motion/README.md) | Correspondances et mesures sur Jade, conventions, génération des clips et différences entre le salon et un lecteur glTF générique. |
| [Recette](qa/RECETTE.md) | Réimport indépendant du GLB, poses comparées et protocole sur téléphone. |
| [Dessin de profil et de dos](art/jade-profil-dos.png) | Proposition dessinée avec ImageGen d'après les images de Jade. Guide pour la profondeur du crâne, la nuque, les oreilles, le tissu et les chaussures. |
| [Essais TripoSR](ai/README.md) et [comparaison illustrée](ai/etudes/comparaison-triposr.png) | Quatre reconstructions en local à partir de la face ou d'un trois-quarts. Deux maillages modifiables sont fournis, un corps en pied et un buste issu du trois-quarts. |
| [Résultats de la contre-épreuve](qa/RESULTATS.md) et [relecture Sol](qa/RELECTURE_SOL.md) | Preuves visuelles et techniques, avec la distinction entre jalon accepté et retouches restantes. |

## Reconstruire sans Cubism

Le calcul des volumes part des contours et de la peinture déjà préparés. Le script construit le modèle neutre dans Blender, puis cuit les mouvements référencés par le manifeste r21 dans le GLB. Les deux fichiers terminés sont déposés ensemble dans un nouveau dossier. Une retouche faite directement dans une copie du `.blend` se conserve comme source d'artiste. Une reconstruction procédurale repart de `art/`.

Depuis la racine du dépôt, après récupération des objets Git LFS, choisir un dossier neuf sur D:.

```powershell
git lfs pull --include="jade-modeling/3d/**"
$sortie = Join-Path 'D:\Codex\tmp' ('jade-3d-' + [guid]::NewGuid().ToString('N'))
.\jade-modeling\3d\rebuild.ps1 -OutputDirectory $sortie
python jade-modeling/3d/motion/check_bake.py (Join-Path $sortie 'jade.glb') --complete
npm.cmd ci --prefix jade-modeling/3d/viewer --cache D:\Codex\caches\npm --ignore-scripts
npm.cmd test --prefix jade-modeling/3d/viewer
node jade-modeling/3d/viewer/check-breath.js (Join-Path $sortie 'jade.glb') --drape 1
```

Le fichier de reconstruction utilise Blender portable **4.5.17 LTS** pour Windows x64, testé depuis `D:\Codex\tools\blender\blender-4.5.17-windows-x64\blender.exe`. Sur un autre poste, extraire le ZIP sur D: puis indiquer le chemin à `rebuild.ps1 -Blender`. Le SHA-256 officiel vérifié du ZIP est `282b9bfc14065d6341c0d70d83992f80bde09d99e0099bff260c94bbec93803d`. L'exporteur glTF est inclus. Le lecteur emploie Three.js 0.187.0, installé dans le dossier du lecteur. Les outils de QA sont décrits dans la recette. [Blender portable 4.5.17](https://download.blender.org/release/Blender4.5/blender-4.5.17-windows-x64.zip) · [Empreintes officielles](https://download.blender.org/release/Blender4.5/blender-4.5.17.sha256)

## Vérifier une nouvelle version mobile

Si `check_source.py` signale une modification, partir d’une copie de travail isolée. Avec Git LFS, récupérer le GLB et le MOC indiqué par `FileReferences.Moc` dans le [manifeste mobile](../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json). Définir `$coreJade` avec le chemin du Core Cubism local sous licence. Garder l’inventaire suivi comme témoin pendant la comparaison.

```powershell
$atelier = 'jade-modeling/3d'
$candidat = Join-Path $env:TEMP 'jade-r21-candidat.json'
python "$atelier/reference/inventory.py" --core $coreJade --output $candidat
git diff --no-index --ignore-space-at-eol -- "$atelier/reference/r21-channels.json" $candidat
```

Le code retour 1 de cette comparaison indique des différences. Examiner les bornes, le neutre, les usages des courbes et expressions et les branchements de physique. Vérifier aussi les couches du lecteur Web. Toute variation affectant un mouvement transféré exige de revoir sa calibration avant de valider la référence. [Exemple de contrôle v60](../../docs/operations/handoffs/2026-12-23-codex-inventaire-r21.md)

Une fois les écarts expliqués, reporter le candidat en UTF-8 avec fins de ligne LF et exécuter les deux contrôles sans modifier le modèle publié.

```powershell
python "$atelier/reference/check_source.py"
python "$atelier/motion/check_bake.py" "$atelier/model/jade.glb" --complete
```

## Reprendre depuis les sources 2D

L'option suivante sert lorsqu'une nouvelle version mobile modifie la peinture ou le rig. L'atelier local historique contient le rasteriseur `render_jade_art_review.py` et ses dépendances Python NumPy et Pillow. Le Core installé avec VTube Studio est utilisé en lecture. Les textures et le MOC doivent être hydratés via Git LFS. Le constructeur Blender utilise ensuite les atlas et les repères enregistrés dans `art/`. La peinture des tours de tête et de vêtement se régénère à partir de la planche de profil et de dos. [Extraction des plaques](art/bake_paint.py) · [Provenance du modèle mobile](../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/PROVENANCE.json)

```powershell
$coreJade = 'D:\SteamLibrary\steamapps\common\VTube Studio\VTube Studio_Data\Plugins\x86_64\Live2DCubismCore.dll'
git lfs pull --include="jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/mobile/**"
python jade-modeling/3d/art/bake_paint.py --tools 'D:\Codex\projects\Jade AI Streamer Project\tools' --core $coreJade
python jade-modeling/3d/art/bake_face.py --tools 'D:\Codex\projects\Jade AI Streamer Project\tools' --core $coreJade
python jade-modeling/3d/art/bake_turnaround.py
```

## Architecture

```text
MOC et dessins de Jade → atlas et contours → volumes + armature + formes → Blender
                                                             │
manifeste mobile → 20 accents + idle → transfert calibré → GLB animé
                                                             │
                                 lecteur d'atelier ←─────────┘
```

Le salon utilise la transformation de l’ancre comme parent du personnage. Le point de vue suit la caméra et le recadrage de la vidéo appariée. Le lecteur exécute la respiration dans le repère du corps. Le GLB embarque les pistes, les consignes des poses tenues et les détails de la bouche. [Composition des gestes et de la parole](viewer/ar-lite-animation.js) · [Projection de la caméra](viewer/projection.js) · [Architecture du salon AR Lite](../../docs/architecture/JADE_3D_AR_LITE.md)

| Pour modifier | Source à consulter |
| --- | --- |
| Mâchoire, regard, lèvres | [Relief du visage](art/facial_volume.py), [traits et reflets](art/portrait_ink.py), [déformations](art/motion_rig.py) |
| Cheveux et oreilles | [Guides](art/hair_sculpt.py), [étages du dos](art/hair_mantle.py), [sections](art/lock_sweep.py), [couleurs](art/lock_art.py), [ombre de contact](art/fringe_shade.py) |
| Manches, jupe, mains et souliers | [Buste](art/bodice.py), [ourlet et plis](art/skirt.py), [pose des membres](art/limb_sculpt.py), [doigts](art/hand_sculpt.py), [souliers](art/shoe_sculpt.py) |
| Doublure et coutures | [Retour de l’ourlet](art/skirt.py), [patron et galbe](art/briefs.py), [couture et plis](art/fabric_seam.py), [contrôle dans le lecteur](viewer/check-lining.js) |
| Accent et expression tenue | [Lecture des paramètres du salon](motion/mobile_face.py), [conversion des paramètres](motion/retarget.py), [cuisson des clips](motion/bake.py) |
| Trait à l’écran | [Contour et filtrage](viewer/painted-edges.js), [superposition du regard](viewer/portrait-brush.js), [lecteur](viewer/ar-lite-renderer.js) |

Les anciens scripts `bake_hair.py` et `bake_hair_views.py` expliquent les projections des premiers essais. La coiffure actuelle est construite et peinte depuis les guides à chaque reconstruction Blender. Pour livrer une modification du lecteur, exécuter `npm.cmd run build:ar --prefix jade-modeling/3d/viewer` et versionner aussi le module généré du salon. Pour remplacer le GLB, faire correspondre son SHA-256 dans `mobile_gateway.py` et `mobile_web/salon.html`.
