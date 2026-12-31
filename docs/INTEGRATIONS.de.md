# Google Home und Jeedom

[Français](INTEGRATIONS.md) · [English](INTEGRATIONS.en.md) · **Deutsch** · [Italiano](INTEGRATIONS.it.md) · [Español](INTEGRATIONS.es.md) · [Português](INTEGRATIONS.pt.md) · [Nederlands](INTEGRATIONS.nl.md)

> Maschinelle Übersetzung. Prüfen Sie vor der Ausführung von Verwaltungsbefehlen das französische Original. Die Abbildungen zeigen die französische Oberfläche.

[Programmübersicht](GUIDE.de.md) · [Installation](INSTALLATION.de.md) · [Instandhaltung](MAINTENANCE.de.md)

Beide Integrationen sind unabhängig. Web-Panel, lokale Ordner und Fernbedienung funktionieren ohne sie. Ein Sprachauftrag oder Jeedom steuert den **Player**, nicht den Stromversorgungssektor des Bildschirms.

## Google Home über Sinric Pro

**Was aus dem Netzwerk kommt.** Die Option, die zunächst deaktiviert wurde, öffnet eine Verbindung zum Dienst Sinric Pro. Sie betritt keine Mikrofone oder lokale Spracherkennung. Kein Box-Port ist im Internet geöffnet. Das ausgewählte SDK ist `sinricpro` 6.0.0 (mindestens Python 3.10). [6]

1. Erstellen Sie in Sinric Pro ein **TV**-Gerät und geben Sie ihm einen separaten Namen, z. B. "Retro TV". Entfernen Sie seine ID und die beiden Anwendungsschlüssel. Veröffentlichen Sie diese Werte nicht.
2. Überprüfen Sie auf dem Studio ausgeführten Computer den Interpreter und installieren Sie dann die Spracherweiterung unter dem Konto des Spielers aus der vertrauenswürdigen Kopie. Tun Sie es bei einem geplanten Stopp, nicht mitten in einer Lesung.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. Erstellen oder Bearbeiten von `/etc/nostalgiabox/voice.env` mit einem lokalen Editor, Besitzer `root:root`, Rechte `0600`. Ersetzen Sie die drei Werte in der Datei, nicht in der Befehlszeile. Kopieren Sie keine Tasten im Browser, Logs oder Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Starten Sie `sudo systemctl restart nostalgiabox.service`, um die Umgebung erneut zu lesen. In **System → Integrationen** überprüfen Sie **Google Home über Sinric Pro** → **TV-Optionen übernehmen** → bestätigen Sie die externe Verbindung. **TV-Optionen neu laden** muss dann "verbunden" anzeigen.
5. Fügen Sie in Google Home ein Google Home-kompatibles Gerät eines Drittanbieters hinzu, suchen Sie nach **Sinric Pro**, passen Sie dasselbe Konto an und platzieren Sie den Fernseher dann im richtigen Raum. Die Titel der Anwendung variieren je nach Version.[4][11]
6. Beginnen Sie mit einem überprüfbaren Befehl: „Stelle die Lautstärke von Retro TV auf 20 Prozent.“ Prüfen Sie das Ergebnis unter **Umschalten**. Testen Sie anschließend Standby und Aufwecken. Welche Formulierungen und Senderbefehle funktionieren, hängt von Dienst und Sprache ab.

Die Brücke beinhaltet Step/Sight, absolute Level- und Lautstärkevariation, Taubheit, **Anzahl**-Kanal und relative Bewegung zwischen Kanälen. Eine Lautstärke- oder Kanal-Order weckt den Fernseher nicht auf. Die empfangenen Aktionen werden in der Player-Schleife gefiltert und verarbeitet. Es wird kein Wartungsbefehl angezeigt. Ein lokaler Erfolg des SDK zeugt nicht von der Zuordnung Ihres Accounts.

| Angabe | Überprüfung |
| --- | --- |
| Zu übermittelnde Schlüssel | Genaue Namen, korrekte Geräte-ID, Dateirechte; Laufwerk nach Änderung neu starten. |
| Modul zum Installieren | Überprüfen Sie Python und importieren Sie `/opt/nostalgiabox/.venv`, nicht Python des Terminals. |
| Verbindung im Gange oder unmöglich | Überprüfen Sie die Verbindung, die Zeit, die Zertifikate und den Servicestatus. Richtige Ursache, deaktivieren und dann die Option reaktivieren. |
| Verbunden, aber keine Aktion | Überprüfen Sie das Haus, das Zimmer, das zugehörige Konto und die Kanalnummer. Versuchen Sie es zuerst mit der App. |

**Deaktivieren**: Option deaktivieren und anwenden. Für eine dauerhafte Auszahlung, den Dienst bei Google entkoppeln, die dedizierten Schlüssel von Sinric Pro entfernen und die Werte vor dem Neustart aus der lokalen Datei entfernen. Das Konto des Spielers hat Zugriff auf die Sprachtasten im Speicher: n-erlaube nur einer verifizierten Gabel, diesen Code auszuführen.

