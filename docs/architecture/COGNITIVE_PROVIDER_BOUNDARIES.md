# Jade — frontières de composition et continuité cognitive

**Branche dédiée `feature/identite-continuite-cognitive`, DEV-056/060/066/067/070/071/082.**
Cette vue complète les atlas historiques ; elle décrit les interfaces codées sur la branche, pas une migration réelle vers un fournisseur local. [Plan](../backlog/PLAN-IDENTITE-CONTINUITE-COGNITIVE.md) · [Passation](../operations/handoffs/2026-11-29-chatgpt-identite-continuite-cognitive.md).

```mermaid
flowchart TD
  T[Transports et autorisation existants] --> R[Runtime et arbitre]
  R --> D[Dialogue / préparation Live]
  M[MemoryRepository / SQLite canonique] --> I[Identité versionnée, règles, traits]
  M --> Q[Rappel local et provenance]
  I --> D
  Q --> D
  D --> C[ChatBackend]
  D --> LM[LiveProvider mobile]
  D --> LD[DiscordLiveBackend]
  R --> W[SearchProvider / outils]
  C --> O[Reply normalisée et audience]
  O --> S[SynthesisBackend]
  ST[TranscriptionBackend] --> T
  O --> A[RendererBackend / GatewayBackend]
  P[SpendBackend et politique Discord] --> LD
```

## Interfaces et cycle de vie

- **CLI actuelle :** mêmes fournisseurs et mêmes chemins, règles d'autorisation, budgets, options, rétention, historique et rendu. Aucun fournisseur nouveau ni bascule automatique. Les drapeaux et secrets privés continuent de contrôler les transports réels.
- **Composition explicite locale :** `RuntimeProviders` injecte des fabriques de confiance dans `main.console` ; `RuntimeComponents` déclare les points de substitution locaux. Ces fabriques ne sont pas un paramètre utilisateur public, une action du modèle, un mécanisme de plugin téléchargé ni un sélecteur de production. Une factory fournie invalide est refusée ; aucun repli sur OpenAI/Tavily ou un vrai connecteur après échec. Les composants locaux non substitués conservent leur chemin normal et leurs permissions explicites. `ProviderScope` possède les instances construites et ferme les ressources une fois ; le contexte async hotkeys garde son propre cycle de vie.
- **Voix classique :** soit un `SpeechBackend` combiné, soit une paire STT/TTS explicite. `SpeechPair` ne relance jamais une synthèse ou une transcription chez un autre fournisseur. Les intentions et le rendu audio existants restent en place. `PCMActivityBackend` est une mesure locale bornée, pas un nouveau VAD sémantique.
- **Live :** contrat de session et événements compatible avec l'adaptateur actuel. Les identifiants distants, registres de sessions et dépenses explicitement substitués utilisent un namespace dédié. Aucun accès aux journaux du fournisseur précédent. Discord reste soumis à sa politique de dépenses, au consentement et aux états de session ; le mobile n'a aucun plafond financier. Une implémentation réelle d'un autre protocole doit traduire les événements et démontrer ses propres garanties, sans repli facturé implicite.
- **Stockage :** `RecallBackend` et `MemoryRepository` exposent les opérations de domaine ; `IdentityTransactions` préserve les transactions SQLite nécessaires aux révisions et droits. Le repository substitué utilise le même chemin privé canonique ; il n'est pas un moteur de données distant. L'autorité mémoire, la purge, les FK et le rollback ne sont pas délégués au LLM. Toute migration vers un dialecte différent est un travail distinct avec migration transactionnelle, export/import, restauration et recette.
- **Transports/rendu :** l'injection porte sur les connecteurs texte et les passerelles, le microphone, le renderer et le contrôle de hotkeys. L'adaptateur vocal Discord demeure le bridge d'autorisation/segmentation/transport existant, non remplacé par un modèle ; ses fournisseurs STT/TTS, Live et mesure PCM sont remplaçables. Pas de nouvelle abstraction corporelle ou vocale complète DEV-078/079, pas de modification des modèles r21/r20. La rotation native des identifiants Twitch exige le connecteur natif ; une factory Twitch explicite ne peut activer cette rotation. Hotkeys restent loopback uniquement.

## Matrice des preuves hors réseau

