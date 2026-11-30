# Mission : clôturer dix-neuf cartes et ajouter Surprise en P0

- **Agent / rôle :** ChatGPT, tenue de la backlog, avec audits ciblés et édition répartie par fichier entre agents.
- **Propriétaire / décision :** Goldaj, le 29 novembre 2026, valide explicitement dix-sept cartes, annule REC-010/REC-046 en demandant leur statut Done, et demande d’ajouter Surprise en P0 comme les autres intentions.
- **Branche / base :** `docs/validations-surprise-20261129`, issue de `develop@5c5f636be7de99523096fb4accc25f5ba0ec58a2` ; destination `develop`. Le commit contenant cette fiche constitue la référence d’arrivée. Le SHA de la version effectivement essayée sur le poste privé n’a pas été fourni : la base ci-dessus est celle du code et des documents audités, pas une version de recette physique inventée.
- **Portée :** mise à jour des statuts et références actives, création de DEV-057/ART-016 et vérifications documentaires. Aucun code, réglage, modèle ou asset modifié. Surprise et l’horodatage DEV-056 restent à développer.
- **Fichiers concernés :** `AGENTS.md`, les quatre vues canoniques `docs/backlog/01-DEVELOPPEMENT.md` à `04-PRODUCTION-2D.md`, `docs/backlog/README.md`, `docs/handbook/BRANCH_STATE.md`, cette fiche et l’index des passations.

## Décisions par carte

La déclaration explicite du propriétaire constitue la validation produit. Aucun nouveau test physique, accès fournisseur, journal de recette ou inventaire de fichiers privé n’est attribué à l’agent dans cette passe. Les preuves techniques et récits antérieurs restent consultables dans les cartes ; l’acceptation globale ne permet pas d’inventer le détail de chaque scénario observé.

| Carte | Objet | Décision du 29/11/2026 |
| --- | --- | --- |
| REC-030 | Interruption du flux mobile, ancien suivi VAD | Done — validation propriétaire du parcours actuel. |
| REC-037 | Mise à jour, redémarrage et logs PyCharm depuis Android | Done — validation propriétaire. |
| REC-040 | Navigation, réglages, connexion, rappels et décors de la PWA | Done — validation propriétaire du parcours actuel. |
| REC-042 | Push-to-talk mobile | Done — validation propriétaire. |
| REC-044 | Ouverture et accès privés au Live | Done — validation propriétaire. |
| REC-045 | Arrêt du Live et clôture fournisseur | Done — validation propriétaire. |
| REC-046 | Mesures Live : fluidité, coût et batterie | Done — campagne annulée sur demande explicite, pas de mesures déclarées réussies. |
| REC-048 | Capture Live, pauses et interruptions | Done — validation propriétaire. |
| REC-049 | Chat, documents et restitution en Live | Done — validation propriétaire ; complète l’acceptation r21 précédente. |
| REC-050 | Bascule classique/Live dans Config | Done — validation propriétaire ; complète l’acceptation r21 précédente. |
| REC-051 | Automatisme Discord et désactivation | Done — validation propriétaire. |
| REC-052 | Friponne rapide sur mobile et Discord | Done — validation propriétaire ; complète l’acceptation r21 précédente. |
| DEV-036 | Rappels persistants et notifications Android | Done — validation propriétaire. |
| REC-008 | Silence, reprise et interruption | Done — validation propriétaire ; remplace la suspension de cette carte. |
| REC-010 | Latence et coût d’une session multicanal | Done — campagne annulée sur demande explicite, pas de mesures déclarées réussies. |
| REC-022 | Association des comptes Discord/Twitch | Done — validation propriétaire ; remplace la suspension de cette carte. |
| REC-023 | Résilience des canaux et arrêt propre | Done — validation propriétaire ; remplace la suspension de cette carte. |
| OPS-006 | Validation technique locale | Done — validation propriétaire ; aucun nouveau préflight exécuté dans cette passe. |
| OPS-015 | Audit des redondances artistiques et des outils | Done — validation propriétaire ; aucun nouvel audit ni aucune purge exécutés dans cette passe. |

**Total : 19 clôtures, dont 17 validations et 2 annulations.** La demande expresse « annuler et considérer Done » de REC-010/REC-046 prime, pour ces deux cartes seulement, sur le classement ordinaire sans suite. Le code d’observabilité et ses métriques passives restent présents : annuler une campagne de mesures ne supprime pas cette fonctionnalité et n’en prouve aucune valeur chiffrée.

### Limites et cohérence des acceptations

