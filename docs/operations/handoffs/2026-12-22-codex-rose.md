# Rose poudré et barrettes indépendantes · 22 décembre 2026

**Mise à jour du 22 décembre** — Le [correctif v60](2026-12-22-codex-socquettes.md) remplace la base de travail et le patron actuel produit 16 calques. Pour reproduire cette v59 historique, retrouver le patron, le PSD et le manifeste de `6209332`. Pour une autre tenue, partir du CMO3 v60 et du manifeste actif.

**Reprise rapide.** Utiliser les branches `develop` de Jade et de [VTube Physics Lab](https://github.com/goldaj/vtube-physics-lab/tree/ad4316090a8fc4e0be1b66d7d1b98dc8ab3e8d17). Jade fournit le personnage, les dessins, les patrons, les lecteurs et les contrôles métier. Le Lab fournit le [skill live2d-outfit](https://github.com/goldaj/vtube-physics-lab/blob/ad4316090a8fc4e0be1b66d7d1b98dc8ab3e8d17/skills/live2d-outfit/SKILL.md), le montage, la vérification des maillages et l’emballage VTS. Au prochain lot, partir du modèle **v59**. Pour reproduire exactement Rose poudré, conserver sa recette **v58 → v59**.

## Échanges accessibles

- **Propriétaire.** Après trois propositions détente, retient la première, rose. Demande à pouvoir porter les pièces séparément, à dissocier la décoration du carré, à garder les deux autres propositions en réserve et à mesurer la fabrication avec rig et animation. Demande d’investir dans les outils et le skill du Lab pour économiser les jetons.
- **Propriétaire.** « Et documente bien tout à la fin pour que le prochain agent s'en sorte »
- **Assistant.** A repris le dessin rose sur les épaules et le bassin existants, séparé les deux barrettes, relié le rig à la physique et intégré les sélections à l’application. Les vues dessinées des deux autres propositions restent dans le studio. Aucune décision de production pour elles.

Ces extraits et synthèses couvrent le lot observable du 22 décembre. Les heures de fabrication viennent du chronomètre. L’historique individuel antérieur, les images de travail du studio, la configuration, les matières privées et les échanges internes sont exclus.

## Ce qui se porte

| Choix dans le dressing | Mise en œuvre | Comportement |
| --- | --- | --- |
| Tenue → Ensembles → Rose poudré | `rose`, indice 4 de `ParamJadeOutfit` | Présélection des pièces avec ballerines et barrette rose en automatique. Les choix explicites de barrette restent prioritaires. |
| Hauts et Bas | Caraco ivoire et jupe brodée | Chaque pièce se marie avec les autres hauts ou bas. |
| Détails | Cache-cœur, nœud de taille et socquettes | Le cache-cœur remplace le gilet. Le nœud remplace la ceinture. La ceinture textile, le nœud et ses deux pans se portent ensemble. Les socquettes se choisissent indépendamment des chaussures. |
| Chaussures | Ballerines roses | Garder le suivi de chaque pied lors du changement de pose. |
| Coupe | `ParamJadeHairStyle`, 0 longs ou 1 carré | Le carré est aussi disponible sans fleur. |
| Barrettes | `ParamJadeHairAccessory`, 0 aucune, 1 sauge, 2 rose | `none`, `daisy` ou `rose` restent fixés à travers tous les changements de coupe ou de tenue. Le quatrième choix `auto` suit l’ensemble, sans quatrième valeur Cubism. |

À la première lecture d’un ancien choix de carré sans préférence de décoration, conserver la fleur sauge. Les autres anciens choix démarrent en automatique. Sur le fil de commande, l’ancienne clé de six champs reste acceptée. Une clé étendue stocke la décoration en septième position. Vérifier la réouverture de la pièce et le changement de coupe après avoir choisi explicitement « Sans barrette ».

## Fichiers utiles et ordre de fabrication

1. Lire les consignes du projet, le [guide du modèle](../../../jade-modeling/MODEL_GUIDE.md) et les tutoriels de [découpe PSD](https://docs.live2d.com/en/cubism-editor-tutorials/psd/), de [déformation](https://docs.live2d.com/en/cubism-editor-tutorials/deformer/) et de [physique](https://docs.live2d.com/en/cubism-editor-manual/physical-operation-setting/). Pour Jade, prolonger les bords sous les coutures, fixer les attaches au déformateur du corps et laisser libres les extrémités. Conserver le volume de la robe verte et les vrais bras, mains, jambes et pieds.
2. Sous [working_v005](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005), trouver `Jade_r21_v58_tenues.cmo3`, `Jade_r21_v59_rose.cmo3` et `Jade_Rose.psd`. Le dossier `tenues` contient [la recette](../../../jade-modeling/assets/live2d/r21_professional_art/working_v005/tenues/rose.json), `rose-brief.json` et `Jade_Rose_source.png`. Conserver les liens relatifs aux PSD et récupérer les objets Git LFS avant de construire.
3. Les 14 panneaux `JAD_R21_ROSE_` comprennent `CARACO`, `JUPE`, `CACHECOEUR`, `MANCHE_L/R`, `CEINTURE`, `NOEUD`, `LIEN_L/R`, `SOCQUETTE_L/R`, `BALLERINE_L/R` et `BARRETTE`. Les manches suivent les bras. La jupe reprend `ParamJadeGreenHem`, la maille `ParamJadeKnitHem` et les deux pans `ParamJadeTieL` et `ParamJadeTieR`. La barrette rose hérite de l’attache de `JAD_R21_BOB_BOW`. Garder les 21 mouvements, les 13 expressions et la physique du modèle courant.
4. Le Lab interpole les lignes `rails` selon la hauteur source. Chaque ligne règle le centre du dessin, la hauteur, le centre cible et l’échelle. Le bloc `rig.extend` étend les formes du sélecteur d’ensemble. En v59 il détache aussi `JAD_R21_BOB_BOW` de la coupe. **Pour le lot suivant**, prendre la v59 comme donneur et retirer ce détachement déjà effectué. Réutiliser l’axe d’accessoires existant. Une barrette supplémentaire demandera d’étendre cet axe, ses tables et les choix des lecteurs. Vérifier le nombre de clés et la découpe des axes de visibilité avant de monter une variante.

### Reproduire sans écraser les sources

Dans PowerShell depuis la racine Jade avec le Lab voisin, l’environnement de fabrication du Lab et le Core configurés, suivre [la notice d’installation et d’export](https://github.com/goldaj/vtube-physics-lab/blob/ad4316090a8fc4e0be1b66d7d1b98dc8ab3e8d17/skills/live2d-outfit/references/atelier.md). Les répertoires de sortie et rapports doivent être neufs.

```powershell
$lab = (Resolve-Path ../vtube-physics-lab).Path
$outil = Join-Path $lab 'skills/live2d-outfit/scripts/outfit.py'
$art = 'jade-modeling/assets/live2d/r21_professional_art'
$ten = "$art/working_v005/tenues"
$profil = @('--profile', "$ten/rose.json", '--adapter', 'jade-modeling/tools')
$lot = Join-Path 'D:/Codex/tmp' ('rose-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $lot | Out-Null
python -B $outil @profil inspect
python -B $outil @profil plan
python -B $outil @profil pieces rose
python -B $outil @profil build "$lot/montage"
python -B $outil @profil --report "$lot/controle.json" verify "$lot/montage"
```

Réutiliser la session Cubism PRO 5.3.05 ouverte. Charger la copie montée. Exporter le modèle pour le SDK **5.0** dans un dossier brut vide. Garder 3 840 pixels par unité, l’origine centrée, l’échelle 1/1, les informations d’affichage, la prévention des fuites et les pièces de toutes les tenues. Le fichier du lot portait le nom `Jade.model3.json`. Fermer uniquement l’onglet de travail une fois l’export contrôlé.

```powershell
$brut = "$lot/export/Jade.model3.json"
$livraison = "$lot/mobile/Jade_r21_mobile.model3.json"
python -B $outil @profil verify "$lot/montage" --manifest $brut --raw
python -B $outil @profil runtime $brut "$lot/mobile" --tag tenues-v59
python -B $outil @profil verify "$lot/montage" --manifest $livraison
python -B $outil @profil render "$lot/rose.png" --manifest $livraison --state rose --param ParamJadeHairStyle=1 --param ParamJadeHairAccessory=2 --scale 0.32 --crop 920 0 2920 4900
python -B $outil @profil vts "$lot/vts" --manifest $livraison --zip "$lot/Jade_r21_v59.zip"
python -B $outil @profil check-vts "$lot/vts"
```

Le CMO3 reconstruit sur le poste donne `0e0d3e8f1aa8207e6c04ada04844aa2ad6ed1c62519b6e3b18302ab706f3675a`. Le MOC livré donne `39eeab3fb7d544fb44b2741b647ea70339351bc548ab1ead400339f52cc9be49`. Contrôler le contenu de l’export avant de mettre à jour le manifeste. La page 3 diffère entre mobile et VTS. Conserver la variante mobile pour l’application et la page native pour le paquet VTS. Les pages mobiles 0 à 4 de la v58 restent identiques. La v59 ajoute seulement la page 5 avec ses matières. Le manifeste v58 est archivé dans `Jade_r21_mobile.v58.json`.

## App, voix et catalogue

- La source de la liste des ensembles est `tenues/rose.json`. Lancer `python tools/jade_r21_outfits.py --write` après un changement, puis `python tools/jade_r21_outfits.py`. Garder stables les indices historiques 0 à 3. Actualiser les entrées autorisées de `mobile_gateway.py` avec la taille et l’empreinte des fichiers effectivement livrés, puis l’inventaire des sources et `python jade-modeling/verify_assets.py`.
- Android utilise `Garments` et `Dressing` pour les choix et `JadeSession` pour la clé de composition. `NativeScene`, `Avatar` et `JadeDressView` appliquent les indices et les masques. Le Web utilise `preferences.js`, `dressing.js`, `app.js` et `avatar.js`. Les icônes partagées sont dans `mobile_web/dressing.svg`. Un changement de barrette ne doit ni recréer le modèle ni réinitialiser une expression ou une pose.
- Le serveur interprète `wardrobe_set` dans `wardrobe.py`. `runtime_actions.py` et `live_bridge.py` exposent les pièces et `wardrobe_views.py` compose les images transmises à Jade. Tester par exemple `{"outfit":"rose","decoration":"daisy","remove":["wrap"]}` sur la cible `look`. Contrôler le retour du vrai lecteur. Une suggestion à Jade n’habille personne.
- Le profil **Local** conserve son dessin privé et ses coordonnées sur la page 4. La copie de travail du lecteur se place après les six pages publiques, à l’indice 6. Après un changement de MOC, mettre en cohérence le dossier de référence privé avant de renouveler son inscription. Vérifier la page, les UV et la signature du modèle. En cas d’incompatibilité, corriger la référence et garder Local indisponible jusque-là. Ne jamais copier le dessin privé dans le dépôt.
- Recalculer le catalogue si les pièces, les masques, la signature des ressources ou les passes changent. Les barrettes sont composées en dernier. Les 51 840 combinaisons de base avec Local ou 36 000 sans Local partagent les passes de décoration. Les quatre choix de décoration ne nécessitent donc pas de dupliquer le catalogue. Le profil actif de ce lot a déjà été mis à jour.

Avec le Python de Jade et les valeurs locales du gestionnaire, utiliser les commandes ci-dessous. La première commande contrôle uniquement l’inscription. `--register $sourceLocale --replace` sert au renouvellement sur une source déjà vérifiée. Conserver les sorties de recette hors de Git.

```powershell
python -B -m src.jade_runtime.mobile_local_outfit --private-dir $profilPrive
python -B tools/jade_r21_lookbook.py --private-dir $profilPrive --sdk-dir $sdkWeb --chromium $chromium
python -B tools/jade_r21_outfit_qa.py --sdk-dir $sdkWeb --chromium $chromium --output "$lot/web" --local-profile $profilPrive
python -B tools/jade_r21_outfits.py
python -B jade-modeling/verify_assets.py
python -B scripts/check_docs.py
```

## Preuves et limites

| Contrôle | Constat du lot |
| --- | --- |
| Lab | 28 tests Python et 15 tests Node réussis. Reconstruction identique du CMO3. 60,354 s pour le montage mesuré et 0,532 s sur reprise en cache. |
| Core | 155 maillages et 62 paramètres. 5 ensembles × 2 coupes × 3 barrettes × 3 poses. Sur les 72 essais des combinaisons historiques, les positions et les UV contrôlés coïncident. |
| Dynamique | Entre les deux extrêmes testés, déplacement maximal de 134 et 194 px pour les deux pans, 132 px pour la jupe et 20 px pour le cache-cœur dans le canevas natif. Ces mesures portent sur les paramètres du rig. |
| Lecteur Web mobile | 740 compositions, rafale de 40 changements et 61 maillages exclusifs vérifiés. Écart maximal d’opacité nul. Les deux coupes, le retrait de barrette, la restauration et Local ont été exercés. |
| Catalogue du poste | 122 passes, 22 échantillons comparés au rendu direct. Lecture de la tenue active et des six ensembles par le service d’images. |
| Android | Compilation et tests Java du dressing. La signature et l’offre privée se contrôlent après le push. Le propriétaire garde la validation sur téléphone. |

**Durée avec rig et mouvements.** 19 min 51 s entre 09 h 41 min 02 s et 10 h 00 min 53 s UTC, jusqu’au premier rendu natif vérifié. Le compteur partagé de sept jours a progressé d’un point affiché. Le fil montre 238 675 jetons d’entrée hors cache et 24 720 de sortie, avec 98,43 % des entrées en cache. Les bornes des compteurs diffèrent de quelques secondes du chronomètre. L’intégration aux lecteurs, la documentation et la livraison sont hors de ce relevé. [Protocole et limites de la mesure](https://github.com/goldaj/vtube-physics-lab/blob/ad4316090a8fc4e0be1b66d7d1b98dc8ab3e8d17/docs/auto-clothing/06-MESURES-FABRICATION.md#jade-v59).

## Prochaine vérification

1. Une fois la révision sur `origin/develop`, suivre la [publication privée](../../../android/jade/README.md#publier-une-mise-à-jour-privée) pour **2.8.0, code 27**. Conserver le certificat. Le gestionnaire doit exposer le code cohérent avec le profil de cette version. Distinguer une offre vérifiée d’une installation sur appareil.
2. Sur téléphone, sélectionner Rose poudré, retirer le cache-cœur et choisir un autre bas. Remettre le cache-cœur seul. Tester le nœud, les socquettes et les ballerines séparément. Refaire le test de barrette sur les deux coupes et après relance.
3. Déplacer Jade au doigt et secouer le téléphone. Contrôler séparément l’inertie des deux liens, les poignets, les raccords du vêtement et l’ourlet, puis le repos sans tremblement. Observer les barrettes en trois-quarts dans les deux sens. Aucun ressenti physique ou essai VTube Studio sur l’appareil du propriétaire n’est déduit des tests Core.
4. Si le propriétaire retient la suite, récupérer la planche originale dans le studio, `reports/Jade-Detente-2026-12-22/Planche.md`. **Vanille et caramel** et **Bleu du dimanche** restent en réserve. Le studio conserve aussi la fiche `reports/Jade-Rose-2026-12-22/Fabrication.md` et les preuves locales de ce lot.
