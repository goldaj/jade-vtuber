# Gestuelle autonome · 26 décembre 2026

Codex · [DEV-101](../../backlog/01-DEVELOPPEMENT.md) sur develop, base 735a0ac. Le [programme validé](../../backlog/GESTUELLE.md) s’appuie sur DEV-078 et le r21 v60. Le Lab, base 3b809a0, conserve les outils indépendants du personnage.

## Échanges accessibles

Résumé par rôle du fil disponible. La date de travail est connue, les horaires individuels sont incomplets. Les captures, transcriptions privées et sorties techniques brutes restent exclues.

- Propriétaire — valide les travaux précédents du dressing. Demande un répertoire de mouvements du corps entier décidé par le LLM selon le contexte et l’expression, réutilisable sur toutes les tenues. Attendre la validation des propositions.
- Assistant — propose une articulation commune, six pilotes et dix-huit extensions, un choix indépendant du visage, des outils réutilisables et un ordre de réalisation.
- Propriétaire — valide les 24 mouvements, les six pilotes et l’indépendance. Inscrire dans les deux backlogs, puis réaliser les outils et toute la tranche P0 en autonomie avec les tests.
- Assistant — vérifie les bases, rattache le lot à DEV-101 et conserve les phases P1/P2 pour la suite.

- Assistant — livre les six pilotes en réutilisant le corps du r21 v60 et le choix d’intention existant. Produit un film, des captures Android et une planche de contrôle hors dépôt. Ce premier état précède l’essai sur téléphone décrit plus bas.

## P0 technique réalisée

