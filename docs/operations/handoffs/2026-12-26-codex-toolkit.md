# Contrôles communs de Jade sur develop

**26 décembre 2026 · Codex** — Maintenance de l’outillage, sans nouvelle carte produit. Base [`cda0aa5`](https://github.com/goldaj/jade-vtuber/commit/cda0aa5469776d69426a6939f84225756183a7fb). La [PR associée à la branche de travail](https://github.com/goldaj/jade-vtuber/pulls?q=is%3Apr+head%3Acodex%2Fjade-toolkit-parity) porte la révision livrée. Cible unique `develop`. La recette des sous-titres (REC-066), celle du r21 (REC-071) et le programme des gestes (DEV-101) gardent leurs propres statuts.

## Échanges accessibles

Extraits du fil du 26 décembre, sans heures individuelles disponibles. Les réponses sont synthétisées. Les conversations de Jade, identifiants, fichiers de configuration et journaux privés sont exclus.

- **Utilisateur** (résumé) — Avait d’abord écarté Jade pendant les travaux en cours et demandé l’autonomie des contrôles entre projets.
- **Utilisateur** (verbatim) — « J'ai terminé de travailler avec Jade, tu peux l'intégrer maintenant »
- **Assistant** (résumé) — Vérification de la branche et des cinq commits de develop absents de main. Intégration de sept contrôles locaux sans changement du produit, des workflows ni des versions distribuées.

## Livraison et limites

Le [guide du projet](../../../PROJECT_TOOLKIT.md) donne le SHA, les commandes, les périmètres et le retour arrière. Les deux scripts locaux `tools/check_toolkit.py` et `tools/check_toolkit_ar.cjs` comparent les témoins existants. `tests/test_jade_toolkit_profile.py` vérifie les échecs sans clone du référentiel commun. Le guide est relié aux consignes, au journal des changements et aux index de passation et de conversation.

Avant modification, 26 tests Python ciblés et six suites JavaScript ont réussi. L’inventaire natif a vérifié 483 fichiers, trois paquets et 102 références sans erreur. Au premier essai, la liste des fichiers temporaires omettait l’exemple de courbe. Il a été inclus depuis la même révision. Aucun modèle réel n’a été exporté.

## Passe de validation distincte

Sous Windows avec Python 3.11, Node.js 24.22.3 et Git 2.33, les mêmes tests et les cinq nouveaux cas passent, soit 31 tests Python et six suites JavaScript. Les modules Python vérifiés couvrent le manifeste, les motions, la livraison Android, les mesures de durée et les gestes. Les suites JavaScript couvrent le cœur AR Lite, la présence, le cycle de vie, les intentions r21 et les commandes tactiles. Les sept comparaisons du guide passent aussi depuis l’environnement Poetry de Jade. Le clone incorrect est refusé et les comparateurs ont été rejoués avec optimisation Python demandée dans l’environnement pour vérifier que leurs assertions restent actives.

Les contrôles natifs de confidentialité Android et de correspondance des gestes restent nécessaires. Le profil n’installe rien, ne redémarre aucun moteur et ne modifie ni les données utilisateur ni les outils de l’atelier. La [recette des sous-titres](2026-12-26-codex-synchro-sous-titres.md) et les [essais des gestes](2026-12-26-codex-gestuelle.md) sur téléphone restent distincts. Aucune clôture de carte par cette comparaison.
