# Routage par canal source, sessions et concurrence

**Transferts du 16 décembre.** Les lignes ↪ conservent les critères historiques. Leur suivi est uniquement dans le [backlog](../backlog/README.md). RTE-10 → DEV-088, RTE-18 → DEV-088.

**Décision produit du 16/11/2026 :** réponse uniquement au canal/modalité d'entrée sauf redirection autorisée. **Correctifs partiels DEV-003/005 du 19/11** : plus de TTS pour les écrits, plus de fallback WAV local sur Discord vocal ; routeur général des sorties et animations encore à créer. Le mode tous canaux du launcher reste actif.

## Matrice cible du routeur

| Entrée | Sortie normale et unique | Ne doit PAS se produire |
| --- | --- | --- |
| Discord texte salon X | Texte dans le même salon X | TTS, sortie Discord vocal, Twitch, haut-parleur PC, overlay sans audience pertinente |
| Discord MP | Texte dans ce MP | Aucune sortie publique ni sous-titre/animation de stream |
| Discord vocal salon X | Audio dans **ce vocal**, session encore autorisée | Son PC, autre vocal, retour texte automatique dans d'autres salons |
| Twitch écrit (hors mode Stream autorisé) | Réponse orale locale (décision du 29/11) | Réponse IRC, Discord vocal, arriéré de messages |
| Microphone PC | Voix sur les haut-parleurs PC | Discord/Twitch |
| PWA mobile texte | Texte dans la session mobile ; audio seulement si option demandée | Audio PC ou Discord |
| PWA mobile voix | Voix dans la session mobile si demandée, texte de transcription dans l'application | Audio PC ou Discord |
| HTTP local | Texte sur la connexion HTTP source | Synthèse et lecture PC |
| Console | Réponse console | Sorties publiques secondaires |

**Note :** les animations sont un effet de présentation **conditionnel sur le rendu visible de la même audience**, non une nouvelle destination de réponse. Les journaux techniques ne sont pas des canaux de diffusion des conversations.

| ID | Priorité / état | Amélioration proposée / condition de réussite |
| --- | --- | --- |
| ↪ RTE-10 | P2 / E | Garder le partage d'historique entre voix Discord et chat **natif du même vocal** et améliorer les cas de textes reçus pendant STT ; ne pas fusionner automatiquement les autres salons. |
| RTE-14 | P2 / E | **Limiter l'exposition des conversations privées dans la console et les journaux structurés** : étudier le masquage ou le caviardage des contenus de MP Discord, de l'API locale et des autres conversations propriétaires dans `main.py` (stdout) et `turn_logging.py` (stderr / journaux JSON). Conserver les informations de diagnostic utiles (canal, type d'événement, résultat, durée, identifiants techniques non sensibles) et, si nécessaire, une journalisation détaillée explicitement activée et protégée. Vérifier par tests que les échanges privés ne s'affichent pas lors d'une capture de console ou de journaux, sans empêcher les usages légitimes de débogage. **Amélioration différée, non bloquante, pas de développement avant décision ultérieure.** Voir également QUA-07 pour la gestion des journaux privés. |

| RTE-16 | **P3 / D** | **Conversation vocale privée Discord (appel en MP)** : étudier à terme la possibilité de discuter oralement avec Jade dans un appel privé Discord, avec identité Discord vérifiée, voix et souvenirs réservés à l'interlocuteur, aucune émission en serveur/OBS, et consentement/arrêt explicites. **Vérifier d'abord les capacités réellement offertes aux bots par Discord et les contraintes d'API** ; ne pas supposer qu'un bot peut rejoindre les appels privés natifs. Extension différée distincte des MP **écrits P0 (DEV-019)**. |
| RTE-17 | **P3 / D** | **Vocal Discord sur d'autres serveurs que le serveur dédié de Jade** : envisager l'usage de la même instance dans des salons vocaux de serveurs tiers où le bot a été autorisé, avec permissions par serveur, session et participants, sélection de la destination, consentement vocal, confidentialité et absence de contamination interserveurs. Pas de connexion ni écoute automatique de tous les serveurs ; étudier les limites de configuration, permissions et coûts avant mise en chantier. |
| ↪ RTE-18 | **P3 / D** | **Orchestration conversationnelle intercanaux en langage libre** : étudier la détection d'intentions naturelles au-delà des formulations explicites et bornées de [DEV-021](../backlog/01-DEVELOPPEMENT.md), avec résolution de l'auteur vérifié, de l'audience cible, des droits, du contenu minimal et de l'état d'exécution. **Ne jamais déclencher une action sur une ambiguïté** ; confirmer les actions sensibles ou à effet externe et préserver l'option A (aucun nouveau type d'action externe sans décision produit). Évaluer d'abord taux d'erreur, régressions, coût/latence et valeur réelle avec des jeux de tests hors ligne. Pas d'agent autonome permanent, ni de « transfert magique » de conversations privées. Complément prospectif seulement : ne réimplémente ni la continuité explicite ni [DEV-072](../backlog/01-DEVELOPPEMENT.md) (ancienne NEW-21) sur les tâches longues. |

## Travail transféré dans le backlog

**29/11/2026 :** RTE-05/08 → DEV-083 et RTE-06/07 → DEV-084, sur PR #60. DEV-085 porte la règle propriétaire de rejet sans stockage en mode classique et la sortie Twitch orale. GPT Live conserve sa continuité. RTE-01 est transférée en DEV-087 ; DEV-088/089/090 couvrent la session multicanale et le mode Stream classique puis Live. Ce mode reste à réaliser ; voir [plan](../backlog/PLAN-STREAM-MULTICANAL.md).

**Promotion du 22/11/2026 :** RTE-12 est retirée des idées actives et suivie exclusivement en [DEV-028](../backlog/01-DEVELOPPEMENT.md), en complétant les journaux préexistants.

La conscience et l'action intercanaux **RTE-15** ont leur ticket canonique [DEV-021](../backlog/01-DEVELOPPEMENT.md). Les critères complets sont désormais dans la backlog, non dupliqués dans ce catalogue. Les lignes ci-dessus ne concernent que les extensions **non encore couvertes**.

**Sources :** [audit transverse](../history/gpt6-jade/AUDIT-TRANSVERSE-20261115.md), [Discord unifié](../history/gpt6-jade/HANDOFF-DISCORD-UNIFIED-20261115.md), [réconciliation](../history/gpt6-jade/RECONCILIATION-CODE-CONFIG-DOCS-20261116.md), [contrat de flux](../architecture/atlas-fonctionnel-2026-11-16/CONTRAT_FLUX_COMPLET.md), code main.py/output.py/turn_logging.py et conversation du 16/11/2026.
