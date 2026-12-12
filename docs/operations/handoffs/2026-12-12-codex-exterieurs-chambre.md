# Extérieurs saisonniers de la chambre de Jade

Travail du 12 décembre 2026 à partir de `develop@c19e521`. Le propriétaire a approuvé les **96 dessins** des quatre saisons. Les originaux sont archivés dans Git LFS. Le [montage de la chambre](#intégration-dans-la-chambre) inclut les paysages, les mouvements et l’éclairage intérieur sur `develop` en local. Les fenêtres des autres pièces suivront après la revue de la chambre. [Ambiances existantes](2026-12-05-codex-monde-synchronise.md)

## Matrice graphique

Chaque saison présente six lignes météo et quatre colonnes horaires. Les **24 lignes × 4 moments** donnent **96 illustrations distinctes**. Chaque illustration peint une combinaison complète en gardant le même point de vue et la même géométrie des toits, collines et végétation. Le printemps est redessiné d’après le paysage d’origine. Un ciel clair d’hiver montre une végétation de saison et un sol sans neige. Une chute de neige possède sa propre vue, y compris au printemps.

| Dimension | Valeurs |
| --- | --- |
| Saison | Printemps `spring`, été `summer`, automne `autumn`, hiver `winter` |
| Météo | Beau temps `clear`, nuages `cloud`, brouillard `fog`, pluie `rain`, neige `snow`, orage `storm` |
| Moment | Aube ou matin `dawn`, journée `day`, soir `dusk`, nuit `night` |

« Approuvé » consigne l’accord du propriétaire sur l’illustration fixe. Le montage et les animations font l’objet d’une étape distincte. Le beau temps de nuit correspond à un ciel dégagé.

| Saison | Météo | Matin | Journée | Soir | Nuit |
| --- | --- | --- | --- | --- | --- |
| Printemps | Beau temps | Approuvé | Approuvé | Approuvé | Approuvé |
| Printemps | Nuages | Approuvé | Approuvé | Approuvé | Approuvé |
| Printemps | Brouillard | Approuvé | Approuvé | Approuvé | Approuvé |
| Printemps | Pluie | Approuvé | Approuvé | Approuvé | Approuvé |
| Printemps | Neige | Approuvé | Approuvé | Approuvé | Approuvé |
| Printemps | Orage | Approuvé | Approuvé | Approuvé | Approuvé |
| Été | Beau temps | Approuvé | Approuvé | Approuvé | Approuvé |
| Été | Nuages | Approuvé | Approuvé | Approuvé | Approuvé |
| Été | Brouillard | Approuvé | Approuvé | Approuvé | Approuvé |
| Été | Pluie | Approuvé | Approuvé | Approuvé | Approuvé |
| Été | Neige | Approuvé | Approuvé | Approuvé | Approuvé |
| Été | Orage | Approuvé | Approuvé | Approuvé | Approuvé |
| Automne | Beau temps | Approuvé | Approuvé | Approuvé | Approuvé |
| Automne | Nuages | Approuvé | Approuvé | Approuvé | Approuvé |
| Automne | Brouillard | Approuvé | Approuvé | Approuvé | Approuvé |
| Automne | Pluie | Approuvé | Approuvé | Approuvé | Approuvé |
| Automne | Neige | Approuvé | Approuvé | Approuvé | Approuvé |
| Automne | Orage | Approuvé | Approuvé | Approuvé | Approuvé |
| Hiver | Beau temps | Approuvé | Approuvé | Approuvé | Approuvé |
| Hiver | Nuages | Approuvé | Approuvé | Approuvé | Approuvé |
| Hiver | Brouillard | Approuvé | Approuvé | Approuvé | Approuvé |
| Hiver | Pluie | Approuvé | Approuvé | Approuvé | Approuvé |
| Hiver | Neige | Approuvé | Approuvé | Approuvé | Approuvé |
| Hiver | Orage | Approuvé | Approuvé | Approuvé | Approuvé |

## Premier lot · Printemps en journée

Le propriétaire a approuvé les six dessins et demandé leur archivage comme références le **12 décembre 2026**. Les originaux PNG 1024 × 1536 issus d’ImageGen d’après la chambre de `develop@c19e521` sont conservés dans le dépôt et inscrits au manifeste des ressources. Le dossier local `D:/Codex/tmp/jade-fenetre-chambre-20261212/combinatoires/` contient les aperçus JPG et la planche comparative `planche-printemps-journee.png`. [Provenance](../../../jade-modeling/PROVENANCE.md) · [Manifestes et empreintes](../../../jade-modeling/ASSET_MANIFEST.json)

| Concept | Choix graphique approuvé | Original PNG |
| --- | --- | --- |
| Beau temps | Ciel bleu, fleurs blanches et roses, tuiles éclairées. Le dessin fixe le cadrage des autres vues. | [Beau temps](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/clear/day.png) |
| Nuages | Couches de nuages clairs, lumière diffuse et surfaces sèches. | [Nuages](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/cloud/day.png) |
| Brouillard | Nappes basses entre les collines et premier plan lisible. | [Brouillard](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/fog/day.png) |
| Pluie | Pluie droite, tuiles mouillées et ciel gris-bleu. | [Pluie](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/rain/day.png) |
| Neige | Neige sur les reliefs et les surfaces, fleurs de printemps encore visibles. | [Neige](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/snow/day.png) |
| Orage | Nuages plus denses, pluie oblique et pétales poussés par le vent. | [Orage](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/storm/day.png) |

Inspection du 12 décembre 2026 par Codex. Les six JPG se décodent et le toit, la branche et les grandes lignes des collines concordent visuellement. Les PNG archivés ont les mêmes tailles et empreintes SHA-256 que les originaux. Les deux concepts de pluie et d’orage contiennent des traits de pluie peints. Au montage animé, peindre des fonds sans traînées fixes puis replacer la précipitation sur son propre calque. L’essai du montage derrière la fenêtre et la revue des animations restent à faire.

Pour chaque lot, soumettre d’abord les extérieurs seuls. À chaque accord du propriétaire, archiver les originaux PNG en Git LFS, contrôler leurs empreintes, actualiser la matrice, le manifeste et les liens de passation, puis passer au lot suivant. À l’intégration, vérifier le rendu derrière la fenêtre, la lisibilité de la météo et la continuité des repères lors des transitions.

## Deuxième lot · Printemps le matin

Le propriétaire a approuvé les six dessins le **12 décembre 2026**. Chaque illustration ImageGen 1024 × 1536 reprend la référence de journée de sa météo. Les originaux PNG sont archivés et inscrits au manifeste des ressources. La galerie locale contient une comparaison aube–journée et la planche `planche-printemps-matin.png`. [Provenance](../../../jade-modeling/PROVENANCE.md) · [Manifeste et empreintes](../../../jade-modeling/ASSET_MANIFEST.json)

| Concept | Choix graphique approuvé | Original PNG |
| --- | --- | --- |
| Beau temps | Lumière basse dorée à gauche, haut du ciel bleu, tuiles dans une ombre froide. | [Beau temps](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/clear/dawn.png) |
| Nuages | Nuages continus gris clair, liseré de lumière rose sur l’horizon, vallée dégagée. | [Nuages](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/cloud/dawn.png) |
| Brouillard | Nappes mauves et nacrées dans la vallée, branches et toit nets au premier plan. | [Brouillard](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/fog/dawn.png) |
| Pluie | Pluie fine, faible bande rose sous les nuages et reflets du ciel sur les tuiles mouillées. | [Pluie](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/rain/dawn.png) |
| Neige | Manteau clair, lumière rosée sur les crêtes et fleurs printanières encore visibles. | [Neige](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/snow/dawn.png) |
| Orage | Nuages violets et pluie oblique. L’aube reste visible par une ouverture basse. | [Orage](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/storm/dawn.png) |

Inspection du 12 décembre 2026 par Codex. Les six JPG se décodent en 1024 × 1536 et leurs empreintes sont distinctes entre elles et de celles de la journée. La planche confirme la continuité visuelle des toits, collines et végétation. L’ambiance du matin est plus diffuse sous la pluie et dans l’orage. Les originaux archivés concordent en taille et en SHA-256 avec les fichiers ImageGen. Les six vues **Printemps · Soir** forment le lot suivant.

## Troisième lot · Printemps le soir

Le propriétaire a approuvé les six dessins le **12 décembre 2026**. Les dessins ImageGen reprennent chaque météo de journée et utilisent le matin comme référence de comparaison. Le coucher s’ouvre à droite, avec des reflets ambrés, des ombres bleues et quelques lumières au village. Les originaux PNG sont archivés et inscrits au manifeste des ressources. La galerie locale contient la comparaison matin–soir et la planche `planche-printemps-soir.png`. [Provenance](../../../jade-modeling/PROVENANCE.md) · [Manifeste et empreintes](../../../jade-modeling/ASSET_MANIFEST.json)

| Concept | Choix graphique approuvé | Original PNG |
| --- | --- | --- |
| Beau temps | Horizon doré à droite, ciel encore ouvert et reflets cuivrés sur le toit sec. | [Beau temps](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/clear/dusk.png) |
| Nuages | Couches mauves, fin liseré chaud sous les nuages et reliefs lisibles au loin. | [Nuages](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/cloud/dusk.png) |
| Brouillard | Nappes violettes et ambrées entre les collines et lumières du village à travers la brume. | [Brouillard](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/fog/dusk.png) |
| Pluie | Filets verticaux, tuiles mouillées et reflets du couchant sur leurs arêtes. | [Pluie](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/rain/dusk.png) |
| Neige | Neige bleue dans l’ombre, lumière rose et or sur les crêtes, fleurs de printemps visibles. | [Neige](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/snow/dusk.png) |
| Orage | Front nuageux indigo, pluie oblique et éclaircie orange près de l’horizon à droite. | [Orage](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/storm/dusk.png) |

Inspection du 12 décembre 2026 par Codex. Les six JPG se décodent en 1024 × 1536 et leurs empreintes sont distinctes entre elles et de celles de la journée et du matin. Le toit, la branche et les grandes lignes des collines concordent visuellement. Les originaux archivés concordent en taille et en SHA-256 avec les fichiers ImageGen. La pluie et la neige des planches guident les futurs calques animés. Les six vues **Printemps · Nuit** forment le lot suivant.

## Quatrième lot · Printemps de nuit

Le propriétaire a approuvé les six dessins de nuit le **12 décembre 2026**. ImageGen a repris les vues de journée et du soir pour chaque météo. Le ciel nocturne et les fenêtres du village éclairent le paysage. La planche locale `planche-printemps-nuit.png` réunit les six aperçus. [Provenance](../../../jade-modeling/PROVENANCE.md) · [Manifeste et empreintes](../../../jade-modeling/ASSET_MANIFEST.json)

| Concept | Choix graphique approuvé | Original PNG |
| --- | --- | --- |
| Beau temps | Étoiles et lune, reliefs lisibles et reflets froids sur les tuiles. | [Beau temps](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/clear/night.png) |
| Nuages | Ciel couvert aux couches bleu ardoise et quelques fenêtres qui éclairent les façades. | [Nuages](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/cloud/night.png) |
| Brouillard | Nappes bleutées dans la vallée, halos des maisons et premier plan dégagé sous la lune. | [Brouillard](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/fog/night.png) |
| Pluie | Pluie fine, bord des tuiles luisant et lumières ambrées du village. | [Pluie](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/rain/night.png) |
| Neige | Sols et toit enneigés, flocons dans le ciel nocturne et fleurs qui restent visibles. | [Neige](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/snow/night.png) |
| Orage | Masse nuageuse indigo, pluie oblique et lueur électrique diffuse dans les nuages. | [Orage](../../../jade-modeling/assets/scenes/bedroom/exterior/spring/storm/night.png) |

Inspection du 12 décembre 2026 par Codex. Le toit et la branche restent des repères communs. Les halos du village distinguent les nappes de brouillard. Le ciel et l’orientation de la pluie différencient averse et orage. Les 24 PNG du printemps en 1024 × 1536 ont chacun une empreinte SHA-256 distincte. Leurs tailles et leurs empreintes correspondent aux originaux ImageGen et au manifeste. Les six pointeurs Git LFS de nuit correspondent aux fichiers vérifiés. Les précipitations et la lueur visibles sur la planche serviront de références aux futurs calques animés.

## Bilan artistique du printemps

La revue croisée des 24 vues a porté sur deux lectures. Sur une ligne, suivre la lumière d’une même météo au fil de la journée. Sur une colonne, vérifier à taille réduite que le paysage change de météo en gardant son identité et son heure. La planche locale `planche-printemps-24.png` reprend cette disposition.

- **Cadrage.** La fourche de la branche en haut à droite, la ligne des crêtes et le bord du toit en bas à gauche ancrent le point de vue. Garder le centre du ciel dégagé sous la végétation d’été. En cas de fondu, surveiller le faîtage et les petites maisons dont les contours peuvent varier légèrement d’une illustration à l’autre.
- **Saison.** Le printemps se reconnaît aux fleurs de la branche, aux arbres roses à mi-distance et aux massifs du premier plan. Pour l’été, remplacer ces trois repères par des feuilles adultes, des parcelles dorées et des fleurs jaunes parmi les graminées. Conserver cette végétation sous la neige exceptionnelle.
- **Heure.** La première lueur rosée à gauche et le dernier soleil ambré à droite différencient bien le matin du soir. La nuit de printemps, la lune se décale légèrement entre ciel clair et brouillard. Les deux fenêtres au premier plan s’allument selon les vues. Pour les transitions, caler l’astre et définir l’état des lumières par heure afin d’éviter leur déplacement ou leur clignotement.
- **Météo.** Le brouillard efface les plans lointains tout en conservant les branches nettes. Les tuiles mouillées, la neige déposée et la masse nuageuse de l’orage restent lisibles à petite échelle. Les gouttes, pétales et flocons déjà peints sur certaines références devront être isolés des fonds avant animation pour éviter de juxtaposer des particules fixes et mobiles.

## Cinquième lot · Été aux quatre moments

Le propriétaire a **approuvé les 24 vues d’été ensemble le 12 décembre 2026**. La journée de beau temps reprend le cadrage du printemps. Les autres dessins ImageGen s’appuient sur cette nouvelle référence d’été. La branche porte de grandes feuilles, les champs dorés alternent avec les collines vertes et les fleurs jaunes se mêlent aux graminées. Ces trois repères distinguent les saisons jusque dans les vues enneigées. Chaque lien du tableau ouvre l’original PNG archivé en Git LFS. [Provenance](../../../jade-modeling/PROVENANCE.md) · [Manifeste et empreintes](../../../jade-modeling/ASSET_MANIFEST.json)

| Météo | Matin | Journée | Soir | Nuit |
| --- | --- | --- | --- | --- |
| Beau temps | [Première lueur pêche à gauche](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/clear/dawn.png) | [Ciel bleu et parcelles dorées](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/clear/day.png) | [Reflets cuivrés sur le toit](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/clear/dusk.png) | [Lune à gauche, fenêtres ambrées](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/clear/night.png) |
| Nuages | [Horizon rose sous le plafond gris](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/cloud/dawn.png) | [Lumière diffuse, vallée nette](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/cloud/day.png) | [Nuages mauves bordés d’or](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/cloud/dusk.png) | [Ciel ardoise et toit sec](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/cloud/night.png) |
| Brouillard | [Brume rosée entre les crêtes](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/fog/dawn.png) | [Nappes blanches sur le village](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/fog/day.png) | [Brume éclairée à droite](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/fog/dusk.png) | [Nappes bleues sous la lune](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/fog/night.png) |
| Pluie | [Liseré rose sous la pluie à gauche](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/rain/dawn.png) | [Tuiles mouillées, collines voilées](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/rain/day.png) | [Reflets orangés sur les tuiles](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/rain/dusk.png) | [Pluie bleue et lumières du village](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/rain/night.png) |
| Neige | [Crêtes rosées au-dessus des feuilles](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/snow/dawn.png) | [Neige sur les feuillages verts](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/snow/day.png) | [Neige teintée par le couchant](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/snow/dusk.png) | [Dépôts argentés sous un ciel bleu nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/snow/night.png) |
| Orage | [Éclaircie basse à gauche sous le front](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/storm/dawn.png) | [Averse oblique sur les collines](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/storm/day.png) | [Front indigo et horizon orange à droite](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/storm/dusk.png) | [Lueur violette au cœur des nuages](../../../jade-modeling/assets/scenes/bedroom/exterior/summer/storm/night.png) |

La revue comparative a conduit à redessiner deux cases. L’aube pluvieuse avait perdu la pluie et la nuit enneigée paraissait diurne. Sur la planche corrigée, la lune garde sa place entre ciel clair et brouillard, et les deux fenêtres de la maison voisine s’éclairent la nuit dans les six météos. Avant animation, vérifier le raccord des petites maisons pendant les fondus et isoler les filets de pluie peints.

Dans le dossier local `D:/Codex/tmp/jade-fenetre-chambre-20261212/combinatoires/`, ouvrir `index.html` pour comparer chaque vue au printemps. La planche `planche-ete-24.png` présente les six météos en lignes. L’archive `Jade-chambre-ete-24.zip` regroupe cette planche et les 24 originaux de `sources/summer/<météo>/<moment>.png`. Les tailles et empreintes SHA-256 des 24 PNG concordent entre la galerie, l’archive, le dépôt, le manifeste et les pointeurs Git LFS.

Contrôle du 12 décembre 2026. Les 48 originaux des deux saisons mesurent 1024 × 1536 et leurs empreintes SHA-256 sont distinctes. Les 24 PNG du printemps correspondent aux références du dépôt. Les 25 fichiers extraits en mémoire du ZIP concordent avec leurs sources. Dans Chromium, la galerie affiche les 24 vues d’été et les 24 paires de comparaison pointent vers les bonnes images. Aucun débordement horizontal constaté aux largeurs de 320, 390 et 1140 pixels. Le montage dans la chambre et l’animation restent à réaliser après la revue graphique.

## Bilan artistique de l’été

Les 24 vues approuvées montrent qu’une saison doit se reconnaître à plusieurs profondeurs, surtout quand le brouillard cache les collines ou que le toit disparaît au recadrage. Le feuillage de la branche, les cultures et les fleurs donnent trois repères indépendants. La comparaison du printemps et de l’été sous la neige confirme l’intérêt de laisser apparaître une partie des végétaux sous les dépôts. Les deux reprises de l’été ont aussi guidé la méthode de travail. Pour chaque saison, partir de la journée de beau temps, dessiner les cinq autres météos, puis reprendre chaque météo de journée pour ses trois autres heures. Vérifier la lumière sur le toit, dans les fenêtres et aux deux extrémités de l’horizon.

## Sixième lot · Automne et hiver

Le propriétaire a **approuvé ensemble les 48 vues d’automne et d’hiver le 12 décembre 2026**. Les dessins de beau temps en journée reprennent le point de vue de l’été. Pour les comparer aux autres saisons, ouvrir `index.html` dans le dossier local de la galerie. « Comparer les saisons » permet de choisir une météo et une heure, puis d’afficher les quatre saisons côte à côte.

| Repère | Automne | Hiver |
| --- | --- | --- |
| Branche au-dessus de la vallée | Bouquets de feuilles cuivre et vermillon, ciel visible entre les bouquets | Fourche découverte et ramilles fines |
| Collines | Forêts rousses et dorées, parcelles récoltées, quelques persistants | Bois gris et mauves, prés de paille et conifères vert sombre |
| Toit et jardin | Feuilles tombées sur les tuiles, grandes herbes et ronces rouges | Tuiles dégagées, herbes sèches et baies rouges |
| Neige | Feuilles colorées visibles sous la neige jusque sur le toit | Les dépôts blancs soulignent les branches nues et recouvrent les prés |

### Lecture des deux planches

Chaque ligne suit la lumière de gauche à droite. Les matins laissent apparaître une lueur rose à gauche, même derrière l’averse. En journée, les détails des champs distinguent les deux saisons. Au couchant, les arêtes des tuiles reflètent la lumière ambrée de droite. Dans les douze nuits, les deux fenêtres proches éclairent les herbes. Le brouillard masque les maisons à mi-distance et laisse ressortir leurs lumières.

| Météo | Automne | Hiver |
| --- | --- | --- |
| Beau temps | Feuillage à contre-jour et reflets cuivrés sur le toit | Ombres bleues et soleil rasant sur les prés sans neige |
| Nuages | Couleurs rousses sous un ciel gris, toit mat | Bois dénudés au loin sous des nuages étagés |
| Brouillard | Îlots de canopée dorée qui dépassent des nappes | Pointes de conifères dans la brume, herbes sèches nettes |
| Pluie | Feuilles collées aux tuiles mouillées, forêt voilée | Gouttes au bout des rameaux et reflets sur les tuiles |
| Neige | Rouges encore visibles sur la branche et dans la vallée | Neige sur les ramilles, les toits et les prés, baies au premier plan |
| Orage | Front violet derrière le feuillage, reflets sur le toit | Silhouette des branches sur la lueur électrique, rideau de pluie incliné |

La neige au sol est réservée aux quatre vues de neige de chaque saison. À la préparation des calques, conserver la neige déposée et les feuilles posées sur les tuiles. Isoler les précipitations peintes et la lueur de l’orage pour les animer. La lune se décale légèrement entre les nuits d’hiver claire et brumeuse. Pour éviter un saut pendant la transition, utiliser un repère commun pour l’astre et faire passer les nuages devant lui. Vérifier également l’alignement des petites maisons et des ramilles sur les fondus derrière la fenêtre.

### Originaux approuvés

Chaque lien donne accès au PNG de référence en Git LFS. [Provenance](../../../jade-modeling/PROVENANCE.md) · [Manifeste et empreintes](../../../jade-modeling/ASSET_MANIFEST.json)

| Saison | Météo | Matin | Journée | Soir | Nuit |
| --- | --- | --- | --- | --- | --- |
| Automne | Beau temps | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/clear/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/clear/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/clear/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/clear/night.png) |
| Automne | Nuages | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/cloud/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/cloud/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/cloud/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/cloud/night.png) |
| Automne | Brouillard | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/fog/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/fog/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/fog/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/fog/night.png) |
| Automne | Pluie | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/rain/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/rain/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/rain/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/rain/night.png) |
| Automne | Neige | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/snow/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/snow/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/snow/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/snow/night.png) |
| Automne | Orage | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/storm/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/storm/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/storm/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/autumn/storm/night.png) |
| Hiver | Beau temps | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/clear/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/clear/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/clear/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/clear/night.png) |
| Hiver | Nuages | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/cloud/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/cloud/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/cloud/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/cloud/night.png) |
| Hiver | Brouillard | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/fog/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/fog/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/fog/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/fog/night.png) |
| Hiver | Pluie | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/rain/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/rain/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/rain/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/rain/night.png) |
| Hiver | Neige | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/snow/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/snow/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/snow/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/snow/night.png) |
| Hiver | Orage | [Matin](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/storm/dawn.png) | [Journée](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/storm/day.png) | [Soir](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/storm/dusk.png) | [Nuit](../../../jade-modeling/assets/scenes/bedroom/exterior/winter/storm/night.png) |