- Ordre des backlogs synchronisé dans Jade `bf8cf58` et le Lab `9ead058`. [Lab f122da6](https://github.com/goldaj/vtube-physics-lab/tree/f122da6ecf812ee697bd0ebc4f75bd4a033cde6f) contient l’outillage, les lecteurs génériques, le guide `live2d-gesture` et les essais de parité. [Reproduction dans Jade](../../../jade-modeling/gestures/README.md).
- En classique, le préfixe de la réponse mobile transporte facultativement un geste et un côté. En Live, les décisions nommées arrivent dans le même tour. La voix démarre indépendamment. Le choix du visage A/B est conservé. Le lecteur signale son état et peut maintenir, interrompre ou enchaîner un mouvement. Les nouvelles actions sont annoncées sur le r21 compatible.
- Le modèle exporté et son fichier d’édition restent intacts. Le lecteur articule les surfaces déformées par Cubism, applique les attaches des pièces portées et utilise un atlas de quatre vues de main. Les [sources de Jade](../../../jade-modeling/gestures/) décrivent les calibrages et les six gestes. Modifier ces sources ou celles du Lab et relancer `tools/build_r21_gestures.py`. Respecter les copies générées pour le Web et Android.
- L’application unique de recette passe en **2.9.0 (29)**. Après intégration et contrôles sur develop, utiliser la [procédure privée existante](../../../android/jade/README.md#publier-une-mise-à-jour-privée) et vérifier le profil servi. Le paquet instrumenté et sa clef éphémère ne doivent jamais rejoindre cette offre.

## Vérifications de la première livraison 2.9.0

- Audit sur la source et son export, 157 maillages et 62 paramètres. Lecteurs Web et Java comparés sur 332 événements et 20 285 105 valeurs, écart maximal inférieur à 0,001 pixel du canevas.
- Catalogue de 51 840 assemblages logiques avec Local, classés selon leurs attaches et leur ordre. Le balayage géométrique de 81 432 images à pas de 25 ms couvre les signatures et les ensembles représentatifs, avec 4 624 contacts et aucun défaut détecté par les contrôles d’appui, de raccord et de géométrie. Le catalogue ne constitue pas 51 840 validations visuelles individuelles.
- Lecteur WebGL, six pilotes sur vingt variantes faciales, angles de −30° à +30°, 100 transitions, 10 interactions et 108 captures comparatives. Le salut avec Local conserve les pages publiques. L’ancien test utilisait en dur l’index 6, désormais réservé à la texture des mains sur le Web. Le contrôle vérifie la séparation des pages, les essayages partiels, la déconnexion et le retour. Les 126 passes du dressing reconstruisent les aperçus. Les 28 compositions comparées au rendu direct ont un écart moyen maximal de 0,029 sur 255. La vue Local complète conserve le rendu d’origine.
- Android natif sur émulateur API 33, six lectures terminées, interruption et changement de tenue en maintien, décision Live simulée en avance sur la parole synthétique. Le premier mouvement Live a démarré 94 ms après injection de la décision et reste actif à 3 171 ms. Deux fenêtres de 6,5 s sous rendu logiciel donnent 51 mises à jour au repos et 54 en maintien. Ces chiffres décrivent l’émulateur.
- 99 contrôles du Lab et deux workflows verts. Côté Jade, 25 suites JavaScript et une première suite complète de 1 522 tests Python sans échec, un cas de lien symbolique ignoré sous Windows. Les contrôles ciblés incluent aussi la vérification ajoutée ensuite sur l’APK.

## Retours du propriétaire et correction 2.9.1 (30)

- Propriétaire — valide le principe et demande les gestes à essayer. Après essai, décrit des mains masquées par le pull rose, un haussement peu crédible, une rupture de poignet et de carnation au salut, un poing étranger au bras de Jade et des vêtements qui se traversent. Le petit recul est le moins choquant. Demande des références dessinées, une revue des assemblages et un inventaire.
- Propriétaire — précise ensuite que les pouces doivent être vers l’extérieur au haussement et sur la paume présentée, et insiste sur les détails en mouvement.
- Assistant — reprend les quatre dessins des mains, les six courbes, les liaisons au poignet et au coude, les poignets en maille et les couches. La revue des assemblages révèle aussi une cassure sur les hanches du pantalon Cozy sans gilet. Une courbe raccorde la ceinture aux deux jambes. Le caraco se resserre dans la ceinture de flanelle. Contrôle les deux côtés. Le r21 v60, le visage, les décisions de dialogue et l’audio restent inchangés. [Méthode et instruction du dessin](../../../jade-modeling/gestures/README.md#origine-des-mains) et [outillage partagé](https://github.com/goldaj/vtube-physics-lab/commit/b5c7046cc10eec51d17046dba81c776ae025495b).

### Contrôles de la correction

- Le Lab a passé ses 104 tests et ses deux workflows. La comparaison Web et Java porte sur 332 événements et 24 129 543 valeurs avec un écart maximal inférieur à 0,001 pixel du canevas.
- Les 51 840 combinaisons logiques du dressing, pièce Local comprise, sont regroupées par attaches et superpositions. À pas de 25 ms sur les représentants, 81 432 images, 4 624 contacts, 4 584 vérifications des paumes vers le haut et 54 contrôles des poignets au repos. Aucune anomalie géométrique signalée. Cette mesure ne signifie pas que chaque assemblage a été observé à l’œil.
- WebGL avec le r21 réel, 120 associations de geste et de visage, 100 transitions, 10 interactions et 108 prises en miroir. Contrôle du dressing séparé, dont les changements rapides, le profil local et le retour aux ressources publiques. Film de 440 images à 30 i/s et lecteur local avec pause, ralenti et accès à la pose clé.
- Android sur appareil virtuel isolé API 33, 15 captures, six gestes, quatre ensembles, variantes roses sur l’autre bras, haut vert sous les deux mailles à tour de rôle, petit recul en caraco et flanelle, changement pendant le maintien, interruption et décision Live simulée. La vitesse d’un émulateur logiciel ne mesure pas celle du téléphone.
- Jade, 25 suites JavaScript. Sur 1 523 tests Python locaux, un test de lien symbolique ignoré sous Windows. Le premier passage a identifié une empreinte d’image à actualiser dans l’export privé et trois échecs de temporisation pendant le rendu. Après mise à jour de l’empreinte, les huit tests d’export et les trois cas isolés ont réussi. L’acceptation visuelle du propriétaire et les conversations sur téléphone restent dans REC-071.

## Reprise

[REC-071](../../backlog/02-RECETTE.md) conserve les essais sur appareil et en conversation réelle, y compris le comportement spontané du modèle et la fluidité. Aucun appel payant effectué pour ces essais. Les dix-huit gestes suivants et la variété du jeu restent en P1. Assise et marche étendue restent en P2. Ne pas annoncer de capacité au modèle avant qu’elle soit jouable sur le lecteur actif.
