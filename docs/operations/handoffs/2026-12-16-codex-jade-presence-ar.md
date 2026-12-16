# Jade en AR · Garder les pieds au même endroit dans la pièce

Le 16 décembre 2026, Codex a repris le suivi de caméra sur `feat/jade-3d-ar-lite` depuis `develop` à `1e742881247f4425c094109e80891f734f8fe282`. La révision de livraison et les résultats CI sont ceux de la demande d’intégration de cette branche. **J3D-07 et J3D-10 restent en recette.** Le GLB de la [PR 78](https://github.com/goldaj/jade-vtuber/pull/78), les appuis animés de Jade et le modèle 2D sont inchangés.

## Échanges accessibles

**Propriétaire.** Le placement doit se faire au doigt. Une fois placée, Jade conserve sa position et sa direction pendant qu’on s’approche, qu’on recule et qu’on passe derrière elle.

**Assistant.** Le [premier essai du salon](2026-12-11-codex-salon-ar-jade.md) avait vérifié un tour à rayon et inclinaison constants sur un sol contrasté. La vérification physique restait ouverte.

**Propriétaire.** Après la livraison du modèle, il signale qu’à la différence de Moka, Jade est mal fixée et qu’on ne peut pas s’en approcher, s’en éloigner ou en faire le tour. Il demande de rétablir la sensation de présence dans la pièce.

**Assistant.** Reprise du calcul de caméra, comparaison sur des parcours identiques et contrôle du rendu du salon. Un défaut supplémentaire est apparu dans la simulation meublée à 286°, face à la bibliothèque. Une orientation reçue une image trop tard a permis de reproduire le blocage. Une seconde mesure des mêmes pixels peut désormais le corriger. Aucune validation sur le Redmi n’a été reçue pour cette version.

Cette synthèse distingue les rôles et les étapes accessibles dans l’échange de travail. Elle ne reconstitue pas les tours absents et ne leur attribue pas d’heure. Aucun intérieur privé, enregistrement du téléphone ou identifiant personnel n’est inclus.

## Diagnostic et réalisation

L’ancre pouvait rester numériquement fixe alors que la dernière position mesurée de la caméra ne changeait plus. L’ancienne recherche dépendait de petits motifs au sol, à une seule échelle. Quand le téléphone se redressait, les rotations continuaient mais le déplacement apparent de Jade devenait incohérent avec le déplacement du téléphone.

La relecture du suivi Lite d’AR Pet à `25c1d49` a porté sur la recherche à plusieurs résolutions, l’estimation de hauteur, les repères du décor et la comparaison des variations de vitesse. L’adaptation conserve le mode fixe. Elle n’ajoute ni navigation, ni serveur de cartographie, ni dépendance à ARCore.

- [Worker](../../../src/jade_runtime/mobile_web/ar-lite-worker.js) — recherche par corrélation sur une pyramide d’images, validation des déplacements communs en trois dimensions et conservation des profondeurs estimées par parallaxe. Les vues de référence sont bornées et celle du placement reste protégée.
- [Projection](../../../src/jade_runtime/mobile_web/ar-lite-core.js) et [salon](../../../src/jade_runtime/mobile_web/ar-lite.js) — association des capteurs aux images dans les deux ordres d’arrivée, prise en compte du pivot du poignet et vérification facultative de l’échelle. Une orientation tardive doit améliorer le recalage sur les mêmes détails avant que la pose soit corrigée. La translation mesurée reste indépendante de la commande de placement.
- [Interface](../../../src/jade_runtime/mobile_web/salon.html) et [style](../../../src/jade_runtime/mobile_web/jade-theme.css) — le bandeau donne la distance horizontale approximative à Jade et le nombre de repères. La hauteur se règle pour le prochain placement. Le mode dégradé demande de viser à nouveau le sol.

[Architecture et sources techniques](../../architecture/JADE_3D_AR_LITE.md) · [Critères J3D](../../backlog/JADE_3D_AR_LITE_US.md) · [Commandes de recette](../../../jade-modeling/3d/qa/RECETTE.md#tester-lancrage-du-salon-ar)

## Vérification séparée de la réalisation

Les tests s’appuient sur les sorties du worker livré et sur les pixels du GLB dans le salon. Une référence de caméra connue sert à mesurer l’erreur. Les déplacements de cette référence restent inaccessibles au calcul de position.

| Contrôle local | Observation |
| --- | --- |
| [Pièce simulée](../../../tests/mobile_ar_lite_presence_test.js), image de 90 × 160 | Au repos avec bruit pendant 60 s simulées, écart maximal de 9 mm. Sur des pas de 4 cm et une levée de 6 cm, écart maximal de 5 mm. |
| Approche de 2,40 m à 65 cm et retour | Erreur maximale de position de 2,3 cm. Avec la partie basse de l’image masquée pendant une autre approche, 6,5 cm. Des repères triangulés prennent le relais sur 27 vues. |
| Orbite avec retard variable et pivot avec 87 ms de retard | Respectivement 1,40 et 1,01 pixel d’analyse d’erreur maximale de projection du point au sol. Le cas inverse, image précédant l’attitude, est testé à trois endroits d’un arc. |
| [Salon Chromium](../../../tests/mobile_ar_lite_browser.cjs), GPU Windows | Modèle animé, 180 étapes de 2°, contrôle du dos, perte et reprise, replacement tactile et cache. Sur ce sol simulé, erreur horizontale maximale de caméra de 6,9 cm. À 2,17 m, 1,05 m puis au retour, hauteur mesurée de 305, 506 et 305 pixels. |
| Passage supplémentaire dans un salon 3D local | 270 vues distinctes, approche du tapis, tour complet et recul. Ancre et cap inchangés. Écart maximal de projection du point au sol de 3,6 pixels CSS dans la vue mobile. Écart maximal de position de caméra de 12,1 cm. La vidéo assemblée à 15 images/s illustre la géométrie, elle ne mesure pas la cadence du téléphone. |
| Non-régression | Trois suites AR, douze tests du lecteur et trente-trois tests de la passerelle passent. Les empreintes des trente sources et les vingt et un clips correspondent. Le [workflow 3D](../../../.github/workflows/jade-model-3d.yml) rejoue les parcours numériques puis le salon. |

### Vidéos enregistrées

Le banc [Freiburg 1](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/download) utilise une image admissible sur trois, les [paramètres optiques publiés](https://cvg.cit.tum.de/data/datasets/rgbd-dataset/file_formats), les rotations de référence, une hauteur initiale et les accélérations préparées par le banc AR Pet. Chaque ligne compare la même entrée à `1e74288` et au correctif. La mesure porte sur le centre de la caméra. Les pertes conservent la dernière mesure dans le calcul d’erreur. P95 indique l’erreur que 95 % des observations ne dépassent pas.

| Séquence | Positions avant | Positions après | Médiane avant → après | P95 après | Plus longue perte après |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sol, `floor` | 75/405 | 400/405 | 42,1 → 9,3 cm | 18,6 cm | 5 images |
| Pièce, `room` | 38/454 | 451/454 | 121,5 → 33,6 cm | 64,1 cm | 3 images |
| Translations, `xyz` | 266/266 | 266/266 | 21,4 → 2,1 cm | 9,8 cm | 0 |
| Pivot, `rpy` | 6/240 | 239/240 | 6,7 → 10,5 cm | 36,6 cm | 1 image |
| Bureau, `desk` | 24/205 | 205/205 | 47,7 → 13,3 cm | 25,4 cm | 0 |

La médiane se dégrade sur `rpy`. Le centre physique se déplace peu sur ce trajet et l’ancien suivi gardait une position figée pendant 202 images consécutives. Le nouveau calcul retrouve presque toutes les images mais confond encore certains pivots avec une translation. Sur `room`, la plus grande erreur atteint 78,3 cm. Le nombre de poses retrouvées ne garantit donc pas la précision.

La PWA estime le champ de vision. Sur un téléphone sans accélération utilisable, une table occupant tout le premier plan peut donner une mauvaise échelle. Le banc filmé dispose d’axes et d’une focale mieux connus. La recette sur téléphone est indispensable.

## Essai à reprendre sur le Redmi Note 13

1. Ouvrir une nouvelle session du salon. Activer AR, régler la hauteur de l’objectif dans **Placement** et toucher un motif identifiable à environ deux mètres sur le sol. Utiliser une zone de passage dégagée.
2. Observer une minute sans avancer, puis pivoter sur place. Repérer un éventuel glissement des chaussures, une perte annoncée ou un changement du cap de Jade.
3. Avancer jusqu’à un mètre environ, revenir puis effectuer un tour complet. Le cadrage doit grandir puis diminuer et laisser voir les deux profils et le dos. Vérifier le point d’appui en revenant au départ.
4. Redresser le téléphone vers le visage et retrouver le sol. Masquer brièvement l’objectif, le dégager puis vérifier le retour sans toucher. Un nouveau toucher doit être le seul changement volontaire de placement, avec la commande de recentrage.
5. Contrôler l’arrêt sur verrouillage et la reprise avec un nouveau toucher. Relever le type de sol, la lumière, la durée de perte, la dérive au retour, la fluidité et la chauffe. Les images de la pièce restent privées.

La recette matérielle reste ouverte. Aucune fusion supplémentaire sur `develop` ou `main` n’est incluse dans cette intervention.
