# Jade r21 · Dynamique du gilet Cozy hiver

Depuis la 2.4.5, l’application propose ce gilet sous **Cozy hiver**. Voir [la passation v58](../../../docs/operations/handoffs/2026-12-21-codex-tenues-dynamiques.md). Les instructions du comparatif ci-dessous concernent les versions antérieures.

**Accès depuis develop.** L’étude initiale a rejoint Jade pour Android 2.4.3 dans un [choix distinct](../../../android/jade/README.md#essayer-le-gilet-en-mouvement). Le dossier conserve les fichiers mesurés. [Passation de l’intégration](../../../docs/operations/handoffs/2026-12-21-codex-test-dynamique.md).

**Étude du 21 décembre 2026 · ART-017 · branche `codex/jade-hiver-dynamique`.** Le témoin est le modèle mobile v57. Ouvrir le [dossier du Lab](https://github.com/goldaj/vtube-physics-lab/tree/develop/experiments/hiver-v57) pour le protocole, les résultats et le code. Lire aussi la [passation de la mission](../../../docs/operations/handoffs/2026-12-21-codex-hiver-dynamique.md).

Le sélecteur conserve ses valeurs. La pose d’hiver se lit avec `ParamJadeOutfit = 3`. Le CMO s’ouvre sur la robe verte par défaut. L’essai utilise les vêtements publics et ne requiert aucune matière réservée au poste.

## Ce qui appartient à cette branche

| Emplacement | Rôle |
|---|---|
| [profil.json](profil.json) | Fige le patron, le manifeste mobile, les empreintes des témoins, le tracé des deux pointes, les pivots et la correction du bord de la poche. Les lignes du patron sont dans l’image source. Les pivots sont sur le canevas Cubism. |
| [source](source) | `Jade_Hiver.psd` à 16 pièces et `Jade_Hiver_Etude.cmo3` éditable à 56 paramètres. La copie de montage est celle qui a servi à l’export avant réenregistrement des préférences de l’éditeur. |
| [parametres.json](parametres.json) | Dans l’ordre, mobilité, retard, accélération, rayon et échelle de sortie. Les trois réglages complets de lecture sont dans `runtime`. Le CMO commun ne sélectionne aucun des trois à lui seul. |
| [runtime](runtime) | Un seul MOC3, son CDI, la page textile 04 et les trois fichiers `physics3.json`. Les pages 00 à 03, les mouvements et les expressions sont empruntés au manifeste v57. |
| [empreintes.json](empreintes.json) | SHA-256 des dix fichiers de recherche, calculées sur les octets après récupération Git LFS. Le manifeste de production de Jade reste inchangé. |

**A0** désigne [le manifeste mobile d’origine](../../assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json). Les paramètres ajoutés vont de −1 à +1 et démarrent à 0. La maille dépend de `ParamJadeKnitHem`, les deux pointes de `ParamJadeTieL` et `ParamJadeTieR`. La gauche et la droite sont celles de l’image. À corps fixe, le nœud, la taille et la chemise restent en place.

| Fichier | Groupes en plus des 15 initiaux | Variation à observer |
|---|---:|---|
| [A1](runtime/A1.physics3.json) | 1 | La maille et les deux pointes partagent une commande. |
| [A2](runtime/A2.physics3.json) | 2 | Les deux pointes partagent leur propre réponse. |
| [B](runtime/B.physics3.json) | 3 | Chacune a une réponse différente, le gilet reste celui d’A1 et A2. |

## Rouvrir sans modifier la livraison

Récupérer les contenus LFS des ressources de cette branche. Depuis la racine de Jade, renseigner la racine du Lab et choisir deux dossiers de sortie **neufs**. Le [guide détaillé](https://github.com/goldaj/vtube-physics-lab/blob/develop/experiments/hiver-v57/reproduction.md) précise les versions des dépendances.

```powershell
$jade = (Get-Location).Path
$lab = 'D:\Codex\projects\vtube-physics-lab'
$python = 'D:\Codex\tools\vtube-physics-lab\wardrobe-py311\Scripts\python.exe'
$profil = "$jade/jade-modeling/recherche/hiver-v57/profil.json"
$travail = Join-Path 'D:\Codex\tmp' ('gilet-' + [guid]::NewGuid().ToString('N'))
& $python "$lab/experiments/hiver-v57/assembler.py" $jade $profil "$travail/lecture" --editor "$travail/edition"
```

Ouvrir `edition/Jade_Hiver_Etude.cmo3` avec les cinq PSD réunis dans `edition`. Dans le lecteur de recherche, charger `lecture/A1.model3.json`, `lecture/A2.model3.json` ou `lecture/B.model3.json`. Les trois entrées partagent leurs ressources. Ne pas copier un fichier isolé dans la livraison. Le `physics3.json`, le MOC3, le CDI et la page 04 forment un ensemble.

## Avant toute intégration éventuelle

1. Recueillir la préférence du propriétaire face à A0 et relever le geste qui la motive. Aucune variante n’est encore adoptée.
2. Contrôler la cadence dans le lecteur cible. Les essais du Lab isolent les nouveaux groupes pour conserver les autres sorties. Le simple champ `Meta.Fps` n’a pas changé les mesures de ce lecteur de test.
3. Refaire le contrôle de changement exclusif des tenues, l’assise, les deux coiffures et les raccords aux poignets. L’atlas 04 a changé. Une texture externe destinée à la géométrie précédente doit être reconstruite séparément sur le poste.
4. Si le propriétaire choisit le témoin, conserver le paquet v57 tel quel. Cet essai n’active ni mise à jour mobile ni inscription de modèle dans VTube Studio.
