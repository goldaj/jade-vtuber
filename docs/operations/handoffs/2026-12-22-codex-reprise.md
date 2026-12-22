# Reprise de Jade au 22 décembre 2026

**Mission Codex** · Documentation et synchronisation demandées par le propriétaire. Aucun changement de fonctionnalité ni de statut de recette. [Règles](../../../AGENTS.md) · [Guide par domaine](../../handbook/AI_HANDOFF.md) · [Prochaines tâches](../../backlog/README.md#reprise-prioritaire) · [Changements ultérieurs](../CHANGELOG.md)

## État observé avant publication de la documentation

| Repère | Ce que l’on sait |
| --- | --- |
| Dépôt | `main@ab666b5` est ancêtre de `develop@7e3a6a7`. Le propriétaire demande une avance rapide jusqu’au commit incluant cette fiche, puis uniquement `main` et `develop`. Repartir ensuite de `develop`. [Règle de livraison](../../handbook/BRANCH_MAINTENANCE.md) |
| Code testé | [7e3a6a7](https://github.com/goldaj/jade-vtuber/commit/7e3a6a7fb8f8a6819cb4392b5536713967a14604) · [CI](https://github.com/goldaj/jade-vtuber/actions/runs/51015571067) et [contrôle des secrets](https://github.com/goldaj/jade-vtuber/actions/runs/51015571065) réussis. Vérifier les contrôles du nouveau commit séparément. |
| Poste | Gestionnaire PyCharm sur `7e3a6a7`, Discord prêt lors du relevé. Un commit documentaire plus récent ne justifie pas à lui seul un redémarrage. Vérifier l’instance avant tout lancement pour éviter un doublon. |
| Téléphone | Jade native 2.7.2, code 26, proposée par le PC via `/api/android/info`. Lecture partielle de l’APK vérifiée. Installation physique à confirmer dans **Config → Application → Mises à jour**. [Procédure privée](../../../android/jade/README.md#publier-une-mise-à-jour-privée) |

## Changements à connaître depuis la référence du 20 décembre

| Domaine | Décision et preuve utile |
| --- | --- |
| Web et continuité | [Lecture dynamique](2026-12-20-codex-contexte-web-dynamique.md) en `675425b`, puis [fil des conversations](2026-12-20-codex-fil-conversations.md) en `3c8195e`. DEV-121 distingue décisions, propositions et questions. Reproduire une allusion avec la bonne identité avant de modifier les poids. L’écoute de la continuité en situation réelle reste distincte des tests automatiques. |
| Android et scène | [Application native](2026-12-20-codex-android-natif.md), [gestes et AR](2026-12-20-codex-android-gestes-live-ar.md), [lumière et mise à jour](2026-12-20-codex-android-lumiere-maj.md), [navigation](2026-12-21-codex-navigation-apparence.md). Accueil, Chat, Rappels, Config. Ancien sélecteur de modèle masqué. |
| Modèle | [Source v58](../../../jade-modeling/MODEL_GUIDE.md#sources-actuelles) en `18cec53`. [Tenues communes](2026-12-21-codex-tenues-dynamiques.md), [inertie tactile](2026-12-21-codex-inertie-gestes-android.md) et [secousses](2026-12-21-codex-inertie-secousse.md). Les profils de VTube Studio ont leur propre cycle de livraison. |
| Dressing | [Pièce et particules](2026-12-21-codex-dressing.md), [essayage](2026-12-21-codex-essayages.md) puis [composition](2026-12-21-codex-dressing-pieces.md) en `750b1d6`. Distinguer proposition, tenue appliquée et dessin reçu par le modèle. Les bijoux se cumulent. [Local](2026-12-22-codex-option-locale.md) doit être actif et disponible. Conserver le vrai `jade_local.png` hors du dépôt, sans image de remplacement. |
| Apparence et dialogue | [2.7.0](2026-12-22-codex-apparence.md) en `fbfbff7`. Le LLM choisit les articles en langage naturel, avec délégation en Live. Une lecture du catalogue ne prouve ni le rendu de la vue portée ni l’application d’un choix par le client. |
| Sous-titres | [2.7.1](2026-12-22-codex-sous-titres.md) en `841cc55`. Conserver la fin des répliques longues. Le cadre reste centré sur la scène, derrière les menus du Dressing, même lorsque Jade se décale. |
| Dynamique | [2.7.2](2026-12-22-codex-dynamique-r21.md) en `7e3a6a7`. L’ancrage suit le torse dans les poses. Le déplacement secondaire s’applique après composition, dans les lecteurs Android et Web. Les 25 comparaisons OpenGL sur émulateur et les 416 combinaisons WebGL contrôlent le rendu. Le ressenti au doigt et au capteur physique reste à confirmer. |

## Comment poursuivre

1. **Si un défaut mobile revient**, relever lecteur, version, pièce, tenue, pose et déclencheur. Pour REC-066, comparer une réplique longue en plein écran et dans le Dressing. Pour REC-071, comparer repos, glissement et relâchement, secousses et changement d’appui au même cadrage. Relire les [mesures de référence](2026-12-22-codex-dynamique-r21.md#vérification). Garder REC-067 pour Windows et le chargement mobile. Ne pas rouvrir les expressions ni la recette vocale déjà acceptées sans anomalie.
2. **Si la tenue décrite diffère de l’affichage**, vérifier l’état remonté, la proposition et la disponibilité de l’image dans cet ordre. La version calculée par [wardrobe_views.py](../../../src/jade_runtime/wardrobe_views.py) dépend du manifeste, du MOC, des atlas et de `mobile_web/dressing.js`. Si cette version change, [reconstruire la galerie privée](2026-12-21-codex-dressing-pieces.md#préparer-les-rendus-sur-le-pc) et contrôler une vue portée et un essai. La dernière construction couvre 6 400 combinaisons.
3. **Si la demande est de poursuivre le développement**, commencer par la [reprise prioritaire](../../backlog/README.md#reprise-prioritaire). Sur DEV-096, mesurer la fin de tour avant de toucher aux seuils. Sur DEV-070 et DEV-071, repartir des associations existantes et de DEV-121. Une hypothèse, un trait d’humour ou une idée de Jade ne deviennent pas une décision du propriétaire.
4. **Livrer** selon la [définition de fin](../../backlog/DEFINITION_OF_DONE.md). Noter ce qui est prouvé, ce qui reste matériel et la commande ou le lien de vérification. Vérifier la révision réellement chargée après tout redémarrage nécessaire. Garder les données locales et les APK signés hors Git.

## Contrôle documentaire

Le point d’entrée est [AGENTS.md](../../../AGENTS.md). Les [fonctions présentes](../../handbook/BRANCH_STATE.md#fonctions-présentes) et les [priorités](../../backlog/README.md#reprise-prioritaire) précèdent les décisions historiques. La [liste des passations](README.md) réintègre les missions oubliées de novembre et décembre. L’empreinte de `CONTINUATION.md` est recalculée sans modifier les ressources artistiques.

La relecture a confronté les guides à la branche, aux cartes et aux lecteurs réels. Elle a notamment corrigé la confusion PWA/Android, la source v52, les anciens états de recette et les consignes de branche périmées. Contrôles locaux réussis sur cette passe avec `python scripts/check_docs.py`, `python -m unittest discover -s tests -p test_docs_backlog_contract.py` (deux tests), `python jade-modeling/verify_assets.py` (468 fichiers, trois paquets, 101 références) et `git fsck --connectivity-only --no-dangling`. La relecture indépendante confirme la cohérence entre la passation, la backlog et les règles de livraison. Aucun essai physique supplémentaire n’est revendiqué.

## Échanges accessibles

Extraits de la conversation de cette mission, dans l’ordre. Le 22 décembre date la passation. Les heures individuelles des messages ne sont pas disponibles. L’[index des conversations](../../history/conversations/INDEX.md) conserve les autres sources. Couverture partielle, sans données privées, journaux bruts ni reconstitution des tours manquants.

**Utilisateur**

> J'espère que tu as bien tout documenté et que tout le repo est propre. Il faut que le prochain agent sache ce qui est fait et sache comment avancer sur ses prochaines tâches. Sur tout ce qu'on a fait ensemble il faut de la doc efficace

**Assistant**

> Je vais vérifier le dépôt, la backlog et les passations avec une question en tête. Est-ce qu’un agent qui arrive sans notre conversation peut comprendre ce qui tourne, ce qui a été validé et ce qu’il doit faire ensuite ? Je corrigerai les lacunes directement sur `develop`.

**Utilisateur**

> Tu peux push develop sur main, d'ailleurs. Puis supprimer toutes les autres branches pour ne garder que develop et main.

**Assistant**

> Je vais inclure la documentation dans `develop`, vérifier la CI, puis mettre `main` au même commit. Je contrôlerai ensuite les branches locales et distantes pour ne garder que `main` et `develop`, en préservant les travaux hors branche sur ton PC.
