# Mission : contrôle PyCharm multibranches

- Agent : ChatGPT, 30/11/2026. Décision propriétaire : correctifs sur develop uniquement, pour tester notamment chantier-architectural-jade sans le merger dans develop.
- Point de départ : develop@f0670a700a4af8f3e95df6e786262466f1c10584. Périmètre REC-037 historique conservé ; recette incrémentale : À valider, pas Done.
- Lanceur : toute branche nommée ; HEAD détachée refusée, verrou unique inchangé, mêmes flags/identité privée.
- Config mobile et /control : liste réelle origin sur demande, branche active, changement/mise à jour + restart, restart actif sans fetch, logs. Préservation du choix lors du polling. Le service de secours garde sa page en mémoire.
- Backend : contrôle d'accès inchangé ; validation de ref, fetch exact, plan avant arrêt, contrôle du checkout et de la cible après arrêt, switch sans écrasement, fast-forward sur la cible seulement. Git LFS, Poetry et vérification de disponibilité conservés. Aucun push ni merge interbranche.
- Tests ajoutés : branche quelconque/HEAD détachée, branches distantes réelles, aller-retour sans modifier la source, refus checkout sale/branche divergente, queue concurrente, sélection et requête PWA. Exécution de la suite CI à vérifier ; pas d'essai physique ni d'appel facturé réalisé.
- Recette manuelle : sauvegarder la base privée avant une branche aux migrations différentes ; arrêter Run, pull develop, redémarrer tâche Jade Remote Control et Run, vérifier Config et /control. Tester develop → chantier → develop, SHA, logs, restart actif, échec Git, dossier sale et absence de doublon. Le code de la PWA et un nouveau Run dépendent de la branche ; les branches anciennes doivent recevoir le correctif pour l'UI intégrée et le lanceur. Le parent et /control chargés restent disponibles pendant le switch. Aucun rollback de migration garanti.
- Main et chantier non modifiés. [Guide](../reference/REMOTE-PYCHARM-CONTROL-20261123.md) · [État fonctionnel](../../handbook/BRANCH_STATE.md).
