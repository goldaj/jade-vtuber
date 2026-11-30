# Recette conscience de soi et outils multicanaux — 30/11/2026

Décision propriétaire : aligner main et develop sur le chantier (fast-forward vérifié, SHA `70ac9b3cb9c7444f9a001e8f86f29ade14b28be8`), puis travailler **exclusivement** sur chantier-architectural-jade. Aucune fusion des correctifs avant accord. Toutes les sources doivent donner accès aux outils, indépendamment de la source ; distinguer identité vérifiée, disponibilité du service et destination de livraison. Ne pas inventer une restriction supplémentaire sans validation du propriétaire.

## Correctifs

- DEV-060/066/067 : inventaire cognition, consignes explicites classique/Live, consultation réelle cognitive_state (révision, règles et traits actifs), correction durable adressée oralement à Jade.
- DEV-038/069/081 : autorité interne fondée sur le compte lié, pas sur le canal. Inventaire non filtré par canal, indicateur d'autorisation par opération, source Git en lecture seule, autodiagnostic agrégé ; confirmations toujours rattachées au compte/canal et, en vocal, à la session.
- Rappels : identité commune (speaker_id Discord classique et Live), accès propriétaire micro/Twitch lié avec destination mobile existante, Discord conserve sa destination.
- Orchestration : si le fournisseur classique propose les outils seulement en mode non streaming, ne pas choisir la parole anticipée qui les supprimerait. Les règles d'autorité, le catalogue des opérations actives et les suspensions existantes restent en vigueur.

## Recette reproductible

1. Sur mobile : `!jade-correction concision courte`, demander les règles actives et la révision via cognitive_state. Redémarrer Jade, changer de canal vers Discord lié, redemander les règles puis un sujet neuf. Annuler la correction. La persistance est prouvée par la révision et le registre, pas seulement le style apparent.
2. Demander les traits autonomes actuels avant/après plusieurs discussions sur un goût librement choisi par Jade. Une Core de soi choisie ou deux observations N2 distinctes concordantes confirmées par ses réponses peuvent activer un trait. Une mémoire L2 imposée ne suffit pas. Ne pas imposer un goût ni exiger une mutation.
3. Depuis chaque source vérifiée : inventaire, source_list/source_read/source_symbols, diagnostic, cognitive_state, réglages. Essais de refus sur comptes non liés ; confirmer un réglage dans la même session, annuler puis tester après déliaison. Tests synthétiques ajoutés ; CI et essai réel à constater.

## Points à arbitrer avant extension

- Génération de documents : le micro PC et Twitch n'ont pas de transport de pièces jointes. Choisir la destination et le comportement pour un spectateur Twitch non lié ; ne pas annoncer un fichier livré sans route. L'ancien HTTP local n'a pas d'identité propriétaire équivalente à celle de la PWA.
- Continuité : les commandes de tâches/transfert existantes sont privées ; distinguer invocation explicite par le propriétaire sur un canal public et injection implicite de tâches privées. Décision à obtenir avant de changer la diffusion.
- Missions/routines, vision et Stream GPT-Live restent suspendus. Aucun test matériel, appel payant ni base privée modifiée par cet agent. Aucun changement de statut Done.

## Arbitrage propriétaire suivant — informations publiques et liberté d'action

Les informations internes non sensibles sont consultables par tous : capacités, code versionné filtré, diagnostic agrégé, règles, traits, profil de voix, état corporel, réglages numériques et historique terminé sans codes. Toute demande hors propriétaire reste facultative ; Jade peut refuser explicitement. Seul le propriétaire vérifié peut confirmer une modification de réglage, imposer une correction de style ou une mémoire ordinaire. Les Core restent librement choisies.

Interdiction de divulgation des secrets même au propriétaire. Filtrage local des valeurs de configuration connues et formes reconnaissables avant contexte classique/Live, résultats d'outils, lecture de code et texte/commandes. L'index Git reste borné aux fichiers suivis autorisés. Ce filtre est une défense en profondeur, non garantie de reconnaissance de secrets arbitraires, déguisés ou audio natif GPT-Live ; aucune lecture du coffre par le modèle.

CI précédente 1c36499 : les trois workflows réussis. Nouveaux tests ajoutés ; nouvelle CI et recette réelle à constater. PR #65 en brouillon, aucun merge.

### Documents accessibles depuis le PC

Arbitrage : pas de livraison requise au propriétaire. Les documents générés sont conservés dans le magasin existant 24 h, avec leur texte source borné et consultation par Jade (document_list/read). Twitch peut aussi créer localement si Jade accepte ; pas de diffusion automatique. Documents accessibles à l'identité de création (propriétaire partagé sur comptes liés), pas de lecture arbitraire du disque. Refus de création en cas de secret reconnaissable, y compris les chaînes d'un ZIP décodé. Les anciens fichiers sans texte source associé ne sont pas relus par ce nouvel outil.

Les rappels personnels, confirmations globales, transferts et droits de comptes gardent leurs protections métier ; une suggestion d'un tiers ne peut forcer une action du propriétaire. La décision autonome de modifier directement un réglage global à la demande d'un tiers n'est pas ajoutée dans ce lot ; arbitrage complémentaire requis sur les limites d'action et les destinations des rappels publics.

### Frontières complémentaires

