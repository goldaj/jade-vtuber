# Jade 3D · recette indépendante de la deuxième passe

**Le GLB animé du dépôt restitue les mouvements de regard, de bouche, de paupières et de frange éprouvés ici.** Dans le premier export, les mêmes commandes de regard, de forme de bouche, de refus et de frange ne changeaient aucun pixel au seuil du test. La fermeture simple de l’œil et l’ouverture de bouche existaient déjà. Les 21 animations du nouvel export déplacent la géométrie à la lecture. [MOC3 natif et GLB avant/après](details-mouvements.jpg) · [Six détails isolés dans les clips livrés](accents-des-clips.jpg)

Les contrôles portent sur le fichier du dépôt, SHA-256 `a1fd0b33073842729e208590ca34e6bc65799238aa08c632c3a0c4680cfd5533`. La comparaison antérieure utilise le GLB de `ef7f623` dont l’empreinte commence par `3b231aab`. Les épreuves faciales isolées ajoutent un clip de diagnostic à une copie de chacun des deux modèles, avec son pont de mouvement de la même révision. Les captures des six gestes sur cette copie sont identiques pixel pour pixel à celles du GLB livré pris directement. La ligne MOC3 provient du modèle mobile du dépôt et du Core Cubism local. [Protocole et reproductibilité](RECETTE.md)

## Visage et cheveux

Le recalage donne les mêmes positions et le même écartement aux deux centres des iris au repos. Sur le visage frontal, l’écart absolu moyen des canaux sRGB au rendu du MOC3 passe de **5,978 à 5,435 sur 255**. Sur la frange il passe de **5,181 à 4,447**. Cette moyenne inclut la peau claire et dépend des fenêtres choisies. Les bords de certaines mèches de la frange restent plus dentelés dans le GLB. [Face avant/après et raccords latéraux](face-et-coutures.jpg)

| Épreuve isolée | MOC3 natif | GLB livré |
| --- | --- | --- |
| Regard X +1, déplacements des deux iris de gauche à droite de l’image, en % de l’écart interoculaire | +6,77 et +9,43 | +6,13 et +9,57 |
| Regard X −1 | −9,54 et −7,30 | −9,79 et −7,05 |
| Regard Y +1, vers le haut de l’image | −1,93 et −1,96 | −1,93 et −2,32 |
| Regard Y −1 | +2,76 et +2,98 | +2,57 et +2,76 |
| Refus L puis R, bleu restant dans l’iris ciblé | 57,5 % et 58,4 % | 55,5 % et 56,2 %. L’autre iris reste stable. |
| Forme triste puis sourire, bouche à mi-ouverture, aire de pixels modifiés en unités d’écart interoculaire au carré | 0,0102 et 0,0108 | 0,0157 et 0,0149. Le GLB affecte davantage de pixels, de 54 % et 38 % respectivement. |
| Mêmes formes à pleine ouverture | 0,0272 et 0,0266 | 0,0271 et 0,0271, soit environ −0,4 % et +1,9 %. |
| Frange avant L puis R à +1, abscisse du centre des pixels modifiés, en écarts interoculaires | −0,220 et +0,094 | −0,218 et +0,093 |
| Mèche du sommet puis pointes arrière à +1, aire modifiée dans les mêmes unités | 0,4527 et 2,5884 | 0,4219 et 2,8030 |

La pose combinant rotation, mi-ouverture avec sourire, regard décalé, mouvement de frange et clin garde l’œil droit fermé et une pupille visible de l’autre côté. Le rendu mobile brut, le GLB avant et la nouvelle version montrent cette même pose avec des largeurs de bouche et des contours de cheveux différents. Les images du MOC3 en première ligne des quatre motions utilisent les courbes natives. Dans Surprise A, le GLB ajoute la bouche en O et les petits iris issus de la conduite du lecteur mobile. [Quatre instants comparés](controle-glb.jpg)

## Volume en pied et raccords

Les nombres donnent la largeur extérieure médiane en pourcentage de la hauteur normalisée de la mèche aux semelles. Le deuxième profil utilise le miroir du dessin. Les centroïdes et la largeur mesurée rendent compte de deux propriétés distinctes. Sur le modèle livré, après alignement par les chaussures, le centre du torse habillé s’écarte encore de la référence de 1,60 à 1,68 point de hauteur sur les profils. [Silhouettes en pied à hauteur égale](silhouettes.jpg) · [Huit orientations de la tête](angles.jpg)

