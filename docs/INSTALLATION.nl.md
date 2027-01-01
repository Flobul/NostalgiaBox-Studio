# NostalgiaBox Studio installeren

[Français](INSTALLATION.md) · [English](INSTALLATION.en.md) · [Deutsch](INSTALLATION.de.md) · [Italiano](INSTALLATION.it.md) · [Español](INSTALLATION.es.md) · [Português](INSTALLATION.pt.md) · **Nederlands**

> Automatische vertaling. Controleer het Franse origineel voordat je beheeropdrachten uitvoert. De afbeeldingen tonen de Franse interface.
>
> **Gebruik het installatieprogramma alleen op een nieuw systeem. Gebruik het nooit om een bestaande installatie bij te werken.**

[Geïllustreerde handleiding](GUIDE.nl.md) · [Migratie en ondersteuning](MIGRATION.nl.md) · [Onderhoud](MAINTENANCE.nl.md) · [Integraties](INTEGRATIONS.nl.md)

**Doel: Linux met systemd, op fysieke of virtuele apparatuur.** Deze editie verplicht geen enkel merk van processor, grafische kaart, afstandsbediening of schijf. Het installatiesysteem is gereserveerd voor een lege machine. Het creëert gebruikers, genereert geheimen, installeert de speler en het paneel, en activeert vervolgens hun diensten. Start het niet op een bestaande doos om "update" te maken.

## Welk profiel te kiezen?

| Doel | Eerste test | Wat te controleren |
| --- | --- | --- |
| Raspberry Pi met Linux en HDMI-scherm, zonder grafische desktopomgeving | `drm` | KMS-stuurprogramma, HDMI-uitgang en geluid. Het profiel reserveert de tty1-console. Zorg voor een andere manier om het apparaat te bereiken. |
| Mini-pc, pc of speciaal ARM-bord met scherm | `drm` zonder desktopomgeving of `auto` als mpv al een video-uitgang kan gebruiken | Het serviceaccount heeft toegang nodig tot het grafische apparaat en de audio-uitgang. Het merk maakt niet uit. |
| Linux-VM zonder scherm of testserver | `headless` | Afspelen en webpaneel zonder beeld of geluid op de host. Controleer de schermafbeeldingen. Geef de USB-ontvanger voor infrarood door aan de VM. |
| VM met scherm of apparaat waarop hardwaredecodering mislukt | `software` | Schakelt hardwaredecodering uit, niet de beeldweergave. Een werkende video-uitgang en voldoende processorkracht blijven nodig. |

`auto` forceert een video-engine niet en geeft de service geen toegang tot het bureaublad van een andere gebruiker. `drm` gebruikt `vo=gpu` met de DRM context van mpv, om de kaart en de driver te controleren.[14] Kies dit profiel niet als een grafische sessie het apparaat al heeft. `headless` maakt gebruik van nul video- en audio-uitgangen; het streamt niet naar een browser. CRT-effecten en fysieke weergave vereisen een compatibele uitvoer. Voor een nieuw apparaat, eerst een enkel bestand valideren, zonder filter.

## Vereisten

- Linux met systemd als systeembeheerder, Python systeem 3.9 of later (3.10 minimale stem), `venv`, OpenSSL met `-addext`, FFmpeg, libmpv, en account creatie utilities. Eenheden gebruiken `LoadCredential=` om geheimen terug te geven aan HTTPS; een systemd die het ondersteunt (247 of later).[13]
- Voorbeeld hieronder voor **Debian 13** met `libmpv2`.[9] Pas de naam van de bibliotheek, compilatietools, headers en pakketten aan de distributie repository aan. Bijwerkingen van het panelpakket beheren alleen **APT** systemen.
- Verbinding noodzakelijk om afhankelijkheden te herstellen tijdens de installatie, tenzij er al een geschikte spiegel of cache aanwezig is. Lokale weergave en afstandsbediening dan onafhankelijk van de cloud.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

Voor opslag, ook installeren `cifs-utils` voor SMB en/of `nfs-common` voor NFS indien nodig. Voor HDMI -CEC, een compatibele adapter en `cec-client`. De basis installatie is voor web afstandsbediening en een mogelijke ontvanger FLIRC, zonder verplichte CEC.

## Voorbereiden van bronnen

Gebruik het volledige exemplaar **Studio**, niet een upstream virgin kloon. Controleer de aanwezigheid van `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` en `scripts/install-studio.sh`. Als je het bronarchief verlaat, decomprimeer het op het doel en plaats dan jezelf bij de wortel. Het bevat werkende bestanden en geen geschiedenis Git. Voor een bevoorrechte installatie, gebruik een herziene kopie die noch de speler noch andere gebruikers kunnen bewerken. Het installatieprogramma voert geen script uit dat door de browser is gedownload.

