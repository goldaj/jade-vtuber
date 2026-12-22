# R21 · Dynamique du buste sur téléphone

22 décembre 2026 · ART-017 et REC-071 · Android 2.7.2, code 26 et salon Web. Point de départ `develop@841cc55`. [Lot précédent](2026-12-22-codex-apparence.md).

## Pourquoi le mouvement se perdait

L’ancien contrôle validait un sommet dès qu’il bougeait de plus d’une unité dans le dessin de 3 840 × 5 000. Sur le cadrage portrait Android à 360 dp, une unité vaut environ 0,146 dp. Avec le gilet, un essai vertical franc déplaçait le tissu d’environ 6 unités, donc de moins d’un point. La respiration était encore plus faible.

Le poids de la déformation dépendait aussi de la position de chaque point par rapport à l’axe fixe du dessin. Au changement d’appui, la zone active pouvait manquer entièrement un côté du buste. Dans les poses extrêmes du contrôle comparatif, une moitié pouvait rester immobile.

## Correction

- Au chargement, repérer un sommet central du torse au repos. À chaque dessin, lire son déplacement brut dans Cubism. Le champ d’influence est ainsi solidaire du corps même si un autre haut masque cette pièce.
- Appliquer le mouvement aux sommets après les ajustements du Dressing, avant le dessin OpenGL ou WebGL. Le col, les bras, les manches et la taille gardent leur mouvement d’origine. Conserver la même réponse sur les superpositions.
- Distinguer vitesse du doigt, secousse et changements de posture. Le ressort revient en place après le geste. Un changement durable d’appui ne maintient aucune traction. Conserver la courbe respiratoire existante sur 36 secondes.
- [Tutoriel de réglage de la physique Cubism](https://docs.live2d.com/en/cubism-editor-manual/physical-operation-setting/) étudié avant modification. Séparer l’entrée, le retard, l’amplitude et le retour. Le réglage se fait au rendu mobile. Les sources du modèle, les textures, le rig, VTube Studio et la 3D sont inchangés.

## Vérification

- `SceneInertiaTest` compare les deux axes de glissement, le rebond après relâchement, les secousses sur les trois axes et en diagonale, la respiration, un hochement de tête et un appui maintenu. Essais réussis par pas de 16, 34, 50 et 80 ms.
- Essai comparatif sur le vrai r21 WebGL à pose figée. Déplacement vertical d’entrée maximale sur 160 ms, pose neutre, même cadrage de référence à 360 dp. La mesure porte sur des points du maillage à gauche et à droite du buste et exclut le déplacement de toute la scène.

| Haut | 2.7.1 | 2.7.2 |
| --- | ---: | ---: |
| Robe verte | 1,12 dp | 5,16 dp |
| Gilet | 0,86 dp | 4,65 dp |
| Pull seul | 0,91 dp | 4,82 dp |
| Robe gothique | 1,18 dp | 5,18 dp |
| Parure | 1,51 dp | 5,57 dp |

Ces chiffres décrivent l’essai sur une impulsion forte. Ils dépendent du cadrage et de la vitesse du geste. Le cycle de respiration est plus lent et plus court en amplitude.

### Rendu Android

Émulateur Android 13 isolé, 720 × 1 480, densité 2. Sonde de test hors dépôt et hors application livrée. Cinq hauts, cinq commandes, 25 différences confirmées dans les pixels OpenGL de la même pose figée avec et sans mouvement secondaire. Une impulsion tactile répétée puis relâchée, une secousse synthétique issue de deux pics du détecteur, un hochement et les deux extrêmes du premier cycle de respiration. La sonde a aussi mesuré la projection du déplacement maximum du maillage dans la vue, en dp. La respiration est donnée de bas en haut. Les gestes sont mesurés depuis le repos. Le cadrage utile est plus petit que dans l’essai WebGL.

| Haut | Glissement | Secousse | Hochement | Respiration |
| --- | ---: | ---: | ---: | ---: |
| Robe verte | 4,32 | 4,34 | 1,51 | 2,42 |
| Gilet | 3,87 | 3,88 | 1,35 | 2,16 |
| Pull seul | 4,04 | 4,05 | 1,40 | 2,26 |
| Robe gothique | 4,33 | 4,34 | 1,51 | 2,42 |
| Parure | 4,63 | 4,64 | 1,61 | 2,59 |

Ce contrôle ne sollicite ni l’accéléromètre physique ni la liaison au PC. Local partage le maillage de la parure et son coefficient de mouvement.

### Contrôle WebGL et intégration

- Contrôle complémentaire sur huit superpositions, cinq appuis et huit directions. Aucun retournement supplémentaire de triangle ni déplacement des ancrages contrôlés.
- `jade_r21_outfit_qa.py` valide 416 combinaisons. L’essai guidé à trois appuis et deux directions, distinct de la première comparaison, donne les mêmes extrêmes pour la parure et Local (5,42 à 5,91 dp). Le fichier réel est chargé en mémoire dans le test local, sans capture.
- La galerie liée au code d’habillage a été reconstruite pour les 6 400 combinaisons. Sur les 14 références, l’écart moyen maximal vaut 0,029 sur 255. Les 11 cas de transmission d’images sont contrôlés hors ligne.
- Les 15 suites JavaScript du salon et 32 tests Python ciblés, avec 46 sous-tests, passent. Le contrôle des actifs valide 101 références. Le comparatif vidéo hors dépôt emploie les deux versions de `dressing.js`, les mêmes poses r21 et deux tenues publiques. Les essais instrumentés et leurs fichiers temporaires restent hors de l’application livrée.

## Sur téléphone

Dans **Config → Application → Mises à jour**, installer Jade 2.7.2 sur place. Garder le cadrage habituel sur l’accueil. Laisser passer un cycle de respiration puis déplacer Jade vers le haut et la relâcher. Avec la réaction aux secousses active, tester horizontalement puis verticalement. Observer un changement d’appui et un hochement de tête. Comparer les robes, la maille avec et sans gilet, la parure et Local dans le Dressing et en plein écran. Vérifier les coutures, le cou et la taille. La visibilité et le naturel sur le téléphone physique restent à confirmer.

## Échanges accessibles

- **Utilisateur** · « Je ne vois pas la poitrine de Jade bouger sur les différentes tenues, en sous-vêtements ou en Local, contrairement à ce que j'avais demandé. Soit c'est pas fait, soit c'est imperceptible. Je veux que ça bouge visiblement quand je la déplace au doigt où que je secoue l'écran ou que Jade bouge elle-même, dans les différentes positions ou même en respiration idle de façon modérée »
- **Assistant** · « J’ai retrouvé le premier problème. Le mouvement arrivait bien au moteur de rendu, mais sur un écran de 360 points de large, le gilet pouvait le réduire à moins d’un point. Je vais mesurer le déplacement du tissu à l’écran, y compris après avoir relâché le doigt. »
- **Assistant** · « J’ai aussi reproduit un défaut lié aux poses. Quand Jade se déhanche, son buste se déplace dans le dessin, mais la zone animée restait centrée au même endroit. Je vais l’ancrer au torse pour que la peau, le haut et les accessoires suivent le même mouvement, quelle que soit la pose. »

Extraits de la demande et du diagnostic disponibles dans cette session. Historique partiel, sans reconstitution des échanges manquants ni horodatage individuel inventé. Images locales, identifiants, secrets et traces brutes exclus.
