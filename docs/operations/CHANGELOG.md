## 2026-12-27 · Une nuque plus souple pour le carré long

[Reprise et contrôles](handoffs/2026-12-27-codex-nuque.md) · Web et Android 2.9.5 (34). Les deux côtés du carré et le centre de la nuque suivent la tête à des rythmes différents. Deux mèches courtes se détachent sous les oreilles dans les changements de direction. La frange, le visage et les dix mèches libres de devant gardent les réglages de la 2.9.4. [REC-055](../backlog/02-RECETTE.md#rec-055--coiffure-r21-en-conversation) reste ouvert pour le téléphone.

## 2026-12-26 · Des mèches plus souples pour le carré long

[REC-055 et reprise](handoffs/2026-12-26-codex-carre.md) · Web et Android 2.9.4 (33). Les racines suivent la tête, les mèches près des joues dégagent les iris en rotation et les extrémités réagissent séparément au geste, au glissement et à la secousse. La barrette reste indépendante. Contrôles sur modèle Web et émulateur Android 13. Essai sur téléphone ouvert.

## 2026-12-26 · Des bras plus souples sur les six gestes

[DEV-101 et REC-071](handoffs/2026-12-26-codex-bras.md) · Web et Android 2.9.3 (32). L’épaule lance le geste, le coude se replie et le poignet suit. Les manches souples réagissent à la flexion et à la vitesse de leur bras. Les choix du dressing et les expressions restent indépendants. Essais de scène et émulateur effectués. Appréciation sur téléphone à confirmer.

## 2026-12-26 · Des répliques plus courtes et plus taquines

[`prompt_chat.txt` et `src/jade_runtime/dialogue.py`](handoffs/2026-12-26-codex-repartie.md) donnent à Jade davantage d’initiative pour chambrer en conversation légère et lui demandent de s’arrêter après la chute. Les explications longues restent possibles. Pour éviter que la personnalité prenne la place des préférences en Live, `tests/test_jade_persona.py` vérifie les deux canaux avec un profil fictif chargé. Le ton reste à apprécier en conversation.

## 2026-12-26 · Vérifier localement sept contrôles communs

[Passation et vérifications](handoffs/2026-12-26-codex-toolkit.md) depuis `cda0aa5`. [Profil facultatif](../../PROJECT_TOOLKIT.md) dans `tools/check_toolkit.py` et `tools/check_toolkit_ar.cjs`. Une évolution des sources épinglées demande une revue avant nouvelle comparaison. Cinq tests du profil dans `tests/test_jade_toolkit_profile.py`, 26 tests natifs et six suites JavaScript réussis. Aucun changement de comportement de Jade, de livraison mobile ou de dépendance de la CI.

## 2026-12-26 · Suivre la parole de Jade en Live

[REC-066 et mesures](handoffs/2026-12-26-codex-synchro-sous-titres.md) · `live_runtime.py`, `live_bridge.py` et `live_sessions.py` envoient le texte sans attendre une transaction SQLite par fragment. `JadeSession` et `LiveCaption` (Android 2.9.2, code 31) suivent la voix et ignorent les renvois identiques. `captions.js` suit la reprise après une pause. Risque résiduel en cas de panne brutale avant la fin du lot en mémoire. Les outils et la clôture attendent son enregistrement. Relecture de 199 fragments fictifs aux intervalles observés, tests Python, 25 suites Web, 14 tests Java et compilation Android. Synchronisation physique encore à confirmer sur le Redmi.

## 2026-12-26 · Raccorder les mains aux manches du r21

[DEV-101 et contrôles](handoffs/2026-12-26-codex-gestuelle.md) · Web et Android 2.9.1 (30). Paumes tournées vers le ciel avec les pouces vers l’extérieur, salut et poing recalés, poignets de maille et emmanchures superposés dans le bon ordre. La coupe du pantalon de flanelle sans gilet suit désormais le bassin. Les six gestes gardent leur durée et leurs commandes. Le contrôle sur le téléphone du propriétaire reste ouvert dans REC-071.

## 2026-12-26 · Donner six gestes indépendants du visage à Jade

[DEV-101 et passation](handoffs/2026-12-26-codex-gestuelle.md) · Le geste voyage dans la réponse existante du dialogue ou la décision Live. Les lecteurs Web et Android 2.9.0 appliquent aux membres et aux vêtements le même jeu de courbes compilé depuis [le profil r21](../../jade-modeling/gestures/README.md). Les outils communs vivent dans [VTube Physics Lab](https://github.com/goldaj/vtube-physics-lab/commit/f122da6ecf812ee697bd0ebc4f75bd4a033cde6f).

Les risques contrôlés concernent les doublons, les événements périmés, le son, les contacts, les occlusions et les manches. Les essais couvrent les transports hors ligne, le navigateur, les calculs des lecteurs et l’instrumentation Android sur appareil virtuel. Recette du téléphone dans REC-071. Le rendu d’un MOC ouvert seul dans VTube Studio reste distinct de la lecture dans Jade.

## 2026-12-24 · Personnaliser les répliques statiques

[Passation et vérifications](handoffs/2026-12-24-chatgpt-repliques-statiques.md). Sur demande du propriétaire : 16 formulations, 17 occurrences dans `responses_chat.py`, `dialogue.py`, `memory_service.py`, `live_bridge.py`, `cross_channel.py` et `runtime_actions.py`. Les déclencheurs, limites, états, règles d'autorisation et routages sont inchangés. Compilation Python et 151 tests ciblés hors ligne réussis ; comparaison AST : seules les constantes textuelles ont changé. La tournure humoristique sur le PC n'est pas un diagnostic matériel. Intégration dans develop exclusivement, sans livraison, redémarrage ni modification de main.

## 2026-12-23 · Fiabiliser deux scénarios de la PR 81

[Qualification du salon AR et de Discord Live](handoffs/2026-12-23-codex-inventaire-r21.md#deux-défauts-des-tests-révélés-par-la-ci). Le test du salon utilise le bouton de soumission du formulaire. Le test vocal provoque la réponse tardive après l’expiration effective du délai et vérifie une seule fermeture. Scénarios reproduits sur le PC avec caméra et transport simulés. Le code de Jade et les délais du fournisseur sont inchangés.

## 2026-12-23 · Vérifier les sources des animations 3D avec le r21 v60

[PR 81](https://github.com/goldaj/jade-vtuber/pull/81) · [Qualification et procédure](handoffs/2026-12-23-codex-inventaire-r21.md). Le contrôle 3D comparait le manifeste v60 à la v50.1. Régénération de `jade-modeling/3d/reference/r21-channels.json` avec Cubism Core sur PC, après comparaison des deux MOC. Les dix paramètres supplémentaires concernent le Dressing. Les 274 pistes des 21 animations recalculées correspondent au GLB publié. Contrôle réussi avec le MOC complet puis avec son pointeur Git LFS. Aucun changement de programme, de modèle, de workflow ou d’APK. Le périmètre des nouvelles consignes GOLD-R&D reste celui de `4197784`.

## 2026-12-22 · Ouvertures des socquettes et assemblages du dressing

[Android 2.8.1, code 28 et r21 v60](handoffs/2026-12-22-codex-socquettes.md) depuis `develop@6209332`. ART-017 et REC-071. Le revers entoure chaque cheville. Les chaussures passent devant les pieds et sous le pantalon. Les Salomés laissent apparaître les collants ou les socquettes et la flanelle reste entière quand on change de ceinture.

## 2026-12-22 · Rose poudré et barrettes interchangeables

[Android 2.8.0, code 27 et r21 v59](handoffs/2026-12-22-codex-rose.md) depuis `develop@5241fa1`. ART-017 et REC-071. Le caraco, le cache-cœur, le nœud, la jupe, les socquettes et les ballerines rejoignent le Dressing. Les barrettes sauge et rose suivent les deux coiffures. Le modèle garde ses animations et ses canaux de physique. Sélection manuelle et commandes de tenue partagent les mêmes choix. Validation physique sur le téléphone à confirmer.

## 2026-12-22 · Reprise du dépôt et référence de livraison

[Passation](handoffs/2026-12-22-codex-reprise.md) depuis `develop@7e3a6a7`. Le propriétaire demande une reprise documentée, puis la synchronisation de `main` et le maintien des deux branches permanentes. Le [guide des agents](../handbook/AI_HANDOFF.md) relie les demandes au code et aux contrôles. Les manuels distinguent Android et Web, la source r21 v58 et ses jalons, les fonctions présentes et leurs recettes. Les fiches datées sont indexées. Seule l’empreinte documentaire de `CONTINUATION.md` change dans le manifeste artistique. Aucun changement de programme, d’APK ou de modèle. La vérification locale des guides, du contrat de backlog et des 468 fichiers du manifeste est passée.

## 2026-12-22 · Dynamique du buste en mouvement et au repos

[Jade 2.7.2](handoffs/2026-12-22-codex-dynamique-r21.md), code Android 26, ART-017 et REC-071 depuis `develop@841cc55`. Le mouvement de la poitrine était trop faible et décentré en appui latéral. `TorsoInertia`, `Avatar`, `JadeDressView` et le salon Web suivent désormais le torse, la respiration, les gestes de tête et les changements d’appui. Les tests contrôlent le déplacement projeté des deux côtés et le retour au repos. Aucune retouche du modèle ni des images.

## 2026-12-22 · Lire la fin des sous-titres dans toutes les pièces

[Jade 2.7.1](handoffs/2026-12-22-codex-sous-titres.md), code Android 25, REC-066 depuis `develop@fbfbff7`. `JadeActivity.java` suit la dernière ligne et place le texte derrière le Dressing. `JadeSession.java`, `ClassicVoice.java` et `NativeLive.java` évitent un effacement anticipé pendant la lecture. `jade-theme.css` conserve l’ancrage de la chambre même pendant les essayages. La comparaison de la position et de la dernière ligne figure dans `jade_r21_outfit_qa.py`. Contrôle sur émulateur Android 13 et dans Chromium, ressenti sur téléphone à confirmer.

## 2026-12-22 · Regarder et changer ses tenues à la voix

[Jade 2.7.0](handoffs/2026-12-22-codex-apparence.md), Android 24, depuis `develop@f231b85`. DEV-044, ART-017 et REC-071. Les lectures de `body_state` omettaient les images en dehors d’une cible unique. `runtime_actions.py`, `orchestrator.py`, `dialogue.py`, `responses_chat.py`, `wardrobe.py` et `live_bridge.py` exposent les rendus et la fiche des pièces actives. Le libellé de Config devient **Local** dans `SettingsPage.java` et `salon.html`. Les vues de référence sélectionnées peuvent être transmises au fournisseur pour analyse. Une lecture technique explicite reste textuelle.

`action_contracts.py`, `body_contract.py` et `mobile_gateway.py` relient `wardrobe_set` à `JadeSession`, `Garments`, `NativeScene`, `app.js` et `dressing.js`. La commande tient compte des choix manuels, du retrait de Local et des écrans différents. `TorsoInertia`, `Avatar`, `JadeDressView` et `avatar.js` font suivre le buste aux pièces superposées. Les contrôles portent sur les confirmations tardives, les images réellement jointes, le rendu des raccords dans `jade_r21_outfit_qa.py` et le retour au repos. La galerie du PC est à reconstruire après modification de `dressing.js`. La [recette sur téléphone](handoffs/2026-12-22-codex-apparence.md#reste-à-observer) reste ouverte.

## 2026-12-22 · Masquer la tenue locale

Jade 2.6.1 (code Android 23), DEV-044 et REC-071 depuis `develop@750b1d6`. `SettingsPage.java` et `salon.html` proposent **Activer la tenue locale**. `JadeSession.java`, `app.js` et `preferences.js` mémorisent le choix par client. Désactiver Local retire aussi les pièces du Dressing et empêche qu’une réponse retardée du PC les réactive.

[Passation et vérifications](handoffs/2026-12-22-codex-option-locale.md) · Essayage partiel, chargement interrompu, conservation du choix après rechargement et réactivation sur WebGL et dans la session Java compilée avec périphériques simulés. Confirmation sur le téléphone encore attendue.

## 2026-12-21 · Composer les tenues et voir les propositions

Jade 2.6.0 (code Android 22), DEV-044, ART-017 et REC-071, depuis `develop@800a3ac`. Les rayons sont conservés. `Garments.java`, `Dressing.java`, `JadeDressView.java`, `JadeSession.java` et `mobile_web/dressing.js` permettent de dissocier hauts, bas et détails. Les bijoux se cumulent. Le r21 conserve le modèle actif et les deux clients distinguent une proposition de retrait d’un retrait appliqué. `tools/jade_r21_outfits.py` synchronise aussi le catalogue de pièces du navigateur. La version publique du dessin reste disponible pendant les essayages temporaires.

`body_contract.py` et `wardrobe.py` distinguent les sélections et calculent l’aperçu. `mobile_local_outfit.py` lit une fiche par source sans réinscription. `tools/jade_r21_lookbook.py` exporte les calques du r21 hors Git. `wardrobe_views.py` les assemble à la demande. `runtime_actions.py`, `live_bridge.py`, `responses_chat.py` et le budget de contexte raccordent les vues au dialogue et aux délégations vocales.

[Passation et vérifications](handoffs/2026-12-21-codex-dressing-pieces.md) · 416 contrôles de sélection WebGL, comparaison de rendus directs, émulateur Android 13 et appels du SDK vers un transport simulé. Le contrôle final sur téléphone et l’avis réel du modèle restent ouverts.

## 2026-12-21 · Les essayages dans le Dressing

Jade 2.5.0, DEV-044 et ART-017, depuis `develop@565c87b`. Dans `android/jade` et `src/jade_runtime/mobile_web`, le cintre et les commandes de plein écran permettent de changer de tenue, chaussures, coupe et bijoux sur Jade. L’affichage réutilise le r21 v58 et son animation. Le serveur et l’export incluent les pictogrammes et le module d’essayage. Aucun dessin du modèle, profil vocal ou fichier privé n’a été ajouté au paquet.

**Proposer à Jade** distingue dans la conversation une suggestion et l’apparence effectivement signalée. `body_contract.py`, `wardrobe.py` et `mobile_gateway.py` alimentent `runtime_actions.py` et le contrat de délégation dans `live_bridge.py`. Une lecture obsolète ou contradictoire ne doit pas faire passer une proposition pour un changement de tenue.

Après le premier contrôle d’intégration de `3f900df`, `app.js` déplace le micro unique dès le changement de vue ou de plein écran, puis actualise le dressing. Le contrat Live maintient les noms familiers des pièces dans le budget des préférences vocales. Contrôles dans `test_mobile_fullscreen_mic_contract.py` et `test_live_bridge.py`.

À surveiller lors d’une nouvelle découpe du modèle, les raccords des chaussons et de la broche. [Vérifications, fichiers concernés et limites](handoffs/2026-12-21-codex-essayages.md). La recette sur téléphone est inscrite dans REC-071.

## 2026-12-21 · Inertie lors des secousses du téléphone

Jade Android 2.4.6 renforce le balancement des brins du nœud de Cozy hiver, des autres vêtements et des cheveux. Les secousses verticales, en profondeur ou diagonales entraînent aussi les pièces libres. Le geste au doigt et le déplacement de Jade gardent leurs réglages. [Mesures et limites](handoffs/2026-12-21-codex-inertie-secousse.md).

## 2026-12-21 · Tenues dynamiques dans le modèle commun

Jade 2.4.5 reprend le gilet de la 2.4.4 directement dans Cozy hiver et convertit le choix de test enregistré au lancement. Le sélecteur d’essai, son rejeu et le chargement d’un second rig disparaissent. Le r21 v58 apporte des sorties physiques aux deux robes, aux pendants et aux bordures ajustées. Sur Android le tissu garde son horloge à 60 Hz. La tenue privée partage le rig et demande un recalage de sa page locale. [Passation et contrôles](handoffs/2026-12-21-codex-tenues-dynamiques.md).

## 2026-12-21 · Inertie de Jade pendant les gestes Android

Jade 2.4.4 transmet la vitesse du glissement et les secousses aux entrées Cubism de la tête, du buste et du transfert de poids. Le r21 et les trois profils du test de gilet reçoivent le geste avant leurs calculs physiques. Le cadrage enregistré suit le déplacement du doigt. Les secousses appliquent un décalage temporaire. Les contrôles ciblent la force du geste, le changement de direction, l’amortissement, le glissement sur la butée et la reprise en main du rejeu. [Passation](handoffs/2026-12-21-codex-inertie-gestes-android.md)

## 2026-12-21 · ART-017 · Jade 2.4.3, tenue Test dynamique

- **Demande.** Intégrer le gilet d’étude à `develop` dans une seule option distincte. Préserver les tenues existantes et l’application installée.
- **Changement.** Le sélecteur Android propose [Test dynamique](../../android/jade/README.md#essayer-le-gilet-en-mouvement), trois réglages et le rejeu des appuis. Chargement du rig séparé à la demande, réutilisation des quatre atlas communs et calcul à 60 Hz des trois sorties textiles. Code Android 17.
- **Risques et contrôle.** La mémoire graphique, l’identité du modèle de Local et la cadence du téléphone demandent une attention particulière. [Passation, tests et retour à une tenue ordinaire](handoffs/2026-12-21-codex-test-dynamique.md). Le choix esthétique reste ouvert.

## 2026-12-21 · ART-017 · Étude des mouvements du gilet

Sur la branche dédiée, [le lot de recherche](../../jade-modeling/recherche/hiver-v57/README.md) contient les sources découpées, le profil, le rig exporté et trois réglages de physique. L’objectif est de séparer la réponse des brins du mouvement du tricot. Aucun changement de comportement dans l’application. Les paquets de recherche restent isolés de la livraison v57.

Les risques concernent les jours sous la maille, les contours des poignets, le changement de carte de texture et la sensibilité à la cadence. La [passation et les contrôles](handoffs/2026-12-21-codex-hiver-dynamique.md) décrivent la vérification des attaches, des autres états et la relecture directe des trois manifestes. Le choix visuel et les tests en situation restent ouverts.

## 2026-12-21 · Jade 2.4.2 · Dressing sous les combles

Dans **Accueil → Décor**, le **Dressing** rejoint la chambre, le salon et la cuisine. Jade peut aussi s’y rendre à la demande. Des particules flottent sous son unique applique. Cette pièce sans fenêtre conserve ses couleurs par tous les temps.

Les sélecteurs Android et Web, le suivi des pièces et les instructions de Jade partagent ce nouveau choix. Le retour de la météo dans la chambre, la persistance du décor et le cadrage en paysage ont été vérifiés sur le Web. Le rendu sur téléphone reste à valider. [Changements et contrôles](handoffs/2026-12-21-codex-dressing.md).

## 2026-12-21 · Jade 2.4.1 · Navigation et apparence

Chat passe juste après Accueil sur Android et dans le salon Web. Dans Config, on choisit directement une coiffure et une tenue pour le r21. **Longs ébouriffés**, **Carré fleuri** et **Cozy hiver** gardent les identifiants des choix précédents.

Les menus Android et Web, le catalogue des tenues et les instructions de Jade reprennent ces noms. Le cas d’un ancien choix r20 a été vérifié sur le Web, ainsi que les huit combinaisons de coiffure et de tenue. Sur Android, la mise à jour sur un téléphone déjà associé reste à vérifier. [Fichiers et contrôles](handoffs/2026-12-21-codex-navigation-apparence.md).

## 2026-12-20 · Jade 2.4.0 · Tenue d’hiver

**Gilet sauge et flanelle** rejoint le menu des tenues. Le gilet en maille, le pantalon à carreaux et les chaussons suivent les mouvements de Jade. Le nœud et les deux pans du gilet bougent avec le corps. La robe verte reste le choix initial et les tenues précédentes gardent leurs proportions.

## 2026-12-20 · Jade 2.3.4 · Bras et mains

Sur les quatre tenues, les bras de Jade sont raccourcis de 6 % de l’épaule au poignet et les mains réduites de 10 %. Les épaules, les manches et le dessin des doigts sont conservés. Le modèle v56 devient la référence des prochaines tenues.

## 2026-12-20 · Jade 2.3.3 · Manches de la robe gothique

La dentelle suit le haut du bras de chaque côté. Le bouffant reste en place et le bord du corsage est net sous les manches. Les bras communs, la robe verte, la parure et la variante Local conservent leur dessin.

## 2026-12-20 · Jade 2.3.2 · Raccords des quatre tenues

Les quatre tenues utilisent les mêmes bras et mains. Le haut des bras reste entier sous les manches gothiques. Les ombres imprimées sous les mèches sont retirées des épaules. La robe verte reprend les jambes de la parure et retrouve ses deux souliers complets. Elle reste sélectionnée par défaut.

## 2026-12-20 · Jade 2.3.1 · Raccord du cou et des épaules

Avec la parure, la robe gothique et la variante Local, deux petites traces sous les mèches disparaissent. La peau du corps reprend les tons de la robe verte pour adoucir la démarcation sous le visage. La robe verte reste inchangée avec les deux coiffures.

## 2026-12-20 · Jade 2.3.0 · Menu déroulant et disponibilité sur le PC associé

L’application présente les robes dans l’ordre alphabétique, puis Sous-vêtements et, lorsque le PC le propose, Local. Le choix public persiste. L’application quitte la tenue privée en cas de perte de contact et revient au dernier choix public à l’ouverture. [Conditions de disponibilité, contrôle du modèle et essais](handoffs/2026-12-20-codex-tenue-locale.md). Android passe au code 9. Le paquet et le modèle public gardent leurs identités. La 2.2.1 a été proposée sur le canal privé après ses vérifications.

## 2026-12-20 · Jade 2.2.1 · Parure r21 v52

Le modèle actif reprend la [parure approuvée](handoffs/2026-12-20-codex-parure-v52.md) sur quatre panneaux. L’export SDK 5.0 change le MOC3 et la cinquième texture. Le cache mobile identifie les deux nouveaux fichiers. La recette Web contrôle aussi le retour en parure après un rechargement. Le manifeste Android passe au code 8 avec le même nom de paquet.

## 2026-12-20 · Jade 2.2.0 · Une seule application

Après la fusion `e731802`, le paquet signé testé a été proposé depuis le profil privé. Les guides de coordination et les [consignes du propriétaire](../../AGENTS.md) prévoient la suppression des branches de travail immédiatement après intégration. Le contrôle des dépôts Jade et Lab retrouve seulement `main` et `develop`. Les répertoires de travail liés et les deux historiques restent disponibles.

Le propriétaire demande que toutes les branches rejoignent `develop` et que chaque version y soit intégrée avant la mise à disposition dans Jade. [Intégration et contrôles](handoffs/2026-12-20-codex-jade-unifiee.md). Le manifeste Android passe au code 7. Le choix de tenue de `SettingsPage` et `JadeSession` coexiste avec le panneau des mises à jour, les gestes et l’éclairage AR. Le nom du paquet et la lignée de signature restent les mêmes. Une installation peut interrompre Jade, selon le choix du téléphone. Les vérifications portent sur le catalogue, les tests Android et la continuité avec la version diffusée. Les guides Android et la consigne de livraison sont actualisés.

`android/jade/check_delivery.py` vérifie le contenu r21 et le téléchargement repris en deux parties depuis le profil de livraison. Les tests de `tests/test_jade_android_delivery.py` couvrent aussi le cas où l’APK ou l’offre change. Sur Android 13 émulé, la 2.2.0 signée a remplacé la 2.1.0 sans créer de seconde application.

## 2026-12-20 · ART-017 · Choisir la tenue de Jade r21

Le [lot des tenues Live2D](handoffs/2026-12-20-codex-tenues-live2d.md) ajoute un choix manuel dans Config, indépendant de la coiffure. La robe verte est la valeur initiale. La sélection est conservée sur l’appareil.

## 2026-12-20 · DEV-121 · Retrouver un échange et son dernier état

Une question sur un sujet précis pouvait rappeler la discussion la plus récente, même sans rapport. Un « oui » sans le nom du projet pouvait aussi disparaître. [La reprise du fil](handoffs/2026-12-20-codex-fil-conversations.md) rapproche les citations de l’interlocuteur et de Jade, garde les corrections dans l’ordre et distingue pistes, choix et questions à éclaircir. Elle s’appuie sur les échanges déjà conservés. Le dialogue et GPT-Live disposent des mêmes repères. Aucune modification du schéma, des durées de conservation ni de l’application Android.

## 2026-12-20 · Éviter les refus locaux lors des recherches et lire Google

Le [diagnostic des délégations GPT-Live](handoffs/2026-12-20-codex-contexte-web-dynamique.md) a identifié une limite locale atteinte même après une recherche réussie. Le contexte des tours avec outils peut désormais atteindre 65 536 unités. Les résultats très longs restent consultables par portions et les anciennes lectures cèdent la place en premier. La sélection de mémoire initiale reste stable. Les tours complexes peuvent consommer plus de jetons d’entrée.

La recherche lit les résultats Google, les valeurs des convertisseurs et les liens dans un navigateur dédié. En cas de blocage, Jade identifie le moteur de secours. [Procédure de reprise](../handbook/INSTALLATION.md#vérification-google-sur-le-pc). Le lecteur suit les transitions JavaScript, le défilement progressif et les cadres. Le raccourci GitHub `jade` identifie le bon compte pour lister les dépôts. Contrôles sur le PC et tests hors ligne du dialogue, de la lecture et des délégations vocales. Cette évolution concerne `develop`.

## 2026-12-20 · Validation du lecteur Web et mise à jour de main

Le propriétaire a validé le fonctionnement de la [lecture Web en GPT-Live](handoffs/2026-12-20-codex-lecture-web.md#validation-du-propriétaire) sur `5a9600c`. REC-072 passe à Done. Cette livraison reprend tous les changements de `develop` depuis `1e74288` et la clôture documentaire. Les prochaines évolutions se poursuivent sur `develop`. [Historique des versions de référence](../handbook/BRANCH_MAINTENANCE.md).

## 2026-12-20 · Conserver les préférences vocales lors d’une lecture

DEV-113. Sur le scénario Discord avec un profil chargé, la consigne Web fixe évinçait des préférences supervisées. `live_bridge.py` l’expose seulement si le lecteur est actif et peut la déplacer, entière, dans le bloc des outils. Le scénario sur les deux canaux vérifie maintenant le lecteur actif, le profil complet et les mentions uniques du Web, de la météo et du trading. [Passation](handoffs/2026-12-20-codex-lecture-web.md).

## 2026-12-20 · Visuels, recherche locale et suivi de pages

DEV-117 à 119. Le paquet `web_reader` ajoute l’observation des graphiques, les commandes CLI et MCP et une veille explicite, sans inférence de fond. La configuration et `web_providers` proposent SearXNG sur le PC, installable par `tools/jade_install_searxng.py`. Le lecteur allège son menu initial, le gestionnaire de contexte préserve les paires d’appels, le filtrage des lignes de code compactes a été corrigé. Les erreurs et annulations sont tracées. L’OCR est approximatif, les pages dynamiques peuvent rester partielles et les services de recherche peuvent limiter leurs réponses. [Fonctionnement](../architecture/LECTURE_WEB.md) et [preuves](handoffs/2026-12-20-codex-lecture-web.md).

## 2026-12-20 · PDF, études et dépôts

DEV-114 à 116, `develop`. Le lecteur isole l’extraction PDF, reprend une étude à la dernière synthèse confirmée et rapproche des sources datées. `web_reader/github.py` accède en lecture aux versions publiques de GitHub. `documents.py` précise l’encodage des PDF français. Les documents longs peuvent coûter plusieurs appels du modèle courant. Les PDF sans texte et les résultats Git tronqués sont signalés. [Preuves et limites](handoffs/2026-12-20-codex-lecture-web.md).

## 2026-12-20 · Lecteur Web sur le PC

DEV-111 à 113, `develop`. Les extraits de recherche ne suffisent pas à vérifier un lien. Le paquet `src/jade_runtime/web_reader`, les dépendances Poetry, `config.py`, `diagnostics.py`, `main.py` et les adaptateurs de recherche, dialogue, réponses et Live ajoutent la lecture paginée et un navigateur à la demande. Les pages dynamiques peuvent rester partielles. Les tests de lecture et de délégation couvrent cache, accès sans recherche, navigation, interruption du flux par une annonce et fermeture de Chromium. [Vérifications et limites](handoffs/2026-12-20-codex-lecture-web.md).

## 2026-12-20 · Jade pour Android 2.1.0

En AR, Jade apparaissait sombre sur Android. `ArRenderer` rétablit la conversion des couleurs pour l’écran. `relight.py` adapte les matériaux et les normales dans l’APK. `CameraLight`, `LightProbe`, `RoomLight`, `ArLighting` et `ContactShadow` font réagir le visage, les plis et l’ombre au sol à la lumière estimée sur le téléphone. La direction reste approximative si la source sort du champ.

Le téléchargement seul obligeait à retrouver le fichier. `AppUpdates`, `ApkInstaller`, `JadeApi` et le manifeste ajoutent l’installation depuis Jade, la reprise après coupure et une option automatique dès Android 12. Android peut exiger une confirmation et fermer l’application. La 2.0.1 nécessite encore une ouverture manuelle du fichier.

Branche `codex/jade-android-lumiere-maj` · [Mode d’emploi](../../android/jade/README.md#mises-à-jour-depuis-jade) et [essais sur Android 13 émulé](handoffs/2026-12-20-codex-android-lumiere-maj.md). Comparaison des rendus, 12 trajets simulés, refus des fichiers invalides et remplacement sur place vérifiés. Lumière, autonomie et installation sur Redmi à valider.

## 2026-12-20 · Jade pour Android 2.0.1

Le double appui bascule le plein écran en 2D et en 3D. Le micro et la pastille Live reviennent au bleu en veille. Une secousse brève fait réagir r21. **Config → Comptes associés** indique si le PC reconnaît déjà le compte Discord.

Dans la vue caméra, Jade garde son orientation lorsque tu tournes autour d’elle. Ses yeux peuvent te suivre et sa respiration se prolonge jusque dans les mains et le tissu. [Mise à jour de l’application](../../android/jade/README.md) et [essais sur émulateur et scènes simulées](handoffs/2026-12-20-codex-android-gestes-live-ar.md).

## 2026-12-20 · Jade pour Android 2.0.0

[Une seule application Android](../../android/jade/README.md) dessine r21 et les trois pièces, gère les réglages, le plein écran, la conversation et l’AR avec les API natives. Le téléphone associé télécharge l’APK et ouvre sa session sans saisir de code. Le salon web reste disponible séparément. [Décisions, vérifications et limites](handoffs/2026-12-20-codex-android-natif.md).

## 2026-12-16 · Jade pour Android 1.0.0

Un seul [APK privé](../../android/jade/README.md) pour le salon, le micro, les rappels, les pièces jointes, le widget et les réglages. La version 1.0.0 met à jour le compagnon 0.1.0. La scène et les échanges restent ouverts dans Jade pendant la navigation. [Décisions et vérifications](handoffs/2026-12-16-codex-android-jade.md).

## 2026-12-16 · Bilans locaux à la demande

Dans Config ou par la conversation, le propriétaire peut lancer un diagnostic des composants et un inventaire de la mémoire et du code. Les bilans se consultent sur les canaux associés, avec étapes confirmées, pause, reprise et annulation. Aucun appel IA pour exécuter un bilan.

[Utiliser les bilans](../handbook/USER_GUIDE.md#bilans-du-pc). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Réduire le travail audio et relier une phrase interrompue

La retranscription déjà reçue peut raccorder le début de la phrase au segment immédiatement disponible du même intervenant. Deux fragments maximum dans la limite de vingt secondes. Transcription inchangée pour une vraie stéréo, canal mono unique si duplication exacte et réduction du silence numérique final. La conversion GPT-Live conserve le même filtre avec une voie accélérée via NumPy lorsqu’il est présent.

DEV-096, DEV-104 et DEV-106. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Lire une capture sur le PC depuis le Chat

Le lecteur local estime les couleurs et lit le texte d’une image choisie sur le téléphone. La première lecture ne fait aucun appel au modèle. Une deuxième action prépare un brouillon modifiable avec l’extrait et la question, sans envoi automatique ni écrasement du texte en cours.

DEV-033 à 035. [Mode d’emploi](../handbook/USER_GUIDE.md#lire-une-image-sur-le-pc). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Compatibilité du reçu vocal

Le reçu de lecture Discord garde son point d’entrée historique avec une indication de dialogue facultative. Les lecteurs qui n’en fournissent pas peuvent confirmer la lecture comme auparavant.

DEV-076, REC-068. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Une réponse courte après une question de Jade

Dans le groupe Discord, Jade reconnaît une réponse directe à sa question livrée, même sans deuxième appel par son nom. Même personne, même salon et tour suivant uniquement. La fenêtre expire après 12 s à l’oral et 45 s à l’écrit. Un aparté ou une intervention d’un tiers la referme. Une résolution sans demande supplémentaire écarte la prise de parole spontanée. Les interventions ambiantes restent à 20 %.

DEV-076, REC-027, REC-035. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Saisons et regards dans les trois pièces

Le salon et la cuisine réutilisent les 96 paysages approuvés. L’image passe derrière les montants des 24 vitres supplémentaires. Lampes, sol et surfaces prennent une lumière distincte. Un repère du décor r21 peut recevoir un regard selon le déplacement et le zoom du modèle.

[REC-071](../backlog/02-RECETTE.md). [Scène mobile](../handbook/USER_GUIDE.md#7-application-android-privée-jade). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Parties commentées et repères à revoir

Le propriétaire peut confier le score à Jade. Les participants consultent le classement, le déroulé et les repères suggérés. Les annonces faites dans les conversations existantes alimentent une feuille commune persistante sans écoute annexe.

[DEV-105](../backlog/01-DEVELOPPEMENT.md). [Exemples](../handbook/PARTIES.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Actions sur le PC et le téléphone

Jade peut signaler les ressources du PC, demander à Windows d’ouvrir les dossiers du projet et de sa documentation ou proposer un itinéraire et une playlist YouTube sur le téléphone. Les actions suivent la demande du propriétaire reconnu. Les liens ne s’ouvrent qu’au toucher et expirent en 90 secondes.

[DEV-069, 074 et 077](../backlog/01-DEVELOPPEMENT.md). [Exemples et limites](../handbook/ACCES_MOBILE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Jade observe ses canaux à la demande

Une question sur la disponibilité des canaux peut déclencher `runtime_health` avec `target=channels`. Les réponses indiquent l’heure, les connexions réelles, la lecture Discord, le choix Live ou classique, les motifs de repli et les états micro et session mobile. Le diagnostic général inclut la même observation.

[DEV-038](../backlog/01-DEVELOPPEMENT.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Reprise du fil et observations tardives

Une reprise par canal conserve le dernier échange observé dans les 24 heures et jusqu’à deux notes du même interlocuteur. Pour les rattacher, Jade exige une origine de message commune ou deux termes de sujet partagés. Les mentions techniques de diffusion restent visibles sans peser dans le choix du sujet.

[REC-070](../backlog/02-RECETTE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Reprendre un sujet sur le bon support

Jade peut consulter le fil de son interlocuteur sur le support demandé et retrouver une décision ou une question ouverte, sans recopier une session ni exécuter ses anciennes actions. Le ton peut suivre le dernier échange correspondant tant qu’il reste actif. La recherche française rapproche les accents et écarte les liens fondés sur le seul prénom et le canal.

[DEV-070, 071 et 088](../backlog/01-DEVELOPPEMENT.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Revenir à une version de recette qui démarre

Le Run PyCharm mémorise deux révisions propres de develop après ouverture effective du salon. La configuration mobile et la page de secours proposent de reprendre la précédente. Le moteur de repli utilise un export éphémère, sans changer de branche ni modifier les données.

[Procédure et limites](reference/REMOTE-PYCHARM-CONTROL-20261123.md#reprendre-la-version-précédente-de-develop). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Clôture des longues conversations Live

Le mobile et Discord enregistrent les échanges Live par lots ordonnés de 16 au maximum. Chaque lot conserve la même personne et le même fil. Après écriture en mémoire, une transaction du journal confirme les paires et inscrit les éventuels candidats à la curation. Une reprise conserve les identifiants.

[DEV-083](../backlog/01-DEVELOPPEMENT.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Compagnon Android de recette

Config → Jade pour Android propose l’APK signé quand le profil privé du poste en contient un. Le client ouvre le salon dans le navigateur habituel et ajoute un widget, des raccourcis et un brouillon depuis le partage Android.

[Installation et reconstruction](../../android/jade/README.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Relevé des dépenses et continuité Discord

Si une connexion tombe pendant le relevé OpenAI, Jade peut relire une fois la même page dans les 18 secondes prévues pour le rapport. En Live, l’intervalle entre deux contrôles tient compte du temps de lecture.

[DEV-104](../backlog/01-DEVELOPPEMENT.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Reconnexion avec Authenticator

La première association se fait sur le PC. Un code à six chiffres ouvre ensuite le salon sur un autre navigateur personnel. La reconnexion est facultative. Le téléphone et le PC peuvent révoquer les accès associés.

[Installation et récupération](../handbook/ACCES_MOBILE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Regard et éclairage de la Jade 3D

En AR, le regard suit le téléphone de face, la tête accompagne la parole et le modèle reprend la lumière de la pièce. Deux ombres de contact relient ses pieds au sol. Le cap, la position et les gestes choisis restent prioritaires.

[Suivi AR](../architecture/JADE_3D_AR_LITE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Dernier échange et fin de lecture mobile

La PWA signale la réception du texte et, séparément, la fin de lecture d’une réponse classique. **Chat → Dernier échange** affiche la meilleure preuve connue pour chaque réponse, y compris si elle est déjà visible. Le suivi couvre HTTP JSON, le flux NDJSON et le micro WebSocket.

DEV-028, DEV-086 et DEV-107. [Protocole](../architecture/INTERACTION_ROUTING.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

Pour le relevé mensuel OpenAI, le délai réseau passe de 8 à 16 s avec 18 s partagées entre pages, dans la fenêtre de collecte de 20 s. Les autres sources et les critères d’entrée en Live restent inchangés.

## 2026-12-16 · Même paquet Live2D r21 sur Windows et téléphone

Windows charge les dix paires de mouvements du r21 v50.1 avec le repos natif et la bouche pilotée par l’audio. Le préflight et la PWA partagent la validation des ressources. Le téléphone migre l’ancien choix du modèle une seule fois et peut conserver les cinq fichiers binaires de la livraison publique.

DEV-001 passe à REC-067. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Export des sous-titres

La liste des fichiers copiés inclut `captions.js`. Le contrôle du paquet isolé a détecté son absence avant le déploiement.

## 2026-12-16 · Sous-titres de la voix mobile

Dans Config → Sous-titres de Jade, une option mémorisée sur le téléphone affiche de courts segments au-dessus du micro. Le mode classique suit les fragments joués dans Web Audio. Le Live rapproche les transcriptions de la session et l’activité de la sortie WebRTC. Aucun appel de transcription, de voix ou de dialogue supplémentaire.

[Guide mobile](../handbook/USER_GUIDE.md#lire-les-paroles-de-jade). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Notre histoire et les préférences passées

Jade peut consulter les jalons de son histoire commune avec Goldaj, leurs sources et ses anciens goûts. Un classement sur demande pointe vers une mémoire partagée N2 ou N3 existante. Les dates d’événement partielles ou inconnues restent distinctes des dates d’enregistrement. La suppression ou l’expiration de la source retire le jalon de la consultation.

[Guide de la chronologie](../handbook/USER_GUIDE.md#notre-histoire-et-les-changements-davis-de-jade). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Retrouver une réponse mobile après une coupure

Dans Chat, **Dernier échange** consulte le dernier tour mobile enregistré dans les 24 h. Le brouillon et le micro restent inchangés. La lecture indique l’état connu, y compris si la diffusion Live a été interrompue. Elle ne renvoie ni demande, ni voix, ni action.

[Mode d’emploi](../handbook/USER_GUIDE.md#retrouver-la-réponse-après-une-coupure). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Suivi des outils et des délégations

Dans Config → Suivi du contexte → Mesures et coût, Jade distingue les jetons observés, les relevés incomplets, les demandes d’outils, les recherches envoyées et réutilisées, les crédits web connus, les durées d’activité et de veille du Live et les délégations confiées au dialogue ou écartées. Une recherche déjà réussie dans le même tour peut être relue sans nouvel appel.

[Lecture des mesures](../architecture/GESTION_CONTEXTE.md#lire-le-coût-dun-échange). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Réservations Live concurrentes sur disque occupé

Au moment de la réservation Discord, la transaction SQLite peut attendre une seconde au lieu de 250 ms pour relire la part engagée par une autre session. Un échec journalise le code de la base et maintient le repli classique.

[Politique Discord](../../src/jade_runtime/discord_live_policy.py). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Temps libre dans la chambre, le salon et la cuisine

Après 75 secondes de calme, Jade reprend sa lecture, son croquis ou sa pause thé dans la dernière pièce confirmée. L’objet garde sa progression entre les visites. Une conversation l’interrompt et Jade peut dire ce qu’elle faisait, y compris en Live.

[Temps libre de Jade](../architecture/JADE_3D_AR_LITE.md#temps-libre-de-jade). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Requêtes préparatoires du carnet sur Windows

Le test HTTP du carnet envoie une requête OPTIONS sans corps. Il attend aussi le refus avant de transférer le corps quand les en-têtes ou la charge suffisent à la décision.

[Contrat HTTP du carnet](../../tests/test_jade_relay.py). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Regard et gestes volontaires sur r21 et en AR

Jade peut diriger les yeux, acquiescer, secouer la tête ou relâcher les épaules. `body_motion` superpose un regard, un geste de tête et une posture aux intentions et à la voix. Le serveur distingue la demande, le rendu confirmé, une interruption et une livraison incertaine. Les écrans inactifs ne rejouent rien au retour. L’application réduit aussi la cadence au repos et évite de relire toutes les animations à chaque fichier de r21 demandé.

[Protocole des gestes et des rendus](../architecture/JADE_3D_AR_LITE.md#gestes-volontaires-de-jade). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Recherches versionnées et registre des prédictions

Jade peut consulter le code du client, le backlog et les textes versionnés, identifier les ajouts et retraits, conserver des prédictions explicites et réviser un verdict sans effacer l’original. Toutes les actions sont accessibles depuis le registre commun. Jade relit aussi l’origine privée du carnet après un redémarrage dans une fenêtre PyCharm déjà ouverte. REC-063 à REC-065 restent à vérifier en conversation.

[Mode d’emploi](../handbook/SOURCES_ET_HYPOTHESES.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Carnet de secours à la demande

DEV-043 avance avec le [carnet de secours](../../ops/jade-notes/README.md). Activer le secours depuis Config sur le téléphone. Si le PC devient inaccessible, le téléphone peut conserver des brouillons de messages et de rappels via le réseau privé puis les reprendre dans le salon. Un seul moteur répond.

Pas de dépense additionnelle. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Position à la demande et projets dictés

Jade peut demander une localisation ponctuelle dans le fil mobile. Elle sait aussi reprendre une discussion pour comparer des hypothèses ou rédiger un projet éditable avec titres et listes. La décision appartient au modèle dans le tour existant.

Les données de localisation des essais sont fictives. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Humeur du fil, phrasé et suivi du vocal Discord

Les réponses diffusées peuvent nuancer le ton du tour suivant. Friponne reçoit un jeu de voix par intention sans toucher au débit. Config → Suivi Discord distingue la préférence activée, la disponibilité réelle et la raison du repli classique.

[Détails du contexte](../architecture/GESTION_CONTEXTE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Choisir la pièce de Jade

La chambre, le salon et la cuisine sont accessibles par la même décision que la coiffure. Un choix au sélecteur prime sur une réponse réseau antérieure. Le mobile confirme un changement après chargement du décor, sans relancer le micro.

Le choix passe par `room_set`, l’observation par `body_state`. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Rappel par échange et évolution des préférences

Les résumés peuvent retrouver la conversation dont ils proviennent malgré un vocabulaire différent. Une allusion courte peut reprendre le fil précédent. Les avis contradictoires datés restent visibles.

[Méthode](../architecture/GESTION_CONTEXTE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Fin de phrase et délais vocaux

Sur Discord classique et avant l’admission Live en groupe, une phrase nette peut se terminer après 380 ms de silence, ou 440 ms sur fond sonore. Une hésitation, une voix faible ou une phrase très courte conservent 500 ms. Jade garde jusqu’à 60 ms de début de syllabe. Couper son micro conclut le tour de la seule personne concernée. Les adresses aux autres participants sont distinguées des appels directs à Jade, les interventions spontanées restent à 20 % par défaut.

Entrées dans `voice_turns.py`, `discord_voice.py` et `group_context.py`. Durées partagées entre `main.py`, `speech_limits.py`, `output.py`, `early_speech.py` et `mobile_gateway.py`. Risque résiduel de segmentation prématurée sur une pause inhabituelle. [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Règles et mémoire pendant la conversation Live

Jade peut consulter le registre de style avec un filtre et des pages de huit règles, même quand les consignes vocales sont pleines. Les délégations appliquent les changements sans plafond arbitraire de quatre corrections. Les écritures Live distinguent succès, attente et échec. La délégation suivante relit les souvenirs persistés pendant la session. Une expression exacte passe avant une correspondance partielle plus récente.

Fichiers principaux dans `src/jade_runtime` pour le pont Live, les actions, le dialogue et la mémoire. Pas de migration. La taille des consignes reste bornée. [Détails](../architecture/GESTION_CONTEXTE.md). [Décisions et vérifications](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Réunir les contributions locales et le suivi AR

L’ancrage AR a rejoint `develop` après les contrôles de mouvement. Les outils Python d’atlas r21 de `jade-modeling/tools` et leurs notes ont été retrouvés dans les anciens espaces locaux. Les commandes de contrôle et de reconstruction chargent leurs dépendances. Les anciens exports restent hors de la version courante. L’acceptation AR en mouvement reste à réaliser sur téléphone. Voir [passation et retour arrière](handoffs/2026-12-16-codex-evolution-jade.md).

## 2026-12-16 · Suivre la pièce quand on s’approche de Jade

Le propriétaire observe que Jade se déplace avec le téléphone. `ar-lite-worker.js` suit les détails du sol et les repères du décor dont il a pu estimer la distance. `ar-lite-core.js` et `ar-lite.js` associent la pose, l’image affichée et le toucher au même instant. Le bandeau indique la distance horizontale estimée jusqu’à Jade. En cas de perte il invite à retrouver le sol. La position et le cap de Jade restent ceux du placement.

La [recette](../../jade-modeling/3d/qa/RECETTE.md#tester-lancrage-du-salon-ar) vérifie aussi la silhouette rendue à deux distances, l’effet des retards entre capteurs et images et la reprise de la caméra. Le [bilan J3D-07 et J3D-10](handoffs/2026-12-16-codex-jade-presence-ar.md) donne les résultats sur scènes de synthèse et vidéos publiques. La mesure sur le téléphone reste ouverte.

## 2026-12-16 · Doublure et coutures de la robe en AR

La [PR 78](https://github.com/goldaj/jade-vtuber/pull/78) complète la robe visible dans le salon. Une doublure continue remonte des festons à la ceinture. La culotte et les jambes partagent leurs sommets. Le patron, les plis et le liseré sont modifiables dans [l’atelier 3D](../../jade-modeling/3d/README.md). Le salon charge le nouvel export par son empreinte dans `mobile_gateway.py` et `mobile_web/salon.html`.

Blender vérifie les trois coutures. Le lecteur de test vérifie l’opacité, les surfaces fermées et les appuis du modèle animé. Sur les 36 cadrages de contrôle, le changement de couleur extérieur ne dépasse pas un niveau sur 255. L’essai du tour complet sur sol simulé passe. Le suivi et la chauffe en pièce réelle restent à mesurer sur le Redmi. [Vérifications et reprise](handoffs/2026-12-16-codex-jade-doublure.md)

## 2026-12-16 · Jade 3D, du portrait r21 au tour complet

Pour que Jade garde ses traits dans les deux profils et de dos, [l’atelier 3D](../../jade-modeling/3d/README.md) reconstruit le visage, les mèches, la robe, les mains et les souliers. Les modules `art/`, `motion/` et `viewer/` du modèle partagent la nouvelle peinture, les expressions et les attaches du drapé. `mobile_gateway.py` et `salon.html` désignent le même GLB. Le lecteur livré dans `ar-lite-renderer.js` conserve le placement fixe et la respiration.

Les contrôles locaux couvrent le GLB reconstruit, les 21 clips, les contacts de la robe, la fermeture des yeux et des lèvres, le salon sur sol simulé et la revue hors ligne. Le workflow `jade-model-3d.yml` reprend les contrôles de mouvement. Le coût graphique, la qualité des contours et le suivi optique restent à confirmer sur le Redmi. [Mesures, images et limites](handoffs/2026-12-16-codex-jade-portrait-ar.md)

## 2026-12-15 · Jade 3D respire sur place

Le [modèle de travail AR](handoffs/2026-12-15-codex-jade-respiration-ar.md) sépare les manches du buste et prolonge la peinture de la robe derrière les bras. Le souffle de Jade r21 se répartit entre le ventre, les côtes, les épaules et le cou. Les gestes de conversation le laissent continuer. Le bassin et les semelles restent fixes. Un toucher déplace toujours Jade dans le salon. La validation visuelle sur téléphone reste ouverte.

## 2026-12-13 · Réponses plus détaillées à la demande

Le contrat de `dialogue.py` et `live_bridge.py` garde les échanges ordinaires courts et laisse Jade développer jusqu’à environ 240 mots si utile. `config.py` et `context_budget.py` portent le plafond initial de sortie Responses de 2 048 à 4 096 jetons sans augmenter le budget total. Les entrées indispensables peuvent récupérer le supplément.

`speech_limits.py` harmonise les durées de synthèse et de lecture dans `main.py`, `realtime_tts.py`, `pitch_shift.py`, `discord_pcm.py` et `discord_voice.py`. `twitch_irc.py` envoie la suite des réponses au lieu de les couper après 430 caractères.

Risques de coût, délai et place réduite pour les éléments facultatifs sur un tour chargé. Vérifications par simulations de dialogue, délégation, ouverture Live, lecture PCM et WAV, découpage IRC et charge du contexte. [Preuves et limites](handoffs/2026-12-13-codex-longueur-reponses.md)

## 2026-12-13 · Contexte et rappel pondéré sur develop

Le lot issu de `35d5573` réserve la place de la réponse et recontrôle les requêtes à chaque appel d’outil. Les échanges anciens alimentent une synthèse locale. Les corrections supervisées et les guides sont sélectionnés selon le sujet. L’ouverture Live conserve les deux plafonds locaux et les corrections en délégation sont bornées.

DEV-091 passe en [REC-057](../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré). Les signaux de rappel distinguent chargement, consultation, utilisation probable et avis. La recherche multilingue et le compteur local sont facultatifs. **Config → Suivi du contexte** présente les choix, mesures et avis.

Les 24 cas historiques donnent 22 souvenirs attendus retrouvés sans ajout erroné, avec et sans l’index. Sur un autre jeu de 12 reformulations, le rappel dans les trois premiers passe de 3 à 10. Les temps et tailles mesurés sont locaux. [Passation et limites](handoffs/2026-12-13-codex-contexte.md) · [Flux et budgets](../architecture/GESTION_CONTEXTE.md)

## 2026-12-12 · Diagnostic de la passerelle mobile

Le test des longues consignes utilise la même personnalité fictive dans le dépôt et dans l’export de démonstration.

La passerelle ferme proprement les connexions de vérification qui n’envoient aucune requête HTTP. La console et le fichier de session montrent la cause des erreurs HTTP, de traitement et de lecture audio, y compris en mode classique et duplex. [Suivi](handoffs/2026-12-12-codex-ouverture-live.md#passerelle-mobile)

## 2026-12-12 · Suivi d’usage Live sous Windows

Quand le fuseau Paris est absent, Jade mémorise ce constat pour la durée du processus. Le calcul du relevé Live ne relance plus une recherche sur disque par horodatage. Le calendrier de repli et les données de consommation restent inchangés. [Mesures](handoffs/2026-12-12-codex-ouverture-live.md#suivi-dusage-sur-windows)

## 2026-12-12 · Diagnostic des erreurs GPT-Live

La console et le journal de session donnent maintenant la tâche mobile en échec, la trace et les causes Python, ainsi que le détail des erreurs de transport et des refus du fournisseur sur Discord et mobile. Les clés et mots de passe restent masqués. [Vérifications locales](handoffs/2026-12-12-codex-ouverture-live.md#résultats-et-diagnostics-locaux)

## 2026-12-12 · Ouverture de GPT-Live sur Discord et mobile

Le calcul des consignes inclut désormais le profil vocal, les intentions, le débit supervisé et les consignes Discord avant de répartir le contexte. Lorsque les consignes dépassent la limite locale, Jade transfère des descriptions d’outils entières dans le contexte technique de la même session. Les deux canaux gardent la personnalité, le profil vocal et les préférences du cas reproduit. [Diagnostic et tests](handoffs/2026-12-12-codex-ouverture-live.md)

## 2026-12-12 · Fenêtre et éclairage de la chambre

Les 96 illustrations approuvées remplacent le voile météo de la chambre. Dans `mobile_web/`, `bedroom-exterior.js` recompose les 19 vitres et `bedroom-light.js` éclaire la pièce. Le HTML, les styles, le chargement après connexion et la boucle de mouvement utilisent les mêmes repères. La passerelle et l’export incluent les WebP dérivés par `scripts/build-bedroom-exteriors.ps1`. Le téléphone demande une vue à la fois. `room-world.js` distingue désormais observation et dessin chargé. Les contrôles portent sur les 96 rendus, les bords, les transitions, le repli, les trois pièces, l’export et les réponses tardives. Les performances Android avec le r21 restent à observer. [Détails et animations](handoffs/2026-12-12-codex-exterieurs-chambre.md#intégration-dans-la-chambre)

## 2026-12-12 · Extérieurs approuvés de la chambre en automne et en hiver

Sur `develop`, les 48 PNG approuvés d’automne et d’hiver complètent les 96 originaux de `jade-modeling/assets/scenes/bedroom/exterior/`. Le manifeste, la provenance et la passation recensent les sources. Les tailles et empreintes SHA-256 concordent avec la galerie, le ZIP et les pointeurs Git LFS. Les 419 entrées du manifeste passent le contrôle des ressources. L’archivage conserve les originaux pour le montage. Surveiller le léger décalage de la lune entre deux nuits d’hiver et les précipitations fixes au passage à l’animation. [Accord et références](handoffs/2026-12-12-codex-exterieurs-chambre.md#sixième-lot--automne-et-hiver)

## 2026-12-12 · Extérieurs approuvés de la chambre en été

Après l’accord du propriétaire sur les six météos aux quatre moments, les 24 PNG d’été rejoignent les références du printemps sur `develop` dans `jade-modeling/assets/scenes/bedroom/exterior/summer/`. Le manifeste, la provenance et la passation recensent les originaux. Les tailles et empreintes SHA-256 concordent avec la galerie, le ZIP et les pointeurs Git LFS. Le contrôle des ressources passe sur 371 entrées. L’application reste inchangée. Au montage, isoler les filets de pluie peints pour éviter les gouttes immobiles. [Approbation et sources](handoffs/2026-12-12-codex-exterieurs-chambre.md#cinquième-lot--été-aux-quatre-moments)

## 2026-12-12 · Extérieurs approuvés de la chambre au printemps de nuit

Les six PNG de nuit complètent les 24 références approuvées du printemps dans `jade-modeling/assets/scenes/bedroom/exterior/spring/`. Leurs empreintes et leurs tailles correspondent aux fichiers ImageGen et au manifeste. Le montage et les animations restent à réaliser. Le propriétaire examinera les 24 vues d’été ensemble. [Approbation et sources](handoffs/2026-12-12-codex-exterieurs-chambre.md#quatrième-lot--printemps-de-nuit)

## 2026-12-12 · Extérieurs approuvés de la chambre au printemps le soir

Les six vues du soir approuvées sont archivées en PNG Git LFS. Leurs tailles et leurs empreintes correspondent aux originaux ImageGen. La série se poursuit avec les six météos de nuit. [Approbation et sources](handoffs/2026-12-12-codex-exterieurs-chambre.md#troisième-lot--printemps-le-soir)

## 2026-12-12 · Extérieurs approuvés de la chambre au printemps le matin

Les six vues de l’aube approuvées sont archivées en PNG Git LFS aux côtés des références de journée. Les empreintes et tailles correspondent aux originaux ImageGen. Le prochain lot couvre les six météos du soir. [Approbation et sources](handoffs/2026-12-12-codex-exterieurs-chambre.md#deuxième-lot--printemps-le-matin)

## 2026-12-12 · Extérieurs approuvés de la chambre au printemps en journée

Les six dessins approuvés sont conservés en PNG Git LFS dans `jade-modeling/assets/scenes/bedroom/exterior/spring/`. Le manifeste donne leur taille et leur SHA-256, vérifiés contre les originaux ImageGen. Ces références guident les vues du matin. Le montage et les animations de fenêtre feront l’objet d’une étape distincte. [Approbation et sources](handoffs/2026-12-12-codex-exterieurs-chambre.md)

## 2026-12-11 · Pointes de la frange de Jade en AR

Le bas de la frange reprend la peinture du portrait sur huit mèches effilées. Leur longueur règle la flexion pendant les rotations de tête. [Comparaison au dessin, vues tournées et mouvement](handoffs/2026-12-11-codex-jade-frange-ar.md)

## 2026-12-11 · Joue et commissure de Jade en trois-quarts

La sculpture réunit la joue et le côté de la bouche sur une courbe continue. Les captures du salon comparent le résultat dans les deux sens, au repos et en parole. [Comparaison et passation](handoffs/2026-12-11-codex-jade-joue-ar.md)

## 2026-12-11 · Regard de Jade au trois-quarts dans le salon AR

L'orbite et le coin externe de l’œil ont été repris sur la branche AR. Les gros plans du modèle animé comparent l'œil proche et l'œil éloigné au dessin, sous les deux angles du trois-quarts et en profil. [Passation et contrôle du regard](handoffs/2026-12-11-codex-jade-yeux-ar.md)

## 2026-12-11 · Bas du visage de Jade en perspective

Les bas-joues et le dessous du menton ont été repris sur la branche AR après une capture du téléphone. La revue compare le GLB animé dans le moteur du salon à caméra fixe, de face, en plongée et en rotation. Le résultat est proposé à la validation du propriétaire. [Captures et passation](handoffs/2026-12-11-codex-jade-mandibule-ar.md)

## 2026-12-11 · Placement tactile et tour de Jade 3D dans le salon AR

La branche AR remplace le gabarit du salon par le GLB animé. Le suivi local conserve la position et l'orientation choisies au toucher, compose la vue avec la caméra et garde Jade affichée lors d'une perte de texture tant que son emplacement reste dans le champ. La voix et les intentions du salon pilotent le visage et les gestes. [Passation et essais](handoffs/2026-12-11-codex-salon-ar-jade.md)

## 2026-12-11 · Profil et sculpture de Jade sur la branche AR

Le modèle de travail reçoit un crâne, des orbites et une mâchoire sculptés d’après les vues de Jade. Les mèches et les pavillons ont des sections en profondeur ; leur texture reste attachée au maillage pendant la rotation de tête. Les planches de comparaison et le contrôle en argile rendent visibles les écarts artistiques restants. [Passation](handoffs/2026-12-11-codex-jade-3d-profil.md) · [Recette indépendante](../../jade-modeling/3d/qa/PASSE_3.md)

## 2026-12-11 · Deuxième passe Jade 3D sur la branche AR

L'atelier rapproche l'épaisseur de la jupe et la largeur arrière de la coiffure et des oreilles de la planche de travail. Les raccords de mèches et leur peinture latérale suivent les volumes. Les iris, la ligne des lèvres et les paupières de refus sont articulés indépendamment. Les formes de frange et de pointes suivent les relevés du Core 2D.

Le GLB couvre les 30 paramètres utilisés par les 20 accents et l'idle. Les effets de visage de la PWA sont échantillonnés pour la présentation silencieuse. La CI vérifie la provenance et la cuisson sur la branche AR. Les essais sur téléphone et la parole en direct relèvent de l'intégration du personnage dans le salon. [Passation](handoffs/2026-12-11-codex-jade-3d-deuxieme-passe.md) · [Recette](../../jade-modeling/3d/qa/RESULTATS.md)

## 2026-12-11 · Premier modèle artistique Jade 3D sur la branche AR

L'atelier `jade-modeling/3d/` introduit le personnage éditable, le GLB à l'échelle provisoire de 1,30 m, les outils de reconstruction et de transfert r21, le lecteur de revue et l'adaptateur de projection AR Lite. Le natif a fourni les bornes de 52 paramètres et 99 maillages de dessin. Les compromis artistiques sur les angles latéraux, les canaux restant à transférer et les essais sur téléphone sont suivis dans le [rapport de recette](../../jade-modeling/3d/qa/RECETTE.md). [Atelier](../../jade-modeling/3d/README.md) · [Passation à Sol](handoffs/2026-12-11-codex-modele-jade-3d.md)

La planche de travail redessine le profil et le dos. Les atlas de peinture, les volumes et les repères UV restent éditables et reproductibles dans l'atelier. Une contre-épreuve mesure les silhouettes en hauteur normalisée. Un essai TripoSR indépendant documente la reconstruction depuis une seule vue. Le workflow `jade-model-3d.yml` télécharge le GLB livré via LFS, contrôle le transfert de mouvement, ses sources et la projection. Le contrôle documentaire a aussi retrouvé un défaut hérité de la PR : les liens de passation de DEV-092 se trouvaient dans la colonne des dépendances. Leur déplacement dans la colonne des vérifications rétablit le contrôle de cette table.

## 2026-12-10 — Correctifs de recette du POC AR Lite fixe

Après CI du premier commit : export privé des trois scripts, non-régression de la structure salon/micro et des secousses ; le toucher utilise l'image effectivement affichée. Drag/multitouch ignorés, nettoyage des surfaces caméra à OFF, diagnostics limités. Tests de sol synthétique avec 11 cm de variation verticale et de cycle de vie simulé (permission, annulation, arrêt, placement) ajoutés aux deux CI. [Passation](handoffs/2026-12-10-chatgpt-jade-3d-ar-lite-poc.md).

## 2026-12-10 — POC Jade AR Lite fixe, gabarit statique 1,30 m (branche dédiée)

Sur `feat/jade-3d-ar-lite` uniquement : bouton AR OFF/ON dans le salon PWA après authentification, caméra arrière, géométrie 3D rigide provisoire, centre/toucher sur sol supposé, repère fixe inspiré du portage V5 d'AR Pet (d0b4504). Calcul local dans un worker, perspective/translation/hauteur, références retenues, image appariée, masquage en perte de suivi ; aucune locomotion, ARCore, caméra serveur ni seconde application. Retour au décor, arrêt des ressources au changement de vue/auth/arrière-plan ; voix et dialogue conservés, aucune confirmation de motion 3D statique. Optique approximative et orientation web, pas de validation physique. Tests numériques et scénarios CI à constater. [Passation](handoffs/2026-12-10-chatgpt-jade-3d-ar-lite-poc.md).

## 2026-12-08 — Réglage de l’amplification mobile (DEV-092)

Dans Config, curseur local de 0 à 100 % : zéro conserve exactement le signal non amplifié, 100 % (défaut) conserve la courbe du 07/12 (Live ×3, classique ×2), les valeurs intermédiaires interpolent les deux signaux. Mise à jour du graphe en cours sans réouverture Live, ni variation du micro, de la bouche, de l’ambiance ou des voix PC/Discord. Volume du lecteur natif fixé à 1 ; routage Android opportuniste sur le graphe classique/Live et le repli natif Live, indépendant du curseur, avec réévaluation lors d’un changement de périphérique. Pas de modification du volume système ni de promesse de routage non exposé. Tests de préférence, interface et graphe étendus ; vérification physique et CI à constater. [Passation](handoffs/2026-12-08-chatgpt-reglage-volume-voix.md)

## 2026-12-07 — Amplification de la parole (DEV-092)

Gain de sortie de 2× en classique et 3× en Live, limitation progressive des crêtes, lecteur WebRTC natif muet lorsque le graphe amplifié est actif et repli natif sans doublon si le graphe est indisponible. Sur Android, essai de routage uniquement si le navigateur expose explicitement l’écouteur interne et le haut-parleur. Microphone, annulation d’écho, analyse de bouche, ambiance et appels fournisseur inchangés. [Passation et recette restante](handoffs/2026-12-07-chatgpt-volume-voix.md)

## 2026-12-06 — Interrupteur d’ambiance du décor

Le panneau **Config → Ambiance du décor** permet de retrouver le rendu d’origine des trois pièces et de réactiver les effets à tout moment. Le choix et la ville sont mémorisés sur l’appareil. Le test de l’interrupteur accompagne aussi l’aperçu exporté. [Passation et vérifications](handoffs/2026-12-06-chatgpt-interrupteur-ambiance.md)

## 2026-12-05 — Météo accessible à Jade (DEV-058)

Jade peut consulter Open-Meteo via son outil de conversation et lire l’ambiance signalée par le salon mobile. Les deux états ont leurs propres horodatages. L’outil commun traite les demandes en langage naturel dans le dialogue classique et GPT-Live. Le flux vocal classique restitue le résultat après une éventuelle introduction déjà prononcée. Une consultation vise une ville explicite ou le dernier lieu transmis par le salon. [Passation et vérifications](handoffs/2026-12-05-codex-monde-synchronise.md#météo-et-ambiance-dans-la-conversation)

## 2026-12-05 — Ambiances synchronisées du salon mobile (DEV-058)

Chambre, Cuisine et Salon suivent l’heure, la saison et la météo Open-Meteo à partir de la position accordée au téléphone ou d’une ville choisie. Le rendu d’origine revient si aucune donnée météo récente n’est disponible. La PWA actualise les données lorsqu’elle est visible et réutilise le cache du serveur. Le script du décor accompagne aussi l’aperçu exporté. [Passation et vérifications](handoffs/2026-12-05-codex-monde-synchronise.md).

## 2026-12-05 — Raccords et palette du carré long fleuri

Le r21 v50.1 renforce le volume aux tempes, comble les ouvertures entre mèches et retire les pointes sous les deux oreilles du carré. Le quatrième atlas mobile reprend les demi-teintes corrigées du modèle Cubism. Recette sur le moteur mobile en taille téléphone, de face et aux angles latéraux, avec retour à la coupe classique. La conversation sur Android reste à vérifier dans REC-055. [Passation](handoffs/2026-12-05-codex-raccords-carre-r21.md)

## 2026-12-05 — Langage naturel et état de la coiffure

Les consignes texte et GPT-Live explicitent l’interprétation du contexte pour choisir une coupe. Le résultat de l’action indique la demande. L’état du rendu indique la coupe signalée à l’écran. Le test de délégation utilise une demande indirecte et vérifie que le contexte parvient au modèle. [Passation](handoffs/2026-12-05-codex-coupe-r21.md#choix-en-langage-naturel)

## 2026-12-05 — Carré long fleuri du r21 mobile

Le sélecteur Coiffure et les demandes adressées à Jade pilotent le même paramètre Cubism sur le modèle déjà chargé. Le r21 v50 reprend les animations et trois atlas publiés, puis ajoute un atlas pour les quatre calques du carré long. Tests de la PWA, du runtime et du rendu natif WebGL. Recette Android suivie en REC-055. [Passation](handoffs/2026-12-05-codex-coupe-r21.md).

## 2026-12-04 — PnL global du compte Hyperliquid

Jade expose le PnL net global affiché par le tableau de bord au même endroit que les autres données de compte. Le total multiactif exclut les apports et retraits, conserve la correction de la position BTC héritée et porte sa propre date de valorisation. Il reste accessible dans les lectures ciblées par actif. [Calcul de référence et recette](handoffs/2026-12-04-codex-suivi-hyperliquid.md#pnl-global-du-compte)

## 2026-12-04 — Même réponse Hyperliquid en texte et à l'oral

Le propriétaire autorise le partage des chiffres du portefeuille comme une réponse ordinaire. Le suivi Hyperliquid est disponible sur tous les transports de dialogue configurés. La réponse détaillée suit leur texte ou leur voix, y compris les délégations GPT-Live mobile et Discord. Une phrase d'attente prononcée avant l'appel d'outil n'interrompt plus la lecture du résultat. L'origine privée du tableau de bord et ses champs d'authentification restent filtrés. [Diagnostic et recette](handoffs/2026-12-04-codex-suivi-hyperliquid.md#parité-entre-les-canaux-et-les-modes)

## 2026-12-04 — Réponses Hyperliquid détaillées par actif

Jade reçoit le relevé structuré pendant le tour privé pour répondre sur l'état du bot, le PnL, les valeurs et la stratégie de chaque actif. Les cotations publiques du contrat exact portent leur propre heure de réception. L'âge du relevé de compte s'affiche quelle que soit sa fenêtre de fraîcheur. Après réception des données, la génération se termine sans autre outil. Les chiffres restent dans le chat mobile privé et hors de la mémoire, des diagnostics et de la voix native. [Périmètre et recette](handoffs/2026-12-04-codex-suivi-hyperliquid.md#réponses-détaillées-par-actif)

## 2026-12-04 — Suivi Hyperliquid dans le chat mobile privé

Jade peut demander le dernier relevé du bot sur sollicitation du propriétaire ou de sa propre initiative pendant un échange dans l'application mobile privée, en classique et en GPT-Live. Le compte rendu affiche l'âge du dernier relevé, l'état du service, les positions et protections ainsi que les chiffres et alertes disponibles. Le fournisseur reçoit uniquement la confirmation de lecture, l'état du service et l'âge du relevé. Le rapport chiffré est remis au mobile par la réponse privée ou la session Live authentifiée, hors de la mémoire et de la synthèse vocale. [Configuration et recette](handoffs/2026-12-04-codex-suivi-hyperliquid.md)

Les contrôles CI réutilisent le cycle de démarrage actuel des gestes r21 dans le test de visibilité. L'export isolé embarque aussi le script des détails du visage attendu par la PWA.

## 2026-12-02 — Direction des vingt gestes du visage sur mobile

Le propriétaire précise quels traits se voient au début et au milieu du geste et lesquels doivent rester lisibles pendant une longue réponse. La conduite consigne ces décisions pour les vingt lettres, y compris les gestes acceptés tels quels. Curieuse A garde la même oreille levée pendant la parole, puis effectue son relais à la sortie. Les deux Colères et les deux Surprises ont des signes à maintenir jusqu’au relâchement. Cette passe concerne la composition dans le lecteur r21 mobile, avec les axes de visage dans `avatar.js` et les déformations des yeux et des lèvres dans `r21-face-details.js`. Les principales vérifications portent sur les côtés vus à l’écran, la continuité d’angle, l’articulation et le raccord entre la tenue et la sortie. La réexportation native et le portage VTube Studio sont des travaux ultérieurs. [Derniers arbitrages par variante](../../jade-modeling/CONDUITE_20_VARIANTES.md#direction-retenue-pour-les-vingt-variantes)

**Vérifications locales.** Tests Node des vingt variantes, du cycle de vie et de Live réussis, avec sept tests des ressources du modèle. La recette WebGL longue confirme la sortie de Curieuse A, les tenues des Colères et, sur douze secondes, le diamètre des iris à 63 % pour les deux Surprises, le clignement, les oreilles et l’articulation distincte sur syllabe faible. Reste à juger le dessin en mouvement sur appareil physique. [Détail des mesures et reprise native](../../jade-modeling/CONDUITE_20_VARIANTES.md#mise-en-œuvre-et-reprise)

## 2026-12-02 — Anticipation des expressions en GPT-Live mobile

GPT-Live peut choisir une des dix intentions pendant que l’interlocuteur parle. Une décision sur les propres mots de Jade ou le sélecteur Responses prend le relais quand le sens reste incertain. Le lecteur garde le tirage A/B unique et diffuse la voix dès son arrivée. Le résultat d’une délégation garde son intention et sa propre réplique visuelle. La recette locale simule les fragments et les décisions du fournisseur. La latence et la facturation réelles demandent un essai sur un compte autorisé. [Flux et règles de repli](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage) · [Provenance dans le journal](reference/SESSION-LOGS.md)

## 2026-12-02 — Des expressions tenues pendant les longues répliques mobiles

Le lecteur r21 enchaîne chacun de ses vingt gestes avec une pose de parole propre à la lettre tirée. Les oreilles, le regard et les commissures portent l’intention après la fin du clip. Les lèvres restent liées à l’audio et les paupières suivent le clignement. En GPT-Live, le lecteur attend trois secondes de silence continu pour distinguer la fin probable d’une prise de parole d’une pause. La recette couvre les vingt tenues jusqu’à 12 secondes, un changement d’intention, une pause vocale et le retour au repos. [Conduite](../../jade-modeling/CONDUITE_20_VARIANTES.md) · [Contrat mobile](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage)

## 2026-12-02 — Les deux sursauts de Jade sur mobile

L’ouverture des yeux agrandissait aussi le maillage qui porte les iris. Le lecteur mobile déforme maintenant le blanc et les cils ensemble et contracte chaque iris autour de son centre suivi. La source PSD2Live et ses deux motions donnent des silhouettes opposées au pic. Le sursaut A redresse les oreilles et arrondit une voyelle. Le sursaut retenu B abaisse les oreilles et resserre les lèvres sur un son faible. La recette couvre la taille des iris, les pauses vocales et le clignement pendant le geste. [Conduite et références approuvées](../../jade-modeling/CONDUITE_20_VARIANTES.md#10-surprise)

## 2026-12-02 — Retouches de Surprise, Colère et Triste sur mobile

La bouche de Surprise revient au repos après le sursaut et ne le rejoue plus dans les pauses de parole. Les dix intentions tirent A ou B indépendamment à chaque réponse, y compris si Jade montre une expression sur demande. Les variantes des pilotes ne sont plus imposées dans cette voie. Triste B ferme les deux yeux ensemble sur le rig debout. [Contrat mobile](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage) · [Conduite](../../jade-modeling/CONDUITE_20_VARIANTES.md)

## 2026-12-02 — Jade reconnaît ses dix intentions en conversation

Sur téléphone, Jade a cité `technical` et `happy` en énumérant ses expressions. Le locuteur Live reçoit désormais le même répertoire que le sélecteur d’intention et peut le citer en français ou par identifiant. Le test de reprise conserve l’ancienne réponse dans l’historique et vérifie le catalogue transmis à la nouvelle session Friponne. [Fonctionnement du vocal mobile](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage)

## 2026-12-02 — Vingt expressions sur Jade debout

Le lecteur mobile compose les vingt gestes des dix intentions avec la pose en cours. Les deux pilotes restent les repères du lot. L’artiste peut réexporter chaque paire depuis sa source PSD2Live. Surprise entre dans la sélection des intentions en conversation. [Conduite et verdicts encore attendus](../../jade-modeling/CONDUITE_20_VARIANTES.md) · [Rendus A/B](../../jade-modeling/reports/expressions_mobile)

## 2026-12-02 — Diagnostics Live pendant la parole et intentions explicites

- Retour propriétaire : les logs Live ne sont pas visibles pendant l'échange et aucune balise d'intention n'est lisible. La PR #66 précédente était toujours ouverte, avec six contrôles verts, donc absente de develop.
- Progression textuelle Live dès les fragments disponibles, sans attendre la fermeture ou l'autre locuteur ; mot incomplet conservé en attente d'une frontière, puis instantanés bruts complets existants. Identifiant de session commun, déduplication et masquage des secrets conservés.
- Journalisation de la véritable intention sélectionnée (`[INTENT:label]`, provenance modèle explicite / classificateur local / délégation), sans inventer de balise brute ni modifier les décisions avatar. Trace de démarrage Live. Tests synthétiques ajoutés pour progression avant fermeture, balise réelle et calculée, délégation, clé fragmentée et visibilité console/fichier.
- Aucun appel API supplémentaire ; CI du nouveau SHA et recette physique non encore constatées à l'écriture. [Passation](handoffs/2026-12-02-chatgpt-traces-conversationnelles.md).

## 2026-12-02 — Traces conversationnelles complètes dans la console et les fichiers

- Les événements de conversation sélectionnée, réponse brute du dialogue, corps décodé Responses (y compris les réponses incomplètes) et réponse finale sont visibles dans la console locale et le fichier de session. Les événements d'audit non conversationnels restent réservés au fichier.
- Live : transcription brute regroupée au changement de locuteur puis reconstitution finale horodatée à la clôture, indépendamment de la conservation en mémoire, sur les transcriptions effectivement reçues. Pas d'audio brut ni d'en-têtes ou de secrets ; masquage best effort et logs privés.
- Précision propriétaire : aucun masquage de conversation privée dans les diagnostics locaux ; auteur, canal, identifiants de messages et texte présents, y compris hors mémoire. Tests synthétiques ajoutés pour les deux destinations, absence de troncature, protection des secrets, déduplication et indépendance de la conservation mémoire Live. Pas d'exécution locale du dépôt ni d'appel facturé ; CI et recette sur le poste à constater. [Passation](handoffs/2026-12-02-chatgpt-traces-conversationnelles.md).

## 2026-12-02 — Premier essai des gestes du visage sur Jade en mouvement

- En GPT-Live mobile, le journal local distingue le choix du modèle pour une réplique directe, la décision du dialogue délégué et un échec de sélection. Le diagnostic utilise la décision du tour qui pilote le visage. [Lire les traces](reference/SESSION-LOGS.md)

- Enjouée A et Colère B utilisent deux nouvelles motions mobiles éditables. Le lecteur garde les mouvements de tête et le clignement pendant le geste, laisse la voix articuler et permet d’enchaîner directement les deux intentions. Le propriétaire a accepté le clin d’Enjouée A. La copie de travail v49.2 accentue l’oreille correspondante et ajoute le repli des pavillons et la tension des paupières pour Colère B. Captures WebGL au format téléphone, avec articulation simulée. Le verdict artistique sur ces retouches et l’essai sur appareil physique restent ouverts. [Source Cubism](../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_r21_v49_2_pilotes.cmo3) · [Passation et prochaine variante](handoffs/2026-11-27-codex-triggers-18.md#ordre-de-réalisation-et-responsables)

- GPT-Live mobile joue immédiatement le son WebRTC et applique à chaque réplique l’intention du LLM dès que le visage est prêt. Le lecteur garde la fin de phrase pendant la fermeture normale de la session. Le propriétaire a confirmé les expressions sur téléphone et demandé cette correction de latence et de finale. [Voix et visage](../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage)

## 2026-11-30 — Pointage de recette propriétaire sur develop

- Documentation uniquement : six sous-critères acceptés (horodatage, mémoire intercanaux, capacités, reconnaissance du propriétaire, outils Live, expressions r21). DEV-056 Done ; autres cartes ouvertes partiellement validées, REC-022/032/053 déjà Done reconfirmées. DEV-067 reste Done hors compteur. 6/31 validés ; 25 ouverts. [Checklist](../backlog/02-RECETTE.md#recette-du-chantier-architectural-sur-develop). Code `62182b9` déjà couvert par les trois workflows réussis ; aucun nouveau test technique ni matériel revendiqué, main inchangée.

## 2026-11-30 — Validation DEV-067 et intégration du lot sur develop

- Validation explicite du propriétaire : apprentissage supervisé accepté. Les trois workflows du SHA `62182b9` sont réussis ([reconstruction](https://github.com/goldaj/jade-vtuber/actions/runs/46501543350), [économique](https://github.com/goldaj/jade-vtuber/actions/runs/46501543146), [secrets](https://github.com/goldaj/jade-vtuber/actions/runs/46501543218)). Intégration par fast-forward des 11 commits sur develop, main inchangée (`70ac9b3`). DEV-067 clôturée ; les autres recettes ne sont pas déclarées validées. Aucun nouveau résultat matériel n'est revendiqué. [Passation](handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

## 2026-11-30 — DEV-067 : recettes du registre libre et actualisation Live

- Retours contextuels (« fais plus ça ») explicités dans les consignes. Tests simulés mobiles corrigés pour refléter force_reply du transport réel. Recettes ajoutées pour l'adaptateur Responses et les nouvelles règles libres en Live.
- Actualisation Live d'une révision volumineuse encadrée en plusieurs appends bornés avec début/fin ; pas de revendication d'application en cas d'échec. Pas de nouveau mode ni appel de fond. Les limites de contexte et les quatre actualisations existantes par session restent documentées ; réouverture nécessaire si dépassement. CI du précédent commit : erreurs de montage de deux tests mobiles ; nouvelle CI à constater.

## 2026-11-30 — DEV-067 : registre supervisé ouvert aux comportements libres

- Le LLM crée des préférences libres en langage naturel avec un identifiant stable, contexte et exceptions, sans nouvelle catégorie codée. Le registre SQLite existant, révisions et annulations sont conservés ; lecture d'historique ajoutée. Contrôles techniques typés existants compatibles.
- Autorité propriétaire vérifiée, règles subordonnées aux invariants et non exécutables, secrets exclus. Aucun changement de droits, de réglages globaux ou de Core. Tests synthétiques de créations imprévues, modification/oubli et persistance ; CI et recette réelle à constater. [Passation](handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

## 2026-11-30 — Cohérence du catalogue et du parcours naturel DEV-067

- Lorsque l'outil d'écriture est raccordé au LLM, toute correction conversationnelle passe par son interprétation ; commandes techniques et repli déterministe sans outils restent disponibles. Le catalogue des actions indique explicitement que la demande actuelle du propriétaire constitue l'autorisation, sans confirmation supplémentaire. Test de parcours naturel et de métadonnées ajouté.

## 2026-11-30 — DEV-067 : corrections naturelles immédiates et débit vocal

- Suppression du parcours de propositions supervisées à phrase exacte : le LLM interprète la demande durable du propriétaire, et écrit/remplace/annule/efface immédiatement une règle typée et réversible. Autorité vérifiée dans la transaction, validité et rejeu par tour/règle ; ancienne attente de confirmation abandonnée sans effacer les corrections enregistrées. Aucun droit tiers ni changement du circuit de confirmations des réglages globaux.
- Débit vocal global lent/normal/rapide, contrôle de vitesse classique OpenAI et consigne prioritaire GPT-Live (pas de garantie acoustique native). Retour au débit configuré après effacement. Phrases concises explicites. Tests synthétiques ajoutés ; CI et écoute réelle à constater. [Passation](handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

## 2026-11-30 — Validité des écritures supervisées en Live

- La première CI a révélé le refus à tort d'une écriture lors d'une délégation Live : Work.valid() requiert la boucle propriétaire. Les transactions courtes supervisées sont désormais exécutées sur cette boucle, comme les réglages à chaud, avec contrôle d'expiration avant/après l'écriture. Test de délégation Live conservé. La première CI avait aussi un scénario de proposition périmée corrigé au commit précédent.

## 2026-11-30 — Renforcement de la recette supervisée naturelle

- Variantes de formulation naturelle supplémentaires (rajouter, un élément, le fait que) ; refus des préférences non représentables dans le registre typé, protection du rejeu d'une confirmation sans proposition et invalidation après une mutation suivie d'un effacement. Tests de confirmation et de portée revus, aucun changement des réglages globaux.

## 2026-11-30 — Corrections supervisées réellement accessibles en langage naturel

- DEV-067/038/069 : ajout des opérations typées d'écriture, annulation et effacement au runtime commun. Demande explicite du propriétaire vérifié, sinon proposition confirmable naturellement sur un tour distinct ; idempotence, expiration, portée et contrôle de l'historique en SQLite. Pas de modification des droits ni du prompt libre.
- Consignes classique et Live, résultat de mutation et révision, catalogue public de valeurs. Réglages globaux et corrections imposées interdits aux tiers. Tests synthétiques multicanaux et Live ajoutés ; CI du commit et recette réelle à constater. [Passation](handoffs/2026-11-30-chatgpt-recette-conscience-outils.md). Main/develop inchangées.

## 2026-11-30 — Renforcement des frontières de divulgation

- Refus des arguments d'outil contenant un identifiant d'accès détecté avant effet, y compris JSON décodé ; garde directe de recherche web et de transfert Discord. Curation et stockage des échanges classiques/Live filtrés ; rappel et projection Live texte protégés. Lecture directe des corrections de style ouverte, mutations toujours liées au propriétaire.
- Filtrage exact des valeurs de configuration connues ajouté aux journaux. Tests de détection synthétiques ; aucune preuve de filtrage exhaustif de l'audio natif ni des secrets arbitrairement déguisés. CI à constater.

## 2026-11-30 — Documents de travail multicanaux pour Jade

- Création de documents PC/Twitch sans promesse de livraison ; liste et relecture bornées du texte généré par identité, expiration 24 h. Pas de lecture arbitraire du disque. Refus des contenus contenant des secrets reconnaissables.
- Les documents restent facultatifs pour les interlocuteurs non propriétaires. Autorisation métier et livraison restent distinctes. Tests ciblés ajoutés ; CI à constater.

## 2026-11-30 — Arbitrage recette : lecture interne publique et protection des secrets

- Lectures internes non sensibles ouvertes à tous les interlocuteurs indépendamment du canal. Historique terminé expurgé, aucune exposition des codes de confirmation ni du profil brut. Demandes des tiers facultatives ; confirmation propriétaire conservée pour les modifications.
- Filtrage local des identifiants d'accès reconnaissables et des valeurs de configuration connues sur les frontières texte/outils/source ; consignes classique et Live communes. Limite : détection non exhaustive, audio natif non inspecté avant émission. Tests ciblés ajoutés ; CI à constater. Aucun changement de main/develop.

## 2026-11-30 — Correctifs de recette : conscience cognitive et outils multicanaux

- Main et develop avancés au SHA de base `70ac9b3` sur décision propriétaire ; les nouveaux correctifs restent uniquement sur le chantier.
- Registre de capacités cognitives, autodiagnostic, source versionnée, consultation des règles/traits persistants et autorité par identité liée dans le runtime ; consignes classique et GPT-Live alignées. Confirmation d'un réglage liée à la session vocale.
- Rappels accessibles au propriétaire identifié depuis le micro, Discord vocal et Twitch lié ; parcours classique préservé lorsque le streaming du fournisseur ne supporte pas les outils. Tests ciblés ajoutés, CI et recette réelle à constater.
- Documents sur Twitch/micro et continuité publique : destinations et diffusion à arbitrer, pas de fausse livraison ni réactivation des fonctionnalités suspendues. [Passation](handoffs/2026-11-30-chatgpt-recette-conscience-outils.md).

## 2026-11-30 — Config mobile : simplification des libellés Stream

- Sur chantier-architectural-jade uniquement, suppression de l'avertissement statique sur le vocal Discord et de la mention générique « Mode Stream indisponible. ». Le statut vide est masqué, les diagnostics spécifiques et le verrouillage du bouton en cas d'indisponibilité sont conservés.
- Tests de contrat HTML/JS et scénario Config hors ligne mis à jour. CI à vérifier ; aucun changement du routage, des conditions d'activation ou de develop/main.

## 2026-11-30 — Synchronisation de chantier-architectural-jade avec develop (contrôle multibranches)

- Fusion de develop jusqu'à `96893ff` sur le chantier sans écraser ses travaux d'identité, de continuité cognitive, de mémoire, de contrats ou d'incarnation. Correctifs r21 sur réseau mobile, chargement des atlas, pilotage PyCharm, choix des branches et diagnostic origin intégrés. Les deux historiques sont conservés.
- Raccordement des modifications non chevauchantes dans la passerelle, l'UI et les tests ; documentation et backlog du chantier conservés, ajout de REC-054 et normalisation des rangs. Aucun changement de main ou develop. CI de la fusion à vérifier ; aucune recette réelle Windows/Android n'est revendiquée.

## 2026-11-30 — Diagnostic et récupération des branches origin dans Config

- Retour propriétaire : seule develop est proposée alors que GitHub publie develop, main et chantier-architectural-jade. Le repli UI sur la branche active masquait l'échec du catalogue (message écrasé par le polling) ; cause précise sur le PC non observée.
- Catalogue interrogé par le parent PyCharm, dans le même environnement Git que le fetch de mise à jour. Contrôleur indépendant en repli lorsque le parent est indisponible ; en cas d'échec origin, les refs de suivi locales sont identifiées explicitement comme dernier fetch, sans les confondre avec la liste distante. Le fetch ciblé vérifie toujours la branche choisie avant arrêt.
- Config et page de secours : diagnostic persistant distinct du statut runtime, erreur 404 de contrôleur obsolète, verrouillage du choix sans catalogue, libellé Git multibranches. L'installateur redémarre désormais la tâche existante au lieu de laisser l'ancien processus Python en mémoire.
- CI du premier lot (d8923ee) verte Linux/Windows, preview et scan de secrets ; tests complémentaires du catalogue, repli et diagnostic ajoutés, nouvelle CI et recette réelle à vérifier. REC-054 reste À valider. Aucun changement de main/chantier. [Passation](handoffs/2026-11-30-chatgpt-pycharm-multibranches.md).

## 2026-11-30 — PyCharm et contrôle mobile multibranches

- Suppression du verrou de branche du lanceur PyCharm : toute branche Git nommée est acceptée ; le verrou d'instance unique et les options de Run restent inchangés.
- Config mobile et page de secours : liste des branches publiées sur origin, branche active et SHA, mise à jour/changement puis relance dans le même Run, redémarrage simple de la branche active et logs. Liste interrogée à l'ouverture/actualisation, pas à chaque polling.
- Contrôleur privé et IPC : mêmes protections Tailscale/Bearer/origine et validation des noms Git ; fetch ciblé puis arrêt, switch sans écrasement, avance rapide uniquement, Git LFS et synchronisation Poetry si nécessaire. Dépôt sale refusé pour changement de branche ; aucun reset, stash, push ni merge entre branches. Les branches anciennes n'embarquent pas la nouvelle UI ; la page de secours est conservée en mémoire par le contrôleur chargé.
- Tests ciblés ajoutés (Git réel, lanceur, queue, API authentifiée et UI mobile) ; CI et recette réelle Windows/Android restent à vérifier. Les données SQLite privées sont partagées selon la configuration existante : sauvegarde préalable recommandée pour une branche dont les migrations diffèrent. Premier chargement : pull local sur develop, redémarrage du contrôleur Windows et du Run. Aucune modification de main ni de chantier dans ce lot.
- REC-054 P1 / À valider suit la nouvelle recette sans rouvrir REC-037 historique. [Passation](handoffs/2026-11-30-chatgpt-pycharm-multibranches.md) · [Guide](reference/REMOTE-PYCHARM-CONTROL-20261123.md).

## 2026-11-30 — r21 : réseau cellulaire et cache graphique vérifié

- Le propriétaire précise que r21 fonctionne en Wi-Fi mais échoue sur le réseau mobile. Les quatre binaires publics r21 v49.1 (26,31 Mo) étaient entièrement retransférés à chaque ouverture à cause de la politique réseau uniquement.
- Le serveur expose uniquement les quatre objets Git LFS publics exacts sous des URL adressées par SHA-256, après validation du paquet. Le worker télécharge les fichiers par plages de 1 Mio, retente individuellement les blocs interrompus (trois tentatives maximum, 60 s par tentative), vérifie l'empreinte complète et conserve au plus quatre fichiers graphiques dans un cache local. Les modèles personnalisés, modifications locales, routes privées et métadonnées restent sans cache.
- Les délais du catalogue et du manifeste passent de 5/15 s à 15/30 s. Le serveur accepte des plages bornées seulement pour les binaires publics, avec la vérification d'identité Tailscale inchangée. Sans worker actif, le fichier entier reste disponible avec une tolérance accrue aux blocages d'écriture. Aucun changement de rig ou de qualité graphique.
- Tests synthétiques serveur et worker : plages, transfert interrompu/tronqué, cache réutilisé, intégrité, quotas, refus d'accès, données privées et modèle personnalisé. Exécution CI et essai réel Wi-Fi → 4G/5G à confirmer. [Passation](handoffs/2026-11-30-chatgpt-correctif-chargement-r21.md#complément--réseau-mobile)

## 2026-11-30 — Correctif du chargement r21 pour les démonstrations

- Sur la PWA, le r21 charge ses atlas successivement. Un échec de texture ou de transport SDK déclenche au plus une nouvelle tentative complète, après libération des ressources et sans charger deux modèles simultanément. Les erreurs de manifeste conservent leur traitement distinct. Config affiche le diagnostic de repli ou d'indisponibilité du paquet.
- Les références du manifeste v49.1 sont toutes présentes dans l'arbre Git ; les binaires demeurent sous Git LFS. Aucune modification du rig, des animations, de la voix, ni de `main`. Tests Node ciblés ajoutés ; exécution CI et essai réel Android à vérifier. [Passation](handoffs/2026-11-30-chatgpt-correctif-chargement-r21.md)

## 2026-11-30 — Synchronisation de chantier-architectural-jade avec develop

- Fusion des deux commits de develop (jusqu’à `1f1eb715`) : plans et références graphiques r21, passations et index. Conservation du backlog du chantier : les 18 normalisations de dépendances de develop y sont déjà couvertes, sans écraser les statuts, suspensions ni dépendances architecturales plus précises. Aucun changement de code d’exécution, de modèle ou de politique. CI à constater.

## 2026-11-30 — Plans d’animation et références r21

- Publication des plans locaux du haut du buste, de la passation Surprise et des planches de travail. Les références graphiques restent sous `jade-modeling/reports` et Surprise reste en préparation dans DEV-057 et ART-016.
- Normalisation des dépendances du backlog pour rétablir son contrôle d’intégrité. [Passation d’intégration](handoffs/2026-11-30-codex-integration-travail-local.md)

## 2026-11-30 — Audit PR #60 : cohérence historique et état corporel

- L'historique RAM de la voix Discord classique tamponnée attend la livraison effective, comme les voies vocales progressives. Échec après tentative : marqueur d'interruption seulement, pas de réponse réputée prononcée. Une expiration avant livraison ne passe plus pour un succès.
- Une exception d'adaptateur corporel après dispatch reste un résultat inconnu, y compris erreur de validation ; annulation propagée, pas de rejeu. Déclaration de capacité illisible refusée avant dispatch, raison résultat typée, rapport r21 incompatible avec phase indisponible refusé. Tests hors ligne, aucune modification du moteur ou de l'avatar.

## 2026-11-30 — Audit PR #60 : reprise Live, confirmation et intégrité mémoire

- Une exception de type runtime issue d'un adaptateur Live après envoi et sans ID est traitée comme une création incertaine persistante, jamais comme un refus définitif. Motifs terminaux fournisseur limités au vocabulaire technique.
- Une confirmation d'action dont le rollback échoue est consommée dans le registre même après cet échec, afin d'éviter une nouvelle tentative au redémarrage ; les erreurs SQLite de consultation échouent sans divulgation.
- Préserve les résultats statut-seul du journal Live hors rétention ; corrige la découverte du test PCM sans rejeu et contrôle une consommation effective.
- Les contradictions déjà présentes dans le jeu borné de candidats restent accompagnées de leurs deux témoins même après troncature. Le transfert SQLite refuse un fichier sans les tables/colonnes minimales Jade, et ne publie pas d'archive dépassant la limite d'import. Tests synthétiques ; aucune donnée réelle, fonctionnalité, suspension ou politique modifiée. CI à constater.

## 2026-11-30 — Audit PR #60 : corrections de livraison, négociation et confidentialité Live

- Corrige la sélection de l'audio anticipé selon la capacité chat effectivement négociée, et l'obsolescence du choix d'arbitrage si les têtes changent. Les flux PCM sélectionnés renvoient le résultat de lecture réel, sans fallback WAV en cas d'échec ; fermeture des sources et validation de l'itérateur anticipé. Une livraison vocale Discord non confirmée ne déclenche plus de sauvegarde/curation de l'échange. Exception de fournisseur journalisée par type seul.
- Le journal Live recontrôle la rétention durable dans la transaction avant d'écrire fragments, résultats ou candidats ; une redaction ne peut être annulée par une écriture tardive. Contrôle du type d'événement et de l'autorité après réclamation. Tests synthétiques ajoutés. Aucune fonctionnalité, suspension, budget, voix ou modèle modifié. CI à constater.

## 2026-11-29 — DEV-078 : disponibilité effective des intentions r21

- Champ additif capabilities dans les observations v1, validé et borné ; les anciens clients restent compatibles mais ne prouvent pas les capacités. Avatar chargé avec animations OFF : reset uniquement, pas d'intention annoncée. Rapport multi-client inchangé, visibilité distincte. Tests de non-régression et de validation ajoutés. Aucun changement de modèle, audio, autorité, API ou fonctionnalité suspendue. CI à constater au nouveau HEAD.

## 2026-11-29 — DEV-078/079 : finalisation de l'incarnation portable

- Négociation locale du profil vocal v1 et capacités déclarées ; adaptateurs classique et Live, mêmes voix, instructions et paramètres. Refus de version/contrôle indispensable/profil altéré, sans synthèse supplémentaire ni fallback. Contrat corporel v1 strict, panne inconnue sans replay, validation du vocabulaire par r21 ; observations expirées ou multi-clients distinguées des capacités statiques. Tests Python et r21 avec faux moteurs, protocole de recette acoustique documenté. Aucun asset, r20, modèle local réel, nouvelle API, permission ni fonctionnalité suspendue modifiée. CI à constater, pas de recette physique ni fusion.

## 2026-11-29 — DEV-082 : vérification du résultat Live et voix classique explicite

- DEV-082/ARC-16/17 : validation du résultat normalisé mobile Live avant remise du SDP ou raccordement de session. ID opaque, SDP et expiration contrôlés au runtime même pour un adaptateur substitué ; réponse invalide avec ID valide → fermeture/réconciliation, ID absent ou non valide → création inconnue, pas de réessai ni de fallback. Les erreurs fournisseur ne peuvent pas injecter d'ID non valide dans la récupération. Le couple STT/TTS explicite vérifie le type de transcription (silence vide autorisé), le résultat TTS (bytes non vides et transcription texte) ; la synthèse WAV classique combinée explicite vérifie également ce contrat avant livraison. Pas de preuve de décodage WAV/qualité sonore, ni de nouvelle politique de budget, ni de changement du Live Stream suspendu. Tests synthétiques de fermeture, état inconnu, sortie audio invalide et absence de réessai ajoutés. CI à constater ; aucun appel payant, déploiement, recette matérielle ni travail d'incarnation.

## 2026-11-29 — DEV-082/086 : PCM déclaré et corrélation

- DEV-082/086 : refus d'une réponse dont l'origine, la date observée ou la séquence ne correspond pas au tour, avant plan/accusé/livraison ; refus d'un plan d'une autre origine, destinations dupliquées et preuves non typées. Un PCM explicitement déclaré sélectionné doit produire un itérateur async ; None ou résultat incohérent après invocation = échec, pas de nouvelle synthèse WAV (prévention double coût). Le commit précédent 50e4b2 valide déjà les sorties LLM et SearchResponse avant journalisation/succès. Contrats historiques natifs conservés, aucune modification de l'identité vocale/corporelle ni de fonctionnalité suspendue. Tests de non-régression et refus ajoutés ; CI à constater.

## 2026-11-29 — DEV-082 : validation des résultats de fournisseurs

- DEV-082/ARC-17 : validation des résultats classiques et web avant preuve de réussite. Les réponses et fragments LLM non textuels sont refusés avant journalisation brute, parsing, déduplication et écriture de l'historique ; fermeture du flux existante préservée. Une phrase déjà émise avant une panne ultérieure n'est pas rétractable. La recherche exige une SearchResponse canonique, au plus 5 SearchHit, champs bruts bornés, URL HTTP(S) sans identifiants, crédits finis non négatifs et ID borné ; un résultat invalide est journalisé failed, jamais success, sans résultats bruts ni deuxième appel. Un résultat vide valide reste un succès sans source. Tests synthétiques ajoutés (sorties invalides, retry explicite, fermeture, recherche valide/vide). CI à constater ; aucun appel réel. Ne pas commencer DEV-078/079.

## 2026-11-29 — DEV-082 : registre versionné et négociation

- DEV-082/ARC-14/15/16/17 : catalogue central des familles de contrats v1, méthodes requises et capacités facultatives. Composition explicite des adaptateurs actifs via ProviderScope.registered ; négociation de déclarations AdapterDeclaration (version/famille/capacités, refus avant utilisation), compatibilité des anciens adaptateurs signalée shape_only, pas de capacité optionnelle utilisée si déclarée absente (chat/PCM/rappel structuré). Registre de composition local consultable par runtime_health propriétaire : accepté/refusé/indisponible/non observé, fermeture observée ou échec ; aucun ID, nom de classe, secret ou appel réseau. Les contrats natifs non enregistrés ne sont pas déclarés défaillants. Panne optionnelle web OSError/RuntimeError isolée du dialogue, fermeture exclusive si instanciée, aucun fallback ; contrat invalide fatal, pas de hot-swap. Tests de déclaration, refus version, compatibilité, fermeture et panne ; CI à constater. Vision/missions/Stream Live inchangés, pas de travail incarnation.

## 2026-11-29 — NRM-13 : intégrité transactionnelle et restauration

- NRM-13 : transactions BEGIN IMMEDIATE avant contrôles d'identité/consentement des opérations en lecture puis écriture (inscription, mémorisation, tours N1, Core, création/consommation de code, déliaison), sans modifier les règles ni les chemins existants. Transfert : manifeste strict, taille bornée avant lecture, refus d'une destination ou de sidecars SQLite préexistants, publication sans écrasement conservée. Tests : échec tardif de migration et rollback DDL intégral ; deux confirmations concurrentes d'un même code (une seule admise), sauvegarde WAL pendant écriture non commitée, restauration et déliaison, conflits indexés et suppression autorisée, original intact, sidecar refusé. Uniquement fixtures temporaires ; aucune migration de base personnelle. La restauration reste hors ligne vers nouveau chemin, archive non chiffrée, contrôle matériel/base réelle et mesures de taille/écriture en exploitation ultérieurs. CI à constater.

## 2026-11-29 — NRM-07 : recherche globale mesurée

- NRM-07 : benchmark local synthétique, SQLite mémoire, 100k tours N1, 50k mémoires N2/N3 liées, 1k Core autobiographiques, 25 répétitions chaudes, page 15, projection réduite avec mêmes prédicats et ordre. P50/P95 ms avant→après : N1 récent 29,228/31,1954→0,0102/0,0132 ; N2 récent 9,4935/10,3706→0,0117/0,0138 ; N1 mot-clé 31,1494/36,3176→0,6167/0,8027 ; global mot-clé (1% tours) 54,2313/56,1249→0,4075/0,4827 ; global absent 59,717/62,1749→72,69/75,4294 (régression, signalée). Pages SQLite 29 593 600→37 548 032 octets (~+26,9% fixture). Index de récence globaux sur ordre exact (y compris ID textuel N1), retenus pour pages récentes et recherche positive ; coût disque/écriture et pire cas LIKE non résolus, aucune promesse globale. Script reproductible scripts/benchmark_memory_queries.py ; test MemoryStore compare 36 requêtes/paginations avec/sans index, ties/TTL et EXPLAIN. Correction de la recherche d'une date contradictoire après filtrage de rétention/niveau. Aucun accès base réelle, aucun changement de recherche/permissions, CI à constater.

## 2026-11-29 — NRM-08/11 : faits, relations et événements indexés

- NRM-08/11 : extension additive des index dérivés à un petit vocabulaire français de faits (date de naissance, résidence, métier), relations littérales et événements explicitement datés. Clés versionnées et empreintes sans duplication des textes, FK et invalidation ; conservation des résumés originaux, provenance, distinction dates d'événement et persistance, candidats non vérifiés, contradictions et valeurs coexistantes signalées sans remplacement. Rappel volontaire uniquement, bornes de 3 groupes et 8 observations par groupe. Maintenance explicite par lots keyset des anciens N2/N3 sur copie autorisée, idempotente et sans écriture canonique. Aucun scan automatique du stock, ni nouvel appel IA, ni changement N1/N2/N3. Test intégré sur base temporaire. CI à constater.
- Correction du test Windows du verrou missions : une connexion sqlite3 utilisée par le test restait ouverte à la suppression du répertoire temporaire (WinError 32 sur les deux jobs Windows de 46310597537). Fermeture explicite via contextlib.closing, assertions inchangées ; aucune modification du moteur dormant.
- Fichiers : memory_facts.py, memory_store.py, tests et passation.

## 2026-11-29 — Report du Stream avec GPT-Live (DEV-090)

- **Décision propriétaire du 29/11/2026 : reporter DEV-090 (compatibilité du mode Stream avec GPT-Live Discord).** Limitations du contrat fournisseur déjà étudiées : aucun tour texte Twitch attribué à sa vraie source avec sortie vocale native Discord unique et fin observable suffisamment prouvé. DEV-090 passe Bloqué et sort du périmètre de réalisation et de validation de la PR #60 ; ni annulation ni Done. Reprise uniquement après capacité démontrée et nouvel arbitrage explicite du propriétaire. Conserver DEV-089 Stream classique, y compris les gardes de transition (fermeture Live avant association, pas de double émission ni fallback implicite), les tests existants et la politique Discord 50/40 EUR ; GPT-Live mobile et Discord hors Stream restent inchangés. Aucun développement de contournement ni nouvelle recherche fournisseur dans ce lot.
- Mise à jour du backlog, du plan courant, de l'état fonctionnel, de l'architecture et des passations. Changement documentaire uniquement : aucune modification des transports, aucun appel réseau fournisseur ni changement de budget. Tests classiques existants à conserver ; pas de recette Live Stream à réaliser dans ce lot. PR #60.

## 2026-11-29 — DEV-072 : concurrence et arrêt du planificateur local dormant

- DEV-072 : exclusion mutuelle entre planification locale et exécution des étapes du worker ; les nouveaux travaux restent en file pendant une proposition. Annulation de la tâche réelle du planificateur lors de l'arrêt, attente bornée de sa fin (adaptateur non coopératif = échec observable, à résoudre avant activation), réveil du worker à la fin de la proposition, aucun brouillon validé après révocation/arrêt. Test synthétique de contention et annulation. Aucun changement de verrou, de perception ou de fournisseurs réels. CI à constater.

## 2026-11-29 — DEV-072 : plans personnalisés locaux, moteur dormant

- DEV-072 : moteur dormant de plans personnalisés version 1. Adaptateur local_only=True et révision explicites, sélection programmée de confiance, aucun fallback cloud. Proposition une seule fois après demande humaine privée, résultat JSON strict borné (1–8 étapes, 30–3600 s), registre des étapes natives gratuites et raisonnement local textuel ; aucun code, outil arbitraire ou paramètre natif libre. Brouillon SQLite lié au propriétaire/canal, expire 5 min, empreinte du plan, objectif et révision, confirmation ou refus humain, déduplication et reprise explicite. Checkpoints du même travail seulement pour chaque étape locale, sortie et tokens plafonnés, tentatives bornées, aucun coût API réservé. Composition future exige à la fois verrou source levé ET factory locale déclarée ; verrou reste False. Aucun fournisseur concret, interface ni outil de proposition en production. Tests sur doubles de LLM et SQLite, CI à constater.
- Fichiers : mission_planning.py, mission_engine.py, runtime_providers.py, main.py et tests.

## 2026-11-29 — DEV-072/073 : verrou des missions jusqu'à IA locale

- Décision propriétaire : moteur à préparer, aucune utilisation actuelle. `mission_config.py` fixe MISSIONS_ENABLED=False. Composition : aucun constructeur, schéma, worker, routine ou lecteur de résultats activé ; commandes explicites refusées localement, prompt et outil de missions non exposés. Tests synthétiques directs préservés ; test de composition avec mémoire active et refus des commandes sans LLM ajouté. Rappels, perception déjà suspendue et autres canaux inchangés. CI à constater.
- [Passation](handoffs/2026-11-29-chatgpt-missions-locales-en-pause.md), PR #60.

## 2026-11-29 — Suspension de la perception visuelle (DEV-033/034/035)

- Décision propriétaire : DEV-033/034/035 bloquées, perception image suspendue. Verrou code PRIVATE_VISION_ENABLED=False ; composition vision non appelée, refus HTTP 409 perception_paused après authentification et avant lecture du corps (garde aussi dans _perceive), contrôles du compositeur PWA conservés dans un template HTML inerte. Tests du parcours ancien conservés sous activation strictement synthétique ; nouveau test du gel (aucune lecture/validation/appel d'adaptateur ni admission) et test de composition sans construction, conversation ordinaire maintenue. Aucun changement de modèle, d'avatar, de budget ou de canal ; CI à constater. Reprise seulement sur demande propriétaire.
- [Passation et procédure](handoffs/2026-11-29-chatgpt-suspension-perception.md). PR #60, aucune fusion ni déploiement.

## 2026-11-29 — NRM-08/11 : historique de préférences indexé

- Extension additive SQLite : index versionné de clés exactes de préférences littérales, liens FK vers les souvenirs canoniques N2/N3 et autobiographiques, écritures transactionnelles, cascade en cas d'effacement, invalidation sur modification de texte, filtrage de péremption. Rappel explicite : jusqu'à 3 sujets de la page, 4 sources retenues par polarité et sujet, historique daté et couverture signalée ; aucune vérité déduite ni préférence écrasée, aucune nouvelle collecte ou lecture automatique. Pas de rétro-indexation du stock ancien ni fusion sémantique. Tests de conflits entre pages, filtres, réouverture et expiration/suppression ; CI à constater.
- Fichiers : memory_facts.py, memory_store.py, memory_service.py, tests/test_jade_memory_facts.py.

## 2026-11-29 — DEV-072 : bilan local portable

- DEV-072 : nouveau plan natif `bilan_local` à lancer explicitement dans le même worker privé : inventaire agrégé N1/N2/N3, dates connues et stock retenu, version SQLite, inventaire Git HEAD autorisé par catégorie et révision ; aucun contenu, chemin privé, identifiant brut, fournisseur, extraction IA ni modification de données. SQL borné par progress_handler et timeout de mission ; Git argv/allowlist existants. Un résultat indisponible est explicitement distingué d'un audit d'intégrité ou d'un test de rappel réussi. Plan gratuit à deux étapes, observable par automation_status ; test sur Git/SQLite synthétiques. CI à constater. Les missions payantes/générales, actions externes et hébergement restent ouverts.
- Fichiers : mission_engine.py, source_index.py, runtime_actions.py, main.py et tests.

## 2026-11-29 — DEV-073 : récurrence et événement local confirmé

- DEV-073 : récurrence quotidienne/hebdomadaire UTC explicite (pas de réinterprétation DST), migration additive transactionnelle des tables routines, prochaine échéance calculée sans rattrapage en O(1), dernier état visible et révocation. Déclencheur local diagnostic_reussi : uniquement après checkpoint final d'un diagnostic natif manuel réussi, confirmation privée, même transaction d'admission, limite 5 min et aucun chevauchement ni cascade d'une routine vers elle-même. Pas d'événement arbitraire, de plan payant, d'envoi automatique ou d'agent en veille. Observations privées actualisées, deux tests synthétiques ajoutés. CI à constater ; reste l'extension des plans autorisés, conditions/paramètres généraux et interface.
- Fichiers : mission_engine.py, runtime_actions.py, tests/test_jade_routine_calendar.py et documentation impactée.

## 2026-11-29 — DEV-038/069 : observation des missions et routines

- DEV-038/069/072/073 : outil de consultation privée automation_status raccordé au registre RuntimeActions et au moteur réellement démarré. Inventaire paginé des missions et routines, échéances et états réellement persistés ; détails bornés de checkpoints validés par SQLite. Autorité propriétaire vérifiée avant accès, dans la transaction et après résultat, aucune action ni nouvelle exécution, ni code de confirmation, identité brute, token ou fingerprint retourné. Lecture seule : pas de purge, d'admission, de LLM de fond ni d'effet externe. Tests de refus, état queued sans résultat et succeeded avec checkpoint. CI à constater. Les autres résultats de fonctions et actions à effets restent ouverts.
- Fichiers : action_contracts.py, runtime_actions.py, mission_engine.py, main.py et tests.

## 2026-11-29 — DEV-082 : capacités PCM et cycle de vie mobile

- DEV-082/ARC-16 : la composition explicite du mobile transmet le mode adaptateur au parcours NDJSON et WebSocket ; comme Discord/Stream, la sélection PCM exige une capacité booléenne True et une méthode callable. Le fournisseur WAV reste celui choisi, aucun second appel après échec PCM. La fermeture WebSocket ferme explicitement le générateur audio, y compris interruption, avant preuve audio. La création facultative du moteur vision local peut échouer avec OSError/RuntimeError sans empêcher les conversations ; un contrat invalide reste refusé, aucun autre moteur n'est sélectionné. Tests de capacité et de composition ajoutés. Pas de hot-swap ni fallback automatique, pas de fournisseur réel ni appel facturé. CI à constater.
- Fichiers : mobile_audio_stream.py, mobile_gateway.py, mobile_duplex.py, main.py et tests.

## 2026-11-29 — DEV-086/087 : médias et preuves d'écriture

- DEV-086/087, preuves DEV-028 : PNG privé validé/nettoyé une seule fois, payload immuable référencé dans InteractionEvent et métriques image distinctes, sans contenu ni métadonnées privées dans les diagnostics. Le transport mobile HTTP JSON/NDJSON et WebSocket et le HTTP local émettent une preuve server_write_completed corrélée au tour après drain effectif, pas un ACK client, une preuve de lecture/audition ni une réussite de TTS. Audio progressif : preuve seulement après flux complet et au moins un fragment WAV/PCM, pas de preuve audio sur erreur/coupure. Aucune preuve si absence de corrélation ; aucune nouvelle écriture mémoire ni API. Tests intégrés ajoutés ; CI à constater. Les preuves de clients natifs Live, STT partiel/final et mesures comparatives restent à couvrir.
- Fichiers : interaction_events.py, messages.py, orchestrator.py, turn_logging.py, perception.py, mobile_gateway.py, mobile_duplex.py, local_http.py et tests.

## 2026-11-29 — DEV-033/034/035 : question visuelle privée sur PWA

- DEV-033/034/035 : PWA, bouton PNG dans le compositeur, sélection/annulation explicites, taille maximale 1 000 000 octets, question obligatoire. POST privé authentifié vers /api/perception/image (même session opaque), après arrêt Live, une observation texte rendue sans HTML, TTS, avatar ni réessai classique. Sélection en RAM, aucun nom envoyé, remise à zéro lors de l'envoi/annulation/changement d'authentification ; abandon et rejet des résultats tardifs par génération/AbortController. Tests Node du client réel avec doubles (taille, retrait, payload, refus fournisseur sans fallback et réponse tardive). Adaptateur local optionnel toujours sans fournisseur concret sélectionné ; pas d'historique multimodal, plusieurs images, autre canal ou recette physique. CI à constater.
- Fichiers : mobile_web/app.js, salon.html, tests/mobile_live_app_test.js et documentation impactée.

## 2026-11-29 — DEV-073 : déclenchement calendaire unique

- DEV-073 : déclencheur calendaire unique optionnel, UTC normalisé depuis une date ISO 8601 avec fuseau ; les commandes existantes restent manuelles sans date. Brouillon et confirmation de version par même identité/canal propriétaire ; date à 5 s–365 j de la proposition, vérifiée à l'activation. Réveil du worker sur la prochaine échéance, admission transactionnelle et idempotente via le même garde de plans gratuits, priorité au dialogue préservée, aucun chevauchement avec une mission active du même plan, statut visible dans la liste. Pas de rattrapage des échéances passées au démarrage ni de rejeu automatique ; retard en ligne >60 s, capacité pleine ou chevauchement = occurrence manquée/écartée ; pause, révocation, empreinte du plan et limites de mission conservées. Quatre tests synthétiques ajoutés ; CI à constater. Récurrence, déclencheurs événementiels, UI et effets externes restent ouverts.
- Fichiers : mission_engine.py, tests/test_jade_routine_calendar.py et documentation impactée.

## 2026-11-29 — NRM-08/11 : projection typée et conflits explicites

- NRM-08/11 : projection typée v1 des préférences simples et explicites (Jade/Goldaj) sur la page déjà retournée par l'outil de recherche mémorielle volontaire N2/N3. Les sources restent distinctes, regroupement exact du sujet littéral/prédicat/objet, polarités contradictoires signalées `contested`, aucune affirmation de vérité, remplacement, suppression ou résolution d'identité. Le texte et la provenance canoniques restent dans les éléments originaux ; lecture globale inchangée. Aucun stockage dupliqué, aucune migration, aucun appel d'inférence, aucun changement de rappel automatique. Quatre tests ajoutés (dont recherche SQLite et effacement). Portée explicitement limitée à la page courante ; pas de garantie d'exhaustivité, de versionnage durable, de rapprochement sémantique ou de gain de latence. CI à constater.
- Fichiers : memory_facts.py, memory_service.py, tests/test_jade_memory_facts.py.

## 2026-11-29 — NRM-13 : atomicité des migrations mémoire

- NRM-13 : rendre la migration SQLite atomique : `BEGIN IMMEDIATE` avant lecture de version, exécution des DDL et triggers par instructions complètes sans commit implicite, puis migrations et version dans la même transaction. Aucun changement de version ou de rétention. Trois tests synthétiques : échec après création des tables et ALTER v8→v9 avec rollback puis reprise, échec de création à neuf, sauvegarde/restauration v8 sur copie puis migration v9 sans modifier l'original. CI à constater ; aucune base personnelle ni validation Codex.
- Fichiers : memory_store.py, tests/test_jade_memory_migration_atomic.py. Aucun changement de politique mémoire.

## 2026-11-29 — Optimisation ciblée du rappel N1 (NRM-07)

- Vérification des références conversationnelles par clé primaire SQLite, sans cast de chaque ligne, avec validation exacte de l'identifiant et TTL inchangé. Benchmark synthétique 100 000 lignes et EXPLAIN documentés dans le catalogue NRM. Aucun changement de schéma ni écriture de souvenirs. Test ajouté.
- Perception privée : ne pas annuler une opération après réception d'un résultat réussi pendant la finalisation du worker.

## 2026-11-29 — Perception privée locale (DEV-033/034)

- Première route de vision mobile optionnelle, authentifiée, PNG RGB(A) borné/validé, métadonnées retirées, aucune conservation de l'image. Adaptateur local déclaré et injecté par composition explicite ; opération bornée dans l'arbitre, résultat uniquement HTTP privé, aucun LLM conversationnel, avatar, routage public, STT ou TTS supplémentaire. Sans adaptateur : indisponible. Test HTTP et de nettoyage hors ligne. UI, formats supplémentaires, fournisseur réel, dialogue multimodal et Live non livrés.

## 2026-11-29 — Routines diagnostiques manuelles (DEV-073) et correction DEV-069

- Composition ordonnée de seules étapes locales gratuites et rejouables, persistée en SQLite par propriétaire, simulation sans effet, brouillon et activation privée versionnée, lancement via worker de missions, pause et invalidation des résultats tardifs. Aucun déclencheur automatique ni code libre. Tests hors ligne ajoutés.
- Préserve le format historique `[code masqué]` des traces de confirmation mémoire en évitant un second masquage dans `record_input` (CI 4453e16 : 1121 tests, 1 échec, 14 ignorés).

## 2026-11-29 — Lot 7 : supervision privée et masquage des confirmations

- Lot 7 / DEV-038/069 et ARC-17 : lecture privée à la demande runtime_health, raccordée au Runtime. Fenêtre locale bornée par groupe, concurrence, mesures observées, tokens déclarés ; projection limitée aux plateformes et phases connues, aucun identifiant, contenu, lecture de logs, appel réseau ni estimation d'audition/coût. Les groupes Live natifs ne sont pas assimilés aux tours classiques. Refus avant consultation pour les identités non autorisées ; revalidation après lecture. La redaction des commandes de confirmation d'action et des formulations explicites de code est étendue aux journaux détaillés et autonomes (best-effort, ne remplace pas la confidentialité du journal ni une politique de conservation). Tests synthétiques ajoutés. CI HEAD à constater ; aucun effet, appel payant ou validation matérielle.
- Fichiers : action_contracts.py, runtime_actions.py, orchestrator.py, main.py, session_logging.py, turn_logging.py, tests associés.

## 2026-11-29 — DEV-082 : négociation commune du PCM explicite

- DEV-082 / ARC-16 : négociation locale de la capacité PCM d'un fournisseur explicitement injecté. Le chemin classique, la parole anticipée et la session Stream utilisent le même contrôle booléen strict et méthode callable. SpeechPair refuse aussi directement un PCM non déclaré ; OpenAIServices expose la capacité réelle de son modèle sans appel réseau. Les chemins natifs/historiques restent compatibles. Si PCM indisponible, sélection WAV avant demande ; aucun rejeu après échec ni changement de fournisseur. Tests synthétiques de refus et d'activation, de synthèse WAV unique en Discord classique et Stream, et d'absence de ffplay. CI du HEAD à constater ; aucun test matériel ni appel facturé.
- Fichiers : provider_contracts.py, runtime_providers.py, output.py, openai_services.py et trois suites de tests ciblées.

## 2026-11-29 — DEV-082 : non-régression du contrat renderer

- CI économique de `2ce5127` : [1116 tests, 14 ignorés, un échec](https://github.com/goldaj/jade-vtuber/actions/runs/46303434257) sur l'ancienne attente d'une OSError fatale pour un renderer optionnel. Le nouveau test de continuité avec renderer natif/injecté en panne conserve les vérifications de libération unique, de dialogue effectif et d'absence de fallback. L'ancien scénario est remplacé par le contrôle distinct d'un contrat invalide : refus avant dialogue, nettoyage du renderer et du chat, aucune substitution implicite. CI du nouveau HEAD à constater ; ne pas assimiler cette correction à une recette réelle.

## 2026-11-29 — DEV-082 : isolation du démarrage du renderer

- DEV-082 / lot 6 (ARC-14/15/16 résiduels) : isolation du démarrage renderer natif ou injecté. ProviderScope refuse une même instance sous deux autorités de fermeture incompatibles et interdit l'alias d'un module à libération indépendante. Un renderer indisponible (OSError/RuntimeError) est libéré avant dialogue, sans fallback vers un autre renderer, sans changer les canaux, sans afficher le détail de panne ; un contrat invalide reste refusé. Tests de double propriété, libération exclusive et continuité de conversation avec renderer natif/injecté défaillant. Pas de hot-swap, ni migration, ni validation matérielle. CI du HEAD à constater ; ARC-14/15/16 restent ouverts.

## 2026-11-29 — DEV-089 : preuve après libération et test du lecteur natif

- DEV-089 : déplacer la preuve de lecture après fermeture PCM/libération du gate et nouvelle vérification de l'association. Test de révocation pendant la libération ; test lecteur Discord sur vrai thread d'exécuteur, contexte de tour conservé et observateur par tour (le double précédent lisait sur la boucle). CI HEAD à constater ; aucun test matériel. Suite : lot 6 du plan, modularité résiduelle ARC-14/15/16 et DEV-082, puis supervision et missions ; ne pas fermer les DEV tant que leurs critères résiduels restent ouverts.

## 2026-11-29 — DEV-089 : lecture PCM liée et sous-titres Twitch

- DEV-089 : la sortie liée réutilise le lecteur PCM progressif si le fournisseur et le transport le permettent ; sinon choix WAV avant le début de la synthèse. Une seule synthèse, aucune reprise WAV après erreur du PCM. Le contexte de tour est propagé des observations du lecteur Discord au callback d'avatar sur la boucle ; les niveaux tardifs sont ignorés après la fin. L'écriture OBS ne concerne que les réponses Twitch effectivement liées, jamais le texte vocal Discord ou privé ; nettoyage même en cas d'annulation. Trois tests synthétiques ajoutés (PCM exclusif, révocation sans replay, sous-titres). Pas de mesure matérielle, ni appel payant. CI économique et secrets de 01d88d8 réussies ; reconstruction de ce checkpoint encore à constater.
- Fichiers : output.py, discord_voice.py, test_jade_stream_delivery.py. CI HEAD à constater.

## 2026-11-29 — DEV-089/090 : frontière de capture et capacité Live

- DEV-089 : les trames Discord conservent désormais l'époque de routage observée avant la sélection du moteur et ne peuvent pas être réinterprétées après une bascule complète ; garde avant et pendant l'admission classique, capture native Live et reprise classique d'une délégation groupe après fermeture. Quatre tests de concurrence synthétiques ajoutés (dont fermeture native sans modifier la préférence). CI du nouveau HEAD à constater ; aucun essai réel.
- DEV-090 : étude du contrat GPT-Live primaire (29/11/2026) : [WebSockets](https://developers.openai.com/api/docs/guides/voice-websockets), [sessions](https://developers.openai.com/api/docs/guides/live-conversations), [délégation](https://developers.openai.com/api/docs/guides/live-delegation). Les événements d'ajout de consignes, contexte factuel et commentaire ne constituent pas une entrée conversationnelle écrite attribuée au spectateur ; le démarrage/continuation Responses concerne le backend délégué, non un tour vocal attribué. Aucun mécanisme direct suffisamment prouvé de tour Twitch typé, distinct du locuteur Discord, avec fin de réponse observable. Ne pas utiliser une instruction injectée, synthétiser artificiellement le message en audio, ni ouvrir une deuxième session. Décision conservatrice conforme au plan : Stream reste classique tant que l'association existe (même suspendue), avec fermeture préalable de Live, indication Config et préférence/budget Discord inchangés ; pas de repli pendant un tour. DEV-090 reste ouverte pour la preuve de capacité d'un futur adaptateur, pas d'activation Live Stream ni de clôture fictive.
- Fichiers : discord_voice.py, discord_live.py, test_discord_live.py ; documentation et statut de suivi. Tests distants à constater.

## 2026-11-29 — DEV-089 : contrôle privé du mode Stream

- DEV-089 — commande Config privée /api/stream : OFF par défaut, activée uniquement avec connecteur Twitch et vocal exact, compte Discord lié au propriétaire et présence d'un seul humain dans le vocal. Aucun ID client ni commande LLM. Association invalidée de manière persistante en RAM à la perte de génération/connexion/identité ou changement de participants ; OFF puis ON obligatoire. Capture classique limitée au propriétaire dans le Stream, préfiltrage Discord écrit, refus du Live pendant transition et association (y compris suspendue), clôture native préalable sans modifier le budget ni préférence. La mémoire et les autres canaux gardent leurs règles. Tests du contrôleur et authentification HTTP ajoutés. Limites : routeur WAV, pas de PCM progressif Stream ni recette Twitch/OBS réelle, contrôle UI à tester. DEV-090 reste à examiner. Aucun appel payant et aucune fusion.
- CI économique et secrets du commit `87a12b5` réussis ; reconstruction du nouveau HEAD et CI à contrôler.

## 2026-11-29 — DEV-089 : sortie vocale liée

- DEV-089 — premier incrément : OutputRouter exige la liaison du Work pour une origine marquée. Les deux entrées principales ont une sortie Discord exclusive, sans réécriture du locuteur Twitch, ni IRC/ffplay. SpeechOutput réalise une synthèse WAV unique, revalide pendant synthèse et lecture, annule sur révocation et confirme uniquement la lecture du transport. Intention/hotkey et observateur de lecture par tour autorisés pour la session liée. Historique RAM des réponses vocales Stream confirmé après livraison. Discord écrit lié conserve sa réponse texte. Pas encore d'activation Config ni de neutralisation Live ; ne pas activer Stream avant le prochain incrément. PCM progressif et sous-titres Stream restent à évaluer. Tests synthétiques ajoutés, CI du nouveau HEAD à constater.
- CI de `037e923` : [économique](https://github.com/goldaj/jade-vtuber/actions/runs/46300701581), [reconstruction quatre jobs](https://github.com/goldaj/jade-vtuber/actions/runs/46300701603), [secrets](https://github.com/goldaj/jade-vtuber/actions/runs/46300701614) tous réussis.

## 2026-11-29 — DEV-088 : association et réservation de Stream

- StreamSessions/Runtime : association explicite éphémère, clé d'historique RAM commune Twitch/vocal, provenance d'origine préservée, admission commune et contrôle de génération/annulation. Aucun ancien historique durable de conversation ni reprise intercanaux automatique injecté dans le Stream. Tests de priorité de parole déjà détectée, réservation jusqu'à lecture, indépendance mobile et refus de marquage externe.
- Pas de contrôle privé Config ou de transport Stream raccordé à cette étape. DEV-089 doit intégrer ces éléments ensemble, sans fallback ni Native Live concurrent. Correction du montage du nouveau test OBS (TemporaryDirectory déjà importé). CI économique `b5cde6d` : 1092 tests, 14 ignorés, 1 erreur de fixture NameError ; nouveau HEAD à vérifier.

## 2026-11-29 — Règle avatar Discord : mode streaming Twitch exclusivement

- Hors Stream, aucun effet Discord sur le renderer PC, les hotkeys ou les sous-titres OBS, y compris dans le chemin anticipé. Les MP restent isolés même si le mode Stream est actif. La voix continue normalement. Raccordement effectif ON à réaliser avec DEV-089/090, sans confondre GPT Live et la diffusion Twitch.
- CI économique `b87c9f0` : 1090 tests, 14 ignorés, deux erreurs de tests qui attendaient des hotkeys VTS Discord hors Stream ; nouveaux tests de non-déclenchement, le test unitaire du premier callback non bloquant reste inchangé. Ajout d'une preuve de non-publication des sous-titres anticipés. CI HEAD à constater.

## 2026-11-29 — Avatar Discord conditionné au mode Stream

- Décision propriétaire : aucune animation de l'avatar PC (intentions, lèvres, lecture audio, hotkeys) pour Discord écrit ou vocal hors mode Stream/Live de diffusion, indépendamment du moteur GPT Live. En mode Stream autorisé, réactiver ces effets pour Discord ; ne pas modifier la réponse audio/texte ni les autres canaux. Le raccordement ON doit suivre la session autorisée, jamais la seule disponibilité du fournisseur. OFF raccordé dans main et OutputRouter ; ON prévu par le contrat du routeur, raccordement session et tests d'intégration restant à faire. CI à constater.

## 2026-11-29 — Correctifs des contrôles routeur et arrêt Live

- CI économique `4b98fc8` : 1088 tests, 14 ignorés, un échec car le test d'adaptateur attendait encore un avatar PC pour un MP. Assertion de confidentialité explicite pour MP, cas Twitch conserve le contrôle d'échec renderer.
- Reconstruction Windows `c2eca88` : erreur de suppression usage.sqlite3 (WinError 32). Les appels d'observation SQLite lancés via to_thread continuaient après annulation/timeout de leur await. Suivre les tâches réelles, conserver le timeout passif, borner à huit en vol, vider à l'arrêt et attendre le superviseur annulé. Test de thread bloqué, annulation et arrêt. Aucun seuil financier ni nouvelle admission conditionnée aux dépenses. CI suivante à contrôler.

## 2026-11-29 — DEV-087 : plan unique de sortie classique

- OutputRouter calcule le plan par tour, main utilise le plan de son Work ; destinations texte, voix, présentation, documents vocal et diagnostics. Contrôle de validité avant effets, vérification native de session avant pièce jointe vocale. Production sans rediffusion console implicite ni sous-titres privés ; suppression de l'écho HTTP et des intentions PC pour mobile/HTTP/MP. Les anciens appels directs SpeechOutput gardent leur comportement de test ; aucun mode Stream ni changement Live/budget.
- Tests matrice, isolation du plan et audio console local ; montage Twitch texte active explicitement l'envoi que le vrai connecteur exige. CI économique `c2eca88` verte ; nouveau HEAD à contrôler.

## 2026-11-29 — DEV-086 : preuves et événements natifs Live

- Typage et corrélation des trois preuves de livraison effectivement observables et des résultats privés d'opérations ; aucun changement de politique ni d'accusé inventé. NativeLiveEvent valide et partage le payload de transcription/délégation au pont et au journal sans modifier les fingerprints ni la rétention. Les médias bruts, la projection multimodale et les mesures comparatives restent ouverts.
- CI économique du checkpoint `93db912` verte ; tests supplémentaires d'événements invalides, confidentialité et preuve ajoutés. CI du nouveau HEAD à constater.

## 2026-11-29 — DEV-086 : corrélation des réponses classiques

- ReplyEvent v1 conserve le Reply par référence et sa corrélation avec l'InteractionEvent, ainsi que les destinations prévues en tuple. Les traces utilisent ce plan, jamais une preuve de livraison ; le callback réel, l'audio anticipé et les droits restent identiques. Test de validation, corrélation, représentation non bavarde et calcul unique du plan ajouté.
- CI économique du premier incrément `5d5ea56` : 1080 tests, 14 ignorés, un échec documentaire (ligne vide interrompant la table DEV). Les cinq tests d'interaction ont réussi. Correction de la table sans modification du validateur. Nouvelle CI à constater.

## 2026-11-29 — DEV-086 : événements internes et réorientation Stream

- Sur la branche identité, `InteractionEvent` v1 référence l'Incoming immuable ; Work, file, clés actives, réservation et métriques utilisent le contrat. Pas de changement de destination ni des droits, aucun stockage supplémentaire, aucun appel IA. Tests de provenance, temps, file, isolation et rejet ajoutés ; CI à constater.
- DEV-086 à 090 et [plan Stream](../backlog/PLAN-STREAM-MULTICANAL.md) : transfert NRM-01..06 / RTE-01, mode classique puis Live, priorité P1 ; recette matérielle et validation Codex non effectuées.

## 2026-11-29 — Revue finale des frontières et preuves cognitives

- DEV-082 : filtrage de l'origine HTTP/mobile au point de composition avant exposition à une passerelle injectable ; erreur d'intention du renderer rendue non bloquante pour les livraisons texte. Tests avec passerelles naïves et renderer défaillant, sans transport réel.
- DEV-056/066/070 : preuves ciblées sur heure observée Live malgré flush différé/rejeu, archive privée complète (profil/règles/traits/historique) et refus de version inconnue, distinction origine commune vérifiée/hypothèse entre comptes, borne et panne du rappel. CI à confirmer sur le commit contenant ces tests.

## 2026-11-29 — DEV-067 : corrections intercanaux au prochain point sûr Live

- La préparation d'une session transporte un digest local de la révision supervisée (hors payload fournisseur). Le pont compare les règles actives au prochain retour de délégation déjà autorisée, y compris si la correction est intervenue sur un autre canal. Remplacement explicite, y compris effacement de la dernière règle, sans texte utilisateur brut ni appel d'inférence additionnel.
- Sérialisation des mises à jour, quatre tentatives maximum par session, absence de renvoi après échec ambigu pour la même révision. Une session native sans délégation conserve sa configuration jusqu'à réouverture ; les traits et le profil de base sont réinjectés à la nouvelle session. Tests d'intercanal, non-répétition, effacement et panne ajoutés ; CI à confirmer.

## 2026-11-29 — Revue DEV-060/067 : évolution et annulations

- Les observations autonomes couvrent désormais goûts, habitudes explicites et tendances comportementales descriptives, sans copie de texte ni mutation des règles. Les anciens hashes de goûts restent compatibles. Questions exclues ; deux sources L2 distinctes et identifiables après la dernière contradiction sont exigées, et un rollback est validé uniquement avec les preuves disponibles à sa révision. La suppression d'un support ne réactive pas un trait antérieur.
- Les annulations supervisées parcourent l'historique des corrections au lieu d'alterner entre les deux derniers événements. La provenance et l'idempotence existantes restent inchangées. Tests de contradiction, sources répétées/absentes, questions, rollback, oubli et annulations successives ajoutés ; CI à confirmer.

## 2026-11-29 — DEV-082 : STT/TTS indépendants et preuves de composition

- Deux fabriques indépendantes de transcription et synthèse sont désormais possibles, ou une fabrique combinée compatible ; paire incomplète/ambiguë refusée. Le runtime conserve la façade voix classique, chaque adaptateur est fermé séparément, sans synthèse de secours ni changement de défaut. La validation loopback des hotkeys s'applique aussi aux fabriques explicites.
- Tests hors réseau des composants texte Discord/Twitch, passerelle mobile, microphone, contexte hotkeys, paire de voix et garde dépenses avec collecteur substitué. Documentation de l'architecture et matrice des contrats/limites ; CI à confirmer sur cette révision.

## 2026-11-29 — DEV-082 : frontières locales de stockage, transports et rendu

- Contrats locaux `RecallBackend`, `MemoryRepository` et `IdentityTransactions`, transaction publique conservant la sémantique SQLite privée ; le noyau cognitif et la continuité intercanal ne dépendent plus de la méthode privée `_db`. Injection explicite d'un repository compatible avec le **même chemin SQLite canonique**, sans nouvelle base ni changement d'autorité/rétention. La migration vers un autre dialecte ou stockage distant n'est pas livrée.
- `RuntimeComponents` fournit des fabriques de confiance pour repository, renderer, hotkeys, passerelles HTTP/mobile, Discord/Twitch texte et microphone. Les routes et protections du chemin CLI restent identiques. Une substitution explicitement demandée invalide échoue sans repli vers un connecteur réel ; la rotation native Twitch reste incompatible avec un transport injecté. Les fabriques ne sont pas des outils du LLM. Tests de raccordement/défaillance et de fermeture ajoutés ; CI à confirmer.

## 2026-11-29 — DEV-082 : garde de substitution et activité PCM locale

- Un fournisseur Live explicitement injecté exige un namespace d'état distinct : registre des sessions, journal et usage sont isolés du défaut, le collecteur injecté doit écrire dans ce périmètre. Aucun changement de chemin pour la CLI normale. Le web injecté conserve son journal et ses limites sans exiger la clé Tavily ; le défaut exige toujours ses identifiants.
- Contrat PCMActivityBackend local pour les mesures d'activité classique et Live Discord, sans capture ni réseau. Défaut RMS inchangé ; échec du détecteur explicite traité sans admission Live nouvelle et avec abandon du tampon classique. Le segmenter expose ses utilisateurs actifs au lieu d'imposer son dictionnaire interne. Tests synthétiques de sélection, erreurs, namespace et Live ajoutés/étendus ; CI à confirmer.

## 2026-11-29 — DEV-082 : composition explicite des fournisseurs (branche de travail)

- Contrats de voix, Live Discord et dépenses complétant les Protocols dialogue, recherche et Live mobile ; `RuntimeProviders` injecte des fabriques séparées dans `main.console`, avec validation des capacités requises et fermeture unique via AsyncExitStack. Les fournisseurs optionnels non fournis restent indisponibles, jamais remplacés implicitement par OpenAI/Tavily. Le mode démo refuse la sélection explicite.
- Le chemin CLI actuel est conservé. La voix explicite conserve les intentions ; l'admission Live Discord exige toujours le collecteur et les limites existantes. L'injection est un point d'intégration/test, pas une migration de production ni un nouvel adaptateur local. Le changement de fournisseur Live réel devra isoler les journaux d'identifiants distants. Tests synthétiques ajoutés ; CI à confirmer.

## 2026-11-29 — DEV-060 : évolution individuelle sourcée (branche de travail)

- Registre de traits autonomes dans SQLite, sans copie des souvenirs : historique des observations et pointeur de révision par préférence. Une Core autobiographique librement choisie peut ancrer un goût explicite ; deux observations ordinaires retenues et confirmées dans les réponses de Jade sont nécessaires pour une évolution L2. Les L2 imposées par le propriétaire ne déclenchent jamais cette mutation. Aucune inférence supplémentaire ni polling.
- Contradiction et retour arrière local sur preuve encore présente, validation du texte référencé, FK supprimant les preuves effacées et invalidant le pointeur actif. Pas de résurrection automatique d'une ancienne préférence après oubli ; expiration L2 recontrôlée. Le profil de base et les règles supervisées ne sont pas modifiés.
- Le snapshot d'identité prend une lecture transactionnelle profil/règles/traits ; traits injectés comme données non prescriptives dans classique et ouverture Live, à côté des souvenirs existants. L'ancien mécanisme de repères mémoire reste disponible. Critères prudents de détection linguistique, pas de généralisation libre à tout comportement. Tests synthétiques ajoutés ; CI et comparaison qualitative restantes.

## 2026-11-29 — Correctifs CI des lots DEV-067/070/071

- La normalisation des commandes conserve le préfixe !. Rétablissement du libellé de provenance interlocuteur= et de l'ancrage Core relationnel de l'interlocuteur vérifié lors d'une salutation ; le rappel global reste libre et les sujets non pertinents ne déclenchent pas une recherche arbitraire.
- CI du commit 9611224 : 1018 tests exécutés, 14 ignorés, deux erreurs de parsing de commande et deux régressions du rappel existant ; les tests dédiés aux associations ont réussi. Ces quatre défauts sont corrigés ici, nouvelle CI requise. Aucune modification ni suppression des assertions existantes.

## 2026-11-29 — DEV-070 / DEV-071 : rappel associatif et naturel (branche de travail)

- Sélection locale des mots significatifs, enrichissement des allusions à partir de deux tours récents du compte vérifié (autre scope uniquement sur indice intercanal explicite), filtrage lexical avant le rang existant. Pas de rappel arbitraire sur un sujet sans correspondance ; l'autobiographie garde son rôle d'ancrage et l'outil volontaire reste exhaustif.
- Expansion associative à un saut depuis deux souvenirs pertinents, au plus deux recherches locales et quatre candidats supplémentaires, provenance/ID/date/termes partagés, hypothèse distincte d'une origine de message commune. Pas d'embeddings, de copie ni de persistance des liens. Recontrôle des IDs et expiration avant injection ; N1 expiré également filtré à la recherche.
- Contexte borné à 2700 octets UTF-8 et métadonnées complètes, commun classique/délégations/ouverture Live ; allusion native incertaine orientée vers la délégation existante. Pas d'appel systématique ni de promesse de mise à jour pendant une session native sans délégation. Épreuves synthétiques de pertinence, absence de faux rappel, oubli, scopes, bornes ; CI à confirmer.

## 2026-11-29 — DEV-067 : corrections supervisées (branche de travail)

- Registre SQLite privé des règles de style typées et des révisions, vérification transactionnelle du propriétaire lié, dédoublonnage par message, annulation et effacement de l'historique ciblé. Aucune commande ne peut modifier le prompt de base, les Core, permissions, secrets ou budgets. Les identifiants de rejeu sont hachés, pas de texte brut supplémentaire.
- Commandes !jade-correction et formulations durables déterministes en français (concision, humour, ton, registre, exemples ; portée globale/technique/créative/quotidien). Les feedbacks ambigus ne produisent aucune mutation ; pas de nouvel appel IA. La liste/annulation/effacement sont locales à la logique d'identité.
- Snapshot commun des règles pour classique et nouvelles sessions Live. Une correction déléguée peut actualiser le bloc de style par instructions.append à la frontière de délégation, au plus quatre fois par session ; si indisponible, la règle reste enregistrée et s'applique à la prochaine ouverture. Les mises à jour externes en cours de parole ne sont pas forcées. Tests synthétiques ajoutés ; compatibilité du fournisseur réel à recetter, aucune dépense.

## 2026-11-29 — DEV-066 : identité portable (socle, branche de travail)

- Profil de base versionné dans la SQLite privée existante, initialisation depuis le prompt explicitement configuré, historique de révisions et retour arrière local ; export/import du profil avec contrôle d'intégrité et archive mémoire privée inchangée. Aucun prompt privé dans Git, aucune modification par un LLM, aucune requête supplémentaire.
- Dialogue classique et ouverture Live utilisent une même méthode de snapshot. ChatBackend et capacités optionnelles dans provider_contracts ; les transports et leurs politiques restent inchangés. Tests de deux doubles de backend et redémarrage/rollback ; le comportement réel de modèles différents n'est pas encore mesuré.
- Correction documentaire de 19 champs de dépendances dans le commit c76c656 : identifiants canoniques seuls dans la colonne, références prospectives et conditions conservées dans les critères. Contrôle structurel reproduit : 143 cartes canoniques dont 2 archivées, 141 indexées, aucune dépendance inconnue/circulaire. La CI DEV-056 a exécuté 1011 tests, dont les deux nouveaux tests horodatage OK ; 14 ignorés, seul le validateur documentaire en échec. La CI du présent lot doit confirmer la correction. Aucune base privée ouverte.

## 2026-11-29 — DEV-056 : horodatage de la mémoire (branche de travail)

- Heures observées par rôle dans les tours N1 (migration additive SQLite v9, anciennes heures inconnues), distinctes de la sauvegarde. Métadonnées transmises au dialogue classique et à la reprise Live ; conservation des dates de réception des fragments Live dans le journal, y compris reprise différée.
- Dates complètes pour le contexte automatique N2/N3 et N1, données brutes inchangées ; droits et rétentions inchangés. Pas de reconstitution de l'heure réelle de parole à partir d'un offset fournisseur sans ancre fiable. Le format archive accepte v9 ; un ancien binaire v8 ne peut pas ouvrir une base migrée, utiliser une copie privée avant tout essai réel.
- Fichiers : memory_time/messages/memory_store/memory_service/memory_transfer/dialogue/context_selection/live_bridge/personality_evolution, tests ciblés. Risques : migration et budget de contexte. Tests CI à vérifier sur la PR #60 ; aucune base privée ni API utilisée.

## 2026-11-28 — Chargement du r21 dans la PWA

- Le préchargement des 18 gestes r21 s’effectue une requête à la fois, après l’affichage du modèle. Le catalogue et le manifeste r21 retentent une fois en cas d’échec réseau transitoire. [Diagnostic et recette](handoffs/2026-11-28-codex-chargement-r21-mobile.md)

## 2026-11-28 — Friponne rapide sur GPT-Live

- Le propriétaire a validé dans le Playground la voix **Jade H - Friponne rapide**, dont la description fixe un débit rapide et régulier dès la première syllabe. Mobile et Discord Live reprennent sa description exacte via le profil `friponne`. La consigne « rap god » et les rappels pour les résultats d’outils restent appliqués. L’identifiant de la voix relève de la configuration privée. [Passation](handoffs/2026-11-28-codex-friponne-rapide-live.md)

## 2026-11-28 — Retrait du traitement audio de Friponne

- Après écoute, le propriétaire retire l’essai de `cd437aa` à cause du timbre modifié et des variations de vitesse audibles. Le mobile reprend la lecture WebRTC directe et Discord Live retrouve sa conversion PCM d’avant l’essai. La consigne de débit rapide reste dans les prompts de Jade et de Friponne. Les fichiers de code et de tests audio correspondent à la référence `01351b1`. Compilation et 43 tests ciblés réussis. [Passation](handoffs/2026-11-28-codex-friponne-tempo-live.md#retrait-après-écoute)

## 2026-11-28 — Essai de lecture accélérée de Friponne

- Le propriétaire a demandé de publier l’état courant de `develop` sur `main` avant l’essai. Le commit `main@ad1e1e6` contient l’arbre de `develop@01351b1`.
- Sur `develop`, la sortie mobile WebRTC et la sortie PCM Discord Live visent une lecture à ×1,10 pour Friponne, soit environ +1,65 demi-ton à la vitesse cible. La lecture se rapproche de ×1,00 si le tampon est peu rempli. La fermeture libère le tampon et l’animation suit le signal joué. L’écoute sur Redmi et Discord reste à valider. [Passation et recette](handoffs/2026-11-28-codex-friponne-tempo-live.md)

## 2026-11-28 — Débit rapide de Friponne dans GPT-Live

- Sur mobile et dans Discord Live, la direction de Friponne demande désormais de parler le plus vite possible du premier au dernier mot, pour chaque réponse. Les consignes de ralentissement, de pause obligatoire et d’articulation sortent de ce profil. Le même débit s’applique aux résultats des outils. [Passation et recette](handoffs/2026-11-28-codex-friponne-debit-rapide.md)
- Le prompt d’origine indique que Jade parle vite en permanence et joue ses différentes intentions par la voix. [Personnalité de Jade](../../prompt_chat.txt)

## 2026-11-27 — Nettoyage du dépôt après sauvegarde de develop

- `main@e5dd826` contient l’arbre exact de `develop@56eb108`, vérifié avant le nettoyage. Les références de branches et leurs assets Git LFS ont été sauvegardés avant le retrait des branches temporaires.
- Retrait des anciens adaptateurs Twitch et mobile, du déclencheur d’arrivée Discord et de fonctions de capture sans appelant. La configuration privée des transports actifs et les commandes indépendantes restent disponibles.
- Retrait de six dérivés mobiles hors des manifestes utilisés. Catalogue d’actifs et empreintes du paquet r21 mis à jour.
- Guides courants actualisés sur le Live, le r21, la mémoire et les installations. Contrôles et périmètre dans la [passation de nettoyage](handoffs/2026-11-27-codex-nettoyage-depot.md).

## 2026-11-27 — Triste et Colère, neuf intentions sur r21

- Le contrat de dialogue, les directions vocales Realtime WAV/PCM, les consignes Live natives/déléguées et le catalogue visuel acceptent `sad` et `angry`. La détection Live privilégie le réconfort et l'émotion propre explicitement exprimée par Jade ; un préambule isolé attend la suite. Les balises restent absentes du texte, de l'historique et de la parole.
- Quatre nouvelles motions r21, sources de courbes éditables et exporteur reproductible ; poses du visage, regard, posture et oreilles dédiées. Les deux manifestes du paquet exposent neuf intentions / dix-huit variantes. Les quatorze motions antérieures, le MOC v49.1 et les textures sont conservés. ART-015 est différée faute d'accès natif, conformément à l'arbitrage du propriétaire.
- Contrats Python/JavaScript, contre-revues distinctes, contrôle Cubism Core des dix-huit motions et recette WebGL locale du véritable r21 avec audio synthétique. Aucun rendu ni recette r20. La recette acoustique fournisseur et les observations physiques Redmi restent en REC-053 ; ART-014 reste À valider. [Passation, preuves et limites](handoffs/2026-11-27-chatgpt-intentions-r21-implementation.md).
- La vérification de l'export privé a révélé l'absence préexistante des décors publics Cuisine/Salon dans son allowlist : ajout des deux AVIF nécessaires, sans exporter l'atelier ni les modèles. Les tests d'assets restent obligatoires dans le dépôt complet et sont explicitement ignorés uniquement dans un export marqué qui exclut entièrement l'atelier.
- **Arbitrage complémentaire du propriétaire :** suppression des tests et des scripts de recette propres au r20, maintenu disponible sans maintenance. Chargement, cadrages, visibilité, gestes et cycle de vie sont recouverts sur r21 ; les tests du mode vocal classique restent distincts et conservés. Le cadrage utilise les repères du plan portrait r21 sans comparaison à l'ancien modèle. Le bloc JavaScript de CI utilise Bash sur Linux et Windows pour qu'un échec intermédiaire ne soit plus masqué par une commande ultérieure réussie, défaut effectivement observé dans la première CI de la PR #55.

## 2026-11-27 — Continuité de la parole dans Discord Live

- Pendant les réponses Discord Live, les fragments audio arrivent au lecteur indépendamment de la file bornée qui traite les transcriptions, les délégations et les relevés d’usage. En solo, 60 ms de signal vocal continu déclenchent l’interruption et l’envoi de la nouvelle prise de parole. Une demande d’arrêt reconnue reste immédiate. [Passation et recettes](handoffs/2026-11-27-codex-saccades-discord-live.md)

## 2026-11-27 — Salon portrait statique

- Ajout du troisième décor Salon, AVIF 941 × 1672 choisi par le propriétaire, dans le sélecteur Accueil et les préférences persistantes. Cadrage commun avec la cuisine ; aucune animation de décor, aucune modification du modèle ou de la chambre.
- Le chargeur met en cache les sources décodées par pièce, ignore les chargements obsolètes et conserve la dernière pièce valide en cas d'erreur. Tests de sélection, de persistance, de cadrage et de passerelle étendus. Asset vérifié (232741 octets, SHA Git `2e74be0113616631e92eeb98c695ee9e7703c671`). CI et recette sur téléphone à confirmer. [Passation](handoffs/2026-11-27-chatgpt-salon-portrait.md)

## 2026-11-27 — Fidélité des aigus sur Discord Live

- Le propriétaire entend une différence entre Friponne sur le mobile et sur Discord Live et préfère le rendu mobile. La conversion du PCM de GPT-Live vers Discord utilise maintenant une interpolation à huit points. Elle préserve mieux les aigus tout en gardant des trames de 20 ms. L’écoute comparative reste en REC-052. [Passation](handoffs/2026-11-27-codex-rendu-friponne-discord.md)

## 2026-11-27 — Cuisine portrait statique

- Nouveau fond AVIF 941 × 1672 choisi par le propriétaire, retrait du précédent WebP et des calques SVG/CSS de la cuisine. Cadrage portrait commun aux deux décors et au r21 ; chambre animée et modèle classique préservés. La cuisine est chargée à la demande, sans animation.
- Tests de sélection, gestes et contrat de passerelle adaptés ; vérification de l'asset (146261 octets, SHA Git `64c660bcc6deeb598e286412bb2677b9c4275634`). CI et recette visuelle Android à vérifier. [Passation](handoffs/2026-11-27-chatgpt-cuisine-portrait.md)

## 2026-11-27 — Friponne sur GPT-Live

- Le propriétaire a choisi Friponne après l’avoir entendue dans le Playground OpenAI. Le profil `friponne` dans `live_voice.py` et `live_config.py` associe la voix enregistrée à sa direction francilienne et demande un enchaînement des mots légèrement plus rapide. Le mobile et Discord Live utilisent la même consigne. Le profil `petillante` reste disponible.
- Le propriétaire a confirmé le choix après une seconde écoute de 25 secondes portant sur le débit ajusté. L’écoute du nouveau débit avec r21 reste ouverte. [Passation et vérifications](handoffs/2026-11-27-codex-voix-friponne.md)

## 2026-11-27 — Pastille Live et micro coupé

- La pastille distingue le micro coupé en bleu clair de la veille avec micro ouvert en bleu foncé. La couleur bascule au moment du clic, y compris pendant la fin de lecture. [Passation et recette REC-050](handoffs/2026-11-27-codex-pastille-live.md)

## 2026-11-27 — Intonations et mouvements de Pétillante en Live

- Le profil Pétillante garde la voix enregistrée et la consigne choisie. GPT-Live reçoit une direction d’intonation selon le contexte et un débit légèrement plus vif. Les tours délégués reçoivent leur propre consigne de jeu silencieuse. La configuration résolue par le fournisseur est comparée si elle est présente, sans publier d’identifiant.
- Les réponses natives déclenchent les mouvements existants à partir d’indices de transcription. Les délégations réutilisent l’intention du dialogue. Les tests contrôlent le montage des consignes, la projection des intentions sur plusieurs échanges et le retour au repos. [Passation et recette acoustique](handoffs/2026-11-27-codex-petillante-intentions-live.md)

## 2026-11-27 — Reprise du Live mobile après une fermeture non confirmée

- La passerelle et la PWA distinguent la fermeture en cours, l’ancienne session connue sans terminal et la création ambiguë sans identifiant. L’action de reprise peut retirer une génération arrêtée localement tout en gardant son usage indéterminé. Le retour de disponibilité ne déclenche aucune capture automatique. [Diagnostic et reprise](handoffs/2026-11-27-codex-reprise-fermeture-live-mobile.md)

## 2026-11-27 — Pétillante sur GPT-Live

- La candidate Pétillante enregistrée sert de voix à l’essai dans Jade. La consigne de session choisie par le propriétaire vise un registre très aigu, un jeu inspiré du manga et un accent français de France.
- `JADE_LIVE_VOICE_STYLE=petillante` associe cette consigne au profil d’essai et exige l’ID de la voix dans `JADE_LIVE_VOICE_ID`. Le serveur applique la consigne à l’ouverture des sessions Live mobiles et Discord, avec le contexte de Jade. La voix et l’identifiant de l’essai sont conservés dans le projet API et dans la configuration privée du poste.
- Le Playground a produit une réplique dans une session de 21 secondes. La recette avec l’avatar r21 reste ouverte en [REC-052](../backlog/02-RECETTE.md#rec-052--voix-friponne-avec-lavatar-de-jade-ancienne-dev-041). [Passation](handoffs/2026-11-27-codex-voix-petillante.md)

## 2026-11-27 — Commande du Live Discord et couleur de la conversation mobile

- Le salon Discord n’émet plus de salut automatique à l’arrivée. Le moteur Live possède la sortie vocale jusqu’à la fin de sa session. Les réponses classiques prennent la suite à la prochaine interaction admissible après bascule.
- **Suivi Discord**, au-dessus de **Suivi OpenAI** dans Config, rapporte les minutes observées du mois Europe/Paris. La case serveur **Activer GPT-Live sur Discord**, cochée par défaut, permet de couper le Live et de réautoriser la politique automatique.
- Les indicateurs Live mobiles suivent la parole captée et la voix reçue après la première ouverture. Contrôles hors réseau du panneau, du compteur, de la bascule exclusive et de deux tours mobiles successifs. [Passation et recette](handoffs/2026-11-27-codex-discord-live-control.md)

## 2026-11-27 — Micro Live et indicateur dans la scène

- Accueil et plein écran reprennent l’activation et la coupure du micro Live par appuis successifs. Config conserve le choix Live/classique. Aucun texte de micro ne s’affiche sur la scène. La pastille occupe le coin de la scène dans les quatre vues. Le mot « Live » reste sur Accueil fenêtré.
- Les trois indicateurs sont bleus en veille. Le micro est rempli quand il écoute en veille. Le rouge correspond à la connexion ou à une session active avec la capture ouverte. Les tests d’intégration vérifient les appuis, la veille, la reprise et la coupure. [Décision et recette](handoffs/2026-11-27-codex-mobile-live-playback.md#mise-à-jour-du-micro-et-de-la-pastille)

## 2026-11-27 — Lecture et interface du Live mobile

- Le lecteur natif joue la piste distante WebRTC et l’analyseur alimente la bouche et la motion de réponse. Le graphe Web Audio reprend en cas de lecture native refusée. Le nettoyage retire le lecteur et empêche les reprises tardives. Le bouclage WebRTC synthétique dans Chromium reproduit le silence de l’ancien graphe et mesure un signal après le raccordement du lecteur. Recette Redmi encore ouverte.
- Sur Accueil et en plein écran, le micro Live est rouge et passif. La pastille rouge indique Live dans toutes les vues et affiche « Live » sur Accueil uniquement. La capture s’active et se coupe depuis Config. Les retours visibles du micro sont donnés par la couleur. L’icône de sortie plein écran est centrée.
- Le toucher sur la silhouette r21 prend la priorité sur le menu natif de la WebView pendant le maintien. Vérifications ciblées de l’interface et des gestes. [Passation et recette](handoffs/2026-11-27-codex-mobile-live-playback.md)

## 2026-11-27 — Suivi CI Windows du lot Discord Live

- La [CI de `0122897`](https://github.com/goldaj/jade-vtuber/actions/runs/45960438650) réussit sur Linux mais Windows atteint la limite globale de huit minutes. Le journal contient deux erreurs dans les tests du suivi mensuel, un échec de test mémoire compatible avec une persistance lente et un timeout de 180 s dans la suite complète relancée depuis l'export.
- **Arrêt réellement terminé :** `global_spend.py` et `discord_live_policy.py` conservent la responsabilité de leurs threads SQLite/HTTP jusqu'à leur terminaison effective, avant de rendre l'annulation. Toutes les sources de collecte sont attendues, y compris après annulations répétées. Deux tests avec une connexion SQLite tenue par une barrière reproduisent le défaut avant correction puis passent après ; aucun seuil ni délai fournisseur augmenté.
- **Fixture mémoire :** `test_live_bridge.py` n'annule plus une action métier pendant son commit à cause d'une limite arbitraire de trois secondes. L'attente reste bornée par le délai réel de délégation et une marge de persistance ; assertions L2/Core conservées. Le scénario injectant une persistance lente est rouge avant et vert après, sans modification du runtime mémoire.
- **Couverture export conservée :** `test_jade_publication_export.py` conserve smoke isolé, imports, fichiers attendus et réexport. `tools/jade_preview_tests.py`, explicitement allowlisté, exécute toute la suite exportée dans un job CI séparé sur Linux et Windows, avec sortie continue. Chaque job garde huit minutes ; il n'y a plus une seconde suite complète cachée dans la première. Isolation des modules et retrait des credentials conservés.
- Contre-revues indépendantes positives, suites ciblées puis validations complètes du dépôt et de l'export ; résultats et limites dans la [passation du lot](handoffs/2026-11-27-chatgpt-discord-auto-live.md#suivi-ci-windows-après-0122897).

## 2026-11-27 — Config mobile simplifiée et sauvegarde automatique des réglages

- **Demande propriétaire :** renommages Config/Paramètres/Modèle/Gestion GIT/Associer un compte, suppression des paragraphes et encarts signalés, cases Live/voix/rappels, facturation limitée aux montants/date/lien, logs toujours en défilement automatique. `salon.html`, `app.js` et les feuilles de style assurent ces parcours ; les états d’échec restent explicites. Les libellés de succès injectés après association sont également raccourcis.
- **Disposition et appui :** Décor/Recentrer sortent de `.room` vers un bandeau dédié ; les mini-scènes et le plein écran gardent leur comportement. Effet d’appui commun aux boutons du salon, de connexion et de la page de secours, sans perturber les transformations du micro ou du plein écran.
- **Persistance :** nouveau `preferences.js`, chargé avant le client et servi/exporté avec lui. Stockage local versionné et à champs autorisés pour les réglages non sensibles ; restauration du modèle/décor, des animations et des secousses ; voix ON seulement au premier usage. Le registre serveur reste maître du choix Live. Aucun jeton, dialogue, audio, bail ou capture sauvegardé ; aucune reprise automatique du micro.
- **Vérifications :** tests de réouverture réelle des modules, erreurs de stockage et de sélection, notifications avec permission/souscription simulées, voix coupée appliquée à la requête, log automatique, suites frontend et contrats Python. Rendu Chromium contrôlé sur quatre formats et cinq vues ; huit états de bouton enfoncé vérifiés. Détails et résultats consolidés dans la [passation](handoffs/2026-11-27-chatgpt-mobile-config.md).
- **Limites :** sauvegarde locale liée au navigateur/origine ; le retrait des données de l’application la supprime. La validation visuelle utilise le vrai décor et des états simulés, sans capture, appel IA ni observation physique sur le Redmi. Aucun changement des assets artistiques ou des règles Discord.

## 2026-11-27 — DEV-052 → REC-051 : Discord Live automatique et interrupteur global

- **Demande complémentaire du propriétaire :** développer maintenant Discord Live avec sélection automatique selon les dépenses API mensuelles globales, et un unique paramètre code ON/OFF. `discord_config.py` porte `DISCORD_ENABLED` ; configuration, CLI et préflight appliquent OFF avant les connecteurs, même avec `--all-channels`. Anciennes variables privées Discord ignorées ; mobile indépendant.
- **Collecte et décision :** nouveaux `global_spend.py` et `discord_live_policy.py` : organisation OpenAI entière, compte Tavily, change ECB, mois Europe/Paris, seuil complet/frais 50 EUR ou estimé 40 EUR, sources inconnues explicites, verrou mensuel persistant et usage Live dédupliqué. Réservations ouverture/clôture atomiques et durables, exposition non observée distincte puis rapprochée de l'usage final. Aucun quota inutilisé ni réserve future compté comme consommation ; aucun budget financier mobile.
- **Voix :** nouveaux `discord_live_provider.py` et `discord_live.py`, raccords `main.py`/`discord_voice.py`/`live_bridge.py` : PCM primaire WebSocket, solo natif et groupe après admission STT, contexte/mémoire/outils, lecture Discord, pièces jointes et clôtures persistantes sans replay ambigu. Nettoyage ordonné et buffers bornés.
- **Documentation et tests :** architecture Discord, guides actuels, décision AGENTS, transfert unique DEV-052 → REC-051 et passation ; régressions switch, collecte, calcul, fournisseur, adaptateur et pont partagé. Les contre-revues vérifient annulation, reprise après crash, fin d'usage avant effacement et changement de moteur au milieu d'un tour.
- **Limites :** 40 EUR est le régime des relevés standard, sans garantie de facture plafonnée. Sans données de coûts nécessaires, classique disponible avec motif. Groupe plus lent que solo ; recette réelle Discord/Redmi encore À valider. [Preuves et reprise](handoffs/2026-11-27-chatgpt-discord-auto-live.md).

## 2026-11-27 — DEV-055 : reprise et correctifs du Live mobile

- **Défaut d’ouverture :** `LiveConfig.session_config` envoyait les événements serveur autorisés comme chaînes, alors que la référence OpenAI et le SDK épinglé 3.42.1 exigent des objets `ServerEventSelector`. Format corrigé dans `live_config.py`, validation avant réseau renforcée dans `live_provider.py`. Les quatre événements autorisés et l’interdiction des commandes frontend sont conservés.
- **Interface :** `live-client.js` ne conserve plus le libellé temporaire de fin de réponse dans le champ des diagnostics. L’état `draining` pilote déjà ce message ; la fermeture l’enlève sans effacer les erreurs fournisseur. Régressions sur délai, terminal serveur et conservation des diagnostics.
- **Kit vocal :** `live_voice.py` et `scripts/live_voice_preview.py` ne mentionnent plus de budget mobile. La préparation demeure hors ligne, sans création ni écoute de voix.
- **Vérification et risque :** test du corps HTTP réellement capturé validé par le modèle officiel `DataChannelConfig`, échec reproduit avant correction, rejets locaux des anciens formats, suites ciblées et contrôle documentaire. Aucun appel fournisseur réel ni kill Android observé ; ces recettes restent REC-044 à REC-050. La correction de schéma ne prétend pas prouver l’accès du compte ni la négociation WebRTC. [Passation et résultats](handoffs/2026-11-27-chatgpt-live-resume.md).

## 2026-11-26 — DEV-054 : Live mobile par défaut, sans plafond financier

- **Suivi CI Windows :** sur `893182c`, le scénario de migration de `test_live_usage.py` gardait sa connexion SQLite de fixture ouverte après la transaction. Windows refusait la suppression du fichier temporaire, également dans l'export autonome. Fermeture explicite et déterministe de cette connexion ; les assertions de migration sont conservées. Le runtime ferme déjà ses connexions dans `finally` et ne change pas. Vérification ciblée usage puis nouvelle CI Linux/Windows ; [preuve de l'échec initial](https://github.com/goldaj/jade-vtuber/actions/runs/45900608688).
- **Correction produit demandée :** Live activé et sélectionné par défaut sur mobile ; choix classique explicite conservé dans Profil. Suppression des plafonds quotidien/mensuel et de la réserve backend introduits au premier lot. Les anciennes variables de montant sont ignorées, sans devoir renseigner de budget privé.
- **Code :** configuration, gestionnaire et raccord Live ; `live_usage.py` remplace le ledger budgétaire par une observation passive, avec reprise des données existantes. Une panne du suivi ne bloque ni conversation ni outils. Les baux, arrêts, fermetures et déduplications métier restent indépendants et conservés.
- **Interface :** préférence chargée avant tout geste vocal, module Live indépendant des assets visuels, indisponibilité expliquée, échec de chargement visible et reprise. Les refus OpenAI sont classés sans publier leurs contenus privés. Aucun microphone ni session distante n'est déclenché par le seul défaut ON.
- **Discord :** diagnostic isolé ; le futur DEV-052 conserve exclusivement 50 EUR/mois ou 40 EUR si suivi incomplet, toutes API confondues, sans effet sur le mobile. Adaptateur et automatisme Discord non activés dans ce correctif.
- **Vérifications et limites :** tests hors ligne de migration, absence de plafond, panne du suivi, délégations, fermeture, fournisseur et frontend ; commandes navigateur et compilation. Preuves consolidées et contre-revues dans la [passation DEV-054](handoffs/2026-11-26-chatgpt-live-mobile-default-no-budget.md). Les recettes OpenAI/Redmi restent REC-044 à REC-050 ; aucune observation matérielle présumée. Le préparateur de voix respecte désormais la limite de prompt de 2 000 caractères.

## 2026-11-26 — Conservation des sources locales du visage r21

- Ajout de la planche de référence, de la source Cubism v45.5, de trois dossiers d’exports intermédiaires et de la sonde Node de rotation. Le manifeste mobile continue de charger la v49.1 validée. Les anciennes textures communes sont dédupliquées par Git LFS. [Sources et rôle de la sonde](handoffs/2026-11-26-codex-volume-visage-r21.md)
- Contrôles sur le poste : les 14 binaires ajoutés correspondent à leurs pointeurs LFS (taille et SHA-256). Le vérificateur des assets valide les 250 fichiers de son manifeste et les 87 références. La sonde passe le contrôle de syntaxe Node.

## 2026-11-26 — Intégration du Live mobile sur develop pour recette

- Après `8c10150`, Windows réussit ses 864 tests (2 skips), mais Linux atteint la limite du job pendant la fermeture du contrôle Live. Une reproduction sur sockets locales confirme qu'un envoi absorbant une annulation pouvait laisser le bail armé et bloquer la demande de clôture fournisseur derrière un `gather` de nettoyage. `mobile_live.py` libère désormais la session avant le nettoyage borné, et ses boucles ne repartent plus après l'arrêt. `mobile_duplex.py` et le contrôle Live utilisent `asyncio.timeout` avec les mêmes délais réseau pour préserver les annulations sous Python 3.11. Test de régression ciblé et préservation des contrôles de terminal fournisseur ; aucun budget, modèle, voix ou flag privé modifié.
- CI Windows sur `182a8a3` : trois scénarios du pont Live supposaient que les fragments arrivaient en 40 ms et que la persistance se terminait en 100 ms. Les écritures SQLite plus lentes rendaient les assertions prématurées et la suppression des fichiers temporaires concurrente avec leur utilisation. `test_live_bridge.py` synchronise désormais les opérations dont il vérifie le résultat ; les délais et fermetures du code produit restent inchangés. Le test de fermeture bornée demeure distinct. Revalidation ciblée du pont et de l'export, puis CI Linux/Windows.
- Vérification après intégration `2b80c31` : la CI révèle une extraction trop courte du Profil dans `mobile_avatar_models_test.js`, interrompue par la sous-section Live. L'ascendance réelle du sélecteur est inchangée ; le test suit désormais les sections imbriquées jusqu'à la fermeture du Profil en conservant les contrôles d'appartenance et d'unicité. Aucun HTML ni code produit modifié par ce correctif ; les 25 commandes de l'étape navigateur sont revérifiées.
- Le propriétaire autorise l’intégration du lot `90ec0c7` pour effectuer son test. Fusion avec develop `b4a85e8`, en conservant les nouvelles cartes DEV-053 / ART-014 et leur passation. Seul le backlog se chevauche ; aucun conflit de code, historique et assets conservés.
- État fonctionnel, guides, atlas, backlog et passation actualisés. REC-044 à REC-050 restent À valider ; DEV-041 conserve la voix à sélectionner et DEV-052 la future politique Discord 50/40 EUR.
- Code identique au lot testé : 864 tests, zéro échec, 12 skips Discord optionnels. Contrôles documentaires/backlog et différences de code revérifiés pour l’intégration. Les flags/budgets privés ne sont pas activés à distance ; main n’est pas modifiée par cette livraison. [Passation et test](handoffs/2026-11-26-chatgpt-live-mobile-implementation.md#intégration-sur-develop-autorisée-le-26-novembre-2026).

## 2026-11-26 — Live mobile raccordé sur branche dédiée

- **Périmètre :** `feat/live-mobile-20261126`, develop repris au `6dc8d1b`, aucune fusion develop/main. Sept US logicielles transférées en REC-044 à REC-050 ; voix originale DEV-041 partiellement préparée, future politique Discord 50/40 EUR ajoutée en DEV-052.
- **Fonction :** Profil ON/OFF, bail exclusif avant capture, VAD/pré-roll et WebRTC, watchdog/fermeture confirmée, budgets privés, pont persona/mémoire/outils, chat et avatar sur la sortie réellement jouée. Classique et transport Discord conservés, capture jamais restaurée automatiquement.
- **Code :** modules `live_*`/`mobile_live.py`, raccord `main.py` et gateway/duplex, configuration/préflight, façade Runtime/Dialogue/mémoire, scripts frontend et kit vocal hors ligne. Export de prévisualisation mis à jour pour les deux scripts Live. Aucun changement des modèles ou assets 2D.
- **Contrôles :** fournisseur simulé, ledger concurrent, courses et pannes de sessions, vrais HTTP/WS loopback, vrai Runtime/SQLite/outils avec modèle simulé, suites JS et non-régressions. Les preuves chiffrées finales sont dans la [passation](handoffs/2026-11-26-chatgpt-live-mobile-implementation.md). Assertion de décor devenue obsolète reproduite sur develop puis actualisée sans changer le décor.
- **Limites :** pas d'appel payé ni d'essai Redmi/OpenAI. Les fermetures inconnues et coûts non réconciliés restent conservateurs ; les coûts backend sont estimés. Aube API non confirmée, Brise explicite ; création/écoute et choix de voix restent ouverts. Flags et budgets par défaut fermés. [Architecture](../architecture/LIVE_MOBILE.md).

## 2026-11-26 — Jade mobile v49.1 validée sur téléphone

- Le propriétaire a validé la rotation continue du visage du modèle debout dans la PWA. Le manifeste mobile référence l’export Cubism SDK 5.0 et ses trois textures. La [source Cubism v49.1](../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_r21_v49_1_visage_continu.cmo3) permet de reprendre la version publiée.

## 2026-11-26 — Chambre portrait de la PWA

- Le portrait vertical se charge dès l’ouverture du salon. Les transitions de modèle, le repli r20 et les erreurs Live2D ne sélectionnent plus de décor secondaire. Le plan de décor garde ses animations et le cadrage des vues courtes ou immersives.
- L’ancienne chambre 4:3, ses trois WebP, ses calques et son générateur quittent le dépôt courant. Les routes de la PWA et l’export de prévisualisation utilisent le portrait vertical. La cuisine garde son fond et ses effets.
- Tests de sélection Chambre/Cuisine, animation portrait, cadrage, exclusivité des modèles et contrôle des routes. [Diagnostic et recette](handoffs/2026-11-26-codex-chambre-portrait.md)

## 2026-11-26 — Rotation du visage du r21 de trois-quarts

- Le rig reprend les poses latérales du visage dans Cubism. La mâchoire suit les traits, la joue éloignée recule et les yeux suivent la perspective du visage. L’atlas mobile retire les anciens cils qui réapparaissaient près des tempes quand la tête tournait.
- Le contrôle compare les deux rotations, les poses de parole signalées et le clignement. [Diagnostic et recette du v45.4](handoffs/2026-11-26-codex-mobile-intentions.md#rotation-du-visage-de-trois-quarts)

## 2026-11-26 — Sourires de trois-quarts du r21

- La nouvelle page d’atlas mobile retouche la rangée de dents supérieure commune aux sourires. La bande ivoire est plus courte et rejoint l’ombre sous la lèvre, ce qui rétablit un contour continu dans les deux trois-quarts.
- Le rendu mobile adoucit progressivement les grandes ouvertures d’un sourire lorsque la tête tourne. Les voyelles conservent leur dynamique, avec une ouverture intacte de face. [Correction et contrôle](handoffs/2026-11-26-codex-mobile-intentions.md#sourires-de-trois-quarts)

## 2026-11-26 — Dix variantes complètent le jeu du r21 mobile

- Les deux gestes de chaque intention sont livrés dans le manifeste mobile, avec les courbes éditables PSD2Live. Neutre, Curieuse, Enthousiaste, Tendre et Rassurante disposent de nouveaux appuis, de mouvements de tête et de trajectoires de regard propres à chaque paire.
- La PWA donne à chaque intention une pose tenue de la bouche, des sourcils, des paupières et du buste. Les quatorze clips se préchargent en arrière-plan au montage. [Passation des dix variantes](handoffs/2026-11-26-codex-mobile-intentions.md#quatrième-étape--dix-variantes-restantes)

## 2026-11-26 — Oreilles du r21 sur la respiration et les intentions

- `avatar.js` associe le mouvement des oreilles à la respiration réellement affichée sur le torse et applique un retard légèrement différent de chaque côté. Les accents suivent les sept intentions du dialogue et gardent l’attitude pendant les pauses.
- La PWA superpose ces mouvements à l’inertie existante et conserve les accents des clips. Les tests vérifient la respiration, les sept profils et le retour à la respiration après interruption. [Recette ART-013](handoffs/2026-11-26-codex-mobile-oreilles-r21.md)

## 2026-11-26 — Regard et quatre gestes repris pour le r21 mobile

- Le manifeste mobile charge un MOC3 SDK 5.0 exporté dans Cubism depuis la copie v45.2. La course des iris et des reflets passe à ±26 px horizontalement et ±12 px verticalement. Le contrôle Core confirme les mêmes masques, les mêmes UV et un clignement fermé identique au v45.1.
- Les variantes Sérieuse et Enjouée placent les appuis et les accents plus tôt dans la réplique. Les quatre clips emploient le regard, la tête et le buste. La PWA adoucit la forme du sourire parlé d’Enjouée et garde sa pose en fin de phrase.
- Le manifeste mobile réutilise les textures, la physique et les dix autres gestes de la livraison v45.1. Les quatre courbes révisées sont également fournies dans un format éditable par PSD2Live. [Recette et sources](handoffs/2026-11-26-codex-mobile-intentions.md#troisième-étape--regard-rig-et-quatre-gestes)

## 2026-11-26 — Jeu enjoué et sérieux du r21 sur mobile

- `avatar.js` associe aux quatre clips des attitudes tenues. Enjouée combine sourire léger, sourcil relevé et paupières asymétriques. Sérieuse garde une bouche sobre et des paupières presque symétriques. De petits appuis du buste prolongent l’intention pendant la réplique et suivent le fondu avec le visage.
- Les quatre clips se préparent au chargement du r21. Un téléchargement tardif ne déclenche son geste que si la réplique correspondante est encore active. Les tests vérifient le clignement entièrement fermé et le rejet d’un ancien clip au début d’une nouvelle réponse. [Recette mobile](handoffs/2026-11-26-codex-mobile-intentions.md#deuxième-étape--sérieuse-et-enjouée)

## 2026-11-26 — Chronologie des intentions du r21 sur mobile

- `app.js` coordonne PCM HTTP, WebSocket et WAV avec la fin de lecture. Il donne à la pose environ 200 ms d’avance sur le premier son en utilisant le délai de synthèse. Un tampon vide ferme la bouche et conserve l’expression. Une reprise PCM joue dès que le fragment est prêt et le journal technique mesure les creux de lecture.
- `avatar.js` tire une seule motion A ou B, tient une pose initiale jusqu’à 600 ms après la lecture et la relâche en 220 ms. La forme de bouche et l’ouverture audio sont indépendantes. La coupure, la mise en arrière-plan et la bascule de modèle annulent le tour.
- Les suites mobiles couvrent les quatorze choix, la pose avant la voix, le trou PCM, la fin effective et les événements tardifs. La [passation DEV-001](handoffs/2026-11-26-codex-mobile-intentions.md) décrit la vérification Chromium et les limites de la comparaison vocale.

## 2026-11-26 — Réaction du r21 nettement visible lors d’une secousse

- Le propriétaire a signalé une réaction imperceptible sur téléphone. La détection accepte une inversion moins forte et des données Android partiellement renseignées. Le réglage indique si la PWA reçoit des données et si une secousse a été détectée.
- Une secousse importante déplace brièvement la silhouette à l’écran et sollicite davantage les angles du rig Live2D. Le modèle s’amortit autour du cadrage choisi. [Recette et limites](handoffs/2026-11-26-codex-mobile-ptt-shake.md)

## 2026-11-26 — Micro à maintenir et réaction aux secousses sur mobile

- Dans la PWA, `app.js` associe la capture vocale à l’appui maintenu sur le micro et la fin d’énoncé au relâchement. `duplex-client.js` envoie les trames PCM pendant l’appui, limite le tampon de démarrage et ferme la connexion sur échec. Le secours WAV intervient seulement avant une connexion vocale confirmée.
- Le réglage Profil **Réagir aux secousses** active le capteur de mouvement pour le salon ouvert. `avatar-shake.js` reconnaît une secousse volontaire et `avatar.js` applique une impulsion amortie à la physique du r21 sur l’Accueil et en plein écran, autour du cadrage choisi. Le rendu respecte la préférence de mouvement réduit.
- Les suites ciblées couvrent le maintien, le relâchement, l’annulation, le délai de connexion, l’impulsion et les limites de la scène. Le contrôle documentaire accepte le titre au singulier pour la première recette P3. [Preuves et recette Redmi](handoffs/2026-11-26-codex-mobile-ptt-shake.md)

## 2026-11-26 — Zoom et déplacement tactile de Jade r21

- `avatar-gestures.js`, `app.js` et le salon gèrent le pincement à deux doigts, la saisie tactile après appui maintenu et le bouton Recentrer. La zone est réservée à l’Accueil et au plein écran avec le r21 actif. Les gestes consommés sont exclus du double appui.
- `avatar.js` applique une transformation locale et bornée au r21 par-dessus le cadrage d’origine. Le gateway sert le module après la connexion et les deux workflows Node rejouent ses interactions. [Recette et limites](handoffs/2026-11-26-codex-mobile-gestures.md)

## 2026-11-26 — Jambes du r21 continues jusqu’au bord de la chambre

- Sur l’Accueil en chambre, le décalage au-dessus du micro remontait aussi le bord inférieur du canvas WebGL. `jade-theme.css` prolonge la surface du r21 vers le bas de la valeur du décalage. `avatar.js` calcule toujours le zoom et la position de la tête à partir de la toile de cadrage. Le bord de la scène détermine ainsi le recadrage.
- Le test de cycle compare les positions et la taille de la tête avec une surface de rendu agrandie.

## 2026-11-26 — Cadrage mobile du r21 calé sur celui du classique

- `avatar.js` applique les mêmes cadrages de scène aux deux modèles. Le r21 adapte sa taille et sa position aux repères du visage du r20, puis le corps debout suit à la même échelle.
- `jade-theme.css` donne aux deux modèles la même composition de chambre. En chambre très large, le r21 reprend le cadrage des mini-scènes pour garder la tête visible. Les tests de cadrage comparent l’emplacement et l’échelle du visage lors de la bascule.

## 2026-11-26 — Jade r21 devient le modèle mobile par défaut

- Le catalogue de `mobile_gateway.py` sert le r21 v45.1 de la livraison Git LFS sous un manifeste Web et quatre expressions complémentaires. `avatar-models.js`, `avatar.js` et Profil chargent le r21 debout dans les deux pièces par défaut et proposent le r20 classique avec sa présentation assise en chambre.
- Le lecteur r21 boucle son repos et raccorde les sept paires de motions aux intentions mobiles. Les paramètres d’yeux et de bouche restent indépendants des gestes. Le cadrage des vues en pied tient compte du sol et le CSS recadre ensemble le décor chambre et ses effets en paysage. Le chargement exclusif conserve le repli r20 en cas d’échec.
- `app.js` coupe l’enregistrement, le son, le duplex et les requêtes de conversation avant le déchargement. Les fragments tardifs sont ignorés. Le serveur surveille aussi la déconnexion des requêtes mobiles en mode JSON.
- Les tests couvrent le défaut r21, le repli, le manifeste et les expressions Web, les quatorze gestes et la coupure. La [passation du volet PWA de DEV-001](handoffs/2026-11-26-codex-mobile-r21.md) consigne les résultats et la recette Android restante.

## 2026-11-26 — Préparation du choix de modèle dans la PWA

- Demande du propriétaire : préparer un emplacement pour un second modèle, sans le raccorder maintenant. Profil propose « Modèle actuel » par défaut et « Nouveau modèle — à venir » désactivé. Le choix est propre à la session ; consulter Profil ne charge aucun modèle supplémentaire.
- `avatar-models.js` lit un catalogue privé validé ; `avatar-model-loader.js` et `avatar.js` sérialisent les remplacements et libèrent le modèle précédent avant le suivant. L’interface reflète le modèle réellement chargé, les chargements et les échecs ; une erreur de remplacement déclenche le repli prévu, sans annoncer une sélection réussie. Une libération non confirmée bloque une nouvelle allocation.
- `seated-scene.js` sépare le corps hybride du décor portrait : le corps est retiré avant le déchargement, ses images tardives sont invalidées et il peut être reconstruit au retour au classique. Le décor déjà validé et ses animations restent indépendants du modèle ; un profil complet ne charge ni le corps assis ni les expressions/Idle spécifiques au r20.
- `config.py`, `main.py`, `mobile_gateway.py` et `.env.example` préparent `JADE_MOBILE_SECOND_MODEL_DIR`, **vide par défaut**. Le second emplacement n’est disponible qu’avec un dossier explicitement configuré et un paquet portable valide. Aucun parcours automatique des livraisons r21/v45.1, aucun nouvel asset activé et aucune modification de configuration privée dans cette mission. Les nouvelles ressources Web sont ajoutées à l’export autonome.
- Validation locale complète : **747 tests Python**, **13 suites JavaScript**, syntaxe de 12 modules, preflight, compilation, export autonome et contrat documentaire réussis. Recette Chromium avec SDK réel : un seul modèle vivant, corps classique retiré/recréé, chargement obsolète libéré, panne de texture récupérée et caches stables après des bascules répétées. Les trois nouveaux tests sont raccordés aux deux workflows CI. Le [compte rendu de mission](handoffs/2026-11-26-chatgpt-mobile-model-selection.md) précise les preuves et les limites ; le vrai second modèle reste non branché.

## 2026-11-26 — Mini-scènes centrées sur le visage et plein écran au double appui
- Demande directe du propriétaire : réserver le sélecteur Chambre/Cuisine à l’Accueil fenêtré ; donner la priorité au sommet de la tête et au visage dans Chat, Rappels et Profil ; ouvrir/fermer le plein écran par double clic souris ou double appui tactile.
- `mobile_web/jade-theme.css` masque le sélecteur hors Accueil et recadre la composition assise entière. Sur les scènes courtes, sa taille est plafonnée et le décor avec ses animations continue de remplir la largeur sans raccord vertical. `avatar.js` ancre aussi le modèle debout de cuisine/repli sous le bord supérieur. Les réglages de raccord tête/corps restent identiques.
- `app.js` utilise une bascule unique pour le bouton et les gestes, conserve l’onglet et le microphone, exclut les contrôles, glissements, pincements et doubles événements tactiles/souris. Deux tests Node comportementaux sont ajoutés aux workflows hors ligne.
- Vérifications : tests Node de gestes/cadrage, rendu Chromium du vrai r20, enveloppe de tête mesurée sur 486 poses extrêmes et 32 parcours navigateur souris/tactile, plein écran natif/repli CSS, deux décors et quatre onglets. La suite Python, le contrôle documentaire et la CI complètent ces preuves ; résultats dans la [passation](handoffs/2026-11-26-chatgpt-mobile-scenes.md). Aucun essai sur le téléphone physique ni microphone réel n’est revendiqué.
- Remise en cohérence de contrôles préexistants : mock `classList` du test de streaming et ancien contrat de placement du micro ; cellules de dépendances DEV-039/040/041 remises au format attendu, avec les précisions conservées dans les critères. L’export autonome inclut désormais `portrait-bedroom-motion.js`, déjà servi par la PWA mais absent de sa liste explicite ; son test vérifie la présence de toutes les routes de fichiers PWA. Aucun changement de priorité ni de périmètre de ces cartes, ni élargissement de l’export aux SDK ou données privées.

## 2026-11-25 — Sauvegarde Git de Jade v45.1

La [livraison portable](../../jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/LISEZMOI.md) réunit l’export jouable et ses sources éditables. Git LFS conserve les binaires. Le catalogue de la copie publique couvre le profil portable et les sources préparées pour le dépôt.

## 2026-11-25 — Livraison autonome et calibration de Jade v45.1

Le paquet installé regroupe le modèle, les quatorze gestes et le profil VTube Studio. Les KRA/PSD, le CMO3 et les sources d’animation sont réunis dans la livraison locale. La relecture en situation couvre appuis, parole, clignement, interruption et retour au repos. Les assets sont disponibles pour DEV-001. [Résultats, réglages et limites](handoffs/2026-11-25-codex-livraison-modele-jade.md)

## 2026-11-25 — Contour des iris de Jade v45.1

Le modèle en service conserve le profil v45 et ses quatorze raccourcis. Les bords des deux iris ont été corrigés en regard haut. Le rythme du balancement complice a été conservé après deux déclenchements isolés dans VTube Studio. [Fichiers de reprise](../../jade-modeling/CONTINUATION.md#base-à-ouvrir)

## 2026-11-25 — Les quatorze gestes de Jade v45

- ART-009 est terminé sur le poste de Jade. Les six paires restantes rejoignent la curiosité dans l’atelier PSD2Live et le paquet VTube Studio. Les pilotes locaux de parole et d’expressions prennent en charge ce paquet. [Catalogue des gestes](../../jade-modeling/CONTINUATION.md#jouer-les-quatorze-gestes) · [Recette](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Deux gestes de curiosité pour Jade v44

- Le modèle dispose de deux actions jouables en parole. Jade se penche et tend l’oreille dans la première. Dans la seconde, elle cherche dans deux directions et ponctue sa réaction d’un hochement. Ce dernier mouvement a été repris après la première revue au cadrage de diffusion. Les pilotes de parole et d’expressions reconnaissent le paquet v44. [Fichiers et commandes](../../jade-modeling/CONTINUATION.md#jouer-les-quatorze-gestes) · [Suivi ART-009](../backlog/04-PRODUCTION-2D.md)

## 2026-11-25 — Bouche et transitions de parole de Jade v43

- Les deux poses signalées par le propriétaire ont été reprises dans le rig et dans la peinture. Le paquet v43 a passé la revue en sourire parlé, pendant un clignement et sur une coupure en pleine syllabe suivie d’une seconde réplique. Le pilote associe chaque niveau de bouche à la réplique en cours et relâche les expressions à la fin. [Avant/après et mesures](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Utiliser le pilote](../../jade-modeling/CONTINUATION.md#piloter-une-réplique-dans-vtube-studio)

## 2026-11-25 — Amplitude des mouvements de Jade v42

- La comparaison avec Huohuo en fonctionnement a conduit à reprendre le suivi de tête, la dynamique des mèches, des oreilles et des bras et le mouvement autonome au repos. Le profil v42 est chargé au cadrage du propriétaire dans VTube Studio. [État du modèle](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Mouvement secondaire de Jade v41

- L’export natif ajoute la flexion des masses arrière et des oreilles et reprend la mèche du sommet. Le réglage sépare inertie et tressautement dans l’idle. Le pilotage des expressions reconnaît le nouveau paquet. Les retournements et arrêts ont été rejoués dans VTube Studio. [État du modèle](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Appuis et inertie de jupe de Jade v40

- Le v40 associe appuis latéraux, contre-inclinaison du haut du corps et relâchement du genou libre. Après rejet de la première amplitude, une physique d’ourlet amortie accompagne la boucle de 36 s. Le profil VTS préserve le vent sur les cheveux. Le contrôle couvre les pieds et les combinaisons avec le visage en parole. [État de reprise](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Épaules et expressions en parole de Jade v39

- Le v39 corrige les fragments sur les deux épaules et rend le regard, les sourcils et la bouche indépendants en dialogue. Le panel a demandé une reprise de l’opacité des iris avant d’accepter le paquet natif. Deux phrases françaises ont piloté la bouche dans VTube Studio pendant les bascules Smile, Sad et repos. La commande de modèle gère les bascules temporisées. [Outil](../../jade-modeling/tools/vts_jade_expression.py) · [État et point de finition](../../jade-modeling/MODEL2D_CODEX_STATE.md)

## 2026-11-25 — Portrait et clignement de Jade v38

- Le v38 relie le cou au mouvement de tête, rétablit la matière derrière les épaules et corrige les contours qui suivaient les mèches. Le cil masque progressivement l’iris et rejoint le dessin de l’œil fermé. Les avis croisés ont conduit à reprendre le fondu des cils et les sous-peintures avant d’accepter ces éléments sur l’export natif.
- [État de reprise](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Centrage de la bouche de Jade v37

- Le v37 corrige le décalage entre le centre du visage et la bouche relevé sur le v36. Comparé au dessin maître sur cinq poses, le centrage du paquet natif présente un écart maximal de 1,79 px. VTube Studio charge le modèle et répond aux commandes de fermeture et d’ouverture.
- [État de reprise](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Reprise visuelle de Jade et candidat natif v36

- Après rejet du v34, reprise des grandes découpes depuis le dessin maître et passage de la recette à l’export Cubism SDK 5.0.
- Le v36 est observé plein pied dans VTube Studio. Les poses et les sorties de mouvement ont été vérifiées sur le même paquet natif. Les passages fins au col et aux cils restent ouverts.
- [État de reprise](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Premier chargement r21 et candidats de finition

- Le premier r21 plein pied a été chargé dans VTube Studio 1.35.10. Le v33 réunit des retouches de l’ourlet, des mains, de la transparence au nez et d’une partie des cheveux arrière.
- Les v33 et v34 sont chargés par l’API VTube Studio. Le v34 ajoute des retouches de coudes, taille et commissures et une calibration des entrées yeux/bouche validée par l’API. Son export passe par PSD2Live. Les corrections restent à observer en mouvement. Les fichiers de travail et le rapport de défauts restent sur D:.
- Base `develop` `c3c17b0`. [État de reprise](../../jade-modeling/MODEL2D_CODEX_STATE.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-25 — Préparation de Jade r21 avec les deux MCP

- ART-001/002. Plan de production 2D approuvé, reprise sur le candidat v32 local. Turboism accompagne Cubism PRO 5.3.05. PSD2Live sert aux essais de calques, de rig, de physique et de mouvement. La production attend un feu vert distinct.
- Le plan, les points de reprise et le backlog relatent l’état constaté. L’ourlet du candidat intermédiaire a été observé dans Cubism. L’export et la recette du v32 restent à faire, avec observation en direct par le propriétaire.
- Base `develop` `c3c17b0`. [Plan directeur](../../jade-modeling/MODEL2D_MASTER_PLAN.md) · [Passation](handoffs/2026-11-25-codex-jade-r21-reprise.md)

## 2026-11-24 — Microphone en plein écran mobile

- Le mode immersif natif ou CSS conserve le bouton micro en bas, centré et accessible, sans afficher la navigation, le chat ou le sélecteur de décor. Le bouton unique est déplacé dans la scène à l'entrée, puis revient à son emplacement selon l'onglet à la sortie, sans réinitialiser l'enregistrement ni la préférence de synthèse vocale.
- Fichiers : `mobile_web/app.js`, `mobile_web/jade-theme.css`, contrat de non-régression dédié et état fonctionnel. Aucun changement de proportions du modèle, du décor, des API vocales ni de main.
- Vérification : revue statique des transitions et des sélecteurs, test de contrat ajouté ; CI et essai physique Android à confirmer (entrée depuis Accueil/Chat, enregistrement, écoute et sortie).

## 2026-11-24 — Correction de la mise à jour distante PyCharm

- REC-037 : redémarrage simple confirmé par le propriétaire, mise à jour non effective. Suppression du refus global des modifications locales ; Git fast-forward sans autostash ni écrasement des fichiers ignorés, refus des conflits et des branches divergentes. Fetch explicite de develop, contrôle du SHA réellement lancé, reprise LFS même après un merge antérieur.
- Superviseur : erreurs Git détaillées et filtrées, commandes non interactives, résultats distincts et logs de contrôle visibles sur Android. Les deux interfaces affichent le SHA distant du dernier fetch. Configuration Run et secrets inchangés.
- Tests d'intégration Git locaux ajoutés (fichiers locaux conservés, conflit refusé, diagnostic filtré) ; CI et recette Windows/Android à vérifier. Pour charger ce correctif du parent déjà en mémoire, effectuer une mise à jour locale initiale et relancer une fois la session Run PyCharm. Aucun changement de main.

## 2026-11-24 — Raccordement de la véritable configuration PyCharm « discord & mobile »

- **Diagnostic confirmé par captures du propriétaire :** la configuration effectivement utilisée pointe sur \u0060main.py\u0060 avec les cinq options \u0060--live --discord --discord-voice --voice --mobile\u0060, tandis que le contrôleur ne sait piloter qu'un moteur lancé par le parent persistant. Le symptôme est \u0060pycharm_run_not_available\u0060 (port 8772 absent), même si le contrôleur 8771 est accessible.
- **Correctif sur develop :** le lanceur \u0060tools/jade_pycharm_runner.py\u0060 accepte les options CLI de \u0060main.py\u0060, conserve leur ordre et les transmet au préflight et au processus enfant lors des redémarrages. Le profil partagé de test sans paramètres conserve ses valeurs historiques. En mode personnalisé, l'environnement existant et les valeurs du .env sélectionné ne sont pas remplacés par les réglages audio du profil de test. Le parent géré conserve l'interpréteur PyCharm actif.
- **Tests :** contrats ajoutés pour les cinq options exactes, le passage au parent, le redémarrage et le rejet des drapeaux inconnus. Le résultat de la CI est à vérifier ; la recette Windows/PyCharm/Android reste à réaliser. Le changement à effectuer dans la configuration privée est limité au champ Script path, détaillé dans le guide PyCharm. Aucun changement de main.

## 2026-11-23 — Contrôle distant de la session PyCharm Run (branche expérimentale)

- **Implémenté sur feat/jade-pycharm-remote-control-20261123 seulement :** parent persistant dans Run, moteur unique enfant avec arrêt propre par signal privé, IPC loopback authentifié, contrôleur Windows invisible et indépendant de Jade, mise à jour fast-forward develop uniquement, logs Run dupliqués en fichier privé rotatif, page de secours /control via Tailscale Serve.
- **Windows :** installateur créant une tâche à l'ouverture de session et un raccourci bureau sans fenêtre ; la route Tailscale /control est ajoutée sans remplacer la route / existante, sous réserve des permissions CLI Windows.
- **Android :** retrait de la sélection de branche et de l'ancien endpoint de déploiement ; boutons de mise à jour/redémarrage et logs filtrables dans Profil.
- **Contrôles :** tests unitaires hors ligne ajoutés, validation GitHub CI à observer et recette PC/Android non réalisée. Pas de merge vers develop ni main, ni d'installation effective sur le PC. Référence : [guide spécifique](reference/REMOTE-PYCHARM-CONTROL-20261123.md).

## 2026-11-23 — Jade assise : cou illustré intégré directement dans l’AVIF

- **Graphisme :** correction ciblée de `src/jade_runtime/mobile_web/jade-seated-body.avif` (670 × 940, transparence conservée) à partir du corps assis validé sur `develop`. Reconstruction du cou, des clavicules et de la jonction des épaules sans cheveux ni seconde silhouette ; suppression du fragment de peau détaché. La robe, les bras, les mains, les jambes, les chaussures et le pouf restent issus de l’illustration originale.
- **Rendu :** suppression de la forme de cou PixiJS et du pseudo-élément CSS ajoutés provisoirement. Le corps AVIF et les cheveux arrière/avant restent ordonnés par le compositeur Live2D unique existant ; ni les paramètres de la tête ni les décors cuisine/chambre ne sont déplacés.
- **Contrats :** `tests/test_jade_seated_mobile_contract.py` vérifie l’absence des faux calques et le maintien du rendu assis et du fallback. Vérification manuelle du conteneur AVIF, de l’alpha et des dimensions. L’alignement exact avec la tête en mouvement et le contour sur Redmi nécessitent encore une recette visuelle sur le téléphone.
- **Portée :** uniquement `develop` après fusion de la PR de correction, aucun changement de `main`.

# Journal technique unique — develop

## 2026-11-22 — Correctif popup de connexion masquée par le splash

- **Anomalie constatée sur Redmi (capture du propriétaire) :** l'image de lancement remplissait l'écran sans laisser apparaître le formulaire de jeton, alors que celui-ci se trouve bien dans le HTML.
- **Cause :** le lancement HTML superposait un splash temporaire `z-index:99999` au dialogue `z-index:40`, et le retirait seulement lors de `window.load`, susceptible d'être retardé par les autres ressources.
- **Correctif sur develop :** le dialogue de connexion passe au-dessus du splash transitoire ; `splash.js`, chargé avec `defer`, déclenche sa disparition immédiatement après l'analyse du DOM, indépendamment de `window.load`. Fond net, carte compacte très basse en portrait, sécurité du jeton, autres écrans et animations inchangés.
- **Validation :** contrat automatisé `tests/test_jade_botanical_ui.py` adapté pour empêcher un retour de cette superposition. À vérifier physiquement sur Android avant clôture de `REC-040` (démarrage, ouverture du clavier, sortie et reconnexion, portrait/paysage). Aucune modification de `main`.

## 2026-11-22 — Cuisine animée en trois effets isolés

- **Demande du propriétaire :** animer vapeur de bouilloire, plantes retombantes et lumière au sol, sans déformer le reste du décor et sans toucher aux animations de la chambre.
- **Code :** `mobile_web/index.html` ajoute un conteneur réservé à la cuisine. Trois volutes SVG peu opaques montent au-dessus de la bouilloire ; trois fines extrémités de feuillage SVG oscillent indépendamment à proximité des végétaux existants ; un éclairage radial diffus varie uniquement au niveau du parquet. `styles.css` anime ces calques en `transform`/`opacity` uniquement ; l'image `room-kitchen.webp` et tous ses pixels restent strictement statiques, sans inpainting, masquage ni transformation des éléments du fond. L'ajout de rameaux visuels en premier plan, plutôt qu'un découpage de plantes déjà peintes, évite les trous et déformations de l'image.
- **Isolation :** `room-motion.js` commute les effets selon `room`. La chambre conserve seule sa boucle `requestAnimationFrame` et son rideau ; la cuisine a uniquement des animations CSS. Les deux pièces respectent le mode de mouvement réduit et l'arrêt lorsque la scène ou l'onglet n'est pas visible. Les effets sont positionnés en pourcentages de l'image 4:3, sans dépendre des dimensions d'écran.
- **Tests et suivi :** `tests/mobile_room_selection_test.js` vérifie les transitions, la pause hors écran, l'absence de fuite entre décors, les fallbacks et les calques ; `tests/room_motion_test.js` vérifie la conservation du moteur chambre ; ce test est désormais exécuté par le workflow Linux/Windows `jade-rebuild.yml`. `BRANCH_STATE.md` et `REC-040` sont mis à jour. Recette physique Android du placement exact, du rendu esthétique et de l'absence d'artefacts encore à réaliser. Pas de modification de `main`.


## 2026-11-22 — Deux décors sélectionnables, animations isolées par pièce

- **Décision :** le sélecteur « Décor » propose Chambre (décor existant) et Cuisine (visuel validé par le propriétaire), avec un choix mémorisé dans le paramètre d’URL `room` plutôt que dans un stockage navigateur privé.
- **Implémentation :** `room-kitchen.webp` est un asset local servi par la liste explicite du gateway ; le contrôleur `room-motion.js` sélectionne la source et active les calques animés uniquement pour la chambre. Au passage dans la cuisine, rideau, ombres, reflet et vapeur de la chambre sont cachés et la boucle `requestAnimationFrame` est interrompue ; retour chambre = reprise des effets initiaux. La cuisine ne possède **pas encore d’animations**, en attente de consignes du propriétaire.
- **Portée :** `mobile_web/index.html`, `jade-theme.css`, `room-motion.js`, `room-kitchen.webp`, `mobile_gateway.py`, `tools/jade_publication_export.py` et le test `tests/mobile_room_selection_test.js`. Le modèle Live2D et la logique d’authentification ne changent pas. Aucun impact sur `main`.
- **Vérifications :** invariants visuels et source par pièce couverts par un test Node simulé ; vérifier sur Android les changements répétés, la chambre avec rideau animé, et le rendu final de la cuisine avant validation propriétaire.


## 2026-11-22 — Splash conservé derrière la connexion mobile

- **Décision UX :** le splash `splash-jade.png` devient également l'image nette de fond de l'écran privé de connexion. Aucun voile opaque ni flou ; le contenu existant de l'application reste inaccessible tant que le formulaire est visible.
- **Fenêtre compacte, légèrement abaissée :** icône SVG locale, « Espace privé de Jade », « Jeton d'accès », saisie masquée, « Entrer dans le salon » ; textes d'instruction et note de bas de carte retirés. Mise en page réduite, adaptation en faible hauteur et préservation des zones sûres.
- **Portée :** HTML/CSS PWA et contrat de test seulement ; validateur de jeton, Tailscale, Bearer et `app.js` inchangés. Recette physique sur Redmi et retour après 401 à vérifier dans `REC-040`. [Passation](handoffs/2026-11-22-chatgpt-login-splash.md). Aucune modification de `main`.

## 2026-11-22 — Simplification UX PWA Jade

- **Besoin :** rappels retirés de l'Accueil et Activités supprimé ; Rappels en liste immédiatement visible, formulaire sous accordéon fermé, notifications Android en choix radio exclusif synchronisé avec l'abonnement effectif.
- **Affichage :** icône SVG locale rétablie en haut à gauche ; boutons de redémarrage différenciés dans Profil ; bouton de plein écran transformé en scène exclusive Jade/chambre avec seule commande de sortie visible. Fullscreen API opportuniste et fallback CSS, sans démontage Live2D.
- **Fichiers :** `mobile_web/index.html`, `app.js`, `jade-theme.css`, test d'interface, état fonctionnel et suivi `REC-040`. [Passation](handoffs/2026-11-22-chatgpt-mobile-ux-navigation.md).
- **Contrôles et limites :** syntaxe JS et contrats HTML/CSS contrôlés avant push ; recette Android, push réel et rendu Live2D matériel à valider sur le téléphone. Backend et `main` non modifiés.


## 2026-11-22 — Splash illustré Jade et écran Android

- **Choix du propriétaire :** image exacte `src/jade_runtime/mobile_web/splash-jade.png` déposée sur develop, utilisée pour le premier écran web dès que Chrome a lancé la PWA. Plein écran (ratio vertical, object-fit cover), chargement prioritaire, retrait automatique et non bloquant lorsque la page est prête. Aucune nouvelle permission ni utilisation de tokens ; la chambre Live2D et la conversation restent intactes.
- **Distinction technique incontournable :** Android/Chrome affiche d'abord le splash natif construit depuis le manifeste (icône/nom/couleur), puis affiche le HTML. La PWA ne peut pas remplacer cet écran natif par un fond plein écran. Une version vectorielle SVG est ajoutée au manifeste pour les navigateurs compatibles, tandis que les PNG 192/512 restent des solutions de repli ; leur source raster actuelle ne fait que 96 px, donc une mise à l'échelle 4K ne créera pas de vrais détails.
- **Sécurité et packaging :** le gateway privé autorise uniquement `/assets/splash-jade.png` et `/assets/splash.js`, politique de cache inchangée ; la prévisualisation privée copie l'image et vérifie sa signature/dimensions avant export, sans lire le PNG comme du texte.
- **Validation :** contrat de la PWA enrichi ; recette physique sur Redmi Note 13 toujours requise pour confirmer l'enchaînement splash natif → illustration → accueil. Après mise à jour du manifeste, Chrome peut nécessiter une réinstallation pour renouveler son icône système. Aucun changement main.

## 2026-11-22 — Identité visuelle PWA Jade, maquette finale du propriétaire

- **Décision visuelle :** retenir la dernière maquette validée en conversation : ambiance botanique sobre, fond clair, sauge #C8DCC7, vert profond #2F5D45, crème/blanc et jaune floral #F7D774 ; l'icône est la composition choisie de deux fleurs blanches avec feuillage et arabesques dorées.
- **Priorité Live2D :** préserver la scène et les calques de la chambre existante, les SDK locaux, les expressions/animations, le microphone et le chat. La page Accueil réserve environ la moitié de la hauteur mobile au modèle visible ; le chat reste accessible, sans cacher Jade sous un plein écran de messages.
- **Navigation :** Accueil (chambre + saisie + aperçu des vrais rappels), Rappels (gestion et Web Push de DEV-036), Chat (historique), Activités (raccourcis vers les fonctions existantes), Profil (réglages techniques/identité). Aucun faux service calendrier, fonctionnalité facturée ni notification n'est créé à partir de la maquette.
- **Compatibilité :** CSS autonome jade-theme.css sur le CSS historique, canvas et mémoire conservés dans le DOM lors des changements de vue ; palette du manifest/PWA et icônes alignées ; pas de modification de main. Les ressources restent servies par le gateway localhost derrière Tailscale Serve.
- **Validation :** tests automatisés des routes/manifest/contrats d'interface et CI à lancer après le push ; conformité exacte du rendu dépend du SDK Live2D et de l'écran Android. Un dessin de maquette n'est pas une capture d'interface réelle.
- **Correctif de packaging :** l'exporteur de preview privée conserve maintenant jade-theme.css et icon-source-96.png, car mobile_icons.py dépend de la source raster autorisée ; l'icône est vérifiée sur sa signature PNG et son SHA-256 approuvé avant export, sans tentative de lecture UTF-8 de l'image.

## 2026-11-22 — DEV-036 : rappels persistants, push Android et ouverture ciblée

- **Complément de recette CI :** ajouter l'horloge UTC de chaque tour au contexte outil pour convertir les demandes relatives (« dans 10 minutes »), et conserver le deep link de notification dans l'URL quand une PWA existante doit encore être déverrouillée. Les contrôles automatiques ont signalé une dépendance non canonique dans la carte DEV-036, corrigée par `REC-014, REC-022` avant relance.

- **Décision produit approuvée :** les trois étapes d'origine forment une seule US, avec la création/gestion des rappels, les notifications Web Push après fermeture courante de la PWA ou sur écran verrouillé, et le deep link vers le rappel ciblé. Contrat détaillé et critères d'acceptation dans la [carte DEV-036](../backlog/01-DEVELOPPEMENT.md).
- **Implémentation sur develop :** service SQLite privé et scheduler sans appels IA en veille ; outils Responses sur canaux propriétaire autorisés ; routage Discord limité au salon/MP d'origine ; API mobile authentifiée pour consulter, créer, modifier, annuler, inscrire/désinscrire la subscription ; PWA et Service Worker sans stockage du Bearer ni microphone actif en arrière-plan ; notifications génériques et identifiant opaque, click-to-open.
- **Fichiers :** reminders.py, mobile_gateway.py, mobile_web (app.js, sw.js, index.html, styles.css), config.py, web_search.py, dialogue.py, responses_chat.py, orchestrator.py, main.py, setup_web_push.py, tests/test_jade_reminders.py, documentation de la PWA et du backlog.
- **Risques et limites :** bibliothèque facultative pywebpush et paire VAPID privée à installer sur le PC, compatibilité/fonctionnement Android non encore observés, dépendance PC et accès Internet. Le fournisseur push peut accepter sans que le téléphone affiche ; une coupure après envoi et avant écriture SQLite peut provoquer un doublon. Pas de calendrier externe ni récurrence.
- **Vérifications :** tests automatiques ajoutés pour la persistance, les échéances, l'accès et le scheduler ; leur exécution CI doit être vérifiée séparément. Aucun push réel ni test sur téléphone n'est affirmé. DEV-036 reste En cours avant preuve de recette.

## 2026-11-22 — NEW-16 → DEV-036 : rappels et notifications, backlog uniquement

- **Décision explicite du propriétaire :** promouvoir l'idée prospective `NEW-16` (P2) vers une carte de développement `DEV-036`, au statut **À qualifier**, puis retirer son entrée du catalogue actif des idées. Aucune implémentation autorisée ni démarrée.
- **Périmètre conservé pour qualification :** rappels/événements demandés, échéance et fuseau, destinataire et audience, envoi Discord ciblé ; option de notifications mobiles, modification/annulation, redémarrages, échéances manquées, déduplication, statut réel et déclenchement sans appel LLM permanent. **Choix non décidés** : calendrier interne ou connexion externe, récurrence et mécanisme des notifications mobiles.
- **Suivi sans doublon :** `NEW-16` reste seulement un identifiant d'origine historique ; la carte active est [`DEV-036`](../backlog/01-DEVELOPPEMENT.md). Les index de priorisation et décomptes des idées sont actualisés.

## 2026-11-22 — REC-039 : acceptation fonctionnelle du propriétaire, Done

- **Validation explicite de Goldaj :** « je confirme et valide la recette de l'ensemble de cette US. Tout marche, tu peux mettre à done ». Les parcours PWA écrits/vocaux avaient été confirmés et les anciens échecs Discord MP, salon public écrit et vocal public sont déclarés résolus par cette recette finale réelle. Ne pas prétendre disposer de métriques ou de captures supplémentaires.
- **Intégration :** documents générables par tout utilisateur Discord identifié par défaut (`all`), avec modes `owner` / `allowlist` optionnels et authentification PWA privée inchangée. Livraison sur `develop` au commit [`c4eba34a`](https://github.com/goldaj/jade-vtuber/commit/c4eba34a2e7427ff54aaaffff4d44457694baf3c).
- **Statut :** `REC-039` classée **Done** à la demande du propriétaire, clôturant l'ancienne `DEV-032`. Le catalogue `NEW-16` (P2, rappels et notifications d'événements planifiés) est le prochain sujet **de qualification seulement**, non engagé en développement.

## 2026-11-22 — REC-039 : génération de fichiers ouverte par défaut

- **Décision du propriétaire :** pour faciliter les essais, toute personne disposant d'une identité de transport Discord valide peut demander la génération d'un document. Mode `all` par défaut dans `DocumentService` et `Settings`, sans prérequis de liaison Goldaj ; `owner` et `allowlist` restent facultatifs. La PWA ne perd pas son authentification privée, et les événements synthétiques restent exclus.
- **Tests :** vérification du nouveau comportement en MP, écrit public et vocal Discord, plus tests de conservation du mode `owner`, rejet des messages synthétiques et absence de changement des autres transports. La recette réelle de Discord reste **KO** tant que le propriétaire n'a pas retesté.
- **Attention :** une valeur explicite `JADE_DOCUMENT_ACCESS_MODE=owner` dans un fichier d'environnement privé reste prioritaire sur le nouveau défaut et doit être corrigée séparément si présente.

## 2026-11-22 — REC-039 : corriger le refus systématique de génération sur Discord

- **Recette propriétaire :** mobile texte et voix confirmés OK ; Discord MP écrit, public écrit et public vocal KO, Jade déclarant explicitement l'outil indisponible.
- **Cause dans le code :** `DocumentService.for_turn` donnait le droit mobile directement mais refusait Discord quand la mémoire était désactivée, même avec une association de compte persistée. Le prompt conditionnel pouvait entretenir la confusion entre « pas de permission » et « Discord non pris en charge ». L'état réel de la mémoire du PC n'est pas connu : cause plausible, pas preuve d'exécution privée.
- **Correction ciblée sur develop :** lecture *seule* des identités liées en SQLite lorsque le service mémoire est désactivé, décision d'accès journalisée sans ID/texte, instruction explicite de génération pour un compte Discord déjà lié, et vrai refus de droit pour un tiers. Tests unitaires SQLite lien réel, Discord MP/public/vocal et livraison du fichier simulée. Ni reset de liaison, ni ouverture indiscriminée des autorisations, ni modification de la PWA.
- **Suivi :** REC-039 reste `À valider` tant que les trois parcours Discord n'ont pas été retestés sur le runtime mis à jour ; les deux parcours mobiles sont déjà validés.

## 2026-11-22 — DEV-032 → REC-039 : réalisation achevée, recette en attente

- La [CI Linux/Windows](https://github.com/goldaj/jade-vtuber/actions/runs/45043574769) du SHA `dc8f0fb2` est entièrement verte ; les vérifications Responses API et secrets sont réussies.
- **Décision du propriétaire :** le budget de sortie du modèle est la limite souhaitée de taille des documents ; le moteur PDF minimal est accepté. Ces deux points ne sont pas des manques de développement. La confidentialité et les cinq parcours texte/voix PWA/Discord seront évalués en recette.
- Conformément à la règle de suivi unique, ancienne `DEV-032` retirée des DEV actives et conservée comme référence historique ; **`REC-039` (P2, À valider)** porte seule les scénarios de recette. L'index, la passation et les guides sont alignés. Aucun changement de code ni merge sur `main`.

## 2026-11-22 — DEV-032 : génération et livraison de pièces jointes (travaux sur develop)

- **Cadrage validé par Goldaj** : mobile écrit/oral ; Discord MP/public écrit/vocal (chat associé) ; fichiers véritables, jamais une URL de réponse ; formats PDF/DOCX/TXT/CSV/XLSX/HTML et extensions texte explicites (.py, .js, etc.) ; ZIP de projets multi-fichiers ; Goldaj seulement par défaut via les liaisons d'identité existantes ; configuration `owner|allowlist|all` ; rétention 24 h sur tous les supports.
- **Implémentation :** `documents.py` (outil Responses, génération de formats, stockage privé éphémère, quota, autorisation), `messages.py` (métadonnées de réponse), `dialogue.py`, `web_search.py`, `responses_chat.py` et `orchestrator.py` (outillage partagé), `main.py` et `config.py` (démarrage et réglages). Les fichiers ne sont pas exécutés ni publiés sur GitHub.
- **Livraison :** `mobile_gateway.py`, `mobile_duplex.py`, `mobile_web/app.js` et `styles.css` (pièces jointes avec téléchargement GET privé par Bearer + Tailscale) ; `discord_text.py` (pièces jointes dans le canal d'origine ou le chat vocal, suppression différée après expiration, suivi réessayable après redémarrage).
- **Vérifications :** nouveaux tests `tests/test_jade_documents.py` pour formats, permissions, cycle de vie, refus, ZIP et expiration ; CI Linux/Windows et essais réels PWA/Discord à relever avant clôture. Le moteur PDF de secours est textuel et sa police couvre Latin-1, pas les alphabets Unicode complets ; il reste à confirmer les documents étendus et l'usage réel.
- **Limites connues :** expiration locale ferme à 24 h, suppression de messages Discord au plus tôt à l'échéance par tâche périodique (une panne Discord peut retarder l'effacement côté Discord) ; copies téléchargées/cache hors contrôle ; cette version ne réalise pas d'import de fichiers entrants ni de traitement de longues générations hors du budget de tokens. Ne jamais prétendre que la livraison est validée par une CI seule.
- **Suivi :** carte DEV-032 en cours ; [passation spécifique](handoffs/2026-11-22-chatgpt-dev032-documents.md). Pas de merge sur `main`, aucune utilisation payante de fournisseurs pour les tests.

## 2026-11-22 — Arbitrage produit : quatre cartes à cadrer, six idées retirées

- **Aucune modification de code** : uniquement les choix du propriétaire dans les sources canoniques sur `develop`. Les travaux sur les documents mobiles et la vision ne sont **pas démarrés**.
- **Catalogue :** `NEW-12` retirée car la recherche est déjà validée en `REC-038 (Done)` ; `NEW-19` écartée car Jade conserve une seule personnalité ; `NEW-30` limitée exclusivement aux sondages Twitch (aucun quiz, devinette, mini-jeu ni sondage Discord) ; `NEW-16` réorientée vers rappels d'événements envoyés par message Discord ciblé ou notification mobile autorisée. La suspension existante de Twitch est respectée.
- **Transferts sans doublon vers backlog :** `UX-19 → DEV-032` (documents téléchargeables dans le chat mobile) ; `PER-01 → DEV-033` (réception d'images), `PER-02 → DEV-034` (compréhension visuelle) et `PER-03 → DEV-035` (réaction conversationnelle). Les quatre DEV P2 sont **À qualifier**, à commencer par une discussion UX-19 avant de coder ; leurs lignes prospectives ont été supprimées.
- **Comptabilité :** catalogue `110 → 104` idées actives, dont `21 P1` ; backlog `85 → 89` tâches, `19 → 23` DEV et `11 → 15` P2. La règle du propriétaire impose désormais le retrait immédiat des idées transférées ou rejetées des tableaux actifs.
- **Vérifications :** cohérence des identifiants, liens et décomptes documentaires ; aucune activation de fournisseur, dépense API, connexion à des comptes externes ni merge sur `main`. [Passation](handoffs/2026-11-22-chatgpt-ux19-perceptions-catalogue.md).

## 2026-11-22 — NEW-20 intégré, NEW-25 supprimée du catalogue

- **NEW-20 → DEV-031 (P2, En cours)** : module déterministe de messages d'incident classés (expiration, indisponibilité de connexion, saturation, autorisation, limite fournisseur, autre). Les contenus bruts des exceptions ne sont jamais publiés, pas de nouvelle génération LLM ni de relance payante.
- **Discord :** notification uniquement pour une demande directement adressée à Jade, au canal texte/MP d'origine et si aucune tentative de remise de réponse n'a commencé ; saturation de file signalée aux demandes directes. Aucun message d'incident spontané en Twitch, vocal Discord ni autre canal, aucune double publication en cas de panne d'envoi. Callback facultatif borné à 3 secondes.
- **Mobile et HTTP local :** réponses d'erreur authentifiées enrichies par des champs stables sans modifier le contrat `error` historique ; interface plus explicite. Si la génération de voix échoue après l'obtention de la réponse textuelle, celle-ci est conservée.
- **NEW-25 retirée** : aucune évolution multilingue souhaitée pour le moment. Audit des onze thèmes sans autre ligne d'idée multilingue. Les mentions de « langage naturel » non linguistiques et le comportement français existant restent intacts.
- **Tests et recette :** scénarios hors ligne pour erreurs sans secrets, audience correcte, pas de double message ni nouvelle génération, panne du callback et échec vocal partiel. Recette réelle Discord/PWA encore nécessaire. [Passation](handoffs/2026-11-22-new20-incidents-and-new25-retirement.md).

## 2026-11-22 — VIS-07 développé ; LAT-10 inscrit dans la backlog

- **Décision du propriétaire :** VIS-07 (P1) est transféré du catalogue des améliorations vers **DEV-029 (En cours)**, et LAT-10 vers **DEV-030 (À faire)**. Les deux lignes prospectives sont supprimées sans perte d'historique ; **112 idées actives** subsistent, dont **21 P1**.
- **VIS-07 :** sur le même arbitre que VIS-04, délai d'hystérésis **6500 ms** pour une sortie momentanée du viewport. Retour avant délai : aucune interruption ni redémarrage du ticker. Sortie prolongée : pause graphique effective. Onglet masqué/démontage : arrêt immédiat, sans dépenser 6,5 s de GPU en arrière-plan. Reprise d'une vraie pause : remise au neutre de l'expression, sans rechargement de Cubism ni replay d'Idle, avec voix, bouche, message et mémoire indépendants.
- **Qualité :** tests Node à horloge simulée des oscillations de visibilité, des hard stops et de la neutralisation, lancés dans le workflow Linux et Windows existant ; vérification de la cohérence backlog/catalogue et aucun changement de `main` ou des délais TTS. **Recette Android réelle encore requise** avant de clôturer.
- **LAT-10 :** pas encore développé ; inventorier les délais réellement configurés avant toute harmonisation. [Passation et critères](handoffs/2026-11-22-vis07-lat10-quickwins.md).

## 2026-11-22 — RTE-12 repris : preuves de livraison strictement passives

- La première implémentation DEV-028 était trop intrusive : elle transformait les résultats de `on_reply` et de `_speak_progressive` pour transmettre des accusés à l'orchestrateur. Cette conception a été **rejetée** après réexamen demandé par le propriétaire.
- Les contrats d'origine ont été restaurés depuis la version stable de `main` : aucune livraison, synthèse vocale, reprise WAV, décision de mémoire ni réponse du modèle ne dépend désormais des preuves RTE-12.
- Observateurs ajoutés uniquement **après** confirmation Discord API texte, sortie ffplay avec code 0 ou accusé existant du pont vocal Discord ; corrélation par `ContextVar` du tour, sans contenu privé.
- Les erreurs des deux journaux sont absorbées indépendamment sans influencer les transports. `handoff_completed` reste une information de passage au callback, et non un accusé de réception. Les événements `transport_accepted` et `playback_completed` ne constituent pas une lecture ou une audition humaine garantie.
- Tests de pannes de logs, faux accusés, sortie ffplay, session Discord rejetée, avec le reste de la CI multi-OS. **DEV-028 reste ouvert** pour vérification fonctionnelle sur le Discord réel. [Passation](handoffs/2026-11-22-chatgpt-vis04-rte12.md).

## 2026-11-22 — DEV-027 et DEV-028 : deux P1 engagées

- **Promotion unique après sauvegarde de `develop` sur `main` (PR #41) :** VIS-04 → DEV-027 et RTE-12 → DEV-028, statut `En cours`. Les deux anciennes lignes actives sont supprimées du catalogue prospectif, désormais **114 idées** (23 P1), tout en conservant leurs références historiques.
- **DEV-027 :** `mobile_web/avatar.js` synchronise le ticker PixiJS et `model.autoUpdate` avec visibilité de l'onglet, IntersectionObserver, attachement DOM et présence d'une surface réelle. La pause ne touche pas la voix ni la conversation. Test de cycle de vie JS (démarrage caché, visibilité, hors-champ, retour, absence de l'API d'observation), exécuté sans SDK réel ni coût IA.
- **DEV-028 :** `turn_logging.py` conserve la planification et le handoff mais ajoute des preuves typées distinctes, uniquement après accusé Discord API ou fin réelle de lecture ffplay/Discord. `orchestrator.py` recoupe toute preuve avec les destinations prévues ; `main.py` ne transforme ni mobile/HTTP, ni Twitch sans accusé, ni une destination révoquée en réussite. `output.py` distingue stream simplement traité et échantillons réellement consommés. Aucun texte privé inscrit dans ces événements.
- **QA :** tests de livraison, preuve, annulation et refus de fausse confirmation ; nouveau test navigateur Node dans la CI multi-OS. Recette réelle Android/Discord et mesure batterie non réalisées à ce stade. Détails dans la [passation](handoffs/2026-11-22-chatgpt-vis04-rte12.md). CI générale Linux/Windows sur le HEAD final à contrôler avant un passage éventuel en REC.

## 2026-11-22 — Réparation de CI avant les quick wins VIS-04 et RTE-12

- **Base sauvegardée avant modification :** promotion explicite de `develop` `96b7157` sur `main` via [PR #41](https://github.com/goldaj/jade-vtuber/pull/41), merge `6afbe0c`. Aucun correctif CI ni nouveau développement VIS/RTE inclus dans ce point de référence.
- **Suite de tests mémoire :** retrait de la dépendance implicite à `pytest` dans deux modules découverts par `unittest` ; assertions anciennes réconciliées avec la décision propriétaire (Core L3 décidée par Jade, lectures globales, demandes L2 obligatoires seulement par propriétaire authentifié, absence d'obligation de citation exacte). Les tests maintiennent les protections de profil, provenance, isolation d'écriture et rejet des JSON invalides. Mise à jour des versions attendues de migration SQLite vers `SCHEMA_VERSION` v8.
- **Export privé :** le nouvel arrière-plan et le rideau WebP de DEV-010 sont inclus dans l'allowlist de l'aperçu privé, avec validation du format de fichier, sans ajout d'assets tiers ni de secrets.
- **Périmètre :** adaptation des tests aux comportements approuvés et correction du packaging de l'aperçu privé. Aucun nouveau connecteur, fournisseur, accès ou appel API. CI complète Linux/Windows à confirmer sur le commit final du lot avant de déclarer la réparation terminée.

## 2026-11-22 — OPS-015 suspendu jusqu'au retour de tokens Codex

- **Décision propriétaire :** passage de **OPS-015** (étude des redondances artistiques et outils inutiles) de `À faire` à **`Bloqué`**, pour reprendre lorsque le quota de tokens Codex sera suffisant.
- **Reprise :** sur nouvelle décision du propriétaire, sans échéance ni réactivation automatique ; aucune analyse d'assets ou purge effectuée par ce changement.
- **Périmètre :** documentation de backlog et de suivi uniquement, sans changement du runtime ni de `main`.

## 2026-11-22 — DEV-010 clôturé après validation explicite du propriétaire

- **Décision :** le propriétaire confirme « ok c'est validé » après la fusion de la [PR #40](https://github.com/goldaj/jade-vtuber/pull/40), couvrant le rideau, la fumée et les ombres animés du décor mobile. La carte **DEV-010 est passée de `À valider` à `Done`**.
- **Traçabilité :** tests ciblés de génération graphique, géométrie, animation et cycle de vie réussis ; réserves visuelles documentées dans [la revue DEV-010](handoffs/2026-11-22-dev010-living-room-design.md). Les scénarios Android individuels ne sont pas détaillés dans le retour propriétaire et ne sont pas déclarés tous vérifiés séparément.
- **Portée :** documentation de suivi uniquement. Aucun changement du runtime, de `main`, ni des autres tickets ; les échecs de tests mémoire préexistants restent distincts.

## 2026-11-22 — DEV-010 : décor mobile vivant (rideau, fumée, ombres)

- **Animation :** rideau extrait en WebP transparent et animé autour des attaches, reconstruction stationnaire des pixels occultés, feuillage SVG sur deux plans avec vent commun à plusieurs fréquences, volutes SVG de vapeur bien plus amples et reflets conservés.
- **Performance et accessibilité :** transformations et opacité pilotées au maximum à 30 mises à jour DOM/s, pause hors écran/onglet caché, respect de `prefers-reduced-motion`, retour intégral à l'illustration fixe si une couche ne se charge pas. Aucune API ou dépense IA supplémentaire.
- **Qualité :** génération hors ligne reproductible de deux calques (`room-backdrop.webp` 247 534 octets et `room-curtain.webp` 49 110 octets au dernier relevé de l'étude, valeurs susceptibles d'évoluer), tests Node (amplitudes, cycle de vie, repli) et Python (géométrie et intégrité WebP) réussis sur [la branche isolée](https://github.com/goldaj/jade-vtuber/actions/runs/45025747344). Scanner de secrets PR #40 vert. Les suites CI générales demeurent rouges sur les **mêmes erreurs mémoire déjà présentes sur `develop`** avant cette PR ([baseline](https://github.com/goldaj/jade-vtuber/actions/runs/45024566506)).
- **Backlog :** DEV-010 passe de `À faire` à `À valider`, car l'essai visuel réel sur Android, différents cadrages et mouvement réduit reste nécessaire avant clôture. La peinture du fond derrière le tissu est une approximation prudente et peut bénéficier d'une retouche artistique dédiée.
- **Revue :** [expertises simulées, coûts et réserves](handoffs/2026-11-22-dev010-living-room-design.md). Aucune modification des moteurs de conversation, de mémoire, de l'avatar, des secrets, ni de `main`.

## 2026-11-22 — UX-19 : documents téléchargeables dans le chat mobile (idée P2)

- **Décision propriétaire :** création de **UX-19 (P2 / P)** dans le seul catalogue des améliorations prospectives, pour permettre à Jade de générer des documents et de les envoyer comme pièces jointes téléchargeables directement dans le chat de la PWA mobile.
- **Périmètre prospectif :** génération backend des fichiers, transfert privé et téléchargement mobile, formats adaptés à la demande et gestion de leur durée de conservation. Complément distinct de la bibliothèque documentaire de consultation NEW-13.
- **Suivi :** ajout dans `docs/ameliorations/06-PRODUIT-MOBILE.md`, décompte mis à jour à 5 idées mobiles et 114 idées actives au total. Aucune entrée créée dans la backlog, aucun développement ni déploiement.

## 2026-11-22 — REC-038 validée par le propriétaire : recherche Internet Jade

- **Statut :** REC-038 passée de `À valider` à **`Done`** à la demande explicite du propriétaire, qui confirme que la connexion Internet de Jade fonctionne sur son environnement réel.
- **Preuves :** code Tavily et journaux par session intégrés sur `develop` ; tests automatisés dédiés à la recherche web réussis dans la [CI de `8a801035`](https://github.com/goldaj/jade-vtuber/actions/runs/45022523090) ; [scan des secrets réussi](https://github.com/goldaj/jade-vtuber/actions/runs/45022523125). La CI globale reste rouge sur des tests mémoire préexistants (Linux : 12 échecs, 5 erreurs).
- **Réserves transparentes :** le propriétaire valide le fonctionnement de base, sans attestation distincte de tous les scénarios spécifiques de REC-038 (PWA, oral, limites maximales, journal après plusieurs redémarrages, erreurs réseau). Ces scénarios ne sont pas qualifiés de réussis et restent consultables dans la carte clôturée.
- **Périmètre :** seule la documentation de suivi change ; aucun code, secret, paramètre privé ni branche `main` modifié.

## 2026-11-22 — Historique de recherches web par session

- **Décision :** abandon du journal web unique au profit d'un dossier privé dédié à côté de la mémoire (`D:/Jade/private/jade-web-search/` sur le PC de référence). Un JSONL horodaté et suffixé par PID est créé à chaque démarrage live avec web activé, comme les logs Jade généraux.
- **Technique :** `SearchJournal.start_session` crée un fichier neuf en mode exclusif avant les recherches, avec un événement `session_started` ; journal append-only avec fsync par événement et refus de requête réseau si l'écriture initiale échoue. Le chemin exact figure dans `web_search_journal_started` au démarrage.
- **Configuration :** nouvelle option `JADE_WEB_LOG_DIR`, l'ancienne `JADE_WEB_LOG_PATH` est prise en charge en remplaçant le fichier `.jsonl` par un répertoire voisin sans extension. Aucune migration automatique ni modification de l'ancien historique.
- **QA :** tests hors ligne ajoutés pour la création par démarrage sans recherche, deux fichiers distincts, préservation de l'ancien journal, compatibilité de configuration et impossibilité de journaliser. Résultat CI à contrôler après push. La recette physique Tavily reste REC-038 `À valider`.
- **Limites :** pas de purge automatique, données de recherches sensibles, conservation privée exclusivement sur le PC.

## 2026-11-22 — Recherche Tavily : dix appels possibles par tour

- **Décision produit :** à la demande du propriétaire, le plafond par défaut passe de **3 à 10 recherches par tour** ; Jade garde sa liberté de n'effectuer aucune recherche ou seulement celles nécessaires.
- **Configuration :** valeurs par défaut cohérentes dans `Settings`, `Settings.load()` et `WebSearchService` ; plage explicite `JADE_WEB_MAX_PER_TURN=1..10` inchangée. Une valeur privée explicite continue de primer sur le nouveau défaut.
- **Qualité :** test hors ligne de dix recherches acceptées et de la onzième refusée, avec journalisation. Pas de changement d'API, de fournisseur, de prompt ni de journal. Augmenter la limite augmente le plafond potentiel de crédits Tavily et la latence si Jade multiplie les appels.

## 2026-11-22 — Recherche web : réponses naturelles sans rafale d'URL

- **Retour propriétaire :** Jade ajoutait trop souvent les liens des pages Tavily dans ses réponses, parce que `WEB_PROMPT` l'encourageait à citer les URL.
- **Correction ciblée :** dans `src/jade_runtime/web_search.py`, aucune URL ou liste de liens par défaut. Un lien n'est fourni que sur demande explicite ou s'il est indispensable à l'action, avec le strict minimum. À l'oral, aucun lien prononcé sauf demande.
- **Sans régression de la recherche :** les pages consultées restent attribuées et journalisées en JSONL avec leurs URL ; ni adaptateur Tavily ni protocole de recherche modifiés.
- **Contrôle :** nouvelle assertion de politique dans `tests/test_jade_web_search.py` ; CI hors ligne à consulter après push. La recette REC-038 réelle sur le PC reste `À valider`.

## 2026-11-22 — Recherche Internet Tavily interchangeable et journal privé

- **Décision produit :** recherche web facultative à la demande explicite du modèle conversationnel, sans recherche en veille. Désactivée tant que `JADE_WEB_ENABLED=1` et une clé Tavily privée ne sont pas configurés.
- **Architecture :** contrat `SearchProvider`, implémentation `TavilyProvider` isolée, `WebSearchService` avec 3 appels maximum par tour par défaut. `jade_web_search` coexiste avec les outils mémoire, même sans profil mémoire ; parcours texte et streaming vocal.
- **Journal exhaustif des tentatives passant par l'outil :** JSONL privé persistant hors Git, horodatage UTC, motif, requête, ID de tour, canal, fournisseur, statut, durée, crédits annoncés et résultats. Écriture `started` synchronisée sur disque avant tout réseau, puis `success` / `failed` / `rejected`. En cas d'arrêt brutal après `started`, l'enregistrement reste consultable.
- **Coûts et sécurité :** mode Tavily basic, cinq extraits au plus, pas de HTML brut ni réponse générée par Tavily, pas d'appel de recherche pour les conversations ordinaires. Clé masquée et préflight sans réseau. Aucun secret/version privée commités.
- **Validation :** tests hors ligne nouveaux dans `tests/test_jade_web_search.py`, CI Linux/Windows à vérifier après intégration ; essai Tavily avec la vraie clé et recette Discord/PWA sur PC à faire par le propriétaire. Suivi unique REC-038.

## 2026-11-22 — Branche expérimentale isolée : continuité privée, mémoire et métrologie

- **Périmètre :** travaux `DEV-021` à `DEV-026`, `DEV-010/020` et inventaire lecture seule `OPS-015` sur `feature/jade-multicanal-memoire-observabilite-20261122`. PR #38 brouillon, aucune modification de `develop` ou `main`.
- **Continuité et permissions :** tâches privées du propriétaire, reprise persistante depuis une session/identité liée, quelques commandes françaises univoques et envoi Discord uniquement sur destination explicitement autorisée. Ambiguïtés et actions autonomes supplémentaires exclues.
- **Mémoire/personnalité :** rappel ciblé local, cache anticipé et invalidation SQLite, préférence récente cohérente ; les demandes L2 forcées du propriétaire ne déterminent pas la personnalité de Jade. Aucun moteur ou appel LLM supplémentaire en veille.
- **Métrologie :** quantiles p50/p95 du runtime, durée STT mobile pré-runtime, tokens d'entrée/sortie réellement fournis par Responses. Ne pas déduire un coût USD exact ni une audition effective du premier son sans preuve.
- **Mobile et exploitation :** superviseur indépendant en loopback pour déploiement de branche choisi et reprise du processus, interface privée correspondante. Rideau mobile en repli statique tant que les calques artistiques indépendants ne sont pas disponibles. Audit d'assets non destructif.
- **Correctif de régression :** une validation STT a d'abord provoqué un HTTP 503 vocal (`math` manquant dans `messages.py`) ; import ajouté avant la livraison, et tests de non-régression PWA restaurés.
- **Recette :** 637 tests hors ligne réussis (14 ignorés) sur la suite économique du commit `04f2b10d` et sur les commits suivants de code ; validation physique Windows, Android/Discord et reconstruction CI multi-OS séparée. Les limites exactes sont dans [la passation](handoffs/2026-11-22-dev021-026-multicanal-memoire-latence.md). **Aucun ticket Done** à ce stade.

## 2026-11-22 — QA : fermeture du streaming et curation mémoire sans doublon

- **Correctif runtime (streaming) :** `OpenAIServices` et `ResponsesChat` ferment explicitement les générateurs async imbriqués lors de `aclose()`, y compris le suivi après appel d'outil. Le flux transport est fermé dans le `finally` de `_stream_text`.
- **Correctif runtime (mémoire) :** une demande explicite de souvenir ne déclenche plus de seconde curation LLM en arrière-plan. Le propriétaire vérifié dispose de la file L2, les autres de l'outil volontaire du LLM conversationnel.
- **Backlog :** `OPS-012` est `Classée sans suite`, conservée dans les vues historiques mais pas dans l'index opérationnel actif. Contrôle du graphe de dépendances conservé ; fixture de dépendance inconnue munie de l'en-tête canonique.
- **Confidentialité :** le test attend désormais un contenu privé intégralement masqué, sans balise d'intention explicite. Aucune réduction de la protection du runtime.
- **Validation :** revalidation sur Linux et Windows, sans frais OpenAI.

## 2026-11-22 — QA : tests d'identités et d'écritures mémoire non bloquantes

- Anciennes recettes automatiques `test_jade_explicit_memory_request.py` supposaient que toute demande vocale/Discord imposait un souvenir et que SQLite avait fini avant la réponse. Le contrat validé est différent : Goldaj vérifié force L2 uniquement, Jade décide librement pour les autres et les écritures sont différées.
- Les tests distinguent désormais reconnaissance de la demande, refus de forçage non-propriétaire, appel volontaire `jade_save_memory`, retour asynchrone, isolation des comptes Discord, unicité des mémoires et annulation après changement de profil.
- En cas de panne SQLite, l'accusé de **mise en file** demeure (décision produit) tandis que le test vérifie l'absence de persistence. Aucun assouplissement des protections liées au consentement.
- Validation hors ligne en CI requise ; aucun périphérique physique ni appel facturable utilisé.

## 2026-11-22 — QA : contrat des outils mémoire Responses

- Les quatre tests de `tests/test_jade_openai_memory_tools.py` utilisaient les objets `chat.completions` retirés de Jade. Simulations actualisées en `responses.create` sans changer le but de chaque contrôle : abstention sans appel supplémentaire, continuation après écriture différée, aucun argument d'outil divulgué dans le flux, fermeture des streams.
- Les assertions suivent le contrat validé : l'acceptation de la tentative est immédiate et le résultat SQLite est observé à la fermeture de la tâche, sans imposer une confirmation bloquante au LLM.
- Suite GitHub Linux/Windows à observer avant clôture.

## 2026-11-22 — QA : isolement des journaux et contrats mémoire/asynchronisme

- **Journalisation :** les tests de compatibilité `jade.conversation` isolent le mode sans fichier de session, au lieu de dépendre de l'état global laissé par les autres tests. Aucune émission de texte privé vers la console réelle n'est ajoutée.
- **Voix synthétique :** le mock LLM du scénario PCM/micro fictif utilise maintenant la Responses API et vérifie la même génération unique, sans périphérique réel.
- **Souvenirs volontaires :** le test confirme qu'une demande humaine de Core ne crée pas une Core par commande ; une action volontaire distincte de Jade peut toutefois le faire, et les éléments provenant du contexte antérieur n'exigent pas une citation du dernier tour.
- **Budget/raisonnement :** le test du contrat actuel vérifie `reasoning.effort=low`, `max_output_tokens=2048`, `store=false` et le streaming Responses.
- **Validation :** suite offline à relancer. Les tests d'isolement multicanal/consentement restent prioritaires.

## 2026-11-22 — QA : adapter les simulations OpenAI au contrat Responses

- **Diagnostic :** des tests de conversation, streaming et isolation de clés simulaient encore `chat.completions` alors que Jade utilise la Responses API. Échecs de `FakeClient.responses` absente, pas une preuve d'échec du backend actuel.
- **Correction :** adaptation des réponses synthétiques `status=completed`, `output_text`, événements `response.output_text.delta` / `response.completed`, et du chemin HTTP `/v1/responses`. Contrôles d'un flux tronqué et de fermeture `aclose()` conservés.
- **Vérification :** tests concernés à rejouer en CI Linux/Windows ; pas de requête réelle, ni modification du runtime ou d'assertion de confidentialité.

## 2026-11-22 — QA : restauration SQLite v5 et fiabilisation des vérifications hors ligne

- **Sauvegarde/restauration :** `memory_transfer.py` accepte désormais explicitement les archives de schéma SQLite v5, déjà produites par `export_memory` et validées par `_check`. Hachage SHA-256, schéma, intégrité SQLite, non-écrasement et limites de taille restent obligatoires. Tests existants REC-025 et migration anciens schémas à contrôler en CI.
- **Backlog :** le contrôleur documentaire ne lit les ID que dans le tableau canonique `| ID | Prio | Jalon | Statut |`, et non dans les tableaux de résultats des recettes ; dépendance historique `DEV-011` de `DEV-012` renvoyée vers `REC-026`.
- **Tests :** tests fonctionnels de Luna ne nécessitent plus d'import `pytest` pour être découverts par `unittest` ; le défaut du budget par défaut est mis à jour de 320 vers 2048 dans une assertion ancienne (contrat du 22/11).
- **Vérification :** diagnostic à partir des erreurs réelles GitHub Actions `45001055153`; exécution et vérification complète à confirmer par les workflows sur ce commit. Aucun appel API payant ni test matériel.

## 2026-11-22 — QA : supprimer un faux positif TOKEN_PATTERN sans affaiblir le scanner

- **Diagnostic :** le préflight Linux/Windows du SHA 5feb9a1b7a2b échouait avant les tests avec `BLOCKED: TOKEN_PATTERN` ; un littéral de test de confidentialité dans `tests/test_session_diagnostics.py` avait le format d'une clé.
- **Correction :** construire la même valeur de démonstration en trois segments à l'exécution du test, sans garder de token complet dans le code suivi. Le comportement du test et la détection `TOKEN_PATTERN` du scanner restent inchangés.
- **Vérification :** inspection statique du motif incriminé et des journaux GitHub Actions. Préflight et suite générale doivent être observés sur le commit après push ; aucun succès CI ou test local n'est anticipé.

## 2026-11-22 — REC-006 et REC-029 : clôture produit explicite sur develop

- **Décision du propriétaire :** après revue des logs réels du 22/11, les deux cartes passent de `À valider` à **`Done`**, sans développement ni test supplémentaire requis pour la clôture.
- **Discord REC-006 :** trois recouvrements PCM/TTS positifs constatés. Le tour long dont la synthèse vocale a échoué reste documenté : `tts_completed_ms=null`, `playback_completed=false`, et les statuts de transfert ne constituent pas une preuve d'audition. Le propriétaire accepte cette réserve. **Early Voice demeure refusé/désactivé**, sans requalification.
- **Mobile REC-029 :** deux recouvrements PCM/TTS sur WebSocket avec émission terminée ; les logs navigateur Android ne sont pas joints et les autres scénarios de recette ne sont pas tous prouvés. Le propriétaire accepte de clore la carte sans les exiger.
- **Traçabilité :** `docs/backlog/02-RECETTE.md` mis à jour et [analyse réelle](handoffs/2026-11-22-chatgpt-rec006-rec029-test-log-analysis.md) conservée. **Pas de modification runtime ni de main** : c'est une décision de recette, pas une prétention de résolution des défauts historiques.


## 2026-11-22 — Correctif détecté par la suite REC-029

- **QA :** la première exécution des nouveaux tests ciblés donne 47 réussites et un échec de fermeture du flux PCM lors de l'abandon du lecteur mobile. L'itérateur externe ne refermait pas automatiquement le générateur async interne après `aclose()`.
- **Correctif :** `mobile_audio_stream.speech_events` ferme explicitement l'itérateur interne dans un `finally`, puis restaure le contexte de mesure même si la fermeture échoue. Aucun changement de protocole ou d'appel API ; le test historique de fermeture reste l'acceptation ciblée.


## 2026-11-22 — Exécuter les recettes ciblées même quand l'ancien preflight bloque la CI principale

- **QA :** le workflow existant `jade-responses-migration.yml` inclut désormais les tests hors ligne `test_jade_pcm_timing.py`, `test_jade_output_budget.py` et `test_jade_mobile_audio_stream.py`, en plus de ses 29 tests de régression existants. Déclenchement également sur changements mobile, timing, dialogue et nouveaux tests.
- **Sécurité :** le contrôle `TOKEN_PATTERN` du workflow principal reste strictement inchangé et bloquant. Le workflow ciblé n'appelle pas les API payantes ; il donne un retour sur la correction sans présenter l'échec du scanner historique comme un échec de ces tests.


## 2026-11-22 — REC-029 : mesure PCM mobile et repli vocal des réponses longues (develop)

- **Mobile :** émission PCM HTTP NDJSON ou WebSocket mesurée côté serveur avant le signal TTS `response.done`. La console serveur émet `rec029_mobile_pcm_progress` avec délai d'envoi du premier paquet, fin TTS et verdict ; la console du navigateur Android émet `rec029_mobile_pcm_client`, distinguant premier paquet reçu, premier démarrage WebAudio **programmé**, et fin du flux. Les horloges distinctes PC/téléphone ne sont pas directement soustractibles et ne garantissent pas l'audition matérielle. Aucun audio, token, transcript ni identifiant n'est ajouté à ces événements.
- **Conversation :** les demandes exigeant une réponse longue sont résumées à l'avance en 3 à 5 phrases (~120 mots / ordre de grandeur 320 tokens visibles). Si la Responses API épuise son budget total (raisonnement inclus), Jade produit une phrase standard courte, transmise au TTS habituel, **sans deuxième requête LLM** ni exécution de mémoire sur résultat incomplet. Les vrais échecs réseau et API restent visibles ; Early Voice reste désactivé par défaut.
- **Budget :** plafond technique total par défaut 2048 depuis le correctif précédent ; seuls les tokens effectivement produits sont consommés, pas automatiquement le plafond. `JADE_MAX_COMPLETION_TOKENS` privé conserve priorité. Le TTS de la phrase de repli reste payant quand activé.
- **Modules :** `pcm_timing.py`, `mobile_audio_stream.py`, `mobile_gateway.py`, `mobile_duplex.py`, `mobile_web/app.js`, `responses_chat.py`, `dialogue.py` et tests. Les tests hors ligne et la CI doivent être vérifiés après publication ; aucun appel API réel ni validation Android physique revendiqués. REC-029 et REC-006 restent `À valider` ; les CI antérieures étaient déjà bloquées par `TOKEN_PATTERN` sans modification de ce contrôle.


## 2026-11-22 — Réponse longue tronquée : budget de sortie Luna (develop)

- **Incident réel :** 22/11/2026 08:20 et 08:21, tours Discord vocal 1 et 3 en `status=incomplete` / `reason=max_output_tokens`. Ce n'était pas un plantage du processus ni un défaut TTS : le tour vocal 2 a poursuivi normalement et a confirmé `rec006_pcm_progress=progressive_confirmed` côté lecteur.
- **Cause probable :** `max_completion_tokens=320` par défaut sur la Responses API, partagé entre raisonnement et texte visible ; une réponse longue peut épuiser ce plafond avant toute livraison. La configuration privée peut surcharger cette valeur et n'a pas été inspectée.
- **Correctif préventif :** plafond par défaut relevé à 2048, **sans appel API supplémentaire, retry automatique, changement du niveau de raisonnement ou d'Early Voice**. Ce plafond ne force pas Jade à produire 2048 tokens et peut rester surchargé par `JADE_MAX_COMPLETION_TOKENS`. Le journal de démarrage affiche la valeur réellement chargée ; en cas de nouveau dépassement, `llm_output_limit_reached` indique le budget et les consommations connues sans texte privé.
- **Fichiers :** `config.py`, `main.py`, `responses_chat.py`, tests unitaires du budget et des traces, guide des logs. **Limites :** aucun appel API réel ni test PC ; une sortie dépassant encore 2048 peut rester incomplète. La CI existante échouait déjà au contrôle `TOKEN_PATTERN` sur le commit précédent ; ce contrôle n'a pas été contourné.


## 2026-11-22 — REC-006 : preuve de progression PCM Discord (develop)

- **Besoin :** comparer les instants techniques de la première trame PCM non silencieuse consommée par le lecteur Discord et de la réponse TTS OpenAI terminée, sans confondre ces horodatages avec la durée totale du tour ou le son réellement entendu chez un utilisateur.
- **Implémentation :** trace par lecture vocale et contexte asynchrone dans `pcm_timing.py`, mesure monotone dans `discord_pcm.py`, récapitulatif `rec006_pcm_progress` dans `discord_voice.py`, marquage de `response.done` accepté dans `realtime_tts.py`. Une seule ligne synthétique par tentative PCM, même interrompue ; champs numériques, booléen de recouvrement et verdict, sans voix, transcription, identité ni secret.
- **Périmètre :** pas de changement de routage, de synthèse, de coût API, de mode Early Voice ou de réglage privé. `JADE_EARLY_VOICE=0` reste le choix du propriétaire. Le compteur commence au démarrage de la lecture Discord, pas au début de la question ; une trame consommée localement ne prouve pas l'audition distante.
- **Vérification :** tests hors ligne ciblés ajoutés ; CI Windows/Linux et essai Discord réel à constater après le push. REC-006 reste `À valider` ; aucune mesure réelle ni acceptation du PCM anticipée.


## 2026-11-21 — Retrait de la commande d'oubli global et du blocage Discord (develop)

- **Décision produit :** suppression complète de `!jade-memoire oublier` et du mécanisme de blocage de réinscription Discord. Les comptes Discord vérifiés continuent à s'inscrire automatiquement ; l'activation Twitch, la déliaison, les historiques L1, souvenirs L2/L3 et les commandes de suppression ciblée des Core sont préservés.
- **Base :** SQLite passe du schéma v4 au v5. L'ouverture d'une base existante supprime exclusivement la table obsolète `memory_auto_enrollment_blocks` ; elle ne supprime aucun souvenir, identité, lien ou historique. La migration v4->v5 ne recalcule pas les dates d'expiration des souvenirs ordinaires. Les anciennes archives v1-v4 restent importables, le v5 est exportable.
- **Code et tests :** retrait des commandes et fonctions d'oubli global dans `memory_service.py` et `memory_store.py`, mise en cohérence du sélecteur Discord, de `memory_transfer.py` et des tests mémoire ; ajout de contrôles migration v4, commande retirée et suppression ciblée.
- **Effet opérationnel :** un utilisateur auparavant bloqué par la table legacy pourra de nouveau être inscrit automatiquement sur Discord après migration ; aucune donnée de mémoire privée n'est transférée à GitHub. Le retrait du libre-service d'effacement global implique de définir séparément une procédure humaine pour traiter les demandes légales de suppression des données.
- **Vérifications :** contrôle statique des extraits modifiés ; la CI Linux/Windows et la recette sur l'instance personnelle doivent être observées sur le SHA d'intégration. Aucun test physique ni appel API facturé revendiqué.


Ce document est **la seule pièce documentaire systématiquement exigée en CI** pour les changements techniques. Les guides, atlas et passations sont révisés uniquement quand le comportement ou les procédures qu'ils décrivent changent. Une entrée indique les faits vérifiés ; un ancien journal ne remplace pas le code.

## 2026-11-21 — DEV-012 : action volontaire de mémoire L2/L3 dans le dialogue (develop)

- **Produit / architecture :** Jade conversationnelle connaît l'action native et facultative OpenAI `jade_save_memory` (niveau 2 ordinaire 365 jours, niveau 3 Core sans purge). Le modèle décide s'il l'appelle ; la couche `Dialogue` et le service `OpenAIServices` gèrent les appels d'outils en texte comme en streaming vocal, puis une réponse finale. Aucune requête API supplémentaire quand le modèle n'utilise pas l'outil ; une requête additionnelle de continuation lorsqu'il l'appelle.
- **Confidentialité et preuve :** `MemoryService.prepare_memory_action` épingle l'identité consentante avant génération, vérifie la citation littérale, les longueurs, les secrets et la portée imposée par le transport. La base SQLite existante écrit réellement via `put`/`put_self_core` et filtre les doublons. Une demande explicite humaine demeure exclusivement ordinaire via DEV-011 ; la création de Core autobiographique ne concerne que le profil propriétaire vérifié.
- **Retour d'exécution :** le LLM reçoit le statut réel de l'outil avant sa réponse finale (`enregistré`, `déjà présent`, `refusé`, `échec`). Une action tentée n'est pas reprise par la curation asynchrone sur le même tour ; la curation différée d'origine continue indépendamment sans réinjection de résultats, conformément à l'assouplissement accepté par le propriétaire le 21/11.
- **Code et tests :** `memory_actions.py`, `memory_service.py`, `openai_services.py`, `dialogue.py`, `orchestrator.py`, tests `test_jade_voluntary_memory_tools.py` et `test_jade_openai_memory_tools.py`. Documentation DEV-012 et état fonctionnel adaptés. Aucun changement du schéma SQLite ni activation de connecteur.
- **Correctif révélé par CI initiale :** un `AsyncMock` de dialogue fabrique des méthodes à la demande, y compris `complete_with_tools`, même si le backend simulé n'offre pas cette capacité. Désormais la détection vérifie la méthode définie par le type réel, sans appel à un attribut factice ; les tests historiques de mémoire et d'export de démo retrouvent leur backend habituel.
- **Limites et vérifications :** tests automatiques sans appels facturés et CI Linux/Windows à contrôler sur le SHA d'intégration ; pas de preuve sur le PC réel, Discord, Android, TTS ou factures. Tester le temps de continuation si Jade décide d'utiliser l'outil ; un appel d'outil pendant une réponse vocale peut retarder le premier mot.

## 2026-11-21 — Revue transversale de mémoire, initiatives, budget et MP Discord (PR #35)

- **Architecture et produit :** audit de la PR #34 sous les angles PO, coûts API, Python/SQLite, confidentialité, Discord et audio mobile. Initiatives toujours actives par défaut, sans quota numérique ni polling LLM de veille. Une discussion entre tiers n'efface plus l'état « Jade ignorée » ; il faut une adresse directe ou un bref acquiescement dans les deux minutes.
- **Confidentialité :** suppression du rappel de souvenirs individuels dans les prompts à destination des salons Discord publics, vocaux ou Twitch ; base de mémoire conservée et rappels privés autorisés en DM vérifié ou sur les canaux du propriétaire. Une sortie `core_self` de curation hors identité propriétaire est rejetée, jamais convertie en souvenir d'un tiers.
- **Personnalité et coûts :** les préférences d'un tiers ne deviennent plus des traits de Jade ; repères limités aux souvenirs dont Jade est explicitement le sujet et à son autobiographie autorisée. La curation groupée ignore davantage de formules de politesse et répétitions locales avant appel payant. Les compteurs financiers restent des réservations estimatives, non une facture garantie.
- **Discord MP, DEV-019 P0 :** le canal DM du message entrant, vérifié, est conservé dans un cache borné comme destination de secours si `get_channel` échoue. Une réponse non effectivement envoyée provoque un échec de livraison et n'est plus mémorisée comme conversation remise. Les MP ne sont plus affichés dans le terminal général. Le cycle de dépendances REC-002/REC-005/DEV-019 est retiré des prérequis, mais ces recettes demeurent liées.
- **QA et limites :** SHA final `b1a80899` : [rebuild Linux + Windows](https://github.com/goldaj/jade-vtuber/actions/runs/44942772613), [tests économiques](https://github.com/goldaj/jade-vtuber/actions/runs/44942772623) et [scan secrets](https://github.com/goldaj/jade-vtuber/actions/runs/44942772625) **tous réussis**, PR #35 fusionnée en `49f2e686` sur `develop`. Vrai Discord/Android/Tailscale et attribution réelle des factures restent à recetter ; `main` inchangée.
- **Données privées et anti-boucle :** les traces de diagnostic masquent désormais les textes/réponses/identifiants des MP Discord, requêtes mobiles, microphone et API privée, en laissant les temps et destinations techniques exploitables ; les messages émis par d'autres bots Discord sont rejetés en entrée avant routage LLM.
- **Modules :** `initiatives.py`, `discord_text.py`, `discord_voice.py`, `memory_batch.py`, `memory_service.py`, `personality_evolution.py`, `main.py`, tests et documents métier/architecture.

## 2026-11-21 — Compatibilité Windows et concurrence du backlog pour la PR #34

- Gestion du fuseau horaire des budgets et des événements : tests CI Windows installent `tzdata` pour des transitions heure été/hiver déterministes ; fallback vers la zone locale du PC Windows si les données IANA sont absentes, sans bloquer le lancement de Jade.
- Les six cartes ECO passent à **DEV-013…DEV-018** ; la **DEV-012** P1 reçue indépendamment sur `develop` (écritures mémoire L2/L3 conscientes) est préservée, sans modification de son périmètre ni de son statut.
- Vérifications : Linux déjà vert pour la PR ; Windows à recontrôler sur le SHA final ; aucune recette matérielle inventée.

## 2026-11-21 — Six évolutions économiques : mémoire, sociabilité, initiatives, voix et mobile (PR #34)

- **Produit :** historique SQLite intégral 24 h **conservé**, avec sélection lexicale locale plafonnée pour le prompt ; L1 7 j, L2 ordinaire 365 j, Core sans expiration inchangés. Curation par lots de 3 événements au plus, délai court et validation autonome des Core. Personnalité enrichie uniquement des souvenirs autorisés, sans nouvel appel IA.
- **Sociabilité :** sélection locale prioritaire ; second avis LLM facultatif uniquement sur questions ambiguës de groupe et seulement avec budget USD de classification configuré. Aucun polling du modèle en période sans intervention humaine.
- **Initiatives :** déclencheur de première version = arrivée d'un humain dans le vocal Discord de Jade, qui peut émettre un salut **vocal** via le TTS existant si le membre est toujours présent, ou écrit en repli, **sans préalable verbal**. Le tour événementiel ne crée aucune mémoire attribuée au nouvel arrivant. **Si personne ne répond, aucune relance autonome dans ce salon** ; un message humain réel ou la réouverture d'un salon précédemment vidé réarme la possibilité. Pas de nombre maximum journalier. Initiatives **actives par défaut**, budgets financiers facultatifs ; `0` pour les deux budgets initiatives signifie non plafonné et n'empêche pas le salut. Aucune session LLM de veille en silence.
- **Mobile :** WebSocket propriétaire sous Tailscale Serve, entrée PCM16 découpée pendant l'enregistrement, STT OpenAI existant après fin de phrase, réponse texte et TTS progressifs, annulation, VAD de silence local et maintien du repli historique WAV. Aucune API conversationnelle Realtime supplémentaire. Copie autorisée de `duplex-client.js` dans l'aperçu privé de publication.
- **Contrôles :** `CostGuard` stocke dans le SQLite privé uniquement des hashes d'événements et réservations de dollars **estimées**, pas une facture certifiée. Rollback par flags (`JADE_INITIATIVES_ENABLED`, `JADE_SOCIAL_HYBRID_ENABLED`, `JADE_MEMORY_BATCH_ENABLED`, `JADE_SELECTIVE_CONTEXT_ENABLED`). Les limites USD se règlent par variables dédiées et n'excluent pas des dépassements d'estimation ; prévoir un plafond fournisseur si besoin de limite financière stricte.
- **Tests et preuves :** `test_jade_economy_memory.py`, `test_jade_economy_social.py`, `test_jade_mobile_duplex.py`, tests historiques, `tests/mobile_stream_client_test.js`, compilation Python et JavaScript, vérification des secrets via GitHub Actions. Une passe CI antérieure (PR #34, SHA `2f177387`) a réussi hors ligne ; **la validation finale doit porter sur le SHA d'intégration**, et aucune recette physique PC, Android ou Discord/Tailscale n'est déclarée ici.
- **Fichiers et design :** `context_selection.py`, `memory_batch.py`, `memory_service.py`, `personality_evolution.py`, `social_intelligence.py`, `initiatives.py`, `cost_guard.py`, `dialogue.py`, `discord_text.py`, `discord_voice.py`, `main.py`, `config.py`, `mobile_duplex.py`, `mobile_gateway.py`, scripts PWA, workflow CI et doc d'architecture. **Pas de secrets, de mémoire personnelle ni de modifications sur `main`.**

## 2026-11-21 — Souvenirs transversaux privés pour les comptes liés (develop)

- **Produit :** dans la PWA, le micro PC et les MP Discord, Jade retrouve les souvenirs condensés des autres portées d'un même profil ayant au moins deux identités authentifiées liées. Maximum huit souvenirs dans le contexte dont quatre d'autres portées ; la mémoire locale de salon reste prioritaire.
- **Garde-fou léger :** aucun souvenir d'une autre portée n'est chargé dans les salons publics Discord/vocaux ou Twitch. L'historique complet de niveau 1 reste par salon ; seuls les résumés de niveau 2 et les Core relationnelles stockées dans `memories` circulent en privé. L'autobiographie `jade_self_core` reste propriétaire.
- **Technique :** nouvelle lecture SQL `MemoryStore.recall_linked` appelée conditionnellement par `MemoryService.context_for`, sans migration SQLite, réécriture des enregistrements ni appels IA supplémentaires. Conservation 7j/365j/Core, code de liaison 5 minutes, autonomie Core, effacement et déliaison inchangés.
- **Fichiers et QA :** `memory_store.py`, `memory_service.py`, texte de la PWA, tests `test_jade_cross_channel_memory.py`, guides/état de develop et passation. Un test historique (`test_jade_explicit_memory_request.py`) attendait encore une activation manuelle en MP Discord et a été remis en phase avec la décision du 21/11. La CI Linux a ensuite réussi ; le passage Windows a identifié un verrou temporaire de SQLite dans le nouveau test d'expiration, corrigé par fermeture explicite via `contextlib.closing`. Vérifier la CI finale sur ce commit et conserver la recette PC/Discord/Android au propriétaire.

## 2026-11-21 — Mémoire automatique en MP Discord et clarification de la liaison mobile (develop)

- **Produit :** inscription mémoire automatique pour un compte Discord vérifié dès un tour traité en MP, comme en serveur et en vocal ; aucun pseudonyme ne vaut identification et Twitch reste sur activation explicite. L'opt-out durable Discord via `!jade-memoire oublier` et le retour volontaire via `!jade-memoire activer` restent prioritaires.
- **Mobile :** instructions en trois étapes distinguant précisément les commandes à exécuter sur Discord ou Twitch, la saisie de l'ID sur la PWA et la confirmation de retour sur le même compte. Le libellé précise que **seul le code à usage unique expire après cinq minutes**, tandis que la liaison confirmée reste sans limite de durée. Aucun changement du TTL, des règles de vérification des comptes ou de l'isolation par salon.
- **Sources :** `memory_service.py`, PWA `index.html`/`app.js`/`styles.css`, tests d'inscription Discord/MP et liaison HTTP, consignes de projet, `BRANCH_STATE.md`, guides utilisateur/technique et passation.
- **Contrôle :** régressions ajoutées pour MP Discord par défaut, effacement empêchant la réinscription en MP et en serveur, confirmation depuis un MP sans activation manuelle et isolation des historiques. Exécution Python locale, CI GitHub et recette PC/Android à vérifier ; ne pas les déclarer acquises avant leurs résultats.
- **Vigilance :** informer les correspondants Discord, notamment en MP, du stockage et de la conservation ; les règles de confidentialité et la désactivation explicite ne changent pas.

## 2026-11-20 — Politique de conservation Jade : 7j / 365j / Core sans purge (feat/memory-retention-7d-365d-24h-20261120)

- **Stockage :** migration SQLite v3→v4, niveau 1 `conversation_turns` purgé après 7 jours, souvenirs ordinaires `memories.kind=ordinary` expirant après 365 jours depuis `created_at`, même pour les anciennes lignes v3. Core Memories relationnelles et autobiographiques jamais purgées par la politique temporelle ; correction/effacement explicite préservé.
- **Reprise :** récupération de tous les tours datés des 24 dernières heures, pour la même identité et le même salon ; suppression des limites numériques 24 échanges / 48 messages sur les sessions réhydratées. Le modèle peut atteindre sa fenêtre de contexte et augmenter la consommation de tokens, mais Jade ne tronque plus arbitrairement en nombre de messages.
- **Exploitation :** nettoyage immédiat à l'ouverture de la base et périodique toutes les heures en mode réel, avec arrêt propre de la tâche asynchrone ; la démo hors ligne reste non persistante.
- **Qualité :** tests de purge 7 jours, expiration 365 jours, non-expiration Core, compatibilité de sauvegarde v4, récupération de plus de 100 tours, isolation, réhydratation dans le runtime ; résultats CI à valider au SHA de la PR.
- **Attention migration :** sauvegarder le fichier SQLite privé avant redémarrage ; cette purge supprime effectivement les anciens tours, sans garantie d'effacement physique des copies de sauvegarde.

## 2026-11-20 — DEV-011 révisée : souvenirs ordinaires sur demande, Core Memories autonomes (fix/dev-011-ordinary-only-autonomous-core-20261120)

- **Décision du propriétaire (postérieure à la PR #29) :** aucune personne, y compris Goldaj, ne peut imposer de Core Memory profonde. Le développement de la PR #29 permettant à Goldaj de créer directement `core_self`/`core_relationship` est **remplacé** par ce correctif ; les anciennes notes de la PR sont historiques, pas le comportement attendu.
- **Code :** nouveau `explicit_memory_intent.py` (français oral/écrit), retrait de `owner_core_intent.py` et de `MemoryStore.put_owner_core`, interception par `memory_service.py` sans appel LLM ni curation, écriture transactionnelle `MemoryStore.put_requested_ordinary` (`kind=ordinary`, TTL 90 jours, identité/salon et doublons vérifiés). Même une demande « Core Memories » est enregistrée **uniquement en ordinaire**, avec réponse explicite.
- **Autonomie :** seule la curation de Jade peut ensuite choisir des Core Memories indépendamment des instructions de l'utilisateur ; le traitement d'une demande explicite ne déclenche jamais cette curation. Les commandes privées de lecture/effacement Core existantes sont maintenues pour la protection des données, sans droit d'écriture forcée.
- **Vérifications :** tests ciblés de grammaire STT, refus des faux ordres, unicité, expiration, oubli, écriture SQL, cloisonnement, refus des secrets, runtime sans LLM et curation Core autonome ; résultats CI Linux/Windows consignés dans la passation. Aucune recette sur le PC réel.

## 2026-11-20 — DEV-011 Core Memories explicites par Goldaj (feat/dev-011-explicit-owner-core-memories-20261120)

- **Code :** `owner_core_intent.py` (demande naturelle explicite), `memory_service.py` (interception prioritaire, confirmation réelle), `memory_store.py` (transaction Core propriétaire, catégorisation, refus des comptes non liés, déduplication et effacement des souvenirs autobiographiques de comptes liés, y compris par commande propriétaire), ainsi que commandes privées `lister-core`/`supprimer-core` pour les Core relationnelles.
- **Comportement :** instruction texte ou voix de Goldaj authentifié ; écritures `core_self` et `core_relationship` pérennes sans attente du LLM ; réponses ne divulguant pas le contenu sur les salons publics. Refus des identités non reconnues, des textes vides ou trop longs et des secrets courants.
- **Vérifications :** tests unitaires de parsing, identité, liaison, oubli, suppression, redémarrage, isolation, doublons, SQL en échec et runtime sans appel LLM ; CI GitHub Actions Linux et Windows réussie (run `44816114240`), contrôle des secrets réussi (run `44816114280`). Pas de recette physique sur le PC/Discord propriétaire depuis cet environnement.
- **Risques :** l'interprétation des variantes non explicitement reconnues retombe sur le dialogue usuel ; ne pas confondre une réponse de langage avec une confirmation SQLite. La création d'une Core Memory par une instruction du propriétaire est volontaire, non une preuve indépendante des faits rapportés.

## 2026-11-20 — Mémoire persistante active et inscription Discord sans commande (branche feat/auto-memory-discord-20261120-v2)

- **Configuration / runtime :** conserver les nouveaux défauts `JADE_MEMORY_ENABLED=1` et `JADE_MEMORY_CURATOR_ENABLED=1` apportés sur `develop`, ajouter un chemin SQLite privé et absolu par défaut (`D:\\Jade\\private\\jade-memory.sqlite3` si D: existe sous Windows ; `~/.jade/jade-memory.sqlite3` ailleurs), ne pas créer de base pendant la démo hors ligne. Les variables privées explicitement à `0` continuent de primer.
- **Identités / conservation :** inscrire automatiquement un utilisateur identifié lors d’une interaction effectivement traitée sur un serveur Discord (texte ou voix). Garder une activation explicite pour les messages privés Discord et Twitch. Ne pas fusionner les profils ni lever les restrictions de salon.
- **Droit d’effacement :** `!jade-memoire oublier` supprime les données du compte et interdit les réinscriptions automatiques Discord, même après redémarrage ; réactivation volontaire via `!jade-memoire activer`. Nouvelle table additive `memory_auto_enrollment_blocks` conservant uniquement les identifiants requis au refus, sans changer le numéro de schéma SQLite v3.
- **Vérifications :** tests de régression ajoutés pour les défauts, l’enregistrement, l’isolation, les MP, Twitch, le refus persistant et la compatibilité v3. Exécution CI à contrôler ; aucune validation sur le PC réel revendiquée.
- **Risques / exploitation :** informer clairement les membres Discord avant leur participation, garder le fichier SQLite privé et réutiliser le chemin d’une éventuelle base existante ; la curation active ajoute potentiellement des appels API facturés.

## 2026-11-16 — Réorganisation du dépôt (branche chore/develop-repository-cleanup-20261116)

- Démonstrations : garder `demo/express/` ; retirer `demo/reelle/` et `demo/windows/` et leurs tests spécifiques. **Le renderer r20 auparavant dépendant de `demo/reelle/avatar.py` est déplacé vers `src/jade_runtime/avatar_renderer.py`**, avec son appel mis à jour. Les tests du protocole avatar et du TTS de production sont conservés sous des noms `test_jade_*`.
- Documentation : séparer `docs/handbook/`, `docs/architecture/`, `docs/ameliorations/`, `docs/operations/` et `docs/history/`; reclasser les fichiers historiques sans les jeter, réparer leurs liens et définir les lieux de passation inter-agents.
- Hygiène : supprimer du suivi Git les huit fichiers `.idea/`, les ignorer à l'avenir et retirer trois anciennes branches des triggers `jade-rebuild.yml`.
- Contrat documentaire : remplacer l'obligation de rééditer neuf guides à chaque changement par l'unique entrée changelog technique, avec vérification des liens locaux des guides actifs et actualisation ciblée des documents affectés.
- Transparence : expliciter que `goldaj/jade-vtuber` est déjà public et que les contrôles de provenance, droits et secrets ne sont pas automatiquement acquis.
- Modélisation : inspection des 221 fichiers Git de `jade-modeling/` : aucun SHA de blob strictement dupliqué ; aucun art source, checkpoint ni outil de rigging supprimé sans preuve d'inutilité.
- **Validation** : état des modifications constaté dans GitHub sur cette branche ; exécution complète des tests, du rendu Windows et contrôle des objets LFS matériels à confirmer via CI/poste local.

## Format des entrées futures

`YYYY-MM-DD — <mission> (<branche>, <PR/commit>)` : changement observable, références code, documentation impactée, contrôles réellement effectués, limitations et suivi. Ne pas recopier les mêmes lignes dans tous les manuels.


## 2026-11-16 — Discord PCM, liaison mémoire et PWA (PR #23, branche fix/discord-pcm-memory-mobile-20261116)

- **Code :** supprimer le verrou erroné entre `ffplay` (micro local) et streaming PCM Discord ; continuer à autoriser le mode phrases facultatif seulement pour Discord vocal autorisé.
- **Mémoire :** conserver les tours SQLite complets lors de `complete_link` et d'un `unlink` non ambigu, en regroupant `discord`/`discord_voice` et `microphone`/`mobile` ; codes à cible vérifiée valables 5 min, invalidation du code précédent, masquage dans les logs **et le contexte Discord** ; commande d'identification technique avant confirmation.
- **Mobile :** PWA Goldaj uniquement, `POST /api/link` avec la double authentification déjà existante, formulaire et copie de commande. Le SDK Live2D Web reste une dépendance du PC, aucun bundle propriétaire ajouté.
- **Tests / impacts :** régressions PCM all-channels, liaison/historique et API propriétaire, mises à jour du guide utilisateur, technique, état de branche et fiche de passation. Les résultats CI, les essais matériels, coûts et latence ne sont pas présumés. Aucun déploiement matériel effectué ; statut de fusion de la PR #23 à consulter sur GitHub.
- **Revue sécurité finale :** `oublier` via Discord/Twitch ne peut plus effacer le profil entier de Goldaj ; il ne supprime que les données de l'identité demanderesse. Commande `delier` conservant les données ; isolation des anciens historiques sous réserve d'identités non ambiguës ; masquage des codes temporaires y compris avant arbitrage IA. Tests spécifiques ajoutés.
- **Limites :** fallback WAV et ancien broadcast non refondus ; profils multi-comptes d'une même plateforme avec vieux tours non attribuables nécessitent une revue manuelle pour la déliaison ; Live2D mobile réel reste à installer/recetter.

- **Revue croisée complémentaire (branche de PR #23) :** lecture du dernier `develop`, maintien des nouvelles règles documentaires et tests de régression d'identités et de confidentialité. La suite complète et le scan de secrets doivent être vérifiés au SHA final de la PR ; recette réelle PC/Android/Discord toujours ouverte.

## 2026-11-18 — Contrôles backlog et simplification de la reprise des agents (`develop`)

- **Code de contrôle documentaire :** `scripts/check_docs.py` inclut désormais `docs/backlog/` dans le contrôle des liens Markdown locaux et impose la présence/non-vacuité de ses six documents canoniques (index, DoD et quatre vues) dans la CI existante. Aucune nouvelle CI ni obligation documentaire générale ajoutée.
- **Process :** un commit par lot cohérent quand possible (pas par fichier), limite souple de trois cartes simultanées, reprise prioritaire en tête de l'index, formulaire de recette court réutilisable dans une passation existante ; DoD Codex **OU** propriétaire inchangée.
- **Git :** audit distant de 23 branches de travail (14 pointes ancêtres, 8 divergentes, 1 à recontrôler), sans suppression, force push, changement de visibilité ou modification de `main`. Les contrôles matériels et réglages de protection restent explicitement à réaliser dans la prochaine session adaptée.
- **Fichiers :** `scripts/check_docs.py`, `docs/operations/CHANGELOG.md`, `docs/backlog/README.md`, `docs/backlog/02-RECETTE.md`, `docs/handbook/BRANCH_MAINTENANCE.md`, `AGENTS.md`, `docs/operations/AGENT_COORDINATION.md`, `README.md`.
- **Validation à observer après push :** workflows Windows/Ubuntu hors ligne et secret-scan sur le nouveau SHA. Les validations réelles PC/Android/Discord/Twitch/Cubism, l'administration des branches et la protection de `main` n'ont pas été réalisées depuis ce chat.

## 2026-11-18 — Confidentialité OBS et intégrité backlog (DEV-004, P0)

- **Correctif :** `src/jade_runtime/output.py` masque les sous-titres OBS des DM Discord et des sources privées pendant la lecture WAV, avec garde défensive équivalente dans le chemin PCM. Les sous-titres des sources publiques restent disponibles ; les réponses mobiles sont normalement servies par leur passerelle dédiée.
- **Tests :** `tests/test_jade_discord_dm_voice_privacy.py` observe le fichier de sous-titres pendant la lecture pour DM, microphone, HTTP, mobile, Discord public et Twitch public. Le test préexistant couvre la non-facturation TTS en l'absence de destination autorisée.
- **CI :** `scripts/check_docs.py` contrôle IDs uniques, statuts, priorités, dépendances manquantes/cycliques, rangs et compte des sections du backlog ; `tests/test_docs_backlog_contract.py` couvre la vérification du référentiel et une dépendance inconnue.
- **Produit :** DEV-004 créée en P0, non Done tant que tests CI et validation Codex/propriétaire ne sont pas documentés ; REC-005 reste ouverte pour la recette réelle OBS et du mixage audio. Total : 58 tâches opérationnelles.
- **Limites :** aucun essai réel sur Discord, OBS, le PC ou l'audio du propriétaire ; la refonte du routage reste hors périmètre. Vérifier les workflows au SHA final.

## 2026-11-19 — Cinq quick wins routage, voix et latence (DEV-003/005–008)

- **DEV-005** : `main.py` supprime le TTS pour les réponses écrites Discord, Twitch et HTTP, et `turn_logging.py` aligne les destinations ; voix console explicitement demandée et micro local préservés.
- **DEV-003** : chemin WAV `discord_voice` limité à la session Discord autorisée, jamais au lecteur local ; révocation annule la lecture. REC-005/007 physiques toujours ouvertes, aucune fuite matérielle alléguée.
- **DEV-006** : hotkey VTS exécuté par tâche asynchrone suivie, annulée au shutdown ; aucune attente avant la voix et aucun hotkey pour les écrits.
- **DEV-007** : synthèse Realtime bufferisée utilise le même pool WebSocket que le PCM progressif ; le retry sans création de réponse et le lock existants sont préservés.
- **DEV-008** : `jade.latency` mesure les jalons file, mémoire, LLM, diffusion, fin/échec de chaque canal sans texte ni identités ; coût réel, STT, premier son et p95 de production restent REC-010.
- **Contrôles** : régressions ajoutées/actualisées, CI Ubuntu/Windows et scan secrets à relever sur PR, aucun appel fournisseur payé, PC/Android/Discord/OBS/VTS non testés matériellement.
- **Livraison** : branche `feat/jade-quickwins-routing-voice-metrics-20261119` depuis `develop` `fba75d4`, sans modification de `main`.

- **Complément DEV-008 (revue Tech Lead)** : option `JADE_LATENCY_LOG=1` lue de la configuration privée, exposition stderr seulement si activée, et correction des modalités micro/Discord vocal dans les mesures. Documentation TECHNICAL et exemple d'environnement mis à jour.

- **Revue sécurité complémentaire DEV-003** : le vocal Discord (fallback WAV et PCM) ne doit plus écrire son texte sur le fichier de sous-titres OBS partagé, qui pourrait appartenir à une autre audience ; test d'observation pendant lecture WAV et absence de son local.

- **Réparation de la régression QA DEV-003** : test historique `test_one_player_failure_cancels_and_awaits_other` devenu caduc après suppression du double lecteur. Le remplaçant vérifie une panne de diffusion Discord sans lecture locale et borne explicitement la durée (ancien test bloqué jusqu'au timeout CI, identifié dans les logs Windows du run 44477086397).

- **QA du lot au SHA c79976c (PR #26)** : [CI offline Ubuntu/Windows SUCCESS](https://github.com/goldaj/jade-vtuber/actions/runs/44478307734), [scan de secrets SUCCESS](https://github.com/goldaj/jade-vtuber/actions/runs/44478307610), revue des critères DEV-003/005–008 consignée dans la passation. Statut **À valider**, validation formelle Codex ou propriétaire non reçue ; tests physiques REC-005/007/010 à effectuer.

## 2026-11-20 — Avatar r20 dans la PWA

- Charge le module de compatibilité PixiJS sous la politique de scripts existante et raccorde les ordres de rendu de Cubism Core 6 à l'adaptateur 0.4.0.
- 37 tests ciblés réussis. À fenêtre mobile émulée, le modèle r20 s'affiche et bouge au repos dans Chromium. Le test Android passe par REC-019.
- [Preuves et déploiement](handoffs/2026-11-20-codex-avatar-mobile-r20.md).

## 2026-11-20 — Chambre mobile, personnalité et reconnexion Discord

- La chambre printanière approuvée remplace l'ancien décor CSS. Le WebP conserve l'illustration validée, avec trois mouvements localisés et une pause hors écran ou en mode mouvement réduit. [Passation chambre](handoffs/2026-11-20-codex-chambre-mobile.md).
- Le prompt réserve « papa » aux moments exceptionnels de tendresse et évite sa répétition. L'accueil mobile dit « Je suis là. ».
- Jade retente une connexion après une coupure propre au vocal, avec annulation à l'arrêt ou en cas de perte de la connexion Discord principale. [Passation Discord](handoffs/2026-11-20-codex-reconnexion-vocale.md).

## 2026-11-20 — Plan rapproché de Jade dans la PWA

- Cadrage approuvé par le propriétaire. Le modèle Web r20 est affiché à 150 % de son échelle précédente et décalé de 16 % de la hauteur de la scène vers le bas. La composition montre surtout le visage et le buste, avec les extrémités du modèle temporaire hors cadre.
- [Passation et validation](handoffs/2026-11-20-codex-chambre-mobile.md#cadrage-du-modèle-r20).

## 2026-11-20 — Mouvements et cadrage de la chambre

- La position de l'avatar est décalée de 8 % de la largeur de la scène vers la droite pour dégager la tasse sous le plan rapproché.
- Le rideau se balance davantage et son ourlet dispose de plus de marge. Les ombres peintes près du chevet et les reflets sur le parquet bougent plus sensiblement. Les effets suivent la préférence de mouvement réduit.
- [Passation](handoffs/2026-11-20-codex-chambre-mobile.md#ajustements-après-essai-mobile).

## 2026-11-20 — Fiabilité de l'export et de la validation locale

- L'export de prévisualisation inclut le script et le décor WebP de la PWA. Le binaire approuvé est vérifié avant la création de l'export.
- La simulation microphone emploie une durée PCM adaptée au filtre audio. [Passation](handoffs/2026-11-20-codex-audit-ops.md).

## 2026-11-20 — Dépenses OpenAI et voix mobile progressive (`codex/backlog-prioritaire-20261120`)

- La PWA privée présente les coûts API du jour et du mois UTC par devise, via `billing.py` et la route authentifiée `/api/billing`. La clé administrateur est facultative et reste côté PC ; les valeurs périmées sont identifiées et les périodes échues masquées. Le solde prépayé et l'alerte associée restent indisponibles ; voir [configuration](reference/OPENAI-COSTS.md).
- Le mobile reçoit le texte puis l'audio PCM au fil de la synthèse, avec repli WAV selon le modèle ou le navigateur, sans deuxième synthèse après erreur. La fermeture de la page interrompt le travail ; le pitch démarre en parallèle du premier fragment PCM. Les endpoints existants restent compatibles.
- Risques et limites : aucune mesure de latence réelle ni recette Android/Discord ou connexion à l'API d'administration ; capture mobile et transcription restent tamponnées, et le dialogue n'est pas duplex. Aucune mise en service sur `develop`.
- Contrôles et reprise : voir [passation du lot](handoffs/2026-11-20-codex-couts-voix-mobile.md).

## 2026-11-20 — Retours Discord et préparation des tests PyCharm

- Discord : fin de parole à 500 ms avec seuil d'énergie relatif borné et mémoire temporaire du bruit, à régler après recette réelle ; participation spontanée 20 % en groupe pour voix et texte Discord, Twitch conservé à 30 %. La parole reçue pendant une réponse n'interrompt plus Jade et n'est pas transcrite pour rechercher un ordre d'arrêt.
- Résilience : reconnexion vocale à délai progressif plafonné à 30 s tant que le Gateway est actif, au lieu d'abandonner après six essais. Deux arrêts ont été signalés ; faute de logs historiques, la cause du crash complet reste indéterminée et une nouvelle recette est nécessaire (REC-023).
- Tests sur ce poste : profil Discord/mobile PyCharm avec configuration privée chargée localement et instance unique ; la production reste lancée hors PyCharm. Voir [guide](reference/PYCHARM-LOCAL.md).
- Vérifications et limites dans [la passation](handoffs/2026-11-20-codex-retours-discord.md).

- Ajustement de personnalité demandé : `prompt_chat.txt` autorise un humour plus cru et des insultes non édulcorées lorsque le contexte s'y prête, sans vulgarité systématique ; le profil privé actif ne surcharge pas ce prompt. Une visionneuse de diagnostics permet aussi le lancement autonome demandé pour cette session.
- L'export de prévisualisation emporte le lanceur et ses configurations de test ; les tableaux documentaires conservent leurs informations sans être pris à tort pour des cartes du backlog.


## 29/11/2026 — chantier conscience et contrôle (PR #60)

- DEV-038/069/068/081 : inventaire de composition à la demande, outil runtime pour classique et délégation Live, propositions de réglages numériques typés, confirmation humaine privée liée au compte/salon, expiration, CAS, rejeu, annulation et retour à la valeur précédente ; registre SQLite dans la base canonique. Lecture de code limitée au HEAD versionné, chemins filtrés et extraits bornés ; aucune écriture de code ni exécution générique.
- Fichiers : `runtime_actions.py`, `source_index.py`, intégration `main.py`, `orchestrator.py`, `dialogue.py`, `web_search.py`, `responses_chat.py`, `live_bridge.py`, tests `test_jade_runtime_actions.py`. Les contrôles CI restent à observer ; pas de fournisseur réel, matériel, base privée ou appel payant. Réglages initiaux : probabilité générique, politiques Discord natives ; aucune modification des budgets, des secrets ou des droits.

- CI économique du premier incrément `5be9291` : 1050 tests recensés, 14 ignorés, quatre erreurs sur des doubles Discord dépourvus de `_decider`/`policy`. Les adaptateurs natifs déclarent maintenant explicitement `hot_settings()` ; les doubles et autres adaptateurs sans contrat ne sont pas introspectés. Une tentative de modification échouée est marquée non rejouable ou le réglage est désactivé si l'audit échoue. Nouvelle CI nécessaire.


## 29/11/2026 — incarnation portable (PR #60)

- DEV-078 : `body_contract.py`, contrat de commandes sémantiques et états distincts ; r21 mobile réutilise l'arbitre de motions existant via `applyBodyCommand`, signalement borné des transitions du navigateur via POST privé `/api/body-state`. Aucun polling, aucune nouvelle animation ni modification r20. `accepted` n'est pas une lecture effectivement démarrée ; `started` dépend du retour de l'adaptateur, état expirant. Commandes indépendantes de regard/posture/gestes/déplacement restent indisponibles sur r21. Tests synthétiques faux renderer et états. DEV-001/L2D-01 restent ouverts.
- DEV-079 : profil vocal sémantique v1 séparé des voix, IDs et paramètres fournisseurs ; mappings classique/Live et direction d'intention Live centralisés. Valeurs et prompts historiques conservés, aucune synthèse payante ni migration. `voice_identity` rend le profil cible consultable ; pas une preuve de qualité acoustique. CI à vérifier.


## 29/11/2026 — préparation des futurs chantiers et vérifications

- CI économique du checkpoint `142f56b` verte ; `313a5b1` : 1053 tests, 14 ignorés, un échec du garde-fou de déclenchement unique des intentions JS (`avatar().setIntent` déplacé dans une variable). Le chemin de compatibilité garde maintenant son appel unique d'origine, la branche r21 retourne avant ce chemin. Aucun test désactivé. Ajout d'une échéance à la remontée d'état navigateur.
- DEV-081 : lecture par `git cat-file blob` sur HEAD local et `source_symbols` (AST sans exécution : imports, classes, fonctions et méthodes), tests sur dépôt temporaire avec changements non commité/privé/hors périmètre. Aucun accès GitHub ni nouvelle dépense ; Git doit être installé, export sans .git indisponible.
- DEV-069 : métadonnées des actions réellement raccordées et historique borné des confirmations du salon privé, sans codes. Contrat partagé pour effets, autorité, approbation, idempotence et délais cibles. DEV-072/073/074 : contrats préparatoires de limites de missions, transitions et identifiants de demandes ; aucun worker, appareil, routine ou exécuteur activé. DEV-058/059/064/065 : décisions d'architecture documentées sans moteur de maison. Aucune modification des budgets conversationnels.


## 29/11/2026 — refonte de l'orchestration, premier incrément (PR #60)

- Séparation admission, générations bornées, livraison et confirmation par conversation. `Runtime` conserve un seul tour actif par `history_key` ; la fin de génération libère son quota avant la diffusion et la persistance. Le contexte de tour est lié à une ContextVar et à l'instance, jamais emprunté à un autre tour. Les opérations Live privées partagent les mêmes bornes, sans sortie classique. Les ressources audio PC/Discord restent sérialisées, et deux voix actives au maximum laissent une place aux autres canaux. L'early voice ne monopolise pas un second slot si le lecteur est occupé (chemin classique sans second appel).
- Ordonnancement local sans arbitrage LLM, ordre intra-fil conservé, vieillissement, échéances et demandes directes ; expiration dès l'admission, libération immédiate de la file, arrêt global et nettoyage par tâche y compris annulation avant démarrage. Paramètres privés `JADE_MAX_PARALLEL_GENERATIONS` (2 par défaut sur CLI, 1–4), `JADE_MAX_ACTIVE_TURNS` (8, 1–16 selon quota) ; le constructeur Runtime conserve un quota de génération de 1 pour intégrations historiques. `1/1` restaure la sérialisation des tours. Pas de modification des budgets ni d'appel supplémentaire par arbitrage. Tests synthétiques ajoutés ; CI à vérifier.

- CI économique du premier checkpoint `cb8b772` : 1061 tests, 14 ignorés, un échec du scénario historique où le LLM arbitre deux canaux en attente. Le modèle d'arbitrage n'est pas supprimé : appel réservé aux situations réellement contestées, de même priorité, et que ni délai ni ancienneté ni commande ne résolvent. Une nouvelle admission/annulation peut interrompre ce choix, pas de réessai de la même décision ; recalcul local avant admission. Test d'absence d'arbitrage pour têtes tenant dans les créneaux et priorités évidentes. Aucun test historique désactivé.

- Décision propriétaire complémentaire : conversation classique sans arriéré (un tour admis par canal/fil, jusqu'à la fin de livraison ; silence sur les messages écartés, ni contexte ni mémoire). GPT Live reste inchangé. Le runtime de production active drop_classic_busy, la passerelle Discord texte filtre avant contexte/social, Discord vocal classique invalide les segments du gap et vide les PCM en attente ; micro PC attend son Work.finished. Twitch oral par défaut via ffplay local seulement, aucune réponse IRC ni diffusion Discord ; repli texte uniquement sur choix privé explicite JADE_TWITCH_VOICE_REPLY=0. Raccordement mobile et tests de lecture client à compléter. Le correctif d'arbitrage conserve une décision en cours lorsque seul un acquittement de livraison réveille le dispatcher sans changer les candidats. Tests anciens du mode texte Twitch sélectionnent explicitement le repli, tests du nouveau mode oral et du refus d'arriéré ajoutés.

- DEV-085 : mobile classique HTTP et duplex réservent le fil avant STT et jusqu'à transfert terminé, ignorent PCM/commandes start concurrentes sans annuler une réponse existante. Le navigateur bloque une nouvelle prise de parole/texte pendant la lecture encore programmée, même après fin réseau. Le Live n'utilise pas ces réservations. Tests de concurrence mobile ajoutés ; le routeur multi-appareils et l'audition physique restent distincts. Mise à jour des trois cartes DEV-083/084/085 et retrait RTE-05/06/07/08 du catalogue (144 cartes, 112 idées).
- CI `4508691` : cinq erreurs et un échec liés aux anciennes assertions qui exigeaient un transfert oral Twitch vers Discord et aux doubles de lecteur sans mode ffplay. Le nouvel arbitrage propriétaire exclut cette diffusion : conserver la recette de révocation/route secondaire sur une origine distincte, vérifier Twitch local seul, refuser une synthèse Twitch si le lecteur local est indisponible, et préserver le test de confidentialité de la matrice OBS. Aucun affaiblissement des protections des autres sources.

- DEV-072 : `mission_engine.py` exécute un plan de diagnostic local gratuit déclaré par le runtime. Worker distinct, états SQLite avec version/empreinte, droits revérifiés à chaque étape, échéance, budget réservé et tentatives bornées, points de reprise, annulation et refus de reprise ambiguë. Le lancement est une commande humaine privée classique authentifiée ; pas de mission LLM arbitraire, de plan payant, ni d'activation VPS. En veille sans demande, le worker attend un événement. Ajout de compteurs anonymes d'orchestration aux métriques mobiles. Tests synthétiques à vérifier.
