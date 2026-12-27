# Carré long r21 · Attaches et mèches

Le dressing affiche **Carré long**. Le profil de coupe `floral-long-bob` vaut 1 sur `ParamJadeHairStyle`. La marguerite est une barrette indépendante. Le montage s’applique à la 2D du salon Web et d’Android 2.9.5. Le MOC v60, le projet Cubism, les textures, le visage, les expressions, les vêtements et les autres coiffures restent inchangés. Un logiciel qui ouvre uniquement le MOC conserve la dynamique antérieure.

## Ce qui suit la tête

- Les deux dessins `BOB_LOCK_L` et `BOB_LOCK_R` étaient chacun portés par quatre sommets. Une grille de 14 × 30 cellules sur chaque dessin reprend les deux triangles posés par le modèle, à chaque image. La grille et les cinq rubans supplémentaires par côté totalisent chacun 1 360 sommets et 2 232 triangles par panneau. Chaque ruban emprunte son motif et son contour à l’atlas d’origine. La section pivote le long de la courbe. Déplacer toutes les sections parallèlement repliait le dessin aux fortes accélérations.
- `BOB_BACK` conserve les 213 ancrages d’origine. La subdivision en trois de chaque arête du volume et deux brins placés derrière portent le panneau à 1 611 sommets et 2 786 triangles. Les quatre bandes de raccord conservent leurs triangles. Leur sixième valeur déplace uniquement le point de lecture des guides du côté où la bande se trouve réellement. Une bande emprunte sa peinture plus loin dans l’atlas.
- Sur chaque côté arrière, `sweep` porte le contour, `tuft` la mèche intermédiaire, `back` le volume intérieur. Le centre `nape` est plus amorti. Les deux `feather` se détachent sous les oreilles. Avec les huit guides et dix brins de devant, le profil totalise quinze zones de volume et douze mèches libres, soit 27 réponses.
- Les ancrages utilisent les positions posées, jamais les coordonnées figées du portrait. La frange, les deux mèches de joue et la barrette appliquent d’abord une correction continue selon le côté et l’inclinaison. Sans elle, la frange masquait une partie de l’iris en trois-quarts. Des marges sur le maillage existant recouvrent les raccords sous les oreilles.
- Les entrées reprennent les angles, la bascule du buste et le déplacement du poids, le souffle, le geste et la manipulation. Sur Android le geste tactile et la secousse interviennent déjà sur la tête. Le navigateur ajoute la translation tactile. Aucun bruit aléatoire. Le lecteur suit les paramètres de l’image, amortit les longueurs et réinitialise les vitesses après une pause de plus de 250 ms ou un changement de coupe. Les tableaux de géométrie restent alloués.

## Régler sans réexporter le personnage

