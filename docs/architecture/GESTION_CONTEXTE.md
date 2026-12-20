# Comment Jade compose le contexte d’une réponse

Sur `develop`, le dialogue écrit, la voix classique et les délégations de GPT-Live passent par `Dialogue.respond`. L’ouverture vocale native utilise les mêmes sélecteurs avec deux plafonds propres. Le plan du tour est éphémère. SQLite reste la source des souvenirs et des corrections.

```mermaid
flowchart TD
    A["Canal, sujet et identité vérifiée"] --> B["Runtime.prepare_turn"]
    B --> C["SQLite · rappel lexical, poids et index local facultatif"]
    B --> D["Historique du fil · paires et repères"]
    C --> T{"Reprise d’un sujet ?"}
    T -->|oui| U["Extraits datés par profil et salon ou indication du manque"]
    T -->|non| E["Préférences, catalogue et sélection du contexte"]
    U --> E
    D --> E
    E --> F["Texte, voix classique ou délégation"]
    F --> G["Contrôle du corps Responses et de la réserve de sortie"]
    G -->|schémas ou résultats trop volumineux| W["Extension du tour puis pagination si nécessaire"]
    W --> H["Réponse ou appel d’outil"]
    G -->|le corps tient déjà| H
    H -->|résultat ou page suivante| G
    E --> I["Live · consignes et entrées séparées"]
    I --> J["Conversation audio native"]
    J -->|délégation| F
    H -->|réponse livrée| K["Historique et indices d’utilisation"]
    J -->|diffusion confirmée| K
    K --> C
    G --> L["Suivi du contexte sur mobile"]
    I --> L
```

## Les budgets du dialogue

Dans [context_budget.py](../../src/jade_runtime/context_budget.py), le point de départ est **16 384 unités de budget local** par requête Responses. Le sélecteur conserve ce point de départ pour les conversations ordinaires. Quand le corps réel avec schémas ou résultats ne tient plus, le tour peut passer à **65 536 unités locales**, y compris en délégation Live sur mobile ou Discord. Le moteur réserve la place supplémentaire aux outils et à la marge. Il ne recharge pas l’historique pour remplir cette place. Le tour suivant repart au budget habituel. Les plafonds explicites, la session audio native, les sous-lectures isolées et le maximum de sortie restent indépendants. Le fournisseur possède ses propres limites. Les parts initiales ci-dessous totalisent 100 %. La demande actuelle, les consignes obligatoires et les choix d’autorité sont prioritaires. La place inutilisée des catégories souples est redistribuée.

| Part | Éléments | Politique |
|---:|---|---|
| 8 % | Identité | Personnalité stable et complète |
| 5 % | Contrat | Format, intentions et règles de réponse |
| 8 % | Apprentissage supervisé | Réglages typés, dernière correction, préférences pertinentes |
| 14 % | Niveau 1 | Derniers échanges, rappels de conversation et salon |
| 7 % | Niveau 2 | Souvenirs ordinaires |
| 6 % | Niveau 3 | Core de soi et de relation, comptés une seule fois |
| 3 % | Traits autonomes | Indices de personnalité actifs |
| 10 % | Demande | Message actuel entier après validation du canal |
| 3 % | Travail | Repères extraits des tours plus anciens |
| 5 % | Outils | Catalogue, guides et schémas disponibles |
| 8 % | Résultats | Données et pages utiles |
| 3 % | Programme | Canal, état vérifié et décisions déterministes |
| 8 % + 7 % | Inférence et réponse | Une réserve commune de sortie |
| 5 % | Marge | Augmente si le comptage sous-estime les entrées |

Par défaut, `JADE_MAX_COMPLETION_TOKENS` réserve **4 096 jetons** pour le raisonnement et la réponse réunis. Cette valeur prime sur les parts indicatives du tableau, dont le rapport 8 pour 7 sert à répartir la réserve dans le suivi. L’API reçoit une seule valeur. Il reste **11 469 unités** en entrée après la marge initiale de 819. Le maximum des écarts positifs sur les 24 derniers appels observés du même modèle augmente la marge de 2 048 unités au plus. Les décisions locales consomment de la place uniquement quand leur résultat est transmis au modèle.

Si les éléments indispensables ne tiennent toujours pas après la sélection, la requête peut réaffecter à l’entrée la partie de la réserve qui dépasse 2 048 jetons. Cela laisse jusqu’à 13 517 unités d’entrée avec la marge initiale. Une limite inférieure à 2 048 choisie explicitement reste inchangée. Le panneau affiche la réserve finalement appliquée.

