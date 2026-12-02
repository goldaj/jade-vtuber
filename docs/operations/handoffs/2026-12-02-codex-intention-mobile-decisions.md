# Anticiper l’expression sur GPT-Live mobile

Le 2 décembre, le propriétaire a demandé d’avancer le visage sans retarder la voix. La réalisation est sur `develop` local, à partir de `2900601`. Le parcours concerne le modèle debout et reprend le suivi des dix intentions de DEV-057. La mesure sur téléphone reste ouverte.

- Les déclencheurs Decisions observent d’abord le texte de l’interlocuteur, puis les premiers mots de Jade si le tour attend encore son intention. L’indication `pending` laisse le choix ouvert. Un choix valide est rattaché à son fragment source, appliqué une fois et journalisé avant diffusion.
- Le lecteur conserve le tirage A/B et la tenue pendant la réplique. Le résultat d’une délégation garde l’intention du dialogue qui l’a produit. Après 700 ms sans décision native à partir du premier texte de Jade, le sélecteur Responses existant sert de secours. La piste WebRTC joue dès son arrivée.
- La recette simulée couvre les dix intentions, un résultat avant sa transcription, une demande remplacée avant toute parole, les doublons, la délégation et le secours. Le signal fournisseur et le gain de latence restent à confirmer après redémarrage de la session de test du propriétaire.

[Contrat Live mobile](../../architecture/LIVE_MOBILE.md#voix-immédiate-et-expression-du-visage) · [Journaux de diagnostic](../reference/SESSION-LOGS.md) · [Déclencheurs Decisions](https://developers.openai.com/api/docs/guides/decisions-voice#react-to-transcripts)
