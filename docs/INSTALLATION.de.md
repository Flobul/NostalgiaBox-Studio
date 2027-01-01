# NostalgiaBox Studio installieren

[Français](INSTALLATION.md) · [English](INSTALLATION.en.md) · **Deutsch** · [Italiano](INSTALLATION.it.md) · [Español](INSTALLATION.es.md) · [Português](INSTALLATION.pt.md) · [Nederlands](INSTALLATION.nl.md)

> Maschinelle Übersetzung. Prüfen Sie vor der Ausführung von Verwaltungsbefehlen das französische Original. Die Abbildungen zeigen die französische Oberfläche.
>
> **Verwenden Sie das Installationsprogramm nur auf einem frisch eingerichteten System. Starten Sie es niemals zur Aktualisierung einer bestehenden Installation.**

[Illustrierte Anleitung](GUIDE.de.md) · [Migration und Backup](MIGRATION.de.md) · [Instandhaltung](MAINTENANCE.de.md) · [Integrationen](INTEGRATIONS.de.md)

**Ziel: Linux mit systemd, auf physische oder virtuelle Geräte.** Diese Edition erlegt keine Marke von Prozessor, Grafikkarte, Fernbedienung oder Festplatte auf. Der Installateur ist für eine Blankmaschine reserviert. Es erstellt Benutzer, generiert Geheimnisse, installiert den Player und das Panel und aktiviert dann ihre Dienste. Starten Sie es nicht auf einer vorhandenen Box zum "Update".

## Welches Profil soll man wählen?

| Ziel | Erste Prüfung | Was zu überprüfen ist |
| --- | --- | --- |
| Raspberry Pi mit Linux und HDMI-Bildschirm, ohne grafische Desktop-Umgebung | `drm` | KMS-Treiber, HDMI-Ausgang und Ton. Das Profil reserviert die Konsole tty1. Halten Sie einen weiteren Zugang zum Gerät bereit. |
| Mini-PC, PC oder dediziertes ARM-Board mit Bildschirm | `drm` ohne Desktop-Umgebung oder `auto`, wenn mpv bereits einen Videoausgang nutzen kann | Das Dienstkonto benötigt Zugriff auf Grafikgerät und Audioausgang. Der Hersteller spielt keine Rolle. |
| Linux-VM ohne Bildschirm oder Testserver | `headless` | Wiedergabe und Weboberfläche ohne Bild und Ton auf dem Host. Prüfen Sie die Bildschirmfotos. Für Infrarot den USB-Empfänger an die VM durchreichen. |
| VM mit Bildschirm oder Gerät mit fehlerhafter Hardwaredekodierung | `software` | Deaktiviert die Hardwaredekodierung, nicht die Bildausgabe. Ein nutzbarer Videoausgang und genügend CPU-Leistung sind weiterhin erforderlich. |

`auto` erzwingt keine Video-Engine und gibt dem Dienst keinen Zugriff auf den Desktop eines anderen Benutzers. `drm` verwendet `vo=gpu` mit dem DRM-Kontext von mpv, um die Karte und ihren Treiber zu überprüfen.[14] Wählen Sie dieses Profil nicht aus, wenn eine grafische Sitzung bereits über das Gerät verfügt. `headless` verwendet null Video- und Audioausgänge; es wird nicht an einen Browser gestreamt. CRT-Effekte und physische Anzeige erfordern eine kompatible Ausgabe. Für ein neues Gerät validieren Sie zuerst eine einzelne Datei ohne Filter.

## Voraussetzung

- Linux mit systemd als Systemmanager, Systemversion von Python ab 3.9 (für die Sprachsteuerung mindestens 3.10), `venv`, OpenSSL mit `-addext`, FFmpeg, libmpv und Werkzeuge zum Anlegen von Benutzerkonten. Die Dienste übergeben die Zugangsdaten mit `LoadCredential=` an HTTPS. Dafür ist systemd ab Version 247 erforderlich.[13]
- Beispiel unten für **Debian 13** mit `libmpv2`.[9] Passen Sie den Bibliotheksnamen, die Compilation-Tools, Header und Pakete an das Distributions-Repository an. Panelpaket-Updates verwalten nur **APT** Systeme.
- Verbindung, die notwendig ist, um Abhängigkeiten während der Installation wiederherzustellen, es sei denn, ein geeigneter Spiegel oder Cache ist bereits vorhanden. Lokale Wiedergabe und Fernbedienung sind dann unabhängig von der Cloud.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

