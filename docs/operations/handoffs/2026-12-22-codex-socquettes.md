# Assemblages du dressing · 22 décembre 2026

**Jade 2.8.1 · code 28 · r21 v60**. Base officielle `develop@6209332`. Suivi [ART-017](../../backlog/04-PRODUCTION-2D.md) et [REC-071](../../backlog/02-RECETTE.md). La confirmation visuelle sur le téléphone du propriétaire reste ouverte.

## Échanges accessibles

Extraits du fil Jade résumés par rôle, dans l’ordre des échanges. La date de travail est connue. Les horodatages individuels sont incomplets. Les captures originales, les données privées et les sorties brutes restent hors de ce journal.

- Propriétaire — les socquettes recouvrent les jambes. Précision sur le défaut, « Sur l'ouverture ».
- Assistant — séparation des revers et du devant sur chaque cheville. Contrôle du modèle exporté et du dressing.
- Propriétaire — avec Cozy et les ballerines roses sans socquettes, les orteils passent devant la chaussure. Vérifier tous les assemblages.
- Assistant — reproduction du défaut, correction du classement des panneaux, de la peau peinte dans les Salomés et de la partie de pantalon qui disparaissait avec une ceinture de remplacement. Comparaison des deux lecteurs.

## Réparer à la source

- La [méthode de découpe Cubism](https://docs.live2d.com/en/cubism-editor-tutorials/psd/) s’applique aux pièces qui doivent passer de part et d’autre d’un membre. Chacune des deux ouvertures a un revers `ROSE_SOCQUETTE_DOS` derrière le mollet et une face `ROSE_SOCQUETTE` devant. Les deux utilisent le même donneur, les mêmes lignes d’ajustement et la même visibilité. Le profil `upperEdge` suit les festons du devant.
- Un échange de rangs entre pantalon et ballerines ramenait les pieds au-dessus des chaussures. [DressOrder](../../../android/jade/src/fr/goldaj/jade/DressOrder.java) et [dressing.js](../../../src/jade_runtime/mobile_web/dressing.js) déplacent les deux chaussures devant les pieds ou les socquettes, puis les deux revers du pantalon par-dessus. L’opération conserve les rangs intermédiaires. Les conventions droite et gauche de la flanelle sont inversées par rapport à la base.
- Les socquettes et les collants restent portés sous le pantalon. Les bottines peuvent masquer toute la dentelle. Les Salomés menthe comportent déjà de la peau sur leur dessin. Lorsque le pied porte du tissu, le lecteur utilise les mêmes UV sur la page des socquettes, où la bride est ajourée. Aucun chargement de texture supplémentaire.
- `HIVER_RUBAN` est aussi le haut du pantalon. Le garder avec la flanelle. Seuls `HIVER_NOEUD` et les deux `HIVER_LIEN` disparaissent lorsqu’on choisit la ceinture ou le nœud rose. Les emplacements exclusifs du dressing restent identiques, une maille et une ceinture à la fois.

## Reproduire et continuer

Prendre [VTube Physics Lab au commit 9e200c0](https://github.com/goldaj/vtube-physics-lab/tree/9e200c04ff2b81ef618a0d1ee91c34309dde8b97) et son [guide de découpe](https://github.com/goldaj/vtube-physics-lab/blob/9e200c04ff2b81ef618a0d1ee91c34309dde8b97/skills/live2d-outfit/references/formats.md#envelopper-un-membre). Suivre la [fabrication de Rose](2026-12-22-codex-rose.md) avec le [patron v60](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/rose.json) courant. Il étend toujours la v58. Garder la session Cubism existante et utiliser un dossier vide pour le montage puis l’export SDK 5.0. Pour cette révision, utiliser `--tag tenues-v60` et le nom de livraison `Jade_r21_v60`.

L’étape `runtime` réserve aux Salomés deux rectangles libres sur la sixième page via `delivery.openFronts`. Vérifier l’empreinte de la page source et les marges. Publier la page issue de `runtime`, puis contrôler ce manifeste avec `verify`. Conserver hors Git les matières privées, le catalogue rendu, le paquet VTube Studio et la signature Android.

| Repère | Résultat |
| --- | --- |
| Source modifiable | [CMO3 v60](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_r21_v60_rose.cmo3), [PSD de 16 calques](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_Rose.psd), 11 raccords |
| Manifeste du lecteur | [r21 actif](../../../jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json) · 157 maillages, 62 paramètres, 6 textures |
| CMO3 reproductible | `16a58d47966c696f5f76d1c8b8a1005e090b10c477058576917bcead65b6122d` |
| MOC | `3d742d11194496d9d6658b4df1c131baa724650a571c5bc1ead67714844f6cf2` |
| Page 5 mobile | `10169965387c97e32ec20797992479df0754a128b1b015ec1a2c3e2399395a7a` |

Pour la prochaine tenue, repartir du CMO3 v60 et figer le manifeste actif. Garder la page 5 du lecteur avec ses ouvertures. Conserver les entrées 3 et 5 de `delivery.textures` dans le prochain profil. Elles indiquent les pages brutes de Cubism et VTube Studio. La [page 5 de l’éditeur](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/texture_05_vts.png) a pour empreinte `f9f8711c35fb45577de557a8b41b089600dc83ec967e6884aca9d547012ac733`. Éviter de recopier la recette d’ajourage sur la page suivante.

## Contrôles et reprise

- Le Core a parcouru 90 poses. Écart maximal de position de 0 px sur les 72 poses de référence de la v58. Sur les 155 pièces de la v59, seules les faces avant des deux socquettes changent de géométrie en comparant la pose de face et les deux appuis.
- Le lecteur mobile Web a parcouru 740 sélections, 40 bascules rapides et les essais de disponibilité de la matière locale. Le [générateur du catalogue](../../../tools/jade_r21_lookbook.js) contrôle l’ordre, la visibilité et les pages sur chaque configuration. Il couvre 36 000 combinaisons publiques ou 51 840 avec la matière locale. Les barrettes sont composées séparément. 28 images complètes comparées au réassemblage, erreur moyenne maximale de 0,029 sur 255.
- Contrôle ponctuel sur le poste avec les rangs et coordonnées du Core. La classe Java du lecteur, alimentée par une doublure des accesseurs du SDK, concorde avec le Web pour 63 panneaux sur les 51 840 configurations. Ce contrôle compare les rangs, la visibilité, les pages et la teinte des collants. Le [test Java permanent](../../../android/jade/test/DressOrderTest.java) rejoue les rangs sensibles de la v60 lors de la compilation.
- Après tout changement, exécuter `jade-modeling/verify_assets.py`, les tests des tenues, `tools/jade_r21_outfit_qa.py`, `tools/jade_r21_lookbook.py` et la compilation Android. Utiliser les [commandes de recette](2026-12-22-codex-rose.md) et la [procédure de livraison privée](../../../android/jade/README.md#publier-une-mise-à-jour-privée).
- Sur téléphone, dans le dressing, choisir Cozy et les ballerines roses. Comparer pieds nus, socquettes et collants. Vérifier également les Salomés, les bottines et les chaussons avec les deux appuis. Remplacer le nœud de flanelle par une autre ceinture et déplacer Jade pour observer la taille. Laisser REC-071 ouverte jusqu’au retour du propriétaire.
