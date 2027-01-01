# Optionale Wartung von NostalgiaBox

[Français](MAINTENANCE.md) · [English](MAINTENANCE.en.md) · **Deutsch** · [Italiano](MAINTENANCE.it.md) · [Español](MAINTENANCE.es.md) · [Português](MAINTENANCE.pt.md) · [Nederlands](MAINTENANCE.nl.md) · [Illustrierte Anleitung](GUIDE.de.md)

> Maschinelle Übersetzung. Prüfen Sie vor der Ausführung von Verwaltungsbefehlen das französische Original. Die Abbildungen zeigen die französische Oberfläche.

Player und Fernbedienung funktionieren auch ohne diese Komponente. Fehlt der Socket, melden beide Administrationsbereiche, dass die Wartung nicht verfügbar ist, und bieten einen neuen Versuch an. Es gibt keinen Ersatzbefehl über `sudo`.

## Verwaltung in Studio 1.5.0

- **Informationen**: Ein Strich steht für fehlende Werte. CPU-Last und Durchsatz brauchen zwei Messungen. Gefilterte Protokolle zeigen Uhrzeit, Priorität und erkannte Kategorien, keine Rohtexte. SMART hängt vom Laufwerk, den Berechtigungen und `smartctl` ab. Fehlende Werte sind keine Entwarnung. Das Debian-Paket `smartmontools` enthält dieses Werkzeug. Eine Abfrage erfordert keine laufende Überwachung.
- **Dienste**: Neustarts sind standardmäßig gesperrt. Lokale Administratoren können `NBX_SERVICE_RESTART=1` in der Umgebung von `nbx-maint` setzen. Im Standby in Studio bestätigen. Danach neu laden und den Zustand prüfen. Die Annahme garantiert keinen Erfolg. Die Netzwerkwiederherstellung ist ausgeschlossen.
- **Speicher**: Zugelassene USB-Laufwerke werden erst im Leerlauf automatisch eingebunden. Nach manuellem Aushängen abziehen und erneut anschließen. Kein erzwungenes Aushängen. Der Explorer zeigt nur den Index. Klappen Sie Ordner im Baum auf oder wählen Sie eine Ebene im Pfad. Zurück und Weiter behalten die zuletzt angezeigte Seite bei.
- **Sender**: Ohne feste Dateiauswahl greift beim Neuaufbau des Programms ein separater Ersatzordner, wenn alle regulären Ordner offline sind. Keine sofortige Umschaltung während der Wiedergabe.
- **Sicherungen**: Manuell oder alle ein bzw. sieben Tage exportieren. Der Zeitplan ist zunächst aus. Nach geprüftem Schreiben bleiben 1–30 Exporte (Standard: 7) im privaten Gateway-Verzeichnis `snapshots/`. Eine externe Kopie herunterladen. Medien und Systemabbilder fehlen. Vor dem Wiederherstellen die Vorschau prüfen.

Siehe [Netzwerkwerkzeuge](NETTOOLS.md) und [Player-Releases](RELEASES.md). Ein TAR-Archiv allein genügt nicht. `care.py` und `release.py` mit den übrigen Agentenmodulen installieren.

## Lokale Installation (ARM-Karte, PC oder VM Linux )

Voraussetzungen: systemd, Python System ≥ 3.9 mit Standardbibliothek, separate und nicht privilegierte Konten `nostalgiabox` (Spieler) und `nbxweb` (Gruppe `nbxweb`). Reservieren Sie dieses letzte Konto bei Bridge HTTPS. Beide sollten keine administrativen Rechte haben, Zugriff auf die Containermaschine haben oder Einheiten, Systemausführbarkeiten oder Richtliniendateien einschreiben.

Je nach Profil: Git und CA-Zertifikate für HTTPS, `apt-get` für Debian und Derivate, `mount` / `umount` von util-linux, `cifs-utils` für SMB, `nfs-common` für NFS, udev und Kerneltreiber für das USB-Dateisystem. Die erwarteten ausführbaren Dateien sind in `/usr/bin`. Übertragen Sie in einer VM das USB-Gerät, nicht nur eine virtuelle Festplatte.

