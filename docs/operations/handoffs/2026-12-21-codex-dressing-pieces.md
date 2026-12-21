# Jade 2.6.0 · Composer une tenue pièce par pièce

## Échanges accessibles

Suite des [essayages sur la scène 2D](2026-12-21-codex-essayages.md) le 21 décembre 2026. Message de ce fil, sans horaire individuel disponible. Les autres conversations, références personnelles, journaux de diagnostic et textures privées ne figurent pas dans cet extrait.

**Utilisateur**

> Je veux la séparation de chaque haut, chaque bas, chaque vêtements, et pouvoir additionner les bijoux sans sélectionner l'un ou l'autre ou les deux, je veux qu'on puisse les additionner manuellement.
> En fait comme un personnage de rpg où une zone est réservée à un article, mais je peux avoir des articles dépareillée par zone.
> Alors ne commence pas à me changer l'interface pour mettre des carrés façon rpg, je te parle juste du principe. L'interface est très bien là comme ça.
> Mais par exemple je veux pouvoir choisir le pull, en culotte, avec des bottines et des boucles d'oreilles

**Assistant, réponse résumée**

Conserver les quatre rayons du Dressing. Examiner les raccords du r21 en situation, essayer cette combinaison et vérifier que l’ajout ou le retrait d’une broche préserve les boucles. Donner à Jade une lecture distincte de chaque pièce et de l’article proposé.

**Utilisateur**

> Il faut aussi une description de Local. Chaque modèle Local aura sa description adaptée.
> De plus j'aimerais bien que Jade ait accès aux visuels réels de chaque tenue pour mieux se projeter dans ce qu'elle porte réellement plutôt qu'une simple description texte.

**Assistant, réponse résumée**

Associer une fiche à la variante active et consulter le rendu des vêtements à la demande dans les conversations classiques et les délégations Live.

**Utilisateur**

> attention à surtout ne pas modifier l'image du Local réel par une autre image. Surtout pas

**Assistant, réponse résumée**

Conserver le dessin et l’atlas réels à l’identique et comparer les empreintes. Garder la description et les vues de consultation dans le profil privé, à part des fichiers du modèle.

**Utilisateur**

> je vois que tu affiches cette image dans ta reflexion, alors que ce n'est pas Local, ça. Ca n'existe même pas

**Assistant, réponse résumée**

Le premier PNG consulté était une étude annexe. Il a été écarté. La vérification part de l’enregistrement du profil et de la page réellement servie. Seule cette dernière permet de représenter Local. La fiche du PC reste hors Git.

**Utilisateur, demandes successives résumées**

Supprimer entièrement le dessin annexe. Précisions successives sur le nom à garder, d’abord avec un tiret puis une faute de frappe, enfin « jade_local qu'on garde. Pardon. »

**Assistant, réponse résumée**

Suppression du seul fichier annexe demandé sur le poste. Les empreintes des 100 autres fichiers contrôlés, inscription comprise, sont restées identiques. La source enregistrée, le modèle et la texture du PC sont inchangés.

## Périmètre

