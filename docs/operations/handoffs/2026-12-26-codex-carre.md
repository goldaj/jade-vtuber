# REC-055 · Carré long en mouvement · 26 décembre 2026

## Échanges accessibles

- **Propriétaire** — Demande de donner plus de souplesse au carré fleuri et de faire vivre séparément davantage de brins. Souhaite un outil réutilisable comparable à la physique des vêtements, en reprenant l’existant. Précise ensuite avec une capture en trois-quarts que les cheveux doivent accompagner toute la tête. Confie la fin des vérifications à l’assistant.
- **Assistant** — Identifie les deux rectangles peu articulés et le recouvrement de l’iris à la rotation. Reprend les ancrages de la pose courante, dégage la frange aux deux extrêmes, sépare les longueurs et ajoute un atelier de réglage. Présente un comparatif sur le vrai modèle et les captures Android.
- **Portée** — Synthèse des messages accessibles de ce lot. Les images du propriétaire, essais locaux, identifiants, données du modèle privé et sorties des outils sont exclus. Cette note n’atteste aucune validation du propriétaire sur son téléphone.

## Reprendre la fabrication

Départ sur `develop` à `6e762bc4`. La [procédure](../../../jade-modeling/hair/README.md) contient les tutoriels, le profil, la recette Web, le studio privé et la comparaison. L’outil spécialisé est dans [VTube Physics Lab](https://github.com/goldaj/vtube-physics-lab/tree/f7e55ea8e93f312e7fdc0f799d2a8adc3617e78c/tools/wardrobe/hair), avec `live2d-hair`. Le comparateur générique compatible avec `motion-2d/v1` ajoute `--strands`. Aucune dépendance au référentiel commun à l’exécution.

La correction porte sur la vue des sommets du carré dans l’application. Les sélecteurs de barrette et de tenue restent indépendants. La première approche par translation de sections donnait des replis. Les sections tournent maintenant selon la courbe. L’écart de suivi près de l’œil venait du mouvement relatif de la frange par rapport au visage, visible même sans balancement. La correction d’angle précède les ressorts, y compris pour le nœud. La silhouette, les yeux et le nez de Jade ne changent pas.

## Vérifications avant livraison

| Périmètre | Résultat et limites |
|---|---|
| Modèle r21 v60 et salon Web | 1 490 mises à jour de la géométrie sous le Core, de −30° à +30°, 20 variantes, six gestes, quatre tenues publiques réparties sur les scénarios. Déplacement, secousse, pause et retour depuis la coupe classique. Aucune inversion dans les cinq panneaux. Écart de racine à sa pose de base nul. Déformation relative maximale des segments libres de 4,61 %. Ces mises à jour ne sont pas toutes des captures. |
| Regard | Chaque pose a trois rendus, les yeux ouverts. Sur les quinze poses pilotées par le regard, la plus grande fraction de pixels bleus d’un iris perdue par rapport au témoin sans panneaux de cheveux est passée d’environ 50 % à 0 %. Sur dix-huit poses supplémentaires réglées aux limites de rotation (±30° avec trois hauteurs et trois inclinaisons), elle est passée d’environ 76 % à 0 %. Cette mesure ne porte ni sur les cils ni sur les paupières. |
| Inertie et atelier | 21 réponses dont dix rubans libres. Sur la rotation isolée, dispersion quadratique des décalages de pointe d’environ 10,8 pixels modèle. La trace conserve une cible animée par point. Atelier hors ligne contrôlé dans Chromium avec atlas, contexte, modification, réinitialisation et export. |
| Java et JavaScript | Lecteurs et données recompilés à l’identique. Échantillon de 180 étapes sur la même entrée, dont désactivation et reprise, 1 137 366 coordonnées, même topologie et écart maximal nul. Le flux tactile du téléphone et celui du navigateur sont distincts. |
| Android | Version de recette 2.9.4 (33) construite depuis le code du lot. Émulateur Android 13 isolé et hors ligne. Contrôle du chargement, de la taille des buffers, du glissement, de la secousse, du retour à la coupe classique et des gestes. Après réinstallation de l’APK de test avec une nouvelle signature temporaire, Android refusait la réécriture des captures de l’ancienne installation. Nettoyage des seules données de l’application de recette dans cet émulateur, puis passage complet réussi. L’APK de test ne sert pas à la publication. |
| Livraison | Les tests du chargeur vérifient la concordance du MOC et le repli si le paquet est absent ou incompatible. Le contrôle de livraison vérifie les dix brins du paquet intégré et la correspondance avec le MOC. |

Les 24 scripts de test du salon mobile sont passés. La vérification des 483 fichiers du manifeste et des 102 références de modèle ne signale aucun écart. La suite Python Windows a recensé 1 533 tests dont six ignorés. Douze tests utilisant Git ont dû être rejoués dans un processus neuf après la perte d’une variable de configuration Git vide dans l’environnement de la suite. Ils ont tous réussi à la reprise sans modification des tests ni de la configuration du poste.

## Reste à valider

[REC-055](../../backlog/02-RECETTE.md#rec-055--coiffure-r21-en-conversation) reste ouverte pour la fluidité sur téléphone, les raccords et le ressenti en conversation, en Accueil et en plein écran. Comparer les deux coupes à cadrage constant, avec et sans barrette, incliner, secouer et interrompre le geste. La scène 3D et l’export brut pour VTube Studio ne portent pas cette extension. Brouillons et rapports du personnage restent hors Git. L’offre privée et l’installation sur l’appareil sont deux étapes séparées.