**Herhaling zonder privileges, facultatief**:

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

De bestemming moet ontbreken. Deze modus bereidt bestanden voor, niet venv, accounts, geheimen of services. Geef deze map niet door als doel voor een echte installatie. De productiepaden zijn die van de volgende sectie.

## Alleen voor de eerste installatie

### A. Uit kopie of archief, zonder Git

Op een **nieuwe doelstelling**, uit de root van Studio, kies **slechts één** commando. Kopiemodus kan onmiddellijk worden gebruikt, zelfs als wijzigingen aan deze vork nog niet zijn vastgelegd. Het maakt geen `.git`. De Git update knop zal daarom niet in staat zijn om deze kopie te updaten; gebruik B als je het nodig hebt.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

`auto` en `software` worden ook geaccepteerd. In geval van een storing, verhogen de stap en de bestaande paden. L-installer wist niets om opnieuw te beginnen; forceer het niet op een gedeeltelijke installatie.

### B. Met een kloon Git up to date van het paneel

Deze methode vereist dat **Studio bestanden zijn al versioned** in een trust repository, op de lokale branch `studio`. Een bundel gemaakt op de oorspronkelijke commit alleen bevat geen wijzigingen in de werkdirectory. Verander een installatie zonder Git niet in een kloon door een `.git` willekeurig toe te voegen.

Op het prepareerstation, **Zonder sudo**, in de schone kloon:

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Breng de bundel en een kopie van de **Zelfde revisie** naar het doel. Vergelijk de vingerafdrukken van de overgedragen bestanden en de SHA van de controle naar het resultaat van `git bundle list-heads /chemin/absolu/studio.bundle`. De bundel is een code archief, geen container met geheimen. Gebruik op het doel een absoluut pad uit de kloon, en vervang `drm` indien nodig:

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

De lokale repository van de speler heeft geen `origin` of ID nodig. Het pad van de aangemaakte kloon is `/opt/nostalgiabox`. In het onderhoudsbeleid, laat de storting HTTPS van uw vork en zijn tak. Om de bron te veranderen, verklaar de geaccepteerde combinaties; alleen compatibele geschiedenis, op voorhand, kan van toepassing zijn. Kies een andere kloon **Niet bewegen.** de dienst: als je de speler daadwerkelijk verplaatsen, ook past zijn `WorkingDirectory`, `ExecStart` en venv. Geef nooit een admin-rechten aan de rekening van de speler.

## Eerste start

De standaardpaden worden getoond in [deploy](../deploy). `nostalgiabox.service` voert het station uit, `nbxweb.service` de HTTPS server onder een aparte account. Beide communiceren met `/run/nbx-control/remote.sock`. De status- en configuratiemappen zijn gescheiden van de code.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Plaats een compatibele persoonlijke video in `/srv/nostalgiabox/media/Videos/` (majuscule, zonder accent). De speler moet in staat zijn om alle mappen te passeren en het bestand af te spelen. Verander niet de rechten van alle NAS. De `_breaks` map is gereserveerd voor interludes.
2. Open **`https://127.0.0.1:8443/`** op de speler. Vanaf een andere computer kunt u de lokale verbinding met `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box` behouden en vervolgens dezelfde URL gebruiken op deze computer. Gebruik een SSH personeelsaccount, geen serviceaccounts. Controleer de identiteit van host SSH. De lokale poort moet 8443 blijven, anders zal Host header anders zijn.
3. Het zelf ondertekende certificaat is gemaakt voor `127.0.0.1` en is 365 dagen geldig. Controleer de afdruk op een vertrouwd kanaal voordat u de sleutel invoert. Voor een controle op de opdrachtregel op de speler: `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` moet `200` tonen. Schakel de TLS-controle niet uit.
4. Op een privé-console, zie `/etc/nostalgiabox/admin` met `sudo less /etc/nostalgiabox/admin`. Kies de taal van het paneel, voer dan de sleutel in **Toegangssleutel** → **Aanmelden**. Gebruik het bestand `automation` niet om Studio te beheren. Stuur geen sleutels per e-mail of in een URL.
5. Open **Bibliotheek → Scannen → Mappen vernieuwen** en wacht tot het einde van de zoekopdracht. Controleer in **Programmering → Zenders** kanaal **02 · Vidéos**, klik vervolgens op **Concept opslaan**. Probeer **Zappen → Beeld vastleggen**. Zie [gids](GUIDE.nl.md) om de oorspronkelijke map te vervangen, andere kanalen toe te voegen en tv-opties te activeren.

## Open het paneel voor een lokale netwerktelefoon