## Jeedom: Lokale Fernbedienung

Der [PHP-Client](../integrations/jeedom/NostalgiaBox.php) verwendet PHP 7.4 oder höher mit cURL und JSON. Es sendet HTTPS lokale Abfragen: `GET /api/state` liest den Zustand, `POST /api/command` wirkt auf die Wiedergabe. Keine Notwendigkeit, Google Home noch einen Internet-Port zu öffnen.

### Auf dem Mini-PC, der die Videos liest

1. `NBX_ALLOW` ist die Liste der vom Dienst `nbxweb` autorisierten **Quellen** Adressen. Dies ist weder ein Schlüssel noch ein Feld, das in Jeedom erstellt werden soll. Wenn die Jeedom Adresse bereits abgedeckt ist, ändern Sie nichts. Andernfalls behalten Sie bestehende Einträge und fügen Sie nur noch deren IPv4 gefolgt von `/32` (z. B. `,192.0.2.21/32`) in der aktiven Konfiguration des Dienstes hinzu. Je nach Installation: `/etc/nostalgiabox/studio.env` oder ein `nbxweb.service`-Zusatz als `90-lan-access.conf`. Nach einer Gerätemodifikation laden Sie systemd neu; Neustart `nbxweb` nur bei Bedarf.
2. Der **Pilotschlüssel** gehört dem Spieler. Dies ist weder API Jeedom noch der Verwaltungsschlüssel Studio noch ein Assoziationscode. Um die tatsächlich verwendeten Pfade zu identifizieren, ohne die Geheimnisse anzuzeigen:

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

Zeile `LoadCredential=automation:` zeigt die zu kopierende Datei an. Beispiel: `/etc/nbxweb/jeedom.token` auf einer bestehenden Anlage, `/etc/nostalgiabox/automation` auf einer Standardinstallation. Erstelle keine zweite. Zeile `cert:` zeigt das Zertifikat **öffentlich** an.

### Auf dem Server Jeedom

1. In **Studio → System → Integrationen → Lokale API** wählen Sie **Jeedom-Kit herunterladen** mit Administratorzugriff. Der ZIP enthält `NostalgiaBox.php` und `NostalgiaBox.crt`, ohne Geheimnis. Außerhalb der Benutzeroberfläche befindet sich der Client auch in `integrations/jeedom/` **im Archiv Studio**. Kopieren Sie niemals den HTTPS privaten Schlüssel.
2. Erstellen Sie `/etc/jeedom/nostalgiabox/` auf dem Jeedom-Server, aus dem Web-Root heraus. Entpacken Sie beide Dateien. Vergleichen Sie den öffentlichen Druck auf beiden Computern mit `openssl x509 -in FICHIER -noout -fingerprint -sha256` durch Anpassen von `FICHIER`.
3. Übertragen Sie die Treiberdatei separat durch SSH, unter dem Namen `/etc/jeedom/nostalgiabox/automation`, ohne Erweiterung. Reservieren Sie ihre Lektüre dem Administrator und dem PHP Jeedom-Konto (z. B. Root-Eigentümer, dedizierte PHP-Gruppe, Ordner `0750`, Schlüssel `0640` ).
4. Versuchen Sie zuerst, alleine in einem **ohne PHP-Tag**-Szenario-Codeblock zu lesen. Ersetzen Sie die Adresse durch die IPv4 des Mini-PC, der von seinem Zertifikat abgedeckt ist. Der unten stehende Code ändert den Kanal oder das Volumen nicht.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` sieht insbesondere `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` und `revision` vor. Mögliche Zustände sind `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` wählt eine bestehende Sender von 0 bis 999 aus. `command('volume', 25)` stellt den Level des Spielers von 0 bis 100 ein und entfernt den Stummschaltungsmodus.
- `up`, `down`, `last`, `info`, `mute` und `standby` nehmen keinen Wert an. **`mute` und `standby` sind Rocker**: Lesen Sie den Status, bevor Sie sie senden. Im Standby wird nur das Kommando `standby` akzeptiert.
- Im Falle eines TLS-Fehlers überprüfen Sie die Adresse, das Datum und die Kopie des Zertifikats. Deaktivieren Sie Ihre Überprüfung nicht. Nach einer Verzögerung lesen Sie den Status vor jeder neuen Bestellung erneut. Notieren Sie nicht den Schlüssel oder den vollständigen Statusinhalt in den Protokollen.

Der `php integrations/jeedom/test.php`-Check testet die lokale Validierung, ohne den Fernseher zu kontaktieren. Beginnen Sie für das eigentliche Rezept mit `state()` seit Jeedom vor dem ersten Kanalwechsel. Eine Zertifikatsverlängerung muss auch ihre Kopie in Jeedom ersetzen.

## Quellen

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