| Famille | Contrat / raccordement | Tests de référence |
| --- | --- | --- |
| Dialogue, identité | ChatBackend ; CognitiveIdentity et snapshot commun | test_jade_cognitive_identity, test_jade_cognitive_corpus, test_jade_runtime_providers |
| STT et TTS | TranscriptionBackend / SynthesisBackend / SpeechPair | test_jade_runtime_components, tests audio classiques et mobile existants |
| Recherche et outils | SearchProvider / ToolActions ; services locaux documents/rappels inchangés | test_jade_runtime_providers (limite/panne), tests de recherche/outils existants |
| Live mobile | LiveProvider / LiveChannel | test_live_runtime, test_live_bridge, tests de sessions/récupération |
| Live Discord / coût | DiscordLiveBackend / SpendBackend | test_jade_runtime_components, test_discord_live, test_discord_live_policy |
| Activité PCM | PCMActivityBackend, PcmTurnSegmenter | test_jade_runtime_providers, tests de segmentation/Discord Live |
| Mémoire | RecallBackend / MemoryRepository / IdentityTransactions | test_jade_runtime_providers, test_jade_cognitive_corpus et tests d'autorité, purge, effacement et transfert |
| Transport | GatewayBackend / DiscordTextBackend / TwitchTextBackend / MicrophoneBackend | test_jade_runtime_components, test_jade_runtime_providers, tests des connecteurs réels hors réseau |
| Renderer / hotkeys | RendererBackend / HotkeyBackend | test_jade_runtime_providers, test_jade_runtime_components ; aucun rendu physique prétendu |
| Vision / fournisseur externe de modération | non raccordés | sans objet : aucun fournisseur fictif présenté comme réel |
| Observabilité | journal/mesures locaux, SpendBackend isolé | tests de métriques, dépenses et confidentialité ; pas de fournisseur distant de logs ajouté |

La suite CI doit être vérifiée sur le SHA courant. Les doubles vérifient la composition, le contrat et les erreurs, pas la similitude de personnalité générée ni la qualité vocale/visuelle réelle. Les tests de droits existants sont conservés sans assouplissement.


## Lot 6 — cycle de vie d'un module visuel optionnel

DEV-082 / lot 6 (ARC-14/15/16 résiduels) : isolation du démarrage renderer natif ou injecté. ProviderScope refuse une même instance sous deux autorités de fermeture incompatibles et interdit l'alias d'un module à libération indépendante. Un renderer indisponible (OSError/RuntimeError) est libéré avant dialogue, sans fallback vers un autre renderer, sans changer les canaux, sans afficher le détail de panne ; un contrat invalide reste refusé. Tests de double propriété, libération exclusive et continuité de conversation avec renderer natif/injecté défaillant. Pas de hot-swap, ni migration, ni validation matérielle. CI du HEAD à constater ; ARC-14/15/16 restent ouverts.

## Lot 6 — négociation PCM

DEV-082 / ARC-16 : négociation locale de la capacité PCM d'un fournisseur explicitement injecté. Le chemin classique, la parole anticipée et la session Stream utilisent le même contrôle booléen strict et méthode callable. SpeechPair refuse aussi directement un PCM non déclaré ; OpenAIServices expose la capacité réelle de son modèle sans appel réseau. Les chemins natifs/historiques restent compatibles. Si PCM indisponible, sélection WAV avant demande ; aucun rejeu après échec ni changement de fournisseur. Tests synthétiques de refus et d'activation, de synthèse WAV unique en Discord classique et Stream, et d'absence de ffplay. CI du HEAD à constater ; aucun test matériel ni appel facturé.

## Lot 7 — supervision transversale

Lot 7 / DEV-038/069 et ARC-17 : lecture privée à la demande runtime_health, raccordée au Runtime. Fenêtre locale bornée par groupe, concurrence, mesures observées, tokens déclarés ; projection limitée aux plateformes et phases connues, aucun identifiant, contenu, lecture de logs, appel réseau ni estimation d'audition/coût. Les groupes Live natifs ne sont pas assimilés aux tours classiques. Refus avant consultation pour les identités non autorisées ; revalidation après lecture. La redaction des commandes de confirmation d'action et des formulations explicites de code est étendue aux journaux détaillés et autonomes (best-effort, ne remplace pas la confidentialité du journal ni une politique de conservation). Tests synthétiques ajoutés. CI HEAD à constater ; aucun effet, appel payant ou validation matérielle.


## DEV-082 — parité de négociation mobile et isolation de vision

DEV-082/ARC-16 : la composition explicite du mobile transmet le mode adaptateur au parcours NDJSON et WebSocket ; comme Discord/Stream, la sélection PCM exige une capacité booléenne True et une méthode callable. Le fournisseur WAV reste celui choisi, aucun second appel après échec PCM. La fermeture WebSocket ferme explicitement le générateur audio, y compris interruption, avant preuve audio. La création facultative du moteur vision local peut échouer avec OSError/RuntimeError sans empêcher les conversations ; un contrat invalide reste refusé, aucun autre moteur n'est sélectionné. Tests de capacité et de composition ajoutés. Pas de hot-swap ni fallback automatique, pas de fournisseur réel ni appel facturé. CI à constater.


## DEV-038/069 — observation des missions et routines

DEV-038/069/072/073 : outil de consultation privée automation_status raccordé au registre RuntimeActions et au moteur réellement démarré. Inventaire paginé des missions et routines, échéances et états réellement persistés ; détails bornés de checkpoints validés par SQLite. Autorité propriétaire vérifiée avant accès, dans la transaction et après résultat, aucune action ni nouvelle exécution, ni code de confirmation, identité brute, token ou fingerprint retourné. Lecture seule : pas de purge, d'admission, de LLM de fond ni d'effet externe. Tests de refus, état queued sans résultat et succeeded avec checkpoint. CI à constater. Les autres résultats de fonctions et actions à effets restent ouverts.


