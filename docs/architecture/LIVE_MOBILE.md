# Live mobile — architecture raccordée le 26 novembre 2026

**Branche : `develop`.** Le propriétaire autorise l’intégration le 26/11 pour effectuer la recette mobile. Le lot provient de `feat/live-mobile-20261126`, commit `90ec0c7`, descendant de develop `6dc8d1b`. Le code est intégré ; les observations OpenAI/Redmi restent à réaliser.

[Cadrage initial](../backlog/PLAN-LIVE-MOBILE.md) · [REC-044 à REC-050](../backlog/02-RECETTE.md) · [Passation et preuves](../operations/handoffs/2026-11-26-chatgpt-live-mobile-implementation.md).

## Responsabilités et transport

```mermaid
flowchart TD
    P["Config et micro mobile"] --> G["Gateway privé Jade"]
    P <-->|"WebRTC : audio"| O["OpenAI Live"]
    G --> S["Bail, sessions et usage"]
    S <-->|"Sideband de contrôle"| O
    S --> B["Pont de contexte et délégations"]
    B --> R["Worker et outils de Jade"]
    B --> J["Journal privé et mémoire"]
    R --> J
```

`live_runtime.create_mobile_live` assemble les composants dans `main.py` lorsque le gateway mobile est lancé. Le constructeur n'ouvre pas de microphone et ne crée pas de session fournisseur. Au démarrage, le registre peut retrouver des identifiants payants non finalisés : leur réconciliation tente une fermeture, jamais une reprise de conversation.

| Composant | Responsabilité |
| --- | --- |
| `live_config.py`, `live_voice.py` | Configuration distincte du TTS classique, bornes, voix explicite et préflight sans réseau |
| `live_provider.py` | Création HTTP WebRTC, identifiant fournisseur, sideband et commandes autorisées ; erreurs sans corps privé |
| `live_sessions.py` | Préférence propriétaire, bail exclusif, génération fournisseur, admission, watchdog indépendant et clôture |
| `live_usage.py` | Usage cumulatif SQLite et estimations passives, sans plafond ni admission financière |
| `mobile_live.py`, `mobile_gateway.py` | Routes mêmes origine/identité/Bearer, contrôle WebSocket et limites de taille |
| `live_bridge.py` | Persona, contexte, segments, journal, actions idempotentes, mémoire et délégations |
| `live-client.js`, `live-audio-worklet.js` | Permission, VAD locale, tampon, WebRTC, lecture, supervision réciproque et nettoyage |
| `app.js` | Choix Live/classique dans Config, commande de capture sur la scène, indicateurs visuels, chat, documents et commandes de l’avatar |

Le modèle est `gpt-live-1.1`. L'adaptateur utilise `httpx2`, déjà dépendance de l'OpenAI SDK épinglé `3.42.1`, et `websockets`. Le SDK inspecté ne déclare pas encore tous les champs de veille et d'usage employés ; le transport JSON conserve les champs officiels sans modifier la version du SDK. Les créations n'ont aucun retry automatique.

## Trois états indépendants

1. **Préférence** `classic/live` persistée avec révision monotone ; défaut `live`, choix `classic` explicite conservé. ON seul ne capture rien. OFF depuis un autre client révoque le propriétaire actif ; un ancien ON ne rétablit pas un choix plus récent.
2. **Bail local** exclusif, acquis avant `getUserMedia`, états `armed/draining/closed`. Il reste sous contrôle même pendant la permission Android ou une veille sans fournisseur.
3. **Session fournisseur** liée au bail, au fil et à une génération. `opening`, `active`, `standby`, `closing`, `closed`, `opening_unknown` et `close_unconfirmed` décrivent ce qui est réellement connu. `retired_unconfirmed` indique qu’une génération locale a été retirée sur demande de reprise et que sa facturation finale reste inconnue. L’identifiant fournisseur reste sur le serveur. La PWA manipule un identifiant applicatif.

La fermeture idle ne libère pas le bail armé : une nouvelle parole ouvre une nouvelle génération. OFF, texte, nouveau fil, changement de modèle, son coupé, arrière-plan, perte réseau/authentification ou arrêt serveur révoquent le bail et la génération avant les attentes réseau. Le retour au premier plan, du réseau ou du son ne réarme rien.

Un mute après entrée utilisateur peut laisser finir la réponse demandée pendant **15 s au maximum**, sans prolongation par un heartbeat ou un second mute. Si aucune entrée n'a été envoyée, l'arrêt est direct. La fermeture des pistes et de la lecture locale reste distincte de la confirmation fournisseur.

La pastille reflète d’abord la capture locale. Elle passe au bleu clair dès que le micro est coupé, même si le fournisseur termine la réponse. Avec le micro armé, le bleu foncé indique la veille et le rouge un échange ou une connexion en cours.

## Audio et arrêt

Le navigateur raccorde la piste distante WebRTC à un lecteur audio et à un analyseur (bouche, motion et fin de parole). La sortie Web Audio applique une amplification réglable sur le téléphone : 0 % est le signal d'origine sans limitation (courbe nulle), 100 % est la courbe du 07/12, gain 3× aux niveaux faibles et plafonnement progressif sous le plein niveau ; les niveaux intermédiaires interpolent cette courbe avec l'identité. Le même curseur règle le classique (maximum 2×). Les modifications prennent effet sur le graphe actif sans recréer de session. Le lecteur natif est au niveau 1 et reste attaché mais muet lorsque Web Audio est audible, sans seconde sortie. Si le graphe est indisponible, le lecteur natif et son repli Web Audio historique prennent le relais. Sur Android, le routage reste indépendant du curseur : tentative via `AudioContext.setSinkId` ou `HTMLMediaElement.setSinkId` pour le lecteur de secours, seulement si le navigateur distingue explicitement le périphérique par défaut (écouteur interne) du haut-parleur. Le changement de périphérique est réévalué pendant l'usage, et une sélection faite par Jade est relâchée si le système privilégie un casque ou si le haut-parleur disparaît. Sinon le routage reste celui du système ; la PWA ne peut pas imposer son volume matériel. La fermeture ou le remplacement de la piste détache le lecteur et le graphe, et remet l’avatar au repos.

Le Worklet maintient un pré-roll de **500 ms**, une confirmation VAD de **60 ms** et un tampon total de **8 s**, pré-roll compris. La première parole est conservée pendant la négociation, puis réinjectée par `MediaStreamAudioDestinationNode` dans la piste WebRTC. Le rattrapage retire uniquement des plages classées silencieuses par la VAD ; il préserve les échantillons classés vocaux et le tampon initial protégé. L'absence de perte phonétique reste à valider sur Redmi. Un dépassement impose un nouvel essai explicite.

La permission n'est demandée qu'après admission et contrôle connecté. Le heartbeat toutes les **2 s**, avec séquence et acquittement, expire après **5 s**. La permission en attente autorise `capture=closed` sans être confondue avec un arrêt. La PWA coupe le média si le serveur ne répond plus, même si WebRTC continue de fonctionner.

Le fournisseur reçoit `wake_policy.type=speech`, `idle_timeout_s=8`, `store=false`, délégation `client` et `allowed_client_events=[]`. Les premiers échantillons ne dépendent pas de `session.resumed`. Aucun `session.start`, `response.create`, `response.cancel` ou PCM sideband n'est inventé. Le backend attend `session.started`, ou un événement prouvant que la session a déjà démarré, avant les commandes ordinaires. Les quatre événements serveur autorisés sont transmis comme objets `{"type": "session.started"}` (puis `session.resumed`, `session.paused`, `session.closed`), conformément au schéma `ServerEventSelector` ; une liste de chaînes est refusée avant réseau. Le test du corps HTTP est validé par le schéma officiel du SDK épinglé.

