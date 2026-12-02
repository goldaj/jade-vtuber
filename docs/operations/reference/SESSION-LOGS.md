# Journalisation de diagnostic par session de Jade

## Emplacement et cycle de vie

Au lancement de Jade depuis PyCharm ou le terminal, elle crée automatiquement un fichier unique dans :

    <racine-du-projet>/logs/sessions/jade_YYYY-MM-DD_HH-MM-SS_microsecondes+fuseau_pid-XXXX.log

Chaque redémarrage du processus Python crée un nouveau fichier, sans modifier les précédents. Le chemin exact s'affiche au démarrage dans la console de PyCharm (événement session_started). Le répertoire est ignoré par Git via la règle existante logs/*.

Les anciens fichiers restent disponibles pour diagnostic. Ils ne sont ni supprimés ni tronqués au redémarrage. Les traces complètes pouvant être volumineuses, surveiller occasionnellement la taille du dossier.

## Journal dédié des recherches Internet

Quand le web est activé, Jade crée séparément un fichier `.jsonl` par démarrage dans `D:/Jade/private/jade-web-search/` (ou `JADE_WEB_LOG_DIR`). Le nom est `jade-web-search_YYYY-MM-DD_HH-MM-SS_microsecondes+fuseau_pid-XXXX.jsonl`. Le fichier existe même sans recherche et son chemin est annoncé par `web_search_journal_started`. Requêtes, motifs, résultats et URL restent dans ce fichier de session. Les journaux précédents et l'ancien fichier unique ne sont pas supprimés. Le dossier est privé et n'est pas purgé automatiquement.

## Console et journal détaillé

**Console IDE (en direct, locale et confidentielle)** :
- démarrage du processus et configuration non secrète ;
- input_selected : numéro de tour, plateforme (discord, discord_voice, twitch, mobile, microphone, local_http, console), médium (text/voice), auteur, canal, identifiant de message et texte intégral sélectionné, transcriptions comprises. Aucun masquage fondé sur le caractère privé du canal ;
- discord_transport_input : message Discord observé par le connecteur avant sa décision de participation, avec auteur et canal, y compris les MP ;
- llm_raw : texte brut intégral fourni au dialogue, avant suppression des balises d'intention, y compris les fragments reçus en cas d'interruption ;
- openai_raw_response : corps décodé de la réponse Responses (sorties, appels d'outils, statuts et usage exposés par le SDK), avant validation y compris les réponses incomplètes ; les champs secrets, audio et contenu chiffré sont masqués ;
- reply_planned : destinations, médias, intention et texte final prévu, y compris les réponses locales sans appel LLM ;
- live_diagnostics_started : confirmation du démarrage des diagnostics pour une session Live (mobile/Discord et identifiant de corrélation local) ;
- live_transcript_delta : progression du texte utilisateur et assistant pendant la session, avant parsing des intentions. `mode=append` ajoute le nouveau texte disponible, `mode=replace` remplace la vue progressive du locuteur courant si le masquage a changé. Un mot incomplet peut rester en attente d'une frontière afin de ne pas publier un secret fragmenté ;
- `live_intent_selected` consigne le choix effectivement envoyé au lecteur. Pour retrouver sa réplique mobile, suivre `turn_id` et lire `intent_origin`. La valeur `live_decisions_input` désigne une anticipation à partir des mots de l’interlocuteur, `live_decisions_output` un choix fait sur les paroles de Jade, et `mobile_llm` le sélecteur Responses de secours. La valeur `delegated_reply` indique que le dialogue délégué a fourni sa propre intention. Les anciennes provenances `native_tag` et `native_classifier` désignent respectivement une balise explicite et l’estimation du parcours historique. Le lecteur mobile tire normalement la lettre A/B. Un événement de sélection permet de diagnostiquer la décision serveur. Le rendu de cette lettre et le son se vérifient sur l’appareil.
- `live_intent_unavailable` signale un tour où le sélecteur de secours a échoué. Le journal conserve son identifiant et la voix continue. Une décision native `pending` laisse le choix ouvert. Si un résultat natif arrive plus tard pendant le même tour, on peut donc voir `live_intent_selected` après `live_intent_unavailable`. La réponse décodée du secours Responses, lorsqu’elle existe, figure dans `openai_raw_response` avec l’opération `responses.live_expression`.
- live_transcript_raw : texte natif avant suppression des balises d'intention, reconstitué au changement de locuteur puis intégralement à la clôture (phase session_closed, référence finale ; peut reprendre des textes précédemment affichés). La journalisation locale est indépendante de l'inscription et de la conservation dans la mémoire de Jade ; elle trace les transcriptions effectivement reçues, sans modifier les règles d'admission ou de capture vocale. Les fragments sont regroupés sans prétendre identifier des tours définitifs du fournisseur ;
- delivery_outcome : transfert réussi vers le connecteur ou échec ; ce n'est pas la confirmation qu'un destinataire a entendu ou lu ;
- turn_outcome, avertissements, erreurs et tracebacks Python complets ;
- llm_output_limit_reached : dépassement du plafond de tokens Responses, avec `configured_cap`, `output_tokens` et `reasoning_tokens` lorsque disponibles, sans contenu de réponse ;
- `runtime_configuration` inclut désormais `max_completion_tokens`, plafond effectif chargé depuis la configuration privée ou la valeur par défaut ;
- rec029_mobile_pcm_progress : transport `websocket` ou `http_ndjson`, `first_pcm_sent_ms` (premier PCM envoyé avec succès par le serveur), `tts_completed_ms`, `pcm_sent_before_tts_complete`, `transfer_completed` et `verdict`, sans texte ni audio ;
- rec006_pcm_progress : à chaque tentative de lecture PCM Discord, `first_pcm_ms` (première trame non silencieuse consommée par le lecteur), `tts_completed_ms` (réponse TTS validée), `pcm_before_tts_complete` (booléen ou null), `playback_completed` et `verdict`.

**Fichier de session (détaillé, local)** :
- toutes les traces précédentes, horodatées ;
- contenu des messages entrants et transcriptions effectivement reçues, y compris les canaux privés et les sessions Live sans mémoire active ;
- discord_transport_input et discord_policy_decision : messages Discord reçus, y compris ceux non retenus pour une réponse ;
- requêtes OpenAI avec modèle et activation des outils, réponses brutes et intentions avant/après parsing ;
- llm_raw et llm_parsed ; fragments partiels disponibles lors d'une erreur de streaming, appels et résultats d'outils de mémoire ;
- destinations textuelles ou vocales prévues, résultats de transfert ;
- transactions sqlite_commit et sqlite_rollback : table, opération et nombre total de lignes modifiées, sans SQL développé ni paramètres ;
- opérations de mémorisation (memory_write, memory_batch_write, conversation_saved) ;
- WARNING, ERROR, exceptions et avertissements des bibliothèques.

Les événements structurés sont des objets JSON sur une ligne, précédés de l'horodatage et du niveau de log. Filtrer par turn permet de reconstituer un échange.

## Dépannage d'un échec conversationnel

1. Relancer Jade après git pull origin develop.
2. Lire session_started pour identifier le nouveau fichier.
3. Reproduire un seul échec depuis le canal concerné.
4. Repérer input_selected dans la console et noter le numéro de tour.
5. Chercher ce tour dans le fichier, puis inspecter memory_start, memory_end, llm_request, openai_request, openai_response ou l'exception complète.
6. Différencier reply_planned (réponse prévue), handoff_completed (connecteur appelé sans erreur) et confirmation de réception réelle, que seul le service distant peut garantir.

Si !jade-memoire etat fonctionne mais qu'un message normal échoue, regarder en priorité l'appel chat.complete_with_tools ou chat.stream_with_tools.

## Confidentialité et décision propriétaire du 02/12/2026

Aucun filtrage des échanges selon leur caractère public/privé, ni selon leur conservation en mémoire, dans les journaux locaux de diagnostic. Les règles de capture, d'admission, de mémoire et de destination des réponses restent inchangées. Ce choix ne donne aucun droit de consulter les journaux à un interlocuteur de Jade ; leur accès reste réservé au propriétaire. Seuls les secrets techniques reconnaissables sont masqués dans les textes.

La console IDE, sa copie dans les journaux du lanceur PyCharm et les logs détaillés contiennent intentionnellement des paroles et échanges privés. **Ils doivent rester sur une machine privée et ne pas être publiés ni partagés tels quels.** Les clés OpenAI au format sk-..., les jetons GitHub connus, les en-têtes Bearer et quelques secrets courants sont masqués par une protection best effort, qui n'est pas un anonymiseur exhaustif.

Les opérations SQLite sont tracées **sans la requête SQL avec ses paramètres** pour éviter de dupliquer les secrets de la base. Les textes de conversation et résumés de souvenirs présents dans le journal détaillé restent potentiellement sensibles. Vérifier les extraits avant tout partage.

Aucune capture audio WAV/PCM brute n'est écrite dans ces journaux ; seules les transcriptions textuelles disponibles le sont.

## Limites

- Les logs naissent au démarrage de la nouvelle version du code. Ils ne peuvent expliquer les sessions précédentes.
- Une interruption brutale du système peut empêcher l'écriture des dernières lignes.
- handoff_completed ne vaut pas accusé de lecture ni lecture audio confirmée.
- La console JavaScript du navigateur mobile affiche `jade.mobile.audio` avec l'événement `rec029_mobile_pcm_client` (premier PCM reçu, première lecture WebAudio **programmée**, fin du flux, recouvrement prévu). Ce ne sont pas des preuves d'audition au casque/haut-parleur et les horloges navigateur/serveur sont indépendantes. Le signal `done` du transport peut arriver plus tard que la fin effective du fournisseur TTS. En cas de `max_output_tokens`, Jade répond brièvement avec le TTS existant et sans second LLM.
- `rec006_pcm_progress` utilise le temps monotone depuis le lancement du lecteur PCM Discord, **pas** depuis le début de la question. `progressive_confirmed` signifie que le lecteur a consommé une première trame sonore avant la fin du TTS validé, et que la lecture s'est terminée normalement ; ce n'est pas une preuve que le destinataire Discord l'a entendue. `no_overlap_observed` ne prouve pas à lui seul une panne du streaming, et `inconclusive` signale une mesure manquante (erreur, interruption, autre adaptateur TTS). Les durées sont en millisecondes. Ce diagnostic n'ajoute aucun appel API.
- Les écritures couvertes sont celles de MemoryStore et des réservations de CostGuard. Les autres connexions SQLite ajoutées ultérieurement devront être instrumentées à leur tour.
- Les exceptions TTS/STT/réseau remontées sont journalisées. Les en-têtes HTTP, requêtes réseau complètes, audio brut, contenu chiffré et raisonnement non exposé par le fournisseur ne sont pas enregistrés. Les transcriptions Live ne sont pas des réponses HTTP brutes et ne prouvent pas l'écoute. Les entrées rejetées par l'arbitrage classique ne sont pas ajoutées au journal conversationnel.