### Fichiers de revue et vérifications

Dans `D:/Codex/tmp/jade-fenetre-chambre-20261212/combinatoires/`, la galerie présente les 48 vues sur une même page. Les deux planches `planche-automne-24.png` et `planche-hiver-24.png` accompagnent les originaux de `sources/autumn/` et `sources/winter/` dans `Jade-chambre-automne-hiver-48.zip`. Les 48 originaux archivés concordent en taille et en SHA-256 avec la galerie, le ZIP, le manifeste et les pointeurs Git LFS.

Contrôle du 12 décembre 2026. La galerie contient 96 PNG distincts de 1024 × 1536 et 96 aperçus distincts. Les 48 originaux du printemps et de l’été concordent avec le dépôt. Les 48 nouveaux dessins concordent avec les fichiers ImageGen et les 50 fichiers du ZIP avec leurs sources en SHA-256. Chromium a affiché les 48 nouvelles images. Les liens vers les PNG et les 24 paires du comparateur sont corrects. La page tient en largeur à 320, 390 et 1140 pixels. La revue porte sur les dessins fixes seuls.

Contrôle d’archivage du 12 décembre 2026. Les 96 originaux de la chambre ont chacun un lien dans la passation et une empreinte distincte. La vérification de `jade-modeling/verify_assets.py` couvre 419 entrées, 3 modèles et 100 références sans erreur.

