# Mission : audit des statuts et acceptation du r21 livré

- **Agent :** ChatGPT, audit du code avec revues distinctes développement, production 2D et recettes/exploitation.
- **Date :** 29 novembre 2026, Europe/Paris.
- **Base vérifiée :** `develop@bf71bab179eca5a612fb959109be1b6714dbe136`, dernier changement logiciel du 28/11 : chargement r21 sérialisé et réessai sur erreur transitoire.
- **Branche documentaire :** `docs/r21-validation-20261129` ; livraison : commit contenant cette fiche sur `develop`. Aucun changement de runtime, d’asset ou de test dans cette mission.
- **Demande initiale :** comparer les statuts des tickets au code de develop, en commençant par les dix P1 de la dernière liste.

## Décision explicite du propriétaire

Pendant l’audit, le propriétaire demande de considérer **tout ce qui concerne le r21 et qui est déjà sur develop comme testé et Done**. Cette acceptation du 29/11 porte sur le périmètre effectivement livré à la base ci-dessus. Elle est la validation requise par la [Definition of Done](../../backlog/DEFINITION_OF_DONE.md) ; elle ne dépend pas d’une seconde approbation.

Les contrôles techniques déjà réalisés et les sources sont conservés. L’acceptation n’est pas réécrite en compte rendu de nouveaux essais physiques par ChatGPT : aucun nouveau rendu Cubism/VTube Studio, essai Redmi, appel fournisseur, microphone ou mesure de facture n’a été exécuté par cet audit. Les anciennes preuves restent datées de leur exécution réelle.

Le r20 reste disponible sans maintenance ni nouveaux tests. La décision accepte les éléments présents ; elle ne crée pas les développements encore absents, notamment le raccordement Windows, la nouvelle coiffure et la refonte faciale manga.

## Treize clôtures appliquées

| Carte | Ancien statut | Critères livrés et acceptés | Preuves de réalisation |
| --- | --- | --- | --- |
| **DEV-027** | En cours | Suspension du rendu r21 hors écran, onglet caché et démontage ; reprise sans interrompre la voix | [Arbitre de visibilité](../../../src/jade_runtime/mobile_web/avatar.js), [test r21](../../../tests/mobile_avatar_visibility_test.js) |
| **DEV-029** | En cours | Grâce de 6,5 s pour sortie du viewport, arrêt immédiat en arrière-plan, reprise cohérente | Même code et test ; une réponse active garde sa pose, sinon retour au repos |
| **ART-001** | En cours | Plan de reprise et chaîne de production r21 réalisés | [Reprise du 25/11](2026-11-25-codex-jade-r21-reprise.md), [état de production](../../../jade-modeling/MODEL2D_CODEX_STATE.md) |
| **ART-002** | À faire | Sources, inventaire, provenance et checkpoints r21 versionnés | [Continuation](../../../jade-modeling/CONTINUATION.md), inventaire `Sources/Sources.json` et `SHA256SUMS.txt` du paquet |
| **ART-003** | En cours | Atlas et plein pied reconstruits et livrés | [Livraison v45.1](2026-11-25-codex-livraison-modele-jade.md), manifeste et textures du r21 mobile v49.1 |
| **ART-004** | En cours | Raccords cou, épaules, cheveux et vêtements réalisés | Étapes v38 à v42 dans la [reprise](2026-11-25-codex-jade-r21-reprise.md), géométrie mobile versionnée |
| **ART-006** | En cours | Tête, regard, corps, appuis et rotations livrés | [État de production](../../../jade-modeling/MODEL2D_CODEX_STATE.md), [retouches mobiles](2026-11-26-codex-volume-visage-r21.md), manifeste v49.1 |
| **ART-007** | En cours | Physiques cheveux, oreilles, vêtements et combinaisons livrées | Quinze groupes dans `Jade_r21_v45.physics3.json`, étapes v41/v42 de la reprise |
| **ART-008** | En cours | Idle, expressions et transitions livrés | Idle de 36 secondes, jeu et retour au repos dans [avatar.js](../../../src/jade_runtime/mobile_web/avatar.js) |
| **ART-014** | À valider | Quatre motions Triste/Colère, sources, expressions et non-régression r21 | [Réalisation du 27/11](2026-11-27-chatgpt-intentions-r21-implementation.md), [preuves Core/WebGL](../evidence/2026-11-27-r21-intentions/README.md) |
| **REC-041** | À valider | Zoom, saisie, déplacement, bornage et recentrage r21 | [Gestes tactiles](2026-11-26-codex-mobile-gestures.md), `avatar-gestures.js` et tests associés |
| **REC-043** | À valider | Réaction r21 aux secousses du téléphone | [Livraison PTT/secousses](2026-11-26-codex-mobile-ptt-shake.md), `avatar-shake.js` et tests associés |
| **REC-053** | À valider | Lot livré de neuf intentions et dix-huit variantes, contrat, prosodie et intégration mobile r21 | [Réalisation du 27/11](2026-11-27-chatgpt-intentions-r21-implementation.md), tests du contrat, assets et rapports de rendu |

