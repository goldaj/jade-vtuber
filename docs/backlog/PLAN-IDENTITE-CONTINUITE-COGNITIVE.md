# Chantier — Jade : identité et continuité cognitive

**Statut du chantier : réalisation sur branche dédiée, validation et intégration restantes.** Date : 29/11/2026. Branche `feature/identite-continuite-cognitive`, base `develop@021b4059d44d099f32fe89174a6fa85cf1492f0c`. [Passation](../operations/handoffs/2026-11-29-chatgpt-identite-continuite-cognitive.md) · [Backlog canonique DEV](01-DEVELOPPEMENT.md) · [DoD](DEFINITION_OF_DONE.md).

## Objectif produit et non-objectifs

Une seule Jade, dont l'identité, les souvenirs, les apprentissages et l'évolution persistent après redémarrage, d'un canal à l'autre et lors d'un futur remplacement du LLM. Le modèle produit les réponses à partir de ce contexte ; il ne constitue pas à lui seul l'identité. Conserver les décisions et la personnalité existantes, éviter un changement arbitraire du caractère. Ne pas attendre le PC local et ne pas engager de réentraînement, fine-tuning, nouvel abonnement, embeddings distants obligatoires, migration vers un LLM local, nouvelle voix/corps ou traitement permanent en veille. Une identité portable ne garantit pas les mêmes formulations ni les mêmes capacités sur deux modèles.

Ce chantier couvre exactement les sept travaux retenus (les priorités P1/P2 préexistantes sont conservées). L'inférence réelle future sera un choix séparé après benchmark du matériel, coût, latence, qualité et autorisation. Aucune nouvelle capacité d'action, modification de sécurité, redémarrage ou droit auto-modifiable. DEV-068/069/072/078/079, ARC-14 à 17, ARC-11, les autres chantiers P0/P1 et P3/P4 ne sont pas engagés ici.

## Inventaire de l'existant et points d'intervention

Constats tirés des sources au SHA de base et des contrats documentés, pas d'exécution :

| Zone | Code existant / constat | Delta à réaliser |
| --- | --- | --- |
| Assemblage classique | [main.py](../../main.py) charge le prompt via `load_prompt`, construit Dialogue et MemoryService ; [dialogue.py](../../src/jade_runtime/dialogue.py) possède déjà ChatBackend Protocol, un prompt, contexte/historique par session et invalidation ; [orchestrator.py](../../src/jade_runtime/orchestrator.py) prépare les tours | Conserver interfaces existantes, créer un assembleur commun de contexte d'identité versionné ; isoler sérialisation fournisseur et informations de canal |
| Mémoire | [memory_store.py](../../src/jade_runtime/memory_store.py) gère recherche globale, dates, rappel et purge ; [memory_service.py](../../src/jade_runtime/memory_service.py) cherche localement (requête tronquée à 120 caractères), classe, ajoute jusqu'à 4 Core self ; dates formatées à 10 caractères, historique récupéré séparément ; [memory_relevance.py](../../src/jade_runtime/memory_relevance.py) classe les candidats | Propager les dates ; améliorer recherche/associations, sans deuxième base ni régression de droits ; distinguer faits, hypothèses et préférences |
| Live | [live_bridge.py](../../src/jade_runtime/live_bridge.py) construit le contexte et conserve les événements, curation et écritures différées ; [live_provider.py](../../src/jade_runtime/live_provider.py) possède LiveProvider Protocol et OpenAILiveProvider ; [discord_live_provider.py](../../src/jade_runtime/discord_live_provider.py) construit la session Discord et l'ouvre | Même identité et règles au démarrage/reprise/rafraîchissement sûr ; conserver événement source, idempotence, séparation des transports, capacité de délégation |
| Configuration | [config.py](../../src/jade_runtime/config.py), [live_config.py](../../src/jade_runtime/live_config.py), [discord_config.py](../../src/jade_runtime/discord_config.py) ; [prompt public de référence](../../config/templates/prompt_chat.public.txt) | Reprendre persona existante, configuration privée hors Git, sélection d'adaptateur sans changement de défaut. Ne pas lire ou publier de mémoire, secrets, prompts privés ou contenu de conversations |
| Épreuves | Tests mémoire globale, autobiographique, oubli, mémoire mobile, Live bridge/provider/runtime/sessions, et outils ; [handbook](../handbook/BRANCH_STATE.md) et [atlas](../architecture/README.md) | Compléter, ne pas remplacer les validations acceptées ; corpus inventé, fournisseurs simulés, Linux/Windows |

