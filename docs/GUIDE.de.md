# NostalgiaBox Studio · Benutzerhandbuch

[Français](GUIDE.md) · [English](GUIDE.en.md) · **Deutsch** · [Italiano](GUIDE.it.md) · [Español](GUIDE.es.md) · [Português](GUIDE.pt.md) · [Nederlands](GUIDE.nl.md)

> Maschinelle Übersetzung. Prüfen Sie vor der Ausführung von Verwaltungsbefehlen das französische Original. Die Abbildungen zeigen die französische Oberfläche.

Mit Studio kann ein Kanal einen ganzen Ordner, eine Auswahl von Episoden oder eine Mischung aus mehreren Sammlungen abspielen. Sie können eine Show mit der Fernbedienung auswählen, die Woche von Ihrem Telefon aus vorbereiten und das Bild steuern, ohne vor dem Fernseher zu sein.

[Studio installieren](INSTALLATION.de.md) · [Migration und Sicherung](MIGRATION.de.md) · [Konfigurieren von Storage und Updates](MAINTENANCE.de.md) · [Sprachsteuerung und externe Steuerung](INTEGRATIONS.de.md)

Die Bilder in diesem Handbuch wurden mit dem HTTPS-Panel und der TV-Menü-Rendering-Engine auf Demonstrationsmedien erzeugt. IR-Empfangs- und Speichermedien werden simuliert. Kanaltitel und Musterprofile werden Ihrer Installation nicht aufgezwungen.

## 01 · Der erste Sender

**Beginn**, nach der Installation, ein Video in `/srv/nostalgiabox/media/Videos/`. Der Name `Videos` beginnt mit einem Großbuchstaben und nimmt keinen Akzent an. Die erste Sender ist **2**. Es funktioniert auch ohne NAS oder IR-Empfänger.

1. Öffnen Sie die HTTPS-Adresse des Spielers. Standardmäßig: `https://127.0.0.1:8443/` auf dem in der Installation beschriebenen Automaten oder Tunnel. Verwenden Sie vom Telefon aus die autorisierte IP-Box und überprüfen Sie das Zertifikat.
2. Im **Sprache der Benutzeroberfläche**-Banner wählen Sie **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** oder **Português** (Portugal). Beim ersten Mal verwendet Studio die Browsersprache einschließlich der regionalen Varianten oder Englisch, wenn sie nicht angeboten wird. Ihre Auswahl wird in diesem Browser gespeichert, wenn lokale Speicherung erlaubt ist. Übersetzungen sind in Studio integriert, einschließlich Wartungsfunktionen. Diese Auswahl ändert nicht die Menüs auf dem Fernseher, Audiospuren oder Untertiteln. Geben Sie die Taste **admin** in **Zugriffsschlüssel** ein, dann wählen Sie **Anmelden**. Der Schlüssel bleibt in dieser Registerkarte: eine vollständige Aktualisierung der Seite oder eine Trennung der Seite.
3. Wählen Sie in **Mediathek → Durchsuchen** **Ordner aktualisieren** und warten Sie bis zum Ende der Suche. Überprüfen Sie die Datei in **Programmplanung → Sender → Alle Videos**, dann wählen Sie **Entwurf speichern**. Wenn sich Ihr Medium an anderer Stelle befindet, ersetzen Sie den Ordner dieser ersten Sender, anstatt eine leere Sender beizubehalten.
4. In **Live** wählen Sie Kanal 2. Überprüfen Sie den Ton, dann **Bild erfassen**. Ein erstes JPEG bestätigt, dass der Player das Video dekodiert, nicht dass Kabel HDMI oder Lautsprecher funktionieren.

**Live** öffnet sich ab dem Moment der Verbindung. Mit Administrationszugriff wählen Sie eine Kategorie im Banner aus: **Live**, **Programmplanung**, **Mediathek**, **Player** oder **System**. Die erste Seite der Kategorie öffnet sich und die anderen Seiten erscheinen direkt darunter. Die Schlüsselsteuerung gibt nur Zugriff auf die Fernbedienung.

**Um ein Setting zu finden**, geben Sie zum Beispiel `luminosite` in die Suchleiste rechts neben den Kategorien ein. Es ermöglicht Ihnen, eine Seite oder Einstellung aus einer beliebigen Überschrift zu finden. Wählen Sie das Ergebnis aus, um direkt auf den Cursor zuzugreifen; Geben Sie das erste Ergebnis ein und Escape schließt die Liste. In **Mediathek → Katalog** wird eine separate Suche nach Videos durchgeführt, auch nach Videos, die keinem Sender zugeordnet sind.

| Rubrik | Seiten |
| --- | --- |
| Live | Umschalten |
| Programmplanung | Kanäle, Zeitpläne, TV-Netz, Rundfunk |
| Mediathek | Katalog, Geschichte, Analyse, Lagerung |
| Player | Lesen, Ton und Untertitel, Bild, TV-Display, Fernbedienung, Uhr |
| System | Zugriff, Integrationen, Updates, Informationen, Backup |

**Wo soll ich aufzeichnen?** Kanäle, Zeitpläne und Einstellungen teilen sich einen Entwurf. Die Liste der geänderten Seiten bleibt während des Browsens sichtbar. **Entwurf speichern** wendet das Set an, **Entwurf neu laden** lässt Änderungen auf all diesen Seiten nach der Bestätigung auf. TV-Optionen haben ihre eigenen Tasten, Tasten werden einzeln gespeichert und Zapping-Befehle sind sofort. Es wird kein Wartungsvorgang gestartet, wenn der Entwurf aufgezeichnet wird.

Die Sprachauswahl bleibt vor der Anmeldung und auf allen Registerkarten in der Kopfzeile sichtbar. Um den Zugangsschlüssel zu wechseln, melden Sie sich ab.

### Sprache der TV-Menüs

Die TV-Menüs haben eine eigene Spracheinstellung. Führen Sie auf dem Player `sudo systemctl edit nostalgiabox.service` aus und fügen Sie im bearbeitbaren Bereich folgende Zeilen ein:

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Ersetzen Sie `de` durch den gewünschten Code: `fr`, `en`, `de`, `es`, `it`, `nl` oder `pt`. Französisch wird standardmäßig verwendet. Speichern Sie dann nach der Wiedergabe die Ausführung `sudo systemctl restart nostalgiabox.service`. Dieser Befehl unterbricht die Wiedergabe. Ihre Stringnamen und Dateien werden nicht übersetzt.

**Mobil**, öffnen Sie den Selektor links von der Suche, um die Kategorie zu ändern. Beenden Sie mit **Abmelden** auf einem gemeinsamen Gerät.

![TV-Optionen auf einem Telefonbildschirm](images/mobile.png)

### Verknüpfung eines Browsers ohne Eingabe eines Schlüssels

**Keine Fernbedienung.** Lassen Sie den Fernseher eingeschaltet und wählen Sie den Eingang des Players. Der Player kann im Wiedergabe- oder Standby-Modus sein. Schließen Sie die TV-Menüs. Wählen Sie auf der HTTPS-Anmeldeseite **Verwaltung** (alle Einstellungen) oder **Fernbedienung** (nur Steuerung), dann **Code auf dem Fernseher anzeigen**. Die sechs Ziffern sind nur auf dem Fernseher für **5 Sekunden** zu sehen. Geben Sie auf demselben Gerät den Code und einen Browsernamen ein und klicken Sie auf **Koppeln**. Sie haben **2 Minuten** und höchstens fünf Versuche. Jede neue Anfrage ersetzt den letzten Code. Pro Minute werden maximal drei Codes angezeigt. Geben Sie den Code nie weiter. Wenn Sie ihn nicht angefordert haben, geben Sie nichts ein.

**Alternative ohne OK-Taste**: Lassen Sie den Fernseher eingeschaltet und stellen Sie den **Player** in Bereitschaft. Halten Sie den **Stumm** drei Sekunden lang gedrückt, dann loslassen. Wählen Sie die Rolle mit **P+ / P−** und starten Sie erneut die lange Unterstützung, um den Code anzuzeigen. Wenn Sie den **Info** als Taste ausgewählt haben, verwenden Sie diese Taste anstelle von Muet. Wenn der Tastenschalter deaktiviert ist, verwenden Sie OK.

Bei der Wiedergabe schließen Sie die TV-Menüs und warten, bis der Kanal betreten wird. Auf der physischen Fernbedienung drücken Sie **OK**. Wählen Sie **Fernbedienung** oder **Verwaltung** mit den Pfeilen oder **P+ / P−**. Auf der gleichen Fernbedienung bestätigen Sie mit **OK** oder halten Sie die angezeigte Taste drei Sekunden lang und lassen Sie dann los. Ein kurzes Drücken auf letztere hebt die Auswahl auf. In Studio, in HTTPS, geben Sie dem Browser einen Namen (z. B. "Tablet des Wohnzimmers") und geben Sie den sechsstelligen Code ein, der auf dem Fernseher angezeigt wird. Dieser Name wird nur verwendet, um einen Zugang zu erkennen und zu widerrufen, nicht angemeldet zu werden. Wählen Sie **Koppeln**. Der Code kann nur einmal für zwei Minuten verwendet werden. Nur die physische Fernbedienung öffnet das Widerrufsmenü auf dem Fernseher.