**Validateur de ces treize cartes : le propriétaire, le 29/11/2026. Statut final : Done.** Les cinq conditions de clôture sont rattachées au périmètre livré : code/assets et sources présents, preuves pertinentes conservées, acceptation propriétaire explicite, version déjà intégrée dans develop, et traçabilité actualisée dans les vues canoniques.

Pour **DEV-029**, l’ancien critère « reprise systématiquement neutre » est réconcilié avec la version acceptée : `syncRenderVisibility()` conserve la pose d’une réponse r21 active (`if (!r21Reply) returnToIdle()`). Le test actuel vérifie ce comportement. Aucun nouveau correctif n’est prétendu ; le critère décrit maintenant le code accepté par le propriétaire.

## Frontières de cette acceptation

- **DEV-001 reste En cours.** La partie mobile livrée est acceptée, mais `src/jade_runtime/avatar.py` fixe encore `MODEL` sur le dossier r20, `avatar_renderer.py` attend ses noms de manifeste/idle, et `diagnostics.py` contrôle le r20. Le sélecteur mobile conserve encore la préférence enregistrée `classic`. Le raccordement autonome Windows et cette migration restent réellement à réaliser.
- **ART-012 reste En cours uniquement pour la recette intégrée après DEV-001.** Modèle et calibration VTS déjà livrés sont acceptés. Le raccordement Windows manquant n’est pas déclaré fait.
- **ART-015 reste Bloqué.** Les nouveaux dessins/rigs faciaux manga ne sont pas livrés ; les poses des paramètres existants ne réalisent pas cette refonte.
- **DEV-045 reste À faire.** Le PNG de référence est présent, mais les groupes de cheveux alternatifs, leur rig et le sélecteur de coiffure à chaud ne sont pas livrés. Un dessin de référence seul ne clôture pas cette US.
- **REC-049, REC-050 et REC-052 restent À valider pour leurs autres critères.** Leur partie avatar r21 est acceptée. Chat/documents/audio Live, cycle de vie et transitions classique/Live, voix Friponne rapide en service et comparaison mobile/Discord ne sont pas assimilés à la production du modèle.
- Les autres cartes et suspensions restent suivies dans leurs vues ; les observations d’audit suivantes n’ont pas été transformées en clôtures.

## Autres écarts de suivi observés dans le code

| Carte | Constat vérifié | Suite recommandée, non exécutée dans cette validation r21 |
| --- | --- | --- |
| **DEV-028, P1** | Observations passives livrées dans `turn_logging.py`, raccordées après confirmation Discord texte, fin ffplay et acquittement vocal | Transfert unique vers REC À valider pour les journaux réels |
| **DEV-030, P1** | Plafond vocal partiel présent, mais limites API/TTS/PCM/mobile distinctes, sans deadline commune sur tous les parcours | Conserver À faire |
| **DEV-038, P1** | Outils mémoire/web/documents/rappels présents, mais pas de registre transversal des capacités et événements d’automatismes | Conserver À qualifier |
| **REC-030, P1** | Demande encore un arrêt classique automatique au silence ; le PTT livré conserve explicitement les silences pendant l’appui | Requalifier le critère et consolider avec REC-042/048, sans réintroduire le comportement retiré |
| **DEV-031 et DEV-036, P2** | Messages d’indisponibilité et rappels/push déjà codés et raccordés ; configuration et essais réels encore nécessaires | Transferts uniques vers REC À valider, avec prérequis push explicites pour DEV-036 |
| **REC-035, P2** | Les fils sémantiques parallèles ne sont pas entièrement réalisés : `group_context.py` reste fondé sur mentions/réponses et quatre fragments récents | Rendre visible le delta de développement ; ne pas présenter ce manque comme un simple test restant |
| **REC-050, P1** | Un ancien critère interdit toute reprise après fermeture non confirmée, alors que REC-045 et `live_sessions.py` permettent une reprise explicite pour une génération connue | Aligner le protocole sur le comportement livré ; préserver le blocage `opening_unknown` et le réarmement explicite du micro |

