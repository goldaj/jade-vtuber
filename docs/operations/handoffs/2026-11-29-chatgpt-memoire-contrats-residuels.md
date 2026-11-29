# Mission : finalisation mémoire puis contrats techniques — 29/11/2026

- Agent ChatGPT ; branche `feature/identite-continuite-cognitive`, PR #60 ; base `4332bfb` (64 commits).
- **Décision propriétaire du 29/11/2026 (reprise suivante) : terminer d'abord la mémoire résiduelle NRM-07/08/11/13, puis les contrats techniques DEV-082/ARC-14/15/16/17 applicables.** Ne pas engager DEV-078/079 (incarnation portable) avant nouvel accord explicite. Perception, missions/routines et DEV-090 restent suspendues selon décisions précédentes. Pas d'appel payant, base personnelle, recette physique, fusion ni déploiement. Revue Codex distincte ultérieure.
- CI de base : économique/secrets/Linux et export Linux verts, deux jobs Windows en échec sur `test_mission_release_lock_leaves_memory_and_dialogue_available` (WinError 32 SQLite ouvert dans le test). Corrigé par fermeture explicite ; recontrôler le nouveau HEAD.

## Lot mémoire — NRM-08/11

NRM-08/11 : extension additive des index dérivés à un petit vocabulaire français de faits (date de naissance, résidence, métier), relations littérales et événements explicitement datés. Clés versionnées et empreintes sans duplication des textes, FK et invalidation ; conservation des résumés originaux, provenance, distinction dates d'événement et persistance, candidats non vérifiés, contradictions et valeurs coexistantes signalées sans remplacement. Rappel volontaire uniquement, bornes de 3 groupes et 8 observations par groupe. Maintenance explicite par lots keyset des anciens N2/N3 sur copie autorisée, idempotente et sans écriture canonique. Aucun scan automatique du stock, ni nouvel appel IA, ni changement N1/N2/N3. Test intégré sur base temporaire. CI à constater.

Suite : NRM-07 mesures comparatives et optimisations justifiées ; NRM-13 intégrité/transfert/restauration, puis DEV-082 contrats techniques. Aucune clôture Done ni validation Codex intermédiaire. Ne pas commencer l'incarnation après ce lot.


## Lot mémoire — NRM-07

NRM-07 : benchmark local synthétique, SQLite mémoire, 100k tours N1, 50k mémoires N2/N3 liées, 1k Core autobiographiques, 25 répétitions chaudes, page 15, projection réduite avec mêmes prédicats et ordre. P50/P95 ms avant→après : N1 récent 29,228/31,1954→0,0102/0,0132 ; N2 récent 9,4935/10,3706→0,0117/0,0138 ; N1 mot-clé 31,1494/36,3176→0,6167/0,8027 ; global mot-clé (1% tours) 54,2313/56,1249→0,4075/0,4827 ; global absent 59,717/62,1749→72,69/75,4294 (régression, signalée). Pages SQLite 29 593 600→37 548 032 octets (~+26,9% fixture). Index de récence globaux sur ordre exact (y compris ID textuel N1), retenus pour pages récentes et recherche positive ; coût disque/écriture et pire cas LIKE non résolus, aucune promesse globale. Script reproductible scripts/benchmark_memory_queries.py ; test MemoryStore compare 36 requêtes/paginations avec/sans index, ties/TTL et EXPLAIN. Correction de la recherche d'une date contradictoire après filtrage de rétention/niveau. Aucun accès base réelle, aucun changement de recherche/permissions, CI à constater.

Suite : intégrité des transactions et transfert/restauration NRM-13, puis contrats techniques. Recontrôler le HEAD et le correctif Windows. Ne pas engager l'incarnation.


## Lot mémoire — NRM-13

NRM-13 : transactions BEGIN IMMEDIATE avant contrôles d'identité/consentement des opérations en lecture puis écriture (inscription, mémorisation, tours N1, Core, création/consommation de code, déliaison), sans modifier les règles ni les chemins existants. Transfert : manifeste strict, taille bornée avant lecture, refus d'une destination ou de sidecars SQLite préexistants, publication sans écrasement conservée. Tests : échec tardif de migration et rollback DDL intégral ; deux confirmations concurrentes d'un même code (une seule admise), sauvegarde WAL pendant écriture non commitée, restauration et déliaison, conflits indexés et suppression autorisée, original intact, sidecar refusé. Uniquement fixtures temporaires ; aucune migration de base personnelle. La restauration reste hors ligne vers nouveau chemin, archive non chiffrée, contrôle matériel/base réelle et mesures de taille/écriture en exploitation ultérieurs. CI à constater.

La réalisation mémoire est à contrôler en CI ; limites volontairement conservées : grammaire littérale non exhaustive, pas de fusion automatique ni d'extraction systématique LLM, reprise du stock sur copie autorisée uniquement, benchmark synthétique (recherche absente plus coûteuse). N1/N2/N3 et permissions inchangés. Passer ensuite uniquement aux contrats techniques, ne pas engager DEV-078/079.


