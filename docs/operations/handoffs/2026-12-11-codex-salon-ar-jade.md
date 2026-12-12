# Jade dans le salon AR du Redmi Note 13

Le salon de la branche `feat/jade-3d-ar-lite` utilise le modèle de travail animé de Jade. Le placement se fait au doigt et le téléphone sert de caméra autour du personnage. Ce lot part de `4bbf4de` et poursuit les cartes J3D-06 à J3D-10 sur la branche dédiée. [PR de travail](https://github.com/goldaj/jade-vtuber/pull/77) · [Suivi du lot](../../backlog/JADE_3D_AR_LITE_US.md)

## Utilisation

1. Ouvrir le salon privé servi par la branche AR, sur le téléphone. Depuis l'accueil ou le plein écran, toucher **AR OFF** pour l'activer et autoriser la caméra arrière. Le premier lancement charge le modèle de 16,5 Mo.
2. Viser un sol éclairé avec des détails reconnaissables. Le premier placement se fait au centre si le rayon atteint le sol à moins de 4 m. Toucher le sol au point voulu pour y placer les pieds. **Placement** permet de saisir la hauteur réelle du téléphone et de replacer Jade au centre. Un changement de hauteur s'applique au prochain placement volontaire.
3. Garder Jade dans le champ et marcher autour d'elle. Ses pieds et l'orientation de son corps appartiennent au repère de la pièce. La tête, le buste et le visage restent animés. Si le téléphone vise ailleurs, revenir vers l'emplacement choisi permet de la retrouver.
4. En cas de perte de suivi, le téléphone conserve la dernière translation mesurée et continue de prendre en compte son orientation. Revenir vers une zone de sol reconnue pour reprendre. Toucher volontairement un nouvel emplacement si la scène a changé. **AR ON** permet de quitter l'AR. Après interruption de la caméra, le prochain placement demande un toucher.

## Architecture et maintenance

| Partie | Comportement et point de reprise |
| --- | --- |
| Modèle | Le salon et l'atelier lisent `jade-modeling/3d/model/jade.glb`. Une future publication du GLB doit mettre à jour son SHA-256 dans `mobile_gateway.py` et la route inscrite dans `salon.html`. Un pointeur LFS seul ou un modèle d'empreinte différente fait échouer explicitement le chargement. |
| Distribution | La passerelle sert le modèle et le module JavaScript depuis le serveur Jade. Le service worker demande le GLB en blocs de 1 Mio, vérifie son empreinte et conserve une version dans un cache distinct des textures r21. Le serveur peut livrer le fichier entier à un navigateur qui n'a pas encore activé son worker. |
| Rendu | `jade-modeling/3d/viewer/ar-lite-renderer.js` compose une couche WebGL 2 transparente sur la même image et avec le même recadrage que le suivi. L'échelle est métrique, la plante des pieds est ramenée à la hauteur du sol. Le fichier livré dans `mobile_web` contient le code Three.js et sa licence. |
| Placement et suivi | `ar-lite-core.js` calcule l'intersection tactile avec le sol et estime la pose caméra. Le worker conserve jusqu'à 24 vues du sol en mémoire, avec une référence protégée au placement. Une prédiction borne la zone de recherche des correspondances. La translation soumise au rendu provient de la dernière mesure visuelle acceptée. Une nouvelle image/pose ne change jamais les coordonnées de l'ancre. |
| Voix et jeu | `avatar.js` choisit une seule variante et fournit sa séquence, son âge, sa pose tenue et le niveau de bouche du lecteur sonore. `ar-lite-animation.js` applique les clips et les formes animées. Le modèle rapporte `jade-3d` au contrat corporel. Une intention acceptée peut s'animer hors champ. La confirmation visuelle demande un rendu dans le champ. |
| Téléphone | Le rendu vise 30 images/s pour l'animation avec un bord de tampon limité à 960 px et une limite de texture de 2 048 px. Le suivi analyse une image grise de bord long 160 px au plus dix fois par seconde. Le passage en arrière-plan libère la caméra, le calcul du suivi et le rendu 3D. Aucune image de la caméra n'est envoyée au serveur. |

Pour servir cette version, utiliser le lancement habituel de Jade dans le checkout de la branche AR avec le GLB matérialisé. Dans un clone à pointeurs LFS, la commande ciblée est `git lfs pull --include="jade-modeling/3d/model/jade.glb" --exclude=""`. Le serveur et le téléphone utilisent le bundle déjà publié. Après modification du lecteur, reconstruire ce bundle depuis `jade-modeling/3d/viewer` avec `npm ci`, `npm run build:ar` puis `npm test`.

## Vérification et limites

6.2 Sol a réalisé le lecteur animé. Le suivi du sol et le raccordement au salon ont été traités séparément. La recette indépendante ouvre le vrai salon derrière sa passerelle HTTP et injecte des images de caméra synthétiques, des événements d'orientation et des gestes tactiles. Les captures montrent les pixels du personnage dans WebGL.

Sur `165a742`, le salon a passé le circuit complet de 180 étapes de 2° dans Chromium avec le vrai GLB. Les coordonnées au sol et l'orientation de Jade restent identiques. L'écart maximal entre la position horizontale estimée de la **caméra** et sa trajectoire synthétique est de 7,9 cm. Au retour, l'écart arrondi au millimètre est nul. Après le circuit, un toucher déplace Jade au nouveau point. La vérification couvre également la perte de texture, la reprise, la deuxième activation et le cache du GLB. [Exécution et journaux](https://github.com/goldaj/jade-vtuber/actions/runs/48825389861)

![Captures du salon AR au passage devant Jade, sur son premier profil, derrière elle et sur son autre profil. Le sol de test est synthétique.](../../../jade-modeling/3d/qa/salon-ar-tour.png)

Le panneau de placement replié laisse le visage et les pieds dégagés dans la vue mobile de 393 × 873 pixels CSS. [Capture de l'accueil avec ses commandes tactiles](../../../jade-modeling/3d/qa/salon-ar-accueil.png)

- Le test de géométrie fait le tour d'un point fixe en 91 poses séparées de 4°, sur un rayon de 1,60 m. Sur ce sol de synthèse, l'erreur maximale de la position de caméra est de 2,5 cm et celle de la projection des pieds de 0,73 pixel dans l'image d'analyse de 120 × 160. Il contrôle aussi la reprise de la vue initiale et le rejet de correspondances ambiguës.
- Les tests de mouvement couvrent l'idle, les dix intentions A/B, l'articulation, la tenue pendant la réplique, son interruption et le retour 2D. Le contrôle des clips mesure un déplacement maximum des chevilles de 0,000166 mm pendant l'idle.
- La première recette avec les en-têtes HTTP réels a révélé une silhouette blanche. Le chargement des textures embarquées du GLB requiert l'accès aux URL `blob:` locales. Le contrôle des pixels a ensuite retrouvé les cheveux verts, les yeux bleus et les fleurs de la robe. Une autre correction a sorti les réglages de la surface caméra en mode Accueil.
- Une marche avec deux images en retard sur l'orientation a fait décrocher le suivi près du dos de Jade, à 162°. Le worker essaie désormais aussi l'hypothèse d'une marche autour du point de placement pour retrouver les détails du sol. Il exige ensuite un accord entre motifs de l'image. Le cas reproduit retrouve 20 repères à la première paire réalignée, avec moins de 1 cm d'erreur sur cette pose synthétique.
- À l'arrêt, le worker compare aussi les nouveaux détails de sol à l'image de référence de la dernière mesure. Cela évite une oscillation d'environ 2 mm observée de dos. Le contrôle distinct de trente déplacements de 1 mm vérifie que marcher très lentement continue de déplacer le point de vue.
- La répétition du circuit a révélé une image de caméra présentée deux fois pendant que le capteur tournait déjà. Le worker vérifie désormais les pixels réutilisés et la rotation résiduelle des points appariés avant d'enregistrer un déplacement. Sur les 554 observations enregistrées lors du décrochage à 342°, le rejeu corrigé rejette les 139 associations image-orientation que la version précédente acceptait à tort. La première vue réalignée retrouve 21 points de sol. Dans la recette en navigateur, les étapes exigent aussi des pixels appartenant à la vue demandée et une mesure de position sur ces pixels.

Le téléphone physique n'était pas disponible par USB ou débogage Wi-Fi. Pour la recette matérielle, relever la dérive au repos pendant une minute, puis après un tour complet de la même marque au sol. Refaire le trajet avec différentes textures et lumières, masquer brièvement l'objectif, tester un nouveau toucher puis le verrouillage. Mesurer aussi la fluidité, la chauffe et le décalage entre voix et lèvres. La caméra web utilise un champ approximatif de 70° sur le grand axe. Une occultation par le mobilier et la translation du téléphone pendant une perte de repères ne peuvent pas être déduites de façon fiable de la seule orientation.

La coiffure classique du GLB est disponible en AR. Le carré long fleuri et les dernières retouches du visage restent des travaux artistiques. [Comparaison des formes et des profils](../../../jade-modeling/3d/qa/PASSE_3.md)

## Échanges accessibles

- **Utilisateur, 11 décembre 2026.** Demande de remplacer le modèle de test sur la branche AR, de raccorder le code du salon et de maintenir Jade au sol sur son téléphone actuel. Précise qu'il veut conserver le placement tactile et pouvoir marcher devant, derrière et sur les côtés. Demande ensuite de laisser au PC assez de ressources pour lire une vidéo YouTube.
- **Assistant, même date.** Raccorde le GLB, les gestes et la parole, adapte le suivi et le placement. Ferme les navigateurs de recette locaux à la demande du propriétaire et reporte le contrôle navigateur prolongé sur la CI.

Les demandes et réponses ci-dessus sont des synthèses des échanges accessibles. Les heures individuelles des messages ne sont pas disponibles.
