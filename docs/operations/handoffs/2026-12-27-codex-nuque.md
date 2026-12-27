# REC-055 · Une nuque plus souple pour le carré long · 27 décembre 2026

## Échanges accessibles

- **Propriétaire** — Le carré lui paraît globalement réussi. Il voit encore un bloc plus fixe à l’arrière que sur l’avant.
- **Assistant** — Isole le dessin de fond, mesure ses déplacements indépendamment des pointes, puis corrige le profil arrière. Compare les deux versions sur la même mise à jour de la tête. Conserve les réglages de l’avant, les expressions et les attaches de la barrette.
- **Couverture** — Suite du [lot précédent](2026-12-26-codex-carre.md). Synthèse par rôle des échanges disponibles. Heures non garanties, sorties brutes, images, traces et données personnelles exclues. Aucune validation sur téléphone déduite des essais de bureau.

## Résultat et reprise

Base Jade `9aec923`, Android 2.9.4 (33). [Atelier réutilisable et guide](https://github.com/goldaj/vtube-physics-lab/tree/6762aab91c88f0fc8687990bce339bdfda4a820f/tools/wardrobe/hair) sur le develop du Lab. Cible Web et Android 2.9.5 (34). Voir la [recette de compilation et de rendu](../../../jade-modeling/hair/README.md) et la [publication privée](../../../android/jade/README.md#publier-une-mise-à-jour-privée).

Le fond disposait de trois guides sur une surface de cinq colonnes principales. Les zones visibles sur les côtés réagissaient chacune presque d’un bloc. Le mouvement démarrait très bas. L’analyse suit la [séparation des volumes arrière](https://vtubermodel.wiki/live2d/hair/) et les [étages de la physique Cubism](https://docs.live2d.com/en/cubism-editor-manual/physical-operation-setting/). La pose de tête reste prioritaire.

- `BOB_BACK` reçoit sept guides et deux petites mèches en dessous du dessin. Les longueurs démarrent plus haut. La nuque reste plus amortie que les bords. Chaque triangle du volume est subdivisé en neuf. Les quatre bandes de raccord suivent les guides à l’emplacement physique des coutures. Aucun atlas supplémentaire.
- Un premier réglage faisait se croiser des triangles lors des accélérations fortes. Fréquences rapprochées et transitions élargies. Un tracé long formait une boucle avec les pointes des épaules. La version retenue se termine plus haut, sous chaque oreille.
- Les quatre autres panneaux compilés et leurs réponses restent identiques. Les lecteurs, le MOC, le projet Cubism et les textures sont inchangés. Le mouvement additionnel vit dans les lecteurs Jade. Charger seulement le MOC ne permet pas de le voir.

## Comparatif sur le même modèle

Passer `--hair-reference` à `hair-reel` avec le fichier compilé de la 2.9.4. Un seul modèle, une seule horloge, une seule mise à jour de pose pour chaque paire. Les maxima horizontaux se mesurent en pixels du modèle une fois le déplacement de la tête soustrait. Les trois points arrière appartiennent à la surface d’origine et excluent les brins libres.

| Mesure sur le film de 314 images | 2.9.4 | 2.9.5 |
|---|---:|---:|
| Bord gauche arrière | 14,7 | 45,5 |
| Milieu de la nuque | 9,7 | 24,9 |
| Bord droit arrière | 15,0 | 44,9 |
| Écart maximal bord–centre sur la même image | 6,7 | 24,2 |
| Pointe témoin de devant | 52,7 | 52,7 |

Le mouvement de repos varie légèrement à chaque lecture. Comparer les deux côtés d’un même film. Le plan de travail d’origine, les mesures et les fichiers de vérification restent en local.

## Vérification séparée

- Profil régénéré puis vérifié octet par octet. Sept cadences synthétiques de 15 à 240 images/s. Aucun triangle retourné, aucune dérive de racine. Parité Java et JavaScript sur 180 étapes et 1 637 850 coordonnées, écart maximal mesuré nul.
- Lecteur Web avec Core et modèle réels. 1 490 échantillons, 20 variantes, six gestes, quatre tenues, rotation de −30° à +30°, déplacement, secousse, reprise après pause, changement de coupe. Aucun retournement de triangle. Déformation longitudinale maximale des mèches libres de 4,61 %. Aucun recouvrement détecté du bleu des iris sur 15 poses en mouvement et 18 poses aux angles imposés.
- Android 13 sur émulateur isolé, sans compte ni micro. Rendu OpenGL, déplacements, secousse, six gestes et retour à la coupe classique. La sonde instrumentée vérifie aussi le format du fond. Le maximum horizontal des sommets d’origine échantillonnés pendant les manipulations atteint 83 pixels modèle. La mesure porte sur tout le fond, avec une autre horloge que le film.
- [REC-055](../../backlog/02-RECETTE.md#rec-055--coiffure-r21-en-conversation) reste à vérifier sur appareil, particulièrement la fluidité en conversation, les raccords sous les oreilles et le retour après un mouvement rapide en Accueil et en plein écran. L’émulateur logiciel ne mesure pas la cadence du téléphone. La proposition signée et son installation sont deux étapes distinctes.
