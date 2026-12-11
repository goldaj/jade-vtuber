# Revue indépendante du modèle AR · 11 décembre 2026

## Troisième passe · profil et coiffure du modèle actuel

La [recette illustrée de la troisième passe](PASSE_3.md) compare le profil, le visage de face, les deux rotations de tête sur un buste fixe et les volumes du modèle animé. Le GLB de cette passe, `fcb589a1`, a été reconstruit deux fois à l’identique.

## Deuxième passe

Le [rapport de la deuxième passe](PASSE_2.md) donne les résultats sur le GLB animé `a1fd0b33`, dont les 21 clips, les mesures du visage et les écarts de silhouette. Les planches reliées depuis ce rapport montrent cet export. Les sections suivantes retracent les jalons antérieurs.

## Premier jalon sur le modèle habillé et peint de tous côtés

**Jalon de modélisation accepté pour la poursuite en atelier.** La peinture suit la géométrie des deux flancs et du dos. Le tissu fleuri, le pli de taille et les chaussures restent lisibles lorsqu’on tourne autour du modèle. Le profil de la tête laisse voir la joue, le petit nez et un seul iris. Le front conserve les deux yeux du portrait. En tournant la caméra, le contrôle du bleu et la revue visuelle trouvent deux iris à 0°, ±35° et ±60°, un à ±90° et aucun à ±120°. Le clin et le relais d’oreilles restent lisibles au même instant que sur le MOC3. [Quatre mouvements comparés](controle-glb.jpg) · [Huit angles, tête immobile](angles.jpg)

Le GLB animé `3b231aab84801c4cd5d53f70ac2708f9b8b9f2d0aa4e72a8b2b5acb7e843725b` pèse 9 837 104 octets. L’import indépendant donne 0,385 m de large, 1,30013 m de haut et 0,314 m de profondeur, avec les semelles à 0 m à la précision du calcul. Les 21 clips correspondent au manifeste et déplacent des sommets. La dérive maximale des centres de chevilles sous ces échantillons est de 0,000061 mm. Khronos compte 144 608 triangles, 82 513 sommets, 52 primitives, une peau, trois matériaux et deux images intégrées. Le validateur rapporte 0 erreur et 26 avertissements `NODE_SKINNED_MESH_NON_ROOT`. Le rendu de face dans Three.js a dessiné 131 016 triangles en 46 appels sous ce cadrage. La recette mobile mesurera le coût réel de ce volume géométrique.

### Silhouettes mesurées

