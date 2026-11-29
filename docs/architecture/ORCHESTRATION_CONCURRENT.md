# Orchestration concurrente et missions indépendantes

## Tours

`Runtime` admet des travaux bornés et réserve les entrées classiques par fil/canal. Les opérations Live privées ne sont pas soumises au rejet classique. Un seul travail actif par clé d'historique ; les clés différentes avancent simultanément, dans la limite de génération (2 CLI par défaut) et de tours actifs (8). Les résultats de génération libèrent leur quota avant livraison, tandis que le fil et, si nécessaire, les ressources physiques voix restent réservés. Les ressources audio locales/classiques Discord sont sérialisées. Annulation/expiration avant ou pendant exécution libèrent les compteurs après nettoyage. Les mesures et droits des callbacks sont liés au contexte du tour, pas à un pointeur global. L'arbitrage utilise règles locales et n'interroge le modèle qu'en contention réelle non résolue.

## Missions locales

Le moteur mission distinct réutilise la base SQLite privée et le contrat de limites. Un plan natif versionné déclare ses étapes et leurs coûts plafonds, leur délai et la sécurité de rejeu. Seuls les plans gratuits et en lecture locale sont admis par le parcours actuel, sur commande humaine vérifiée. Le worker réclame une étape durablement avant de l'exécuter, revérifie l'autorité puis confirme le résultat et l'index de reprise dans une transaction. Il n'exécute pas de plan en l'absence de demande et cède l'admission aux tours en attente. L'arrêt ne transforme pas un résultat inconnu en succès. Un redémarrage suspend les étapes sûres et interdit la reprise automatique des effets incertains. Un plan changé ne reprend pas sous une version différente. Les commandes et preuves sont privées, sans transcript ni accès au coffre. Un seul processus Jade propriétaire de la base est le périmètre actuel ; le déploiement distribué devra ajouter un bail interprocessus et une réconciliation d'effets avant activation de plans payants.

## Limites

La lecture mobile client n'est pas une preuve d'audition ni de fin de lecture sur un autre appareil. Le futur routeur d'audience, les fournisseurs payants pour missions, la création de routines et le contrôle PC ne sont pas réalisés par ce lot. La politique Discord mensuelle 50/40 et l'absence de plafond mobile restent inchangées. Aucun appel réel ni test matériel revendiqué.
