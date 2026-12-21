# Jade · Comparer la dynamique du gilet d’hiver

## Échanges accessibles

Synthèse du fil du 21 décembre 2026 avec un extrait direct. Les heures de chaque message et les passages non accessibles ne sont pas reconstitués. Médias, chemins personnels, identifiants, mesures brutes et données du poste sont exclus.

- **Utilisateur** · Après l’étude sur NeDO, « On va partir sur le gilet d'hiver de Jade pour commencer. » Il souhaite comparer trois variantes en mouvement avec l’existant, sur une branche dédiée de Jade et dans un dossier de la branche develop du Lab. Il demande une documentation scientifique pour la reprise.
- **Utilisateur** · Autorise les outils locaux et les lignes de commande, demande de réutiliser les logiciels déjà ouverts et insiste sur la qualité.
- **Assistant** · Fige le témoin v57. Sépare fond de flanelle, haut gaufré, nœud, extrémités et maille. Réutilise l’éditeur ouvert pour exporter le rig de recherche. Corrige les réserves, les contours et le raccord du poignet. Fournit un film synchronisé et une lecture à deux vues, puis mesure la sensibilité à la cadence. Aucune préférence du propriétaire n’est attribuée.

## Mission et rattachement

- **Agent** · Codex, fabrication et vérification technique en deux passes.
- **ART-017, P2, jalon B** · [Production 2D](../../backlog/04-PRODUCTION-2D.md), statut **En cours** conservé. La question expérimentale est la lecture du tricot et des brins. Les critères généraux de la carte dépassent ce lot.
- **Base** · Témoin et premières expériences à `5036a455130594a9b6f00058c4df2ee3ebe8d3c2`. La branche `codex/jade-hiver-dynamique` a ensuite avancé sur Jade 2.4.2 à `2bbe73aafb266fddff55e201e89f0cfd5488bdab` pour incorporer le dressing déjà livré. L’arbre `jade-modeling` est identique entre ces bases. La relecture des paquets a été renouvelée après cette avance.
- **Révision étudiée** · [Sources, réglages et export](../../../jade-modeling/recherche/hiver-v57/README.md), identifiés par [dix empreintes](../../../jade-modeling/recherche/hiver-v57/empreintes.json). Le MOC3 d’étude commence par `47dd986f31c2`, le témoin par `2719fd399510`. Un seul commit de lot sur la branche dédiée, repérable par ce fichier. Aucune PR ni fusion de l’étude. La branche est à conserver jusqu’à décision et intégration éventuelle.
- **Décision technique** · Employer la même géométrie pour isoler les différences de temps entre les trois propositions. A1 lie les réactions, A2 sépare le ruban du tricot et B sépare en plus ses pointes. B vise ici les brins. La comparaison de deux géométries à cinématique identique reste distincte. La projection élastique est calculée lors de la fabrication. Aucun modèle neuronal ne tourne dans Jade.

## Passe de réalisation

Le CMO de recherche possède 141 objets dessinables et 56 paramètres. La feuille d’hiver contient 16 pièces. Le sélecteur conserve quatre états publics et le neutre de la robe verte. Les groupes initiaux sont conservés dans les trois configurations. Les deux nouveaux bords du ruban se déplacent sans entraîner le motif du pantalon. La chemise peut être réutilisée indépendamment du tricot. Le nœud reste solidaire de la taille. La source publique v57, les autres PSD, le lecteur, le catalogue, les réglages du poste et l’APK sont inchangés.

## Passe de validation distincte

| Critère | Preuve et portée |
|---|---|
| Comparer aux mouvements existants | 6 631 instants par condition répartis sur huit traces, relecture des sommets avec le Core natif installé. Aucun écart relevé entre les 53 paramètres communs. Les clips d’appui sont prescrits. La boucle de repos utilise les courbes d’origine. |
| Conserver la silhouette, les attaches et les autres états | Même ensemble visible et écart de position nul pour les trois états non hivernaux sur une pose chacun. Pas d’inversion sur les configurations statiques testées. Neuf contrôles de couverture au centre de la taille et des hanches, aucun pixel sous le seuil. Contrôle séparé des deux poignets. |
| Charger les propositions sans le montage du film | Trois chargements directs depuis les manifestes générés par `assembler.py`. Cinq textures actives par cas. Écart maximal nul avec les 56 paramètres des 781 instants du geste réservé pour chaque paquet. Deux assemblages de 37 fichiers concordants. Le contrôle historique `verify_assets.py` relève 461 fichiers du manifeste existant, 3 modèles, 101 références et aucune erreur. Il ne couvre pas à lui seul les fichiers d’étude. |
| Permettre le choix du propriétaire | Film local de 53 s, sept plans, 1 590 images. Planche synchronisée de 49 s, 1 470 images. Décodage des deux flux confirmé. Vérification du lecteur par paires sur Edge avec six réponses simulées. Aucun vote réel déduit du test. |
| Assise, deux coiffures en mouvement, gestes complets et changement à chaud | Restent ouverts pour une éventuelle intégration. Pas de preuve de lecture dans VTube Studio, dans le téléphone ou sur un autre humanoïde. |

**Conclusion** · Le lot documente une comparaison L1. ART-017 reste ouverte. La direction artistique appartient au propriétaire. Aucun validateur de clôture n’est désigné. Les résultats, le [protocole et la reproduction](https://github.com/goldaj/vtube-physics-lab/tree/develop/experiments/hiver-v57) sont dans le Lab. L’exécution locale par paires reste distincte de l’application Jade.

## Reprise

Le propriétaire compare d’abord le témoin aux candidats à vitesse normale puis observe les arrêts au ralenti. L’agent en charge du modèle conserve le témoin tant que ce choix reste ouvert. Si une variante est retenue, tester en priorité la cadence du lecteur cible, le paquet cohérent de textures et les raccords du gilet. Une éventuelle migration de l’atlas externe se fait séparément sur le poste. Une future livraison suit le circuit de version habituel avec une seule application.
