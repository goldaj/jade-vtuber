# Jade 2.4.1 · Navigation et apparence

## Échanges accessibles

Fil du 21 décembre 2026. Les extraits ci-dessous conservent les demandes et les décisions accessibles. Pas de reconstitution des horaires individuels, des réponses absentes ou des données de configuration.

**Utilisateur**

> On inverse les menus Rappels et Chat
>
> On masque l'ancien Modèle de Jade dans le menu de sélection du modèle. On le laisse dans le code, mais on masque complètement l'option de changement de modèle
>
> La coiffure aux cheveux long ne s'appelle plus Classique, mais "Longs ébouriffés"
>
> La coiffure Carré long fleuri, s'appelle maintenant "Carré fleuri"
>
> La tenu Gilet Sauge et flanelle s'appelle maintenant "Cozy hiver"

**Utilisateur, suite résumée.** Une fois ces changements terminés, présenter trois propositions graphiques d’un dressing étroit, intimiste, sans fenêtre et avec une seule lampe, dans le style de la chambre. Attendre la validation de la pièce avant de la développer.

**Assistant, synthèse.** Harmoniser Android, le salon Web et les indications données à Jade. Conserver les identifiants de coiffure et de tenue. Prévoir le cas d’un ancien choix de modèle enregistré. La pièce reste hors du lot logiciel.

## Périmètre

DEV-044, REC-055 et ART-017. Départ de `develop@385dfeb`. Les validations des fonctions plus larges de ces cartes restent distinctes.

## Livraison

- Android 2.4.1 (15), `JadeActivity`, `SettingsPage` et `JadeSession`. Les identifiants des onglets et des raccourcis ne changent pas. Une ancienne préférence de modèle est ignorée au démarrage. Le r20 reste dans les sources.
- Salon Web, `salon.html`, `avatar-models.js` et `avatar.js`. Même ordre **Accueil · Chat · Rappels · Config**. Le modèle ne figure plus dans les choix. Une préférence r20 est remplacée dès que le catalogue r21 est utilisable. Le repli technique est conservé en cas de panne de chargement.
- Les coiffures `classic` et `floral-long-bob` deviennent **Longs ébouriffés** et **Carré fleuri**. Les indications de `runtime_actions.py` et `live_bridge.py` sont alignées. **Cozy hiver** remplace le nom du gilet dans `tenues/hiver.json` et `patron.json`. Le générateur propage le libellé aux deux clients. Aucun dessin, mouvement ni fichier de modèle n’a changé.
- La révision de référence est celle qui ajoute cette passation à `develop`. Le suivi des contrôles distants est attaché à cette révision dans GitHub Actions.

## Revue et vérifications du 21 décembre

Codex a relu séparément la correspondance entre icônes, libellés et destinations, les préférences persistantes et les sources du catalogue. Vérifications locales sous Windows, sur la version de cette passation.

- Compilation Android et neuf contrôles Java réussis. Sept scripts Node couvrent les modèles, le cycle de vie, le Live, la configuration, les préférences et les gestes sur la scène et l’avatar.
- 33 tests Python ciblés et 56 sous-tests réussis, dont la délégation des coiffures en Live mobile et Discord. `verify_assets.py` valide 461 fichiers. `jade_r21_outfits.py` ne réclame aucune régénération.
- `tools/jade_r21_outfit_qa.py` sur Chromium, 393 × 873, avec le vrai r21. Contrôle du menu, des deux coiffures avec les quatre tenues publiques, de 32 changements rapides et de la restauration après rechargement. Aucun échec. La capture de Config confirme les intitulés et l’ordre des onglets.

**À vérifier sur téléphone.** Installer 2.4.1 par-dessus la version précédente, vérifier la conservation de l’association, de la tenue et de la coiffure, puis ouvrir Chat et Rappels. Aucun essai vocal réel ni installation sur téléphone ne sont revendiqués ici.
