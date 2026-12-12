# Extérieurs saisonniers de la chambre de Jade

Travail de conception du 12 décembre 2026 à partir de `develop@c19e521`. Le propriétaire a validé les 18 dessins **Printemps · Journée, Matin et Soir** sur les 96 prévus. La série se poursuit avec la nuit. La chambre ouvre le chantier. Les fenêtres des autres pièces suivront après la revue du montage de la chambre. [Ambiances existantes](2026-12-05-codex-monde-synchronise.md)

## Matrice graphique

Chaque saison présente six lignes météo et quatre colonnes horaires. Les **24 lignes × 4 moments** donnent **96 illustrations distinctes**. Chaque illustration peint une combinaison complète en gardant le même point de vue et la même géométrie des toits, collines et végétation. Le printemps est redessiné d’après le paysage d’origine. Un ciel clair d’hiver montre une végétation de saison et un sol sans neige. Une chute de neige possède sa propre vue, y compris au printemps.

| Dimension | Valeurs |
| --- | --- |
| Saison | Printemps `spring`, été `summer`, automne `autumn`, hiver `winter` |
| Météo | Beau temps `clear`, nuages `cloud`, brouillard `fog`, pluie `rain`, neige `snow`, orage `storm` |
| Moment | Aube ou matin `dawn`, journée `day`, soir `dusk`, nuit `night` |

Les tirets désignent les dessins à réaliser. « Approuvé » consigne l’accord du propriétaire sur l’illustration. Le beau temps de nuit correspond à un ciel dégagé.

| Saison | Météo | Matin | Journée | Soir | Nuit |
| --- | --- | --- | --- | --- | --- |
| Printemps | Beau temps | Approuvé | Approuvé | Approuvé | À valider |
| Printemps | Nuages | Approuvé | Approuvé | Approuvé | À valider |
| Printemps | Brouillard | Approuvé | Approuvé | Approuvé | À valider |
| Printemps | Pluie | Approuvé | Approuvé | Approuvé | À valider |
| Printemps | Neige | Approuvé | Approuvé | Approuvé | À valider |
| Printemps | Orage | Approuvé | Approuvé | Approuvé | À valider |
| Été | Beau temps | — | — | — | — |
| Été | Nuages | — | — | — | — |
| Été | Brouillard | — | — | — | — |
| Été | Pluie | — | — | — | — |
| Été | Neige | — | — | — | — |
| Été | Orage | — | — | — | — |
| Automne | Beau temps | — | — | — | — |
| Automne | Nuages | — | — | — | — |
| Automne | Brouillard | — | — | — | — |
| Automne | Pluie | — | — | — | — |
| Automne | Neige | — | — | — | — |
| Automne | Orage | — | — | — | — |
| Hiver | Beau temps | — | — | — | — |
| Hiver | Nuages | — | — | — | — |
| Hiver | Brouillard | — | — | — | — |
| Hiver | Pluie | — | — | — | — |
| Hiver | Neige | — | — | — | — |
| Hiver | Orage | — | — | — | — |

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

Les six dessins ImageGen prennent pour références les versions approuvées de la journée et du soir. Les valeurs de lumière viennent du ciel nocturne et des fenêtres du village. La galerie locale ouvre sur ce lot et permet de comparer le soir à la nuit pour chaque météo. Les copies de revue se trouvent dans `assets/spring/<météo>/night.jpg`, les originaux dans `sources/spring/<météo>/night.png` et la planche dans `planche-printemps-nuit.png`.

| Concept | Choix graphique soumis à la revue |
| --- | --- |
| Beau temps | Étoiles et lune, reliefs lisibles et reflets froids sur les tuiles. |
| Nuages | Ciel couvert aux couches bleu ardoise et quelques fenêtres qui éclairent les façades. |
| Brouillard | Nappes bleutées dans la vallée, halos des maisons et premier plan dégagé sous la lune. |
| Pluie | Pluie fine, bord des tuiles luisant et lumières ambrées du village. |
| Neige | Sols et toit enneigés, flocons dans le ciel nocturne et fleurs qui restent visibles. |
| Orage | Masse nuageuse indigo, pluie oblique et lueur électrique diffuse dans les nuages. |

Inspection du 12 décembre 2026 par Codex. Les six JPG se décodent en 1024 × 1536 et leurs empreintes sont distinctes entre elles et de celles des trois autres moments. Le toit et la branche restent des repères communs. Les lumières au loin distinguent les nappes de brouillard, tandis que le ciel et l’orientation de la pluie différencient pluie et orage. La précipitation et la lueur visibles sur la planche servent de références aux futurs calques animés. La validation de ce lot clôturera les concepts du printemps.

## Montage à préparer après la revue graphique

1. Utiliser le plan portrait de la chambre en 864 × 1536 comme repère commun. Peindre l’extérieur avec une marge autour de toute l’ouverture pour garder une image continue sous les bords, y compris lors des animations.
2. Composer côté extérieur l’éclairage, les plans de végétation et les effets animés de la météo. Prévoir des mouvements propres aux scènes, par exemple une branche au vent, des nuages, des nappes de brouillard, des flocons ou de la pluie. Garder la lumière nocturne et les éclairs du côté extérieur.
3. Replacer l’intérieur détouré par-dessus, avec les montants, traverses, appuis et rideau. Conserver le contour et les transparences du rideau. L’avatar reste devant le décor. Contrôler le raccord sur les bords et les recadrages des différentes vues. Les animations du paysage de printemps échantillonnées dans l’AVIF d’origine devront céder la place aux éléments du dessin actif.

## Échanges accessibles

**Propriétaire, synthèse du 12 décembre 2026** — Travailler sur `develop`, commencer par la chambre et montrer les propositions graphiques avant de coder. Redessiner et animer l’extérieur suivant la saison et la météo, avec la bordure et le rideau devant les effets. Le propriétaire a ensuite retenu la matrice des 96 combinaisons et demandé d’ouvrir la revue avec le printemps en journée.

**Propriétaire, confirmation du 12 décembre 2026** — « ok je valide, tu peux les enregistrer et les documenter en références. Passons à la suite ».

**Assistant, synthèse du 12 décembre 2026** — Les six références de journée sont archivées. Les vues du matin gardent le point de vue et adaptent l’éclairage à chaque météo.

**Propriétaire, confirmation du 12 décembre 2026 sur les vues du matin** — « ok c'est validé. Comme d'hab, systématiquement tu l'enregistres, le documente. Puis passe à la suite ».

**Assistant, synthèse du 12 décembre 2026** — Les six originaux du matin sont archivés et documentés. Les vues du soir ouvrent la prochaine revue graphique.

**Propriétaire, confirmation du 12 décembre 2026 sur les vues du soir** — « ok c'est validé. Fait comme d'hab et passe à la suite ».

**Assistant, synthèse du 12 décembre 2026** — Les six originaux du soir sont archivés et documentés avant le prochain lot de nuit.

Les heures individuelles et les illustrations échangées en dehors de la planche locale ne sont pas consignées dans ce journal.
