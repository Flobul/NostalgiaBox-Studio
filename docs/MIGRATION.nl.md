# Overstappen met behoud van zenders en afstandsbediening

[Français](MIGRATION.md) · [English](MIGRATION.en.md) · [Deutsch](MIGRATION.de.md) · [Italiano](MIGRATION.it.md) · [Español](MIGRATION.es.md) · [Português](MIGRATION.pt.md) · **Nederlands**

> Automatische vertaling. Controleer het Franse origineel voordat je beheeropdrachten uitvoert. De afbeeldingen tonen de Franse interface.

[Installatie](INSTALLATION.nl.md) · [Geïllustreerde handleiding](GUIDE.nl.md) · [Onderhoud](MAINTENANCE.nl.md)

**Start de nieuwe installatie niet op een bestaande schijf.** Het weigert de paden en accounts die al aanwezig zijn. Mode `--stage` zet niets in. In geval van twijfel, het voorbereiden van een andere SD-kaart, een testschijf of een VM en het houden van het oude systeem klaar om opnieuw te starten is de gemakkelijkste methode.

## Overdracht tussen twee lezers Studio

1. Op het originele **Beheer** station, sla uw wijzigingen op. In **Systeem → Back-ups → Overdraagbare instellingen**, klik op **Instellingen exporteren**. Houd het JSON bestand privé: het bevat de namen van uw zenders en mappen.
2. Op de nieuwe speler, maak dezelfde mappen, afleveringen en jingles beschikbaar onder de nieuwe root, en eindig vervolgens de analyse. Stel de speciale ontvanger in als u aangepaste sleutels overdraagt. De audio-uitvoer blijft het een van de bestemming.
3. Stel de speler in op stand-by. Kies **Importeren en voorbeeld bekijken** (max. 3,5 Mio). Controlekanalen, selecties, schema's, logo's, broadcasting regels, audio/video instellingen, tv-opties en sleutels Studio. Bevestig binnen twee minuten. De preview alleen verandert niets.
4. Controleer het resultaat. Om de laatste overdracht te annuleren, ga terug naar bed en gebruik **Instellingen van vóór de laatste import bekijken** en bevestig. Deze terugkeer is gescheiden van de restauratie van de laatste lokale editie.

Dit bestand kloont de machine niet. Video's, jingles, catalogus records, posities en geschiedenis, systeeminstellingen en YAML, interne programmering van FLIRC, sleutels en bijbehorende toegangen blijven gescheiden. Externe diensten gebruiken de lokale configuratie. Om ook privégegevens te bewaren, plan de aparte back-up hieronder beschreven.

## 1. Pre-stop inventaris

- Noteer de afspeelmodus, zender, aflevering, het volume, de stand-bystatus, het videoprofiel en het audioapparaat. Noteer ook de werkelijke mediapaden, koppelpunten, versies en eventueel de Git-branch. Maak onderscheid tussen lokale bestanden en netwerkshares en tussen automatische en handmatige koppelingen.
- Van de Linux, raadpleeg `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` en `lsblk -f` lokaal. Een afwezige dienst is normaal op sommige versies. Publiceer geen outputs of omgevingsbestanden.
- Controleer of er geen updates of ondersteuningsgeschriften in uitvoering zijn. Een stop onderbreekt het afspelen. Beslis bij een uitschakelingsvenster en hoe u de TV kunt bekijken als de nieuwe installatie mislukt.

## 2. Privébescherming

Voor een consistente back-up, laat het werk worden voltooid, vermijd remote commando's tijdens de interventie en sluit de schijf goed tijdens het kopiëren van de status. Een schone afsluiting registreert de hervatting. Maak geen actieve volume los. Respecteer de namen en locaties van uw installatie, niet alleen die van het voorbeeld.

| Element | Te behouden |
| --- | --- |
| Voormalige speler | `config.yaml`, mogelijk `state_file`, `key_overrides`, lettertypen, visuals, aangepaste clips, scripts en lokale eenheden, referentie Git en niet-vastleggingswerk. |
| Configuratie Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, mogelijk `voice.env`, certificaten en twee toegangssleutels. Geheimen gaan niet in Git of in een openbaar archief. |
| Gegevens Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, eventueel `playback.json`, `remote.json`, `features.json` en bestand `backups`. De tijdelijke marker `standby.once` is geen permanente configuratie. |
| Verspreiding en monitoring | In `/var/lib/nostalgiabox/`, houd de bestanden aanwezig: `station.json` (opties), `airing.json` (markeringen), `durations.json` (cache), `viewing.json` (privé geschiedenis en tijd verbruikt) en map `logos/`. Kopieer ze apart van de zender instellingen. Publiceer deze persoonlijke gegevens niet. |
| Onderhoud | `/etc/nbx-maint/` omvat beleid en identificatiemiddelen, `/var/lib/nbx-maint/reconnect.json`, add-ons aan systemd en montageregels die van u zijn. |
| Media | Aparte back-up van de originele video's, `tile.jpg`, `tile.png` en `_breaks`. Ga niet recursief door de NAS of volumes onbedoeld gemonteerd. |