## Intégration dans la chambre

Le support reste l’AVIF de 864 × 1536. Le nouveau canevas utilise la même caméra que le fond et le calque de mouvement. Dans [bedroom-exterior.js](../../../src/jade_runtime/mobile_web/bedroom-exterior.js), les 19 tracés ont été relevés à trois fois la taille d’origine sur la zone de 270 × 570 qui commence au point (590, 230). Les six vitres de l’arche, les quatre de gauche, la vitre centrale et les huit de droite découpent les parties transparentes du premier plan. La branche, les toits et la pluie se prolongent derrière le bois. Le cadre, la poignée et le rideau éclairés sont recomposés par-dessus. L’avatar et les commandes gardent leurs propres calques. La cuisine et le salon conservent leurs effets existants.

[bedroom-light.js](../../../src/jade_runtime/mobile_web/bedroom-light.js) prépare l’éclairage de l’intérieur une fois par combinaison. Il module la lumière venant de la fenêtre et la lampe séparément, atténue les projections peintes par temps couvert et la nuit, puis ajoute des reflets mobiles. La fenêtre reçoit uniquement son paysage et les effets extérieurs. Le rendu atténue les petits traits clairs isolés du ciel dans les illustrations de précipitations. Les branches, la neige déposée et les feuilles posées restent peintes. Les particules en mouvement sont dessinées séparément. La lune visible dans l’arche garde un centre commun aux nuits dégagées et brumeuses.

