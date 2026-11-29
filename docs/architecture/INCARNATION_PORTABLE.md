# Incarnation portable — DEV-078/079

## Contrat et responsabilités

Identité cognitive, profil vocal et corps restent distincts. `VoiceIdentity` v1 est une description stable en français, indépendante des noms ou IDs de fournisseurs. `classic_voice(settings)` conserve voix/vitesse/DSP, `live_voice(...)` conserve voix réelle et instructions du style configuré. `VoiceCapabilities` distingue les contrôles réellement supportés des souhaits sémantiques. Aucun fallback acoustique implicite ; future recette sur corpus consentis, mêmes intentions, latence, articulation et écoute. Pas de nouvel enregistrement ni d'entraînement.

`BodyCommand` v1 est un vocabulaire sémantique, pas une liste de paramètres Cubism. Le r21 mobile accepte `intent`/`reset` et conserve son arbitre des animations, visibilité et lip-sync. Les commandes indépendantes `gaze`, `gesture`, `posture`, `movement` restent indisponibles. `BodyBackend`/`dispatch_body` testent le refus des capacités absentes, sans produire de modèle 3D. Les transitions client remontent seulement après changement, en JSON privé borné ; `accepted`, `started` (retour du SDK), `not_confirmed`, `idle` et `unavailable` ne sont pas interchangeables. Les états expirent après 90 s, pas de heartbeat ajouté. Ils ne sont jamais une autorisation, une caméra ou une preuve de rendu physique.

## Dépendances et limite

DEV-001 (r21 autonome Windows), ART-015/016 et L2D-01 (initiative volontaire et arbitre complet) restent distinctes et ouvertes. Ne pas réintroduire de maintenance r20. DEV-079 ne crée ni voix locale ni fichier audio ; l'égalité acoustique exige un benchmark réel. Les outils runtime `voice_identity` et `body_state` ne lancent aucun appel fournisseur. En cas d'état inconnu, Jade doit le dire.
