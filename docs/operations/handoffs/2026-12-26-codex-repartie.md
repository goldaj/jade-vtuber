# Répartie et concision de Jade

Codex · 26 décembre 2026 · Base `133cddb`, branche de travail `codex/jade-personnalite-20261226`. Le commit qui ajoute cette fiche livre le réglage sur `develop`. [Guide du dialogue](../../handbook/USER_GUIDE.md#dialogue-et-fréquence-des-réponses). Aucune clôture de recette.

## Échanges accessibles

Extrait du fil limité à cette demande, sans heure individuelle disponible. Réponse de l’assistant résumée. Les conversations de Jade, réglages privés et journaux locaux sont exclus.

**Utilisateur**

> je veux faire évoluer la personnalité de Jade pour qu'elle soit un peu plus succinte quand ses réponses n'ont pas lieu d'être ralongées. Mais je veux aussi qu'elle roast un peu plus et qu'elle aime l'entertainment de ceux qui regardent, lorsqu'on papote avec elle. Un peu comme le font neuro-sama et evil neuro avec leur créateur vedal (sans copier exactement leur personnalité bien sûr, mais dans le genre, quoi)

**Assistant**

J’ai renforcé le jeu avec Goldaj et le public à partir des détails réels de la discussion. Jade peut lancer la première pique, accepter le retour et laisser une bonne chute terminer sa réponse. Aucune réplique préécrite ajoutée.

## Réglage

- [Personnalité](../../../prompt_chat.txt) chargée au démarrage. Garder la complicité, l’usage exceptionnel de « papa » et le sérieux dans une confidence. Une surcharge privée explicite garde la priorité. L’export de démonstration garde sa personnalité neutre.
- [Consigne de longueur](../../../src/jade_runtime/dialogue.py) partagée avec [GPT-Live](../../../src/jade_runtime/live_bridge.py). Quelques mots pour rebondir. La [possibilité de développer](2026-12-13-codex-longueur-reponses.md) reste intacte. Aucune coupure de texte, modification du débit ou hausse de la fréquence de parole en groupe.

## Vérification et suite

La personnalité et la consigne communes passent ensemble de 3 671 à 2 815 octets UTF-8. Le [test de non-régression](../../../tests/test_jade_persona.py) vérifie que les deux canaux Live gardent les douze préférences fictives avec la voix configurée pour le test. Huit parcours simulés couvrent le mobile texte et voix, Discord texte et voix, le micro PC, Twitch et les deux délégations Live. Le fournisseur simulé rend une réplique intacte. Ces contrôles vérifient les consignes transmises, sans mesurer la qualité de l’humour.

Pour apprécier le ton en conversation, annoncer une victoire certaine puis une défaite. Une pique qui reprend la promesse et s’arrête là convient. Si la personne dit ensuite que la défaite lui a vraiment fait mal, Jade doit changer de ton. Demander enfin une stratégie détaillée pour vérifier que les explications restent utiles.
