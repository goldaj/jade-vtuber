# Passation — POC Jade AR Lite fixe (10 décembre 2026)

## Autorisation et périmètre

Goldaj autorise la réalisation sur `feat/jade-3d-ar-lite` : hauteur Jade 1,30 m, à confirmer au premier POC ; dernière version AR Pet comme référence ; mode fixe exclusivement ; modèle statique provisoire ; extension de l'application mobile existante, aucun nouveau parcours. La branche de départ est 50718b9 ; aucune autorisation de fusion ou déploiement. Modèle artistique, rig, animation/rotation anatomique et lip-sync 3D reportés. La rotation de caméra autour de la géométrie reste possible.

## Référence et décisions techniques

[AR Pet V5 d0b4504](https://github.com/goldaj/arpet/commit/d0b45048e45000ba3639a6b27ac4e53c35e916ff) : FixedPlacement, LiteGeometry, LocalGroundAnchor, PlanarPatchMatcher, AnchorTrack, AnchoredPose, MatchedPreview. Portage conceptuel Java→JS des rayons, appariement de patches reprojetés et vérification inverse, fit robuste translation/échelle, repères protégés et renouvellement seulement après recalage, maintien de l'ancre en perte, centre/toucher, image appariée. Pas de contrôleur animal, odométrie à pas ou fallback libre. Le POC PWA utilise DeviceOrientationEvent, non le vecteur Android natif, et un FOV long de 70° approximatif, car les optiques calibrées ne sont pas exposées ici ; repères approximatifs, pas une équivalence binaire. Le gabarit est un assemblage de boîtes 3D métrées, projetées en perspective sur Canvas 2D, hauteur 1,30 m et pieds y=0. Pas de moteur artistique imposé. Le suivi se fait hors thread UI dans un worker, un calcul à la fois, au plus 10 Hz ; deux surfaces caméra transitoires, quatre keyframes et deux images récemment enregistrées dans le worker ; masque le gabarit si résultat trop ancien/perdu, montre la caméra réelle. Aucune image ni pose réseau, aucune permission GPS, aucun appel IA. La hauteur du téléphone (1,25 m initiale, ajustable) est distincte de celle de Jade.

## Revue pluridisciplinaire simulée (pas de sous-agents indépendants)

| Perspective | Décision / contrôle |
| --- | --- |
| PO / UX | Un bouton dans Accueil/plein écran, OFF restaure le décor et les préférences ; toucher explicite, Replacer, hauteur caméra ; le gabarit n'est pas Jade artistique. |
| AR / géométrie | Repère et caméra séparés, projection même crop, analyse à partir de la V5 ; pas de replacement automatique sur perte ; comparaison réelle encore nécessaire. |
| Mobile / architecture | PWA existante et son authentification, code facultatif ; aucun APK ou canal séparé. 2D et décor suspendus pendant AR ; pas de refonte du dialogue ni d'appel fournisseur. |
| Voix / incarnation | Ne pas retarder la voix Live pour un accusé de pose 2D invisible ; ne pas déclarer une animation 3D jouée. PTT et autres comportements actuels conservés ; la reprise du r21 n'est pas une parité 3D. |
| Vie privée / ressources | Caméra arrière audio:false sur clic seulement ; arrêt des pistes, worker, capteurs, RAF en OFF/auth/arrière-plan/navigation ; traitement local ; garde de session contre résultats tardifs. |
| QA | Tests de projection, métrique, ancrage et perte/reprise ; contrôles CI et recette sur téléphone à constater. FOV approximatif, latence et suivi avec décor réel non validés. |

## Recette utilisateur après checkout de cette branche et redémarrage habituel

1. Recharger la PWA authentifiée. Accueil : AR OFF, r21 et décor inchangés. Activer AR, autoriser caméra arrière ; viser un sol texturé et dégagé. Régler la hauteur caméra réelle ; la taille du gabarit reste 130 cm. Le pied est placé au centre de la vue si rayon sol admissible ; remonter doucement le téléphone pour voir le gabarit entier.
2. En fixe, toucher une autre zone de sol visible : déplacement volontaire unique puis ancre inchangée. Bouger de 2–10 cm latéralement, verticalement, avant/arrière, faire une rotation modérée puis revenir. Comparer position, nombre de repères et hauteur estimée ; ancre 0 cm veut dire invariant logiciel, pas garantie physique.
3. Masquer brièvement la caméra : gabarit masqué, aucun replacement automatique ; retrouver la scène initiale. En cas de perte durable, Replacer ou toucher explicitement. Vérifier lumière/texture faibles et téléphone immobile 30–60 s.
4. Activer/désactiver AR en cours de réponse classique et GPT-Live ; vérifier son et PTT sans redémarrage provoqué par la bascule. AR OFF restaure le décor 2D ; aucun micro ou caméra nouveau après retour. Tester refus permission, annulation pendant demande, navigation hors accueil, plein écran, auth perdue, arrière-plan et fermeture. Observer fluidité, chauffe, batterie et écarts.
5. Le gabarit ne doit pas marcher ni s'animer. Pas d'occlusion, de profondeur, de collision, de reconstruction globale ou de garantie ARCore. L'alignement temporel caméra/capteurs web reste approximatif : images appariées à une estimation d'orientation proche de l'acquisition, pas aux timestamps matériels natifs. Cadence/latence à mesurer.

## Preuves et reprise

Vérifications numériques exécutées pendant l'écriture : projection inverse centre, translation/échelle robuste, rejet manque de points, taille 1,30 m, invariant de l'ancre et 36 faces du gabarit. Les tests Node et CI sont ajoutés, résultats à constater. Aucun test Redmi, aucune API payante, aucun déploiement. Prochaine étape : constater la CI et réaliser la recette physique POC avant engager le véritable modèle. Si la V5 AR Pet évolue, comparer le SHA et porter les correctifs pertinents avec tests, sans remplacer silencieusement les repères.

## Contre-revue du premier commit 3689168

CI économique : géométrie, métrique, ancrage et retour à une scène connue passent ; échec mock secousses. Export isolé : trois échecs (scripts AR absents de l'allowlist, structure du bloc HTML et contrat de contiguïté du déplacement du micro). Corrections : compatibilité dataset, export privé, maintien de la structure de scène et de l'ordre du micro. Revue supplémentaire : prise en compte du cadre réellement affiché au toucher ; filtre des taps/drag/multitouch et purge explicite des surfaces. Test synthétique indépendant du sol continu avec translation vraie (3 cm, -1,5 cm) et hausse de 11 cm : pose estimée (3,11 cm, -1,81 cm), hauteur 1,3576 m au lieu de 1,36 m, 23 inliers ; retour exact à la référence dans ce scénario. Ce n'est pas une mesure sur Redmi. Tests Node du cycle de vie ajoutés. Vérification CI du commit correctif distincte ; pas de clôture de la recette physique.
