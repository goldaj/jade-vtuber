# Transfert des mouvements r21 sur Jade 3D

Le GLB du [visualiseur](../viewer) contient le repos debout de 36 secondes et les vingt accents A/B du [manifeste mobile](../../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json). Les noms sont `Idle`, `Curious_A`, `Curious_B`, etc. Les anciens exports portant un nom voisin sont encore présents dans le dépôt. Utiliser le champ `File` du manifeste mobile pour choisir une motion. [Conduite artistique](../../CONDUITE_20_VARIANTES.md)

## Rejouer la cuisson

Depuis la racine du dépôt, après l’export Blender de la source au repos, Python 3.10+ suffit. Les deux chemins du GLB sont distincts. La commande de contrôle ouvre le fichier animé en sortie et recalcule les positions depuis ses pistes binaires.

```powershell
python jade-modeling/3d/motion/bake.py D:/Codex/tmp/jade-ar-neutral/jade-neutral.glb jade-modeling/3d/model/jade.glb
python jade-modeling/3d/motion/check_bake.py jade-modeling/3d/model/jade.glb --complete
node jade-modeling/3d/viewer/check-breath.js
```

Le dernier contrôle nécessite les dépendances du [lecteur](../viewer). Il exécute deux fois la boucle avec le moteur du salon, d'abord seule puis avec les vingt gestes et des interruptions. Il compare le déplacement du tissu et du cou à chaque image et contrôle les points de contact des deux chaussures.

## Repos statique du salon

Le clip `Idle` garde la courbe `ParamBreath` de Jade r21. Les sept inspirations ont des durées et des amplitudes différentes. La transformation 3D ramène la plage 0,08–0,65 à 0–1. Elle relit cette courbe en boucle pour le ventre à l'instant courant, les côtes 140 ms plus tard, les épaules 240 ms plus tard et le cou 340 ms plus tard. Le cou compense d'abord le mouvement hérité du thorax. Le déplacement propre de la tête atteint 1,50 mm vers le haut et 0,45 mm vers l'avant. Les trois déformations du vêtement sont dans le GLB, sans calcul de tissu au fil des images.

Le modèle retient `ParamJadeWeightShift`, `ParamJadeLegRelaxL` et `ParamJadeLegRelaxR` au neutre. Le champ `extras.heldAtRest` les distingue des 27 paramètres animés et des éventuels oublis. Le gain de `ParamJadeIdleLean` vaut 24 % du réglage d'atelier. Les réglages du tableau ci-dessous restent disponibles pour étudier le mouvement d'origine avec `--native-only`.

Le [lecteur du salon](../viewer/ar-lite-animation.js) compose les gestes avec le repos. Il groupe les pistes selon les gestes qui les commandent et applique le fondu uniquement à celles qui sont effectivement remplacées. Un clin d'œil laisse ainsi la respiration et les mèches continuer. L'atelier permet de lire chaque clip isolément. Pour juger la superposition avec la parole, utiliser le salon ou le [comparatif et ses tests](../../../docs/operations/handoffs/2026-12-15-codex-jade-respiration-ar.md).

