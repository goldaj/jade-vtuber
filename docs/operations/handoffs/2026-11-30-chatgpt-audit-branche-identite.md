# Audit de la branche identité et continuité cognitive — 30/11/2026

Mandat propriétaire : audit de toute la branche puis correction des anomalies avérées, strictement sans élargir le périmètre. Branche `feature/identite-continuite-cognitive`, PR #60, base de comparaison `021b4059`, tête initiale `f4d1bbf`, 74 commits, 130 fichiers, +14 900/-1 537 lignes selon GitHub. Les trois workflows de cette tête initiale sont verts. Revue simulée par spécialités (pas de Codex indépendant). Pas de merge, déploiement, recette réelle, base privée, appel API ou levée de suspension.

## Lot 1 — routage, contrats et sécurité

- Orchestration : un adaptateur chat déclarant l'absence de streaming ne doit pas démarrer une lecture anticipée vide. Choix sémantique écarté si les têtes changent pendant l'attente, y compris si décision et réveil arrivent ensemble. Erreurs fournisseur journalisées par type, pas de message privé.
- Voix : distinguer absence de chemin PCM et échec d'une lecture déjà sélectionnée ; retour booléen réel et pas de synthèse WAV de secours, fermer la source même si le wrapper DSP n'a pas démarré. En production, livraison vocale Discord non confirmée = échec de tour et pas de curation comme échange livré. L'audio anticipé respecte la négociation PCM.
- Confidentialité Live : la rétention durable prime sur un paramètre retain obsolète transmis par un worker, y compris après redaction. Vérifier les autorisations après le claim, et refuser le type d'événement non textuel.
- Tests ciblés ajoutés ; vérifier CI au HEAD. Vérifier ensuite mémoire/identité, contrats/observations corporelles, cycle de vie Live, modules suspendus, documentation et preuves de test. Corriger seulement anomalies avérées. Le statut des cartes n'est pas clôturé par cet audit.

## Lot 2 — reprise, mémoire et contrôle

- Tête du premier lot `7bd68ab` : scan secrets et tests économiques verts ; reconstruction complète en cours au moment de ce constat.
- Rattrapage des exceptions Live de type runtime après l'appel fournisseur sans ID : création inconnue, bail invalidé, registre/usage persistés, pas de réessai. Motif terminal non technique non conservé. Un rollback d'action échoué consomme le code dans le registre, test après réinstanciation ; consultation SQLite indisponible renvoie un refus.
- Un résultat Live statut-seul reste possible hors conservation, sans remettre le contenu redacté. Le test de lecture non confirmée est effectivement découvert par unittest, consomme le PCM et vérifie l'absence de WAV.
- Les projections de mémoire bornées ne masquent plus une contradiction connue au profit de valeurs coexistantes ; les deux observations restent visibles. Vérification minimale de l'identité de la base lors du transfert et symétrie du plafond d'archive.
- Revues croisées ciblées des interfaces, orchestration, sécurité, mémoire, voix/Live, observations corporelles et modules suspendus à partir de l'inventaire intégral de PR. Pas de preuve de revue ligne à ligne de tous les 130 fichiers ; aucune validation indépendante Codex ni physique. CI au HEAD et constat final à vérifier. Pas d'intégration ni changement de statut métier.

## Lot 3 — cohérence des preuves et de l'état corporel

- Lot 1 : trois workflows verts. Lot 2 : scan secrets et CI économique verts, reconstruction en cours au moment de ce constat.
- Historique RAM Discord vocal classique aligné sur la confirmation de livraison : marqueur d'interruption en cas d'échec après tentative et autorité encore valide, aucun texte fictivement prononcé. Expiration avant livraison = échec. Contrat du corps : refus avant dispatch si déclaration illisible ; résultat inconnu pour toute exception ordinaire après dispatch (aucun rejeu, annulation non interceptée), raison typée et observation r21/indisponible incohérente refusée.
- Contrôles de périmètre : `MISSIONS_ENABLED=False`, `PRIVATE_VISION_ENABLED=False`, aucun changement des compositions, budgets, politiques d'accès, fournisseurs, voix ou assets. Pas de recette physique ni fusion. Vérifier les workflows de ce HEAD avant validation.


## Constat final après reprise du 30/11/2026

Les trois lots correctifs sont publiés. Le SHA de code `613448358cb6122b18e256b6ebe4a60df0022b5d` (77 commits, 131 fichiers modifiés depuis `develop` à ce stade ; aucune divergence amont) a réussi les trois workflows. Les logs des cinq jobs de tests ont été consultés après la fin des deux jobs Windows.

| Suite | Tests recensés | Ignorés | Réussis | Échecs |
| --- | ---: | ---: | ---: | ---: |
| Économique | 1186 | 14 | 1172 | 0 |
| Linux | 1186 | 3 | 1183 | 0 |
| Windows | 1186 | 2 | 1184 | 0 |
| Export isolé Linux | 1186 | 13 | 1173 | 0 |
| Export isolé Windows | 1186 | 12 | 1174 | 0 |

- [CI économique](https://github.com/goldaj/jade-vtuber/actions/runs/46362092280), compilation et tests navigateur r21 : réussis.
- [Reconstruction complète et exports isolés](https://github.com/goldaj/jade-vtuber/actions/runs/46362092256) : les quatre jobs réussis, y compris contrôles documentaires, démos hors ligne et lanceurs Windows.
- [Scan de secrets](https://github.com/goldaj/jade-vtuber/actions/runs/46362092289) : réussi, y compris contrôle du scanner par secret synthétique et historique récupéré.

**Fin de l'audit correctif dans le périmètre engagé :** aucun correctif restant identifié par les revues ciblées et les tests observés. Pas de preuve d'une lecture exhaustive ligne par ligne ni d'absence de tout défaut. Les panels sont des perspectives simulées par ChatGPT ; ils ne constituent pas une validation Codex indépendante. La CI valide le SHA de code ci-dessus ; le commit de clôture suivant est strictement documentaire. Ne pas relancer le développement de ces lots sans anomalie avérée. La PR #60 reste en brouillon, en attente de contre-validation Codex ou propriétaire, puis d'intégration autorisée dans develop et des recettes réelles applicables. Aucune carte marquée Done par cet audit ; aucun changement de code, d'assets, de configuration ou de périmètre pendant cette reprise documentaire. Les suspensions DEV-033/034/035, DEV-072/073 et DEV-090 sont maintenues.