Der Browser behält seinen Zugriff für bis zu 90 Tage. Auf einem freigegebenen Gerät die Sitzung nach der Nutzung schließen. Um einen Zugriff zu entfernen, öffnen Sie **System → Zugriff → Gekoppelte Browser**. Im Falle eines Zugriffsverlusts können Sie alle Browser aus demselben physischen Menü widerrufen und dann einen neuen zuordnen. Bestehende Schlüssel und Verwaltung SSH sind unabhängig von dieser Zuordnung.

## 02 · Sender wechseln und Bildschirmfotos erstellen

Klicken Sie auf einen Kanal oder verwenden Sie **P − / P +**. Die **Zurück**-Taste dazwischen erinnert den letzten Kanal. **TV-Info** zeigt die Informationen auf dem Fernseher an, im Gegensatz zu der Registerkarte **System → Informationen**, die sie im Browser anzeigt. Stellen Sie die Lautstärke mit dem Cursor ein oder verwenden Sie **Stumm**. **Standby** und der Alarm bezieht sich auf den Player, nicht auf den gesamten Computer.

**TV-Navigation** steuert die Menüs, die auf dem Fernseher angezeigt werden. Zuerst aktivieren sie ihre Optionen. Die Pfeile verschieben die Auswahl, **OK** gültig, **Zurück** in diesem Pad schließt das Menü oder kehrt zum vorherigen Level zurück.

**TV-Bild** ist an zwei Stellen verfügbar: **Live** und **System → Aktualisierungen**. Klicken Sie auf **Bild erfassen**, dann **JPEG herunterladen**. Die Legende gibt die Zeit und den Modus an: das Player-Fenster, wenn die Ausgabe es zulässt, wenn nicht nur Video, ohne Menüs. Das Foto wird in 1.280 × 720 Pixeln gespeichert. Es wird in der Browsersitzung gespeichert, nicht auf dem Player archiviert. Die heruntergeladene Datei bleibt auf Ihrem Gerät.

Es ist keine Live-Übertragung oder eine Kopie des Linux-Schreibtischs. Im Standby oder ohne Programm wird die Erfassung abgelehnt. Warten Sie etwa eine Sekunde zwischen zwei Anfragen. Der Pilotschlüssel erlaubt keine Erfassung.

![Zapper, Navigationspad und Bild aus mpv](images/zapper.png)

## 03 · Mehrere Ordner auswählen

**Beispiel: Fügen Sie eine Sammlung hinzu, die noch keinem Sender zugewiesen ist.** Kopieren Sie die Videos in `Archives/Voyages` unter dem Stamm der Medienbibliothek oder montieren Sie die Unterstützung von **Mediathek → Speicher**. Beenden Sie den Entwurf und wählen Sie dann **Mediathek → Durchsuchen → Ordner aktualisieren**. Sobald die Suche abgeschlossen ist, öffnen Sie **Programmplanung → Sender**.

1. Wählen Sie die Sender in **Sender bearbeiten**, oder erstellen Sie eine mit **+ Sender**. Die Zahl muss zwischen 0 und 999 eindeutig sein. Der Name ist auf 36 Zeichen begrenzt.
2. Unter **Senderordner** öffnen Sie **› Archives** und dann **› Reisen**. Der Pfad, die Unterordner, die Anzahl der Videos und bis zu acht Spuren werden angezeigt. **↑ Eine Ebene höher** kehrt zum Elternteil zurück.
3. **Ersetzen** verwendet den geöffneten Ordner als einzige Quelle. Um andere zu behalten, gehen Sie auf eine Ebene und klicken Sie auf **+ Hinzufügen** neben `Voyages`. Das Kreuz eines Ordners entfernt diese Quelle, ohne Dateien zu löschen.
4. Überprüfen Sie die relevanten Episoden und Zeitpläne, bevor Sie eine Auszahlung bestätigen. **Entwurf speichern** wendet das neue Raster an. Ein neues Lesen der Konfiguration bestätigt die Aufzeichnung.

Bis **16 Ordner pro Sender** und **32 Kanäle**. Der gleiche Pfad, der unter zwei verschachtelten Auswahlen vorhanden ist, wird nur einmal im Kanal gezählt. Der Browser läuft durch den deklarierten Media Root, nicht die Telefondiskette oder das gesamte System Linux. Symbolische Links, versteckte Elemente und `_breaks` sind keine Kanalquellen. Es erscheinen nur Ordner, die der Spieler durchsuchen kann: ein privates Verzeichnis von NAS oder der Systemordner `lost+found` einer Festplatte sollte nicht verhindern, dass der Rest der Medienbibliothek gesehen wird.

**Was ist, wenn die Platte woanders ist?** Deklarieren Sie für ein Volume oder ein NAS ein neues [Lagerung](MAINTENANCE.de.md)-Profil und fügen Sie es dann ein. Um die gesamte lokale Medienbibliothek zu verschieben, folgen Sie "Andere Medienwurzel" in [Installation](INSTALLATION.de.md). Die Ordnerauswahl bewegt oder kopiert die Dateien nicht.

![Zwei Quellen im Horizons-Kanal: Horizons-Ordner und Archives/Travel-Unterordner](images/programmes.png)

## 04 · Episoden, Listen und gemischte Kanäle

**Irgendwelche Episoden oder feste Liste?** Solange die Auswahl leer ist, verwendet der Kanal alle berechtigten Videos seiner Ordner. Der erste Klick auf **Hinzufügen** in der Episodenliste geht durch die manuelle Auswahl. Es unterscheidet sich von **+ Hinzufügen** im Ordner Explorer.

- Suchen Sie einen Titel, fügen Sie ihn hinzu und verwenden Sie dann **↑** und **↓**, um ihn zu verschieben. Wählen Sie **Der Reihe nach**, um dieser Liste zu folgen. **Zufallswiedergabe** mischt Episoden. Manuelle Auswahl akzeptiert bis zu 1.000 Episoden pro Sender.
- **Entfernen** entfernt den Titel aus der Liste, niemals die Datei. Entfernen Sie den letzten Titel oder wählen Sie **Alle Ordner verwenden** kehrt zur automatischen Auswahl zurück. **Sender entfernen** entfernt auch seine Zeitpläne nach der Bestätigung, ohne die Videos zu löschen.
- Öffnen Sie **Ausschlussfilter**, um Jahreszeiten ( `1, 3` ) oder Muster ( `*bonus* ; *bande-annonce*` ) zu ignorieren. Halten Sie mindestens ein Video pro Kanal nutzbar. Überprüfen Sie, ob Formate und Rekursionen in **Mediathek → Durchsuchen** einen ausgewählten Titel nicht ausschließen.
- Um **Abspielen** zu starten, beenden Sie die Bearbeitung, wecken Sie den Spieler, falls erforderlich, und wählen Sie eine Episode aus dem gespeicherten Raster. Bestätigen Sie: Der Titel wird von Anfang an im TV neu gestartet.

**Erstellen Sie eine Mischung in zwei Minuten**

1. In **Programmplanung → Sender** überprüfen Sie **Mischsender erstellen**, dann **TV-Optionen übernehmen**. Sammeln Sie die gewünschten Ordner auf der Quellzeichenfolge.
2. Geben Sie in **Mischsender** das Präfix, z. B. `Mix`, und dann die Anzahl der neuen Kanäle ein. Wählen Sie **Entwurf erstellen**. Der Wizard verteilt die Videos der Ordner, nicht nur die manuelle Auswahl des Quellstrings.
3. Überprüfen Sie die vorgeschlagenen Sender, Zahlen und Titel, dann **Entwurf speichern**. Der Wizard überschreibt die ursprüngliche Sender nicht. Ein nicht aufgezeichneter Entwurf kann mit **Entwurf neu laden** aufgegeben werden.

Der Generator akzeptiert 1 bis 16 neue Kanäle im Rahmen der verfügbaren Plätze, mindestens ein Video pro Kanal und insgesamt 4.000 Titel pro Generation. Die erzeugten Listen sind festgelegt. Ein neues Video wird nicht ohne neue Auswahl eingegeben. Der Wizard entfernt die erstellten Kanäle nicht.

### Intelligente Mediathek · 1.6.0

Im **Katalog** auf **Aktivieren und analysieren** klicken. Die lokale Analyse läuft bei weiterer Indexierung und nach Neustarts. Deaktivieren beendet das Lesen, ohne Ergebnisse zu löschen. Originale bleiben unverändert. SHA-256 vergleicht den gesamten Inhalt gleich großer Dateien. Die erste Analyse außerhalb der Stoßzeiten starten. Warnungen von `ffprobe` ersetzen keine vollständige Dekodierung. Fehlende Folgen werden bis zur letzten bekannten Nummer ermittelt, nicht bis zum Staffelende.

In den Details Spuren ansehen und Tags, Sammlungen, Poster, Banner oder Hintergrund hinzufügen (JPEG bis je 64 KiB). Die Bilder nutzen denselben lokalen Cache. Kombinierte Filter lassen sich unter einem Namen speichern. Bei erkannten Vorspannkapiteln und aktiver Wiedergabesteuerung bietet die Webfernbedienung **Vorspann überspringen** an. Manuelle Zeiten in Sekunden haben Vorrang. Kein automatischer Sprung.

