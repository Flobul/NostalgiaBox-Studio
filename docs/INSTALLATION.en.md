# Installing NostalgiaBox Studio

[Français](INSTALLATION.md) · **English** · [Deutsch](INSTALLATION.de.md) · [Italiano](INSTALLATION.it.md) · [Español](INSTALLATION.es.md) · [Português](INSTALLATION.pt.md) · [Nederlands](INSTALLATION.nl.md)

> Machine translation. Check the French original before running administrative commands. Screenshots show the French interface.
>
> **Use the installer only on a fresh machine. Never run it to update an existing installation.**

[Illustrated guide](GUIDE.en.md) · [Migration and backup](MIGRATION.en.md) · [Maintenance](MAINTENANCE.en.md) · [Integrations](INTEGRATIONS.en.md)

**Target: Linux with systemd, on physical or virtual equipment.** This edition does not impose any brand of processor, graphics card, remote control or disk. The installer is reserved for a blank machine. It creates users, generates secrets, installs the player and panel, and then activates their services. Do not launch it on an existing box to "update".

## Which profile to choose?

| Target | First test | What to check |
| --- | --- | --- |
| Raspberry Pi running Linux, HDMI display, no desktop environment | `drm` | KMS driver, HDMI output and sound. This profile reserves the tty1 console. Keep another way to access the device. |
| Mini PC, PC or dedicated ARM board with a display | `drm` without a desktop environment, or `auto` if mpv already has a usable video output | The service account needs access to the graphics device and audio output. No particular hardware brand is required. |
| Linux VM without a display or test server | `headless` | Playback and web panel without video or sound on the host. Check the screenshots. For IR, pass the USB receiver through to the guest. |
| VM with a display or device where hardware decoding fails | `software` | Disables hardware decoding, not the display. A working video output and sufficient CPU capacity are still required. |

`auto` does not force a video engine and does not give the service access to another user's desktop. `drm` uses `vo=gpu` with the DRM context of mpv, to check on the card and its driver.[14] Do not choose this profile if a graphical session already has the device. `headless` uses null video and audio outputs; it does not stream to a browser. CRT effects and physical display require a compatible output. For a new device, first validate a single file, without a filter.

## Prerequisite

- Linux with systemd as system manager, Python system 3.9 or later (3.10 minimum voice), `venv`, OpenSSL with `-addext`, FFmpeg, libmpv, and account creation utilities. Units use `LoadCredential=` to return secrets to HTTPS; provide a systemd that supports it (247 or later).[13]
- Example below for **Debian 13** with `libmpv2`.[9] Adapt the library name, compilation tools, headers and packages to the distribution repository. Panel package updates only manage **APT** systems.
- Connection necessary to recover dependencies during installation, unless a suitable mirror or cache is already in place. Local playback and remote control then independent of the cloud.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

For storage, also install `cifs-utils` for SMB and/or `nfs-common` for NFS if necessary. For HDMI -CEC, provide a compatible adapter and `cec-client`. The basic installation favours web remote control and a possible receiver FLIRC, without mandatory CEC.

## Preparing sources

Use the full copy **Studio**, not an upstream virgin clone. Check the presence of `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` and `scripts/install-studio.sh`. If you leave the source archive, uncompress it on the target and then place yourself at its root. It contains working files and not history Git. For a privileged installation, use a reviewed copy that neither the player nor other users can edit. The installer does not execute script downloaded by the browser.

**Repetition without privileges, optional**:

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

The destination must be missing. This mode prepares files, not venv, accounts, secrets or services. Do not pass this folder as a target for a real installation. The production paths are those of the next section.

## First installation only

### A. From copy or archive, without Git

On a **new target**, from the root of Studio, choose **only one** command. Copy mode can be used immediately, even if changes to this fork have not yet been committed. It does not create `.git`. The Git update button will therefore not be able to update this copy; use B if you need it.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

`auto` and `software` are also accepted. In case of failure, raise the step and the existing paths. L-installer does not erase anything to start again; do not force it on a partial installation.

### B. With a clone Git up to date from the panel

This method requires that **Studio files are already versioned** in a trust repository, on the local branch `studio`. A bundle created on the original commit alone does not contain changes to the working directory. Do not transform an installation without Git into a clone by adding a `.git` arbitrary.

On the preparation station, **Without sudo**, in the clean clone:

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Transfer the bundle and a copy of the **Same revision** to the target. Compare the fingerprints of the transferred files and the SHA of the control to the result of `git bundle list-heads /chemin/absolu/studio.bundle`. The bundle is a code archive, not a container of secrets. On the target, use an absolute path out of the clone, and replace `drm` if necessary:

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