Le programme échantillonne chaque courbe à la fréquence de sa motion, 30 Hz pour le repos et 60 Hz pour les accents actuels. Il ajoute l’instant final exact, y compris si la durée tombe entre deux images. Les cubiques du catalogue ont des poignées temporelles à un et deux tiers de l’intervalle. `Curve` vérifie cette propriété avant d’interpoler. Elle accepte également les segments linéaires. Si un futur fichier introduit une cubique libre, il faudra inverser sa courbe temporelle ou confier l’évaluation au SDK. Les canaux glTF de rotation portent des quaternions XYZW unitaires. Les canaux `weights` portent un poids par cible du maillage à chaque image. [Évaluation des courbes par Live2D](https://docs.live2d.com/en/cubism-sdk-manual/reproducibility-motion3-json/) · [Tutoriel d’animation glTF de Khronos](https://github.khronos.org/glTF-Tutorials/gltfTutorial/gltfTutorial_007_Animations.html)

Chaque clip inscrit dans `extras` le fichier source, son SHA-256, sa durée, sa cadence, sa demande de boucle, ses paramètres transférés et manquants ainsi que les commandes de forme ajoutées par la composition du visage. Le lecteur décide du bouclage. Les fondus entre différentes motions, la tenue pendant la réplique et la bouche pilotée par la voix dépendent de l’état du lecteur mobile. [Gestion des entrées, sorties et boucles dans Cubism](https://docs.live2d.com/en/cubism-sdk-manual/motion/)

## Correspondances mesurées

Les signes ci-dessous sont définis dans le repère du modèle glTF au repos. Jade regarde vers +Z, +Y monte et +X va vers sa gauche anatomique, à droite de l’image frontale. Un angle positif autour de +Z tourne dans le sens antihoraire à l’écran. Chaque rotation est transposée dans le repère local du parent. L’inclinaison d’un os dans Blender ne change donc pas son sens à l’écran.

| Entrée de Jade | Relevé sur la 2D | Application dans le rig 3D |
| --- | --- | --- |
| `ParamAngleZ`, `ParamJadeIdleLean` | Le visage tourne de −15° à +30 pour AngleZ et de −8° à +1 pour IdleLean. Le torse reste immobile dans la seconde pose. | Gains −0,5 et −8° sur `head`. Le lacet et le tangage utilisent +Y et −X pour tourner vers la droite d’image et lever le menton. La profondeur de ces deux gestes reste à ajuster aux trois-quarts. |
| `ParamJadeEarFoldL/R` | À −1, la corde transversale de chaque oreille monte d’environ 15°. À +1, L descend de 28,1° et R de 26,4°. | Pentes différentes de part et d’autre du repos. Twitch ajoute environ 2,3°. Follow a une amplitude propre à chaque oreille. |
| Sourcil et paupière | À +1, le sourcil L monte de 15 px et sa corde pivote d’environ −10° pour le contrôle d’angle. Du côté R, le contrôle d’angle donne +7,8°. | Os `brow.L/R` séparés. Une ouverture d’œil de 1 à 0 entraîne le morph `blinkLeft/Right` de 0 à 1. La fermeture est indépendante du déplacement du sourcil. |
| Respiration et appuis | À +1, le visage monte de 8,22 px sous le souffle. Sous le changement d’appui, la tête avance latéralement de 137,5 px et les sommets proches de l’appui au sol restent fixes. | La commande isolée produit 2,3 mm de montée thoracique et le transfert de poids atteint 38 mm à pleine entrée. Le repos statique conserve la montée thoracique et laisse le bassin au neutre. |
| Genoux et pieds | À +1 sur la détente d’une jambe, les sommets proches du genou se décalent vers l’intérieur de 38 px et descendent de 11 px. Le changement d’appui déplace les deux genoux à des amplitudes différentes. | Chaque chaîne hanche–genou–cheville vise sa nouvelle position de genou et la position initiale de cheville. Le pied conserve sa rotation. |

Ces relevés ont été faits avec le Core installé de VTube Studio, le MOC3 mobile `carre-long-fleuri-v50-1-5a6b9dac3f` référencé dans le manifeste et les sommets des dessins visibles. Pour reproduire la mesure, utiliser `CoreModel.drawables` du banc de rendu natif de l’atelier artistique local (`tools/render_jade_art_review.py`) ou adapter les appels du [banc de géométrie native du dépôt](../../tools/audit_jade_runtime_motion.py), comparer la pose par défaut à la pose avec un seul paramètre modifié et travailler en coordonnées d’image, Y vers le bas. Pour la rotation, prendre les mêmes indices de sommets extrêmes gauche et droit par rapport au repos. Pour les jambes, comparer la moyenne des sommets de `LEG_FOOT_*_CONTINUOUS` dans une bande de ±125 px autour du genou à Y=3 550 et de la cheville à Y=4 420. La conversion métrique utilise environ 4 652 px par 1,30 m. Ces valeurs règlent le prototype frontal. La mesure d’une corde sur un dessin déformé ne détermine pas tout le mouvement d’une oreille en volume.

## Première mesure de référence

Sur la première géométrie exportée, les 21 clips ont produit 174 pistes. Le repos transfère ses sept commandes. Sur les 30 identifiants distincts des courbes du catalogue, 21 avaient une cible. Enjouée A donne −3,56° sur la tête à 0,40 s, au moment du clin anatomique droit. Sur 1 081 instants du repos, l’écart maximal des chevilles au repos mondial est inférieur à 0,001 mm. Le contrôle porte sur les articulations. La silhouette, les semelles et les jonctions de peau nécessitent l’inspection du [banc visuel indépendant](../qa/RECETTE.md).

## Transfert complet des courbes du catalogue

La frange conserve les commandes du dessin. Au bas de huit mèches, la rotation latérale du haut du corps entraîne aussi deux flexions signées, échantillonnées sur des fenêtres centrées à 65 et 135 ms de retard. Les mèches les plus longues donnent davantage de poids à la réponse lente. `Idle`, `Playful_A` et `Tender_A` activent cette flexion. Les clips stockent les poids dans le GLB. [Détail du mouvement et test des attaches](../../../docs/operations/handoffs/2026-12-11-codex-jade-frange-ar.md)

La deuxième cuisson couvre les 30 identifiants distincts des 21 clips. Le contrôle `--complete` lit les pistes binaires des temps forts et éprouve les commandes isolées sur le rig exporté. Sur le troisième rig d’atelier, il retrouve les 30 paramètres, le roulis de −3,56° à 0,40 s sur Enjouée A et une dérive maximale des chevilles de 0,000166 mm sur le repos. Il conserve le contrôle des appuis et du signe du clin. Les bras du squelette peuvent recevoir du mouvement. Le catalogue r21 fournit les accents du buste et du visage ainsi que les appuis du repos.

| Entrée du Core r21 | Cibles du rig glTF | Calage et sens |
| --- | --- | --- |
| `ParamEyeBallX`, `ParamEyeBallY` | `gazeLeft/Right/Up/Down` sur chacun des deux iris | X+ vise la droite de l’image, Y+ monte. Sur le rendu natif, X+1 translate les centres d’environ 8,65 et 12,05 px pour 127,75 px d’écart entre les yeux. X−1 donne −12,19 et −9,32 px. Y+1 monte d’environ 2,5 px, Y−1 descend de 3,5 à 3,8 px. Les quatre formes tiennent compte de l’ouverture dessinée. |
| `ParamJadeRefusalLidL/R` | `refusalLeft/Right` | Côtés anatomiques indépendants des clins. À 1, environ 57 à 58 % du bleu de l’iris reste visible dans l’œil concerné sur le rendu natif. |
| `ParamMouthForm`, `ParamMouthOpenY` | `mouthSmile`, `mouthFrown`, `mouthOpen` et `mouthRestHide` | Valeur de forme positive pour le sourire, négative pour les coins abaissés. La plaque ouverte suit les hauteurs natives normalisées 0→0, 0,15→0,25, 0,25→0,26, 0,50→0,47, 0,75→0,73 et 1→1. Les 147 points du maillage natif déforment le rendu des lèvres et de l’intérieur de la bouche. L’amplitude des commissures à mi-course vaut environ deux tiers de leur déplacement maximal. Le tracé fermé disparaît graduellement jusqu’à une commande d’ouverture de 0,31. |
| `ParamJadeHairBangCenterL/R`, `ParamJadeHairAhoge`, `ParamJadeHairBackTips` | `hairCenterLeft/Right`, `hairAhoge`, `hairBackTips` avec suffixes `Positive/Negative` | L/R des franges indique le côté de l’image, comme dans le Core. Seule la moitié signée correspondante reçoit le poids. Les mouvements de chaque cible sont définis par les déplacements relevés dans le Core à la construction du rig. |

### Accents du visage mobile

La cuisson applique aussi les clés de `r21-face-details.js` échantillonnées sur l’horloge du clip. Excitée B et Sérieuse A modulent l’échelle de l’os de tête autour de son pivot avec un gain de 0,036. Triste B place le reflet sur la paupière basse gauche selon son ouverture. Surprise A et B rétrécissent les iris séparément suivant l’ouverture des yeux. Surprise A ajoute l’arrondi et l’ouverture de sa respiration de présentation. Surprise B garde la ligne des lèvres au repos. Les coefficients d’ouverture suivent les gardes du code mobile. Les clés miroir sont dans [face_accents.py](face_accents.py). Leurs valeurs ont été comparées à 60 Hz au sampler mobile sur 847 échantillons, avec un accord à 10⁻¹² près. L’étirement de l’aperture et l’atténuation locale du mouvement de profondeur restent des approximations 3D. L’audio, les pauses prononcées et la tenue interactive conservent leur logique dans le lecteur.

Pour isoler les seules courbes du fichier motion3, cuire un autre fichier avec `--native-only` et le contrôler avec la commande Python sans `--complete`. Ce mode rétablit les transferts de poids et les détentes de jambes d’origine. Il conserve les calibrations du rig, y compris les pentes des lèvres, et désactive la composition supplémentaire du visage, des pointes et du tissu. Conserver ce fichier de diagnostic à part du GLB du salon.

Pour le temps réel, `retarget.bind(gltf)` établit les liaisons et chaque `track.sample(valeurs)` produit une piste d’os ou de poids. Les entrées représentent toujours la pose courante complète. Un identifiant omis reprend sa valeur de repos. Les commandes `irisSmall.L/R` sont indépendantes. Les clips Surprise cuits décrivent une présentation silencieuse. Les répliques demanderont la pose composée avec le volume de voix réel.

Dans la PWA, prendre les valeurs après les corrections d’amplitude, de phrasé, de regard et de pose tenue de [avatar.js](../../../src/jade_runtime/mobile_web/avatar.js). La cuisson ci-dessus reproduit les accents contenus dans les fichiers. Le passage au lecteur 3D devra reprendre l’index A/B déjà choisi, le temps courant et les derniers paramètres composés, y compris lors d’une interruption. La sonorisation du tour continue sur le transport en cours. Contrôler la même réplique en 2D puis en 3D sur le téléphone. Comparer les temps du clin, de la relève des oreilles, de la fermeture des lèvres et du retour au repos. L’ancre au sol et l’orientation du téléphone appartiennent au placement de la scène, au-dessus du squelette.
