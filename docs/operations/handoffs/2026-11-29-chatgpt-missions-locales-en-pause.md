# Mission : préparer les missions/routines sans activation — 29/11/2026

- Agent : ChatGPT ; arbitrage explicite du propriétaire.
- Branche `feature/identite-continuite-cognitive`, [PR #60](https://github.com/goldaj/jade-vtuber/pull/60), base du gel `7324018`. DEV-072/073 Bloqué pour l'utilisation ; développements du moteur dormant permis.
- Vision DEV-033/034/035 : gel distinct inchangé. Rappels DEV-036 : fonction indépendante conservée.

## Socle existant

Deux plans locaux gratuits (`diagnostic`, `bilan_local`), file bornée, un worker indépendant, checkpoints SQLite, droits/rejeu/expiration, pause/reprise/annulation, plan versionné, aucun rattrapage des échéances passées. Routines manuelles, date ISO UTC, quotidien/hebdomadaire et événement diagnostic_reussi borné. Consultation privée des résultats. Ces capacités sont du code et des preuves synthétiques, pas des services déployés.

## Verrou

`src/jade_runtime/mission_config.py` fixe `MISSIONS_ENABLED = False`. Il ne s'agit ni d'une préférence utilisateur ni d'une variable d'environnement. `main` n'instancie ni moteur ni lecteur, ne migre pas ses tables et ne réveille aucun plan ; `Runtime` refuse les commandes explicites sans moteur et les outils/prompt n'incitent pas à l'exécution. Aucun effacement de données. Le test direct du moteur sur bases temporaires reste possible.

## Suite autorisée

Préparer les plans personnalisés déclaratifs, étapes sélectionnées dans un registre de confiance, approbation humaine, limites locales, contrat pour futur LLM local, résultats intermédiaires, tests hors réseau. Ne pas ajouter de fournisseur cloud, UI, notification, action externe ou déploiement. Avant toute future réactivation : disponibilité prouvée du modèle local, validation de sa capacité et de ses ressources, revue Codex, arbitrage explicite propriétaire, traitement des anciennes routines (pas de reprise sans consentement), tests de non-régression. Aucun changement de main/develop. CI du gel à constater.