The local repository of the player does not need a `origin` or ID. The path of the created clone is `/opt/nostalgiabox`. In the maintenance policy, allow the deposit HTTPS of your fork and its branch. To change source, declare the accepted combinations; only compatible history, in fast advance, can apply. Choose another clone **Don't move** the service: if you actually move the player, also adapt its `WorkingDirectory`, `ExecStart` and venv. Never give any admin rights to the account of the player.

## First start

The default paths are shown in [deploy](../deploy). `nostalgiabox.service` executes the player, `nbxweb.service` the HTTPS server under a separate account. Both communicate by `/run/nbx-control/remote.sock`. The status and configuration folders are separated from the code.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Place a compatible personal video in `/srv/nostalgiabox/media/Videos/` (majuscule, without accent). The player must be able to cross all directories and play the file. Do not change the rights of all NAS. The `_breaks` folder is reserved for interludes.
2. Open **`https://127.0.0.1:8443/`** on the player. From another computer, you can keep the local connection with `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box`, then use the same URL on this computer. Use a SSH personnel account, not service accounts. Check the identity of host SSH. The local port must remain 8443, otherwise Host header will be different.
3. The self-signed certificate is created for `127.0.0.1` and valid for 365 days. Check the print on a trusted channel before entering the key. For a command line check on the player: `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` must show `200`. Do not disable the TLS check.
4. On a private console, see `/etc/nostalgiabox/admin` with `sudo less /etc/nostalgiabox/admin`. Choose the language of the panel, then enter the key in **Access key** → **Sign in**. Do not use the file `automation` to administer Studio. Do not send any keys by email or in a URL.
5. Open **Library → Scan → Refresh folders** and wait until the end of the search. In **Programming → Channels**, check channel **02 · Vidéos**, then click on **Save draft**. Try **Switch channels → Capture frame**. See [guide](GUIDE.en.md) to replace the original folder, add other channels and activate TV options.

## Open the panel to a local network phone