Unter **Sender → Dynamischer Sender** etwa Animation und die Jahre 1990 bis 1999 kombinieren. Vorschau vor Ausschlüssen öffnen, Regel anwenden und Entwurf speichern. Eine Regel ersetzt die feste Auswahl. Die automatische Suche nach neuen Videos aktivieren. Als Datum gilt die erste Indexierung ab 1.6.0. Die Sprache nutzt den analysierten Spurcode, Ungesehen den Verlauf.

## 05 · Wochenplan erstellen

**Beispiel: die erste Episode am Samstag und Sonntag um 10:30 Uhr.** In **Programmplanung → Sendeplan** klicke auf **+ Zeitfenster**, setze **Startzeit** auf `10:30`, wähle **Wochenende**, Sender und Titel in **Sendung**. Beende mit **Entwurf speichern**. Du kannst auch jeden Tag nachschauen oder **Mo–Fr** oder **Täglich** anwenden.

**Sender folgen** übernimmt den Wiedergabemodus des Senders. Eine bestimmte Folge beginnt von vorn. Der Zeitplan nutzt die Ortszeit des Geräts und weckt es nicht auf. Ohne Endzeit ist nur der Start festgelegt. Mit Endzeit, auch nach Mitternacht, können Sie pünktlich abbrechen oder das Video zu Ende laufen lassen. Ein Trailer desselben Senders mit bekannter Dauer kann vorab laufen. Passende lokale Einspieler können Lücken von bis zu fünf Minuten füllen.

Bis zu 96 Einträge sind möglich. Ziehen Sie eine Sendung auf eine Stunde oder wählen Sie sie per Tastatur oder Touch aus, um die Minute einzustellen. Das Verschieben eines wiederkehrenden Tages gilt jede Woche. Ein konkretes Datum ersetzt überlappende Wiederholungen, sofern diese nicht gesperrt sind. Zwei Einzeltermine oder zwei Wiederholungen dürfen sich auch senderübergreifend nicht überschneiden. Vor dem Ändern oder Löschen erst entsperren und speichern.

Kopieren Sie im Entwurf einen Tag oder eine Woche oder planen Sie eine automatische Woche, einen Themenabend, einen Marathon, Feiertage oder saisonale Folgen. Prüfen Sie Titel und Daten in der Vorschau, fügen Sie sie zum Entwurf hinzu und speichern Sie ihn. Beim Marathon gilt die Senderreihenfolge, beim Themenabend die Auswahlreihenfolge.

![Ein Wochenendtermin in der typischen Woche](images/horaires.png)

### Sehen Sie sich das Raster an und finden Sie eine Episode

Unter **Programmplanung → TV-Sendeplan** wählen Sie einen der nächsten 14 Tage und blättern in Dreistundenschritten. **Jetzt** zeigt die aktuelle Zeit. Wählen Sie für einen Sender 7 oder 14 Tage und **Als XMLTV exportieren**. Die Datei beginnt jetzt, nicht am angezeigten Tag. Bei unvollständiger Vorschau versuchen Sie es mit 7 Tagen.

Wählen Sie ein Programm aus, um seinen Datensatz unter dem Raster mit dem verfügbaren Bild und der Zusammenfassung anzuzeigen. Die Slots, die für einen Button zu kurz sind, befinden sich im Menü **Programmplanung** unter dem Namen der Sender. Der Name des Kanals und **Sender ansehen** erlauben es, sofort zu zappen, ohne einen Termin zu vereinbaren.

**≈** bedeutet Schätzung. Bei **◆** ist die bekannte Pausendauer eingerechnet. Pausen, Senderwechsel und neue Messungen können die Zeiten verschieben. Bei aktivem Verlauf können Sie bereits ausgestrahlte, noch verfügbare Titel von vorn ansehen. **Zurück zum Live-TV** berücksichtigt die verstrichene Zeit. Beim Löschen des Verlaufs wird auch diese Liste geleert, nicht die Videos.

![Demonstration TV Grid in Chrome mit lokalen Testvideos](images/epg.png)

Die Suche nach dem Banner akzeptiert mehrere Wörter ohne Akzente, z. B. `depart planetes`. Es gruppiert Seiten und Einstellungen, Kanäle nach Nummer oder Name, aktuelle Programme und Videos. Ein Videoergebnis öffnet seine Datei; ein Sender-Ergebnis ermöglicht es Ihnen, zu zappen.

### Konfiguration der Diffusion

Mit Admin-Zugriff **Programmplanung → Sendeeinstellungen** öffnen. Wählen Sie die Zeichenfolgenummer für Rotation, Ausschnitte und Logo. Die Wiedergabe-, Historie- und Bildschirmzeitbefehle betreffen den gesamten Spieler. Verwenden Sie **Sendeeinstellungen speichern**. Diese Einstellungen sind nicht Teil des Zeichenfolgeentwurfs. Senden und Löschen des Logos sind sofort.

**Chronologische Reihenfolge** schließt jede Serie ab, bevor es zur nächsten übergeht. Beispiel: Ein S01E02 → Ein S01E10 → Ein S02E01 → B S01E01. Bei Filmen verwendet das Ranking die Namen von Ordnern und Dateien (2 vor 10), nicht das Veröffentlichungsdatum TMDB. Dieser Modus ignoriert die Priorität von Ungesehenem, ohne den Verlauf zu löschen. Es setzt die Wiedergabe nicht auf Null zurück.

**Bestehende Reihenfolge** behält das bisherige Verhalten bei. **Bei jedem Durchlauf neu mischen** ändert den Mix bei jedem Zyklus. **Ausgewogene Rotation** wechselt die Serie ab, **In Blöcken** kanalisiert mehrere Episoden derselben Serie, **Serienübergreifende Chronologie** interlaces die Serie durch Verfolgen der Staffel- und Episodennummern. **Wiederholungen vermeiden** Raum wiederholt sich innerhalb der Grenze der verfügbaren Dateien. Außer in strikter Reihenfolge oder chronologisch, mit aktiver Geschichte, gibt **Ungesehene Folgen bevorzugen** den Episoden Priorität, die noch entdeckt werden müssen.

Der Rahmen unter **Rotation** zeigt bis zu acht Titel der Sender mit ihrer Nummer in der ursprünglichen Liste. Dies ist nicht die Position des Direkten: siehe **TV-Sendeplan** für Zeitpläne. Die Einstellung **Senderdesign** zeigt den Namen oder PNG der Sender mit der ausgewählten Position und Opazität. In **Wiedergabe und Fortschritt** versuchen Sie Sprünge, Audio-Offset und Fortsetzung eines Beispiels bei 12 min. 30. Previews ändern die Wiedergabe nicht. Hochladen und Löschen des PNG sind sofort.

![Übersichten über Rotation, Dressing und Recovery in Chrome](images/policies.png)

Die folgenden Optionen sind zu Beginn deaktiviert. Aktivieren Sie nur diejenigen, die Sie interessieren:

- **Eigene Unterbrechungen**: Legen Sie die Clips in `_breaks` oder deren Unterordner ab, aktualisieren Sie dann die Bibliothek. Wählen Sie den Ordner, Häufigkeit in Episoden, Jingles, maximale Anzahl von Clips und Dauer. Das Minimum ist ein Ziel entsprechend den verfügbaren Clips und deren bekannter Dauer; das Maximum unterbricht das Clipping. Ohne Anpassung bleibt die allgemeine Einstellung gültig, es sei denn, Sie überprüfen **Allgemeine Zwischenspiele auf diesem Sender ignorieren**.
- **Logo oder Namen anzeigen**: Wählen Sie die Ecke und die Deckkraft. Ohne PNG-Logo (maximal 640 × 360, ca. 67 KB) dient der Name des Kanals als Verband.
- **Wiedergabesteuerung**: Seit **Live**, pausieren, fortsetzen, bewegen oder zurücktreten von der ausgewählten Anzahl von Sekunden, wiederholen oder ändern Sie die Episode. Die Audioverschiebung wird in Millisekunden gespeichert. Passen Sie die Tasten Ihrer Wahl in **Player → Fernbedienung** an; die vorhandenen Assoziationen ändern sich nicht automatisch. Beim Streaming verbindet sich die Rückkehr zu einem Kanal mit der direkten.
- **Lokaler Wiedergabeverlauf und Fortsetzen**: Finde die Episoden, die im **Live → Weiterschauen** begonnen wurden. **Mediathek → Verlauf** stellt den Fortschritt, Daten und Statistiken nach Serie und Sender dar. Markieren Sie eine gesehene oder nicht gesehene Episode oder löschen Sie die Geschichte. Das Deaktivieren des Trackings löscht keine bereits aufgezeichneten Daten.
- **Wiedergabezeit begrenzen**: Legen Sie die Minuten und die zulässigen Wochen- und Wochenendbereiche separat zur lokalen Zeit des Spielers fest. Beispiel: `08:00-11:00,16:30-20:00`. Setzen Sie den Reset und die Warnung ein. Pausen, Sprünge und Zwischenspiele verbrauchen das Budget nicht. Nach Ablauf der Laufzeit befindet sich der Spieler in Bereitschaft, möglicherweise am Ende der begonnenen Episode. Die verbleibende Zeit ist in **Live** sichtbar. Die 15- oder 60-Minuten-Ausnahmen sind vorübergehend und stornierbar in **Sendeeinstellungen**.

