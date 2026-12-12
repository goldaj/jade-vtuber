# Rétablir l’ouverture de GPT-Live sur mobile et Discord

Correctif Codex sur `develop` à partir de `ac39168`, le 12 décembre 2026. La régression concerne la continuité vocale de REC-047. Elle ne modifie aucun statut de recette. [Architecture et limites](../../architecture/LIVE_MOBILE.md#jade-outils-histoire-et-mémoire)

## Échanges accessibles

Extraits du fil de travail dans leur ordre d’apparition, sans horodatage individuel disponible. Ce relevé partiel exclut les conversations de Jade, les données du profil privé et les journaux bruts.

- **Utilisateur** — « jade est cassée sur discord en gpt-live. Elle répond à l'écrit mias pas à l'oral. Répare là »
- **Utilisateur** — « check les logs. Sur l'appli mobile non plus elle ne répond plus »
- **Utilisateur** — « je crois que c'est depuis qu'on a merge la version 3D »
- **Assistant** — « Je vais comparer l’heure du lancement, celle de la fusion 3D et les premières erreurs. Ça permettra de vérifier si cette version était chargée au moment de la panne. »
- **Utilisateur**, à propos de l’avertissement générique — « Normalement les logs affichent tous les contenus. On a supprimé la notion de contenu privé depuis longtemps »
- **Assistant** — « Je vais retrouver où l’exception est remplacée par ce texte et rétablir le détail utile dans le journal local, en gardant les clés et mots de passe masqués. »

## Diagnostic

La même instance a réussi une ouverture mobile et reçu des événements de lecture après l’intégration 3D. Une correction supervisée enregistrée pendant cette conversation a ensuite augmenté le volume des consignes. Les ouvertures suivantes échouaient sur les deux canaux, alors que le chemin texte continuait de fonctionner.

Les journaux indiquaient un rejet générique. La reproduction hors réseau a isolé le rejet dans `LiveConfig.session_config`. Le pont ne réservait que 128 octets pour les ajouts ultérieurs. Le catalogue des intentions, la voix, la priorité du débit et, sur Discord, les consignes du salon faisaient dépasser la borne locale après ce premier contrôle. Le refus précédait l’ouverture chez le fournisseur.

## Correctif et vérification

- `live_runtime.py` et `discord_live.py` passent au pont la configuration effective. La consigne du salon est ajoutée une seule fois à partir du transport vérifié.
- `live_bridge.py` et `live_config.py` mesurent la même composition. Les blocs techniques déplacés restent disponibles dans le même appel. Aucun changement de modèle, d’audio, d’autorisation ou de mémoire durable.
- `tests/test_live_bridge.py` reproduit le cas avec une personnalité fictive de taille fixe, une voix personnalisée, un débit supervisé, des règles accentuées, les outils et de l’historique. Les deux configurations sont contrôlées jusqu’aux validateurs de transport. Un second cas couvre une accumulation de préférences, la resynchronisation possible et le refus d’une personnalité intrinsèquement trop longue.
- La contre-revue a relevé qu’un envoi partiel ne doit pas marquer toutes les règles comme transmises. Le pont laisse la révision en attente dans ce cas. Le profil de l’incident tient en entier après déplacement d’un seul bloc technique.

Lors d’une nouvelle anomalie, comparer `Live context packed` ou `Live context rejected` aux étapes d’ouverture et de lecture. Un test hors réseau ne confirme pas le son entendu sur le téléphone ou dans le salon.

## Résultats et diagnostics locaux

Le correctif d’ouverture `593fc26` a passé 287 tests hors réseau. Après redémarrage par le superviseur PyCharm, la passerelle mobile a répondu avec le mode Live sélectionné et disponible. Le transport vocal Discord a confirmé sa reconnexion. L’audition d’une nouvelle réponse sur chaque appareil reste à vérifier.

Le second changement remplace l’avertissement fixe par la tâche, la trace Python et la cause d’origine, y compris si le code destiné à l’application masque cette cause. En cas de refus du fournisseur, chercher aussi `live_provider_error` dans la console PyCharm ou le fichier local `logs/sessions/`. Il indique le transport, le statut HTTP lorsqu’il existe et le détail de l’erreur structurée. Les réponses aux clients et les métriques conservent leurs formats habituels.

La reproduction d’un échec local vérifie que la cause apparaît une seule fois dans chaque sortie et que les secrets fictifs restent masqués. Des refus simulés sur WebRTC et Discord vérifient le détail fourni dans le journal. Le texte exact d’une exception déjà omise par l’ancienne version ne peut pas être récupéré après coup.

La suite ciblée après le changement de journalisation `7d084dc` a passé 154 tests, dont les transports, les sessions, la passerelle mobile et les traces locales. Cette suite recoupe la précédente.

## Suivi d’usage sur Windows

La nouvelle trace a montré un délai dépassé dans `_observe_usage`. Le relevé du Live dépassait une seconde lorsque la recherche du fuseau Paris échouait pour chaque date. Ce défaut indépendant laissait la voix disponible. Le même calcul sur la base locale en lecture seule est passé de 1,21 s à 11 ms lors des mesures, sans changer le délai ni le calendrier. `paris_clock.py` conserve le résultat de la recherche pour le processus, même en cas d’absence du fuseau. Les deux relevés sont identiques à date égale. Les 33 tests ciblés passent, dont celui du calendrier Windows qui vérifie le passage aux heures d’été et d’hiver avec une seule recherche.

## Passerelle mobile

Après le redémarrage sur `1707e45`, la passerelle a confirmé la disponibilité du suivi et du Live. Un autre avertissement générique était apparu au démarrage. PyCharm vérifie le port en ouvrant une connexion TCP puis la ferme sans envoyer de requête. Le test de la passerelle reproduit cette fermeture avant la première ligne et vérifie que Jade ne tente aucune réponse. Les requêtes non vides continuent de suivre les contrôles HTTP habituels. Les erreurs des parcours HTTP, voix et duplex utilisent la même trace locale que le Live.

Les 58 tests ciblés de la passerelle passent. Sur `238f0a9`, le démarrage local a rejoint le vocal Discord et le mode Live mobile est disponible, sans avertissement au démarrage. La vérification de l’export a révélé que le gabarit court de la démonstration ne provoquait plus le dépassement dans le nouveau test. La personnalité fictive permet de reproduire le même cas dans les deux distributions, sans changer l’application.
