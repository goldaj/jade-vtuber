# Avancement du modèle artistique · 16 décembre 2026

| Carte | Statut du lot artistique | Prochain critère |
| --- | --- | --- |
| J3D-01 | En cours. Plages et valeurs au repos des 52 canaux du MOC actif relevées, sources et routage des clips/physiques inventoriés. | Mesurer les couches runtime composées dans les vingt variantes sous parole. |
| J3D-03 | [Modèle de travail r21 et relecture](../operations/handoffs/2026-12-16-codex-jade-portrait-ar.md). Le portrait, les trois-quarts, les cheveux de dos, le drapé, les mains et les souliers ont été repris. La [doublure et les coutures](../operations/handoffs/2026-12-16-codex-jade-doublure.md) sont vérifiées dans Blender et le GLB. L’atelier propose une comparaison interactive avec les trois dessins. | Avis du propriétaire sur l’ensemble en rotation et de près dans le salon. Le carré long fleuri reste hors de cette version. |
| J3D-04/05 | Le repos garde 27 paramètres en mouvement et trois appuis au neutre. Les vingt accents, les poses tenues, le clignement et l’articulation ont été contrôlés dans le lecteur commun. Les mèches sur les épaules accompagnent le souffle. | Comparer les répliques réellement composées dans le salon avec le même passage r21 en 2D. |
| J3D-06/08/09 | Le salon lit le GLB, compose la parole, arrête la caméra et les deux écouteurs de capteurs à la fermeture. La reprise du salon attend un toucher pour placer Jade. | Mesurer sur le téléphone le délai des lèvres en conversation réelle, la température et la cadence. |
| J3D-07 | **En recette après signalement du propriétaire.** Le téléphone ne suivait plus les déplacements en profondeur ni le tour de Jade. Le [nouveau suivi de la pièce](../operations/handoffs/2026-12-16-codex-jade-presence-ar.md) est testé dans le navigateur, sur images de synthèse et sur enregistrements publics. | Vérifier les pieds sur une marque au sol pendant une minute, à l’aller, au retour et sur un tour complet du Redmi Note 13. |
| J3D-10 | La [recette logicielle](../../jade-modeling/3d/qa/RECETTE.md#tester-lancrage-du-salon-ar) vérifie la position caméra, la projection des pieds, la taille du vrai modèle à l’approche et la vue de dos. | Recette physique ouverte. Essayer aussi le sol peu texturé, une perte visuelle et le nouveau placement au doigt. |

[Atelier](../../jade-modeling/3d/README.md) · [Troisième passe, profils et contrôle en argile](../../jade-modeling/3d/qa/PASSE_3.md)

# Addendum — premier POC statique, fixe uniquement (10/12/2026)

Décision propriétaire : taille de Jade 130 cm provisoire ; dernière V5 AR Pet en référence, extension du salon mobile existant, aucun modèle artistique ni animation pour le POC. Ce lot est autorisé sur la branche dédiée, pas sur develop/main. Les US initiales sont conservées pour la cible ultérieure, sans doublon dans la backlog active.

| Travail POC | Statut | Critères et limites |
| --- | --- | --- |
| J3D-02 · Portage fixe V5 | Implémentation candidate | Projections/repères/ajustement robustes et tests synthétiques ; caméra web non calibrée, conformité native et recette physique à vérifier. |
| J3D-07 · Ancrage fixe et placement | Implémentation candidate | Centre, toucher/replacement, 130 cm, hauteur caméra, masquage en perte ; aucune locomotion ; mesure Redmi à faire. |
| J3D-08 · Bouton AR | Implémentation candidate | Salon existant, AR OFF par défaut, ON/OFF au même endroit, aucun redémarrage volontaire voix/dialogue. |
| J3D-09 · Cycle de vie POC | Implémentation candidate | Caméra locale, worker borné, arrêt OFF/auth/navigation/arrière-plan ; tests physiques et performance ouverts. |
| J3D-10 · Recette POC statique | À faire après vérifications logicielles | Recette réelle distincte de la parité artistique. |
| J3D-01/03/04/05/06 et parité J3D-09/10 | Reportés | Inventaire final du rig, asset Jade, 20 motions, lip-sync 3D et gestes animés après validation POC. |

Statut « implémentation candidate » ne signifie pas Done. [Passation et protocole](../operations/handoffs/2026-12-10-chatgpt-jade-3d-ar-lite-poc.md).

# US — Jade 3D en AR Lite (lot préparatoire)

Date : 10/12/2026. Branche `feat/jade-3d-ar-lite`. [Cadrage technique et matrice de parité](../architecture/JADE_3D_AR_LITE.md). IDs locaux au lot J3D (pas de collision avec DEV/ART/REC). Toutes les cartes sont **À cadrer / non engagées** ; l'ordre ci-dessous est proposé par dépendances, pas une priorité P0/P1 arbitrée. Pas de développement demandé aujourd'hui. Les critères décrivent la cible, pas des résultats acquis.

| ID | Sujet | Dépendances |
| --- | --- | --- |
| J3D-01 | Figer le contrat de parité 2D/3D | — |
| J3D-02 | Qualifier le réemploi AR Lite | — |
| J3D-03 | Créer le modèle 3D fidèle | 01 |
| J3D-04 | Rigger rotations et idle à l'identique | 01, 03 |
| J3D-05 | Reproduire les 20 motions et le visage | 01, 04 |
| J3D-06 | Synchroniser voix et état corporel | 01, 05 |
| J3D-07 | Ancrer Jade dans le monde réel | 02, 03 |
| J3D-08 | Basculer AR ON/OFF dans Jade | 06, 07 |
| J3D-09 | Adapter les interactions et le cycle de vie | 04, 07, 08 |
| J3D-10 | Recetter la parité et l'AR Lite sur téléphone | 01–09 |

## J3D-01 — Inventaire de référence (enabler)
En tant que propriétaire, je veux une matrice exhaustive des mouvements actuels pour que la 3D n'introduise ni perte ni ajout fonctionnel.

**Critères d'acceptation**
- Relever au SHA de base les 10 groupes et leurs A/B (20 clips), Idle, paramètres de rig, courbes JS, corrections visage, physique, rotations X/Y/Z tête et X/Z buste, regard, lèvres, paupières, sourcils, oreilles, appuis, cheveux, réaction aux secousses et commandes de présentation.
- Chaque comportement a une source exacte, une plage/repère/valeur de repos relevés, les règles de composition et un scénario de comparaison reproductible ; aucun angle inventé. Si la baseline change, delta documenté.
- Distinguer comportement réellement codé, animation/contrôle déjà exposé et capacités futures. Utiliser r21 seul, pas r20. Les tests de parité échouent lorsqu'un comportement de référence n'a pas de mapping. Faire constater la baseline et ses limites avant production artistique.

## J3D-02 — Réemploi du moteur AR Lite (spike)
En tant que propriétaire, je veux le même système de suivi qu'AR Pet sur mon téléphone non compatible ARCore, sans maintenir deux logiques divergentes.

**Critères d'acceptation**
- Évaluer le dernier code Lite, à partir de la V4.2 épinglée, et ses corrections d'ancrage ultérieures ; inventorier sources, licences, contrats de pose et tests ; reproduire les tests synthétiques du suivi.
- Proposer un module commun ou un portage équivalent vérifié, compatible avec la PWA actuelle ou un hôte Android minimal. Documenter les écarts et raisons, choisir moteur/format après preuve de faisabilité. Aucun code Java présumé exécutable dans la PWA.
- Caméra, capteurs, estimation de translation/hauteur et recalage local disponibles sans installer ARCore. Pas de dépendance GPS, réseau public ou logique de promenade/obstacle d'animal. Consigner ce qui reste impossible en Lite.

## J3D-03 — Modèle 3D fidèle (production artistique)
En tant que propriétaire, je veux reconnaître Jade dans le monde réel, y compris lorsque je la regarde depuis d'autres angles.

**Critères d'acceptation**
- Géométrie, textures et matériaux 3D cohérents avec les références r21, y compris visage, yeux, oreilles, cheveux, tenue et silhouette. Comparaison face et deux trois-quarts ; autres vues cohérentes sans modification stylistique arbitraire.
- Inventorier et conserver les options visuelles réellement présentes (classique / carré long fleuri). Documenter les faces/volumes non définis en 2D et obtenir un arbitrage artistique sur ces extrapolations ; pas d'acceptation fictive.
- Asset source éditable, export runtime et provenance/licences tracés. Échelle physique configurable à arbitrer, pivot au sol et axes documentés. Aucune animation nouvelle requise.

## J3D-04 — Rig, rotations et idle (production artistique)
En tant que propriétaire, je veux que Jade 3D bouge et tourne comme Jade 2D, sans perdre les nuances du rig.

**Critères d'acceptation**
- Mapper tous les paramètres de rotation et de mouvement réellement inventoriés en J3D-01 sur le squelette/blendshapes du modèle 3D : tête yaw/pitch/roll, buste, regard, inclinaison, appuis, respiration, oreilles, cheveux et autres canaux réellement animés.
- Comparer valeurs min/centre/max et combinaisons aux amplitudes observées en 2D, avec continuité et sans inversion gauche/droite. Même mouvements de repos/physique, sans locomotion ni geste supplémentaire.
- Les accents se composent sur la pose de base ; les rotations de la caméra n'écrasent ni la pose du rig ni l'ancre monde. L'absence de support d'un canal est un échec de parité, pas une réduction de périmètre.

## J3D-05 — Dix intentions et vingt variantes (production artistique + intégration)
En tant que propriétaire, je veux retrouver exactement les expressions A/B actuelles de Jade en AR.

**Critères d'acceptation**
- Les 20 clips du manifeste r21 sont tous mappés : neutral, playful, excited, curious, tender, reassuring, serious, sad, angry, surprised, index 0/1. Aucun groupe manquant ni intention ajoutée.
- Reproduire courbes/accents/tenues/sorties, clignement et clin d'œil indépendants, regard, sourcils, bouche, mouvements d'oreilles et autres détails. Vérifier notamment Curieuse A (relais à la sortie), Colère A/B (tenue), Triste B (larme), Surprise A/B (iris ~0,63 et lèvres spécifiques sur parole faible/forte).
- Observer chaque A/B de face et aux deux trois-quarts, rotation pendant expression, longue phrase, pause, interruption et transition. Comparer au rendu r21 à temps équivalent avec les tolerances documentées ; pas de clôture à partir de la seule présence des fichiers.

## J3D-06 — Continuité de l'incarnation et lip-sync (DEV)
En tant qu'utilisateur, je veux que Jade parle et réagisse normalement en 3D, sans changement de son fonctionnement.

**Critères d'acceptation**
- Réutiliser le pipeline d'intention et l'arbitre de rendu existants, BodyCommand intent/reset le cas échéant ; une seule variante A/B choisie par réplique, état/horloge partagé, pas de capacités LLM gaze/gesture/posture/movement nouvelles.
- Les deux renderers consomment les mêmes données de parole/intention ; bouche selon signal réel, forme selon intention, pauses, tenue et fade identiques (références 140/220/600/1500 ms selon sémantique r21).
- Tests texte, PTT/classique, Live natif/délégué, parole déjà en cours, silence, interruption, nouvelles intentions. Pas de nouvel appel LLM ni double audio, pas de perte de mémoire, pas de redémarrage de Live pour un changement visuel ; états de livraison/rendu honnêtes.

## J3D-07 — Ancrage AR Lite stable (DEV)
En tant que propriétaire, je veux voir Jade devant moi à un emplacement cohérent, même lorsque je déplace le téléphone.

**Critères d'acceptation**
- Caméra arrière et suivi Lite compatibles sans ARCore. Pose caméra et transformation de Jade séparées ; emplacement monde fixe hors placement/recentrage explicite ; les animations locales ne modifient pas cette ancre. La rotation caméra change le point de vue et non le comportement de Jade.
- Réutiliser le recalage local V4.2 ou sa correction ultérieure validée, repères horodatés et filtrage des fausses translations. Tester immobilité 30–60 s, rotation sur place, microtranslations latérales/avant-arrière, élévation/abaissement et retour, avec diagnostics distincts ancre/pose caméra.
- Aucun rapprochement systématique de Jade lorsque le téléphone bouge. En perte de suivi, comportement dégradé explicite et repositionnement volontaire ; pas de saut ni de correction fictive. Sol initial, hauteur, distance et taille calibrables ; seuils de recette définis avant validation.
- Pas de navigation autonome, occlusion réelle, détection de profondeur ou collision garantie ; ne pas copier les règles de la boule AR Pet.

## J3D-08 — Bouton AR ON/OFF (DEV)
En tant qu'utilisateur, je veux activer/désactiver l'AR dans l'application Jade en un geste, pour passer de sa chambre au monde réel.

**Critères d'acceptation**
- À l'Accueil et en plein écran, un contrôle AR affiche l'état effectif ; en OFF, 2D et décor d'origine ; en ON, caméra arrière + modèle 3D lorsque chargés et suivi disponible. Demander la permission caméra uniquement à l'activation ; afficher chargement/erreur.
- OFF restaure immédiatement la scène et les réglages précédents, arrête la caméra et libère la 3D ; le retour est possible même en cas d'erreur. Pas d'activation automatique au lancement (choix de sécurité proposé).
- Une bascule dans les deux sens au milieu d'une réponse conserve l'état conversationnel, le modèle d'intention, la phase d'animation et la session audio. Le chat, PTT, Live et autres fonctions restent disponibles, sans seconde app à ouvrir ni réauthentification imposée par la bascule.
- Refus caméra, capteur absent, ressource 3D indisponible ou erreur de suivi : le 2D demeure utilisable ; état AR non présenté comme actif si échec.

## J3D-09 — Gestes, ressources et confidentialité (DEV)
En tant qu'utilisateur, je veux retrouver les interactions existantes et garder le contrôle de ma caméra et des ressources du téléphone.

**Critères d'acceptation**
- Tester réaction aux secousses activée/désactivée, mouvement local de même durée et intensité de référence, sans déplacer l'ancre. Qualifier les équivalents de pincement, saisie/placement et Recentrer ; ne pas confondre zoom écran et distance réelle, déplacement volontaire et dérive du suivi.
- AR OFF, arrière-plan ou arrêt : pas de flux caméra, de calcul visuel ou d'acquisition capteur dédiée restant actif. Retour contrôlé et restauration des préférences ; une seule boucle de rendu principale.
- Traitement caméra local ; zéro transfert, stockage ou analyse LLM des images ; pas de perception suspendue réactivée, GPS, serveur public, coût API nouveau ni modification de permissions existantes. Conserver Tailscale et identité privée.
- Profil de performance sur téléphone cible (FPS, chauffe, mémoire, batterie) avec seuils convenus ; échec/absence de mesures visibles, pas d'affirmation de fluidité non testée.

## J3D-10 — Recette de bout en bout (future REC après livraison)
En tant que propriétaire, je veux une preuve que Jade 3D est fidèle et que l'AR Lite fonctionne sur mon appareil avant intégration.

**Critères d'acceptation**
- Exécuter tous les scénarios automatisables et la matrice 20 A/B + Idle, rotations/axes combinés, gestes, expression durant voix/pauses, deux coiffures et bascule en cours de parole. Comparaison side-by-side reproductible, SHA et tolérances consignés.
- Sur téléphone réel non ARCore, reproduire la recette d'AR Pet et Jade en conditions comparables : repos, caméra verticale/horizontale, microtranslations, hauteur, retour à l'origine, perte/reprise de repères, faible texture, refus et révocation, arrière-plan, OFF et repli. Distinguer ancre virtuelle stable, estimation caméra, rendu observé et incertitude physique.
- Pas de régression de la PWA 2D (chambre/décors, accès chat, micro, GPT-Live, mémoire, configuration). Vérifier permissions, ressources, absence de transfert caméra et absence de dépendance ARCore.
- Conserver preuves par scénario, échecs et limites ; si téléphone indisponible, recette manuelle à valider après réalisation, jamais Done sur preuve documentaire seule. DoD officielle, validation Codex OU propriétaire, intégration séparément autorisée. Les tâches ne deviennent pas des cartes actives DEV/REC en doublon.

## Arbitrages non bloquants pour le cadrage
Choix du moteur/format et mécanisme de partage de code avec AR Pet, taille physique/distance de départ, emplacement exact du bouton, équivalence des gestes 2D en AR, tolérances perceptuelles et techniques, référence artistique des volumes invisibles en 2D et priorité opérationnelle. Réconcilier avec le backlog canonique avant engagement. Aucun de ces points n'est traité comme une approbation implicite.