**Separate Vertrauensquellen.** Der Bediener untersucht die Komponente und stellt sie aus einem Archiv oder einem Root-geschützten Vorbereitungsbereich bereit. Starten Sie diese Befehle niemals vom Klon, der durch `nostalgiabox` geändert werden kann, noch zeigen Sie den Dienst oder einen symbolischen Link darauf. Der HTTPS-Server, das zusammengebaute Panel und ihre Einheiten müssen auch separat installiert werden. Die Git-Spielerupdates duplizieren nichts Besonderes.

Beispiel für **erste Installation**, root, von der Wurzel dieser verifizierten Kopie:

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Erstellen Sie **Lokal** `/etc/nbx-maint/policy.json`, root owner, mode `0600`, indem Sie das Beispiel anpassen. Aktivieren Sie keine fiktiven Profile. `{}` ist eine gültige Richtlinie ohne Rechte. Niemals bestehende Richtlinien oder Geheimnisse beim Upgrade überschreiben. Alle übergeordneten Verzeichnisse von geschützten Dateien, Media Root und Clone müssen zu root gehören, ohne Gruppenlink oder Schreiben oder andere. Der Media Root ist ein dediziertes lokales Verzeichnis, nicht die Konfiguration oder editierbare Datenordner des Players.

Nach der Konfiguration, Off-Grid-Verifizierung und dann starten:

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Erwartetes Ergebnis für den Socket: `660 root:nbxweb`. Die Einheit bereitet `/run/nbx-maint` und `/var/lib/nbx-maint` vor; sie verbleibt im Montageraum des Hosts. Fügen Sie nicht `PrivateTmp`, `PrivateMounts` oder eine Isolation der Pfade hinzu, die ihre Montage für den Spieler maskieren würden. Es startet `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` seit `/`, ohne venv, `site` noch Import vom Spieler. **Kein Link** seit `/usr/local/lib/nbx-maint` um `/opt/nostalgiabox`.

Jede Änderung der Richtlinien erfordert `systemctl restart nbx-maint.service` **nach Abschluss der Arbeiten**. Jede Operation liest die Richtlinie vor dem Start erneut durch; eine Differenz blockiert die Arbeit und die automatische Wiederverbindung bis zum Neustart. Ein Neustart ungültig macht die Vorschau und verliert die Historie im Speicher. Die bereits montierten Träger bleiben montiert. Entfernen Sie kein Profil, bevor Sie es zerlegt haben.

## Politik

Siehe [`maintenance/policy.example.json`](../maintenance/policy.example.json). Die vier Felder sind optional: `git` und `mounts` sind standardmäßig leere Listen, `apt` ist `false`, `media_root` ist `/srv/nostalgiabox/media`. Unbekannte oder wiederholte Schlüssel und falsche Typen werden abgelehnt. Limits: 64 Kio, 16 Profile pro Liste, `id` eindeutig in der Liste (1 bis 40 Zeichen ASCII, anfänglich alphanumerisch dann alphanumerisch, `_` oder `-`). Pfade und Quellen sind auf 240 Zeichen begrenzt; kein Leerzeichen, Optionen, `..` oder Shell-Metazeichen.

### Beispiel: Ihre Gabel und eine USB Festplatte

Auf dem Player heben Sie das Dateisystem und die UID des Datenvolumens mit `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS` an. Identifizieren Sie das richtige Volumen, ohne sich auf den Namen `sda` oder `sdb` zu verlassen. Für das Laufwerk überprüfen Sie den Arbeitsordner mit `systemctl show nostalgiabox.service -p WorkingDirectory`. Der Repository-Pfad, Media Root und Mount-Punkt sind **Drei verschiedene Standorte**.

Beispiel `/etc/nbx-maint/policy.json` für eine Git-Installation. Ersetzen Sie Konto, Zweig, Pfad, UUID und Volumentyp. Verwenden Sie im Kopiermodus `"git": []`; ohne Festplatte, `"mounts": []`. Wenn eine Richtlinie bereits existiert, speichern Sie sie und vervollständigen Sie die Listen, anstatt die Datei zu ersetzen.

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

