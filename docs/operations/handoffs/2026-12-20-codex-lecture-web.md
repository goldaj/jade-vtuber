# Lecture du Web et analyse des dépôts sur PC

Codex, 20 décembre 2026. [Backlog et critères](../../backlog/01-DEVELOPPEMENT.md#lecture-du-web). Départ de `develop@806eb67`, intégration sur `develop`. Travail isolé de la PR Android nº 80. La recherche d’extraits existante, la configuration privée, les services distants et `main` sont conservés.

## Échanges accessibles

**Utilisateur.** « Est-ce qu'on pourrait faire en sorte que Jade ait accès à internet, mais pour qu'elle puisse réellement consulter les pages et lire le contenu exhaustif de chaque page, sans installer un outil payant. Par exemple en la faisant utiliser le navigateur sur ce PC ou sur le VPN, via un MCP qu'on créé ou en ligne de commande ou même via un outil/library installable ? Propose moi tes meilleurs solutions à ce sujet. »

**Assistant, synthèse.** La recherche existante transmet cinq extraits de 650 caractères au plus. Proposition d’une lecture Python avec navigateur local pour les pages dynamiques, conservation du document hors contexte et lecture ciblée ou intégrale. Suite proposée dans l’ordre des cartes P0, P1 et P2.

**Utilisateur.** « Ok je valide tout. Mets moi tout ça dans la backlog et attaque dans l'ordre des priorités sur develop. On part sur mon PC sans toucher au VPS. Comme d'hab ça doit fonctionner partout, y compris en GPT-Live.

Une des approches que j'ai en tête, c'est de la faire checker mes repo git, faire des propositions, voir même faire des PR dans le futur et mettre à jour le code. Dont son propre code dans le futur.
En plus de toutes les utilisations classiques d'un navigateur.
N'oublie pas ça pendant les développements.

Maintenant lance toi et ne t'arrête pas tant que tu n'es pas arrivé au bout de la solution proposée. »

**Assistant, synthèse.** Inscription de la lecture Web en trois priorités, de l’examen des dépôts et du chantier ultérieur d’écriture Git. Le moteur commun réside sur le PC.

Ces deux demandes et les synthèses des réponses concernent le fil accessible. Pas d’horodatage individuel fiable pour ces messages. Échanges absents, traces brutes, configuration personnelle et données d’accès exclus. La date de travail ne reconstitue pas les dates de messages manquantes.

## Réalisation et vérifications

Point de départ vérifié dans `web_search.py`, `web_providers/tavily.py`, `dialogue.py`, `responses_chat.py` et `live_bridge.py`. Aucun essai facturé prévu.

### P0 · DEV-111 à 113

Le lecteur direct récupère les blocs HTML et les liens, le navigateur traite les scripts. Les deux utilisent la même politique de lecture HTTP. Le dialogue et GPT-Live partagent l’action du tour, y compris sans fournisseur de recherche. La suite d’une annonce orale attend les résultats avant la conclusion. Les sources restent dans un cache distinct du prompt.

Sept tests ciblés passés sur Windows, dont Chromium réel sur contenu de contrôle, dialogue des six sources et délégations simulées mobile et Discord avec dédoublonnage. Deux anomalies reproduites puis corrigées, fragment HTML sans corps explicite et UTF-8 sans en-tête. Récupération publique sans appel au modèle de la documentation Python, du dépôt Jade et de la page dynamique de démonstration Quotes to Scrape. Sur cette dernière, 74 caractères directs et 1 485 après rendu. Aucun test matériel du téléphone déduit de ces contrôles.

### P1 · DEV-114 à 116

Le lot P0 est repéré par `1412163`. La première série Live a révélé un accès à un attribut manquant sur les tours avec outil mémoire seul. L’accès est devenu conditionnel et les deux tests concernés ont ensuite réussi.

PDF en processus limité et correction WinAnsi des documents français créés par Jade. Étude progressive sans outil dans la sous-requête et sans tâche de fond facturée. La comparaison renvoie des preuves par source au dialogue. Examen GitHub public par référence de commit, chemins, historique et différences. La lecture ne modifie aucun dépôt. Les versions locales privées restent dans le périmètre des outils existants.

Le 20 décembre, accès réel en lecture sur la version publique `806eb67` de Jade, à son arbre, à `web_search.py`, à l’historique et à la comparaison de la PR 80 (tête `ad1bb0b`). 27 tests de lecture et recherche passés sur Windows, dont PDF français de trois pages, reprise après une interruption artificielle et étude avec modèle simulé.
