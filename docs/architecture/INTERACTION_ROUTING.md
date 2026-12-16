# Contrat d'interaction et routage — branche identité

## Incrément effectivement raccordé (DEV-086)

```mermaid
flowchart TD
  A[Adaptateur de source et sélection] --> B[Incoming immuable]
  B --> C[Work : InteractionEvent v1]
  C --> D[Admission et file par clé conversation]
  D --> E[Dialogue ou opération interne]
  E --> F[ReplyEvent v1 : réponse et destinations prévues]
  F --> G[Sorties actuelles et preuves séparées]
```

Le contrat `interaction_events.py` conserve le payload unique, le transport/canal, la session transport, la clé historique, la réservation classique, la modalité, le numéro de tour local, l'heure observée UTC et le type message/opération. L'audience est un **indice**, jamais une autorisation ; origine inconnue non publique par défaut. Les identifiants vérifiés restent ceux du connecteur, aucune déduction à partir du pseudonyme. Le contexte et les permissions actuels restent intacts. Pas de persistance ni diffusion d'un événement supplémentaire. Pas de normalisation prématurée des buffers audio. Pour les réponses classiques, ReplyEvent garde le Reply par référence, le lien vers InteractionEvent, l'heure observée et le snapshot immuable des destinations prévues ; le statut reste planned_not_confirmed. Les anciens diagnostics et confirmations effectives restent distincts. Aucune nouvelle permission, aucun changement de la voix anticipée. NativeLiveEvent valide une fois les transcriptions/délégations déjà traitées par le pont Live ; le journal garde son fingerprint d'origine. DeliveryEvidence est distinct du plan et limité aux trois preuves historiques ; OperationResultEvent n'expose son résultat qu'au futur privé de l'appelant. Aucun nouveau journal.

## Cible non livrée

```mermaid
flowchart TD
  T[Twitch texte] --> S[Session Stream autorisée]
  D[Discord voix] --> S
  S --> J[Arbitrage et dialogue]
  J --> O[OutputRouter : plan et contrôle]
  O --> V[Vocal Discord lié]
  M[Mobile privé] --> P[Session indépendante]
  P --> Q[Sortie mobile]
```

Un registre de sessions pourra résoudre une clé commune à partir d'une association propriétaire vérifiée, sans modifier l'origine ou l'identité. Le routeur doit revalider la session avant chaque effet. Le code actuel ne permet pas encore cette association ou cette redirection. Les détails de priorité, fin de lecture, Live, sécurité et tests sont dans le [plan Stream](../backlog/PLAN-STREAM-MULTICANAL.md). Le schéma daté du 16/11 reste historique.

## Routeur actuel DEV-087

`OutputRouter.plan` construit un `OutputPlan` immuable avant la diffusion classique. Le Work actif est la seule source du plan pour main. La voix anticipée consulte le routeur et le bridge garde le contrôle de session ; elle n'est pas resynthétisée. Le plan ne confère pas d'autorisation de diffusion dans un autre vocal. En production, la voix console est locale et les sous-titres publics sont uniquement Twitch. Les réponses privées des passerelles et MP ne pilotent pas l'avatar PC. Les diagnostics de handoff restent distincts des preuves effectives. La voie Live native et l'audio mobile restent détenus par leurs adaptateurs.

**Décision avatar :** la diffusion Twitch et GPT Live sont des états distincts. Hors Stream Twitch, aucune intention, lèvres, hotkey ni sous-titre Discord ; l'audio/texte continuent. L'activation future requiert la session de diffusion liée et encore valide, jamais la seule présence d'un connecteur, ni un MP. La voix anticipée classique respecte aussi le masquage OBS dans la composition stricte.

## Registre Stream et admission DEV-088

StreamSessions publie une association locale immuable (identité de session, deux canaux, propriétaire, destination transport). Les callbacks de validation sont réservés au point de composition de confiance ; Runtime rejette toute provenance marquée par un appelant externe. La clé de conversation de Twitch et Discord vocal et leur réservation deviennent communes en Stream ; le chat Discord natif lié reste textuel et distinct pour l'historique mais partage l'admission. Les autres canaux restent indépendants. La lecture de la réservation depuis le thread audio ne contacte jamais le transport sous verrou. Le contrôle de session invalide les travaux obsolètes et une désactivation les annule. Le raccordement au véritable contrôle d'activation et à la destination Discord reste à effectuer en DEV-089.

## DEV-089 — plan et lecture Stream

