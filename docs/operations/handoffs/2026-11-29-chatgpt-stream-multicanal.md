# Reprise des refontes : Stream multicanal — PR #60

Base `bb2f480` : les trois workflows sont verts, dont reconstruction Linux/Windows et exports isolés. Décision propriétaire du 29/11 : adopter le mode Stream proposé, modifier l'ordre des travaux et démarrer. [Plan canonique](../../backlog/PLAN-STREAM-MULTICANAL.md).

DEV-086 engagé : enveloppe d'interaction versionnée, rattachement au Work réel, choix conversation, réservation et métriques sans changement du routage ni de la mémoire. Tests ajoutés : provenance/identité, temps UTC et inconnu, audience prudente, séparation de clés, immutabilité, ordre de file et admission classique. CI sur le nouveau HEAD à constater.

DEV-087 à 090 restent à faire. Les 7 idées anciennes transférées ont été retirées des lignes actives du catalogue. Pas de changement de main/develop, de configuration privée, de politique financière, d'activation réelle Twitch/OBS, ni de validation Codex. L'architecture cible Stream suppose un vocal serveur explicitement lié, pas un appel Discord privé natif non vérifié. Les tests ne seront déclarés réussis qu'après observation.
