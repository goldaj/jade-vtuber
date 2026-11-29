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


## Préparation des plans personnalisés (DEV-072)

DEV-072 : moteur dormant de plans personnalisés version 1. Adaptateur local_only=True et révision explicites, sélection programmée de confiance, aucun fallback cloud. Proposition une seule fois après demande humaine privée, résultat JSON strict borné (1–8 étapes, 30–3600 s), registre des étapes natives gratuites et raisonnement local textuel ; aucun code, outil arbitraire ou paramètre natif libre. Brouillon SQLite lié au propriétaire/canal, expire 5 min, empreinte du plan, objectif et révision, confirmation ou refus humain, déduplication et reprise explicite. Checkpoints du même travail seulement pour chaque étape locale, sortie et tokens plafonnés, tentatives bornées, aucun coût API réservé. Composition future exige à la fois verrou source levé ET factory locale déclarée ; verrou reste False. Aucun fournisseur concret, interface ni outil de proposition en production. Tests sur doubles de LLM et SQLite, CI à constater.

Le futur appelant privé utilisera `MissionEngine.propose_custom` pour la demande humaine explicite ; confirmation par `!jade-mission confirmer ID`, refus par `!jade-mission refuser ID`. Aucun outil LLM ni route HTTP d'admission n'est raccordé à ce stade. Le backend local doit être audité pour absence de réseau, d'outils et d'effets, capacité de respecter limites et annulation ; le booléen ne prouve pas une isolation OS. Le moteur actuel reste mono-worker par prudence en attendant la mesure des ressources locales. Les routines existantes conservent leurs étapes diagnostiques ; l'extension future aux actions autorisées et les recettes matérielles sont distinctes. Pas de relance automatique d'un brouillon et pas de reprise de production sans nouvelle autorisation. CI à constater.


## Concurrence et arrêt

DEV-072 : exclusion mutuelle entre planification locale et exécution des étapes du worker ; les nouveaux travaux restent en file pendant une proposition. Annulation de la tâche réelle du planificateur lors de l'arrêt, attente bornée de sa fin (adaptateur non coopératif = échec observable, à résoudre avant activation), réveil du worker à la fin de la proposition, aucun brouillon validé après révocation/arrêt. Test synthétique de contention et annulation. Aucun changement de verrou, de perception ou de fournisseurs réels.

Le lancement du planificateur et de chaque étape reste conditionné à la disponibilité de dialogue ; pas de préemption GPU garantie après admission. Le mono-worker est volontaire en attendant les mesures matérielles. CI économique et secrets du verrou 7d5671f réussis ; reconstruction intermédiaire annulée. Recontrôler le dernier HEAD.


## Checkpoint de reprise — moteur dormant

Les trois commits `7d5671f` (verrou), `6fb5558` (plans locaux personnalisés) et `31dd700` (exclusion planificateur/worker, annulation) sont publiés. Le socle préparé reste dormant ; ne pas élargir le périmètre aux interfaces, actions externes, usages Live, fournisseurs effectifs ni à la réactivation avant disponibilité de l'IA locale et nouvel accord. Les limites restantes sont une condition de future activation, non un blocage de la validation des autres lots. Le moteur conserve un worker et le contrat de planification borné ; les ressources et l'annulation d'un véritable modèle local devront être mesurées. Aucun appel payant ni déploiement.
