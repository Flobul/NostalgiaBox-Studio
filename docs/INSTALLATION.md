# Installation de NostalgiaBox Studio

**Français** · [English](INSTALLATION.en.md) · [Deutsch](INSTALLATION.de.md) · [Español](INSTALLATION.es.md) · [Italiano](INSTALLATION.it.md) · [Nederlands](INSTALLATION.nl.md) · [Português](INSTALLATION.pt.md)

[Guide illustré](GUIDE.md) · [Migration et sauvegarde](MIGRATION.md) · [Maintenance](MAINTENANCE.md) · [Intégrations](INTEGRATIONS.md)

**Cible : Linux avec systemd, sur matériel physique ou virtuel.** Cette édition n’impose aucune marque de processeur, carte graphique, télécommande ou disque. L’installateur est réservé à une machine vierge. Il crée des utilisateurs, génère les secrets, installe le lecteur et le panneau, puis active leurs services. Ne le lancez pas sur une box existante pour la « mettre à jour ».

## Quel profil choisir ?

| Cible | Premier essai | Ce qu’il faut vérifier |
| --- | --- | --- |
| Raspberry Pi sous Linux, écran HDMI, sans bureau | `drm` | Pilote KMS, sortie HDMI et son. Le profil réserve la console tty1. Garder un autre accès à la machine. |
| Mini-PC, PC ou carte ARM dédiée avec écran | `drm` sans bureau ou `auto` si mpv dispose déjà d’une sortie accessible | Accès au périphérique graphique et à la sortie son du compte de service. Aucune marque de matériel imposée. |
| VM Linux sans écran ou serveur de recette | `headless` | Lecture et panneau sans image ni son sur l’hôte. Vérifier les captures vidéo. Pour l’IR, transmettre le récepteur USB à l’invité. |
| VM avec affichage ou appareil dont le décodage matériel échoue | `software` | Désactive le décodage matériel, pas l’affichage. Il faut toujours une sortie vidéo utilisable et assez de CPU. |

`auto` ne force pas de moteur vidéo et ne donne pas au service accès au bureau d’un autre utilisateur. `drm` utilise `vo=gpu` avec le contexte DRM de mpv, à vérifier sur la carte et son pilote.[14] Ne choisissez pas ce profil si une session graphique possède déjà le périphérique. `headless` utilise les sorties vidéo et audio nulles ; il ne diffuse pas de flux vers un navigateur. Les effets CRT et l’affichage physique demandent une sortie compatible. Pour un nouvel appareil, validez d’abord un seul fichier, sans filtre.

## Prérequis

- Linux avec systemd comme gestionnaire système, Python système 3.9 ou plus récent (3.10 minimum pour la voix), `venv`, OpenSSL avec `-addext`, FFmpeg, libmpv, et les utilitaires de création de comptes. Les unités utilisent `LoadCredential=` pour remettre les secrets au service HTTPS ; prévoir un systemd qui le prend en charge (247 ou ultérieur).[13]
- Exemple ci-dessous pour **Debian 13** avec `libmpv2`.[9] Adapter le nom de la bibliothèque, les outils de compilation, les en-têtes et les paquets aux dépôts de la distribution. Les mises à jour de paquets du panneau ne gèrent que les systèmes **APT**.
- Connexion nécessaire pour récupérer les dépendances lors de l’installation, sauf si un miroir ou cache adapté est déjà en place. Lecture locale et télécommande ensuite indépendantes du cloud.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

Pour le stockage, installez aussi `cifs-utils` pour SMB et/ou `nfs-common` pour NFS si nécessaire. Pour HDMI-CEC, prévoyez un adaptateur compatible et `cec-client`. L’installation de base privilégie la télécommande web et un éventuel récepteur FLIRC, sans CEC obligatoire.

## Préparer les sources

