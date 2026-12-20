# Jade 2.3.1 · Raccord du cou et des épaules v53

20 décembre 2026 · Codex · [ART-017](../../backlog/04-PRODUCTION-2D.md) reste en cours. Travail sur `develop` à partir de `5d8dddb`. Le commit de cette fiche identifie le lot.

## Échanges accessibles

Résumé des échanges utiles à cette livraison dans l’ordre de la conversation. Les heures de chaque message sont indisponibles. Les captures, les fichiers de la variante privée, les identifiants du poste et les données de connexion restent hors du dépôt.

- **Utilisateur** · Valide la version précédente. Montre deux marques verdâtres sur les épaules de la parure, avec les cheveux longs et le carré. Demande de vérifier aussi Local puis la robe gothique.
- **Assistant** · Retrouve les deux marques sur le calque commun du haut du buste et présente un premier essai.
- **Utilisateur** · Signale ensuite une différence de teint entre le corps et la tête. Confirme que seule la robe verte doit rester telle quelle.
- **Assistant** · Prend la robe verte comme étalon, corrige les trois variantes et compare les deux coiffures à cadrage constant. La validation précédente concerne la 2.3.0. Le contrôle visuel de cette correction sur le téléphone du propriétaire reste ouvert.

## Fabrication

Le [patron](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/patron.json) conserve deux petites zones de reconstitution sur `JAD_R21_BASE_NECKLINE`. Elles retirent les marques présentes dans la peinture sous les mèches. Dix pièces qui portent de la peau reçoivent des courbes de couleur sélectives. Le visage, les cheveux et les douze panneaux de la tenue gothique restent identiques. Les ombres sous le menton et aux articulations restent visibles.

L’atelier VTube Physics Lab `898d60d` applique ce réglage à la fabrication. Lors de la fabrication privée, il le reprend une seule fois après le recalage. Conserver cette étape pour les variantes qui utilisent les mêmes sources. Reprendre les mesures si le dessin de départ change.

La source Cubism est `working_v005/Jade_r21_v53_tenues.cmo3`. La recette de retouche garde le MOC3 SDK 5.0 de la v52, les UV, l’opacité et les quatre premières textures. Le manifeste r21 et le cache mobile désignent une nouvelle cinquième texture sous `mobile/raccord-v53-5b10d5c13d/`. La version de l’application est 2.3.1, code 10. Les conditions de présence de [Local](2026-12-20-codex-tenue-locale.md) sont inchangées.

## Contrôles de référence

- Les deux marques occupaient 340 pixels sur la planche. La robe verte reste identique pixel par pixel pour chaque coiffure. Les rendus comparent les mêmes poses et le même cadrage.
- L’écart absolu moyen des canaux RVB sur dix zones de peau par rapport à la robe verte passe de 18,97 à 1,40 sur 255 pour la parure. Il atteint 1,22 sur les six zones visibles retenues en robe gothique. Les mesures comparent des points homologues du cou aux extrémités, en excluant les tissus.
- Le contrôle du profil VTube Studio installé couvre 39 fichiers, 121 maillages, 53 paramètres, 12 poses de contrôle et 36 images de bascule. Le catalogue de la livraison vérifie 119 fichiers.
- Avant diffusion, contrôler l’offre précédente, les changements de tenue et de coiffure, le retour sur perte du PC, la signature et la mise à jour en place. Conserver les preuves d’installation et de distribution dans l’espace de travail privé. La recette complète des animations et l’essai sur un autre humanoïde restent reportés.
