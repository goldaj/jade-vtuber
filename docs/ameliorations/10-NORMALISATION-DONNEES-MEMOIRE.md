# Normalisation des données, événements et souvenirs

**Idée du propriétaire — 18 novembre 2026.** Objectif : rendre les **entrées, sorties, échanges entre modules et données mémorisées** de Jade cohérents, typés, facilement traitables et retrouvables, y compris lorsque le contenu entrant est brut/non structuré (parole, texte libre, images, vidéos). Priorité **P2 (chantier structurant)**, à affiner par mesure. **Décision du 29/11 :** NRM-01 à 06 transférées dans DEV-086 (P1), début sur PR #60 ; les idées mémoire restantes demeurent prospectives.

## Intention produit

Jade doit recevoir des contenus hétérogènes, les transformer **une seule fois au bon endroit** en représentations canoniques utiles, puis les transmettre entre modules sans reconvertir, reparcourir ou réinterpréter inutilement les mêmes informations. Les connaissances durables doivent être **structurées, indexables, sourcées, mises à jour et récupérées rapidement** pour que le moteur IA ne lise pas un historique entier à chaque question.

**Attention :** « normaliser » ne signifie ni tout traduire en JSON, ni découper chaque phrase en dizaines de colonnes SQL, ni remplacer le langage naturel par des champs rigides. Le brut et sa provenance restent disponibles si autorisés ; l'extraction structurée est une **vue dérivée**, susceptible d'erreurs et de corrections. Un schéma uniforme peut réduire les conversions et les ambiguïtés, mais ne garantit pas un gain de latence : benchmark obligatoire.

## A. Interactions et événements canoniques

Les six idées NRM-01 à 06 sont désormais suivies uniquement en [DEV-086](../backlog/01-DEVELOPPEMENT.md) ; critères et phasage dans le [plan Stream](../backlog/PLAN-STREAM-MULTICANAL.md).

## B. Mémoire SQLite : structuration et recherche

L'**existant à préserver** sur `develop` comporte déjà un schéma SQLite actuel avec `persons`, `identities`, `memories` (dont ordinaires/Core), `jade_self_core`, `conversation_turns`, des contraintes de clés et des index par identité, portée et chronologie (voir `src/jade_runtime/memory_store.py`). La récupération actuelle reste principalement **chronologique et bornée**. Il ne faut ni présenter la base comme entièrement dénormalisée, ni détruire ces acquis.

| ID | Priorité / nature | Amélioration proposée / résultat attendu |
| --- | --- | --- |
| NRM-07 | P2 / E | **Audit de la structure SQLite réelle et des requêtes** : vérifier normalisation relationnelle appropriée (identités, entités, relations, souvenirs, provenance), duplication, contraintes, cardinalités, index composites, taille et requêtes coûteuses avec `EXPLAIN QUERY PLAN`. Ne changer que ce qui apporte un bénéfice démontré. |
| NRM-08 | P2 / P | **Souvenirs structurés et typés si utile** : représentation de faits/événements/préférences/relations avec sujet, prédicat ou catégorie, valeur, temporalité, auteur/source, confiance, statut (actif, remplacé, contesté), version et niveau de visibilité. Garder un résumé naturel et une référence vers les messages originaux ; éviter des catégories artificielles qui déforment les souvenirs. |
| NRM-11 | P2 / P | **Déduplication et gestion des versions de faits** : fingerprint exact + rapprochement sémantique contrôlé, liens entre souvenirs confirmés/contredits/corrigés, fusion prudente, archivage/expiration explicites ; jamais de suppression silencieuse d'une nuance ou d'une relation. La gestion/version des faits reste ici ; l’expansion associative pour le rappel conversationnel relève désormais de DEV-070. |
| NRM-13 | P2 / C | **Migration SQLite incrémentale** : plan de version, sauvegarde et restauration testée, transactions atomiques, migration des données existantes sans perte, compatibilité des anciens tours, tests de liaison/déliaison d'identité et rollback. Aucune réécriture en masse sans résultats de benchmark. |

## C. Contrat d'architecture envisagé

```text
Source externe (Discord / Twitch / PC / PWA / image / vidéo / API)
    -> Adaptateur de source (parsing + vérification identité / permissions)
    -> Événement canonique versionné + payload typé + référence au brut
    -> Pipeline de traitement / enrichissement facultatif
       -> Mémoire : faits structurés, provenance, index et permissions
       -> Dialogue : contexte ciblé (sans tout recharger)
    -> Événement de résultat normalisé
    -> Routeur d'audience / de modalité
    -> Adaptateur de sortie spécifique (texte / voix / avatar / média)
```