Les valeurs sont les largeurs extérieures médianes exprimées en pourcentage de la hauteur en pied. Les deux colonnes dessin se rapportent à la nouvelle planche du profil et du dos, qui reste une référence de travail. [Superposition des enveloppes et du sol](silhouettes.jpg) · [Mesure reproductible](RECETTE.md#comparer-les-volumes-au-dessin-de-profil-et-de-dos)

| Zone | Dessin profil | GLB +90° | GLB −90° | Dessin dos | GLB 180° |
| --- | ---: | ---: | ---: | ---: | ---: |
| Crâne avec oreilles et cheveux | 16,48 | 17,12 | 17,12 | 17,23 | 21,17 |
| Torse habillé | 9,32 | 9,31 | 9,31 | 18,14 | 19,22 |
| Jupe | 20,69 | 18,47 | 18,47 | 27,52 | 28,53 |
| Chevilles | 2,95 | 3,45 | 3,45 | 8,68 | 9,61 |

Le torse suit la profondeur du dessin à 0,01 point de hauteur. La jupe est encore plus étroite de profil d’environ 2,2 points, soit près de 2,9 cm à l’échelle de Jade. Le crâne avec les oreilles est plus large de dos de 3,94 points, soit environ 5,1 cm. Une partie de cette largeur provient de la silhouette frontale de référence. La largeur de bleu visible dans l’œil de profil vaut 0,60 % de la hauteur de chaque côté, pour 0,95 % sur le dessin.

**Réserves de finition.** Le raccord du cou et de l’épaule reste couvert pendant l’orbite. La peinture enroulée sur les mèches de nuque rétablit les variations du vert sur les côtés. De profil et en trois-quarts arrière, un bord clair du volume latéral apparaît encore par segments et quelques pointes présentent des bords crénelés. Les trois-quarts et le dos méritent une reprise locale de cette couture et des pointes de la coiffure. La parité faciale en parole, les deux coiffures et l’ancrage physique ont leur propre recette.

## Premier export animé avant la peinture des zones cachées

**Jalon de création accepté pour la face et le transfert des premiers mouvements.** La [comparaison avec le MOC3 aux mêmes instants](controle-glb.jpg) montre le clin complet du côté attendu, les yeux ouverts pendant le relais d’oreilles et la couleur des cheveux et de la peau. Les nouvelles sous-couches referment l’ouverture claire aux racines des oreilles. Des aplats verts s’y voient encore aux grandes amplitudes.

**La vue de côté demande une nouvelle passe artistique.** À ±35° le visage reste reconnaissable et le petit nez reste discret. Des pointes isolées et des bords de mèches crénelés apparaissent près de l’oreille éloignée. À 90°, la tranche des cheveux et celle de l’oreille se superposent devant la joue. La silhouette du nez et du menton devient difficile à lire. De dos, la nouvelle coiffure a des mèches distinctes et la tenue demande son dessin définitif. Comparer les prochains exports avec la planche de trois-quarts approuvée puis montrer les deux côtés au propriétaire.

| Contrôle sur `7fd46d8f4a1295978ac36861f08f8bd3f1ce1cf34aa4b119ead443d3798bda73` | Résultat |
| --- | --- |
| GLB animé reconstitué en dehors du dépôt depuis le neutre `4e9fbaa9` | 8 311 636 octets, une peau, une texture RGBA 2048², deux matériaux |
| Validation Khronos 2.0.0-dev.3.10 | 0 erreur. 22 avertissements `NODE_SKINNED_MESH_NON_ROOT` concernent le parent des objets skinnés. Les os sont bien appliqués dans le lecteur éprouvé. Pour un autre moteur, tester le placement du modèle par un parent de scène commun et les mêmes clips. 17 informations signalent des attributs potentiellement inutilisés. |
| Géométrie complète | 126 950 triangles, 73 433 sommets, 36 primitives. La mesure du portrait de face sous Three.js r187 est de 113 358 triangles et 32 appels de dessin. |
| Boîte englobante au repos | Largeur 0,385 m, hauteur 1,30013 m, profondeur 0,173 m. Minimum vertical à environ 0,00000003 m. |
| Manifest r21 comparé au GLB | 21 noms/durées vérifiés, tous les clips déplacent des sommets. La dérive horizontale et verticale combinée des centres de chevilles reste inférieure à 0,0001 mm sur 16 intervalles par clip. |

## Première incorporation du dessin de profil et de dos

Sur `9b6120d7`, la profondeur totale passe de 0,173 à 0,318 m. Sur le profil, la première forme donnait 11,56 % de hauteur pour le crâne, 5,86 % pour le torse, 10,66 % pour la jupe et 1,80 % pour les chevilles. Après modification, on mesure respectivement 15,92 %, 9,31 %, 18,47 % et 3,45 %. La [planche de travail](../art/jade-profil-dos.png) donne 16,48 %, 9,32 %, 20,69 % et 2,95 %. Les mesures des deux profils du modèle concordent à la précision du banc. Le dos de la jupe reprend les fleurs et les plis peints sur le dessin.

La contre-épreuve à 90° a révélé une occultation presque complète du visage et deux dessins blancs d’oreille superposés. On distinguait un filet de bleu à l’endroit attendu pour l’iris. À ±60° des fragments de mèches masquaient déjà la joue. La création a reçu le gros plan et la comparaison de silhouettes pour corriger les surfaces latérales et l’occiput.

La première tentative de réintroduire l’œil de côté (`f6377272`) dessinait quatre iris de face et trois en trois-quarts. Elle a été rejetée après revue des deux côtés et du front. L’export suivant (`1ad55fe9`) supprime ces doublons et rend le profil lisible. Dans les deux sens, le banc et le contrôle visuel retrouvent deux iris de face et jusqu’à 60°, un à 90° et aucun à 120°. La bande bleue de profil atteint 0,60 % de la hauteur contre 0,95 % sur la planche. La largeur crânienne passe à 16,97 % de la hauteur de profil. Les bandes claires du cou et de l’épaule, ainsi que l’ondulation du contour arrière, ont motivé une dernière passe ciblée.

## Première passe

Le GLB neutre `1ad3551f` a été réimporté dans Three.js r187 avec Chromium 149 et validé par Khronos 2.0.0-dev.3.10. Le premier modèle mesurait 1,300 m, avec ses chaussures au sol à la précision des flottants. L’atlas RGBA de 2048 × 2048 était intégré. Les 58 216 triangles et 33 primitives de l’asset complet sont les totaux du validateur. Le portrait affichait 44 624 triangles et 29 appels de dessin. Les compteurs de la vue dépendent du cadrage et du moteur.

**Revue artistique.** De face, les proportions des yeux bleus et de la frange, le petit nez, les oreilles et le motif fleuri permettaient de reconnaître Jade. La peinture s’assombrissait à l’import glTF. Les trois-quarts faisaient apparaître des bandes rectangulaires près des oreilles. Le profil révélait un intervalle entre la tête et la masse arrière des cheveux. Le revers de la tenue portait une couleur uniforme. La création a reçu les captures correspondantes et le diagnostic de multiplication de la texture par la couleur des sommets.

**Revue de l’animation.** Le banc a vérifié 21 noms et durées avec le manifeste 2D et observé un déplacement de sommets pour chaque clip, de 0,7 mm à 47,6 mm au maximum par clip sur cet échantillon. La dérive maximale des centres des chevilles en coordonnées monde était inférieure à 0,0001 mm sur 16 intervalles par clip. Des images du GLB ont été confrontées aux images du MOC3 de la branche, calculées aux mêmes instants avec le Core Cubism local à partir des segments Bézier des motions. Ces comparaisons portent sur le mouvement natif : les tenues de parole ajoutées par la PWA se jugeront après raccordement du lecteur 3D.

| Épreuve | Mesure indépendante dans Three.js |
| --- | --- |
| Enjouée A, 0,40 s | L’œil droit anatomique ferme et le gauche reste ouvert. Le roulis de tête mesure −3,56° pour une commande `ParamAngleZ` de +7,12 dans le clip. Un bord clair rectangulaire du clignement a été signalé. |
| Curieuse A, 0,48 s | Oreille droite à −25,90°, oreille gauche à 0°. |
| Curieuse A, 1,28 s | Oreille gauche à +20,03°, oreille droite à 0°. |
| Surprise A / B | À 0,40 s sur A, les oreilles se redressent (gauche +21,09°, droite −26,49°). À 0,47 s sur B elles se rabattent légèrement (gauche −8,46°, droite +9,30°). |

Les rotations sont les projections sur le plan frontal du déplacement local de l’os, exprimées dans le repère monde de sa pose de repos. Les résultats écartent la contribution du mouvement de ses parents.

## Contre-épreuve après correction de la peinture

Sur la reconstruction animée intermédiaire `7e969ab9`, le retrait de la modulation par la couleur des sommets a rétabli les teintes de face. Après alignement par les centres des deux iris, le RGB médian de la joue vaut (252, 234, 218) pour le GLB et (252, 233, 217) pour le portrait de référence. Le nez donne respectivement (253, 233, 219) et (253, 233, 218). Chaque mesure utilise une fenêtre carrée de côté voisin d’un dixième de la distance entre les iris. Ce contrôle local complète la comparaison visuelle de l’ensemble du portrait.

Les grandes plaques rectangulaires des premiers trois-quarts avaient disparu. Une ouverture à la racine de l’oreille restait visible au pic du relais de Curieuse et de Surprise. De profil, on voyait des tranches en pointillés dans les cheveux et les oreilles. Ces observations ont été renvoyées à la création avec deux images distinctes, une vue à 90° et une comparaison des motions avec le MOC3.

## AR Lite

Les deux tests Node de la branche passent pour la projection métrique, le placement, la perte/reprise sur sol synthétique et le cycle caméra/arrêt/refus. Ils utilisent le gabarit et les simulations du POC existant. Le test de présence physique avec ce modèle, le glissement perçu, l’éclairage réel, le débit d’images et la chauffe doivent encore être mesurés sur téléphone. [Procédure et commandes de reproduction](RECETTE.md)
