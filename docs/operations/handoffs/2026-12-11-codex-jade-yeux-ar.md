# Jade en AR · les yeux au trois-quarts

## Demande et diagnostic

Le propriétaire juge la mâchoire suffisante pour le moment et demande de travailler les yeux. Sa capture de référence pour cette revue correspond au gros plan du salon, à 40° d’azimut avec une plongée de 12°. Sur le modèle précédent, la frange coupe le haut de l’iris éloigné et la pente de son support amincit le bleu. Du côté proche, le blanc et le trait des cils s’étirent jusqu’à la tempe. De face, les deux iris ont déjà des largeurs proches de celles du portrait approuvé. [Portrait frontal](../../../jade-modeling/reports/Jade_portrait_frontal_mobile_develop_990dfbe.png) · [Trois-quarts dessinés](../../../jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png)

## Geste appliqué

Le tutoriel de CoderNunk ajuste l’orientation de l’ouverture de l’œil en vue de dessus, puis vérifie la courbure de l’iris de face et de profil. MAO illustre la contribution du relief du blanc et de l’iris à la lecture latérale d’un personnage de VTubing. Pour Jade, les cils ouverts et le blanc sont peints sur la tête, tandis que chaque iris, les paupières fermées et les paupières de refus sont animés séparément. La géométrie doit donc leur donner une surface commune et conserver leur ordre pendant les mouvements. [Tutoriel illustré de CoderNunk](https://codernunk.com/tutorials/complete-3d-character-guide/#the-eyes) · [Démonstration de MAO](https://80.lv/articles/here-s-how-you-make-3d-characters-eyes-look-prettier-from-the-sides)

La première orbite testée faisait ressortir l’œil éloigné mais tranchait le bas des iris pendant l’expression triste. Le deuxième essai rétablissait le clin et le pli de la paupière. Il comprimait trop la petite pointe de blanc du côté de la tempe. Les comparaisons emploient le même GLB de départ `13601e87`, la même caméra pour les deux versions de chaque pose et les textures de Jade.

## Proposition sur la branche AR

![Œil proche et œil éloigné au trois-quarts dans le cadrage signalé](../../../jade-modeling/3d/qa/yeux-trois-quarts.png)

Le coin externe suit une courbe autour de l'orbite. Sa position et celle des paupières emploient les mêmes coordonnées de dessin que le blanc et l'iris. Le dégagement ajouté à l'iris est de 0,45 mm par rapport à la dernière sculpture comparée. Il évite que la peau traverse le bleu quand le regard descend pendant une fermeture partielle. L'encre réservée à la mandibule a été retirée de la zone antérieure sous les yeux où elle produisait un tiret brun. Les sept textures originales et les 265 canaux des 21 animations sont conservés.

### Lecture du regard

La largeur ci-dessous est l'enveloppe des pixels bleus visibles d'un même iris, y compris si une mèche l'interrompt. Le rapport divise la largeur de l'iris éloigné par celle du proche. Chaque paire 3D a la même caméra et la même pose. Les vues dessinées ont leur propre perspective.

| Vue du modèle | Départ | Proposition | Trois-quarts dessiné correspondant |
| --- | ---: | ---: | ---: |
| +35°, à hauteur des yeux | 0,33 | 0,40 | 0,60 |
| −35°, à hauteur des yeux | 0,35 | 0,42 | 0,64 |
| +40°, plongée de 12° | 17 / 66 px | 21 / 64 px | — |
| −40°, plongée de 12° | 17 / 66 px | 23 / 64 px | — |

Dans les deux trois-quarts à 35°, le blanc du côté de la tempe couvre désormais environ 0,31 et 0,35 hauteur d'iris, contre 0,44 et 0,43 dans les dessins. À ±90°, un seul iris apparaît, large de 21 pixels contre 29 à 30 précédemment. Au-delà, à ±120°, les deux iris sont occultés. Les trois relectures du dessin, du rendu mobile et du rig ont retenu cette forme. L'œil éloigné reste plus étroit que sur le dessin et, de profil, le cil garde un petit prolongement triangulaire. [Dessin et avant/après des deux côtés](../../../jade-modeling/3d/qa/yeux-regard.jpg) · [Tête entière, rotation et expressions](../../../jade-modeling/3d/qa/yeux-rotation.jpg)

### Validation technique et reprise

Le banc a produit 19 vues et poses à 480 × 640 dans le moteur AR du salon. Le contrôle géométrique des deux iris a parcouru les 2 300 combinaisons distinctes de poids des animations du GLB. Parmi les 570 points peints vérifiés, le plus faible dégagement devant la peau reste positif, à 0,011 mm pour l'iris gauche et 0,038 mm pour le droit. À 0,667 s de l'expression triste, la marge minimale est respectivement de 1,008 et 0,996 mm. Le vrai clin, le regard abaissé et la paupière de refus ont été contrôlés. L'observation sur le Redmi du propriétaire reste ouverte.

Le [GLB animé](../../../jade-modeling/3d/model/jade.glb) contient 212 410 triangles, pèse 16 412 600 octets et porte le SHA-256 `359eb6dc79208bfeb90adc9f56f57031c7f1f9a3ae38e1844513b7e3cb2a9306`. La [source Blender](../../../jade-modeling/3d/model/jade.blend) porte le SHA-256 `0a1962107da73149ec1023be7ac6e70a4b7c14d99ac1887e2b55dd80d97a8d6c`.

Pour refaire la revue, prendre le GLB de `adc498f` et le GLB proposé, tous deux hydratés via Git LFS. Passer chaque fichier, son dossier de captures, le chemin du Chromium de recette et l'argument `yeux` au [banc du salon](../../../jade-modeling/3d/qa/controle-visage-ar.cjs). Donner ensuite les deux dossiers et le dossier de sortie au [script des planches](../../../jade-modeling/3d/qa/revue-yeux-ar.py). Le [test du contact de l'iris](../../../jade-modeling/3d/qa/controle-contact-iris.py) prend le GLB animé seul et teste la pose qui mettait en défaut la première sculpture. Le workflow de l'atelier le rejoue à chaque évolution du modèle.

## Échanges accessibles

- **Propriétaire.** Accepte de suspendre la reprise de la mâchoire et donne la priorité aux yeux. Fournit le gros plan de trois-quarts et demande un tutoriel.
- **Assistant.** Retient le placement de l’œil dans son orbite et la jonction avec le cil. Confronte plusieurs sculptures au trois-quarts signalé, à son opposé, aux profils et aux poses animées.

Synthèse des échanges disponibles pour ce lot, sans horaire individuel. Le propriétaire garde la décision visuelle avant la retouche suivante.