DEV-089 — premier incrément : OutputRouter exige la liaison du Work pour une origine marquée. Les deux entrées principales ont une sortie Discord exclusive, sans réécriture du locuteur Twitch, ni IRC/ffplay. SpeechOutput réalise une synthèse WAV unique, revalide pendant synthèse et lecture, annule sur révocation et confirme uniquement la lecture du transport. Intention/hotkey et observateur de lecture par tour autorisés pour la session liée. Historique RAM des réponses vocales Stream confirmé après livraison. Discord écrit lié conserve sa réponse texte. Pas encore d'activation Config ni de neutralisation Live ; ne pas activer Stream avant le prochain incrément. PCM progressif et sous-titres Stream restent à évaluer. Tests synthétiques ajoutés, CI du nouveau HEAD à constater.

## DEV-089 — activation et transitions

DEV-089 — commande Config privée /api/stream : OFF par défaut, activée uniquement avec connecteur Twitch et vocal exact, compte Discord lié au propriétaire et présence d'un seul humain dans le vocal. Aucun ID client ni commande LLM. Association invalidée de manière persistante en RAM à la perte de génération/connexion/identité ou changement de participants ; OFF puis ON obligatoire. Capture classique limitée au propriétaire dans le Stream, préfiltrage Discord écrit, refus du Live pendant transition et association (y compris suspendue), clôture native préalable sans modifier le budget ni préférence. La mémoire et les autres canaux gardent leurs règles. Tests du contrôleur et authentification HTTP ajoutés. Limites : routeur WAV, pas de PCM progressif Stream ni recette Twitch/OBS réelle, contrôle UI à tester. DEV-090 est reportée (arbitrage propriétaire du 29/11). Aucun appel payant et aucune fusion.


## DEV-089/090 — frontière d'époque et contrat Live

DEV-089 : les trames Discord conservent désormais l'époque de routage observée avant la sélection du moteur et ne peuvent pas être réinterprétées après une bascule complète ; garde avant et pendant l'admission classique, capture native Live et reprise classique d'une délégation groupe après fermeture. Quatre tests de concurrence synthétiques ajoutés (dont fermeture native sans modifier la préférence). CI du nouveau HEAD à constater ; aucun essai réel.

