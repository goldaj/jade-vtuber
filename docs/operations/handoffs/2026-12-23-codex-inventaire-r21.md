# Relais de Sol sur la PR 81 · 23 décembre 2026

**Mission Codex** · [PR 81](https://github.com/goldaj/jade-vtuber/pull/81) de `develop@4197784` vers `main@5241fa1`. Le propriétaire autorise cet alignement, puis la conservation de ces deux branches uniquement. Aucun déploiement, redémarrage, essai payant ou publication Android. REC-071 reste ouverte pour le téléphone. Aucune carte ne change de statut.

## Diagnostic

Le [contrôle 3D en échec](https://github.com/goldaj/jade-vtuber/actions/runs/51281962244/job/158411561719) s’arrête sur `Jade_r21_mobile.model3.json`. Défaut reproduit sur une copie détachée de `4197784`. La [référence 3D](../../../jade-modeling/3d/reference/r21-channels.json) datait de `874828e` et suivait la v50.1. Le mobile charge le MOC v60 avec les paramètres de physique v58. Les [livraisons des tenues](2026-12-22-codex-socquettes.md) précèdent la consigne documentaire GOLD-R&D. La mise à jour des consignes ne modifie aucun exécutable.

## Contrôles sur le poste

Windows, Python 3.11.1, Cubism Core 5.0.0 local en lecture, Node 24.22.3. Les objets MOC et GLB sont vérifiés avec leurs identifiants LFS. Le Core reste hors Git. Deux extractions natives v60 identiques avec [inventory.py](../../../jade-modeling/3d/reference/inventory.py). Comparaison avec le MOC v50.1 relu par le même Core et avec les deux jeux de sources Git.

| Mesure | v50.1 | v60 | Résultat |
| --- | ---: | ---: | --- |
| Maillages et paramètres | 99 et 52 | 157 et 62 | Aucune perte de paramètre. Minimum, valeur par défaut et maximum identiques pour les 52 anciens. |
| Mouvements et courbes | 21 et 224 | 21 et 224 | Repos de 36 secondes et dix paires A/B identiques. Les 30 paramètres pilotés restent présents. |
| Expressions et usages | 3 et 18 | 3 et 18 | `Smile`, `Sad` et `Angry` inchangées, six paramètres. |
| Physique, groupes et entrées | 15 et 90 | 23 et 114 | Les 15 premiers groupes sont identiques, y compris les sorties. Huit sorties supplémentaires. Aucun canal de fichier absent du MOC. |

- Les huit groupes ajoutés prennent chacun `ParamJadeWeightShift`, `ParamBodyAngleZ` et `ParamBodyAngleX` en entrée. Chaque sortie varie de −1 à 1 avec un neutre à 0. Elles commandent la maille, deux liens, les deux ourlets, deux bijoux et la dentelle. `ParamJadeOutfit` (0 à 4) et `ParamJadeHairAccessory` (0 à 2) sont les deux sélecteurs 2D. Le [lecteur](../../../src/jade_runtime/mobile_web/avatar.js) les applique avant la mise à jour du modèle. La composition des poses à l’exécution est distincte des courbes des fichiers.
- 26 références sur 30 restent identiques. Le MOC, le fichier de physique, le manifeste et `avatar.js` expliquent les quatre écarts. Les six atlas du manifeste v60 ont également été vérifiés contre Git LFS.
- Pour chaque entrée de `FileReferences.Motions`, recalcul en mémoire avec [bake_clip](../../../jade-modeling/3d/motion/bake.py) et `retarget.bind` sur les nœuds du GLB livré. Comparaison avec [clip_tracks](../../../jade-modeling/3d/motion/check_bake.py) par nœud et propriété. Les temps, valeurs, interpolations et métadonnées des 274 pistes des 21 clips concordent. 27 paramètres animés, trois appuis maintenus au neutre dans `Idle`. Aucun changement de GLB ni de calibration.
- [Procédure de reproduction](../../../jade-modeling/3d/README.md#vérifier-une-nouvelle-version-mobile). `check_source.py` réussit avec le MOC complet puis avec son pointeur LFS et le GLB complet. Un manifeste altéré dans une copie jetable est bien refusé. `check_bake.py --complete` confirme les 1 081 échantillons du repos, sans dérive des chevilles. La préparation des 26 poses de `jeu-parametres.py` ne signale aucun paramètre manquant.
- Contrôles locaux de l’iris, des lèvres, de la frange et de la mâchoire réussis. Les trois suites AR et les 15 tests du lecteur passent. `check-breath.js --drape 5` vérifie sept respirations, les vingt gestes et le contact des pieds. La reconstruction du lecteur laisse le fichier distribué identique. Pour les contrôles d’image, le Python du poste fournit Pillow 12.3.0 et NumPy 2.4.6. La [CI 3D](../../../.github/workflows/jade-model-3d.yml) utilise ses versions épinglées.

## Deux défauts des tests révélés par la CI

Après `4839df8`, le contrôle d’inventaire passe. Deux scénarios de la PR demandent encore une correction dans les tests.

- **[Ouverture du salon AR](https://github.com/goldaj/jade-vtuber/actions/runs/51288866539/job/158434685624)**. Le formulaire contient désormais quatre boutons, dont un seul de soumission. Le [scénario Playwright](../../../tests/mobile_ar_lite_browser.cjs) cible ce dernier. Reproduction locale de l’ambiguïté, puis dépassement des 30 s de chargement lors de l’essai en rendu logiciel Windows. Essai complet réussi avec les mêmes assertions et `JADE_AR_QA_GPU=d3d11` sur le PC, Playwright Core 1.66.0 et Chromium associé. Caméra synthétique, rotation à 360°, erreur maximale de 6,9 cm et retour à 0,3 cm. La silhouette passe de 305 à 509 puis 305 pixels. Aucun décalage entre les mesures et les images simulées. La CI Linux conserve son rendu logiciel.
- **[Démarrage tardif de Discord Live](https://github.com/goldaj/jade-vtuber/actions/runs/51288866875/job/158434687724)**. Le délai de 60 ms de la doublure commençait avant la connexion. Le fournisseur accordait ensuite 50 ms pour l’ouverture. Avec 25 ms de connexion simulée, la réponse arrivait trop tôt. Dans le [test du fournisseur](../../../tests/test_discord_live_provider.py), la doublure programme désormais la réponse après l’expiration réelle du délai d’ouverture. Les assertions portent aussi sur la séquence unique `session.start` puis `session.close`. Essais réussis avec 0 et 25 ms de connexion simulée, 18 tests du fournisseur réussis. Aucune connexion externe à Discord ou OpenAI pour ces essais.

Sur le clone de travail du PC, les 483 fichiers du manifeste artistique et les 102 références des trois paquets sont conformes. Les deux tests Web de connexion et de cycle de vie passent aussi. Les résultats GitHub du dernier commit de la [PR 81](https://github.com/goldaj/jade-vtuber/pull/81/checks) font foi pour la décision de fusion.

## Décision de livraison

La seule donnée modifiée est l’inventaire généré. Les autres fichiers de ce correctif concernent les scénarios de test et la documentation de reprise. Vérifier les contrôles GitHub du dernier commit sur `develop` et de la PR avant d’avancer `main`. Puis comparer les deux SHA locaux et distants et conserver `develop` comme branche de travail. [Règles de maintenance](../../handbook/BRANCH_MAINTENANCE.md).

Le contrôle confirme la compatibilité des sources animées et du GLB. Il ne valide ni une nouvelle apparence en AR ni un ressenti sur téléphone. Les tests n’exigent pas de lancer l’application ou d’installer un APK.

## Échanges accessibles

Résumé par rôle du 23 décembre 2026. La séance de Sol est connue par la PR et son commentaire, sans transcription privée ni reconstitution des tours manquants.

- **Sol, sur la PR** — le test 3D requiert le MOC et le Core natif. Vérifier les correspondances avant de régénérer l’inventaire et attendre la qualification de la CI.
- **Propriétaire** — reprendre sur le PC, conserver uniquement `main` et `develop` au même niveau et préserver Jade en cours sans redéploiement.
- **Codex** — reproduction dans une copie isolée, comparaison des deux rigs et des pistes, mise à jour de la référence et contrôle de la PR.