| Zone | Dessin profil | Avant +90° / −90° | Livré +90° / −90° | Dessin dos | Avant dos | Livré dos |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Crâne avec cheveux et oreilles | 16,48 | 17,12 / 17,12 | 17,14 / 17,24 | 17,23 | 21,17 | 17,27 |
| Torse habillé | 9,32 | 9,31 / 9,31 | 9,17 / 9,19 | 18,14 | 19,22 | 19,22 |
| Jupe | 20,69 | 18,47 / 18,47 | 20,75 / 20,93 | 27,52 | 28,53 | 28,53 |
| Chevilles | 2,95 | 3,45 / 3,45 | 3,46 / 3,61 | 8,68 | 9,61 | 9,61 |

L’œil de profil garde une bande bleue de 0,90 % de hauteur, contre 0,60 % précédemment et 0,95 % sur le dessin. On distingue deux iris de face, à ±35° et à ±60°, un à ±90° et aucun à ±120°. Le petit nez et le menton se détachent en profil strict. L’indicateur de ruptures horizontales dans la peinture des cheveux passe de 19 à 3 lignes sur +90° et de 39 à 5 sur −90°. Il inclut aussi les véritables reflets du dessin. Sous chaque oreille, quelques sections de mèches forment encore des pointes anguleuses. Le flanc arrière présente une séparation de teinte entre deux masses de cheveux. La largeur du torse, de la jupe et des chevilles de dos dépasse encore le dessin d’environ un point de hauteur.

## Les 21 animations et leurs détails lisibles

Les noms et durées correspondent aux 21 fichiers du manifeste mobile. Les métadonnées des clips déclarent les 30 paramètres distincts utilisés dans les courbes des fichiers sources. Les 26 poses de diagnostic activent 12 commandes dans diverses combinaisons. Le tableau donne en **millimètres** le plus grand déplacement par rapport à la première image, observé parmi les sommets échantillonnés à 16 intervalles du clip. Une mèche, un vêtement ou le corps peuvent donner ce maximum. Les centres des chevilles en coordonnées monde dérivent au plus de 0,000061 mm. Idle atteint 41,27 mm.

| Intention | A | B | Intention | A | B |
| --- | ---: | ---: | --- | ---: | ---: |
| Curieuse | 39,27 | 29,38 | Rassurante | 32,06 | 12,78 |
| Neutre | 12,44 | 40,71 | Sérieuse | 13,55 | 40,71 |
| Enjouée | 39,14 | 13,05 | Triste | 31,51 | 40,71 |
| Excitée | 22,17 | 26,33 | Colère | 22,11 | 16,69 |
| Tendre | 44,98 | 11,28 | Surprise | 40,12 | 14,15 |

Les six détails suivants proviennent des clips du GLB. Pour attribuer chaque différence au détail annoncé, le banc affiche le même instant deux fois et annule uniquement les cibles nommées pour la première image. La mesure compte les pixels du portrait de 640 × 720 dont au moins un canal change de plus de 8 sur 255. [Planche des six détails](accents-des-clips.jpg)

| Geste et instant | Détail rétabli | Pixels modifiés |
| --- | --- | ---: |
| Enjouée A, 0,40 s | Clin droit complet | 1 645 |
| Triste B, 1,07 s | Petit reflet lacrymal cyan sous l’œil gauche, discret au cadrage en pied | 27 |
| Surprise A, 0,30 s | Iris réduits et bouche en O | 1 739 |
| Surprise B, 0,30 s | Iris réduits et trait de lèvres resserré | 1 658 |
| Sérieuse A, 0,43 s | Mèches centrales de la frange | 1 183 |
| Colère A, 0,43 s | Deux paupières de refus inclinées | 761 |

## Import et portée de la recette

Le GLB pèse 12 100 912 octets et mesure au repos 0,3861 × 1,3003 × 0,3263 m dans l’ordre largeur, hauteur, profondeur. Le minimum vertical vaut 0,00000003 m. Khronos compte 170 334 triangles, 98 084 sommets, 61 primitives, une peau, quatre matériaux et trois images intégrées. Le validateur 2.0.0-dev.3.10 relève zéro erreur et 32 avertissements `NODE_SKINNED_MESH_NON_ROOT` sur les parents d’objets skinnés. Le portrait rendu par Three.js r187 dans Chromium 149 demande 55 appels de dessin et affiche 156 742 triangles.

Le banc vérifie une lecture locale, à instants connus, dans un moteur indépendant du lecteur de Jade. Le calage temporel de la parole en vraie conversation, la relance des gestes lors d’interruptions, le débit d’images, l’éclairage, l’occlusion de la pièce et le glissement lors d’un déplacement physique restent à mesurer sur les appareils visés.
