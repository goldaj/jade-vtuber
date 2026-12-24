# Mission : répliques statiques de Jade

- Agent : ChatGPT ; demande produit directe du 24 décembre 2026.
- Branche cible : `develop`, base `37350073a1a786cb55c83d3b510af178ea65eda7`. Les changements et cette passation font partie du même commit. Pas de nouvelle carte ni de PR : demande directe de mise à jour de develop ; main inchangée.
- Périmètre : 16 formulations demandées, 17 occurrences dans six modules (la fin de streaming existe avec et sans outils). Aucune nouvelle capacité, aucun changement de limite, de déclencheur, d'autorité, de relance ou de résultat métier.
- Fichiers : `responses_chat.py`, `dialogue.py`, `memory_service.py`, `live_bridge.py`, `cross_channel.py`, `runtime_actions.py` dans `src/jade_runtime/`. Balise d'intention et espace de raccord du streaming conservés.
- Tests adaptés : `test_jade_context.py`, `test_jade_output_budget.py` (deux chemins de streaming), `test_jade_explicit_memory_request.py`, `test_live_bridge.py`, `test_jade_chantiers_20261122.py`.
- Vérifications : compilation Python réussie ; 151 tests ciblés réussis sur une copie de travail du SHA de départ, dépendances installées localement, six modules de tests (les cinq précités et `test_jade_runtime_actions.py`). Commande : `PYTHONPATH=.test-deps:. python -m unittest discover -s tests -v` sur la copie limitée aux six modules de tests. Comparaison AST avant/après des six modules runtime : 17 constantes textuelles différentes, structure restante identique. Aucun appel de fournisseur, aucune recette physique.
- Validation distincte : les 16 correspondances sont vérifiées dans les 17 occurrences, la compilation et les tests ciblés passent. Les seuils restent inchangés ; les nouvelles répliques humoristiques ne constituent pas un diagnostic matériel, et « J'attends la réponse » ne constitue pas une confirmation technique ou une nouvelle attente.
- Livraison : mise à jour Git de develop uniquement. **Ne pas redéployer, ne pas redémarrer Jade, ne pas publier d'APK sans nouvelle demande du propriétaire.** La recette vocale réelle reste différée.

## Échanges accessibles

Le propriétaire a demandé après l'inventaire des réponses codées en dur de raccourcir et personnaliser les 16 formulations, notamment celles liées aux limites de contexte et de génération, à la mémoire, aux délégations Live et aux transferts Discord. Les nouvelles répliques sont reproduites exactement dans le code. Il a expressément demandé d'intégrer les modifications dans develop sans redéployer Jade pour l'instant.

Réponse : intégration limitée aux chaînes demandées, tests et documentation associée ; pas de changement sur main ni d'action sur la production.
