# Maintenance facultative de NostalgiaBox

**Français** · [English](MAINTENANCE.en.md) · [Deutsch](MAINTENANCE.de.md) · [Español](MAINTENANCE.es.md) · [Italiano](MAINTENANCE.it.md) · [Nederlands](MAINTENANCE.nl.md) · [Português](MAINTENANCE.pt.md)

Le lecteur et la télécommande fonctionnent sans ce composant. Sans socket, les deux onglets administrateur indiquent « Maintenance indisponible » et proposent de réessayer. Aucune commande de secours via `sudo`.

## Administration dans Studio 1.5.0

- **Informations** : les mesures indisponibles restent indiquées par un tiret. Le débit et la charge CPU nécessitent deux relevés. Les journaux filtrés montrent les horaires, niveaux et catégories reconnues, pas les messages bruts. La lecture SMART dépend du disque, des permissions et de `smartctl` ; un résultat absent ne prouve pas que le disque est sain. Le paquet Debian `smartmontools` fournit cet outil. La lecture à la demande ne nécessite pas de surveillance permanente.
- **Services** : le redémarrage est désactivé par défaut. Seul un administrateur local peut l’autoriser par `NBX_SERVICE_RESTART=1` dans l’environnement de `nbx-maint`. Il faut ensuite confirmer dans Studio et laisser le lecteur en veille. Une demande acceptée n’est pas une preuve de redémarrage : recharger la page et vérifier l’état. Le service de retour arrière réseau reste exclu.
- **Stockage** : pour un volume USB approuvé, le mode « Au branchement USB, en veille » attend que le lecteur soit libre. Après un démontage manuel, débrancher puis rebrancher le volume pour déclencher un nouvel essai. Aucun démontage forcé. L’explorateur affiche le catalogue indexé, pas l’ensemble du système de fichiers. Dépliez les dossiers dans l’arborescence ou sélectionnez un niveau du chemin. Retour et Suivant conservent la page consultée.
- **Programmes** : pour une chaîne sans sélection explicite de fichiers, choisir un dossier de secours distinct. Il est utilisé à la reconstruction de la programmation si aucun des dossiers ordinaires n’est disponible. Ce n’est pas une bascule instantanée pendant la lecture.
- **Sauvegardes** : créer un export Studio manuel ou régler l’intervalle sur un ou sept jours. La planification est désactivée par défaut. La passerelle conserve de 1 à 30 exports locaux (7 par défaut), dans son répertoire d’état privé, sous `snapshots/`. La rotation intervient après une écriture vérifiée. Télécharger une copie hors de la box : ces exports ne contiennent ni les médias ni une image du système. Vérifier l’aperçu avant de confirmer la restauration.

Voir aussi les [outils réseau](NETTOOLS.md) et les [mises à jour du lecteur depuis une release compatible](RELEASES.md). Une archive TAR seule ne suffit pas pour ce mode de mise à jour. Pour installer ou actualiser l’agent, copier également `care.py` et `release.py` avec les autres modules comme indiqué ci-dessous.

## Installation locale (carte ARM, PC ou VM Linux)

Prérequis : systemd, Python système ≥ 3.9 avec bibliothèque standard, comptes distincts et non privilégiés `nostalgiabox` (lecteur) et `nbxweb` (groupe `nbxweb`). Réserver ce dernier compte au pont HTTPS. Aucun des deux ne doit avoir de droits d’administration, d’accès au moteur de conteneurs ni d’écriture dans les unités, les exécutables système ou les fichiers de politique.

Selon les profils : Git et certificats CA pour HTTPS, `apt-get` pour Debian et dérivées, `mount`/`umount` de util-linux, `cifs-utils` pour SMB, `nfs-common` pour NFS, udev et pilote du noyau pour le système de fichiers USB. Les exécutables attendus sont dans `/usr/bin`. Dans une VM, transmettre le périphérique USB, pas seulement un disque virtuel.

**Séparer les sources de confiance.** L’opérateur examine le composant puis le déploie depuis une archive ou une zone de préparation protégée par root. Ne jamais lancer ces commandes depuis le clone modifiable par `nostalgiabox`, ni faire pointer le service ou un lien symbolique vers celui-ci. Le serveur HTTPS, le panneau assemblé et leurs unités doivent également être installés séparément. Les mises à jour Git du lecteur ne redéploient rien de privilégié.