Für die Lagerung ist auch `cifs-utils` für SMB und/oder `nfs-common` für NFS zu installieren, falls erforderlich. Für HDMI-CEC einen kompatiblen Adapter und `cec-client`. Die Basisinstallation bevorzugt eine Webfernbedienung und einen möglichen Empfänger FLIRC, ohne obligatorische CEC.

## Vorbereiten von Quellen

Verwenden Sie die vollständige Kopie **Studio**, nicht einen vorgeschalteten jungfräulichen Klon. Überprüfen Sie das Vorhandensein von `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` und `scripts/install-studio.sh`. Wenn Sie das Quellarchiv verlassen, dekomprimieren Sie es auf dem Ziel und platzieren Sie sich dann an der Wurzel. Es enthält Arbeitsdateien und nicht die Geschichte Git. Verwenden Sie für eine privilegierte Installation eine überprüfte Kopie, die weder der Player noch andere Benutzer bearbeiten können. Der Installer führt kein vom Browser heruntergeladenes Skript aus.

**Wiederholung ohne Rechte, optional**:

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

Der Bestimmungsort muss abwesend sein. Dieser Modus bereitet Dateien vor, nicht venv, Konten, Geheimnisse oder Dienste. Übergeben Sie diesen Ordner nicht als Ziel für eine echte Installation. Die Produktionspfade sind die im folgenden Abschnitt.

## Nur für die Erstinstallation

### A. Aus Kopie oder Archiv, ohne Git

Wählen Sie auf einem **Neues Ziel** aus der Wurzel von Studio den Befehl **nur eine**. Der Kopiermodus kann sofort verwendet werden, auch wenn Änderungen an dieser Gabel noch nicht vorgenommen wurden. Es erstellt nicht `.git`. Der Git Update-Button kann diese Kopie daher nicht aktualisieren; verwenden Sie B, wenn Sie es benötigen.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

`auto` und `software` werden ebenfalls akzeptiert. Im Falle eines Scheiterns heben Sie den Schritt und die vorhandenen Pfade an. L-Installer löscht nichts, um wieder zu starten; erzwingen Sie es nicht bei einer Teilinstallation.

### B. Mit einem Klon Git auf dem neuesten Stand aus dem Panel

Dieses Verfahren benötigt **Studio Dateien sind bereits versioniert** in einer Treuhandeinlage, auf der lokalen Verzweigung `studio`. Ein Bundle, das allein auf dem ursprünglichen Commit erstellt wurde, enthält keine Änderungen am Arbeitsverzeichnis. Verwandeln Sie eine Anlage ohne Git nicht in einen Klon, indem Sie eine beliebige `.git` hinzufügen.

Auf der Präparationsstation, **Ohne Sudo**, im sauberen Klon:

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Übertragen Sie das Bundle und eine Kopie von **Gleiche Revision** auf das Ziel. Vergleichen Sie die Fingerabdrücke der übertragenen Dateien und die SHA des Steuerelements mit dem Ergebnis von `git bundle list-heads /chemin/absolu/studio.bundle`. Das Bundle ist ein Code-Archiv, kein Container von Geheimnissen. Verwenden Sie auf dem Ziel einen absoluten Pfad aus dem Klon und ersetzen Sie bei Bedarf `drm`:

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

Das lokale Repository des Spielers benötigt keine `origin` oder ID. Der Pfad des erstellten Klons ist `/opt/nostalgiabox`. Lassen Sie in der Wartungsrichtlinie die Einzahlung HTTPS Ihrer Gabel und ihres Zweigs zu. Um die Quelle zu ändern, deklarieren Sie die akzeptierten Kombinationen; nur kompatible Geschichte, im schnellen Voraus, kann gelten. Wählen Sie einen anderen Klon **Beweg dich nicht** den Dienst: Wenn Sie den Spieler tatsächlich bewegen, passen Sie auch seinen `WorkingDirectory`, `ExecStart` und venv an. Geben Sie niemals Administratorrechte an das Konto des Spielers.

## Erster Start

