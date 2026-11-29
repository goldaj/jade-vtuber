# Mission : horodatage de toutes les mémoires et inventaire des recettes restantes

- **Agent / rôle :** ChatGPT, cadrage produit, avec trois audits en lecture seule : mémoire, recettes REC, validations DEV/ART/OPS.
- **Propriétaire / décision :** Goldaj, le 29 novembre 2026, demande une carte pour que Jade dispose systématiquement de l’horodatage à la seconde de toutes ses mémoires, y compris tous les échanges N1 ; il demande aussi les validations restantes pour indiquer ses essais déjà réalisés.
- **Carte créée :** [DEV-056](../../backlog/01-DEVELOPPEMENT.md#dev-056--horodatage-à-la-seconde-de-toutes-les-mémoires-p1), P1 / Transverse / **À faire**. Aucun doublon opérationnel exact identifié ; les idées NRM-01 et NRM-04 du catalogue ont un périmètre plus large.
- **Branche / base :** `docs/memory-timestamps-20261129`, issue de `develop@18894b471c9e1428a7b194db939ea252827b664a` ; destination `develop`. Le commit contenant cette fiche constitue la référence d’arrivée. Aucun ticket de réalisation ni PR distincte n’est nécessaire pour cette inscription documentaire.
- **Portée :** quatre fichiers Markdown : vue DEV, index des priorités, cette fiche et index des passations. Aucun changement du comportement logiciel ni d’asset ; aucun nouveau statut Done.

## Décision mémoire et faits observés

Le propriétaire accepte un traitement minimal des données anciennes : absence de date ou date de reprise commune. **Choix retenu : conserver les dates déjà valides et laisser explicitement inconnues les dates absentes ou inutilisables**, sans reconstitution, appel IA de rattrapage ni migration complexe. Les exigences nouvelles portent sur les futurs enregistrements et sur la conservation des dates connues lors de leur transmission à Jade.

L’audit du code de `develop@18894b4` établit que :

- [memory_store.py](../../../src/jade_runtime/memory_store.py) stocke déjà `created_at` en UTC ISO 8601 dans les trois tables `conversation_turns`, `memories` et `jade_self_core`. La recherche globale renvoie le champ complet ; `recent_conversation_turns()` ne le sélectionne pas.
- [memory_service.py](../../../src/jade_runtime/memory_service.py) tronque certaines dates automatiques à `created_at[:10]`. Le chemin d’écriture N1 date la sauvegarde de la paire utilisateur/réponse.
- [dialogue.py](../../../src/jade_runtime/dialogue.py) conserve l’historique courant sous forme de messages `role/content` sans horodatage explicite.
- [live_bridge.py](../../../src/jade_runtime/live_bridge.py) possède des horodatages d’événements, mais ne transmet pas d’heure source à `append_conversation_turn()` lors de la sauvegarde différée des paires N1.
- La recherche volontaire expose déjà les dates complètes : il faut homogénéiser les parcours, sans présenter tout le stockage comme absent.

La carte demande donc la précision à la seconde avec fuseau, sa transmission systématique dans tous les contextes mémoire, la distinction entre heure source et heure de sauvegarde différée, et la préservation des contrats mémoire déjà acceptés. Les critères détaillés demeurent uniquement dans la [vue DEV](../../backlog/01-DEVELOPPEMENT.md#dev-056--horodatage-à-la-seconde-de-toutes-les-mémoires-p1).

## Inventaire des validations restantes au moment du cadrage

**24 cartes REC restent ouvertes : 16 À valider et 8 Bloqué**, soit 5 P0, 14 P1 et 5 P2. Source canonique : [vue REC](../../backlog/02-RECETTE.md). La présence dans cet inventaire ne vaut ni exécution d’un essai ni levée de la suspension du micro physique PC, de Twitch ou d’OBS.

- **À valider :** REC-024, REC-030, REC-035, REC-036, REC-037, REC-040, REC-042, REC-044, REC-045, REC-046, REC-047, REC-048, REC-049, REC-050, REC-051 et REC-052.
- **Bloqué :** REC-001, REC-004, REC-005, REC-008, REC-010, REC-012, REC-022 et REC-023.
- **Validation de fonctions livrées encore suivie dans DEV :** DEV-028 (preuves réelles de livraison), DEV-031 (messages d’indisponibilité) et DEV-036 (rappels et push, après configuration locale). Leurs statuts ne sont pas modifiés dans cette mission.
- **Recette après développement préalable :** ART-012, pour le raccordement Windows r21 encore attendu dans DEV-001 ; les assets r21 déjà acceptés ne sont pas à recetter de nouveau.
- **Contrôle technique local :** OPS-006, toujours Bloqué, dépendant notamment de la configuration OPS-005.

Cela représente **29 cartes portant un reste de test ou de validation**, dont certaines nécessitent encore un prérequis ou du développement. Les préparations OPS-005/OPS-007 et l’audit artistique OPS-015 restent identifiés à part : ce ne sont pas trois fonctionnalités supplémentaires déjà livrées en attente d’essai. DEV-056 est une nouvelle demande à développer, pas une trentième recette immédiatement disponible.

### Ajustements nécessaires à la lecture des critères existants

- **REC-030 :** la fin automatique sur silence en mode classique est un ancien critère incompatible avec le vrai PTT actuel. Conserver les observations d’interruption et d’écho utiles ; rapprocher le reste de REC-042/REC-048 avant clôture.
- **REC-035 :** la séparation sémantique complète des fils parallèles n’est pas livrée. Un test positif d’adressage simple ne clôture pas ce reste de développement.
- **REC-040 :** présenter le parcours actuel avec Config, trois pièces, micro en plein écran et cuisine/salon statiques. Les anciens critères d’interface et d’animation ne prescrivent pas de retest du r21 accepté.
- **REC-050 :** aligner l’attendu sur la reprise explicite d’une session connue après tentative de clôture, avec geste distinct de réarmement du micro ; une création ambiguë sans identifiant reste bloquante. Ne pas reprendre l’ancien blocage absolu de toute clôture non confirmée.
- **REC-041/REC-043/REC-053 :** exclues car Done ; les parties r21 de REC-049/REC-050/REC-052 sont également déjà acceptées selon la [décision précédente](2026-11-29-chatgpt-audit-statuts-validation-r21.md).

## Vérifications, validation et suite

- **Contrôles documentaires :** `python scripts/check_docs.py` et `git diff --check` réussis ; contrôle du backlog : identifiants, priorités, compteurs et rangs cohérents. Comparaison des quatre vues canoniques avec `18894b4` : seule DEV-056 est ajoutée, aucun statut ni priorité antérieur ne change. Le recomptage retrouve exactement 24 REC ouvertes, 16 À valider et 8 Bloqué.
- **Passe distincte :** contre-lecture indépendante favorable du cadrage mémoire et de ses faits techniques le 29/11 ; aucune correction indispensable. La revue confirme secondes et fuseau, propagation N1/N2/N3, distinction source/sauvegarde Live et ancien stock minimal. Elle valide la fidélité de l’inscription, pas la future fonction DEV-056.
- **Recette matérielle :** aucun essai PC, Android, Discord ou fournisseur réalisé dans cette mission. Aucune dépense API engagée ; les résultats antérieurs ne sont pas réattribués à cette passe.
- **Suite :** le propriétaire peut indiquer les IDs et scénarios déjà testés pour mettre à jour leurs seules acceptations. Le futur développement DEV-056 vérifiera la date réellement transmise à Jade, au-delà du simple stockage SQLite.