**Senderdesign.** Wählen Sie Vintage 70, VHS 80, TV 90, Satellit 2000, Modern oder Benutzerdefiniert. Die Vorschau ändert die Wiedergabe nicht. Stellen Sie Schrift und Farbe ein oder wählen Sie saisonale Farben. Aktivieren Sie das Logo, um das PNG oder den Sendernamen pulsieren zu lassen. Beim Umschalten und mit Info erscheint das Programmband. Bei bekannter Dauer wird die nächste Sendung in den letzten 30 Sekunden angekündigt.

Der Startclip aus `_breaks` läuft beim Einschalten des Senders höchstens 15 Sekunden. Wischen und Sendersuche sind optische Effekte. Ohne Programm können Sie ein Testbild oder den Sendeschluss mit bis zu 48 Zeichen anzeigen. Deaktivieren Sie das Design für die normale Ansicht.

Wählen Sie nach dem Scan ein Video oder eine Audiodatei (WAV, MP3, FLAC, M4A, OGG) aus `_breaks` als Startclip. Audiodateien werden nicht in automatischen Pausen abgespielt.

## 06 · Die 12 TV-Optionen aktivieren

Alle sind **Deaktiviert beim Start**. Überprüfen Sie eine Funktion, um ihre Wirkung auf das Ziel zu sehen. **Angezeigtes Beispiel** ermöglicht es Ihnen, die überprüften Optionen zu vergleichen oder zu **Nur Testbild** zurückzukehren. Die Programme sind fiktiv: Die Vorschau steuert nicht den Fernseher und verbindet den Sprachdienst nicht.

**TV-Optionen übernehmen** wird aktiviert, ohne alle ausstehenden Optionen neu zu starten, einschließlich der anderen Seiten, die in der Bestätigung angegeben sind. Sie werden durch Seitenwechsel aufbewahrt und bleiben unabhängig vom Entwurf. **TV-Optionen neu laden** erlaubt es, sie nach der Bestätigung aufzugeben. Dieser Button liest auch den Status der Stimme erneut.

| Option | Anpassungsseite | Nutzung |
| --- | --- | --- |
| Bebilderter TV-Guide | Player: TV-Ansicht | 4 oder 6 Sender pro Seite, mit oder ohne Beschreibung der ausgewählten Sendung. |
| Mosaik | Player: TV-Ansicht | 4 oder 6 lokale Vorschaubilder pro Seite mit Sendername oder Sendungstitel. Keine parallelen Videostreams. |
| Videotext | Player: TV-Ansicht | Klassische Farben oder Bernstein, normale oder große Schrift. ↑ ↓ wählen den Sender, ← → blättern durch die Beschreibungen der aktuellen und nächsten Sendung. |
| Läuft gerade | Player: TV-Ansicht | **Jetzt** oder `KEY_EPG`: Programm jedes Kanals. |
| Nächste Sendung beim Umschalten anzeigen | Player: TV-Ansicht | Automatisches Stirnband mit aktuellem und nächstem Titel. |
| Folgenauswahl am Fernseher | Player: TV-Ansicht | **Folgen** oder `KEY_F2`: Auswahl im spitzen Kanal. |
| Werbung und Jingles | Programme → Ketten | Ein lokaler Clip zwischen zwei Episoden. |
| Röhrenprofile per Fernzugriff | Player → Bild | **CRT** oder `KEY_F3`: vorübergehend das Rendering ändern. |
| Schlafmodus | Player → Standby | **Schlafenszeit** oder `KEY_F6`: Standby-Timer stellen oder deaktivieren. |
| Mischsender erstellen | Programme → Ketten | Generieren Sie Listen zum Überprüfen. |
| Neue Videos erkennen | Medienbibliothek → Analyse | Doppelte automatische Änderungskontrolle. |
| Sprachsteuerung aus der Ferne | System → Integrationen | Optionale Sprachsteuerung nach Kontokonfiguration. |

![TV-Display: Stirnband, Lautstärke und Einstellungen](images/options.png)

## 07 · Den bebilderten Programmführer anzeigen

Drücken Sie unter **Live** auf **Programmübersicht**, oder verwenden Sie die zugewiesene Taste auf der Fernbedienung. Das Menü erscheint auf dem Fernseher. Das Mosaik erscheint direkt, wenn die Abbildungen fertig sind. Wenn die erste Wiedergabe 350 ms überschreitet oder wenn die Ladung ausfällt, bleibt die Anleitung im Textmodus, bis sie geschlossen ist, um zu vermeiden, dass zwischen den beiden Präsentationen gewechselt wird. Schließen und wieder öffnen Sie die Anleitung, um das Mosaik zu vermeiden. Die Taste **Jetzt** öffnet eine andere Ansicht: die Liste der Programme nach Kanal. Die Pfeile durch das Mosaik laufen, **OK** öffnet den Kanal. Um seine Episoden ohne Zapper anzuzeigen, legen Sie auf seine Kachel und drücken Sie dann **Folgen**. Das Menü schließt sich nach etwa einer Minute ohne Interaktion.

Jede Ansicht lässt sich unabhängig einstellen und auch ausgeschaltet in der Vorschau testen. Nach dem Übernehmen zeigt **Guide** (`KEY_HOME`) nur die aktivierten Ansichten in der obigen Reihenfolge und schließt anschließend das Menü.

Das Mosaik passt die Größe der Miniaturansichten an die Anzahl der Sendern an: 2 × 2 für vier, 3 × 2 für sechs. Der Zähler zeigt die Seite an. Details unter der Auswahl und der Fortschrittsleiste verwenden die verfügbaren Informationen über den Player.

![Beispiel Studio berechnet mit TV-Rendering-Engine und Demo-Miniaturansichten](images/guide-preview.png)

![Mosaik-TV mit Illustrationen der sechs Demonstrationskanäle](images/mosaique.png)

**Setzen Sie seine eigenen Illustrationen.** Platz `tile.jpg` oder `tile.png` in der Nähe des Videos, in der Saison- oder Seriendatei. Der Spieler sucht zuerst in der Nähe der Episode, geht in die Bibliothek und versucht dann den Ordner des Kanals. Dadurch können Sie verschiedene Illustrationen auf einem gemischten Kanal haben. Ohne eine berechtigte Datei wird lokal ein nummeriertes Thumbnail erstellt.

```text
/srv/nostalgiabox/media/
├── Videos/
│   └── Premier.mp4
├── Horizons/
│   ├── tile.jpg
│   └── Saison 1/
│       ├── 01 - Le grand départ.mp4
│       └── 02 - Tous à bord.mp4
├── Archives/
│   └── Voyages/
│       └── Carnet de route.mp4
└── _breaks/
    └── Jingle.mp4
```

Zum Beispiel ein Landschaftsbild von 1.280 × 720 mit dem Motiv in der Mitte. Übergroße Bilder (mehr als 8 Mio., mehr als 8.388.608 Pixel oder eine Seite größer als 8.192 Pixel) und symbolische Links werden verworfen. Es ist kein Poster-Download erforderlich.

## 08 · Was läuft gerade?

**Jetzt** zeigt die Liste der Sender mit dem aktuellen Programm oder dem, das Sie finden würden, wenn Sie sie auswählen. Die aktive Zeile zeigt den Kanal an, den Sie betrachten. Mit den Pfeilen wählen Sie eine andere Zeile und dann **OK**, um zu zapen. Verwenden Sie **Zurück**, um zu schließen, ohne die Sender zu ändern.

![TV-Guide zu aktuellen Programmen](images/direct.png)

Der Leitfaden basiert auf Ihren Videos. Es handelt sich nicht um einen Funkkanalführer oder eine EPG-Datei, die vom Internet bereitgestellt wird. **Pro Sender fortsetzen** findet den gespeicherten Punkt. **Simulierter durchgehender Sendebetrieb** berechnet die Emission der Uhr; solange die Länge einer Datei nicht gemessen wurde, handelt es sich um eine Schätzung.

**Zapfen**, aktivieren **Nächste Sendung beim Umschalten anzeigen**, um die aktuellen und nächsten Titel zu lesen. Die Vorschau verbraucht keine Episode der Zufallsliste. Eine manuelle Änderung, ein Zeitplan oder ein neues Raster kann ändern, was tatsächlich freigegeben wird. Bänder unterscheiden sich von den Führungs- und Lautstärketasten.

**Schnelle Fehlersuche.** Wenn **Jetzt** nicht reagiert, überprüfen Sie, ob diese spezielle Option aktiviert ist, ob der Fernseher wach ist und ob der Übergang abgeschlossen ist. In einem VM-Profil `headless` wird das Video ohne Anzeigefläche dekodiert: Die Videoaufnahme allein ermöglicht es Ihnen nicht, den Guide zu sehen.

## 09 · Wählen Sie eine Episode im Fernsehen

