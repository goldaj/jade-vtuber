# ART-017 · Tenues manuelles de Jade Live2D

**20 décembre 2026 · Codex · Lot des trois tenues sur `develop`**

Base de travail `develop` à `3c8195e1`. Le propriétaire demande une livraison sur `develop` pour ce dépôt et [VTube Physics Lab](https://github.com/goldaj/vtube-physics-lab/tree/develop). Les changements de production, le dressing conversationnel et les choix spontanés de Jade restent distincts de cette intervention.

## Échanges accessibles

Relevé de la conversation de travail du 20 décembre, dans l’ordre des décisions. Les messages ne portent pas tous une heure individuelle. Les citations sont partielles. Les images de recherche privées, informations de compte, chemins personnels, journaux des outils et les échanges indisponibles restent exclus.

- **Propriétaire** — Demande un atelier réutilisable de création de vêtements dans le Lab, un état de base pour Jade et un choix de tenue dans Config. Transmet la demande de Jade pour une robe noire rétro gothique, col carré, manches courtes bouffantes, ceinture et liseré rouge sang, collants, bottines à lacets, broche et petites boucles argentées.
- **Propriétaire** — Autorise une image intermédiaire en parure. Précise la couleur et le motif d’origine du modèle 3D, l’importance des volumes et du tombé du tissu. Donne deux références de tissu sans demander d’en reproduire les couleurs.
- **Codex** — Prépare le backlog du Lab et vérifie les sources du modèle. Propose la robe verte par défaut et les pieds nus en parure.
- **Propriétaire** — « Ok, tu as mon feu vert. Je valide la robe verte par défaut et les pieds nus en sous-vêtements. » Reporte la vérification des animations et la généralisation sur un autre humanoïde. Priorité aux créations sur Jade.
- **Codex** — Propose successivement quatre études de la parure en pied.
- **Propriétaire** — Demande de supprimer l’impression de double culotte, de revoir le relief et la lumière, puis de corriger les plis et l’effet mouillé. Accepte l’étude 04 « on peut partir sur ce dernier dessin. Il est parfait. »
- **Propriétaire** — Demande de privilégier outils locaux, MCP et lignes de commande, afin de limiter les jetons et les interruptions du bureau.
- **Codex** — Interrompt une tentative d’export témoin lancée dans une instance temporaire à la demande du propriétaire.
- **Propriétaire** — « j'avais déjà ouvert cubism, il ne faut pas l'ouvrir 2 fois ». Utiliser l’instance ouverte pour toutes les opérations de l’éditeur.
- **Codex** — Présente deux essayages de face, sur le modèle de référence. Corrige les raccords du buste et les bretelles. La validation du dessin et l’acceptation d’un export animé sont deux étapes distinctes.
- **Propriétaire** — Confirme la reprise du contrôle, demande de retravailler la robe gothique et précise l’emplacement des boucles. L’encolure lui semble trop géométrique et les bras disproportionnés.
- **Codex** — Reprend les manches et le col. Déplace les boucles près des pointes, puis un peu en retrait.
- **Propriétaire** — Demande de les descendre sur la partie blanche des oreilles. « top » après correction.
- **Codex** — Conserve ce placement et les bras de la parure. Présente les rendus du modèle, la galerie de poses, les résultats du contrôle et le profil VTS isolé.

## Choix de réalisation

La coiffure et la tenue sont deux paramètres indépendants. La robe verte reste l’état zéro. La parure sauge à marguerites et pieds nus est l’état un. La robe noire, grenat et argent est l’état deux. La tenue se choisit sur l’appareil. Les gestes, répliques et changements de fil ne la définissent pas.

Le profil part du modèle complet v50.1 et de ses quatre atlas. Le dessin du visage et les cheveux restent issus de la source du dépôt. Les patrons et les ressources propres à Jade restent dans le projet Jade. Le [backlog de l’atelier](https://github.com/goldaj/vtube-physics-lab/blob/develop/docs/auto-clothing/05-ATELIER-TENUES.md) suit les outils et le skill.

## Livraison r21 v51

La [source Cubism](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_r21_v51_tenues.cmo3) garde les chemins relatifs des documents d’origine et des nouveaux [PSD de parure](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_Parure.psd) et [de robe](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/Jade_Nocturne.psd). Le [patron](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/patron.json), le [brief](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/nocturne.json) et les deux dessins permettent de reconstruire les 22 panneaux à partir du CMO3 v50.1.

| ParamJadeOutfit | Choix | Visibilité |
|---|---|---|
| 0 · `green` | Robe verte | Les six maillages composites d’origine, chaussures comprises |
| 1 · `base` | Sous-vêtements | Dix panneaux avec bretelles, parure à marguerites, jambes et pieds nus |
| 2 · `gothic` | Robe rétro gothique | Douze nouveaux panneaux, le cou et les deux bras communs avec la base |

Au repos, masquer le groupe historique de robe n’aurait pas suffi. Le torse, les chaussures et une partie des bras font corps avec les six maillages initiaux. Ils sont réservés au choix zéro. Les deux autres états reconstruisent le corps visible et réemploient leurs trois éléments communs. Les deux boucles en forme de goutte suivent les donneurs des oreilles. L’encolure adoucit les angles du carré. Le liseré guide la découpe de l’ourlet et les collants passent derrière. Le contrôle de position a révélé un décalage d’environ six pixels sur les bretelles. La transformation oblique est désormais intégrée au matériau et au maillage.

## Application et VTube Studio

- [Manifeste mobile et PC](../../../jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json) · MOC3 `8cc6af75cefa`, cinq textures dont une nouvelle page 2 048², 121 ArtMeshes et 53 paramètres. Les quatre premières textures mobiles, les trois expressions, le repos, les vingt gestes et le fichier de physique à quinze groupes sont conservés. [Référence v50.1](../../../jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.v50-1.json) et modèle historique VTS v45.1 préservés.
- **Config → Tenue** sur le Web et Android natif. Préférence propre à l’appareil, indépendante de la coiffure et sans choix autonome par Jade. Une préférence inconnue revient au vert. Un ancien MOC sans le paramètre, la 3D et le modèle classique ne proposent pas la sélection. Le lecteur PC isolé accepte aussi `--outfit green|base|gothic` et la commande locale `outfit`.
- **VTube Studio** · Le profil distinct `Jade_r21_v51` est reconstruit avec l’[atelier](https://github.com/goldaj/vtube-physics-lab/tree/952fe077374b3acaf52339afbceb1cf8a0e29a1e/tools/wardrobe). Sur le poste du propriétaire, le modèle est installé à côté du v45 avec un identifiant distinct. Les cinq expressions de tenue et coiffure sont de type `Overwrite` avec fondu nul, sans touches globales assignées. L’entrée la plus récente commande le paramètre. Désactiver une expression peut révéler la précédente. Le VTS utilise les couleurs natives de la quatrième page. Le Web garde ses demi-teintes intégrées. Aucun profil personnel n’est intégré à ce dépôt.

## Reproduction du lot

Depuis un clone matérialisé par Git LFS, installer les [outils du Lab](https://github.com/goldaj/vtube-physics-lab/blob/develop/tools/wardrobe/README.md) et désigner [l’adaptateur du projet](../../../jade-modeling/tools/wardrobe_adapter.py). Choisir un répertoire neuf pour chaque résultat. Les variables de sortie sont des chemins de travail hors du dépôt.

```powershell
$outil = Join-Path $lab 'skills/live2d-outfit/scripts/outfit.py'
python -B $outil inspect
python -B $outil plan
python -B $outil build $lot
python -B $outil verify $lot
python -B $outil render $rendu --state gothic --pose appui-gauche
python -B $outil vts $nouveauDossier --zip $archive
python -B $outil check-vts $nouveauDossier
python tools/jade_r21_outfits.py
```

Le répertoire VTS de cette version se nomme `Jade_r21_v51`. La reconstruction produit un CMO3 identique à l’octet près, SHA-256 `6823bee715b98021ec5cd536a6ddc7d2e5475c7d30d3105a3c7888f7d032e7f9`. L’ouverture et l’export s’effectuent dans l’unique session Cubism PRO 5.3.05, sur une copie de travail, SDK 5.0, échelle 1/1, centre 0,5 et 0,5, 3 840 pixels par unité. Pour un nouvel export, valider le brut avec `verify --raw`, puis appeler `runtime EXPORT_BRUT DOSSIER_NEUF --tag tenues-v51` et relire le manifeste assemblé. La reconstruction du manifeste mobile de ce lot a rendu les mêmes octets. Les tutoriels utilisés couvrent [l’import PSD](https://docs.live2d.com/en/cubism-editor-tutorials/psd/), [la réimportation](https://docs.live2d.com/en/cubism-editor-manual/psd-re-import/), [les déformateurs](https://docs.live2d.com/en/cubism-editor-tutorials/deformer/) et [l’export](https://docs.live2d.com/en/cubism-editor-manual/export-moc3-motion3-files/).

Pour ajouter un vêtement, conserver les trois ID et étendre le patron. Après intégration du patron et de son export, lancer `python tools/jade_r21_outfits.py --write`, contrôler le diff des catalogues, mettre à jour l’inventaire public des seuls binaires approuvés et relire les sommes. Les couleurs et coordonnées propres à Jade restent dans son dépôt. Pour revenir à la référence, sélectionner la robe verte en fonctionnement ou restaurer comme ensemble l’ancien manifeste et son inventaire public de binaires via Git. Le fichier de référence seul sert à la comparaison.

## Vérification distincte

- Deux PSD, 22 panneaux, 11 coutures, 4 408 sommets ajoutés. Écarts maximum mesurés après export de 0,00082 pixel sur les positions et 0,00012 pixel pour les UV. Au repos, ordre de dessin initial conservé. Six combinaisons de tenue et de coiffure, 36 lectures des transitions dirigées et douze poses en appui sans retournement de triangle sur les panneaux visibles. Les poses sont fixes.
- Test hors ligne du vrai rendu Web via [l’outil de recette](../../../tools/jade_r21_outfit_qa.py) avec `--sdk-dir`, `--chromium` et `--output`. Configuration de 393 × 873 pixels, 28 maillages surveillés, six passages dirigés par coiffure, rafale de 24 choix, restauration après rechargement. Une seule toile et erreur d’opacité maximale de 1,2 × 10⁻⁷. Aucun serveur de production, compte ni microphone.
- Lecteur PC masqué lancé sur chacun des trois choix avec vérification de la valeur. Dix scripts JavaScript ciblés réussis. 81 tests Python et 147 sous-tests réussis. Compilation Android 2.0.1 code 4 sans signature, contrôle du paquet et test du catalogue Java réussis. Ce lot est indépendant de la [PR Android #80](https://github.com/goldaj/jade-vtuber/pull/80).
- Deux paquets VTS générés à l’identique et vérification de l’installation distincte via le Core local. Ni session VTS interactive, ni téléphone physique, ni test artistique des animations. La vérification des animations et l’essai sur un autre humanoïde sont reportés à la demande du propriétaire. La carte ART-017 reste ouverte pour les prochains vêtements et les autres éléments de son périmètre.
