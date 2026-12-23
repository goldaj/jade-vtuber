# Jade 3D dans le salon AR du Redmi Note 13

**Le point de placement est fixé dans la pièce.** Le premier placement oriente Jade vers le téléphone, puis les coordonnées de ses pieds et son orientation restent constantes. Un toucher ou **Replacer au centre** déplace volontairement ce point. Quand on marche, le salon estime la position de la caméra dans les trois axes. La vue de dos, le profil et l’agrandissement à l’approche résultent de cette perspective. [Incident de suivi et résultats du 16 décembre](../operations/handoffs/2026-12-16-codex-jade-presence-ar.md)

## Regard et lumière dans la pièce

[La réponse à la pièce](../../jade-modeling/3d/viewer/ar-lite-room.js) compare les positions du téléphone et des pieds au cap de placement. La rotation de l’écran seule ne fait pas tourner Jade. Les yeux réagissent les premiers, puis la tête accompagne la parole dans une limite de 9° de côté et 5° en hauteur. Les mouvements choisis et les expressions gardent la priorité. L’attention diminue entre 48° et 78°, à très courte distance et au-delà de quatre mètres. Dans son dos ou en suivi perdu, Jade relâche le regard. Le bassin et les pieds gardent le cap.

La [mesure sur la miniature](../../src/jade_runtime/mobile_web/ar-lite-core.js) échantillonne une grille de 12 × 9 points dans l’image de suivi déjà disponible. Elle estime la luminosité et une dominante chaude ou froide, sans envoi ni prise supplémentaire. Les couleurs peintes du GLB sont modulées dans une plage limitée, avec un lissage sur environ une seconde. L’éclairage reste stable en suivi perdu. Le plan d’ombre existant porte deux contacts sous les semelles et une pénombre commune. Ce rendu ne mesure ni la direction du soleil ni la profondeur des objets. Le mobilier ne cache donc pas Jade.

## Du capteur aux pieds de Jade

