# Jade 2.7.1 · Dernières lignes des sous-titres

## Échanges accessibles

Extrait du 22 décembre 2026. L’heure du message utilisateur n’est pas disponible. Les réponses de Codex sont résumées. Cette fiche couvre le signalement et la reprise après la [livraison du Dressing vocal](2026-12-22-codex-apparence.md). Les conversations privées et les sorties des outils de test sont exclues.

**Utilisateur**

> Quand tu auras terminé ta tache précédente, et seulement là, il faut régler les sous-titres
>
> - lorsqu'ils sont trop longs, le défilement s'arrête et on ne voit plus la fin du dialogue, il faudrait garder les sous-titres à la même hauteur que là, mais défiler pour toujours voir la fin du texte et non le début
> - Dans le dressing, le texte est décalé et sors de l'écran, parce que Jade est décalée. Il faut les garder au même endroit que dans les autres pièces, mais derrière les menus d'interface du dressing.

**Assistant**

J’ai terminé la 2.7.0 sur `develop@fbfbff7` avant de commencer ce correctif. Les trois workflows ont réussi. L’application signée était disponible sur le PC, le redémarrage PyCharm confirmé et le vocal Discord prêt. Le PC, Android et le Web ont interprété de la même façon les 21 800 combinaisons essayées. L’installation sur le téléphone et l’appréciation de l’inertie et du ton restent à confirmer.

## Périmètre

Suite de DEV-037 et [REC-066](../../backlog/02-RECETTE.md). Android 2.7.1, code 25, et salon Web. La zone des sous-titres reste centrée sur la scène. Les menus ouverts peuvent en couvrir une partie. Le micro et le cadrage d’essayage conservent leurs déplacements. Le texte complet reste dans Chat. Aucun changement de la voix, des transcriptions de la conversation ou d’OBS.

## Défauts et correction

- Avec la gravité centrée, la sixième ligne restait hors cadre sur Android. La limite de cinq lignes reste en place. [TextView sur Android 13](https://raw.githubusercontent.com/aosp-mirror/platform_frameworks_base/android-13.0.0_r1/core/java/android/widget/TextView.java#L9401-L9454) fait défiler le texte jusqu’à la dernière ligne lorsque la gravité verticale est en bas. Le centrage horizontal ne change pas.
- Les marges asymétriques du mode essayage ont été retirées. La scène dessine les commandes après la bulle. En portrait Android, le bord inférieur est à 98 dp du bas de la scène, en paysage à 14 dp. Sur le Web, les valeurs précédentes de la chambre restent les mêmes dans chaque format.
- Le texte d’une réponse peut arriver avant sa lecture complète. Le minuteur Android évalué sur la longueur du texte était plafonné à 21 secondes. Les lectures classique et Live signalent désormais leur activité à la session. Si le minuteur arrive à échéance pendant la lecture, il attend la fin de l’activité audio et laisse encore 1,5 seconde pour lire. Aucun minuteur supplémentaire par fragment.
- Les segments du lecteur Web gardent leur rythme. La dernière ligne est ancrée en bas, dans la hauteur disponible. La position et la largeur de la bulle restent indépendantes du panneau d’essayage.

## Vérification par Codex

- Sur une vue Web de 360 × 740, la zone de texte de la chambre passait de 307 à 228 pixels de large et remontait de 45 pixels dans le Dressing avant correction. Après retrait des marges, un premier essai de très longs blocs débordait encore sur trois vues paysage courtes. La limite de hauteur tient maintenant compte de l’espace réellement disponible.
- Chromium a vérifié 54 comparaisons entre chambre et Dressing, sur neuf formats en accueil et en plein écran, avec un texte court, la fin d’une lecture et un paragraphe très long. Les bords de la bulle sont dans la scène et la dernière ligne dans la bulle. L’essai WebGL avec le r21 et le vrai panneau a aussi réussi sur 416 sélections. Une fermeture de connexion du serveur local de test a été signalée en fin d’essai, sans échec des assertions.
- Sur Android 13 en émulation, une réplique de 29 lignes sur la scène 672 × 1136 tient dans le cadre de 243 pixels. Le texte défile de 984 pixels et atteint la fin. Le retour à une ligne réinitialise le défilement. Les mêmes dimensions et la même position ont été relevées pour les deux pièces, avec les commandes dans la couche supérieure. Le premier contrôle d’effacement attendait à tort un nouveau calcul de la vue masquée. Son état caché a été confirmé séparément dans la hiérarchie Android.
- La reprise sur l’émulateur avec les délais réels de Jade a validé 14 affichages et l’effacement. Sur un flux PCM silencieux de 624 000 échantillons à 24 kHz, la fin de la réplique restait visible au contrôle à 22,79 secondes. L’effacement a été vérifié après la lecture. Le flux de 26 secondes a demandé 64,7 secondes sous émulation à ressources réduites. Ce résultat valide le comportement de la bulle, pas une latence sur téléphone.
- Le test de lecture Web emploie une horloge simulée et vérifie que les modes classique et Live atteignent bien la dernière phrase d’une réponse de 30 secondes. Aucun appel de dialogue, de synthèse ou de transcription en ligne n’a été lancé par ces essais.

## Contrôle restant sur le téléphone

Installer la mise à jour privée depuis Config, activer les sous-titres et demander une réponse de plusieurs phrases. Observer les dernières lignes en portrait et en paysage, ouvrir et refermer les commandes dans le Dressing et vérifier que la réponse courte suivante repart sans décalage. Évaluer le rythme en Live et l’interruption. REC-066 reste à valider sur le téléphone.

En cas de retour arrière, restaurer le comportement de la révision précédente et publier un nouveau numéro Android supérieur à 25 en conservant le certificat courant.