Exemple pour la **première installation**, en root, depuis la racine de cette copie vérifiée :

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Créer **localement** `/etc/nbx-maint/policy.json`, propriétaire root, mode `0600`, en adaptant l’exemple. Ne pas activer les profils fictifs. `{}` est une politique valide sans aucun droit. Ne jamais écraser une politique ou des secrets existants lors d’une mise à niveau. Tous les répertoires parents des fichiers protégés, de la racine média et du clone doivent appartenir à root, sans lien ni écriture de groupe ou des autres. La racine média est un répertoire local dédié, pas le dossier de configuration ou de données modifiables du lecteur.

Après configuration, vérification hors réseau puis démarrage :

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Résultat attendu pour le socket : `660 root:nbxweb`. L’unité prépare `/run/nbx-maint` et `/var/lib/nbx-maint` ; elle reste dans l’espace de montage de l’hôte. Ne pas lui ajouter `PrivateTmp`, `PrivateMounts` ou une isolation des chemins qui masquerait ses montages au lecteur. Elle lance `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` depuis `/`, sans venv, `site` ni import du lecteur. **Aucun lien** depuis `/usr/local/lib/nbx-maint` vers `/opt/nostalgiabox`.

Toute modification de politique impose `systemctl restart nbx-maint.service` **après la fin des travaux**. Chaque opération relit la politique avant de commencer ; une différence bloque le travail et la reconnexion automatique jusqu’au redémarrage. Un redémarrage invalide les aperçus et perd l’historique en mémoire. Les supports déjà montés restent montés. Ne pas retirer un profil avant de l’avoir démonté.

## Politique

Voir [`maintenance/policy.example.json`](../maintenance/policy.example.json). Les quatre champs sont facultatifs : `git` et `mounts` sont par défaut des listes vides, `apt` vaut `false`, `media_root` vaut `/srv/nostalgiabox/media`. Les clés inconnues ou répétées et les types incorrects sont refusés. Limites : 64 Kio, 16 profils par liste, `id` unique dans sa liste (1 à 40 caractères ASCII, alphanumérique initial puis alphanumériques, `_` ou `-`). Les chemins et sources sont limités à 240 caractères ; pas d’espace, d’options, de `..` ni de métacaractères de shell.

### Exemple : votre fork et un disque USB

Sur la box, relevez le système de fichiers et l’UUID du volume de données avec `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS`. Identifiez le bon volume sans vous fier au nom `sda` ou `sdb`. Pour le lecteur, vérifiez le dossier de travail avec `systemctl show nostalgiabox.service -p WorkingDirectory`. Le chemin du dépôt, la racine des médias et le point de montage sont **trois emplacements différents**.

Exemple de `/etc/nbx-maint/policy.json` pour une installation Git. Remplacez le compte, la branche, le chemin, l’UUID et le type de volume. En mode copie, utilisez `"git": []` ; sans disque, `"mounts": []`. Si une politique existe déjà, sauvegardez-la et complétez les listes au lieu de remplacer le fichier.

```json
{
  "media_root": "/srv/nostalgiabox/media",
  "apt": false,
  "git": [
    {
      "id": "mon-fork",
      "path": "/opt/nostalgiabox",
      "repo": "https://github.com/VOTRE-COMPTE/NostalgiaBox.git",
      "branch": "studio"
    }
  ],
  "mounts": [
    {
      "id": "archives",
      "type": "usb",
      "fs": "exfat",
      "uuid": "ABCD-1234",
      "reconnect": false
    }
  ]
}
```

1. Vérifiez le fichier avec la commande Python de la section précédente. Attendez la fin des tâches puis démarrez ou redémarrez l’agent. **Mises à jour** doit proposer le chemin et la branche choisis. Pour proposer deux forks ou deux branches, ajoutez une seconde entrée dans `git` avec un autre `id`.
2. Dans **Médiathèque → Stockage**, montez `archives` puis activez sa reconnexion si vous le souhaitez. Avec cet exemple, le répertoire est `/srv/nostalgiabox/media/archives`. Dans **Programmes**, actualisez les dossiers puis ouvrez `archives` pour choisir un sous-dossier. Le nom affiché est celui du profil, pas le nom matériel du disque.
3. Pour ajouter un NAS, reprenez l’entrée SMB ou NFS du fichier d’exemple, avec un autre `id`. Pour retirer un profil, désactivez d’abord sa reconnexion éventuelle, démontez-le, puis retirez son entrée et revérifiez la politique. Les vidéos ne sont pas supprimées.

