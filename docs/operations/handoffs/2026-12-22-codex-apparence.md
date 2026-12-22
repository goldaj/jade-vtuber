# Jade 2.7.0 · Choisir et regarder les vêtements du r21

## Échanges accessibles

Suite de [l’option locale en 2.6.1](2026-12-22-codex-option-locale.md). Extraits et résumés du fil disponible pendant le travail du 22 décembre 2026. Les heures individuelles des messages ne sont pas connues. Les images, le contenu de la fiche du dessin personnel, les identifiants, les conversations de test et les journaux techniques ne sont pas reproduits.

**Utilisateur**

> on va renommer Activer la tenue locale, par Local

Le propriétaire signale aussi que Jade ne comprend pas ce que montre sa variante active et dit ne pas avoir accès aux visuels. Il demande une description explicite, propre au dessin réel. Il évoque une légère inertie du buste au toucher, lors d’une secousse et pendant les mouvements spontanés.

**Assistant**

Je demande si le propriétaire veut intervenir lui-même sur le modèle. Je conserve le dessin original et vérifie le passage des rendus jusqu’au client du modèle.

**Utilisateur**

> Tu peux t’en charger aussi, sur toutes les tenues du r21

> De plus je veux que Jade puisse modifier ses sous-vêtements quand je lui demande dans l'application

> je veux aussi qu'elle soit un peu plus timide et réceptive (sans en faire trop) lorsqu'elle est en sous-vêtements ou en

> ou en tenue locale

**Assistant**

Je distingue les pièces réellement affichées, celles que le propriétaire suggère et une demande de changement. Je commence par la parure, complète ou dépareillée.

**Utilisateur**

> elle doit aussi pouvoir modifier ses vetements en langage naturel, commev dans le dressing, mais à l'oral

**Assistant**

J’étends la commande aux pièces du Dressing et aux combinaisons. La discussion et la sélection manuelle restent disponibles. La dynamique commune utilise le maillage du r21 dans les deux lecteurs mobiles.

## Reprise depuis develop

Point de départ `f231b85`. Android 2.7.0, code 24. Suivi DEV-044, ART-017 et REC-071. Le [guide d’utilisation](../../handbook/USER_GUIDE.md#choisir-une-tenue) présente les commandes et le [guide technique](../../handbook/TECHNICAL.md#choix-à-la-voix-et-par-écrit) décrit le contrat.

### Lecture du dessin

- Dans la séquence examinée avant correction, 2 appels `body_state` sur 17 employaient `target=dressing`. Les autres utilisaient une cible vide ou `wardrobe`. Ces deux formes ne demandaient pas d’image et le schéma général invitait à laisser les arguments vides. Les relevés d’appel ne permettent pas de reconstituer ce qu’un modèle a réellement perçu.
- Désormais les trois formes et `body_state.wardrobe` joignent les mêmes rendus réels. `target=state` permet une lecture technique en texte. Si le dessin ou l’affichage manque, Jade distingue consultation du catalogue, dernier affichage et sélection inconnue. Les images sont jointes à la réponse d’outil comme le permet [Responses](https://developers.openai.com/api/docs/guides/function-calling/). En Live, le client délégué analyse les rendus et répond à la voix.
- La fiche rattachée à l’original est relue pour la tenue courante et pour l’essai séparément. La description d’un ensemble entier ne remplace jamais celle d’une seule pièce. En cas de changement du dessin, inscrire sa fiche et [reconstituer les vues](2026-12-21-codex-dressing-pieces.md#préparer-les-rendus-sur-le-pc). Le fichier source et l’inscription sont inchangés. Le ton plus réservé reste contextuel. Les vêtements proposés ne modifient pas ce ton.

### Changement et inertie

- `wardrobe_set` ne lit aucun mot-clé dans la phrase. Le LLM choisit les articles et le client applique une sélection complète sur la scène 2D. La coiffure garde son action dédiée. Le mode Live réutilise la même délégation que le texte et la voix classique. Le changement de libellé de **Local** conserve les préférences existantes.
- Une réponse perdue peut être redemandée. Chaque écran ne traite qu’une fois le même identifiant. Le changement demandé ne devient une observation que lorsque le lecteur en signale le résultat. Une sélection manuelle différente annule la demande en attente. Un ancien client sans `canDress` doit être mis à jour.
- Le [guide de physique Cubism](https://docs.live2d.com/en/cubism-editor-manual/physics-operation/) distingue le mouvement d’entrée, le retard et la convergence. Le r21 v58 fournit les angles, l’inclinaison et la respiration, sans axe secondaire dédié au buste. Les deux lecteurs appliquent une réponse amortie au maillage vivant après les raccords du vêtement. La robe verte reste la référence de volume. L’export du modèle, la 3D et les fichiers de dessin conservent leur état antérieur.

## Vérification par Codex

- Le contrôle d’intégrité des 100 fichiers d’origine et d’inscription passe. Le profil de l’illustration active a été mis à jour séparément sur le PC. Aucune variante personnelle n’entre dans Git ou l’APK.
- Réexport de 6 400 combinaisons avec 101 passes. Sur les 14 poses comparées au rendu direct, l’écart moyen maximal par canal est de 0,029 sur 255. Un essai avec le vrai SDK et un transport HTTP simulé vérifie 11 JPEG décodables en sept consultations, dont la vue portée, un essai, le catalogue, Local, un mélange et une lecture sans image. Aucun appel facturé.
- WebGL sur Chromium, 416 sélections, deux coupes, 48 panneaux exclusifs, cinq demandes de changement et retrait de la matière temporaire. Sur les cinq tenues soumises à deux déplacements opposés, le plus grand déplacement observé est de 14,4 unités du dessin. Les points d’ancrage testés sont fixes et les triangles contrôlés conservent leur orientation.
- Compilation du client Android et 11 contrôles Java, y compris les gestes à plusieurs fréquences, la reprise au repos et les réglages de composition. Les tests de délégation simulent le choix du modèle et la parole, sur mobile et Discord. Le test d’une commande groupée a mis en évidence une limite de 40 caractères, maintenant portée à 320 pour cette action. Un premier contrôle de l’icône Android 512 a dépassé son délai pendant une exécution chargée. Sa reprise isolée passe.
- Sur un émulateur Android 13 temporaire, six compositions successives ont été contrôlées dans un client de test sans serveur. Parmi les cinq changements, le pull, la culotte, les bottines et les deux bijoux, puis le retrait du gilet et de la broche. Les sommets bougent sur les quatre hauts publics. L’installation de la sonde a échoué au premier démarrage et réussi au second. Cet essai ne mesure pas le ressenti sur téléphone.
- Dernière passe ciblée sur le PC, 69 tests Python et 53 sous-tests, 15 tests JavaScript, 500 fichiers au contrôle préalable et 101 références d’assets valides.

## Reste à observer

REC-071 reste **À valider** sur le téléphone. Demander à Jade ce qu’elle porte, lui proposer un article avec le cœur, puis demander de le mettre de vive voix pendant le même Live. Essayer aussi le haut et le bas séparément, vérifier la réaction après un choix manuel, comparer le mouvement au repos, au doigt et à la secousse sous plusieurs matières. Vérifier le ton en situation. Les essais hors ligne ne mesurent ni la formulation réelle du modèle hébergé ni la sensation sur le téléphone.

Pour revenir à la version précédente, rétablir ensemble code et lecteurs, reconstruire la galerie correspondant au `dressing.js` restauré et publier la correction avec un numéro Android supérieur. Conserver la variante et son inscription.
