# Jade en trois dimensions · modèle de travail provisoire

Cet atelier conserve la version éditable de Jade 3D sur la branche `feat/jade-3d-ar-lite`. Le lecteur d'atelier et le salon AR ouvrent le même GLB animé. Dans le salon, toucher le sol place Jade à l'endroit choisi. Marcher autour d'elle permet d'inspecter son visage, sa silhouette et les détails de dos. Les dessins de face et de trois-quarts approuvés restent les références artistiques. [Salon AR, fonctionnement et recette](../../docs/operations/handoffs/2026-12-11-codex-salon-ar-jade.md) · [Recherches et tutoriels](RECHERCHE.md) · [Reprise des volumes et des mouvements](../../docs/operations/handoffs/2026-12-11-codex-jade-3d-deuxieme-passe.md)

## Voir Jade

La [respiration sur place](qa/souffle.webp) compare deux cycles à vitesse réelle. Dans le nouveau modèle, le tissu se soulève au-dessus de la ceinture. La tête accompagne légèrement les épaules. Le bassin, la jupe et les semelles restent au même endroit, y compris pendant une réplique. La [planche des trois angles](qa/souffle-angles.jpg) montre aussi la nouvelle ouverture des manches et la continuité du motif derrière les bras. [Construction, mesures et essai sur téléphone](../../docs/operations/handoffs/2026-12-15-codex-jade-respiration-ar.md)

La première retouche des cheveux porte sur les pointes entre les sourcils. Comparer les mèches de face et dans les deux trois-quarts, puis regarder leur retard pendant un mouvement de tête. [Dessin et avant/après](qa/frange-details.png) · [Frange en mouvement](qa/frange-parole.webp) · [Tête entière et profils](qa/frange-rotation.jpg) · [Construction et recette](../../docs/operations/handoffs/2026-12-11-codex-jade-frange-ar.md)

La [revue de la joue et du coin de la bouche](../../docs/operations/handoffs/2026-12-11-codex-jade-joue-ar.md) montre la nouvelle sculpture au repos et en parole. [Gros plan avant/après](qa/joue-trois-quarts.png) · [Dessin, têtes entières et profils](qa/joue-rotation.jpg)

La [revue des yeux au trois-quarts](../../docs/operations/handoffs/2026-12-11-codex-jade-yeux-ar.md) compare le dessin et l'orbite du modèle dans le moteur du téléphone, à caméra et pose identiques pour les vues 3D.

La [revue du visage en perspective](../../docs/operations/handoffs/2026-12-11-codex-jade-mandibule-ar.md) présente la correction de la mâchoire et du menton sur le modèle de travail. [Avant et après en plongée](qa/visage-plongee.jpg) · [Dessin de référence et vues complémentaires](qa/visage-angles.jpg)

