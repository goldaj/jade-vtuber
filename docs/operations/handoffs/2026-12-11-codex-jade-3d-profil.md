# Jade 3D · reprise du profil et de la coiffure

## Demande et références

Le propriétaire signale que la tête paraît aplatie et déformée de profil. Le point de départ est le GLB de `4520163` sur la branche `feat/jade-3d-ar-lite`. Le visage de face sur develop et la planche approuvée de trois-quarts guident les corrections. Le dessin de profil et de dos est une étude créée pour la 3D. Le second profil du comparatif utilise son miroir. [Portrait frontal](../../../jade-modeling/reports/Jade_portrait_frontal_mobile_develop_990dfbe.png) · [Trois-quarts approuvés](../../../jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png) · [Étude de profil et de dos](../../../jade-modeling/3d/art/jade-profil-dos.png)

## Construction et reprise par Sol

- **Visage.** Pour déplacer le front, la pommette, la pointe du nez ou le menton en profondeur, modifier les sections sagittales dans `facial_volume.py`. Chaque hauteur distingue le point le plus avancé, la tempe et la face postérieure. La largeur frontale vient du dessin natif. L’iris, les lèvres et les paupières se placent sur cette même surface. Une fine coque inversée, pondérée sur la tête, prolonge le trait de la joue en rotation. [Volume et mâchoire](../../../jade-modeling/3d/art/facial_volume.py) · [Peinture du visage et du cou](../../../jade-modeling/3d/art/bake_face.py)
- **Cheveux et oreilles.** Les sections de la calotte, des mèches temporales et des pavillons se règlent en coordonnées du dessin. Les maillages des mèches se terminent en pointe et emportent leur peinture quand la tête tourne. Pour une zone nouvellement découverte, corriger la surface, puis vérifier les pigments des trois vues. Les texels sans cheveux utilisables dans la référence reprennent la peinture longitudinale de la mèche. [Formes et attaches](../../../jade-modeling/3d/art/hair_sculpt.py) · [Peinture sur les volumes](../../../jade-modeling/3d/art/hair_projection.py)
- **Corps.** L’avant-bras et la main ont leur propre contour de profil. La sous-peinture du tissu reprend les fleurs et les plis autour de l’emplacement précédemment couvert par la main. Le pied garde son point d’appui. [Construction des mains, de l’ourlet et des chaussures](../../../jade-modeling/3d/art/body_finish.py)
- **Recette.** Comparer les deux profils stricts, la tête seule tournée sur le buste fixe, la face, puis une rotation complète sous éclairage uniforme. L’épreuve en argile révèle les raccords du volume que la peinture peut masquer. Terminer en réimportant le GLB animé et en vérifiant les clips contre le manifeste r21. [Protocole, mesures et images](../../../jade-modeling/3d/qa/PASSE_3.md)

Le panel de travail a croisé direction artistique, sculpture et peinture, développement et articulation avec 6.2 Sol. La recette a réimporté les fichiers sans utiliser la scène de création. Un second contrôle de Sol a examiné les formes sous éclairage rasant. Le lecteur de l’atelier permet l’inspection interactive de la version de travail publiée sur la branche AR. [Atelier](../../../jade-modeling/3d/README.md) · [PR de travail](https://github.com/goldaj/jade-vtuber/pull/77)

## Fichiers et vérification

Le GLB animé `fcb589a16b50fb5a2c55ecbb9f729fe26089fbfa451bbec91404e3115bdc0639` a été reproduit octet pour octet par le constructeur de l’atelier. L’empreinte de la source Blender publiée est `f025ba76455ba4b9af41716e3db07785dad87b0b8d3c3eaaa802b82e8e974962`. Les 30 paramètres animés sont couverts. Les 21 clips déforment le maillage lors de la lecture dans Three.js.

Un dernier essai a rapproché la mèche du bord externe des yeux de face. Il a fait apparaître un pli vert entre le sourcil et la frange en profil strict. Le fichier livré conserve l’ouverture latérale contrôlée. Pour poursuivre, traiter ensemble la courbure de la paupière et l’épaisseur de la mèche voisine et rejouer les vues frontales et latérales après chaque retouche.

## Échanges accessibles

- **Utilisateur, 11 décembre 2026.** Juge la qualité encore insuffisante et demande une nouvelle passe avec un panel d’experts. Précise « la tête a l’air aplatie déformée », puis « De Profil » et demande de faire attention aux formes.
- **Assistant, même date.** Compare les dessins et les rendus de la version publiée, reprend le front, l’orbite, les joues, la mâchoire et la coiffure. Vérifie les corrections en rotation et sur les animations. Les images et les limites observées sont consignées dans la recette liée ci-dessus.

Ce relevé synthétise les échanges visibles du lot. Les heures individuelles des messages ne sont pas disponibles.
