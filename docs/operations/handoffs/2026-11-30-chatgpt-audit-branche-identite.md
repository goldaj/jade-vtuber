# Audit de la branche identité et continuité cognitive — 30/11/2026

Mandat propriétaire : audit de toute la branche puis correction des anomalies avérées, strictement sans élargir le périmètre. Branche `feature/identite-continuite-cognitive`, PR #60, base de comparaison `021b4059`, tête initiale `f4d1bbf`, 74 commits, 130 fichiers, +14 900/-1 537 lignes selon GitHub. Les trois workflows de cette tête initiale sont verts. Revue simulée par spécialités (pas de Codex indépendant). Pas de merge, déploiement, recette réelle, base privée, appel API ou levée de suspension.

## Lot 1 — routage, contrats et sécurité

- Orchestration : un adaptateur chat déclarant l'absence de streaming ne doit pas démarrer une lecture anticipée vide. Choix sémantique écarté si les têtes changent pendant l'attente, y compris si décision et réveil arrivent ensemble. Erreurs fournisseur journalisées par type, pas de message privé.
- Voix : distinguer absence de chemin PCM et échec d'une lecture déjà sélectionnée ; retour booléen réel et pas de synthèse WAV de secours, fermer la source même si le wrapper DSP n'a pas démarré. En production, livraison vocale Discord non confirmée = échec de tour et pas de curation comme échange livré. L'audio anticipé respecte la négociation PCM.
- Confidentialité Live : la rétention durable prime sur un paramètre retain obsolète transmis par un worker, y compris après redaction. Vérifier les autorisations après le claim, et refuser le type d'événement non textuel.
- Tests ciblés ajoutés ; vérifier CI au HEAD. Vérifier ensuite mémoire/identité, contrats/observations corporelles, cycle de vie Live, modules suspendus, documentation et preuves de test. Corriger seulement anomalies avérées. Le statut des cartes n'est pas clôturé par cet audit.