### Animations et scénarios

| Effet | Quand et comment |
| --- | --- |
| Transition | Fondu de 900 ms entre deux paysages décodés, avec leur éclairage. |
| Rideau, poussières | Dans toute la chambre. Les plis suivent le vent, plus fort sous l’orage et plus calme dans la brume. La poussière est discrète la nuit. |
| Taches de soleil | Par temps clair du matin au soir. Feuillage projeté au plafond, lumière mobile sur les champs. |
| Lampe et lumière indirecte | Reflets mouvants sur le mur, le tapis et le parquet. Halo qui varie doucement à l’aube, au couchant et la nuit. La lampe ressort aussi les jours sombres. |
| Ciel et ombres | Bancs nuageux lorsque le ciel est couvert ou orageux. Ombres mobiles à l’intérieur sous les nuages, la pluie ou l’orage. |
| Brouillard | Nappes à des vitesses différentes sur les collines et lumière diffuse dans la pièce. |
| Pluie | Trajectoires selon la profondeur et gouttes qui glissent sur les vitres. Sous l’orage, averse plus dense et inclinée. |
| Orage | Lueur dans les nuages avec rebond coordonné sur le plafond, le mur et le sol. Deux pulsations douces sur 26 secondes. |
| Neige | Flocons à vitesses et tailles variées déportés par le vent, lumière réfléchie par la neige. Les quatre saisons ont un paysage enneigé spécifique. |
| Branches et saisons | Petites pousses mobiles sur le feuillage du printemps à l’automne. Pétales au printemps et feuilles cuivrées en automne, sauf sous la neige. En hiver clair, voile froid au-dessus du relief. |
| Oiseaux | Passage d’un groupe dans le ciel dégagé ou nuageux du matin au soir. |
| Nuits et lucioles | Étoiles scintillantes par ciel dégagé ou brumeux. Halo de la maison voisine de l’été à l’hiver. Lucioles l’été au couchant et de nuit par beau temps ou brouillard. |

