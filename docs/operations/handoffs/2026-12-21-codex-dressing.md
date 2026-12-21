# Jade 2.4.2 · Le dressing sous les combles

## Échanges accessibles

Fil du 21 décembre 2026. La demande précédente, les réponses de l’assistant et le choix final sont distingués ci-dessous. Les horaires individuels ne sont pas fournis. Les fichiers de travail et les données de connexion restent hors du dépôt.

**Utilisateur, demande précédente résumée.** Proposer trois dressings intimes dans les tons de la chambre, sans fenêtre et avec une seule lampe. Attendre la validation du dessin avant le développement. [Passation 2.4.1](2026-12-21-codex-navigation-apparence.md).

**Assistant, réponse résumée.** A, l’alcôve aux marguerites. B, la coiffeuse sauge. C, sous les combles. Préférence exprimée pour B.

**Utilisateur, avec le dessin C**

> on va prendre cette image de dressing-là. Rajoute cette pièce aux pièces existantes. Comme pour la chambre, tu rajouteras les petites particules qui flottent comme élément de "mouvement" dans la pièce

**Assistant, réalisation.** C devient le quatrième décor sur Android et dans le salon Web. Les pixels de la pièce jointe correspondent à l’original C avant compression. L’illustration garde son format 941 × 1672. L’applique est son unique source lumineuse.

## Périmètre et choix

Départ `develop@5036a45`. Cible `develop`, commit ajoutant cette fiche et version Android 2.4.2 (16). [DEV-044](../../backlog/01-DEVELOPPEMENT.md) et [REC-071](../../backlog/02-RECETTE.md) conservent leurs statuts. Le modèle et les tenues sont inchangés.

- `mobile_web/room-dressing-portrait.avif` est servi par `mobile_gateway.py` et inclus dans l’export. `native_build.py` en fait un WebP embarqué compatible avec les versions Android dépourvues de décodeur AVIF.
- `RoomView` et `portrait-bedroom-motion.js` dessinent derrière Jade 28 grains en suspension, dont 12 autour de l’applique. Le Web réutilise le calque et la cadence de la chambre. Les animations se désactivent dans Config.
- `JadeSession` et `room-motion.js` conservent le choix manuel ou reçoivent une demande `room_set`. Le Web et Android gardent la météo disponible pour les autres pièces. Le dressing ne charge aucun masque de vitre et ne reçoit ni teinte météo ni paysage.
- `home_life.py` expose sept objets dessinés et une pièce au repos. Les compteurs de lecture, de dessin et de thé restent indépendants. Aucun changement de schéma SQLite. `runtime_actions.py` et `live_bridge.py` permettent de demander le dressing dans une conversation. Seul le retour du rendu confirme l’affichage.
- Pendant la revue, en paysage sur le Web, le micro recouvrait le visage de Jade. Le calque de commande suit désormais la position Android à droite dans les scènes larges. Le portrait conserve la position centrée.

## Revue et preuves locales

**Codex, 21 décembre 2026.** Les contrôles portent sur ce lot. Les acceptations historiques des autres pièces ne sont pas étendues au dressing.

- Compilation Android 2.4.2 et neuf contrôles Java réussis. Huit scripts Node réussis pour le rendu, la météo, la sélection, la persistance, les gestes et le cadrage.
- 96 tests Python ciblés et 141 sous-tests réussis. Après la revue du paysage et l’ajustement du scénario Live, 18 tests repassés, dont des tests déjà comptés. La délégation de test utilise un modèle simulé, sans appel payant.
- Vérification visuelle avec le vrai r21 dans Chromium 149, 393 × 873 et 873 × 393. Accueil, Chat, Rappels, Config et plein écran. Le même modèle reste chargé pendant les transitions. Deux lectures du calque transparent à 1,4 seconde d’écart confirment le mouvement. Arrêt et remise en marche dans Config, 32 changements rapides, réouverture et retour à la chambre réussis. Orage simulé visible par la fenêtre de la chambre et absent du dressing.
- Risques à contrôler sur téléphone après mise à jour privée. Vérifier le cadrage réel en plein écran, la visibilité des particules, la reprise de la météo en revenant dans une pièce avec fenêtre et le maintien de la conversation. Ni installation sur le téléphone ni validation vocale réelle ne sont revendiquées.
