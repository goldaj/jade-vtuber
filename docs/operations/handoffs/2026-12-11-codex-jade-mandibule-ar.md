# Jade en AR · contour du bas du visage

## Demande et références

Le gros plan envoyé depuis le téléphone montre un visage qui se rétrécit très vite sous les joues. Le propriétaire demande une seule correction à la fois et garde la décision artistique avant la suivante. Le point travaillé ici est le passage des joues au menton en perspective. Le [portrait frontal](../../../jade-modeling/reports/Jade_portrait_frontal_mobile_develop_990dfbe.png) fixe l'identité, et la [planche approuvée](../../../jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png) donne les deux trois-quarts. Les images du salon pour la revue utilisent un fond uni. La photo privée reste hors du dépôt.

## Construction et lecture du volume

Sur la peau de la version de départ, la largeur en projection orthographique diffère de la peinture Live2D de moins de deux pixels du dessin aux neuf hauteurs mesurées. En perspective rapprochée, les côtés de la mâchoire reculent par rapport au menton et sa pointe domine le contour. Élargir simplement les joues a créé deux décrochements en plongée et une saillie devant la bouche en trois-quarts. Cette première sculpture a été écartée.

Bran Sculpts construit la tête à l'aide de trois courbes, pour le contour frontal, la joue qui se révèle au trois-quarts et la silhouette de profil. L'étude de Canmom montre comment isoler la ligne de la joue jusqu'au petit relief du menton et la relire dans une vue plus oblique. Pour Jade, chaque section horizontale de la peau a gardé ses coordonnées de peinture. La reprise porte sur la profondeur entre le bord des lèvres et l'arrière de la mâchoire, puis sur l'arrondi du dessous du menton. Le contour d'encre est recalculé sur cette surface. [Étude de Bran Sculpts](https://80.lv/articles/make-3d-launch-from-dragon-ball-look-2d-in-blender) · [Étude du contour de joue en animation](https://canmom.art/animation/the-human-head-1#the-jawcheek-contour)

## Résultat proposé

![Ancienne et nouvelle mandibules, même point de vue en plongée](../../../jade-modeling/3d/qa/visage-plongee.jpg)

Le menton remonte de 2,52 mm et son dessous revient progressivement vers le cou. Les largeurs orthographiques au niveau des lèvres et des joues gardent les repères du dessin. Une autre sculpture élargissait davantage la mâchoire basse. Deux relecteurs sur trois ont préféré la courbe de la version retenue à la transition plus marquée de cette variante en plongée.

Les valeurs ci-dessous donnent la largeur visible de la mâchoire divisée par la distance entre les iris. La hauteur de la coupe est une fraction de la distance projetée entre le centre des iris et le menton. Les repères sont relevés à l'image, avec une incertitude de quelques pixels.

| Vue | Hauteur de coupe | Avant | Proposition | Dessin frontal |
| --- | ---: | ---: | ---: | ---: |
| Face en perspective | 55 % | 1,10 | 1,21 | 1,35 |
| Face en perspective | 75 % | 0,68 | 0,82 | 0,98 |
| Plongée de 12° | 55 % | 1,01 | 1,15 | — |
| Plongée de 12° | 75 % | 0,60 | 0,72 | — |

Le bas du visage apparaît encore plus étroit que le dessin dans ce gros plan de face. Une légère inflexion subsiste entre la joue et le menton en plongée. Les deux profils montrent encore une courte portion droite sous le menton. Le comparatif emploie la même pose, la même distance sur la même orbite, le moteur AR du salon et le même cadrage pour chaque paire. Les 13 vues comprennent la plongée à 30°, la contre-plongée, le dos et une surprise à 0,30 s. La distance et l'angle exacts de la photo du propriétaire sont inconnus. [Planche des angles et du geste](../../../jade-modeling/3d/qa/visage-angles.jpg)

## Revue et reprise technique

| Regard indépendant | Vérification |
| --- | --- |
| Dessin et silhouette | Lecture du dessin de face et des deux trois-quarts, coupe du GLB, examen des profils et du contour sur la plongée. L'arrondi reste lisible de dessous. |
| Rendu mobile | Comparatif du GLB livré dans le moteur du salon, images à caméra identique. Les pixels des yeux et du front en vue frontale, ainsi que l'image entière du dos, coïncident avec la version précédente. |
| Rig et mouvement | Les 27 autres maillages, les images, les matrices du squelette et les 265 canaux des 21 animations correspondent à ceux de la version de départ. Le bord supérieur du cou reste sous la tête sur les 107 poses échantillonnées. Les lèvres gardent leur visibilité lors de l'ouverture. |

Le [générateur de la tête](../../../jade-modeling/3d/art/facial_volume.py) donne la forme à la peau puis construit le trait sur ses normales. Les UV de peinture, la topologie, les 214 210 triangles et les 16 479 544 octets du GLB sont conservés. Le modèle animé de cette proposition porte le SHA-256 `13601e877b5a04c037663c54c649852013dc3bc4ce9068a2caca941b53393fe6`. La [source Blender](../../../jade-modeling/3d/model/jade.blend) porte le SHA-256 `cbf32c15fa051d2ffd27465866e6f37a2c53d6681c8b712ee9aca78a4ed4249a`.

Pour refaire les contrôles, utiliser les deux GLB hydratés par Git LFS, celui de `4385dde7` et le [modèle proposé](../../../jade-modeling/3d/model/jade.glb). Le [banc de coupe](../../../jade-modeling/3d/qa/mesure-machoire.py) accepte leurs chemins en arguments. Le [banc AR](../../../jade-modeling/3d/qa/controle-visage-ar.cjs) prend le GLB, un répertoire de captures et le chemin de Chromium. Les dépendances de Playwright figurent dans la [recette d'atelier](../../../jade-modeling/3d/qa/RECETTE.md). Fournir ensuite les deux répertoires et un dossier de sortie au [script des planches](../../../jade-modeling/3d/qa/planche-visage-ar.py). Il vérifie que les deux séries emploient les mêmes caméras et le même moteur.

## Échanges accessibles

- **Propriétaire.** Fournit une capture du salon AR, demande une étude des défauts de perspective et de forme, des tutoriels, une revue par plusieurs spécialités et sa validation après chaque point.
- **Assistant.** Identifie un écart entre le dessin de la frange et son contour maillé. Aucune retouche de cette zone n'a été appliquée.
- **Propriétaire.** Précise que c'est la forme du visage sur sa photo qui l'inquiète.
- **Assistant.** Donne la priorité au contour joues–mâchoire–menton. Compare la sculpture au dessin et au rendu mobile sous plusieurs angles.

Synthèse des échanges disponibles sur ce lot, sans horaire individuel. La décision artistique du propriétaire reste attendue.
