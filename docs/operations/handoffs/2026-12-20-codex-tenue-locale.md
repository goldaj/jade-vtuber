# Jade 2.3.0 · Menu de tenues du modèle r21

20 décembre 2026 · Codex · ART-017, vue [production 2D](../../backlog/04-PRODUCTION-2D.md), en cours. Travail direct sur `develop` à partir de `eccaa4c`, avec le même paquet Android et la même lignée de signature. Le commit de cette fiche identifie le lot. Aucun changement de `main`.

## Échanges accessibles

Résumé des échanges utiles à l’application. Les horaires individuels ne sont pas tous disponibles. Les dessins personnels, les caractéristiques du poste et les données de connexion sont exclus.

- **Utilisateur** · Valide le volume de la parure retenue et souhaite garder une autre étude en réserve.
- **Assistant** · Livre la parure v52 et vérifie l’offre de mise à jour 2.2.1.
- **Utilisateur** · Fournit ensuite une référence privée. Demande une variante interchangeable disponible uniquement avec son PC. Souhaite un menu trié avec Sous-vêtements juste avant Local. Une formulation sur la connexion contredit le premier critère.
- **Assistant** · Demande de préciser la condition et propose un retour au dernier choix public en cas de perte du PC.
- **Utilisateur** · « Masquer Local si le PC est déconnecté ou le fichier absent ». Autorise la relance de Jade après les tests et les redémarrages de Jade utiles aux interventions suivantes.

## Fonctionnement

La valeur Cubism de chaque tenue publique reste stable. Le menu trie séparément les intitulés en français. La robe verte reste le choix initial. Local apparaît après Sous-vêtements si le serveur privé annonce une matière compatible avec le MOC3 déjà chargé. Le choix reste temporaire. Une déconnexion, une réponse périmée ou la fermeture du premier plan annule le téléchargement et restaure le choix public. La reconnexion ne resélectionne jamais Local. La présentation est relue toutes les 2,2 secondes sur Android et 1,5 seconde sur le Web. Un délai de 5,5 secondes calculé depuis le début de la requête couvre une connexion qui ne répond plus.

`mobile_gateway.py` réserve l’annonce et le transfert au profil propriétaire authentifié. `mobile_local_outfit.py` contrôle la machine, le dossier privé, le dessin et la compatibilité des fichiers compilés. Seule la page de texture nécessaire est envoyée après sélection, en mémoire avec `Cache-Control: no-store`. Les clients vérifient son empreinte et sa taille. Le montage remplace la page 4 et utilise l’état `base` du rig. Il conserve le modèle chargé, les coiffures et les gestes. Les autres choix remettent la texture publique en place. Aucun actif privé n’entre dans les routes des ressources publiques, l’APK, le service worker ou les préférences.

## Installation privée

Depuis la racine de Jade, désigner avec `$profil` le dossier privé du moteur de ce PC. `$dossier` désigne un dossier extérieur au dépôt qui contient le dessin `jade_local.png` et le sous-dossier `Jade_local` avec le manifeste mobile et toutes ses dépendances. Les seuls octets du modèle qui peuvent différer du paquet public sont ceux de l’atlas de tenue. L’atelier du Lab prépare cette variante avec `material`. Contrôler le raccord au préalable suivant les guides Live2D de [remplacement de calques](https://docs.live2d.com/en/cubism-editor-manual/psd-re-import/) et [d’édition des atlas](https://docs.live2d.com/en/cubism-editor-manual/texture-atlas-edit/).

```powershell
python -B -m src.jade_runtime.mobile_local_outfit --private-dir $profil --register $dossier
python -B -m src.jade_runtime.mobile_local_outfit --private-dir $profil
```

Pour changer de matière, préparer un nouveau dossier et ajouter `--replace` à l’inscription après essai. Déplacer `outfit-local.json` hors du profil actif suspend la proposition. Après changement du modèle public, vérifier la compatibilité et reconstruire au besoin. L’inscription est locale à la machine. Un serveur sans inscription conserve les choix publics.

## Vérification et limites

La mise à jour privée 2.2.1 vers 2.3.0 a été installée sur Android 13 isolé. L’identifiant du paquet, le certificat, l’UID et la date de première installation sont restés identiques. Les deux versions ont démarré. Le paquet candidat contient les 37 fichiers publics r21 attendus. Son contrôle n’a retrouvé ni fichiers personnels ni transport de test.

La première passe GitHub a signalé un échec du test de geste sur le micro sans session active. Le client Web appelait la minuterie du dressing même lorsqu’elle n’avait pas démarré. Après correction dans le client, les 31 commandes JavaScript distinctes des deux workflows passent localement, sans modification du test. Le client Android natif n’embarque pas ce script.

- **Code** · `JadeSession`, `LocalOutfit`, `Avatar` et `SettingsPage` dans le client Android. Chargeur, rendu et menu de `mobile_web`. Le catalogue de l’atelier réserve l’identifiant `local` sans renuméroter le sélecteur. Le validateur de PNG est partagé avec le lecteur d’image, dont les plafonds restent inchangés.
- **Passerelle** · `tests/test_jade_local_outfit.py` utilise une application locale de test, une identité fictive et des échantillons synthétiques. Couvre le contrôle d’origine, les fichiers absents ou remplacés, le changement de poste, l’atlas invalide, le modèle incompatible et l’absence de stockage HTTP. Le test de traitement de l’image originale ne transmet jamais celle-ci.
- **Web** · `tools/jade_r21_outfit_qa.py` vérifie les changements rapides, le paramètre, les 28 maillages concernés et la restauration des choix. Avec `--local-profile` et un dossier de sortie privé, contrôle supplémentaire sur WebGL du même modèle, des coupures et du retrait de la variante, des réponses tardives, de la mauvaise empreinte et du rechargement. Pas de connexion à un compte pendant cette recette.
- **Android** · Émulateur Android 13 isolé, sans réseau externe. Essai avec un transport de test distinct, les classes de la scène, le rig et les écrans de Jade. Le PC envoie la page en mémoire. Les captures privées confirment les quatre choix, les deux coiffures, la disparition de Local, le retour aux trois tenues publiques, le rejet d’une page altérée, le retour du premier plan et le dernier choix après une réponse tardive. Le transport de test est absent de la version distribuée. Un contrôle séparé vérifie aussi la liste exacte des fichiers r21 et refuse les sources locales à l’assemblage de la livraison.
- **Passe distincte** · Le choix temporaire a été vérifié en retirant l’offre, en interrompant la connexion simulée et en sélectionnant une robe avant la fin d’un téléchargement. Les deux coiffures et le retour à l’état public sont conservés. Une recette logicielle ne vaut pas validation du téléphone réel.
- **Suite** · [Guide utilisateur](../../handbook/USER_GUIDE.md#choisir-une-tenue) et [livraison privée](../../../android/jade/README.md#publier-une-mise-à-jour-privée). La recette complète des animations et l’essai sur un autre humanoïde sont différés à la demande du propriétaire. Aucune clôture de la carte composite ART-017.
