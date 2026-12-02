# Traces conversationnelles complètes — 2 décembre 2026

Demande propriétaire : afficher les messages entrants et retours bruts complets dans la console et les fichiers logs. Branche de travail `fix/session-conversation-logs-20261202` depuis develop `f5b8b0e3d2a8f78f0d11ef46c2d2188f08d50e41`. Main inchangée.

## Diagnostic et réalisation

- Le filtre console excluait jade.audit ; le lanceur PyCharm recopie la console dans son journal. Les entrées classiques et llm_raw étaient déjà détaillés dans le journal de session, pas dans la console.
- Liste explicite des événements conversationnels visibles dans les deux destinations ; pas de doublon de résumé dans la console. Réponses SDK Responses enregistrées avant validation, y compris les erreurs/incomplètes, sans modifier la facturation ni le routage.
- Live : reconstruction avant parsing des intentions au changement de locuteur et à la clôture ; aucune trace supplémentaire lorsque la conservation est désactivée. Les traces à la clôture peuvent reprendre le texte affiché auparavant.
- Protection des secrets conservée et renforcée sur les champs structurés ; pas d'audio, d'en-têtes d'authentification ni de contenu chiffré. Le masquage reste best effort. Les journaux sont privés, hors Git ; pas de rétroactivité.

## Validation

Tests ajoutés dans test_session_diagnostics.py et test_live_bridge.py. L'environnement de chat n'a pas d'accès Git direct au dépôt ni de checkout exécutable ; aucune exécution des tests, validation Codex, recette PC/mobile/Discord ou dépense revendiquée. Contrôler la CI de la PR puis reproduire un tour classique, un tour streaming et un échange Live avec conservation active. Aucun changement de statut de recette existante.

[Guide des journaux](../reference/SESSION-LOGS.md).
