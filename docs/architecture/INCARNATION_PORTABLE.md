# Incarnation portable — DEV-078/079

## Contrat et responsabilités

Identité cognitive, profil vocal et corps restent distincts. `VoiceIdentity` v1 est une description stable en français, indépendante des noms ou IDs de fournisseurs. `classic_voice(settings)` conserve voix/vitesse/DSP, `live_voice(...)` conserve voix réelle et instructions du style configuré. `VoiceCapabilities` distingue les contrôles réellement supportés des souhaits sémantiques. Aucun fallback acoustique implicite ; future recette sur corpus consentis, mêmes intentions, latence, articulation et écoute. Pas de nouvel enregistrement ni d'entraînement.

`BodyCommand` v1 est un vocabulaire sémantique, pas une liste de paramètres Cubism. Le r21 mobile accepte `intent`/`reset` et conserve son arbitre des animations, visibilité et lip-sync. Les commandes indépendantes `gaze`, `gesture`, `posture`, `movement` restent indisponibles. `BodyBackend`/`dispatch_body` testent le refus des capacités absentes, sans produire de modèle 3D. Les transitions client remontent seulement après changement, en JSON privé borné ; `accepted`, `started` (retour du SDK), `not_confirmed`, `idle` et `unavailable` ne sont pas interchangeables. Les états expirent après 90 s, pas de heartbeat ajouté. Ils ne sont jamais une autorisation, une caméra ou une preuve de rendu physique.

## Dépendances et limite

DEV-001 (r21 autonome Windows), ART-015/016 et L2D-01 (initiative volontaire et arbitre complet) restent distinctes et ouvertes. Ne pas réintroduire de maintenance r20. DEV-079 ne crée ni voix locale ni fichier audio ; l'égalité acoustique exige un benchmark réel. Les outils runtime `voice_identity` et `body_state` ne lancent aucun appel fournisseur. En cas d'état inconnu, Jade doit le dire.

## Finalisation DEV-078/079 (29/11/2026)

- La résolution vocale commune `resolve_voice` négocie une version de profil, des capacités explicites et les contrôles indispensables avant la synthèse. Une résolution ne fait aucun I/O ; un adaptateur local doit renvoyer le même profil et les mêmes capacités. Version inconnue, contrôle indispensable absent, changement silencieux d'identité ou capacités incohérentes : refus, aucun second moteur. Le classique et le Live passent par les adaptateurs natifs, avec les paramètres, instructions et DSP antérieurs ; les contrôles natifs de vitesse/pitch et les consignes sémantiques ne constituent pas une mesure acoustique. Les neuf intentions actuelles sont conservées.
- Le contrat corporel v1 refuse un adaptateur incompatible avant dispatch. Une commande valide mais non supportée est indisponible ; une sortie malformée ou une panne après dispatch est inconnue, jamais rejouée. Le r21 mobile vérifie le vocabulaire avant son arbitre existant ; aucune nouvelle commande physique ni voie de contrôle LLM n'est ajoutée. Les rapports restent locaux, volatils et expirent ; plusieurs clients frais signifient un état ambigu (compteurs agrégés, sans ID de navigateur), pas un corps global sélectionné. Les capacités du catalogue restent distinctes de celles rapportées par un client frais unique.

### Protocole de recette indépendant

1. Simuler un adaptateur vocal local avec une version incompatible, des capacités partielles et un profil remplacé : refus avant toute synthèse ; exécuter les neuf intentions avec un adaptateur valide. Comparer les résolutions classique et Live/Friponne aux réglages historiques et vérifier l'absence de fuite d'ID de voix.
2. Doubles 3D : commande de regard prise en charge ; gestes absents, version inconnue, exception, résultat malformé, annulation. Aucun repli implicite. Sur r21, neuf intentions et variantes A/B, préparation/lecture/fondu, lip-sync, arrière-plan, reset et commandes non disponibles ; contrôler les états acceptés/observés et le comportement multi-client/expiration.
3. Recette acoustique future, explicitement autorisée et sur références consenties : utiliser `VOICE_REVIEW_CORPUS` de `live_voice.py` et les neuf intentions ; comparer sur les mêmes textes, à volume comparable, intelligibilité des fins de phrases, débit en mots/minute, stabilité timbrale et expression, latence première syllabe, reprises et artefacts. Noter moteur/version, contrôles réellement supportés et écarts, sans déclarer une équivalence à partir du texte ou des capacités. Pas de génération audio facturée dans ce lot.
4. Recette réelle r21 et 3D éventuelle après disponibilité du matériel et arbitrage ; DEV-001, L2D-01, ART-015/016 et voix dédiée restent distincts. Aucune maintenance r20, aucun Stream Live, perception ou mission activée.

Tests synthétiques ajoutés ; vérifier CI au HEAD. La validation Codex/propriétaire et l'intégration restent distinctes.

**Précision disponibilité :** le rapport v1 accepte le champ additif `capabilities` (liste bornée et validée). Le r21 chargé avec intentions désactivées ne déclare que `reset` ; chargé et activé, `intent/reset`. Un ancien client sans ce champ signale son état mais les capacités restent inconnues, jamais extrapolées du nom du modèle. La visibilité reste un fait rapporté distinct, aucune confirmation de rendu ; en cas de plusieurs clients frais, aucune capacité d'un corps global n'est déduite.
