# Longueur des réponses de Jade

Développement Codex sur `develop` depuis `e8e2f20`. Cette évolution prolonge la [recette du contexte](../../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré). REC-057 reste à valider en conversation. La branche `main` reste inchangée.

## Échanges accessibles

Extraits du fil courant du 13 décembre 2026 limités à cette évolution. Les heures individuelles ne sont pas disponibles. Le [journal précédent](2026-12-13-codex-contexte.md#échanges-accessibles) couvre le chantier de contexte. Les informations privées, les journaux bruts et les dialogues de Jade sont exclus.

- **Utilisateur** — « j'aimerais que Jade puisse me faire des messages jusqu'à 2 fois plus longs que ce qu'elle fait aujourd'hui. Quitte à payer plus de tokens par requête. Par contre je veux qu'elle ne parle plus que quand c'est nécessaire, pas qu'elle me fasse un pavé à chaque fois. »
- **Assistant** — « Je vais vérifier ce qui limite aujourd’hui les réponses de Jade à l’écrit et en vocal, puis doubler la longueur disponible quand le sujet le mérite. Je garderai les réponses courtes par défaut. »

## Décision

L’ancienne consigne limitait les explications à 3 à 5 phrases et environ 120 mots. Elle concernait le dialogue classique et les délégations. Le Live natif n’avait pas cette limite chiffrée. Les deux voies reçoivent désormais la même consigne dans `dialogue.py` et `live_bridge.py`. Jade choisit le niveau de détail d’après le sens de la question, avec une ou deux phrases en général et jusqu’à environ 240 mots si nécessaire. Les préférences supervisées, la prise de parole en groupe et la vitesse restent inchangées.

Le [budget de contexte](../../architecture/GESTION_CONTEXTE.md#les-budgets-du-dialogue) garde son plafond total. Le plafond de sortie du dialogue classique et des délégations double. La réserve supplémentaire peut revenir aux entrées indispensables. Une variable `JADE_MAX_COMPLETION_TOKENS` déjà renseignée garde priorité. Le coût et le délai peuvent augmenter quand la réponse est plus longue.

## Contrôles de recette

Contrôle Codex du 13 décembre 2026 sous Windows sur le lot préparé depuis `e8e2f20`. Les trois passes locales ont réussi, avec 196 tests distincts sur le dialogue, le contexte, la personnalité, le Live, les connecteurs, la synthèse et la lecture. La vérification technique couvre le transport et les instructions. Le ressenti et la pertinence restent à apprécier en conversation.

- Les essais avec fournisseur simulé vérifient la consigne partagée, la réponse courte et la restitution de 240 mots accentués en un tour, y compris le découpage d’une délégation. Ils ne mesurent pas la longueur choisie par le vrai modèle.
- Les 48 combinaisons de charge ont conservé la question et les six outils sur mobile, Discord écrit et vocal, micro, Twitch et HTTP local. La simulation croise 120 échanges, deux volumes de consignes, le compteur local ou son estimation et des plafonds de sortie de 4 096 et 8 192. La comparaison entre 2 048 et 4 096 a gardé 22 messages avec le profil de recette sur mobile et Discord vocal.
- Les trois variantes d’ouverture du profil de recette, mobile et Discord avec ou sans propriétaire, restent sous les plafonds Live. La consigne de longueur, les préférences et la voix étaient présentes.
- En synthèse classique, 135 secondes simulées à 24 kHz mono donnent 6 480 044 octets WAV. Les deux secondes supplémentaires prévues pour le traitement restent compatibles avec la limite mobile. Twitch écrit envoie les parties successives au rythme existant et s’arrête si la connexion change.

À vérifier en situation réelle sur mobile et Discord selon [REC-057](../../backlog/02-RECETTE.md#rec-057--contexte-et-rappel-pondéré). Le réglage en mots est indicatif, un délai réseau ou un débit particulièrement lent peut encore interrompre la restitution. Aucun appel de test facturé ni enregistrement micro.
