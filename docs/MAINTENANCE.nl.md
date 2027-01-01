# Optioneel onderhoud van NostalgiaBox

[Français](MAINTENANCE.md) · [English](MAINTENANCE.en.md) · [Deutsch](MAINTENANCE.de.md) · [Italiano](MAINTENANCE.it.md) · [Español](MAINTENANCE.es.md) · [Português](MAINTENANCE.pt.md) · **Nederlands** · [Geïllustreerde handleiding](GUIDE.nl.md)

> Automatische vertaling. Controleer het Franse origineel voordat je beheeropdrachten uitvoert. De afbeeldingen tonen de Franse interface.

De speler en afstandsbediening werken ook zonder dit onderdeel. Zonder socket melden beide beheertabbladen dat onderhoud niet beschikbaar is en kun je het opnieuw proberen. Er is geen alternatief via `sudo`.

## Beheer in Studio 1.5.0

- **Informatie**: een streepje betekent dat een meting ontbreekt. CPU-belasting en doorvoer vereisen twee metingen. Gefilterde logboeken tonen tijd, prioriteit en herkende categorieën, geen volledige berichten. SMART is afhankelijk van de schijf, rechten en `smartctl`. Een ontbrekende meting zegt niets over de schijfgezondheid. Het Debian-pakket `smartmontools` bevat dit hulpmiddel. Handmatig uitlezen vereist geen permanente bewaking.
- **Diensten**: opnieuw starten staat standaard uit. Een lokale beheerder kan `NBX_SERVICE_RESTART=1` instellen in de omgeving van `nbx-maint`. Bevestig in Studio met de speler in stand-by. Vernieuw de pagina en controleer de status: acceptatie garandeert geen succes. Netwerkherstel is uitgesloten.
- **Opslag**: automatisch koppelen van een goedgekeurd USB-volume wacht tot de speler vrij is. Verwijder na handmatig ontkoppelen de stekker en sluit het volume opnieuw aan. Geen gedwongen ontkoppeling. De verkenner toont alleen de index. Klap mappen open of kies een niveau in het pad. Terug en Volgende onthouden de bezochte pagina.
- **Kanalen**: zonder expliciete bestandskeuze kan bij het opnieuw opbouwen van de programmering een aparte reservemap worden gebruikt als alle gewone mappen offline zijn. Geen directe omschakeling tijdens het afspelen.
- **Back-ups**: handmatig exporteren of elke dag of week. Planning staat standaard uit. Na gecontroleerd schrijven bewaart de gateway 1–30 exports (standaard 7) in de privémap `snapshots/`. Download een externe kopie. Media en een systeemkopie zijn niet inbegrepen. Bekijk het voorbeeld vóór herstel.

Zie [netwerkhulpmiddelen](NETTOOLS.md) en [spelerreleases](RELEASES.md). Alleen een TAR-archief is onvoldoende. Installeer `care.py` en `release.py` samen met de andere agentmodules.

## Lokale installatie (ARM-kaart, PC of VM Linux)

Vereisten: systemd, Python systeem ≥ 3.9 met standaard bibliotheek, aparte en niet-geprivilegieerde rekeningen `nostalgiabox` (speler) en `nbxweb` (groep `nbxweb`). Reserveer deze laatste rekening bij Bridge HTTPS. Geen van beide heeft enige administratieve rechten, toegang tot de containermotor of schrijven in eenheden, systeem uitvoerbare bestanden of beleidsdossiers.

Afhankelijk van de profielen: Git en CA certificaten voor HTTPS, `apt-get` voor Debian en derivaten, `mount` / `umount` van util-linux, `cifs-utils` voor SMB, `nfs-common` voor NFS, udev en kernel driver voor het USB bestandssysteem. De verwachte uitvoerbare bestanden zijn in `/usr/bin`. In een VM, verzend het USB apparaat, niet alleen een virtuele schijf.

**Afzonderlijke bronnen van vertrouwen.** De operator onderzoekt het onderdeel en gebruikt het vanuit een archief of een root beschermd voorbereidingsgebied. Start nooit deze commando's van de kloon die door `nostalgiabox` gewijzigd kunnen worden, noch richt de dienst of een symbolische link ernaar. De HTTPS server, het samengevoegde paneel en hun eenheden moeten ook afzonderlijk geïnstalleerd worden. De Git speler updates dupliceren niets speciaals.

