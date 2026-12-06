# Interrupteur d’ambiance du décor

Le propriétaire a demandé le 6 décembre 2026 de pouvoir activer et désactiver l’ambiance du décor sur `develop`. Le réglage se trouve dans le panneau météo de `salon.html`. Il s’applique à la chambre, à la cuisine et au salon. La case est cochée par défaut pour conserver le comportement des installations existantes.

À la désactivation, `room-world.js` retire les effets d’heure, de saison et de météo. Une réponse météo ou une position reçue après la désactivation doit être ignorée. Si le salon est visible, il signale à Jade le rendu d’origine de la pièce affichée. Jade peut toujours répondre à une question météo en conversation avec son outil. Une réouverture du salon reprend la préférence locale. À la réactivation, la ville mémorisée ou la position du téléphone fournit de nouveau le lieu du décor.

Les tests de `mobile_room_world_test.js`, exécutés par `test_jade_world_weather.py`, vérifient la persistance et l’annulation des recherches en cours, y compris les réponses GPS qui arrivent après la désactivation. Les 8 tests du module météo et les 13 tests de contrat de l’interface mobile, du portrait et du plein écran passent.

Dans Chromium au format mobile (393 × 873), le parcours depuis la connexion a été vérifié avec une météo et une position simulées. Après sélection de Strasbourg, décocher la case retire la pluie. La chambre, la cuisine et le salon reprennent leur apparence d’origine. La case reste décochée après rechargement et reconnexion. La recocher rétablit la pluie pour Strasbourg sans nouvelle demande de position.

Le parcours à vérifier sur téléphone figure dans la [recette Android REC-056](../../backlog/02-RECETTE.md#rec-056--ambiances-synchronisées-des-trois-pièces). Le [manuel de la branche](../../handbook/BRANCH_STATE.md) décrit le réglage.
