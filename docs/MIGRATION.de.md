# Sender und Fernbedienung beim Umzug behalten

[Français](MIGRATION.md) · [English](MIGRATION.en.md) · **Deutsch** · [Italiano](MIGRATION.it.md) · [Español](MIGRATION.es.md) · [Português](MIGRATION.pt.md) · [Nederlands](MIGRATION.nl.md)

> Maschinelle Übersetzung. Prüfen Sie vor der Ausführung von Verwaltungsbefehlen das französische Original. Die Abbildungen zeigen die französische Oberfläche.

[Installation](INSTALLATION.de.md) · [Illustrierte Anleitung](GUIDE.de.md) · [Instandhaltung](MAINTENANCE.de.md)

**Starten Sie die neue Installation nicht auf einem bestehenden Laufwerk.** Es verweigert die bereits vorhandenen Pfade und Konten. Mode `--stage` stellt nichts bereit. Im Zweifelsfall ist es die einfachste Methode, eine andere SD-Karte, eine Testdiskette oder eine VM vorzubereiten und das alte System neu zu starten.

## Übertragung zwischen zwei Lesern Studio

1. Auf dem originalen **Verwaltung**-Laufwerk speichern Sie Ihre Änderungen. Klicken Sie in **System → Sicherungen → Übertragbare Einstellungen** auf **Einstellungen exportieren**. Halten Sie die JSON-Datei privat: Sie enthält die Namen Ihrer Sender und Ordner.
2. Stellen Sie auf dem neuen Player die gleichen Ordner, Episoden und Jingles unter dem neuen Root zur Verfügung und beenden Sie dann die Analyse. Konfigurieren Sie den dedizierten Empfänger, wenn Sie benutzerdefinierte Schlüssel übertragen. Der Audio-Ausgang bleibt der des Ziels.
3. Den Player in Bereitschaft stellen. **Importieren und Vorschau anzeigen** (max. 3,5 Mio.) Kontrollkanäle, Auswahlen, Zeitpläne, Logos, Senderegeln, Audio-/Videoeinstellungen, TV-Optionen und Tasten auswählen. Studio. Innerhalb von zwei Minuten bestätigen. Die Vorschau ändert nichts.
4. Überprüfen Sie das Ergebnis. Um den letzten Transfer zu stornieren, gehen Sie zurück in den Schlaf und verwenden Sie **Einstellungen vor dem letzten Import ansehen** und bestätigen Sie. Diese Rückkehr unterscheidet sich von der Restaurierung der letzten lokalen Ausgabe.

Diese Datei klont die Maschine nicht. Die Videos, Jingles, Katalogaufzeichnungen, Positionen und Historie, Systemeinstellungen und YAML, interne Programmierung von FLIRC, zugehörige Schlüssel und Zugriffe bleiben getrennt. Externe Dienste verwenden eine lokale Konfiguration. Um auch private Daten zu erhalten, planen Sie das unten beschriebene separate Backup.

## 1. Bestandsaufnahme vor dem Stopp

- Notieren Sie Wiedergabemodus, Sender, Folge, Lautstärke, Standby-Status, Videoprofil und Audiogerät. Notieren Sie auch die tatsächlichen Medienpfade, Einhängepunkte, Versionen und gegebenenfalls den Git-Branch. Unterscheiden Sie lokale Dateien von Netzwerkfreigaben und automatische von manuellen Einbindungen.
- Von Linux, konsultieren Sie `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` und `lsblk -f` lokal. Ein abwesender Dienst ist bei einigen Versionen normal. Veröffentlichen Sie keine Ausgaben oder Umgebungsdateien.
- Prüfen Sie, ob keine Updates oder Unterstützungsschreiben im Gange sind. Ein Stopp unterbricht die Wiedergabe. Entscheiden Sie sich für ein Abschaltfenster und wie Sie den Fernseher überprüfen, wenn die neue Installation fehlschlägt.

## 2. Privatschutz

Für eine konsistente Sicherung, lassen Sie die Arbeit abgeschlossen sein, verhindern Sie Fernbefehle während des Eingriffs und schalten Sie das Laufwerk ordnungsgemäß ab, während des Kopierens seines Status. Eine saubere Abschaltung zeichnet die Wiederaufnahme auf. Trennen Sie kein aktives Volume. Respektieren Sie die Namen und Standorte Ihrer Installation, nicht nur die des Beispiels.

| Element | Einbehalten |
| --- | --- |
| Ehemaliger Spieler | `config.yaml`, möglich `state_file`, `key_overrides`, Schriften, Visuals, benutzerdefinierte Clips, Skripte und lokale Einheiten, Referenz Git und unverbindliche Arbeit. |
| Konfiguration Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, ggf. `voice.env`, Zertifikate und zwei Zugangsschlüssel, Geheimnisse gehen nicht in Git oder in ein öffentliches Archiv. |
| Daten Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, ggf. `playback.json`, `remote.json`, `features.json` und Datei `backups`, wobei der temporäre Marker `standby.once` keine permanente Konfiguration ist. |
| Verbreitung und Überwachung | Bewahren Sie in `/var/lib/nostalgiabox/` die Dateien auf: `station.json` (Optionen), `airing.json` (Marken), `durations.json` (Cache), `viewing.json` (Privatgeschichte und verbrauchte Zeit) und Ordner `logos/`. Kopieren Sie sie getrennt von den Zeichenfolgeneinstellungen. Veröffentlichen Sie diese personenbezogenen Daten nicht. |
| Instandhaltung | `/etc/nbx-maint/` enthält Richtlinien und Identifikatoren, `/var/lib/nbx-maint/reconnect.json`, Add-ons zu systemd und Montageregeln, die Ihnen gehören. |
| Medien | Separates Backup von Originalvideos, `tile.jpg`, `tile.png` und `_breaks`. Gehen Sie nicht versehentlich durch die NAS oder Volumes. |

