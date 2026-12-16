# Tenir le score avec Jade

Dans le salon mobile ou sur Discord, en texte ou en vocal classique et GPT-Live, le propriétaire peut demander à Jade de compter les points. Les autres personnes peuvent demander le classement ou les moments importants. Une seule partie peut être en cours à la fois sur les différents canaux.

1. Annonce le nom de la partie et les deux à six joueurs ou équipes. Par exemple, « On fait un quiz entre les Jaunes et les Verts. Tu tiens le score ? » Le départ se fait à zéro, sauf si tu précises un score initial.
2. Annonce les scores au fil de la partie. « Deux pour les Jaunes, un pour les Verts. » Jade peut aussi noter un fait marquant, comme un sauvetage sur la ligne. Elle ne voit pas le jeu.
3. En cas d’erreur sur le dernier score, demande une rectification. La nouvelle ligne remplace le score courant et retire la proposition de clip correspondante. L’annonce précédente reste dans la chronologie.
4. Signale la fin, avec le dernier score s’il a changé. Demande ensuite le classement, le déroulé ou les séquences à revoir. Une autre partie peut commencer. Les résultats restent consultables après un redémarrage.

Les repères proposés vont de dix secondes avant à quatre secondes après une annonce marquante, en prenant comme origine l’ouverture de la partie. Ce décalage inclut le temps de parole et de traitement. Un repère sert à retrouver une séquence dans ton propre enregistrement. Jade n’enregistre aucune vidéo et n’envoie rien à OBS ou Twitch.

## Fonctionnement

Les actions communes sont `match_read` et `match_update`. Jade peut ouvrir le guide `partie` à la demande. Les scores sont des entiers absolus et une version périmée ne peut pas écraser le score courant. Les mises à jour identiques n’ajoutent aucun point. Les égalités en tête, changements de leader, moments signalés et résultats finaux alimentent la liste de repères. Les contenus fournis sont des annonces à commenter.

Les noms, notes, scores et dates persistent dans les tables locales `jade_matches` et `jade_match_events`. La réponse utilise le canal et le tour existants. Il n’y a ni boucle de commentaire, ni source de scores distante, ni seconde voix. Le relevé du jeu, la régie et les sondages restent des étapes ultérieures de [DEV-105](../backlog/01-DEVELOPPEMENT.md).