Vérification des arguments des outils avant effet, recherche web directe et transfert, curation et écritures de mémoire, rappels, projection de transcription Live et journaux. Les lectures de règles supervisées sont publiques, les mutations restent réservées à l'autorité propriétaire. Détection bornée de secrets connus/reconnaissables ; aucun accès aux secrets de configuration depuis les outils du modèle. La voix native GPT-Live n'est toujours pas inspectée avant audition. Pas de modification des branches main/develop.

### Retour de recette complémentaire : écriture supervisée en conversation naturelle

Le propriétaire précise que lui seul peut demander une modification des réglages globaux. Jade déclarait pouvoir consulter les corrections mais pas écrire dedans : constat confirmé, le catalogue exposait cognitive_state mais aucun mutateur LLM.

DEV-067/038/069 : trois opérations de l'outil commun jade_runtime_action (feedback_set, feedback_undo, feedback_forget) écrivent dans le registre typé existant. Une demande humaine authentifiée explicite d'enregistrement supervisé (par exemple « ajoute dans ton apprentissage supervisé que je préfère des réponses détaillées sur le code ») permet l'écriture directe. Les formulations qui demandent une interprétation plus incertaine produisent une proposition typée, pas une mutation ; confirmation humaine naturelle distincte (« Oui, enregistre cette correction. »), annulation orale possible, TTL 5 min, empreinte du tour, contexte du canal et historique de règles vérifiés dans la transaction. Aucune approbation inventée par le modèle, pas de simple « oui » hors contexte. Les formulations exactes déjà reconnues restent instantanées. Lecture pour tous ; écriture et confirmation par propriétaire vérifié uniquement ; les tiers ne changent pas les réglages ni les règles supervisées. Le périmètre reste celui des cinq dimensions et quatre portées existantes, aucun prompt libre ni réentraînement. Core autonomes inchangées.

Consignes et catalogue classique/Live explicitent l'écriture réelle. Le modèle reçoit le résultat et la révision persistée ; Live rafraîchit les règles à la frontière de délégation existante. Régression synthétique : requête naturelle via outil réel, persistance, six sources liées, usurpation/déliaison, proposition/confirmation/rejeu, annulation, invalidation après nouvelle règle, effacement, Live simulé. CI précédente bc8e972 entièrement verte ; CI du nouveau commit et recette physique à constater. Travail sur chantier exclusivement, PR #65 brouillon.

Contrôle complémentaire : les confirmations anciennes sans proposition ne peuvent pas valider une future demande, un changement suivi d'un effacement invalide une proposition concurrente, et les reformulations « rajouter un élément » / « le fait que » sont prises en compte. Les valeurs de test correspondent à la phrase réellement prononcée. Une préférence hors des dimensions existantes doit être signalée plutôt que convertie arbitrairement.

Premier passage CI du commit 21adf28 : scan vert, suite économique 2 échecs (scénario de proposition invalidée sur le même canal au lieu d'un autre ; refus Live dû à Work.valid() appelé depuis le thread de stockage). Correctifs successifs : test de concurrence intercanaux et transaction courte sur la boucle propriétaire, avec contrôles d'expiration conservés. Nouvelle CI à constater, sans faux résultat de recette réelle.

### Retour propriétaire : apprentissage supervisé réellement naturel, débit de parole, correction immédiate

Le propriétaire refuse la validation par phrase exacte et accepte les erreurs d'interprétation réversibles. La CI du 348bc6d était intégralement verte mais couvrait une politique produit incorrecte. Nouvelle règle : le LLM interprète l'intention durable du propriétaire dans le tour, écrit/modifie/annule/efface directement via feedback_set/undo/forget. Le code contrôle compte lié, schéma typé, validité, déduplication par tour/règle (session vocale incluse), secrets ; aucun test de formulation ni seconde confirmation. Le modèle doit reformuler le résultat effectivement écrit et peut demander une précision si le sens est incomplet. Les anciennes propositions non appliquées sont abandonnées ; règles actives et historique conservés. Le propriétaire corrige toute erreur par une nouvelle demande naturelle ; aucune autorité accordée aux tiers sur les réglages ou règles supervisées.

Ajout de la dimension débit vocal global (lent, normal, rapide). Les règles influencent la consigne de dialogue et GPT-Live, avec priorité sur les consignes de rythme de la voix configurée et sur l'indication d'émotion. Le TTS classique OpenAI lit le registre à la synthèse WAV ou PCM et utilise 0,85 / 1,0 / 1,5, sans modification de la configuration de base ; après effacement, retour au débit configuré. Le choix de ces valeurs est une décision d'implémentation réversible ; GPT-Live natif n'a pas de vitesse numérique déterministe, ni de garantie acoustique. Adaptateurs externes sans raccordement explicite : consigne de style seulement. Les cinq autres dimensions restent typées et contextualisables ; la concision précise les phrases courtes. Le débit est global pour le contrôle physique du TTS. Tests hors ligne du contrat, de persistance et des paramètres réels de synthèse avec doubles. CI et écoute réelle à constater ; main/develop inchangées.

Précision finale : le runtime laisse désormais le LLM interpréter même les phrases naturelles déjà reconnues par l'ancien parseur, si l'outil est connecté. Les commandes techniques et le repli sans outils restent compatibles. L'inventaire des actions précise que l'approbation requise est la demande actuelle du propriétaire vérifié et qu'aucune confirmation additionnelle n'est demandée ; les réglages globaux conservent leur contrat séparé.