- **Une seule conversion nécessaire à la frontière**, pas d'analyses structurelles redondantes dans chaque module ; préserver les métadonnées de consentement et de provenance d'un bout à l'autre.
- **Distinction contenu brut / représentation canonique / interprétation IA / souvenir confirmé** : ne jamais prendre un résultat probabiliste pour une donnée sûre.
- **Modularité maintenue** : un fournisseur STT/TTS/LLM/vision/SQLite peut être échangé par adaptateur sans obliger tout le runtime à adopter son format natif. Voir [05-ARCHITECTURE-IA.md](05-ARCHITECTURE-IA.md).
- **Pas de sur-normalisation** : les données relationnelles peuvent être normalisées, mais des vues dénormalisées, caches et index spécialisés peuvent accélérer la lecture ; la performance réelle, pas la pureté du schéma, guide la décision.
- **Pas d'appel IA systématique pour convertir des données simples** : validation déterministe locale d'abord ; extraction IA asynchrone, limitée et utile quand l'information est ambiguë/non structurée.

## Critères d'acceptation à utiliser lors de la future implémentation

1. Ajouter une source, un fournisseur ou une sortie **sans nouvelle logique de parsing dans le cœur** ; événements validés par contrat, versions testées.
2. Pour une même personne consentante, retrouver un fait précis parmi un historique étendu et contextualiser une réponse **sans parcourir tout le texte** ; évaluer rappel, précision, conflits et faux souvenirs.
3. Requêtes et index mesurés sur volumes progressifs de données **synthétiques** puis données réelles autorisées : p50/p95, coût, taille disque/RAM, taux de cache, coûts d'écriture et d'invalidation.
4. Modification ou suppression d'un souvenir répercutée dans toutes les représentations dérivées ; aucune fuite entre identités, salons, transports ou audiences.
5. Fonctionnement multimodal avec événements arrivant en désordre, STT provisoire puis corrigé, annulation, coupure d'une source et reconnexion.
6. Aucun gain annoncé sans comparaison reproductible avec le `develop` précédent ; aucun changement non réversible de la base personnelle.

## Dépendances et phasage envisagés

1. Inventorier les vrais formats d'entrée/sortie, le schéma SQLite et les requêtes chaudes ; **mesurer**.
2. Définir les contrats canoniques minimaux et adapter progressivement les connecteurs, sans changer leurs comportements.
3. Améliorer recherche SQLite et récupération ciblée **avant** une refonte profonde de la structure.
4. Tester des faits structurés, la provenance et la gestion de conflits sur corpus de référence ; migrer ensuite seulement si bénéfique.
5. Étendre au multimodal (PER-01 à PER-10), aux moteurs substituables (ARC-13 à ARC-17) et aux caches mémoire (MEM-01 à MEM-04).

**Liens :** [mémoire et présence](02-MEMOIRE-PRESENCE.md), [architecture modulaire](05-ARCHITECTURE-IA.md), [perception multimodale](09-PERCEPTION-MULTIMODALE.md), [routage de sorties](03-CANAUX-ROUTAGE.md), [documentation technique](../handbook/TECHNICAL.md).

**Statut :** idées mémoire restantes non engagées ; le rappel intelligent est désormais suivi par **DEV-022**, qui conserve les critères de filtrage avant classement, recherche, performance et effacement. Pas de modification du code, des secrets ni des données SQLite du poste.


### NRM-07 — premier résultat mesuré, 29/11/2026 (branche identité)

Audit ciblé de `retained_memory_ids` : la vérification des références N1 utilisait `('turn:' || CAST(id AS TEXT)) IN (...)`, empêchant l'utilisation directe de la clé primaire. Mesure reproductible hors ligne sur SQLite en mémoire, table synthétique de 100 000 tours (ID INTEGER PRIMARY KEY, created_at), 8 références, 25 répétitions chaudes : ancien plan `SCAN conversation_turns`, médiane 8,4561 ms ; nouveau plan `SEARCH conversation_turns USING INTEGER PRIMARY KEY (rowid=?)`, médiane 0,0068 ms. Résultats identiques sur ce scénario. Ces chiffres concernent seulement cette requête et cette fixture, pas le runtime ou la base réelle. La nouvelle vérification conserve les ID canoniques, l'expiration et l'accès global ; aucun index supplémentaire ni migration. Test de régression et EXPLAIN ajoutés. Audit des autres requêtes, structuration/versionnage NRM-08/11 et protocole complet de sauvegarde/migration NRM-13 restent ouverts.


### NRM-13 — premier incrément de sûreté