1. Die Datei wird mit dem Befehl Python des vorherigen Abschnitts überprüft. Warten Sie, bis die Aufgaben abgeschlossen sind und starten oder den Agenten neu starten. **Aktualisierungen** muss den gewählten Pfad und Branch vorschlagen. Um zwei Forks oder zwei Branchs vorzuschlagen, fügen Sie einen zweiten Eintrag in `git` mit einem anderen `id` hinzu.
2. In **Mediathek → Speicher** wird `archives` eingehängt und dann die Wiederverbindung aktiviert, wenn Sie möchten. In diesem Beispiel ist das Verzeichnis `/srv/nostalgiabox/media/archives`. In **Programmplanung** aktualisieren Sie die Ordner und öffnen `archives`, um einen Unterordner auszuwählen. Der angezeigte Name ist der des Profils, nicht der Hardwarename der Festplatte.
3. Um einen NAS hinzuzufügen, nehmen Sie den SMB- oder NFS-Eintrag aus der Beispieldatei mit einem anderen `id`. Um ein Profil zu entfernen, deaktivieren Sie zuerst die mögliche Wiederverbindung, entfernen Sie es, entfernen Sie dann seinen Eintrag und überprüfen Sie die Richtlinie erneut. Videos werden nicht gelöscht.

### Player · Git

Jeder Eintrag genehmigt **ein Triplett**: `path` absolut des vorhandenen Klons, `repo` HTTPS public ohne Identifikatoren, expliziter Port, Parameter oder Umleitung, `branch` Quelle. Fügen Sie ein Profil mit einem weiteren `id` für jede weitere Kombination hinzu. Die drei Selektoren filtern sich gegenseitig. Der Browser sendet nur den Identifikator.

- Der in sich geschlossene, vollständige und dedizierte Klon gehört zu `nostalgiabox` und ist von der Gruppe oder anderen nicht beschreibbar. Bereiten Sie ihn sowie seine editierbare venv, **Unter diesem Konto**, niemals als root vor. Halten Sie Konfigurations- und Arbeitsdaten aus dem Klon heraus. Verwenden Sie keinen gebundenen Worktree, Submodule, benutzerdefinierte Konfiguration Git, Filter oder Authentifizierungsmechanismus. Nr. Git Nr. wird unterstützt.
- "Version überprüfen" erfordert einen lokalen Zweig und einen sauberen Baum (einschließlich nicht verfolgter Dateien). Der Fernverweis wird getrennt vom Klon gelesen. Falls erforderlich, schreibt `fetch` Objekte und `FETCH_HEAD`, aber nicht die Spielerdateien. Die Vorschau zeigt die beiden Commit-Kennungen, den lokalen Zweig und die Anzahl der Commits. Unterschiedliche Historie oder zurück: Ablehnung.
- "Apply" überprüft das Repository, Branch und Revisionen erneut und führt dann `merge --ff-only --no-overwrite-ignore` **im aktuellen lokalen Branch** zum in der Vorschau angezeigten Commit aus. Der Quellzweig kann einen anderen Namen tragen. Keine Zweigänderungen, Reset, Stash, Push, Skript der Gabel, Installation Python oder bevorzugter Git-Aufruf. Git wird mit der aktuellen UID/GID des Players gestartet, ohne zusätzliche Gruppen, Hooks, Aufforderungen oder globale Konfiguration. Ändern Sie den Klon nicht parallel.
- Nach dem Erfolg starten Sie lokal `nostalgiabox.service` neu, um den neuen Code zu laden. Wenn sich Abhängigkeiten geändert haben, aktualisieren Sie den venv unter dem Konto des Spielers. Weder `nbxweb.service` noch Maintenance werden durch die Aktion Git aktualisiert oder neu gestartet.

### System · APT

Die explizite Aktivierung von `"apt": true` nur auf einer Maschine, auf der Systempaketquellen, -schlüssel, -haken und -skripte lokal verwaltet und genehmigt werden. "Indizes aktualisieren und simulieren" führt tatsächlich `apt-get update` aus, dann simuliert sie `upgrade --no-remove`. Die Schnittstelle zeigt die Gesamtsumme und die Gesamtsumme der simulierten Versionsänderungen an. Keine Teilbestätigung: über 512 Pakete hinaus oder eine Liste mit mehr als 98 304 Zeichen, verwenden Sie die lokale Konsole. Eine dpkg-Konfiguration, die außerhalb der vorgeschlagenen Pakete wartet, blockiert auch den Vorgang.

