# Lecture du Web et analyse des dépôts sur PC

Codex, 20 décembre 2026. [Backlog et critères](../../backlog/01-DEVELOPPEMENT.md#lecture-du-web). Départ de `develop@806eb67`, intégration sur `develop`. Travail isolé de la PR Android nº 80. La première livraison a conservé la recherche existante, la configuration privée, les services distants et la référence `main`. Le propriétaire a ensuite autorisé la [mise à jour de `main`](#validation-du-propriétaire).

## Échanges accessibles

**Utilisateur.** « Est-ce qu'on pourrait faire en sorte que Jade ait accès à internet, mais pour qu'elle puisse réellement consulter les pages et lire le contenu exhaustif de chaque page, sans installer un outil payant. Par exemple en la faisant utiliser le navigateur sur ce PC ou sur le VPN, via un MCP qu'on créé ou en ligne de commande ou même via un outil/library installable ? Propose moi tes meilleurs solutions à ce sujet. »

**Assistant, synthèse.** La recherche existante transmet cinq extraits de 650 caractères au plus. Proposition d’une lecture Python avec navigateur local pour les pages dynamiques, conservation du document hors contexte et lecture ciblée ou intégrale. Suite proposée dans l’ordre des cartes P0, P1 et P2.

**Utilisateur.** « Ok je valide tout. Mets moi tout ça dans la backlog et attaque dans l'ordre des priorités sur develop. On part sur mon PC sans toucher au VPS. Comme d'hab ça doit fonctionner partout, y compris en GPT-Live.

Une des approches que j'ai en tête, c'est de la faire checker mes repo git, faire des propositions, voir même faire des PR dans le futur et mettre à jour le code. Dont son propre code dans le futur.
En plus de toutes les utilisations classiques d'un navigateur.
N'oublie pas ça pendant les développements.

Maintenant lance toi et ne t'arrête pas tant que tu n'es pas arrivé au bout de la solution proposée. »

**Assistant, synthèse.** Inscription de la lecture Web en trois priorités, de l’examen des dépôts et du chantier ultérieur d’écriture Git. Le moteur commun réside sur le PC.

**Assistant, synthèse.** Livraison sur `develop@5a9600c`, redémarrage du poste via PyCharm et confirmation des connexions mobile et Discord. Le lecteur Web est disponible. L’écoute avec le modèle réel est laissée au propriétaire dans REC-072.

**Utilisateur.** « tu peux mettre tout develop sur main. Le fonctionnement est validé.
N'oublie pas de mettre la backlog à jour d'abord et la documentation aussi »

**Assistant, synthèse.** Clôture de REC-072 et préparation de la mise à jour de la branche de référence. Les travaux suivants restent sur `develop`.

Ces trois demandes et les synthèses des réponses concernent le fil accessible. Pas d’horodatage individuel fiable pour ces messages. Échanges absents, traces brutes, configuration personnelle et données d’accès exclus. La date de travail ne reconstitue pas les dates de messages manquantes.

## Réalisation et vérifications

Point de départ vérifié dans `web_search.py`, `web_providers/tavily.py`, `dialogue.py`, `responses_chat.py` et `live_bridge.py`. Aucun essai facturé prévu.

### P0 · DEV-111 à 113

Le lecteur direct récupère les blocs HTML et les liens, le navigateur traite les scripts. Les deux utilisent la même politique de lecture HTTP. Le dialogue et GPT-Live partagent l’action du tour, y compris sans fournisseur de recherche. La suite d’une annonce orale attend les résultats avant la conclusion. Les sources restent dans un cache distinct du prompt.

Sept tests ciblés passés sur Windows, dont Chromium réel sur contenu de contrôle, dialogue des six sources et délégations simulées mobile et Discord avec dédoublonnage. Deux anomalies reproduites puis corrigées, fragment HTML sans corps explicite et UTF-8 sans en-tête. Récupération publique sans appel au modèle de la documentation Python, du dépôt Jade et de la page dynamique de démonstration Quotes to Scrape. Sur cette dernière, 74 caractères directs et 1 485 après rendu. Aucun test matériel du téléphone déduit de ces contrôles.

### P1 · DEV-114 à 116

Le lot P0 est repéré par `1412163`. La première série Live a révélé un accès à un attribut manquant sur les tours avec outil mémoire seul. L’accès est devenu conditionnel et les deux tests concernés ont ensuite réussi.

PDF en processus limité et correction WinAnsi des documents français créés par Jade. Étude progressive sans outil dans la sous-requête et sans tâche de fond facturée. La comparaison renvoie des preuves par source au dialogue. Examen GitHub public par référence de commit, chemins, historique et différences. La lecture ne modifie aucun dépôt. Les versions locales privées restent dans le périmètre des outils existants.

Le 20 décembre, accès réel en lecture sur la version publique `806eb67` de Jade, à son arbre, à `web_search.py`, à l’historique et à la comparaison de la PR 80 (tête `ad1bb0b`). 27 tests de lecture et recherche passés sur Windows, dont PDF français de trois pages, reprise après une interruption artificielle et étude avec modèle simulé.

### P2 · DEV-117 à 119

Le lot P1 est repéré par `9725ed7`. [Contrats et limites](../../architecture/LECTURE_WEB.md). Le PC Windows rend les graphiques et utilise son lecteur optique local. Un visuel SVG de contrôle a livré les libellés attendus, tandis que l’OCR a mal lu un des nombres de cette même image. Les séries et les légendes sont donc à privilégier. La capture reste limitée au navigateur lancé par le lecteur.

L’adaptateur SearXNG a donné cinq résultats sans crédit sur deux recherches de documentation publique en 13,5 s puis 0,7 s dans le même processus. Installation locale via WSL Ubuntu, à la demande, sans port ni service sur le VPS. Depuis le Python de PyCharm, recherche en 17,2 s à froid, ouverture effective du résultat Python (59 672 caractères), puis comparaison avec le fichier source de la documentation (69 980 caractères). Deux passages par document. Une veille de test a contrôlé cette dernière URL et a été retirée. La base temporaire est séparée de la session Jade.

Les clients CLI et MCP ont chacun lu les 62 488 caractères extraits d’une page de documentation française. L’outil de recherche a retrouvé `Path.write_text` ligne 699 via MCP. Les deux espaces de références sont distincts. Aucune synthèse facturée dans ce contrôle.

Défauts relevés en cours de travail. Le compteur de secours saturait le contexte avec tous les contrats complets. Le dialogue commence désormais avec quatre entrées Web et charge le reste après l’action du modèle. Sur douze tours d’outils, le groupe d’une ancienne lecture peut sortir du contexte quand il est plein. Les appels et résultats restent appariés, les éditions demeurent dans SQLite. Les longues lignes sans espaces sont traitées sans réévaluer chaque suffixe. Les consultations échouées ou annulées ont une trace de fin. Une veille en mode navigateur conserve le mode et ignore une version de repli incomplète.

**Installation de recette.** Les 15 paquets manquants de l’interpréteur PyCharm sont installés avec les empreintes du verrou sur D: et référencés par un fichier `.pth` dans son environnement existant. `pip check` sans conflit. Chromium installé sur D: avec coexistence des révisions 1228 et 1260. Pour un environnement neuf, [suivre le guide Poetry](../../handbook/INSTALLATION.md#lecture-du-web-sur-le-pc). Le moteur de découverte existant demeure configuré. Le PC n’a besoin d’aucune clé supplémentaire pour une URL ou pour SearXNG. Le moteur gratuit n’est pas un remplacement silencieux du moteur choisi.

**Assistant, synthèse des dernières réponses.** Les contrôles portent sur la lecture, les transports simulés, les limites de contexte, la gratuité du lecteur et les essais de sources publiques. Le test de voix sur un téléphone réel est distinct. L’écriture Git reste prévue pour plus tard.

### Relecture et contrôles distincts · 20 décembre 2026

La version `0798623` perdait une préférence supervisée avec un profil Discord très chargé. Le guide Web, fourni seulement quand le lecteur est actif, peut maintenant être déplacé entier dans le bloc des outils. Le scénario vérifie le profil complet, les limites existantes et la présence unique du Web, de la météo et du trading. Suite ciblée après correction sur le PC, 60 réussites, Chromium et MCP compris.

Contrôle séparé avec le Python de PyCharm. Un pilote a simulé les événements de la session native et les décisions du modèle. La délégation, le dialogue, le lecteur HTTP et le retour de commentaire sont réels. La recherche de `Path.write_text` dans la page française de la documentation Python a fourni la ligne 699 sur mobile et Discord. Chaque demande rejouée a produit une seule réponse et aucun envoi à la voix classique. Temps observés de 4,0 et 3,3 secondes, hors modèle et audio réels. Aucun endpoint de génération utilisé pour ces tests.

| Carte | Critère contrôlé par Codex | Observation et limites |
| --- | --- | --- |
| DEV-111 | Lecture structurée | Texte complet de contrôle, tableau, code, lien, accents et commentaire. Pages publiques consultées. |
| DEV-112 | Rendu dynamique | Scripts de Quotes to Scrape exécutés. Défilement progressif, bouton et arrêt sur inactivité vérifiés sur une page de contrôle. |
| DEV-113 | Même lecteur dans les transports | Six sources de dialogue et deux délégations Live contrôlées. Retour unique même sur événement répété. Profil chargé avec les outils. |
| DEV-114 | Longueur, PDF et reprise | Les portions confirmées reconstituent le texte sans trou. Interruption et reprise, PDF français et positions de pages vérifiés. |
| DEV-115 | Recherche, cache et recoupement | Recherche au-delà de la première tranche, réouverture et isolation par fil. Comparaison de deux sources publiques et refus d’une seule source dupliquée. |
| DEV-116 | Revue GitHub | Lecture réelle en version épinglée, arbre, fichier, historique et PR. Aucune modification du dépôt par le lecteur. |
| DEV-117 | Graphiques | Lecture du SVG par Chromium, étiquettes et coordonnées relatives. OCR Windows essayé séparément, approximations signalées. |
| DEV-118 | Recherche et clients locaux | SearXNG, CLI et MCP testés en réel. Les clients autonomes restent indépendants des données des dialogues. |
| DEV-119 | Veille | Ajout, vérification, suppression en réel. Changement, panne de rendu, notification, redémarrage et fréquence vérifiés en test contrôlé. |

Lors de cette passe technique, la [recette REC-072](../../backlog/02-RECETTE.md) restait ouverte pour l’écoute sur téléphone et Discord avec l’IA et la voix effectives. Les résultats d’un modèle simulé ne mesurent ni la pertinence de ses choix, ni la latence audible. DEV-120 est une perspective ultérieure, sans accès d’écriture installé.

**Décision Codex du 20 décembre 2026.** Après la passe distincte, validation du développement pour les neuf cartes du tableau sur `develop@98592bb`, PC Windows, Python 3.11. Le premier passage local de la suite complète a exécuté 1 438 tests. Un échec dans le profil Discord chargé avant correction, un cas de lien symbolique ignoré par Windows. Les 60 tests de la passe ciblée exécutée après correction sont passés, y compris le scénario en échec renforcé avec le nouveau lecteur actif. Compilation Python, contrat des documents, contrôle des sources suivies et vérification du verrou Poetry effectués. La vérification continue de la version livrée est consultable sur [GitHub Actions](https://github.com/goldaj/jade-vtuber/actions/workflows/jade-rebuild.yml?query=branch%3Adevelop).

**Repli.** Pour isoler le seul lecteur, configurer `JADE_WEB_READER_ENABLED=0` dans l’environnement privé et redémarrer le processus Jade supervisé. Revenir au fournisseur antérieur avec `JADE_WEB_PROVIDER=tavily` s’il était actif. Les anciennes données de conversation n’ont pas été migrées. Le point de départ se trouve sur `806eb67`. La première livraison n’a modifié ni `main` ni la branche Android. Aucun déploiement sur le VPS.

## Validation du propriétaire

Le 20 décembre 2026, le propriétaire a validé le fonctionnement de la version [`5a9600c`](https://github.com/goldaj/jade-vtuber/commit/5a9600cc9b689385c36bb1e95b2b3ab46baea894). Cette confirmation clôt REC-072. Elle ne détaille ni les phrases essayées ni les temps de réponse sur chaque appareil. Les mesures précédentes restent celles des essais techniques.

Sur cette version, la [CI du lecteur](https://github.com/goldaj/jade-vtuber/actions/runs/50626262698) a abouti sur Windows et Linux, dépôt et export. Le parcours Windows du dépôt a été relancé après deux délais d’attente en test. Les deux scénarios ont réussi trois fois chacun sur le PC. Les contrôles [des secrets](https://github.com/goldaj/jade-vtuber/actions/runs/50626262686) et [des réponses](https://github.com/goldaj/jade-vtuber/actions/runs/50626262693) ont réussi.

La mise à jour autorisée reprend tout `develop` après la clôture documentaire. L’ancienne référence `main@1e74288` reste dans l’historique. La PR Android nº 80, extérieure à `develop`, conserve son propre suivi. Aucune autre recette n’est clôturée par cette décision.