1. Aktivieren Sie **Folgenauswahl am Fernseher**. Seit der normalen Wiedergabe zeigt **Folgen** die Titel der aktuellen Sender an. Von einer Anleitung aus verwendet die Schaltfläche die hervorgehobene Sender, auch wenn es sich nicht um die handelt, die Sie gerade sehen.
2. Gehen Sie nach oben oder unten, um einen Titel zu wählen. Verwenden Sie links oder rechts, um von einer Seite zur anderen zu wechseln, wenn die Liste lang ist. **OK** beginnt die gewählte Episode. **Zurück** kehrt zum Elternführer oder zum Spiel zurück.
3. Wenn der Spieler "Nicht verfügbare Episode" sagt, überprüfen Sie die Unterstützung und Ausschlüsse. In **Mediathek → Durchsuchen** aktualisieren Sie die Ordner und speichern Sie dann. Eine abwesende Episode wird nicht durch einen beliebigen Pfad ersetzt.

![Auswahl der Episoden im Fernsehen, mit aktivem Titel hervorgehoben](images/episodes.png)

**Werbung und Jingles.** Setzen Sie Ihre kurzen Clips in `_breaks` unter den Medienstamm. Nach dem Aktualisieren überprüfen Sie den Clipzähler in **Programmplanung → Sender**, aktivieren Sie **Werbung und Jingles** und legen Sie an. Am natürlichen Ende einer Episode wird der Intercal-Player ein Clip, dann startet er die geplante Episode. Die Clips gehen wiederum vorbei. Es gibt kein Einfügen bei jedem Zapping oder externer Werbesteuerung. Ein blockierter Schnitt ist auf fünf Minuten begrenzt.

**Schlafmodus.** Drücken Sie **Schlafenszeit**. Bei höchstens 25 Minuten Restlaufzeit wechselt der Player am Ende der Folge in den Standby-Modus. Andernfalls oder bei unbekannter Laufzeit beträgt die Wartezeit höchstens 15 Minuten. Endet die Wiedergabe vorher, kann der Standby-Modus früher beginnen. Erneutes Drücken hebt den Timer auf. Ein Senderwechsel lässt ihn aktiv. Linux wird nicht heruntergefahren.

## 10 · Tasten der IR-Fernbedienung zuweisen

Lernen bezieht sich auf Schlüsselcodes Linuxdsun **Dedicated Receiver**, die am Player konfiguriert sind, z. B. ein FLIRC. Der Empfänger wird nicht umprogrammiert und es werden keine rohen Infrarotsignale aufgezeichnet. Wenn zwei Tasten denselben Code ausgeben, weisen Sie ihnen zuerst zwei separate Codes im Empfänger zu.

**Erhaltener Code?** Testen Sie eine bekannte Taste, starten Sie dann den Hörer für die neue Taste neu. Wenn nur die Taste still bleibt, programmieren Sie sie in der FLIRC-Software auf einer freien Tastaturtaste, bevor Sie erneut starten. Um direkt mit den Standardeinstellungen in Ordnung zu kommen, wählen Sie **Eingabetaste** in FLIRC und drücken Sie dann diese Taste. Löschen Sie nicht die restlichen Assoziationen. Wenn keine Taste reagiert, überprüfen Sie, ob der Empfänger geöffnet ist. Eine empfangene Taste (`KEY_…` oder `BTN_…`) ohne Aktion erscheint vorläufig in der Liste; sie wird erst nach der Aufzeichnung gespeichert.

**Eine Taste reagiert nicht?** Testen Sie erst eine funktionierende Taste und dann die neue. Starten Sie die Erkennung für jede Taste neu. Wird nur die neue Taste nicht erkannt, wählen Sie in der Software des USB-Empfängers eine freie Tastaturtaste und drücken Sie dann die Taste an der Fernbedienung. Wählen Sie zum Bestätigen die Eingabetaste (`KEY_ENTER`). Nutzen Sie den manuellen Lernmodus, ohne den Empfänger zurückzusetzen, um vorhandene Zuordnungen zu erhalten. Schließen Sie den Empfänger erneut an, prüfen Sie, ob er geöffnet ist, und starten Sie die Erkennung erneut. Die Eingabe eines Codes in Studio programmiert den Empfänger nicht.

**OK/Validieren.** Klicken Sie in **Player → Fernbedienung** auf **Tastendruck erkennen**, drücken Sie eine kostenlose Taste, wählen Sie **OK / Bestätigen** und klicken Sie auf **Taste speichern**. Wählen Sie nicht den Watch Key.

**TV-Guide und Assoziation.** Aktivieren Sie **Illustrierte Anleitung** in **Player → TV-Anzeige**. Wählen Sie in **Player → Fernbedienung** **Stumm** (Standard), **Info** oder **Deaktiviert**, dann **Kurzbefehl speichern**. Während der Wiedergabe, aus Menüs, halten Sie die Taste für drei Sekunden und dann loslassen, um den Guide zu öffnen. Ein kurzes Drücken auf Muet schneidet oder stellt den Sound wieder her. Im Standby öffnet die gleiche lange Presse den Verein. Auf dem rollenauswahlbildschirm validiert es die auswahl. Wenn der Empfänger mehrere Klicks anstelle eines Haltens aussendet, weisen Sie **OK / Bestätigen** einen kostenlosen Button zu.

**Tastenbelegung** zeigt eine Zeile pro erkanntem Code an, auch ohne Anpassung. « 0 Studio · 0 YAML · 57 standardmäßig » bedeutet, dass 57 Tastaturcodes eine Standardaktion haben, nicht 57 Tasten erkannt wurden. Infrarot-Tasten → Tastaturcode-Zuordnungen verbleiben im programmierbaren Empfänger. **Codes nach Aktion anzeigen** erlaubt es, sie nach Funktion zu gruppieren. Der `keyboard_name_filter`-Filter wählt den Empfänger aus; er beschreibt seine physischen Tasten nicht. **Studio** erhält Priorität auf `input.key_overrides` ( **YAML**), dann auf Aktion **Standard**. Um eine Taste zu identifizieren, ohne sie zu ändern, verwenden Sie **Tastendruck erkennen** und klicken Sie nicht auf **Taste speichern**.

**Standby / Aufwecken** unterbricht die Wiedergabe oder setzt sie fort, ohne das Gerät auszuschalten. Suchen Sie nach Standby, um die Tasten zu sehen. Bei Lautstärkeregelung durch den Player, aktivem `power_off_on_min_volume` und leerem `power_off_command` schaltet ein erneuter Druck auf **Lautstärke −** bei Lautstärke null ohne Stummschaltung auch Studio in den Standby-Modus. Ein lokaler Ausschaltbefehl kann dies ändern. **Player beenden** fährt Linux nicht herunter.

**Gerät ausschalten (Option FLIRC).** Schließen Sie zuerst den Programmführer oder die Mosaikansicht. Wenn die Karte das Ausschalten anbietet, halten Sie eine Standby-Taste **3 Sekunden** lang gedrückt und lassen Sie sie bei der Meldung los. Warten Sie auf den Countdown am Fernseher. Zum Bestätigen **drücken Sie innerhalb von 10 Sekunden dieselbe Taste kurz**. Ohne Meldung am Fernseher nicht bestätigen. Eine andere Taste oder der Ablauf der Zeit bricht den Vorgang ab. Zum Testen einfach die Zeit ablaufen lassen. Weder die Websteuerung noch HDMI-CEC können bestätigen. Ein kurzer Druck schaltet normalerweise den Standby-Modus um. Nach dem Ausschalten müssen Sie das Gerät wieder starten können.

1. Öffnen Sie **Player → Fernbedienung**. Überprüfen Sie den Status des Empfängers. Klicken Sie auf **Tastendruck erkennen**. Drücken Sie dann die Taste einmal im **15 Sekunden**. Die erfasste Taste führt während des Lernens nicht ihre alte Aktion aus. **Erkennung beenden** stoppt die Anforderung.
2. Überprüfung **Linux-Code**. Verwenden Sie beispielsweise `KEY_F4` für einen kostenlosen Button. Wenn der Code bekannt ist, geben Sie ihn manuell ein. Wählen Sie **TV-Aktion** → **Illustrierte Anleitung** und klicken Sie auf **Taste speichern**. Aktivieren Sie auch die entsprechende Option.
3. Testen Sie den Button. In **Tastenbelegung** nimmt **Bearbeiten** die Zeile wieder auf; **Wiederherstellen** entfernt die Anpassung und macht die Grundfunktion. Aktion **Deaktivieren** neutralisiert den Schlüssel. Postings bleiben nach dem Neustart erhalten.

![Beispiel für die Anpassung von KEY_F4 als illustrierte Anleitung](images/telecommande.png)

Abgesehen von den Menüs ändern die Auf/Ab-Pfeile die Sender und links/rechts passen die Lautstärke an. In einem Menü verschieben sie die Auswahl. `KEY_OK` und `KEY_ENTER` validieren; `KEY_BACK` gibt die letzte Sender zurück oder ruft sie zurück. Vermeiden Sie `KEY_ESC` und `KEY_Q` Ausgabetasten für aktuelle Funktionen.

