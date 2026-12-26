# Comparer les contrôles de Jade avec Agent Toolkit

Le profil est facultatif. Il ne fait partie ni du lancement de Jade, ni du paquet Android, ni des vérifications requises sur GitHub. Les tests de Jade fonctionnent sans accès au référentiel commun. Pour les vérifications courantes, conserver les commandes et les critères de Jade.

## Reproduire la comparaison

Base vérifiée sur `develop` à [`cda0aa5`](https://github.com/goldaj/jade-vtuber/commit/cda0aa5469776d69426a6939f84225756183a7fb). Version du référentiel commun **0.11.3**, commit `e5041c177f31f4f46d03eabd664e2c9ba9bf826f`. Utiliser un clone local de confiance contenant ce commit, avec un accès autorisé. Aucun jeton à fournir au script.

Depuis la racine du dépôt complet de Jade, avec son environnement Python 3.11, Git et Node.js disponibles, exécuter dans PowerShell en adaptant le chemin du clone.

```powershell
$env:AGENT_TOOLKIT_DIR = 'D:\chemin\agent-toolkit'
python -B tools/check_toolkit.py
```

Le [contrôle Python](tools/check_toolkit.py) vérifie les empreintes Git de dix fichiers de Jade, avec fins de ligne LF. Il lit les fichiers nécessaires au commit indiqué dans les objets Git locaux et les utilise dans un répertoire temporaire. Aucune mise à jour des clones, aucun appel à un fournisseur, aucune recherche de données privées. Les scripts exécutés et les sources comparées doivent être de confiance. [Comparaison caméra](tools/check_toolkit_ar.cjs) appelée par la commande Python.

Un code de sortie nul confirme les comparaisons ci-dessous. Si le clone ou le commit est indisponible, la commande échoue explicitement. Les tests autonomes restent utilisables. Si une source a changé, relire la modification, actualiser la comparaison et ses tests avant de réviser son empreinte.

## Ce que couvre le profil

| Capacité | Vérification locale | Ce qui reste sous la responsabilité de Jade |
|---|---|---|
| `live2d-generic-tooling` | 16 exports de courbes identiques et neuf verdicts concordants sur paquets fictifs | Assemblage r21, vingt variantes du visage, [six gestes pilotes](jade-modeling/gestures/README.md), fichiers de production et rendu |
| `ar-synthetic-camera` | Cinq images de sol, dix expositions de pièce et poses sur deux configurations | Suivi, échelle, perte et récupération de la pose, caméra réelle |
| `ai-turn-latency-usage` | Sept tours simulés avec fenêtres de 1, 2 et 128 échantillons | Collecte, transport et latence perçue en situation réelle |
| `ai-retrieval-evaluation` | Quatre cas de classement sur résultats fabriqués | Mémoire et recherche effectives, sans lancement de l’expérience |
| `web-asset-duplicate-inventory` | Trois états d’une arborescence fictive | Qualification artistique, droits et suppression éventuelle de doublons |
| `web-pwa-manifest-contract` | Six verdicts synthétiques et contrôle du manifeste actuel, de l’en-tête du splash et des PNG générés en 192 et 512 px | Rendu, écran de connexion et comportement sur téléphone |
| `mobile-apk-release-qa` | Contrôle d’intégrité d’un membre ZIP fictif avec [check_artwork](android/jade/check_delivery.py). Original accepté, absence et altération refusées | Inventaire exact, fichiers privés interdits, association des gestes au modèle, signature et livraison |

Le contrôle complémentaire du manifeste exige les trois déclarations d’icônes avec leurs tailles exactes. Le contrôle historique vérifie seulement une partie de ces déclarations. Aucun fichier APK signé, atelier artistique, appareil ou compte nécessaire. Ne pas déduire une validation matérielle ou une mesure de qualité des modèles à partir de ces résultats.

## Tests autonomes et retour arrière

```powershell
python -B -m unittest discover -s tests -p test_jade_toolkit_profile.py -v
python -B -m unittest discover -s tests -p test_jade_android_delivery.py -v
python -B -m unittest discover -s tests -p test_jade_botanical_ui.py -v
node tests/mobile_ar_lite_core_test.js
```

Les [tests du profil](tests/test_jade_toolkit_profile.py) simulent les erreurs sans lire Agent Toolkit. L’export de prévisualisation omet Android et les deux adaptateurs. Les tests spécifiques au profil y sont ignorés explicitement.

Pour cesser d’utiliser le profil, omettre la commande facultative. Pour le retirer du dépôt, retirer les deux scripts, leur test et leurs références actives dans une modification dédiée. Conserver les témoins historiques, les décisions et les preuves de [la passation](docs/operations/handoffs/2026-12-26-codex-toolkit.md).
