# Se connecter à Jade avec Authenticator

**Application Android native** · Le [jumelage du téléphone sur le PC](../../android/jade/README.md) dispense de saisir un code dans Jade. La procédure Authenticator ci-dessous concerne le navigateur. Les deux accès se révoquent séparément. Pour les prochaines versions, [autorise Jade à installer ses mises à jour](../../android/jade/README.md#mises-à-jour-depuis-jade). Cette autorisation Android est indépendante du jumelage.

**Une seule association sur le PC suffit pour ouvrir le salon depuis le téléphone.** Ensuite, Jade doit tourner sur le PC et les deux appareils doivent être sur le même réseau privé Tailscale. Le jeton d’origine et les clients existants restent utilisables. Il n’y a jamais de code à envoyer dans le chat.

## Première association

1. Sur le PC, dans le dossier du projet, ouvre [Jade-Authenticator.cmd](../../Jade-Authenticator.cmd). Choisis **Associer Authenticator**. Le QR est produit sur le PC, sans service en ligne.
2. Sur le téléphone, ouvre Google Authenticator ou Microsoft Authenticator. Ajoute un compte à partir du QR. Pour [Microsoft](https://support.microsoft.com/fr-fr/authenticator/how-to-add-your-accounts-to-microsoft-authenticator), choisis **Autre compte**.
3. Note le code de secours affiché sur le PC. Garde-le séparément du téléphone et du projet. Il ne sera plus affiché après confirmation. Toute personne qui voit le QR pourrait reproduire tes codes, ferme cette fenêtre quand tu as fini.
4. Saisis les six chiffres dans la fenêtre du PC et confirme. Tant que tu n’as pas confirmé, l’association précédente reste en place. Le code de confirmation est consommé.
5. Rouvre la page privée de Jade sur le téléphone. Attends que les chiffres changent, puis saisis le **nouveau** code. Sur un appareil personnel, laisse **Rester connecté sur ce téléphone** coché. Sur un autre navigateur, décoche-le.

Une connexion mémorisée expire après 30 jours sans réouverture, ou 90 jours après la saisie du code. Au-delà, un nouveau code suffit. Une connexion sans mémorisation dure au maximum 12 heures dans la page courante. Le navigateur peut demander un code plus tôt si ses données sont effacées.

## Déconnexion et récupération

- **Quitter ce navigateur** dans **Config → Accès sur ce téléphone → Déconnecter et oublier ce navigateur**. La page revient au formulaire.
- **Téléphone perdu** ou QR exposé. Sur le PC, choisis **Révoquer tous les accès associés**. Révoque également l’accès Tailscale de l’appareil perdu. Associe le nouveau téléphone. Un remplacement validé invalide toutes les associations précédentes.
- **PC hors de portée**. Sur un autre appareil déjà admis sur le réseau privé, choisis **Code de secours**. Son usage révoque les accès précédents et l’ancien Authenticator. Le salon s’ouvre pour 30 minutes. Refais l’association sur le PC.
- **Code refusé**. Vérifie la date et l’heure automatiques des deux appareils. Attends la prochaine série de chiffres. Après cinq échecs, les essais de code sont suspendus cinq minutes. Le bouton **Jeton du PC** reste disponible.
- **Carnet de secours**. Son chiffrement dépend du jeton d’origine. Ce jeton reste nécessaire pour ouvrir les brouillons, y compris PC arrêté. Le ticket de connexion au salon ne permet pas de déchiffrer le carnet.

## Installation et fonctionnement

La commande emploie Python 3.11 avec Tk et le [profil privé du contrôleur](../operations/reference/PYCHARM-LOCAL.md). Sur un autre poste, installer la dépendance de l’assistant avec `py -3.11 -m pip install --target D:\Codex\tools\jade-auth qrcode==8.2`, puis lancer si nécessaire `py -3.11 -B -m tools.jade_authenticator "chemin-vers-control.json"`. Le serveur utilise uniquement la bibliothèque standard. Le contrôleur Windows doit être relancé une fois quand il reçoit ce code pour reconnaître les nouveaux tickets.

L’association est locale au profil propriétaire et à son origine HTTPS. Le serveur vérifie l’identité injectée par [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve) avant les requêtes. Il limite les codes à usage unique et sérialise leur validation. L’application utilise le [format de QR Authenticator](https://github.com/google/google-authenticator/wiki/Key-Uri-Format) avec un pas de 30 secondes et une tolérance d’un pas de part et d’autre, selon [RFC 6238](https://www.rfc-editor.org/rfc/rfc6238.html). La graine dépend du profil privé et d’un aléa renouvelé à chaque association.

Le fichier privé `mobile-devices.sqlite3` conserve cet aléa, l’état de validation et des empreintes. Huit navigateurs peuvent être mémorisés. Le navigateur ne reçoit jamais la clé du PC en échange du code. Il garde le ticket courant en mémoire. Sur demande, un [cookie de renouvellement](https://developer.mozilla.org/fr/docs/Web/HTTP/Reference/Headers/Set-Cookie) limité à l’hôte, HTTPS, HttpOnly et SameSite Strict permet de recevoir un nouveau ticket. Une conversation active peut renouveler son ticket dans la limite de l’association. Une révocation est vérifiée à la prochaine demande et au prochain contrôle du flux vocal. Elle ne modifie ni le jeton manuel ni le profil Tailscale.

## Demandes sur le PC et le téléphone

Depuis le compte propriétaire, à l’écrit ou en vocal, y compris GPT-Live, tu peux par exemple demander à Jade ce qui suit.

| Demande en langage naturel | Résultat et limite |
| --- | --- |
| « Il te reste combien de mémoire sur le PC ? » | Jade peut vérifier la RAM disponible sous Windows et l’espace libre sur le volume du projet. Elle distingue le nombre de processeurs logiques d’un taux d’occupation. |
| « Ouvre-moi le dossier du projet » ou « Montre-moi le dossier de ta doc » | Jade demande à Windows d’ouvrir le dossier correspondant dans l’Explorateur. Elle ne modifie aucun fichier. |
| « Prépare le trajet vers la gare de Lille-Europe sur mon téléphone » | Touche **Voir l’itinéraire** dans le salon pour transmettre cette destination à Google Maps. L’outil de Jade ne demande aucune position GPS pour construire ce lien. |
| « Ouvre cette playlist sur mon téléphone » avec son lien YouTube | Touche **Ouvrir la playlist**. Jade a besoin du lien ou de son identifiant réel. Le service ne recherche pas de musique à ta place. |

Pour une demande depuis Discord ou le PC, laisse le salon visible sur un seul appareil pendant la demande. Depuis le mobile, la proposition revient dans l’onglet d’origine. La carte disparaît après 90 secondes ou avec **Fermer**. Le navigateur ou Android détermine quelle application reprend le lien. Ouvrir une application peut mettre le navigateur et son micro en arrière-plan.

Jade peut consulter le résultat. Un clic signale que le lien a été touché. Il reste impossible d’en déduire qu’un trajet a démarré ou qu’une chanson a été jouée. Les 32 derniers états sont conservés en mémoire vive, sans recopier la destination ou la playlist dans ce relevé. La demande elle-même reste une conversation ordinaire.

Le client emploie le [format d’itinéraire Google Maps](https://developers.google.com/maps/documentation/urls/get-started) avec une destination encodée et un lien YouTube reconstruit à partir du seul identifiant. Le serveur lit la mémoire physique via [GlobalMemoryStatusEx](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/nf-sysinfoapi-globalmemorystatusex). L’ouverture des deux répertoires fixes utilise [os.startfile](https://docs.python.org/3/library/os.html#os.startfile), qui ne fournit aucun accusé d’affichage.
