# Extension du chantier cognitif : conscience, contrôle, incarnation

Décision du propriétaire le 29/11 : continuer immédiatement sur la branche `feature/identite-continuite-cognitive`, chantier 1 puis 3 ; préparer les autres architectures uniquement pour confiance ≥7/10 ; revue Codex après l'ensemble, aucune fusion develop/main.

## Lot 1 — premier incrément

DEV-038/069/068/081 : registre de capacités effectivement raccordées, outil à la demande classique/Live, confirmation déterministe liée au canal privé et à l'identité authentifiée, réglages allowlist typés et réversibles, état persistant SQLite, accès en lecture seule au code Git HEAD. Tests ciblés ajoutés. Le registre ne déclenche pas d'actions arbitraires ; le LLM n'obtient pas de droits d'écriture directe. Les réglages Discord ne concernent que les politiques natives enregistrées ; aucune autorisation de changer les budgets ni de lancer des services externes. Le code Git est distinct du fonctionnement observé. La CI est à vérifier au HEAD, pas de test réel ni approbation Codex.

## Suite

Étendre les contrats corporels et vocaux existants (DEV-078/079), sans retoucher ni tester r20, en distinguant capacités confirmées et commandes acceptées. Préparer ensuite les contrats des missions, automatismes, appareils et environnement uniquement si faisabilité estimée ≥7/10. Conserver les dépendances et les cartes ouvertes ; aucune clôture fictive.

- CI `5be9291` : quatre erreurs d'intégration dues au couplage aux attributs internes de connecteurs Discord remplacés par des doubles ; [run économique](https://github.com/goldaj/jade-vtuber/actions/runs/46291848231). Correction : contrat `hot_settings()` sur adaptateurs natifs, absence de contrat = aucune capacité modifiable. Aucun assouplissement des assertions des tests existants. Recontrôler au prochain HEAD.
