# Jade r21 · Conduite des vingt variantes du haut du buste

**Sol commence par Enjouée A et Colère B.** Monter le clin unilatéral et le refus facial sur le modèle de `develop`, puis jouer leur transition dans les deux sens sous parole, clignement et idle. Ces deux pilotes ne comportent aucun geste de bras. Une fois leur composition vérifiée, appliquer la même méthode aux autres paires. Pour chaque technique de retouche, étudier le tutoriel pertinent avant la première modification et identifier le geste précis à appliquer au modèle. Le dossier de production réunit les cours par technique, le contrat de lecture et la recette mobile. [Guide de production](PRODUCTION_HAUT_DU_BUSTE.md) · [Décisions artistiques et planches](PLAN_18_TRIGGERS_JADE.md)

**Verdicts.** Les vingt planches sont examinées. Dix-neuf concepts sont validés sur dessin, dont **Curieuse B et Tendre B V2 avec réserve**. Revoir ces deux variantes sur téléphone. **Enthousiaste B** est retenue à l’essai, hors des dix-neuf. Montrer son premier rendu mobile en mouvement au propriétaire pour qu’il tranche. Le motif de ces réserves demeure ouvert. La production et la validation des nouvelles animations sur téléphone restent à réaliser.

### Ce qui fait référence

- **Pour l’identité, le modèle de `develop` fait foi.** Travailler le même visage, ses déformeurs continus, ses vrais cils fermés, ses iris et ses oreilles normales. Caler taille et écartement des yeux, hauteur des joues, contour du menton, petit nez et âge apparent sur les références approuvées. Le risque de dérive a été signalé sur les dessins de Rassurante B V2 et Sérieuse A et s’applique aux vingt variantes. [Portrait frontal](reports/Jade_portrait_frontal_mobile_develop_990dfbe.png) · [Trois-quarts approuvés](reports/Jade_cible_dessinee_trois_quarts_depuis_develop.png)
- **Pour le jeu, suivre la dernière planche liée sous chaque lettre** et la chronologie indiquée. Les noms évoquant un vêtement ou une main proviennent parfois d’une étude en pied. Cette phase se joue dans le regard, les paupières, la bouche, les oreilles, les cheveux et les seuls accents de tête retenus ici. Les mains, les bras et les appuis appartiennent à la phase 2.
- **Pour la tête, composer de face par défaut.** Le modèle conserve le cap que lui donnent l’idle et la respiration. Ne poser aucune clé absolue de cap ni de remise à zéro des axes de tête. Garder au besoin un accent local approuvé, par exemple l’inclinaison de Tendre A ou l’acquiescement frontal de Rassurante A. Une ancienne vue en trois-quarts indique le jeu des yeux et son décalage avec les cheveux ou la tête du rig. Elle ne commande aucun lacet supplémentaire. Les repères « à gauche » et « à droite » désignent l’image vue du public.

### Comment lire et monter les tableaux

