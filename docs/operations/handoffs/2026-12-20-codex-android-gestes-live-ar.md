# DEV-044 · Les gestes, le Live et la vue 3D de Jade pour Android 2.0.1

Relevé du 20 décembre 2026. Codex, réalisation et vérification. Base `origin/develop` à `26df2dde4ae41813139c18d632346b55c5a9a785`. Travail isolé sur `fix/jade-android-gestes-live-ar` pour intégration dans `develop`. Le commit de cette passation porte le manifeste 2.0.1, code 4. Aucune promotion de `main`.

## Échanges accessibles

Suite de la [migration native](2026-12-20-codex-android-natif.md). Relevé des demandes visibles et synthèse des réponses. Les messages ne portent pas tous une heure exploitable. Les identifiants, les conversations de Jade, les traces techniques brutes et les échanges indisponibles sont exclus.

1. **Utilisateur.** Après essai, le double appui ne bascule plus en plein écran, le micro reste rouge, la secousse semble sans effet. Il demande que Jade le reconnaisse automatiquement sur Android et Discord comme sur le web.
2. **Utilisateur.** « ah et le mode VR avec le modele 3D ne marche pas du tout aussi bien que dans la webview ». Il demande aussi la respiration au repos sur tout le modèle et une amplitude plus visible.
3. **Assistant.** Compare les parcours aux sources web, vérifie la liaison sur le PC et reprend les quatre comportements Android. Compare les déplacements dans la même pièce synthétique. Le mode évoqué est la vue **AR** par caméra arrière disponible sur le téléphone.
4. **Assistant.** Vérifie plusieurs angles sur émulateur, corrige les articulations après la mise à jour des animations et augmente l’amplitude. Écarte les pieds du micro avant le premier placement.
5. **Utilisateur.** Veut comprendre le temps passé et vérifier que le suivi de la WebView, la technologie de Moka et la compatibilité avec son téléphone ont bien guidé la réalisation.
6. **Assistant.** Retrouve la comparaison de la version web avec AR Pet, relit la source Lite de Moka et reprend l’ordre de démarrage de la caméra. Distingue la simulation de l’essai sur Redmi.

## Diagnostic et changements

- **Accueil et plein écran.** Dans `android/jade/src/fr/goldaj/jade`, `SceneTaps` est commun à `NativeScene` et `ArScene`. Deux relâchements rapprochés dans un rayon de 32 dp en 350 ms basculent le plein écran. Le premier toucher de placement attend l’issue du geste. Glissement et pincement annulent cette attente. La cible de recentrage garde son rôle.
- **Voix.** Le client assimilait la présence d’un identifiant de session à une conversation en cours. `NativeLive` et `LiveIndicator` tiennent compte de la phase distante et du son local. Le repos avec écoute ouverte revient au bleu foncé même si la connexion reste disponible. Couper le micro donne le bleu clair.
- **Réaction r21.** `PhoneShake` filtre la gravité et reconnaît deux impulsions opposées. `Avatar` ajoute le mouvement avant la physique et amortit le retour sur 1,05 s. L’écoute du capteur suit le réglage, la visibilité et le mode 2D. Le cadrage enregistré ne bouge pas.
- **Même personne sur les canaux.** Dans la base du PC, la demande antérieure avait expiré avant d’établir la liaison. Après vérification des identités du propriétaire et sauvegarde locale, les deux profils ont été réunis en conservant les souvenirs et les échanges, avec contrôle d’intégrité et des clés étrangères. Les autres comptes restent distincts. `memory_store.py` et `mobile_gateway.py` transmettent à **Config → Comptes associés** le nombre de comptes rattachés au profil. L’installation d’une mise à jour ne recrée aucune identité. Aucun appariement par ressemblance de pseudonyme.
- **Présence.** L’ancienne projection orthographique limitait le changement de point de vue. `CameraFloor`, `SensorSync`, `FloorTrack` et les classes de suivi associent les images réduites de la caméra aux orientations du téléphone. `ArSpace` fixe la position et le cap au toucher. La caméra en perspective tourne autour de Jade. Le zoom conserve ses appuis. Le suivi indique ses limites et peut continuer sur la seule orientation en cas de perte des repères. Les images restent sur le téléphone. `SensorSync` corrige un saut de cap physiquement invraisemblable à inclinaison stable. Pour un recalibrage étalé sur plusieurs images, la correction exige que le gyroscope confirme l’immobilité du téléphone. Un mouvement réel y met fin. Le capteur reste facultatif.
- **Origine du suivi.** La [comparaison avec le mode Lite d’AR Pet](2026-12-16-codex-jade-presence-ar.md) et la [séparation de l’animation et de la pose](2026-12-15-codex-jade-respiration-ar.md) guident ce portage des fichiers `ar-lite*.js` en Java. Relecture d’AR Pet à `25c1d49` pour la caméra, l’orientation et le calage au sol. Comme chez Moka, le moteur prépare la surface de rendu avant l’ouverture de la caméra. Jade attend la première texture 3D pour éviter la concurrence entre la compilation des shaders et les tampons caméra. Ni ARCore, ni cartographie d’appartement, ni connexion à AR Pet ne sont requis.
- **Vie du modèle.** `ArRenderer` et `ArFace` conservent les courbes du GLB, les mimiques et l’articulation. `ArBreath` prolonge les sept inspirations de la boucle de 36 secondes. Le dos se soulève de 10 mm au plus. Les bras suivent puis les poignets et le tissu, décalés de 100 et 230 ms. La racine et les pieds ne reçoivent aucun déplacement supplémentaire. Les entités du squelette restent stables mais Filament peut changer leurs indices pendant l’animation. Résoudre chaque composant après l’application du clip évite de déformer le mauvais os.

