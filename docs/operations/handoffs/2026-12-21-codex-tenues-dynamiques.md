# Jade r21 v58 · les tenues en mouvement

## Échanges accessibles

Résumé du fil Jade du 21 décembre 2026. Horaires individuels inconnus. Les médias, profils privés et journaux bruts restent hors du dépôt.

- Utilisateur — adopter le gilet dynamique sous Cozy, supprimer le choix séparé, adapter toutes les tenues et livrer sur develop dans les deux dépôts avec des contrôles ciblés.
- Utilisateur — prendre directement le modèle dynamique présent dans l’application.
- Assistant — reprise du pilote livré en 2.4.4. Le choix de test actif devient Cozy hiver. Un réglage de mouvement déjà choisi sur le téléphone est conservé. Le premier lancement utilise toujours la robe verte et le profil de brins séparés pour Cozy.

## Modèle commun

Sous `jade-modeling/assets/live2d/r21_professional_art/working_v005`, la source courante est `Jade_r21_v58_tenues.cmo3`. La maille et les deux brins gardent leur découpe du pilote. La page 04 est celle du pilote, les pages 00 à 03 sont inchangées. Le même sélecteur conserve les quatre états et la tenue locale utilise la géométrie ajustée avec sa propre texture. Ne jamais publier cette texture.

| Pièce | Mouvement ajouté ou repris |
|---|---|
| Cozy hiver | Bas de la maille et deux brins du ruban |
| Robe verte | Balancement de l’ourlet, taille fixe |
| Tenue sombre | Jupon plus amorti et deux boucles d’oreilles articulées à leur point d’attache |
| Sous-vêtements et Local | Déplacement limité des deux bordures ajustées |

Le [module du Lab](https://github.com/goldaj/vtube-physics-lab/blob/74f231c27e757f50a6a002738e6873b38c281fa7/tools/wardrobe/secondary.py) étend chaque grille de poses. Jade porte les noms, les zones et les réglages dans `tenues/inertie.json`. Le patron de base précède la découpe du gilet. Pour reproduire la source, utiliser depuis la racine de Jade un environnement d’atelier avec NumPy et Pillow et un dossier de sortie neuf.

```text
python jade-modeling/tools/tenues_dynamiques.py <dépôt-du-Lab> <dossier-de-sortie>
```

Exporter le CMO dans Cubism pour le SDK 5.0. Associer au MOC le fichier de physique généré par le script. Conserver la disposition des pages. Pour Local, régénérer le plan des pièces depuis la découpe du pilote, recalculer la page avec le dessin privé et enregistrer le paquet compatible avec le MOC actif.

## Exécution et vérification

Le manifeste mobile référence un modèle et 23 groupes de physique. Lors de la construction Android, `garment_physics.py` sépare les 15 groupes existants des 8 sorties de tenue pour conserver la cadence de 60 Hz du textile. Un seul profil de tissu est chargé. Les anciens profils A1 et A2 se limitent à leurs réglages. Le sélecteur et le rejeu de comparaison ont été retirés. Les gestes de la 2.4.4 restent actifs.

Contrôle Core sur le MOC exporté, quatre états, deux coiffures et deux extrêmes. Aucun déplacement supplémentaire au repos et aucune inversion de triangle relevée. Les trois pièces de Cozy retrouvent les extrêmes de l’essai. Compilation Android, tests de migration, de contenu et de sélection. Le contrôle WebGL attend la mise à jour Cubism avant de lire les opacités. Le ressenti au doigt et au capteur sur téléphone physique reste à confirmer.