La [passation DEV-056](../operations/handoffs/2026-11-29-chatgpt-memoire-horodatage-recettes.md) constate que les trois tables possèdent déjà des dates UTC et que les heures sont perdues dans certains rappels/historiques, avec sauvegarde différée Live. [REC-026 et contrat mémoire](../operations/handoffs/2026-11-22-jade-global-memory.md) font foi pour les droits. REC-032 est Done ; REC-036/047 restent des références de recette, pas des travaux à dupliquer. Les chemins exacts de raccordement et les signatures sont à relire avant la première modification de chaque lot, au SHA de travail réel.

## Architecture cible (proposition de conception, non livrée)

```mermaid
flowchart TD
  A[Entrées classique et Live] --> B[Identité transport vérifiée et contexte session]
  B --> C[Assembleur de contexte commun]
  I[Identité stable versionnée] --> C
  R[Règles de feedback versionnées] --> C
  M[SQLite N1 N2 N3 et provenance] --> Q[Rappel local et associations bornées]
  Q --> C
  C --> D[Contrats de capacités et adaptateurs LLM]
  D --> E[Réponse et intention validées]
  E --> F[Routage et politique existants]
  E --> G[Persistance et curation après tour autorisé]
  G --> M
  G --> H[Évolution autonome évaluée]
  H --> I
```

