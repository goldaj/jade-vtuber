# Second arbitrage propriétaire — autonomie, identité, incarnation et actions

Date : 29 novembre 2026 · Agent : ChatGPT · Base : develop@4ac5309f174a59544793e3cdcc8d30d2f73bb4d0

## Décision

Le propriétaire accepte explicitement les dernières priorités recalculées selon intérêt, confiance de réalisation, coût API et indépendance du futur PC local. Intégrer les 34 lignes sans lancer les développements. Les notes sur 10 sont qualitatives et ne remplacent ni les critères de recette ni un benchmark. 9 P1, 10 P2, 9 P3, 6 P4. Les P1/P2 ont des cartes DEV canoniques ; les P3/P4 ne sont pas dans la vue opérationnelle.

| ID canonique | Priorité | Confiance | Fonctionnalité | Coût API supplémentaire estimé | Destination |
| --- | --- | --- | --- | --- | --- |
| DEV-066 | P1 | 8/10 | Identité indépendante du LLM | Très faible | Nouvelle DEV |
| DEV-067 | P1 | 9/10 | Apprentissage durable par corrections du propriétaire (NEW-18) | Faible | Nouvelle DEV |
| DEV-068 | P1 | 9/10 | Configuration à chaud par Jade | Très faible | Nouvelle DEV |
| DEV-069 | P1 | 8/10 | Architecture des actions, permissions et approbations (NEW-06/08) | Quasi nul hors inférence | Nouvelle DEV |
| DEV-070 | P1 | 8/10 | Associations entre souvenirs | Faible | Nouvelle DEV |
| DEV-071 | P1 | 7/10 | Utilisation instinctive et naturelle des souvenirs | Faible | Nouvelle DEV |
| DEV-072 | P1 | 7/10 | Tâches longues en arrière-plan parallèles aux conversations (NEW-21) | Variable | Nouvelle DEV |
| DEV-038 | P1 | 8/10 | Connaissance de son fonctionnement | Faible | DEV enrichie |
| DEV-060 | P1 | 7/10 | Évolution de sa personnalité | Faible | DEV enrichie |
| DEV-073 | P2 | 8/10 | Création d’automatismes personnalisés | Faible | Nouvelle DEV |
| DEV-074 | P2 | 8/10 | Contrôle personnalisé du PC | Faible | Nouvelle DEV |
| DEV-075 | P2 | 8/10 | Portefeuille d’investissement virtuel autonome | Modéré | Nouvelle DEV |
| DEV-076 | P2 | 6/10 | Compréhension des interpellations et du moment d’intervenir en groupe | Faible à modéré | Nouvelle DEV |
| DEV-077 | P2 | 6/10 | Contrôle personnalisé du téléphone | Faible | Nouvelle DEV |
| DEV-078 | P2 | 8/10 | Abstraction du corps 2D et 3D | Quasi nul | Nouvelle DEV |
| DEV-079 | P2 | 8/10 | Abstraction de l’identité vocale | Quasi nul | Nouvelle DEV |
| DEV-080 | P2 | 9/10 | Génération d’images à la demande | Modéré à élevé | Nouvelle DEV |
| DEV-081 | P2 | 7/10 | Connaissance en lecture seule de son code source | Faible à modéré | Nouvelle DEV |
| DEV-063 | P2 | 6/10 | Vie autonome dans sa maison | Très faible | DEV enrichie |
| AUT-01 | P3 | 7/10 | Contrôle des objets connectés | Faible | Catalogue |
| AUT-02 | P3 | 7/10 | Gestion de ses réseaux sociaux | Modéré | Catalogue |
| AUT-03 | P3 | 6/10 | R&D autonome intensive | Élevé | Catalogue |
| AUT-04 | P3 | 6/10 | Développement logiciel autonome | Élevé | Catalogue |
| AUT-05 | P3 | 5/10 | Automodification de son propre code | Modéré à élevé | Catalogue |
| AUT-06 | P3 | 5/10 | Passer des commandes pour le propriétaire | Variable | Catalogue |
| AUT-07 | P3 | 5/10 | Appels téléphoniques autonomes | Modéré à élevé | Catalogue |
| INC-01 | P3 | 4/10 | Expressivité faciale avancée après la refonte déjà engagée | Faible | Catalogue |
| INC-02 | P3 | 4/10 | Modèle 3D complet de Jade | Faible en inférence | Catalogue |
| INC-03 | P4 | 4/10 | Voix locale entièrement personnalisée | Local à terme | Catalogue |
| AUT-08 | P4 | 3/10 | Portefeuille réel autonome | Variable | Catalogue |
| INC-04 | P4 | 3/10 | Capacité à chanter | Variable | Catalogue |
| INC-05 | P4 | 3/10 | Déplacements et interactions en réalité virtuelle | Faible en inférence | Catalogue |
| INC-06 | P4 | 2/10 | Réalité augmentée | Faible en inférence | Catalogue |
| INC-07 | P4 | 1/10 | Projection physique de Jade | Dépend du matériel | Catalogue |

## Déduplication et périmètre

- DEV-038, DEV-060 et DEV-063 enrichies sans changement de priorité ni statut. DEV-058/059/064/065 et les autres arbitrages de la PR #58 sont conservés. Le portefeuille fictif est une simulation de décisions discrétionnaires, distincte du registre des prédictions DEV-061.
- NEW-06 et NEW-08 → DEV-069 ; NEW-18 → DEV-067 ; NEW-21 → DEV-072. Retirées des lignes actives, références historiques conservées. ARC-13 (adaptateurs), L2D-01 (initiative/r21), NRM-11 (version des faits), RTE-05/06 (concurrence des conversations), NEW-13 (bibliothèque générale) conservent leurs périmètres résiduels. Le rappel naturel DEV-071 ne rouvre pas REC-032. ART-015 et ART-016 restent P0 ; INC-01 concerne uniquement l’après-refonte.
- Contrats de portabilité LLM/voix/corps séparés. LLM local, performances et présence physique non garantis, matériel à vérifier ; pas d’obligation de migrer aujourd’hui. Les exécuteurs, la simulation d’état et le planificateur n’appellent pas un LLM en veille ; des missions autorisées peuvent faire des appels bornés. La conversation mobile garde l’absence de plafond ; Discord garde le seuil mensuel 50/40 €. Hébergement continu nécessaire pour les missions en l’absence du propriétaire.
- Configuration modifiable uniquement sur liste autorisée, typée et réversible ; ni permissions ni sécurité ni reboot auto-modifiables. Contrôle PC/téléphone/IoT, appels, achats, réseau social et code soumis à permissions minimales, confirmations selon risque, journal et révocation. Portefeuille réel : étude P4 seulement ; aucune opération réelle autorisée. Aucune modification du code, des configurations ou des données privées dans cette mission.

## Vérification documentaire et limites

Contrôles pré-commit des 34 lignes/priorités, des IDs, de la numérotation, des transferts et du total opérationnel (140 cartes) et prospectif (117 idées). Aucune validation matérielle ou dépense ; aucune exécution du produit. Les critères et dépendances constituent un cadrage initial à qualifier, non une autorisation de réalisation. Main inchangée.