DEV-090 : étude du contrat GPT-Live primaire (29/11/2026) : [WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets), [sessions](https://developers.openai.com/api/docs/guides/live-conversations), [délégation](https://developers.openai.com/api/docs/guides/live-delegation). Les événements d'ajout de consignes, contexte factuel et commentaire ne constituent pas une entrée conversationnelle écrite attribuée au spectateur ; le démarrage/continuation Responses concerne le backend délégué, non un tour vocal attribué. Aucun mécanisme direct suffisamment prouvé de tour Twitch typé, distinct du locuteur Discord, avec fin de réponse observable. Ne pas utiliser une instruction injectée, synthétiser artificiellement le message en audio, ni ouvrir une deuxième session. Décision conservatrice conforme au plan : Stream reste classique tant que l'association existe (même suspendue), avec fermeture préalable de Live, indication Config et préférence/budget Discord inchangés ; pas de repli pendant un tour. DEV-090 est désormais Bloqué sur décision propriétaire, hors périmètre de réalisation/validation de PR #60 ; preuve de capacité future et nouvel arbitrage requis, pas d'activation Live Stream ni de clôture fictive.


## DEV-089 — lecture progressive liée

DEV-089 : la sortie liée réutilise le lecteur PCM progressif si le fournisseur et le transport le permettent ; sinon choix WAV avant le début de la synthèse. Une seule synthèse, aucune reprise WAV après erreur du PCM. Le contexte de tour est propagé des observations du lecteur Discord au callback d'avatar sur la boucle ; les niveaux tardifs sont ignorés après la fin. L'écriture OBS ne concerne que les réponses Twitch effectivement liées, jamais le texte vocal Discord ou privé ; nettoyage même en cas d'annulation. Trois tests synthétiques ajoutés (PCM exclusif, révocation sans replay, sous-titres). Pas de mesure matérielle, ni appel payant. CI économique et secrets de 01d88d8 réussies ; reconstruction de ce checkpoint encore à constater.


## DEV-086/087 — médias privés et preuve d'écriture transport

DEV-086/087, preuves DEV-028 : PNG privé validé/nettoyé une seule fois, payload immuable référencé dans InteractionEvent et métriques image distinctes, sans contenu ni métadonnées privées dans les diagnostics. Le transport mobile HTTP JSON/NDJSON et WebSocket et le HTTP local émettent une preuve server_write_completed corrélée au tour après drain effectif, pas un ACK client, une preuve de lecture/audition ni une réussite de TTS. Audio progressif : preuve seulement après flux complet et au moins un fragment WAV/PCM, pas de preuve audio sur erreur/coupure. Aucune preuve si absence de corrélation ; aucune nouvelle écriture mémoire ni API. Tests intégrés ajoutés ; CI à constater. Les preuves de clients natifs Live, STT partiel/final et mesures comparatives restent à couvrir.


## Suspension de la perception — décision propriétaire du 29/11/2026

Lors de la suspension du 29 novembre, le socle d'entrée image décrit plus haut restait **inactif** : `PRIVATE_VISION_ENABLED = False`, aucun fournisseur vision construit, refus HTTP avant lecture du corps et contrôles PWA inertes. La reprise du 16 décembre ci-dessous couvre la lecture locale dans le Chat. [Passation](../operations/handoffs/2026-11-29-chatgpt-suspension-perception.md).


## Périmètre retenu après arbitrage propriétaire

**Décision propriétaire du 29/11/2026 : reporter DEV-090 (compatibilité du mode Stream avec GPT-Live Discord).** Limitations du contrat fournisseur déjà étudiées : aucun tour texte Twitch attribué à sa vraie source avec sortie vocale native Discord unique et fin observable suffisamment prouvé. DEV-090 passe Bloqué et sort du périmètre de réalisation et de validation de la PR #60 ; ni annulation ni Done. Reprise uniquement après capacité démontrée et nouvel arbitrage explicite du propriétaire. Conserver DEV-089 Stream classique, y compris les gardes de transition (fermeture Live avant association, pas de double émission ni fallback implicite), les tests existants et la politique Discord 50/40 EUR ; GPT-Live mobile et Discord hors Stream restent inchangés. Aucun développement de contournement ni nouvelle recherche fournisseur dans ce lot. [Passation](../operations/handoffs/2026-11-29-chatgpt-stream-multicanal.md#arbitrage-propriétaire--report-dev-090).


## DEV-086 — corrélation des résultats et destinations

La réponse classique doit correspondre à l'enveloppe canonique avant tout plan/accusé/livraison. Le plan ne peut changer l'origine ; aucune destination dupliquée. Les preuves restent distinctes et ne prouvent pas la réception humaine. Aucun changement de route Stream ni activation d'image/Live Stream.

## Réception du dialogue classique sur téléphone · 16 décembre 2026

Le serveur conserve les 64 derniers envois de réponse du processus en mémoire. Chaque entrée contient les empreintes du message et de la session, le numéro du tour et trois indicateurs. Chaque écriture réseau achevée garde sa preuve `server_write_completed`.

Le navigateur appelle `POST /api/chat/receipt` avec la référence du tour et un événement, dans la session d’origine. La réception du texte inséré dans le fil donne `client_received / pwa_reply_received`. Le serveur accepte ensuite une fin audio uniquement pour un tour dont il a terminé l’envoi audio. Le navigateur attend la fin du flux et la fin naturelle de toutes les sources avant de signaler `playback_completed / web_audio_ended`. Un échec de synthèse, un décodage incomplet, un arrêt manuel ou un changement de conversation ne donnent pas cette preuve.

Ces événements peuvent arriver dans le désordre. Chaque preuve reste unique et la lecture terminée prime dans **Dernier échange**. Une perte de connexion peut laisser une réception inconnue. Aucun renvoi automatique. Live conserve sa propre chronologie. Ces traces ne permettent pas de conclure que quelqu’un a lu ou entendu la réponse.

## Lecture locale et bilans du 16 décembre 2026

| Geste ou demande | Chemin actuel | Effet sur la conversation |
| --- | --- | --- |
| Déposer une capture dans le Chat | `POST /api/perception/image` puis `WindowsImageReader` si disponible | Le même téléphone reçoit les couleurs et le texte détecté. Aucun tour de dialogue ni envoi automatique au modèle. |
| Préparer puis envoyer le brouillon | Le téléphone laisse modifier l’extrait, puis l’utilisateur l’envoie par le Chat | Seul le message choisi entre dans le dialogue classique. |
| Lancer un bilan depuis Config | `POST /api/reports`, puis `RuntimeActions` et `LocalReports` | L’interface lit les résultats sans couper le Live. |
| Demander à Jade un bilan ou son avancement | `report_run` ou `report_read` depuis le dialogue ou une délégation Live | L’échange conserve le canal d’origine. Un autre canal associé peut retrouver l’état enregistré. |

Le lecteur Windows est distinct du fournisseur de vision générale, toujours désactivé. L’[orchestration des bilans](ORCHESTRATION_CONCURRENT.md#bilans-du-pc-sur-demande) n’active ni le calendrier ni les routines.

## Application Android · DEV-044

Les onglets d’Android et le salon web utilisent la même source mobile. Les boutons natifs pilotent une seule instance du salon via un port de messages. Le partage Android prépare un brouillon. Le geste d’envoi passe dans le même parcours que le texte web. Les actions sur le micro vont au mode actif, classique ou Live. Le widget et les notifications ouvrent un écran sans produire de tour de dialogue. Les reçus d’affichage Android ne valent pas confirmation de lecture du rappel. [Détails du client](../../android/jade/README.md).