Utilisez la copie **Studio** complète, pas un clone vierge de l’amont. Vérifiez la présence de `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` et `scripts/install-studio.sh`. Si vous partez de l’archive source, décompressez-la sur la cible puis placez-vous à sa racine. Elle contient les fichiers de travail et non l’historique Git. Pour une installation avec privilèges, employez une copie examinée que ni le lecteur ni d’autres utilisateurs ne peuvent modifier. L’installateur n’exécute pas de script téléchargé par le navigateur.

**Répétition sans privilèges, facultative** :

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

La destination doit être absente. Ce mode prépare les fichiers, pas le venv, les comptes, les secrets ou les services. Ne passez pas ce dossier comme cible d’une installation réelle. Les chemins de production sont ceux de la section suivante.

## Installer une seule fois

### A. À partir de la copie ou de l’archive, sans Git

Sur une **nouvelle cible**, depuis la racine de Studio, choisissez **une seule** commande. Le mode copie est immédiatement utilisable, même si les modifications de ce fork n’ont pas encore été commitées. Il ne crée pas de `.git`. Le bouton de mise à jour Git ne pourra donc pas actualiser cette copie ; utilisez B si vous en avez besoin.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

`auto` et `software` sont également acceptés. En cas d’échec, relevez l’étape et les chemins existants. L’installateur n’efface rien pour recommencer ; ne le forcez pas sur une installation partielle.

### B. Avec un clone Git actualisable depuis le panneau

Cette méthode exige que **les fichiers Studio soient déjà versionnés** dans un dépôt de confiance, sur la branche locale `studio`. Un bundle créé sur le seul commit d’origine ne contient pas les modifications du répertoire de travail. Ne transformez pas une installation sans Git en clone en ajoutant un `.git` arbitraire.

Sur le poste de préparation, **sans sudo**, dans le clone propre :

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Transférez le bundle et une copie de la **même révision** sur la cible. Comparez les empreintes des fichiers transférés et le SHA du contrôle au résultat de `git bundle list-heads /chemin/absolu/studio.bundle`. Le bundle est une archive de code, pas un conteneur de secrets. Sur la cible, utilisez un chemin absolu hors du clone, et remplacez `drm` si nécessaire :

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

Le dépôt local du lecteur n’a pas besoin d’un `origin` ni d’identifiants. Le chemin du clone créé est `/opt/nostalgiabox`. Dans la politique de maintenance, autorisez le dépôt HTTPS de votre fork et sa branche. Pour changer de source, déclarez les combinaisons admises ; seuls des historiques compatibles, en avance rapide, peuvent s’appliquer. Choisir un autre clone **ne déplace pas** le service : si vous déplacez réellement le lecteur, adaptez aussi son `WorkingDirectory`, son `ExecStart` et son venv. Ne donnez jamais de droits administrateur au compte du lecteur.

## Premier démarrage

Les chemins par défaut sont illustrés dans [deploy](../deploy). `nostalgiabox.service` exécute le lecteur, `nbxweb.service` le serveur HTTPS sous un compte distinct. Les deux communiquent par `/run/nbx-control/remote.sock`. Les dossiers d’état et de configuration sont séparés du code.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Déposez une vidéo personnelle compatible dans `/srv/nostalgiabox/media/Videos/` (majuscule, sans accent). Le lecteur doit pouvoir traverser tous les répertoires et lire le fichier. Ne modifiez pas les droits de tout le NAS. Le dossier `_breaks` est réservé aux interludes.
2. Ouvrez **`https://127.0.0.1:8443/`** sur la box. Depuis un autre ordinateur, vous pouvez garder la liaison locale avec `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box`, puis utiliser la même URL sur cet ordinateur. Utilisez un compte SSH personnel, pas les comptes de service. Vérifiez l’identité de l’hôte SSH. Le port local doit rester 8443, sinon l’en-tête Host sera différent.
3. Le certificat auto-signé est créé pour `127.0.0.1` et valable 365 jours. Vérifiez l’empreinte sur un canal de confiance avant d’entrer la clé. Pour une vérification en ligne de commande sur la box : `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` doit afficher `200`. Ne désactivez pas la vérification TLS.
4. Sur une console privée, consultez `/etc/nostalgiabox/admin` avec `sudo less /etc/nostalgiabox/admin`. Choisissez la langue du panneau, puis saisissez la clé dans **Clé d’accès** → **Se connecter**. N’utilisez pas le fichier `automation` pour administrer Studio. N’envoyez aucune clé par messagerie ou dans une URL.
5. Ouvrez **Médiathèque → Analyse → Actualiser les dossiers** et attendez la fin de la recherche. Dans **Programmes → Chaînes**, vérifiez la chaîne **02 · Vidéos**, puis cliquez sur **Enregistrer le brouillon**. Essayez **Zapper → Capturer l’image**. Voir le [guide](GUIDE.md) pour remplacer le dossier initial, ajouter d’autres chaînes et activer les options TV.

