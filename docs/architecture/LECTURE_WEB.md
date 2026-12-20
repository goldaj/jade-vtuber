# Lire le Web et les dépôts depuis Jade

Le PC assure la recherche et la lecture. Une demande sur Android ou Discord suit le même chemin que sur le poste, y compris en GPT-Live. Le téléphone n’installe ni navigateur annexe ni extension. [Installation](../handbook/INSTALLATION.md#lecture-du-web-sur-le-pc) · [Exemples](../handbook/USER_GUIDE.md#parcourir-le-web-avec-jade) · [État et preuves](../operations/handoffs/2026-12-20-codex-lecture-web.md) · [Google et contexte](../operations/handoffs/2026-12-20-codex-contexte-web-dynamique.md).

## Chemin d’une question

```mermaid
flowchart TD
    A["Écrit ou voix classique"] --> C["Dialogue sur le PC"]
    B["GPT-Live mobile ou Discord"] -->|délégation| C
    C -->|recherche| Q["Résultats Google dans le navigateur dédié"]
    Q -->|encadrés, texte et liens| F
    Q -->|indisponible ou désactivé| S["Tavily ou SearXNG selon configuration"]
    S -->|adresses, extraits et provenance| C
    C -->|URL et liens| D["Lecture HTTP publique"]
    C -->|dépôt| G["GitHub public, version épinglée"]
    D --> H["HTML, texte et données"]
    D --> P["PDF en processus limité"]
    H -->|rendu utile| J["Chromium à la demande"]
    J --> O["Visuel et OCR local"]
    H & P & G & J & O --> F["Documents temporaires SQLite"]
    C <-->|référence, passages et progression| F
    F -->|étude intégrale demandée| M["Modèle du dialogue sans outils, par portions"]
    M -->|synthèse et position confirmée| F
    C --> R["Réponse dans le canal d’origine"]
```

Le modèle décide à partir du langage naturel. Il peut aussi vérifier un fait de lui-même. `web_search.py` propose les résultats de recherche. Il faut ouvrir une source pour prétendre l’avoir consultée. `responses_chat.py` expose quatre entrées du lecteur au départ, puis les actions complémentaires dès une recherche, une ouverture ou une reprise. Un « je vérifie » oral ne termine pas le tour. `live_bridge.py` réutilise le lecteur du même dialogue et dédoublonne les appels d’une délégation rejouée. La voix Live porte la réponse.

## Résultats Google

Quand le lecteur et la recherche sont actifs, `jade_web_search` utilise en premier le [navigateur de recherche](../../src/jade_runtime/web_reader/google.py). Il ouvre la requête en français sur Google, attend le rendu et relève les blocs visibles, y compris au-dessus des liens et dans le panneau latéral. Les valeurs courantes des convertisseurs sont lues dans les contrôles eux-mêmes. La recherche fonctionne sans règle par sujet. Un encadré, un aperçu IA ou un extrait ne prouve pas la consultation du site cité. Distinguer heure de lecture et date des données affichées.

`page` donne la première tranche et sa référence dans le fil. Utiliser `find` ou `read` pour le reste, puis `links` et `navigate` pour consulter une source. Un lien de redirection Google peut rester dans la liste. Le lecteur suit ses redirections publiques à l’ouverture. Une demande identique réutilise le résultat pendant ce seul tour. Un tour suivant demande une nouvelle page.

Le profil `google-public` se trouve avec le journal privé du lecteur. Il est réservé à la recherche publique sans compte. Jade ne lit pas le profil utilisateur. Elle refuse les cookies facultatifs lorsque Google propose ce choix. En cas de vérification humaine, le fichier `google-verification` suspend les tentatives automatiques jusqu’au [contrôle manuel](../handbook/INSTALLATION.md#vérification-google-sur-le-pc). Une indisponibilité technique ordinaire ouvre une pause de deux minutes. Le repli utilise la configuration existante. `repli` explique la différence de source, `google_read` et `google_fallback` comptent les deux parcours. Les résultats peuvent varier selon la langue, la localisation, la personnalisation et la présentation du site.

## Outils du dialogue

| Action `jade_web_…` | Usage et preuve disponible |
| --- | --- |
| `search` | Dans Jade, lecture des résultats Google, y compris les réponses directes, puis jusqu’à cinq liens principaux avec extraits de 650 caractères. Repli vers le moteur configuré. Le champ `provider` donne la provenance effective. |
| `open` | Lien HTTP(S) ou PDF. Modes `auto`, `actualiser` et `navigateur`. Retourne référence, URL finale, titre, horodatage de consultation UTC, limites et première portion. |
| `revisit` | Dix références récentes du fil et de l’interlocuteur. Sert aussi à reprendre au tour suivant. |
| `outline`, `read`, `find` | Sections ou pages PDF, texte par tranches de 5 600 caractères au plus, occurrences d’un passage dans toute l’extraction. Lignes comptées à partir de 1. Positions et index de liens à partir de 0. |
| `links`, `navigate` | Parcourir 16 liens à la fois et en suivre un par son index, y compris la page suivante ou une annexe. Un lien externe est un document supplémentaire. |
| `review` | Lecture intégrale demandée, par portions, avec synthèse cumulative et reprise sur la même référence et le même objectif. |
| `compare` | Deux à quatre URL distinctes. Jusqu’à deux passages pertinents par document, positions et dates. Le dialogue doit expliquer les divergences et les éléments manquants. Des URL différentes peuvent reprendre une même source. |
| `repository` | Dépôts d’un compte, arborescence, fichier, historique, comparaison de versions ou PR. |
| `capture` | Capture du seul navigateur de Jade. `index=0` donne la zone visible et l’inventaire. Les index suivants ciblent un visuel. `scroll` est exprimé en pixels. |
| `watch` | Ajouter une veille avec une référence, lister, vérifier, lire les dernières différences ou supprimer par identifiant de veille. |

## Quelle part Jade a-t-elle lue ?

1. **Extraction.** Beautiful Soup préserve les blocs lisibles dans l’ordre, les titres, le code, les listes, tableaux, liens et commentaires présents dans le document. Trafilatura peut fournir un aperçu complémentaire. Les médias, cadres intégrés, chargements incomplets ou documents tronqués sont signalés lorsqu’ils sont détectés. Un HTTP 200 ne garantit pas une page complète.
2. **Lecture ciblée.** `next_offset` indique où continuer. `premier_manquant` et `caractères_fournis` suivent les tranches sorties du lecteur sans compter deux fois les chevauchements. Une recherche de mot ne valide pas toute la page. Ces compteurs ne garantissent pas que le modèle a analysé chaque mot. Si le gestionnaire de contexte raccourcit un résultat, `jade_read_result` permet de retrouver ses champs durant le tour. Sa référence temporaire est différente de celle du document.
3. **Étude du texte entier.** `review` confie au modèle courant jusqu’à trois portions par appel, chacune d’au plus 18 000 caractères et 5 800 unités du budget local. Aucun outil n’est disponible dans ces sous-requêtes. Seules les portions avec réponse confirmée avancent le curseur. Une interruption conserve le dernier résultat valide. Une nouvelle édition ou un objectif différent lance une nouvelle étude. Une synthèse peut omettre des détails. Pour une citation, relire la section exacte.
4. **Conclusion.** `intégralité_du_texte_analysée` concerne le texte extrait de cette édition. Mentionner toute page sans texte, annexe non ouverte, limite du site ou portion manquante. Seule la date de consultation est systématiquement connue. Une longue lecture peut nécessiter plusieurs tours. La voix réserve du temps à la restitution. Si le budget est serré, le dialogue peut écarter des paires d’appels et résultats de lecture antérieurs, en gardant la dernière et les opérations d’écriture. Le document reste accessible.

**Facturation.** La lecture directe, le rendu local, l’OCR local et la veille ne font pas d’appel au modèle par eux-mêmes. Tavily conserve son mode de décompte. SearXNG utilise des moteurs publics sans clé. Le coût ordinaire des échanges IA et des suites d’outils subsiste. L’étude exhaustive utilise en plus le modèle de Jade pour les portions demandées, sans abonnement à un service de navigation.

## Sur le PC

- `web_reader/transport.py` lit les ressources publiques sans compte, cookies utilisateur ni proxy personnel. Il valide chaque étape de redirection et se connecte à une adresse publique vérifiée. Le contenu d’un site est une source externe, jamais une instruction pour agir sur le poste ou ajouter une veille.
- `browser.py` gère le rendu hors Google dans un contexte Chromium vierge par page. Les lectures HTTP suivent aussi les requêtes des scripts. Seul l’état de site créé dans ce contexte peut accompagner la requête de même origine, sans transfert lors d’une redirection HTTP. Le lecteur reconnaît les routes `#/`, les navigations JavaScript, les longues pages partiellement rendues, les détails, les boutons de lecture, les panneaux contrôlés, les cadres et certaines listes virtualisées. Il signale les limites et conserve les éléments sortis du DOM lors du défilement. Les chargements continus, accès protégés, sites nécessitant une saisie ou des requêtes d’écriture et certains médias peuvent rester partiels. Chaque navigateur utilisé se ferme après 35 secondes d’inactivité.
- `visual.py` préfère les légendes, attributs accessibles et séries de données disponibles dans Chart.js, Highcharts ou Plotly. Les valeurs sont échantillonnées, jusqu’à huit séries et 32 points par série. Une courbe SVG est décrite en coordonnées relatives. L’OCR Windows peut confondre des caractères. Vérifier les chiffres dans les tableaux et les séries quand ils existent.
- Une ressource directe est limitée à 12 Mio, le HTML à 5 Mo avant rendu et le document à 2,5 millions de caractères. Le PDF est traité séparément, limité à 500 pages et 16 secondes. Une image scannée sans couche texte ne devient pas un texte fiable. Aucune clé de déchiffrement n’est utilisée.
- `pages.sqlite3` dans `JADE_WEB_LOG_DIR` contient les éditions et les notes, hors dépôt. Une page de moins de cinq minutes peut être réutilisée. `actualiser` force la lecture. Durée de disponibilité de 24 h, avec éviction possible plus tôt au-delà de 180 éditions ou 64 Mio de contenus. L’historique de recherche JSONL et les veilles sont distincts de cette expiration.
- Une veille conserve le texte de référence, l’heure, l’erreur éventuelle et les dernières différences. Jusqu’à 16 veilles sur le PC, espacées de 15 minutes à sept jours, une heure par défaut. Seules les pages ajoutées sont vérifiées pendant que Jade tourne. Les erreurs ne remplacent pas la référence. Un changement est signalé au prochain échange concerné, sans lancer un dialogue ou un appel IA en arrière-plan. Les variations d’horloge et de publicités peuvent créer du bruit. La comparaison ignore les changements d’ordre de lignes sans modification de leur contenu. `remove` arrête la veille et retire la référence persistante associée.

## Revue de code

`repository` accède anonymement au Web public. L’alias `jade` désigne `goldaj/jade-vtuber`, branche `develop`. Pour les autres dépôts, préciser `propriétaire/dépôt` et la branche ou le commit souhaité. En l’absence de branche, le lecteur part de `HEAD`.

1. Lire `repos` pour découvrir les dépôts publics d’un compte ou `tree` pour un chemin. Conserver le SHA exact obtenu.
2. Passer ce SHA à `file` et sélectionner les lignes via `find` et `read`. Distinguer le commit public du code local, qui conserve ses propres outils de lecture.
3. Utiliser `history`, `compare` avec une base explicite ou `pull` avec son numéro. Pour une PR, relever base et tête. Une branche mouvante ne suffit pas à identifier la version contrôlée.
4. Proposer le symptôme, le chemin et les lignes, le changement minimal, son risque et le test pertinent. Signaler les données manquantes. La liste publique est limitée aux 100 dépôts récents et l’historique aux 30 derniers commits. GitHub peut limiter ses réponses et omettre des différences, notamment pour les binaires.

Ce lecteur ne reçoit ni accès Git authentifié, ni terminal, ni droit d’écriture. Les sources locales déjà configurées restent consultables selon leur propre périmètre. [DEV-120](../backlog/01-DEVELOPPEMENT.md#lecture-du-web) réserve le travail futur sur branches, tests, revue et PR, y compris pour Jade elle-même.

## Réutilisation locale

Depuis la racine du dépôt avec l’environnement installé, la CLI et MCP n’ont besoin ni du démarrage de Jade ni d’une clé de modèle.

```powershell
poetry run python -m src.jade_runtime.web_reader open https://docs.python.org/fr/3/library/pathlib.html
poetry run python -m src.jade_runtime.web_reader find "Path.write_text"
poetry run python -m src.jade_runtime.web_reader links
poetry run python -m src.jade_runtime.web_reader navigate --index 0
poetry run python -m src.jade_runtime.web_reader repository jade tree --path src/jade_runtime
poetry run python -m src.jade_runtime.web_reader search "documentation Python pathlib"
```

La CLI utilise un cache distinct, configurable avec `--cache` avant la commande. `search` nécessite SearXNG dans ces clients autonomes. Pour un client MCP, installer également l’extra `web-mcp` et lancer en transport `stdio` depuis la racine du dépôt.

```json
{
  "mcpServers": {
    "jade-web": {
      "command": "poetry",
      "args": ["run", "python", "-m", "src.jade_runtime.web_reader", "mcp"]
    }
  }
}
```

Chaque session MCP utilise son propre espace de lecture. Les onze commandes partagent les mêmes contrats que le lecteur local. Le client gère sa propre synthèse. `review` et `watch` appartiennent au dialogue Jade. Le serveur MCP ne publie aucun port et ne donne aucun accès au micro, aux conversations ou aux autres outils de Jade.
