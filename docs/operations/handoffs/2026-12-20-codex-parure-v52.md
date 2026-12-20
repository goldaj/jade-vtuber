# Jade 2.2.1 · Parure sauge v52

**Codex · 20 décembre 2026 · ART-017 en cours.** Départ de `develop` à `95ee82f`. Suite du [premier lot de tenues](2026-12-20-codex-tenues-live2d.md) et de [la livraison de Jade 2.2.0](2026-12-20-codex-jade-unifiee.md). La correction de la parure est distincte des validations encore ouvertes sur le mouvement et les autres silhouettes.

## Échanges accessibles

Résumé partiel des décisions du 20 décembre, sans horaires individuels. Les travaux privés, les réglages locaux, les pièces jointes de recherche, les messages non récupérables et les journaux techniques sont exclus.

- **Propriétaire** · Accepte le lot livré et rappelle « il faut retenir Jade a une poitrine assez modeste ». Demande d’harmoniser le buste en parure avec celui de la robe verte et de conserver le travail du tissu.
- **Codex** · Propose une silhouette réduite.
- **Propriétaire** · Valide le volume. Demande une nouvelle étude des reliefs puis rejette l’essai suivant, redonne la première étude et souhaite choisir entre les versions avant toute suite.
- **Codex** · Compare les deux études sur le même avatar et relève deux raccords à corriger sous les bras.
- **Propriétaire** · « pour la version sous-vêtement, prends la version de gauche. »
- **Codex** · Conserve cette étude, corrige les réserves latérales et livre la nouvelle découpe à la place du choix existant.

## Réalisation

Le paramètre `ParamJadeOutfit` conserve les valeurs 0 pour la robe verte initiale, 1 pour la parure et 2 pour la robe rétro gothique. Les préférences existantes restent valides. Jade garde les pieds nus en parure. Le [brief de parure](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/parure.json) conserve les proportions de référence. La [fiche de la robe](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/nocturne.json) reste disponible.

La commande [`revise` de VTube Physics Lab](https://github.com/goldaj/vtube-physics-lab/tree/f80a83152ddd15e03b2bcf6650017aeb78f4604b/tools/wardrobe) renseigne la feuille de retouche des deux bretelles, du haut et du bas. Le [patron](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/patron.json) conserve les repères et les 18 autres pièces. Les lignes latérales du panneau supérieur ont été prolongées pour éviter les deux angles sous les bras. Les cellules visibles changent sur deux maillages. Le [CMO3 v52](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_r21_v52_tenues.cmo3) a donc été exporté dans l’éditeur Cubism PRO 5.3.05 en SDK 5.0 à l’échelle 1/1. Pour rééditer la v51, récupérer la révision `95ee82f`, y compris son PSD de parure.

Le [manifeste](../../../jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json) sert le MOC3 `610e9f20ac05`, ses informations d’affichage, les quatre pages mobiles précédentes et la page 04 `f75294252aa2`. La [liste des six binaires publics](../../../src/jade_runtime/mobile_gateway.py) reflète le nouvel export. Le [manifeste Android](../../../android/jade/AndroidManifest.xml) garde le même paquet et passe au code 8.

## Reproduction et contrôle indépendant

Utiliser la [procédure du lot initial](2026-12-20-codex-tenues-live2d.md#reproduction-du-lot) avec le Lab à `f80a831`, les sources Git LFS et le patron courant. La base d’assemblage reste le modèle v50.1. Utiliser de nouveaux dossiers, le nom `Jade_r21_v52` dans VTube Studio et le tag `tenues-v52` pour la commande `runtime`. La réimportation du PSD et la protection des couleurs suivent [la méthode Cubism](https://docs.live2d.com/en/cubism-editor-manual/psd-re-import/) et [les options d’export](https://docs.live2d.com/en/cubism-editor-manual/export-moc3-motion3-files/).

- Deux assemblages génèrent les mêmes octets pour le CMO3, les deux PSD et l’atlas de travail. Le Core retrouve 121 maillages, 53 paramètres et 5 pages. Les contrôles portent sur 12 poses fixes et 36 images de sélection. Les écarts maximaux mesurés sont de 0,00082 pixel en position et 0,00012 pixel dans la texture.
- À cadrage identique de face, les deux rendus des robes sont identiques à ceux de la v51. La parure diffère. Le modèle garde le repos, les vingt gestes, quinze groupes de physique et les trois expressions. Le contrôle des références et des empreintes couvre 438 entrées et 101 références sur trois paquets.
- [Recette Web locale](../../../tools/jade_r21_outfit_qa.py) avec le vrai moteur de rendu et le menu Config. Les deux coiffures et les trois tenues, 24 demandes successives, la restauration après rechargement en robe gothique puis en parure et le refus d’un identifiant inconnu sont contrôlés. Les 28 maillages concernés respectent les visibilités. Les tests Python ciblés donnent 87 réussites, 169 sous-tests réussis et un cas ignoré.
- Le ZIP VTube Studio est reproductible. Les fichiers installés dans le nouveau profil ont passé la relecture des cinq commandes et le contrôle du Core. Le profil antérieur est préservé. Il reste à observer les animations en situation réelle et à généraliser à un autre avatar quand le propriétaire le demandera.

La [publication privée](../../../android/jade/README.md#publier-une-mise-à-jour-privée) utilise le même certificat après intégration sur `develop` et vérification. La disponibilité d’une mise à jour ne confirme pas son installation sur le téléphone.
