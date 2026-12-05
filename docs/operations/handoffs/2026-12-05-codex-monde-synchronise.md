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

## Météo et ambiance dans la conversation

Le propriétaire a demandé à Jade de connaître la météo affichée autour d’elle et de pouvoir interroger l’API par choix personnel ou sur demande. Le salon privé signale l’état de son décor après application des attributs de rendu. Le signal est renouvelé à basse fréquence quand la scène est visible et marque l’arrêt de la visibilité. Le passage au décor d’origine indique l’absence de météo rendue. Aucune lecture de l’API Open-Meteo ne part de ces signaux seuls.

L’outil de lecture `weather_status` consulte le cache partagé et actualise l’observation sur demande lorsque nécessaire. Il rend séparément la météo Open-Meteo horodatée et l’ambiance effectivement signalée par l’appli. Pour une autre ville, le relevé Open-Meteo correspond à la ville demandée. L’état du salon est identifié à part. Le LLM connaît les possibilités de l’outil dans les parcours texte et Live, sans exposer de coordonnées ni d’identifiants de navigateur.

Le dialogue classique transmet l’outil depuis le texte et le micro de l’application, Discord écrit et vocal, les entrées Twitch et les entrées locales ou HTTP. En GPT-Live mobile et Discord, Jade peut déléguer une consultation au cours d’un échange à partir des paroles transcrites. Elle peut aussi lancer cette consultation si le contexte s’y prête. Aucun mot-clé ni commande ne déclenche l’outil. Le flux vocal classique restitue le résultat même si Jade a déjà commencé sa réponse avant l’appel.

Une nouvelle recette Chromium avec le vrai r21 a vérifié la concordance de 27 rapports avec la pièce et le rendu, dont le passage en arrière-plan et le repli à expiration. L’outil a été testé en dialogue classique et GPT-Live mobile et Discord par simulation, puis sa lecture Open-Meteo a été vérifiée sur une ville publique avec relevé et température. Les essais sur Android et les échanges vocaux auprès du fournisseur restent à faire.

## Échanges accessibles

Extraits du propriétaire du 5 décembre 2026. Les heures individuelles ne sont pas disponibles.

> Attention, nui, soir, aube, journée sont différenciés de pluie, neige, beau temps, nuage, orage
> Puisqu’il peut être aube et neige par exemple.

> Ah oui et bien sûr Jade aura accès à l’API de météo et connaîtra aussi la météo actuelle affichée autour d’elle. Elle sera consciente de l’utilisation de ce nouvel outil et pourra le consulter à la demande, mais aussi lorsqu’elle le souhaite

> Et comme d’hab ça doit marcher en vocal, en gpt-live, à l’écrit, sur l’appli, sur discord, bref sur tous les supports et toutes les façons de faire la demande possible

**Assistant, synthèse** — Un outil de lecture commun aux canaux de conversation et un état signalé par le salon permettent à Jade de distinguer la météo d’un lieu de l’ambiance affichée. La géolocalisation et le décor de repli suivent le fonctionnement décrit ci-dessus.
