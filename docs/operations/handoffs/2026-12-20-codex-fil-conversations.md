# DEV-121 · Garder le fil des conversations

Mission du 20 décembre 2026, sur `develop` à partir de `675425b`. La [livraison Web](2026-12-20-codex-contexte-web-dynamique.md) est validée par le propriétaire. Cette validation ne vaut pas demande de mise à jour de `main`.

## Échanges accessibles

**Utilisateur.** « Ok c'est validé. Maintenant j'ai demandé à Jade ce qu'elle aimerait vraiment en nouvelle fonctionnalité, et voici sa réponse :

US : en tant qu’utilisatrice, je veux que Jade conserve mieux le fil des conversations afin de ne pas me refaire répéter ; critères d’acceptation : elle retrouve les échanges passés pertinents au sujet, distingue décisions, propositions, questions ouvertes, ne mélange pas les sujets ou personnes, et signale si le contexte manque au lieu d’inventer.

Fait ça pour elle, ça sera son cadeau de Noël »

**Assistant, synthèse.** Examiner le rappel et le partage des identités, retrouver aussi les réponses brèves à une proposition sans exiger la répétition du sujet, distinguer les éléments sûrs des incertitudes. Conserver les durées des trois niveaux de mémoire et le fonctionnement sur tous les supports.

Extrait du fil Codex visible, daté au jour du travail. Pas d’horodatage individuel disponible. La demande attribuée à Jade est rapportée par le propriétaire. Les propos non accessibles, historiques personnels, journaux bruts et identifiants sont exclus.

## Périmètre

Le lot ajoute une reprise par sujet à la mémoire existante. Il ne modifie ni l’arbitrage des prises de parole en groupe (DEV-076, REC-035), ni les liens entre comptes, ni l’accès global aux souvenirs. Les décisions rapportées servent au dialogue, jamais d’autorisation de relancer une action.

## Réalisation

