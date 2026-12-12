# Jade en AR · de la joue au coin de la bouche

## Ce que montre la capture

Dans le trois-quarts du propriétaire, deux traits bruns partent de la joue éloignée et se rejoignent près du sourire. Dans le dessin approuvé, la joue dessine une courbe continue et la bouche se lit à l'intérieur du visage. La capture a été reproduite avec le GLB de `f43079e` dans le moteur WebGL livré au salon, à 40° de rotation et 12° de plongée. Les traces proviennent du même matériau que le contour du menton. Un lancer de rayons et une capture de contrôle, avec seulement ce matériau retiré, situent leur origine dans le volume creusé autour de la bouche. [Dessin des deux trois-quarts](../../../jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png) · [Portrait de face](../../../jade-modeling/reports/Jade_portrait_frontal_mobile_develop_990dfbe.png)

![Joue de Jade dans la caméra signalée et dans une vue comparable au dessin](../../../jade-modeling/3d/qa/joue-trois-quarts.png)

## Construction et conduite artistique

Dans sa démonstration sur Launch, Bran Sculpts construit trois contours guides. Lors de la rotation, le bord apparent passe de la joue de face à celle du trois-quarts, puis découvre les lèvres de profil. L'étude illustrée de Canmom permet de lire séparément les arcs de la pommette, de la bouche et du menton. Pour Jade, ces repères ont servi à placer la joue éloignée devant le côté de la bouche et à juger la transition lorsque la caméra en fait le tour. [Démonstration de Bran Sculpts, section « Head »](https://80.lv/articles/make-3d-launch-from-dragon-ball-look-2d-in-blender) · [Étude dessinée du contour joue–mâchoire](https://canmom.art/animation/the-human-head-1#the-jawcheek-contour)

L'ancienne empreinte étroite des commissures est remplacée par une courbe continue sur chaque section de la peau. Le galbe augmente de part et d'autre des lèvres, à l'intérieur de la largeur du dessin de face. Le tracé au repos et les formes animées de la bouche sont recalés sur cette peau en profondeur, aux coordonnées frontales de leur dessin. Un premier essai faisait presque disparaître le sourire de profil. Un deuxième restituait la commissure et imprimait une cassure près du nez en rotation. Les deux trois-quarts, les profils et une pose de parole ont permis de départager les formes suivantes.

Les points épars sous la lèvre avaient une autre origine dans cette même zone. Deux rangées distantes de 0,08 unité de dessin, près de la rangée 958, s'inversaient quand le contour était décalé le long des normales. La coque d'encre s'appuie maintenant sur la rangée du dessin et omet l'échantillon régulier presque confondu. La peau garde ses sommets. [Construction du visage](../../../jade-modeling/3d/art/facial_volume.py) · [Placement des lèvres animées](../../../jade-modeling/3d/art/motion_rig.py)

## Captures et contrôles

![Têtes entières, deux profils en parole et rotation intermédiaire](../../../jade-modeling/3d/qa/joue-rotation.jpg)

Le banc utilise un cadre de 480 × 640. Les comparaisons entre deux GLB emploient la même caméra et le même instant d'animation. Pour se rapprocher de la perspective du dessin, un deuxième portrait est pris à 85 cm, à hauteur des yeux. Le rapport des largeurs visibles des deux iris fixe l'angle de comparaison à environ 25°. Les expressions du dessin et du modèle gardent leurs propres poses. La parole est échantillonnée à 300 ms de `Surprised_A` avec une ouverture demandée de 0,75.

| Mesure dans l'image, côtés + / − | Avant | Proposition |
| --- | ---: | ---: |
| Lignes de pixels avec un double contour au repos, à ±40° | 23 / 26 | 0 / 1 |
| Espace entre bord de joue et bouche en parole, à ±40° | 5 / 5,5 px | 6,5 / 7 px |
| Même espace en parole, à ±25° | 40 / 39 px | 42 / 41,5 px |
| Surface rose connexe de la bouche en parole, à ±90° | 87 / 84 px | 44 / 46 px |

Le long pli a disparu des deux côtés. Une rangée isolée garde un pixel d'encre séparé dans la vue opposée. Dans les deux gros plans, la série de points sous la bouche a disparu. À 25°, l'espace entre la commissure et la silhouette mesure environ 0,65 fois la largeur de l'iris proche, contre environ 0,83 à 0,90 dans le dessin à bouche ouverte. Les pixels des iris relevés de face et à ±40° sont identiques à ceux de la version des yeux.

Les trois relectures indépendantes par agents ont porté sur la ressemblance au dessin, les images du moteur mobile et le rig des lèvres. Les deux premières ont retenu cette version pour la continuité de la joue. La relecture du rig préférait la toute dernière variante pour la fermeture des lèvres au profil strict. Elle rapprochait cependant la commissure du bord en trois-quarts et rendait un petit tiret près du nez. La décision privilégie la vue signalée par le propriétaire. À 90°, la bouche ouverte reste un filet rose fin. La validation sur le Redmi Note 13 reste à faire par le propriétaire.

Sur le GLB livré, les 31 sections de joue contrôlées dans huit directions franchissent le bord visible sans se replier. Les 647 triangles d'encre testés sous la lèvre ont la bonne orientation. Les deux commissures suivent les poses de repos, de sourire, de moue, de « O » et les ouvertures progressives. Les 21 animations et leurs 265 pistes sont conservées. Les 30 paramètres du catalogue r21 sont raccordés. Le modèle a 211 610 triangles, 54 nœuds et sept textures. Le [GLB animé](../../../jade-modeling/3d/model/jade.glb) pèse 16 382 204 octets, SHA-256 `f169d39bd31a2f0f0a176de6bec360bbf916daca934c185c79c7b7daee1a2878`. La [source Blender](../../../jade-modeling/3d/model/jade.blend) porte l'empreinte `a8a55f53bd67544a1686171044661a302876d924d794826a3ac33269b8ccd622`.

## Reprise

Lors du premier parcours automatisé sur sol synthétique, une bordure de l'interface, séparée de Jade par 44 lignes vides, déplaçait la fenêtre de mesure du visage. Les photos du circuit montrent la face au départ et au retour, et les cheveux à 180°. Le banc repère désormais la bande de lignes contiguës qui contient le plus de pixels colorés avant d'y mesurer le visage. Sur les photos de ce parcours, la part de peau mesurée dans la tête vaut 18,1 % au départ, 0,36 % au dos et 17,9 % au retour. Les seuils de distinction face/dos sont conservés. [Parcours du salon](../../../tests/mobile_ar_lite_browser.cjs)

Pour refaire les planches, passer successivement chaque GLB hydraté via Git LFS, son dossier de sortie et un Chromium de recette au banc `controle-visage-ar.cjs`, une fois avec `contour` et une fois avec `dessin`. Le script `revue-contour-ar.py AVANT APRES SORTIE --dessin DESSIN_AVANT DESSIN_APRES` vérifie les caméras et les empreintes des modèles, puis assemble les images. Pour contrôler le volume seul, lancer `python jade-modeling/3d/qa/mesure-machoire.py --check-cheeks jade-modeling/3d/model/jade.glb`. Ce test de l'atelier inspecte les triangles de peau autour de la bouche et l'orientation de l'encre sous la lèvre. [Banc du salon](../../../jade-modeling/3d/qa/controle-visage-ar.cjs) · [Planches](../../../jade-modeling/3d/qa/revue-contour-ar.py) · [Test géométrique](../../../jade-modeling/3d/qa/mesure-machoire.py)

## Échanges accessibles

- **Propriétaire.** Juge les yeux meilleurs et suffisants pour le moment. Montre le trois-quarts qui le gêne et demande une forme de visage plus naturelle, fidèle à Jade en 2D et au niveau d'exigence d'un travail professionnel.
- **Assistant.** Isole la courbe entre la joue et le coin de la bouche, étudie les tutoriels et confronte plusieurs sculptures aux dessins, aux vues tournantes et à la parole. Soumet cette zone à la validation du propriétaire sur son téléphone avant de passer au point suivant.

Synthèse des échanges disponibles pour cette passe, sans horaire individuel. La capture privée du téléphone est remplacée sur la branche publique par le rendu reproductible du modèle.
