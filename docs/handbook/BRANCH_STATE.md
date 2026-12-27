# État de develop — fonctionnalités codées

Lire le tableau ci-dessous pour connaître les fonctions présentes. Pour préparer une modification, ouvrir le [guide de reprise](AI_HANDOFF.md) et la [backlog](../backlog/README.md#reprise-prioritaire). La [synthèse du 22 décembre](../operations/handoffs/2026-12-22-codex-reprise.md) sépare les contrôles réalisés des essais encore ouverts.

## Fonctions présentes

| Domaine | État observé dans le code |
| --- | --- |
| [Gestuelle du corps r21](../../jade-modeling/gestures/README.md) | Six gestes en classique et Live, indépendants du visage. Lecteurs Web et Android 2.9.3 sur le modèle v60. [Flexion du coude et plis par matière](../operations/handoffs/2026-12-26-codex-bras.md). [P1 pour les 18 suivants](../backlog/GESTUELLE.md). Essais physiques dans REC-071. |
| Lancement | `main.py --all-channels`, launcher Windows, préflight, tous les connecteurs en une instance, sans choix de plateforme |
| Orchestration | Dispatcher borné, générations/diffusions séparées, un tour par historique et rejet des nouveaux tours classiques d'un fil réservé |
| Discord | Texte, MP, vocal Live ou classique PCM/STT/TTS, sessions, anti-écho et reconnexion. Classifieur social hybride facultatif avec budget séparé. L’arrivée au salon vocal conserve la mise à jour de présence et n’envoie plus de salut. |
| Twitch | IRC entrée/sortie, reconnexion/PING, un seul tour à la fois, solo actif 100 %, groupe 30 % et interpellations directes |
| Dialogue | `prompt_chat.txt` et modèle configurable. [Répartie et longueur des réponses](../operations/handoffs/2026-12-26-codex-repartie.md) communes au texte, au vocal et au Live. La reprise des échanges et la sélection du contenu envoyé sont distinctes. Le [budget de contexte](../architecture/GESTION_CONTEXTE.md) réserve la place des outils et de la réponse. [DEV-121](../operations/handoffs/2026-12-20-codex-fil-conversations.md) distingue interlocuteurs, sujets, décisions, pistes et questions. |
| Mémoire volontaire DEV-012 | L'outil facultatif natif `jade_save_memory` est disponible au LLM conversationnel sur profil mémoire actif, y compris en streaming vocal. Jade choisit de ne rien écrire ou de proposer L2 (ordinary, 365 j) / L3 (Core, sans purge automatique) ; SQLite vérifie identité, consentement, preuve et périmètre, et renvoie un statut avant la réponse finale. Aucune requête LLM supplémentaire si aucun appel ; une continuation en cas d'action. Les résultats de la curation asynchrone préexistante restent indépendants et ne sont pas réinjectés au LLM. DEV-012 est close. |
| Demandes explicites de souvenirs | Le propriétaire authentifié peut imposer une écriture ordinaire L2 en texte ou en voix. Jade décide de ses Core Memories. |
| Mémoire | SQLite v9 privée. Jade recherche et restitue les souvenirs L1/L2/L3 depuis tous les canaux avec provenance. La reprise automatique reste liée au compte et au salon. L1 brut 7 jours, fenêtre de reprise 24 h, L2 ordinaire 365 jours et Core sans purge temporelle. L’injection au modèle sélectionne le contexte pertinent. |
| Identités | Le micro PC, Android jumelé et le salon Web privé partagent le profil propriétaire. Discord inscrit les comptes vérifiés en serveur, en vocal et en MP. Twitch conserve l’activation manuelle. Une liaison confirmée par code de 5 min rapproche les profils pour l’écriture. Les suppressions restent ciblées et vérifient les droits de l’identité. |
| Discord MP | Mise en cache bornée des canaux privés entrants. Une réponse livrée peut entrer en mémoire selon le profil. Le propriétaire a validé l’écrit Discord dans REC-002. |
| Mobile | [Android natif](../../android/jade/README.md) et [salon Web](ACCES_MOBILE.md) rejoignent le PC via Tailscale Serve. Texte, voix classique, GPT-Live, r21, rappels et suivi des dépenses. Les notifications et les mises à jour diffèrent selon le lecteur. |
| [Carré long r21](../../jade-modeling/hair/README.md) | Web et Android 2.9.5 (34). Douze brins libres et quinze zones de volume, dont sept à l’arrière. Correction de la frange en rotation conservée. [Essais et limites](../operations/handoffs/2026-12-27-codex-nuque.md). REC-055 ouvert pour le téléphone. |
| Apparence | Le [Dressing](../operations/handoffs/2026-12-21-codex-dressing-pieces.md) compose les pièces, les bijoux et les [barrettes](../operations/handoffs/2026-12-22-codex-rose.md) sur le [r21 v60](../operations/handoffs/2026-12-22-codex-socquettes.md). [Jade distingue port et proposition](../operations/handoffs/2026-12-22-codex-apparence.md). Coiffure, déplacements, respiration et sous-titres dépendent du rendu affiché. |
| Internet | [Lecture Web](../architecture/LECTURE_WEB.md) dans les conversations, y compris Live. Les pages dynamiques dépendent du navigateur disponible sur le PC. Une vérification humaine peut demander une intervention. |
| Suivi du bot | [Lecture seule](../operations/handoffs/2026-12-04-codex-suivi-hyperliquid.md) en texte et en voix. Statut, stratégies, actifs, positions, PnL du compte, âge du relevé et des cotations. |
| Audio | OpenAI STT/TTS. Le mode classique utilise par défaut `shimmer` à 1,25×, pitch optionnel via FFmpeg Rubber Band et pool Realtime WAV/PCM. Le propriétaire utilise Friponne rapide pour GPT-Live. |
| Émotions | Dix intentions et vingt gestes r21, deux variantes par intention, prosodie et synchronisation de la bouche. REC-053 et DEV-057 validées. Les évolutions du corps ont leur propre suivi. |
| Préfiltrage économique | Salutations routinières et doublons écartés avant la curation groupée ; coût exact par composant encore à instrumenter. |
| Observabilité | Jalons `jade.latency` configurables, et **réservations de dépenses USD estimatives** pour la classification sociale en SQLite. Les campagnes REC-010/046 sont annulées et Done à la demande du propriétaire le 29/11 ; aucun relevé de coût réel, de latence ou de batterie n'est validé par cette clôture. |
| Démonstrations | Démo Express simulée et console hors ligne du moteur. La fenêtre autonome Windows charge le r21. |

## Limitations fonctionnelles actuelles

1. **Routage :** Discord/HTTP écrits ne déclenchent plus de TTS ni de hotkey VTS. Depuis la décision du 29/11, Twitch écrit répond oralement sur le lecteur local par défaut, sans IRC ni Discord. Le fallback vocal Discord n'utilise plus ffplay local et masque ses sous-titres OBS partagés. MP et sources privées restent exclus des sous-titres OBS. Le routeur central multi-audience et le filtrage du rendu 2D restent à développer ; recette mixage OBS nécessaire.
2. **Streaming :** Discord vocal utilise le PCM progressif (session autorisée) même si ffplay est disponible pour le micro PC ; le mode phrases reste opt-in, mais le fallback WAV Discord vocal ne joue plus en local. Le hotkey VTS ne retarde plus le début de voix standard.
3. **Concurrence.** Plusieurs fils peuvent progresser. L’ordre dans chaque fil reste contraint et les sorties vocales classiques PC et Discord partagent une file. [Orchestration](../architecture/ORCHESTRATION_CONCURRENT.md)
4. **Mémoire.** Distinguer recherche sur les niveaux L1 à L3 et reprise du fil courant. Les écritures et les suppressions vérifient l’identité. Le travail restant sur les associations est décrit dans DEV-070 et DEV-071.
5. **Mobile.** REC-047 est validée. Un succès WebRTC sur le Web ne suffit pas pour conclure sur l’application Android native. Vérifier la version installée avant de comparer les lecteurs.
6. **Graphique.** REC-067 suit le raccordement du r21 en conditions réelles. Les anciens profils r20 et VTube Studio ne définissent pas le rendu courant. La perception des mouvements récents sur téléphone reste à qualifier dans REC-071.
7. **Modèle IA :** Luna demeure la valeur de configuration par défaut du parcours classique ; le moteur conversationnel Live Realtime est intégré séparément. La configuration privée et les accès fournisseur déterminent les modèles effectivement utilisables.
8. **Installation :** les ports, SDK, comptes et ressources effectifs sont fournis par le PC et sa configuration privée ; le code n'est pas un inventaire des secrets du poste.

## Références sans duplication

[Manuel](README.md) · [architecture](TECHNICAL.md) · [atlas des parcours](../architecture/atlas-fonctionnel-2026-11-16/README.md) · [passation dialogue](../history/gpt6-jade/DIALOGUE-LOW320-HISTORIQUE-PARTICIPATION-20261115.md) · [backlog prospectif](../ameliorations/README.md).

Les PR, audits et CI antérieurs sont conservés dans [`docs/history/gpt6-jade/`](../history/gpt6-jade/) et [`docs/history/conversations/`](../history/conversations/). Ils conservent leur date historique, sans se substituer à ce document ou au code actuel. Les passations actives des agents figurent dans [`docs/operations/handoffs/`](../operations/handoffs/).

## Historique des évolutions

Les sections suivantes décrivent les livraisons à leur date. Certaines mentionnent un ancien lecteur, une version de rig remplacée ou une recette désormais terminée. Pour un arbitrage, vérifier la carte et les sources de la branche.

## Assemblages du dressing · 22 décembre 2026

[Android 2.8.1 et salon Web](../operations/handoffs/2026-12-22-codex-socquettes.md) · Le revers des socquettes entoure la cheville. Les chaussures couvrent le pied et restent sous le pantalon. Les Salomés laissent voir le tricot. Le pantalon reste entier avec la ceinture ou le nœud rose. Contrôle du téléphone en attente.

## Rose poudré et barrettes · 22 décembre 2026

[Android 2.8.0 et salon Web](../operations/handoffs/2026-12-22-codex-rose.md) · La tenue rose se compose pièce par pièce. Deux barrettes fonctionnent sur chaque coupe et peuvent être enlevées. Le téléphone du propriétaire reste à vérifier.

## Mouvement du r21 et sous-titres du téléphone · 22 décembre 2026

[Android 2.7.2 et salon Web](../operations/handoffs/2026-12-22-codex-dynamique-r21.md) · Le buste suit le torse du r21 dans ses différentes poses. Le déplacement au doigt, la secousse et les gestes volontaires produisent un mouvement amorti sur tous les hauts. La respiration reste plus discrète. Le ressenti sur téléphone reste à confirmer dans REC-071.

[Android 2.7.1 et salon Web](../operations/handoffs/2026-12-22-codex-sous-titres.md) · Les dernières lignes de la bulle restent visibles au même endroit dans toutes les pièces. Les menus du Dressing passent devant. Android garde le texte pendant une lecture longue. [Depuis Android 2.9.2 et sur le Web](../operations/handoffs/2026-12-26-codex-synchro-sous-titres.md), le Live mobile transmet les fragments sans attendre chaque écriture du journal. Android ignore les renvois identiques et suit la fin de la voix. Le salon Web suit la reprise de parole dans un même segment. La vérification sur téléphone reste dans REC-066.

## Jade pour Android 2.7.0 et salon Web · 22 décembre 2026

Le [Dressing à la voix](USER_GUIDE.md#choisir-une-tenue) accepte des choix groupés, à l’écrit, en vocal classique et par délégation Live. La lecture générale du corps peut joindre les dessins r21. Jade distingue les pièces portées, la fiche du dessin disponible sur le PC et les propositions. L’interrupteur s’appelle désormais **Local**. Le buste et les panneaux des vêtements suivent la pose et les gestes. Voir la [passation 2.7.0](../operations/handoffs/2026-12-22-codex-apparence.md). REC-071 reste à valider sur téléphone.

## Jade pour Android 2.6.1 et salon Web · 22 décembre 2026

[Activer la tenue locale](../operations/handoffs/2026-12-22-codex-option-locale.md) contrôle la visibilité de Local dans Config et les trois listes de vêtements du Dressing. Chaque client conserve le réglage, actif par défaut. La désactivation rétablit le dernier choix public si Jade porte une pièce locale.

## Jade pour Android 2.6.0 et salon Web · 21 décembre 2026

Dans **Dressing → Tenue**, hauts, bas et détails se combinent avec les chaussures, la coupe et plusieurs bijoux. Le cœur propose aussi un retrait sans l’appliquer. Jade peut [comparer ses looks](USER_GUIDE.md#choisir-une-tenue) à partir des pièces signalées et des rendus du r21. Une fiche par dessin décrit Local sur le PC. La [passation 2.6.0](../operations/handoffs/2026-12-21-codex-dressing-pieces.md) détaille les contrôles et les limites. REC-071 reste ouverte sur téléphone.

## Jade pour Android 2.5.0 et salon Web · 21 décembre 2026

**Accueil → Dressing** propose les [essayages sur la scène 2D](USER_GUIDE.md#choisir-une-tenue). Le cintre est discret en mode normal. Le plein écran ouvre directement les quatre catégories. Les commandes de Config restent synchronisées, les chaussures et bijoux peuvent suivre la tenue ou conserver le choix local. [Passation et limites](../operations/handoffs/2026-12-21-codex-essayages.md). La recette sur téléphone reste ouverte.

## Jade pour Android 2.4.6 · 21 décembre 2026

La version 2.4.6 (code 20) améliore [la réponse des vêtements et des cheveux aux secousses](../operations/handoffs/2026-12-21-codex-inertie-secousse.md). Le mouvement au doigt sert de référence. La vérification visuelle sur téléphone reste ouverte.

## Jade pour Android 2.4.5 · 21 décembre 2026

Le [r21 v58](../operations/handoffs/2026-12-21-codex-tenues-dynamiques.md) anime les tenues avec un seul modèle. Le gilet testé dans la version précédente remplace Cozy hiver. Les réglages du comparatif ci-dessous concernent les anciennes versions.

## Jade pour Android 2.4.4 · 21 décembre 2026

Sur l’accueil et en plein écran 2D, la vitesse d’un déplacement de Jade au doigt et les secousses du téléphone alimentent la physique Cubism des mèches et des vêtements animés. La position reste celle choisie au relâchement. Dans **Test dynamique**, les profils A1, A2 et B réagissent aussi aux gestes manuels. Un déplacement effectif ou une nouvelle secousse reprend la main sur le rejeu. [Passation](../operations/handoffs/2026-12-21-codex-inertie-gestes-android.md)

## Jade pour Android 2.4.3 · 21 décembre 2026

**Config → Apparence → Tenue → Test dynamique** ouvre les trois variantes de l’[étude du gilet](../../jade-modeling/recherche/hiver-v57/README.md). B est présélectionnée pour le premier essai. Le téléphone peut rejouer les appuis, puis revenir à la tenue précédente. Les tenues courantes, leurs valeurs et l’offre privée restent indépendantes de ce choix. Le salon Web et le modèle VTube Studio gardent leur fonctionnement actuel. [Passation](../operations/handoffs/2026-12-21-codex-test-dynamique.md).

## Jade pour Android 2.4.2 et salon Web · 21 décembre 2026

**Accueil → Décor → Dressing** ouvre la pièce sous les combles. Jade peut aussi s’y rendre par `room_set`, y compris via une délégation GPT-Live. Le r21 y garde son cadrage debout. Sous l’applique, les particules suivent **Animations du décor**. Le temps extérieur reste consultable sans modifier la pièce. [Passation](../operations/handoffs/2026-12-21-codex-dressing.md).

## Jade pour Android 2.4.1 et salon Web · 21 décembre 2026

**Accueil → Chat → Rappels → Config**. Le r21 v57 s’ouvre directement avec les réglages de coiffure et de tenue enregistrés. Le sélecteur de modèle a été retiré de Config. Jade connaît les libellés **Longs ébouriffés** et **Carré fleuri**. **Cozy hiver** conserve la valeur 3 du catalogue public. [Guide](USER_GUIDE.md#choisir-une-tenue) · [Passation](../operations/handoffs/2026-12-21-codex-navigation-apparence.md).

## Jade pour Android 2.2.1 · 20 décembre 2026

La [parure r21 v52](../operations/handoffs/2026-12-20-codex-parure-v52.md) remplace celle de la v51 dans [Config → Tenue](USER_GUIDE.md#choisir-une-tenue). Le choix et le paramètre enregistrés restent inchangés. La nouvelle source conserve la robe verte et la robe rétro gothique. L’application continue à proposer trois tenues et deux coiffures.

## Jade pour Android 2.2.0 · 20 décembre 2026

La 2.2.0 signée a été proposée dans Jade après intégration de [la PR 80](https://github.com/goldaj/jade-vtuber/pull/80) et vérification sur Android 13 émulé. Le profil de distribution a été relu. La confirmation sur le téléphone du propriétaire reste ouverte. Les deux branches permanentes sont `main` et `develop`.

Sur `develop`, la [même application](../../android/jade/README.md) conserve les mises à jour et l’éclairage AR de la 2.1.0 et ajoute les trois tenues du modèle r21 v51. Choisir [Config → Tenue](USER_GUIDE.md#choisir-une-tenue) une fois Jade actuelle chargée. La sélection est locale et indépendante de la coiffure. Le modèle 3D en AR garde sa tenue propre. [Intégration des branches et méthode de livraison](../operations/handoffs/2026-12-20-codex-jade-unifiee.md).

## Tenues Live2D · 20 décembre 2026

Le [lot ART-017](../operations/handoffs/2026-12-20-codex-tenues-live2d.md) apporte la source éditable r21 v51 et trois tenues sur `develop`. Le sélecteur manuel est dans [Config → Tenue](USER_GUIDE.md#choisir-une-tenue). Le Web, le PC et les fichiers VTS ont été contrôlés localement. Android a été compilé sans signature. Ce lot ne déploie ni serveur ni mise à jour sur téléphone. La recette animée et la généralisation au-delà de Jade sont différées.

## Fil des conversations · 20 décembre 2026

Sur `develop`, Jade peut retrouver les échanges d’un même interlocuteur sur un sujet, distinguer sa propre proposition de ce qui a été adopté et repérer un point en suspens. En cas d’ambiguïté, elle doit demander seulement la précision nécessaire. [Exemples dans le guide](USER_GUIDE.md#reprendre-un-sujet-avec-jade) et [preuves DEV-121](../operations/handoffs/2026-12-20-codex-fil-conversations.md). La validation du propriétaire sur la recherche Web couvre la version `675425b`. `main` reste à `ab666b5`.

## Recherche Google et contexte des outils · 20 décembre 2026

Sur `develop` après `ab666b5`, Jade lit les réponses directes et les liens Google, puis les sources qu’elle décide d’ouvrir. Le lecteur suit davantage de pages dynamiques. Un tour chargé en outils peut utiliser quatre fois le budget de départ. Le moteur de recherche configuré reste disponible en secours. [État, preuves et limites](../operations/handoffs/2026-12-20-codex-contexte-web-dynamique.md) · [Utilisation et vérification](INSTALLATION.md#vérification-google-sur-le-pc). La référence `main` reste à `ab666b5`.

## Lecture du Web et version de référence · 20 décembre 2026

Le propriétaire a [validé le fonctionnement du lecteur Web](../operations/handoffs/2026-12-20-codex-lecture-web.md#validation-du-propriétaire) sur `develop@5a9600c` et autorisé la mise à jour de `main`. REC-072 est clôturée. Les évolutions continuent sur `develop`.

Le dialogue commun et les délégations GPT-Live mobile et Discord utilisent le même lecteur. Ouvrir une URL ne dépend pas de la clé de recherche. Le lecteur conserve les extraits par fil, parcourt les liens et passe à Chromium si le texte dépend du rendu. [Installation et limites](INSTALLATION.md#lecture-du-web-sur-le-pc). Le service enregistré dans le processus Jade reste sur le PC. Les PDF, la reprise de lecture, la comparaison, les captures, la veille et les revues GitHub sont décrits dans [le guide du lecteur](../architecture/LECTURE_WEB.md). Sur cette version de référence, la recherche passe par Tavily ou par SearXNG sur le PC. Une veille ajoutée explicitement consulte sa source en arrière-plan tant que le lecteur est actif. Les modifications de code et créations de PR par Jade restent dans DEV-120.

## Jade pour Android 2.1.0 · 20 décembre 2026

L’[application native](../../android/jade/README.md) adapte l’éclairage du modèle 3D à la scène vue par la caméra. Le serveur privé conserve le même protocole. Après cette mise à niveau, le téléphone peut installer les versions suivantes depuis Jade, avec une préparation automatique dès Android 12. [DEV-044 et essais](../operations/handoffs/2026-12-20-codex-android-lumiere-maj.md) restent ouverts pour la validation sur Redmi.

## Jade pour Android 2.0.1 · 20 décembre 2026

[Installer ou mettre à jour](../../android/jade/README.md) depuis le téléphone associé. Le client dessine Jade et les pièces sur Android. Il dialogue avec le PC par HTTPS et WebRTC, sans navigateur intégré. La 2.0.1 reprend le double appui, la veille du micro, la secousse r21, l’état de la liaison Discord et le suivi de la caméra en perspective. Le Live reste au premier plan. La validation sur Redmi reste ouverte dans DEV-044. [Passation](../operations/handoffs/2026-12-20-codex-android-gestes-live-ar.md).

## Bilans locaux à la demande · 16 décembre 2026

Dans Config ou par la conversation, le propriétaire peut lancer un diagnostic des composants et un inventaire de la mémoire et du code. Les bilans se consultent sur les canaux associés, avec étapes confirmées, pause, reprise et annulation. Aucun appel IA pour exécuter un bilan. DEV-072 reste partielle. L’utilisateur peut demander les deux bilans sans attendre une IA locale. Le planificateur général, les routines DEV-073 et les opérations à coût variable restent hors de cette réalisation. Les tests de transport utilisent des doubles du modèle. La qualité de l’interprétation orale reste à observer.

## Réduire le travail audio et relier une phrase interrompue · 16 décembre 2026

La retranscription déjà reçue peut raccorder le début de la phrase au segment immédiatement disponible du même intervenant. Deux fragments maximum dans la limite de vingt secondes. Transcription inchangée pour une vraie stéréo, canal mono unique si duplication exacte et réduction du silence numérique final. La conversion GPT-Live conserve le même filtre avec une voie accélérée via NumPy lorsqu’il est présent. Il n’y a pas d’attente supplémentaire ni d’inférence spéculative. La reprise concerne Discord classique et l’admission en groupe Live. Elle est conservatrice et ne garantit ni la qualité de la transcription ni le délai réseau. Le Live solo reste direct.

## Lire une capture sur le PC depuis le Chat · 16 décembre 2026

Le lecteur local estime les couleurs et lit le texte d’une image choisie sur le téléphone. La première lecture ne fait aucun appel au modèle. Une deuxième action prépare un brouillon modifiable avec l’extrait et la question, sans envoi automatique ni écrasement du texte en cours. Le modèle ne voit pas les pixels. Ce lot couvre la lecture dans le Chat du téléphone, sans perception d’objets ni analyse visuelle payante. Reste à essayer une vraie photo du téléphone, notamment une capture dense.

## Compatibilité du reçu vocal · 16 décembre 2026

Le reçu de lecture Discord garde son point d’entrée historique avec une indication de dialogue facultative. Les lecteurs qui n’en fournissent pas peuvent confirmer la lecture comme auparavant. Seule une lecture confirmée peut ouvrir une réponse attendue.

## Une réponse courte après une question de Jade · 16 décembre 2026

Dans le groupe Discord, Jade reconnaît une réponse directe à sa question livrée, même sans deuxième appel par son nom. Même personne, même salon et tour suivant uniquement. La fenêtre expire après 12 s à l’oral et 45 s à l’écrit. Un aparté ou une intervention d’un tiers la referme. Une résolution sans demande supplémentaire écarte la prise de parole spontanée. Les interventions ambiantes restent à 20 %. Une question ouverte, une transcription absente ou un changement de conversation ambigu conservent l’arbitrage existant. Reste à écouter une discussion réelle et à travailler les réactions silencieuses. La vérification de syntaxe Node peut attendre 30 s au démarrage après un délai de 10 s dépassé sur le runner Windows.

## Saisons et regards dans les trois pièces · 16 décembre 2026

Le salon et la cuisine réutilisent les 96 paysages approuvés. L’image passe derrière les montants des 24 vitres supplémentaires. Lampes, sol et surfaces prennent une lumière distincte. Un repère du décor r21 peut recevoir un regard selon le déplacement et le zoom du modèle. Reste à valider sur téléphone le confort de lecture des décors, les transitions, le coût de rendu, le positionnement du regard en portrait et au zoom. Les repères désignent les objets de l’illustration. Ils ne donnent pas accès à la caméra.

## Parties commentées et repères à revoir · 16 décembre 2026

Le propriétaire peut confier le score à Jade. Les participants consultent le classement, le déroulé et les repères suggérés. Les annonces faites dans les conversations existantes alimentent une feuille commune persistante sans écoute annexe. Le temps est relatif à la réception des annonces. Aucun enregistrement ou déclenchement de diffusion. La liaison avec les événements d’un jeu reste ouverte.

## Actions sur le PC et le téléphone · 16 décembre 2026

Jade peut signaler les ressources du PC, demander à Windows d’ouvrir les dossiers du projet et de sa documentation ou proposer un itinéraire et une playlist YouTube sur le téléphone. Les actions suivent la demande du propriétaire reconnu. Les liens ne s’ouvrent qu’au toucher et expirent en 90 secondes. L’Explorateur est doublé pour ne pas déplacer la fenêtre de travail du propriétaire. La reprise par les applications du Redmi reste à observer. Aucun appel de modèle, aucun accès générique aux fichiers ou aux applications.

## Jade observe ses canaux à la demande · 16 décembre 2026

Une question sur la disponibilité des canaux peut déclencher `runtime_health` avec `target=channels`. Les réponses indiquent l’heure, les connexions réelles, la lecture Discord, le choix Live ou classique, les motifs de repli et les états micro et session mobile. Le diagnostic général inclut la même observation. Une préférence mobile non encore chargée est inconnue. La lecture active, une socket IRC ouverte ou le processus de rendu en cours ne prouvent ni écoute, ni livraison, ni affichage physique.

## Reprise du fil et observations tardives · 16 décembre 2026

Une reprise par canal conserve le dernier échange observé dans les 24 heures et jusqu’à deux notes du même interlocuteur. Pour les rattacher, Jade exige une origine de message commune ou deux termes de sujet partagés. Les mentions techniques de diffusion restent visibles sans peser dans le choix du sujet. Un échange de 25 heures enregistré maintenant reste consultable en mémoire, hors de la reprise immédiate. Le corpus synthétique mesure la sélection, la formulation parlée reste à écouter.

## Reprendre un sujet sur le bon support · 16 décembre 2026

Jade peut consulter le fil de son interlocuteur sur le support demandé et retrouver une décision ou une question ouverte, sans recopier une session ni exécuter ses anciennes actions. Le ton peut suivre le dernier échange correspondant tant qu’il reste actif. La recherche française rapproche les accents et écarte les liens fondés sur le seul prénom et le canal. La recherche de fil travaille sur les 48 échanges pertinents les plus récents des dernières 24 h, par groupes de trois sur le même support et le même salon. Chaque extrait porte sa provenance et son état de diffusion. Le modèle interprète les décisions et les questions. Aucun jugement d’écoute humaine, aucune fusion des comptes.

## Revenir à une version de recette qui démarre · 16 décembre 2026

Le Run PyCharm mémorise deux révisions propres de develop après ouverture effective du salon. La configuration mobile et la page de secours proposent de reprendre la précédente. Le moteur de repli utilise un export éphémère, sans changer de branche ni modifier les données. Les dépendances, les modèles et le schéma mémoire doivent être compatibles. Le contrôle de disponibilité porte sur le salon. Une défaillance distante de Discord ne déclenche pas ce mécanisme.

## Clôture des longues conversations Live · 16 décembre 2026

Le mobile et Discord enregistrent les échanges Live par lots ordonnés de 16 au maximum. Chaque lot conserve la même personne et le même fil. Après écriture en mémoire, une transaction du journal confirme les paires et inscrit les éventuels candidats à la curation. Une reprise conserve les identifiants. Les chronométrages isolés concernent la clôture, dépendent du disque et ne mesurent pas la latence de la voix. Le stockage sans conservation garde son parcours distinct.

## Historique du compagnon Android 0.1.0 · remplacé par la version 1.0.0

Config → Jade pour Android propose l’APK signé quand le profil privé du poste en contient un. Le client ouvre le salon dans le navigateur habituel et ajoute un widget, des raccourcis et un brouillon depuis le partage Android. Vérifier l’installation, la reprise et le widget sur le Redmi. Les autorisations audio, le rendu et les notifications restent gérés par le navigateur. Les compléments natifs restent dans DEV-044.

## Relevé des dépenses et continuité Discord · 16 décembre 2026

Si une connexion tombe pendant le relevé OpenAI, Jade peut relire une fois la même page dans les 18 secondes prévues pour le rapport. En Live, l’intervalle entre deux contrôles tient compte du temps de lecture. Le plafond et la fraîcheur exigée restent en vigueur. Si la collecte échoue encore, la voix classique prend le relais. Les erreurs HTTP et les pages invalides ne déclenchent aucune relecture immédiate.

## Reconnexion avec Authenticator · 16 décembre 2026

La première association se fait sur le PC. Un code à six chiffres ouvre ensuite le salon sur un autre navigateur personnel. La reconnexion est facultative. Le téléphone et le PC peuvent révoquer les accès associés. Aucune association réelle effectuée. Recetter la première association puis la reconnexion sur téléphone. Le [carnet](ACCES_MOBILE.md) demande toujours le jeton manuel pour son propre chiffrement.

## Regard et éclairage de la Jade 3D · 16 décembre 2026

En AR, le regard suit le téléphone de face, la tête accompagne la parole et le modèle reprend la lumière de la pièce. Deux ombres de contact relient ses pieds au sol. Le cap, la position et les gestes choisis restent prioritaires. Vérifier sur Redmi en traversant une zone ombragée, en parlant de côté et en passant derrière Jade. La profondeur, l’assise et les déplacements restent ouverts.

## Dernier échange et fin de lecture mobile · 16 décembre 2026

La PWA signale la réception du texte et, séparément, la fin de lecture d’une réponse classique. **Chat → Dernier échange** affiche la meilleure preuve connue pour chaque réponse, y compris si elle est déjà visible. Le suivi couvre HTTP JSON, le flux NDJSON et le micro WebSocket. La confirmation indique le comportement du lecteur du navigateur. Les niveaux de volume et l’écoute humaine restent inconnus. Le registre de 64 tours est perdu au redémarrage, sans copie des messages ni du son. Live conserve son protocole. Les relevés mensuels OpenAI dépassant huit secondes sont chronométrés sans montant ni contenu dans le journal technique.

## Même paquet Live2D r21 sur Windows et téléphone · 16 décembre 2026

Windows charge les dix paires de mouvements du r21 v50.1 avec le repos natif et la bouche pilotée par l’audio. Le préflight et la PWA partagent la validation des ressources. Le téléphone migre l’ancien choix du modèle une seule fois et peut conserver les cinq fichiers binaires de la livraison publique. REC-067 garde le cadrage en fenêtre visible et le vrai passage Wi-Fi vers données mobiles. Le profil de recette courant continue d’utiliser Discord et la PWA, sans deuxième fenêtre permanente. ART-016 reste ouvert pour le jugement artistique de Surprise.

## Sous-titres de la voix mobile · 16 décembre 2026

Dans Config → Sous-titres de Jade, une option mémorisée sur le téléphone affiche de courts segments au-dessus du micro. Le mode classique suit les fragments joués dans Web Audio. Le Live rapproche les transcriptions de la session et l’activité de la sortie WebRTC. Aucun appel de transcription, de voix ou de dialogue supplémentaire. Le réglage est désactivé au départ. Le découpage est approximatif, surtout avant la fin d’un flux PCM ou si la transcription Live est tardive. Un segment arrivé après la lecture peut rester uniquement dans le chat. REC-066 attend une vérification sur téléphone réel. OBS est inchangé.

## Notre histoire et les préférences passées · 16 décembre 2026

Jade peut consulter les jalons de son histoire commune avec Goldaj, leurs sources et ses anciens goûts. Un classement sur demande pointe vers une mémoire partagée N2 ou N3 existante. Les dates d’événement partielles ou inconnues restent distinctes des dates d’enregistrement. La suppression ou l’expiration de la source retire le jalon de la consultation. Aucun souvenir réel classé pendant les tests. Un jalon nécessite une source déjà enregistrée. Les anniversaires sont des repères consultables, sans création automatique de rappel. Pour une observation N2, la confirmation reste soumise aux preuves du moteur de traits. Le classement ne touche pas aux règles supervisées.

## Retrouver une réponse mobile après une coupure · 16 décembre 2026

Dans Chat, **Dernier échange** consulte le dernier tour mobile enregistré dans les 24 h. Le brouillon et le micro restent inchangés. La lecture indique l’état connu, y compris si la diffusion Live a été interrompue. Elle ne renvoie ni demande, ni voix, ni action. Le téléphone réel reste à vérifier. Les 64 derniers envois texte du processus sont repérés par empreinte. Après redémarrage du serveur, seule la persistance du texte classique est attestée. Les traces Live continuent à utiliser le format et les délais de conservation existants. La relecture est volontaire et nécessite que le serveur soit accessible.

## Suivi des outils et des délégations · 16 décembre 2026

Dans Config → Suivi du contexte → Mesures et coût, Jade distingue les jetons observés, les relevés incomplets, les demandes d’outils, les recherches envoyées et réutilisées, les crédits web connus, les durées d’activité et de veille du Live et les délégations confiées au dialogue ou écartées. Une recherche déjà réussie dans le même tour peut être relue sans nouvel appel. Après une erreur réseau isolée du relevé de dépenses, Discord avance une seule lecture à 30 s, puis reprend l’intervalle habituel. Aucun essai accéléré si un service refuse l’accès ou limite les requêtes. Les seuils de dépense et le mode classique de secours restent en place. La cause précise des coupures observées sur ce poste reste à confirmer par la classe d’erreur désormais journalisée.

## Réservations Live concurrentes sur disque occupé · 16 décembre 2026

Au moment de la réservation Discord, la transaction SQLite peut attendre une seconde au lieu de 250 ms pour relire la part engagée par une autre session. Un échec journalise le code de la base et maintient le repli classique. L’observation reproduit le symptôme. L’ancien journal ne contenait pas le code SQLite qui aurait formellement identifié la cause sur GitHub.

## Temps libre dans la chambre, le salon et la cuisine · 16 décembre 2026

Après 75 secondes de calme, Jade reprend sa lecture, son croquis ou sa pause thé dans la dernière pièce confirmée. L’objet garde sa progression entre les visites. Une conversation l’interrompt et Jade peut dire ce qu’elle faisait, y compris en Live. Les occupations sont simulées, sans livre réel, génération de dessins ni service en arrière-plan. Les cadeaux, le déplacement d’objets et les accessoires tenus en main restent ouverts.

## Requêtes préparatoires du carnet sur Windows · 16 décembre 2026

Le test HTTP du carnet envoie une requête OPTIONS sans corps. Il attend aussi le refus avant de transférer le corps quand les en-têtes ou la charge suffisent à la décision. Le service du VPS et ses limites restent inchangés.

## Regard et gestes volontaires sur r21 et en AR · 16 décembre 2026

Jade peut diriger les yeux, acquiescer, secouer la tête ou relâcher les épaules. `body_motion` superpose un regard, un geste de tête et une posture aux intentions et à la voix. Le serveur distingue la demande, le rendu confirmé, une interruption et une livraison incertaine. Les écrans inactifs ne rejouent rien au retour. L’application réduit aussi la cadence au repos et évite de relire toutes les animations à chaque fichier de r21 demandé. La commande vise les écrans visibles qui annoncent la capacité demandée. Depuis le mobile, elle reste dans le fil de départ. Les articulations des mains et les déplacements libres restent indisponibles. L’amplitude et le naturel sont à juger en situation sur le téléphone.

## Recherches versionnées et registre des prédictions · 16 décembre 2026

Jade peut consulter le code du client, le backlog et les textes versionnés, identifier les ajouts et retraits, conserver des prédictions explicites et réviser un verdict sans effacer l’original. Toutes les actions sont accessibles depuis le registre commun. REC-063 à REC-065 restent à vérifier en conversation. L’interprétation du contenu reste à juger par l’utilisateur. Les documents des autres projets ne sont consultés que s’ils ont été désignés. Les références Git sont locales.

## Carnet de secours à la demande · 16 décembre 2026

DEV-043 avance avec le [carnet de secours](../../ops/jade-notes/README.md). Activer le secours depuis Config sur le téléphone. Si le PC devient inaccessible, le téléphone peut conserver des brouillons de messages et de rappels via le réseau privé puis les reprendre dans le salon. Un seul moteur répond. Le carnet exige Tailscale et le relais disponible. Conversation, Live, modèle et déclenchement des rappels demandent encore le poste. Recette sur le vrai téléphone ouverte.

## Position à la demande et projets dictés · 16 décembre 2026

Jade peut demander une localisation ponctuelle dans le fil mobile. Elle sait aussi reprendre une discussion pour comparer des hypothèses ou rédiger un projet éditable avec titres et listes. La décision appartient au modèle dans le tour existant. Recette Android en REC-061 et essai de projet dicté en REC-062. La sélection du niveau de détail est une consigne au modèle configuré. Elle ne modifie aucun plafond de tokens ni le niveau technique d’effort de l’API.

## Humeur du fil, phrasé et suivi du vocal Discord · 16 décembre 2026

Les réponses diffusées peuvent nuancer le ton du tour suivant. Friponne reçoit un jeu de voix par intention sans toucher au débit. Config → Suivi Discord distingue la préférence activée, la disponibilité réelle et la raison du repli classique. À écouter avec la voix configurée. L’humeur ne change ni les préférences apprises ni la probabilité de réponse en groupe. Aucun seuil financier modifié.

## Choisir la pièce de Jade · 16 décembre 2026

La chambre, le salon et la cuisine sont accessibles par la même décision que la coiffure. Un choix au sélecteur prime sur une réponse réseau antérieure. Le mobile confirme un changement après chargement du décor, sans relancer le micro. DEV-059 et DEV-064 restent ouverts pour les accessoires, tenues et objets. Pour essayer, demander « Et si on allait là où tu prépares ton thé ? », puis choisir le salon pendant le chargement. Vérifier la priorité manuelle et la continuité de la conversation.

## Rappel par échange et évolution des préférences · 16 décembre 2026

Les résumés peuvent retrouver la conversation dont ils proviennent malgré un vocabulaire différent. Une allusion courte peut reprendre le fil précédent. Les avis contradictoires datés restent visibles. DEV-070 et DEV-071 restent ouverts pour évaluer la pertinence des rappels en conversation libre et enrichir les liens thématiques.

## Fin de phrase et délais vocaux · 16 décembre 2026

Sur Discord classique et avant l’admission Live en groupe, une phrase nette peut se terminer après 380 ms de silence, ou 440 ms sur fond sonore. Une hésitation, une voix faible ou une phrase très courte conservent 500 ms. Jade garde jusqu’à 60 ms de début de syllabe. Couper son micro conclut le tour de la seule personne concernée. Les adresses aux autres participants sont distinguées des appels directs à Jade, les interventions spontanées restent à 20 % par défaut. En cas de panne audio mobile, Jade conserve la réponse déjà produite et indique l’indisponibilité de la voix. REC-060 reste à écouter, DEV-096 et DEV-076 continuent pour les invitations implicites et les phrases interrompues.

## Règles et mémoire pendant la conversation Live · 16 décembre 2026

Jade peut consulter le registre de style avec un filtre et des pages de huit règles, même quand les consignes vocales sont pleines. Les délégations appliquent les changements sans plafond arbitraire de quatre corrections. Les écritures Live distinguent succès, attente et échec. La délégation suivante relit les souvenirs persistés pendant la session. Une expression exacte passe avant une correspondance partielle plus récente. Le contrat optimiste du mode classique est conservé. Un résultat déjà prononcé ou une trace déjà transmise ne peuvent être retirés de la voix.  À écouter en situation dans REC-058 et REC-059.

## Placement de Jade dans la pièce · 16 décembre 2026

Après la [PR 78](https://github.com/goldaj/jade-vtuber/pull/78) sur `develop`, la suite du suivi AR de la caméra du salon a été intégrée à `develop` en `ad297d0`. La branche de travail a été supprimée. Jade conserve le modèle 3D livré et le placement tactile. Le [contrôle de l’approche, du recul et du tour de Jade](../operations/handoffs/2026-12-16-codex-jade-presence-ar.md) couvre le navigateur et des images enregistrées. La validation sur le Redmi reste ouverte.

## Réponses courtes ou détaillées · 13 décembre 2026

Sur `develop` depuis `e8e2f20`, Jade privilégie une ou deux phrases et peut développer jusqu’à environ 240 mots à l’écrit comme en vocal. La réserve initiale du dialogue classique et des délégations passe à 4 096 jetons. Les règles de participation restent inchangées. Le contrôle en conversation figure dans [REC-057](../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré). [Passation](../operations/handoffs/2026-12-13-codex-longueur-reponses.md)

## Gestion du contexte et rappel pondéré · 13 décembre 2026

Sur `develop` à partir de `35d5573`, DEV-091 passe en [REC-057](../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré). La sélection du contexte, les repères de travail, les guides d’outils, le rappel pondéré, le moteur multilingue facultatif et le suivi mobile concernent les canaux classiques et GPT-Live. Le panneau se trouve dans **Config → Suivi du contexte**. La validation en vraie conversation et le jugement sur la pertinence restent ouverts. [Passation](../operations/handoffs/2026-12-13-codex-contexte.md) · [Architecture](../architecture/GESTION_CONTEXTE.md)

## GPT-Live sur Discord et mobile · 12 décembre 2026

Jade prépare les consignes avec la voix et le canal sélectionnés. Elle peut répartir les descriptions d’outils entre consignes et contexte technique pour ouvrir la session après un apprentissage supervisé. [Limites et reprise des préférences](../architecture/LIVE_MOBILE.md#jade-outils-histoire-et-mémoire)

## Jade 3D dans le salon AR · 16 décembre 2026

La [version du 16 décembre](../operations/handoffs/2026-12-16-codex-jade-portrait-ar.md) reprend le visage, les cheveux, le drapé et les extrémités d’après r21. Le salon et l’atelier partagent le lecteur des vingt gestes, des poses tenues et de la respiration sur place. Dans l’atelier seulement, **Comparer** présente le portrait et les deux dessins de trois-quarts à côté du modèle orientable. Un export HTML autonome permet de les revoir hors connexion. La [recette sur téléphone](../backlog/JADE_3D_AR_LITE_US.md) reste ouverte.

La [finition de la robe](../operations/handoffs/2026-12-16-codex-jade-doublure.md) raccorde la doublure à la taille et la pièce intérieure aux deux jambes. L’atelier et le salon utilisent le même export animé. La [PR 78](https://github.com/goldaj/jade-vtuber/pull/78) regroupe cette évolution, la respiration et le modèle artistique pour `develop`.

Le bouton AR du salon affiche Jade à 1,30 m avec son modèle artistique de travail, son idle, ses vingt gestes et l'articulation de la voix. Le toucher place les pieds sur le sol. La caméra peut tourner autour d'elle. Le repère du personnage est conservé pendant les pertes de suivi. La dérive, la chauffe et la fluidité en pièce réelle restent à mesurer sur le Redmi Note 13. [Passation et mode d'emploi](../operations/handoffs/2026-12-11-codex-salon-ar-jade.md)

**Recette propriétaire du 30/11/2026 sur develop :** DEV-056 horodatage Done ; mémoire intercanaux, connaissance des capacités, reconnaissance du propriétaire, outils en Live et non-régression des expressions r21 acceptés. 6/31 points de la checklist du chantier validés, 25 encore ouverts ; DEV-067 déjà Done hors compteur. Les autres critères des cartes composites restent à valider. [Checklist](../backlog/02-RECETTE.md#recette-du-chantier-architectural-sur-develop). Aucun changement de code ni de main.

**Validation propriétaire du 30/11/2026 :** DEV-067 (apprentissage supervisé libre en langage naturel) accepté explicitement, CI complète verte sur `62182b9`, intégré sur `develop` avec le lot de correctifs du chantier. Les consignes antérieures exigeant une confirmation ne s'appliquent plus à l'apprentissage supervisé. Les autres recettes restent ouvertes et main n'est pas modifiée. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md#validation-propriétaire-et-intégration-du-30-novembre).

**Arbitrage DEV-067 (30/11/2026) :** apprentissage supervisé en langage naturel à vocabulaire ouvert : Jade crée et modifie des préférences comportementales libres (conditions et exceptions textuelles) avec identifiants stables, historique et annulation. Plus de catalogue fermé de comportements ; contrôles typés techniques conservés. Autorité propriétaire, secrets et invariants hors registre. Persistance SQLite et interprétation classique/Live ; limites de contexte fournisseur, CI et recette réelle restantes. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

**Arbitrage DEV-067 (30/11/2026) :** écriture supervisée naturelle immédiate, sans formule de confirmation, correction/annulation/effacement à tout moment par Goldaj vérifié. Débit vocal global lent/normal/rapide raccordé au TTS classique OpenAI et aux consignes GPT-Live. Réglages globaux inchangés, tiers non autorisés à les modifier. Tests hors ligne ajoutés, validation acoustique réelle restante. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

**Correctif recette apprentissage supervisé (30/11/2026) :** Jade connaît et utilise les opérations feedback_set/feedback_undo/feedback_forget de son outil runtime. Demandes en langage naturel du propriétaire identifié, écritures typées réversibles ; les interprétations ambiguës exigent une confirmation humaine distincte, sans code technique. Lecture publique ; aucune modification de réglage ou de correction imposée par un tiers. Persistance SQLite, actualisation Live aux délégations. Recette réelle et CI à confirmer. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

**Documents de travail (30/11/2026) :** création disponible sur micro PC/Twitch sans livraison automatique. Jade peut lister et relire le texte des nouveaux documents générés pour l'identité vérifiée de création pendant 24 h, y compris depuis un autre compte propriétaire lié. Aucun accès arbitraire au disque, refus des secrets détectés. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

**Arbitrage recette complémentaire (30/11/2026) :** informations internes non sensibles consultables par tous ; seul propriétaire identifié peut imposer des actions autorisées. Les autres demandes sont facultatives. Secrets et mots de passe interdits de divulgation même au propriétaire ; filtrage local des valeurs connues et motifs, limite audio Live natif et secrets non reconnaissables. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

**Arbitrage du propriétaire du 30/11/2026 (recette multicanaux) :** main et develop sont alignés sur le SHA de base `70ac9b3` ; les correctifs suivants sont exclusivement sur chantier-architectural-jade. Registre cognitif, conscience des capacités, outils internes autorisés par identité liée plutôt que par canal, rappels multicanaux et maintien des outils en mode classique non streaming. Validation réelle et arbitrages de livraison encore requis. [Passation](../operations/handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

**Consolidation du 30/11/2026 :** branche de travail `chantier-architectural-jade`, [PR #61](https://github.com/goldaj/jade-vtuber/pull/61) en brouillon. Tous les historiques des cinq branches d'origine sont intégrés ; arbre du merge `b624919` identique à `618e69a`. Aucun changement fonctionnel. [Passation](../operations/handoffs/2026-11-30-chatgpt-consolidation-architecturale.md). PR #60 historique, CI de référence `6134483` verte ; validation indépendante et intégration dans develop restent requises.

**Audit correctif de la branche identité (30/11/2026) :** périmètre inchangé, [passation et anomalies](../operations/handoffs/2026-11-30-chatgpt-audit-branche-identite.md). Livraison vocale non confirmée, négociation, protection de la rétention Live, création incertaine, confirmation d'action en échec et intégrité des transferts/projections de mémoire corrigées ; régressions synthétiques ajoutées. Historique RAM de la voix Discord et validation des observations corporelles également corrigés. CI finale verte sur le SHA de code `6134483` (1 184 tests réussis sous Windows, 1 183 sous Linux, 1 172 en CI économique, zéro échec ; exports et secrets verts). Audit correctif terminé, contre-validation Codex ou propriétaire et intégration encore requises ; aucune fusion ou levée de suspension.

**Branche identité — DEV-078/079, développement publié :** résolution vocale v1 négociée avant synthèse, adaptateurs natifs classique et Live conservés ; corps v1 avec validation des capacités/commandes et résultats, état r21 rapporté unique/ambigu/périmé, aucune confirmation de rendu physique. [Contrat et recette](../architecture/INCARNATION_PORTABLE.md). Tests synthétiques ajoutés ; CI finale verte sur `6134483`, validation distincte encore requise. DEV-001/L2D-01/ART-015/016 et recettes réelles distincts ; aucune suspension levée.

**Branche identité — mode Stream classique :** DEV-089 — commande Config privée /api/stream : OFF par défaut, activée uniquement avec connecteur Twitch et vocal exact, compte Discord lié au propriétaire et présence d'un seul humain dans le vocal. Aucun ID client ni commande LLM. Association invalidée de manière persistante en RAM à la perte de génération/connexion/identité ou changement de participants ; OFF puis ON obligatoire. Capture classique limitée au propriétaire dans le Stream, préfiltrage Discord écrit, refus du Live pendant transition et association (y compris suspendue), clôture native préalable sans modifier le budget ni préférence. La mémoire et les autres canaux gardent leurs règles. Tests du contrôleur et authentification HTTP ajoutés. Limites : routeur WAV, pas de PCM progressif Stream ni recette Twitch/OBS réelle, contrôle UI à tester. DEV-090 est reportée (arbitrage propriétaire du 29/11). Aucun appel payant et aucune fusion.

**Branche identité — DEV-089 en cours :** DEV-089 — premier incrément : OutputRouter exige la liaison du Work pour une origine marquée. Les deux entrées principales ont une sortie Discord exclusive, sans réécriture du locuteur Twitch, ni IRC/ffplay. SpeechOutput réalise une synthèse WAV unique, revalide pendant synthèse et lecture, annule sur révocation et confirme uniquement la lecture du transport. Intention/hotkey et observateur de lecture par tour autorisés pour la session liée. Historique RAM des réponses vocales Stream confirmé après livraison. Discord écrit lié conserve sa réponse texte. Pas encore d'activation Config ni de neutralisation Live ; ne pas activer Stream avant le prochain incrément. PCM progressif et sous-titres Stream restent à évaluer. Tests synthétiques ajoutés, CI du nouveau HEAD à constater.

**Branche identité — DEV-088 en cours :** registre Stream éphémère et admission du Runtime raccordés ; association explicite, clé de conversation partagée Twitch/voix Discord, réservation commune et annulation. Aucun contrôle Config ou transport Stream réel encore activé. [Plan](../backlog/PLAN-STREAM-MULTICANAL.md).

**Avatar Discord :** désactivé hors Stream dans la composition actuelle ; réactivation conditionnelle à raccorder avec DEV-089/090.

**Branche identité — DEV-087 en cours :** le plan de sortie classique est calculé par OutputRouter, conservé par le Work et consommé par main ; les passerelles, voix et documents gardent leur contrôle d'autorité. Le code de production exclut le secondaire implicite et les sous-titres console/privés. Aucune activation Stream, aucun changement des sessions Live natives. [Architecture](../architecture/INTERACTION_ROUTING.md).

**Branche identité — DEV-086 en cours :** enveloppes locales v1 des interactions, réponses prévues, résultats privés, preuves de transport et événements de transcription/délégation Live raccordées ; provenance, clé historique et lane distinctes, aucune modification du routage ni du stockage. Le mode Stream n'est pas encore raccordé ; le routeur classique est décrit ci-dessus. [Plan Stream](../backlog/PLAN-STREAM-MULTICANAL.md).

**Branche identité — DEV-082 développé, CI complète verte (`7132f03`), validation et intégration restantes :** composition programmatique explicite des adaptateurs dialogue, voix classique (STT/TTS ensemble ou séparés), recherche, Live mobile/Discord, collecte des dépenses et mesure d'activité PCM locale. Les registres Live explicitement substitués sont isolés par espace de noms. Les fournisseurs actuels restent le défaut CLI ; aucune bascule automatique, aucun fournisseur local réel ajouté. Les frontières locales de repository compatible SQLite, transports texte/passerelles, microphone et renderer disposent désormais de fabriques explicites ; les implémentations de production et le stockage canonique restent inchangés. Le point de composition filtre les réponses HTTP/mobile avant livraison aux passerelles, et une erreur d'intention du renderer n'empêche pas la livraison texte. Aucun changement de dialecte SQL ou de transport vocal Discord n'est livré. Catalogue v1, capacités négociées, validation des sorties et preuves de livraison, PCM sans rejeu et contrôle des sessions Live mobiles raccordés. Aucun développement résiduel engagé identifié ; [preuves et limites](../operations/handoffs/2026-11-29-chatgpt-memoire-contrats-residuels.md#constat-final-ci-et-arrêt-de-la-réalisation).

**Branche identité — DEV-060 en cours :** les nouveaux goûts, habitudes et tendances comportementales explicites peuvent créer des révisions référencées à des souvenirs retenus, selon la décision de curation et le niveau de preuve. Historique/rollback privé, preuves indépendantes après contradiction, questions et oubli traités ; les traits restent des données de contexte, pas des règles de sécurité ou un prompt réécrit. Pas de boucle IA.

**Branche identité — DEV-070/071 en cours :** rappel automatique amélioré par termes significatifs, sujet récent vérifié et liens associatifs à un saut ; pistes sourcées et bornées, aucune copie durable de souvenir, recherche volontaire intacte. Rappel Live natif à l'ouverture ou par délégation existante. Validation CI/qualitative à poursuivre.

**Branche identité — DEV-067 en cours :** le propriétaire authentifié peut conserver, lister, annuler ou effacer des règles de style typées ; le snapshot classique/Live lit les règles actives. Les corrections durables ambiguës restent conversationnelles. Actualisation des règles Live à la prochaine frontière de délégation déjà autorisée, y compris une correction issue d'un autre canal, sinon nouvelle session ; aucune modification des droits/Core.

**Branche identité — DEV-066 en cours :** le runtime à mémoire persistante crée un registre privé du profil de base et ses révisions ; le classique et l'ouverture Live lisent le même snapshot, sans modifier le modèle actif. Le retour arrière et l'import du profil sont locaux, jamais des actions LLM. Tests et extension aux règles/traits en cours.

**DEV-056 Done (validation propriétaire du 30/11/2026) :** SQLite v9 ajoute les heures observées N1 par rôle sans reconstruire les anciennes, distinctes de la sauvegarde. Rendu des dates UTC à la seconde dans les contextes classique/Live ; recette de l'horodatage acceptée sur develop.

## Acceptations du propriétaire (29 novembre 2026)

**REC-008/022/023/030/037/040/042/044/045/048/049/050/051/052, DEV-036 et OPS-006/015 sont Done sur déclaration explicite du propriétaire.** **REC-010 et REC-046 sont également Done à sa demande, après annulation de ces campagnes** : aucun résultat de mesure ou de benchmark n'est déclaré validé. Ces clôtures n'ajoutent aucun essai physique ni log individuel observé par l'agent. [Décisions et périmètres acceptés](../operations/handoffs/2026-11-29-chatgpt-validations-recettes-surprise.md).

Les acceptations nommées de REC-008/010/022/023 et OPS-006/015 priment sur leur suspension antérieure ; les autres suspensions liées au microphone physique du PC, à Twitch et à OBS restent applicables. Dans le lot Live REC-044 à REC-052, **seule REC-047 reste À valider** pour la continuité de la persona, de la mémoire et des outils.

## PWA · Coiffures du r21 mobile (5 décembre 2026)

Dans **Config → Coiffure**, le r21 propose Longs ébouriffés et Carré fleuri. Le choix reste enregistré sur l’appareil. Jade peut utiliser la même commande depuis le texte ou le vocal, y compris le Live mobile et Discord. L’appli garde le modèle et la conversation en cours pendant la bascule. Essai Android suivi en [REC-055](../backlog/02-RECETTE.md#rec-055--coiffure-r21-en-conversation). [Passation du sélecteur](../operations/handoffs/2026-12-05-codex-coupe-r21.md) · [Correction des raccords du carré](../operations/handoffs/2026-12-05-codex-raccords-carre-r21.md).

## PWA · Amplification vocale réglable (8 décembre 2026)

Dans **Config → Amplification de la voix**, le curseur local (0–100 %, défaut 100 %) ajuste uniquement le gain logiciel supplémentaire des réponses classiques et Live : 0 % est un signal non amplifié, 100 % conserve les maxima du 07/12 (×2 classique, ×3 Live aux niveaux faibles, limitation douce). Le changement s'applique au graphe actif, reste mémorisé sur l'appareil et n'arrête pas Live. La case Voix activée continue à contrôler le silence indépendamment. Le niveau du lecteur natif reste maximal et la sélection du haut-parleur Android est opportuniste, même à 0 %, sans contourner le casque ou demander de nouvelle permission. Le volume système est contrôlé par Android. PC et Discord restent au gain du 07/12. [Passation et recette](../operations/handoffs/2026-12-08-chatgpt-reglage-volume-voix.md).

## PWA · Config épurée et préférences conservées (27 novembre 2026)

- L’onglet **Config** remplace Profil. **Paramètres** contient le sélecteur **Modèle** puis les cases **Mode Live**, **Voix activée**, **Animations de la chambre**, **Réagir aux secousses** et **Recevoir les rappels sur ce téléphone**. Les paragraphes permanents demandés sont retirés ; les erreurs utiles restent visibles.
- Les réglages de voix, notifications, modèle, décor, animation, secousses et filtre des logs sont sauvegardés automatiquement sur ce téléphone. Les changements de modèle/décor ne sont conservés qu’après réussite ; leur indisponibilité temporaire n’efface pas un choix précédent. Live conserve sa préférence serveur. Le micro et les sessions audio ne redémarrent jamais au rechargement.
- **Décor** et **Recentrer** disposent d’un bandeau propre au-dessus de la scène de l’Accueil. Le bandeau disparaît dans les mini-scènes et en plein écran. Les boutons du salon, de connexion et de secours affichent un état enfoncé à l’appui.
- Le suivi OpenAI ne présente que les dépenses du jour/mois, la dernière actualisation et le lien de facturation. **Gestion GIT de la branche develop** conserve les actions et logs ; actualisation et défilement des logs sont automatiques. **Associer un compte** conserve les trois étapes dans les termes demandés.
- [Passation et vérifications](../operations/handoffs/2026-11-27-chatgpt-mobile-config.md). Les essais physiques Redmi/OpenAI des recettes existantes restent distincts de ces vérifications d’interface.

## Live mobile intégré sur develop (26 novembre 2026)

**Présent dans `develop`, depuis le lot `90ec0c7` issu de `feat/live-mobile-20261126`.** Le propriétaire autorise l’intégration le 26/11 pour effectuer son test mobile. La mise à jour concurrente `b4a85e8` (DEV-053 / ART-014) est conservée ; les recettes alors ouvertes sont désormais soumises aux décisions du 29/11 détaillées ci-dessus. [Architecture](../architecture/LIVE_MOBILE.md) · [passation et preuves](../operations/handoffs/2026-11-26-chatgpt-live-mobile-implementation.md).

- Live est sélectionné par défaut sur mobile, sans plafond financier. Config conserve le choix Live/classique côté serveur. Sur Accueil et en plein écran, un appui sur le micro démarre la capture et le suivant la coupe. La pastille est rouge pendant la connexion ou l’échange avec le micro ouvert, bleu foncé en veille avec le micro ouvert et bleu clair dès la coupure du micro. Elle est ancrée en haut à droite de la scène dans toutes les vues. Seul l’Accueil fenêtré affiche le mot « Live ». Le classique garde son appui maintenu.
- Audio Live WebRTC avec pré-roll local, bail exclusif, contrôle heartbeat et watchdog ; arrêt fort au changement de fil/modèle, texte, son OFF, arrière-plan, perte de contrôle ou durée. Idle ferme seulement la génération fournisseur ; aucune reprise de capture après un arrêt fort.
- Fermeture fournisseur suivie jusqu’au terminal ou à l’état inconnu. La demande explicite de reprise peut retirer une ancienne génération connue dont le bail est révoqué et la fermeture tentée, avec l’usage final conservé comme indéterminé. La création ambiguë sans identifiant reste bloquante. Une erreur SQLite ne bloque pas la demande de clôture. Le mode classique reste disponible si Live est indisponible.
- Même persona, histoire, mémoire et outils Jade ; délégations dans le worker/arbitre existant, effets idempotents et curation différée. Aucun budget financier mobile ne conditionne ces opérations. Le dialogue oral natif Live peut se dérouler pendant un tour d'un autre canal.
- Chat par segments, pièces jointes privées et états de lecture explicites. Le lecteur WebRTC joue la voix distante et un analyseur synchronise la bouche et la motion de réponse de l’avatar. Les tours natifs peuvent choisir un mouvement r21 à partir d’indices dans la transcription. Les réponses déléguées reprennent l’intention réelle du moteur de dialogue. Le graphe Web Audio reprend la sortie si la lecture du lecteur est refusée.
- Usages cumulés et métriques passifs, sans plafonds quotidiens/mensuels ni arrêt pour dépense. Les anciennes variables de montant Live sont ignorées. Une panne du suivi d'usage ne désactive pas le mobile ; le registre de sessions et le journal métier restent nécessaires. Coûts backend incomplets explicitement identifiés. La politique Discord ci-dessous reste indépendante du mobile.
- Config explique les indisponibilités et les erreurs de chargement ; les refus fournisseur distinguent authentification, accès au modèle, quota fournisseur et connexion, sans publier de contenu privé.
- Friponne rapide est la voix enregistrée choisie par le propriétaire. `JADE_LIVE_VOICE_STYLE=friponne` et l’identifiant privé de la variante sélectionnent ce profil sur mobile et Discord Live. Sa description associe le registre aigu et l’accent francilien à une cadence très rapide et régulière. La consigne de parler le plus vite possible s’applique à chaque réponse, y compris pour un résultat délégué. Pétillante reste disponible avec son propre profil. Brise est la voix de départ du catalogue.

**Correctif de reprise du 27/11 (DEV-055) :** permissions d’événements serveur au format objet conforme à l’API, validation avant réseau et contrôle par le SDK officiel dans le test du corps HTTP. Le message de fin de réponse disparaît dès l’arrêt ; les diagnostics restent visibles. Le kit vocal ne mentionne plus de budget mobile. [Preuves](../operations/handoffs/2026-11-27-chatgpt-live-resume.md).

**Suivis au 29/11 :** REC-044/045/048/049/050 sont Done sur acceptation explicite du propriétaire ; REC-046 est Done par annulation de la campagne de mesures. **REC-047 reste À valider** pour la continuité de Jade, la mémoire et les outils en Live. [REC-052](../backlog/02-RECETTE.md#rec-052--voix-friponne-avec-lavatar-de-jade-ancienne-dev-041), ancienne DEV-041, est également Done pour Friponne avec l'avatar de Jade. La recette Discord REC-051 est acceptée dans le même lot.

## Discord Live automatique et commande manuelle (27 novembre 2026)

- `src/jade_runtime/discord_config.py`, **`DISCORD_ENABLED = True`** : Discord écrit et vocal disponibles dans le lancement habituel, avec choix automatique Live/classique. **`False`** : tous les transports Discord sont désactivés, même avec `--all-channels` ou les options Discord explicites. Redémarrage requis ; anciens flags privés Discord ignorés.
- Total API du mois civil Europe/Paris : toutes les lignes OpenAI de l'organisation, tous produits/projets/canaux, plus l'usage du compte Tavily configuré, convertis en EUR avec une source de change datée. Rafraîchissement toutes les cinq minutes et contrôle local pendant la voix.
- Seuil **50 EUR** si les données monétaires sont complètes avec une couverture explicitement fraîche ; **40 EUR** pour les relevés estimés standard. Données essentielles indisponibles ou devenues trop anciennes : classique avec motif. Seuil atteint : classique jusqu'au mois suivant, verrou persistant après redémarrage. Les limites du reporting ne permettent pas de garantir une facture finale plafonnée.
- Primaire WebSocket Live avec PCM natif en solo ; en groupe, STT et règles de participation existantes avant l'envoi cadencé du tour admis. Sortie sur Discord, mémoire/histoire/outils communs avec identité de transport vérifiée et pièces jointes dans le texte du vocal.
- Fermeture sur seuil, présence, canal, déconnexion ou arrêt ; les états incertains sont persistés et ne provoquent aucun replay automatique de l'énoncé en classique. Aucune nouvelle capture/session payante au simple démarrage du bot.
- **Config → Suivi Discord** affiche les minutes GPT-Live observées pour le mois civil Europe/Paris. **Activer GPT-Live sur Discord**, coché par défaut et mémorisé côté serveur, autorise la politique automatique. Décocher coupe la session et empêche une nouvelle ouverture Live. La prochaine parole admissible utilise alors le classique. La sortie vocale est réservée au moteur Live tant que sa session la détient. L’arrivée dans le salon vocal ne déclenche plus de salut.
- Aucun budget financier mobile, aucune modification de sa préférence ni fermeture mobile du fait de cette politique. La consommation mobile contribue seulement au total observé pour Discord.

**Suivi : DEV-052 → REC-051, Done sur acceptation explicite du propriétaire le 29/11.** Le périmètre livré est accepté ; cette mise à jour ne prétend pas à de nouveaux essais physiques de l'agent. [Architecture](../architecture/DISCORD_LIVE.md) · [Passation et preuves techniques](../operations/handoffs/2026-11-27-chatgpt-discord-auto-live.md) · [Décision propriétaire](../operations/handoffs/2026-11-29-chatgpt-validations-recettes-surprise.md).

## Contrôle distant PyCharm multibranches sur develop (30 novembre 2026)

Le contrôleur privé Windows et le parent PyCharm Run pilotent une seule instance Jade. Le lanceur accepte toute branche Git nommée contenant le correctif ; Config et /control permettent de lister origin, choisir une branche, la mettre à jour/changer puis relancer, ou redémarrer la branche active sans mise à jour. Pas de Debug de l'enfant. Fast-forward uniquement sur la branche cible, checkout propre exigé pour changer, aucun reset/stash/push/fusion interbranche. Même authentification Tailscale et Bearer, logs filtrés, état réel et SHA. La page de secours reste disponible en mémoire du contrôleur ; une branche ancienne doit intégrer le correctif pour disposer de la nouvelle PWA et du nouveau lanceur. REC-037 reste Done pour son périmètre historique du 29/11 ; la nouvelle recette multibranches est à valider. Voir [guide](../operations/reference/REMOTE-PYCHARM-CONTROL-20261123.md).

## Jalons antérieurs de develop

**Hyperliquid (04/12/2026).** Jade consulte l'état du bot, le détail des actifs, leurs positions, résultats, poches et stratégies en conversation. La réponse chiffrée suit le texte ou la voix habituelle du canal, en classique et en GPT-Live. Les cotations et le relevé de compte ont des horodatages distincts. [Configuration et recette](../operations/handoffs/2026-12-04-codex-suivi-hyperliquid.md#réponses-détaillées-par-actif).

## PWA · Décors interchangeables Chambre/Cuisine/Salon (27/11/2026)

- Le bouton « Décor », disponible **uniquement dans l’Accueil fenêtré**, permet de choisir **Chambre**, **Cuisine**, **Salon** ou **Dressing**, sans remonter le modèle Live2D. Le choix reste commun à tous les onglets et est sauvegardé sur le téléphone ; un paramètre explicite `?room=bedroom|kitchen|living|dressing` prime sur ce choix. Décor et Recentrer occupent une barre au-dessus de la scène, sans couvrir le dessin. Le sélecteur est absent des mini-scènes Chat/Rappels/Config et de tout plein écran immersif.
- Chambre : le portrait vertical `room-bedroom-portrait.avif` s’affiche dès le chargement du salon ; ses animations restent inchangées. Cuisine et salon : décors illustrés verticaux `room-kitchen-portrait.avif` et `room-living-portrait.avif` (941 × 1672), chargés individuellement au premier choix, comme `room-dressing-portrait.avif`. Les quatre pièces partagent le cadrage portrait du r21 debout.
- Le passage en cuisine ou au salon suspend la boucle JavaScript de la chambre. La cuisine et le salon gardent leurs propres illustrations et participent aux ambiances synchronisées décrites ci-dessous. La cuisine a été validée visuellement par le propriétaire le 27/11 ; **la PWA actuelle, ses trois pièces et leur navigation sont acceptées dans REC-040, Done le 29/11**. Cette acceptation ne déclare aucune nouvelle animation de cuisine ou de salon ni de nouvel essai Android par l'agent.

### Ambiance du décor (6 décembre 2026)

Dans **Config → Ambiance du décor**, la case **Activer l’ambiance du décor** est cochée par défaut. La décocher rétablit immédiatement l’éclairage et les couleurs d’origine dans les trois pièces avec fenêtre, retire les effets météo des fenêtres et suspend la recherche de position et de météo pour le décor. L’application mémorise ce choix sur l’appareil. À la réactivation, elle reprend la ville sélectionnée ou demande la position du téléphone.

Dans la chambre, l’application choisit l’une des 96 illustrations selon la saison, la météo et l’heure. Les 19 ouvertures laissent voir un paysage continu derrière le cadre et le rideau. L’éclairage intérieur suit le ciel et la lampe. Décocher **Animations de la chambre** conserve la vue fixe. En cas d’échec de chargement, la chambre d’origine reste disponible. Au renouvellement météo, le dessin précédent peut rester visible deux secondes sans être signalé à Jade comme une observation actuelle. [Montage et effets](../operations/handoffs/2026-12-12-codex-exterieurs-chambre.md#intégration-dans-la-chambre)

Lorsque l’ambiance est activée et le salon visible, une observation Open-Meteo récente permet d’adapter le décor à l’heure locale, à la saison et à la météo. Sans lieu disponible ou sans donnée météo fraîche, la scène retrouve son rendu d’origine. Si l’ambiance est désactivée, le salon visible signale à Jade le rendu d’origine de la pièce affichée. Jade peut consulter la météo du lieu de la scène ou d’une autre ville lors d’une conversation classique ou Live, de sa propre initiative ou à la demande. [Recette Android REC-056](../backlog/02-RECETTE.md#rec-056--ambiances-synchronisées-des-trois-pièces)

### Mini-scènes et double appui (26/11/2026)

- Chat, Rappels et Config donnent la priorité au sommet de la tête et au visage ; le bas du personnage peut être coupé. La chambre conserve le repère commun du corps assis et de la tête animée, avec une limite de taille sur les cadres courts. Le fond et ses animations couvrent ensemble toute la miniature. Le r21 en cuisine, au salon et dans le dressing reprend la caméra portrait de la chambre ; le modèle classique debout conserve le cadrage de repli.
- Un **double clic souris ou double appui tactile/stylet sur la scène** ouvre le plein écran depuis les quatre onglets ; le même geste le ferme et restitue l’onglet de départ. Le bouton dédié reste disponible. Les contrôles, le défilement, les glissements et les gestes à plusieurs doigts sont exclus ; un événement souris synthétique après le tactile ne provoque pas de seconde bascule.
- Le plein écran natif et son repli CSS utilisent le même chemin. Le modèle reste monté et le microphone conserve son état. [Passation, mesures de cadrage et validation](../operations/handoffs/2026-11-26-chatgpt-mobile-scenes.md).


## PWA · Jade r21 et modèle classique (26/11/2026)

- En mode classique, le micro mobile enregistre pendant l’appui et termine l’énoncé au relâchement. Le WebSocket reçoit les trames pendant la prise lorsque la connexion est prête. **REC-030 et REC-042 sont Done sur acceptation du parcours mobile actuel par le propriétaire le 29/11** ; le silence pendant l'appui ne remplace pas le relâchement pour terminer la prise. Dans Config, **Réagir aux secousses** permet au r21 d’accompagner une secousse volontaire sur l’Accueil et en plein écran. [Fonctionnement et recette](../operations/handoffs/2026-11-26-codex-mobile-ptt-shake.md)
- Sur l’Accueil et en plein écran, deux doigts zooment le r21. Un appui maintenu sur Jade permet de la saisir, de la déplacer et de la poser au relâchement. Le cadrage laisse une partie du modèle visible et **Recentrer** restaure la vue de référence. Les mini-scènes utilisent leur cadrage de base. [Gestes et recette](../operations/handoffs/2026-11-26-codex-mobile-gestures.md)
- **Jade r21** s’affiche debout dans les quatre pièces. Le r20 historique reste dans le code. En cas d’indisponibilité du r21, le salon Web peut encore se rabattre sur le r20 et afficher le diagnostic dans Config. Le chargement des atlas reste séquentiel avec un seul nouvel essai. Les ressources graphiques publiques du r21 utilisent le cache vérifié par empreinte. La validation réelle en 4G/5G reste à effectuer.
- Chaque bascule coupe le micro et le son et annule la réponse mobile en cours. Le chargeur libère le modèle sortant, ses textures et, en chambre classique, le corps assis, avant de charger le suivant. Config affiche le résultat réel. Une libération incertaine bloque le chargement.
- Le r21 tire un geste A ou B une fois par réponse. Il prend une expression avant la voix, la garde durant les pauses et la tient environ 600 ms après la lecture. L’audio pilote l’ouverture de la bouche, l’intention pilote sa forme. Le paquet livré via Git LFS sert par défaut et `JADE_MOBILE_SECOND_MODEL_DIR` peut désigner un paquet de remplacement. [Contrat technique](TECHNICAL.md#sélection-du-modèle-mobile-26112026) · [Recette des intentions](../operations/handoffs/2026-11-26-codex-mobile-intentions.md)
- Le r21 mobile dispose de la course de regard élargie du rig v45.2 et de deux gestes révisés par intention. Le regard, les paupières, les sourcils et les appuis composent la pose durant la phrase. Le vrai clignement et l’articulation restent indépendants. [Recette des variantes](../operations/handoffs/2026-11-26-codex-mobile-intentions.md#quatrième-étape--dix-variantes-restantes)
- Les oreilles du r21 suivent le souffle avec un léger retard, puis jouent un mouvement propre à chacune des neuf intentions. Elles gardent l’attitude pendant la parole et reviennent progressivement à la respiration. [Recette des oreilles](../operations/handoffs/2026-11-26-codex-mobile-oreilles-r21.md)

## Intentions Triste et Colère sur r21 (27/11/2026)

- Le contrat commun reconnaît **neuf intentions** : Neutre, Enjouée, Enthousiaste, Curieuse, Tendre, Rassurante, Sérieuse, **Triste (`sad`)** et **Colère (`angry`)**. Les balises sont retirées des sorties et de l’historique. Les nouvelles directions vocales utilisent la voix et les réglages déjà sélectionnés, en TTS Realtime WAV/PCM et en Live.
- Le r21 mobile v49.1 dispose de **dix-huit motions A/B** : quatorze conservées et quatre nouvelles. Triste et Colère ont leurs poses de regard, sourcils, bouche, paupières, corps et oreilles sur le rig existant. Les textes décoratifs disposent également de deux variantes par intention.
- En Live natif, les indices de transcription restent une estimation locale, sans appel de classification supplémentaire. Une déclaration initiale d’émotion est distinguée d’une mention de l’émotion de l’interlocuteur ; le réconfort explicite reste prioritaire. Le Live délégué utilise l’intention du résultat et sa consigne vocale silencieuse.
- **REC-053 (ancienne DEV-053) est Done**, ainsi qu’ART-014, après validation explicite du propriétaire le 29/11/2026 du r21 déjà livré sur develop. [Périmètre accepté et preuves](../operations/handoffs/2026-11-29-chatgpt-audit-statuts-validation-r21.md). La non-régression vise exclusivement **r21**, les sept intentions antérieures et les quatre variantes nouvelles. Les résultats automatiques et de rendu sont consignés dans la [passation](../operations/handoffs/2026-11-27-chatgpt-intentions-r21-implementation.md) ; aucune écoute réelle des voix ni observation du Redmi physique n’est déduite de ces contrôles. **Le r20 reste disponible dans l’application, sans maintenance ni recette : ses tests spécifiques sont supprimés sur décision du propriétaire.** Le raccordement de l’avatar Windows autonome au r21 demeure dans DEV-001.
- **ART-015 est différée sur instruction du propriétaire** : la refonte des dessins et du rig facial manga nécessite les outils natifs, sans connexion Cubism/PSD2Live/Turboism disponible dans cet environnement. Les nouveaux réglages expressifs ne valent pas livraison de cette refonte.

### Surprise — cadrage P0 du 29 novembre 2026

Le modèle debout utilisait ici le rig v49.2. Le [r21 actuel](../../jade-modeling/MODEL_GUIDE.md#sources-actuelles) conserve le principe et **dix intentions, chacune avec deux gestes**. Le lecteur choisit une lettre pour la réplique. Le début, le milieu et la fin décrivent le geste d’entrée, d’environ deux secondes. Les traits désignés comme permanents se prolongent ensuite pendant la phrase et les pauses. La respiration, le clignement et l’articulation continuent. [Direction retenue pour les vingt variantes](../../jade-modeling/CONDUITE_20_VARIANTES.md#direction-retenue-pour-les-vingt-variantes)

La revue du 2 décembre fixe notamment le relais de Curieuse A à la vraie sortie de l’intention. Pendant toute sa réponse, Jade garde l’oreille gauche de l’écran levée et son expression interrogative. Les deux Colères gardent leur silhouette d’oreilles pendant la tenue. Les deux Surprises gardent les iris réduits d’environ 37 %. A conserve les oreilles et leurs pointes hautes et forme un O sur les ouvertures de bouche. B conserve les oreilles abaissées et le frein des lèvres sur les sons faibles. Le verdict visuel des retouches appartient au propriétaire sur téléphone. La synchronisation ultérieure des sources natives et les essais VTube Studio ont leur propre étape. [Mise en œuvre et reprise](../../jade-modeling/CONDUITE_20_VARIANTES.md#mise-en-œuvre-et-reprise)

La recette locale couvre les vingt variantes, le cycle de vie du lecteur et le parcours Live. Les mesures WebGL sur une longue tenue confirment les oreilles de Curieuse et Colère ainsi que l’iris, le clignement et la bouche de Surprise. La vérification sur téléphone physique reste ouverte. [Mesures locales et scénarios sur téléphone](../../jade-modeling/CONDUITE_20_VARIANTES.md#mise-en-œuvre-et-reprise)

En GPT-Live mobile, Decisions peut préparer l’intention du visage pendant que l’interlocuteur parle. Les premiers mots de Jade servent à la choisir si l’entrée est ambiguë. La sélection tardive du modèle de texte sert de secours. La voix WebRTC démarre dès qu’elle est disponible. [Contrat mobile](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage)

## Splash de lancement PWA (22/11/2026)

- Image propriétaire `splash-jade.png` servie et affichée plein écran au lancement de l'interface HTML, puis retirée automatiquement. Sur la **connexion par jeton**, la même image reste nette en fond jusqu'à l'entrée dans le salon ; une carte compacte légèrement sous le centre affiche seulement l'icône, « Espace privé de Jade », « Jeton d'accès », le champ et « Entrer dans le salon ». Le formulaire et l'authentification ne changent pas. Android contrôle toujours **la phase native préalable**, constituée de l'icône, du nom et du fond du manifeste. L'icône SVG est ajoutée comme ressource vectorielle alternative ; les PNG restent des fallbacks à source raster 96 px.
- Chargement sans appel IA ni capture, UI/Live2D intacts. Le parcours de connexion et le splash actuels sont acceptés dans **REC-040, Done sur déclaration du propriétaire le 29/11**, sans nouvel essai Redmi Note 13 attribué à l'agent.

## PWA · Nouvelle DA Jade inspirée de la robe (22/11/2026)

- **Maquette propriétaire retenue :** dernier concept botanique avec Jade visible dans sa chambre, icône florale aux deux fleurs, vert sauge / vert profond / blanc crème / jaune doux. Nouveau thème CSS séparé de la scène Live2D et des animations.
- **Navigation mobile (révision 22/11) :** quatre onglets : Accueil avec scène et saisie sans rappels, Chat, Rappels (liste visible, formulaire de création replié, case de notification dans Config), Config (boutons de redémarrage mieux séparés). Activités supprimé. L'icône florale SVG est rétablie dans l'en-tête. Le plein écran montre Jade et son décor, le bouton de sortie et le microphone centré en bas (même contrôle vocal, état et préférence audio conservés), et conserve le modèle Live2D monté ; repli immersif CSS si Fullscreen API indisponible.
- **Portée :** UI de la PWA mobile et icônes installables ; pas de changement des fonctionnalités Discord ou du modèle Live2D ni des images de décor existantes. **REC-040 est Done sur acceptation explicite de la PWA actuelle par le propriétaire le 29/11** ; les prérequis techniques du rendu, dont un SDK compatible, restent applicables.

## DEV-036 · Rappels persistants et notifications Web Push Android (22/11/2026)

- **Présent dans le code develop :** rendez-vous et rappels internes stockés dans la base privée jade-reminders.sqlite3 ; outil modèle pour créer/lister/corriger/annuler, avec autorisation propriétaire sur PWA et compte Discord lié ; scheduler indépendant des appels OpenAI et reprise des échéances après redémarrage.
- **PWA :** panneau des rappels, permission explicite Web Push, inscription et désinscription, service worker qui reçoit un identifiant opaque, notification générique et ouverture/focalisation du rappel détaillé après authentification.
- **Conditions :** pywebpush + clés VAPID hors Git, PC allumé et en ligne, téléphone/navigateur compatibles, permissions actives. Push accepté n'est pas un affichage prouvé ; fermeture forcée, optimisation batterie et coupures réseau peuvent empêcher la réception.
- **Validation : DEV-036 est Done sur acceptation explicite du propriétaire le 29/11**, sans nouvel essai physique Android ni livraison push réelle observés par l'agent dans cette mise à jour. Calendrier Google/Outlook, récurrence et exécution conversationnelle Android permanente restent non implémentés.

**Référence :** sources de `goldaj/jade-vtuber`, état préparé pour `develop` sur la PR #34 (21 novembre 2026). **Code raccordé = fonctionnalité implémentée** ; la recette Android/Discord physique reste indépendante, et la configuration privée du PC peut remplacer les valeurs par défaut.

## Livrables PR #38 — code livré et états de validation (22 novembre 2026)

- **REC-031 (ex DEV-021) :** tâches privées intercanaux et transferts Discord vers destinations explicitement autorisées, recette réelle manquante.
- **REC-032/033 (ex DEV-022/023) :** rappel local lexical et cache mémoire de présence ; recherche très ancienne, L1 et déclenchement d'ouverture PWA partiels.
- **REC-034 (ex DEV-024) :** jalons, durées, p50/p95, tokens, STT mobile, sans coût par tour exact ni preuve d'audition physique.
- **REC-035 (ex DEV-025) :** signaux d'apartés ; discussions multi-fils non pleinement reconnues.
- **REC-036 (ex DEV-026) :** personnalité mémorielle corrigible ; évolution expérientielle plus profonde différée P3.
- **REC-037 (ex DEV-020) :** superviseur local Windows et administration mobile ; **Done sur acceptation du propriétaire le 29/11**, sans nouvel essai physique attribué à l'agent.
- **DEV-010** : décor mobile animé en calques et validé par le propriétaire, **Done** ; **OPS-015** : inventaire artistique **Done sur décision explicite du propriétaire le 29/11**.

**REC-031/032/033/034 sont Done après validation du propriétaire le 22/11 ; REC-037 est Done depuis le 29/11 ; REC-035/036 restent À valider.** Les réserves historiques sont détaillées dans l'[audit](../operations/handoffs/2026-11-22-audit-technique-fonctionnel-ci-pr38.md) et dans la vue REC.

## Quick wins VIS-04 / RTE-12, développés le 22 novembre 2026

- **DEV-027, Live2D mobile :** la PWA coupe le ticker PixiJS et l'auto-actualisation du modèle quand l'onglet est caché ou le composant démonté ; pour l'avatar hors viewport, **DEV-029 (VIS-07)** introduit désormais une grâce de **6,5 secondes** avant la pause. Le dialogue, la voix et les connecteurs restent actifs. L'absence d'IntersectionObserver est gérée ; reprise sans nouveau modèle ni relance de l'Idle. La pose d’une réponse r21 active est conservée ; sinon le modèle revient au repos. DEV-027/029 sont Done après acceptation du r21 livré par le propriétaire le 29/11. Aucune nouvelle mesure matérielle batterie/FPS n’est attribuée à cet audit.
- **DEV-028, livraison :** les destinations initialement planifiées sont distinctes des événements `delivery_evidence` : confirmation d'acceptation par l'API Discord texte, fin de lecture ffplay ou consommation audio Discord. Les redirections mobiles/HTTP et Twitch sans accusé réel ne sont jamais présentées comme livrées ; aucun statut n'affirme que l'utilisateur a entendu le son. Pas de contenu privé dans ces nouvelles preuves.
- Les tests et conditions de recette sont dans [la passation](../operations/handoffs/2026-11-22-chatgpt-vis04-rte12.md) et la [backlog DEV](../backlog/01-DEVELOPPEMENT.md). **Statut de recette réel à vérifier avant Done.**

**DEV-030 (LAT-10, P1) a été inscrit dans la backlog au statut À faire** ; aucun timeout vocal n'a été modifié. Voir la [passation VIS-07/LAT-10](../operations/handoffs/2026-11-22-vis07-lat10-quickwins.md).

## Explications d'indisponibilité NEW-20 (DEV-031, 22 novembre 2026)

- **Fonctionnel :** erreurs utilisateur explicites (délai, connexion, saturation, autorisation, service) décrites en français sans appeler le LLM ; aucune assertion de livraison ou de résolution non confirmée.
- **Discord texte :** uniquement demande directement adressée à Jade, message incident dans le salon/MP d'origine si le tour a échoué avant la première tentative de livraison. Une réponse déjà engagée, un tour spontané ou annulé n'est jamais doublé ; échec du transport d'incident sans nouvelle tentative.
- **Mobile / HTTP local :** JSON d'erreur authentifié enrichi sans rompre les anciens champs ; le client affiche le motif et garde le texte lorsque seul l'audio échoue.
- **Prudence :** pas d'incident vocal payant envoyé en Discord/Twitch/OBS, pas d'intelligence factice du LLM sur une opération qu'il n'a pas vue. Le comportement détaillé et les limites sont décrits dans la [passation](../operations/handoffs/2026-11-22-new20-incidents-and-new25-retirement.md). **Recette matérielle encore requise avant Done.**
- **Catalogue :** NEW-25 est retirée par décision explicite, aucune autre proposition multilingue active trouvée. Cette décision n'altère pas la langue française existante de Jade.

## Recherche web facultative (REC-038, 22 novembre 2026)

- `JADE_WEB_ENABLED=0` par défaut : aucune recherche web à l'installation ni en veille. Une fois activé, le modèle de dialogue peut appeler librement `jade_web_search` uniquement pendant un tour auquel Jade répond ; ses réponses sans recherche ne déclenchent pas d'appel supplémentaire.
- Fournisseur actif : Tavily via l'adaptateur `src/jade_runtime/web_providers/tavily.py`, remplaçable à travers le contrat `SearchProvider`. Le moteur de dialogue, Discord, PWA et les fichiers de logs ne dépendent pas de Tavily directement.
- Le journal utilise un **dossier privé par défaut `D:/Jade/private/jade-web-search/`**, voisin de `JADE_MEMORY_DB_PATH` (réglage `JADE_WEB_LOG_DIR`) : chaque démarrage live avec recherche web activée crée un nouveau JSONL horodaté avec PID, sans supprimer les sessions précédentes. L'ancienne variable `JADE_WEB_LOG_PATH` reste acceptée comme chemin historique converti vers un dossier voisin ; l'ancien fichier unique reste intact. Toute tentative acceptée est journalisée avant l'appel réseau avec date UTC, requête, raison explicite et provenance ; résultats, statut, coût en crédits disponible et durée sont ensuite ajoutés. Une interruption brutale peut laisser une ligne `started` sans statut final. Un échec d'écriture du journal empêche l'appel réseau.
- Budget : maximum 10 recherches par tour par défaut (réglable de 1 à 10 via `JADE_WEB_MAX_PER_TURN`), recherche `basic` et jusqu'à 5 sources ; coût IA de la continuation de l'outil distinct des crédits Tavily. Pas de compte ni de clé Tavily dans le dépôt. **REC-038 `Done` sur validation explicite du propriétaire le 22/11/2026**, pour la recherche Internet fonctionnelle observée sur son PC ; la CI dédiée web est réussie, les scénarios complémentaires non démontrés restent des réserves documentées dans la vue REC.
- **Politique de réponse web :** Jade synthétise les résultats sans exposer par défaut les URL ou les listes de sources ; lien unique/minimal sur demande explicite ou nécessité directe, et pas d'URL prononcée à l'oral sans demande. Les URL restent présentes dans le journal persistant.

## DEV-032 → REC-039 : documents (22/11/2026, recette propriétaire Done)

Le moteur partagé propose une création de fichier réelle, ouverte **par défaut à tout utilisateur Discord identifié par le transport** (sans liaison SQLite Goldaj obligatoire) et aux utilisateurs authentifiés de la PWA privée. Les modes `owner` et `allowlist` restent facultatifs. La création produit une liste de pièces jointes dans `Reply`. Les transports Mobile HTTP/NDJSON/WebSocket et Discord texte/vocal suivent cette liste. Les artefacts privés sont conservés au plus 24 h sur disque ; le nettoyage Discord effectue la suppression des messages concernés avec réessai. Les paramètres non secrets sont `JADE_DOCUMENT_DIR`, `JADE_DOCUMENT_ACCESS_MODE` et `JADE_DOCUMENT_ALLOWED_DISCORD_IDS`. Réception de pièces jointes entrantes non prévue. Le code et les tests automatisés sont validés sur Linux/Windows par la [CI du SHA dc8f0fb2](https://github.com/goldaj/jade-vtuber/actions/runs/45043574769). Le propriétaire accepte explicitement le plafond de longueur lié aux tokens et le PDF minimal. **Recette propriétaire validée sur l'ensemble des parcours PWA/Discord, incluant la confidentialité selon son acceptation globale le 22/11/2026 : [REC-039 Done](../backlog/02-RECETTE.md).**


### Incrément conscience et contrôle sur PR #60 (branche dédiée)

Inventaire à la demande des composants raccordés, sans prétendre qu'ils sont connectés ou qu'une livraison a réussi. Le nouvel outil `jade_runtime_action` propose des réglages autorisés et lit le code versionné en canal propriétaire ; seule une confirmation humaine privée et exacte déclenche la modification persistante. L'état réel est relu. Les opérations sensibles, les fournisseurs, les droits et les budgets restent hors registre d'écriture. La lecture source est bornée au HEAD Git, pas au disque privé ni aux modifications non commitées. Validation CI et recette distinctes à venir.


### Incrément incarnation portable sur PR #60

Dans le périmètre initial de la PR #60, le r21 mobile recevait les intentions via un contrat sémantique versionné. Pour les possibilités actuelles, vérifier [le contrat corporel](../../src/jade_runtime/body_contract.py) et son application par le lecteur. Le dernier état signalé par le navigateur privé est consultable sur demande et expire sans polling. Un démarrage de motion confirmé par le SDK n'est pas une preuve de rendu physique. L'identité vocale v1 décrit la cible indépendante des moteurs ; les mappings OpenAI classique et Live conservent réglages et directions actuels. Aucune identité acoustique identique ni migration locale n'est revendiquée.


### Orchestration concurrente (PR #60, branche cognitive)

Le CLI admet par défaut deux générations simultanées et huit tours actifs au total ; un seul tour par fil d'historique, depuis l'admission jusqu'à la confirmation/persistance. Les diffusions ne retiennent plus le quota de génération. Le canal audio physique partagé PC/Discord classique reste sérialisé (sous-titres, lecteur et gate micro partagés) ; au plus deux tours voix actifs. L'arbitrage utilise d'abord commandes locales, échéance, ancienneté et demande directe vérifiée ; le choix sémantique historique demeure seulement lorsque plusieurs têtes de même priorité se disputent réellement un nombre insuffisant de créneaux. Pas d'appel LLM quand toutes les têtes peuvent avancer ou qu'une règle locale décide. Les délais de file commencent dès admission. Les opérations Live conservent leurs sessions et leur propre politique financière. La PWA conserve son pipeline audio côté requête/client. Limites privées : `JADE_MAX_PARALLEL_GENERATIONS=2`, `JADE_MAX_ACTIVE_TURNS=8`, valeurs 1/1 pour repli séquentiel. Les missions durables indépendantes et le routeur général sont des incréments distincts ; aucune nouvelle API ni migration d'hébergement.


### Décision 29/11 : pas d'arriéré classique (DEV-085)

Le CLI réserve un fil classique depuis l'admission jusqu'à la fin du tour, ignore les entrées reçues entre-temps (ni inférence, ni contexte, ni mémoire), et reprend avec les entrées nouvelles. Discord texte/vocal d'un même salon partagent la réservation ; le vocal classique invalide les segments PCM de l'intervalle et évite leur STT. Le micro PC attend son tour. Twitch écrit déclenche par défaut une réponse orale sur ffplay local, sans émission IRC ou Discord, et attend sa fin. Le repli texte exige explicitement JADE_TWITCH_VOICE_REPLY=0. Mobile HTTP/duplex réserve le fil jusqu'à la fin du transfert ; la PWA retient ses contrôles jusqu'à la fin des échantillons audio programmés. Pas de preuve d'audition ni de synchronisation des lectures entre deux appareils, distincte du futur routeur. Les opérations GPT Live, commandes d'arrêt explicite et révocations de sessions ne sont pas assimilées à un arriéré classique. Tests simulés, recette physique restante.


### Routines diagnostiques — DEV-073 (PR #60)

DEV-073 : déclencheur calendaire unique optionnel, UTC normalisé depuis une date ISO 8601 avec fuseau ; les commandes existantes restent manuelles sans date. Brouillon et confirmation de version par même identité/canal propriétaire ; date à 5 s–365 j de la proposition, vérifiée à l'activation. Réveil du worker sur la prochaine échéance, admission transactionnelle et idempotente via le même garde de plans gratuits, priorité au dialogue préservée, aucun chevauchement avec une mission active du même plan, statut visible dans la liste. Pas de rattrapage des échéances passées au démarrage ni de rejeu automatique ; retard en ligne >60 s, capacité pleine ou chevauchement = occurrence manquée/écartée ; pause, révocation, empreinte du plan et limites de mission conservées. Quatre tests synthétiques ajoutés ; CI à constater. Récurrence, déclencheurs événementiels, UI et effets externes restent ouverts.
Commande : !jade-routine proposer NOM ETAPE[,ETAPE] [DATE_ISO_AVEC_FUSEAU], puis !jade-routine activer NOM VERSION. Sans date : fonctionnement manuel. Les résultats restent dans la mission privée ; aucun envoi public automatique.

### Missions locales indépendantes — DEV-072 (PR #60)

`MissionEngine` admet exclusivement des plans versionnés et déclarés par le code. Le diagnostic local est raccordé si la mémoire privée existe : `!jade-mission lancer diagnostic`, `!jade-mission liste`, `!jade-mission état ID`, `!jade-mission pause/reprendre/annuler ID`. Entrée classique privée propriétaire vérifiée, pas de commande générée par le LLM ou une délégation Live. Un worker indépendant, priorité d'admission aux tours, réveil sur événement, échéances et tentatives bornées, checkpoint SQLite par étape, aucun rejeu aveugle ; redémarrage = pause explicite ou effet inconnu. Aucune mission payante, aucun nouveau fournisseur, aucun shell. La version native est un diagnostic réel et non un agent générique de recherche. Les plans utiles supplémentaires, l'admission payante, Live authentifié et DEV-043 restent à développer/qualifier.


**Branche identité — complément DEV-089/090 :** DEV-089 : les trames Discord conservent désormais l'époque de routage observée avant la sélection du moteur et ne peuvent pas être réinterprétées après une bascule complète ; garde avant et pendant l'admission classique, capture native Live et reprise classique d'une délégation groupe après fermeture. Quatre tests de concurrence synthétiques ajoutés (dont fermeture native sans modifier la préférence). CI du nouveau HEAD à constater ; aucun essai réel.

DEV-090 : étude du contrat GPT-Live primaire (29/11/2026) : [WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets), [sessions](https://developers.openai.com/api/docs/guides/live-conversations), [délégation](https://developers.openai.com/api/docs/guides/live-delegation). Les événements d'ajout de consignes, contexte factuel et commentaire ne constituent pas une entrée conversationnelle écrite attribuée au spectateur ; le démarrage/continuation Responses concerne le backend délégué, non un tour vocal attribué. Aucun mécanisme direct suffisamment prouvé de tour Twitch typé, distinct du locuteur Discord, avec fin de réponse observable. Ne pas utiliser une instruction injectée, synthétiser artificiellement le message en audio, ni ouvrir une deuxième session. Décision conservatrice conforme au plan : Stream reste classique tant que l'association existe (même suspendue), avec fermeture préalable de Live, indication Config et préférence/budget Discord inchangés ; pas de repli pendant un tour. DEV-090 est désormais Bloqué sur décision propriétaire, hors périmètre de réalisation/validation de PR #60 ; preuve de capacité future et nouvel arbitrage requis, pas d'activation Live Stream ni de clôture fictive.


**Branche identité — complément lecture Stream :** DEV-089 : la sortie liée réutilise le lecteur PCM progressif si le fournisseur et le transport le permettent ; sinon choix WAV avant le début de la synthèse. Une seule synthèse, aucune reprise WAV après erreur du PCM. Le contexte de tour est propagé des observations du lecteur Discord au callback d'avatar sur la boucle ; les niveaux tardifs sont ignorés après la fin. L'écriture OBS ne concerne que les réponses Twitch effectivement liées, jamais le texte vocal Discord ou privé ; nettoyage même en cas d'annulation. Trois tests synthétiques ajoutés (PCM exclusif, révocation sans replay, sous-titres). Pas de mesure matérielle, ni appel payant. CI économique et secrets de 01d88d8 réussies ; reconstruction de ce checkpoint encore à constater.


**Branche identité — DEV-033/034/035 suspendues (29/11/2026) :** socle antérieur conservé : DEV-033/034/035 : PWA, bouton PNG dans le compositeur, sélection/annulation explicites, taille maximale 1 000 000 octets, question obligatoire. POST privé authentifié vers /api/perception/image (même session opaque), après arrêt Live, une observation texte rendue sans HTML, TTS, avatar ni réessai classique. Sélection en RAM, aucun nom envoyé, remise à zéro lors de l'envoi/annulation/changement d'authentification ; abandon et rejet des résultats tardifs par génération/AbortController. Tests Node du client réel avec doubles (taille, retrait, payload, refus fournisseur sans fallback et réponse tardive). Adaptateur local optionnel toujours sans fournisseur concret sélectionné ; pas d'historique multimodal, plusieurs images, autre canal ou recette physique. CI à constater. **État courant :** `PRIVATE_VISION_ENABLED = False`, aucune construction fournisseur, POST /api/perception/image authentifié refusé (409 perception_paused) avant lecture du corps, contrôles PWA conservés dans un template inerte. Reprise uniquement sur décision explicite ; [passation](../operations/handoffs/2026-11-29-chatgpt-suspension-perception.md).


**Branche identité — DEV-073 en cours :** DEV-073 : récurrence quotidienne/hebdomadaire UTC explicite (pas de réinterprétation DST), migration additive transactionnelle des tables routines, prochaine échéance calculée sans rattrapage en O(1), dernier état visible et révocation. Déclencheur local diagnostic_reussi : uniquement après checkpoint final d'un diagnostic natif manuel réussi, confirmation privée, même transaction d'admission, limite 5 min et aucun chevauchement ni cascade d'une routine vers elle-même. Pas d'événement arbitraire, de plan payant, d'envoi automatique ou d'agent en veille. Observations privées actualisées, deux tests synthétiques ajoutés. CI à constater ; reste l'extension des plans autorisés, conditions/paramètres généraux et interface.


**Branche identité — DEV-072 en cours :** DEV-072 : nouveau plan natif `bilan_local` à lancer explicitement dans le même worker privé : inventaire agrégé N1/N2/N3, dates connues et stock retenu, version SQLite, inventaire Git HEAD autorisé par catégorie et révision ; aucun contenu, chemin privé, identifiant brut, fournisseur, extraction IA ni modification de données. SQL borné par progress_handler et timeout de mission ; Git argv/allowlist existants. Un résultat indisponible est explicitement distingué d'un audit d'intégrité ou d'un test de rappel réussi. Plan gratuit à deux étapes, observable par automation_status ; test sur Git/SQLite synthétiques. CI à constater. Les missions payantes/générales, actions externes et hébergement restent ouverts.


**Décision propriétaire du 29/11/2026 : préparer le moteur DEV-072/073 pour une future IA locale, mais suspendre toute utilisation des missions/routines jusqu'à IA locale disponible et autorisation explicite.** Verrou source `MISSIONS_ENABLED=False`, aucun worker, lecture du registre, planification, admission ou démarrage automatique en production ; aucun outil modèle de missions actif. Conserver moteur, données éventuelles, contrats et tests synthétiques ; les rappels DEV-036 et conversations restent indépendants. Les préparatifs hors ligne sont autorisés, pas de déploiement, API, capture ou réactivation. [Passation](../operations/handoffs/2026-11-29-chatgpt-missions-locales-en-pause.md).

**Décision propriétaire du 29/11/2026 : reporter DEV-090 (compatibilité du mode Stream avec GPT-Live Discord).** Limitations du contrat fournisseur déjà étudiées : aucun tour texte Twitch attribué à sa vraie source avec sortie vocale native Discord unique et fin observable suffisamment prouvé. DEV-090 passe Bloqué et sort du périmètre de réalisation et de validation de la PR #60 ; ni annulation ni Done. Reprise uniquement après capacité démontrée et nouvel arbitrage explicite du propriétaire. Conserver DEV-089 Stream classique, y compris les gardes de transition (fermeture Live avant association, pas de double émission ni fallback implicite), les tests existants et la politique Discord 50/40 EUR ; GPT-Live mobile et Discord hors Stream restent inchangés. Aucun développement de contournement ni nouvelle recherche fournisseur dans ce lot. [Passation](../operations/handoffs/2026-11-29-chatgpt-stream-multicanal.md#arbitrage-propriétaire--report-dev-090).


**Branche identité — préparation DEV-072 (toujours suspendue) :** DEV-072 : moteur dormant de plans personnalisés version 1. Adaptateur local_only=True et révision explicites, sélection programmée de confiance, aucun fallback cloud. Proposition une seule fois après demande humaine privée, résultat JSON strict borné (1–8 étapes, 30–3600 s), registre des étapes natives gratuites et raisonnement local textuel ; aucun code, outil arbitraire ou paramètre natif libre. Brouillon SQLite lié au propriétaire/canal, expire 5 min, empreinte du plan, objectif et révision, confirmation ou refus humain, déduplication et reprise explicite. Checkpoints du même travail seulement pour chaque étape locale, sortie et tokens plafonnés, tentatives bornées, aucun coût API réservé. Composition future exige à la fois verrou source levé ET factory locale déclarée ; verrou reste False. Aucun fournisseur concret, interface ni outil de proposition en production. Tests sur doubles de LLM et SQLite, CI à constater.


**Branche identité — NRM-08/11 :** NRM-08/11 : extension additive des index dérivés à un petit vocabulaire français de faits (date de naissance, résidence, métier), relations littérales et événements explicitement datés. Clés versionnées et empreintes sans duplication des textes, FK et invalidation ; conservation des résumés originaux, provenance, distinction dates d'événement et persistance, candidats non vérifiés, contradictions et valeurs coexistantes signalées sans remplacement. Rappel volontaire uniquement, bornes de 3 groupes et 8 observations par groupe. Maintenance explicite par lots keyset des anciens N2/N3 sur copie autorisée, idempotente et sans écriture canonique. Aucun scan automatique du stock, ni nouvel appel IA, ni changement N1/N2/N3. Test intégré sur base temporaire. CI à constater.