- **Suspensions ciblées :** la décision du 29/11 remplace les anciennes attentes de recette des seules cartes nommées. Elle ne clôture ni REC-001/004/005/012, ni OPS-005/007, ni les correctifs OBS/VTS encore ouverts ; aucune reprise générale des travaux suspendus n’est déduite.
- **REC-030 :** la fin automatique sur silence de l’ancien cadrage VAD est remplacée par le PTT actuel. La clôture ne réintroduit pas cet ancien comportement et reste cohérente avec REC-042.
- **REC-040 :** le périmètre accepté correspond à Config, trois pièces, micro en plein écran et cuisine/salon statiques ; les anciens critères d’interface ne deviennent pas des fonctions prétendument livrées.
- **REC-050 :** la reprise explicite après une tentative de clôture d’une session connue reste permise, avec un geste distinct pour réarmer le micro et un coût non confirmé laissé inconnu ; une ouverture ambiguë sans identifiant reste bloquante.
- **REC-047 reste À valider.** La validation des autres parcours Live ne clôture pas implicitement sa continuité, sa mémoire et ses outils. De même, les prérequis historiques de cartes closes ne sont pas validés par propagation.

## Nouvelle demande P0 : Surprise

La demande reprend la répartition du lot Triste/Colère : **[DEV-057](../../backlog/01-DEVELOPPEMENT.md#dev-057--intention-surprise-avec-parité-complète-p0), P0 / Transverse / À faire**, pour le contrat et l’intégration ; **[ART-016](../../backlog/04-PRODUCTION-2D.md#art-016--expressions-et-animations-surprise-p0), P0 / B / À faire**, pour les deux variantes artistiques. Il s’agit de deux périmètres complémentaires d’une même intention, pas de deux suivis du même développement.

### Faits observés sur la base auditée

- Le registre de [intent_engine.py](../../../src/jade_runtime/intent_engine.py) définit neuf clés : `neutral`, `playful`, `excited`, `curious`, `tender`, `reassuring`, `serious`, `sad`, `angry`. Aucune intention autonome `surprised` n’est reconnue.
- Une expression visuelle `Surprised` existe déjà et intervient dans certaines variantes d’Enthousiaste et de Curieuse, via la [palette commune](../../../src/jade_runtime/mobile_web/intent-visuals.json). Elle ne constitue pas un groupe de motions ni une dixième intention.
- [avatar.js](../../../src/jade_runtime/mobile_web/avatar.js) raccorde neuf intentions au r21, avec poses, légendes, choix A/B et jeux d’oreilles. La cible future après livraison de Surprise est de **dix intentions et vingt motions de réponse** ; le produit actuel reste à neuf/dix-huit.
- La prosodie Realtime WAV/PCM, le Live natif déduit de la transcription et le Live délégué depuis `Reply.intent` ont des mécanismes distincts à couvrir. Le repli historique Speech API ne doit pas être décrit comme possédant déjà une direction d’intention.

Les critères détaillés des deux cartes couvrent le choix autonome, la voix sélectionnée, les deux représentations textuelles, les variantes A/B, le visage/regard/tête/corps/oreilles, la synchronisation, les interruptions, les réglages, les sources/exportations et les vérifications ciblées. Les neuf intentions r21 déjà acceptées sont préservées sans rouvrir leur recette. r20 reste exclu ; ART-015 garde la refonte manga différée et DEV-001 le raccordement Windows.

## Reste de validation après ces décisions

- **4 REC À valider :** REC-024 (Démo Express), REC-035 (échanges de groupe, avec développement résiduel), REC-036 (personnalité durable), REC-047 (continuité, mémoire et outils Live).
- **4 REC Bloqué :** REC-001 (démarrage tous canaux), REC-004 (micro PC), REC-005 (routage privé/public et OBS), REC-012 (Twitch).
- **2 validations encore suivies dans DEV :** DEV-028 (traces de livraison) et DEV-031 (messages d’indisponibilité).
- **ART-012 :** recette intégrée Windows après le développement DEV-001.

Il reste donc **8 REC ouvertes et 3 validations complémentaires**, soit **11 cartes portant un reste de validation**, avec leurs prérequis et limites. OPS-005/007 restent des préparations suspendues. DEV-056, DEV-057 et ART-016 sont des demandes à réaliser, pas des recettes immédiatement disponibles.

## Vérification et suite

- **Vérifications documentaires :** `python scripts/check_docs.py` et `git diff --check` réussis. La comparaison des quatre vues canoniques avec `5c5f636` retrouve exactement les dix-neuf changements de statut demandés, tous vers Done ; aucune autre priorité ou aucun autre statut préexistant ne change. DEV-057/ART-016 sont les deux seules créations, toutes deux P0 / À faire. Les 571 destinations de liens relatifs contrôlées existent ; le classement comprend 116 cartes uniques, avec compteurs et rangs cohérents.
- **Passe distincte :** contre-lecture indépendante favorable des clôtures et du cadrage Surprise ; aucune correction indispensable. Elle confirme la séparation entre 17 acceptations et 2 annulations, le reste de 8 REC et 3 validations complémentaires, ainsi que la distinction entre l’existant 9/18 et la cible 10/20. Cette revue valide la fidélité de la documentation, sans valider les futurs développements.
- **Suite :** conserver les décisions de clôture dans les vues canoniques ; prioriser Surprise P0, puis les autres travaux selon le backlog. Le présent ajout de carte ne lance pas implicitement sa production ou son développement.
