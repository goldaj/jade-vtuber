# Jade 3D · volumes et transfert des mouvements

## Mandat

Sur `feat/jade-3d-ar-lite`, reprendre d'abord la profondeur de la jupe, la largeur de la coiffure et des oreilles vues de dos, puis les jonctions entre mèches. Conserver la face reconnaissable de Jade. Compléter ensuite le transfert des mouvements du r21. Le lot part de `ef7f623e6c9d88836454ed2ad512edf62a893f8b`. [PR #77](https://github.com/goldaj/jade-vtuber/pull/77) · [Démarrage et périmètre de la première passe](2026-12-11-codex-modele-jade-3d.md)

Le constructeur reste reproductible sous Blender portable. La peinture de l’iris vient du calque natif Cubism, qui contient l’iris, la pupille et ses reflets. Une surface épouse l'ouverture de l'œil pour que ces éléments se déplacent ensemble. Les formes relatives font agir indépendamment le clin, le regard et le refus. Le tracé de la bouche fermée est isolé du reste du visage. Les déformations de frange et de pointes proviennent des déplacements mesurés sur les maillages natifs, interpolés aux coordonnées du dessin. [Formes relatives Blender](https://docs.blender.org/manual/en/latest/animation/shape_keys/introduction.html) · [Paramètres conventionnels Cubism](https://docs.live2d.com/en/cubism-editor-manual/standard-parameter-list/)

## Vérifications et statut

Le GLB animé `a1fd0b33073842729e208590ca34e6bc65799238aa08c632c3a0c4680cfd5533` a été reproduit à l'identique avec le constructeur de l'atelier dans un second dossier. À l'échelle de 1,30 m, la jupe s'écarte de 0,8 mm du dessin à +90° et de 3,1 mm à −90°. L'écart de largeur des cheveux et des oreilles vus de dos est de 0,5 mm. La continuité de peinture est visible en rotation. Quelques facettes restent perceptibles au grossissement près de la frange et des pointes arrière. [Mesures de la recette](../../../jade-modeling/3d/qa/RESULTATS.md) · [Rotation](../../../jade-modeling/3d/review/rotation.webp)

Les 20 accents et l'idle couvrent les 30 identifiants de paramètres qui figurent dans les fichiers de mouvements. Le contrôle `--complete` vérifie les signes des mouvements et les temps forts dans le fichier binaire. Les angles mesurés dans les poses de référence et les 847 échantillons des clés du visage éprouvent les gestes du lecteur dans le contexte de la cuisson. La composition de la parole en direct, le carré long fleuri et le placement de l'avatar animé dans le salon ont leur propre recette. Le niveau artistique reste celui d'une version de travail. [Pont de mouvement 6.2 Sol](../../../jade-modeling/3d/motion/README.md)

Les 60 images intermédiaires du tour et les deux paires de fichiers reconstruites pour le contrôle ont été retirées après vérification. Le tour exporté, la source éditable, le GLB validé et les planches de recette sont conservés.

## Échanges accessibles

- **Utilisateur, 11 décembre 2026, synthèse.** Demande les captures de la première passe et la poursuite effective par 6.2 Sol sur la branche AR. Demande de corriger dans cet ordre les volumes de la robe, la largeur arrière et les raccords de mèches en préservant la face, puis de terminer les mouvements. Vise la qualité du modèle 2D actuel.
- **Assistant, même date, synthèse.** Montre les captures du modèle déjà publié. Reprend les réglages artistiques, le rig et le transfert avec une recette séparée sur les rendus du MOC3 et du GLB réimporté.

Ce relevé couvre les échanges visibles de cette reprise. Les heures individuelles des messages ne sont pas disponibles.
