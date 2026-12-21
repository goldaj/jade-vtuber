# Jade 2.4.3 · Test dynamique

## Échanges accessibles

Fil du 21 décembre 2026. Horaires de messages non disponibles. L’extrait du propriétaire reprend sa demande. Les réponses sont résumées. Les réglages du poste, journaux bruts, fichiers privés et autres conversations sont exclus.

**Utilisateur**

> Tu peux me créer une nouvelle tenue dans l'application Test dynamique, puis mettre ce que tu viens de faire dans develop dans ce nouvel encart, sans toucher aux tenues existanes. Comme ça on est sûr de ne pas casser l'actuel.

**Assistant** · J’ai repris les trois variantes du [comparatif](2026-12-21-codex-hiver-dynamique.md) dans une option de l’application Android existante. J’ai choisi B comme premier essai pour rendre visible l’indépendance des deux brins. Le propriétaire n’a pas encore exprimé de préférence entre les mouvements.

## Périmètre et provenance

Mission confiée par le propriétaire à Codex. [ART-017](../../backlog/04-PRODUCTION-2D.md) reste en cours. Départ `develop` à `2bbe73a` (2.4.2). Intégration par avance rapide de la [recherche à 7d7be59](https://github.com/goldaj/jade-vtuber/commit/7d7be59c5eae244d27a9d202cb8e3df220d507b5), puis commit Android sur `develop` sans PR. Retrouver son SHA avec `git log -1 --format=%H -S 'android:versionName="2.4.3"' -- android/jade/AndroidManifest.xml` à cette révision. Aucun changement de `main`, du salon Web, du rendu PC ni de l’installation VTube Studio.

- [Accès utilisateur](https://github.com/goldaj/jade-vtuber/blob/0e50aa8e5d2efcfef401ff4cec60e80e7d90d17f/android/jade/README.md#essayer-le-gilet-en-mouvement) dans **Config → Apparence → Tenue → Test dynamique**. `SettingsPage`, `JadeSession`, `NativeScene` et `LocalOutfit` raccordent le menu et l’aperçu à [DynamicOutfit](https://github.com/goldaj/jade-vtuber/blob/0e50aa8e5d2efcfef401ff4cec60e80e7d90d17f/android/jade/src/fr/goldaj/jade/DynamicOutfit.java). `dynamicOutfit` et `dynamicMode` conservent l’activation et le profil. Le réglage ordinaire `outfit` reste disponible en cas d’erreur. Local est toujours temporaire. Le test et son rejeu disparaissent en AR.
- [Avatar](../../../android/jade/src/fr/goldaj/jade/Avatar.java) conserve le modèle ordinaire comme propriétaire des textures 00 à 03. Le premier affichage du test crée le second rig Cubism sur le même fil EGL. Il a son MOC, sa page 04 et son état d’animation. Un seul rig dessine chaque image. Un changement A1, A2 ou B remplace uniquement le calcul textile. Sortir du test libère ce rig et la texture qu’il possède. Local conserve le contrôle de l’empreinte du MOC d’origine. La valeur de `ParamJadeOutfit` reste 3 sur le rig d’étude. Le catalogue r21 conserve ses quatre valeurs historiques.
- [Construction](https://github.com/goldaj/jade-vtuber/blob/0e50aa8e5d2efcfef401ff4cec60e80e7d90d17f/android/jade/dynamic_outfit.py) depuis `native_build.py` et [contrôle de livraison](https://github.com/goldaj/jade-vtuber/blob/0e50aa8e5d2efcfef401ff4cec60e80e7d90d17f/android/jade/check_delivery.py). La construction compare les empreintes des fichiers requis aux références du [dossier v57](../../../jade-modeling/recherche/hiver-v57/README.md) et refuse une base incompatible. L’APK contient cinq fichiers sous `assets/models/dynamic/`. Les sources PSD et CMO restent dans Git LFS. Le manifeste Android passe au code 17 en gardant le même paquet.

## Protocole et vérification distincte

Les quinze groupes de physique du personnage restent dans le moteur d’origine. Pour éviter de les appliquer deux fois, on vérifie le préfixe commun puis on extrait le ou les groupes additionnels, avec les compteurs correspondants et `Meta.Fps=60`. Le solveur Java 5-r.5 interpole les entrées entre images. À la sélection, la mise au repos utilise 60 calculs à pose constante. Dans cette révision du SDK, `stabilization()` cherche un groupe par indice de sortie alors qu’A1 a trois sorties pour un seul groupe. Le SDK installé reste intact.

Le bouton rejoue les appuis du [protocole du Lab](https://github.com/goldaj/vtube-physics-lab/blob/2135c377c996bca8ab458a0618800bf9912b6050/experiments/hiver-v57/gestes.py). Une première lecture sur rendu logiciel a révélé un ralentissement quand la durée d’image dépassait 80 ms. La version retenue emploie le temps monotone du téléphone et rejoue les échantillons intermédiaires manquants à 60 Hz. Sur une lecture complète, les 780 entrées des trois commandes physiques sont communes. Le corps rejoint progressivement sa pose normale. Les yeux, la bouche et les expressions restent pilotés par Jade. La séquence sert à comparer les tissus en situation. Les mesures image par image du film d’origine gardent leur propre protocole.

**Contrôle Codex du 21 décembre.** Émulateur Android 13 x86-64, rendu logiciel, application de test avec transport simulé hors ligne et relevés locaux des valeurs Cubism. À chaque image observée pendant le rejeu, calcul de l’écart absolu entre la maille M, le brin gauche G et le brin droit D. Les sorties sont normalisées sur [−1, 1].

| Profil | Images relevées | Maximum de l’écart M–G | Maximum de l’écart G–D |
|---|---:|---:|---:|
| A1 | 110 | 0,0000 | 0,0000 |
| A2 | 124 | 0,5097 | 0,0000 |
| B | 96 | 0,2168 | 0,5548 |

Les trois relations attendues se retrouvent dans le rendu natif. Le nombre d’images et les maxima varient avec l’échantillonnage de l’émulateur. Ces maxima ne mesurent ni une préférence visuelle ni la fluidité du téléphone. Après redémarrage, la sélection A2 a été restaurée. Après sortie, les valeurs 2, 1, 3 et 0 ont été observées successivement sur le rig habituel pour la robe gothique, la parure, Cozy hiver et la robe verte. Les commandes additionnelles se masquent.

**Contrôle de Local.** Une offre simulée annonce le MOC ordinaire et la page 04 publique comme doublure. Depuis B, le menu a présenté Local en dernier. Sa sélection a rétabli le rig ordinaire et la valeur 1, avec disparition des commandes de physique. Après retrait de l’offre, le menu a masqué Local et restauré B sur le rig d’étude. Cet essai ne lit pas le fichier privé et ne teste pas le transport réel du PC au téléphone.

## Reproduction et retour

1. Récupérer Git LFS. Exécuter `python -m unittest discover -s tests -p test_jade_android_delivery.py` et `python -m unittest discover -s tests -p test_r21_outfits.py`. Les dix contrôles ciblés passent. [LocalOutfitTest](../../../android/jade/test/LocalOutfitTest.java) vérifie aussi le tri, la restauration, l’horloge et les identifiants pendant la construction.
2. [Construire Jade](../../../android/jade/README.md) avec le SDK Java et les dépendances privées existantes. Vérifier les 37 fichiers de `next` et les cinq fichiers du test avec `check_delivery.py` après publication. L’APK de recette utilise les sources du dépôt. Les doublures réseau et les relevés restent hors du dépôt et de la livraison.
3. Dans Config, choisir le test puis rejouer à cadrage constant pour A1, A2 et B. Comparer les extrémités du ruban vers la deuxième inversion, puis la fin du mouvement. Pour retrouver le témoin A0, sélectionner **Cozy hiver**. L’installation sur le téléphone, sa fluidité et le choix esthétique restent à constater.