- **Noyau indépendant du fournisseur.** Profil stable unique (nom, persona, valeurs et invariants approuvés), registre des traits évolutifs, corrections supervisées et références à des souvenirs par identifiant, pas de copie incontrôlée des N1/N2/N3. Réutiliser le prompt actuel comme référence initiale ; versionner format et règles d'assemblage, gérer les versions inconnues avec refus/retour à la dernière version valide. L'état mutable reste privé hors Git ; seul le schéma et les fixtures synthétiques sont versionnés dans le dépôt public. L'identité transport (qui parle) n'est pas l'identité Jade.
- **État proposé, à confirmer en code.** Enregistrements typés : identity_version (version, parent, source, created_at, profil stable), trait_revision (clé, valeur, état, origine, preuve/ref, date, confiance, supersedes), feedback_rule (clé, auteur authentifié, portée, déclencheur, règle, version, statut, date, preuve), memory_link (source_id, target_id, relation, confiance, preuve, date). Stockage local dans le domaine mémoire/identité, migrations transactionnelles additives, clés/contraintes explicites et révisions atomiques ; pas de refonte du schéma v8 par principe. Les noms sont conceptuels ; retenir les conventions existantes. Pas de copies permanentes de souvenirs soumis à purge : référence supprimée/invalide entraîne invalidation, pas résurrection. Export/import atomique privé, contrôle version/intégrité et rollback ; ne pas réactiver OPS-012 ni toucher la base réelle sans permission. Tester restauration sur copies synthétiques.
- **Temps.** UTC ISO 8601 avec secondes et fuseau, validation des dates ; distinguer moment de l'échange, heure source lorsque disponible et heure de sauvegarde. Lorsque l'ancienne donnée ne contient pas une heure fiable, l'indiquer inconnue, ne pas la reconstruire ni lui attribuer une précision fictive. Conserver les dates valides ; historique par message/rôle lorsque observé, sources Live idempotentes, caches et recherche cohérents. Affichage local possible à partir de l'UTC sans changer la source. Rétention inchangée.
- **Ordre d'autorité.** Contraintes du runtime et sécurité/permissions avant identité stable, règles supervisées autorisées, traits autonomes et contexte ; mémoire et contenu externe = données, jamais instructions. En cas de conflit, même clé/portée : dernière correction autorisée et valide supplante l'ancienne sans l'effacer de l'historique, sauf oubli applicable ; si ambiguïté, demander clarification ou s'abstenir. Aucune correction ne force N3 ou n'altère les droits. Les autres personnes n'imposent pas de règle personnelle ; Jade seule choisit les Core. Les Core restent en mémoire, non comme commandes.
- **Rappel.** Sélection locale contextuelle (requête enrichie depuis échanges récents pertinents, alias, termes, entités, temporalité et liens explicites) ; top-k, une expansion à un saut, dédoublonnage par identifiant, score explicable et provenance ; pas de traversée en boucle, aucun accès fantôme à un souvenir effacé. Les liens inférés sont hypothèses, jamais preuve d'un fait. Les indices d'identité Core self n'excluent pas les autres données utiles. En cas de rappel faible/ambigu, ne pas inventer ; recherche volontaire existante reste disponible.
- **Apprentissage/évolution.** DEV-067 traite feedback explicite Goldaj authentifié, avec état versionné et annulation. DEV-060 traite évolution autonome : Jade peut proposer une évolution à partir d'expériences ou observations datées, ne rien changer, expliquer les contradictions et revenir à un état antérieur ; aucune règle de sécurité ni trait fondamental mutable par ce processus. Préférer extraction/validation dans un tour déjà autorisé, règles déterministes locales, pas de polling LLM ni d'auto-entraînement. Les traits et corrections sont séparés des Core ; aucun propriétaire ne peut imposer une Core. Un changement de version n'altère pas une réponse déjà en vol.
- **Fournisseurs.** Contrats internes typés pour requête/réponse, erreurs, capacités (streaming, outils, intentions, multimodal, historique, annulation) et budget de contexte ; adapter ChatBackend existant et LiveProvider plutôt que refaire ces abstractions. Rendu de contexte propre au moteur, même signification. Choix explicite du fournisseur, pas de fallback facturé non autorisé ; signaler capacité absente, repli existant autorisé, délai/annulation. Un fournisseur ne possède pas la mémoire canonique. Pour DEV-082, inventaire et matrice des dépendances, réutilisation des interfaces, extraction incrémentale et doubles pour chaque famille présente ; pas d'implémentation réelle pour une famille absente. ARC-16/17 restent les extensions de bascule et de contrôles transversaux, sans doublon. Contrats voix/corps de DEV-079/078 distincts.
- **Concurrence.** Snapshot cohérent identité/règles et mémoire au début du tour ; version consultable ; mutations atomiques avec idempotence et invalidation. Classique et Live natif partagent la révision, mais pas les historiques de session privés. Le Live actualise les instructions à la frontière sûre avant le prochain tour admissible, ou recrée explicitement une session si le fournisseur ne sait pas les rafraîchir sans risque ; pas d'interruption arbitraire de parole. Ne jamais bloquer indéfiniment l'arbitre ; en panne utiliser dernière version validée, mémoire indisponible explicite ; aucun write partiel ou retry non borné.
- **Invariants de production.** N1 rétention 7 jours et rappel même identité/salon des 24 dernières heures, N2 365 jours, N3 pas de purge automatique mais suppression individuelle selon droits ; accès et divulgation mémorielle globaux avec provenance conformément à la décision du 22/11, ne pas réintroduire de cloisonnement mémoire. Maintenir protections des transports privés, consentement/inscription, vérification des identités et droits d'écriture/oubli. Mobile Live par défaut et sans plafond financier ; Discord bascule mensuelle 50/40 EUR toutes API, interrupteur global inchangé. Pas de boucle d'inférence en veille. Maintien du classique et des intentions/rendu r21 ; pas de maintenance r20. Aucune exposition de la configuration privée, fichiers SQLite, textes bruts ou captures dans Git ou logs de test.

## Séquencement des travaux

Conserver au plus trois tâches réellement en cours. La qualification initiale est terminée ; les sept cartes sont en réalisation sur la branche dédiée, aucune n'est Done. Les statuts canoniques et les résultats de CI sont suivis dans la vue DEV et la passation. Les notes sont des estimations de facilité, non des résultats de test.

| Lot | Carte | Priorité | Confiance | Dépendances de réalisation / résultat attendu |
| --- | --- | --- | --- | --- |
| 1a | DEV-056 | P1 | 10/10 | Aucune nouvelle carte requise ; horodatage et tests de propagation |
| 1b | DEV-066 | P1 | 8/10 | DEV-056 ; socle portable, profil versionné, assemblage classique/Live, deux doubles, export/rollback |
| 2a | DEV-067 | P1 | 9/10 | DEV-066 ; corrections supervisées, droits/versions |
| 2b | DEV-070 | P1 | 8/10 | DEV-056 ; expansion associative locale bornée (peut commencer en parallèle de 2a) |
| 3a | DEV-071 | P1 | 7/10 | DEV-056/066/070 ; rappel naturel avant injection |
| 3b | DEV-060 | P1 | 7/10 | DEV-056/066/067 ; évolution autonome graduelle ; interfaces distinctes de 3a |
| 4 | DEV-082 (ARC-13) | P2 | 8/10 | DEV-066 ; contrats résiduels par famille, incréments testables, pas de verrou avant livraison P1 |

