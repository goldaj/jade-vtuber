# Maintenance des branches de Jade

`develop` reçoit les changements courants. Le propriétaire autorise explicitement chaque mise à jour de `main`.

## Synchronisation du 23 décembre 2026

Le propriétaire a demandé d’aligner `main` sur `develop` en conservant uniquement ces deux branches, sans redémarrage ni déploiement. La [PR 81](https://github.com/goldaj/jade-vtuber/pull/81) comprend les deux livraisons du Dressing, les consignes GOLD-R&D limitées à la recherche et la [mise en cohérence de l’inventaire 3D](../operations/handoffs/2026-12-23-codex-inventaire-r21.md). `5241fa1` est le point de retour de `main` avant cette opération. Toute promotion ultérieure nécessite une nouvelle demande.

## Version de référence du 22 décembre 2026

Le propriétaire a demandé de reprendre tout `develop` dans `main`, documentation incluse. Le code de [Jade 2.7.2](https://github.com/goldaj/jade-vtuber/commit/7e3a6a7fb8f8a6819cb4392b5536713967a14604) descend de la référence précédente `ab666b5`. La [passation](../operations/handoffs/2026-12-22-codex-reprise.md) accompagne cette avance rapide. L’autorisation concerne cette livraison uniquement.

Après publication, comparer `git ls-remote --heads origin` et `git branch -vv`. Garder `main` et `develop`. Un répertoire de travail détaché ne constitue pas une branche. Vérifier ses apports propres avant toute intervention.

## Version de référence du 20 décembre 2026

Après la [validation du lecteur Web en GPT-Live](../operations/handoffs/2026-12-20-codex-lecture-web.md#validation-du-propriétaire), le propriétaire a demandé de reprendre tout `develop` dans `main`. La version testée [`5a9600c`](https://github.com/goldaj/jade-vtuber/commit/5a9600cc9b689385c36bb1e95b2b3ab46baea894) inclut notamment le client Android natif 2.0.1, les évolutions du dialogue et la lecture Web sur le PC. Le dernier commit de préparation consigne la validation sans modifier le code.

L’[ancienne référence du 16 décembre](https://github.com/goldaj/jade-vtuber/commit/1e742881247f4425c094109e80891f734f8fe282) reste dans l’historique de la version livrée. La mise à jour se fait par avance rapide. Les branches de travail non intégrées gardent leur historique distinct.

## Point de retour avant le nettoyage du 27 novembre 2026

La fusion `e5dd826` sur `main` contient exactement l’arbre de `develop@56eb108`. Elle réunit les historiques des deux branches et fixe l’état du produit avant le nettoyage. [Instantané GitHub](https://github.com/goldaj/jade-vtuber/commit/e5dd826)

## Retirer des branches intégrées ou arrêtées

1. Actualiser les références et relever les pointes, les PR liées et les worktrees locaux.
2. Vérifier l’ascendance. Pour une branche divergente ou fusionnée par squash, comparer aussi les changements pour repérer les apports uniques.
3. Conserver les apports à reprendre dans une archive Git vérifiée. Vérifier les fichiers non commités du worktree et conserver les sources d’art uniques.
4. Retirer les références autorisées par leur nom exact. Confirmer la liste distante après le push et inscrire le point de restauration dans la passation de nettoyage.

Les règles de protection souhaitées pour `main` concernent la suppression et le force-push. Le statut de la carte OPS-017 correspond à l’arbitrage du propriétaire. Vérifier le réglage actuel dans GitHub avant de se fonder sur sa présence. [Arbitrage OPS-017](../operations/handoffs/2026-11-21-chatgpt-ops017-protection-branches.md)

Les relevés de novembre antérieurs au nettoyage documentent les branches, les réconciliations et les résultats de test observés à leur date. [Archive des relevés](../history/audits/BRANCH_MAINTENANCE-2026-11-18.md)