Beispiel **an einer Anlage Studio**: Von einer Root-Shell für eine neue Datei an einem bereits privaten und geschützten Sicherungsort. Die Liste an die aktuellen Pfade anpassen. Die folgenden Befehle speichern keine Videos oder Wartung.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Halten Sie eine verschlüsselte Kopie aus dem Player heraus und überprüfen Sie, ob die Dateien in einem privaten Ordner erneut gelesen werden können. Stellen Sie niemals ein Archiv über `/` ohne Prüfung wieder her. Die automatischen Snapshots der YAML (bis zu fünf modifizierte Kopien, Kontrollen etwa jede Minute) ersetzen dieses Backup nicht.

## 3. Verteilung auf das neue Ziel

1. Installieren Sie Studio auf dem leeren Ziel. Lassen Sie die Stimme und die Wartung außer Betrieb. Testen Sie zuerst mit einem nicht sensiblen lokalen Video, dem lokalen Loop-Panel und neuen Tasten.
2. Reproduzieren Sie die **Relativpfade** Ordner unter dem Media Root. Im Falle von Root-Änderung, tune `NBX_MEDIA_ROOT`, `media_root`, die `path` der YAML und die Wartungsrichtlinie. Verwenden Sie keinen symbolischen Link, um aus der Wurzel herauszukommen. Ein Ordner oder eine Dateiumbenennung ändert die Episode-ID.
3. Nehmen Sie nur die nützlichen YAML-Einstellungen: Zahlen, Namen, Pfade, Reihenfolge, Filter, Peripheriegeräte, Tasten. Behalten Sie einen expliziten Kanal, um auch mit einer fehlenden Festplatte zu starten. Lassen Sie `power_off_command: []`, es sei denn, Sie haben diesen alten Befehl speziell überprüft. Verwenden Sie keine Konten, UID oder Treiber einer anderen blinden Maschine.
4. Für eine **Studio nach Studio**-Migration das Ziellaufwerk anhalten, bevor Statusdateien wiederhergestellt werden. die erforderlichen JSONs unter `/var/lib/nostalgiabox` mit Besitzer `nostalgiabox`, Rechte `0600`, Ordner `0700` zurückgeben. `.venv` oder die Binär-Sockets, Caches oder Erweiterungen einer anderen Architektur nicht kopieren. Gültige Webeinstellungen haben Vorrang vor den Startwerten der YAML.
5. Für eine alte Konfiguration ohne Studio, heben Sie die Sender und Tasten in der YAML und erstellen Sie dann die spezifischen Optionen in **Programmplanung → Sender** und **Player → Fernbedienung**. Beim Lesen alter einfacher Einstellungen wird versucht, bestehende Zahlen zu entsprechen; Fremdformate, renommierte Titel und Positionen einer anderen Bibliothek sind nicht garantiert. Datei `remote.json` ist nicht das FLIRC Mikroprogramm.
6. Überprüfen Sie die Spielerkontorechte, starten Sie das Ziel neu und steuern Sie **System → Informationen**. Überprüfen Sie auch den Standby-Zustand: Stoppen und schalten Sie den Spieler wieder ein, was nicht garantiert, dass das Laufwerk ausgeschaltet bleibt. Wählen Sie **Automatisch** aus, wenn der alte Ausgang nicht mehr vorhanden ist.
7. Reaktivieren Sie jeweils einen Speicher, dann die Optionen. Deaktivieren Sie einen ehemaligen konkurrierenden Automounter, bevor Sie dem Agenten das gleiche Volume zuweisen. Übertragen Sie die Integrationsschlüssel selektiv und aktualisieren Sie die Zertifikatsseite Jeedom. Nur ein Gerät sollte die gleiche TV Sinric Pro ID verwenden.

## 4. Prüfung und Rückkehr zur vorherigen Version

Kontrollieren Sie eine Wiederholung auf zwei Sendern nach dem Neustart, den Druck einer echten Taste, das Durchsuchen in einem unbenutzten Ordner, einen engen Zeitplan, eine Verweigerung der Aufnahme im Bereitschaftszustand und der Wiedergabe eines NAS-Videos. Testen Sie auf der Rezeptplatte die Wiederverbindung nach sicherer Demontage und Wiederverbindung. Verursachen Sie keine plötzliche Trennung während der Wiedergabe. Vergleichen Sie Auflösungen, Ton und Last des Prozessors auf dem Ziel.

**Abbrechen Edit**: in **System → Sicherungen** die vorherige Version wiederherstellen. Dies gibt keine alte Software, TV-Optionen, Fernbedienung oder Tasten zurück.

**Migration abbrechen**: Stoppen Sie die neue Instanz nach der Arbeit, deaktivieren Sie ihre USB-Wiederverbindung und entfernen Sie ihre Unterstützung. Ersetzen Sie die ursprüngliche Karte, Festplatte oder den ursprünglichen Instant, steuern Sie die Halterungen und reaktivieren Sie nur eine Instanz. Im Falle einer Softwareversionsänderung stellen Sie auch die Daten aus demselben Backup wieder her. Verwenden Sie nicht `reset` Git erzwungenes oder rekursives Löschen des Medienordners. Ein Update APT sss wird mit dem Tools- oder System-Backup abgebrochen, nicht in Studio.
