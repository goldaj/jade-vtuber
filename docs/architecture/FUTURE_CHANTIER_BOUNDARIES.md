# Préparatifs d'architecture — lots futurs (PR #60, 29/11/2026)

**Lecture actuelle** — Le tableau garde le périmètre du 29 novembre. Voir la [file de développement](../backlog/README.md), les [bilans manuels](ORCHESTRATION_CONCURRENT.md#bilans-du-pc-sur-demande) et la [passation du 16 décembre](../operations/handoffs/2026-12-16-codex-evolution-jade.md) pour les incréments effectivement intégrés.

Le propriétaire a demandé de préparer uniquement les travaux d'architecture de confiance >= 7/10 pendant les chantiers conscience et incarnation. Les notes suivantes sont des estimations de faisabilité **du préparatif**, non une promotion de priorité ni un démarrage complet. Les cartes et leurs dépendances restent canoniques.

| Carte | Confiance | Frontière retenue | Non livré |
| --- | ---: | --- | --- |
| DEV-072 | 7/10 | MissionLimits, Machine d'états et référence ActionInvocation. Worker futur distinct du TurnArbiter, stockage durable avec clé idempotente et checkpoints. | Worker, admission budgétaire, reprise réelle, VPS. |
| DEV-073 | 8/10 | Routine future composée uniquement d'actions déclarées et versionnées. Simulation déterministe avant activation, validation de chaque effet, arrêt sur révocation. | Planificateur, DSL, déclencheurs, boucle d'exécution. |
| DEV-074 | 8/10 | ActionInvocation et FutureActionExecutor : agent PC privé, schémas allowlist, autorité vérifiée par le serveur, résultats bornés. | Agent Windows, capture, exécution de commandes, shell. |
| DEV-058 | 8/10 estimée | Horloge et saison locales; météo externe comme observation horodatée à durée de vie explicite; défaut inconnu, pas de polling LLM. | Source météo, assets, transitions. |
| DEV-059 | 8/10 estimée | Catalogue des options effectivement disponibles et choix sémantique; résultat accepté/observé séparé, priorité manuelle. Réutiliser registre et body_contract. | Choix volontaires, arbitrage du décor, changement de modèle. |
| DEV-064 | 7/10 estimée | État du décor versionné et horodaté, identifiants stables, migration et contrôle CAS; restaurer seulement les assets disponibles. | Persistance, simulation des occupations. |
| DEV-065 | 8/10 estimée | Chronologie comme projection de références mémorielles vérifiées et dates observées (ou inconnues); invalidation sur oubli. | Journal personnel et collecte, UI, inférence. |

## Règles des futures missions

- Un worker prend une demande explicitement approuvée avec état, échéance, limites et clé d'opération stables. Aucun appel de fournisseur en veille. Une limite de mission ne modifie ni mobile ni Discord 50/40 €.
- Écriture atomique du checkpoint et de la réservation avant chaque effet, consommation unique, résultat observé séparé; une interruption ambiguë passe à UNKNOWN sans rejeu automatique. Vérifier les permissions à chaque étape, une confirmation expirée ne donne pas de droit.
- L'hébergement indépendant (DEV-043) et la concurrence des conversations restent des dépendances distinctes. Aucun nouveau processus ou serveur n'est ouvert sur cette branche.
- Les limites chiffrées de MissionLimits sont des plafonds conservateurs du contrat de test, pas une politique de production. Les adapters futurs doivent négocier leurs limites et être configurés explicitement.

## Écartés de ce lot

DEV-063 et DEV-077 sont notés 6/10 et ne sont pas démarrés; les abstractions génériques ne préjugent pas de leurs implémentations. Aucun modèle 3D, commande OS, accès réseau, portefeuille ou appel payant activé. Les abstractions 2D et vocales relèvent de DEV-078/079; conserver les dépendances DEV-001/L2D-01.