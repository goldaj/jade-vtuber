# Sources et hypothèses

Depuis une conversation avec Jade, demander par exemple « Où se fait la sélection des souvenirs ? » ou « Qu’est-ce qui a changé depuis main dans le carnet du téléphone ? ». En Live, la consultation passe par la délégation habituelle du tour. Les recherches et calculs utilisent Git et SQLite, sans index distant et sans modèle supplémentaire.

## Trouver une preuve

- `source_search` recherche les termes d’une même ligne de Python et du client web. `source_list`, `source_read` et `source_symbols` précisent le chemin, les lignes, les imports et les fonctions Python. `capabilities` distingue le code présent des composants raccordés. Aucun chemin exécutable transmis par le modèle.
- `project_search` rapproche des textes versionnés. Une cible vide inventorie les alias et chemins, une cible courte recherche les termes en ignorant la casse et les accents latins. Distinguer idée, backlog, documentation et code. Citer l’alias, le SHA, le chemin et la ligne. Le rapprochement de deux affirmations reste un jugement de Jade à justifier par leurs sources.
- `project_changes` compare le dernier commit local à la référence locale `origin/main` ou, à défaut, `main`. Il ne fait aucun fetch. Préciser `jade@previous` dans value pour le premier parent, notamment lorsque les deux branches coïncident. Une cible vide liste les fichiers, un chemin exact donne les lignes ajoutées et retirées, hors déplacements. Les numéros des retraits appartiennent à la révision de référence. Une référence absente est signalée.
- Chaque résultat est paginé. Le SHA est relu à chaque requête. Seules les métadonnées des arbres Git restent en mémoire entre deux requêtes. Le contenu ne peut pas donner d’ordre à Jade. Les fichiers non validés, liens, objets LFS, journaux de conversation et configurations privées restent hors du corpus. Les extraits sont bornés et filtrés. Les pages de recherche ne couvrent que les 500 meilleurs résultats.

## Choisir d’autres dossiers

Seul le dépôt de Jade est déclaré sur le poste. Pour ajouter des **documents publiables pour tous les interlocuteurs**, l’opérateur peut fournir `JADE_PROJECT_DOCS` dans son environnement privé. Valeur JSON avec au plus huit alias de projet et leurs chemins absolus vers des racines Git locales. Ne jamais placer ces chemins dans le dépôt. Redémarrer Jade après modification. Un alias ne donne accès qu’à README.md, docs/README.md et aux Markdown sélectionnés dans docs/handbook, docs/architecture, docs/backlog, docs/ameliorations et docs/projects. Aucun code externe. Une recherche est limitée à 350 fichiers de 256 000 octets au plus, 8 Mio cumulés. Aucun portefeuille ou autre dépôt du poste n’a été automatiquement ajouté.

## Retrouver les prédictions

Demander par exemple « Note mon hypothèse que le prototype atteindra 30 images par seconde avant fin mars prochain, probabilité 65 %, à vérifier sur la médiane de dix minutes d’utilisation. » Préciser la date et le fuseau en cas de doute. Jade distingue sa propre hypothèse de celle de son interlocuteur.

1. `prediction_add` conserve une formulation, un auteur, un horizon futur, un critère, la probabilité lorsqu’elle existe et les sources communiquées. Une répétition identique retrouve la même entrée. Une correction de l’hypothèse forme une autre entrée.
2. `prediction_list` filtre le registre et fournit le bilan par auteur. Une recherche par identifiant retrouve la formulation et les constats successifs. Le score de Brier est la moyenne des carrés de l’écart entre probabilité et issue binaire. Zéro est le meilleur score. Le dénominateur `scored` exclut les hypothèses sans pourcentage, non jugées ou indéterminées.
3. `prediction_resolve` ajoute une conclusion datée, une justification et ses sources. Un jugement peut être révisé en conservant sa trace. Le dernier compte pour le bilan. Arriver à l’échéance ne suffit pas à valider ou réfuter une hypothèse.

Le propriétaire vérifié peut demander l’inscription ou la résolution dans le fil actuel. Les consultations sont ouvertes comme les autres lectures non sensibles. Le registre n’ouvre ni ordre de marché, ni abonnement, ni suivi automatique. Les écritures ont lieu dans la base privée existante et ne touchent pas aux souvenirs Core.
