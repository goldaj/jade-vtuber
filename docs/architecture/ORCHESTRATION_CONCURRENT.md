# Orchestration concurrente et missions indépendantes

## Tours

`Runtime` admet des travaux bornés et réserve les entrées classiques par fil/canal. Les opérations Live privées ne sont pas soumises au rejet classique. Un seul travail actif par clé d'historique ; les clés différentes avancent simultanément, dans la limite de génération (2 CLI par défaut) et de tours actifs (8). Les résultats de génération libèrent leur quota avant livraison, tandis que le fil et, si nécessaire, les ressources physiques voix restent réservés. Les ressources audio locales/classiques Discord sont sérialisées. Annulation/expiration avant ou pendant exécution libèrent les compteurs après nettoyage. Les mesures et droits des callbacks sont liés au contexte du tour, pas à un pointeur global. L'arbitrage utilise règles locales et n'interroge le modèle qu'en contention réelle non résolue.

## Bilans du PC sur demande

Sur `develop` depuis le 16 décembre, un bilan se demande depuis le salon ou depuis une conversation. Les deux chemins partagent l’identité et les résultats confirmés. Un appareil peut donc relire le diagnostic demandé depuis un autre canal associé au même propriétaire.

```mermaid
flowchart TD
    A["Config · Bilans du PC"] --> B["POST /api/reports"]
    C["Dialogue classique ou délégation Live"] --> D["Outil runtime_action"]
    B --> E["RuntimeActions · propriétaire vérifié"]
    D --> E
    E --> F{"Opération"}
    F -->|Consulter| G["Historique et étapes confirmées"]
    F -->|Lancer ou reprendre| H["Un seul bilan à la fois"]
    F -->|Suspendre ou annuler| I["Arrêt à la limite d’une étape"]
    H --> J{"Messages en attente"}
    J -->|Oui| K["Laisser passer la conversation"]
    K --> J
    J -->|Non| L["Prochaine étape locale"]
    L --> M["SQLite · résultat et état du bilan"]
    I --> M
    M --> G
    M -->|Étape suivante| J
```

- **Le panneau** utilise `mobile_gateway.py` puis `RuntimeActions.for_turn`. Il ne réserve ni conversation ni lecteur audio. Son actualisation est manuelle.
- **Une demande orale ou écrite** utilise le dialogue habituel. L’outil `report_run` rend soit un état provisoire, soit le bilan. Seul un résultat enregistré fait foi. `report_read` relit un bilan ou liste les dix plus récents.
- **Le calcul** reste sur le PC. `LocalReports` utilise le diagnostic des composants et l’inventaire mémoire et Git. Le planificateur général reste arrêté. La minuterie de cinq minutes pour un diagnostic et d’une minute pour un inventaire inclut les pauses. Après un redémarrage, la reprise reste explicite.
- **La preuve** porte sur l’état observé à la date indiquée. Elle ne confirme jamais qu’une personne a entendu la réponse. Pour les canaux, voir aussi `runtime_health` avec `target=channels`.

[Commandes dans le salon](../handbook/USER_GUIDE.md#bilans-du-pc) · [Détails techniques](../handbook/TECHNICAL.md#bilans-sur-demande--16-décembre-2026)

## Missions locales générales · historique du moteur

Le moteur mission distinct réutilise la base SQLite privée et le contrat de limites. Un plan natif versionné déclare ses étapes et leurs coûts plafonds, leur délai et la sécurité de rejeu. Seuls les plans gratuits et en lecture locale sont admis par le parcours actuel, sur commande humaine vérifiée. Le worker réclame une étape durablement avant de l'exécuter, revérifie l'autorité puis confirme le résultat et l'index de reprise dans une transaction. Il n'exécute pas de plan en l'absence de demande et cède l'admission aux tours en attente. L'arrêt ne transforme pas un résultat inconnu en succès. Un redémarrage suspend les étapes sûres et interdit la reprise automatique des effets incertains. Un plan changé ne reprend pas sous une version différente. Les commandes et preuves sont privées, sans transcript ni accès au coffre. Un seul processus Jade propriétaire de la base est le périmètre actuel ; le déploiement distribué devra ajouter un bail interprocessus et une réconciliation d'effets avant activation de plans payants.

## Limites

La lecture mobile client n'est pas une preuve d'audition ni de fin de lecture sur un autre appareil. Le futur routeur d'audience, les fournisseurs payants pour missions, la création de routines et le contrôle PC ne sont pas réalisés par ce lot. La politique Discord mensuelle 50/40 et l'absence de plafond mobile restent inchangées. Aucun appel réel ni test matériel revendiqué.
