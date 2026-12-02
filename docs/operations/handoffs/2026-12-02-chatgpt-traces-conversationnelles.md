# Traces conversationnelles complètes — 2 décembre 2026

Demande propriétaire : afficher les messages entrants et retours bruts complets dans la console et les fichiers logs. Branche de travail `fix/session-conversation-logs-20261202` depuis develop `f5b8b0e3d2a8f78f0d11ef46c2d2188f08d50e41`. Main inchangée.

## Diagnostic et réalisation

- Le filtre console excluait jade.audit ; le lanceur PyCharm recopie la console dans son journal. Les entrées classiques et llm_raw étaient déjà détaillés dans le journal de session, pas dans la console.
- Liste explicite des événements conversationnels visibles dans les deux destinations ; pas de doublon de résumé dans la console. Réponses SDK Responses enregistrées avant validation, y compris les erreurs/incomplètes, sans modifier la facturation ni le routage.
- Live : reconstruction avant parsing des intentions au changement de locuteur et à la clôture ; les traces locales sont indépendantes de la conservation mémoire, sans modifier les droits de capture ou de livraison. Les traces à la clôture peuvent reprendre le texte affiché auparavant.
- Précision explicite du propriétaire : retirer le masquage des conversations dites privées dans les diagnostics locaux, y compris les métadonnées des messages et le mode Live sans mémoire. Les contrôles d'accès aux conversations et à l'interface d'administration demeurent inchangés.
- Protection des secrets conservée et renforcée sur les champs structurés ; pas d'audio, d'en-têtes d'authentification ni de contenu chiffré. Le masquage reste best effort. Les journaux sont privés, hors Git ; pas de rétroactivité.

## Validation

Tests ajoutés dans test_session_diagnostics.py et test_live_bridge.py ; tests de turn_logging adaptés à l'absence de masquage des conversations privées. L'environnement de chat n'a pas d'accès Git direct au dépôt ni de checkout exécutable ; aucune exécution des tests, validation Codex, recette PC/mobile/Discord ou dépense revendiquée. Contrôler la CI de la PR puis reproduire un tour classique, un tour streaming et un échange Live avec ou sans conservation mémoire. Aucun changement de statut de recette existante.

[Guide des journaux](../reference/SESSION-LOGS.md).

## Correctif du retour de recette Live (02/12)

- La PR #66 n'était pas fusionnée : develop à `f5b8b0e` ne contenait pas les premiers changements. Les six checks de `cba84e6` sont réussis.
- Ajout des événements `live_diagnostics_started`, `live_transcript_delta` et `live_intent_selected`, visibles dans les deux destinations ; snapshot final avant l'écriture mémoire. La progression émet le nouveau texte disponible après masquage sur le texte assemblé, en conservant le dernier mot potentiellement incomplet jusqu'à une frontière. Les snapshots de changement de locuteur et de fermeture restent complets, hors secrets techniques.
- L'intention enregistrée est exactement celle déjà sélectionnée par le runtime : `native_classifier`, `native_tag` ou `delegated_reply`. Aucun changement du contrat audio, des animations, de la mémoire, des règles de capture ou du coût. Les tests ajoutés contrôlent les événements sans fermer la session, les trois provenances et les deux destinations, ainsi qu'un secret fragmenté.
- Validation du nouveau commit : vérifier CI, puis redémarrer Jade sur la version intégrée ; en Live, chercher d'abord live_diagnostics_started, puis live_transcript_delta et live_intent_selected. La présence du marqueur de démarrage sans transcription indique qu'aucun transcript accepté n'est encore arrivé au pont. La recette physique reste à effectuer sur le poste du propriétaire.
