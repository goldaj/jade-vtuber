# DEV-101 · Mouvement des bras et habillage en 2.9.3

**26 décembre 2026 · Codex** · Base `develop` 26c69c24dbe2ac8600bc12ae84c5c217fca0327b. La révision de référence est celle qui ajoute cette passation avec le manifeste 2.9.3 (32). La retrouver par `git log --diff-filter=A -- docs/operations/handoffs/2026-12-26-codex-bras.md`. Intégration directe sur `develop`. [Six pilotes](../../backlog/GESTUELLE.md), [procédure](../../../jade-modeling/gestures/README.md), [REC-071](../../backlog/02-RECETTE.md) à valider sur téléphone par le propriétaire.

## Échanges accessibles

- **Propriétaire** — Après avoir accepté les corrections des mains, signale encore l’effet de rotation de pantin. Demande une flexion naturelle des bras sur la base Local et des vêtements qui suivent le geste.
- **Propriétaire** — Demande la réutilisation et l’amélioration des outils, logiciels et skills, ainsi qu’une passation. Autorise des captures de la tenue privée à condition de les conserver localement hors GitHub.
- **Assistant** — Étudie le décalage entre segments, la hiérarchie des déformateurs et les plis. Reprend les six mouvements et les lecteurs, associe chaque matière au même squelette et compare les deux versions à cadrage et cadence identiques. Distingue la recette numérique, les captures et l’acceptation sur l’appareil.
- Synthèse des échanges disponibles pour ce lot, sans horaire individuel fiable. Les éléments privés, les sorties brutes et les dialogues antérieurs déjà indexés sont exclus.

## Points de reprise

- **Jade** · `jade-modeling/gestures/01…06` et `r21.json`. Épaule, coude, raccourci de l’avant-bras et poignet décalés. Le coude suit une courbe pendant la montée et la descente. L’atlas de main reste inchangé. Le raccord de la paume offerte utilise la projection des bandes de la main. Un essai ajoutant une rotation locale des bandes pliait certains triangles au retour en plan serré, il a été écarté.
- **Montage** · [VTube Physics Lab cfa0b4c](https://github.com/goldaj/vtube-physics-lab/tree/cfa0b4cf6e753e72d17584ce3836f43fb82e6b53/tools/wardrobe/gesture). Déformateur commun au bras et à ses couches. Le maillage source est déformé avant la découpe des panneaux. Courbes `flow` avec passage continu, compression au creux du coude et inertie propre à chaque manche. Recompiler `r21-joints.json` et recopier `articulation.js`, `MotionRig.java` et `MotionPlayer.java` ensemble avec `tools/build_r21_gestures.py`. Aucun changement de dessin, de CMO3, de MOC3, de prompt, de voix ou de contrôles du visage.
- **Références étudiées** · [Décalage des mouvements](https://www.awn.com/tooninstitute/lessonplan/overlapping.htm), [déformateurs Live2D](https://docs.live2d.com/en/cubism-editor-tutorials/deformer/) et [plis des tissus](https://www.clipstudio.net/how-to-draw/archives/157926).
- **Diagnostic réutilisable** · Le Lab exporte `motion-2d/v1` avec `gesture_lab.py trace`. Utiliser un lecteur compatible en local, option `--chain R.shoulder,R.elbow,R.wrist` sur chaque paire de traces. Pas de dépendance supplémentaire en production. `tools/jade_r21_gesture_qa.js` distingue base Local, gilet, cache-cœur et accessoires si la matière est disponible. La production de planches standard refuse toutes les combinaisons Local.

## Passe de validation distincte

Codex a relu le rendu sur Chromium, comparé les deux lecteurs et fait tourner l’instrumentation Android 13 isolée. Les 10 intentions et 20 variantes, les six gestes, leurs miroirs, le maintien et les choix du dressing conservent leurs interfaces.

| Essai | Résultat et portée |
|---|---|
| Comparaison 2.9.2 et 2.9.3 | Même durée, 452 images par version à 30 i/s. Analyse des transitions et du retour de chaque geste. Sur les centres de référence du bras droit, échantillonnés toutes les 20 ms, le pic d’accélération 2D du poignet baisse de 29 à 43 % selon le geste. Mesure sensible au pas, avant application de la caméra et des corrections de contact du lecteur. |
| Lecteurs sur l’export réel | 332 événements, 24 126 615 valeurs comparées, écart maximal des sommets inférieur à 0,001 px. |
| Dressing et gestes | `--mode all --step 25` avec matière locale. 51 840 assemblages inventoriés, 18 classes de bras et 78 silhouettes basses. 87 588 poses de contrôle sur représentants, 4 996 contacts, 58 raccords de repos, 4 944 paumes en supination. Aucun échec des contrôles géométriques. La matrice de poses est échantillonnée. |
| Scène | 120 poses, 100 transitions, 10 interactions et quatre tenues publiques. Inclut les angles de tête −30° et +30°. |
| Tests logiciels | 42 tests Python ciblés et les 25 suites JavaScript de Jade. Construction Android 32 et instrumentation hors ligne. |
| Émulateur | Six gestes, maintien, interruption, couches croisées, réception Live avec audio synthétique, 15 captures publiques relues. La vitesse d’un émulateur logiciel ne mesure pas la fluidité sur téléphone. Local a été contrôlé dans le lecteur Web sur le PC. |

## Publication et suites

Contrôler le SHA distant, l’offre privée officielle et sa signature séparément de l’installation. Garder les captures locales hors Git. Ne pas publier l’APK de recette. [Essai sur téléphone](../../backlog/GESTUELLE.md#essai-sur-téléphone) pour valider la continuité perçue des doigts, le retour de la manche rose et la flexion sous le gilet. Les dessins de main restent des poses distinctes et se remplacent de tranche. L’essai réel reste à faire. Les 18 gestes suivants restent en P1.

Pour revenir aux courbes antérieures, restaurer ensemble le profil, les six gestes et leurs lecteurs à la base de cette passation. Pour un téléphone déjà mis à jour, produire une version corrective avec numéro supérieur et même signature selon la procédure Android.