## Ouvrir le panneau à un téléphone du réseau local

Conservez la boucle locale si vous n’avez pas besoin du LAN. Sinon, réservez une IPv4 stable à la box et une aux clients. Dans `/etc/nostalgiabox/studio.env`, les valeurs suivantes sont des **exemples à remplacer** :

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` est l’adresse de la box, `NBX_ALLOW` contient les adresses sources autorisées, séparées par une virgule sans espaces. Conservez les autres lignes. Le pont contrôle l’adresse du pair, le nom d’hôte et l’origine : utilisez l’IPv4 exacte et le port, pas `0.0.0.0`, un alias DNS ou une redirection de port. L’ancienne URL sur la boucle locale ne fonctionnera plus après cette bascule. Conservez un accès d’administration local ou SSH.

Si le Wi-Fi obtient son adresse après le démarrage du service, Studio attend jusqu’à dix minutes que l’adresse configurée soit disponible, sans écouter sur d’autres interfaces. Un port déjà utilisé reste une erreur immédiate.

**Fiches automatiques.** Installez `nbx_metadata.py` et `nbx_public.py` à côté de `nbxweb.py`, ainsi que les fichiers web et le lecteur correspondants. Mettre à jour uniquement la page ne suffit pas. Le choix de l’administrateur est enregistré dans `metadata.enabled` dans le répertoire privé du service web. Sans activation, aucune recherche automatique sur Internet. Les fiches restent dans la base du lecteur, pas sur le partage.

**Clé TMDB facultative.** Installez aussi la nouvelle unité `nbxweb.service` lors d’une mise à niveau : `StateDirectory=nbxweb-studio` réserve `/var/lib/nbxweb-studio` au service (0700). La clé saisie dans le catalogue est enregistrée dans `tmdb` (0600), hors des fichiers médias et du code. Un identifiant systemd `LoadCredential=tmdb:…` déjà configuré reste prioritaire. Ne joignez pas ce répertoire aux diagnostics.

Installez un certificat et une clé correspondant à l’adresse choisie. Pour un certificat auto-signé, dans un **shell root sur la box**, après sauvegarde de la paire existante et du fichier d’environnement, adaptez l’IP puis préparez une paire distincte :

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

Après contrôle de l’IP et du certificat, placez les nouveaux fichiers sous les noms `key` et `cert` (root, `0600`) puis redémarrez **uniquement** `nbxweb.service`. Vérifiez la nouvelle empreinte sur le téléphone. Si Jeedom est utilisé, remplacez aussi sa copie du certificat public. Restreignez le pare-feu local aux clients attendus. Ne redirigez jamais ce port depuis Internet. En cas de problème, restaurez ensemble l’ancienne paire et `studio.env`, puis relancez le pont.

### Réseau et accès HTTPS

Pour écouter sans dépendre du Wi-Fi, utilisez `NBX_BIND=auto` plutôt qu’une adresse fixe. Studio suit les IPv4 privées des cartes Ethernet et Wi-Fi actives, même après un changement de bail. Conservez les restrictions `NBX_ALLOW`. Réservez les adresses et incluez-les dans le certificat : celui-ci ne se régénère pas automatiquement.

Une mise à niveau du panneau nécessite aussi `nbx_network.py` à côté de `nbxweb.py`. Dans **Système → Réseau**, l’accès secondaire se limite à une autre IPv4 privée de la machine. Conservez `NBX_BIND` et `NBX_ALLOW`. Pour desservir deux IP, incluez les deux dans le certificat (exemple de syntaxe : `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`), sans perdre les noms déjà utilisés. Le panneau ne modifie pas le certificat. La présence d’une IP dans le certificat ne suffit pas à établir la confiance du navigateur.

L’édition est facultative et réservée aux configurations simples de Debian avec `ifupdown` et `iproute2`. Conservez une copie de `/etc/network/interfaces` et un accès local. Les fichiers inclus non vides et les profils complexes ne sont pas modifiables. Utilisez `dhclient` pour la métrique DHCP et `resolvconf` avec son intégration ifupdown pour les DNS.

Le service privilégié est désactivé par défaut. Après installation des fichiers appartenant à root, vérifiez les chemins des unités avant activation. La carte assurant une écoute HTTPS fixe est protégée. Ne désactivez pas le service pendant un essai.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## Adapter la machine

- **Télécommande** : dans `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` et `keyboard_name_filter: flirc` ciblent le récepteur par défaut. Repérez le nom exact avec `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` si ce module est disponible, ou consultez `/proc/bus/input/devices`. Pour un autre récepteur, indiquez une partie spécifique de son nom ou un `keyboard_devices` explicite à la place du filtre. Ne capturez pas le clavier général. Un récepteur ajouté après démarrage peut nécessiter un redémarrage du lecteur. Voir [Lecteur → Télécommande](GUIDE.md).
- **Autre racine média** : adaptez ensemble `NBX_MEDIA_ROOT` dans `studio.env`, `media_root` et les chemins absolus `channels[].path` dans le YAML, ainsi que `media_root` de la maintenance. Chaque chaîne doit initialement désigner un sous-dossier. Laissez `prefer_usb: false` avec les profils USB. Conservez la même arborescence relative pour retrouver les épisodes. Ne sélectionnez ni `/` ni un dossier personnel masqué par `ProtectHome`.
- **Voix** : voir [Google Home et Jeedom](INTEGRATIONS.md). Le fichier `voice.env` n’est remis qu’au lecteur. Ne stockez aucun secret dans le YAML ni dans `studio.env`.
- **Stockage / mises à jour** : suivez la [procédure d’installation de l’agent](MAINTENANCE.md) pour les activer. Il est séparé du lecteur ; aucun droit système n’est accordé au panneau par défaut. `apt` est désactivé tant que la politique ne l’autorise pas. Les chemins et exemples de NAS du dépôt ne sont pas vos profils.
- **Changement de profil** : modifiez `NBX_DISPLAY` dans `studio.env`. En passant à `drm`, installez également `deploy/drm.conf` comme `/etc/systemd/system/nostalgiabox.service.d/console.conf` ; en quittant `drm`, sauvegardez et retirez ce seul complément. Utilisez `sudo systemctl daemon-reload` après modification d’unité. Redémarrez `nostalgiabox.service` après tout changement de configuration locale du lecteur. Il n’est pas nécessaire de le redémarrer pour les éditions web ordinaires.

### Option : arrêt confirmé depuis un FLIRC dédié

Désactivée par défaut. Pour un récepteur USB `20a0:0001` dédié uniquement au lecteur, avec `keyboard_name_filter: flirc`, un service `nostalgiabox.service` sous l’utilisateur `nostalgiabox` et son groupe privé homonyme, laisser `power_off_command: []`. Le lecteur doit appartenir à ce groupe, pas le serveur web. Pendant une fenêtre de maintenance, sauvegarder auparavant les fichiers concernés, vérifier qu’aucune autre application ne doit recevoir les touches de ce récepteur, puis installer les fichiers depuis la même version des sources :

```sh
sudo install -o root -g root -m 0644 deploy/99-nbx-flirc.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
# Choisir le nœud du FLIRC (et lui seul), après contrôle de son identité USB.
sudo udevadm info --query=property --name=/dev/input/eventN
sudo udevadm trigger --action=change --settle /sys/class/input/eventN
sudo udevadm info --query=property --name=/dev/input/eventN
# Ne poursuivre qu'après les contrôles ci-dessous.
sudo install -o root -g root -m 0644 deploy/nbx-power.py /usr/local/lib/nbx-power.py
sudo install -o root -g root -m 0644 deploy/nbx-power.socket deploy/nbx-power@.service /etc/systemd/system/
sudo install -D -o root -g root -m 0644 deploy/99-ir-power.conf /etc/systemd/system/nostalgiabox.service.d/99-ir-power.conf
sudo systemd-analyze verify nostalgiabox.service nbx-power.socket nbx-power@.service
sudo systemctl daemon-reload
sudo systemctl restart nostalgiabox.service
```

Remplacer `eventN` par le nœud identifié ; répéter pour chaque interface du récepteur. Sur Debian 12, exiger `NBX_IR_DEDICATED=1`, **`nbx-flirc` présent et `power-switch` absent de `CURRENT_TAGS`** (pas de l’historique `TAGS`). La règle conserve une étiquette explicite : avec udev 252, supprimer la dernière étiquette sans la remplacer peut laisser l’ancienne dans l’événement. Vérifier que les descripteurs de `systemd-logind` dans `/proc` ne pointent plus vers ce FLIRC, et que les boutons du boîtier n’ont pas changé. Si un contrôle échoue, ne pas activer l’arrêt et ne pas essayer la touche Power. Ne pas modifier le comportement global de logind.

Le complément démarre le socket avec le lecteur. Seul le processus principal, contrôlé par UID et PID, peut lui demander un arrêt. À l’ouverture du récepteur le lecteur n’envoie que `CHECK`. Vérifier le journal et **Lecteur → Télécommande** ; la confirmation est désactivée sans sortie vidéo utilisable ou si le contrôle échoue. Ne jamais valider l’arrêt réel à distance sans moyen de rallumer la machine. Pour désactiver, retirer `99-ir-power.conf`, recharger systemd, redémarrer le lecteur hors programme puis arrêter `nbx-power.socket`. Conserver la règle tant que le FLIRC est utilisé pour ne pas rendre la touche à logind.

## Recette

Sur une cible de test, vérifiez le démarrage sans NAS, l’HDMI, le son et les touches, puis le zapping, la capture et la reprise de deux chaînes après redémarrage. Vérifiez séparément le retour du stockage et le refus des autres clients. Sur une VM sans sortie, validez le JPEG et l’API sans conclure que la sortie HDMI fonctionne. Ne testez pas les mises à jour réelles sur un système de production sans sauvegarde et fenêtre d’arrêt.

Contrôles depuis une copie de développement isolée, **sans privilèges** :

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

Pour inclure les tests du SDK, ajoutez l’extra `voice` avec Python 3.10+. Pour reproduire les écrans, installez Playwright dans le venv puis Chromium, ou renseignez `CHROME` avec le chemin d’un Chrome installé et sautez l’installation de Chromium. Utilisez un répertoire temporaire privé et **court** pour les sockets Unix. Ces commandes utilisent du contenu généré localement, pas vos vidéos :

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

La recette de navigateur exerce l’API HTTPS, mpv sans écran et le téléchargement JPEG. Le signal IR est simulé ; les captures de menus TV proviennent du rendu du lecteur. Aucun montage, `apt-get upgrade`, flash de télécommande, appel au compte Google ou déploiement matériel n’est réalisé.

## Sources

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable