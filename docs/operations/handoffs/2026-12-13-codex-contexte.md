# Gestion du contexte et rappel utile de Jade

Mission Codex engagée sur `develop` à partir de `35d5573`. Livraison demandée en recette via le superviseur PyCharm, sans publication sur `main`. Le périmètre couvre les neuf volets de la proposition validée et la carte DEV-091. Les arbitrages antérieurs de suspension du matériel, de Twitch, d’OBS et du mode Stream avec GPT-Live restent en vigueur.

## Échanges accessibles

Extraits et synthèse du fil courant, dans l’ordre des interventions. Les heures individuelles des messages ne sont pas disponibles. Le relevé n’inclut ni les données du poste, ni les transcriptions des conversations de Jade, ni les sorties brutes des outils.

- **Utilisateur** — « Qu'est-ce qu'on peut mettre en place pour que le contexte ne déborde plus ? » Il propose de réserver de la place aux niveaux mémoire, au comportement, à la demande, à l’inférence, aux décisions du programme et à la réponse.
- **Assistant** — Proposition de budgets souples par catégorie, sélection des préférences supervisées, catalogue progressif des outils, rappel pondéré, mémoire de travail, synthèses, continuité Live, recherche sémantique locale et suivi mobile. Les pourcentages sont des hypothèses de départ. Le niveau 3 regroupe les Core de soi et de relation.
- **Utilisateur** — « ok je valide tout ce chantier, tout ce que tu proposes, toute la backlog et toutes tes idées. Tu me mets tout sur develop et tu ne t'arrêtes que lorsque tout est fait, les tests sont concluants, l'ensemble est livré en recette et Jade est redémarré sur develop via pyCharm. »
- **Assistant** — « Je reprends les neuf volets du chantier sur `develop`, de la mesure du contexte au tableau de bord mobile. »

## Plan de réalisation

1. Mesurer les contributions avant et après sélection, comparer avec les usages observables et distinguer les unités.
2. Partager l’allocation dynamique entre le dialogue classique, la voix et les délégations. Recontrôler chaque appel, y compris les résultats d’outils.
3. Sélectionner les préférences pertinentes et consolider les doublons en conservant les révisions d’origine.
4. Garder un répertoire permanent des capacités et charger le détail utile au bon moment.
5. Pour DEV-091, distinguer chargement, consultation, utilisation et confirmation, pondérer sur 24 h, 7 jours et 30 jours et comparer le rappel.
6. Conserver les derniers échanges et produire des synthèses de travail sans appel supplémentaire systématique.
7. Respecter les limites propres au Live et les transitions de fin, reprise et renouvellement.
8. Mesurer le gain du rappel sémantique local sur un corpus français avant activation.
9. Présenter les choix observables, coûts et limites dans Config, valider en local, publier sur `develop` puis vérifier l’instance active.

## Réalisation sur develop

Codex a traité les neuf volets comme un seul chantier. La carte P1 DEV-091, initialement différée, a été transférée en [REC-057 · À valider](../../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré). Le propriétaire demande une livraison directe sur `develop`. La recette de la pertinence perçue en situation reste ouverte. Les autres cartes conservent leurs décisions et leurs priorités.

| Volet | Réalisation et vérification |
|---|---|
| Mesure | `context_budget.py` conserve séparément estimation, octets, entrée et sortie observées, cache et raisonnement rapporté. Une erreur de sous-estimation ajuste la marge suivante pour le même modèle. |
| Allocation | `context_dialogue.py` et `context_requests.py` préservent demande, paires, résultats et contrats. Un essai complet en texte et en diffusion progressive a atteint la ligne 3 300 sur 3 300 sans exécuter deux fois l’action. Une entrée obligatoire démesurée s’arrête localement. |
| Apprentissage | `context_policy.py` sélectionne des règles entières sans effacer les révisions. Une identité de test de 69 règles conserve le débit et la dernière correction sur les deux canaux vocaux. |
| Outils | `runtime_actions.py` expose le catalogue et les guides à la demande. Les permissions, écritures supervisées et contrôles métier conservent leurs propriétaires. |
| Mémoire | `recall_signals.py`, `recall_selection.py` et le magasin SQLite distinguent les expositions, les recherches, la reprise probable et les avis. Les tests couvrent les trois fenêtres, l’oubli, les avis réversibles et le recontrôle de la source. |
| Travail | `context_working.py` regroupe les échanges par paire et conserve des repères locaux sans appel réseau. Les tests vérifient l’isolation des fils simultanés et l’invalidation. |
| Live | `live_bridge.py`, `live_sessions.py` et `discord_live.py` transportent les mesures en local. Les scénarios vérifient provenance des entrées, correction, reprise intercanal et coûts calculés uniquement sur les durées observables. |
| Recherche | `context_assets.py` et `semantic_recall.py` chargent les fichiers vérifiés et indexent hors boucle audio. La première question reste possible pendant l’initialisation. |
| Application | `mobile_gateway.py`, `context_dashboard.py` et `mobile_web/context-panel.js` exposent les 40 dernières préparations, les motifs et le retour sur un souvenir. Le script est inclus dans l’export de code. |

## Passe de validation distincte

### Taille et vitesse locales

Le contrôle de taille compare le même scénario hors réseau sur `35d5573` et sur le lot de recette. Le scénario utilise le profil du poste, 23 capacités simulées, six schémas d’outils, 80 échanges synthétiques, une question courante et un adaptateur Responses simulé. Les valeurs sont des médianes de douze passages avec `o200k_base`. Le rappel en base et le réseau sont exclus de ce chronométrage.

| Mesure | Avant | Avec sélection |
|---|---:|---:|
| Corps de requête estimé en jetons | 7 680 | 6 273 |
| Corps JSON en octets UTF-8 | 35 621 | 28 934 |
| Préparation locale du scénario | 29,23 ms | 34,84 ms |

Le gain d’environ 18 % sur les jetons concerne cet exemple. Le travail de sélection ajoute ici environ 6 ms. Les limites de transport et les gains de latence ou de facture en appel réel se mesurent séparément.

Pour la voix, les consignes finales de l’essai sur le profil du poste occupent 14 809 octets sur mobile, 14 965 sur Discord pour le propriétaire et 15 114 pour un autre intervenant. Les neuf règles actives, le profil vocal et les capacités vérifiées sont présents. Les 679 octets techniques déplacés sont décomptés dans l’entrée initiale. Un essai distinct avec compteur de secours, 23 capacités et plafond de sortie de 8 192 a confirmé la réallocation du supplément de sortie quand le profil ne tenait plus.

Une matrice hors réseau complète cette mesure. Les six sources mobile, Discord écrit, Discord vocal, micro, Twitch et API locale ont préparé 120 échanges simulés, avec 9 puis 109 règles, 2 048 puis 8 192 jetons de sortie maximale et les deux compteurs. Les 48 variantes ont préservé la question entière, les six outils disponibles et la borne commune d’entrée et de sortie. Il s’agit du passage par le dialogue et son adaptateur, sans ouverture des six transports.

### Rappel

- Sur le corpus historique de 24 cas, les deux modes retrouvent 22 éléments attendus sur 22 sans retour supplémentaire. La passe avec modèle local utilise les mêmes cas et une nouvelle base par cas.
- Sur le jeu français distinct de `python -m tools.jade_context_benchmark`, la recherche lexicale retrouve le bon souvenir parmi les trois premiers pour 3 reformulations sur 12, la recherche hybride pour 10 sur 12. Aucun des cinq sujets témoins ne déclenche de rappel parasite. Les deux formulations manquées concernent un chien endormi près du feu et la circulation bloquée par la neige. La première rapproche à tort le chien d’une description de logement, sous le seuil retenu. Abaisser ce seuil afficherait donc aussi de mauvaises associations.
- Sur ce petit jeu, la médiane de recherche passe de 6,84 à 16,33 ms et le 95e centile de 11,70 à 19,91 ms. La quantité totale de souvenirs remontés passe de 1 345 à 4 533 octets. Davantage de réponses pertinentes peuvent donc augmenter la part mémoire tout en réduisant la taille du tour complet.
- Dans la comparaison distincte de 80 échanges du script, l’historique proposé sans sélection représente 4 465 jetons estimés, contre 1 237 après sélection. Cette comparaison mesure une option activée ou désactivée sur la version de recette. La comparaison de versions est celle du tableau précédent.

### Application et démarrage

Le test tactile Chromium utilise la vraie passerelle locale, une base éphémère, le r21 et des échanges simulés. Le parcours ouvre Config, consulte un tour texte, vote dans les deux sens, annule, passe au Live, actualise et retourne à l’accueil. Les trois largeurs 320, 360 et 412 pixels passent sans débordement horizontal ni erreur JavaScript. Les tests de connecteurs utilisent désormais des bases temporaires initialisées avant le chronométrage. Les délais et les assertions restent inchangés.

Le poste de recette utilise les ressources locales vérifiées et l’interpréteur du projet PyCharm. Les poids, la base et la configuration restent hors Git. Le [guide d’installation](../../handbook/INSTALLATION.md#ressources-locales-du-contexte) décrit la reproduction et le repli. Aucun abonnement supplémentaire, nouveau canal ni appel de synthèse systématique ne sont nécessaires.

### Régressions vérifiées

- La suite Python locale Windows a exécuté 1 310 cas en 837 secondes, avec 1 309 réussites et une exclusion liée à la création de liens symboliques. Le contrôle complémentaire de l’invalidation après suppression seule figure aussi dans la passe ciblée.
- Les 23 suites JavaScript sont vertes. Les 21 tests ciblés de contexte et les 29 tests de routage et de démarrage ont réussi. L’export isolé passe 25 tests sans ressources optionnelles, avec le panneau mobile inclus.
- Le contrôle des ressources graphiques couvre 419 fichiers du manifeste, trois paquets et 100 références, sans erreur. Le contrôle Python et TOML porte sur 401 fichiers suivis. La vérification de la documentation, Ruff sur les fichiers Python modifiés, le verrou Poetry et les dépendances de l’interpréteur de recette passent.
- Sous Windows, la restauration de l’environnement par Python 3.11 perdait des entrées Git vides injectées par le lanceur local. Le lanceur de validation temporaire rétablit ces seules valeurs héritées entre les cas. Les assertions, les délais de test et la configuration Git sont inchangés.
- Les premiers essais ont révélé un partage involontaire du chemin privé par les anciens tests de connecteurs. Les traces synthétiques identifiées sur ces essais ont été retirées. La nouvelle fixture crée des bases temporaires indépendantes à partir des schémas de l’application.

### Limites et reprise

La pertinence des choix et le confort d’écoute se vérifient avec [REC-057](../../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré) sur un téléphone et dans une conversation réelle. Aucun résultat de conversation payante, d’audio réel ni de recette physique n’est attribué aux simulations. Pour isoler le moteur sémantique, régler `JADE_SEMANTIC_RECALL=0` puis redémarrer Jade. Les sources et les avis sont conservés. Le [plan détaillé](../../architecture/GESTION_CONTEXTE.md) explique le reste du circuit. La livraison est identifiée par le commit qui introduit cette fiche sur `develop`.
