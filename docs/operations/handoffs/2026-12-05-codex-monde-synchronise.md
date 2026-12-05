# DEV-058 · Le monde synchronisé

Le propriétaire engage DEV-058 le 5 décembre 2026. Décision finale de l’échange le même jour. Le téléphone fournit la position dans le parcours nominal. Open-Meteo fournit la météo. Sans donnée utilisable, l’application affiche le décor ensoleillé actuel. Une ville sélectionnée dans Config permet de choisir explicitement un autre lieu.

## Fonctionnement

- La demande de position vient du navigateur une fois le salon authentifié. La position du téléphone est arrondie à deux décimales pour obtenir la météo et reste en mémoire pendant la session. Le navigateur conserve seulement une ville sélectionnée manuellement et ses coordonnées publiques. L’heure de la ville utilise son fuseau IANA quand le fournisseur le donne. L’heure du téléphone sert pour la position du téléphone ou si le fuseau manque.
- Les quatre périodes (aube, jour, soir, nuit) sont calculées par plages horaires locales. Les palettes suivent les saisons météorologiques et l’hémisphère du lieu. Les trois dimensions se combinent indépendamment. Une aube peut être neigeuse et une nuit orageuse. Les illustrations existantes reçoivent une transition de lumière et les effets compatibles avec la météo dans les fenêtres visibles. L’avatar et ses animations se composent sur leurs calques habituels. Les ombres peintes restent présentes dans les fonds d’origine.
- Le serveur interroge Open-Meteo par la route privée `/api/world/weather`. Il conserve la météo au maximum quinze minutes en mémoire et refuse une observation de plus de trente minutes. Les catégories météo locales regroupent les codes WMO du fournisseur. Quand les données manquent ou expirent, les effets de météo, de saison et d’heure sont retirés. L’application continue d’afficher le décor mémorisé.
- La météo ne fait aucun appel au LLM. Les rafraîchissements cessent quand le salon est masqué. Le navigateur peut restreindre l’accès à la géolocalisation au contexte sécurisé utilisé par la PWA.

## Vérification

Les vérifications du backend couvrent la fraîcheur, le cache concurrent, les codes inconnus et la route privée. Un essai Open-Meteo sur Paris (lieu public) a confirmé le géocodage, le fuseau et la lecture d’une météo horodatée. Les vérifications visuelles Chromium couvrent le repli d’origine, les masques de pluie, neige et brouillard dans les trois pièces, en portrait et en paysage, et la réduction des mouvements.

Une seconde recette dans le vrai salon PWA sous Chromium a vérifié la position simulée accordée après authentification, le refus sans requête météo, la sélection persistante d’une ville, le fuseau, le passage jour → crépuscule sans appel supplémentaire et les combinaisons aube + neige et nuit + orage dans le même salon. L’expiration retire les filtres et les effets aux fenêtres. Le véritable r21 garde la même instance. Le fournisseur était simulé durant cet essai de l’interface.

La vérification sur un appareil Android avec son dialogue de permission est suivie en [REC-056](../../backlog/02-RECETTE.md#rec-056--ambiances-synchronisées-des-trois-pièces).

[Open-Meteo, météo et codes WMO](https://open-meteo.com/en/docs) · [Open-Meteo, géocodage et GeoNames](https://open-meteo.com/en/docs/geocoding-api)
