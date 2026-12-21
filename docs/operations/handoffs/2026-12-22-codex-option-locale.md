# Jade 2.6.1 · Afficher ou masquer Local

## Échanges accessibles

Suite du [Dressing 2.6.0](2026-12-21-codex-dressing-pieces.md). Extrait du fil disponible lors du travail du 22 décembre 2026 sur le PC. Les heures individuelles et les autres conversations ne sont pas disponibles ici. Les fichiers personnels et les journaux techniques sont exclus.

**Utilisateur**

> Rajoute dans config un bouton Activer la tenue locale
> Si off, on ne voit plus l'option Local dans les tenues de config ou les tenues du dressing

**Assistant, réponse résumée**

Ajouter le réglage sous Tenue sur les deux clients. Conserver l’affichage actuel par défaut et mémoriser le choix sur chacun. Quand on décoche, retirer aussi les hauts et bas Local, annuler un essayage en cours et retrouver la dernière composition publique.

## Réalisation

Codex, branche `codex/jade-option-locale-20261222` depuis `develop@750b1d6`, cible `develop` sans modification de `main`. Suite de DEV-044, en cours, et REC-071, à valider sur téléphone. Aucun changement de modèle, d’inscription locale ou du service d’images.

- Le réglage **Activer la tenue locale** utilise les préférences d’apparence existantes. `SettingsPage.java` et `salon.html` le placent sous le sélecteur de tenue. L’activation rend l’option disponible uniquement si le PC propose une variante compatible. La porter demande toujours une sélection.
- Sur Android, `JadeSession.java` invalide la génération de l’offre puis libère la tenue temporaire. Sur le Web, `app.js` réutilise la même procédure qu’à la disparition de l’offre et `preferences.js` conserve le booléen. Les autres informations de présentation continuent d’arriver. Les deux clients ignorent les annonces de tenue tant que le réglage est désactivé.
- Le changement de disponibilité actualise l’ensemble, le haut, le bas, les propositions et le signalement de la tenue visible. La dernière composition publique enregistrée reste utilisable. Ce réglage d’interface ne supprime aucun fichier et ne change pas le catalogue de référence du PC.

## Vérification

Sur le poste, `tools/jade_r21_outfit_qa.py` avec le SDK Web et le profil déjà inscrit a vérifié la désactivation pendant un essayage partiel et un téléchargement retardé. Après réouverture et nouvelle annonce valide du PC, le choix reste décoché. La réactivation rétablit le menu sans sélectionner Local. Les 416 sélections de la grille d’essai et les 15 suites JavaScript passent. `mobile_config_app_test.js` vérifie aussi qu’une session Live simulée reste active. Les tests Python ciblés passent.

**Vérification distincte par Codex le 22 décembre 2026.** La compilation de Jade 2.6.1 (code 23) et les 11 contrôles Java passent. Une exécution hors ligne de la classe `JadeSession` compilée, avec préférences, réseau, horloge et affichage simulés, confirme le retour à une composition dépareillée, le refus d'une ancienne offre, le maintien du choix après recréation de la session et la neutralisation d'une texture arrivée après désactivation. La réactivation seule ne change pas la tenue. Aucun essai physique n’est déduit de ces contrôles.

**REC-071 reste à valider sur le téléphone.** Choisir Local, désactiver son interrupteur, vérifier la reprise de la tenue précédente, consulter les trois listes du Dressing puis rouvrir Jade. Réactiver l’option et vérifier que Local redevient disponible sans changer de tenue.
