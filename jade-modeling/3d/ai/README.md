# Essai local image → volume avec TripoSR

Le maillage coloré estimé à partir d'une vue de Jade sert à examiner les volumes plausibles de profil et de dos. Les parties cachées sont des hypothèses à comparer avec les références dessinées et la source Blender de l'atelier. Les inférences sont exportées dans un dossier de travail sur D:. Deux résultats sont conservés comme études brutes de volume dans l’atelier. Aucun appel réseau pendant l'inférence. [Code TripoSR MIT](https://github.com/VAST-AI-Research/TripoSR/tree/107cefdc244c39106fa830359024f6a2f1c78871) · [Poids MIT de Stability AI](https://huggingface.co/stabilityai/TripoSR/tree/5b521936b01fbe1890f6f9baed0254ab6351c04a)

## Rejouer sous Windows

Depuis la racine du dépôt. Remplacer le chemin de l'image par un rendu PNG RGBA détouré de Jade. Le script centre le contour sur fond gris, conserve son aspect et le cadre à 85 %. Le GPU calcule la scène et la densité. scikit-image extrait la surface sur CPU, sans compilation de torchmcubes. L'export GLB reprend l'orientation de l'aperçu interactif officiel.

```powershell
$env:PIP_CACHE_DIR = 'D:\Codex\caches\pip-jade-triposr'
$env:TEMP = 'D:\Codex\tmp'
$env:TMP = $env:TEMP
$revision = '107cefdc244c39106fa830359024f6a2f1c78871'
$source = "D:/Codex/tools/TripoSR-$revision"
$zip = 'D:/Codex/tmp/Jade-TripoSR-src.zip'
curl.exe -fL "https://codeload.github.com/VAST-AI-Research/TripoSR/zip/$revision" -o $zip
Expand-Archive -LiteralPath $zip -DestinationPath 'D:/Codex/tools'
$weights = New-Item -ItemType Directory -Force 'D:/Codex/caches/jade-triposr/weights'
$weightsRevision = '5b521936b01fbe1890f6f9baed0254ab6351c04a'
foreach ($name in @('config.yaml', 'model.ckpt')) {
  curl.exe -fL "https://huggingface.co/stabilityai/TripoSR/resolve/$weightsRevision/$name" -o "$weights/$name"
}
$dinoRevision = 'f205d5d8e640a89a2b8ef0369670dfc37cc07fc2'
curl.exe -fL "https://huggingface.co/facebook/dino-vitb16/resolve/$dinoRevision/config.json" -o "$weights/dino-config.json"
py -3.11 -m venv D:/Codex/tools/Jade-TripoSR-env
$python = 'D:/Codex/tools/Jade-TripoSR-env/Scripts/python.exe'
& $python -m pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cu118
& $python -m pip install -r jade-modeling/3d/ai/requirements-triposr.txt
$inputPng = 'D:/Codex/tmp/jade-ar-qa-20261211/jade-source-rgba.png'
$output = 'D:/Codex/tmp/jade-triposr-candidat'
& $python -u jade-modeling/3d/ai/triposr_rgba.py $inputPng $output --source $source --weights $weights --resolution 128
```

Pour une machine sans CUDA, installer les mêmes versions de PyTorch depuis l'index `https://download.pytorch.org/whl/cpu` et ajouter `--device cpu` à la commande. Le dossier de sortie contient `input.png` et `jade-triposr.glb`.

## Résultats sur GTX 1070

Le temps commence après le chargement du modèle. La mémoire indique le pic d’allocations PyTorch sur le GPU. Les quatre essais utilisent le même checkpoint TripoSR, dont le SHA-256 est `429e2c6b22a0923967459de24d67f05962b235f79cde6b032aa7ed2ffcd970ee`, et PyTorch 2.5.1 + CUDA 11.8. Seuls le cadrage d’entrée et la résolution de la grille varient.

| Entrée et extraction | Sommets | Triangles | Inférence puis total avec extraction/export | Pic CUDA |
| --- | ---: | ---: | ---: | ---: |
| MOC mobile RGBA en pied, 128³ | 5 381 | 10 786 | 6,5 s puis 7,4 s | 1 866,5 Mio |
| Même image en pied, 256³ | 23 377 | 46 778 | 2,8 s puis 7,5 s | 2 378,5 Mio |
| Même image, buste détouré, 256³ | 86 236 | 172 480 | 2,8 s puis 8,4 s | 2 378,5 Mio |
| Buste droit du dessin trois-quarts approuvé, 256³ | 70 691 | 141 352 | 2,9 s puis 6,9 s | 2 378,5 Mio |