La consigne de longueur est commune au dialogue classique, aux délégations et au Live natif. Jade privilégie une ou deux phrases et peut aller jusqu’à environ 240 mots si le sujet le mérite. Le modèle interprète la demande. Le programme ne coupe pas la réponse au milieu d’une phrase pour respecter un compte de mots. Les 4 096 jetons concernent les appels Responses. Le Live natif garde ses propres limites.

Le compteur local utilise `o200k_base` quand ses ressources sont présentes. Sinon, il estime un jeton pour trois octets UTF-8. Le contrôle final retient le maximum entre l’estimation et le quart de la taille UTF-8 arrondi au supérieur, avec un plafond absolu de 262 144 octets en mode étendu. La marge et la réserve de sortie réduisent la taille d’entrée disponible. Il s’agit du corps JSON logique avant transport. La sérialisation du SDK et le décompte du fournisseur peuvent différer. Les valeurs d’usage observées apparaissent séparément, conformément au [guide de comptage OpenAI](https://developers.openai.com/api/docs/guides/token-counting).

## D’une question à une réponse

1. [context_policy.py](../../src/jade_runtime/context_policy.py) choisit des règles entières. Pour une même cible, la dernière révision prévaut. Les préférences équivalentes sont regroupées dans la vue sélective. Une correction générale, une condition liée au sujet et une révision récente peuvent ainsi coexister. Les versions et les annulations restent accessibles dans le registre. Aucun classement ne change l’autorité du locuteur.
2. Le catalogue permanent décrit les capacités actives. Jusqu’à deux guides liés au sujet peuvent l’enrichir. Jade peut demander un guide par l’opération `capabilities` avec une cible de la forme `guide:meteo`. Les schémas autorisés restent disponibles. Les mots de la question servent à classer des informations. Le modèle garde le choix de l’outil.
3. [context_working.py](../../src/jade_runtime/context_working.py) propose les cinq derniers échanges et jusqu’à quatre anciens liés au sujet. Les notes sur les autres tours reprennent des extraits courts, par exemple un choix, une demande ou une suite envisagée. Elles sont présentées comme des citations à vérifier, dans le rôle utilisateur. La synthèse est locale, réutilise les extraits inchangés et suit l’invalidation du fil. Désactiver `JADE_SELECTIVE_CONTEXT_ENABLED` propose tout l’historique classique sans supprimer les plafonds.
4. [context_dialogue.py](../../src/jade_runtime/context_dialogue.py) répartit la place entre les groupes, garde les échanges complets dans l’ordre et évite de répéter un échange N1 déjà proposé à l’identique. Un lien de provenance nécessaire à une association est conservé.
5. [context_requests.py](../../src/jade_runtime/context_requests.py) recontrôle chaque requête après inclusion des outils, des identifiants d’appel, des résultats et des éléments opaques du fournisseur. Si nécessaire, Jade reçoit d’abord les champs prioritaires, les unités, la date et les totaux d’un rapport. `jade_read_result` lit la suite avec une référence, un décalage et un filtre facultatif. Cette lecture locale réutilise le résultat du tour et respecte le nombre maximal de tours d’outils. Une nouvelle passe du modèle peut être facturée.
6. Un résultat individuel de plus de 32 Kio est paginé d’emblée pour qu’un seul tableau ne prenne pas tout le tour. Si l’ensemble reste trop grand après extension, les anciens résultats sont réduits avant le plus récent, puis des groupes facultatifs entiers sont retirés. En dernier recours, des consultations antérieures de pages, de mémoire ou de résultats paginés peuvent sortir avec leurs éléments de raisonnement opaques et leur retour. La consultation la plus récente et les actions susceptibles de modifier un état restent appariées. Le journal signale `tool_budget_expanded`, les groupes retirés et, en cas de refus, la taille et les unités du corps refusé. Une demande et des consignes indispensables qui dépassent à elles seules la limite donnent lieu à un message explicite avant l’appel impossible. Une action déjà exécutée n’est jamais rejouée pour récupérer de la place.

## DEV-091, le rappel pondéré

[recall_signals.py](../../src/jade_runtime/recall_signals.py) distingue quatre événements.

- **Chargement** — un extrait retenu a accompagné le tour. Le chargement seul vaut zéro dans le score d’utilité.
- **Consultation** — une recherche explicite a renvoyé ce souvenir. Plusieurs lectures du même souvenir pendant le tour comptent une fois.
- **Réutilisation probable** — la réponse livrée cite un identifiant ou reprend des éléments distinctifs absents de la question. En Live la réutilisation exige une diffusion confirmée. Cette mesure peut se tromper, notamment sur une paraphrase.
- **Avis** — dans Config, un vote positif ou négatif porte sur le souvenir pour ce tour. Un second appui sur le même choix annule l’avis.

Les fenêtres glissantes de 24 h, 7 jours et 30 jours ont des poids respectifs de 50 %, 30 % et 20 %. Une utilisation et un avis positif renforcent le rappel. Une consultation sans suite le diminue légèrement et un avis négatif pèse davantage. Les compteurs de fréquence saturent. Les observations cessent de compter après 30 jours. Une baisse du score ne supprime aucun souvenir.

Le classement donne 35 % à la proximité du sujet, 15 % au niveau mémoire, 15 % à l’utilité, 10 % à l’interlocuteur, 10 % à la récence, 10 % à la provenance d’une association et 5 % à la fréquence utile. Un conflit de versions et une taille élevée réduisent le rang. Les quatre souvenirs d’utilité positive les mieux classés peuvent revenir dès une ouverture sans sujet. Une question précise favorise les éléments pertinents. Les Core gardent leur provenance et leurs règles d’autonomie.

La recherche littérale et les associations à un saut fonctionnent seules. Le moteur local facultatif ajoute des candidats d’après le sens. Pendant son chargement en tâche de fond, la recherche lexicale répond immédiatement. Il utilise [MiniLM multilingue](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) en ONNX quantifié, avec une moyenne sur les jetons utiles, 384 dimensions, normalisation et seuil de similarité de 0,60. Chaque lot de huit est encodé sur CPU en tâche de fond, hors transaction. La recherche compare jusqu’à 4 096 vecteurs et les meilleurs candidats sont relus dans SQLite. Les autres souvenirs restent accessibles par la recherche ordinaire.

Les deux tables dérivées `recall_observations` et `recall_vectors` sont créées dans la base de mémoire existante. Les déclencheurs invalident les données dérivées en cas d’édition du contenu ou d’effacement. La source et ses dates de conservation sont revérifiées avant utilisation. Les écritures différées revérifient également la source. Une indisponibilité du moteur laisse le rappel lexical actif. Voir [installation et repli](../handbook/INSTALLATION.md#ressources-locales-du-contexte).

## GPT-Live sur mobile et Discord

[Le pont vocal](../../src/jade_runtime/live_bridge.py) prépare l’ouverture à partir du sujet précédent ou d’une entrée sans sujet. Il déplace des paragraphes techniques entiers vers un message `developer` si nécessaire et conserve le rôle des souvenirs et de la conversation. Deux plafonds locaux prudents s’appliquent séparément.

| Partie | Unité et plafond local |
|---|---|
| Consignes rendues | 16 384 octets UTF-8, voix et contrat du canal inclus |
| Entrées initiales | 7 900 octets avec une provision de 24 octets par message et 128 messages au plus |
| Corrections vocales | Sélection de 6 200 octets par délégation au maximum. Remplacement puis différences atomiques, 16 384 octets cumulés de mises à jour, encadrement inclus. Le registre est consultable indépendamment de ce plafond. |

Le profil de voix et les contrôles typés restent prioritaires. Si toutes les préférences tiennent, l’identité de chaque règle est conservée pour permettre son remplacement. Sinon, le pont sélectionne un sous-ensemble pertinent. Une mise à jour longue est encadrée par un début et une fin de révision. Si la place manque, la prochaine ouverture relit le registre.

Le [contrat Live d’OpenAI](https://developers.openai.com/api/docs/guides/live-conversations) exprime ses bornes en jetons. Les plafonds locaux en octets ne mesurent ni l’audio interne ni l’espace restant du fournisseur. Le service gère sa propre synthèse de session. Jade garde son cycle normal de fin et de reprise, sans redémarrage anticipé fondé sur une estimation de l’audio. Le prochain démarrage recharge les tours disponibles après écriture du journal. Voir [cycle vocal](LIVE_MOBILE.md).

## Observations et limites

Dans **Config → Suivi du contexte**, les 40 dernières préparations du processus sont visibles. Le panneau sépare les appels classiques, les délégations et les ouvertures Live. Les avis utilisent la base de mémoire, les choix du panneau sont volatils. Les extraits sont relus à l’ouverture de la fiche. Un ancien choix peut donc rester visible sans son extrait après effacement.

Les estimations par catégorie portent sur les extraits proposés et retenus. Le total de requête comprend aussi l’enveloppe et peut différer de leur somme. Les économies affichées ne constituent pas une réduction de facture mesurée. Les jetons effectivement rapportés sont détaillés par appel quand ils existent. Les coûts Live ne sont proposés qu’avec une ventilation valide entre activité et veille, hors délégations. Le suivi OpenAI reste la référence globale de l’application.

- [Protocole de recette REC-057](../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré)
- [Mesures et réserves du chantier](../operations/handoffs/2026-12-13-codex-contexte.md)
- [Comparaison locale reproductible](../../tools/jade_context_benchmark.py)

## Relire en Live sans interrompre la conversation

Lors d’une délégation mobile ou Discord, `cognitive_state` interroge la version active du registre. Envoyer `target` vide ou un extrait, `value` vide, `offset` à zéro puis `next_offset` pour parcourir les groupes de huit. Si la révision change pendant la lecture, reprendre au début. Le premier envoi vocal de mise à jour est autonome. Les suivants ne renvoient que les cases modifiées ou supprimées si cela consomme moins de place. Un envoi ambigu ne doit pas être rejoué. Les corrections restent consultables après épuisement de la place des consignes. La limite existante du nombre de délégations demeure.

Une demande explicite L2 et un choix volontaire L2/L3 utilisent la transaction locale existante. En Live, l’attente maximale du résultat direct est de 450 ms. Ensuite le travail continue, avec une réponse « en attente ». Aucun contrôle de sauvegarde par une seconde lecture au même tour. Les autres canaux conservent le contrat optimiste. L’écriture volontaire d’une Core reste à l’initiative de Jade.

Au prochain tour délégué, la sélection recharge les identifiants récents du profil lié depuis l’ouverture, incluant les échanges L1 effectivement conservés. Le contenu est relu à la source, avec date et provenance. La place reste limitée à 2 700 octets pour les indices mémoire. Les autres souvenirs restent accessibles par recherche globale paginée. Les traces vocales encore en cours de restitution ne sont pas déclarées persistées. Les suppressions n’effacent pas rétroactivement les mots déjà entendus par le moteur de voix.

## Retrouver un échange sans répéter ses mots

« On en est où ? » peut reprendre les sujets récents de l’interlocuteur. Pour deux souvenirs directs au maximum, le rappel cherche aussi les traces du même message, même si le résumé et la conversation n’ont aucun mot en commun. La recherche combine le canal normalisé, le compte, la portée et l’identifiant du message. Les anciens compteurs Discord réutilisés à chaque démarrage ne prouvent aucun lien. Chaque nouvelle prise de parole Discord reçoit une référence unique.

Chaque point de départ autorise une recherche indexée par origine et une recherche lexicale. Le rappel garde au plus quatre associations à un seul saut et huit résultats directs et associés au total. Il revérifie la conservation des deux extrémités avant de livrer une association. Les souvenirs de soi et les repères relationnels gardent leurs budgets séparés.

Pour une préférence contestée, le contexte indique jusqu’aux trois derniers changements de signe observés, datés en UTC. Les signes + et − décrivent les avis consignés. Aucune date ne prouve à elle seule une préférence actuelle. Deux observations de même horodatage empêchent de déduire un ordre. Les mêmes limites de contexte et les mêmes choix d’oubli s’appliquent en classique et en Live.

## Reprendre un fil par sujet

La reprise ciblée complète le rappel pondéré. Elle ne modifie ni les droits de recherche globale ni les durées de conservation.

1. `thread_query` distingue une reprise sans sujet (24 h) d’un retour à un sujet nommé (jusqu’à sept jours). Les mots du dernier tour ne complètent pas une demande déjà ciblée. Les indices locaux facilitent la sélection. Jade peut toujours rechercher une autre formulation avec ses outils.
2. `topic_turns` relit en SQLite les échanges conservés du profil vérifié avant de les paginer. Il présélectionne 20 correspondances et leur voisinage. La position dans le salon tient compte des autres participants. Le canal demandé prime. À pertinence égale, le salon courant est privilégié quand il est connu. Plusieurs fils concurrents sur le même sujet restent distincts.
3. `find_thread` garde jusqu’à cinq échanges d’une même conversation. Une réponse courte peut compléter une proposition voisine. Un changement de compte, de salon ou de transport, une intervention intercalée ou un intervalle supérieur à 30 minutes interrompt cette association. Une approbation brève après plusieurs options ou une réponse Live interrompue ne prouve aucun choix.
4. Si l’index local est actif, le meilleur rapprochement N1 peut servir de piste avec un score d’au moins 0,46 et une avance de 0,08 sur le second. Sans terme partagé, le seuil passe à 0,52. Cette piste est explicitement incertaine. Le seuil du rappel global ne change pas. Les textes viennent des enregistrements encore accessibles, jamais de l’index seul.
5. Le bloc de travail rassemble des citations par rôle et par date, dans la limite de 1 610 octets compris dans les 2 700 octets des indices mémoire. Il remplace les doublons et, pour une reprise ciblée, évite de réinjecter les derniers échanges hors sujet. Le journal de contexte compte les extraits retenus (`thread_matches`) sans reprendre leurs textes.
6. Le modèle tranche le sens des propos, distingue une question ancienne d’un point encore ouvert et vérifie une éventuelle correction. Un échec de recherche dans les échanges bruts ne signifie pas que les souvenirs durables ou la conversation en cours sont vides. En GPT-Live, l’ouverture et les délégations partagent ces règles. Une délégation recherche aussi le sujet dans les paroles de la session en cours.

L’outil `resume_thread` conserve sa fenêtre habituelle de 24 heures avec pagination. Avec `value=archive` ou par exemple `value=archive:discord_voice`, `target` doit nommer le sujet et `offset` vaut zéro. La sélection est partielle, sans page suivante. `jade_search_memory` reste disponible pour consulter les autres interlocuteurs ou approfondir. Une ancienne demande ne vaut jamais permission de l’exécuter de nouveau.

## Humeur du fil

Une réponse classique remise au transport, ou une diffusion progressive réussie, laisse une nuance dans le fil. En Live, il faut à la fois une intention, une réplique de Jade et un signal de lecture. Un transcript seul ou une expression anticipée sur les mots de l’interlocuteur ne suffit pas. Cet indice n’atteste jamais l’écoute intégrale.

La nuance appartient à la clé de conversation utilisée par le dialogue. Une répétition peut la renforcer, un ton neutre l’amortit et une autre intention la remplace. La demi-vie va de 9 secondes pour la surprise à 100 secondes pour les tons plus durables. La nuance s’efface au plus tard après huit minutes, à l’éviction du fil ou au redémarrage. Le calcul a lieu à la lecture. Il n’existe ni minuteur ni inférence supplémentaire.

En classique et en délégation, la nuance accompagne le prochain tour. À l’ouverture en Live, elle cède sa place aux règles et outils si la réserve manque. La session native en cours poursuit ensuite sa conversation sans ajout d’instructions à chaque inflexion. Le phrasé et les accents dépendent du profil vocal et de l’intention. Le débit supervisé reste prioritaire.

## Lire le coût d’un échange

Dans Config → Suivi du contexte → Mesures et coût, Jade distingue les jetons observés, les relevés incomplets, les demandes d’outils, les recherches envoyées et réutilisées, les crédits web connus, les durées d’activité et de veille du Live et les délégations confiées au dialogue ou écartées.

L’interface sépare les crédits du moteur web des jetons OpenAI. Le coût affiché pour la voix est une estimation à partir des durées cumulées connues. Consulter chaque délégation pour ses propres appels. Quand un relevé manque, le total ne vaut pas zéro. Une recherche réussie au texte identique, aux espaces de bord près, peut être relue dans le même tour avec une nouvelle référence et zéro crédit supplémentaire. Les échecs et les échanges suivants ne réutilisent aucun résultat.

Après une erreur réseau isolée du relevé de dépenses, Discord avance une seule lecture à 30 s, puis reprend l’intervalle habituel. Aucun essai accéléré si un service refuse l’accès ou limite les requêtes. Les seuils de dépense et le mode classique de secours restent en place. La cause précise des coupures observées sur ce poste reste à confirmer par la classe d’erreur désormais journalisée.