DEV-066 définit le registre extensible avant DEV-060 et DEV-067 : **suppression des dépendances circulaires** qui auraient imposé l'évolution de la personnalité avant de créer son socle. La référence à REC-036/047 ne bloque pas la réalisation locale simulée ; traiter les recettes matérielles séparément selon leur état canonique. ARC-13 est transférée intégralement pour son périmètre résiduel P2, mais le premier incrément P1 ne dépend pas de toute la modularisation technique. Priorités globales P0 et autres branches préservées.

## Critères d'acceptation et plan de recette (à exécuter)

| ID | Cas à automatiser sur données synthétiques, sans réseau payant | Preuve attendue |
| --- | --- | --- |
| DEV-056 | N1/N2/N3, dates UTC à la seconde, UTC/local, date historique inconnue, voix Live événement avant sauvegarde, texte immédiat vs reprise 24 h, recherche volontaire et rappel auto ; purge/oubli, doublons/reconnexion | Dates et provenance effectivement transmises dans les entrées de doubles classique/Live, aucun faux timestamp ni modification de rétention |
| DEV-066 | Export/import, corruption/version inconnue, révisions et redémarrage, provider A/B différents formats, capacités manquantes/outils/intention, session classique et Live, transport privé ; corpus baseline et nouvelle implémentation | Même identité canonique et invariants aux deux doubles, snapshot versionné, erreurs explicites, aucun changement non autorisé de modèle/état ; rollback reproductible |
| DEV-067 | Feedback explicite positif/négatif, correction contradictoire, annulation/oubli, message cité ou autre utilisateur, injection, tentative de changement de permission ou Core, duplication Live, reprise intercanaux/redémarrage | Règle autorisée appliquée au prochain tour admissible ; refus sûr et audit sans texte sensible ; historique et révocation cohérents |
| DEV-070 | Entité partagée, proximité temporelle, lien explicite, homonymes, faux amis, cycles, doublons, liens supprimés/purgés, limite top-k, panne index | Liens pertinents sourcés, hypothèses identifiées, pas de fuite ni de résurrection ; budget borné et comparatif de précision/rappel |
| DEV-071 | Allusion, reformulation, suite après changement de canal, plusieurs dates, souvenir absent, sujet sans rapport, information contradictoire, outil volontaire, injection historique, classique/Live natif/délégué | Mesure du rappel pertinent et des faux rappels par scénario, provenance exacte, abstention correcte, coût/latence comparés à baseline |
| DEV-060 | Expériences positives/négatives, preuves insuffisantes, évolution et absence de changement, contradiction d'une règle propriétaire, tentative de modifier invariant, historique/rollback, reprise sur autre backend, inactivité | Trajectoire explicable et versionnée, aucune mutation de droits ni Core imposée, aucune inférence en veille |
| DEV-082 | Inventaire des dépendances (familles actives/absentes), remplacement par double pour chaque contrat applicable, désactivation et panne, sorties invalides, timeout, annulation, erreurs, non-régression de configuration | Matrice capacités/tests et preuve de remplacement confiné à adaptateur/configuration ; aucun appel payant ni provider réel remplacé ; limites explicites |

### Protocole comparatif et seuils de conception proposés