Le CPU a aussi produit le plein pied 128³ en 31,0 s dont 25,1 s d’inférence. Le plein pied CUDA 256 et les deux bustes CUDA 256 ont été réimportés dans Three.js r187 et passés dans Khronos avec zéro erreur et zéro avertissement. L’export 128 brut a été importé dans Blender comme un objet éditable avec un attribut couleur. Pour la comparaison, les exports affichés utilisent des normales et des couleurs de sommets en espace linéaire. Sur les vues en albédo sans éclairage, l’entrée est appliquée côté −Z. Pour comparer le dernier buste, la caméra compense d’environ 20° le tournant de la tête dans le dessin. Les dimensions sont celles du champ d’inférence, avant mise à l’échelle.

Le plein pied 256 dégage une silhouette de jupe et de cheveux plus lisible que le 128, dont les bords ressortent en marches. De profil, le genou se plie beaucoup plus que sur le dessin et la chevelure perd sa succession de mèches séparées au dos. Les motifs de la tenue y deviennent approximatifs et le visage manque de résolution. Garder le plein pied 256 pour ébaucher les masses latérales et l’encombrement. Le buste frontal montre beaucoup mieux les yeux, la frange et les pointes derrière les épaules. Le profil de ce buste cache presque le nez et la joue derrière un volume capillaire épais. Le dos donne une masse cohérente à reprendre mèche par mèche avec la planche dessinée. [Référence dessinée profil et dos](../art/jade-profil-dos.png)

La vue trois-quarts détache mieux la joue et le nez de la masse de cheveux, surtout du côté déjà découvert sur le dessin. Le dos garde la forme générale, mais les mèches sont aplaties en une nappe et l’épaule coupée fabrique de petits prolongements au bord du buste. Retenir ce buste pour la sculpture du volume de tête et comparer les mèches aux dessins. Les deux études sont des maillages colorés sans armature. [Planche de comparaison](etudes/comparaison-triposr.png) · [Plein pied frontal 256](etudes/jade-plein-pied-256.glb) · [Buste trois-quarts 256](etudes/jade-buste-trois-quarts-256.glb)

Le buste frontal a été cadré en conservant le rectangle (380, 0)–(965, 625) du PNG natif de 1 344 × 1 750 px. Le dernier essai prend la moitié droite de la planche et détoure le beige connecté aux bords en préservant la fleur crème contre la découpe du vêtement. [Planche trois-quarts approuvée](../../reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png)

```powershell
$troisQuarts = 'D:/Codex/tmp/Jade-trois-quarts-rgba.png'
& $python jade-modeling/3d/ai/prepare_threequarter.py jade-modeling/reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png $troisQuarts
& $python -u jade-modeling/3d/ai/triposr_rgba.py $troisQuarts "$output/buste-trois-quarts" --source $source --weights $weights --resolution 256
```

### Installation locale utilisée

Le Python se trouve dans `D:/Codex/tools/Jade-TripoSR-env`. Les paquets de l’essai sont dans `D:/Codex/tools/Jade-TripoSR-deps` et le wheel CUDA installé dans `D:/Codex/tools/Jade-TripoSR-cuda-torch`. L’exécution emploie `PYTHONPATH=D:/Codex/tools/Jade-TripoSR-deps;D:/Codex/tools/Jade-TripoSR-cuda-torch`. Le code officiel épinglé est dans `D:/Codex/tools/TripoSR-107cefdc244c39106fa830359024f6a2f1c78871` et le cache des poids dans `D:/Codex/caches/jade-triposr/weights`.

Les deux wheels PyTorch téléchargés restent dans `D:/Codex/caches/jade-triposr/torch` pour reconstruction locale. Les doublons et fichiers provisoires identifiés occupent environ 1 350 Mio sur D:. Ils comprennent `tools/Jade-TripoSR` (63 Mio), `tools/Jade-TripoSR-cpu` (23 Mio), `tools/Jade-TripoSR-cpu-torch` (1 234 Mio), `caches/jade-triposr/wheels` (vide), `tmp/Jade-TripoSR-src.zip` (30 Mio) et `tmp/jade-triposr-candidat/comparaison.png` (0,23 Mio). La commande PowerShell de suppression des chemins vérifiés avec `Remove-Item -LiteralPath` et `-Recurse` pour les seuls dossiers a été rejetée par le contrôle automatique (`blocked by policy`).
