# Relecture Sol · rig et mouvement de Jade 3D

Contre-épreuve du 11 décembre 2026 sur la reconstruction animée `7e969ab9075ccbea582e2e050c42cd15b8e79e752ab899c8187fa42174e612a9`. Import dans Three.js r187 et Chromium 149 avec le [banc indépendant](controle-glb.cjs). Les 21 clips ont été lus et chaque nom et durée correspondent au manifeste mobile. Le validateur Khronos signale 0 erreur et 20 avertissements `NODE_SKINNED_MESH_NON_ROOT`. Avec un parent commun au squelette et aux maillages, lacet de 60° et translation de 0,32 m en X, 0,08 m en Y et −0,61 m en Z, les sommets de peau échantillonnés suivent la transformation attendue à 0,000021 mm près dans ce lecteur.

## Clin et bouche en cours de mouvement

Appliquer les valeurs directement aux `morphTargetInfluences` identifiés par `morphTargetDictionary`, avec les autres poids à zéro et l’armature au repos. Rendre à 0° et +35°. Mesurer le déplacement maximal dans les sommets déformés, par rapport au repos, parmi les sommets échantillonnés par le banc.

| Cible | 25 % | 50 % | 75 % | 100 % |
| --- | ---: | ---: | ---: | ---: |
| `blinkRight` | 10,07 mm | 20,14 mm | 30,21 mm | 40,28 mm |
| `mouthOpen` | 5,13 mm | 10,25 mm | 15,38 mm | 20,51 mm |

À 50 %, le clin droit déplace 56 sommets échantillonnés et l’ouverture de bouche 60 (seuil de 0,001 mm). Les activer ensemble en déplace 116, ce qui confirme leur indépendance dans cette pose. Le clin gauche isolé atteint 21,80 mm à 50 % et affecte le côté opposé. En vue de face, le clin droit masque l’iris sans l’aplatir et ferme l’œil en bout de course. Un rectangle de peau apparaît autour de la bouche dès 25 % et reste visible à 100 %. Le bord rectangulaire de la paupière signalé au premier contrôle se voit aussi à mi-course. La progression des sommets est régulière alors que le bord de la pièce reste perceptible.

## Premier ticket de reprise J3D-04

Remplacer le déploiement des rectangles visage par une géométrie découpée qui suit les lèvres et les bords de paupières. `face_detail` déplie la totalité des rectangles de projection aujourd’hui. Pour l’œil, conserver l’iris et vérifier trois formes intermédiaires avec la vraie paupière fermée en bout de course. Pour la bouche, articuler les contours supérieur et inférieur et la cavité sans déformer un rectangle de joue. Rejouer les poids 0/25/50/75/100 % de face et à ±35°, puis un clin unilatéral avec la bouche à 50 % pendant la rotation de tête. Valider le retour lisse dans les deux sens, la disparition des contours rectangulaires et de la peau décalée, les lèvres jointes à zéro et l’iris entièrement masqué du côté demandé à 100 %.

Le [relais technique](../../../docs/operations/handoffs/2026-12-11-codex-modele-jade-3d.md) permet de reproduire la cuisson et de travailler en atelier avant l’intégration. La suite rig doit contrôler séparément la composition parole–regard–paupière et les poses déjà cuites. La présence AR, l’alignement de la caméra en conditions réelles et la reprise voix/caméra restent à contrôler sur téléphone.

## Contre-épreuve sur l’export animé livré

Le GLB `3b231aab84801c4cd5d53f70ac2708f9b8b9f2d0aa4e72a8b2b5acb7e843725b` a été réimporté dans le même lecteur. Les 21 noms et durées correspondent au manifeste mobile. Khronos relève zéro erreur et 26 avertissements `NODE_SKINNED_MESH_NON_ROOT`. Avec la même transformation du parent commun, l’écart maximal des sommets échantillonnés reste de 0,000021 mm.

| Cible | 25 % | 50 % | 75 % | 100 % |
| --- | ---: | ---: | ---: | ---: |
| `blinkRight` | 10,05 mm | 20,11 mm | 30,16 mm | 40,21 mm |
| `mouthOpen` | 3,93 mm | 7,86 mm | 11,80 mm | 15,73 mm |

À 50 %, le déplacement touche à nouveau 56 sommets pour le clin droit, 60 pour la bouche et 116 pour les deux ensemble. Le clin gauche isolé atteint 20,36 mm à 50 %. L’ouverture maximale de la bouche diminue d’environ 23 % depuis la reconstruction précédente. La bouche reste fermée au repos et l’iris droit anatomique est masqué à 100 %.

Les contours rectangulaires relevés lors du premier passage disparaissent des plans contrôlés de face et à +35°, y compris au clin droit et à la bouche à 50 % simultanément. La faible ouverture laisse une fine ligne inférieure et les extrémités de la paupière restent visibles à mi-course. La composition de ces formes avec la rotation anatomique de la tête, le regard et le flux de parole reste à valider dans J3D-04/06. Cette épreuve a été effectuée dans Chromium sur ordinateur.
