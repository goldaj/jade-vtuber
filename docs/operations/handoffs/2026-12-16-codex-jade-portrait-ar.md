# Jade en volume à partir du dessin r21 · 16 décembre 2026

Sur `feat/jade-3d-ar-lite`, [PR 78](https://github.com/goldaj/jade-vtuber/pull/78) en brouillon vers `develop`. Modèle de travail provisoire. L’avis du propriétaire sur cette version et la recette physique sont ouverts.

[Atelier](../../../jade-modeling/3d/README.md) · [Blender](../../../jade-modeling/3d/model/jade.blend) · [GLB animé](../../../jade-modeling/3d/model/jade.glb) · [Tour complet](../../../jade-modeling/3d/qa/jade-rotation.webp) · [Avant et après](../../../jade-modeling/3d/qa/jade-avant-apres.jpg)

![Jade, portrait dessiné et caméra du lecteur](../../../jade-modeling/3d/qa/jade-portrait.png)

## Échanges accessibles

**Propriétaire.** Les demandes précédentes fixaient les repères de Jade, le nez très discret, le contrôle du menton et des yeux de profil, la fluidité des mèches, la place au sol et le replacement tactile. Il a autorisé la publication du modèle provisoire sur la branche AR. Après l’arrêt et la fusion de la première phase, il a demandé une reprise de la qualité du modèle et du repos respiré. AR Pet sert de référence technique. Jade reste sur place.

**Assistant.** La [première reprise](2026-12-15-codex-jade-respiration-ar.md) avait dissocié le souffle des gestes et redonné du volume au buste. Les vues rapprochées laissaient encore des écarts visibles avec le portrait, notamment la largeur aux oreilles, les mèches projetées et les volumes cachés derrière les bras.

**Propriétaire.** « on veut atteindre la qualité artistique du modele 2D. Ne t'arrête pas tant qu'on n'y est pas. »

**Assistant.** Les essais successifs ont été montrés dans le fil. La revue a porté sur le portrait r21, les têtes entières des deux côtés, les rotations, la silhouette en pied et la lecture animée. Le suivi sur téléphone et l’avis du propriétaire restent distincts des vérifications sur PC.

Cette entrée résume les messages accessibles et les décisions utiles du lot. Les dates sont celles des travaux. Les messages n’ont pas tous d’horodatage individuel disponible. Les versions intermédiaires, notes internes, données privées et sorties brutes sont exclues. [Index historique](../../history/conversations/INDEX.md)

## Lire la ressemblance

Le portrait de référence sur `develop` donne les proportions de face. Sur une fenêtre de mesure de 480 pixels de large, [le contrôle](../../../jade-modeling/3d/qa/mesure-portrait-ar.py) compare le dessin et la capture à focale longue. Il faut conserver l’échelle et le cadrage du test.

| Repère en pixels | Dessin | Avant, `1418dd2` | Après |
| --- | ---: | ---: | ---: |
| Écart des centres d’iris, gauche et droite de l’image | 0 et 0 | 2,47 et 2,54 | 0,10 et 0,06 |
| Largeur aux oreilles | 362,54 | 306,67 | 362,00 |
| Écart moyen du contour au sommet | 0 | 6,30 | 1,35 |
| Écart moyen aux oreilles | 0 | 26,86 | 2,65 |
| Écart moyen aux tempes | 0 | 14,62 | 3,41 |
| Écart moyen dans les longueurs | 0 | 6,67 | 4,29 |

Ces chiffres décrivent un portrait au repos. Regarder aussi [les deux trois-quarts](../../../jade-modeling/3d/qa/jade-trois-quarts.jpg), [la vue de près](../../../jade-modeling/3d/qa/jade-mobile.jpg), [les angles hauts et bas](../../../jade-modeling/3d/qa/jade-angles.jpg), [les expressions](../../../jade-modeling/3d/qa/jade-expressions.jpg), [la silhouette](../../../jade-modeling/3d/qa/jade-en-pied.jpg) et [les détails](../../../jade-modeling/3d/qa/jade-details.jpg). Les vues absentes des dessins, notamment l’intérieur des oreilles et les dessous de mèches, sont des choix de sculpture et de peinture. Les trois-quarts du dessin ne constituent pas une reconstruction métrique de l’objet.

## Reprendre la sculpture

- **Portrait.** Suivre les sections successives de la joue vers le menton. La peau porte le petit nez et le modelé des pommettes. La couleur des iris, les paupières, les cils et les sourcils restent distincts. Les deux contours de la bouche partagent leur raccord pendant la transition entre le trait et l’ouverture. Des poses du moteur Cubism en lecture ont guidé la courbe. Le modèle Live2D reste intact.
- **Cheveux et oreilles.** Les groupes de sommets du fichier Blender permettent de sélectionner les volumes séparément. Les guides dessinent les étages du dos, les mèches sur les épaules, les pointes et les oreilles. Les traits suivent la direction propre à chaque forme. Contrôler d’abord la silhouette, puis le reflet, enfin les ombres sur la peau et le tissu.
- **Robe et membres.** Les bras se détachent des manches, les doigts prolongent la main et la jupe s’écarte des poignets. Les dix-sept plis évoluent sous la ceinture. La profondeur médiane de la jupe atteint 26,8 cm, soit 20,6 % de la hauteur. Les trente-six festons ont une doublure. Les souliers portent talon, bride, boucle et nœud. Les doigts n’ont pas de commande gestuelle indépendante.
- **Jeu.** Les valeurs d’expression, de maintien et de respiration des oreilles sont lues dans les tables r21 pendant la construction. Le GLB embarque les pistes et les indications supplémentaires utilisées par le salon. Un lecteur glTF générique rejoue les pistes. Les clignements automatiques, l’articulation en direct, les tenues après accent et le trait peint demandent le lecteur de Jade.
- **Immobilité.** Le bassin et les appuis gardent leur pose. Le souffle traverse le buste et les épaules puis les mèches reposant dessus, avec deux retards de 0,31 et 0,47 s. Les gestes de conversation le laissent continuer. Seul un placement délibéré donne une nouvelle position à Jade dans le salon. La caméra de l’atelier peut tourner autour d’elle.

Les [tutoriels et choix de fabrication](../../../jade-modeling/3d/RECHERCHE.md) sont associés aux modules concernés dans [la carte des sources](../../../jade-modeling/3d/README.md#architecture).

## Contrôles reproductibles

Le GLB dans cette livraison pèse 17 736 012 octets. SHA-256 `bf62b44e1751520e982006cbe7fc2d0657e6cff6e977572ecdc626f04e242707`. La reconstruction complète avec Blender 4.5.17 LTS redonne le GLB à l’octet près. Refaire la [construction depuis l’atelier](../../../jade-modeling/3d/README.md#reconstruire-sans-cubism) si l’un des guides ou des paramètres r21 change.

Depuis la racine du dépôt, après avoir récupéré les médias Git LFS et installé les dépendances du lecteur.

```powershell
$atelier = 'jade-modeling/3d'
$modele = "$atelier/model/jade.glb"
$blender = 'D:\Codex\tools\blender\blender-4.5.17-windows-x64\blender.exe'
python "$atelier/reference/check_source.py"
python "$atelier/motion/check_bake.py" $modele --complete
node "$atelier/viewer/check-breath.js" $modele --drape 1
python "$atelier/qa/mesure-machoire.py" --check-cheeks $modele
python "$atelier/qa/controle-levres.py" $modele
python "$atelier/qa/controle-contact-iris.py" $modele
python "$atelier/qa/controle-flexion-frange.py" $modele
& $blender --background "$atelier/model/jade.blend" --python-exit-code 1 --python "$atelier/qa/controle-meches.py"
& $blender --background "$atelier/model/jade.blend" --python-exit-code 1 --python "$atelier/qa/controle-membres.py"
npm.cmd test --prefix "$atelier/viewer"
node --test tests/mobile_ar_lite_core_test.js tests/mobile_ar_lite_lifecycle_test.js
python -m unittest discover -s tests -p test_jade_mobile_gateway.py
```

| Épreuve | Observation |
| --- | --- |
| Source et mouvements | 30 empreintes r21, 21 clips, 27 paramètres animés et trois appuis au neutre. Relecture de 1 081 instants du repos. |
| Cheveux et oreilles | 109 pièces fermées dans la source, testées sur 96 directions. Les racines des huit pointes restent au contact. Enjouée A entraîne les pointes de 4,33 à 8,46 mm. |
| Visage | 31 sections de joue, 270 vues sans repli. Aucun des 726 triangles du liseré du menton ne revient sur la peau. Contrôle de fermeture des lèvres sur 2 650 poses, iris et paupières testés séparément. |
| Drapé | 2 177 poses dans le lecteur et 4 354 poses supplémentaires tête tournée en tenant compte des déformations du GLB. Aucune intersection détectée entre les mèches testées et le buste, ni entre les bras et la jupe. Distance minimale échantillonnée au repos entre les bras et la robe de 3,00 mm. Sur la PR, le contrôle échantillonne une pose du salon sur cinq et une partie des deux orientations de la tête. |
| Souffle | Sept inspirations en 36 secondes. Au sternum, remontée de 6,04 mm et avancée de 6,48 mm. Au niveau de la tête, remontée de 1,50 mm. Dérive mesurée des 310 points de semelle de 0,000000 mm. |
| Structure | 25 maillages, 225 694 triangles, 35 primitives et six textures. Validation Khronos sans erreur ni avertissement. Les maillages déformés et l’armature se trouvent à la racine de la scène glTF. |
| Lecture | 12 tests du lecteur, les deux suites de l’ancrage et du cycle de vie, 33 tests de la passerelle. Vérification du portrait, du plein pied et du détail sur une fenêtre de 432 × 960 pixels. |
| Atelier | Version servie localement et version HTML autonome avec réseau désactivé. Pause, rotation, comparaison, expressions, capture PNG et contrôle de débordement des commandes. |

Les tests géométriques bornent des défauts identifiés. Ils ne mesurent ni la ressemblance du personnage ni le confort sur téléphone.

## Ce qu’on peut vérifier à l’œil

Le contrôle du portrait, la relecture des volumes et celle des gros plans au format mobile ont été confiés à trois agents distincts. Ils ont examiné les captures du lecteur, les dessins et les poses en silence et en parole. L’alignement du regard, le nez et la silhouette se lisent à un niveau comparable à la 2D sur les vues examinées. La forme exacte de l’iris éloigné et la mèche au sommet changent avec la perspective. En forte plongée une mèche passe devant le haut d’un iris.

La revue a opposé deux profondeurs d’oreille. L’une rendait mieux le trois-quarts, l’autre préservait la longueur du profil. La courbure retenue maintient la pointe blanche juste au-delà de la mèche claire et redonne de la largeur au côté éloigné. Un dernier retour vert coupé net en contre-plongée a été rentré sous la mèche. Les deux profils, l’angle bas et la silhouette frontale ont été contrôlés après ce changement.

Dans le [salon sur sol synthétique](../../../jade-modeling/3d/qa/jade-salon.png), le placement et l’orientation ne changent à aucune des 180 étapes de 2°. Sur le trajet contrôlé avec Chromium 149 et D3D11, l’écart maximal de position de la **caméra** atteint 7,7 cm et revient à 0,0 cm. Aucun désaccord détecté entre la vidéo appariée et les mesures de pose. La parole, la perte et la reprise du suivi, le changement de position au toucher et l’ouverture d’une nouvelle session sont inclus dans le contrôle. [Scénario](../../../tests/mobile_ar_lite_browser.cjs)

## Refaire les prises de vue

Utiliser une copie de la révision `1418dd2` pour la référence. Déposer son GLB hydraté et son lecteur du salon sous les noms `avant.glb` et `avant-renderer.js` dans un dossier de travail. Utiliser Chromium headless et le module `playwright-core` comme dans le [workflow du modèle](../../../.github/workflows/jade-model-3d.yml). `CHROMIUM_PATH` désigne l’exécutable et `NODE_PATH` le dossier de modules. FFmpeg doit inclure `drawtext`, `libx264` et `libwebp_anim`. Les variables `FFMPEG` et `JADE_QA_FONT` permettent de préciser l’exécutable et la police.

```powershell
$planches = 'D:\Codex\tmp\revue-jade'
$prise = 'jade-modeling/3d/qa/controle-visage-ar.cjs'
$modele = 'jade-modeling/3d/model/jade.glb'
$env:JADE_AR_QA_GPU = 'd3d11'
$env:JADE_AR_QA_RENDERER = "$planches/avant-renderer.js"
foreach ($vue in @('art','tour')) {
  $serie = if ($vue -eq 'art') { 'art' } else { "art-$vue" }
  node $prise "$planches/avant.glb" "$planches/avant-$vue" $env:CHROMIUM_PATH $serie
}
Remove-Item Env:JADE_AR_QA_RENDERER
foreach ($vue in @('art','dessins','atelier','mobile','tour','silhouette','parole','jeu','details','repos')) {
  $serie = if ($vue -eq 'art') { 'art' } else { "art-$vue" }
  node $prise $modele "$planches/apres-$vue" $env:CHROMIUM_PATH $serie
}
python jade-modeling/3d/qa/mesure-portrait-ar.py "$planches/avant-art" "$planches/apres-art"
node jade-modeling/3d/qa/revue-art-ar.cjs $planches "$planches/galerie"
node tests/mobile_ar_lite_browser.cjs "$planches/salon"
```

Le réglage D3D11 correspond au poste Windows. L’omettre pour SwiftShader. Les variantes `art-clignement`, `art-tenue`, `art-bouche`, `art-gestes` et `art-gabarit` isolent des poses supplémentaires. Chaque série produit un manifeste avec les empreintes des fichiers, le navigateur, les caméras et les instants de lecture. L’assemblage rejette une rotation incomplète ou des caméras incompatibles. Les trois vues de `art-repos` donnent une vidéo optionnelle de 1 080 instants à 30 images par seconde, sans mouvement de caméra. La séquence de jeu utilise une ouverture de bouche simulée et ne contient aucun enregistrement vocal.

## Coût mesuré et recette physique

Sur le PC de travail, à 432 × 960 sous Chromium 149 et ANGLE D3D11 avec une GTX 1070, les 180 mesures valides de temps GPU donnent une médiane de 0,61 ms et un 95e centile de 1,60 ms. En incluant une lecture synchrone d’un pixel sur 270 rendus après préchauffage, les valeurs sont de 1,8 et 4,0 ms. Le premier dessin à froid a pris 2,33 s. Le portrait demande 29 appels de dessin et la scène en pied 36, y compris les deux triangles de l’ombre de contact. Les pixels des appuis sont identiques sur 41 contrôles de la boucle. Ces chiffres concernent le modèle isolé sur PC.

Sur le Redmi Note 13, refaire la [recette du salon](2026-12-11-codex-salon-ar-jade.md). Commencer sur sol texturé et poser Jade au doigt. Comparer les mèches de profil et de dos, vérifier la hauteur des semelles au retour et observer le décalage entre le sternum et les pointes pendant la parole. Passer ensuite sur un sol moins contrasté. Vérifier la dernière position au moment d’une perte de suivi, puis le replacement délibéré. Juger la netteté, le retard des lèvres et la chauffe en usage prolongé. Le suivi optique et la perspective réels dépendent de la pièce et du téléphone.

Le travail porte sur la tenue et la coiffure r21 de la référence. Le carré long fleuri et les variantes de tenue ne sont pas inclus. Aucun changement dans le modèle Live2D, sa source de production ou le projet AR Pet.
