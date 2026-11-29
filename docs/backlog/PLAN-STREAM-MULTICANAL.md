# Refonte des événements, sorties et session Stream — 29/11/2026

Décision propriétaire : retenir la proposition de session collective Twitch/Discord et lancer les travaux dans l'ordre ci-dessous, sur la branche `feature/identite-continuite-cognitive`, PR #60. Base `bb2f480`, CI économique, reconstruction Linux/Windows et secrets vertes. Les priorités globales P0 sont conservées ; les nouvelles cartes P1 DEV-086 à 090 sont le seul suivi opérationnel.

| Ordre | Carte / chantier | Confiance estimée |
| --- | --- | --- |
| 1 | DEV-086 événements canoniques NRM-01..06 | 9/10 |
| 2 | DEV-087 OutputRouter RTE-01 | 9/10 |
| 3 | DEV-088 sessions multicanales | 9/10 |
| 4 | DEV-089 mode Stream classique | 9/10 |
| 5 | DEV-090 Stream Live Discord | 7/10 |
| 6 | Modularité des fonctionnalités et adaptateurs (ARC-14/15/16, DEV-082 résiduel) | 8/10 |
| 7 | Supervision et sécurité transversales (ARC-17, DEV-038/069 et preuves DEV-028) | 8/10 |
| 8 | Missions/automatismes (DEV-072/073) | 7/10 |
| 9 | Perception multimodale (DEV-033/034/035, catalogue restant) — suspendue par le propriétaire | 7/10 |
| 10 | Mémoire structurée (NRM-07/08/11/13) | 7/10 |

Le rang est l'ordre interne du chantier, pas une clôture ni une promotion automatique des idées prospectives suivantes. Pas de revue Codex intermédiaire.

**Décision propriétaire du 29/11/2026 : suspendre DEV-033/034/035 (réception, lecture/compréhension et réaction aux images).** Fonction désactivée sur la branche identité, code et tests préservés ; aucune poursuite aujourd'hui, ni réactivation automatique. Reprise exclusivement sur nouvelle demande explicite du propriétaire. Ne pas étendre le lot 9, ni traiter sa suspension comme bloquant la validation des autres lots. Les travaux avatar, voix, mémoire, génération de documents et autres canaux ne sont pas suspendus. [Passation](../operations/handoffs/2026-11-29-chatgpt-suspension-perception.md).

## Contrat cible Stream

- Activation explicite par le propriétaire dans Config, OFF par défaut ; session liée à un chat Twitch et à une connexion vocale Discord autorisée du serveur Jade. Pas de présomption de support d'appel MP bot. Identité/consentement vérifiés, destination figée avec génération de connexion ; changement ou perte de destination suspend, pas de redirection vers un autre salon ni de fallback local.
- Le propriétaire parle sur Discord ; viewers écrivent sur Twitch. Les réponses aux deux sources sortent uniquement dans ce vocal. OBS capte ce vocal par configuration externe ; le flux Discord n'est pas à lui seul une diffusion Twitch. Aucun doublon IRC ou ffplay. Le propriétaire sait que le vocal peut être diffusé publiquement.
- Une conversation éphémère partagée, provenance et auteur distincts. Aucune fusion des identités, consentements, droits d'écriture/oubli ni des historiques privés ; la politique mémoire globale explicite reste inchangée. Aucun contenu brut d'un autre canal privé injecté dans la session via routage automatique.
- En classique, une seule réservation commune, depuis le choix du tour jusqu'à la fin de lecture. Priorité à la parole du propriétaire en cas de contention avant admission ; ne pas préempter silencieusement une réponse déjà choisie. Rejeter les messages Twitch et PCM Discord pendant le tour occupé sans arriéré, nouvelle STT, mémoire ou inférence ; reprise des nouvelles entrées seulement. Arrêt explicite et révocation restent disponibles. Les autres sessions avancent indépendamment.
- Live possède actuellement le verrou de parole Discord. Ne jamais juxtaposer une synthèse classique à une réponse Live. Intégrer le texte Twitch en contexte Live uniquement si le fournisseur/adaptateur le permet sans usurper un locuteur, et respecter la bascule 50/40 EUR. Si Live n'est pas compatible, le mode Stream classique doit rester disponible selon une règle explicite, pas de double émission/facturation. Mobile sans plafond inchangé.

## Tests attendus et frontières