Dans le [Lab à la révision retenue](https://github.com/goldaj/vtube-physics-lab/tree/6762aab91c88f0fc8687990bce339bdfda4a820f/tools/wardrobe/hair), lire `skills/live2d-hair/SKILL.md`. Suivre d’abord la consigne de tutoriel. Revoir la [hiérarchie du mouvement XY](https://docs.live2d.com/en/cubism-editor-tutorials/xy/), [la séparation des mèches](https://vtubermodel.wiki/live2d/hair/) et [les étages du mouvement secondaire](https://docs.live2d.com/en/cubism-editor-manual/physical-operation-setting/). Pour la coupe existante, tout le réglage vient de [long-bob.json](long-bob.json).

À la racine du dépôt Jade, avec une installation autorisée du Core et du lecteur mobile, un Chromium compatible, Python 3.11 avec Playwright, Node 22+ et FFmpeg pour le film, choisir un dossier de travail privé hors des dépôts. Les exemples utilisent les variables d’environnement `LAB`, `SDK`, `CHROME`, `OUT` et `TOOLKIT`.

```sh
python tools/build_r21_hair.py --lab "$LAB" --sdk-dir "$SDK" --chromium "$CHROME" --cache "$OUT/cache" --check
python tools/jade_r21_gesture_qa.py --mode hair-studio --lab "$LAB" --sdk-dir "$SDK" --chromium "$CHROME" --output "$OUT/atelier"
```

Ouvrir `atelier/Hair.html`. Les longueurs utilisent le vrai moteur sur un instant de référence du modèle. Glisser, relâcher, essayer la secousse puis le ralenti. Activer les repères et le maillage pour retrouver les attaches. Les réglages de fréquence et d’amortissement changent le rythme. Balancement, rebond et écart latéral changent l’amplitude et la direction. Le bouton d’export écrit un profil source. Revoir ses différences avec `long-bob.json`. Garder les paramètres retenus. Les pages intégrant les atlas et le contexte restent **hors Git**.

Pour produire la version définitive, relancer la première commande sans `--check`. Livrer ensemble `src/jade_runtime/mobile_web/r21-hair.json`, `strands.js` dans le même dossier et `android/jade/src/org/vtubephysicslab/hair/StrandRig.java`. L’empreinte du MOC et les dimensions des atlas protègent le montage. Vérifier de nouveau avec `--check`. Le lecteur Web se superpose aux vues de l’habillage et des gestes et les libère dans l’ordre inverse. Android dimensionne ses tampons avant le premier affichage. Si l’empreinte diffère, les lecteurs gardent la géométrie initiale. En cas de retour en arrière, restaurer ensemble le profil, son paquet et les deux lecteurs compatibles. Pour une version Android déjà offerte, reconstruire avec un numéro supérieur.

## Contrôler une modification

```sh
python tools/jade_r21_gesture_qa.py --mode hair --lab "$LAB" --sdk-dir "$SDK" --chromium "$CHROME" --output "$OUT/scene"
python tools/jade_r21_gesture_qa.py --mode hair-reel --lab "$LAB" --sdk-dir "$SDK" --chromium "$CHROME" --output "$OUT/comparaison"
node "$TOOLKIT/skills/animation-quality-testing/scripts/inspect.mjs" "$OUT/scene/hair-trace.json" --strands
```

- `hair` mesure sur les sommets du Core et enregistre `hair.json`. Une attache est comparée à sa cible de même pose **après** correction de l’angle, **avant** inertie. Vérifier aussi le contrôle de regard. Les points bleus situés dans les deux maillages des yeux ouverts sont comparés sur trois rendus au même instant, sans les panneaux, avec le lecteur et avec la géométrie d’origine. La première série utilise le regard et le mouvement de repos du lecteur. Comme ils peuvent se compenser, la seconde impose les trois angles juste avant la mise à jour du modèle dans la page de test. `irisCoverage.lockedAngles` couvre les 18 combinaisons de X à ±30°, Y à −25°, 0° ou +25° et Z à −20°, 0° ou +20°. Une perte supérieure à 2 % dans une pose de contrôle signale une régression. Cet indicateur dépend de la couleur des yeux et complète la revue des paupières et des cils.
- `hair-reel` filme la même horloge sous les deux géométries, sur le même modèle. Regarder la tête entière dans les deux sens, le nez et la joue éloignée, le raccord aux oreilles, la barrette puis le retour après une secousse. Par défaut la référence est le MOC sans le lecteur de coiffure. Pour comparer à la version précédente, ajouter `--hair-reference "$OUT/avant.json"` avec son fichier compilé `r21-hair.json` issu du même MOC. Exemple depuis la racine du dépôt avec Python et Git, avant de lancer le film dans un dossier de travail existant.

```sh
python -c "import pathlib,subprocess,sys; pathlib.Path(sys.argv[1]).write_bytes(subprocess.check_output(['git','show','9aec923:src/jade_runtime/mobile_web/r21-hair.json']))" "$OUT/avant.json"
```

- Le film a 314 images à 25 images/s. Le champ `peakTravelModelPx` mesure les déplacements horizontaux maximaux après retrait de la pose parente. Les indices 188, 190 et 192 sont les bords et le milieu de la même rangée de la surface d’origine (y = 771). L’écart bord-centre se mesure sur la même image. `edgeL` sert de témoin sur l’avant. Replacer ces repères si le maillage de base change. [Mesures et limites](../../docs/operations/handoffs/2026-12-27-codex-nuque.md). La cadence d’encodage ne mesure pas les performances sur téléphone.
- La [révision du comparateur](https://github.com/goldaj/agent-toolkit/tree/07bcfb5b6f937871b8862972cf9b6d7a912b83e9/skills/animation-quality-testing) lit les cibles mobiles et les 27 paires `.root` et `.tip` du passage isolé. Le suivi des racines et la dispersion des pointes répondent à deux questions différentes. Ni l’un ni l’autre ne valide le dessin à lui seul.
- Sur Android utiliser [la recette instrumentée](../../android/jade/qa/GestureRecette.java) dans un émulateur isolé avec son APK de test. Lancer la recette sur une installation propre si le propriétaire Android des captures précédentes change. Seul l’APK signé par la procédure habituelle peut être proposé sur le canal privé. [REC-055](../../docs/backlog/02-RECETTE.md#rec-055--coiffure-r21-en-conversation) garde la validation sur appareil.