Wenn **Taste erfassen** nicht verfügbar ist, überprüfen Sie `keyboard_name_filter` oder `keyboard_devices`, die Kontorechte auf dem Empfänger und dem Modul `evdev`. Der empfangene Code läuft antriebsseitig nach 30 Sekunden ab; nur eine explizit aufgezeichnete Zuordnung wird dauerhaft.

**Exportieren** speichert nur benutzerdefinierte Zuweisungen von Studio in `nostalgiabox-ir.json`. Es ist weder eine Kopie des Empfängers noch ein Backup der YAML-Datei. Vor d-**Importieren** exportieren Sie Ihre aktuellen Einstellungen. Überprüfen Sie die vorgeschlagenen Änderungen: Bestätigen ersetzt Studio Zuweisungen; ein ausgelassener Schlüssel kehrt zu seiner YAML-Definition oder seinem Standard zurück.

## 11 · Bild und CRT-Profile einstellen

In **Player → Bild** wählen Sie **Ohne Röhreneffekt · Originalfarben**, **Sanfter Röhreneffekt**, **Arcade**, **VHS-Kassette**, **Schwarz-Weiß**, **35-mm-Film**, **Zeichentrick** oder **Tragbarer Fernseher**. Jedes Profil passt die Effekte und Farben an, ohne das Format oder die Übergänge zu berühren. Der Fokus ist indikativ: Der Fernseher wechselt erst nach **Entwurf speichern**. **Bild auf 4:3 zuschneiden** behält die Proportionen durch Hinzufügen von Bändern bei.

Die Krümmung und die Ecken ziehen die Röhre, die Weinbereitung verdunkelt die Ränder. Stellen Sie die Abtastlinien, RGB-Phosphoren, Halo, Unschärfe, Korn und Farbe getrennt ein. Dann stellen Sie Helligkeit, Kontrast, Sättigung, Gamma und Tönung ein. Beginnen Sie bei einem unwirksamen Gerät wirkungslos und montieren Sie allmählich. Deaktivieren der Röhre behält die Werte bei.

Oben auf **Player → TV-Anzeige** reagiert der Bildschirm auf ausgeschaltete Schriftarten, Textfarben und Lautstärkepunkte und Halo. Klicken Sie auf **Banner**, **Lautstärke und Meldung** oder **Umschalten**, um die Dauer zu testen; Nullsekunde hält die Augenbinde oder Lautstärke angezeigt. **Standbild** vereint Banner und Lautstärke. Die Anleitungen werden mit der TV-Engine und fiktiven Programmen generiert. Die Animation der Effekte und Texte bleiben Simulationen, nicht Fernsehaufnahmen.

**Retro-Fonts enthalten.** Wählen Sie in **Player → TV-Anzeige** eine Schriftart und vergleichen Sie Banner, Zahlen und Lautstärke in der Offline-Vorschau.

- **Arcade und Pixel**: Start 2P, Silkscreen, Jersey 10 und Tiny5.
- **Terminal und VHS**: VT323 und Share Tech Mono.
- **Gattungen**: Audiowide, Faster One und Rubik Mono One.
- **Manuskripte und Groovy**: Pacifico, Lobster und Modak.
- **Linien, Reliefs und Konturen**: Monoton, Bungee Inline, Bungee Shade und Bungee Outline.

Das Menü bietet nur Schriftarten an, die auf dem Player verfügbar sind. Private Schriftarten, die bereits erkannt wurden, bleiben verwendbar. Der Browser erhält Vorschauen im Bild, niemals Schriftdateien. Wenn eine ausgewählte private Schriftart verschwindet, kehrt das Laufwerk beim Booten zu VT323 zurück, ohne Ihre Sendern zu verlieren.

Die Retro-Schriften und ihre SIL OFL 1.1-Lizenzen erscheinen in `nostalgiabox/assets/fonts/`. Die Dateien stammen von [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), mit [Statische Version von Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) für das TV-Rendering.

Wählen Sie in **Player → TV-Anzeige** den Übergang **Kein Effekt**, **Bildrauschen** oder **Digitale Bildstörung**, seine Dauer und die Pflege des Bildes ohne Effekt. In **Bild**, **Seitenverhältnis und Übergänge ebenfalls zurücksetzen** gibt die Effekte, Farben, Framing und Übergänge zu ihrem Startwert im Entwurf. Überprüfen Sie beide Seiten vor dem Speichern.

**Röhrenprofile per Fernzugriff** scrollt zeitweise Soft Tube, VHS, Kein Filter dann Studio. Durch eine Änderung in Studio oder Deaktivierung der Option wird die Einstellung gespeichert. Diese Verknüpfung ersetzt nicht das permanente Profil oder die Audioausgabe.

![Bild: Fokus-, Voreinstellungs-, Rahmen- und Tubusfilter](images/image.png)

## 12 · Wiedergabe, Ton und Netzwerk einstellen

**Player → Lesen.** Wählen Sie die Startsender und im Wiederherstellungsmodus die mögliche Priorität für die zuletzt gespeicherte Sender. Die Modi sind **Pro Sender fortsetzen**, **Zeitversetzt starten** und **Simulierter durchgehender Sendebetrieb**. Die minimalen und maximalen Offsets gelten für neue Episoden aus der Wiederherstellung und kontinuierlichen Verbreitung. Lassen Sie in **Programmplanung → Sender** den Samen leer, um die Mischung bei jedem Start zu wechseln.

**Player → Sound und Untertitel.** Startlautstärke, keine Lautstärke, Ausgabe, bevorzugte Audiospur und Untertitel entsprechend verfügbarer Tracks. Testen Sie **Automatisch** nach dem Wechsel der Hardware. In **Player → Standby** erfordert die minimale Lautstärke-Uhr zusätzliche Null-Unterstützung auf der Fernbedienung. Ein alter lokal konfigurierter Systemabschaltungsbefehl kann Priorität behalten. Unter **Player → TV-Anzeige** wählen Sie Schriftart, Farben, Halo und Nachrichtendauer.

**Player → Lesen.** Der Cache wird in Sekunden und dessen Speichergrenze angepasst. Der nächste wird zur Wiederherstellung vorgeladen. Der Neustart nach dem Blockieren und das Backup-Intervall werden getrennt. In **Mediathek → Durchsuchen**, **Unterordner einbeziehen** und die Erweiterungen gelten für alle Sender. Prüfen Sie, ob keiner leer wird.

**System → Sicherungen → Portable Konfiguration.** Speichern Sie in der Verwaltung den Entwurf und die TV-Optionen und wählen Sie dann **Einstellungen exportieren**. Bereiten Sie auf dem neuen Player die Medien vor und gehen Sie in Bereitschaft. Überprüfen Sie mit **Importieren und Vorschau anzeigen** die Kanalnamen und -optionen, bevor Sie bestätigen. Mit **Einstellungen vor dem letzten Import ansehen** können Sie zu den Vorimporteinstellungen zurückkehren. Siehe [Anwendungsbereich der Übertragung](MIGRATION.de.md).

![Export und Import von Einstellungen Studio](images/backups.png)

**Vorherige Version wiederherstellen** löscht nur eine lokale Ausgabe der Kanäle, Zeitpläne und Einstellungen des Spielers. Dieser Vorgang kann das aktuelle Programm ändern. Es ändert nicht die Software, Videodateien, Schlüssel, TV-Optionen oder Schlüssel.

![Spieler: Booten, Cache und Speichern von Positionen](images/settings.png)

**System → Netzwerk**. Als Administrator Ethernet oder WLAN wählen, dann DHCP oder eine feste IPv4-Adresse. Für eine feste Adresse eine freie private IP und die Netzmaske sowie optional Gateway und DNS angeben. Die Metrik bestimmt die Routenpriorität.

- **Automatischer HTTPS-Zugriff**. Mit `NBX_BIND=auto` statt einer festen Adresse startet Studio auch ohne WLAN und folgt den privaten IPv4-Adressen aktiver Ethernet- und WLAN-Karten bei Adresswechseln. Behalten Sie die Einschränkungen von `NBX_ALLOW` bei. Reservieren Sie die Adressen und nehmen Sie sie ins Zertifikat auf. Es wird nicht automatisch erneuert.
- **Zusätzlicher HTTPS-Zugriff**. Bestätigen Sie über die Hauptadresse eine weitere aktive private IPv4-Adresse. Reservieren Sie diese im Router und prüfen Sie das Zertifikat für beide IPs. Die zugelassenen Clients bleiben unverändert. Die Hauptadresse ist beim Start weiterhin nötig. Ein Adresswechsel verschiebt den Zugriff nicht automatisch.
- **[IPv4](INSTALLATION.de.md)**. Nur außerhalb der Wiedergabe mit einem zweiten Zugang testen. Nach der Neuverbindung Adresse und Zertifikat prüfen und innerhalb von 120 Sekunden bestätigen. Sonst versucht der Dienst, die bisherigen Einstellungen wiederherzustellen. DHCP kann eine andere Adresse vergeben.

## 13 · Wiedergabe und neue Videos verfolgen

**System → Informationen** wird alle fünf Sekunden aktualisiert, wenn der Reiter sichtbar ist. **Aktualisieren** erfordert eine sofortige Lesung. Die Oberseite zeigt die Sendung und ihren Verlauf während der Wiedergabe an. Diese Konsultation weckt den Spieler nicht auf. Ein Bindestrich zeigt ein nicht verfügbares Maß an, keinen Nullwert.