### Lecteur · Git

Chaque entrée approuve **un triplet** : `path` absolu du clone existant, `repo` HTTPS public sans identifiants, port explicite, paramètre ni redirection, `branch` source. Ajouter un profil avec un autre `id` pour chaque combinaison supplémentaire. Les trois sélecteurs se filtrent mutuellement. Le navigateur n’envoie que l’identifiant.

- Le clone autonome, complet et dédié appartient à `nostalgiabox` et n’est pas inscriptible par le groupe ou les autres. Le préparer, ainsi que son venv editable, **sous ce compte**, jamais comme root. Conserver la configuration et les données de travail hors du clone. Ne pas utiliser de worktree lié, sous-modules, configuration Git personnalisée, filtre ou mécanisme d’authentification. Aucun secret Git n’est pris en charge.
- « Vérifier la version » exige une branche locale et un arbre propre (fichiers non suivis compris). La référence distante est lue séparément du clone. Si nécessaire, `fetch` écrit des objets et `FETCH_HEAD` mais pas les fichiers du lecteur. L’aperçu présente les deux identifiants de commit, la branche locale et le nombre de commits. Historiques divergents ou retour arrière : refus.
- « Appliquer » vérifie de nouveau le dépôt, la branche et les révisions puis exécute `merge --ff-only --no-overwrite-ignore` **sur la branche locale en cours** vers le commit prévisualisé. La branche source peut porter un autre nom. Aucun changement de branche, reset, stash, push, script du fork, installation Python ou appel Git privilégié. Git est lancé avec l’UID/GID réels du lecteur, sans groupes supplémentaires, hooks, invite ou configuration globale. Ne pas modifier le clone en parallèle.
- Après succès, redémarrer localement `nostalgiabox.service` pour charger le nouveau code. Si les dépendances ont changé, mettre le venv à niveau sous le compte du lecteur. Ni `nbxweb.service` ni la maintenance ne sont mis à jour ou redémarrés par l’action Git.

### Système · APT

Activer explicitement `"apt": true` seulement sur une machine où les sources, clés, hooks et scripts de paquets système sont administrés et approuvés localement. « Actualiser les index et simuler » exécute réellement `apt-get update`, puis simule `upgrade --no-remove`. L’interface montre le total et l’intégralité des changements de version simulés. Pas de confirmation partielle : au-delà de 512 paquets ou d’une liste de plus de 98 304 caractères, utiliser la console locale. Une configuration dpkg en attente hors des paquets proposés bloque également la procédure.

Le service compare une nouvelle simulation complète à l’aperçu avant `apt-get --assume-yes --no-remove … upgrade`. Aucun nom de paquet, dépôt, option ou commande fourni par le navigateur ; pas de `dist-upgrade`, `autoremove` ni redémarrage de la machine. Les paquets système peuvent exécuter leurs propres scripts root et redémarrer des services. Ne pas lancer un autre gestionnaire de paquets en parallèle : simulation et installation ne constituent pas une transaction unique. En cas de coupure, d’échec ou de dépassement du délai d’installation (1 h), vérifier localement APT et dpkg avant toute reprise. Ne pas arrêter le service pendant l’installation.

### Supports et partages

`media_root` doit être un sous-dossier de `/srv`, `/mnt` ou `/media`, distinct du clone. Chaque destination est strictement `<media_root>/<id>` : dossier créé à la demande, vide, protégé par root, sans liens. Les montages sont **en lecture seule** (`ro,nosuid,nodev,noexec`). Le service consulte `/proc/self/mountinfo`, refuse les points occupés, superposés ou non conformes et vérifie le résultat après chaque action. Pas de modification de `fstab`, de démontage forcé ou différé. Réserver ces destinations au service ; éviter un second automonteur. Ajouter le chemin affiché à la médiathèque du lecteur, puis relancer son analyse si nécessaire.

