# Mission : finalisation mémoire puis contrats techniques — 29/11/2026

- Agent ChatGPT ; branche `feature/identite-continuite-cognitive`, PR #60 ; base `4332bfb` (64 commits).
- **Décision propriétaire du 29/11/2026 (reprise suivante) : terminer d'abord la mémoire résiduelle NRM-07/08/11/13, puis les contrats techniques DEV-082/ARC-14/15/16/17 applicables.** Ne pas engager DEV-078/079 (incarnation portable) avant nouvel accord explicite. Perception, missions/routines et DEV-090 restent suspendues selon décisions précédentes. Pas d'appel payant, base personnelle, recette physique, fusion ni déploiement. Revue Codex distincte ultérieure.
- CI de base : économique/secrets/Linux et export Linux verts, deux jobs Windows en échec sur `test_mission_release_lock_leaves_memory_and_dialogue_available` (WinError 32 SQLite ouvert dans le test). Corrigé par fermeture explicite ; recontrôler le nouveau HEAD.

## Lot mémoire — NRM-08/11

NRM-08/11 : extension additive des index dérivés à un petit vocabulaire français de faits (date de naissance, résidence, métier), relations littérales et événements explicitement datés. Clés versionnées et empreintes sans duplication des textes, FK et invalidation ; conservation des résumés originaux, provenance, distinction dates d'événement et persistance, candidats non vérifiés, contradictions et valeurs coexistantes signalées sans remplacement. Rappel volontaire uniquement, bornes de 3 groupes et 8 observations par groupe. Maintenance explicite par lots keyset des anciens N2/N3 sur copie autorisée, idempotente et sans écriture canonique. Aucun scan automatique du stock, ni nouvel appel IA, ni changement N1/N2/N3. Test intégré sur base temporaire. CI à constater.

Suite : NRM-07 mesures comparatives et optimisations justifiées ; NRM-13 intégrité/transfert/restauration, puis DEV-082 contrats techniques. Aucune clôture Done ni validation Codex intermédiaire. Ne pas commencer l'incarnation après ce lot.
