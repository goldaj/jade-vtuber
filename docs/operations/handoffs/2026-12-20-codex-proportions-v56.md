# Jade 2.3.4 · Proportions des bras et des mains v56

## Échanges accessibles

Synthèse partielle du fil du 20 décembre 2026. Horaires individuels non reconstitués. Captures et données de production privées exclues.

- **Utilisateur** · Valide le raccord de dentelle de la v55. Demande une proposition avant/après des bras plus courts et des mains plus petites pour toutes les tenues après clôture du lot manches.
- **Assistant** · Présente sur le modèle v55 une réduction de 6 % de l’épaule au poignet et de 10 % sur les deux axes des mains. Conserve les épaules et les bords de manches.
- **Utilisateur** · « Ok nickel, fait ça, c'est validé de mon côté. »
- **Assistant** · Intègre le réglage commun dans le [Lab et le skill](https://github.com/goldaj/vtube-physics-lab/commit/dcedd09684dbbbdbf505607b0f4b36531813b04d) et dans le patron de Jade.

## Modèle de référence

Le patron de `working_v005/tenues` produit `Jade_r21_v56_tenues.cmo3`. Les panneaux `JAD_R21_BARE_ARM_L` et `JAD_R21_BARE_ARM_R` partagent le même ajustement dans les trois états publics. Le profil de matière privé, recalé sur ce modèle, garde ses fichiers sur le PC. Le haut de chaque bras est fixe jusqu’à Y 1615. La longueur est mesurée sur la verticale au repos entre l’épaule à Y 1260 et le poignet d’origine à Y 2475. La réduction de la main s’effectue autour de ce poignet.

Conserver les paramètres `limbFit` du patron quand on ajoute une tenue. Les PSD et les textures gardent le dessin source. Prendre les mesures d’une manche, d’un bracelet ou d’un gant sur le rendu du rig courant. Une deuxième réduction des dessins fausserait les proportions.

## Vérification ciblée

Les positions de la v56 exportée suivent la proposition validée à moins de 0,001 pixel de canevas près au repos. Les autres pièces visibles restent à leur place. Les deux bandes de dentelle gardent les mêmes marges mesurées que la v55. Le paquet VTube Studio contient 21 mouvements, 8 expressions et 28 raccourcis.

Jade garde le même identifiant Android et passe au code 13. La validation du visuel et le contrôle de l’export ne constituent pas une installation sur le téléphone. La recette complète des animations, le second humanoïde et le choix d’hiver restent en attente.
