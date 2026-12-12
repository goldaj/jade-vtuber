# Rétablir l’ouverture de GPT-Live sur mobile et Discord

Correctif Codex sur `develop` à partir de `ac39168`, le 12 décembre 2026. La régression concerne la continuité vocale de REC-047. Elle ne modifie aucun statut de recette. [Architecture et limites](../../architecture/LIVE_MOBILE.md#jade-outils-histoire-et-mémoire)

## Échanges accessibles

Extraits du fil de travail dans leur ordre d’apparition, sans horodatage individuel disponible. Ce relevé partiel exclut les conversations de Jade, les données du profil privé et les journaux bruts.

- **Utilisateur** — « jade est cassée sur discord en gpt-live. Elle répond à l'écrit mias pas à l'oral. Répare là »
- **Utilisateur** — « check les logs. Sur l'appli mobile non plus elle ne répond plus »
- **Utilisateur** — « je crois que c'est depuis qu'on a merge la version 3D »
- **Assistant** — « Je vais comparer l’heure du lancement, celle de la fusion 3D et les premières erreurs. Ça permettra de vérifier si cette version était chargée au moment de la panne. »

## Diagnostic

La même instance a réussi une ouverture mobile et reçu des événements de lecture après l’intégration 3D. Une correction supervisée enregistrée pendant cette conversation a ensuite augmenté le volume des consignes. Les ouvertures suivantes échouaient sur les deux canaux, alors que le chemin texte continuait de fonctionner.

Les journaux indiquaient un rejet générique. La reproduction hors réseau a isolé le rejet dans `LiveConfig.session_config`. Le pont ne réservait que 128 octets pour les ajouts ultérieurs. Le catalogue des intentions, la voix, la priorité du débit et, sur Discord, les consignes du salon faisaient dépasser la borne locale après ce premier contrôle. Le refus précédait l’ouverture chez le fournisseur.

## Correctif et vérification

- `live_runtime.py` et `discord_live.py` passent au pont la configuration effective. La consigne du salon est ajoutée une seule fois à partir du transport vérifié.
- `live_bridge.py` et `live_config.py` mesurent la même composition. Les blocs techniques déplacés restent disponibles dans le même appel. Aucun changement de modèle, d’audio, d’autorisation ou de mémoire durable.
- `tests/test_live_bridge.py` reproduit le cas avec un profil fictif, le texte de base public, une voix personnalisée, un débit supervisé, des règles accentuées, les outils et de l’historique. Les deux configurations sont contrôlées jusqu’aux validateurs de transport. Un second cas couvre une accumulation de préférences, la resynchronisation possible et le refus d’une personnalité intrinsèquement trop longue.
- La contre-revue a relevé qu’un envoi partiel ne doit pas marquer toutes les règles comme transmises. Le pont laisse la révision en attente dans ce cas. Le profil de l’incident tient en entier après déplacement d’un seul bloc technique.

Lors d’une nouvelle anomalie, comparer `Live context packed` ou `Live context rejected` aux étapes d’ouverture et de lecture. Un test hors réseau ne confirme pas le son entendu sur le téléphone ou dans le salon.