1. **Image et orientation.** [Le salon](../../src/jade_runtime/mobile_web/ar-lite.js) traite une seule exposition à la fois, au moins 50 ms entre deux acquisitions. La plus grande dimension mesure 160 pixels pour le suivi et 640 pour l’aperçu. [Le calcul des axes](../../src/jade_runtime/mobile_web/ar-lite-core.js) interpole les orientations proches en tenant compte de la rotation d’écran. L’heure de capture, lorsqu’elle existe, prime. Si le navigateur donne seulement l’heure de présentation, le calcul compare des attitudes mesurées pendant les 100 ms précédentes aux déplacements des mêmes détails. Le dessin et le toucher réutilisent l’attitude retenue et le recadrage de cette image. [Événements W3C](https://www.w3.org/TR/orientation-event/) · [Horodatage vidéo](https://developer.mozilla.org/en-US/docs/Web/API/HTMLVideoElement/requestVideoFrameCallback)
2. **Translation.** [Le worker](../../src/jade_runtime/mobile_web/ar-lite-worker.js) cherche des détails répartis sur l’image à plusieurs résolutions, compense la rotation puis ajuste une translation commune. La hauteur de l’objectif réglée au placement donne une échelle initiale au sol. Après un déplacement, la parallaxe permet d’estimer la distance de repères du décor. Ils prennent le relais quand le téléphone se redresse. Le suivi garde au plus 24 vues de référence, dont celle du placement. Les motifs ambigus et les correspondances concentrées sur une ligne sont rejetés. Une prédiction facilite la recherche des détails, seule une mesure visuelle peut faire avancer la caméra. [Principes du suivi à plusieurs résolutions](https://docs.opencv.org/4.x/d4/dee/tutorial_optical_flow.html)
3. **Échelle.** Les mesures d’[accélération linéaire](https://developer.mozilla.org/en-US/docs/Web/API/DeviceMotionEvent/acceleration) sont facultatives. Si le navigateur fournit seulement [la mesure avec gravité](https://developer.mozilla.org/en-US/docs/Web/API/DeviceMotionEvent/accelerationIncludingGravity), le salon retire la gravité dans le repère vertical. Le worker compare les variations de vitesse optique et inertielle sur une fenêtre courte. Des observations concordantes peuvent corriger une surestimation de distance sur une table. Une caméra immobile ne reçoit aucune avance par intégration de l’accélération.
4. **Perte momentanée.** Le salon peut garder une paire image et pose jusqu’à 200 ms quand l’orientation arrive en premier. Si l’image arrive en premier, une attitude ultérieure doit mieux expliquer le déplacement des mêmes repères avant de corriger la pose. Quand le suivi manque de preuves, la vidéo reprend en direct, la translation conserve sa dernière mesure et la rotation reste active. Le bandeau indique le suivi limité. La reprise cherche d’abord des vues connues. Le verrouillage ou la fermeture libère la caméra, le worker, les capteurs et la carte locale. Le placement suivant exige un toucher.

Le champ de vision estimé à 70° sur le grand axe, le réglage de hauteur et la visibilité du sol limitent la précision absolue. Un sol uniforme, une occultation prolongée ou un mouvement important pendant la perte de vue peuvent nécessiter un replacement. Le téléphone n’envoie ni pixels, ni trajectoire, ni historique de capteurs au serveur. [Recette logicielle et essai Redmi](../../jade-modeling/3d/qa/RECETTE.md)

L'avatar 2D et le lecteur 3D partagent le choix de l'intention, la variante A/B, les étapes de la réplique et l'ouverture de bouche fournie par le lecteur audio. Le squelette et les formes animées sont enfants de l'ancre. Les mouvements du personnage restent locaux. Le serveur livre le module WebGL et le fichier publié à la demande. Le service worker vérifie le SHA-256 avant la mise en cache du GLB. Les images du salon physique restent en mémoire sur le téléphone. [Atelier](../../jade-modeling/3d/README.md) · [Rendu Three.js WebGL 2](https://threejs.org/docs/pages/WebGLRenderer.html)

Les sections qui suivent retracent le cadrage initial du 10 décembre.

# Addendum propriétaire — 10 décembre 2026 (périmètre du premier POC)

Hauteur Jade : **1,30 m provisoire**, à confirmer après POC. Référence AR Pet la plus récente consultée : [V5, d0b4504](https://github.com/goldaj/arpet/commit/d0b45048e45000ba3639a6b27ac4e53c35e916ff). Premier POC **fixe uniquement, gabarit statique** ; aucune création du modèle artistique, rig, expression ou animation 3D dans ce lot. Réalisation de l'extension du salon mobile existant autorisée sur la seule branche dédiée. Les US de parité du véritable modèle restent futures ; ne pas assimiler le test statique à leur livraison. Pas de mode libre ni de nouvelle application. Voir [passation de réalisation](../operations/handoffs/2026-12-10-chatgpt-jade-3d-ar-lite-poc.md).

# Jade 3D — AR Lite (cadrage du 10 décembre 2026)

**État : conception uniquement, non implémenté, non recetté.** Demande propriétaire : préparer une branche, une documentation et des US pour un modèle 3D qui reproduit exactement les mouvements et rotations du modèle 2D actuel ; réutiliser le système Lite d'AR Pet pour voir Jade dans le monde réel. Un bouton AR active/désactive la caméra à la place de la chambre. Pas d'ARCore pour ce lot. Ce document n'autorise pas de développement, de fusion ou de déploiement.

## 1. Parcours produit

- AR OFF (état initial proposé) : expérience PWA existante, Live2D r21 et chambre/décor déjà sélectionné. Les sélecteurs existants et le modèle 2D restent intacts.
- AR ON, depuis l'Accueil et en plein écran : ouvrir la caméra arrière avec consentement, charger le modèle 3D, initialiser un repère local Lite et placer Jade debout devant l'utilisateur. En cas d'échec, rester/revenir à la scène 2D avec un message explicite. Pas d'ouverture caméra au démarrage sans geste.
- AR OFF : arrêter les pistes caméra et le suivi, libérer les ressources 3D, rendre la scène 2D précédente (pièce, cadrage, préférences). Conserver le même dialogue, le même tour de parole, la même session vocale et les mêmes choix de voix/intention ; aucune reconnexion Live déclenchée par le seul changement de rendu.
- La 3D ne remplace pas le 2D hors AR dans le premier lot (hypothèse de conception, non-extension du besoin). Les contrôles existants restent accessibles ; aucun nouveau menu de personnalisation imposé.
- Placement initial stable, pas de promenade, poursuite, locomotion AR Pet, saut, cheminement, collision ou geste corporel inédit. La seule translation de mise en place / repositionnement est une action d'interface distincte des animations. Taille physique et distance initiale à arbitrer ; pas de taille/distance d'animal reprise automatiquement.

Les sources datées ci-dessous décrivent le cadrage initial du 10 décembre. Pour contrôler le transfert du rig courant, utiliser [l’inventaire v60 et sa procédure de vérification](../../jade-modeling/3d/README.md#vérifier-une-nouvelle-version-mobile).

## 2. Baseline de parité : sources réelles, pas les anciens résumés

Base Jade : [develop 53b0fac](https://github.com/goldaj/jade-vtuber/commit/53b0facc1a0f3702b8e9cfef46f455cc0d5497d2), r21 mobile ; certains passages historiques de BRANCH_STATE/AGENTS mentionnent encore 9 intentions/18 motions. Le lecteur et le manifeste de cette base en exposent **10 × 2 = 20** plus Idle. Le r20 n'est pas une cible de maintenance.

Sources épinglées :
- [avatar.js](https://github.com/goldaj/jade-vtuber/blob/53b0facc1a0f3702b8e9cfef46f455cc0d5497d2/src/jade_runtime/mobile_web/avatar.js) : mapping, variantes, composition, timings, clignement, articulation, secousses, cycle de vie.
- [r21-face-details.js](https://github.com/goldaj/jade-vtuber/blob/53b0facc1a0f3702b8e9cfef46f455cc0d5497d2/src/jade_runtime/mobile_web/r21-face-details.js) : corrections spécifiques du visage.
- [Manifeste r21](https://github.com/goldaj/jade-vtuber/blob/53b0facc1a0f3702b8e9cfef46f455cc0d5497d2/jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json) : liste des clips et références des ressources (moc/texture v50.1).
- [CONDUITE_20_VARIANTES](../../jade-modeling/CONDUITE_20_VARIANTES.md) : direction de jeu et poses retenues ; preuves locales du 2 décembre, recette physique distincte.
- [Contrat d'incarnation](../architecture/INCARNATION_PORTABLE.md) : BodyCommand/BodyBackend, intent/reset uniquement pour le r21 ; les capacités indépendantes ne sont pas activées par la migration.
- [État de develop](../handbook/BRANCH_STATE.md) : PWA, coiffures, interactions, voix, décors.

| Intention runtime | Groupe r21 | Variante A (index 0) | Variante B (index 1) |
| --- | --- | --- | --- |
| neutral | Neutral | indication | virgule |
| playful | Playful | clin | air_de_rien |
| excited | Excited | bonne_nouvelle | impatience |
| curious | Curious | relais | question |
| tender | Tender | etreinte | mot_offert |
| reassuring | Reassuring | acquiescement | presence |
| serious | Serious | point_precis | pese_ses_mots |
| sad | Sad | ourlet | larme_retenue |
| angry | Angry | indignation | refus |
| surprised | Surprised | A | B |

Aucune nouvelle intention dans ce lot. Idle = Jade_r21_idle.motion3.json. Le manifeste fait foi pour les chemins complets. La fidélité porte sur le mouvement observable, pas sur la réutilisation directe d'un maillage Cubism 2D.

### Matrice de correspondance à réaliser (aucune ligne validée en 3D)

| Domaine | Contrat de parité |
| --- | --- |
| Tête | ParamAngleX/Y/Z : tourner horizontalement, verticalement, incliner, combiner les axes et accents relatifs à la pose courante ; mêmes plages effectivement atteignables et même sens anatomique, sans nouveau contrôle de rotation 360° du corps. |
| Corps | ParamBodyAngleX/Z, ParamJadeIdleLean, ParamJadeLegRelaxL/R, ParamJadeWeightShift : mêmes appuis, inclinaisons, relaxation des jambes et déplacements relatifs du buste ; jamais de déplacement de l'ancre monde par un paramètre d'expression. |
| Regard | ParamEyeBallX/Y : amplitude, timing, côté, retour et composition avec tête ; reproduire les deux trois-quarts du r21. |
| Visage | Paupières G/D indépendantes, clignement réel, clin d'œil, sourcils (hauteur/angle), commissures et forme de bouche ; corrections spécifiques du visage : larmes, iris de Surprise (~0,63 du diamètre de référence), lèvres de Surprise A/B sur parole faible/forte. |
| Voix | ParamMouthOpenY piloté par le signal existant ; ParamMouthForm par l'intention. Classique et Live natif/délégué. Ne pas synthétiser de deuxième voix ni lancer un second flux. |
| Physique / idle | ParamBreath, oreilles (respiration retardée, ParamJadeEarFollowL/R, ParamJadeEarTwitchL/R et pistes de maintien/repli), cheveux et mouvements secondaires effectivement présents. Pas de physique supplémentaire au-delà de la parité. |
| 20 motions | Même choix A/B par réponse, même accent et tenue à travers pauses ; mêmes détails Curieuse A (oreille gauche pendant la tenue puis relais à la sortie), Colère A/B (silhouette conservée), Surprise A/B (iris, oreilles et lèvres), Triste B (larme). |
| Timing | Récupérer toutes les courbes/clips et constantes au SHA de base ; FACE_FADE_IN_MS=140, FACE_FADE_OUT_MS=220, FACE_AFTER_AUDIO_MS=600, FACE_TEXT_MS=1500 ; reproduire leur sémantique et les cas d'interruption, sans confondre durée du clip et tenue pendant l'audio. |
| Interactions | Reproduire les réactions aux secousses si activées (SHAKE_DURATION=1.05s, angles et rebond visuel dans leur couche locale). Le pincement/saisie/recentrage sont des contrôles de présentation déjà présents, à transposer en actions de cadrage/placement sans confondre zoom d'écran, pose caméra et ancre physique ; choix UX précis à qualifier. |
| Apparence | Même identité r21, proportions, silhouette, yeux, oreilles, cheveux et tenue ; Classic/Carré long fleuri à inventorier et maintenir visuellement. Les surfaces cachées par la 2D (dos, volumes, dessous) nécessitent une proposition artistique conforme aux références ; pas de nouveau design approuvé implicitement. |

Avant tout travail : générer l'inventaire versionné des canaux effectivement animés (y compris les paramètres de rig, expressions, Idle, physique, courbes JS et corrections après maillage), leurs plages, repères, unités, valeurs de repos, règles de priorité, variantes et conditions ; relever les plages min/max **depuis le rig** et échantillonner le rendu à la base épinglée. Les IDs Cubism sont des entrées de référence et non des degrés 3D. Aucune valeur d'angle absolue inventée. Définir une correspondance rig 3D (squelette, blendshapes, canaux secondaires) pour **chaque** comportement, même discret. Si le r21 évolue avant réalisation, comparer les SHA, actualiser la matrice et les tests avant de modifier la 3D. L'inventaire exhaustif du binaire Cubism et les mesures de rendu restent des tâches de réalisation, non déclarées faites.

## 3. Architecture proposée : réemploi AR Pet sans duplication des capacités

Référence AR Pet : [fix/ar-lite-v4-local-anchor, commit 7011404](https://github.com/goldaj/arpet/commit/701140442a5c62ae41b41ea7844d183491410cbe), [README](https://github.com/goldaj/arpet/blob/701140442a5c62ae41b41ea7844d183491410cbe/README.md), [AR_LITE](https://github.com/goldaj/arpet/blob/701140442a5c62ae41b41ea7844d183491410cbe/docs/AR_LITE.md). V4.2 expérimental, test physique restant ; vérifier la dernière correction stable et les droits des sources avant reprise. AR Pet est Android natif Java/OpenGL ES ; Jade est une PWA privée via Tailscale. Ne pas supposer que le code Java tourne tel quel dans le navigateur.

Réemployer le **même système de suivi** et les mêmes contrats/tests portables (module commun si faisable, sinon portage documenté et tests de conformité). Qualifier les options PWA WebGL/capteurs/caméra versus hôte Android minimal ; privilégier l'intégration sans perte des fonctions existantes et sans nouvelle application indépendante. Le choix du moteur/format 3D (glTF/GLB/VRM par exemple) et de la couche native/web est ouvert. Aucun achat ni dépendance ARCore, aucun basculement automatique vers ARCore. Ne pas importer le contrôleur d'animal, sa taille, ses distances ou son GPS.

```text
Dialogue / GPT-Live / TTS existants
       | intention, variante, temps, enveloppe audio, préférences
       v
État corporel partagé / BodyCommand existant (intent, reset)
       |----------------------|
       v                      v
Renderer r21 Live2D       Renderer 3D (un seul rendu principal actif)
Décor chambre             Rig + visage + physique
                              |
                     Composition de la scène AR
                              ^
     caméra arrière + capteurs -> pose caméra Lite -> projection
     ancre Jade stable ---------> transformation monde
```

- Pose caméra horodatée (orientation capteurs, estimation de translation, correction locale et hauteur) séparée de la transformation monde de Jade (position, orientation de placement) et des animations locales du rig. Un mouvement d'appareil modifie uniquement le point de vue, pas le déplacement de Jade. La rotation anatomique de la tête/buste est indépendante de la rotation caméra ; on peut observer Jade sous différents angles sans lui commander une rotation nouvelle.
- V4.1 : MotionEvidence, HardwareStepGate, StepOdometer horodaté, VisualMotionGate. V4.2 : LocalGroundAnchor/AnchorTrack (référence texturée du sol supposé, appariement robuste, échelle/hauteur), AnchoredPose (pose recalée plutôt que somme des écarts), renouvellement de référence contrôlé, traitement borné. Porter/partager les protections contre fausses translations et les diagnostics d'ancre fixe/pose caméra ; pas de promesse de SLAM/6DoF exact, profondeur ni occlusion réelle.
- Reprendre les améliorations ultérieures du suivi en fonction de leur recette, surtout la dérive lors de microtranslations et mouvements verticaux. Fixe par défaut : ancre monde immobile ; le fait de tourner, lever ou baisser le téléphone ne doit pas faire avancer Jade. Ne jamais geler l'image caméra pour simuler un ancrage correct. Recalage explicite en cas de perte durable. Sur sol non texturé ou pose incertaine, signaler perte de suivi, suspendre correction risquée/masquer proprement ou proposer Replacer ; pas de téléportation silencieuse.
- Un seul état sémantique de réponse : conserver variante, temps, phase, amplitude audio et préférence d'expressions. Le renderer 3D consomme le même signal et reprend l'état courant à la bascule. N'ajouter aucune capacité LLM indépendante, aucun nouveau fournisseur voix ou réinterprétation du dialogue ; réutiliser les contrats d'incarnation s'ils sont raccordés dans la base. Préserver la distinction « commande acceptée »/« rendu démarré »/« non confirmé ».
- Adapter l'éclairage/ombre de contact seulement pour la lisibilité et présence crédible ; pas de traitement de profondeur avancé, de collision ou de navigation dans ce lot. La taille et la distance seront calibrées avec le propriétaire. La projection réaliste est requise, pas une reconstruction du monde.

## 4. Données, sécurité et cycle de vie

- Acquisition caméra au premier plan et uniquement avec AR ON ; permissions spécifiques caméra/capteurs selon plateforme. Pas d'ajout de GPS ni service d'arrière-plan. Quand AR OFF, écran caché, sortie ou erreur : arrêter pistes caméra, calcul visuel, capteurs dédiés et contexte 3D ; reprise explicite/propre. L'audio existant garde sa propre politique. Aucun redémarrage du microphone ni autorisation implicite.
- Frames traitées localement, pas d'envoi au PC, LLM ou serveur tiers, pas d'enregistrement ni de cache des images/positions. Le flux AR est un fond visuel local : il ne réactive pas DEV-033/034/035 (perception d'images suspendue). Pas de changement d'identité, de secrets, de mémoire, de mission ou de règles de divulgation. Ne pas exposer l'application publiquement ; maintenir Tailscale Serve et Bearer.
- Pas de double boucle 2D/3D à pleine charge ; ressources bornées, diagnostics non sensibles (FPS, cause de perte d'ancre, correspondances, ancre virtuelle/translation estimée distinctes). Mesurer latence, mémoire, chauffe, batterie et stabilité sur le téléphone non ARCore ; seuils à convenir avant recette, aucune performance garantie. Ressources et licences documentées, provenance conservée, aucun asset privé dans le dépôt public AR Pet.

## 5. Recette et limites

Deux références distinctes : (A) parité r21 avec 20 variantes + Idle, (B) ancrage Lite. Tester A avec séquences temporelles déterministes sans API payante et captures de référence de face/deux trois-quarts, rotation tête pendant expression, pause, parole faible/forte, changement d'intention, arrêt et retour idle. Comparer les timings/courbes normalisées et l'aspect avec le r21, pas les coordonnées de maillage entre formats. Tester les mêmes cas en AR, sans position monde modifiée par les expressions. Comparer les deux coiffures et réactions activées/désactivées.
Tester B sur le téléphone du propriétaire dépourvu d'ARCore : caméra refusée/accordée, repos 30–60 s assis, mouvements latéraux et avant/arrière de quelques cm, déplacement vertical et retour, rotation horizontale/verticale, passage devant un meuble, faible texture/lumière, suivi perdu/repris, retour chambre, désactivation/réactivation, interruption et arrière-plan. Journal de diagnostics local, ancre virtuelle stable quand aucune commande de placement, pas de glissement perceptible dans les conditions de suivi fiable (tolérances à définir). Vérifier que le modèle ne suit pas le téléphone et ne traverse pas artificiellement un obstacle du fait de la dérive ; **pas d'occlusion ni de collision physique garanties** sans profondeur. Comparer AR Pet et Jade à scénario équivalent. L'application doit rester fonctionnelle sans caméra et sans ARCore.
Aucune preuve physique pour Jade 3D ; la V4.2 d'AR Pet n'est pas validée sur matériel par cette étude. La parité n'est acquise qu'après réalisation complète, tests, validation distincte Codex ou propriétaire, intégration autorisée et traçabilité selon la [DoD](../backlog/DEFINITION_OF_DONE.md).

## 6. Suite / hors périmètre

[US de la branche](../backlog/JADE_3D_AR_LITE_US.md). Les US restent un lot préparatoire dédié, non engagées dans le backlog opérationnel de develop. Avant réalisation, réconcilier avec DEV/ART/REC existants sans doublons, définir la priorité avec le propriétaire, vérifier la base et la version AR Pet. ARCore, Depth, persistance spatiale, navigation autonome, marche/course, saisie d'objets, commandes corporelles LLM nouvelles, avatar 3D hors AR, lunettes AR et multijoueur : hors lot. Ne pas confondre la capacité de regarder un modèle 3D sous un autre angle avec une nouvelle animation de Jade.

## Gestes volontaires de Jade

Le modèle de langage choisit le geste depuis la conversation. Une demande sur Discord peut ainsi agir sur la Jade visible sur le téléphone. Elle ne s'appuie sur aucun mot déclencheur. La réponse de l'outil indique une demande. Seul un retour de rendu permet ensuite de parler d'un geste joué.

| Action de `body_motion` | Valeurs | r21 | AR |
|---|---|---|---|
| `gaze` | `left`, `right`, `center` | Yeux | Orientation de la tête |
| `gesture` | `nod`, `shake_head` | Inclinaison et rotation | Rotation relative de la tête |
| `posture` | `rest` | Épaules et suivi des bras | Torse |

Une nouvelle demande du même type remplace la précédente. Les autres évoluent en même temps. Le calcul du visage garde la main sur les lèvres. En 3D chaque pose s’applique à la pose de base de l’image, pour éviter de cumuler les rotations.

Les commandes et retours empruntent la synchronisation de présentation existante. Un écran visible renouvelle sa présence pendant six secondes. Il réclame chaque commande une seule fois, puis confirme ou interrompt. Huit secondes après la demande, l’absence de retour vaut résultat inconnu. `body_state` expose les capacités courantes et les résultats des 90 dernières secondes.

Références étudiées avant la modification de r21, [intégration de Cubism Web](https://docs.live2d.com/en/cubism-sdk-manual/use-framework-web/), [ordre de calcul des paramètres](https://docs.live2d.com/en/cubism-sdk-manual/model-param-updater/) et [synchronisation labiale](https://docs.live2d.com/en/cubism-sdk-manual/lipsync/).

## Charge pendant le chargement et l’affichage

L’inventaire des fichiers du r21 intégré est recalculé au catalogue et à la demande du manifeste. Pendant 90 secondes au plus, les téléchargements suivants réutilisent cet inventaire si le manifeste est identique. Chaque fichier demandé est à nouveau validé, y compris son chemin et son empreinte lorsqu’il porte une URL par contenu. Le modèle personnalisé conserve ses contrôles complets. Aucun cache de textures décompressées sur le serveur.

| Affichage | Ordinaire | Appareil limité |
|---|---|---|
| 2D au repos | 30 images/s maximum | 20 images/s maximum |
| 2D pendant parole, intention ou geste | 60 images/s maximum | 30 images/s maximum |
| 3D pendant la capture | 60 images/s maximum, 960 px | 30 images/s maximum, 720 px |

Le mode allégé s’applique si le navigateur signale quatre processeurs logiques ou moins, au plus 4 Gio de mémoire ou l’économie de données. Le toucher de placement AR donne lieu à un rendu dès l’image suivante. La cadence des capteurs et le temps de l’audio restent indépendants de ces plafonds. Une limite ne garantit pas la fluidité sur un appareil précis.

## Temps libre de Jade

La première visite confirmée démarre une horloge dans la pièce. Après 75 secondes de calme, une petite indication animée accompagne sa pose sur le r21. Le retour dans la pièce retrouve l’objet au bon endroit dans son cycle.

| Pièce | Occupation simulée | Progression | Indices visuels |
|---|---|---|---|
| Chambre | Lecture | Une page toutes les 90 secondes, pause de deux minutes toutes les huit pages | Le regard suit les lignes, une page se tourne |
| Salon | Croquis | Un croquis toutes les quatre minutes, pause de deux minutes et demie tous les trois croquis | Inclinaison de la tête, tracé du crayon |
| Cuisine | Thé vert | Trois minutes de thé puis sept de repos | Tête qui se relève, vapeur |
| Toutes | Pause | Selon la cadence de la pièce | Regard détendu et étoile |

Les durées sont des choix de conception modifiables dans `home_life.py`. Le temps avance dans la dernière pièce confirmée uniquement. La progression se recalcule à la consultation, y compris après un arrêt du PC. Les compteurs et l’heure de reprise sont sur le PC, dans la base de mémoire si elle est activée. La seule simulation suffit pour cette étape. Aucun vrai livre n’est lu et le carnet ne contient pas de dessin produit par le modèle.

Un toucher, une saisie, le micro actif pendant la parole, la voix de Jade ou un geste volontaire écartent la pose. Une entrée classique acceptée ou un fragment de conversation Live suspend aussi l’activité côté serveur. Les synchronisations de présentation ne signalent aucune occupation dans les 75 secondes suivantes. Changer de pièce fige l’objet précédent. Un ordre non confirmé ne le déplace pas. Le mode AR et les écrans masqués n’affichent pas l’indication. Le rendu se coupe si la synchronisation se perd.

Jade peut consulter `body_state.home` depuis une conversation. Les mentions « simulée », « en cours » et « interrompue » distinguent l’état du monde de ce qu’un joueur voit vraiment. Les touches locales sans conversation masquent simplement la vignette pendant cinq secondes. Aucune boucle de génération et aucun nouveau service.