## Lot contrats techniques — DEV-082

DEV-082/ARC-14/15/16/17 : catalogue central des familles de contrats v1, méthodes requises et capacités facultatives. Composition explicite des adaptateurs actifs via ProviderScope.registered ; négociation de déclarations AdapterDeclaration (version/famille/capacités, refus avant utilisation), compatibilité des anciens adaptateurs signalée shape_only, pas de capacité optionnelle utilisée si déclarée absente (chat/PCM/rappel structuré). Registre de composition local consultable par runtime_health propriétaire : accepté/refusé/indisponible/non observé, fermeture observée ou échec ; aucun ID, nom de classe, secret ou appel réseau. Les contrats natifs non enregistrés ne sont pas déclarés défaillants. Panne optionnelle web OSError/RuntimeError isolée du dialogue, fermeture exclusive si instanciée, aucun fallback ; contrat invalide fatal, pas de hot-swap. Tests de déclaration, refus version, compatibilité, fermeture et panne ; CI à constater. Vision/missions/Stream Live inchangés, pas de travail incarnation.

Les trois commits mémoire 8cb7c3a, 9f742f0, 4bf2ed9 passent la CI économique et secrets ; reconstruction finale à constater. Suite : validation des résultats aux frontières et tests de non-régression des contrats. Arrêt après ce périmètre, avant DEV-078/079.


## Lot contrats techniques — validation des résultats

DEV-082/ARC-17 : validation des résultats classiques et web avant preuve de réussite. Les réponses et fragments LLM non textuels sont refusés avant journalisation brute, parsing, déduplication et écriture de l'historique ; fermeture du flux existante préservée. Une phrase déjà émise avant une panne ultérieure n'est pas rétractable. La recherche exige une SearchResponse canonique, au plus 5 SearchHit, champs bruts bornés, URL HTTP(S) sans identifiants, crédits finis non négatifs et ID borné ; un résultat invalide est journalisé failed, jamais success, sans résultats bruts ni deuxième appel. Un résultat vide valide reste un succès sans source. Tests synthétiques ajoutés (sorties invalides, retry explicite, fermeture, recherche valide/vide). CI à constater ; aucun appel réel. Ne pas commencer DEV-078/079.

À vérifier ensuite : CI du HEAD, contrat audio/Live et validation des sorties aux frontières restantes, tests transverses. Maintenir les suspensions et la règle de non-démarrage de l'incarnation portable.


## Lot contrats techniques — frontières de livraison et PCM

DEV-082/086 : refus d'une réponse dont l'origine, la date observée ou la séquence ne correspond pas au tour, avant plan/accusé/livraison ; refus d'un plan d'une autre origine, destinations dupliquées et preuves non typées. Un PCM explicitement déclaré sélectionné doit produire un itérateur async ; None ou résultat incohérent après invocation = échec, pas de nouvelle synthèse WAV (prévention double coût). Le commit précédent 50e4b2 valide déjà les sorties LLM et SearchResponse avant journalisation/succès. Contrats historiques natifs conservés, aucune modification de l'identité vocale/corporelle ni de fonctionnalité suspendue. Tests de non-régression et refus ajoutés ; CI à constater.

Arrêt du développement à l'issue de ce lot et des vérifications/corrections directement liées. DEV-078/079 attendent la décision du propriétaire. La recette de fournisseurs réels et de nouveaux modules, les mesures matérielles et la validation Codex restent des travaux distincts ; les cartes suspendues et budgets restent inchangés. Aucun merge ni déploiement.


## Dernier contrôle des frontières — mobile Live et voix classique

DEV-082/ARC-16/17 : validation du résultat normalisé mobile Live avant remise du SDP ou raccordement de session. ID opaque, SDP et expiration contrôlés au runtime même pour un adaptateur substitué ; réponse invalide avec ID valide → fermeture/réconciliation, ID absent ou non valide → création inconnue, pas de réessai ni de fallback. Les erreurs fournisseur ne peuvent pas injecter d'ID non valide dans la récupération. Le couple STT/TTS explicite vérifie le type de transcription (silence vide autorisé), le résultat TTS (bytes non vides et transcription texte) ; la synthèse WAV classique combinée explicite vérifie également ce contrat avant livraison. Pas de preuve de décodage WAV/qualité sonore, ni de nouvelle politique de budget, ni de changement du Live Stream suspendu. Tests synthétiques de fermeture, état inconnu, sortie audio invalide et absence de réessai ajoutés. CI à constater ; aucun appel payant, déploiement, recette matérielle ni travail d'incarnation.

Le développement engagé de la mémoire et des contrats se termine ici, sous réserve de corrections de CI directement liées. Ne pas engager DEV-078/079 sans arbitrage explicite ; ne pas fusionner, ne pas déployer. Les validations de fournisseurs réels, le hot-swap universel, l'extraction de nouveaux modules et les recettes matérielles ne sont pas déclarés livrés.
