#!/usr/bin/env bash
# Fresh install only. --stage tests the install layout without network/privileges.
set -euo pipefail
cd "$(dirname "$0")/.."
usage(){ printf '%s\n' 'Usage: bash scripts/install-studio.sh --stage NEW_DIR | --git-check | --install [auto|drm|software|headless] [studio.bundle]' >&2; exit 2; }
root=; profile=auto; bundle=
case ${1:-} in
  --git-check)
    [[ $EUID != 0 && $# == 1 ]] || { printf 'Contrôle Git à exécuter sans sudo.\n' >&2;exit 1; }
    [[ -d .git && $(git symbolic-ref --short HEAD) == studio && -z $(git status --porcelain --untracked-files=all) ]] || {
      printf 'Git : clone propre sur la branche studio requis. Utilisez sinon le mode sans bundle.\n' >&2;exit 1; }
    git rev-parse --verify 'HEAD^{commit}';exit 0;;
  --stage)
    [[ $# == 2 && -n $2 && ! -e $2 && ! -L $2 ]] || usage
    mkdir -m 700 -- "$2"; root=$(cd "$2" && pwd -P); [[ $root != / ]] || exit 1 ;;
  --install)
    [[ $# -le 3 && $EUID == 0 && $(uname) == Linux && -d /run/systemd/system ]] || usage
    profile=${2:-auto}
    if [[ $profile != auto && $profile != drm && $profile != software && $profile != headless ]]; then usage; fi
    if [[ $# == 3 ]]; then
      bundle=$3
      [[ $bundle == /* && -f $bundle && -s $bundle && ! -L $bundle ]] || usage
      command -v git >/dev/null
    fi
    for n in /etc/nostalgiabox /opt/nostalgiabox /usr/local/lib/nbxweb /etc/systemd/system/{nostalgiabox,nbxweb,nbx-wait-wired,nbx-net-admin}.service /etc/systemd/system/nbx-net-admin.socket /var/lib/nostalgiabox /srv/nostalgiabox; do
      [[ ! -e $n && ! -L $n ]] || { printf 'Installation existante : %s ; voir MIGRATION.md\n' "$n" >&2;exit 1; }
    done
    for n in nbxweb nostalgiabox nbxcontrol; do
      if getent group "$n" >/dev/null || getent passwd "$n" >/dev/null; then printf 'Compte ou groupe existant : %s\n' "$n" >&2; exit 1; fi
    done
    for c in groupadd useradd usermod runuser python3 openssl systemctl ffmpeg; do command -v "$c" >/dev/null; done
    python3 -I -c 'import sys; assert sys.version_info>=(3,9)'
    ;;
  *) usage;;
esac
unit=$root/etc/systemd/system
etc=$root/etc/nostalgiabox
app=$root/opt/nostalgiabox
web=$root/usr/local/lib/nbxweb
install -d -m 755 "$unit" "$app" "$web/web" "$etc" "$root/srv/nostalgiabox/media/Videos" "$root/srv/nostalgiabox/media/_breaks"
install -m 644 deploy/nbxweb.service deploy/nostalgiabox.service deploy/nbx-wait-wired.service deploy/nbx-net-admin.{service,socket} "$unit/"
install -m 644 deploy/config.yaml deploy/studio.env "$etc/"
install -m 644 nbxweb.py nbx_health.py nbx_snapshots.py nbx_metadata.py nbx_network.py nbx_net_admin.py nbx_public.py "$web/"
install -d -m 755 "$web/integrations/jeedom"
install -m 644 integrations/jeedom/NostalgiaBox.php "$web/integrations/jeedom/"
install -m 644 web/{template.html,studio.css,admin.js,nettools.js,maintenance.js,controls.js,tv-samples.js,station.js,navigation.js,locale.js} web/{studio,maintenance}.{en,de,es,it,nl,pt}.json "$web/web/"
if [[ -z $bundle ]]; then
install -d -m 755 "$app/nostalgiabox/input" "$app/nostalgiabox/assets/fonts"
install -m 644 README.md LICENSE pyproject.toml "$app/"
install -m 644 nostalgiabox/*.py "$app/nostalgiabox/"
install -m 644 nostalgiabox/input/*.py "$app/nostalgiabox/input/"
install -m 644 nostalgiabox/assets/fonts/* "$app/nostalgiabox/assets/fonts/"
fi
if [[ -n $root ]]; then
  install -d -m 700 "$root/var/lib/nostalgiabox" "$root/var/lib/nostalgiabox/fonts"
  printf 'Staging sans activation : %s\n' "$root"; exit 0
fi
# The incoming archive needs no root access after copying. Pip and media generation run unprivileged.
groupadd --system nbxcontrol
useradd --system --user-group --home-dir /var/lib/nostalgiabox --no-create-home --shell /usr/sbin/nologin nostalgiabox
useradd --system --user-group --no-create-home --shell /usr/sbin/nologin nbxweb
for g in video render audio input; do if getent group "$g" >/dev/null; then usermod -aG "$g" nostalgiabox; fi; done
install -d -m 700 -o nostalgiabox -g nostalgiabox /var/lib/nostalgiabox /var/lib/nostalgiabox/fonts
chown -R nostalgiabox:nostalgiabox "$app"
if [[ $profile == drm ]]; then
  install -d -m 755 "$unit/nostalgiabox.service.d"
  install -m 644 deploy/drm.conf "$unit/nostalgiabox.service.d/console.conf"
fi
if [[ -n $bundle ]]; then
  stage=$(mktemp -d /var/tmp/nbx-bootstrap.XXXXXXXX)
  trap 'unlink "$stage/studio.bundle"; rmdir "$stage"' EXIT
  chgrp nostalgiabox "$stage";chmod 0750 "$stage"
  install -m 0640 -g nostalgiabox "$bundle" "$stage/studio.bundle"
  cd /
  runuser -u nostalgiabox -- git -c core.hooksPath=/dev/null clone --branch studio --single-branch --no-tags "$stage/studio.bundle" "$app"
  runuser -u nostalgiabox -- git -C "$app" remote remove origin
fi
cd "$app"
runuser -u nostalgiabox -- python3 -m venv .venv
runuser -u nostalgiabox -- .venv/bin/python -m pip install -e '.[studio]'
runuser -u nostalgiabox -- .venv/bin/python -c 'import mpv, evdev, PIL.Image, yaml'
runuser -u nostalgiabox -- .venv/bin/python -m nostalgiabox --generate-assets
umask 077
python3 -I - "$etc/studio.env" "$profile" <<'PY'
import sys
from pathlib import Path
path=Path(sys.argv[1])
path.write_text(path.read_text().replace("NBX_DISPLAY=auto", "NBX_DISPLAY="+sys.argv[2]))
PY
openssl rand -hex 32 > "$etc/admin"
openssl rand -hex 32 > "$etc/automation"
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' -addext 'subjectAltName=IP:127.0.0.1' -keyout "$etc/key" -out "$etc/cert"
systemctl daemon-reload
systemctl enable --now nostalgiabox.service nbxweb.service
printf 'HTTPS local 127.0.0.1:8443. Clés : %s/admin et %s/automation. Pour le LAN : docs/INSTALLATION.md\n' "$etc" "$etc"