Voorbeeld **op een installatie Studio**: Van een root shell, voor een nieuw bestand in een reeds privé en beschermde back-uplocatie. Pas de lijst aan de huidige paden aan. De volgende commando's slaan geen video's of onderhoud op.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Houd een gecodeerde kopie uit de speler en controleer of de bestanden opnieuw kunnen worden gelezen in een privémap. Herstel nooit een archief over `/` zonder onderzoek. De automatische snapshots van de YAML (tot vijf gewijzigde kopieën, controleerd ongeveer elke minuut) vervangen deze back-up niet.

## 3. Verspreiden over het nieuwe doel

1. Installeer Studio op het lege doel. Laat de stem en het onderhoud buiten dienst. Eerste test met een niet-gevoelige lokale video, het locale luspaneel en nieuwe sleutels.
2. Geef de **relatieve paden** mappen onder de media root. In het geval van root verandering, tune `NBX_MEDIA_ROOT`, `media_root`, de `path` van de YAML en het onderhoudsbeleid. Gebruik geen symbolische link om uit de root te komen. Een map of bestand hernoemen verandert de episode ID.
3. Neem alleen de nuttige YAML-instellingen: nummers, namen, paden, orde, filters, randapparatuur, sleutels. Houd een expliciet kanaal om zelfs met een afwezige schijf te starten. Laat `power_off_command: []` staan tenzij u specifiek dit oude commando hebt bekeken. Gebruik geen accounts, UID's of stuurprogramma's van een andere blinde machine.
4. Voor een **van Studio naar Studio** migratie, stop de bestemming station voordat het herstellen van statusbestanden. Geef de vereiste JSONs onder `/var/lib/nostalgiabox` met eigenaar `nostalgiabox`, rechten `0600`, map `0700`. Kopieer niet `.venv` of de binaire sockets, caches of uitbreidingen van een andere architectuur. Geldige webinstellingen hebben voorrang op de startwaarden van de YAML.
5. Voor een oude configuratie zonder Studio, verhogen van de zenders en toetsen in de YAML en vervolgens opnieuw de specifieke keuzes in **Programmering → Zenders** en **Speler → Afstandsbediening**. Het lezen van oude eenvoudige instellingen probeert te overeenkomen met bestaande nummers; buitenlandse formaten, gerenommeerde titels en posities van een andere bibliotheek zijn niet gegarandeerd. Bestand `remote.json` is niet het FLIRC microprogramma.
6. Controleer de rechten van de speler, herstart het doel en controleer **Systeem → Informatie**. Controleer ook de stand-by-status: Stop en zet de speler weer aan garandeert niet dat de schijf uit zal blijven. Selecteer **Automatisch** als de oude uitvoer niet meer bestaat.
7. Activeer één opslag tegelijkertijd, dan de opties. Schakel een voormalig concurrerende automounter uit voordat u hetzelfde volume toewijst aan het agent. Breng de integratiesleutels selectief over en update de certificaatzijde Jeedom. Slechts één apparaat mag dezelfde TV Sinric Pro ID gebruiken.

## 4. Controle en herstel

Controleer een herhaling op twee zenders na het herstarten, de druk van een echte toets, bladeren in een ongebruikte map, een close schema, een weigering om vast te leggen op stand-by en afspelen van een NAS video. Op recept schijf, test de herverbinding na veilige demontage en herverbinding. Veroorzaak geen plotselinge ontkoppeling tijdens het afspelen. Vergelijk resoluties, geluid en belasting van de processor op doel.

**Bewerken annuleren**: in **Systeem → Back-ups**, herstel de vorige versie. Dit geeft de oude software, tv-opties, afstandsbediening of sleutels niet terug.

**Annuleren migratie**: Stop de nieuwe instantie na het werk, schakel de USB reconnectie uit en verwijder de ondersteuningen. Vervang de originele kaart, schijf of instant, regel de mounts en activeer slechts één instantie. In geval van wijziging van de softwareversie, herstel ook de gegevens van dezelfde back-up. Gebruik geen `reset` Git gedwongen of recursieve verwijdering van de mediamap. Een update APT sss annuleert met de tools of systeem back-up, niet in Studio.