Der Dienst vergleicht eine neue vollständige Simulation mit der Vorschau vor `apt-get --assume-yes --no-remove … upgrade`. Kein Paketname, Repository, Option oder Befehl vom Browser zur Verfügung gestellt; Nr. `dist-upgrade`, `autoremove` noch Maschinenneustart. Systempakete können ihre eigenen Root-Scripts und Neustartdienste ausführen. Starten Sie nicht parallel einen anderen Paketmanager: Simulation und Installation stellen keine einzelne Transaktion dar. Im Falle eines Herunterfahrens, Ausfalls oder Überschreitens der Installationsverzögerung (1 h), überprüfen Sie lokal APT und dpkg vor einer Wiederherstellung. Stoppen Sie den Dienst nicht während der Installation.

### Support und Sharing

`media_root` muss ein Unterordner von `/srv`, `/mnt` oder `/media` sein, der sich vom Klon unterscheidet. Jedes Ziel ist strikt `<media_root>/<id>`: Ordner, der auf Anfrage erstellt wurde, leer, rootgeschützt, ohne Links. Die Reittiere sind **Read-Only** ( `ro,nosuid,nodev,noexec` ). Der Dienst konsultiert `/proc/self/mountinfo`, lehnt die besetzten, überlagerten oder nicht konformen Punkte ab und überprüft das Ergebnis nach jeder Aktion. Keine Änderung von `fstab`, erzwungene Demontage oder Verzögerung. Buchen Sie diese Ziele für den Dienst; vermeiden Sie einen zweiten Auto-Mounter. Fügen Sie den angezeigten Pfad in die Medienbibliothek des Spielers ein und starten Sie dann gegebenenfalls die Analyse neu.

- **SMB**: `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Erstellen Sie auf Box `/etc/nbx-maint/credentials/salon`, Wurzel `0600`, mit Linien `username=…`, `password=…` und möglicherweise `domain=…`, nach dem Format von `mount.cifs`. Verwenden Sie ein NAS-Konto, das auf die Wiedergabe beschränkt ist. Kein Alias, kein geheimer Pfad, kein Inhalt, der an das Panel weitergegeben wird. Legen Sie keine Bezeichner in die Terminal-URL, das Repository oder den Verlauf ein.
- **NFS**: `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 auf TCP, ohne Identifizierung durch das Panel. Beschränken Sie die Exportseite NAS und passen Sie die Leserechte des Kontos `nostalgiabox` an.
- **USB**: `type: "usb"`, `uuid` Dateisystem wie in `/dev/disk/by-uuid` dargestellt, `fs` unter `ext4`, `exfat`, `vfat`, `ntfs3` (falls vom Kernel unterstützt). Verwendung eines vertrauenswürdigen Datenträgers: Eine UUID ist kein Nachweis der physischen Identität. Der Dienst überprüft das Blockgerät, seine USB-Abstammung in sysfs und vorhandenen Halterungen. Behalten Sie für ext4 die notwendigen Unix-Rechte, eigenes Volumen erforderlich ( `noload`).
- Das Fehlen des Feldes USB `reconnect` verbietet die automatische Einstellung. Seine Anwesenheit (`false` oder `true` ) ermöglicht es dem Administrator, die Einstellung zu ändern und seinen Anfangswert anzugeben. Die anhaltende Präferenz pro Paar `id:uuid` in `/var/lib/nbx-maint/reconnect.json` ist Priorität. Die Überprüfung findet am Anfang und alle 15 Sekunden statt, auch ohne offene Schnittstelle, es sei denn, die Operation ist konkurrierend. Der Dienst versucht, eine alte Halterung USB **zuvor identifiziert** s. normalerweise zu entfernen. Er hat seine Unterstützung verloren, dann hat er bei seiner Rückkehr die genehmigte Lautstärke erhöht. Wenn die Halterung besetzt ist, stoppen Sie das Lesen. Wenn die Identität nach einer Trennung oder einem Neustart unsicher ist, überprüfen Sie lokal. Deaktivieren Sie die Wiederverbindung vor einer manuellen Demontage. Eine Demontage formatiert oder deaktiviert die Halterung nicht.

Der vom Agenten erstellte leere Einhängepunkt bleibt nach dem Demontage ( `0755`, root) für den Spieler lesbar. Die Rechte eines bereits vorhandenen Ordners werden nicht geändert. Überprüfen Sie separat, ob **Aufgesetztes Volumen** die Wiedergabe und das Durchlaufen von Ordnern bis `nostalgiabox` ermöglicht. Vermeiden Sie Systemverzeichnisse und Links zu Außenseiten des Volumes.

### Source Assistant (optional, deaktiviert ohne lokale Autorisierung)