Voorbeeld voor **eerste installatie**, root, uit de root van dit geverifieerde exemplaar:

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Maak **Lokaal** `/etc/nbx-maint/policy.json`, root owner, mode `0600`, door het voorbeeld aan te passen. Niet fictieve profielen activeren. `{}` is een geldig beleid zonder rechten. Nooit bestaande beleid of geheimen overschrijven bij het upgraden. Alle oudermappen van beschermde bestanden, media root en kloon moeten behoren tot root, zonder groeplink of schrijven of anderen. De media root is een speciale lokale map, niet de configuratie of bewerkbare datamap van de speler.

Na configuratie, off-grid verificatie en dan beginnen:

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Verwacht resultaat voor de socket: `660 root:nbxweb`. De eenheid bereidt `/run/nbx-maint` en `/var/lib/nbx-maint`; het blijft in de montageruimte van de gastheer. Niet toevoegen aan het `PrivateTmp`, `PrivateMounts` of een isolatie van de paden die de bevestigingen zou maskeren aan de speler. Het lanceert `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` sinds `/`, zonder venv, `site` noch import van de speler. **Geen link** sinds `/usr/local/lib/nbx-maint` rond `/opt/nostalgiabox`.

Elke beleidswijziging vereist `systemctl restart nbx-maint.service` **na voltooiing van de werkzaamheden**. Elke bewerking herleest het beleid voordat u begint; een verschil blokkeert het werk en automatisch opnieuw verbinden tot het opnieuw opstarten. Een herstart ongeldig maakt de voorvertoningen en verliest geschiedenis in het geheugen. De reeds gemonteerde ondersteuningen blijven aangekoppeld. Verwijder geen profiel voordat u gedemonteerd bent.

## Beleid

Zie [`maintenance/policy.example.json`](../maintenance/policy.example.json). De vier velden zijn optioneel: `git` en `mounts` zijn standaard lege lijsten, `apt` is `false`, `media_root` is `/srv/nostalgiabox/media`. Onbekende of herhaalde toetsen en onjuiste types worden geweigerd. Limieten: 64 Kio, 16 profielen per lijst, `id` uniek in de lijst (1 tot 40 tekens ASCII, initiële alfanumerieke dan alfanumerieke, `_` of `-`). Paden en bronnen zijn beperkt tot 240 tekens; geen ruimte, opties, `..` of shell metakarakter.

### Voorbeeld: uw vork en een USB schijf

Op de speler, verhoog het bestandssysteem en de UID van het data volume met `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS`. Identificeer het juiste volume zonder te vertrouwen op de naam `sda` of `sdb`. Voor het station, controleer de werkmap met `systemctl show nostalgiabox.service -p WorkingDirectory`. De repository pad, media root en mount point zijn **drie verschillende locaties**.

Voorbeeld van `/etc/nbx-maint/policy.json` voor een Git installatie. Vervang de account, branch, pad, UUID en volumetype. Gebruik in de kopieermodus `"git": []`; zonder schijf `"mounts": []`. Als er al een beleid bestaat, sla het op en vul de lijsten in in plaats van het bestand te vervangen.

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

1. Controleer het bestand met het commando Python van de vorige sectie. Wacht tot de taken zijn voltooid en start of herstart de agent. **Updates** moet het gekozen pad en de branch voorstellen. Om twee vorken of twee branches voor te stellen, voeg een tweede ingang toe in `git` met nog een `id`.
2. In **Bibliotheek → Opslag**, mount `archives` en vervolgens activeer de reconnectie als je wilt. Met dit voorbeeld is de map `/srv/nostalgiabox/media/archives`. In **Programmering**, update de mappen en open `archives` om een submap te kiezen. De naam die wordt weergegeven is die van het profiel, niet de hardwarenaam van de schijf.
3. Om een NAS toe te voegen, neem de SMB of NFS ingang uit het voorbeeld bestand met een andere `id`. Om een profiel te verwijderen, eerst uitschakelen van de mogelijke herverbinding, verwijdert u het, verwijder dan de vermelding en controleer het beleid opnieuw. Video's worden niet verwijderd.

### Speler · Git

Elk item keurt **een drieling**: `path` absoluut van de bestaande kloon, `repo` HTTPS publiek zonder identificatie, expliciete poort, parameter of redirectie, `branch` bron. Voeg een profiel met nog eens `id` voor elke extra combinatie. De drie selecties filteren elkaar. De browser stuurt alleen de identificatie.

