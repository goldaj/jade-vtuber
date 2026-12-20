# Contexte des recherches et accès au Web dynamique

Codex, 20 décembre 2026. Correctif sur `develop` à partir de `ab666b5`. [Livraison initiale et validation de REC-072](2026-12-20-codex-lecture-web.md#validation-du-propriétaire). Le signalement ci-dessous est postérieur à cette validation.

## Échanges accessibles

**Utilisateur.** « sur  la dernière version de Jade qui gère les recherches internet, je me rends compte que le contexte de Jade est bien trop petit. Peu importe la recherche qu'elle fait, elle me reponds presque toujours : "Eh ben, figure toi que si on prend tout d'un coup, ça dépasse ma mémoire. Donc, dis-moi la partie à traiter en premier, et on y va étape par étape."
je pense qu'il faut bien augmenter le contexte.

De plus, je me rends compte que ne pas avoir au contenu dynamique est une trop grosse contrainte. Trouve une solution pour qu'on y ait accès finalement. »

**Assistant, synthèse.** Reproduire le blocage, distinguer la limite locale du modèle, contrôler la lecture JavaScript dans le dialogue commun et les délégations GPT-Live.

**Utilisateur.** « tu peux checker ses logs d'aujourd'hui, tu devrais avoir pas mal d'infos »

**Assistant, synthèse.** Croiser les traces Web, le journal PyCharm et le suivi de contexte. Augmenter la place des suites d’outils et corriger le rendu des pages dynamiques.

Extrait du fil accessible pour ce correctif. Date de travail uniquement, sans attribution d’horodatages individuels. Échanges absents, traces brutes, adresses personnelles, requêtes de navigation et secrets exclus.

## Diagnostic

Sur les 24 délégations mobiles en mémoire au premier contrôle, 10 se sont arrêtées à la limite locale. Huit sur 19 avec outil Web, deux sur cinq sans outil Web. Les quatre entrées de session Live native étaient valides. Le journal du lecteur montre 17 recherches Tavily réussies et 16 consultations GitHub réussies sur 17. Un paramètre de compte invalide explique le refus restant. Un autre site n’a rendu qu’un écran intermédiaire. Les compteurs de recherches et de délégations portent sur des unités différentes.


## Suite des échanges accessibles

**Utilisateur.** « un exemple concret est de pouvoir lire facilement le cours actuel du bitcoin avec une simple recherche google. Aujourd'hui Jade n'arrive pas à le faire parce que c'est dynamique (je pense) »

**Assistant, synthèse.** J’ai d’abord envisagé une source de cours spécialisée.

**Utilisateur.** « non mais c'est juste un exemple, je veux que Jade arrive à lire les resultats google facilement, comme je peux le faire moi quand je fais une recherche simple »

**Assistant, synthèse.** J’ai retiré la spécialisation et branché la lecture généraliste de la page de résultats. Le premier essai du navigateur dédié a déclenché une vérification humaine. J’ai demandé si le propriétaire était au PC.

**Utilisateur.** « oui je suis devant le pc, mais s'il demande ça c'est peut être que t'as solution n'est pas perreine ? »

**Assistant, synthèse.** Google peut redemander une vérification. La recherche doit rester utilisable en son absence grâce au moteur déjà configuré. J’ai ouvert la fenêtre dédiée et demandé si la vérification aboutissait.

**Utilisateur.** « Oui, les résultats s’affichent »

**Assistant, synthèse.** J’ai contrôlé la lecture depuis le processus de Jade sans fenêtre visible et le suivi d’un résultat jusqu’à sa source. Cette confirmation porte sur l’affichage du navigateur de test. Elle ne vaut pas validation d’une réponse vocale de la nouvelle version.

## Changements et limites

- **Contexte.** Le plafond local de 16 384 unités englobait aussi les schémas, les éléments de continuation de l’API et les réponses des outils. Le [contrôle final](../../architecture/GESTION_CONTEXTE.md) monte jusqu’à 65 536 pour le seul tour si les outils le nécessitent. Les parts initiales de mémoire et les limites natives de la session vocale restent identiques. Les grands tableaux sont paginés. La lecture la plus récente est prioritaire. Sous forte pression, seules les anciennes séquences de consultation reconnues peuvent être retirées d’un bloc. Les écritures et leurs résultats restent groupés. Les compteurs du tableau de bord indiquent l’extension et la taille d’un éventuel rejet. Un échange complexe peut consommer plus de jetons d’entrée.
- **Résultats.** `jade_web_search` utilise Google dans le profil réservé à Jade quand recherche et lecteur sont actifs. La première portion contient les encadrés visibles, les valeurs courantes et les extraits. Le dialogue peut parcourir la suite, les liens et les sites cités. Pas de règle par sujet. Un résultat est réutilisable dans le même tour seulement. Le navigateur se ferme après 35 secondes d’inactivité. La première page peut différer de celle d’un utilisateur connecté.
- **Continuité.** En cas de vérification humaine, suspension des tentatives Google, y compris après redémarrage, et repli explicite vers Tavily ou SearXNG selon configuration. Une indisponibilité technique déclenche deux minutes de pause. L’outil trace le passage au second moteur même si ce dernier échoue. Le moteur de secours peut consommer ses crédits habituels. [Reprendre Google depuis le PC](../../handbook/INSTALLATION.md#vérification-google-sur-le-pc). Pour revenir au moteur précédent, `JADE_WEB_GOOGLE_ENABLED=0` puis redémarrage.
- **Pages dynamiques.** Le [lecteur](../../architecture/LECTURE_WEB.md) attend le contenu utile, suit les transitions JavaScript, parcourt les zones défilantes et conserve les entrées chargées puis retirées de l’écran. Les contrôles et les cadres sont lus selon ce qui est accessible. Les pages incomplètes sont signalées. Les requêtes d’écriture, les contenus nécessitant une connexion et les contrôles d’accès ne sont pas pris en charge. Le raccourci GitHub `jade` désigne le propriétaire du dépôt lors d’une demande de liste des dépôts.
- **Déploiement.** Modification sur le PC hôte, sans version Android supplémentaire ni installation sur le VPS. `main` conserve la version de référence `ab666b5`.

## Contrôles

- Dix scénarios hors ligne, avec des extraits de tailles réelles et des continuations synthétiques, dont une série de douze consultations de dépôt. Avec le contrôle précédent, huit scénarios dépassaient la limite. Avec le correctif, dix aboutissent en gardant la réserve de 4 096 pour la sortie. C’est une reproduction de charge et non le rejeu de dix conversations personnelles.
- Sur le PC après vérification, lecture Google sans fenêtre visible sur plusieurs sujets. Contrôles des valeurs d’un convertisseur, de la réponse directe sur la tour Eiffel et d’un lien vers `docs.python.org`. Le dernier essai a donné deux pages en 4,0 et 3,3 secondes, un résultat identique servi sans nouvelle requête dans le tour, puis une fermeture effective après inactivité. Ces temps concernent la recherche seule. La page cible indique des sections possiblement repliées.
- Lecture réelle d’une page de citations à défilement progressif, avec cent entrées. Tests locaux pour le rendu, la pagination, les erreurs, le repli et les délégations GPT-Live mobile et Discord. Les appels au modèle sont simulés. Aucun coût de test OpenAI ou Tavily engagé.
- Surveiller en usage réel les refus locaux du tableau de contexte et les événements `google_read` et `google_fallback`. Si le propriétaire demande Google seul et que Google est indisponible, signaler la limite. Une recherche de secours réussie doit conserver sa véritable origine.

### Reproduire les tests ciblés

Les suites locales ont couvert 164 tests distincts, y compris les cas qui exigent un vrai Chromium pour afficher des pages de test. Depuis la racine du dépôt sous PowerShell, avec les dépendances de développement et le navigateur installés, exécuter les contrôles en série.

```powershell
$env:PYTHONPATH = ".;tests"
$env:JADE_TEST_BROWSER = "1"
poetry run python -m unittest test_web_google test_jade_context test_web_reader test_web_analysis test_web_tools test_jade_web_search test_live_bridge test_jade_output_budget test_jade_provider_output_contracts test_jade_runtime_providers
```

Le test de reprise simule une demande de vérification. Il contrôle la persistance de la pause, la distinction avec une simple limitation de débit et le journal si le second moteur échoue aussi. La lecture de vraies pages Google est un essai local distinct, hors CI.