**Bibliothek** summiert die Episoden der Kanäle: Ein Video, das von mehreren Kanälen geteilt wird, kann mehrere Male zählen. Vergleichen Sie die Definition, das Format, die Decodierung, den Puffer und verlorene Bilder. Auf einer Netzwerkquelle, die schlägt, vergleichen Sie die gleiche Datei lokal, bevor Sie den Cache erhöhen. Verfügbare Sensoren hängen von der Karte und dem System ab. **Externes Dateisystem** garantiert nicht, dass jeder NAS antwortet; siehe **Speicher** für Details.

![Lesedatensatz, Sender, Maschine, Verbindungen und Versionen](images/information.png)

**Mediathek → Durchsuchen → Erkennung neuer Videos.** Sobald diese Option aktiviert ist, vergleicht der Player zwei stabile Scans mit etwa einer Minute d'Interval, bevor er eine Änderung anwendet. Lassen Sie die Kopie fertig. Manuelle Listen bleiben fest und die Option erstellt keine Sender für jeden neuen Ordner. Eine fehlende Freigabe sollte eine aktuelle Sender nicht leeren. Wenn der Editor bereits geöffnet war, laden Sie sie nach dem Speichern Ihres Entwurfs neu.

Starten Sie für ein sofortiges Ergebnis **Mediathek → Durchsuchen → Ordner aktualisieren**, überprüfen Sie die Titel dann **Entwurf speichern**. Lassen Sie 15 Sekunden zwischen zwei Anfragen. Die erkannten Formate sind MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG und TS, abhängig vom Erweiterungsfilter und Decoder. Legen Sie die Dateien in einen Root-Unterordner. Der Katalog akzeptiert bis zu 30.000 Einträge unter First-Level-Dateien und 16 zusätzliche Ebenen. Reduzieren Sie darüber hinaus die Wurzel oder teilen Sie die Sammlungen, bevor Sie die Suche neu starten.

### Finde oder korrigiere einen Film

In **Mediathek → Katalog** nimmt jedes Video eine Zeile ein. Titel, Jahr und Episodennummer werden vom Namen abgeleitet, wenn möglich. Auszüge und Auflösungen bleiben zugänglich. Filtern nach Jahr, Genre oder Status der Datei. In **Details → Datei** können Sie den vollständigen Namen überprüfen, bevor Sie eine Korrektur vornehmen. Eine Korrektur ist lokal: Sie benannt das Video nicht um und ändert nicht den Zeitplan.

Eine Karte kann ein JPEG-Poster erhalten (bis zu 64 Kio). Das Leeren des Poster-Cache bewahrt die Dateien und Videodateien. Im Falle einer nicht verfügbaren Quelle wird der neueste bekannte Katalog zur Konsultation und nicht zum Lesen verwendet. Studio stellt TVDB oder IMDb nicht in Frage.

**Automatische Metadaten** → **Aktivieren**: Bestätigen Sie einfach einmal die Online-Suche. Es ist kein Konto erforderlich. Der Player verarbeitet bereits indizierte Videos und dann neue Dateien nach dem Scannen, sogar geschlossenen Browser. Um Additionen ohne Eingriff zu detektieren, aktivieren Sie auch **Neue Videos erkennen**. Das Gateway sendet den abgeleiteten Titel, das Jahr und die Episodennummer, wenn sie bekannt sind, niemals den vollständigen Pfad oder das Video. Ein abgeleiteter Titel kann vom Namen der Datei stammen. Deaktivieren Sie die Suche behält die Aufzeichnungen und erinnert sich nicht an eine bereits verschwundene Anforderung.

Bekannte Auszüge, Offline-Quellen und bereits gespeicherte Datensätze sind ausgeschlossen. Ungewisse Ergebnisse bleiben unverändert; temporäre Fehler werden abgerufen. Filter **Automatische Metadaten** unterscheidet automatisch aufgezeichnete Ergebnisse von manuellen Korrekturen. Felder und Sprache hängen von der Quelle ab. **Unvollständige Details** ermöglicht es Ihnen, Videos zu erkennen, die die Zusammenfassung oder das Genre fehlen. Um eine Datei zu korrigieren, zu ändern und zu speichern: Sie wird nicht durch eine spätere Verarbeitung ersetzt.