## Vérification distincte

- Sur une version de diagnostic reliée à un service local de test, deux prises de parole simulées reviennent en veille avec la connexion ouverte. Une fermeture manuelle revient au bleu clair. Double appui et réaction du capteur observés sur Android 13 x86-64. Le panneau de liaison relit l’état du PC. Pas d’appel payant.
- La première série a révélé un changement d’indice des articulations et une perte du repère de lacet en cours de placement. L’essai géométrique reproduit le saut instantané de 90°, un tour complet par pas de 22,5°, une interruption et une inclinaison. Le premier saut est compensé, les changements réels sont conservés. Une seconde séquence sur émulateur a révélé un recalibrage en plusieurs étapes, de −90° à −1° à l’arrêt. Nouveau test de cette convergence, d’un panoramique volontaire après stabilisation, d’un déplacement très lent et d’une mesure périmée.
- Les cinq tests Java passent. Ils couvrent la stabilisation de la caméra, l’entrée audio, la secousse, la scène et l’adresse du serveur. Les 50 tests de la passerelle passent et les 100 références des trois ensembles de modèles sont résolues.
- Le test de passerelle couvre la liaison, deux lectures successives et la dissociation d’un compte fictif. La base personnelle reste séparée de ces essais.
- Les douze parcours synthétiques de `tests/mobile_ar_lite_presence_test.js` passent sur le web et sur Android. Erreur de position maximale de 2,3 cm à l’approche et 4,5 cm en orbite. Le cas le plus difficile, une traversée au-dessus de l’horizon, monte à 11,6 cm avant de finir à 4 mm. Ces mesures décrivent les simulations et ne prédisent pas la précision du téléphone.

- Dans la pièce virtuelle Android à la première ouverture après le changement d’ordre de chargement, le suivi retrouve 13 repères à environ 3,5 m. Le double appui garde le point de pose. Sur 34 mesures, le haut du dos varie de 9,4 mm. Les coordonnées de l’articulation du pied gauche restent constantes dans le modèle.
- Limite constatée sur le poste de test Windows, émulateur plafonné à un cœur et caméra `virtualscene`. À la réouverture, l’interface s’est figée malgré un rendu Filament encore actif. Le compositeur Android signale `dequeueBuffer` avec le code −110. La cause exacte sur cet environnement reste à confirmer. Le même client passe trois ouvertures successives et le plein écran avec la caméra simple de l’émulateur. Vérifier la réouverture avec la caméra physique du Redmi avant de conclure sur ce point.

### Rejouer les mêmes images sur les deux moteurs

Depuis la racine du dépôt, avec Node et un JDK 21, utiliser un répertoire temporaire hors du dépôt. Sur le poste de référence, la variable `TEMP` de la session pointe vers le disque de travail. Le flux contient uniquement les images de synthèse du test. La trajectoire attendue sert uniquement à l’évaluation. La synchronisation des capteurs et le recalibrage sont testés séparément dans `ArSpaceTest`.

```powershell
$work = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
New-Item $work -ItemType Directory | Out-Null
$frames = Join-Path $work 'room.bin'
node tests/mobile_ar_lite_presence_test.js --android-replay $frames
if ($LASTEXITCODE) { throw 'Échec du scénario web' }
$src = Get-ChildItem 'android/jade/src/fr/goldaj/jade/*.java' |
    Where-Object { $_.Name -match '^(Floor|Odometry|SensorSync|ArSpace|MotionScale|Landmark).*\.java$' }
javac -encoding UTF-8 -d $work $src.FullName android/jade/test/ArPresenceReplay.java
if ($LASTEXITCODE) { throw 'Échec de compilation du suivi Android' }
java -cp $work fr.goldaj.jade.ArPresenceReplay $frames
if ($LASTEXITCODE) { throw 'Échec de la trajectoire Android' }
Remove-Item -LiteralPath $frames
```

## Livraison privée

La mise à jour conserve le nom du paquet, le certificat et le profil d’accès. Sur l’émulateur Android 13 x86-64, installer la 2.0.1 par-dessus la 2.0.0 a conservé l’identifiant d’installation. L’APK signée démarre. Les binaires ARM64 et x86-64, les deux modèles 2D, le GLB, les trois décors et les 96 extérieurs sont présents. Les contrôles de contenu ne trouvent ni WebView ni point d’accès de test. Une reprise en deux requêtes sur le serveur simulé reconstitue exactement le paquet signé. L’APK et les clés de signature restent hors du dépôt.

## Suite de la recette

**[DEV-044](../../backlog/01-DEVELOPPEMENT.md#dev-044--application-android-installable) reste en cours.** Sur le Redmi, observer une boucle de respiration à plusieurs distances, avancer, reculer et tourner autour de Jade, puis masquer et retrouver le sol. Vérifier la réaction avec le réglage activé puis désactivé et deux tours Live sans toucher au micro. Bluetooth et continuité hors premier plan restent à qualifier. **[REC-069](../../backlog/02-RECETTE.md)** conserve la recette d’accès sur matériel. Le propriétaire peut mettre son application à jour sur place. [Notice Android](../../../android/jade/README.md) · [Guide](../../handbook/USER_GUIDE.md) · [Accès](../../handbook/ACCES_MOBILE.md) · [Architecture](../../handbook/TECHNICAL.md).