### Chargement, réglages et repli

- La [passerelle mobile](../../../src/jade_runtime/mobile_gateway.py) et l’export utilisent les 96 chemins permis de `mobile_web/exterior/<saison>/<météo>/<moment>.webp`. Chaque fichier fait 448 × 672. Sur les 9 907 748 octets du lot, une seule image de 68 580 à 139 700 octets est demandée pour la combinaison active. Pour les régénérer depuis les PNG Git LFS présents sur disque, exécuter [scripts/build-bedroom-exteriors.ps1](../../../scripts/build-bedroom-exteriors.ps1) sous PowerShell avec FFmpeg et son encodeur libwebp. Le paramètre `-FFmpeg` accepte le chemin de l’exécutable.
- [room-world.js](../../../src/jade_runtime/mobile_web/room-world.js) conserve la géolocalisation et le choix de ville. Lors du renouvellement, le dernier paysage reste affiché deux secondes au maximum pour éviter un retour transitoire au soleil. Dès l’expiration, Jade cesse de le signaler comme une observation actuelle. Seule une illustration décodée correspondant à la combinaison demandée est signalée comme affichée. Les réponses tardives ne remplacent pas une nouvelle scène.
- Sans lieu, en cas d’échec ou si **Config → Ambiance du décor** est désactivée, l’AVIF et ses animations originales reprennent. Décocher **Animations de la chambre** conserve la météo et l’éclairage fixes. Le réglage système de mouvement réduit fige l’extérieur et adoucit l’intérieur. La [boucle commune](../../../src/jade_runtime/mobile_web/portrait-bedroom-motion.js) est plafonnée à 24 images par seconde et suspendue si la chambre est hors champ, masquée ou remplacée par une autre pièce ou par la réalité augmentée.

