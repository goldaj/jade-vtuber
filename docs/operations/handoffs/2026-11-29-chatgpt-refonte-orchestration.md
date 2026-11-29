# Refonte du moteur d'orchestration — PR #60

Décision du propriétaire 29/11 : priorité au moteur d'orchestration (RTE-05/06/07/08 et architecture de DEV-072), puis autres refontes 9/10, 8/10, 7/10, pas de réalisation autonome des notes inférieures. Même branche `feature/identite-continuite-cognitive`, base de mission `bb2bb69`. Pas de fusion ni validation Codex intermédiaire.

## Incrément 1

Dispatcher borné, un tour actif par `history_key`, quotas distincts, file retirant les annulations immédiatement, échéance dès admission, contexte local à la tâche. Génération libérée avant diffusion et confirmation, verrou physique voix commun conservé, au plus deux tours voix. Pas de changement d'audience, pas de nouveau LLM ni d'arbitrage facturable. Les limites CLI sont 2 générations/8 tours par défaut ; 1/1 rétablit le traitement séquentiel. Les opérations Live restent privées. Tests synthétiques de concurrence, ordre, voix, annulation et opération privée ajoutés. CI à constater. Les recettes PC, OBS et Twitch suspendues ne sont pas déclarées réalisées.

## Suite

Contrôler le HEAD, corriger les régressions et qualifier les cartes RTE transférées sans doublons. Développer un moteur de missions durable distinct, avec admission explicite, limites et absence de relance d'un effet inconnu. Ne pas engager la normalisation générale, le routeur de sortie ou les autres chantiers sans nouvel arbitrage ; leurs prérequis minimaux ne sont pas leur réalisation. Aucun appel payant ni donnée privée.

- CI économique `cb8b772` : 1061 tests, 14 ignorés, un échec sur le choix historique du modèle en contention ([run](https://github.com/goldaj/jade-vtuber/actions/runs/46294093033)). RTE-07 optimise, ne supprime pas cette capacité : maintien du choix sémantique sur contention réelle à priorité égale, arbitrage local sinon, commandes et vieillissement prioritaires. Pas de modification de l'assertion historique. Le choix n'est pas une nouvelle génération de réponse ni une autorisation ; annuler et recalculer localement si une admission change.

## Décision complémentaire du propriétaire : pas d'arriéré classique

Twitch sélectionne un message écrit et répond oralement localement ; ne pas répondre dans IRC ni relire les messages reçus pendant réflexion ou parole. Pour les conversations écrites et vocales classiques, ignorer sans mise en file, stockage, rappel, curation ni STT supplémentaire les nouvelles entrées du fil occupé. Reprendre uniquement les nouvelles entrées à la libération. Les canaux indépendants peuvent avancer ; Discord texte natif/vocal du même salon partagent la réservation, sans fusionner leurs identités. GPT Live conserve ses délégations/interruptions, et les arrêts explicites et révocations restent possibles. Production active la réservation dès admission jusqu'à Work.finished ; Twitch attend effectivement sa diffusion audio locale, sans Discord. L'exécution sur vrai stream, microphone et OBS reste à recetter. Mobile classique : terminer le contrôle du transfert et de la lecture client. CI cd76821 encore rouge sur le choix historique (réveil par achèvement sans changement de candidats) : correctif de maintien de l'arbitrage si la signature est identique.


- Raccordement mobile classique : réservation privée par fil avant STT et jusqu'à transfert ; aucun start concurrent ne remplace implicitement la réponse en cours. Le navigateur retient le fil jusqu'à fin de lecture programmée, sans modifier les sessions natives Live. Limite : le serveur ne connaît pas la fin physique de la lecture d'un autre navigateur ; aucun accusé d'audition fictif. Cartes DEV-083/084/085, transfert RTE-05/06/07/08, critères et compteurs mis à jour. Pas de validation matérielle.

- CI économique `4508691` : 1065 tests, 5 erreurs et 1 échec (ancien contrat Twitch oral rediffusé sur Discord, désormais explicitement exclu ; doubles sans mode ffplay). Les tests de révocation secondaire restent sur des sources qui utilisent réellement la voie secondaire ; les nouveaux contrôles Twitch vérifient sortie locale exclusive, absence de synthèse si lecteur absent, et plan de destination sans texte IRC ni Discord. Vérifier la CI du HEAD.

## Missions longues : premier parcours effectif (DEV-072)

`MissionEngine` raccordé au runtime réel lorsque la mémoire SQLite privée existe. Plan gratuit `diagnostic` : compteurs orchestration, composants raccordés et dernier état client du corps. Les commandes privées classiques exactes permettent lancer, lister, consulter, pause/reprendre/annuler. Pas de lancement par délégation Live ou modèle. Worker séparé, priorité de disponibilité conversationnelle, états/points de reprise durables, échéances/tentatives/limites, aucun rejeu d'un effet incertain. Au redémarrage, reprise explicite obligatoire ; le code ne déclenche aucun réseau ni plan arbitraire/payant. Restent l'admission des futurs plans payants, les types de missions additionnels et l'hébergement. La carte ne passe pas Done.

- Reprise après interruption : CI économique `fad80ac` ([run](https://github.com/goldaj/jade-vtuber/actions/runs/46296396233)) : 1075 tests, 14 ignorés, 1 échec. Le double `Incoming` mobile ne reproduisait pas `force_reply=True` de `MobileGateway`; le dialogue pouvait légitimement s'abstenir. Correction du montage, assertions de concurrence inchangées. Nouveau HEAD à contrôler. Aucune modification du routage Twitch/Discord dans ce correctif.
