# Finalisation de l'incarnation portable — 29/11/2026

Décision explicite du propriétaire : « Maintenant qu'on a fini le reste, tu vas faire l'Incarnation portable. » DEV-078/079 autorisés ; autres suspensions inchangées. Branche `feature/identite-continuite-cognitive`, PR #60, base `7c58b6d` (mémoire et contrats terminés, CI du code `7132f03` verte). Pas de merge, déploiement, API payante, base personnelle ni recette réelle.

## Réalisation

- DEV-078 : validation de la version et des capacités des adaptateurs corporels avant dispatch, refus de vocabulaire invalide, distinction indisponibilité/panne/résultat inconnu et annulation non interceptée. Aucun replay. L'adaptateur JS r21 utilise son arbitre existant ; commandes non supportées sans effet. Observation privée, agrégats sans identifiant de client et statut ambigu si plusieurs rapports frais ; capacités du catalogue distinctes de capacités rapportées.
- DEV-079 : adaptateurs natifs classique et Live via `resolve_voice`, validation de version, intention, capacités et profil résolu. Mêmes réglages historiques (dont Friponne) et mêmes instructions ; aucune sélection automatique ni synthèse supplémentaire. Double local, tests de refus et parité des neuf intentions. Protocole de recette future sur références consenties dans le [contrat](../../architecture/INCARNATION_PORTABLE.md).
- Tests Python et campagne JS r21 enrichis ; pas de maintien r20. Contrôler la CI économique, reconstruction Linux/Windows, export et secrets au HEAD et corriger seulement les défauts de ce lot. La validation indépendante et l'intégration autorisée restent à faire ; cartes non clôturées.

## Limites et reprise

Le r21 Windows (DEV-001), initiative corporelle effective (L2D-01), ART-015/016, moteurs locaux réels, voix dédiée et 3D réelle ne sont pas livrés ici. Les tests de doubles ne prouvent ni rendu physique ni équivalence acoustique. Aucun modèle, asset, permission, budget ou fonctionnalité suspendue changé. Perception, missions/routines et DEV-090 toujours suspendus. Une fois la CI constatée, arrêter avant tout nouveau chantier et documenter le résultat ; attendre la validation/revue Codex ou propriétaire avant intégration.

## Contre-vérification de la disponibilité

Le premier incrément `f682cfe` a réussi la suite économique et le scan secrets ; reconstruction encore en cours lors du contrôle. La revue a identifié un écart : le simple chargement r21 ne prouve pas l'activation des intentions. Le champ additif capabilities du rapport v1 reflète désormais les commandes réellement acceptées ; OFF = reset uniquement, ancien client sans champ = capacités inconnues. Tests Python/JS supplémentaires ; vérifier la CI du nouveau HEAD plutôt que déduire le succès de celle du premier incrément.
