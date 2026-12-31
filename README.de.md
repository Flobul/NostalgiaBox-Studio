# NostalgiaBox · Studio

[Français](README.md) · [English](README.en.md) · **Deutsch** · [Italiano](README.it.md) · [Español](README.es.md) · [Português](README.pt.md) · [Nederlands](README.nl.md)

> Maschinelle Übersetzung. Prüfen Sie vor der Ausführung von Verwaltungsbefehlen das französische Original. Die Abbildungen zeigen die französische Oberfläche.
>
> **Verwenden Sie das Installationsprogramm nur auf einem frisch eingerichteten System. Starten Sie es niemals zur Aktualisierung einer bestehenden Installation.**

Verwandeln Sie Ihre Videos auf einem **Raspberry Pi, Mini-PC, PC oder einer virtuellen Linux-Maschine** in Fernsehsender. Steuern Sie die Wiedergabe mit der Fernbedienung oder über die lokale Weboberfläche. Die TV-Optionen sind anfangs deaktiviert. Für die lokale Wiedergabe benötigen Sie weder Mikrofon noch Cloud-Konto.

**[Studio installieren](docs/INSTALLATION.de.md)** · **[Illustrierte Anleitung](docs/GUIDE.de.md)** · [Migration und Sicherung](docs/MIGRATION.de.md) · [Speicher und Updates](docs/MAINTENANCE.de.md) · [Google Home und Jeedom](docs/INTEGRATIONS.de.md)

![Eine illustrierte Anleitung zu sechs Demonstrationskanälen](docs/images/mosaique.png)

- Studio ist offline in sieben Sprachen verfügbar: Französisch, Englisch, Deutsch, Spanisch, Italienisch, Niederländisch und Portugiesisch. Jeder Browser speichert seine eigene Sprachauswahl.
- Verwenden Sie für die Erstinstallation `scripts/install-studio.sh` aus diesem Paket, nicht das ursprüngliche Installationsskript. Das Beispiel startet mit Sender 2 und dem Ordner `Videos`.
- Ist Studio bereits installiert? Lesen Sie zuerst die Migrationsanleitung. Git-Updates setzen eine saubere Arbeitskopie voraus. Der Kopiermodus funktioniert ohne Remote-Repository.
- Standardmäßig ist die HTTPS-Oberfläche nur auf dem Gerät selbst erreichbar. Zum Einbinden von USB-, SMB- und NFS-Laufwerken sowie für Git- und APT-Updates benötigen Sie den optionalen Agenten und freigegebene Profile auf dem Gerät. Bildschirmfotos sind auch ohne Agenten möglich.
- Prüfen Sie das Paket mit den [lokalen Tests](docs/INSTALLATION.de.md). Die Bildschirmfotos zeigen Beispieldaten, kein Produktivsystem.
