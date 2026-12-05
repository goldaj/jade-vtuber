# Carré long fleuri du r21 mobile

Le propriétaire a demandé le 5 décembre 2026 d’ajouter le carré long fleuri et de permettre à Jade de choisir les deux coupes d’elle-même ou sur demande pendant une même conversation. Branche de départ `develop` à `85ca2e2`. La recette [REC-055](../../backlog/02-RECETTE.md#rec-055--coiffure-r21-en-conversation) reprend DEV-045.

## Modèle et commande

Le modèle mobile garde un seul MOC SDK 5.0. Le paramètre `ParamJadeHairStyle` prend 0 pour Classique et 1 pour Carré long fleuri. La frange, le toupet, les oreilles et le visage restent communs. Les quatre calques de la nouvelle coiffure reprennent le [dessin approuvé](../../backlog/references/jade_r21_carre_long_noeud_fleuri.png), avec des textures préparées séparément pour l’animation. Les deux mèches suivent les déformeurs de tête et les paramètres de physique du r21. Le volume arrière utilise `ParamHairBack`, et le nœud suit la tempe. Les trois pages d’atlas du mobile gardent leurs références et leurs retouches publiées. La quatrième page contient uniquement les cheveux du carré long et le nœud.

La source éditable se trouve dans `working_v005/Jade_r21_v50_carre_long_fleuri.cmo3`. Le PSD à quatre calques est dans `livraison/Jade_r21_v45_1/Sources/`. Les ressources binaires sont en Git LFS. Cubism PRO 5.3.05 a servi à intégrer les calques comme nouveaux ArtMeshes, à sauvegarder l’atlas séparé et à exporter le MOC. [Manuel Cubism sur l’import de calques](https://docs.live2d.com/en/cubism-editor-manual/psd-re-import/)

Dans l’application, Config affiche Coiffure quand le r21 chargé expose ce paramètre. Le choix du navigateur est local. L’action `hairstyle_set` envoie le choix au rendu mobile visible et attend son accusé avant de le signaler comme appliqué. Le changement agit sur le modèle existant sans réinitialiser son lecteur d’animations ni la conversation.

## Vérification

Cubism PRO 5.3.05 a chargé la source et exporté un MOC SDK 5.0. Une recette Chromium/WebGL distincte vérifie la même instance du modèle sur Classique → Carré long fleuri → Classique, les opacités des sept maillages, les angles de tête, les clés physiques et le maintien de la bouche et des yeux. Les suites mobiles JavaScript et les tests Python ciblés vérifient les changements manuels, la persistance, la commande classique et sa délégation GPT-Live mobile et Discord.

Le premier export de contrôle a montré un nœud inversé et un retour partiel de la masse arrière classique entre des clés physiques. Les formes sont réordonnées selon l’ordre natif des axes, avec l’axe de plus faible indice variant d’abord.

La recette sur Android reste ouverte pour la fluidité, la navigation et la bascule en pleine conversation réelle. Aucun appel de test GPT-Live facturé n’a été nécessaire aux vérifications automatisées.

## Choix en langage naturel

Le propriétaire précise que Jade doit interpréter sa demande en langage naturel et savoir qu’elle change de coiffure. En texte et en GPT-Live, les consignes donnent les deux options à Jade et lui demandent de comprendre la référence à partir de la conversation. Les identifiants de coiffure sont réservés à l’appel d’outil. Le résultat distingue le choix demandé de la coupe signalée par l’appli. Le test GPT-Live vérifie la transmission d’une formulation indirecte et de son contexte à un modèle simulé. La compréhension en conversation réelle reste dans REC-055.