**REC-036 reste À valider** : la personnalité mémorielle est implémentée, son observation longitudinale reste distincte ; l’approfondissement expérientiel a déjà été reporté en P3. Les cartes Live sont raccordées au runtime : leur présence en recette ne signifie pas qu’elles seraient à redévelopper.

Des résumés anciens d’AGENTS.md et d’AGENT_COORDINATION.md divergent également des vues canoniques (DEV-010, OPS-015, anciennes clôtures mémoire et REC-028). Ces mentions historiques ne justifient pas de rouvrir les cartes acceptées.

## Vérifications réalisées pendant l’audit

- Lecture des sources, raccordements, critères et passations sur le même SHA ; HEAD du clone confirmé, état initial propre.
- Les **83 entrées** du catalogue SHA-256 du paquet r21 sont cohérentes, sans fichier référencé manquant. **20 entrées** ont été vérifiées contre l’OID de leur pointeur Git LFS, pas en ouvrant le binaire.
- Deux manifestes avec **9 intentions × 2 variantes**, neuf paires de sources éditables, quinze groupes physiques et idle de 36 secondes. MOC référencé, manifeste et dix-huit motions identiques aux empreintes du rapport Core/WebGL du 27/11.
- **5 tests d’assets r21 réussis**, dont reproduction des quatre nouveaux exports. Les 3 587 poses et 18 variantes du rapport de rendu sont des preuves antérieures, pas une nouvelle exécution graphique du 29/11.
- Tests Node actuels réussis : `mobile_avatar_visibility_test.js`, `mobile_avatar_models_test.js`, `mobile_avatar_model_loader_test.js`.
- Vérifications hors réseau des fonctionnalités connexes : **6 tests incidents** et **8 tests rappels** réussis. Le test Python de livraison n’a pas démarré localement faute de `python-decouple` ; cette limite d’environnement n’est pas présentée comme un défaut produit.
- Les **7 exécutions CI** associées à `bf71bab` consultées sur GitHub sont vertes, dont [rebuild offline](https://github.com/goldaj/jade-vtuber/actions/runs/46175446925), [publication](https://github.com/goldaj/jade-vtuber/actions/runs/46174908464) et [Responses](https://github.com/goldaj/jade-vtuber/actions/runs/46174905640). Aucune CI relancée pour l’audit.
- Contrôle documentaire réussi : `python scripts/check_docs.py` (intégrité de la backlog et liens locaux), `git diff --check` et comparaison exacte des treize changements de statut. Revue distincte des clôtures ART/REC favorable ; les anciennes attentes de recette r21 ont été clarifiées comme levées par la décision du propriétaire.

## Passe de revue distincte et livraison

La réalisation des fonctionnalités précède cette mission. L’audit sépare trois examens : sources de développement et raccordements ; inventaire artistique et preuves ; recettes et prérequis d’exploitation. La validation propriétaire reçue pendant cet audit autorise la clôture du périmètre r21 déjà livré. Les parties absentes et les recettes Live distinctes restent explicitement ouvertes.

Les modifications documentaires portent sur les vues [DEV](../../backlog/01-DEVELOPPEMENT.md), [REC](../../backlog/02-RECETTE.md), [ART](../../backlog/04-PRODUCTION-2D.md), leur [index](../../backlog/README.md), les références r21 d’[AGENTS.md](../../../AGENTS.md) et de l’[état de branche](../../handbook/BRANCH_STATE.md), ainsi que l’index des passations. Le commit de cette fiche fournit l’intégration et la traçabilité, sans modification du code livré ni de main.