### Vérifications du montage

Le 12 décembre 2026, Codex a contrôlé les 96 rendus distincts sous Chromium avec les WebP de l’application. Les images bougent dans l’ouverture et sur le rideau. Sur chaque vue, les 14 points de référence du bois, du mur et du rideau correspondent à l’intérieur éclairé. Les essais couvrent un décodage échoué, une réponse tardive, la reprise, la désactivation du mouvement et le retour au décor original. Avec le HTML et les styles du salon et une météo simulée, les trois plans restent alignés sur l’accueil, le plein écran, le chat, en paysage et sur ordinateur. La navigation entre pièces ne charge pas les 96 illustrations.

Les 26 tests JavaScript et les 59 tests Python ciblés passent, dont la passerelle, les contrats mobiles, la météo et l’export autonome. La démonstration locale `Jade-quatre-saisons.html` embarque exceptionnellement toutes les vues pour fonctionner hors ligne. La vidéo `Jade-chambre-quatre-saisons.mp4` montre huit ambiances pendant 40 secondes, avec le détail de la fenêtre à droite. Ces deux fichiers se trouvent dans `D:/Codex/tmp/jade-fenetre-chambre-20261212/qa/`. Ils isolent le décor sans avatar. L’essai réel sur téléphone avec le modèle animé reste dans [REC-056](../../backlog/02-RECETTE.md#rec-056--ambiances-synchronisées-des-trois-pièces).

## Échanges accessibles

**Propriétaire, synthèse du 12 décembre 2026** — Travailler sur `develop`, commencer par la chambre et montrer les propositions graphiques avant de coder. Redessiner et animer l’extérieur suivant la saison et la météo, avec la bordure et le rideau devant les effets. Le propriétaire a ensuite retenu la matrice des 96 combinaisons et demandé d’ouvrir la revue avec le printemps en journée.

**Propriétaire, confirmation du 12 décembre 2026** — « ok je valide, tu peux les enregistrer et les documenter en références. Passons à la suite ».

**Assistant, synthèse du 12 décembre 2026** — Les six références de journée sont archivées. Les vues du matin gardent le point de vue et adaptent l’éclairage à chaque météo.

**Propriétaire, confirmation du 12 décembre 2026 sur les vues du matin** — « ok c'est validé. Comme d'hab, systématiquement tu l'enregistres, le documente. Puis passe à la suite ».

**Assistant, synthèse du 12 décembre 2026** — Les six originaux du matin sont archivés et documentés. Les vues du soir ouvrent la prochaine revue graphique.

**Propriétaire, confirmation du 12 décembre 2026 sur les vues du soir** — « ok c'est validé. Fait comme d'hab et passe à la suite ».

**Assistant, synthèse du 12 décembre 2026** — Les six originaux du soir sont archivés et documentés avant le prochain lot de nuit.

**Propriétaire, confirmation du 12 décembre 2026 sur les vues de nuit** — « ok c'est validé. Tu peux documenter et enregistrer tout ça. Maintenant prends un peu de recul pour analyser tout ce qu'on vient de faire sur printemps. Tu me refais la même chose sur été, mais d'un seul coup. Je validerai tout en un one shot quand t'as fini toutes les variantes d'été. »

**Assistant, synthèse du 12 décembre 2026** — Les six PNG de nuit complètent l’archive des 24 références approuvées du printemps. La revue de l’été regroupera les quatre moments et les six météos.

**Assistant, synthèse du 12 décembre 2026** — Le bilan du printemps et les 24 propositions d’été sont documentés. La planche, la galerie comparative et l’archive des originaux sont prêtes pour une validation unique.

**Propriétaire, confirmation du 12 décembre 2026 sur les 24 vues d’été** — « ok t'as bien compris le concept, c'est nickel. Je valide. Documente, enregistre, prends du recul et l'existant en référence, puis fait directement les dessins pour l'automne et l'hiver. Les deux en one shot, je validerai à la tout fin »

**Assistant, synthèse du 12 décembre 2026** — Les 24 vues d’été approuvées sont archivées. Le printemps et l’été servent de références pour la prochaine revue commune de l’automne et de l’hiver.

**Assistant, synthèse du 12 décembre 2026** — Le bilan de l’été et les 48 propositions d’automne et d’hiver sont documentés. Les deux planches et les originaux sont prêts pour une décision commune. L’application reste inchangée.

**Propriétaire, confirmation du 12 décembre 2026 sur les 48 vues d’automne et d’hiver** — « Ok je valide tout. Comme d'hab, enregistre et documente tout ça. Maintenant on passe à la suite, le découpage de la fenêtre de la chambre, l'intégration des nouveaux décors et les animations. »

**Propriétaire, suite de la même demande, extrait** — « Pour les animations, tu as carte blanche pour que ça rende bien et pour que ça s'intègre proprement sans faire tâche dans l'ambiance de l'application actuelle de Jade. » Le propriétaire demande de poursuivre jusqu’à la réalisation et de fournir un tableau des animations et des scénarios qui les utilisent.

**Assistant, synthèse du 12 décembre 2026** — Les 48 nouveaux originaux sont archivés. L’ensemble des 96 dessins approuvés sert de référence pour le découpage et l’animation de la fenêtre.

**Propriétaire, complément du 12 décembre 2026** — « Ah et aussi, tu peux impacter l'intérieur de la chambre suite à la météo. Notamment sur l'éclairage et les jeux de lumière. N'hésite pas à mettre les animations là où il y en a besoin »

**Assistant, synthèse du 12 décembre 2026** — Les 96 dessins sont intégrés aux 19 ouvertures de la chambre. L’éclairage de la pièce réagit au paysage et au temps, y compris lors des orages. La démonstration autonome et le tableau des effets accompagnent la revue. L’accord précédent couvrait les dessins fixes.

Les heures individuelles et les illustrations échangées en dehors de la planche locale ne sont pas consignées dans ce journal.
