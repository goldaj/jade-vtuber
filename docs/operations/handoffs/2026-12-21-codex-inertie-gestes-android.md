# Jade Android · inertie pendant les gestes

## Échanges accessibles

Fil du 21 décembre 2026. Horaires de messages non disponibles. La demande reprend l’échange accessible. Les réglages du poste, journaux bruts, fichiers privés et autres conversations sont exclus.

**Utilisateur** · Demande que le glissement au doigt et les secousses du téléphone fassent réagir Jade, ses cheveux et ses vêtements avec de l’inertie, dans l’esprit du déplacement à la souris dans VTube Studio. Veut mieux tester les vêtements dynamiques. Demande l’intégration sur develop de Jade et, en cas de modification du Lab, sur son develop.

## Réalisation

Le glissement envoyait seulement un changement de cadrage. La secousse sollicitait déjà les angles de tête et de buste. Le transfert de poids, entrée principale de la jupe et des trois profils du gilet, manquait à ce geste. [Tutoriel Cubism sur les entrées physiques](https://docs.live2d.com/en/cubism-editor-manual/physical-operation-setting/)

[NativeScene](../../../android/jade/src/fr/goldaj/jade/NativeScene.java) mesure la vitesse du déplacement réellement appliqué après bornage. [SceneInertia](../../../android/jade/src/fr/goldaj/jade/SceneInertia.java) borne sa force, lisse le mouvement et le fait décroître après le dernier échantillon. [Avatar](../../../android/jade/src/fr/goldaj/jade/Avatar.java) envoie les angles et le transfert de poids avant les calculs des mèches, de la jupe et des pièces du test de gilet. Une secousse verticale charge aussi le transfert de poids, à plus faible amplitude.

Un déplacement réel ou une nouvelle secousse reprend la main sur le rejeu de 13 secondes. La lecture automatisée garde les mêmes entrées tant qu’elle se déroule seule. La reprise utilise le solveur natif déjà embarqué dans Jade. Les données de l’étude, les modèles Cubism et les profils du Lab restent les références du test.

## Vérification

Les tests Java ciblent la réponse à la vitesse, le changement de direction, la décroissance et le transfert de poids pendant une secousse verticale. Sur Android 13 émulé, des événements tactiles livrés à `NativeScene` et deux inversions d’accélération livrées par Android font bouger les sorties des solveurs natifs. En robe verte, les extrémités des cheveux et la jupe oscillent encore après le relâchement à cadrage fixe. A1 garde ses trois amplitudes égales. A2 sépare la maille des deux brins solidaires. B sépare les deux brins pendant le glissement et la secousse. Les variations observées confirment la réponse des pièces. La cadence sur téléphone reste à vérifier.

La version Android 2.4.4 porte le code 18. Le contrôle de livraison vérifie l’offre privée par le code du salon, les deux plages du téléchargement et les ressources du r21. L’installation sur l’appareil associé reste à constater.