- De op zichzelf staande, complete en toegewijde kloon behoort tot `nostalgiabox` en is niet inscripteerbaar door de groep of anderen. Bereid het, evenals de bewerkbare venv, **onder deze rekening**, nooit als root. Houd configuratie en het werken van gegevens uit de kloon. Gebruik gebonden werkboom, submodules, aangepaste configuratie Git, filter of authenticatiemechanisme niet. No Git no wordt ondersteund.
- "Controleer versie" vereist een lokale branch en een schone boom (inclusief ongetraceerde bestanden). De remote referentie wordt apart van de kloon gelezen. Indien nodig schrijft `fetch` objecten en `FETCH_HEAD` maar niet de spelerbestanden. De preview toont de twee commit-identifiers, de lokale branch en het aantal commits. Verschillende geschiedenis of terug: weigering.
- "Toepassen" controleert de repository, branch en revisies opnieuw en voert vervolgens `merge --ff-only --no-overwrite-ignore` **op de huidige lokale branch** uit naar de previewed commit. De bron branch kan een andere naam dragen. Geen branchwijzigingen, reset, stash, push, script van de vork, installatie Python of voorkeur Git call. Git wordt gestart met de werkelijke UID/GID van de speler, zonder extra groepen, hooks, prompts of globale configuratie. Pas de kloon niet parallel aan.
- Na succes, herstart lokaal `nostalgiabox.service` om de nieuwe code te laden. Als afhankelijkheden zijn veranderd, upgrade de venv onder het account van de speler. Noch `nbxweb.service` noch onderhoud worden bijgewerkt of opnieuw gestart door actie Git.

### Systeem · APT

Om `"apt": true` alleen expliciet te activeren op een machine waar systeem pakketbronnen, sleutels, haken en scripts lokaal worden toegediend en goedgekeurd. "Update indexen en simuleer" voert eigenlijk `apt-get update` uit, dan simuleert `upgrade --no-remove`. De interface toont het totaal en totaal van gesimuleerde versiewijzigingen. Geen gedeeltelijke bevestiging: voorbij 512 pakketten of een lijst van meer dan 98 304 tekens, gebruik de lokale console. Een dpkg configuratie die buiten de voorgestelde pakketten wacht blokkeert ook de procedure.

De service vergelijkt een nieuwe volledige simulatie met de preview voor `apt-get --assume-yes --no-remove … upgrade`. Geen pakketnaam, repository, optie of commando verstrekt door de browser; no `dist-upgrade`, `autoremove` noch machine herstart. Systeempakketten kunnen hun eigen root scripts draaien en herstart diensten. Start geen andere pakketbeheerder parallel: simulatie en installatie vormen geen enkele transactie. In geval van afsluiten, falen of meer dan de installatie vertraging (1 h), lokaal controleren APT en dpkg voordat een herstel. Stop de dienst niet tijdens de installatie.

### Ondersteuning en delen