Die Standardpfade sind in [deploy](../deploy) dargestellt. `nostalgiabox.service` führt das Laufwerk, `nbxweb.service` den HTTPS-Server unter einem separaten Konto aus. Beide kommunizieren durch `/run/nbx-control/remote.sock`. Die Status- und Konfigurationsordner sind vom Code getrennt.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Platzieren Sie ein kompatibles persönliches Video in `/srv/nostalgiabox/media/Videos/` (majuscule, ohne Akzent). Der Spieler muss in der Lage sein, alle Verzeichnisse zu durchqueren und die Datei abzuspielen. Ändern Sie nicht die Rechte aller NAS. Der Ordner `_breaks` ist für Zwischenspiele reserviert.
2. Öffnen Sie **`https://127.0.0.1:8443/`** auf dem Player. Von einem anderen Computer aus können Sie die lokale Verbindung mit `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box` beibehalten und dann die gleiche URL auf diesem Computer verwenden. Verwenden Sie ein SSH-Personalkonto, nicht Dienstkonten. Überprüfen Sie die Identität von Host SSH. Der lokale Port muss 8443 bleiben, sonst wird der Host-Header anders sein.
3. Das selbstsignierte Zertifikat wird für `127.0.0.1` erstellt und ist 365 Tage gültig. Überprüfen Sie den Druck auf einem vertrauenswürdigen Kanal, bevor Sie den Schlüssel eingeben. Für eine Befehlszeilenüberprüfung des Spielers: `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` muss `200` anzeigen. Deaktivieren Sie den TLS-Check nicht.
4. Auf einer privaten Konsole siehe `/etc/nostalgiabox/admin` mit `sudo less /etc/nostalgiabox/admin`. Wählen Sie die Sprache des Panels, geben Sie dann den Schlüssel in **Zugriffsschlüssel** → **Anmelden** ein. Verwenden Sie die Datei `automation` nicht, um Studio zu verwalten. Senden Sie keine Schlüssel per E-Mail oder in einer URL.
5. Öffnen Sie **Mediathek → Durchsuchen → Ordner aktualisieren** und warten Sie bis zum Ende der Suche. In **Programmplanung → Sender** checken Sie Kanal **02 · Vidéos**, klicken Sie dann auf **Entwurf speichern**. Versuchen Sie **Umschalten → Bild erfassen**. Sehen Sie [Führung](GUIDE.de.md), um den Originalordner zu ersetzen, andere Kanäle hinzuzufügen und TV-Optionen zu aktivieren.

## Öffnen Sie das Panel zu einem lokalen Netzwerktelefon

