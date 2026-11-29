# Reprise des refontes : Stream multicanal — PR #60

Base `bb2f480` : les trois workflows sont verts, dont reconstruction Linux/Windows et exports isolés. Décision propriétaire du 29/11 : adopter le mode Stream proposé, modifier l'ordre des travaux et démarrer. [Plan canonique](../../backlog/PLAN-STREAM-MULTICANAL.md).

DEV-086 engagé : enveloppe d'interaction versionnée, rattachement au Work réel, choix conversation, réservation et métriques sans changement du routage ni de la mémoire. Tests ajoutés : provenance/identité, temps UTC et inconnu, audience prudente, séparation de clés, immutabilité, ordre de file et admission classique. CI sur le nouveau HEAD à constater.

DEV-087 à 090 restent à faire. Les 7 idées anciennes transférées ont été retirées des lignes actives du catalogue. Pas de changement de main/develop, de configuration privée, de politique financière, d'activation réelle Twitch/OBS, ni de validation Codex. L'architecture cible Stream suppose un vocal serveur explicitement lié, pas un appel Discord privé natif non vérifié. Les tests ne seront déclarés réussis qu'après observation.

## Second incrément

[CI économique du premier commit](https://github.com/goldaj/jade-vtuber/actions/runs/46298153658) : 1080 tests, 14 ignorés, un échec de cohérence backlog. Les cinq tests d'interaction sont passés. La ligne vide avant DEV-086 a été retirée pour que le validateur et Markdown lisent les cinq cartes dans la même table. ReplyEvent v1 raccordé à la préparation de la réponse classique : corrélation du tour, payload par référence, destinations prévues immuables, calcul unique et aucune preuve de livraison inférée. Nouveau test ; CI du nouveau HEAD à constater. Les événements natifs audio/Live et preuves typées restent ouverts.

## Troisième incrément

[CI économique 93db912](https://github.com/goldaj/jade-vtuber/actions/runs/46298405200) réussie. DEV-086 : enveloppes de preuve, résultat privé et événement Live natif maintenant raccordées. Les identifiants, temps, permissions et fingerprints existants sont préservés, pas de nouveau stockage. Nouveau HEAD à contrôler. Étape suivante : routeur centralisé DEV-087 sur les parcours réellement disponibles, puis DEV-088/089/090 ; conserver l'extension médias et mesures DEV-086 comme travail restant lié à la perception. Ne pas clôturer DEV-086 sur CI seule. Autorisation explicite du propriétaire de continuer le plan 10/10 à 7/10, pas de validation Codex intermédiaire ni activation matérielle. Chaque lot doit actualiser cette passation et le journal ; en cas d'interruption repartir du HEAD de PR #60, examiner la CI et le premier delta non livré du plan, jamais de fusion automatique.

## DEV-087 — premier incrément routeur

[CI économique c2eca88](https://github.com/goldaj/jade-vtuber/actions/runs/46298980783) réussie. OutputRouter et OutputPlan raccordés au vrai runtime/main, plan corrélé, pas de TTS pour écrit, pas de secondaire implicite console en production, pas de diffusion de contenu privé vers avatar/console hors origine locale. Les documents du vocal vérifient la session native. Tests ajoutés ; vérifier le HEAD et ses trois CI. Étape suivante DEV-088 : registre local d'association et garde de génération/révocation ; DEV-089 : raccordement Config + admission + contexte + lecture unique ; DEV-090 : intégration native Live après étude du contrat. Les extensions multimodales/mesures DEV-086 restent ouvertes pour les lots 9/10 du plan. Pas d'activation réelle, pas de validation Codex, pas de fusion.

## Contrôles et corrections

[CI économique routeur 4b98fc8](https://github.com/goldaj/jade-vtuber/actions/runs/46299499522) : 1088 tests, 14 ignorés, un échec sur l'ancienne attente d'avatar PC pour un MP Discord. Le test vérifie désormais l'absence de cet effet pour MP, et toujours la tolérance de la panne renderer pour Twitch. [Reconstruction c2eca88](https://github.com/goldaj/jade-vtuber/actions/runs/46298980784) : Linux et les deux exports réussis, job Windows échoué sur usage.sqlite3 encore ouvert. Le manager Live attend les workers SQLite réellement en vol lors de l'arrêt (timeout passif préservé, borne), test déterministe de cancellation et fermeture ajouté. Contrôler le nouveau HEAD. Suite DEV-088 puis DEV-089/090 ; aucune validation matérielle ou Codex.

## Décision avatar Discord

Décision propriétaire : aucune animation de l'avatar PC (intentions, lèvres, lecture audio, hotkeys) pour Discord écrit ou vocal hors mode Stream/Live de diffusion, indépendamment du moteur GPT Live. En mode Stream autorisé, réactiver ces effets pour Discord ; ne pas modifier la réponse audio/texte ni les autres canaux. Le raccordement ON doit suivre la session autorisée, jamais la seule disponibilité du fournisseur. OFF raccordé ; ON à intégrer avec DEV-089/090. Vérifier également les tests VTS historiques qui attendaient une animation Discord hors Stream.

## Précision propriétaire : streaming Twitch, pas GPT Live

[CI économique b87c9f0](https://github.com/goldaj/jade-vtuber/actions/runs/46299891661) : 1090 tests, 14 ignorés, deux erreurs sur l'ancien contrat hotkey Discord hors Stream. Tests adaptés à la nouvelle règle OFF ; le test unitaire indépendant du callback de première phrase reste. Fuite OBS sur la parole anticipée corrigée dans la composition stricte ; MP exclu même ON. Pas de changement du comportement vocal. Le contrôle ON de la politique est testé isolément, mais l'activation réelle doit suivre une session Twitch/Discord liée, pas un booléen fournisseur. Suite : DEV-088 (association/révocation), DEV-089 (activation privée, contexte et audio, avatar lié), DEV-090 (Live), puis reste du plan. Pas de recette physique ni fusion.

## DEV-088 — association et réservation

[CI économique b5cde6d](https://github.com/goldaj/jade-vtuber/actions/runs/46300164030) : 1092 tests, 14 ignorés, 1 erreur de fixture (TemporaryDirectory), corrigée sans suppression d'assertion. Registre StreamSessions, liaison explicite, marquage interne des messages, réservation/clé partagées Twitch-vocal, protection des opérations natives et annulation des travaux liés raccordés au Runtime. Tests synthétiques ajoutés. Le mode Stream réel reste OFF ; aucune UI ni destination nouvelle n'est activée avant DEV-089. Suite : vérifier CI HEAD, puis contrôle privé Config, vérification du propriétaire Discord lié et du transport exact, exclusivité de la voix Stream, présentation conditionnelle, capture et transition sans Native Live concurrent ; ensuite DEV-090 et autres lots du plan. Pas de recette physique ni fusion.

## DEV-089 — sortie exclusive

CI du HEAD `037e923` : économique, quatre jobs de reconstruction Linux/Windows et secrets réussis. DEV-089 — premier incrément : OutputRouter exige la liaison du Work pour une origine marquée. Les deux entrées principales ont une sortie Discord exclusive, sans réécriture du locuteur Twitch, ni IRC/ffplay. SpeechOutput réalise une synthèse WAV unique, revalide pendant synthèse et lecture, annule sur révocation et confirme uniquement la lecture du transport. Intention/hotkey et observateur de lecture par tour autorisés pour la session liée. Historique RAM des réponses vocales Stream confirmé après livraison. Discord écrit lié conserve sa réponse texte. Pas encore d'activation Config ni de neutralisation Live ; ne pas activer Stream avant le prochain incrément. PCM progressif et sous-titres Stream restent à évaluer. Tests synthétiques ajoutés, CI du nouveau HEAD à constater.
Suite immédiate : construire le contrôleur privé d'activation, vérifier propriétaire lié et connexion exacte, empêcher admission Live et des tiers avant STT, exposer Config ON/OFF et état suspendu ; vérifier CI avant toute déclaration de réussite.

## DEV-089 — contrôle privé

DEV-089 — commande Config privée /api/stream : OFF par défaut, activée uniquement avec connecteur Twitch et vocal exact, compte Discord lié au propriétaire et présence d'un seul humain dans le vocal. Aucun ID client ni commande LLM. Association invalidée de manière persistante en RAM à la perte de génération/connexion/identité ou changement de participants ; OFF puis ON obligatoire. Capture classique limitée au propriétaire dans le Stream, préfiltrage Discord écrit, refus du Live pendant transition et association (y compris suspendue), clôture native préalable sans modifier le budget ni préférence. La mémoire et les autres canaux gardent leurs règles. Tests du contrôleur et authentification HTTP ajoutés. Limites : routeur WAV, pas de PCM progressif Stream ni recette Twitch/OBS réelle, contrôle UI à tester. DEV-090 reste à examiner. Aucun appel payant et aucune fusion.
Prochaines vérifications : CI du HEAD, cas de transition et capture native Live déjà programmée, preuve de rendu/arrêt et audit d'absence de fuite. Ensuite DEV-090 : examiner le contrat fournisseur pour entrée texte Twitch attribuée et une seule sortie ; ne jamais déployer un Live non prouvé.


## DEV-089/090 — transition et limite de capacité Live

DEV-089 : les trames Discord conservent désormais l'époque de routage observée avant la sélection du moteur et ne peuvent pas être réinterprétées après une bascule complète ; garde avant et pendant l'admission classique, capture native Live et reprise classique d'une délégation groupe après fermeture. Quatre tests de concurrence synthétiques ajoutés (dont fermeture native sans modifier la préférence). CI du nouveau HEAD à constater ; aucun essai réel.

DEV-090 : étude du contrat GPT-Live primaire (29/11/2026) : [WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets), [sessions](https://developers.openai.com/api/docs/guides/live-conversations), [délégation](https://developers.openai.com/api/docs/guides/live-delegation). Les événements d'ajout de consignes, contexte factuel et commentaire ne constituent pas une entrée conversationnelle écrite attribuée au spectateur ; le démarrage/continuation Responses concerne le backend délégué, non un tour vocal attribué. Aucun mécanisme direct suffisamment prouvé de tour Twitch typé, distinct du locuteur Discord, avec fin de réponse observable. Ne pas utiliser une instruction injectée, synthétiser artificiellement le message en audio, ni ouvrir une deuxième session. Décision conservatrice conforme au plan : Stream reste classique tant que l'association existe (même suspendue), avec fermeture préalable de Live, indication Config et préférence/budget Discord inchangés ; pas de repli pendant un tour. DEV-090 reste ouverte pour la preuve de capacité d'un futur adaptateur, pas d'activation Live Stream ni de clôture fictive.
Suite immédiate : vérifier les trois CI du HEAD puis évaluer PCM progressif lié, sous-titres et preuves de rendu/révocation pour DEV-089 ; ne pas bloquer les autres lots sur une capacité Live non démontrée. Poursuivre les lots 6 à 10 dans l'ordre du plan. Pas de fusion ni validation Codex intermédiaire.


## DEV-089 — lecture PCM liée

DEV-089 : la sortie liée réutilise le lecteur PCM progressif si le fournisseur et le transport le permettent ; sinon choix WAV avant le début de la synthèse. Une seule synthèse, aucune reprise WAV après erreur du PCM. Le contexte de tour est propagé des observations du lecteur Discord au callback d'avatar sur la boucle ; les niveaux tardifs sont ignorés après la fin. L'écriture OBS ne concerne que les réponses Twitch effectivement liées, jamais le texte vocal Discord ou privé ; nettoyage même en cas d'annulation. Trois tests synthétiques ajoutés (PCM exclusif, révocation sans replay, sous-titres). Pas de mesure matérielle, ni appel payant. CI économique et secrets de 01d88d8 réussies ; reconstruction de ce checkpoint encore à constater.
Contrôler les workflows du nouveau HEAD et les observations de trames réelles par doubles ; compléter test du callback inter-thread si nécessaire. Suite : revue de la parité DEV-089 (mode Config, arrêt/révocation), puis lots 6 à 10. DEV-090 reste ouverte pour la capacité fournisseur non prouvée.


## DEV-089 — preuve et contexte du lecteur

DEV-089 : déplacer la preuve de lecture après fermeture PCM/libération du gate et nouvelle vérification de l'association. Test de révocation pendant la libération ; test lecteur Discord sur vrai thread d'exécuteur, contexte de tour conservé et observateur par tour (le double précédent lisait sur la boucle). CI HEAD à constater ; aucun test matériel. Suite : lot 6 du plan, modularité résiduelle ARC-14/15/16 et DEV-082, puis supervision et missions ; ne pas fermer les DEV tant que leurs critères résiduels restent ouverts.


## Lot 6 — premier incrément de modularité résiduelle

DEV-082 / lot 6 (ARC-14/15/16 résiduels) : isolation du démarrage renderer natif ou injecté. ProviderScope refuse une même instance sous deux autorités de fermeture incompatibles et interdit l'alias d'un module à libération indépendante. Un renderer indisponible (OSError/RuntimeError) est libéré avant dialogue, sans fallback vers un autre renderer, sans changer les canaux, sans afficher le détail de panne ; un contrat invalide reste refusé. Tests de double propriété, libération exclusive et continuité de conversation avec renderer natif/injecté défaillant. Pas de hot-swap, ni migration, ni validation matérielle. CI du HEAD à constater ; ARC-14/15/16 restent ouverts.

Suite : contrôler les trois workflows du HEAD, puis poursuivre les frontières de composants et la négociation des capacités sans changement de fournisseur automatique. Lots 7 à 10 encore ouverts. Les trois workflows du checkpoint df6e20c sont verts ; CI économique et secrets de 08d0416 verts, reconstruction en cours au dernier constat. Aucun appel payant, fusion ou validation Codex intermédiaire.

## Lot 6 — correction du contrat de test renderer

CI économique de `2ce5127` : [1116 tests, 14 ignorés, un échec](https://github.com/goldaj/jade-vtuber/actions/runs/46303434257) sur l'ancienne attente d'une OSError fatale pour un renderer optionnel. Le nouveau test de continuité avec renderer natif/injecté en panne conserve les vérifications de libération unique, de dialogue effectif et d'absence de fallback. L'ancien scénario est remplacé par le contrôle distinct d'un contrat invalide : refus avant dialogue, nettoyage du renderer et du chat, aucune substitution implicite. CI du nouveau HEAD à constater ; ne pas assimiler cette correction à une recette réelle.

Suite : poursuivre négociation de capacités et cycle de vie des modules ; lots 7 à 10 ouverts. Pas de validation Codex ni de fusion.

## Lot 6 — négociation PCM

DEV-082 / ARC-16 : négociation locale de la capacité PCM d'un fournisseur explicitement injecté. Le chemin classique, la parole anticipée et la session Stream utilisent le même contrôle booléen strict et méthode callable. SpeechPair refuse aussi directement un PCM non déclaré ; OpenAIServices expose la capacité réelle de son modèle sans appel réseau. Les chemins natifs/historiques restent compatibles. Si PCM indisponible, sélection WAV avant demande ; aucun rejeu après échec ni changement de fournisseur. Tests synthétiques de refus et d'activation, de synthèse WAV unique en Discord classique et Stream, et d'absence de ffplay. CI du HEAD à constater ; aucun test matériel ni appel facturé.

Suite : supervision et contrats transverses du lot 7, puis missions, perception et mémoire structurée ; ARC-14/15/16 restent ouvertes pour les périmètres non livrés (pas de hot-swap ni fallback automatique).

## Lot 7 — supervision transversale

Lot 7 / DEV-038/069 et ARC-17 : lecture privée à la demande runtime_health, raccordée au Runtime. Fenêtre locale bornée par groupe, concurrence, mesures observées, tokens déclarés ; projection limitée aux plateformes et phases connues, aucun identifiant, contenu, lecture de logs, appel réseau ni estimation d'audition/coût. Les groupes Live natifs ne sont pas assimilés aux tours classiques. Refus avant consultation pour les identités non autorisées ; revalidation après lecture. La redaction des commandes de confirmation d'action et des formulations explicites de code est étendue aux journaux détaillés et autonomes (best-effort, ne remplace pas la confidentialité du journal ni une politique de conservation). Tests synthétiques ajoutés. CI HEAD à constater ; aucun effet, appel payant ou validation matérielle.

CI économique et secrets de 03d6927 réussis ; reconstruction encore en cours au dernier constat. Suite : compléter les contrats de preuve sans inférer de réception, puis lot 8 missions/automatismes. Lots 9 et 10 ouverts. Pas de validation Codex intermédiaire ni fusion.


### Reprise lot 8 — routines manuelles

DEV-073 : premier incrément exécutable limité aux étapes du plan diagnostic local, sans effets externes. Prévisualisation, brouillon SQLite, version, activation par le même canal propriétaire, pause, lancement manuel, empreinte du catalogue et rejet des résultats tardifs. Deux tests de cycle de vie. Pas encore de calendrier/événements, de DSL général ni de budget d'effets. Correction du seul échec de CI de 4453e16 : format historique de masquage des confirmations mémoire. CI du nouveau commit à contrôler avant clôture. Lots suivants : perception multimodale et mémoire structurée ; revue Codex après développement, aucune fusion.


### Reprise lot 9 — première perception privée

DEV-033/034 : contrat VisionBackend local explicite et route mobile privée /api/perception/image, PNG RGB(A) non entrelacé 1 Mo / 4 Mpx, validation des chunks et des lignes, retrait des métadonnées, réponse HTTP privée bornée via submit_operation. Aucun modèle réel sélectionné, aucune conservation ni exposition à la mémoire ou autres canaux, aucune réaction automatique. DEV-035 reste à engager (question/réponse dans le vrai dialogue, plusieurs images, UI). Tests hors ligne, CI à contrôler. Lot 8 CI économique et secrets verts sur aae2c4b ; reconstruction à vérifier. Suite : mémoire structurée, puis reste des lots 8/9 et revue Codex. Pas de fusion.


### Reprise lot 10 — audit mémoire NRM-07

Premier résultat concret : optimisation du contrôle d'existence N1 via clé primaire, benchmark SQLite synthétique 100 000 lignes / 8 références / 25 répétitions : SCAN 8,4561 ms médian → SEARCH INTEGER PRIMARY KEY 0,0068 ms médian. Aucun gain global revendiqué, aucun changement de rétention, d'accès ou de schéma. Test hors ligne ajouté, CI à contrôler. Lot 9 c6034f6 CI économique et secrets verts ; reconstruction en cours au dernier relevé. Correction du cycle de fin d'opération visuelle. Restent audit plus large, NRM-08/11/13, calendrier/événements routines, intégration complète dialogue visuel et UI, résidu modularité/supervision. DEV-090 conditionné à la preuve fournisseur ; recette physique suspendue. Reprendre ici, conserver PR #60 et ne pas fusionner ; revue Codex après les développements.


### Lot 10 — NRM-13 : migration transactionnelle

NRM-13 : rendre la migration SQLite atomique : `BEGIN IMMEDIATE` avant lecture de version, exécution des DDL et triggers par instructions complètes sans commit implicite, puis migrations et version dans la même transaction. Aucun changement de version ou de rétention. Trois tests synthétiques : échec après création des tables et ALTER v8→v9 avec rollback puis reprise, échec de création à neuf, sauvegarde/restauration v8 sur copie puis migration v9 sans modifier l'original. CI à constater ; aucune base personnelle ni validation Codex.

Suite : NRM-08/11 (projection typée et versionnage prudent, sans extraction payante ni fusion de nuances), audit des requêtes restantes, routines et dialogue visuel. Vérifier les trois workflows du HEAD avant de conclure. PR #60 seule, aucune fusion.


### Lot 10 — NRM-08/11 : vue dérivée sans mutation

NRM-08/11 : projection typée v1 des préférences simples et explicites (Jade/Goldaj) sur la page déjà retournée par l'outil de recherche mémorielle volontaire N2/N3. Les sources restent distinctes, regroupement exact du sujet littéral/prédicat/objet, polarités contradictoires signalées `contested`, aucune affirmation de vérité, remplacement, suppression ou résolution d'identité. Le texte et la provenance canoniques restent dans les éléments originaux ; lecture globale inchangée. Aucun stockage dupliqué, aucune migration, aucun appel d'inférence, aucun changement de rappel automatique. Quatre tests ajoutés (dont recherche SQLite et effacement). Portée explicitement limitée à la page courante ; pas de garantie d'exhaustivité, de versionnage durable, de rapprochement sémantique ou de gain de latence. CI à constater.

CI économique et secrets de b6952b6 réussies, reconstruction encore en cours au constat. Suite : mesurer cette projection sur corpus plus large et enrichir les contrats seulement si utile ; index/requêtes NRM-07, calendrier/événements routines, dialogue visuel et UI demeurent ouverts. Ne pas traiter les candidats comme des faits certains. Aucun appel payant, recette réelle ni fusion.


### Lot 8 — DEV-073 : calendrier unique

DEV-073 : déclencheur calendaire unique optionnel, UTC normalisé depuis une date ISO 8601 avec fuseau ; les commandes existantes restent manuelles sans date. Brouillon et confirmation de version par même identité/canal propriétaire ; date à 5 s–365 j de la proposition, vérifiée à l'activation. Réveil du worker sur la prochaine échéance, admission transactionnelle et idempotente via le même garde de plans gratuits, priorité au dialogue préservée, aucun chevauchement avec une mission active du même plan, statut visible dans la liste. Pas de rattrapage des échéances passées au démarrage ni de rejeu automatique ; retard en ligne >60 s, capacité pleine ou chevauchement = occurrence manquée/écartée ; pause, révocation, empreinte du plan et limites de mission conservées. Quatre tests synthétiques ajoutés ; CI à constater. Récurrence, déclencheurs événementiels, UI et effets externes restent ouverts.

Prochaine étape : contrôler CI du HEAD puis déclencheurs événementiels bornés et intégration visuelle DEV-035. Pas de validation Codex intermédiaire ni fusion.


### Lot perception — DEV-033/034/035 : interface PNG PWA

DEV-033/034/035 : PWA, bouton PNG dans le compositeur, sélection/annulation explicites, taille maximale 1 000 000 octets, question obligatoire. POST privé authentifié vers /api/perception/image (même session opaque), après arrêt Live, une observation texte rendue sans HTML, TTS, avatar ni réessai classique. Sélection en RAM, aucun nom envoyé, remise à zéro lors de l'envoi/annulation/changement d'authentification ; abandon et rejet des résultats tardifs par génération/AbortController. Tests Node du client réel avec doubles (taille, retrait, payload, refus fournisseur sans fallback et réponse tardive). Adaptateur local optionnel toujours sans fournisseur concret sélectionné ; pas d'historique multimodal, plusieurs images, autre canal ou recette physique. CI à constater.

CI économique et secrets réussies sur b6952b6, b1e66ef et d7c0b03 ; reconstructions intermédiaires annulées par commits suivants, reconstruction d7c0b03 en cours au dernier constat. Reprendre par contrôle des trois workflows du HEAD, puis calendrier récurrent/événements DEV-073, contexte visuel borné DEV-035, versionnage prudent NRM-08/11 et résidus architecture. Pas de fournisseur payant, base personnelle, validation Codex, fusion ni déploiement.


### Finalisation DEV-086/087 — médias et preuves de livraison

DEV-086/087, preuves DEV-028 : PNG privé validé/nettoyé une seule fois, payload immuable référencé dans InteractionEvent et métriques image distinctes, sans contenu ni métadonnées privées dans les diagnostics. Le transport mobile HTTP JSON/NDJSON et WebSocket et le HTTP local émettent une preuve server_write_completed corrélée au tour après drain effectif, pas un ACK client, une preuve de lecture/audition ni une réussite de TTS. Audio progressif : preuve seulement après flux complet et au moins un fragment WAV/PCM, pas de preuve audio sur erreur/coupure. Aucune preuve si absence de corrélation ; aucune nouvelle écriture mémoire ni API. Tests intégrés ajoutés ; CI à constater. Les preuves de clients natifs Live, STT partiel/final et mesures comparatives restent à couvrir.

Checkpoint précédent 7f30a89 : économique 1136 tests, 14 ignorés, zéro échec ; secrets et quatre jobs Linux/Windows/reconstruction verts. Vérifier la CI du nouveau HEAD avant d'enchaîner. Suite : couverture des transports, benchmark synthétique de la normalisation, modularité résiduelle DEV-082, puis autres lots. Pas de validation Codex intermédiaire ni fusion.


### Finalisation DEV-082 — négociation mobile

DEV-082/ARC-16 : la composition explicite du mobile transmet le mode adaptateur au parcours NDJSON et WebSocket ; comme Discord/Stream, la sélection PCM exige une capacité booléenne True et une méthode callable. Le fournisseur WAV reste celui choisi, aucun second appel après échec PCM. La fermeture WebSocket ferme explicitement le générateur audio, y compris interruption, avant preuve audio. La création facultative du moteur vision local peut échouer avec OSError/RuntimeError sans empêcher les conversations ; un contrat invalide reste refusé, aucun autre moteur n'est sélectionné. Tests de capacité et de composition ajoutés. Pas de hot-swap ni fallback automatique, pas de fournisseur réel ni appel facturé. CI à constater.

Vérifier CI du nouveau HEAD et les résultats de DEV-086/087. Suite : supervision/contrôles, missions/routines, structuration mémoire, contexte visuel ; revue Codex après les développements. Aucun merge.


### Finalisation supervision DEV-038/069

DEV-038/069/072/073 : outil de consultation privée automation_status raccordé au registre RuntimeActions et au moteur réellement démarré. Inventaire paginé des missions et routines, échéances et états réellement persistés ; détails bornés de checkpoints validés par SQLite. Autorité propriétaire vérifiée avant accès, dans la transaction et après résultat, aucune action ni nouvelle exécution, ni code de confirmation, identité brute, token ou fingerprint retourné. Lecture seule : pas de purge, d'admission, de LLM de fond ni d'effet externe. Tests de refus, état queued sans résultat et succeeded avec checkpoint. CI à constater. Les autres résultats de fonctions et actions à effets restent ouverts.

CI économique et secrets de 89bb975 réussies ; reconstruction en cours au constat. Vérifier le HEAD et la parité mobile du précédent commit 800b020. Suite : récurrence/événements, plans utiles de mission, mémoire et perception. Pas de validation Codex intermédiaire ni fusion.


### Finalisation DEV-073 — calendrier récurrent et événement local

DEV-073 : récurrence quotidienne/hebdomadaire UTC explicite (pas de réinterprétation DST), migration additive transactionnelle des tables routines, prochaine échéance calculée sans rattrapage en O(1), dernier état visible et révocation. Déclencheur local diagnostic_reussi : uniquement après checkpoint final d'un diagnostic natif manuel réussi, confirmation privée, même transaction d'admission, limite 5 min et aucun chevauchement ni cascade d'une routine vers elle-même. Pas d'événement arbitraire, de plan payant, d'envoi automatique ou d'agent en veille. Observations privées actualisées, deux tests synthétiques ajoutés. CI à constater ; reste l'extension des plans autorisés, conditions/paramètres généraux et interface.

CI économique et secrets de 800b020 réussies ; reconstruction intermédiaire annulée. Recontrôler 2108011 et nouveau HEAD. Suite : plans utiles DEV-072, index/versionnage mémoire, contexte visuel et abstractions corporelles/vocales. Aucun appel payant, validation Codex intermédiaire ni fusion.


### Finalisation DEV-072 — bilan local

DEV-072 : nouveau plan natif `bilan_local` à lancer explicitement dans le même worker privé : inventaire agrégé N1/N2/N3, dates connues et stock retenu, version SQLite, inventaire Git HEAD autorisé par catégorie et révision ; aucun contenu, chemin privé, identifiant brut, fournisseur, extraction IA ni modification de données. SQL borné par progress_handler et timeout de mission ; Git argv/allowlist existants. Un résultat indisponible est explicitement distingué d'un audit d'intégrité ou d'un test de rappel réussi. Plan gratuit à deux étapes, observable par automation_status ; test sur Git/SQLite synthétiques. CI à constater. Les missions payantes/générales, actions externes et hébergement restent ouverts.

CI économique et secrets de 2108011 réussies ; reconstruction intermédiaire annulée. Recontrôler le calendrier et le HEAD. Suite : mémoire structurée/versionnée, contexte visuel, résidus incarnation et audit global. Les missions payantes ne sont pas activées. Pas de validation Codex intermédiaire ni fusion.


### Finalisation NRM-08/11 — historique indexé

Index de candidats littéraux versionné, lié transactionnellement aux N2/N3 et Core autobiographiques, filtrage par niveau/type/péremption, suppression en cascade et invalidation du texte modifié. Rappel explicite sur même instantané SQLite : historique borné (3 sujets, 4 sources par polarité), contradiction inter-pages non écrasée, couverture limitée aux écritures indexées ; pas de rétro-indexation ni de vérité déclarée. Tests et CI du HEAD à vérifier. Les cinq commits 89bb975, 800b020, 2108011, 5d9c65e et bd5e4cd ont chacun passé secrets et CI économique ; reconstructions intermédiaires annulées ou en cours au constat. Suite : continuité visuelle, incarnation, résidus de contrats et audit global. Aucun merge ni validation Codex intermédiaire.


### Arbitrage propriétaire prioritaire — perception en pause

**Décision propriétaire du 29/11/2026 : suspendre DEV-033/034/035 (réception, lecture/compréhension et réaction aux images).** Fonction désactivée sur la branche identité, code et tests préservés ; aucune poursuite aujourd'hui, ni réactivation automatique. Reprise exclusivement sur nouvelle demande explicite du propriétaire. Ne pas étendre le lot 9, ni traiter sa suspension comme bloquant la validation des autres lots. Les travaux avatar, voix, mémoire, génération de documents et autres canaux ne sont pas suspendus.

[Passation spécifique](2026-11-29-chatgpt-suspension-perception.md). Le lot 9 sort du périmètre des travaux restants de cette session ; ne pas le reprendre par les anciennes consignes ci-dessus. Reprendre par incarnation DEV-078/079 hors perception, contrats/mesures non visuels, mémoire/automatismes selon critères, puis audit et validation distincte. PR #60 sans fusion ni appel payant.


### Arbitrage propriétaire — missions/routines dormantes

**Décision propriétaire du 29/11/2026 : préparer le moteur DEV-072/073 pour une future IA locale, mais suspendre toute utilisation des missions/routines jusqu'à IA locale disponible et autorisation explicite.** Verrou source `MISSIONS_ENABLED=False`, aucun worker, lecture du registre, planification, admission ou démarrage automatique en production ; aucun outil modèle de missions actif. Conserver moteur, données éventuelles, contrats et tests synthétiques ; les rappels DEV-036 et conversations restent indépendants. Les préparatifs hors ligne sont autorisés, pas de déploiement, API, capture ou réactivation. [Passation](2026-11-29-chatgpt-missions-locales-en-pause.md).

Développer uniquement les fondations génériques hors ligne sur cette branche. Le lot 8 ne doit pas démarrer en usage réel, ni bloquer la recette des autres lots. Le lot 9 perception reste suspendu sans modification.


### Arbitrage propriétaire : report DEV-090

**Décision propriétaire du 29/11/2026 : reporter DEV-090 (compatibilité du mode Stream avec GPT-Live Discord).** Limitations du contrat fournisseur déjà étudiées : aucun tour texte Twitch attribué à sa vraie source avec sortie vocale native Discord unique et fin observable suffisamment prouvé. DEV-090 passe Bloqué et sort du périmètre de réalisation et de validation de la PR #60 ; ni annulation ni Done. Reprise uniquement après capacité démontrée et nouvel arbitrage explicite du propriétaire. Conserver DEV-089 Stream classique, y compris les gardes de transition (fermeture Live avant association, pas de double émission ni fallback implicite), les tests existants et la politique Discord 50/40 EUR ; GPT-Live mobile et Discord hors Stream restent inchangés. Aucun développement de contournement ni nouvelle recherche fournisseur dans ce lot.

Les décisions en fin de cette passation priment sur les séquences précédentes. Périmètre à valider : travaux d'identité/continuité cognitive, incarnation, orchestration/Stream classique, contrats et supervision, mémoire structurée, fondations du moteur dormant. Exclure les extensions et recettes des lots 5 (Stream Live), 9 (perception), et l'activation réelle du lot 8 (missions/routines). Les cartes suspendues restent visibles, non Done, sans bloquer la validation du reste. Continuer les travaux non suspendus, aucune fusion/deploiement ni validation Codex intermédiaire.