`media_root` moet een submap zijn van `/srv`, `/mnt` of `/media`, onderscheiden van de kloon. Elke bestemming is strikt `<media_root>/<id>`: map gemaakt op verzoek, leeg, root beschermd, zonder links. De mounts zijn **alleen-lezen** ( `ro,nosuid,nodev,noexec`. De service consulteert `/proc/self/mountinfo`, weigert de bezette, boven gestelde of niet-conforme punten en controleert het resultaat na elke actie. Geen wijziging van `fstab`, gedwongen demontage of vertraagd. Boek deze bestemmingen voor service; vermijd een tweede auto-mounter. Voeg het pad weergegeven aan de mediabibliotheek van de speler, dan herstart de analyse indien nodig.

- **SMB**: `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Creëer op vak `/etc/nbx-maint/credentials/salon`, root `0600`, met lijnen `username=…`, `password=…` en mogelijk `domain=…`, volgens het formaat `mount.cifs`. Gebruik een NAS account beperkt tot afspelen. Noch alias, noch pad van geheimhouding, noch inhoud doorgegeven aan het paneel. Plaats de identificaties niet in de URL, repository of geschiedenis van de terminal.
- **NFS**: `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 op TCP, zonder identificatie verstrekt door het panel. Beperk exportzijde NAS en pas de leesrechten van rekening `nostalgiabox` aan.
- **USB**: `type: "usb"`, `uuid` van het bestandssysteem zoals weergegeven in `/dev/disk/by-uuid`, `fs` onder `ext4`, `exfat`, `vfat`, `ntfs3` (indien ondersteund door de kernel). Gebruik een vertrouwd gegevensmedium: een UUID is geen bewijs van materiële identiteit. De dienst controleert het blok apparaat, zijn USB afdaling in sysfs en bestaande mounts. Om ext4 te behouden, houden de noodzakelijke Unix rechten, eigen volume vereist ( `noload` ).
- De afwezigheid van het veld USB `reconnect` verbiedt automatische instelling. De aanwezigheid (`false` of `true` ) staat de beheerder toe om de instelling te wijzigen en geeft zijn initiële waarde. De aanhoudende voorkeur per paar `id:uuid` in `/var/lib/nbx-maint/reconnect.json` is prioriteit. De controle vindt plaats bij het begin en elke 15 seconden, zelfs zonder een open interface, tenzij de operatie wordt concurrerende. De dienst probeert normaal een oude montage USB **eerder geïdentificeerd** s te verwijderen. het heeft zijn ondersteuning verloren, dan klimmen het goedgekeurde volume bij terugkeer. Als de montage is bezet, stoppen met lezen. Als de identiteit is onzeker na een ontkoppeling of herstart, controleer lokaal. Schakel de herverbinding voor handmatige ontmanteling. Een demontage niet formatteren of uitschakelen van de ondersteuning.

Het lege aankoppelpunt dat door het agent is aangemaakt blijft leesbaar door de speler na demontage ( `0755`, root). De rechten van een map die al aanwezig is worden niet gewijzigd. Controleer apart of **Aangekoppeld volume** het afspelen en doorkruisen van mappen door `nostalgiabox` toestaat. Vermijd systeemmappen en links naar buiten het volume.

### Bronassistent (facultatief, uitgeschakeld zonder lokale toestemming)

Schakel de wizard voor het catalogusscherm alleen niet in. Er blijft een bestaande mount gedetecteerd door de speler zonder profiel. De assistent vervangt de klassieke profielen, deze overlapt ze niet. Wijzigingen van deze rechten worden lokaal gedaan met systeemrechten, buiten het paneel.

1. Bewaar het beleid en de voorkeuren. Controleer of de service een speleraccount gebruikt dat los staat van dat van het paneel, dat `/run/nbx-maint` zichtbaar is van de speler en dat de agent de socket `/run/nbx-control/remote.sock` kan bevestigen. Bereid `/srv/nostalgiabox/sources` (root, 0755, losgekoppeld), uit de hoofdwortel en elke kloon. Maak niets aan in het hoofddeel.
2. In `/etc/nbx-maint/policy.json`, houden `media_root` gelijk aan de hoofdwortel, `mounts: []` en voeg `sources` toe, lijst van alleen goedgekeurde ondersteuningen (maximaal 16). Zelfde formaat SMB, NFS of USB zoals hierboven, zonder `reconnect`. Om een systeeminvoer te observeren, kan slechts één element de vorm `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}` aannemen; de bron moet exact overeenkomen met de bestaande invoer. Niet dupliceren de montage. Een schrijfhost mount blijft beschermd tegen montage en demontage acties; adoptie vereist bevestiging en niet herschrijven `fstab`.
3. Is de hoofdmap voor media een koppelpunt, stel dan `NBX_STORAGE=1` en `NBX_REQUIRE_MOUNT=1` in voor de spelerservice. Controleer of de hoofdmap alleen-lezen is en de extra koppelingen zichtbaar en alleen-lezen zijn. Laad de units na de wijziging opnieuw. Herstart de agent en de speler alleen als er niets wordt afgespeeld en er geen taken lopen. Behoud de stand-bystatus. Controleer vóór het toevoegen van een bron de procesvariabelen, de voor de speler zichtbare koppelingen en de toegang tot de catalogus.
4. In **Opslag**, op stand-by en zonder analyse, test het afspelen voor het toevoegen van een bron. Bij het alleen-lezen koppelen van een goedgekeurde USB-schijf wordt de leestoegang gecontroleerd en de bron in de handmatige modus opgeslagen. De primaire share uit `fstab` die in `sources` is toegestaan, kan zonder overname worden gekoppeld of ontkoppeld. Zowel `fstab` als de actieve koppeling vereisen `ro,nosuid,nodev,noexec`. Bij koppeling op aanvraag wordt ook de unit `.automount` bediend. Detectie alleen geeft geen bedieningsrechten. Voorkeuren zijn in `/var/lib/nbx-maint/sources.json`; de speler ontvangt alleen de goedgekeurde identificaties via `/run/nbx-maint/sources.json`. Een extra ondersteuning is gemonteerd onder `/srv/nostalgiabox/sources/<id>`. Demonstrate schoon en verwijder de voorkeur voordat de machtiging te verwijderen. Nooit forceer een demontage geweigerd.

## Integratiecontract

`web/maintenance.js` is samengevoegd voor het hoofdscript in de HTML beschermd door CSP. Na authenticatie van de beheerder, bel eens `const cleanup = window.initMaintenance({api, notice})` met `#updatesContent` en `#storageContent` aanwezig. Bij loskoppeling, bel `cleanup()`: stoppen met volgen, wissen van beide panelen, onwetendheid van late reacties. Een actie al begonnen gaat door. `api('maintenance', corps)` geeft het JSON object terug of verhoogt een fout met `message`; `notice(texte, erreur)` ontvangt het resultaat van het werk gevolgd.

De HTTPS Bridge reserveert `POST /api/maintenance` aan beheerders en maakt gebruik van een Unix verbinding per verzoek op `/run/nbx-maint/control.sock`. Lokale controle van het paar door `SO_PEERCRED` (UID `nbxweb` of root). Slechts een UTF-8 lijn voltooid door LF, verzoek van 4,096 bytes maximum LF opgenomen: `["maintenance",{...}]`. Antwoord: `[code,{...}]` gevolgd door LF. De brug geeft de code en het object, niet de envelop. Als de dienst ontbreekt, antwoord `503` met een sleutel `error`. Geen doorgang door het socket van de speler.

| Exacte body (geen ander veld geaccepteerd) | Effect |
| --- | --- |
| `{"action":"status"}` | `200`: `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Controleer de goedgekeurde drieling. |
| `{"action":"apt_preview"}` | Indexen bijwerken en simuleren. |
| `{"action":"apply","token":"…","confirm":true}` | Bevestig precies het laatste geldige voorbeeld. |
| `{"action":"mount","id":"films","confirm":true}` | Maak een profiel. |
| `{"action":"unmount","id":"films","confirm":true}` | Laat een profiel zien. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | In- of uitschakelen van USB herverbinding; `enabled` is een boolean. |

- Afgezien van `status`, asynchrone acceptatie `202` met `{job}`. **Verwar acceptatie niet met succes.** Vraag `status` tot `busy:false` en controleer `job.id`. Slechts één werk per keer, inclusief reconnectie. Dit laatste kan `busy` waar maken zonder de laatste `job` handleiding te vervangen. Slechts één geschiedenis in het geheugen, gedeeld tussen beheerders.
- `job` is in eerste instantie `null`, anders `{id, action, profile, state}`. `profile`: ID of `null` voor APT. `action`: gevraagde actie, behalve `apply` opgelost in `git_apply` of `apt_apply`. `state`: `running`, `failed` met `error` tekst of `done` met `result`. Overzicht Git: `{local_branch,current,target,count}`; APT: `{count,packages}`. Overige successen: `{message}` en `current` voor Git. Als `count > 0`, `job.token` en `job.expires_in` (seconden) aanwezig zijn voor een maximum van 600 s. Enkelvoudig gebruik, ongeldigheid van de volgende geaccepteerde handmatige werk. Het token vervangt geen authenticatie.
- `git` bevat profielen `{id,path,repo,branch}`, `apt` een boolean. `mounts`: `{id,type,target,mounted,conflict,issue}` plus `source` voor NAS of `{uuid,fs,available,stale,reconnect}` voor USB. `issue` is `null` of een bericht; `reconnect:null` betekent onbevoegd.
- Onmiddellijke weigering: `400` formulier, `403` optie/profiel verboden, `409` gelijktijdig werk of ongeldig voorbeeld, `503` niet beschikbaar, altijd `{error: "…"}`. Na een pauze, lees de status opnieuw; **een mutatie niet automatisch herhalen**.

## Verificatie en intrekking

Uit de bronnen, zonder privileges:

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

De tests gebruiken tijdelijke mappen, een paar sockets en gesimuleerde commando's voor voorkeursbewerkingen. Git local is optioneel en genegeerd in root; Node is optioneel voor de JS interactie test. Geen toegang NAS, APT of werkelijke bewerking. Op een recept vak, afzonderlijk controleren van de rechten, volume zichtbaarheid door de speler, intrekking/terugkomst USB, zowel previews als uitsluiting tijdens een werk. Diagnostics: `journalctl -u nbx-maint.service`, APT /dpkg logs en host mount status.

Om het onderdeel te verwijderen: wacht op het einde van de bewerkingen, schakel de herverbinding uit, verwijder de profielen dan `systemctl disable --now nbx-maint.service`. Houd of verwijder apart de eenheid, geïnstalleerde code, beleid, voorkeuren en geheimen onder controle van de operator. Nooit recursief de mediawortel verwijderen.