## Suspension de la perception — décision propriétaire du 29/11/2026

Le socle d'entrée image décrit plus haut est conservé mais **inactif** : `PRIVATE_VISION_ENABLED = False`, aucun fournisseur vision construit, refus HTTP avant lecture du corps et contrôles PWA inertes. Ne pas poursuivre les travaux médias visuels ni réactiver sans nouvelle demande explicite. Les autres contrats et mesures restent ouverts. [Passation](../operations/handoffs/2026-11-29-chatgpt-suspension-perception.md).


## DEV-082 — registre versionné et négociation des contrats actifs

DEV-082/ARC-14/15/16/17 : catalogue central des familles de contrats v1, méthodes requises et capacités facultatives. Composition explicite des adaptateurs actifs via ProviderScope.registered ; négociation de déclarations AdapterDeclaration (version/famille/capacités, refus avant utilisation), compatibilité des anciens adaptateurs signalée shape_only, pas de capacité optionnelle utilisée si déclarée absente (chat/PCM/rappel structuré). Registre de composition local consultable par runtime_health propriétaire : accepté/refusé/indisponible/non observé, fermeture observée ou échec ; aucun ID, nom de classe, secret ou appel réseau. Les contrats natifs non enregistrés ne sont pas déclarés défaillants. Panne optionnelle web OSError/RuntimeError isolée du dialogue, fermeture exclusive si instanciée, aucun fallback ; contrat invalide fatal, pas de hot-swap. Tests de déclaration, refus version, compatibilité, fermeture et panne ; CI à constater. Vision/missions/Stream Live inchangés, pas de travail incarnation.


## DEV-082 / ARC-17 — résultats de fournisseurs

DEV-082/ARC-17 : validation des résultats classiques et web avant preuve de réussite. Les réponses et fragments LLM non textuels sont refusés avant journalisation brute, parsing, déduplication et écriture de l'historique ; fermeture du flux existante préservée. Une phrase déjà émise avant une panne ultérieure n'est pas rétractable. La recherche exige une SearchResponse canonique, au plus 5 SearchHit, champs bruts bornés, URL HTTP(S) sans identifiants, crédits finis non négatifs et ID borné ; un résultat invalide est journalisé failed, jamais success, sans résultats bruts ni deuxième appel. Un résultat vide valide reste un succès sans source. Tests synthétiques ajoutés (sorties invalides, retry explicite, fermeture, recherche valide/vide). CI à constater ; aucun appel réel. Ne pas commencer DEV-078/079.


## DEV-082 — validation du PCM et de la corrélation

DEV-082/086 : refus d'une réponse dont l'origine, la date observée ou la séquence ne correspond pas au tour, avant plan/accusé/livraison ; refus d'un plan d'une autre origine, destinations dupliquées et preuves non typées. Un PCM explicitement déclaré sélectionné doit produire un itérateur async ; None ou résultat incohérent après invocation = échec, pas de nouvelle synthèse WAV (prévention double coût). Le commit précédent 50e4b2 valide déjà les sorties LLM et SearchResponse avant journalisation/succès. Contrats historiques natifs conservés, aucune modification de l'identité vocale/corporelle ni de fonctionnalité suspendue. Tests de non-régression et refus ajoutés ; CI à constater.


## DEV-082 — validation de résultats Live et voix

DEV-082/ARC-16/17 : validation du résultat normalisé mobile Live avant remise du SDP ou raccordement de session. ID opaque, SDP et expiration contrôlés au runtime même pour un adaptateur substitué ; réponse invalide avec ID valide → fermeture/réconciliation, ID absent ou non valide → création inconnue, pas de réessai ni de fallback. Les erreurs fournisseur ne peuvent pas injecter d'ID non valide dans la récupération. Le couple STT/TTS explicite vérifie le type de transcription (silence vide autorisé), le résultat TTS (bytes non vides et transcription texte) ; la synthèse WAV classique combinée explicite vérifie également ce contrat avant livraison. Pas de preuve de décodage WAV/qualité sonore, ni de nouvelle politique de budget, ni de changement du Live Stream suspendu. Tests synthétiques de fermeture, état inconnu, sortie audio invalide et absence de réessai ajoutés. CI à constater ; aucun appel payant, déploiement, recette matérielle ni travail d'incarnation.


## État final du périmètre engagé

La CI du SHA code `7132f03` est intégralement verte (Linux et Windows, y compris exports isolés, suite économique et scan secrets). [Constat détaillé et limites](../operations/handoffs/2026-11-29-chatgpt-memoire-contrats-residuels.md#constat-final-ci-et-arrêt-de-la-réalisation). Aucun correctif de développement identifié dans ce lot ; revue/validation distincte et intégration restent à réaliser. Les objectifs prospectifs ARC-14/15/16/17 non couverts par les incréments décrits restent des évolutions distinctes, pas une promesse de modularité universelle. Ne pas engager DEV-078/079 sans nouvel accord.