Comparer hors ligne les modes OFF/ON, priorité simultanée, absence d'arriéré, réponse à un spectateur suivie d'une référence orale, provenance et isolation des conversations privées, déconnexion/reconnexion/arrêt, révoquer pendant génération/synthèse/lecture, état Live/classique, pas de double émission, absence d'appel supplémentaire systématique. Mesurer latence et coût sur données synthétiques ; aucune promesse de gain non mesuré. Les tests Twitch/OBS/PC physiques demeurent suspendus, pas d'activation de fournisseurs payants. Ne pas modifier main/develop avant décision.

## Incrément initial DEV-086

`InteractionEvent` v1 est créé dans chaque Work à partir du message Incoming immuable déjà normalisé par le connecteur. La file et l'ensemble des conversations actives utilisent sa clé conversationnelle, les réservations classiques sa lane, les métriques sa modalité. L'origine, la session de transport, la clé de conversation et l'audience descriptive restent séparées ; aucune autorisation dérivée de l'enveloppe. Le numéro de tour est local à l'instance, pas un ID mondial. Timestamp observé UTC ou inconnu, contenu par référence, aucune nouvelle sérialisation ni conservation. Délégation interne distincte. Le routage, la mémoire et le dialogue utilisent toujours le payload d'origine : pas de changement produit. La réponse classique prévoit désormais une enveloppe ReplyEvent v1, corrélée à InteractionEvent, avec la liste immuable de destinations prévues calculée une seule fois ; elle ne constitue jamais une confirmation. Les preuves effectives DeliveryEvidence (trois couples déjà observables), les résultats privés OperationResultEvent et les événements de transcription/délégation NativeLiveEvent sont raccordés aux parcours existants ; le fingerprint Live original et le schéma SQLite restent identiques. Les médias multimodaux et les mesures comparatives restent ouverts, à étendre lors de leurs parcours réels ; ne pas inventer d'accusé mobile ni de preuve d'audition. Voir [architecture](../architecture/INTERACTION_ROUTING.md).

## DEV-087 — premier incrément

Le runtime conserve le plan OutputPlan de son tour actif et main le consomme. Le plan décide du texte, de l'audio, des effets avatar/VTS, du document vocal et de l'écho console ; les adaptateurs natifs gardent leurs propres contrôles. Les réponses privées HTTP/mobile/MP ne déclenchent plus l'avatar local ni l'écho de texte. La production interdit la rediffusion Discord implicite des réponses console et réserve les sous-titres publics à Twitch ; le point d'entrée historique direct SpeechOutput conserve sa compatibilité de test. L'audio mobile reste à la passerelle, les délégations et la voix Live native suivent leurs autorisations existantes. Aucun mode Stream activé, ni modification du budget. Tests de matrice, plan identique au callback et non-rediffusion ajoutés. Suite : DEV-088 et droits de la destination Stream.

## Règle avatar Discord

Décision propriétaire : aucune animation de l'avatar PC (intentions, lèvres, lecture audio, hotkeys) pour Discord écrit ou vocal hors mode streaming Twitch, même quand GPT Live Discord est actif. Les conversations privées en MP ne doivent pas déclencher un effet sur le stream public. En mode Stream autorisé, réactiver ces effets pour Discord ; ne pas modifier la réponse audio/texte ni les autres canaux. Le raccordement ON doit suivre la session autorisée, jamais la seule disponibilité du fournisseur.

Le mode streaming Twitch est un état produit explicite, distinct de GPT Live et de la connexion IRC. Le routeur autorise les effets Discord seulement pour l'audience effectivement liée au stream ; aucun MP, autre salon ou session obsolète. La voie de parole anticipée classique ne publie plus de sous-titres Discord en production hors Stream. La réactivation est à raccorder et vérifier avec DEV-089/090 ; les tests unitaires ON de la politique ne prouvent pas le raccordement réel.

## DEV-088 — premier incrément

StreamSessions conserve une association éphémère explicite (chat Twitch, vocal Discord, session de connexion, propriétaire vérifié et callbacks de validation/capture). Le Runtime seul peut marquer les entrées, réserve la même lane et donne aux deux entrées principales un historique RAM partagé, distinct des anciennes conversations. Le chat natif du même vocal reste textuel et conserve sa clé historique ; le propriétaire identifié partage la réservation, jamais un MP. Aucun historique durable privé ni reprise automatique intercanaux n'est injecté dans un Stream. Les politiques globales de mémoire et de conservation par origine restent inchangées. Priorité à une parole déjà détectée avant admission Twitch ; pas de préemption. La désactivation annule et attend les travaux liés ; l'ancienne association ne peut pas autoriser la nouvelle. Le mode Stream n'est pas encore activable depuis Config : l'étape suivante doit valider le propriétaire et la connexion dans main, livrer exclusivement au vocal, couper le Native Live classique pendant ce mode transitoire et brancher le contrôle de présentation. Aucun fallback local pendant une association invalide.