Keep the local loop if you don't need LAN. Otherwise, reserve a stable IPv4 to the player and one to the customers. In `/etc/nostalgiabox/studio.env`, the following values are **examples to be replaced**:

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` is the player address, `NBX_ALLOW` contains the authorized source addresses, separated by a comma without spaces. Keep the other lines. The bridge controls the pair address, host name and origin: use the exact IPv4 and port, not `0.0.0.0`, a DNS alias or port redirection. The old URL on the local loop will no longer work after this switch. Keep a local administration access or SSH.

If the Wi-Fi gets its address after the service starts, Studio waits up to ten minutes for the configured address to be available, without listening to other interfaces. An already used port remains an immediate error.

**Automatic data records.** Install `nbx_metadata.py` and `nbx_public.py` next to `nbxweb.py`, as well as the corresponding web files and drive. Updating only the page is not enough. The administrator's choice is saved in `metadata.enabled` in the private directory of the web service. Without activation, no automatic search on the Internet. The records remain in the base of the player, not on sharing.

**Optional TMDB key.** Also install the new `nbxweb.service` unit when upgrading: `StateDirectory=nbxweb-studio` reserves `/var/lib/nbxweb-studio` at the service (0700). The key entered in the catalog is saved in `tmdb` (0600), outside the media files and code. A systemd `LoadCredential=tmdb:…` identifier already configured remains a priority. Do not attach this directory to diagnostics.

Install a certificate and key corresponding to the chosen address. For a self-signed certificate, in a **shell root on the player**, after saving the existing pair and the environment file, adapt the IP and then prepare a separate pair:

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

After checking the IP and certificate, place the new files under the names `key` and `cert` (root, `0600` ) and restart **only** `nbxweb.service`. Check the new fingerprint on the phone. If Jeedom is used, also replace its copy of the public certificate. Restrict the local firewall to expected customers. Never redirect this port from the Internet. In case of problem, restore the old pair and `studio.env` together, then restart the bridge.

### Network and HTTPS access

Use `NBX_BIND=auto` instead of a fixed address to start without Wi-Fi. Studio tracks private IPv4 addresses of active Ethernet and Wi-Fi adapters across lease changes. Keep `NBX_ALLOW` restricted. Reserve the addresses and include them in the certificate; it is not regenerated automatically.

Install `nbx_network.py` beside `nbxweb.py`. Keep `NBX_BIND` and `NBX_ALLOW`. Include both IPs in the certificate (example: `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`) and retain existing names. Studio cannot change client trust or the certificate.

Optional editing requires a simple Debian setup with `ifupdown` and `iproute2`. Back up `/etc/network/interfaces` and keep local access. Non-empty includes and complex profiles are not editable. Use `dhclient` for DHCP metrics and `resolvconf` with its ifupdown hook for DNS.

The privileged service is disabled by default. After installing the root-owned files, check the unit paths before activation. An adapter serving a fixed HTTPS bind is protected. Do not stop the service during a trial.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## Adapting the machine

- **Remote control**: in `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` and `keyboard_name_filter: flirc` target the default receiver. Find the exact name with `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` if this module is available, or see `/proc/bus/input/devices`. For another receiver, specify a specific part of its name or an explicit `keyboard_devices` instead of the filter. Do not capture the general keyboard. A receiver added after boot may require a reboot of the player. See [Player → Remote control](GUIDE.en.md).
- **Other media root**: Adjust together `NBX_MEDIA_ROOT` in `studio.env`, `media_root` and the absolute `channels[].path` paths in the YAML, as well as `media_root` of maintenance. Each channel must initially designate a subfolder. Leave `prefer_usb: false` with profiles USB. Keep the same relative tree to find the episodes. Do not select `/` or a personal folder masked by `ProtectHome`.
- **Voice control**: see [Google Home and Jeedom](INTEGRATIONS.en.md). File `voice.env` is given only to the player. Do not store any secrets in YAML or in `studio.env`.
- **Storage/updates**: Follow the [procedure for the installation of the agent](MAINTENANCE.en.md) to activate them. It is separated from the player; no system rights are granted to the default panel. `apt` is disabled until the policy allows it. The paths and examples of NAS of the repository are not your profiles.
- **Change of profile**: Edit `NBX_DISPLAY` in `studio.env`. By going to `drm`, install `deploy/drm.conf` as `/etc/systemd/system/nostalgiabox.service.d/console.conf`; by leaving `drm`, save and remove this only supplement. Use `sudo systemctl daemon-reload` after changing the unit. Restart `nostalgiabox.service` after any change in the player's local configuration. It is not necessary to restart it for regular web editions.

### Option: Stop confirmed from a dedicated FLIRC

Disabled by default. For a USB `20a0:0001` receiver dedicated only to the player, with `keyboard_name_filter: flirc`, a `nostalgiabox.service` service under user `nostalgiabox` and its private homonymous group, leave `power_off_command: []`. The drive must belong to this group, not the web server. During a maintenance window, save the files previously concerned, check that no other application should receive the keys of this receiver, then install the files from the same version of the sources:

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

Replace `eventN` with the identified node; repeat for each interface of the receiver. On Debian 12, require `NBX_IR_DEDICATED=1`, **`nbx-flirc` present and `power-switch` absent from `CURRENT_TAGS`** (no history `TAGS` ). The rule retains an explicit label: with udev 252, removing the last label without replacing it can leave the old one in the event. Check that the descriptors of `systemd-logind` in `/proc` no longer point towards this FLIRC, and that the buttons in the case have not changed. If a control fails, do not activate the stop and do not try the Power key. Do not change the overall logind behavior.

The complement starts the socket with the player. Only the main process, controlled by UID and PID, can ask it to stop. Upon opening the receiver the player only sends `CHECK`. Check the log and **Player → Remote control**; the confirmation is disabled without any useful video output or if the control fails. Never validate the actual shutdown remotely without means of re-enable the machine. To disable, remove `99-ir-power.conf`, reload systemd, restart the player out of program then stop `nbx-power.socket`. Keep the rule as long as the FLIRC is used not to render the key to logind.

## Acceptance tests

On a test target, check the start without NAS, the HDMI, the sound and the keys, then the zapping, capturing and resuming of two channels after restarting. Check separately the return of storage and the refusal of other customers. On a VM without output, validate the JPEG and the API without concluding that output HDMI works. Do not test the actual updates on a production system without backup and shutdown window.

Controls from an isolated development copy, **without privileges**:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

To include SDK tests, add extra `voice` with Python 3.10+. To reproduce screens, install Playwright in the venv then Chromium, or provide `CHROME` with the Chrome path installed and skip Chromium installation. Use a private temporary directory and **short** for Unix sockets. These commands use locally generated content, not your videos:

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

The browser recipe exercises API HTTPS, mpv without screen and JPEG download. The IR signal is simulated; the TV menu captures come from the player's rendering. No installation, `apt-get upgrade`, remote flash, Google account call or hardware deployment is made.

## Sources

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable