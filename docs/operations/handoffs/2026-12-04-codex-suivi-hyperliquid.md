# Suivi Hyperliquid privé — 4 décembre 2026

Le propriétaire autorise Jade à consulter les informations importantes du bot et à en parler sur demande ou de sa propre initiative. Il demande que Jade indique l'âge du dernier relevé disponible. Cette consultation peut se produire au cours d'un échange dans l'application mobile privée, en classique comme en GPT-Live mobile.

## Configuration et utilisation

1. Dans le fichier d'environnement privé de Jade, renseigner `JADE_TRADING_DASHBOARD_URL` avec l'origine HTTPS du tableau de bord Tailscale sur le port 8443. Utiliser uniquement l'origine. Vérifier depuis le poste de Jade que l'accès privé au tableau de bord fonctionne.
2. Relancer Jade depuis sa session habituelle avec le mobile, les outils de dialogue et l'identité propriétaire actifs. Demander dans le chat mobile classique « Jade, quel est le dernier état du bot Hyperliquid ? ».
3. Vérifier le texte de Jade et le relevé qui suit. Comparer les chiffres et l'heure d'observation au tableau de bord. En GPT-Live mobile, poser la même question à voix haute et lire le relevé dans l'onglet Chat. Tester aussi le cas où l'API est inaccessible.

Jade appelle uniquement `GET /api/mainnet/overview`. L'outil lui confirme si le rapport est disponible, si le service est signalé en ligne et l'âge du relevé. Jade peut annoncer cet âge à voix haute. Le relevé chiffré est remis au mobile dans le texte, hors du prompt, de la synthèse vocale, des diagnostics et de la mémoire partagée. Les champs opérateur et identifiants sont écartés. Le relevé n'est conservé par le lecteur que pour la réponse en cours. Les champs absents restent indisponibles. Un service en ligne peut avoir produit son dernier relevé il y a plusieurs minutes.

## Vérification Codex

L'endpoint privé a répondu depuis le PC. Le lecteur a extrait l'âge du relevé et les sections positions et poches. Les tests injectent un relevé ancien et un montant sentinelle. Ils vérifient le rendu dans le chat classique et l'affichage par le canal de contrôle GPT-Live, ainsi que l'absence du montant dans les résultats d'outil, la synthèse classique, les événements vers le fournisseur Live et le journal SQLite Live. La réponse du modèle réel à une demande depuis un téléphone reste à vérifier.
