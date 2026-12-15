# Jade en AR · le souffle dans la robe

Le modèle de travail garde la position et l’orientation choisies au toucher. Le ventre, le tissu au niveau des côtes, les épaules puis la tête accompagnent une même inspiration. Le bassin et les semelles conservent leur place. Le téléphone peut faire le tour de Jade sans lui commander de se retourner. Le ressenti sur le Redmi Note 13 reste à valider.

[Voir deux respirations à vitesse réelle, avant et après](../../../jade-modeling/3d/qa/souffle.webp)

![De gauche à droite, silhouette de trois quarts, manche de profil et raccord derrière le bras. La rangée supérieure montre l'ancien modèle.](../../../jade-modeling/3d/qa/souffle-angles.jpg)

## Ce qui change

Dans le GLB de départ sur `develop` à `34e2fc9`, le thorax montait de 1,31 mm tandis que le bassin parcourait 37,62 mm de gauche à droite. En outre, le lecteur atténuait tout le repos à l’entrée d’une expression. Cet enchaînement attirait l’œil sur l’appui et interrompait le souffle.

Le dessin de face réunit les manches et le torse sur un seul calque. En reprendre le contour comme section de poitrine formait une coque qui se prolongeait jusqu’au bord de la manche. Le [nouveau patron 3D](../../../jade-modeling/3d/art/bodice.py) suit la couture sous les bras et rentre dans la ceinture. Deux volumes distincts entourent le haut de chaque bras. Leurs ourlets se retournent vers l’intérieur avec une ombre progressive. L’ensemble garde un seul objet de vêtement sur le squelette.

La [peinture du tissu](../../../jade-modeling/3d/art/bodice_paint.py) reprend le col, les fleurs et les plis de la [vue de face](../../../jade-modeling/3d/art/paint.png). La feuille coupée à la limite du dessin vient maintenant de la [vue de profil](../../../jade-modeling/3d/art/jade-profil-dos.png). Le [dépliage du dos](../../../jade-modeling/3d/art/bake_turnaround.py) prolonge les plis derrière les bras. La silhouette de la jupe sous la ceinture, la coiffure et les traits du visage restent ceux de la version précédente. Le rig et les peintures 2D restent inchangés.

## Rythme et placement

Les sept respirations de Jade r21 ont chacune leur durée et leur amplitude. On conserve les 36 secondes de la courbe `ParamBreath`. La première inspiration atteint son maximum au ventre vers 2,05 s, puis aux côtes vers 2,19 s, aux épaules vers 2,29 s et au cou vers 2,39 s. Les retards sont des choix d’animation. Les pistes échantillonnées bouclent dans le GLB. Le [détail des commandes](../../../jade-modeling/3d/motion/README.md#repos-statique-du-salon) explique aussi comment retrouver les appuis de l’original à titre de comparaison.

Les tutoriels d’[Animation Mentor](https://www.animationmentor.com/blog/tutorial-animate-natural-breathing-loops/) et d’[AnimSchool](https://blog.animschool.edu/2024/06/14/breathing-life-into-idle-animations/) ont guidé le décalage entre les volumes et la variation des cycles. Pour la coupe du vêtement, les descriptifs des leçons 11 et 15 du [cours de modélisation de personnage dans Blender](https://blender-secrets-school.teachable.com/p/anime-character-modeling-in-blender) ont servi de repère pour les manches. Les dessins de Jade fixent la coupe et la couleur.

La comparaison avec AR Pet à `c94f669` a porté sur son horloge de pose dans `PetPose.java`, le placement de `PetController.java` et le rendu de `LiteRenderer.java`. Jade garde la séparation entre horloge, caméra et point de pose. La durée du cycle vient de son modèle 2D. Aucun déplacement autonome, aucune recherche de destination et aucune rotation vers la caméra n’ont été introduits. AR Pet a été consulté en lecture seule.

Le [lecteur du salon](../../../jade-modeling/3d/viewer/ar-lite-animation.js) maintient la phase du souffle quand Jade commence une phrase, change d’expression ou revient au repos. Chaque geste ne prend la main que sur les pistes qu’il anime. Un geste limité aux yeux laisse donc la tête et la frange poursuivre leur mouvement.

## Contrôles sur PC

Deux relectures ont guidé la création, l’une sur la pose statique et l’autre sur la silhouette. Deux contrôles distincts ont ensuite porté sur le lecteur et sur les rendus. Ils ont notamment fait corriger l’anneau sombre sous la manche, la bande claire au-dessus des clavicules et le retour de la tête au neutre pendant certains gestes. Le motif à la taille reste un peu flou en gros plan de profil.

Une contre-vérification du lecteur source puis du fichier assemblé pour le mobile a comparé 4 321 instants à 60 Hz. Pendant `Curious_A`, la tête et les trois parties de la frange ont suivi le repos à l’identique. Après les interruptions, les pistes libérées ont retrouvé le repos au terme du fondu de 220 ms.

| Contrôle | Résultat du modèle de travail |
| --- | --- |
| [Lecteur du salon et GLB](../../../jade-modeling/3d/viewer/check-breath.js) | 1 081 instants à 30 Hz, puis les 20 gestes avec parole, interruptions et retours. Sept cycles, dans l’ordre ventre, côtes, épaules et cou. |
| Enveloppe mesurée sur la boucle | Au sternum, le tissu monte de 6,04 mm et avance de 6,48 mm. La tête monte de 1,50 mm. |
| Appuis dans le repère du modèle | Bassin et jupe fixes. Dérive maximale mesurée sur 156 sommets des semelles de 0,000000 mm. Déplacement de la ceinture inférieur à 0,01 mm. Cette mesure ne quantifie pas le suivi de la pièce par le téléphone. |
| Catalogue et régressions | 30 empreintes r21, 21 clips, 27 commandes natives animées et trois commandes d’appui au neutre. Contact des iris, flexion des huit mèches, joue et menton contrôlés. |
| Import Chromium et validation Khronos | Modèle de 1,30 m. Aucune erreur. Les 29 avertissements `NODE_SKINNED_MESH_NON_ROOT` existent aussi sur le modèle de départ. Le lecteur garde les transformations de pose sur le groupe parent. |
| Livraison | [Source Blender](../../../jade-modeling/3d/model/jade.blend) et [GLB animé](../../../jade-modeling/3d/model/jade.glb) de 17 607 768 octets, huit textures. L’empreinte du GLB dans le salon et la passerelle vaut `51330ed99ed86080cb34dc18925e446e9b1cfcea896add2c348f6a5e111c881b`. |

Le [banc du salon](../../../tests/mobile_ar_lite_browser.cjs) utilise une caméra de synthèse. Sous Windows, une seconde conversion de luminance de la capture accélérée avait empêché la reconnaissance de sa propre image à 2°. Le même essai isolé sur image fixe a donné un écart moyen de 6,17 niveaux avec cette conversion et de 0,00 en gardant la source synthétique en mémoire du processeur. Seule la source du banc de test change. Les seuils de comparaison et le suivi de la caméra en production sont conservés.

Le tour complet en 180 pas de 2° conserve les coordonnées et le cap de Jade à chaque étape. Le plus grand écart entre la position estimée de la caméra et sa trajectoire de référence atteint 7,7 cm. Au retour, il vaut 0 cm à la précision du banc. Le toucher change ensuite le point de placement. La perte puis la reprise du suivi, la seconde ouverture de la caméra et la mise en cache du GLB passent également. Les 33 tests de la passerelle, les cinq tests du lecteur et les deux suites de suivi et de cycle de vie passent sur le PC.

![Les quatre côtés de Jade dans le salon, sur le sol synthétique de contrôle](../../../jade-modeling/3d/qa/souffle-tour.png)

## Refaire la comparaison

Depuis la racine, suivre les [instructions de reconstruction](../../../jade-modeling/3d/README.md). Si le dépliage change, lancer d’abord `python jade-modeling/3d/art/bake_turnaround.py`. Le script Blender peint ensuite le buste à chaque reconstruction. Les dépendances du lecteur, Playwright Core avec Chromium et FFmpeg avec les filtres de texte, H.264 et WebP animé sont nécessaires pour les preuves.

Le banc utilise l’ancien GLB avec son lecteur de la même révision, puis la paire proposée. Adapter les deux chemins de départ. Le dossier de référence contient les versions de `jade.glb` et de `src/jade_runtime/mobile_web/ar-lite-renderer.js` issues de `34e2fc9`. Définir `CHROMIUM_PATH` et rendre `playwright-core` accessible à Node. Chaque suite doit commencer à zéro pour que le lecteur et la caméra partagent le même départ.

```powershell
$ancien = 'D:/Codex/tmp/jade-avant'
$sortie = 'D:/Codex/tmp/jade-comparaison'
$qa = 'jade-modeling/3d/qa'
$glb = 'jade-modeling/3d/model/jade.glb'
python jade-modeling/3d/reference/check_source.py
python jade-modeling/3d/motion/check_bake.py $glb --complete
node jade-modeling/3d/viewer/check-breath.js
node tests/mobile_ar_lite_browser.cjs "$sortie/salon"
$env:JADE_AR_QA_RENDERER = "$ancien/ar-lite-renderer.js"
node "$qa/controle-visage-ar.cjs" "$ancien/jade.glb" "$sortie/avant" $env:CHROMIUM_PATH souffle
node "$qa/controle-visage-ar.cjs" "$ancien/jade.glb" "$sortie/film-avant" $env:CHROMIUM_PATH souffle-anime
Remove-Item Env:JADE_AR_QA_RENDERER
node "$qa/controle-visage-ar.cjs" $glb "$sortie/apres" $env:CHROMIUM_PATH souffle
node "$qa/controle-visage-ar.cjs" $glb "$sortie/film-apres" $env:CHROMIUM_PATH souffle-anime
node "$qa/revue-souffle-ar.cjs" "$sortie/avant" "$sortie/apres" "$sortie/film-avant" "$sortie/film-apres" "$sortie/preuves"
node "$qa/controle-visage-ar.cjs" $glb "$sortie/cycle" $env:CHROMIUM_PATH souffle-cycle
ffmpeg -framerate 30 -i "$sortie/cycle/cycle-%04d.png" -c:v libx264 -crf 15 -pix_fmt yuv420p -movflags +faststart "$sortie/cycle.mp4"
```

Le comparatif conserve les images du moteur mobile. Il vérifie la concordance des caméras, des instants et des fichiers entre vues fixes et animées. Le film comporte 246 images à 25 images par seconde, avec un changement d’angle à 4,8 s. La suite facultative `souffle-cycle` couvre les 36 secondes à 30 images par seconde. Chaque plan reste fixe le temps d’un souffle. Les premier et dernier plans utilisent la même caméra en pied.

## Recette visuelle ouverte

Sur le Redmi Note 13, placer Jade une fois au sol. À distance de conversation, observer deux respirations puis une phrase avec changement d’expression. Regarder la manche en passant de trois quarts au profil et la ceinture en passant dans le dos. Revenir aux pieds avant de toucher ailleurs. Distinguer une éventuelle dérive de la pièce liée au suivi optique d’un mouvement des pieds par rapport à la robe. La suite des retouches attend l’avis du propriétaire.

## Échanges accessibles

- **Propriétaire, 15 décembre 2026.** Après la pause et la fusion précédentes, demande d’améliorer Jade 3D et sa respiration au repos, en insistant sur une position statique. Autorise la consultation d’AR Pet.
- **Assistant, même séance.** Priorité au buste et à la respiration, vérification séparée de la silhouette et de la stabilité, correction du tissu et de la composition des gestes. Comparatif avant/après présenté pour appréciation.

Synthèse des échanges disponibles pour cette reprise. Les dates antérieures et les autres étapes restent dans [l’index](../../history/conversations/INDEX.md). Les propos ne disposent pas tous d’une heure individuelle. Les fichiers privés, sorties de commandes et captures personnelles sont exclus.
