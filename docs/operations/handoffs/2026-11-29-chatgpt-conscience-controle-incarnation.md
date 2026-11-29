# Extension du chantier cognitif : conscience, contrôle, incarnation

Décision du propriétaire le 29/11 : continuer immédiatement sur la branche `feature/identite-continuite-cognitive`, chantier 1 puis 3 ; préparer les autres architectures uniquement pour confiance ≥7/10 ; revue Codex après l'ensemble, aucune fusion develop/main.

## Lot 1 — premier incrément

DEV-038/069/068/081 : registre de capacités effectivement raccordées, outil à la demande classique/Live, confirmation déterministe liée au canal privé et à l'identité authentifiée, réglages allowlist typés et réversibles, état persistant SQLite, accès en lecture seule au code Git HEAD. Tests ciblés ajoutés. Le registre ne déclenche pas d'actions arbitraires ; le LLM n'obtient pas de droits d'écriture directe. Les réglages Discord ne concernent que les politiques natives enregistrées ; aucune autorisation de changer les budgets ni de lancer des services externes. Le code Git est distinct du fonctionnement observé. La CI est à vérifier au HEAD, pas de test réel ni approbation Codex.

## Suite

Étendre les contrats corporels et vocaux existants (DEV-078/079), sans retoucher ni tester r20, en distinguant capacités confirmées et commandes acceptées. Préparer ensuite les contrats des missions, automatismes, appareils et environnement uniquement si faisabilité estimée ≥7/10. Conserver les dépendances et les cartes ouvertes ; aucune clôture fictive.

- CI `5be9291` : quatre erreurs d'intégration dues au couplage aux attributs internes de connecteurs Discord remplacés par des doubles ; [run économique](https://github.com/goldaj/jade-vtuber/actions/runs/46291848231). Correction : contrat `hot_settings()` sur adaptateurs natifs, absence de contrat = aucune capacité modifiable. Aucun assouplissement des assertions des tests existants. Recontrôler au prochain HEAD.

## Lot 3 — incarnation portable

- DEV-078 : contrat sémantique versionné avec capacités déclarées ; adaptateur r21 mobile pour intention/reset, réutilisation de la gestion existante des couches, audio, visibilité et motions. Les états client rapportés sont bornés, expirent, ne constituent ni une autorité ni une preuve physique ; `body_state` est privé. Le raccordement r21 Windows (DEV-001) et les commandes indépendantes (L2D-01) restent à réaliser. Aucune retouche d'asset et aucun test r20.
- DEV-079 : identité vocale sémantique v1 (français, timbre, cadence, prononciation, expressivité), adaptateurs classique et Live reliés, conservation du style Friponne et des paramètres effectifs. Les moteurs futurs déclarent leurs capacités sans fallback implicite ni promesse de ressemblance. Aucun accès à une voix personnalisée réelle ou synthèse facturée ; tests de parité statique et d'adaptateur. CI à observer.

## Préparatifs transverses (sans activation)

- `action_contracts.py` : description des actions réelles, effets, risques et approbations ; identifiant de demande opaque, cycle de mission sans reprise aveugle d'un effet inconnu, limites explicites indépendantes. Les contrats sont testés, ils ne constituent pas une autorisation, un ordonnanceur ou un agent PC. Confiances antérieures DEV-072 7/10, DEV-073/074 8/10. Les décisions préparatoires pour monde synchronisé, choix, persistance du décor et chronologie commune sont dans [le plan](../../architecture/FUTURE_CHANTIER_BOUNDARIES.md), estimations de préparation seulement. DEV-063/077 (6/10) non engagées.
- DEV-081 : ajout d'un index AST à la demande et test de lecture HEAD dans un Git synthétique. Le filtrage ne remplace jamais l'interdiction de commiter des secrets ; le code renvoyé reste non fiable. DEV-069 : historique des résultats d'actions du salon privé, sans code de confirmation.
- `142f56b` : CI économique verte. `313a5b1` : [CI économique](https://github.com/goldaj/jade-vtuber/actions/runs/46292419568) : un échec d'une assertion statique sur l'unique point d'appel JS, correction sans modifier le test. Recontrôler le nouveau HEAD complet. Pas de validation Codex intermédiaire ni matérielle.
