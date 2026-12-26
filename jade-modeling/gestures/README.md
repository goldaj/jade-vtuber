# Gestes du corps de Jade r21

[Répertoire et recette](../../docs/backlog/GESTUELLE.md) · [Passation](../../docs/operations/handoffs/2026-12-26-codex-gestuelle.md) · [Atelier de référence cfa0b4c](https://github.com/goldaj/vtube-physics-lab/tree/cfa0b4cf6e753e72d17584ce3836f43fb82e6b53/tools/wardrobe/gesture) · [Skill de reprise](https://github.com/goldaj/vtube-physics-lab/blob/cfa0b4cf6e753e72d17584ce3836f43fb82e6b53/skills/live2d-gesture/SKILL.md)

## Choisir une action

Le r21 v60 reste le modèle de référence. Les six gestes se combinent avec les vingt variantes du visage. L’application continue à tirer A ou B indépendamment. Un geste comporte une préparation, un accent, parfois un maintien puis un retour au repos. Les temps sont exprimés en millisecondes depuis le départ du geste.

| Action | Accent | Maintien | Fin de la courbe sans maintien prolongé | À observer |
|---|---:|---|---:|---|
| [Petit coucou](01-wave.json) · `wave` | 850 | — | 2 120 | Appui décalé, épaule et coude, paume ouverte, inflexion du poignet. |
| [Paume offerte](02-offer_palm.json) · `offer_palm` | 940 | 1 400 | 2 320 | Épaule qui avance, avant-bras en raccourci et paume tournée vers le ciel, pouce vers l’extérieur. |
| [Main sur le cœur](03-hand_to_heart.json) · `hand_to_heart` | 835 | 1 250 | 2 320 | Le poignet suit la poitrine. Le contact reste en place pendant la respiration et un changement de haut. |
| [Haussement d’épaules](04-shrug.json) · `shrug` | 728 | — | 1 950 | Les épaules se lèvent, les coudes se plient, les deux paumes montent en décalé, pouces vers l’extérieur. |
| [Petit recul](05-step_back.json) · `step_back` | 558 | — | 1 870 | Un pas en profondeur suggéré en 2D, un appui conservé et les deux mains en protection. |
| [Petite victoire](06-victory.json) · `victory` | 643 | — | 2 220 | Flexion, impulsion sur l’avant du pied, poing levé et amorti du retour. |

Le côté est celui de Jade. Le lecteur réfléchit la pose lorsque le choix est `left`. Pour `auto` il peut utiliser l’un ou l’autre côté. `keep` conserve une pose qui possède un maintien et qui n’a pas déjà commencé à se relâcher. `none` laisse le corps sans nouvelle demande. `nod` et `shake_head` restent accessibles. Les autres noms du plan attendent une animation disponible.

## Qui pilote quoi

- **Dialogue mobile** · [gestures.py](../../src/jade_runtime/gestures.py) porte le vocabulaire. Le contrat dans [intent_engine.py](../../src/jade_runtime/intent_engine.py) accepte par exemple `[INTENT:serious|wave|left]`. Le parseur retire les métadonnées avant diffusion et garde le format historique. [dialogue.py](../../src/jade_runtime/dialogue.py), la passerelle et le duplex transmettent un champ facultatif `gesture` avec `value` et `side` sur la réponse normale. Le son reste indépendant.
- **GPT-Live** · [live_config.py](../../src/jade_runtime/live_config.py) regroupe `jade_intent`, `jade_gesture` et `jade_side` dans la même requête de décisions par fragment, selon le [guide des décisions vocales](https://developers.openai.com/api/docs/guides/decisions-voice). [live_expression.py](../../src/jade_runtime/live_expression.py) rattache les réponses nommées au fragment et au tour. Une intention en attente ne joue rien. L’événement d’intention retenu transporte directement le geste. La réponse déléguée et la classification de secours existante peuvent aussi le fournir. Le geste n’ajoute aucun appel de classification. Le choix spontané du modèle en service reste à apprécier en conversation.
- **Exécution** · Web dans `app.js`, `live-client.js`, `avatar-model-loader.js` et `avatar.js`. Android dans `ClassicVoice`, `NativeLive`, `MotionTurns`, `NativeScene`, `Avatar` et `JadeJointView`. La parole ne dépend ni d’un accusé de réception ni de la prochaine consultation des commandes de scène. Les gestes de maintien réagissent à l’état de lecture audio. Un arrêt explicite, une interruption ou une sortie de scène invalide les demandes correspondantes.
- **Harnais** · [body_contract.py](../../src/jade_runtime/body_contract.py) garde la commande volontaire `body_motion` et ne déclare les pilotes disponibles que sur un lecteur avec `jointMotion`. Les retours `accepted`, `started`, `confirmed`, `interrupted` et `unavailable` distinguent soumission et exécution. Le contexte reprend l’état et jusqu’à trois gestes joués de l’instance active. Ne pas déclencher deux fois la même action par l’outil et le préfixe. L’application ignore les métadonnées de geste incompatibles avec son lecteur.

## Articulation et vêtements

Avant une retouche, étudier un tutoriel ciblé et réutiliser Cubism déjà ouvert si une modification de source est nécessaire. Pour ce lot, [rotation et déformation](https://docs.live2d.com/en/cubism-editor-tutorials/deformer/), [hiérarchie](https://docs.live2d.com/en/cubism-editor-manual/system-of-parent-child-relation/) et [ordre de dessin](https://docs.live2d.com/en/cubism-editor-manual/draworder/) guident les pivots, la conservation de volume et le passage des avant-bras.

[Le profil de Jade](r21.json) relie les 26 canaux au modèle v60. Les articulations sont calculées dans les lecteurs au-dessus de la pose animée de Cubism et du dressing. Le CMO3 et le MOC3 sont conservés. Une ouverture du modèle seul dans VTube Studio ne charge pas ces lecteurs. Le r20 et la scène AR gardent leur fonctionnement propre.

1. Relever les points au repos dans le canevas de Jade. La découpe au coude conserve les coordonnées UV et suit les sommets effectivement animés. La main relâchée vient du modèle. La présentation de la main utilise une seule vue de l’[atlas](../../src/jade_runtime/mobile_web/r21-hands.png) à la fois, au pivot du poignet.
2. Pour un haut supplémentaire, décrire ses attaches une seule fois dans le profil. Associer les épaules, les manches courtes, les manches longues et les poignets selon leur construction. Pour un vêtement à cheval sur le buste et les deux bras, isoler les ailes. Éviter d’entraîner le centre avec les coudes. Garder les réserves invisibles hors geste et distinctes des masques du visage.
3. Décrire le bas selon ses appuis et la matière libre. Vérifier la jonction pantalon, cheville, socquette et chaussure pour les deux jambes. Les cheveux et les pans libres reçoivent une impulsion du geste en plus de la physique de base. L’appui est contrôlé dans le repère du personnage avant sa translation à l’écran.
4. Si la géométrie ou les textures changent, réinspecter les donneurs et recalibrer le profil. Le contrôle lie les données à l’empreinte du MOC. L’atlas de main du Web est placé avant la texture privée. Sur Android il est placé après l’emplacement réservé à cette texture. Conserver cette séparation.

## Bras et vêtements en mouvement · 2.9.3

Les six courbes utilisent `"interpolation": "flow"`. Leur durée, les accents et les maintiens restent inchangés. Faire partir l’appui et l’épaule, suivre avec le coude et terminer par le poignet, dans les deux sens. La projection `curl` donne de la profondeur en raccourcissant l’avant-bras quand la main vient vers la caméra. Dans le [profil](r21.json), garder `articulate` sur les deux bras et la calibration `edge` pour la paume offerte. Ne pas ajouter de déformateur au visage.

| Zone | Montage | Point à vérifier |
|---|---|---|
| Bras découvert, base et Local | Volume du coude et raccord de la clavicule | Pause au raccourci maximal, au changement de main et à la descente |
| T-shirt vert | Emmanchure intégrée au buste | Couture quand le coude s’écarte, y compris sous une surcouche |
| Bouffant noir | Calotte, `drape` 0,55 | Peau masquée à la racine, sans écrasement du bord |
| Gilet Cozy | Manche, `drape` 0,78 | Retour élastique de la maille, revers au poignet |
| Cache-cœur rose | Manche, `drape` 1 | Pli intérieur et poignets sur les deux bras, y compris sur une autre robe |

[Guide du Lab](https://github.com/goldaj/vtube-physics-lab/blob/cfa0b4cf6e753e72d17584ce3836f43fb82e6b53/tools/wardrobe/gesture/README.md#articuler-le-bras-et-comparer-deux-passages) · [Mesures et protocole de reprise](../../docs/operations/handoffs/2026-12-26-codex-bras.md). Pour comparer les versions, exporter les deux paquets avec `gesture_lab.py trace` au même pas. Examiner ensuite les textures en mouvement dans l’application. La trace ne mesure que les centres des articulations de la pose de référence.

## Mains et manches · 2.9.1

Le [cours de dessin des mains](https://tips.clip-studio.com/en-us/articles/8196) sert de repère pour le volume du poignet, la courbe des phalanges et les doigts au repos. Les [croquis de haussement](https://forums.tapas.io/t/how-messy-are-your-sketches/32601) servent à lire la ligne épaules, coudes et paumes. Les principes de [rotation](https://docs.live2d.com/en/cubism-editor-tutorials/deformer/) et de [liaison des maillages](https://docs.live2d.com/en/cubism-editor-manual/skinning/) de Cubism guident le raccord. Les dessins extérieurs restent des références d’observation.

- Pour le salut, régler la rotation de l’avant-bras avant l’oscillation locale de la main. Conserver la même épaisseur de poignet pendant le changement de vue. Pour la victoire, lire le pouce devant les doigts repliés. Le recul conserve ses appuis.
- Pour la présentation et le haussement, la paume s’ouvre vers le ciel. Dans les deux sens, le pouce s’écarte du buste et les doigts se prolongent sur le côté. Ne pas inverser globalement toutes les mains. Au haussement, les épaules précèdent les paumes avec un léger décalage. Vérifier la montée, le maximum et la descente.
- Dans `r21.json`, relever sur chaque vue de main le rectangle de texture, le pivot, l’axe, la largeur à la racine et le bord de raccord. Le Lab construit les rangées de sommets. Les lecteurs déforment le poignet et adoucissent la zone de recouvrement dès le chargement de la texture. La main de repos et la main dessinée sont exclusives. La rotation passe par une vue de tranche. Un changement de dessin reste possible entre deux images successives.
- Pour une manche longue, relever le bord visible du poignet sur la texture. Masquer le tissu arrière par la peau et garder le rebord devant le poignet. Les deux réserves `SKIRT_PANEL_01_L_OUTER` et `SKIRT_PANEL_07_R_OUTER` servent au rebord rose sur cet export. Vérifier leur disponibilité avant de changer de MOC. Cozy réutilise ses revers. Séparer la broderie de poche du contour intérieur de manche.
- Vérifier le volume du coude, l’emmanchure et le haut vert sous chaque manche longue. Rose et Cozy restent deux couches extérieures concurrentes dans le dressing. Le contrôle de superposition forcée protège aussi le lecteur si les deux drapeaux sont reçus ensemble.
- Sans gilet, le bord de l’empiècement de flanelle rejoint les colonnes externes des jambes. Ajuster ensemble `offset` (Web) et `tailor` (Android) sur un recul en caraco, en vérifiant aussi le haut vert et le haut noir. Quand le pantalon est porté sous Cozy, les panneaux du modèle couvrent déjà cette zone.
- Après une retouche des mains, revoir les repères UV du pouce dans `tools/jade_r21_gesture_qa.js` et l’empreinte de l’image dans `tools/jade_publication_export.py`. La publication autorise le fichier approuvé explicitement. Les deux lecteurs doivent utiliser la même image.

## Construire et vérifier

Travailler depuis la racine du dépôt officiel. Utiliser Python 3.11 avec les dépendances des contrôles de rendu, Playwright et Chromium, les composants Cubism autorisés localement et le Lab de la révision indiquée. Désigner un répertoire temporaire privé hors du dépôt. Les commandes suivantes emploient PowerShell.

```powershell
$build = @('--lab', $lab, '--sdk-dir', $sdkWeb, '--chromium', $chrome, '--cache', "$travail/cache")
python tools/build_r21_gestures.py @build --check
$qa = @('--lab', $lab, '--sdk-dir', $sdkWeb, '--chromium', $chrome)
python tools/jade_r21_gesture_qa.py @qa --output "$travail/mesures" --mode all --step 25
python tools/jade_r21_gesture_qa.py @qa --output "$travail/prises" --mode capture
python "$lab/tools/wardrobe/gesture_lab.py" sheet "$travail/prises/sheet.json" -o "$travail/planche.html"
python -m unittest tests.test_body_gestures tests.test_mobile_live_expression tests.test_jade_android_delivery
```

- Retirer `--check` pour régénérer le paquet et recopier les lecteurs. Modifier les sources génériques dans le Lab, puis les données propres à Jade ici. Les deux fichiers Java sous `android/jade/src/org/vtubephysicslab/gesture` et `articulation.js` sont des copies contrôlées. `r21-joints.json` est un résultat de compilation.
- Ajouter `--local-profile $profilPrivé` au parcours de mesures uniquement pour inclure la pièce Local compatible. Les images, le relevé neutre et les mesures restent hors de Git. `sweep` groupe après résolution des couches. `scene` emploie la scène Web, les variantes, les changements de tenue et les interactions. `proof` et `reel` produisent des prises de démonstration sous horloge contrôlée. La vidéo muette requiert FFmpeg.
- Pour fabriquer le geste suivant, partir du JSON le plus proche. Ouvrir Pose Studio depuis la commande `studio` du Lab, exporter la modification, puis vérifier les deux côtés avec `compose` et `compare`. Conserver la numérotation. Raccorder le nouveau nom dans le vocabulaire, le lecteur Web et `NativeScene`, le contrôler dans les deux transports et compléter la recette. Les courbes et l’inventaire complet du dressing restent locaux aux lecteurs.
- Pour l’essai sur appareil virtuel isolé, voir [le guide Android](../../android/jade/README.md#contrôler-les-gestes-hors-ligne). Vérifier la [livraison privée](../../android/jade/README.md#publier-une-mise-à-jour-privée) et distinguer l’offre de l’installation.

## Origine des mains

Création originale du 26 décembre 2026 avec l’outil de dessin ImageGen intégré en mode transparent. Le PNG RGBA 1 254 × 1 254 est commun aux deux applications. Les rectangles, échelles et pivots sont dans le profil. L’instruction de production est conservée ci-dessous pour la reprise artistique. La référence reproductible du lecteur est le [PNG versionné](../../src/jade_runtime/mobile_web/r21-hands.png) de la 2.9.1. Son empreinte SHA-256 est `7ec946edc776bd1ab8fa81f69247ac40c1c9bd31923b85559a77857238bf52f5`.

<details>
<summary>Instruction envoyée à l’outil de dessin</summary>

```text
Production asset for Jade, the adult anime character in this reference. Draw ONLY 4 separate hand sprites on a fully transparent SQUARE 2×2 rigging texture atlas. Match the reference girl's existing narrow wrist, light, delicate small hand and slender fingers. Japanese 2D game illustration with soft painterly edges just like reference. Skin is extremely light warm ivory (#ffede3, almost white in the middle), gentle diffused peach shading only toward the edges (#e8aca0), very thin soft salmon skin-colored contour that melts into the shading. Simple gently rounded forms, very few interior lines, soft translucent shadows in finger webbing. Tiny natural pale nails only where appropriate. No dark outline, no wrinkles or graphic palm lines, NO photoreal hands, no shiny nail polish, no jewelry, no sleeves.
Each quadrant contains one complete separate sprite centered with clear gutters. Four matching hands at a similar scale. Exactly 5 digits per hand, anatomically correct. Each hand has a short smooth stem of bare wrist extending past the heel of the palm roughly a quarter of the cell height, wrist ends in a flat horizontal cut with NO outline at the cut. For the first 3 poses the wrist is vertical at bottom center. Soft clean edges, transparent padding all around each sprite.
TOP LEFT: friendly gentle waving hand of the character on screen left. Open palm facing viewer. Fingers point UP together in a lively gently curved relaxed grouping with only small airy gaps, delicate pinky on image left, thumb on image RIGHT angled slightly out, no stiff fan.
TOP RIGHT: back of the hand to rest on heart. Slender fingers point UP, close to each other, relaxed, naturally graduated tips, small pale nails, thumb at image LEFT tucked alongside.
BOTTOM LEFT: small cute closed cheering fist, palm side towards the viewer. Rounded arc of four curled, nestled fingers, thumb from image RIGHT resting diagonally OUTSIDE over the index and middle fingers. Relaxed little victory fist.
BOTTOM RIGHT: a graceful palm UP presentation gesture drawn IN PROFILE. Wrist enters from LOWER RIGHT of that cell pointing diagonally up-left, turns smoothly into a LONG almost HORIZONTAL hand, fingers extending to the LEFT edge of its own quadrant, slightly raised at their tips. Palm facing the sky as if balancing a tiny feather, thumb softly raised above the palm. Elegant cupped shape. This one must be seen FROM THE SIDE, not foreshortened, fingertips extend FAR LEFT not pointing at camera. No objects in palm.
Output just these four disjoint skin sprites, no text, body, labels, grid, framing or effects.
```

</details>
