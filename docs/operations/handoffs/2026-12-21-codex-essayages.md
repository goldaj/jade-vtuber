# Jade 2.5.0 · Les essayages dans le Dressing

## Échanges accessibles

Suite du [choix et de la livraison de la pièce](2026-12-21-codex-dressing.md) le 21 décembre 2026. Extrait du fil disponible, horaires des messages non disponibles. Les autres fils, images de travail privées et journaux bruts sont exclus.

**Utilisateur.** « Maintenant j'aimerais une interface spécifiquement sur le dressing pour pouvoir changer les vêtements, les chaussures, la coupe et les bijoux de Jade. Une interface vraiment en mode dressing, directement sur l'image, dans l'accueil. Spécifiquement pour quand on est en plein écran, mais aussi en plus discret quand on n'est pas en plein écran. »

**Assistant, réponse résumée.** Intégrer les quatre choix sur la scène 2D et garder Jade visible. Le r21 v58 possède les pièces nécessaires. Les premiers essais ont montré qu’un simple changement de visibilité laissait des morceaux de tissu sur les chaussures et la broche. Adapter l’affichage et le cadrage sans écraser les gestes ni la position enregistrée.

**Utilisateur.** « Il faudra aussi que Jade puisse voir et savoir ce qu'elle porte et ce qu'on lui propose de porter »

**Assistant, réponse résumée.** Distinguer une sélection portée et une proposition consultable en parlant à Jade. Ajouter un geste explicite pour présenter un article sans l’enfiler. Partager l’état du r21 avec la conversation classique et Live.

## Réalisation

Lot DEV-044 et ART-017, à partir de `develop@565c87b`. La [recette mobile REC-071](../../backlog/02-RECETTE.md) reste ouverte. La demande concerne la scène d’accueil 2D et le plein écran du Dressing. L’AR conserve son personnage 3D.

- `mobile_web/dressing.js`, `dressing.svg`, `salon.html`, `jade-theme.css` et `android/jade/src/fr/goldaj/jade/Dressing.java` dessinent les commandes. Les vignettes se partagent la même source vectorielle, convertie par `android/jade/build.py` au moment de la compilation.
- `app.js` et `JadeSession.java` réutilisent les commandes existantes. La coiffure garde sa synchronisation avec les demandes faites à Jade. Les chaussures et bijoux se mémorisent sur le client. Les associations automatiques permettent de retrouver les rendus d’origine.
- `avatar.js` et `Avatar.java` gardent le modèle chargé. `JadeDressView.java` et le module Web présentent une autre sélection d’éléments au lecteur. Les positions des oreilles, les mouvements des tissus et les repères de pose viennent du modèle. La parure en tenue claire emploie la pierre d’une boucle sur l’attache de la broche. Les bottines vont avec les collants de la tenue sombre. Les autres chaussures utilisent les jambes nues sous cette robe.
- Les éléments privés restent soumis à la disponibilité déjà gérée par le PC. Pas de nouvelle ressource personnelle dans l’APK. Pour retirer l’essayage, sélectionner **Avec la tenue** dans les deux rubriques. Le chevron restitue le cadrage d’avant l’ouverture. [Guide utilisateur](../../handbook/USER_GUIDE.md#choisir-une-tenue) · [Détails techniques](../../handbook/TECHNICAL.md#dressing-du-r21--250).

## Ce que Jade sait

Un toucher habille Jade. **Proposer à Jade** puis un toucher lui montre un article sans le porter. La proposition reste disponible quand on replie les commandes ou qu’on ouvre le Chat. La croix, le choix effectif d’un article dans le panneau ou un changement de pièce la retirent. Une nouvelle proposition remplace la précédente. Le passage par un rayon ne signifie pas que tous ses articles ont été proposés.

Le salon Web et le rendu natif envoient les identifiants de pièces avec le retour du corps. Le serveur décrit les caractéristiques connues du dessin, résout les associations automatiques et calcule ce qui changerait. Cette observation ne contient ni capture ni photographie. Une texture locale remplaçable reste identifiée comme **Local** et son apparence est déclarée inconnue. Jade ne reçoit aucune instruction de parler à chaque essai.

`body_contract.py`, `wardrobe.py`, `mobile_gateway.py` et `runtime_actions.py` distinguent la vue du téléphone et les interrogations depuis les autres canaux. Le contrat dans `live_bridge.py` demande de relire `body_state.wardrobe` pendant le Live. Le catalogue détaillé est chargé à la demande. Les suggestions ne déclenchent ni outil de changement de tenue ni décision de mémorisation.

## Vérifications du lot

- **WebGL**. Dans Chromium, `tools/jade_r21_outfit_qa.py` vérifie 200 combinaisons de visibilité et d’ordre de dessin sur le r21 (4 tenues × 2 coupes × 5 réglages de chaussures × 5 de bijoux). Il couvre aussi la préférence après rechargement, la proposition et son retrait sur le trajet HTTP local, ainsi que l’offre locale révocable. Contrôles visuels séparés en portrait et paysage. À 360 px, les cinq choix tiennent sur une ligne. Basculer dans Chat conserve la proposition et changer de pièce l’efface.
- **Android**. Compilation et dix vérifications Java. Essai hors ligne sur émulateur Android 13 avec le vrai moteur de rendu, le décor et les contrôles natifs. Le simulateur remplace la connexion au salon. Le retour après affichage distingue Cozy hiver porté et Robe rétro gothique proposée. Le plein écran a ensuite donné Cozy hiver, Bottines noires, Carré fleuri et Parure rubis dans la même scène. Les captures sont conservées sur le poste dans le rapport local Jade Dressing 2.5.0. Aucun de ces aménagements de test n’entre dans les sources de l’application distribuée.
- **Échanges**. Quinze suites JavaScript locales. Au premier passage Python, deux scénarios de profil Live chargé ont révélé une préférence écartée. Après réduction des consignes, les deux passent à limites inchangées. Les contrôles ciblés couvrent aussi la lecture après ouverture d’une session simulée sur mobile et Discord, l’expiration, les écrans divergents et les associations automatiques.
- **À confirmer sur téléphone**. Mettre à jour Jade depuis Config, ouvrir le Dressing pendant une conversation et proposer une pièce différente de celle portée. Vérifier la réaction à « Tu préfères ce que je te propose ou ce que tu portes ? ». Enfiler la pièce, réessayer, puis vérifier le retour au cadrage précédent et le maintien de la voix. Les tests de délégation utilisent un modèle simulé, sans appel payant.

## Reprise après le premier passage en intégration

La CI de `3f900df` a relevé deux écarts dans la suite complète et dans l’export isolé. Le déplacement du micro doit immédiatement suivre les bascules de vue et de plein écran. Le texte condensé du contrat Live doit conserver les formulations déjà testées pour les pièces, dont « ta cuisine ». Les deux corrections portent sur `mobile_web/app.js` et `live_bridge.py`. Les tests de référence sont conservés.
