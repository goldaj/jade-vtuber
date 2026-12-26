# Sous-titres en retard dans les conversations Live

Lot REC-066, `develop` à partir de `6b8ba8d`. Le commit qui ajoute cette fiche livre le correctif. Android 2.9.2, code 31, et salon Web. Les gestes de la [2.9.1](2026-12-26-codex-gestuelle.md) sont conservés.

## Échanges accessibles

Extrait du 26 décembre 2026. Message utilisateur reproduit tel quel, sans heure disponible. Réponses de l’assistant résumées. Les journaux bruts, les contenus vocaux, les échanges privés de Jade et les identifiants sont exclus.

**Utilisateur**

> Ok je valide. Par contre je vois que les sous titres sont désynchro, en retard par rapport à la parole. Même pas mal en retard

**Assistant**

J’ai conservé la gestuelle validée. J’ai comparé les repères temporels des fragments avec leur traitement par le serveur, reproduit le blocage sur disque et séparé l’affichage de la sauvegarde. J’ai également vérifié la reprise de parole après une pause et la disparition des sous-titres.

## Diagnostic

WebRTC transporte déjà la voix quand le serveur reçoit le texte. Le serveur attendait, pour chaque fragment, le contrôle du profil puis la transaction SQLite avant de publier le texte et de recevoir le fragment suivant. Sur la session étudiée, un intervalle entre l’observation d’un fragment et la trace de progression atteignait 3,64 s. Des fragments espacés d’environ 200 ms s’accumulaient. Les pauses modifient la relation entre les horloges. Ces traces ne mesurent pas la synchronisation à l’écran.

Android relançait aussi le minuteur calculé sur la longueur de la réponse entière à chaque mise à jour. Un simple retour de lecture pouvait ainsi réafficher un ancien texte jusqu’à 21 secondes. Dans le salon Web, une phrase reprise dans le même segment pouvait encore être étalée sur le silence précédent.

## Correctif et limites

- `live_runtime.py` active les écritures groupées de `live_bridge.py` pour le Live mobile. L’envoi des segments filtrés suit la réception du texte. Une seule transaction écrit à la fois et le lot en attente est limité à 64 événements. Si ce dernier se remplit entièrement, le lecteur attend pour préserver les données. Un arrêt brutal du processus peut perdre les fragments encore en mémoire avant validation de la transaction.
- L’identité, les plafonds, la déduplication et la confidentialité restent contrôlés. Les outils attendent l’enregistrement de leur demande, y compris les fragments tardifs. La clôture attend le dernier lot avant la consolidation de l’historique. `live_sessions.py` conserve le relevé de durée cumulée le plus récent pendant une écriture et traite le bilan final séparément.
- `JadeSession.java` et `LiveCaption.java` suivent le dernier texte de Jade. Le délai de 1,5 s repart sur le texte nouveau ou la voix audible. Les révisions anciennes et les accusés de lecture identiques ne réaffichent plus la phrase. La zone de cinq lignes, le Dressing et la lecture classique restent en place.
- `mobile_web/captions.js` suit le groupe de mots suivant quand le texte progresse pendant la lecture. Une réponse complète reçue d’un seul bloc conserve le rythme du lecteur. Aucun tampon audio supplémentaire, aucun nouvel appel au modèle.

## Vérification distincte

- Avant correction, le premier texte n’atteignait pas le canal du téléphone durant le blocage simulé. Après correction, les quatre fragments passent pendant le blocage et sont enregistrés une fois, dans l’ordre. `tests/test_live_runtime.py` couvre aussi une écriture de télémétrie lente et la séparation entre texte immédiat et exécution d’une action.
- Relecture locale à cadence réelle des seuls rôles et repères des 199 fragments, avec des mots de substitution. Une commande hors transcription est exclue et testée séparément. Avec la journalisation active et une attente de 3,64 s injectée dans une écriture, 8 fragments passent pendant cette attente et 199 sur 199 sont enregistrés dans l’ordre. Pour les 171 fragments de Jade, du canal fournisseur simulé à la file de sortie du serveur, médiane 2,09 ms, 95e centile 3,22 ms, maximum 9,61 ms sur cet essai. Le fournisseur réel, le réseau et le rendu Android restent hors mesure.
- Le test Web du même segment après une pause échouait sur la phrase précédente et passe dans `tests/mobile_live_app_test.js`. Les 25 suites JavaScript et les 14 programmes Java, dont `LiveCaptionTest`, passent. La compilation Android sans signature réussit. Les contrôles Python ciblés portent sur le pont, le gestionnaire de sessions, le fournisseur simulé, la voix, les expressions, les montants cumulés et la livraison Android.

## Recette sur téléphone

[REC-066](../../backlog/02-RECETTE.md) reste à valider. Vérifier la révision du serveur et l’installation de la 2.9.2 séparément. Activer les sous-titres, faire parler Jade au moins 30 secondes, demander une seconde réponse après une pause puis l’interrompre. Contrôler le premier mot, la progression de la phrase, la dernière syllabe audible, l’effacement et la reprise sans ancienne ligne, y compris dans le Dressing. Vérifier la lecture classique en comparaison. Aucune installation ni validation sur le Redmi n’est attestée ici.
