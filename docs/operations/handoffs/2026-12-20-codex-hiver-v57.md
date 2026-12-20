# Jade 2.4.0 · Gilet sauge et flanelle

## Échanges accessibles

Synthèse partielle du 20 décembre 2026. Horaires de mesure, compteurs, images de travail et configuration du poste restent privés. Les rôles identifient les décisions et les actions, sans reconstituer les messages absents.

- **Utilisateur** · Choisit la proposition de tenue pour l’hiver. Retirer les motifs entourés au col et sur les chaussons. Repartir des proportions de la silhouette Local, garder les ajustements approuvés et isoler la mesure de fabrication de l’intégration.
- **Assistant** · Conserve la marguerite de la poche, les deux boutons grenat, les torsades, la flanelle à carreaux et le cordon rouge. Relève les attaches sur le poste, ajuste le patron deux fois et présente deux vues du modèle exporté. Arrête la mesure avant l’intégration.
- **Assistant** · Ajoute le choix dans la même application. Garde la robe verte par défaut et la sélection locale en dernière position quand le poste associé et la matière sont disponibles.

## Modèle

Le profil `working_v005/tenues/patron.json` dans les ressources r21 associe la fiche `hiver.json` à la feuille `Jade_Hiver_source.png`. Le PSD éditable `Jade_Hiver.psd` et le projet `Jade_r21_v57_tenues.cmo3` sont voisins. Utiliser [l’atelier du Lab](https://github.com/goldaj/vtube-physics-lab/tree/da9b021cf5f96d3d06081185352b49699caf04e5/tools/wardrobe). Conserver le nom et les chemins relatifs des sources.

La quatrième position publique `winter` vaut 3 dans `ParamJadeOutfit`. Elle affiche les bras et le raccord du cou de la v56 avec douze pièces supplémentaires. Le pantalon suit les jambes. Les deux manches et leurs revers suivent les bras. Les pans du gilet et le nœud utilisent la sortie de physique `ParamJadeSkirtSway` avec des zones et amplitudes distinctes. Les poignets gardent 29 à 36 pixels de marge extérieure dans les échantillons de pose. La v57 conserve les 53 paramètres, 21 mouvements et 15 groupes de physique du modèle mobile.

La composition de la cinquième texture a changé. Avant de réactiver une variante externe sur ce modèle, la recaler sur la nouvelle carte de pièces et vérifier la concordance du MOC3. Le catalogue et les paquets Android et VTube Studio ne contiennent aucune matière privée. La liste publique est ordonnée à l’affichage uniquement. Les index existants et la valeur initiale restent stables.

## Contrôle et diffusion

L’[outil hors ligne](../../../tools/jade_r21_outfit_qa.py) suit le nombre de tenues du patron et tient compte des membres d’origine remplacés. Sur le moteur Web de Jade, les deux coiffures, l’ordre des choix et les 44 maillages concernés ont été contrôlés. Le choix du gilet reste actif après une rafale de 32 sélections et un rechargement.

Le contrôle du modèle exporté couvre les quatre états et les deux coiffures, deux poses d’appui et les transitions discrètes. Les deux courses du tissu ont été mesurées sur le MOC3. Le paquet VTube Studio contient 21 mouvements, 9 expressions et 29 raccourcis. Le profil de travail local est distinct du paquet distribué.

Le sélecteur Web, les commandes PC, les sources et les listes générées ont été vérifiés. Le paquet Android signé conserve son identité et passe au code 14. Après publication de `develop`, proposer la mise à jour privée dans Jade. L’installation sur le téléphone, la recette exhaustive des mouvements et l’essai sur un autre humanoïde restent hors de ce contrôle.
