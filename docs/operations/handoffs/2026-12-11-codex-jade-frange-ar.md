# Jade en AR · les pointes de la frange entre les sourcils

Sur le modèle de départ, le bas de la frange garde plusieurs extrémités presque carrées. Elles deviennent des bandes verticales plus marquées au trois-quarts droit. Le portrait montre un large pan central en biais, un éventail plus court à sa gauche et une petite mèche qui en croise une autre. Ces trois repères ont guidé la sculpture. [Portrait de face](../../../jade-modeling/reports/Jade_portrait_frontal_mobile_develop_990dfbe.png) · [Dessin des deux trois-quarts](../../../jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png)

![Dessin et avant/après de la frange dans les deux sens](../../../jade-modeling/3d/qa/frange-details.png)

## Construction

Dans son tutoriel de personnage stylisé, CoderNunk part de courbes pour placer les grandes mèches puis superpose les volumes afin de couvrir le front. Pour Jade, chaque guide suit une ligne de la peinture et porte plusieurs largeurs successives, depuis une racine enfouie jusqu'à une pointe en biseau. Huit volumes fermés reprennent les pixels du dessin sur leur face visible. Sur le revers, la couleur est prélevée à l'intérieur de chaque mèche. Leurs épaisseurs et leurs profondeurs diffèrent, ce qui compte lorsqu'on les regarde par-dessous ou sur la tranche. [Tutoriel de CoderNunk, « The Main Hair »](https://codernunk.com/tutorials/complete-3d-character-guide/#the-main-hair) · [Guides des huit mèches](../../../jade-modeling/3d/art/fringe_tips.py)

Le premier essai ouvrait une grande fenêtre de peau à la racine de la diagonale. Le pan central passe désormais derrière elle. Un dernier brin court reprend l’éventail de gauche. En profil strict, les pointes vues sur la tranche restent fines. Une découpe horizontale reste visible au niveau de la tempe dans le trois-quarts. Elle appartient à la mèche latérale et fournit un repère pour une étape ultérieure.

![Tête entière, profils et vue depuis le dessous](../../../jade-modeling/3d/qa/frange-rotation.jpg)

## Mouvement et coût sur mobile

Le principe de décalage entre l'attache et la pointe est illustré par Nathaniel Seymour dans son tutoriel d'animation. Sur Jade, l'attache suit la frange native. Deux formes de flexion permettent à la pointe d'accuser un retard sur la rotation de tête et du buste et de revenir lorsque le mouvement ralentit. Les mèches courtes rattrapent leur position plus tôt. Les poids sont cuits dans le GLB pour le repos, Enjouée A et Tendre A. Le téléphone les lit avec le moteur du salon. [Tutoriel d’Animation Mentor](https://www.animationmentor.com/blog/tutorial-animate-overlap-and-follow-through/) · [Rig](../../../jade-modeling/3d/art/motion_rig.py) · [Cuisson](../../../jade-modeling/3d/motion/bake.py) · [Avant/après animé](../../../jade-modeling/3d/qa/frange-parole.webp)

La course latérale de chaque pointe entre les deux extrêmes mesure 1,32 à 3,52 mm pendant le repos et 2,60 à 6,40 mm dans Enjouée A. Les deux pics rapides et lents arrivent respectivement à 0,300 et 0,333 s à l'aller, puis à 0,750 et 0,783 s au retour. Le repos retrouve sa valeur initiale après 36 s. Les 3 036 points déformés de la mèche dressée au sommet conservent leurs positions et leurs déformations antérieures.

Le modèle de travail contient 214 758 triangles, 54 nœuds, sept textures, 21 clips et 268 pistes. Par rapport à la version précédente, cela ajoute 3 148 triangles et 351 740 octets au GLB. Son SHA-256 est `d91952046904a0a8cb54df86a768010353ef14ed86dc886b630916d90e4d6357`, celui du fichier Blender est `c915b6cab98f8d8e1b05eda3dfd4bfe63adf058d6709315f75a68e0f5fbef78e`. [GLB animé](../../../jade-modeling/3d/model/jade.glb) · [Source éditable](../../../jade-modeling/3d/model/jade.blend)

## Recette et reprise

Les comparaisons utilisent l'ancien GLB du commit `c3d2a45` et le nouveau dans le moteur WebGL du salon. Chaque paire reprend la même caméra, la même texture, le même temps et la même entrée de bouche. Les planches présentent la face, les deux trois-quarts à 40°, les profils et le dessous. L'animation alterne Sérieuse A en parole et Enjouée A avec son mouvement de tête. Le banc enregistre 31 puis 25 instants espacés de 50 ms pour chacun des deux modèles. Les dessins de référence ont leur propre perspective.

Trois relectures par agents ont porté sur la silhouette peinte et ses chevauchements, les captures du moteur mobile, et la continuité de la déformation à la reprise de mouvement. Au repos de face, les 4 014 pixels bleus des yeux relevés sur l'image de départ sont identiques. Dans la vue en parole, le minimum de bleu visible dans la fenêtre de l'iris éloigné passe de 142 à 218 pixels sur les 31 instants. Sur 479 états testés avec le lecteur d'animation, les matrices de tête et les poids des yeux concordent avec la version précédente. Ces contrôles viennent du PC. L'appréciation de la fluidité et de la silhouette sur le Redmi Note 13 revient au propriétaire.

Pour reconstruire, utiliser le [script de l’atelier](../../../jade-modeling/3d/rebuild.ps1). Le test autonome ci-dessous lit le GLB animé avec Python et NumPy. Le banc d'images utilise Node, playwright-core, un Chromium assorti, puis Python, Pillow et NumPy pour les planches. Fournir à `controle-visage-ar.cjs` le GLB, le dossier de sortie, le chemin du navigateur et la suite. Exécuter les suites `frange` et `frange-flexion` dans deux dossiers distincts pour chacun des modèles. Les noms ci-dessous désignent ces sorties. [Banc de capture du salon](../../../jade-modeling/3d/qa/controle-visage-ar.cjs)

```powershell
python jade-modeling/3d/qa/controle-flexion-frange.py jade-modeling/3d/model/jade.glb
python jade-modeling/3d/qa/revue-frange-ar.py AVANT APRES PLANCHES --flexion AVANT_FLEXION APRES_FLEXION
```

## Échanges accessibles

- **Propriétaire.** Désigne les cheveux comme prochain point de travail, veut des brins fluides sans effet de gros paquet, demande des tutoriels et demande d'avancer étape par étape. Met ensuite le PC à disposition à pleine capacité jusqu'à nouvel ordre et demande d'économiser le temps et les ressources d'IA lorsque c'est possible.
- **Assistant.** Isole le bas de la frange, étudie les gestes de construction et d'animation, corrige une ouverture à la racine, puis présente les comparaisons pour validation avant toute autre zone.

Synthèse des échanges disponibles pour cette passe. Les horaires individuels des messages ne sont pas fournis.
