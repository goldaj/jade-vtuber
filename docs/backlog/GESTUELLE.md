# DEV-101 · Gestuelle du corps de Jade

[Carte de référence](01-DEVELOPPEMENT.md) · [Atelier générique](https://github.com/goldaj/vtube-physics-lab/blob/develop/docs/TASKS.md) · [Suivi de réalisation](../operations/handoffs/2026-12-26-codex-gestuelle.md)

## État du 26 décembre 2026

**Étapes 1 à 8 réalisées.** [Production et reproduction](../../jade-modeling/gestures/README.md) · [Outils du Lab](https://github.com/goldaj/vtube-physics-lab/tree/cfa0b4cf6e753e72d17584ce3836f43fb82e6b53/tools/wardrobe/gesture) · [Contrôles et limites](../operations/handoffs/2026-12-26-codex-gestuelle.md). Étapes 9 et 10 en P1, étape 11 en P2. Seuls les pilotes 01 à 06 et les deux gestes de tête existants sont aujourd’hui jouables par cette voie.

**Retouche 2.9.3.** Les six gestes gardent leur calendrier et utilisent des trajectoires continues. [Flexion des bras, plis et recette](../operations/handoffs/2026-12-26-codex-bras.md). Le naturel sur téléphone reste à apprécier dans REC-071.

**Retouche 2.9.1.** Les pilotes 01 à 06 utilisent des poignets articulés et quatre dessins de main recalés sur Jade. L’essai des deux gestes paume en l’air doit confirmer le sens des pouces, y compris du côté opposé. REC-071 reste ouverte sur téléphone.

## Ordre validé le 26 décembre 2026

1. **P0 acquis** · Direction artistique et répertoire de 24 gestes indépendants des expressions. L’accord porte sur les propositions.
2. **P0** · Vérifier le choix par le LLM et la voie directe avec une commande disponible. Départ immédiat de la voix.
3. **P0** · Inventorier automatiquement les chaînes, les maillages cachés, les attaches et les paramètres. Construire les articulations communes.
4. **P0** · Épaules, bras, coudes, poignets et mains. Contrôler les deux côtés, les volumes, les emmanchures et les changements de profondeur.
5. **P0** · Premier salut en pied et en plan serré sur toutes les tenues. Transfert de poids, manche longue, visage libre.
6. **P0** · Buste, bassin, genoux, chevilles et pieds. Contact poitrine et appuis stables dans le repère du personnage.
7. **P0** · Transférer les mouvements aux pièces portées. Automatiser les contrôles de raccord, d’ordre, de déformation, de glissement et de fin de lecture.
8. **P0** · Composer et contrôler ensemble les six pilotes en mouvement, y compris interruption, enchaînement, changement de tenue, angles et interactions physiques.
9. **P1** · Fabriquer ensuite les gestes 07 à 24 par famille. Proposer au modèle uniquement les capacités jouables.
10. **P1** · Affiner l’initiative spontanée, les transitions, la variété, la coordination des gestes composés et le choix de rester posé.
11. **P2** · Nouvelles positions du corps et déplacements complexes. Définir les appuis, l’assise, la marche, la profondeur et les vues manquantes.

| N° | Geste | Signature et contrôle |
|---|---|---|
| 01 | Petit coucou | Appui décalé, épaule ouverte, coude fléchi, une vague du poignet, bras libre et retour. |
| 02 | Paume offerte | Avancer une épaule, déplier et tourner une main, attendre. Raccourci et cadrage serré. |
| 03 | Main sur le cœur | Inclination, doigts en contact avec le vêtement sur la poitrine pendant le souffle. |
| 04 | Haussement d’épaules | Deux paumes et deux épaules, asymétrie et retours décalés. |
| 05 | Petit recul | Deux paumes, genoux souples, un pied recule, l’autre reste ancré. |
| 06 | Petite victoire | Flexion, impulsion sur l’avant du pied, poing en l’air, autre près du torse, rebond et amorti. |
| 07–12 | Conversation | Se pencher pour écouter · Comparer deux idées avec les paumes · Lever l’index pour un détail · Montrer une taille entre les mains · Désigner un objet du décor · Te rendre la parole. |
| 13–18 | Complicité | Remettre une mèche · Retenir un rire · Main au menton · Apaiser, paumes vers le bas · Tenir son avant-bras · Faire un cœur avec les mains. |
| 19–24 | Corps et appuis | Mains sur les hanches · Petite révérence · Pas de côté · Tapoter du pied · S’étirer · Deux pas de joie. |

## Critères de la tranche P0

- Sur le r21 debout, le modèle de langage décide dans le contexte du tour et respecte l’intention du harnais. Il peut aussi poursuivre ou ne rien faire. Aucun couplage automatique entre visage et geste. Préserver le tirage A/B, la durée de l’intention, les yeux et les lèvres. Garder les contrôles du corps partagés avec la 3D dans DEV-078.
- En classique et en Live, utiliser la réponse en cours. Aucun classifieur supplémentaire ni attente de commande avant l’audio. Filtrer les marqueurs de la voix, des sous-titres et de la mémoire. Distinguer proposition, lecture, fin, interruption et indisponibilité. Écarter doublons et gestes périmés.
- Conserver le modèle v60, l’identité et les deux coiffures. ART-015 et ART-016 conservent leurs validations faciales. Les gestes sont superposables aux vingt variantes et aux trois-quarts. ART-017 conserve le suivi des vêtements et REC-071 ses scénarios propres.
- Décrire les attaches par pièce. Recalculer les assemblages autorisés, y compris les barrettes, les chaussures sur peau ou chaussettes, Cozy, Rose, Nocturne, robe verte, mélanges et Local compatible. Grouper par chaînes et ordre identiques. Vérifier les extrêmes, les phases intermédiaires et les combinaisons critiques sur le rendu.
- Distinguer contrôles hors ligne, navigateur, exécutable Android, offre de mise à jour et essai physique. Mesurer l’ordre audio/décision/début/fin, les interruptions et le retour au repos. Conserver les gestes tactiles, secousses, zoom, déplacements et la physique sans double impulsion.

## Essai sur téléphone

En 2.9.3, comparer le salut et la paume offerte côté droit et côté gauche au repos, à mi-montée et à la descente. Enchaîner la main sur le cœur et le haussement d’épaules en changeant de haut. Comparer les manches longues au bras découvert, finir avec le petit recul et le poing levé. Vérifier la jonction du poignet à vitesse réelle.

Cette liste appartient à REC-071. Le répertoire validé reste distinct de l’acceptation du rendu.

1. En mode classique puis Live sur r21, essayer « Fais-moi coucou de ta main gauche, en restant sérieuse » puis « Montre-moi ce que tu as dans la paume droite ». Contrôler le côté de Jade, l’entrée, les doigts, la manche et le visage. La parole doit partir sans attendre la pose.
2. Demander une explication longue avec la main sur le cœur, changer de tenue en cours de maintien, puis interrompre la parole. Écouter aussi une fin de phrase sans interruption. Contrôler les lèvres, la dernière syllabe et le retour des bras.
3. Déclencher les deux paumes, le recul et la victoire, en pied puis en plan serré. Vérifier les appuis, le genou, le poignet et les manches. Inclure Cozy avec les ballerines roses, Rose, Nocturne et un assemblage mixte. Déplacer Jade, secouer et revenir sur l’accueil. Aucun ancien geste ne doit redémarrer.
   - Au haussement et sur la paume offerte, vérifier que les pouces s’écartent du buste et que les doigts restent détendus. Inverser le côté demandé. Au salut, regarder le raccord du poignet à mi-course.
   - Essayer le cache-cœur rose puis Cozy avec le haut vert. Le poignet doit sortir de la manche par son ouverture, y compris au retour du poing. La broderie de poche reste sur le gilet.
4. Essayer aussi une conversation sans consigne, par exemple un retour après une absence, l’annonce d’un succès et une question factuelle. Relever les choix spontanés, les moments de calme, les répétitions et le délai perçu. Le modèle garde le choix du geste.
5. Pour une anomalie, noter mode, formulation, tenue, côté, cadrage, intention si connue et moment. Rapprocher ces informations du journal du tour sur le poste, sans verser de contenu privé dans Git.