Aktivieren Sie den Assistenten nicht nur für die Kataloganzeige. Ein vorhandenes mount bleibt vom unprofilierten player erkannt. Der Assistent ersetzt die klassischen Profile, er überschneidet sich nicht mit ihnen. Jede Änderung dieser Berechtigungen erfolgt lokal mit Systemrechten außerhalb des Panels.

1. Speichern Sie die Richtlinien und Einstellungen. Stellen Sie sicher, dass der Dienst ein Spielerkonto verwendet, das von dem des Panels getrennt ist, dass `/run/nbx-maint` vom Spieler sichtbar ist und dass der Agent den Socket `/run/nbx-control/remote.sock` anbringen kann. Bereiten Sie `/srv/nostalgiabox/sources` (root, 0755, nicht verknüpft) aus dem Hauptstamm und einem beliebigen Klon vor. Erstellen Sie nichts in der Hauptfreigabe.
2. Halten Sie in `/etc/nbx-maint/policy.json` `media_root` gleich der Hauptwurzel `mounts: []` und fügen Sie `sources` hinzu, Liste der nur genehmigten Unterstützungen (maximal 16). Gleiches Format SMB, NFS oder USB wie oben, ohne `reconnect`. Um eine Systemeingabe zu beobachten, kann nur ein Element die Form `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}` annehmen; seine Quelle muss genau der vorhandenen Eingabe entsprechen. Duplizieren Sie die Montage nicht. Eine Schreib-Host-Halterung bleibt vor Montage- und Demontageaktionen geschützt; die Annahme erfordert eine Bestätigung und schreibt `fstab` nicht um.
3. Ist das Hauptverzeichnis der Medien ein Einhängepunkt, setzen Sie im Player-Dienst `NBX_STORAGE=1` und `NBX_REQUIRE_MOUNT=1`. Prüfen Sie, ob das Verzeichnis schreibgeschützt ist und weitere Einbindungen sichtbar und schreibgeschützt sind. Laden Sie die Units nach der Änderung neu. Starten Sie Agent und Player nur neu, wenn weder Wiedergabe noch Aufträge laufen. Behalten Sie den Standby-Zustand bei. Prüfen Sie vor dem Hinzufügen einer Quelle die Prozessumgebung, die für den Player sichtbaren Einbindungen und den Katalogzugriff.
4. In **Speicher** wird im Bereitschaftszustand und ohne Analyse die Wiedergabe vor dem Hinzufügen einer Quelle getestet. Beim schreibgeschützten Einhängen eines zugelassenen USB-Laufwerks wird der Lesezugriff geprüft und die Quelle im manuellen Modus gespeichert. Die in `fstab` eingetragene und in `sources` zugelassene Hauptfreigabe kann ohne Übernahme ein- und ausgehängt werden. `fstab` und die aktive Einbindung benötigen `ro,nosuid,nodev,noexec`. Bei Bedarfseinbindung betrifft der Vorgang auch die Unit `.automount`. Die Erkennung allein erlaubt keine Steuerung. Präferenzen sind in `/var/lib/nbx-maint/sources.json`; der Spieler erhält nur die genehmigten Identifikatoren über `/run/nbx-maint/sources.json`. Eine zusätzliche Unterstützung wird unter `/srv/nostalgiabox/sources/<id>` montiert. Demonstrieren Sie sauber und entfernen Sie die Präferenz, bevor Sie die Berechtigung löschen. Erzwingen Sie niemals eine Demontage verweigert.

## Integrationsvertrag

`web/maintenance.js` wird vor dem Hauptskript in dem durch CSP geschützten HTML verkettet. Nach Administrator-Authentifizierung einmal `const cleanup = window.initMaintenance({api, notice})` mit `#updatesContent` und `#storageContent` anrufen. Beim Abschalten, Aufruf `cleanup()`: Nachverfolgung stoppen, beide Felder löschen, Unwissenheit über verspätete Antworten. Eine bereits gestartete Aktion geht weiter. `api('maintenance', corps)` gibt das JSON-Objekt zurück oder wirft einen Fehler mit `message` auf; `notice(texte, erreur)` erhält das Ergebnis der Folgearbeit.