## DEV-089 — livraison vocale classique

DEV-089 — premier incrément : OutputRouter exige la liaison du Work pour une origine marquée. Les deux entrées principales ont une sortie Discord exclusive, sans réécriture du locuteur Twitch, ni IRC/ffplay. SpeechOutput réalise une synthèse WAV unique, revalide pendant synthèse et lecture, annule sur révocation et confirme uniquement la lecture du transport. Intention/hotkey et observateur de lecture par tour autorisés pour la session liée. Historique RAM des réponses vocales Stream confirmé après livraison. Discord écrit lié conserve sa réponse texte. Pas encore d'activation Config ni de neutralisation Live ; ne pas activer Stream avant le prochain incrément. PCM progressif et sous-titres Stream restent à évaluer. Tests synthétiques ajoutés, CI du nouveau HEAD à constater.

## DEV-089 — contrôle privé et transition classique

DEV-089 — commande Config privée /api/stream : OFF par défaut, activée uniquement avec connecteur Twitch et vocal exact, compte Discord lié au propriétaire et présence d'un seul humain dans le vocal. Aucun ID client ni commande LLM. Association invalidée de manière persistante en RAM à la perte de génération/connexion/identité ou changement de participants ; OFF puis ON obligatoire. Capture classique limitée au propriétaire dans le Stream, préfiltrage Discord écrit, refus du Live pendant transition et association (y compris suspendue), clôture native préalable sans modifier le budget ni préférence. La mémoire et les autres canaux gardent leurs règles. Tests du contrôleur et authentification HTTP ajoutés. Limites : routeur WAV, pas de PCM progressif Stream ni recette Twitch/OBS réelle, contrôle UI à tester. DEV-090 reste à examiner. Aucun appel payant et aucune fusion.


## DEV-089/090 — garde de transition et contrat fournisseur

DEV-089 : les trames Discord conservent désormais l'époque de routage observée avant la sélection du moteur et ne peuvent pas être réinterprétées après une bascule complète ; garde avant et pendant l'admission classique, capture native Live et reprise classique d'une délégation groupe après fermeture. Quatre tests de concurrence synthétiques ajoutés (dont fermeture native sans modifier la préférence). CI du nouveau HEAD à constater ; aucun essai réel.

DEV-090 : étude du contrat GPT-Live primaire (29/11/2026) : [WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets), [sessions](https://developers.openai.com/api/docs/guides/live-conversations), [délégation](https://developers.openai.com/api/docs/guides/live-delegation). Les événements d'ajout de consignes, contexte factuel et commentaire ne constituent pas une entrée conversationnelle écrite attribuée au spectateur ; le démarrage/continuation Responses concerne le backend délégué, non un tour vocal attribué. Aucun mécanisme direct suffisamment prouvé de tour Twitch typé, distinct du locuteur Discord, avec fin de réponse observable. Ne pas utiliser une instruction injectée, synthétiser artificiellement le message en audio, ni ouvrir une deuxième session. Décision conservatrice conforme au plan : Stream reste classique tant que l'association existe (même suspendue), avec fermeture préalable de Live, indication Config et préférence/budget Discord inchangés ; pas de repli pendant un tour. DEV-090 reste ouverte pour la preuve de capacité d'un futur adaptateur, pas d'activation Live Stream ni de clôture fictive.


## DEV-089 — PCM et sous-titres

DEV-089 : la sortie liée réutilise le lecteur PCM progressif si le fournisseur et le transport le permettent ; sinon choix WAV avant le début de la synthèse. Une seule synthèse, aucune reprise WAV après erreur du PCM. Le contexte de tour est propagé des observations du lecteur Discord au callback d'avatar sur la boucle ; les niveaux tardifs sont ignorés après la fin. L'écriture OBS ne concerne que les réponses Twitch effectivement liées, jamais le texte vocal Discord ou privé ; nettoyage même en cas d'annulation. Trois tests synthétiques ajoutés (PCM exclusif, révocation sans replay, sous-titres). Pas de mesure matérielle, ni appel payant. CI économique et secrets de 01d88d8 réussies ; reconstruction de ce checkpoint encore à constater.
