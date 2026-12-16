# Jade 3D · Finition de la robe et contrôle d’intégration

Le 16 décembre 2026, Codex a poursuivi la [reprise artistique](2026-12-16-codex-jade-portrait-ar.md) depuis `cdb761a` sur `feat/jade-3d-ar-lite`. Le propriétaire a demandé l’intégration de la [PR 78](https://github.com/goldaj/jade-vtuber/pull/78) dans `develop` avec vérification après fusion. La PR fait foi pour le commit d’intégration et ses contrôles. Le modèle garde le statut de travail provisoire. Les critères visuels et physiques restent ouverts sur la [fiche J3D-03 à J3D-10](../../backlog/JADE_3D_AR_LITE_US.md).

[Modèle Blender](../../../jade-modeling/3d/model/jade.blend) · [GLB animé](../../../jade-modeling/3d/model/jade.glb) · [Ouvrir ou reconstruire l’atelier](../../../jade-modeling/3d/README.md)

## Échanges accessibles

**Propriétaire.** Finaliser les raccords sous la robe et vérifier le salon une fois le modèle intégré. La position et le déplacement tactile restent ceux du salon AR.

**Assistant.** Le premier patron proposé descendait le long des cuisses. L’examen du fichier de départ a aussi révélé un fond plat à l’intérieur de la jupe et deux extrémités de jambes séparées.

**Propriétaire.** Il a écarté le shorty puis la coupe trop haute. Il demande une culotte légère de style manga assortie à Jade, une coupe basse, des courbes et des plis précis. Après la revue du volume, il a retenu la forme du dos et demandé une nouvelle passe sur le panneau avant. Il a rappelé que Jade est adulte et accepté un relief textile adouci.

**Assistant.** Le patron final suit les courbes des hanches, avec un liseré ivoire, une marguerite et une couture continue sur le devant. Le dos a été contrôlé séparément après les retouches de face.

Cette synthèse distingue les rôles et les corrections successives. La date est celle du travail. Les horodatages individuels des messages ne sont pas tous disponibles. Les captures fournies en privé, les sorties brutes, les identifiants et les échanges indisponibles sont exclus. [Index historique](../../history/conversations/INDEX.md)

## Reprendre la sculpture

- La [jupe](../../../jade-modeling/3d/art/skirt.py) revient sous l’ourlet et suit ses plis jusqu’à la ceinture. La doublure et le panneau extérieur bordent une seule enveloppe fermée, creuse à la taille. Il n’y a plus de disque transversal à mi-hauteur.
- Le [patron](../../../jade-modeling/3d/art/briefs.py) suit des sections distinctes devant et derrière. Les [coutures](../../../jade-modeling/3d/art/fabric_seam.py) découpent les panneaux le long des plis. Les deux côtés de chaque arête ajoutée utilisent la même position et les mêmes poids. Le principe des [boucles reliées de Blender](https://docs.blender.org/manual/en/3.3/modeling/meshes/editing/edge/bridge_edge_loops.html) sert pour les changements de densité.
- Dans Blender, sélectionner `lowerBody | paint`, puis le groupe **Culotte** en mode Édition. Les groupes de taille, de bords, de gousset et de marguerite permettent de reprendre le détail. Les deux jambes gardent leurs os et leurs coordonnées de dessin. Les anciens objets de jambe séparés sont réunis dans [la construction des membres](../../../jade-modeling/3d/art/limb_sculpt.py).
- Le gabarit d’export, les clips, la peinture Live2D, le suivi et le moteur de rendu restent inchangés. Le salon utilise la nouvelle empreinte dans [la passerelle](../../../src/jade_runtime/mobile_gateway.py) et [le HTML](../../../src/jade_runtime/mobile_web/salon.html). La bascule de cache concerne le GLB.

## Relecture du fichier produit

| Contrôle | Observation locale |
| --- | --- |
| Source éditable | Trois anneaux connectés de 60, 80 et 80 arêtes. Aucune bordure ouverte ni intersection détectée entre la jupe et l’ensemble des jambes. Distance minimale échantillonnée aux sommets de 2,11 mm. |
| Surface exportée | Les 4 145 points et les 8 072 triangles sélectionnés dans le groupe **Culotte** se retrouvent dans le GLB. Les 1 755 rayons de contrôle rencontrent le tissu dans la zone de raccord depuis cinq directions. |
| Échecs provoqués en mémoire | La suppression d’un triangle sur chaque enveloppe, la transparence, la suppression des couleurs puis le déplacement d’une jambe de 1 mm font échouer les cinq essais correspondants. |
| Comparaison WebGL | Sur 36 vues extérieures par rapport à `cdb761a`, 12 sont identiques au pixel près. Les 24 autres diffèrent d’au plus un niveau par canal sur 255. La vue de dos isolée reste identique après la dernière passe sur le devant. |
| Structure | GLB de 18 210 300 octets, 24 maillages, 33 primitives, 238 248 triangles, six images et 21 clips. La reconstruction avec Blender 4.5.17 LTS redonne le même SHA-256. Le validateur Khronos ne relève aucune erreur ni avertissement. |
| Mouvement | Les sept respirations, les vingt gestes, les clignements et la parole passent dans le lecteur commun. Les 310 points d’appui des chaussures restent fixes. La position de la ceinture et les transformations des os du bas du corps sont vérifiées à chaque pose. |
| Salon | Les 12 tests du lecteur, les deux séries AR et les 33 tests de la passerelle passent. Sur 180 étapes autour d’un sol synthétique, l’ancre reste fixe. L’écart de la caméra simulée culmine à 7,7 cm et revient à zéro à la fin du tour. Le replacement tactile fonctionne après verrouillage et reprise. |

Empreinte SHA-256 du GLB `6c26c31ef1156f9d2b06ecff6c68488cbe9dd3772a3bc38e3ba9febe6dc766cb`.

### Vérification depuis la racine du dépôt

Installer les dépendances du [lecteur](../../../jade-modeling/3d/viewer) et récupérer les objets Git LFS. Le contrôle de Blender porte sur les arêtes éditables. Celui de Node charge les primitives décodées par Three.js, recolle les sommets séparés par les matériaux et rejoue les gestes du salon. La vérification des contacts s’effectue hors ligne, sans charge supplémentaire pour le téléphone.

```powershell
$atelier = 'jade-modeling/3d'
$blender = 'D:/Codex/tools/blender/blender-4.5.17-windows-x64/blender.exe'
& $blender --background "$atelier/model/jade.blend" --python-exit-code 1 --python "$atelier/qa/controle-membres.py"
python "$atelier/motion/check_bake.py" "$atelier/model/jade.glb" --complete
node "$atelier/viewer/check-breath.js" "$atelier/model/jade.glb" --drape 1
npm.cmd test --prefix "$atelier/viewer"
node --test tests/mobile_ar_lite_core_test.js tests/mobile_ar_lite_lifecycle_test.js
python -m unittest discover -s tests -p test_jade_mobile_gateway.py
```

Après intégration, vérifier l’identité du fichier reconstruit, du fichier Git LFS et de celui servi par le salon, puis rejouer le [tour du salon](../../../tests/mobile_ar_lite_browser.cjs) sur `develop`. Sur le Redmi Note 13, le suivi réel du sol, la chauffe et la fluidité restent à mesurer. La recette simulée n’établit pas ces trois points.
