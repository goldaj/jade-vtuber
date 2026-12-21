# Jade Android 2.4.6 · Inertie du nœud, des tenues et des cheveux

## Échanges accessibles

Résumé du fil du 21 décembre 2026, sans heure individuelle. Les autres conversations, réglages privés et journaux bruts sont exclus.

**Utilisateur** · Le glissement au doigt fonctionne bien. Le petit nœud de Cozy hiver paraît immobile pendant une secousse du téléphone.

**Utilisateur, précision** · Jade réagit déjà à la secousse. Ses vêtements et ses cheveux manquent d’amplitude par rapport au même geste au doigt.

**Assistant** · Conserve la détection et le mouvement de Jade. Compare les déplacements des pièces libres avec le glissement existant.

## Correction

Le calcul de transfert de poids combinait les positions horizontale et verticale avec des signes opposés. Sur certaines diagonales, leurs contributions s’annulaient presque. Les rebonds rapides de la tête traversaient aussi mal les quatre segments des mèches. [Entrées et sorties physiques dans Cubism](https://docs.live2d.com/en/cubism-editor-manual/physical-operation-setting/)

[PhoneShake](../../../android/jade/src/fr/goldaj/jade/PhoneShake.java) garde les deux pics, le seuil et le rebond de la pose. Il détermine une direction latérale stable pour les pièces libres. [SceneInertia](../../../android/jade/src/fr/goldaj/jade/SceneInertia.java) traite la vitesse du rebond avec le lissage du glissement et compense la part déjà fournie par la pose. Les mèches suivent une oscillation plus lente.

[Avatar](../../../android/jade/src/fr/goldaj/jade/Avatar.java) applique ces entrées pendant le calcul des cheveux, de la jupe et des vêtements, puis rétablit les paramètres avant le dessin. Les oreilles et les bras conservent leurs entrées. Le r21 v58 et les trois profils textiles restent inchangés.

## Contrôle

Comparaison sur 1,5 s avec le solveur Java Cubism, les paramètres du r21 et les trois profils A1, A2 et B. Rejeu du glissement et de quatre directions de secousse à intervalles de 34, 50 et 80 ms. Le témoin reçoit la même pose sans l’impulsion supplémentaire. La course mesurée est l’écart entre minimum et maximum du paramètre, rapporté à la course du glissement témoin.

| Profil B, pas de 34 ms | Témoin | 2.4.6 |
|---|---:|---:|
| Brin gauche du nœud, diagonale | 10 % | 105 % |
| Brin droit du nœud, diagonale | 18 % | 127 % |
| Pointes arrière, verticale | 16 % | 112 % |

Les huit courses suivies au doigt sont identiques dans les deux séries. Le brin droit peut brièvement atteindre sa limite sur une forte secousse. L’émulateur Android 13 a reconnu les quatre directions pendant le développement. Sa cadence était insuffisante pour évaluer l’amplitude à l’écran. Le ressenti sur téléphone reste à confirmer dans Cozy hiver sur Accueil et en plein écran.