**Quellen ohne Schlüssel.** Für einen Film liefert [Wikidata](https://www.wikidata.org/) strukturierte Daten in Französisch (CC0), einschließlich einer oft kurzen Beschreibung, ohne Poster. Für eine Episode liefert [TVmaze](https://www.tvmaze.com/) nach Verfügbarkeit den Titel, die Zusammenfassung manchmal in Englisch, das Datum, die Dauer, das Genre und ein serielles Poster. Die Texte TVmaze werden in Klartext umgewandelt und können verkürzt werden; Daten und Anpassungen sind unter [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Die Referenz des Datensatzes gibt die Quelle an. Ein bekanntes Jahr muss entsprechen. Ansonsten wird nur ein einziger Titel unter den genauen Übereinstimmungen akzeptiert. Bei einer Serie sind auch die Jahreszeit und die Nummer anzugeben, z. B. `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` oder `Sherlock.S01E02.mp4`.

**TMDB ist optional.** Wenn ein Schlüssel vorhanden ist, versucht Studio zuerst TMDB. Im Katalog definiert **Sprache der TMDB-Metadaten** die Sprache des nächsten Handbuchs und sucht automatisch nach allen Benutzern des Players. Französisch wird standardmäßig verwendet. Bestehende Datensätze werden nicht neu geschrieben. Um die Sprache einer vorhandenen Datei zu ändern, eine manuelle Suche neu zu starten und das Ergebnis zu überprüfen, bevor es gespeichert wird. Einige Übersetzungen fehlen möglicherweise beim Anbieter. Altersklassifizierungen bleiben Französisch. Oben in **Katalog** öffnen Sie **TMDB · API-Schlüssel hinzufügen**. Mit Administratorzugriff geben Sie den API v3-Schlüssel oder das TMDB-Token ein und wählen Sie dann **Schlüssel speichern**. Der Wert bleibt auf dem Laufwerk und wird nicht mehr angezeigt. Die Registrierung überprüft nicht mehr den Online-Schlüssel. **Schlüssel entfernen** behält die Datensätze. Wenn der Schlüssel vom System verwaltet wird, ist er prioritär und nur der Systemadministrator kann ihn ändern.

Im Datensatz nehmen **Titel für die TMDB-Suche** und **Jahr (optional)** die Werte des Datensatzes, ohne sie zu ändern. Wählen Sie **Film** oder **TV-Serie**. Für eine Episode überprüfen Sie die Nummer im Datensatz (z. B. `S01E03` ) und verwenden Sie das erste Sendejahr der Serie. Klicken Sie auf **TMDB durchsuchen** oder drücken Sie **Eingabetaste** in einem Suchfeld. Ohne Ergebnis wird der Titel ausgewählt: korrigieren Sie es oder löschen Sie das Jahr, dann drücken Sie erneut **Eingabetaste**.

Nur ein Ergebnis füllt den Datensatz vor und lädt das Poster, wenn es verfügbar ist. Wenn es mehrere gibt, klicken Sie auf das geeignete. Die Felder und das Poster, die seit dem Öffnen des Datensatzes von Hand geändert wurden, bleiben erhalten. Wenn die Details nicht verfügbar sind, wählen Sie ein anderes Ergebnis oder starten Sie die Suche neu. Überprüfen Sie die Informationen und klicken Sie dann auf **Details speichern**, um es zu behalten. Die Anwendung auf andere Episoden bleibt optional.

Durch das Öffnen eines Datensatzes wird keine Suche gestartet. Ohne Aktivierung der automatischen Datensätze wird die Aktualisierung der Ordner nicht bei den Lieferanten angefordert. Sie können die Felder in einem Feld, dessen lokale Datenbank verfügbar ist, jederzeit manuell eingeben.

## 14 · NAS-Freigabe einbinden oder USB-Laufwerk finden

**Mediathek → Speicher** zeigt den **Vom Antrieb erfasste Halterungen** im Medienordner an: lokaler Pfad, Typ (z. B. SMB / CIFS) und Montagemodus. Eine bereits von Linux montierte Partition bleibt auch ohne Profil Studio verwendbar. Nur die **Verwaltete Profile** erlauben es, auf ein Medium einzuwirken. Um den Status zu überprüfen, klicken Sie auf **Aktualisieren**. Erste Vorbereitung erfolgt auf der Maschine: siehe [Politik und Rechte](MAINTENANCE.de.md). Die Schnittstelle fragt nicht nach dem Passwort von NAS.

1. Auf der Profilkarte überprüfen Sie die Quelle und das Ziel. Klicken Sie auf **Einhängen** und bestätigen Sie. Warten Sie auf **Schreibgeschützt eingehängt**. Wenn ein Punkt bereits belegt ist oder nicht konform ist, erzwingen Sie nicht seine Demontage.
2. Aktualisieren Sie die Ordner in **Mediathek → Durchsuchen** und öffnen Sie dann den Profilnamen in **Programmplanung → Sender**. Wählen Sie seinen Unterbaum aus, speichern und führen Sie einen Titel aus. Das Montieren der Festplatte verknüpft sie nicht automatisch mit einem Sender.
3. Wählen Sie auf einem autorisierten USB-Profil **Erneute Verbindung aktivieren** aus. Die Präferenz für die Volumenkennung und die UUID bleibt erhalten. Der Agent überprüft seine Anwesenheit zu Beginn und dann etwa alle 15 Sekunden. Um auch die Titel zu aktualisieren, aktivieren Sie **Neue Videos** separat.
4. Bevor Sie das Laufwerk entfernen, halten Sie es in Bereitschaft und warten Sie, bis die Analysen abgeschlossen sind. **Erneute Verbindung deaktivieren** → **Aushängen** → warten Sie auf die Bestätigung. Wenn der Support ausgelastet ist, stoppen Sie die Wiedergabe, die es enthält. Eine andere Festplatte wird nicht automatisch anstelle der vorherigen akzeptiert.

Wenn der Quellassistent anstelle der herkömmlichen Profile aktiviert wurde, wählen Sie ein autorisiertes Medium, testen Sie die Wiedergabe, geben Sie dann einen Namen und einen Verbindungsmodus an. Entfernen einer Konfiguration löscht keine Videos. Ein systemverwaltetes Reittier, das im Hostschreiben zugänglich ist, kann nicht durch Studio demontiert werden, selbst wenn der Player es als schreibgeschützt ansieht.

Beim Einhängen eines zugelassenen USB-Laufwerks prüft der Assistent den Lesezugriff und speichert die Quelle im manuellen Modus. Geschützte, zugelassene Systemfreigaben lassen sich ohne Aufnahme in Studio ein- und aushängen. Die Erkennung allein erlaubt keine Steuerung.

![Demonstrationsprofilkarten SMB, NFS und USB](images/storage.png)

Der Agent installiert keine Serverfreigabe und formatiert keine Medien. In VM überprüfen Sie die Übertragung USB. Ein abwesendes Profil unterscheidet sich von einer abwesenden Unterstützung: Ersteres ist ein Richtlinienproblem, letzteres ist ein Hardware- oder Verbindungsproblem.

## 15 · Das richtige Update-Verfahren wählen

**System → Aktualisierungen → Spieler.** Die Version und der Installationsmodus betreffen das aktuelle Laufwerk. Eine Kopie ohne Git-Repository wird aktualisiert, indem ein neues Archiv bereitgestellt wird, Konfiguration und Daten beibehalten werden. Ein an anderer Stelle vorhandener Klon aktualisiert diese Kopie nicht.

**Siehe Branchs und Releases GitHub.** Das vorgeschlagene Repository ist `Flobul/NostalgiaBox-Studio`. Wenn GitHub es privat oder unerreichbar meldet, wechselt Studio nicht automatisch zu einem anderen Projekt. Wählen Sie ein Repository und starten Sie dann die Konsultation. Wählen Sie einen Branch, um das Datum des letzten Commits zu sehen, auch ohne Veröffentlichung. Releases sind für das Repository üblich. Diese Konsultation installiert nichts und erlaubt kein neues Update-Profil.

**Warnung: Wenn Sie das ursprüngliche `landonbtw/NostalgiaBox`-Projekt anstelle von Studio installieren, wird die Weboberfläche entfernt.** Der Betrachter ändert den Spieler nicht.

**Profile Git.** Wählen Sie **Klonordner**, **HTTPS-Repository** und **Quellbranch** aus den genehmigten Kombinationen. Fügen Sie für Ihre Gabel das Profil in `/etc/nbx-maint/policy.json` hinzu, wie in [Instandhaltung](MAINTENANCE.de.md) erklärt. **Version prüfen** vergleicht Revisionen, ohne die Spielerdateien zu ersetzen. Überprüfen Sie IDs und Anzahl der Commits. **Diese Version übernehmen** erfordert eine Bestätigung. Ein modifizierter Klon- oder abweichender Verlauf wird abgelehnt. Nach dem Erfolg starten Sie das Laufwerk lokal neu, um die neue Version zu laden. Das Panel und die bevorzugten Komponenten bleiben getrennt.

**Betriebssystem.** Die Anzahl der bekannten Updates stammt aus lokalen Daten. **Technische Details** gruppiert deren Datum, Versionen und die Paketliste. Im Modus **Nur Konsultation**, Studio kann nichts installiert werden. Andernfalls klicken Sie auf **Nach Aktualisierungen suchen**, um einen Vorschlag zu erhalten, ohne etwas zu installieren. Überprüfen Sie das Ergebnis und bestätigen Sie **Linux-Aktualisierungen installieren**. Dienste können neu starten: lassen Sie das Laufwerk einschalten. Studio startet die Maschine nicht automatisch neu.

Ein Job nach dem anderen. Eine Vorschau ist für maximal zehn Minuten gültig, für eine einzelne Bestätigung. Wenn die verbindung fällt, verwenden sie **Aktualisieren**, um zu überprüfen, was tatsächlich passiert ist, bevor sie erneut starten. Auch ohne den Agenten arbeitet **TV-Bild** mit dem Admin-Schlüssel.

![Updates, Gabelauswahl und echte JPEG-Erfassung; APT in diesem Beispiel deaktiviert](images/updates.png)

## 16 · Integration und Troubleshooting

**Sprachsteuerung.** Die Google-Home-Anbindung nutzt den optionalen externen Dienst Sinric Pro. Richten Sie TV-Gerät, Modul und die drei lokalen Schlüssel wie unter [Integrationen](INTEGRATIONS.de.md) beschrieben ein. Aktivieren Sie die Option unter **System → Integrationen**, übernehmen Sie die Änderung und bestätigen Sie die Verbindung. Verknüpfen Sie das Konto in Google Home. Fordern Sie eine bestimmte Lautstärke an und prüfen Sie das Ergebnis unter **Umschalten**. Der Player unterstützt auch Standby, Aufwecken, Stummschalten und die Senderwahl per Nummer. Die verfügbaren Sprachbefehle hängen vom Dienst ab.

**Externe Pilotierung.** Öffnen Sie **System → Integrationen → Lokale API**. Die Adresse und HTTP-Beispiele Ihres Players, Jeedom (Script PHP-Block) und Home Assistant (REST-Befehl und `secrets.yaml`) sind enthalten. Die Schaltfläche **Jeedom-Kit herunterladen** stellt den PHP-Client und das öffentliche Zertifikat zur Verfügung. Übertragen Sie den durch `LoadCredential=automation:` angegebenen Treiberschlüssel an den Player (z. B. `/etc/nbxweb/jeedom.token`), niemals den Admin-Schlüssel. Lassen Sie das HTTPS-Zertifikat des Players von Ihrem Heimserver erkennen. Beginnen Sie mit `GET /api/state`, bevor Sie `POST /api/command` senden: Das Lautstärkebeispiel gibt den Sound auf 25% zurück. Die Befehle `mute` und `standby` ändern den Status um; nach einer überschrittenen Zeitdauer lesen Sie es erneut, bevor Sie es erneut versuchen. Dieses Recht erlaubt Ihnen nicht, die Sender zu ändern, eine Aufnahme zu machen oder ein Update auszuführen. Siehe [Integrationen](INTEGRATIONS.de.md).

| Symptome | Handlung, die zuerst versucht werden soll |
| --- | --- |
| Kein Zugriff vom Telefon aus | Überprüfen Sie die Spieler-IP, den Port, das Zertifikat und die Liste der akzeptierten Kunden. Die ursprüngliche Konfiguration hört nur auf die lokale Schleife. |
| Schlüssel verweigert oder eingeschränkter Zugriff | Verwenden Sie den Admin Key. Halten Sie es nicht in der URL fest. Nach der Erneuerung, Reconnect. |
| Datei fehlt | Überprüfen Sie den Montagepunkt, die Rechte des Spielers und den Root. Beenden Sie den Entwurf und aktualisieren Sie dann die Ordner. |
| Eintragung verweigert | Überprüfen Sie leere Zahlen, Tage, Ausschlüsse und Sender. Im Falle eines Konflikts notieren Sie sich den Entwurf vor dem Neuladen. |
| Keine Erfassung | Wecken Sie den Player auf, führen Sie ein Programm aus, warten Sie, bis der Übergang vorbei ist. Das Profil ohne Bildschirm kann Videos allein liefern. |
| Ein Schlüssel reagiert nicht | Überprüfen Sie den Empfänger, seinen Code Linux und die zugehörige TV-Option. Versuchen Sie den gleichen Befehl von Zapper. |
| Wartung nicht verfügbar | Überprüfen Sie den Agenten, seine Rechte und seine lokale Politik, dann **Erneut versuchen**. Die anderen Registerkarten hängen nicht davon ab. |
| Ein Setting ist verschwunden | Überprüfen Sie, welche Seite gespeichert wird und ob eine andere Sitzung gespeichert wurde. Ansicht **System → Sicherungen**, bevor Sie die Daten ersetzen. |

**Vor der Migration**, Konfiguration, Positionen, IR-Zuordnungen, Profile und Medien separat speichern. Die vollständige Prozedur ist in [Migration](MIGRATION.de.md).