Suite de DEV-044, ART-017 et REC-071 sur la base de `develop@800a3ac`. La décision sur le cumul des bijoux remplace le sélecteur exclusif de la version 2.5.0. Le [guide Cubism](https://docs.live2d.com/en/cubism-editor-manual/inspector-palette/) décrit l’opacité et l’ordre de dessin utilisés pour superposer les articles du r21.

## Fonctionnement retenu

- Le r21 garde les quatre rayons sur l’image. **Tenue** ouvre **Ensembles**, **Hauts**, **Bas** et **Détails**. Les deux parties de chaque robe, le pull, le pantalon, les éléments de parure et la variante compatible sont indépendants. Le gilet, la ceinture et les collants se superposent. Le pantalon cache les collants.
- Le dernier ensemble fournit les chaussures et bijoux automatiques. Changer de haut ou de bas garde les autres choix. Toucher un bijou ajoute ou retire uniquement cet article. Les clients lisent les anciennes valeurs de bijoux. Les associations manuelles de la 2.6.0 utilisent des listes. Config conserve son raccourci vers les ensembles et affiche « Tenue personnalisée » si nécessaire.
- La coche indique le choix actif et le cœur une proposition. Proposer une pièce déjà portée dans **Détails** ou **Bijoux** suggère de la retirer. Sur Android le téléphone attend la présentation réelle de l’image avant de la déclarer. Les commandes gardent le cadrage temporaire et le micro unique. Sur une scène basse en paysage, les deux panneaux se placent côte à côte.
- `mobile_web/dressing.js` et `JadeDressView.java` trient les calques du r21 et relisent les déformations du modèle animé. La maille et la taille de flanelle s’élargissent sans gilet. Une couture resserrée au rendu cache le rubis peint sous la broche. Les matières de Local et de la parure publique restent sur deux pages distinctes. Ni textures ni source Cubism modifiées.

## Préparer les rendus sur le PC

Utiliser le profil privé déjà associé à Jade, le SDK Web installé pour le r21 et les dépendances `avatar` et navigateur du poste. Les commandes suivantes utilisent des variables PowerShell locales. `$python` est le Python de Jade, `$profil` le dossier privé du moteur, `$sdkWeb` le dossier du lecteur Cubism et `$chromium` l’exécutable de Chromium. Partir de la racine du dépôt.

1. Contrôler le profil existant avec `& $python -m src.jade_runtime.mobile_local_outfit --private-dir $profil`. Garder l’inscription et la source existantes. Pour une nouvelle création uniquement, suivre [l’inscription privée](2026-12-20-codex-tenue-locale.md#installation-privée) et vérifier le rendu du modèle enregistré.
2. Préparer hors Git un JSON UTF-8 avec trois chaînes non vides de 320 caractères maximum par champ. `outfit` décrit l’ensemble, `top` le haut et `bottom` le bas de ce dessin précis. Relire le rendu de référence pour identifier les détails. Renseigner la fiche avec `& $python -m src.jade_runtime.mobile_local_outfit --private-dir $profil --description $fiche`. La clé de la fiche vient de l’empreinte de l’original. Si on change d’original sans ajouter sa fiche, la description précédente n’est jamais héritée.
3. À chaque changement du modèle, de la texture inscrite ou des règles de rendu, lancer `& $python tools/jade_r21_lookbook.py --private-dir $profil --sdk-dir $sdkWeb --chromium $chromium`. Le navigateur hors ligne charge le même r21 depuis la boucle locale. Il lit la page inscrite en mémoire. Les calques sont dédupliqués par ordre, matière, coiffure, coupe et couleur. Le programme contrôle des rendus directs avant de remplacer atomiquement `wardrobe/r21.zip` dans le profil. Ne jamais copier ce dossier dans le dépôt, une galerie publique ou un APK.
4. Si l’archive manque, si son format ne correspond plus, ou si la matière locale a changé, ne pas inventer d’apparence. Une fiche valide reste utilisable. Relancer l’export puis réessayer la lecture. Les images du portrait, du téléphone et les illustrations préparatoires ne sont pas des sources de remplacement.

## Dialogue

`wardrobe.py` normalise les articles portés et calcule une copie de la proposition, avec l’action d’ajout ou de retrait. `body_contract.py` conserve la portée du fil mobile et la distinction entre écran visible, dernier affichage, absence et désaccord. Le téléphone rapporte seulement des identifiants. Le PC recompose les vues JPEG 384 × 736 en pose neutre. Un changement de pose, l’éclairage d’une pièce et le cadrage du téléphone ne figurent pas sur ces planches.

Pour un avis visuel, Jade appelle `jade_runtime_action` avec `operation=body_state`, `target=dressing`, `offset=0` et `value` vide. Les autres sélections sont [documentées dans le guide technique](../../handbook/TECHNICAL.md#rendus-de-référence). La réponse d’outil conserve le texte, puis joint chaque image à sa légende dans Responses. Le service de dialogue peut donc recevoir un rendu de Local lorsqu’il est consulté. Le PC n’envoie ni planche de textures ni fichier de travail. Les images ne sont pas jointes à la consultation ordinaire d’état. Le journal de session, les pages et le budget de contexte gardent le texte et les mesures. Les pixels restent hors de l’historique. GPT-Live délègue la lecture au même client que le dialogue classique.

## Contrôles et limites

- **Intégrité de Local.** Après suppression du seul dessin annexe demandé sur le poste, l’original inscrit, sa matière et les 100 fichiers contrôlés, inscription comprise, gardent leurs empreintes. La pose Local complète rendue par WebGL est identique pixel par pixel à celle obtenue en affectant toute la page d’origine. Elle diffère bien de la tenue publique. L’export refuse de remplacer la galerie si cette comparaison échoue.
- **Essayages sur le Web.** `tools/jade_r21_outfit_qa.py` a contrôlé 416 sélections, une rafale de 32 changements, 48 maillages et la restauration de la dernière composition publique. Essais de Local complet et partiel, indisponibilité, empreinte erronée, propositions, rechargement et passage en paysage. Le plus grand écart d’opacité mesuré est inférieur à 0,000001. Le contrôle de cohérence a révélé une ancienne borne de génération dans `tools/jade_r21_outfits.py`. Après correction, le générateur a confirmé que les catalogues sont à jour.
- **Android.** Sur émulateur Android 13 isolé avec transport de test, essais tactiles en portrait, en plein écran et en paysage. Essai du pull, de la culotte sauge, des bottines et des boucles. L’ajout de la broche, son retrait puis sa proposition immédiate ont gardé les boucles. Une rotation a brièvement étiré l’image avant le redimensionnement de la surface. Contrôler la transition sur le téléphone. Les captures des articles publics sont dans le rapport local `Jade-Dressing-2026-12-21/2.6.0`.
- **Images pour Jade.** Pour les cinq matières, la galerie contient 6 400 sélections obtenues avec 101 calques partagés. Sur 14 compositions comparées à des rendus directs, l’écart moyen maximal avant JPEG est de 0,029 sur 255 par canal. Ce contrôle par échantillons complète celui des sélections. Les positions animées n’ont pas toutes été examinées.
- **Dialogue.** Le SDK installé et un transport HTTP simulé ont vérifié le contenu des requêtes pour le mobile, les deux canaux Discord, le micro, Twitch, la console et le serveur local. Vérification des paires porté/proposé et du catalogue, des images lisibles, des légendes et du budget, sans appel payant. Les tests de délégation Live passent par le même outil. Voir les [résultats d’outils multimodaux](https://developers.openai.com/api/docs/guides/function-calling/) et [entrées image](https://developers.openai.com/api/docs/guides/images-vision/) de Responses.

**À valider dans REC-071** sur le téléphone mis à jour. Porter deux bijoux, proposer d’en retirer un et demander à Jade ce qui changerait. Comparer ensuite les avis dans le Chat et en Live. Essayer un mélange de pièces Local et publiques, rouvrir l’application et vérifier la reprise de la composition publique. L’installation physique et le contenu d’une réponse réelle restent à confirmer. Les chantiers plus larges DEV-044 et ART-017 restent ouverts.
