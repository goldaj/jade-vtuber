# Suivi Hyperliquid privé — 4 décembre 2026

La décision actuelle sur la diffusion des données et la recette se trouvent dans [Parité entre les canaux et les modes](#parité-entre-les-canaux-et-les-modes). Les premières sections décrivent les versions précédentes.

Le propriétaire autorise Jade à consulter les informations importantes du bot et à en parler sur demande ou de sa propre initiative. Il demande que Jade indique l'âge du dernier relevé disponible. Cette consultation peut se produire au cours d'un échange dans l'application mobile privée, en classique comme en GPT-Live mobile.

## Configuration et utilisation

1. Dans le fichier d'environnement privé de Jade, renseigner `JADE_TRADING_DASHBOARD_URL` avec l'origine HTTPS du tableau de bord Tailscale sur le port 8443. Utiliser uniquement l'origine. Vérifier depuis le poste de Jade que l'accès privé au tableau de bord fonctionne.
2. Relancer Jade depuis sa session habituelle avec le mobile, les outils de dialogue et l'identité propriétaire actifs. Demander dans le chat mobile classique « Jade, quel est le dernier état du bot Hyperliquid ? ».
3. Vérifier le texte de Jade et le relevé qui suit. Comparer les chiffres et l'heure d'observation au tableau de bord. En GPT-Live mobile, poser la même question à voix haute et lire le relevé dans l'onglet Chat. Tester aussi le cas où l'API est inaccessible.

Jade appelle uniquement `GET /api/mainnet/overview`. L'outil lui confirme si le rapport est disponible, si le service est signalé en ligne et l'âge du relevé. Jade peut annoncer cet âge à voix haute. Le relevé chiffré est remis au mobile dans le texte, hors du prompt, de la synthèse vocale, des diagnostics et de la mémoire partagée. Les champs opérateur et identifiants sont écartés. Le relevé n'est conservé par le lecteur que pour la réponse en cours. Les champs absents restent indisponibles. Un service en ligne peut avoir produit son dernier relevé il y a plusieurs minutes.

## Vérification Codex

L'endpoint privé a répondu depuis le PC. Le lecteur a extrait l'âge du relevé et les sections positions et poches. Les tests injectent un relevé ancien et un montant sentinelle. Ils vérifient le rendu dans le chat classique et l'affichage par le canal de contrôle GPT-Live, ainsi que l'absence du montant dans les résultats d'outil, la synthèse classique, les événements vers le fournisseur Live et le journal SQLite Live. La réponse du modèle réel à une demande depuis un téléphone reste à vérifier.

## Réponses détaillées par actif

Le propriétaire précise que Jade doit pouvoir utiliser les chiffres elle-même, notamment les positions, le PnL, les valeurs par actif, les stratégies retenues et l'état du bot. Cette version donne au modèle classique un relevé structuré après vérification de l'identité mobile, y compris pour une question déléguée par GPT-Live.

- Les lectures du tableau de bord couvrent le relevé principal et la révision facultative des poches. Les sections distinguent les données de compte, les positions et protections, les résultats réalisés et latents, les frais et le financement, les signaux, les clôtures disponibles, le capital et les stratégies et limites par actif. Les champs manquants restent indisponibles. L'histoire est limitée à la couverture du bot.
- L'API Info publique de Hyperliquid fournit le prix médian du contrat exact. Cette lecture utilise le DEX sans compte ni identifiant client. L'heure de réception de ces prix est distincte de l'âge du relevé de compte.
- La réponse détaillée est rendue dans le chat mobile privé, en classique et via la délégation Live. La voix donne l'état du bot et l'âge du relevé. La dernière génération reprend ces chiffres avec `store=False` et sans outils. Le tour chiffré est exclu de l'historique de Jade, de la curation et des traces détaillées des réponses. Le journal de délégation conserve son statut technique. Les données d'administration sensibles sont filtrées à la source.

Sur le mobile privé, demander par exemple « Le bot est-il en ligne ? Donne-moi la position BTC, son PnL latent, sa stratégie, et la cotation du contrat. » Comparer les chiffres au tableau de bord et vérifier que Jade distingue les positions fermées, les zéros et les champs inconnus.

## Parité entre les canaux et les modes

Le propriétaire indique que le portefeuille est public et autorise Jade à annoncer ouvertement ses chiffres dans la conversation en cours. Les mots de passe, les jetons et les secrets restent privés. Les lectures continuent à passer par le tableau de bord configuré sur le poste, et le formateur transmet uniquement les champs du portefeuille, des stratégies et de la santé du bot.

Les traces de l'ancienne version confirment que GPT-Live avait bien déclenché la lecture et que le modèle de délégation avait reçu les données. Le code envoyait au moteur vocal une phrase avec l'état et l'âge du relevé. Le détail partait dans un événement de chat séparé. La voix a parfois omis le renvoi vers ce chat. La recette précédente vérifiait séparément ces deux livraisons.

Le détail fait maintenant partie de la réponse ordinaire de Jade. Le même outil est accessible aux modes desktop, mobile, Discord, Twitch et HTTP local quand ces canaux sont configurés. GPT-Live mobile et Discord relisent les chiffres qu'ils reçoivent par la délégation habituelle. Le texte et la synthèse classique utilisent la même réponse. Les règles normales de transcription et d'historique du canal s'appliquent à ces données publiques.

La recette vérifie l'outil sur chaque source, la valeur détaillée dans les réponses déléguées mobile et Discord, l'affichage et la synthèse des réponses classiques, et la poursuite d'une lecture après une phrase d'attente sur le vocal progressif. Les tests de source vérifient que l'âge du dernier relevé est conservé et que les champs d'authentification sont écartés.

## PnL global du compte

À la demande de l'utilisateur, le champ `account.total_net_pnl` reprend le PnL affiché en haut du tableau de bord. En mode poches, il utilise le total USDC de `pocket_control.display_net_pnl_usdc`, daté à la valorisation des poches. Le calcul du bot exclut les flux d'apports et de retraits et tient compte de l'épisode BTC repris à l'ouverture des poches. La somme brute `net_pnl_usdc` reste la source de compatibilité des versions qui ne publient pas la clé `display_net_pnl_usdc`. Une valeur explicitement nulle reste indisponible. Le PnL réalisé sur la fenêtre d'observation demeure un indicateur séparé.

Demander « Quel est le PnL net global de tout mon compte Hyperliquid et de quand date sa valorisation ? ». Vérifier le total, la devise et la date au regard de l'en-tête du tableau de bord. L'outil peut cibler uniquement le compte avec `target=account` et garde le total disponible dans une lecture par actif.
