# Consolidation des branches Jade — 30/11/2026

**Décision propriétaire :** fusionner toutes les branches existantes sur une nouvelle branche `chantier-architectural-jade` ; le propriétaire supprimera les autres à l'exception de main et develop. Aucune fusion vers ces dernières.

## Preuves Git

| Branche d'origine | Tête au moment du merge |
| --- | --- |
| main | `ad1e1e64676107bbbb1cd24fef53078ee963d14c` |
| develop | `021b4059d44d099f32fe89174a6fa85cf1492f0c` |
| docs/autonomie-incarnation-jade-20261129 | `49cc51799b581f38c645891d08c287205bae36a3` |
| docs/personnalisation-jade-20261129 | `bb27da89aaa471494c8cc04962811f09f359d3f8` |
| feature/identite-continuite-cognitive | `618e69aca4ffcfe6941ed9bf9f99931d8ee280f1` |

Les deux branches docs et develop sont déjà ancêtres de la branche identité. main a six commits propres mais un arbre identique à l'ancêtre commun `01351b1e7f84e113d8853ae37ac48819856b6d51`. Le [merge b624919](https://github.com/goldaj/jade-vtuber/commit/b62491916edaab04316352ee6f9e941df6f56aa2) a deux parents (identité et main) et exactement le même arbre Git `0b3e474e6d6211dfc452b78cca4c556db8007199` que la branche identité. Comparaisons des cinq branches contre le merge : chacune a zéro commit exclusif. Aucun conflit ni changement de code, asset, configuration, ni suppression de branche par l'agent.

## Reprise et validation

[PR #61](https://github.com/goldaj/jade-vtuber/pull/61) en brouillon, remplace la [PR #60](https://github.com/goldaj/jade-vtuber/pull/60) qui reste la référence historique. [Audit correctif et preuves](2026-11-30-chatgpt-audit-branche-identite.md). CI du dernier SHA de code `6134483` entièrement verte, aucune nouvelle preuve de recette physique ni validation Codex. La consolidation et sa documentation ne modifient pas le code testé. Consulter les nouveaux workflows sur #61. Contre-validation distincte et autorisation avant intégration dans develop ; aucun statut de carte modifié. Les suspensions DEV-033/034/035, DEV-072/073 et DEV-090 demeurent.