La fermeture envoie `session.close` avec le récepteur installé. Seul `session.closed` confirme la finalisation fournisseur. La borne nominale de **5 s** inclut attachement et envoi. Une création HTTP tardive est fermée dès que son identifiant devient connu. Tant qu’une fermeture est en cours ou que la création reste ambiguë sans identifiant, la capture attend. Si une génération connue est déjà arrêtée localement et que la tentative bornée se termine sans terminal, **Réessayer** peut retirer cette génération du parcours actif. Le registre et le relevé d’usage conservent l’incertitude. Un nouveau geste sur le micro est nécessaire avant toute ouverture. [Récupération après perte de connexion GPT-Live](https://developers.openai.com/api/docs/guides/live-conversations#recover-from-a-failed-connection)

Les valeurs sont des garde-fous applicatifs, pas une garantie d'arrêt instantané de facturation en cas de panne simultanée du serveur et du fournisseur. La recette réelle doit mesurer le résidu et les délais.

## Jade, outils, histoire et mémoire

À chaque ouverture, `live_bridge._opening_instructions` compte les octets UTF-8 du texte final avec le même `LiveConfig.render_instructions` que l’envoi. La borne locale de 16 384 octets inclut le canal, la voix, les intentions et la priorité du débit supervisé. Elle est volontairement conservatrice. Si nécessaire, des paragraphes entiers de la note technique de Jade rejoignent un message `developer` dans `input`. Son coût est déduit avant les souvenirs, les traits et l’historique. Aucun message d’utilisateur ni souvenir ne change de rôle.

Si les préférences libres saturent la place disponible, Jade conserve les contrôles typés, privilégie la dernière correction et choisit des règles entières en fonction du sujet. Une délégation peut resynchroniser une sélection adaptée dans la limite des ajouts de session. L’entrée initiale réserve 7 900 octets au maximum pour le catalogue déplacé, les échanges, les notes et les souvenirs. [Flux et budgets du 13 décembre](GESTION_CONTEXTE.md) La base locale reste intacte. Une personnalité de base trop longue provoque toujours un refus avant l’appel. Les traces `Live context packed` et `Live context rejected` exposent uniquement le canal, les tailles et, pour le premier événement, le nombre de règles différées. [Diagnostic du 12 décembre](../operations/handoffs/2026-12-12-codex-ouverture-live.md)

Le dialogue oral simple est natif Live. Les délégations utilisent `Runtime.submit_operation`, le même worker et le même `TurnArbiter` que le classique. Aucune session Live ne monopolise ce worker pendant toute sa durée. Cette évolution ne promet donc plus une sérialité absolue de toutes les paroles entre canaux ; les opérations métier communes restent arbitrées.

Le pont prépare la persona existante et le contexte du même fil `mobile/Goldaj`. Il reconstruit les demandes à partir des segments et de l'offset de délégation, attend brièvement un fragment manquant et demande une précision si nécessaire. La délégation ne lance pas un second STT/TTS et ne passe pas par `on_reply`, évitant une deuxième sortie publique ou privée.

Le [Live mobile](../operations/handoffs/2026-12-26-codex-synchro-sous-titres.md) publie la transcription filtrée sans attendre SQLite. Une écriture et un lot de 64 événements en attente au maximum conservent l’ordre de réception. Le journal revérifie le droit de conservation dans la transaction. La délégation attend la persistance de son entrée avant toute action. La clôture attend les dernières écritures avant de consolider la mémoire. Une coupure brutale peut perdre les fragments encore en attente. Le suivi intermédiaire de la durée est cumulatif et indépendant du texte.

Les segments conservent leurs IDs, intervalles, corrections et états de diffusion. Un transcript n'est jamais une preuve d'audition. Le journal et les écritures L1 respectent l'identité et le consentement : une suppression/changement de profil pendant la session ne réattribue pas ses contenus. L'historique classique est invalidé/actualisé sous verrou et révision communs après persistance Live.

Les outils mémoire, web, fichiers et rappels conservent leurs contrôles et leur politique : lecture/divulgation globale L1/L2/L3 avec provenance, demande explicite L2 réservée à Goldaj, Core choisies par Jade. Les actions sont suivies `started/committed/unknown` avec empreinte métier. Après une interruption entre effet et acquittement, aucune répétition automatique d'un effet incertain n'est faite.

La clôture ne lance pas de nouvelle curation facturée : elle termine la persistance locale et garde les candidats dans le journal. Leur traitement borné est proposé à la prochaine session active, avec contrôle du bail, de l’idempotence et les filtres du `MemoryService` existant. Il reste différé, sans accusé SQLite imposé à la parole. Le journal Live est une base séparée, à rétention de 7 jours ; aucune migration destructive de la mémoire principale n'est introduite.

## Usage et mesures sans plafond mobile

**Décision propriétaire du 26/11 : aucun budget financier mobile.** Les plafonds quotidiens/mensuels et la réserve backend ajoutés au premier lot ont été retirés. Le Live global et mobile sont activés par défaut. Les anciennes variables de montant sont ignorées : un zéro ou une ancienne valeur invalide ne bloque ni ouverture, ni délégation, ni curation, et aucune dépense n'arrête une session.

`LiveUsageLedger` conserve une observation privée et passive. Le schéma et le fichier historiques sont réutilisés pour éviter de perdre les données ; leurs anciens noms internes ne définissent plus une politique de budget. L'agrégat public est mensuel, en Europe/Paris. Une panne de cette mesure reste informative : elle n'interdit pas l'usage mobile et ne déclare pas la session fermée.

L'usage fournisseur est cumulatif : `12 → 15 → 15` reste 15 s. Les composantes actif/standby sont prises en compte lorsqu'elles sont présentes ; les estimations restent identifiées et ne s'ajoutent pas au compteur fournisseur. Les événements techniques inconnus et les coûts non rapprochés restent distingués des montants facturés. Les tokens backend connus sont conservés avec une couverture incomplète ; aucun forfait fictif n'est transformé en coût réel.

`TurnMetrics` et les événements techniques enregistrent ouverture, SDP prêt, actif/standby, délégations, lecture signalée, demande de fermeture et terminal, sans audio, SDP ou texte privé. `/api/metrics` conserve ses métriques classiques et ajoute `live_usage`. La lecture signalée par le client est un point d'observation logiciel, jamais le premier son utile réellement entendu. Le benchmark A/B et ses p50/p95 physiques restent à mesurer selon REC-046 ; aucun gain chiffré n'est annoncé.

Le registre de sessions et le journal des opérations restent nécessaires à la fermeture et à l'idempotence. Leurs erreurs ne sont pas des dépassements de budget. Les arrêts de présence/inactivité, les deadlines et les limites anti-boucle restent distincts des montants consommés.

## Voix et suite Discord

**Jade H - Friponne rapide** est la voix choisie dans le Playground OpenAI. Renseigner `JADE_LIVE_VOICE_ID` avec l’identifiant privé de cette variante et `JADE_LIVE_VOICE_STYLE=friponne`. À l’ouverture d’une session PWA ou Discord Live, le serveur transmet la description exacte de la voix enregistrée et demande à GPT-Live de parler le plus vite possible à chaque réponse. La direction des réponses déléguées reprend cette consigne. Le modèle interprète le débit. [Passation](../operations/handoffs/2026-11-28-codex-friponne-rapide-live.md)

## Voix immédiate et expression du visage

À l’ouverture de chaque session vocale, le locuteur reçoit le répertoire du registre `intent_engine`, avec les noms français, les identifiants exacts et les deux variantes du modèle debout. Jade peut l’énumérer directement si on le lui demande, y compris à la reprise d’une conversation contenant une ancienne liste erronée. L’outil `capabilities` fournit le même répertoire. Pour savoir ce que l’écran a effectivement affiché, la lecture appropriée reste `body_state`.

GPT-Live mobile peut préparer le visage de Jade dès les paroles de son interlocuteur. Deux déclencheurs natifs posent la question `jade_intent` au modèle de décision. En entrée, il choisit la réaction de Jade parmi ses dix intentions, ou répond `pending` si les mots entendus sont encore ambigus. Le serveur rattache chaque résultat au fragment qui l’a déclenché. Il accepte l’anticipation sur le dernier fragment pertinent avant les premiers mots transcrits de Jade. En sortie, les propres paroles de Jade permettent de choisir l’intention encore en attente, y compris si elle prend spontanément la parole. La première décision applicable au tour déclenche le geste une seule fois. [Sélection sémantique](../../src/jade_runtime/live_expression.py) · [Guide des déclencheurs vocaux](https://developers.openai.com/api/docs/guides/decisions-voice)

Si l’intention reste en attente 700 ms après le premier fragment de sortie, le serveur sollicite le sélecteur Responses existant sur un contexte court. Une décision native arrivée entre-temps évite cette requête ou annule sa prise en compte si le calcul a déjà commencé. Si le fournisseur refuse explicitement le droit `api.decisions.write` ou indique que `session.triggers` est indisponible lors de la création, le serveur réessaie l’ouverture une fois sans les déclencheurs et conserve le sélecteur Responses. Un échec de création au résultat incertain exclut ce deuxième essai. Le décompte fournisseur des décisions natives et l’usage des requêtes Responses de secours sont distincts. Le délai de 700 ms règle le départ du secours. La latence et le coût sur un compte réel restent à mesurer. [Ouverture de session](../../src/jade_runtime/live_sessions.py) · [Adaptateur Responses](../../src/jade_runtime/responses_chat.py)

Le dialogue délégué transmet directement l’intention déjà choisie dans `Reply.intent`. Si Jade a prononcé un acquittement avant le résultat, celui-ci constitue une nouvelle réplique visuelle. Pour chaque réplique, en conversation comme en démonstration, le lecteur r21 tire une seule fois A ou B parmi les deux gestes de l’intention. Chaque tirage est indépendant du précédent. La recette peut également sélectionner explicitement une lettre. [Lecteur du modèle](../../src/jade_runtime/mobile_web/avatar.js)

En Surprise, les deux variantes gardent la réduction des iris atteinte au pic pendant toute la réplique. A garde les oreilles dressées et l’arrondi vertical à l’ouverture. Un O autonome peut jouer une fois avant le premier son. B garde les oreilles légèrement abaissées et resserre l’ouverture sur les sons faibles. L’audio commande les voyelles et la bouche se referme dans les pauses. [Détails du visage](../../src/jade_runtime/mobile_web/r21-face-details.js)

Les vingt gestes du modèle debout passent à une pose de parole propre à chaque lettre. Cette pose reste active même après la fin du clip Cubism. Le clignement, le suivi de tête et la respiration continuent pendant la tenue. En mode classique, la sortie suit la fin de lecture des échantillons audio. En GPT-Live, le fournisseur ne signale pas la dernière syllabe d’une réplique. Le lecteur garde donc la pose pendant trois secondes de silence continu, seuil également utilisé pour distinguer deux répliques côté serveur. Une reprise vocale pendant ce délai prolonge la même pose. Après la fin, le visage tient encore 600 ms, puis se relâche en 220 ms. [Lecteur r21](../../src/jade_runtime/mobile_web/avatar.js) · [Client mobile](../../src/jade_runtime/mobile_web/app.js)

Le mobile joue la piste WebRTC dès son arrivée. La décision du tour pilote le visage en parallèle. Si le premier mot est déjà audible quand le clip est prêt, le geste démarre sur la pose actuelle pendant la réplique. La bouche suit le son effectivement diffusé. Un changement de geste, un chargement lent ou un échec visuel laisse la sortie audio jouer jusqu’au bout. Une interruption annule le geste en attente. [Client Live](../../src/jade_runtime/mobile_web/live-client.js) · [Lecteur r21](../../src/jade_runtime/mobile_web/avatar.js)

À la fermeture normale, le canal de contrôle peut se terminer avant les derniers paquets audio. Le lecteur garde sa sortie le temps de jouer la finale. Le serveur ignore une notification de lecture tardive pour la session terminée de ce même client et confirme la fermeture à un heartbeat déjà parti. L’arrêt manuel reste immédiat. En recette locale sur deux connexions WebRTC Chromium avec le codec Opus, un son final de 230 ms a été mesuré en entier sur la sortie audio après le signal de fin. Le choix visuel pouvait arriver après le son. Cette mesure est un essai technique avec signal synthétique.

**Repères du rendu graphique du 2 décembre.** Dans Chromium en émulation mobile avec le moteur Cubism, les 18 variantes ont chacune confirmé une pose avant l’articulation simulée. À 30 images/s sur ce banc, la confirmation est arrivée après environ 133 ms pour 16 variantes et 267 ms pour les deux pilotes. Ces durées mesurent la préparation graphique après déclenchement. Le propriétaire a confirmé le déclenchement sur téléphone et signalé une attente vocale excessive et des fins de phrase coupées sur la version qui mettait le son en mémoire. Le propriétaire a validé le clin d’Enjouée A et demandé d’accentuer l’oreille. Il juge encore cette ouverture et le refus de Colère B en conversation sur son téléphone. [Passation et points à observer](../operations/handoffs/2026-11-27-codex-triggers-18.md#ordre-de-réalisation-et-responsables)

## Profils vocaux

Le profil de style est facultatif. Le catalogue utilise `brise` par défaut. L’identifiant d’Aube n’a pas été confirmé dans l’API lors du prototype. Le script `scripts/live_voice_preview.py` reste un outil de préparation hors ligne.

**Demande complémentaire du 27/11 :** [Discord Live automatique](DISCORD_LIVE.md) est développé, avec la constante unique `DISCORD_ENABLED` dans `src/jade_runtime/discord_config.py`. `True` active Discord avec sélection Live/classique selon le total mensuel toutes API, à 50 EUR si couverture complète et fraîche ou 40 EUR pour les relevés estimés ; `False` désactive tout Discord. L'ancien `JADE_DISCORD_LIVE_ENABLED` n'est plus utilisé. Le mobile n'a aucun budget propre ; ses préférences et sessions ne sont jamais pilotées par cette règle. Sa consommation contribue seulement au total utilisé pour la décision Discord. DEV-052 est transférée en REC-051 pour la recette réelle.

## Contrats officiels vérifiés pour l'implémentation

- [Connexion Live WebRTC](https://developers.openai.com/api/docs/guides/voice-webrtc)
- [Contrôle serveur et sideband](https://developers.openai.com/api/docs/guides/voice-server-controls)
- [Conversations, veille et usage](https://developers.openai.com/api/docs/guides/live-conversations)
- [Délégations Live](https://developers.openai.com/api/docs/guides/live-delegation)
- [GPT-Live-1.1](https://developers.openai.com/api/docs/models/gpt-live-1.1)
- [Voix personnalisées](https://developers.openai.com/api/docs/guides/custom-voices)
