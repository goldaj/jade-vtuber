# Extérieurs saisonniers de la chambre de Jade

Travail de conception du 12 décembre 2026 à partir de `develop@c19e521`. Le propriétaire a validé le périmètre des 96 illustrations puis les six dessins **Printemps · Journée**. Le lot suivant poursuit le printemps au matin. La chambre ouvre le chantier. Les fenêtres des autres pièces suivront après la revue du montage de la chambre. [Ambiances existantes](2026-12-05-codex-monde-synchronise.md)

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
| Printemps | Beau temps | À valider | Approuvé | — | — |
| Printemps | Nuages | À valider | Approuvé | — | — |
| Printemps | Brouillard | À valider | Approuvé | — | — |
| Printemps | Pluie | À valider | Approuvé | — | — |
| Printemps | Neige | À valider | Approuvé | — | — |
| Printemps | Orage | À valider | Approuvé | — | — |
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

Pour chaque concept, soumettre d’abord l’extérieur seul et noter la décision du propriétaire. À l’intégration, vérifier le rendu derrière la fenêtre, la lisibilité de la météo et la continuité des repères lors des transitions.

## Deuxième lot · Printemps le matin

Les six dessins ImageGen 1024 × 1536 reprennent chacun la référence de journée de leur météo. La galerie locale `combinatoires/index.html` ouvre sur le matin et propose une comparaison aube–journée. Les copies de revue se trouvent dans `assets/spring/<météo>/dawn.jpg`, les originaux dans `sources/spring/<météo>/dawn.png` et la planche dans `planche-printemps-matin.png`. Les fichiers sont prêts pour la revue graphique du propriétaire.

| Concept | Choix graphique soumis à la revue |
| --- | --- |
| Beau temps | Lumière basse dorée à gauche, haut du ciel bleu, tuiles dans une ombre froide. |
| Nuages | Nuages continus gris clair, liseré de lumière rose sur l’horizon, vallée dégagée. |
| Brouillard | Nappes mauves et nacrées dans la vallée, branches et toit nets au premier plan. |
| Pluie | Pluie fine, faible bande rose sous les nuages et reflets du ciel sur les tuiles mouillées. |
| Neige | Manteau clair, lumière rosée sur les crêtes et fleurs printanières encore visibles. |
| Orage | Nuages violets et pluie oblique. L’aube reste visible par une ouverture basse. |

Inspection du 12 décembre 2026 par Codex. Les six JPG se décodent en 1024 × 1536 et leurs empreintes sont distinctes entre elles et de celles de la journée. La planche confirme la continuité visuelle des toits, collines et végétation. L’ambiance du matin est plus diffuse sous la pluie et dans l’orage. La revue des dessins précède les vues du soir.

## Montage à préparer après la revue graphique

1. Utiliser le plan portrait de la chambre en 864 × 1536 comme repère commun. Peindre l’extérieur avec une marge autour de toute l’ouverture pour garder une image continue sous les bords, y compris lors des animations.
2. Composer côté extérieur l’éclairage, les plans de végétation et les effets animés de la météo. Prévoir des mouvements propres aux scènes, par exemple une branche au vent, des nuages, des nappes de brouillard, des flocons ou de la pluie. Garder la lumière nocturne et les éclairs du côté extérieur.
3. Replacer l’intérieur détouré par-dessus, avec les montants, traverses, appuis et rideau. Conserver le contour et les transparences du rideau. L’avatar reste devant le décor. Contrôler le raccord sur les bords et les recadrages des différentes vues. Les animations du paysage de printemps échantillonnées dans l’AVIF d’origine devront céder la place aux éléments du dessin actif.

## Échanges accessibles

**Propriétaire, synthèse du 12 décembre 2026** — Travailler sur `develop`, commencer par la chambre et montrer les propositions graphiques avant de coder. Redessiner et animer l’extérieur suivant la saison et la météo, avec la bordure et le rideau devant les effets. Le propriétaire a ensuite retenu la matrice des 96 combinaisons et demandé d’ouvrir la revue avec le printemps en journée.

**Propriétaire, confirmation du 12 décembre 2026** — « ok je valide, tu peux les enregistrer et les documenter en références. Passons à la suite ».

**Assistant, synthèse du 12 décembre 2026** — La recherche graphique s’appuie sur le paysage peint dans la chambre, la continuité d’un même point de vue et la séparation des plans extérieurs et intérieurs pour le futur montage. Les six PNG approuvés sont archivés comme références pour les vues du matin.

Les heures individuelles et les illustrations échangées en dehors de la planche locale ne sont pas consignées dans ce journal.