Die HTTPS Bridge reserviert `POST /api/maintenance` an Administratoren und verwendet eine Unix-Verbindung pro Anfrage unter `/run/nbx-maint/control.sock`. Lokale Kontrolle des Paares bis `SO_PEERCRED` (UID `nbxweb` oder root). Nur eine UTF-8-Zeile, die von LF vervollständigt wird, einschließlich einer Anforderung von 4.096 Bytes maximaler LF: `["maintenance",{...}]`. Antwort: `[code,{...}]` gefolgt von LF. Die Bridge gibt den Code und das Objekt zurück, nicht den Umschlag. Wenn der Dienst fehlt, antworten Sie `503` mit einer Taste `error`. Kein Durchgang durch den Sockel des Spielers.

| Exakte Stelle (kein anderes Feld akzeptiert) | Wirkung |
| --- | --- |
| `{"action":"status"}` | `200`: `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Überprüfen Sie das genehmigte Triplett. |
| `{"action":"apt_preview"}` | Aktualisieren Sie Indizes und simulieren Sie. |
| `{"action":"apply","token":"…","confirm":true}` | Bestätigen Sie genau die letzte gültige Vorschau. |
| `{"action":"mount","id":"films","confirm":true}` | Erstellen Sie ein Profil. |
| `{"action":"unmount","id":"films","confirm":true}` | Zeigen Sie ein Profil. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | USB Reconnection aktivieren oder deaktivieren; `enabled` ist ein Boolean. |

- Abgesehen von `status`, asynchrone Akzeptanz `202` mit `{job}`. **Verwechseln Sie Akzeptanz nicht mit Erfolg.** Fragen Sie `status` bis `busy:false` und überprüfen Sie `job.id`. Nur eine Arbeit auf einmal, einschließlich Reconnection. Letzteres kann `busy` wahr machen, ohne das letzte `job`-Handbuch zu ersetzen. Nur eine Geschichte im Speicher, die zwischen Administratoren geteilt wird.
- `job` ist zunächst `null`, ansonsten `{id, action, profile, state}`. `profile`: ID oder `null` für APT. `action`: angeforderte Aktion, außer `apply` gelöst in `git_apply` oder `apt_apply`. `state`: `running`, `failed` mit `error` Text oder `done` mit `result`. Übersicht Git: `{local_branch,current,target,count}`; APT: `{count,packages}`. Weitere Erfolge: `{message}` und `current` für Git. Wenn `count > 0`, `job.token` und `job.expires_in` (Sekunden) für maximal 600 s vorhanden sind. Einmalbenutzung, Ungültigerklärung von der nächsten akzeptierten Handarbeit. Das Token ersetzt nicht die Authentifizierung.
- `git` enthält Profile `{id,path,repo,branch}`, `apt` a boolean. `mounts`: `{id,type,target,mounted,conflict,issue}` plus `source` für NAS oder `{uuid,fs,available,stale,reconnect}` für USB. `issue` ist `null` oder eine Nachricht; `reconnect:null` bedeutet unautorisiert.
- Sofortige Ablehnung: `400` Formular, `403` Option/Profil verboten, `409` gleichzeitige Arbeit oder ungültige Vorschau, `503` Nichtverfügbarkeit, immer `{error: "…"}`. Nach einer Pause lesen Sie den Status erneut; **Wiedergabe einer Mutation nicht automatisch**.

## Überprüfung und Rücknahme

Aus den Quellen, ohne Privilegien:

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

Die Tests verwenden temporäre Verzeichnisse, ein Paar Sockets und simulierte Befehle für bevorzugte Operationen. Git local ist optional und wird in root ignoriert; Node ist optional für den JS-Interaktionstest. Kein Zugriff NAS, APT oder tatsächliche Bearbeitung. Auf einem Rezeptfeld überprüfen Sie separat die Rechte, Lautstärkesichtbarkeit durch den Spieler, Rückzug / Rückgabe USB, sowohl Vorschau als auch Ausschluss während einer Arbeit. Diagnose: `journalctl -u nbx-maint.service`, APT /dpkg Logs und Host-Mount-Status.

Um die Komponente zu entfernen: Warten Sie auf das Ende des Betriebs, deaktivieren Sie die Wiederverbindung, entfernen Sie die Profile und dann `systemctl disable --now nbx-maint.service`. Behalten oder entfernen Sie die Einheit, den installierten Code, die Richtlinien, Präferenzen und Geheimnisse separat unter der Kontrolle des Bedieners. Entfernen Sie niemals rekursiv den Media Root.