- **SMB** : `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Créer sur la box `/etc/nbx-maint/credentials/salon`, root `0600`, avec les lignes `username=…`, `password=…` et éventuellement `domain=…`, selon le format de `mount.cifs`. Utiliser un compte NAS limité à la lecture. Ni alias, ni chemin du secret, ni contenu transmis au panneau. Ne pas mettre les identifiants dans l’URL, le dépôt ou l’historique du terminal.
- **NFS** : `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 sur TCP, sans identifiant fourni par le panneau. Restreindre l’export côté NAS et régler les droits de lecture du compte `nostalgiabox`.
- **USB** : `type: "usb"`, `uuid` de système de fichiers tel qu’affiché dans `/dev/disk/by-uuid`, `fs` parmi `ext4`, `exfat`, `vfat`, `ntfs3` (si pris en charge par le noyau). Utiliser un support de données de confiance : un UUID n’est pas une preuve d’identité matérielle. Le service vérifie le périphérique bloc, son ascendance USB dans sysfs et les montages existants. Pour ext4, conserver les droits Unix nécessaires, volume propre requis (`noload`).
- L’absence du champ USB `reconnect` interdit le réglage automatique. Sa présence (`false` ou `true`) autorise l’administrateur à changer le réglage et donne sa valeur initiale. La préférence persistante par paire `id:uuid` dans `/var/lib/nbx-maint/reconnect.json` est prioritaire. La vérification a lieu au démarrage puis toutes les 15 s environ, même sans interface ouverte, sauf opération concurrente. Le service tente de démonter normalement un ancien montage USB **précédemment identifié** s’il a perdu son support, puis de remonter le volume approuvé à son retour. Si le montage est occupé, arrêter la lecture. Si l’identité est incertaine après une déconnexion ou un redémarrage, vérifier localement. Désactiver la reconnexion avant un démontage manuel. Un démontage ne formate ni n’éteint le support.

Le point de montage vide créé par l’agent reste lisible par le lecteur après démontage (`0755`, root). Les droits d’un dossier déjà présent ne sont pas modifiés. Vérifiez séparément que le **volume monté** autorise la lecture et la traversée des dossiers par `nostalgiabox`. Évitez les répertoires système et les liens vers l’extérieur du volume.

### Assistant de sources (facultatif, désactivé sans autorisation locale)

Ne pas activer l’assistant pour le seul affichage du catalogue. Un montage existant reste détecté par le lecteur sans profil. L’assistant remplace les profils classiques, il ne se superpose pas à eux. Toute modification de ces autorisations se fait localement avec les droits système, en dehors du panneau.

1. Sauvegarder la politique et les préférences. Vérifier que le service utilise un compte lecteur distinct de celui du panneau, que `/run/nbx-maint` est visible du lecteur et que l’agent peut joindre le socket `/run/nbx-control/remote.sock`. Préparer `/srv/nostalgiabox/sources` (root, 0755, sans lien), hors de la racine principale et de tout clone. Ne rien créer dans le partage principal.
2. Dans `/etc/nbx-maint/policy.json`, conserver `media_root` égal à la racine principale, `mounts: []` et ajouter `sources`, liste des seuls supports approuvés (16 au maximum). Même format SMB, NFS ou USB que ci-dessus, sans `reconnect`. Pour observer une entrée système, un seul élément peut prendre la forme `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}` ; sa source doit correspondre exactement à l’entrée existante. Ne pas dupliquer le montage. Un montage hôte en écriture reste protégé contre les actions de montage et de démontage ; l’adoption demande confirmation et ne réécrit pas `fstab`.
3. Pour une racine principale montée, configurer `NBX_STORAGE=1` et `NBX_REQUIRE_MOUNT=1` dans le service du lecteur. Vérifier ses restrictions : accès en lecture seule à la racine et visibilité des montages secondaires en lecture seule. Recharger les unités après modification, puis redémarrer l’agent et le lecteur hors lecture et hors travaux, en préservant la veille. Contrôler les variables du processus, les montages vus par le lecteur et l’accès au catalogue avant tout ajout.
4. Dans **Stockage**, en veille et sans analyse, tester la lecture avant d’ajouter une source. Pour un disque USB autorisé, **Monter** réunit le montage en lecture seule, le test de lecture et l’enregistrement en mode manuel. Pour le partage principal déclaré dans `fstab` et autorisé dans `sources`, **Monter** et **Démonter** ne nécessitent pas d’adopter la source. Les options `ro,nosuid,nodev,noexec` sont requises dans `fstab` et sur le montage actif. En mode à la demande, la commande agit aussi sur l’unité `.automount`. Un volume seulement détecté n’est pas administrable. Les préférences sont dans `/var/lib/nbx-maint/sources.json` ; le lecteur ne reçoit que les identifiants approuvés via `/run/nbx-maint/sources.json`. Un support supplémentaire est monté sous `/srv/nostalgiabox/sources/<id>`. Démonter proprement et retirer la préférence avant de supprimer l’autorisation. Ne jamais forcer un démontage refusé.