1. Prendre la lettre déjà choisie pour toute la réponse. Dans le chemin classique, installer brièvement l’intention avant le premier son. Si l’intention arrive en cours de parole en Live, raccorder depuis le rendu visible. Déclencher l’accent une seule fois. Préserver les passages entre gestes et paroles attendus ci-dessous.
2. L’**ouverture de bouche** continue de suivre la voix. Les tableaux donnent une forme expressive de lèvres et des poses de silence. Accorder les fermetures ou les petits « O » au phrasé disponible. Les mots entre guillemets décrivent la manière de jouer et ne sont pas à injecter dans le texte ni l’audio. Les oreilles conservent leur déformation naturelle, les pointes des mèches suivent par inertie. Le blink garde ses vrais sprites fermés et les iris gardent leur volume.
3. Après la réplique, laisser lire la tenue puis effectuer la sortie indiquée. Une pause de parole garde la même intention. En cas d’interruption ou de nouvelle intention, composer directement depuis la pose visible vers la suivante, en rendant les canaux de la variante sortante. Les sorties ci-dessous sont des **indications de raccord pour le montage**. Le verdict du propriétaire porte sur le jeu dessiné. Ajuster la durée du raccord sur le rendu mobile.
4. Les neuf groupes r21 existants ont été vérifiés sur le manifeste mobile de `develop@08fa8d8`. Pour chacun, la lettre **A correspond à l’index 0** et **B à l’index 1**. Le nom réel du fichier suit `mobile/Jade_<clé>_A.motion3.json` ou `_B.motion3.json`. Les refontes ART-015 seront livrées par paire après recette. Le lot Surprise ajoute ses deux entrées à côté des dix-huit motions déjà acceptées. **Surprise** possède une clé cible spécifiée dans DEV-057. Le manifeste consulté comporte les neuf autres groupes, le groupe et les identifiants exportés pour Surprise restant à réaliser. L’expression faciale existante `Surprised` occupe un espace de noms distinct du futur groupe de motions. Le contrat de création figure dans la notice `docs/operations/handoffs/2026-11-29-sol-integration-surprise.md` du dépôt logiciel. [Manifeste r21 vérifié](https://github.com/goldaj/jade-vtuber/blob/08fa8d825138b776e1852dc93fdbfba5b685bae5/jade-modeling/assets/live2d/r21_professional_art/livraison/Jade_r21_v45_1/Jade_r21_v45/Jade_r21_mobile.model3.json) · [Catalogue mobile vérifié](https://github.com/goldaj/jade-vtuber/blob/08fa8d825138b776e1852dc93fdbfba5b685bae5/src/jade_runtime/mobile_web/intent-visuals.json) · [DEV-057](https://github.com/goldaj/jade-vtuber/blob/08fa8d825138b776e1852dc93fdbfba5b685bae5/docs/backlog/01-DEVELOPPEMENT.md#L46) · [ART-016](https://github.com/goldaj/jade-vtuber/blob/08fa8d825138b776e1852dc93fdbfba5b685bae5/docs/backlog/04-PRODUCTION-2D.md#L32)

## 1. Neutre

| Temps du jeu | A · [Le regard qui indique](reports/intentions_18/haut-du-buste/01-neutre-a.png) | B · [Le temps de la virgule · oreilles V2](reports/intentions_18/haut-du-buste/02-neutre-b-oreilles-v2.png) |
|---|---|---|
| Repère de raccordement | `neutral` · `Neutral[0]` | `neutral` · `Neutral[1]` |
| Verdict sur dessin | **Validé** | **Validé** |
| Entrée | Écoute frontale, regard au centre, oreilles au repos, bouche tranquille. | Jade est de face, attentive, les yeux ouverts. Elle commence à parler calmement. |
| Accent | Les yeux indiquent brièvement un point côté droit de l’image, puis Jade retrouve le regard de son interlocuteur. Garder le mouvement lisible dans les iris et discret dans le reste du visage. | Au creux de la phrase, faire un clignement bilatéral complet. Les oreilles se détendent et retombent franchement pendant la fermeture. La chute des pointes doit se voir sur le téléphone. |
| Parole | Petite ouverture naturelle pour indiquer le point, puis articulation ordinaire avec le regard revenu au centre. | Rouvrir les yeux et reprendre la phrase. Les oreilles remontent souplement. Faire jouer ce clignement une fois dans le phrasé. |
| Tenue | Tenir l’attention calme, relâcher la petite ouverture après la voix et laisser les oreilles respirer. | Retrouver la disponibilité de la pose d’entrée et amortir la remontée des oreilles. |
| Sortie proposée | Laisser s’éteindre l’accent du regard après son retour au centre. | Laisser se terminer le mouvement d’oreilles et rendre le clignement au cycle habituel. |
| À voir sur téléphone | On peut suivre ce que Jade indique en ne voyant que ses yeux. Aucun geste de présentation de la paume. | La virgule se lit même en muet. Le propriétaire a demandé de renforcer précisément la détente des oreilles pendant le clignement. |

## 2. Enjouée

| Temps du jeu | A · [Le clin d’œil complice](reports/intentions_18/haut-du-buste/03-enjouee-a.png) | B · [L’air de rien](reports/intentions_18/haut-du-buste/04-enjouee-b.png) |
|---|---|---|
| Repère de raccordement | `playful` · `Playful[0]` | `playful` · `Playful[1]` |
| Verdict sur dessin | **Validé** | **Validé** |
| Entrée | Regard vers l’interlocuteur, petit sourire retenu, les deux yeux encore ouverts. | Regarder l’interlocuteur avec un air innocent, les deux yeux ouverts. |
| Accent | Fermer le seul œil à gauche de l’image comme sur la planche, ouvrir l’oreille de ce côté et incliner légèrement la tête dans le plan de l’image. Le second œil reste tourné vers l’interlocuteur. | Envoyer un franc coup d’œil de côté, oreilles à l’écoute. Faire revenir **les yeux avant la tête**. À orientation de rig constante, laisser les oreilles et les mèches finir après le regard. |
| Parole | Laisser passer les syllabes sur le petit sourire tandis que l’œil se rouvre. Distinguer le clin volontaire du prochain clignement automatique. | Le sourire apparaît quand Jade a retrouvé le regard de l’autre, comme si elle s’était trahie. Les lèvres continuent de suivre la voix. |
| Tenue | Regard de nouveau disponible, souvenir du petit sourire. Redresser l’accent local et laisser l’oreille retrouver l’idle. | Garder un instant ce sourire en coin, puis laisser les yeux, les oreilles et les cheveux se poser. |
| Sortie proposée | Rouvrir l’œil du clin s’il est encore fermé et relâcher ensemble l’inclinaison et l’accent d’oreille. | Le regard étant déjà revenu, laisser la fin du sourire et le retard des mèches se fondre vers la pose suivante. |
| À voir sur téléphone | Un seul trait de cil du côté fermé, iris intact de l’autre côté. Ce pilote doit passer directement au refus de Colère B en pleine phrase. | Le retour anticipé des yeux est le détail particulièrement apprécié du propriétaire. Les deux yeux restent ouverts dans ce geste. Préserver le décalage sans forcer un angle horizontal de tête. |

## 3. Enthousiaste

| Temps du jeu | A · [La bonne nouvelle · V2](reports/intentions_18/haut-du-buste/05-enthousiaste-a-joie-v2.png) | B · [J’ai trop hâte de te le dire](reports/intentions_18/haut-du-buste/06-enthousiaste-b.png) |
|---|---|---|
| Repère de raccordement | `excited` · `Excited[0]` | `excited` · `Excited[1]` |
| Verdict sur dessin | **Validé** | **À l’essai** |
| Entrée | Jade voit son interlocuteur. Avant tout sourire prononcé, son regard s’allume. | Jade contient son élan, menton légèrement rentré et sourire retenu. Ses yeux cherchent son interlocuteur. |
| Accent | Les deux oreilles se dressent. Le sourire s’ouvre ensuite, franc et centré. Les sourcils restent souples. | Lorsqu’elle le retrouve, avancer très légèrement la tête dans l’axe frontal et ouvrir les oreilles vers lui. Le sourire éclate après cette retenue. |
| Parole | Laisser prononcer la bonne nouvelle sur ce sourire. Les yeux restent bien ouverts et adressés à l’interlocuteur. | Laisser l’énergie entrer dans la phrase au moment où le sourire s’ouvre. Éviter de maintenir une ouverture fixe entre les syllabes. |
| Tenue | Après le dernier mot, garder la joie dans les yeux, le sourire centré et les oreilles encore hautes. Relâcher progressivement les pointes en sortie. | Conserver le regard retrouvé et la joie ouverte après le mot, puis relâcher l’avancée locale et le sourire vers le prochain état. |
| Sortie proposée | Après le maintien de la joie, rendre progressivement la hauteur des oreilles et la forme du sourire. | Résorber l’avancée frontale depuis la position affichée, puis rendre les oreilles et le sourire. |
| À voir sur téléphone | La joie demeure franche dans la troisième pose. Un demi-sourire de satisfaction ou des paupières mi-closes redonneraient la direction écartée de la V1. | Comparer sur téléphone le passage retenue → élan à la joie immédiate de A. Le propriétaire tranchera sur le premier rendu en mouvement. Le motif de sa réserve reste ouvert. |

## 4. Curieuse

| Temps du jeu | A · [Et toi ? · V4](reports/intentions_18/haut-du-buste/07-curieuse-a-et-toi-v4.png) | B · [Tu veux dire que… ?](reports/intentions_18/haut-du-buste/08-curieuse-b.png) |
|---|---|---|
| Repère de raccordement | `curious` · `Curious[0]` | `curious` · `Curious[1]` |
| Verdict sur dessin | **Validé** | **Validé avec réserve** |
| Entrée | Tête de face immobile pour le geste, contact visuel direct, deux oreilles au repos. | Écoute de face, tête immobile et yeux vers l’interlocuteur. Jade cherche le sens de ses mots. |
| Accent | Un sourcil se lève, les lèvres s’entrouvrent et seule l’oreille à gauche de l’image se dresse. La ramener **complètement au repos** avant de lever celle à droite. | Arquer un sourcil, serrer légèrement les paupières, pincer doucement les lèvres. Les deux oreilles se replient ensemble. |
| Parole | La pose expressive de bouche, les sourcils et la direction des yeux sont identiques en poses 2 et 3. Les lèvres peuvent articuler l’audio par-dessus cette base. | La question arrive, les yeux s’ouvrent, le sourcil garde son arc et la bouche s’entrouvre. Les deux oreilles se relâchent ensemble vers la mi-hauteur. |
| Tenue | Attendre la réponse avec la même expression et la seule oreille droite de l’image levée. À la sortie, la rendre au repos. | Rester disponible pour la réponse avec ce sourcil interrogateur, puis relâcher l’arc et les oreilles. |
| Sortie proposée | Rendre l’oreille levée au repos et le sourcil à la prochaine pose en gardant le contact visuel. | Laisser retomber l’arc du sourcil et relâcher les oreilles depuis leur mi-hauteur. |
| À voir sur téléphone | Comparer poses 2 et 3 à articulation identique. Le visage, la posture et les yeux se superposent. Seule l’oreille levée change de côté. | Ici les deux oreilles bougent ensemble. Le regard reste sur la personne dans toute la séquence. Revoir la variante en mouvement sur téléphone, sans attribuer de motif à la réserve. |

## 5. Tendre

| Temps du jeu | A · [L’étreinte pour soi · V2](reports/intentions_18/haut-du-buste/09-tendre-a-v2.png) | B · [Le mot offert · V2](reports/intentions_18/haut-du-buste/10-tendre-b-v2.png) |
|---|---|---|
| Repère de raccordement | `tender` · `Tender[0]` | `tender` · `Tender[1]` |
| Verdict sur dessin | **Validé** | **Validé avec réserve** |
| Entrée | Regarder l’interlocuteur et adoucir le sourire. | Abaisser brièvement les yeux, puis les relever vers l’interlocuteur. L’oblique du dessin sert de repère de jeu. Exploiter l’orientation déjà donnée par l’idle. |
| Accent | Incliner légèrement la tête vers une épaule, laisser les oreilles retomber et fermer doucement les yeux. | Le regard retrouve l’autre pendant que la tête finit naturellement son retour. Une oreille s’ouvre la première, puis la seconde la rejoint. |
| Parole | L’audio reste articulé sur la base du petit sourire. Pendant le redressement de tête, conserver exactement l’expression de la deuxième pose, les yeux toujours fermés. | Placer le dernier mot entre les poses 2 et 3. La petite ouverture de parole se referme dès que le mot est fini. |
| Tenue | Tenir la troisième pose tête droite, yeux fermés, petit sourire et oreilles détendues. La réouverture appartient à la sortie. | Tenir le silence avec un très petit sourire fermé, paupières adoucies, contact visuel direct et deux oreilles doucement ouvertes. Les pointes se posent en dernier. |
| Sortie proposée | Rouvrir les paupières seulement après la tenue yeux fermés, au raccord vers l’état suivant. | Laisser le regard sur l’interlocuteur le temps du sourire fermé, puis rendre lèvres et oreilles. |
| À voir sur téléphone | Comparer les deux dernières poses. Le redressement se lit dans la tête, le sourire et les yeux restent identiques. | À même échelle, la dernière pose doit évoquer l’affection calme. L’ancienne tenue de parole donnait une impression joyeuse. Revoir la V2 en mouvement sur téléphone. |

## 6. Rassurante

| Temps du jeu | A · [On y va doucement · V2](reports/intentions_18/haut-du-buste/11-rassurante-a-v2.png) | B · [La présence · V2](reports/intentions_18/haut-du-buste/12-rassurante-b-v2.png) |
|---|---|---|
| Repère de raccordement | `reassuring` · `Reassuring[0]` | `reassuring` · `Reassuring[1]` |
| Verdict sur dessin | **Validé** | **Jeu validé** |
| Entrée | Regard attentif sur l’interlocuteur. Rapprocher légèrement les sourcils, comme si Jade reconnaissait son inquiétude. | Les trois poses gardent la tête de face et strictement immobile pour l’expression. Écouter l’autre avec le regard direct et les sourcils doucement rapprochés. |
| Accent | Au début de sa réplique, incliner légèrement le menton vers l’avant et le bas dans l’axe frontal. Les oreilles s’abaissent avec un court retard. | À « Je suis là », ouvrir un peu les paupières, assouplir les sourcils et entrouvrir les lèvres. Orienter légèrement une oreille vers l’avant, puis la seconde la rejoint. |
| Parole | Le souffle donne le tempo au petit acquiescement. Relever doucement la tête en gardant les yeux sur la personne. Laisser passer les mots sans rebond de menton. | Articuler calmement en maintenant la chaleur du regard. Conserver l’asymétrie lisible au passage de la deuxième pose. |
| Tenue | Relâcher les sourcils, tenir un sourire très discret et des oreilles basses et souples. Dissoudre la tenue après la voix. | Refermer les lèvres, rester présent au regard avec les deux oreilles ouvertes à mi-hauteur. Laisser les mèches s’immobiliser après les oreilles. |
| Sortie proposée | Après la tenue, restituer progressivement la hauteur des oreilles et l’accent local du menton. | Rendre les oreilles et la douceur du regard, dans le prolongement de l’amortissement des pointes. |
| À voir sur téléphone | On doit pouvoir lire un « oui, je comprends ». Le pivot latéral de tête et l’étude initiale basée sur l’expiration ne pilotent pas ce geste. | Tout le geste se lit sur une tête immobile. Contrôler particulièrement l’identité de cette planche sur le modèle de référence avant de régler les amplitudes. |

## 7. Sérieuse

| Temps du jeu | A · [Le point précis](reports/intentions_18/haut-du-buste/13-serieuse-a.png) | B · [Elle pèse ses mots · V3](reports/intentions_18/haut-du-buste/14-serieuse-b-v3.png) |
|---|---|---|
| Repère de raccordement | `serious` · `Serious[0]` | `serious` · `Serious[1]` |
| Verdict sur dessin | **Jeu validé** | **Validé** |
| Entrée | Regard direct. Reculer très légèrement le menton dans l’axe frontal, à hauteur constante. | Tête stable de face, contact visuel, pause intentionnelle avec lèvres fermées et commissures au repos. |
| Accent | Abaisser un peu les paupières supérieures. Rapprocher les sourcils en gardant leur ligne presque horizontale. Les deux oreilles se tournent ensemble vers l’avant, la frange suit avec retard. | Un clignement bilatéral lent se ferme complètement. Les deux oreilles se replient légèrement ensemble, les mèches suivent. Les sourcils souples restent presque horizontaux et légèrement élevés. |
| Parole | Prononcer le point important avec un mouvement de lèvres mesuré. Le menton garde sa hauteur. | Rouvrir les yeux directement vers l’interlocuteur, puis entrouvrir les lèvres pour poser un mot. Les oreilles s’établissent à mi-hauteur. |
| Tenue | Conserver le regard concentré, la bouche fermée sans sourire et les oreilles stables. Relâcher après la tenue. | Après le mot, ramener les lèvres au repos et tenir le regard. Libérer ensuite la pose des oreilles. |
| Sortie proposée | Relâcher la convergence des sourcils, le menton et les deux oreilles depuis la tenue sobre. | Rendre le regard et la position des oreilles après le mot posé, sans rejouer le clignement. |
| À voir sur téléphone | Concentration lisible avec les sourcils horizontaux, sans fabriquer le V de Colère A. Le croquis peut s’écarter du visage de Jade. Contrôler yeux, joues et âge apparent sur `develop`. | Le temps pris avant la réponse fait lire le sérieux. Le tracé latéral des yeux et les sourcils froncés de « La limite tracée » ont été écartés. |

## 8. Triste

| Temps du jeu | A · [L’ourlet froissé](reports/intentions_18/haut-du-buste/15-triste-a.png) | B · [Le revers de la main](reports/intentions_18/haut-du-buste/16-triste-b.png) |
|---|---|---|
| Repère de raccordement | `sad` · `Sad[0]` | `sad` · `Sad[1]` |
| Verdict sur dessin | **Validé** | **Validé** |
| Entrée | Tête de face. Jade tient brièvement le regard de l’autre. Les extrémités internes des sourcils remontent. | Tête de face, regard légèrement baissé, coins internes des sourcils relevés, oreilles déjà basses. |
| Accent | Une première oreille retombe **avant** que les yeux se baissent. La seconde la suit avec retard. Les iris restent visibles. | Un œil se serre un instant avant l’autre pour retenir une larme au bord de la paupière. La bouche est au repos et une oreille fléchit. |
| Parole | Les yeux restent bas pendant la courte phrase, la bouche s’ouvre peu. | Relever les yeux vers l’interlocuteur et entrouvrir les lèvres pour reprendre la phrase. L’humidité reste au bord de la paupière. |
| Tenue | Après la phrase, refermer les lèvres, commissures un peu descendues. Les oreilles restent basses, les mèches se posent. Garder le regard baissé pendant la tenue. | Garder le regard fragile retrouvé, les oreilles basses et souples malgré le petit redressement d’un côté. Libérer les accents à la sortie. |
| Sortie proposée | Laisser d’abord lire le silence triste, puis relâcher progressivement le regard bas et la forme des lèvres. | Conserver le regard retrouvé pendant la tenue, puis rendre l’humidité de l’œil et la petite asymétrie d’oreille. |
| À voir sur téléphone | La peine contenue est lisible sans larme. À la fin de la réplique, vérifier qu’un sourire neutre ne réapparaît pas. | L’œil qui se serre et le retour du regard distinguent B de A. La larme ne coule pas sur la joue. La planche se lit entièrement sans main. |

## 9. Colère

| Temps du jeu | A · [Les poings aux hanches](reports/intentions_18/haut-du-buste/17-colere-a.png) | B · [Le refus en croix](reports/intentions_18/haut-du-buste/18-colere-b.png) |
|---|---|---|
| Repère de raccordement | `angry` · `Angry[0]` | `angry` · `Angry[1]` |
| Verdict sur dessin | **Validé** | **Validé** |
| Entrée | Jade ouvre brièvement les yeux et pince les lèvres face à son interlocuteur. | Dès le départ, regarder droit devant soi avec tension. Menton à niveau. |
| Accent | Les sourcils descendent franchement en V. Paupières fermes, iris visibles, oreilles écartées largement ensemble et légèrement en arrière, pointes des mèches en retard. | À « Ça suffit », faire converger les sourcils de manière asymétrique, avec une paupière plus basse que l’autre. Rabattre ensemble les deux oreilles vers l’arrière pour resserrer la silhouette. |
| Parole | Articuler la réplique avec les commissures tendues. Garder la tension dans les yeux pendant les fermetures de bouche. | Attaque courte, commissures tendues, lèvres qui articulent sans sourire. Garder le visage adressé à l’autre. |
| Tenue | Après le mot, fermer la bouche d’un trait ferme, tenir la fixation et la tension des sourcils, oreilles encore en retrait. Laisser les pointes se poser. | Fermer les lèvres et soutenir le regard. Une oreille se rouvre un peu, l’autre reste rabattue. Laisser les pointes amortir la sortie. |
| Sortie proposée | Laisser retomber la tension du V et l’écartement des oreilles après la bouche refermée. | Libérer l’oreille encore rabattue et la tension du regard à partir de l’asymétrie réellement affichée. |
| À voir sur téléphone | L’indignation fait d’abord sursauter puis agrandit la silhouette des oreilles. La colère doit rester lisible en portrait serré avant toute étude des poings. | Pilote de refus facial pour la transition depuis un clin unilatéral. L’écartement initial de A et le repli de B doivent se lire avec le son coupé. |

## 10. Surprise

| Temps du jeu | A · [Le sursaut](reports/intentions_18/haut-du-buste/19-surprise-a.png) | B · [Le sursaut retenu · V2](reports/intentions_18/haut-du-buste/20-surprise-b-v2.png) |
|---|---|---|
| Repère de raccordement à créer | `surprised` · `Surprised[0]` · `mobile/Jade_surprised_A.motion3.json` | `surprised` · `Surprised[1]` · `mobile/Jade_surprised_B.motion3.json` |
| Verdict sur dessin | **Validé** | **Validé** |
| Entrée | Jade est disponible de face. Partir de l’expression visible pour que le choc ait un point de départ. | Jade parle déjà normalement de face, au milieu d’un mot. |
| Accent | Ouvrir d’un coup les yeux, relever les sourcils et former un petit O avec les lèvres. Les deux oreilles normales s’ouvrent **simultanément vers les côtés**. | Le choc interrompt le mot. Les deux yeux s’écarquillent, les sourcils montent, la bouche se referme immédiatement. Les oreilles normales pivotent vers l’arrière, pointes plus proches de la tête. |
| Parole | Garder le choc visible dans les yeux et les oreilles tandis que le petit O se délie pour articuler le texte. | La surprise persiste dans les yeux. Reprendre brièvement le souffle sur un « ah », avec les lèvres à nouveau ouvertes et les oreilles qui reviennent en partie vers l’extérieur. |
| Tenue | Les oreilles se déposent partiellement et les pointes suivent. L’expression reste lisible un instant avant le raccord de sortie. | Conserver la surprise à la reprise, puis rendre la bouche au flux de parole et les oreilles à l’idle. |
| Sortie proposée | Ramener progressivement les sourcils et les oreilles depuis le sursaut encore visible. | Après la reprise, laisser les oreilles finir leur retour et dissoudre l’ouverture de surprise des yeux. |
| À voir sur téléphone | L’ouverture simultanée des oreilles accompagne le choc. Les oreilles restent celles de Jade sur le rig habituel. | La fermeture nette momentanée se calibre dans un creux vocal. Le sursaut visuel ne doit ni couper l’audio réel ni bloquer le lipsync d’une réplique en cours. La découverte retardée de la V1 est écartée. |

Pour préparer chaque geste, suivre les [tutoriels retenus pour chacune des vingt variantes](PRODUCTION_HAUT_DU_BUSTE.md#tutoriels-par-variante). Le tableau associe à chaque lettre les démonstrations Cubism et la technique à reproduire sur Jade.

## Passage sur téléphone

Sur le modèle debout, forcer chaque lettre séparément puis la jouer en situation normale. Comparer A et B d’une intention au même cadrage et sur la même phrase, une fois avec le son, une fois en muet. Vérifier que l’accent se lit à l’échelle de l’accueil et du plein écran, que les lèvres articulent, que les yeux restent attachés au visage et que les oreilles gardent leur dessin en traversant les deux trois-quarts. Écouter une phrase qui marque une pause puis reprend. Observer en particulier la tenue après le dernier mot et le raccord vers une autre intention en cours de parole. Pour les deux Surprise, la recette d’ART-016 couvre également les trois pièces et les mini-scènes. Consigner pour chaque variante le rendu réellement observé, les reprises nécessaires et, séparément, les trois décisions encore attendues sur mobile.
