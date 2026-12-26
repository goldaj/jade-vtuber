# Gestes du corps de Jade r21

[Répertoire et recette](../../docs/backlog/GESTUELLE.md) · [Passation](../../docs/operations/handoffs/2026-12-26-codex-gestuelle.md) · [Atelier de référence f122da6](https://github.com/goldaj/vtube-physics-lab/tree/f122da6ecf812ee697bd0ebc4f75bd4a033cde6f/tools/wardrobe/gesture) · [Skill de reprise](https://github.com/goldaj/vtube-physics-lab/blob/f122da6ecf812ee697bd0ebc4f75bd4a033cde6f/skills/live2d-gesture/SKILL.md)

## Choisir une action

Le r21 v60 reste le modèle de référence. Les six gestes se combinent avec les vingt variantes du visage. L’application continue à tirer A ou B indépendamment. Un geste comporte une préparation, un accent, parfois un maintien puis un retour au repos. Les temps sont exprimés en millisecondes depuis le départ du geste.

| Action | Accent | Maintien | Fin de la courbe sans maintien prolongé | À observer |
|---|---:|---|---:|---|
| [Petit coucou](01-wave.json) · `wave` | 850 | — | 2 120 | Appui décalé, épaule et coude, paume ouverte, inflexion du poignet. |
| [Paume offerte](02-offer_palm.json) · `offer_palm` | 940 | 1 400 | 2 320 | Épaule qui avance, avant-bras en raccourci et paume tournée vers l’interlocuteur. |
| [Main sur le cœur](03-hand_to_heart.json) · `hand_to_heart` | 835 | 1 250 | 2 320 | Le poignet suit la poitrine. Le contact reste en place pendant la respiration et un changement de haut. |
| [Haussement d’épaules](04-shrug.json) · `shrug` | 728 | — | 1 950 | Les deux paumes apparaissent, avec des décalages entre les épaules et les coudes. |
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

Création originale du 26 décembre 2026 avec l’outil de dessin ImageGen intégré en mode transparent. Le PNG RGBA 1 254 × 1 254 est commun aux deux applications. Les rectangles, échelles et pivots sont dans le profil. L’instruction de production est conservée ci-dessous pour la reprise artistique. La référence reproductible du lecteur est le PNG versionné.

<details>
<summary>Instruction envoyée à l’outil de dessin</summary>

```text
Production texture atlas for an original Live2D anime character. Generate ONE clean square transparent PNG containing exactly FOUR isolated hand sprites, laid out on an invisible 2x2 grid, centered within their separate quadrants with generous transparent spacing. Just four drawings of the SAME adult woman's slender RIGHT hand and short stub of bare wrist. All wrists point straight DOWN and end with the same width, just a short length of forearm below the palm, cut level at bottom with no outline across wrist cut so it can connect to an articulated arm. Each sprite fully within its own quadrant, no overlap, no grid lines, no captions. Natural graceful, petite hands in a premium VTuber illustration style. Pale luminous warm ivory skin, very light peach (#ffeadc), rosy soft shading (#edb7a5) on fingertips and palm base. Fine muted reddish brown outlines, tiny natural pink nails, tasteful soft painterly gradients and subtle luminosity. Simple confident line work that reads at small screen size. No gloves, no jewelry, no sleeves, no background, no drop shadow.
TOP LEFT: friendly waving OPEN PALM towards viewer. Fingers pointing UP, four fingers extended slightly spread, thumb on image RIGHT. Exactly five digits.
TOP RIGHT: back of the hand visible, four elongated fingers pointing UP relaxed and close together slightly bent, thumb on image LEFT. Graceful gesture to place on chest. Soft nail detail.
BOTTOM LEFT: small cheerful raised relaxed closed FIST from palm side, four fingers naturally curled and thumb closed OVER them. Wrist vertical.
BOTTOM RIGHT: palm-up OFFERING gesture, foreshortened perspective, view from slightly above of an open cupped hand presenting a gift directly towards viewer. Empty, relaxed fingers bending toward viewer, palm visible. Wrist pointing DOWN.
All four in identical style, cutout textures on transparent alpha, without a colored matte or check pattern. No other objects.
```

</details>