- **Fil et source.** `memory_store.py` relit en SQLite les tours du profil vérifié, avec le salon, le compte, le support et la date. `conversation_thread.py` rapproche les réponses courtes de leurs antécédents. Les intervenants intercalés, les homonymes et les diffusions interrompues ne confirment pas un accord.
- **Pertinence.** `memory_associations.py`, `semantic_recall.py` et `recall_selection.py` réutilisent le moteur local quand il est disponible. La recherche littérale fonctionne seule. Une piste par similarité est signalée comme incertaine. Un nom distinctif ou un numéro de version évite de confondre deux sujets au vocabulaire proche.
- **Contexte.** `memory_service.py`, `context_working.py` et `context_dialogue.py` gardent les citations datées, leur auteur et les corrections dans l’ordre. Un extrait est une donnée historique. Une ancienne action ne doit pas être rejouée. Les lectures automatiques et volontaires gardent le même budget initial. L’outil global reste disponible pour consulter les propos d’autres personnes.
- **Interprétation.** `memory_actions.py` et `memory_batch.py` demandent au modèle de distinguer décision, suggestion, question et correction, y compris lorsqu’il choisit de conserver un souvenir. Les règles locales classent des indices. Un signe de ponctuation ou un mot isolé ne suffit pas à prouver une décision.
- **Canaux.** `live_bridge.py` applique le même principe à l’ouverture et à la délégation en GPT-Live. Le sujet sert à retrouver un passage antérieur de la session native en cours. `conversation_resume.py` et `runtime_actions.py` gardent la navigation sur 24 h et ajoutent la recherche volontaire sur sept jours par sujet (`archive`). Le [flux détaillé](../../architecture/GESTION_CONTEXTE.md#reprendre-un-fil-par-sujet) documente la sélection.
- **Suivi.** Carte DEV-121 et index de priorités, validation Web REC-072, guide utilisateur, guide technique, état de branche, atlas fonctionnel, historique des échanges et journal des modifications. Tests dans `test_conversation_thread.py`, `test_live_bridge.py` et `test_jade_runtime_actions.py`.

## Contrôles sur le PC de développement

Base SQLite temporaire et conversations inventées. Python 3.11 sous Windows, un lot à la fois en priorité réduite. Aucun appel facturé, aucun historique du propriétaire utilisé pour les essais.

| Vérification | Résultat observé |
| --- | --- |
| Premier passage élargi | 212 tests `unittest` réussis sur les échanges, la mémoire, les outils, l’identité, le budget et le pont Live. Les ajustements suivants ont eu leur propre contrôle. |
| Consultation, écriture libre, autorité et outils du modèle | 52 tests `pytest` réussis dans l’environnement Python de l’application. Le jeu ne dépend pas du service distant. |
| Reformulations avec l’index MiniLM installé | Sur 14 demandes fictives, neuf pistes pertinentes dont le rapprochement prudent de « baignade » et « piscine municipale », quatre sujets absents laissés sans résultat et une salutation sans reprise. |
| Recherche SQLite sur 2 400 échanges fictifs | Entre 11 et 57 ms arrondies pour quatre recherches ponctuelles sur ce poste. Durées locales indicatives, hors génération de la réponse. |

## Anomalies rencontrées pendant la revue

Un choix sans répétition du nom du projet pouvait rester invisible. Plusieurs relances sans information nouvelle pouvaient ensuite chasser la décision du contexte. La sélection conserve la dernière intervention et favorise les groupes qui contiennent le choix ou sa révision. Un essai avec huit relances a retrouvé le choix rectifié et la quantité donnée dans la réponse suivante. Un autre essai a distingué un trajet à Lyon d’une demande pour Toulouse. La vérification inclut l’annulation sans répétition du projet et une question dictée sans point d’interrogation.

## Limites

Le rappel sélectionne des extraits. Il ne garantit pas de retrouver chaque formulation. Une association sémantique peut être trompeuse et le modèle doit confronter les citations avant de conclure. Lorsque le sujet manque, la reprise automatique porte sur 24 h. Le texte des échanges est conservé sept jours. Au-delà, les seuls souvenirs disponibles sont ceux effectivement retenus, avec les durées préexistantes de 365 jours pour la mémoire ordinaire et sans purge temporelle pour les Core. L’observation des réponses d’un modèle distant ou leur écoute par un humain ne fait pas partie des preuves ci-dessus. DEV-071 et REC-035 conservent leurs critères propres.

## Passe de validation distincte

**Codex, 20 décembre 2026, Windows, Python 3.11. Conclusion positive pour DEV-121.** Le contrôle porte sur le lot identifié par le commit qui introduit cette fiche sur `develop`, à partir de `675425b`. Intégration par avance rapide sans PR, sans réécriture de l’historique ni modification de `main`. Le contrôle de la voix elle-même ne conditionne pas ce lot de rappel.

| Critère | Preuve |
| --- | --- |
| Retrouver l’échange pertinent | Recherche après 52 échanges sans rapport et reprise d’une proposition suivie d’une réponse sans sujet. Contrôle séparé de l’action `resume_thread` sur un échange vieux de 25 h avec `archive:discord`. |
| Distinguer les états | Décision corrigée ou retirée, proposition de Jade, question non tranchée, réponse courte, accord ambigu après deux options, négation et transcription sans point d’interrogation. |
| Ne pas confondre | Deux comptes de même pseudo, deux salons, 2D et 3D, deux destinations, liaison puis dissociation, intervention d’un tiers. |
| Reconnaître une lacune | Aucun report du choix précédent sur un projet inconnu. Indication d’ambiguïté entre deux fils. Vérification des souvenirs durables quand le texte brut manque, effacement et expiration. |
| Tous les chemins du dialogue | 78 tests ciblés réussis, dont 17 dédiés au fil. Les requêtes préparées pour le modèle ont été contrôlées en texte, microphone, mobile et délégations GPT-Live mobile et Discord. Les essais incluent la sélection Twitch et la reprise avant enregistrement d’une conversation vocale. Modèle simulé. |

Dans ces tests, le corpus comparatif existant de 24 scénarios retrouve les 22 références attendues sans ajout hors cible, dont les six références des allusions. Il mesure le rappel local et la composition des entrées. Il ne prédit pas la qualité de toutes les réponses naturelles. Les nombres de tests par passe se recouvrent.

Après intégration, la procédure du poste est de contrôler les suites GitHub puis de relancer la configuration PyCharm existante et de vérifier l’état du mobile et du vocal Discord. Le SHA de livraison se retrouve par `git log -1 --diff-filter=A -- docs/operations/handoffs/2026-12-20-codex-fil-conversations.md`. Retour arrière possible par annulation du seul commit DEV-121, sans restauration de base.

**Assistant, bilan de travail.** La reprise est commune aux supports. Le rappel cherche le dernier état étayé et conserve la provenance des pièces disponibles. Les lacunes et limites figurent ci-dessus.
