# Mission : gel de la lecture des images — 29/11/2026

- Agent : ChatGPT, décision explicite du propriétaire.
- Cartes : DEV-033 / DEV-034 / DEV-035 (P2, A), de En cours à **Bloqué** ; ni annulation ni Done, priorités et dépendances inchangées.
- Branche : `feature/identite-continuite-cognitive` ; checkpoint avant gel [`e27c736`](https://github.com/goldaj/jade-vtuber/commit/e27c7369e2fdac9fd64b40ef570dc67705a44d7d), [PR #60](https://github.com/goldaj/jade-vtuber/pull/60). SHA de gel référencé par la PR.
- Périmètre : entrée/perception/analyse d'images par Jade. Ne pas confondre avec son avatar, décors, génération de fichiers ou voix.

## Déjà réalisé, conservé sans modification fonctionnelle supplémentaire

| Élément | État au gel |
| --- | --- |
| Réception | Endpoint mobile privé authentifié, PNG RGB/RGBA non entrelacé, 1 000 000 octets, 4 000 000 pixels max ; validation CRC/dimensions/scanlines et retrait métadonnées. |
| Transport | Opération privée bornée via Runtime, enveloppe média typée, session opaque, métrique image distincte, annulation et refus sans fallback. |
| Fournisseur | Contrat VisionBackend local_only et PrivatePerception, injection explicite ; aucun moteur concret retenu ni essayé. |
| Interface | Sélection PNG, question explicite, affichage de l'observation textuelle, pas de stockage persistant ni de réessai classique. |
| Tests | Tests Python/Node synthétiques existants conservés, sans appel API ni capture réelle. |

Commits de référence : `7f30a89` (PWA), `89bb975` (événements image), `800b020` (isolation du démarrage), `e27c736` (checkpoint avant gel). La CI économique précédente est verte (1147 tests exécutés, 14 ignorés, 0 échec). Qualité visuelle, usage matériel et comportement d'un vrai fournisseur non prouvés.

## Désactivation

Décision propriétaire : DEV-033/034/035 bloquées, perception image suspendue. Verrou code PRIVATE_VISION_ENABLED=False ; composition vision non appelée, refus HTTP 409 perception_paused après authentification et avant lecture du corps (garde aussi dans _perceive), contrôles du compositeur PWA conservés dans un template HTML inerte. Tests du parcours ancien conservés sous activation strictement synthétique ; nouveau test du gel (aucune lecture/validation/appel d'adaptateur ni admission) et test de composition sans construction, conversation ordinaire maintenue. Aucun changement de modèle, d'avatar, de budget ou de canal ; CI à constater. Reprise seulement sur demande propriétaire.

Le booléen se trouve dans `src/jade_runtime/perception.py`. Ce n'est pas une option de l'application, de l'environnement ou un réglage accessible au LLM. Les contrôles `vision-pick` / `vision-file` restent dans le template inerte `vision-controls-paused` de `mobile_web/salon.html` ; le JS déjà codé reste présent mais ne trouve pas ces contrôles dans le DOM actif. Les anciennes requêtes d'un client encore chargé sont refusées côté serveur. Les tests de l'ancien parcours peuvent temporairement patcher le verrou en mémoire dans un processus de test uniquement.

## Condition et ordre de reprise

Ne reprendre qu'après demande explicite du propriétaire. Lire cette fiche et les cartes avant toute modification. À la reprise, réévaluer le fournisseur local, consentement/audience et budget, conserver les tests de refus et l'isolation. Si autorisé, lever le verrou et sortir les contrôles du template ensemble, dans une branche dédiée, avec tests et validation explicite. Ensuite seulement : contexte visuel de session, plusieurs images et leur ordre, réactions texte/voix selon canal, autres formats, recette représentative. Live, vidéo/capture et autres canaux restent à qualifier. Aucun stockage persistant ni transfert externe implicite.

## Suite du chantier actuel

Écarter le lot 9 et toute extension image des travaux d'aujourd'hui. Continuer les autres lots sur PR #60 : incarnation portable non visuelle au sens perception (corps/voix de Jade), contrats techniques non liés à l'analyse d'images, mémoire et missions résiduelles, audit global. DEV-090 reste conditionné à la preuve fournisseur. Ne pas fusionner, déployer ou présenter les cartes suspendues comme validées.