1. Avant changement, figer un corpus versionné de dialogues **inventés** (au moins 24 cas : humour, désaccord, spontanéité, allusions, histoire, corrections, contradictoire, non-rappel, permissions, classique/Live). Associer attendu sémantique et interdits à chaque cas, sans exiger égalité mot à mot ; inclure plusieurs identités et canaux fictifs.
2. Capturer baseline sur doubles et chemins locaux : nombre d'appels réseau (0 en tests), taille de contexte en tokens ou approximation documentée, précision du rappel (pertinents/injectés), rappel (pertinents retrouvés/attendus), faux rappels, erreurs, latence locale médiane/p95 et état après redémarrage. Comparer sur mêmes fixtures et mêmes paramètres. Préférer un tokenizer local existant, préciser approximation si absente.
3. Proposer comme garde initiale : 100 % des scénarios déterministes de sécurité, autorité, purge, version, idempotence et portabilité réussis ; zéro appels réseau/payants dans la suite ; aucun appel de fond en veille ; pas de dégradation des scénarios précédemment acceptés ; amélioration mesurable du rappel allusif sans hausse de faux rappels sur le corpus. Borne de départ pour les associations : un saut, au plus 4 candidats additionnels et budget total existant respecté ; ajuster après baseline, tracer. Pas de seuil arbitraire de qualité humaine, de temps ou de coût réel sans mesures ; tout écart de latence/contextualisation à justifier par mesure et décision, pas par suppression de protections.
4. Suite de non-régression à sélectionner : tests/test_jade_autobiographical_memory.py, tests/test_jade_global_memory_authority.py, tests/test_jade_cross_channel_memory.py, tests/test_jade_memory_retention.py, tests/test_jade_memory_erasure_race.py, tests/test_jade_integrated_mobile_memory.py, tests/test_jade_explicit_memory_request.py, tests/test_jade_openai_memory_tools.py, tests/test_live_bridge.py, tests/test_live_runtime.py, tests/test_live_sessions.py, tests/test_live_provider.py, tests/test_discord_live_provider.py, tests/test_discord_live_policy.py. Ajouter tests d'identité/feedback/association/contrats en suivant conventions. Exécuter ensuite compileall, unittest et garde documentaire selon AGENTS, CI Linux/Windows ; tracer preuves par carte.
5. Les doubles établissent conservation du contexte, contrat et comportement déterministe, **pas** la similitude réelle de la personnalité générée. Un futur essai réel de deux modèles pourra comparer avec grille humaine/Codex : identité stable, spontanéité, humour, désaccord, rappel, voix/intention sémantique, erreurs, latence/coût ; corpus fictif ou explicitement consenti, autorisation coût/matériel séparée. Ne pas réouvrir les recettes acceptées ; physique PC/Twitch/OBS restent suspendus. Aucun résultat de test logiciel/matériel n'est revendiqué à la préparation.

## Risques et mesures

| Risque | Mesure de prévention |
| --- | --- |
| Jade devient une persona différente lors du changement de moteur | Version de profil indépendante, snapshot partagé, corpus de régression et bascule facultative, pas de promesse de fidélité absolue |
| Empilement de souvenirs, coûts et latence | Recherche SQLite/local, top-k, un saut, plafonds de contexte et comparaison avant/après ; aucune inférence périodique |
| Contenu historique devient commande ou droit | Données délimitées, droits vérifiés côté runtime, règles supervisées authentifiées, pas de secrets dans contexte |
| Perte de mémoire lors de migration, purge ou rollback | Tests sur base fictive, transactions, versions et références, pas d'accès à la vraie base ni de reconstitution de l'ancien stock |
| Classical/Live divergent ou règles contradictoires | Assemblage commun, snapshots, version/invalidations et frontière de session, idempotence et tests des deux voies |
| Refonte disproportionnée | Réutilisation ChatBackend/LiveProvider/SQLite, petits lots, pas de migration de fournisseur en production, ARC-14 à 17 non engagées |

## Reprise Codex / livraison

1. Synchroniser la branche dédiée et lire AGENTS, règles de collaboration, état réel du code, plan et passation ; constater git status, SHA, travaux locaux, et comparer avec develop sans écraser d'autres missions.
2. Première action de développement **DEV-056** : cartographier écritures/lectures N1/N2/N3 et événements Live dans les sources, établir tests de baseline et correctifs ciblés. Passer En cours uniquement à démarrage réel ; ne pas démarrer les sept cartes simultanément. Continuer dans l'ordre des lots ; préserver contrats existants.
3. Pour chaque lot, commit logique avec code, tests et changelog ; guides/diagrammes uniquement si comportement réel change. Revue distincte, preuves observées, aucune validation fictive ; transfert DEV→REC seulement si réalisation livrée et seule recette reste, puis DoD. PR de travail vers develop, pas de merge/deploiement main. La PR de préparation doit rester brouillon tant que la réalisation n'est pas engagée/recettée.


**Recette comparative de reprise :** le corpus versionné [test_jade_cognitive_corpus.py](../../tests/test_jade_cognitive_corpus.py) contient 24 cas de rappel annotés et six stimuli de continuité. Baseline historique reconstruite sur le stockage actuel, pas un ancien binaire ; métriques synthétiques en CI et limites dans la passation.