Les [quatre captures du tour dans le salon AR](qa/salon-ar-tour.png) montrent le modèle de face, des deux profils et de dos. La [vue de l'accueil mobile](qa/salon-ar-accueil.png) situe le placement tactile et le microphone. Le sol est celui de la recette synthétique du téléphone.

Le [tour complet en six secondes](review/rotation.webp) montre le modèle au repos dans le lecteur. La [recette de sculpture du profil](qa/PASSE_3.md) compare la version actuelle aux dessins et à la passe précédente, en profil strict, tête tournée sur un buste fixe et en pied. Les [captures des mouvements du visage à la deuxième passe](qa/details-mouvements.jpg) documentent le transfert initial du MOC3 au GLB. [Passation à Sol](../../docs/operations/handoffs/2026-12-11-codex-jade-3d-profil.md)

Sous Windows, double-cliquer sur **[Ouvrir-Jade-3D.cmd](Ouvrir-Jade-3D.cmd)**. La fenêtre ouvre un lecteur local dans le navigateur. Glisser pour tourner autour de Jade, choisir **Visage** pour examiner ses traits et sélectionner par exemple **Playful_A** ou **Curious_A** dans **Mouvement**. **Repos** rend la pose neutre. **Idle** joue la boucle respirée. Fermer la console de l'atelier pour arrêter le serveur. Le premier lancement sur un autre poste nécessite Python, Node/npm et l'installation de la dépendance indiquée dans le fichier de verrouillage.

| Fichier | Usage |
| --- | --- |
| [jade.blend](model/jade.blend) | Source Blender avec armature, formes de visage et peinture embarquée. Travailler sur une copie pour conserver les retouches manuelles. |
| [jade.glb](model/jade.glb) | Modèle autonome avec texture, squelette et 21 clips. Le lecteur de l'atelier ouvre ce fichier. |
| [Atlas principal](art/paint.png), [atlas des mouvements du visage](art/motion-paint.png) et [sections du modèle](art/profiles.json) | Entrées reproductibles du constructeur. Les valeurs de profondeur et les parties cachées sont définies dans [build_model.py](art/build_model.py). Le [rig de détail](art/motion_rig.py) projette les formes et les déplacements natifs sur le volume. |
| [Inventaire de référence](reference/r21-channels.json) | Les 52 paramètres du MOC mobile v50.1, leurs valeurs natives et leurs emplois dans les fichiers de mouvements, d'expressions et de physique. |
| [Transfert des mouvements](motion/README.md) | Correspondances et mesures sur Jade, conventions, génération des clips et limites du premier rig. |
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
python jade-modeling/3d/motion/check_bake.py (Join-Path $sortie 'jade.glb')
npm.cmd ci --prefix jade-modeling/3d/viewer --cache D:\Codex\caches\npm --ignore-scripts
npm.cmd test --prefix jade-modeling/3d/viewer
```

Le fichier de reconstruction utilise Blender portable **4.5.17 LTS** pour Windows x64, testé depuis `D:\Codex\tools\blender\blender-4.5.17-windows-x64\blender.exe`. Sur un autre poste, extraire le ZIP sur D: puis indiquer le chemin à `rebuild.ps1 -Blender`. Le SHA-256 officiel vérifié du ZIP est `282b9bfc14065d6341c0d70d83992f80bde09d99e0099bff260c94bbec93803d`. L'exporteur glTF est inclus. Le lecteur emploie Three.js 0.187.0, installé dans le dossier du lecteur. Les outils de QA sont décrits dans la recette. [Blender portable 4.5.17](https://download.blender.org/release/Blender4.5/blender-4.5.17-windows-x64.zip) · [Empreintes officielles](https://download.blender.org/release/Blender4.5/blender-4.5.17.sha256)

## Reprendre depuis les sources 2D

L'option suivante sert lorsqu'une nouvelle version mobile modifie la peinture ou le rig. L'atelier local historique contient le rasteriseur `render_jade_art_review.py` et ses dépendances Python NumPy et Pillow. Le Core installé avec VTube Studio est utilisé en lecture. Les textures et le MOC doivent être hydratés via Git LFS. Le constructeur Blender utilise ensuite les atlas et les repères enregistrés dans `art/`. La peinture des tours de tête et de vêtement se régénère à partir de la planche de profil et de dos. [Extraction des plaques](art/bake_paint.py) · [Provenance du modèle mobile](../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/PROVENANCE.json)

```powershell
$coreJade = 'D:\SteamLibrary\steamapps\common\VTube Studio\VTube Studio_Data\Plugins\x86_64\Live2DCubismCore.dll'
git lfs pull --include="jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/mobile/**"
python jade-modeling/3d/reference/inventory.py --core $coreJade
python jade-modeling/3d/art/bake_paint.py --tools 'D:\Codex\projects\Jade AI Streamer Project\tools' --core $coreJade
python jade-modeling/3d/art/bake_face.py --tools 'D:\Codex\projects\Jade AI Streamer Project\tools' --core $coreJade
python jade-modeling/3d/art/bake_turnaround.py
python jade-modeling/3d/art/bake_hair.py
python jade-modeling/3d/art/bake_hair_views.py
```

## Architecture

```text
MOC et dessins de Jade → atlas et contours → volumes + armature + formes → Blender
                                                             │
manifeste mobile → 20 accents + idle → transfert calibré → GLB animé
                                                             │
                                 lecteur d'atelier ←─────────┘
```

Dans le futur salon, la transformation de l'ancre sert de parent au personnage. L'animation s'exécute dans le repère du corps. Le point de vue suit la pose et le recadrage de l'image caméra appariée. Le passage entre la pose complète pendant la parole et les os/formes 3D est le prochain raccord d'exécution. [Projection de la caméra dans le lecteur WebGL](viewer/projection.js) · [Architecture du salon AR Lite](../../docs/architecture/JADE_3D_AR_LITE.md)