NRM-13 : rendre la migration SQLite atomique : `BEGIN IMMEDIATE` avant lecture de version, exécution des DDL et triggers par instructions complètes sans commit implicite, puis migrations et version dans la même transaction. Aucun changement de version ou de rétention. Trois tests synthétiques : échec après création des tables et ALTER v8→v9 avec rollback puis reprise, échec de création à neuf, sauvegarde/restauration v8 sur copie puis migration v9 sans modifier l'original. CI à constater ; aucune base personnelle ni validation Codex.

La migration ne doit être testée sur la base réelle qu'après sauvegarde autorisée ; les tests de copie ne prouvent pas la compatibilité de toutes les anciennes bases ni un rollback après mise en production.


### NRM-08/11 — projection expérimentale sur la recherche explicite

NRM-08/11 : projection typée v1 des préférences simples et explicites (Jade/Goldaj) sur la page déjà retournée par l'outil de recherche mémorielle volontaire N2/N3. Les sources restent distinctes, regroupement exact du sujet littéral/prédicat/objet, polarités contradictoires signalées `contested`, aucune affirmation de vérité, remplacement, suppression ou résolution d'identité. Le texte et la provenance canoniques restent dans les éléments originaux ; lecture globale inchangée. Aucun stockage dupliqué, aucune migration, aucun appel d'inférence, aucun changement de rappel automatique. Quatre tests ajoutés (dont recherche SQLite et effacement). Portée explicitement limitée à la page courante ; pas de garantie d'exhaustivité, de versionnage durable, de rapprochement sémantique ou de gain de latence. CI à constater.

Le modèle de données relationnel versionné à long terme reste à évaluer avec un corpus représentatif et une mesure comparative ; aucun changement irréversible du stock. Les contradictions de pages distinctes ne sont pas détectées par ce premier incrément.


### NRM-08/11 — connaissances littérales, versions et reprise du stock

NRM-08/11 : extension additive des index dérivés à un petit vocabulaire français de faits (date de naissance, résidence, métier), relations littérales et événements explicitement datés. Clés versionnées et empreintes sans duplication des textes, FK et invalidation ; conservation des résumés originaux, provenance, distinction dates d'événement et persistance, candidats non vérifiés, contradictions et valeurs coexistantes signalées sans remplacement. Rappel volontaire uniquement, bornes de 3 groupes et 8 observations par groupe. Maintenance explicite par lots keyset des anciens N2/N3 sur copie autorisée, idempotente et sans écriture canonique. Aucun scan automatique du stock, ni nouvel appel IA, ni changement N1/N2/N3. Test intégré sur base temporaire. CI à constater.


### NRM-07 — benchmark de recherche globale et indices de récence

NRM-07 : benchmark local synthétique, SQLite mémoire, 100k tours N1, 50k mémoires N2/N3 liées, 1k Core autobiographiques, 25 répétitions chaudes, page 15, projection réduite avec mêmes prédicats et ordre. P50/P95 ms avant→après : N1 récent 29,228/31,1954→0,0102/0,0132 ; N2 récent 9,4935/10,3706→0,0117/0,0138 ; N1 mot-clé 31,1494/36,3176→0,6167/0,8027 ; global mot-clé (1% tours) 54,2313/56,1249→0,4075/0,4827 ; global absent 59,717/62,1749→72,69/75,4294 (régression, signalée). Pages SQLite 29 593 600→37 548 032 octets (~+26,9% fixture). Index de récence globaux sur ordre exact (y compris ID textuel N1), retenus pour pages récentes et recherche positive ; coût disque/écriture et pire cas LIKE non résolus, aucune promesse globale. Script reproductible scripts/benchmark_memory_queries.py ; test MemoryStore compare 36 requêtes/paginations avec/sans index, ties/TTL et EXPLAIN. Correction de la recherche d'une date contradictoire après filtrage de rétention/niveau. Aucun accès base réelle, aucun changement de recherche/permissions, CI à constater.


### NRM-13 — autorité transactionnelle et restauration des données dérivées

NRM-13 : transactions BEGIN IMMEDIATE avant contrôles d'identité/consentement des opérations en lecture puis écriture (inscription, mémorisation, tours N1, Core, création/consommation de code, déliaison), sans modifier les règles ni les chemins existants. Transfert : manifeste strict, taille bornée avant lecture, refus d'une destination ou de sidecars SQLite préexistants, publication sans écrasement conservée. Tests : échec tardif de migration et rollback DDL intégral ; deux confirmations concurrentes d'un même code (une seule admise), sauvegarde WAL pendant écriture non commitée, restauration et déliaison, conflits indexés et suppression autorisée, original intact, sidecar refusé. Uniquement fixtures temporaires ; aucune migration de base personnelle. La restauration reste hors ligne vers nouveau chemin, archive non chiffrée, contrôle matériel/base réelle et mesures de taille/écriture en exploitation ultérieurs. CI à constater.