Houd de lokale lus als u geen LAN nodig hebt. Anders, reserveer een stabiele IPv4 aan de speler en een aan de klanten. In `/etc/nostalgiabox/studio.env`, de volgende waarden zijn **Te vervangen voorbeelden**:

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` is het speler adres, `NBX_ALLOW` bevat de geautoriseerde bron adressen, gescheiden door een komma zonder spaties. Houd de andere lijnen. De brug bestuurt het paar adres, host naam en herkomst: gebruik de exacte IPv4 en poort, niet `0.0.0.0`, een DNS alias of poort redirection. De oude URL op de local loop zal niet langer werken na deze switch. Houd een lokale administratie toegang of SSH.

Als de Wi-Fi zijn adres krijgt nadat de dienst is gestart, wacht Studio tot tien minuten voordat het geconfigureerde adres beschikbaar is, zonder naar andere interfaces te luisteren. Een reeds gebruikte poort blijft een directe fout.

**Automatische gegevensregistratie.** Installeer `nbx_metadata.py` en `nbx_public.py` naast `nbxweb.py`, evenals de bijbehorende webbestanden en drive. Updaten alleen de pagina is niet genoeg. De keuze van de beheerder wordt opgeslagen in `metadata.enabled` in de privé-directory van de webservice. Zonder activering, geen automatische zoekopdracht op het internet. De records blijven in de basis van de speler, niet op delen.

**Facultatief TMDB sleutel.** Installeer ook de nieuwe `nbxweb.service`-eenheid bij het upgraden: `StateDirectory=nbxweb-studio` reserves `/var/lib/nbxweb-studio` bij de service (0700). De sleutel die in de catalogus wordt ingevoerd wordt opgeslagen in `tmdb` (0600), buiten de mediabestanden en code. Een reeds geconfigureerde systemd `LoadCredential=tmdb:…`-identificatie blijft een prioriteit. Deze map niet hechten aan diagnoses.

Installeer een certificaat en sleutel die overeenkomen met het gekozen adres. Voor een zelf ondertekend certificaat, in een **shell root op de speler**, na het opslaan van het bestaande paar en het omgevingsbestand, pas het IP aan en bereid vervolgens een apart paar:

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

Na het controleren van het IP en certificaat, plaats de nieuwe bestanden onder de namen `key` en `cert` (root, `0600` ) en herstart **alleen** `nbxweb.service`. Controleer de nieuwe vingerafdruk op de telefoon. Als Jeedom wordt gebruikt, vervangen ook de kopie van het publieke certificaat. Beperk de lokale firewall aan verwachte klanten. Nooit deze poort van het internet omleiden. In geval van problemen, het oude paar en `studio.env` samen te herstellen, dan de brug opnieuw opstarten.

### Netwerk en HTTPS-toegang

Gebruik `NBX_BIND=auto` in plaats van een vast adres om zonder wifi te starten. Studio volgt de privé-IPv4-adressen van actieve ethernet- en wifi-adapters, ook als het adres verandert. Behoud de beperkingen van `NBX_ALLOW`. Reserveer de adressen en neem ze op in het certificaat. Dit gebeurt niet automatisch.

Installeer `nbx_network.py` naast `nbxweb.py`. Behoud `NBX_BIND` en `NBX_ALLOW`. Neem beide adressen op in het certificaat (voorbeeld: `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`) en bewaar de bestaande namen. Studio verandert het certificaat en de vertrouwensinstellingen van de client niet.

Optioneel bewerken vereist een eenvoudige Debian-configuratie met `ifupdown` en `iproute2`. Maak een kopie van `/etc/network/interfaces` en behoud lokale toegang. Niet-lege ingesloten bestanden en complexe profielen zijn niet bewerkbaar. Gebruik `dhclient` voor de DHCP-metriek en `resolvconf` met ifupdown-integratie voor DNS.

De dienst met verhoogde rechten is standaard uitgeschakeld. Installeer de bestanden met root als eigenaar en controleer de paden in de units voor activering. De adapter met vaste HTTPS-binding is beveiligd. Stop de dienst niet tijdens een proef.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## De machine aanpassen

- **Afstandsbediening**: in `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` en `keyboard_name_filter: flirc` richt zich op de standaard ontvanger. Zoek de exacte naam met `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` als deze module beschikbaar is, of zie `/proc/bus/input/devices`. Voor een andere ontvanger, geef een specifiek deel van zijn naam of een expliciete `keyboard_devices` in plaats van het filter. Neem het algemene toetsenbord niet op. Een ontvanger toegevoegd na het opstarten kan een reboot van de speler vereisen. Zie [Speler → Afstandsbediening](GUIDE.nl.md).
- **Andere media-wortel**: Stel samen `NBX_MEDIA_ROOT` in `studio.env`, `media_root` en de absolute `channels[].path` paden in de YAML, evenals `media_root` van onderhoud. Elke zender moet in eerste instantie een submap aanwijzen. Laat `prefer_usb: false` met profielen USB. Houd dezelfde relatieve boom om de episodes te vinden. Niet selecteren `/` of een persoonlijke map gemaskerd door `ProtectHome`.
- **Spraakbediening**: zie [Google Home en Jeedom](INTEGRATIONS.nl.md). Bestand `voice.env` wordt alleen aan de speler gegeven. Bewaar geen geheimen in YAML of in `studio.env`.
- **Opslag/updates**: Volg de [procedure voor de installatie van de agent](MAINTENANCE.nl.md) om ze te activeren. Het wordt gescheiden van de speler; er worden geen systeemrechten toegekend aan het standaardpaneel. `apt` is uitgeschakeld totdat het beleid het toelaat. De paden en voorbeelden van NAS van de repository zijn niet jouw profielen.
- **Verandering van profiel**: Bewerk `NBX_DISPLAY` in `studio.env`. Door naar `drm` te gaan, installeer `deploy/drm.conf` als `/etc/systemd/system/nostalgiabox.service.d/console.conf`; door het verlaten van `drm`, bewaar en verwijder dit alleen supplement. Gebruik `sudo systemctl daemon-reload` na het veranderen van de eenheid. Herstart `nostalgiabox.service` na elke wijziging in de lokale configuratie van de speler. Het is niet nodig om het opnieuw te starten voor reguliere web edities.

### Optie: Stop bevestigd vanaf een speciale FLIRC

Standaard uitgeschakeld. Voor een USB `20a0:0001` ontvanger die alleen aan de speler is toegewijd, met `keyboard_name_filter: flirc`, een `nostalgiabox.service` service onder gebruiker `nostalgiabox` en zijn private homonieme groep, verlaat `power_off_command: []`. De drive moet behoren tot deze groep, niet de webserver. Tijdens een onderhoudsvenster, sla de bestanden die eerder betrokken zijn, controleren of geen andere toepassing de sleutels van deze ontvanger zou moeten ontvangen, vervolgens installeren van de bestanden van dezelfde versie van de bronnen:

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

Vervang `eventN` door de geïdentificeerde knoop; herhaal voor elke interface van de ontvanger. Op Debian 12, eisen `NBX_IR_DEDICATED=1`, **`nbx-flirc` aanwezig en `power-switch` afwezig bij `CURRENT_TAGS`** (geen geschiedenis `TAGS` ). De regel behoudt een expliciet label: met udev 252 kan het laatste label worden verwijderd zonder het te vervangen. Controleer of de descriptoren van `systemd-logind` in `/proc` niet meer wijzen naar deze FLIRC, en dat de knoppen in het geval niet zijn veranderd. Als een control faalt, activeer dan de stop niet en probeer de Power key niet. Verander het algemene logindgedrag niet.

De aanvulling start de socket met de drive. Alleen het hoofdproces, gecontroleerd door UID en PID, kan vragen om te stoppen. Na het openen van de ontvanger stuurt de drive alleen `CHECK`. Controleer het logboek en **Speler → Afstandsbediening**; de bevestiging is uitgeschakeld zonder enige nuttige video-uitvoer of als de control mislukt. Nooit valideren van de werkelijke uitschakeling op afstand zonder middel van opnieuw inschakelen van de machine. Om uit te schakelen, `99-ir-power.conf` verwijderen, herladen systemd, herstart de drive uit het programma dan `nbx-power.socket` stoppen. Houd de regel zolang de FLIRC wordt gebruikt om niet de sleutel te maken om te login.

## Acceptatietests

Controleer bij een testdoel de start zonder NAS, de HDMI, het geluid en de toetsen, dan het zappen, vastleggen en hervatten van twee zenders na herstart. Controleer apart de terugkeer van opslag en de weigering van andere klanten. Op een VM zonder uitvoer, valideren van de JPEG en de API zonder te concluderen dat output HDMI werkt. Test niet de werkelijke updates op een productiesysteem zonder back-up en afsluiten venster.

Controles van een geïsoleerde ontwikkeling kopie, **zonder privileges**:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

Om SDK-tests in te voegen, voeg extra `voice` toe met Python 3.10+. Om schermen te reproduceren, Playwright in de venv dan Chroom te installeren, of `CHROME` te voorzien van het Chrome-pad geïnstalleerd en Chroom-installatie over te slaan. Gebruik een privé tijdelijke map en **kort** voor Unix-sockets. Deze commando's gebruiken lokaal gegenereerde inhoud, niet je video's:

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

De browser recept oefeningen API HTTPS, mpv zonder scherm en JPEG downloaden. Het IR-signaal wordt gesimuleerd; het tv-menu vangt afkomstig van de weergave van de speler. Geen installatie, `apt-get upgrade`, externe flitser, Google-account call of hardware implementatie wordt gemaakt.

## Bronnen

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable