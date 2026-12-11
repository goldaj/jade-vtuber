# Transfert des mouvements r21 sur Jade 3D

Le GLB du [visualiseur](../viewer) contient le repos debout de 36 secondes et les vingt accents A/B du [manifeste mobile](../../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json). Les noms sont `Idle`, `Curious_A`, `Curious_B`, etc. Les anciens exports portant un nom voisin sont encore présents dans le dépôt. Utiliser le champ `File` du manifeste mobile pour choisir une motion. [Conduite artistique](../../CONDUITE_20_VARIANTES.md)

## Rejouer la cuisson

Depuis la racine du dépôt, après l’export Blender de la source au repos, Python 3.10+ suffit. Les deux chemins du GLB sont distincts. La commande de contrôle ouvre le fichier animé en sortie et recalcule les positions depuis ses pistes binaires.

```powershell
python jade-modeling/3d/motion/bake.py D:/Codex/tmp/jade-ar-neutral/jade-neutral.glb jade-modeling/3d/model/jade.glb
python jade-modeling/3d/motion/check_bake.py jade-modeling/3d/model/jade.glb
```

Le programme échantillonne chaque courbe à la fréquence de sa motion, 30 Hz pour le repos et 60 Hz pour les accents actuels. Il ajoute l’instant final exact, y compris si la durée tombe entre deux images. Les cubiques du catalogue ont des poignées temporelles à un et deux tiers de l’intervalle. `Curve` vérifie cette propriété avant d’interpoler. Elle accepte également les segments linéaires. Si un futur fichier introduit une cubique libre, il faudra inverser sa courbe temporelle ou confier l’évaluation au SDK. Les canaux glTF de rotation portent des quaternions XYZW unitaires. Les canaux `weights` portent un poids par cible du maillage à chaque image. [Évaluation des courbes par Live2D](https://docs.live2d.com/en/cubism-sdk-manual/reproducibility-motion3-json/) · [Tutoriel d’animation glTF de Khronos](https://github.khronos.org/glTF-Tutorials/gltfTutorial/gltfTutorial_007_Animations.html)

Chaque clip inscrit dans `extras` le fichier source, son SHA-256, sa durée, sa cadence, sa demande de boucle et ses paramètres transférés et manquants. Le lecteur décide du bouclage. Les fondus entre différentes motions, la tenue pendant la réplique et la bouche pilotée par la voix dépendent de l’état du lecteur mobile. [Gestion des entrées, sorties et boucles dans Cubism](https://docs.live2d.com/en/cubism-sdk-manual/motion/)

## Correspondances mesurées

Les signes ci-dessous sont définis dans le repère du modèle glTF au repos. Jade regarde vers +Z, +Y monte et +X va vers sa gauche anatomique, à droite de l’image frontale. Un angle positif autour de +Z tourne dans le sens antihoraire à l’écran. Chaque rotation est transposée dans le repère local du parent. L’inclinaison d’un os dans Blender ne change donc pas son sens à l’écran.

| Entrée de Jade | Relevé sur la 2D | Application dans le rig 3D |
| --- | --- | --- |
| `ParamAngleZ`, `ParamJadeIdleLean` | Le visage tourne de −15° à +30 pour AngleZ et de −8° à +1 pour IdleLean. Le torse reste immobile dans la seconde pose. | Gains −0,5 et −8° sur `head`. Le lacet et le tangage utilisent +Y et −X pour tourner vers la droite d’image et lever le menton. La profondeur de ces deux gestes reste à ajuster aux trois-quarts. |
| `ParamJadeEarFoldL/R` | À −1, la corde transversale de chaque oreille monte d’environ 15°. À +1, L descend de 28,1° et R de 26,4°. | Pentes différentes de part et d’autre du repos. Twitch ajoute environ 2,3°. Follow a une amplitude propre à chaque oreille. |
| Sourcil et paupière | À +1, le sourcil L monte de 15 px et sa corde pivote d’environ −10° pour le contrôle d’angle. Du côté R, le contrôle d’angle donne +7,8°. | Os `brow.L/R` séparés. Une ouverture d’œil de 1 à 0 entraîne le morph `blinkLeft/Right` de 0 à 1. La fermeture est indépendante du déplacement du sourcil. |
| Respiration et appuis | À +1, le visage monte de 8,22 px sous le souffle. Sous le changement d’appui, la tête avance latéralement de 137,5 px et les sommets proches de l’appui au sol restent fixes. | Environ 2,3 mm de montée thoracique et 38 mm de déplacement latéral du bassin à pleine entrée. La motion de repos utilise une partie de ces amplitudes. |
| Genoux et pieds | À +1 sur la détente d’une jambe, les sommets proches du genou se décalent vers l’intérieur de 38 px et descendent de 11 px. Le changement d’appui déplace les deux genoux à des amplitudes différentes. | Chaque chaîne hanche–genou–cheville vise sa nouvelle position de genou et la position initiale de cheville. Le pied conserve sa rotation. |

Ces relevés ont été faits avec le Core installé de VTube Studio, le MOC3 mobile `carre-long-fleuri-v50-1-5a6b9dac3f` référencé dans le manifeste et les sommets des dessins visibles. Pour reproduire la mesure, utiliser `CoreModel.drawables` du banc de rendu natif de l’atelier artistique local (`tools/render_jade_art_review.py`) ou adapter les appels du [banc de géométrie native du dépôt](../../tools/audit_jade_runtime_motion.py), comparer la pose par défaut à la pose avec un seul paramètre modifié et travailler en coordonnées d’image, Y vers le bas. Pour la rotation, prendre les mêmes indices de sommets extrêmes gauche et droit par rapport au repos. Pour les jambes, comparer la moyenne des sommets de `LEG_FOOT_*_CONTINUOUS` dans une bande de ±125 px autour du genou à Y=3 550 et de la cheville à Y=4 420. La conversion métrique utilise environ 4 652 px par 1,30 m. Ces valeurs règlent le prototype frontal. La mesure d’une corde sur un dessin déformé ne détermine pas tout le mouvement d’une oreille en volume.

## Premier résultat et reprise par Sol

Sur la première géométrie exportée, les 21 clips ont produit 174 pistes. Le repos transfère ses sept commandes. Sur les 30 identifiants distincts des courbes du catalogue, 21 avaient une cible. Enjouée A donne −3,56° sur la tête à 0,40 s, au moment du clin anatomique droit. Sur 1 081 instants du repos, l’écart maximal des chevilles au repos mondial est inférieur à 0,001 mm. Le contrôle porte sur les articulations. La silhouette, les semelles et les jonctions de peau nécessitent l’inspection du [banc visuel indépendant](../qa/RECETTE.md).

Les neuf axes encore visibles dans `extras.unmapped` sur ce premier export sont les deux axes de regard, la forme des lèvres, les deux paupières propres au refus, les deux franges centrales, la mèche du sommet et les pointes arrière. Neutre A transmet le mouvement des sourcils et attend encore le coup d’œil qui donne son sens au geste. Ajouter le détourage autonome des iris et les cibles de rig correspondantes, puis rejouer les mêmes clips. Les bras du squelette peuvent recevoir du mouvement. Les vingt accents actuels sont ceux du haut du buste et ne décrivent pas une chorégraphie complète des mains. [Inventaire des 52 paramètres natifs](../reference/r21-channels.json)

Pour le temps réel, `retarget.bind(gltf)` établit les liaisons et chaque `track.sample(valeurs)` produit une rotation locale, une translation locale ou le tableau des poids pour le nœud indiqué. Les entrées représentent toujours la pose courante complète. Un identifiant omis reprend sa valeur de repos. Par exemple, `ParamMouthOpenY=0.65` ouvre la cible `mouthOpen` à 65 % et un retour à zéro ferme la bouche.

Dans la PWA, prendre les valeurs après les corrections d’amplitude, de phrasé, de regard et de pose tenue de [avatar.js](../../../src/jade_runtime/mobile_web/avatar.js). La cuisson ci-dessus reproduit les accents contenus dans les fichiers. Le passage au lecteur 3D devra reprendre l’index A/B déjà choisi, le temps courant et les derniers paramètres composés, y compris lors d’une interruption. La sonorisation du tour continue sur le transport en cours. Contrôler la même réplique en 2D puis en 3D sur le téléphone. Comparer les temps du clin, de la relève des oreilles, de la fermeture des lèvres et du retour au repos. L’ancre au sol et l’orientation du téléphone appartiennent au placement de la scène, au-dessus du squelette.