Halten Sie die lokale Schleife, wenn Sie kein LAN benötigen. Andernfalls reservieren Sie eine stabile IPv4 für den Player und eine für die Kunden. In `/etc/nostalgiabox/studio.env` sind die folgenden Werte **Beispiele, die zu ersetzen sind**:

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` ist die Spieleradresse, `NBX_ALLOW` enthält die autorisierten Quelladressen, getrennt durch ein Komma ohne Leerzeichen. Die anderen Zeilen behalten. Die Bridge steuert die Paaradresse, den Hostnamen und die Herkunft: Verwenden Sie die genaue IPv4 und den Port, nicht `0.0.0.0`, einen DNS-Alias oder eine Portumleitung. Die alte URL auf der lokalen Schleife funktioniert nach diesem Wechsel nicht mehr. Halten Sie einen lokalen Verwaltungszugriff oder SSH.

Wenn der Wi-Fi nach dem Start des Dienstes seine Adresse erhält, wartet Studio bis zu zehn Minuten, bis die konfigurierte Adresse verfügbar ist, ohne auf andere Schnittstellen zu hören. Ein bereits verwendeter Port bleibt ein sofortiger Fehler.

**Automatische Datensätze.** Installieren Sie `nbx_metadata.py` und `nbx_public.py` neben `nbxweb.py`, sowie die entsprechenden Webdateien und das Laufwerk. Aktualisieren nur der Seite ist nicht genug. Die Auswahl des Administrators wird in `metadata.enabled` im privaten Verzeichnis des Webdienstes gespeichert. Ohne Aktivierung keine automatische Suche im Internet. Die Datensätze bleiben in der Basis des Players, nicht beim Teilen.

**Optional TMDB Schlüssel.** Installieren Sie auch die neue `nbxweb.service`-Einheit beim Upgrade: `StateDirectory=nbxweb-studio` reserviert `/var/lib/nbxweb-studio` beim Service (0700). Der im Katalog eingegebene Schlüssel wird in `tmdb` (0600) außerhalb der Mediendateien und des Codes gespeichert. Eine bereits konfigurierte systemd `LoadCredential=tmdb:…`-Kennung bleibt eine Priorität. Fügen Sie dieses Verzeichnis nicht an die Diagnose an.

Installieren Sie ein Zertifikat und einen Schlüssel entsprechend der gewählten Adresse. Für ein selbstsigniertes Zertifikat passen Sie nach dem Speichern des vorhandenen Paares und der Umgebungsdatei in einem **Shell Root auf dem Player** die IP an und bereiten Sie dann ein separates Paar vor:

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

Nach Prüfung der IP und des Zertifikats legen Sie die neuen Dateien unter den Namen `key` und `cert` (root, `0600` ) und starten Sie **nur** `nbxweb.service` neu. Überprüfen Sie den neuen Fingerabdruck auf dem Telefon. Wenn Jeedom verwendet wird, ersetzen Sie auch die Kopie des öffentlichen Zertifikats. Beschränken Sie die lokale Firewall auf erwartete Kunden. leiten Sie diesen Port niemals aus dem Internet um. Stellen Sie im Falle eines Problems das alte Paar und `studio.env` zusammen wieder her, und starten Sie die Brücke neu.

### Netzwerk und HTTPS-Zugriff

Mit `NBX_BIND=auto` statt einer festen Adresse startet Studio auch ohne WLAN und folgt den privaten IPv4-Adressen aktiver Ethernet- und WLAN-Karten bei Adresswechseln. Behalten Sie die Einschränkungen von `NBX_ALLOW` bei. Reservieren Sie die Adressen und nehmen Sie sie ins Zertifikat auf. Es wird nicht automatisch erneuert.

Installieren Sie `nbx_network.py` neben `nbxweb.py`. Behalten Sie `NBX_BIND` und `NBX_ALLOW` bei. Nehmen Sie beide IPs ins Zertifikat auf (Beispiel: `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`) und behalten Sie die bisherigen Namen. Studio ändert weder Zertifikat noch Vertrauenseinstellungen.

Die optionale Bearbeitung erfordert eine einfache Debian-Konfiguration mit `ifupdown` und `iproute2`. `/etc/network/interfaces` sichern und lokalen Zugang behalten. Nicht leere Einbindungen und komplexe Profile sind nicht bearbeitbar. Für DHCP-Metriken `dhclient` und für DNS `resolvconf` mit ifupdown-Integration verwenden.

Der privilegierte Dienst ist standardmäßig deaktiviert. Nach Installation der Dateien mit Eigentümer root vor der Aktivierung die Pfade in den Units prüfen. Die Karte mit fester HTTPS-Bindung ist geschützt. Den Dienst während des Tests nicht stoppen.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## Anpassung der Maschine

- **Fernbedienung**: in `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` und `keyboard_name_filter: flirc` auf den Standard-Empfänger zielen. Den genauen Namen mit `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` finden, wenn dieses Modul verfügbar ist, oder siehe `/proc/bus/input/devices`. Für einen anderen Empfänger geben Sie einen bestimmten Teil seines Namens oder einen expliziten `keyboard_devices` anstelle des Filters an. Erfassen Sie nicht die allgemeine Tastatur. Ein nach dem Booten hinzugefügter Empfänger erfordert möglicherweise einen Neustart des Players. siehe [Spieler: Fernbedienung](GUIDE.de.md).
- **Sonstige Medienwurzeln**: `NBX_MEDIA_ROOT` in `studio.env`, `media_root` und die absoluten `channels[].path` Pfade in der YAML sowie `media_root` der Wartung zusammenstellen. Jeder Sender muss zunächst einen Unterordner bezeichnen. `prefer_usb: false` mit Profilen USB lassen. Behalten Sie den gleichen relativen Baum, um die Episoden zu finden. Wählen Sie nicht `/` oder einen persönlichen Ordner, der von `ProtectHome` maskiert ist.
- **Sprachsteuerung**: siehe [Google Home und Jeedom](INTEGRATIONS.de.md). Datei `voice.env` wird nur dem Spieler übergeben. Speichern Sie keine Geheimnisse in YAML oder in `studio.env`.
- **Speicherung/Updates**: Folgen Sie dem [Verfahren zur Installation des Agenten](MAINTENANCE.de.md), um sie zu aktivieren. Es ist vom Spieler getrennt; keine Systemrechte werden dem Standard-Panel gewährt. `apt` wird deaktiviert, bis die Richtlinie es erlaubt. Die Pfade und Beispiele von NAS des Repository sind nicht Ihre Profile.
- **Profiländerung**: Bearbeiten `NBX_DISPLAY` in `studio.env`. Wenn Sie zu `drm` gehen, installieren Sie `deploy/drm.conf` als `/etc/systemd/system/nostalgiabox.service.d/console.conf`; wenn Sie `drm` verlassen, speichern und entfernen Sie diese einzige Ergänzung. Verwenden Sie `sudo systemctl daemon-reload` nach dem Wechsel des Geräts. Starten Sie `nostalgiabox.service` neu, nachdem Sie die lokale Konfiguration des Spielers geändert haben. Es ist nicht notwendig, sie für normale Web-Editionen neu zu starten.

### Option: Stop bestätigt von einem dedizierten FLIRC

Standardmäßig deaktiviert. Für einen USB `20a0:0001` Empfänger, der nur dem Spieler gewidmet ist, mit `keyboard_name_filter: flirc`, einem `nostalgiabox.service` Dienst unter Benutzer `nostalgiabox` und seiner privaten homonymen Gruppe, verlassen Sie `power_off_command: []`. Das Laufwerk muss zu dieser Gruppe gehören, nicht zum Webserver. Während eines Wartungsfensters speichern Sie die zuvor betroffenen Dateien, überprüfen Sie, ob keine andere Anwendung die Schlüssel dieses Empfängers erhalten sollte, und installieren Sie dann die Dateien aus der gleichen Version der Quellen:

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

Ersetzen Sie `eventN` durch den identifizierten Knoten; wiederholen Sie für jede Schnittstelle des Empfängers. Am Debian 12 fordern Sie `NBX_IR_DEDICATED=1`, **`nbx-flirc` vorhanden und `power-switch` abwesend von `CURRENT_TAGS`** (keine Historie `TAGS` ). Die Regel behält ein explizites Label bei: Mit udev 252 kann das Entfernen des letzten Labels ohne Ersetzen das alte im Ereignis verlassen. Überprüfen Sie, ob die Deskriptoren von `systemd-logind` in `/proc` nicht mehr auf diesen FLIRC zeigen und dass sich die Tasten im Fall nicht geändert haben. Wenn eine Steuerung fehlschlägt, aktivieren Sie nicht den Stop und versuchen Sie nicht den Power-Key. Ändern Sie nicht das gesamte Anmeldeverhalten.

Die Ergänzung startet die Steckdose mit dem Laufwerk. Nur der Hauptprozess, der von UID und PID gesteuert wird, kann ihn auffordern, zu stoppen. Beim Öffnen des Empfängers sendet der Antrieb nur `CHECK`. Überprüfen sie das protokoll und **Player → Fernbedienung**; die bestätigung wird ohne nützliche videoausgabe deaktiviert oder wenn das steuerelement fehlschlägt. Überprüfen Sie niemals die tatsächliche Abschaltung aus der Ferne, ohne dass die Maschine wieder aktiviert wird. Um zu deaktivieren, entfernen Sie `99-ir-power.conf`, laden Sie systemd neu, starten Sie das Laufwerk aus dem Programm heraus und stoppen Sie dann `nbx-power.socket`. Halten Sie sich an die Regel, solange der FLIRC verwendet wird, um den Schlüssel zum Anmelden nicht zu rendern.

## Abnahmetests

Prüfen Sie auf einem Testziel den Start ohne NAS, den HDMI, den Sound und die Tasten, dann das Zapping, das Capture und die Wiederaufnahme von zwei Sender nach dem Neustart. Überprüfen Sie separat die Rückgabe des Speichers und die Ablehnung anderer Kunden. Validieren Sie auf einer VM ohne Ausgabe das JPEG und die API, ohne zu dem Schluss zu kommen, dass Ausgabe HDMI funktioniert. Testen Sie nicht die tatsächlichen Updates auf einem Produktionssystem ohne Backup und Abschalten Fenster.

Kontrollen aus einer isolierten Entwicklungskopie, **ohne Privilegien**:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

Um SDK-Tests einzuschließen, fügen Sie zusätzliche `voice` mit Python 3.10+ hinzu. Um Bildschirme zu reproduzieren, installieren Sie Playwright im Venv und dann Chromium oder stellen Sie `CHROME` den installierten Chrome-Pfad bereit und überspringen Sie die Chromium-Installation. Verwenden Sie ein privates temporäres Verzeichnis und **kurz** für Unix-Sockets. Diese Befehle verwenden lokal generierte Inhalte, nicht Ihre Videos:

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

Das Browser-Rezept übt API HTTPS, mpv ohne Bildschirm und JPEG-Download aus. Das IR-Signal wird simuliert; die TV-Menüaufnahmen stammen aus dem Rendering des Spielers. Es wird keine Installation, `apt-get upgrade`, Remote-Flash, Google-Kontoanruf oder Hardware-Bereitstellung durchgeführt.

## Quellen

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable