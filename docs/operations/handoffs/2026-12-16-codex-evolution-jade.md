# Jade · Évolutions du 16 décembre 2026

Codex, mise en œuvre progressive sur `develop`. [Index priorisé](../../backlog/README.md) et [vue DEV](../../backlog/01-DEVELOPPEMENT.md). Le point de retour `main` est le SHA `1e742881247f4425c094109e80891f734f8fe282`, identique à la tête distante de `develop` avant tout changement. Avance rapide vérifiée sur GitHub, sans réécriture. La PR [#79](https://github.com/goldaj/jade-vtuber/pull/79) était séparée et en brouillon au départ.

## Échanges accessibles

Extraits du fil du 16 décembre, par ordre d’intervention. Aucune heure individuelle disponible. Les échanges plus anciens sont indexés [dans le journal](../../history/conversations/INDEX.md). Les transcriptions de Jade, identifiants, secrets et traces brutes sont exclus.

- **Utilisateur** — « Quels seraient les prochains axes d'amélioration du projet complet Jade AI Vtuber ? Je ne parle pas de tests, je parle d'avancées fonctionnelles et techniques. » Le matériel ne permet pas une IA entièrement locale.
- **Assistant** — Proposition de dix-neuf axes, de la continuité cognitive jusqu’à la perception et aux missions. Les priorités et les apports nouveaux figurent dans le backlog. L’architecture proposée sépare l’orchestration, les modèles distants, le rendu et un éventuel hébergement.
- **Utilisateur** — « Ok je valide tout. Mets moi tout ça dans la backlog, en évitant les doublons avec l'existant et en repriorisant comme tu le proposes. Puis attaque. » Commencer par le plus facile, aucun budget supplémentaire, protéger le point de retour avant développement et anticiper une interruption.
- **Assistant** — « Je commence par vérifier les branches et sauvegarder le `develop` actuel sur `main`, avant toute modification. » Questions groupées sur les suspensions, la livraison et le VPS.
- **Utilisateur** — « Ouvre tout ce dont tu as besoin et que tu trouveras pertinent », « Redémarrer via PyCharm à chaque lot stable » et « Autoriser aussi un service Jade isolé sur le VPS existant, sans modifier ni arrêter les services actuels ».

- **Utilisateur** — « la branch AR on peut la supprimer. Merge ce qu'il y a si quelque chose est intéressant, mais après on la supprime » puis « et tout ce qui est en local ici tu le mets sur le develop ».
- **Assistant** — Intégration de l’ancrage AR, suppression de la branche devenue redondante, inventaire du code et des documents locaux. Seuls les contenus du projet sont publiés. Les paramètres du poste et l’état utilisateur restent locaux.

- **Utilisateur** — « assure toi aussi de toujours laisser assez de puissance à mon ordi pour que je puisse continuer à l'utiliser en parallèle de ce que tu fais ».
- **Assistant** — Priorité minimale et un cœur vérifiés sur les processus de tests. Lancer les calculs locaux en série et confier les suites lourdes à la CI. Mesurer la mémoire et le CPU avant de redémarrer Jade. Conserver de la marge pour l’usage du poste.

- **Utilisateur** — « tu t'arrêteras de tourner lorsqu'il restera environ 20% des tokens à utiliser. Tu finiras quand même t'as tache en cours avant de t'arrêter, pour terminer proprement. »
- **Assistant** — Réserve suivie selon le quota général visible. Finir le lot des bilans, les contrôles et la livraison avant la pause.

## Décisions applicables

L’accord actuel permet les chantiers pertinents dans le budget existant. Les restrictions historiques relatives au VPS ne font plus obstacle à la vérification des ressources et à un service isolé. Aucune location, modification d'un service existant, dépense de test ou publication automatique de messages. Les tâches demandant une capacité absente restent conditionnelles. Les missions qui nécessitent un grand modèle local restent différées. Ne pas cumuler deux instances du bot. Les statuts canoniques restent dans les vues DEV, REC, ART et OPS.

## Point de reprise du 16 décembre

Le dernier changement fonctionnel de cette passe est `6f3dbcb`. Les deux branches publiées sont `main` et `develop`. L’historique de la branche AR fait partie de `develop`. Ne pas déduire d’un ancien dossier de travail détaché qu’il reste une branche à publier.

- **Priorité à la reprise** — Relire les [trois objectifs P0](../../backlog/README.md) et les résultats de la file [REC](../../backlog/02-RECETTE.md). Les reprises de parole (DEV-096) et la pertinence des associations (DEV-070/071) restent ouvertes. Les confirmations du téléphone et les essais à plusieurs sont distincts des vérifications sur données synthétiques.
- **Téléphone** — Dans Config, essayer les deux bilans puis consulter leur état depuis le Live. Le [compagnon Android](../../../android/jade/README.md) reste à installer sur l’appareil. L’association Authenticator et l’activation du carnet sont des choix de l’utilisateur. Le navigateur actuel reste utilisable.
- **Hébergement** — Le [carnet](../../../ops/jade-notes/README.md) offre une boîte d’attente chiffrée quand le PC est coupé. Le dialogue et la voix restent sur PC. Après plus de cinq heures, la tranche dédiée affichait 3,5 Mio au repos, 13,6 Mio au pic, 2,31 secondes de CPU cumulées et aucun swap. Ce relevé exclut le démon réseau préexistant. Maintenir les limites et ne pas déplacer la génération sur ce VPS.
- **À laisser distinct** — La lecture de texte sur une capture ne fournit aucune compréhension du mouvement. Les bilans locaux n’activent ni les missions générales ni les automatismes. Les changements de dessins et de rig de la carte ART-017 restent à faire.

## Reprise après interruption

1. Vérifier la branche et le SHA publiés, le dernier lot ci-dessous, le travail local et la version réellement affichée par le superviseur. La branche AR est intégrée. Préserver tout changement concurrent.
2. Finir d’abord tout lot testé localement en attente de CI. En cas d’échec conserver la dernière version en service. Les commits de documentation seuls ne demandent aucun changement de processus.
3. Développer une tranche utilisable, contrôler son fonctionnement hors ligne, mettre à jour les cartes et cette passation. Utiliser une livraison Git sans écrasement puis un seul redémarrage PyCharm du lot fonctionnel stable. Ne pas avancer `main` sans nouvel accord.
4. Si nécessaire, revenir à la dernière version stable par bascule de version du superviseur en conservant les données. Ne jamais réinitialiser une base pour revenir en arrière.

## Lot initial · dépôt et priorités

- `develop` a rejoint `ad297d0` par avance rapide. Les quatre contrôles de la PR et les deux workflows déclenchés sur la branche sont verts. Les contrôles locaux couvrent le suivi de la pièce, le placement et la rotation. La validation en se déplaçant réellement avec le téléphone reste ouverte dans DEV-100.
- Le superviseur PyCharm a repris `develop`. Une seule instance, mobile disponible, Live prêt et vocal Discord connecté. Suppression locale et distante de la branche AR après vérification de l’ascendance. `main` conserve le point de retour.
- Dans les anciens espaces locaux, les différences de météo sont déjà reprises ou remplacées par une version plus récente. Les seuls éléments distincts utiles sont les quatre outils de l’[atlas de novembre](2026-11-20-codex-art003-atlas.md) de `4d866b1` et les deux passations dont le [cadrage des intentions](2026-11-27-astra-dev053-r21.md) de `36dcba2`. Import des deux commandes vérifié avec `--help`. Aucune réintroduction des anciens inventaires ou règles. Le r21 courant ne change pas.
- Les dix-neuf axes sont associés aux cartes existantes ou à dix-sept compléments distincts. Le [catalogue](../../ameliorations/README.md) conserve les références transférées hors du décompte actif.

## Règles et mémoire pendant la conversation Live

Jade peut consulter le registre de style avec un filtre et des pages de huit règles, même quand les consignes vocales sont pleines. Les délégations appliquent les changements sans plafond arbitraire de quatre corrections. Les écritures Live distinguent succès, attente et échec. La délégation suivante relit les souvenirs persistés pendant la session. Une expression exacte passe avant une correspondance partielle plus récente.

Contrôles hors ligne avec le pont réel, SQLite temporaire et un moteur simulé. Dix révisions, effacement total, panne de transmission, lecture mobile et Discord après écriture volontaire de Core, rappel L1/L2, oubli et refus d’une écriture. Deux anciens tests complémentaires ont été alignés sur le schéma SQLite 9 et la différence entre un pseudo et un compte vocal identifié. Aucun appel de test payant.

Le contrat optimiste du mode classique est conservé. Un résultat déjà prononcé ou une trace déjà transmise ne peuvent être retirés de la voix.  À écouter en situation dans REC-058 et REC-059.

### Mise en service des règles et souvenirs

Version `1a2181d` publiée sur `develop`. Les trois workflows ont réussi, y compris les quatre exécutions Linux et Windows avec et sans export. Mise à jour PyCharm et contrôle du SHA actif, du mobile, de la disponibilité Live et de la reconnexion Discord le 16 décembre. Pas d’avertissement ni d’erreur au démarrage observé.

## Fin de phrase et délais vocaux

Sur Discord classique et avant l’admission Live en groupe, une phrase nette peut se terminer après 380 ms de silence, ou 440 ms sur fond sonore. Une hésitation, une voix faible ou une phrase très courte conservent 500 ms. Jade garde jusqu’à 60 ms de début de syllabe. Couper son micro conclut le tour de la seule personne concernée. Les adresses aux autres participants sont distinguées des appels directs à Jade, les interventions spontanées restent à 20 % par défaut.

Inventaire du chemin classique. `JADE_API_TIMEOUT` vaut 20 s par défaut. La TTS Realtime borne l’inactivité par cette valeur et l’ensemble aux capacités de sortie. Au maximum 135 s de PCM et 2 s de fin de filtre. Le lecteur local et la lecture WAV Discord ont 157 s au maximum. Le délai unique de la file, de la synthèse, du traitement et de la lecture vaut le minimum entre 180 s et la somme délai API + 157 s, soit 177 s par défaut, démarrage anticipé inclus. La vidange PCM déjà lancée garde sa limite de 120 s. L’application classique garde 75 s HTTP, dont une seconde au plus réservée au dernier envoi texte ou à la fin de flux. Pas de deuxième TTS en cas d’échec.

L’entrée adaptative s’applique uniquement à la segmentation locale. Le Live solo reste géré par son fournisseur et le préchargement natif. Aucun paramètre fournisseur inventé. Les interruptions explicites et annulations sont conservées. Les mesures sont des seuils locaux, pas des latences réseau mesurées. Tests avec signaux synthétiques, reprise de parole, bruit et silence, commandes muettes, voix en cours et micro coupé. Les trois contrôles de câblage sous charge qui ont dépassé deux ou trois secondes ont été rejoués sans modifier leurs limites.

En cas de panne audio mobile, Jade conserve la réponse déjà produite et indique l’indisponibilité de la voix. REC-060 reste à écouter, DEV-096 et DEV-076 continuent pour les invitations implicites et les phrases interrompues.

## Rappel par échange et évolution des préférences

Les résumés peuvent retrouver la conversation dont ils proviennent malgré un vocabulaire différent. Une allusion courte peut reprendre le fil précédent. Les avis contradictoires datés restent visibles.

Les 40 tests locaux ciblés couvrent associations, faits, signaux et réception vocale Discord. Ils vérifient notamment deux formulations disjointes, la portée, la suppression d’une source et l’ordre des avis. Les anciens identifiants vocaux numériques restent lisibles. Seuls les nouveaux évitent une collision après redémarrage.

DEV-070 et DEV-071 restent ouverts pour évaluer la pertinence des rappels en conversation libre et enrichir les liens thématiques.

## Choisir la pièce de Jade

La chambre, le salon et la cuisine sont accessibles par la même décision que la coiffure. Un choix au sélecteur prime sur une réponse réseau antérieure. Le mobile confirme un changement après chargement du décor, sans relancer le micro.

Les 18 tests Python ciblés et les suites JavaScript mobile_room_selection et mobile_live_app passent. Ils simulent les sept transports classiques, la délégation Live mobile et Discord, une image indisponible, la réalité augmentée, une sélection concurrente et la restauration SQLite. Ils ne mesurent pas la compréhension du modèle distant ni le rendu du téléphone. Le lot vocal précédent a passé les trois workflows après relance du seul export Windows. Une interruption de plus de cinq secondes pendant l’initialisation du client simulé lui avait fait perdre son bail. Son redémarrage PyCharm sur 47c4453 a été vérifié avec réponse mobile 200 et connexion Discord Live.

DEV-059 et DEV-064 restent ouverts pour les accessoires, tenues et objets. Pour essayer, demander « Et si on allait là où tu prépares ton thé ? », puis choisir le salon pendant le chargement. Vérifier la priorité manuelle et la continuité de la conversation.

### Contrat de changement de pièce

- Les outils de conversation passent une valeur `bedroom`, `kitchen` ou `living`. Le modèle interprète l’intention du tour. Aucun mot de la transcription ne commande directement la scène.
- L’application réutilise la cadence de synchronisation des coiffures. Un seul GET de `/api/avatar/presentation` lit les deux choix. L’ancien trajet coiffure reste compatible. Quand la scène est masquée par la réalité augmentée, aucune pièce n’est confirmée derrière la caméra.
- Le retour du mobile comprend la révision affichée. Un choix manuel fait autorité. Une ancienne révision, une image indisponible ou une réponse tardive ne remplace pas un choix plus récent. Si une sélection manuelle a eu lieu hors ligne, l’application la présente au retour du réseau.
- La table `jade_room` conserve une ligne avec la dernière pièce confirmée, sa révision et sa date. Après redémarrage elle vaut comme dernière pièce connue jusqu'au prochain signal. La consultation n’entraîne aucune génération en veille.

## Humeur du fil, phrasé et suivi du vocal Discord

Les réponses diffusées peuvent nuancer le ton du tour suivant. Friponne reçoit un jeu de voix par intention sans toucher au débit. Config → Suivi Discord distingue la préférence activée, la disponibilité réelle et la raison du repli classique.

60 tests Python ciblés sur l’humeur et le phrasé, 50 sur le suivi et le routage, ainsi que la suite JavaScript mobile_config_app, réussis hors ligne. Le lot mémoire et pièces précédent a passé les trois workflows. Redémarrage via PyCharm sur 03adcdc confirmé. L’appli et la route de présentation ont répondu 200. Discord s’est reconnecté, puis a signalé un relevé OpenAI indisponible. Le code antérieur ne séparait pas les motifs réseau et fournisseur.

À écouter avec la voix configurée. L’humeur ne change ni les préférences apprises ni la probabilité de réponse en groupe. Aucun seuil financier modifié.

## Position à la demande et projets dictés

Jade peut demander une localisation ponctuelle dans le fil mobile. Elle sait aussi reprendre une discussion pour comparer des hypothèses ou rédiger un projet éditable avec titres et listes. La décision appartient au modèle dans le tour existant.

20 tests Python ciblés pour la localisation, le téléphone et les actions, puis 28 sur le dialogue, les documents et la délégation Live, réussis avec appareils et modèles simulés. Les suites mobiles Live, configuration et décors passent. Le lot précédent est actif sur 6648307 via PyCharm après les trois workflows réussis. L’API de suivi Discord indique prêt.

Recette Android en REC-061 et essai de projet dicté en REC-062. La sélection du niveau de détail est une consigne au modèle configuré. Elle ne modifie aucun plafond de tokens ni le niveau technique d’effort de l’API.

### Essai du téléphone et des idées dictées

- Depuis l’app mobile au premier plan, demander « À quelle distance près connais-tu ma position ? ». Accorder ou refuser la permission du système. La mesure ponctuelle comporte son heure et sa précision. Au-delà de 100 mètres elle est marquée approximative. Une mesure de plus de deux minutes ou anormalement future est écartée. Choisir une ville pour la météo ne change jamais cette mesure.
- La demande circule avec le rafraîchissement existant de la présentation. Le contrôle `phone_position` s’adresse au fil mobile demandeur. Pour une autre origine vérifiée, une seule app au premier plan doit répondre. En privé sur mobile ou en message direct Discord, la lecture revient à Jade. Pour le vocal Discord et les canaux partagés, le téléphone affiche le résultat dans Config et retourne uniquement un accusé. L’app efface l’affichage après deux minutes, lors d’un changement de fil, au masquage et lors d’une révocation signalée par le navigateur. Aucun suivi de fond. Les réponses et outils privés relèvent toujours de la conservation habituelle du dialogue.
- Dicter une idée en plusieurs phrases, corriger une contrainte puis demander un document modifiable. Distinguer les choix acquis des hypothèses et des points à vérifier. Vérifier la réouverture des titres et listes dans Word ou LibreOffice. Les documents temporaires conservent leur durée de 24 h. Aucune écriture externe implicite.
- Essayer deux questions successives, l’une directe et l’autre demandant de trancher entre deux hypothèses. La réponse doit s’adapter à l’enjeu et citer ses éléments vérifiés. Les doubles de test confirment la transmission du contexte, sans préjuger de la qualité d’une vraie réponse.

## Priorité du VPS partagé

- **Utilisateur** — « fait gaffe au fait que le vps est limité et jade n'est pas prioritaire sur l'utilisation du vps ».
- **Assistant** — Priorité minimale pour Jade. Service isolé, plafonds communs, arrêt après inactivité et refus temporaire sous pression. Le PC conserve son rôle. Aucun abonnement ni arrêt de service existant.

## Carnet de secours à la demande

DEV-043 avance avec le [carnet de secours](../../../ops/jade-notes/README.md). Activer le secours depuis Config sur le téléphone. Si le PC devient inaccessible, le téléphone peut conserver des brouillons de messages et de rappels via le réseau privé puis les reprendre dans le salon. Un seul moteur répond.

Le premier démarrage a révélé une incompatibilité de création de socket Python. Correction limitée à l’unité du carnet. Essai HTTPS réel avec identité et refus sans preuve, deux sauvegardes identiques et une seule note chiffrée, arrêt du seul interpréteur, relecture après réveil et retrait de la note synthétique. Les routes antérieures sont restées identiques. Quotas vérifiés de 5 % d’un cœur et 80 Mio pour les seules unités de Jade, sans swap. Environ 3,5 Mio au repos et 13,6 Mio au pic de cette passe. Navigateur simulé en 375 × 760 avec la vraie passerelle locale et le relais simulé, mise en cache volontaire, PC indisponible, reprise du texte et du rappel, date et heure conservées. Export isolé et tests de stockage, de pression, de passerelle et du lanceur repassés après indexation des nouveaux fichiers.

Le carnet exige Tailscale et le relais disponible. Conversation, Live, modèle et déclenchement des rappels demandent encore le poste. Recette sur le vrai téléphone ouverte.

## Recherches versionnées et registre des prédictions

Jade peut consulter le code du client, le backlog et les textes versionnés, identifier les ajouts et retraits, conserver des prédictions explicites et réviser un verdict sans effacer l’original. Toutes les actions sont accessibles depuis le registre commun. REC-063 à REC-065 restent à vérifier en conversation.

Recherche sur 49 documents et 148 fichiers éligibles de la révision 57c4512. Tests sur un dépôt éphémère, deux versions, dossiers de documentation choisis, cas inexistant et sortie filtrée. Registre local sur données synthétiques avec révision datée, dédoublonnage, refus des entrées invalides et score par auteur. Aucun accès automatique à un autre projet.

La première CI du carnet a terminé les 1 349 tests de la prévisualisation Windows (14 ignorés) en 397,745 s, mais le délai externe a interrompu la clôture du processus. Relance du seul job concerné. Sur les lots suivants, les jobs Windows disposent de douze minutes, avec dix minutes de plafond pour le sous-processus de prévisualisation. Aucun test retiré, délais Linux inchangés.

L’interprétation du contenu reste à juger par l’utilisateur. Les documents des autres projets ne sont consultés que s’ils ont été désignés. Les références Git sont locales.

## Relecture du carnet au redémarrage PyCharm

Sur 57c4512, le contrôle du service HTTPS réel après la relance a révélé une page de secours à 404. Le parent PyCharm déjà ouvert n’avait pas chargé le nouveau script. Le processus enfant lit désormais le fichier facultatif à chaque démarrage, à côté du dossier de logs du superviseur. Le réglage explicite reste prioritaire. Vérifier la page, le panneau et la politique de connexion sur l’instance après le prochain déploiement.

## Regard et gestes volontaires sur r21 et en AR

Jade peut diriger les yeux, acquiescer, secouer la tête ou relâcher les épaules. `body_motion` superpose un regard, un geste de tête et une posture aux intentions et à la voix. Le serveur distingue la demande, le rendu confirmé, une interruption et une livraison incertaine. Les écrans inactifs ne rejouent rien au retour. L’application réduit aussi la cadence au repos et évite de relire toutes les animations à chaque fichier de r21 demandé.

Tests locaux sous contrainte de charge. Sur 23 contrôles Python, 22 passent et Windows ignore la création de lien symbolique. Les six suites mobiles et les 13 tests du moteur 3D passent, dont dix intentions avec deux variantes, mixage et interruption. Le binaire livré est reconstruit avec les dépendances hors ligne. Sur un serveur de test isolé, Chromium avec le SDK local, le décor complet et le véritable r21 a chargé les textures, accepté trois ordres simultanés d’un interlocuteur Discord simulé et renvoyé exactement trois confirmations. Les requêtes vocales étaient bloquées sur ce banc sans fournisseur. Un essai avec composition graphique logicielle saturée a fourni trois états inconnus. Le second, avec composition du navigateur allégée et le même modèle, a rendu les trois gestes. Ne pas en déduire une performance sur téléphone. Les outils de rendu temporaires ont été fermés.

La commande vise les écrans visibles qui annoncent la capacité demandée. Depuis le mobile, elle reste dans le fil de départ. Les articulations des mains et les déplacements libres restent indisponibles. L’amplitude et le naturel sont à juger en situation sur le téléphone.

## Requêtes préparatoires du carnet sur Windows

Le test HTTP du carnet envoie une requête OPTIONS sans corps. Il attend aussi le refus avant de transférer le corps quand les en-têtes ou la charge suffisent à la décision.

L’export Windows a signalé WinError 10053 en écrivant les octets de la requête après la fermeture. Le POST accepté contient toujours le document entier. Les réponses 204, 403, 401, 400 et 503 sont vérifiées sans réessai.

Le service du VPS et ses limites restent inchangés.

## Temps libre dans la chambre, le salon et la cuisine

Après 75 secondes de calme, Jade reprend sa lecture, son croquis ou sa pause thé dans la dernière pièce confirmée. L’objet garde sa progression entre les visites. Une conversation l’interrompt et Jade peut dire ce qu’elle faisait, y compris en Live.

18 tests ciblés côté serveur puis 11 sur les interruptions et le cycle du runtime. Six suites mobiles et une ouverture locale avec le SDK Cubism et les trois décors. Le contrôle par horloge simulée vérifie la reprise d’une page après changement de pièce et redémarrage, sans API payante.

Les occupations sont simulées, sans livre réel, génération de dessins ni service en arrière-plan. Les cadeaux, le déplacement d’objets et les accessoires tenus en main restent ouverts.

## Réservations Live concurrentes sur disque occupé

Au moment de la réservation Discord, la transaction SQLite peut attendre une seconde au lieu de 250 ms pour relire la part engagée par une autre session. Un échec journalise le code de la base et maintient le repli classique.

Un test Windows isolé a refusé la seconde réservation pour un état indisponible. Un verrou artificiel de 490 ms sur une base temporaire reproduit le même symptôme avec SQLITE_BUSY. Après le changement, le refus indique le solde déjà réservé. Un verrou de 1,6 seconde entraîne toujours le repli classique, sans double réservation. Les 32 tests de décision Discord passent en local.

L’observation reproduit le symptôme. L’ancien journal ne contenait pas le code SQLite qui aurait formellement identifié la cause sur GitHub.

## Suivi des outils et des délégations

Dans Config → Suivi du contexte → Mesures et coût, Jade distingue les jetons observés, les relevés incomplets, les demandes d’outils, les recherches envoyées et réutilisées, les crédits web connus, les durées d’activité et de veille du Live et les délégations confiées au dialogue ou écartées. Une recherche déjà réussie dans le même tour peut être relue sans nouvel appel.

54 tests locaux réussis sur le contexte, la recherche, la délégation et le relevé de dépenses. Essai sur navigateur Chromium en 375 × 760 avec la passerelle locale et deux tours fictifs. L’interface montre la ventilation de 14 s et un crédit fractionnaire. Un appel sans relevé reste signalé. Aucune requête payante pour ces tests.

Après une erreur réseau isolée du relevé de dépenses, Discord avance une seule lecture à 30 s, puis reprend l’intervalle habituel. Aucun essai accéléré si un service refuse l’accès ou limite les requêtes. Les seuils de dépense et le mode classique de secours restent en place. La cause précise des coupures observées sur ce poste reste à confirmer par la classe d’erreur désormais journalisée.

### Contrôle du plafond web

L’export Linux a détecté une ancienne hypothèse dans le test du fournisseur. Une répétition exacte d’une recherche réussie ne sollicite plus le fournisseur. Le scénario vérifie maintenant le nombre d’appels avant de simuler la panne sur une requête différente. La tentative échouée compte pour le plafond et ne peut pas être réutilisée.

## Retrouver une réponse mobile après une coupure

Dans Chat, **Dernier échange** consulte le dernier tour mobile enregistré dans les 24 h. Le brouillon et le micro restent inchangés. La lecture indique l’état connu, y compris si la diffusion Live a été interrompue. Elle ne renvoie ni demande, ni voix, ni action.

Neuf tests Python sur historique, Live, HTTP, WebSocket et horodatage. Scénarios Node Live et Config. Sur Chromium 375 × 760 avec la passerelle locale et une base d’essai, lecture après rechargement, interruption, masquage, brouillon et nouveau fil vérifiés. Aucune émission de message ni écriture de texte dans le stockage web.

Le téléphone réel reste à vérifier. Les 64 derniers envois texte du processus sont repérés par empreinte. Après redémarrage du serveur, seule la persistance du texte classique est attestée. Les traces Live continuent à utiliser le format et les délais de conservation existants. La relecture est volontaire et nécessite que le serveur soit accessible.

## Notre histoire et les préférences passées

Jade peut consulter les jalons de son histoire commune avec Goldaj, leurs sources et ses anciens goûts. Un classement sur demande pointe vers une mémoire partagée N2 ou N3 existante. Les dates d’événement partielles ou inconnues restent distinctes des dates d’enregistrement. La suppression ou l’expiration de la source retire le jalon de la consultation.

Quatre scénarios locaux réussis sur l’historique, les contradictions, les révocations, le retour à une préférence antérieure, les délégations Live mobile et Discord ainsi que les limites d’instructions vocales. Les sept transports sont couverts par la même opération de lecture. Les essais utilisent des souvenirs synthétiques et un modèle simulé, sans appel payant.

Aucun souvenir réel classé pendant les tests. Un jalon nécessite une source déjà enregistrée. Les anniversaires sont des repères consultables, sans création automatique de rappel. Pour une observation N2, la confirmation reste soumise aux preuves du moteur de traits. Le classement ne touche pas aux règles supervisées.

## Sous-titres de la voix mobile

Dans Config → Sous-titres de Jade, une option mémorisée sur le téléphone affiche de courts segments au-dessus du micro. Le mode classique suit les fragments joués dans Web Audio. Le Live rapproche les transcriptions de la session et l’activité de la sortie WebRTC. Aucun appel de transcription, de voix ou de dialogue supplémentaire.

Sept suites Node réussies dont les scénarios de décalage, silence, duplication, rôle, extinction et interruption. Chromium en 375 × 760 puis 740 × 360 plein écran, avec un flux PCM fictif, deux phrases visibles successives, sous-titres effacés en fin de lecture, commande micro dégagée. Le banc était muet et sans chargement du modèle. La CI couvre le rendu r21 séparément.

Le réglage est désactivé au départ. Le découpage est approximatif, surtout avant la fin d’un flux PCM ou si la transcription Live est tardive. Un segment arrivé après la lecture peut rester uniquement dans le chat. REC-066 attend une vérification sur téléphone réel. OBS est inchangé.

### Vérification du paquet des sous-titres

La première CI du lot REC-066 a détecté un fichier manquant dans la liste d’export. Ajout de `captions.js` au paquet, avec maintien du contrôle existant sur les ressources de la PWA et de la démonstration isolée.

## Même paquet Live2D r21 sur Windows et téléphone

Windows charge les dix paires de mouvements du r21 v50.1 avec le repos natif et la bouche pilotée par l’audio. Le préflight et la PWA partagent la validation des ressources. Le téléphone migre l’ancien choix du modèle une seule fois et peut conserver les cinq fichiers binaires de la livraison publique.

Le SDK du poste a rendu le modèle en fenêtre OpenGL masquée. Après 45 images de contrôle, le second essai a démarré les 20 mouvements et relevé 20 changements de pose et cinq niveaux d’ouverture conformes sur 120 images. Vérification du catalogue r21 seul, des empreintes Git LFS, de la migration et de la seconde ouverture sans nouveau transfert des cinq fichiers. [Exemple Pygame du lecteur](https://github.com/EasyLive2D/live2d-py/blob/main/examples/main_pygame.py).

REC-067 garde le cadrage en fenêtre visible et le vrai passage Wi-Fi vers données mobiles. Le profil de recette courant continue d’utiliser Discord et la PWA, sans deuxième fenêtre permanente. ART-016 reste ouvert pour le jugement artistique de Surprise.

### Contrôle local Windows

Aux deux profils chargés comme dans PyCharm, `main.py --preflight` renvoie 0 avec le jeu d’options Discord, avatar et mobile ainsi qu’avec `--all-channels`. Les contrôles portent sur les fichiers et les prérequis locaux. Aucun autre connecteur n’a été démarré pour ce contrôle.

## Dernier échange et fin de lecture mobile

La PWA signale la réception du texte et, séparément, la fin de lecture d’une réponse classique. **Chat → Dernier échange** affiche la meilleure preuve connue pour chaque réponse, y compris si elle est déjà visible. Le suivi couvre HTTP JSON, le flux NDJSON et le micro WebSocket.

62 tests Python sur la passerelle, les événements et les preuves de livraison. Trois suites client avec coupure, reprise entre fragments PCM, changement de modèle, annulation d’un WAV et fin de lecture du micro duplex.

La confirmation indique le comportement du lecteur du navigateur. Les niveaux de volume et l’écoute humaine restent inconnus. Le registre de 64 tours est perdu au redémarrage, sans copie des messages ni du son. Live conserve son protocole.

Contrôle sur serveur local éphémère avec voix synthétique hors ligne. Une demande, deux confirmations, fin de lecture visible dans Chromium. Sur la recette PyCharm précédente, deux expirations de relevé à huit secondes ont provoqué environ 5 min 42 s de voix classique. Le Live est revenu automatiquement sur le relevé suivant. La nouvelle durée reste à observer sur les prochains relevés.

## Regard et éclairage de la Jade 3D

En AR, le regard suit le téléphone de face, la tête accompagne la parole et le modèle reprend la lumière de la pièce. Deux ombres de contact relient ses pieds au sol. Le cap, la position et les gestes choisis restent prioritaires.

DEV-100. Les quinze tests du moteur 3D passent, avec le module mobile reconstruit. Les trois suites mobiles couvrent le cycle de vie, la lumière, le suivi et le tour complet simulé en 91 poses. L’écart maximal sur cette orbite est de 3,6 cm. La visée au-dessus de l’horizon reste plus fragile (11,6 cm dans le scénario difficile). Dans Chromium, le vrai GLB a chargé ses 21 animations et rendu 24 images avec trois situations simulées (clair, ombre, approche de côté), sans appareil ni accès réseau. Le modèle et les données de caméra restent locaux.

Vérifier sur Redmi en traversant une zone ombragée, en parlant de côté et en passant derrière Jade. La profondeur, l’assise et les déplacements restent ouverts.

## Reconnexion avec Authenticator

La première association se fait sur le PC. Un code à six chiffres ouvre ensuite le salon sur un autre navigateur personnel. La reconnexion est facultative. Le téléphone et le PC peuvent révoquer les accès associés.

DEV-103 → REC-069. Les 80 tests existants du salon, des deux transports audio et du contrôleur passent. Huit vérifications ciblées couvrent le format standard, deux validations simultanées, le verrouillage, la durée de vie, la récupération et les interfaces HTTP. Cinq suites JavaScript passent. Dans Chromium avec un profil isolé, le passage entre les trois méthodes, la réouverture sans ressaisie et l’oubli du navigateur ont fonctionné. Le QR de test a été généré dans une fenêtre Tk masquée, sans fichier à l’annulation. Le changement de longueur du champ est corrigé lors du passage de six chiffres au jeton.

Aucune association réelle effectuée. Recetter la première association puis la reconnexion sur téléphone. Le [carnet](../../handbook/ACCES_MOBILE.md) demande toujours le jeton manuel pour son propre chiffrement.

## Relevé des dépenses et continuité Discord

Si une connexion tombe pendant le relevé OpenAI, Jade peut relire une fois la même page dans les 18 secondes prévues pour le rapport. En Live, l’intervalle entre deux contrôles tient compte du temps de lecture.

Après le passage à seize secondes, le journal a montré une réussite en 13,1 s puis un dépassement sur un autre démarrage, suivi d’un retour automatique en 31 s. Une panne n’est pas une preuve de dépassement du seuil. Deux lectures lentes de suite pouvaient aussi épuiser la marge de 30 secondes si on attendait cinq minutes après la fin de la précédente. 52 tests hors ligne réussis, dont relecture de seconde page avec trois secondes restantes, absence de double comptage, expiration et refus fournisseur.

Le plafond et la fraîcheur exigée restent en vigueur. Si la collecte échoue encore, la voix classique prend le relais. Les erreurs HTTP et les pages invalides ne déclenchent aucune relecture immédiate.

## Compagnon Android de recette

Config → Jade pour Android propose l’APK signé quand le profil privé du poste en contient un. Le client ouvre le salon dans le navigateur habituel et ajoute un widget, des raccourcis et un brouillon depuis le partage Android.

DEV-044. Version 0.1.0, numéro 1. Compilation Java, vérification des destinations, DEX, signature V2 et alignement validés. Le binaire de 33 439 octets reste dans le profil privé du poste. Dans Chromium, la sélection du Chat à l’ouverture, la préservation du brouillon, le collage au toucher, les vues Rappels et Config, la copie de l’adresse et le téléchargement à empreinte identique sont vérifiés. La passerelle refuse un fichier modifié. Quatre suites mobiles passent.

Vérifier l’installation, la reprise et le widget sur le Redmi. Les autorisations audio, le rendu et les notifications restent gérés par le navigateur. Les compléments natifs restent dans DEV-044.

## Clôture des longues conversations Live

Le mobile et Discord enregistrent les échanges Live par lots ordonnés de 16 au maximum. Chaque lot conserve la même personne et le même fil. Après écriture en mémoire, une transaction du journal confirme les paires et inscrit les éventuels candidats à la curation. Une reprise conserve les identifiants.

La CI Windows avait dépassé le délai de nettoyage de la conversation de dix tours. Après relance, le contrôle est passé avant même cette optimisation. Sur le même PC, dix paires artificielles sont passées de 33 à 6 ouvertures SQLite (3,00 s puis 0,41 s). Un essai avec 17 paires a confirmé deux lots, 17 reçus et aucune session en attente. Sur 26 tests ciblés réussis, une coupure simulée après écriture de trois tours mais avant confirmation a laissé trois paires, trois candidats et aucun doublon après reprise.

Les chronométrages isolés concernent la clôture, dépendent du disque et ne mesurent pas la latence de la voix. Le stockage sans conservation garde son parcours distinct.

## Revenir à une version de recette qui démarre

Le Run PyCharm mémorise deux révisions propres de develop après ouverture effective du salon. La configuration mobile et la page de secours proposent de reprendre la précédente. Le moteur de repli utilise un export éphémère, sans changer de branche ni modifier les données.

30 tests Python et le scénario Config réussis. Une révision réelle a passé le préflight Discord et mobile avec 104 fichiers de modèles reliés sans copie. Sur un dépôt de travail artificiel, un moteur local minimal testé dans un Job Windows a quitté au démarrage. La révision précédente a repris le port, la suivante a corrigé le démarrage et le retour manuel a également réussi.

Les dépendances, les modèles et le schéma mémoire doivent être compatibles. Le contrôle de disponibilité porte sur le salon. Une défaillance distante de Discord ne déclenche pas ce mécanisme.

## Reprendre un sujet sur le bon support

Jade peut consulter le fil de son interlocuteur sur le support demandé et retrouver une décision ou une question ouverte, sans recopier une session ni exécuter ses anciennes actions. Le ton peut suivre le dernier échange correspondant tant qu’il reste actif. La recherche française rapproche les accents et écarte les liens fondés sur le seul prénom et le canal.

Le contrôle lexical hors ligne combinait deux personnes, deux comptes associés pour la première, cinq échanges sur quatre supports, deux souvenirs et des sujets absents. Premier résultat ou abstention attendue sur 6/14 questions avant et 14/14 après. Le total des extraits est passé de 3 425 à environ 1 440 tokens o200k, avec un maximum de 138 contre 432. Sur 12 formulations supplémentaires, les 12 premiers résultats étaient corrects mais deux cas ajoutaient des hypothèses par prénom et plateforme. Les deux associations parasites ont disparu après correction. Le jeu sert au développement et ne prédit pas la qualité en conversation réelle. Aucun service de génération ni d’embeddings distant. Essais de délégation simulée dans les deux Live, de conservation, de révocation, de contrôle de durée et de plafond. Le dernier tour observé reste prioritaire sur une clôture Live tardive.

La recherche de fil travaille sur les 48 derniers échanges du ou des supports retenus des dernières 24 h, par groupes de trois sur le même support et le même salon. Chaque extrait porte sa provenance et son état de diffusion. Le modèle interprète les décisions et les questions. Aucun jugement d’écoute humaine, aucune fusion des comptes.

Le contrôle logiciel de la voix passe en REC-070. Les tests PCM16 confirment les gains sur un signal faible, la limitation douce des crêtes, une durée identique et l’original non amplifié pour les observateurs. Les trois parcours JavaScript vérifient le client Live, la persistance des préférences et la configuration. Les réglages validés restent en place. L’écoute à volume système constant est à faire par le propriétaire.

## Reprise du fil et observations tardives

Une reprise par canal conserve le dernier échange observé dans les 24 heures et jusqu’à deux notes du même interlocuteur. Pour les rattacher, Jade exige une origine de message commune ou deux termes de sujet partagés. Les mentions techniques de diffusion restent visibles sans peser dans le choix du sujet.

La CI de `907cfec` a révélé une date fixe périmée dans trois cas et une association absente en reprise intercanal. Dates relatives pour les échanges récents, attentes du corpus inchangées. Dix tests ciblés passent. Le corpus sélectionne ses 22 éléments attendus sur 24 cas sans erreur. Deux séries distinctes de 14 et 12 demandes retrouvent le sujet ou s’abstiennent sans élément superflu. Aucun appel de modèle.

Un échange de 25 heures enregistré maintenant reste consultable en mémoire, hors de la reprise immédiate. Le corpus synthétique mesure la sélection, la formulation parlée reste à écouter.

## Jade observe ses canaux à la demande

Une question sur la disponibilité des canaux peut déclencher `runtime_health` avec `target=channels`. Les réponses indiquent l’heure, les connexions réelles, la lecture Discord, le choix Live ou classique, les motifs de repli et les états micro et session mobile. Le diagnostic général inclut la même observation.

22 tests ciblés de réglages et de sessions, puis 3 contrôles de disponibilité multicanale dont une répétition. Un serveur HTTP local éphémère a signalé successivement arrêté, ouvert et arrêté à travers la vraie action. Une panne simulée du client texte ne masque pas les autres canaux. Aucun appel de fournisseur.

Une préférence mobile non encore chargée est inconnue. La lecture active, une socket IRC ouverte ou le processus de rendu en cours ne prouvent ni écoute, ni livraison, ni affichage physique.

## Actions sur le PC et le téléphone

Jade peut signaler les ressources du PC, demander à Windows d’ouvrir les dossiers du projet et de sa documentation ou proposer un itinéraire et une playlist YouTube sur le téléphone. Les actions suivent la demande du propriétaire reconnu. Les liens ne s’ouvrent qu’au toucher et expirent en 90 secondes.

12 contrôles Python du téléphone, du serveur et des capacités, puis 3 contrôles de délégation Live dont les deux transports. Trois suites JavaScript. Dans Chromium mobile, deux messages simulés avec audio synthétique, une carte fermée, une touchée et deux fins de lecture. Navigation externe interceptée pour le test. Vérification réelle de la RAM et du volume du projet sous Windows.

L’Explorateur est doublé pour ne pas déplacer la fenêtre de travail du propriétaire. La reprise par les applications du Redmi reste à observer. Aucun appel de modèle, aucun accès générique aux fichiers ou aux applications.

## Parties commentées et repères à revoir

Le propriétaire peut confier le score à Jade. Les participants consultent le classement, le déroulé et les repères suggérés. Les annonces faites dans les conversations existantes alimentent une feuille commune persistante sans écoute annexe.

Six tests Python sur parties, délégation Live, contexte et disponibilité des outils. Simulations de mise à jour concurrente sur deux supports, reprise, refus d’un doublon, résultat final, corrections, égalité, changement de tête, repères, historique et comptes distincts.

Le temps est relatif à la réception des annonces. Aucun enregistrement ou déclenchement de diffusion. La liaison avec les événements d’un jeu reste ouverte.

## Saisons et regards dans les trois pièces

Le salon et la cuisine réutilisent les 96 paysages approuvés. L’image passe derrière les montants des 24 vitres supplémentaires. Lampes, sol et surfaces prennent une lumière distincte. Un repère du décor r21 peut recevoir un regard selon le déplacement et le zoom du modèle.

Dans Chromium, 192 sélections contrôlées sur les deux pièces, points transparents sur les traverses et les objets de premier plan, points couverts dans les vitres. Vérification des captures au printemps en journée et en hiver enneigé la nuit. Contrôle du mouvement sous orage, de la préférence de réduction et du passage en AR. Huit suites JavaScript et quatre tests Python passent. Un navigateur séparé a chargé le véritable r21 et confirmé un regard vers la fenêtre, un hochement et une posture, sans entrée audio.

Reste à valider sur téléphone le confort de lecture des décors, les transitions, le coût de rendu, le positionnement du regard en portrait et au zoom. Les repères désignent les objets de l’illustration. Ils ne donnent pas accès à la caméra.

## Une réponse courte après une question de Jade

Dans le groupe Discord, Jade reconnaît une réponse directe à sa question livrée, même sans deuxième appel par son nom. Même personne, même salon et tour suivant uniquement. La fenêtre expire après 12 s à l’oral et 45 s à l’écrit. Un aparté ou une intervention d’un tiers la referme. Une résolution sans demande supplémentaire écarte la prise de parole spontanée. Les interventions ambiantes restent à 20 %.

Classique, synthèse anticipée et GPT-Live confirment la lecture à la fin du son. En texte, seule la dernière partie effectivement envoyée peut ouvrir une question. Le repère mémorisé décrit la forme de réponse attendue. Aucune nouvelle interrogation de modèle. 136 tests ciblés réussis, dont le flux audio GPT-Live fractionné et les messages de groupe. 40 vérifications après ajustement, dont la syntaxe des scripts mobiles. Deux séries synthétiques locales de 32 et 24 dialogues ont fait apparaître six réponses courtes manquées. Après ajustement sur ces mêmes exemples, 27 réponses reconnues sur 27 et 0 fausse adresse sur 29. Ce résultat mesure les exemples de travail uniquement.

Une question ouverte, une transcription absente ou un changement de conversation ambigu conservent l’arbitrage existant. Reste à écouter une discussion réelle et à travailler les réactions silencieuses. La vérification de syntaxe Node peut attendre 30 s au démarrage après un délai de 10 s dépassé sur le runner Windows.

## Compatibilité du reçu vocal

Le reçu de lecture Discord garde son point d’entrée historique avec une indication de dialogue facultative. Les lecteurs qui n’en fournissent pas peuvent confirmer la lecture comme auparavant.

La CI a relevé un appel au nouveau point d’entrée sur deux lecteurs de test qui implémentent uniquement l’ancien contrat. L’extension appelle désormais le reçu historique. Les tests existants restent inchangés.

Seule une lecture confirmée peut ouvrir une réponse attendue.

## Lire une capture sur le PC depuis le Chat

Le lecteur local estime les couleurs et lit le texte d’une image choisie sur le téléphone. La première lecture ne fait aucun appel au modèle. Une deuxième action prépare un brouillon modifiable avec l’extrait et la question, sans envoi automatique ni écrasement du texte en cours.

Moteurs français et anglais trouvés sur le PC. Vérifications avec le moteur Windows réel sur une capture synthétique française, environ une seconde pour l’opération seule. 62 tests Python pour le salon, les composants et l’export, 3 suites JavaScript. Chromium de 320 à 430 px avec serveur local, conversion JPEG, texte accentué et heure retrouvés dans le brouillon. Une seule requête image et aucune requête de dialogue. Le rendu de l’avatar est isolé de cet essai.

Le modèle ne voit pas les pixels. Ce lot couvre la lecture dans le Chat du téléphone, sans perception d’objets ni analyse visuelle payante. Reste à essayer une vraie photo du téléphone, notamment une capture dense.

## Réduire le travail audio et relier une phrase interrompue

La retranscription déjà reçue peut raccorder le début de la phrase au segment immédiatement disponible du même intervenant. Deux fragments maximum dans la limite de vingt secondes. Transcription inchangée pour une vraie stéréo, canal mono unique si duplication exacte et réduction du silence numérique final. La conversion GPT-Live conserve le même filtre avec une voie accélérée via NumPy lorsqu’il est présent.

140 tests de voix et de réception, puis 28 contrôles ciblés après raccordement des deux segments au même flux Live. Sur le PC, signal synthétique de trois secondes en trames de 20 ms, temps de traitement cumulé de 568 à 15 ms sur ce passage. Le WAV de trois secondes suivi de 380 ms de silence passe de 649 004 à 299 564 octets. La sortie du filtre est identique octet par octet pour cinq découpages d’un signal aléatoire avec silence. Le chemin de secours sans NumPy est également vérifié.

Il n’y a pas d’attente supplémentaire ni d’inférence spéculative. La reprise concerne Discord classique et l’admission en groupe Live. Elle est conservatrice et ne garantit ni la qualité de la transcription ni le délai réseau. Le Live solo reste direct.

## Bilans locaux à la demande

Dans Config ou par la conversation, le propriétaire peut lancer un diagnostic des composants et un inventaire de la mémoire et du code. Les bilans se consultent sur les canaux associés, avec étapes confirmées, pause, reprise et annulation. Aucun appel IA pour exécuter un bilan.

Essais hors ligne avec mémoire synthétique. Le parcours du Live mobile à Discord retrouve le même diagnostic. Les 36 tests des actions et missions, les 11 vérifications ciblées complémentaires (périmètres partiellement communs) et trois suites JavaScript sont passés. Dans Chromium aux largeurs 375 et 320 px, l’inventaire réel du code bloquait sous Windows quand Git héritait de l’entrée du lanceur. Après isolation de cette entrée, les deux bilans se terminent, restent consultables et ne déclenchent aucun envoi vocal ou écrit. Pic du groupe de test de 284 Mio, CPU plafonné à 12 %.

DEV-072 reste partielle. L’utilisateur peut demander les deux bilans sans attendre une IA locale. Le planificateur général, les routines DEV-073 et les opérations à coût variable restent hors de cette réalisation. Les tests de transport utilisent des doubles du modèle. La qualité de l’interprétation orale reste à observer.