## Contrat d’intégration

`web/maintenance.js` est concaténé avant le script principal dans le HTML protégé par CSP. Après authentification administrateur, appeler une seule fois `const cleanup = window.initMaintenance({api, notice})` avec `#updatesContent` et `#storageContent` présents. À la déconnexion, appeler `cleanup()` : arrêt du suivi, effacement des deux panneaux, ignorance des réponses tardives. Une action déjà lancée se poursuit. `api('maintenance', corps)` renvoie l’objet JSON ou lève une erreur avec `message` ; `notice(texte, erreur)` reçoit le résultat du travail suivi.

Le pont HTTPS réserve `POST /api/maintenance` aux administrateurs et utilise une connexion Unix par requête sur `/run/nbx-maint/control.sock`. Contrôle local du pair par `SO_PEERCRED` (UID `nbxweb` ou root). Une seule ligne UTF-8 terminée par LF, requête de 4 096 octets maximum LF compris : `["maintenance",{...}]`. Réponse : `[code,{...}]` suivie de LF. Le pont restitue le code et l’objet, pas l’enveloppe. Si le service est absent, répondre `503` avec une clé `error`. Aucun passage par le socket du lecteur.

| Corps exact (aucun autre champ accepté) | Effet |
| --- | --- |
| `{"action":"status"}` | `200` : `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Contrôler le triplet approuvé. |
| `{"action":"apt_preview"}` | Actualiser les index et simuler. |
| `{"action":"apply","token":"…","confirm":true}` | Confirmer exactement le dernier aperçu valide. |
| `{"action":"mount","id":"films","confirm":true}` | Monter un profil. |
| `{"action":"unmount","id":"films","confirm":true}` | Démonter un profil. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | Activer ou désactiver la reconnexion USB ; `enabled` est un booléen. |

- Hors `status`, acceptation asynchrone `202` avec `{job}`. **Ne pas confondre acceptation et succès.** Interroger `status` jusqu’à `busy:false` et vérifier `job.id`. Un seul travail à la fois, reconnexion comprise. Cette dernière peut rendre `busy` vrai sans remplacer le dernier `job` manuel. Un seul historique en mémoire, partagé entre administrateurs.
- `job` vaut `null` initialement, sinon `{id, action, profile, state}`. `profile` : identifiant ou `null` pour APT. `action` : action demandée, sauf `apply` résolue en `git_apply` ou `apt_apply`. `state` : `running`, `failed` avec `error` texte ou `done` avec `result`. Aperçu Git : `{local_branch,current,target,count}` ; APT : `{count,packages}`. Autres succès : `{message}` et `current` pour Git. Si `count > 0`, `job.token` et `job.expires_in` (secondes) sont présents pendant au plus 600 s. Usage unique, invalidation dès le prochain travail manuel accepté. Le jeton ne remplace pas l’authentification.
- `git` contient les profils `{id,path,repo,branch}`, `apt` un booléen. `mounts` : `{id,type,target,mounted,conflict,issue}` plus `source` pour les NAS ou `{uuid,fs,available,stale,reconnect}` pour l’USB. `issue` vaut `null` ou un message ; `reconnect:null` signifie non autorisé.
- Refus immédiats : `400` forme, `403` option/profil interdit, `409` travail concurrent ou aperçu invalide, `503` indisponibilité, toujours `{error: "…"}`. Après une coupure, relire l’état ; **ne pas rejouer une mutation automatiquement**.

## Vérification et retrait

Depuis les sources, sans privilèges :

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

Les tests utilisent des répertoires temporaires, une paire de sockets et des commandes simulées pour les opérations privilégiées. Git local est facultatif et ignoré en root ; Node est facultatif pour le test d’interaction JS. Aucun accès NAS, APT ou montage réel. Sur une box de recette, vérifier séparément les droits, la visibilité des volumes par le lecteur, le retrait/retour USB, les deux aperçus et l’exclusion pendant un travail. Diagnostics : `journalctl -u nbx-maint.service`, journaux APT/dpkg et état des montages de l’hôte.

Pour retirer le composant : attendre la fin des opérations, désactiver la reconnexion, démonter les profils puis `systemctl disable --now nbx-maint.service`. Conserver ou retirer séparément l’unité, le code installé, la politique, les préférences et les secrets sous contrôle de l’opérateur. Ne jamais supprimer récursivement la racine des médias.
