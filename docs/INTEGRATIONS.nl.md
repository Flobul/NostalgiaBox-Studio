# Google Home en Jeedom

[Français](INTEGRATIONS.md) · [English](INTEGRATIONS.en.md) · [Deutsch](INTEGRATIONS.de.md) · [Italiano](INTEGRATIONS.it.md) · [Español](INTEGRATIONS.es.md) · [Português](INTEGRATIONS.pt.md) · **Nederlands**

> Automatische vertaling. Controleer het Franse origineel voordat je beheeropdrachten uitvoert. De afbeeldingen tonen de Franse interface.

[Gids](GUIDE.nl.md) · [Installatie](INSTALLATION.nl.md) · [Onderhoud](MAINTENANCE.nl.md)

Beide integraties zijn onafhankelijk. Het webpaneel, de lokale mappen en afstandsbediening werken zonder hen. Een spraakvolgorde of Jeedom regelt de **speler**, niet de voeding sector van het scherm.

## Google Home via Sinric Pro

**Wat er uit het netwerk komt.** L-optie, aanvankelijk uitgeschakeld, opent een verbinding met de Sinric Pro dienst. Het is niet voorzien van microfoon of lokale spraakherkenning. Er is geen boxpoort geopend op het internet. De gekozen SDK is `sinricpro` 6.0.0 (minimum Python 3.10). [6]

1. In Sinric Pro, maak een **TV** apparaat en geef het een aparte naam, bijvoorbeeld "Retro TV." Neem je ID en de twee sleutels van de applicatie. Deze waarden niet publiceren.
2. Op de machine die Studio draait, controleer de tolk en installeer vervolgens de stemextensie onder het account van de speler, vanaf de vertrouwde kopie. Doe het tijdens een geplande stop, niet midden in een afspelen.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. Op de speler, maak of bewerk `/etc/nostalgiabox/voice.env` met een lokale editor, eigenaar `root:root`, rechten `0600`. Vervang de drie waarden in het bestand, niet in de opdrachtregel. Kopieer geen sleutels in de browser, logs of Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Lanceer `sudo systemctl restart nostalgiabox.service` om de omgeving opnieuw te lezen. Controleer in **Systeem → Integraties** **Google Home via Sinric Pro** → **Tv-opties toepassen** → bevestig de externe verbinding. **Tv-opties opnieuw laden** moet dan "verbonden" aangeven.
5. Voeg in Google Home een compatibel apparaat van Google Home derden toe, zoek naar **Sinric Pro**, kom overeen met hetzelfde account en plaats de TV in de juiste ruimte. De titels van de toepassing variëren naar gelang van de versie.[4][11]
6. Begin met een controleerbare opdracht: ‘Zet het volume van Retro TV op 20 procent.’ Controleer het resultaat onder **Zappen**. Test daarna stand-by en opnieuw inschakelen. Welke formuleringen en zenderopdrachten werken, hangt af van de dienst en de taal.

De brug omvat stap/zicht, absolute niveau en volumevariatie, doofheid, **op nummer** kanaal en relatieve beweging tussen kanalen. Een volume of kanaalvolgorde maakt de TV niet wakker. De ontvangen acties worden gefilterd en verwerkt in de spelerlus; er wordt geen onderhoudsopdracht getoond. Een lokaal succes van de SDK getuigt niet van de associatie van uw account.

| Indicatie | Verificatie |
| --- | --- |
| Te verstrekken sleutels | Nauwkeurige namen, correcte apparaat ID, bestandsrechten; herstart station na wijziging. |
| Module om te installeren | Controleer Python en invoer in `/opt/nostalgiabox/.venv`, niet in Python terminal. |
| Verbinding in uitvoering of onmogelijk | Check out verbinding, tijd, certificaten en service status. Correcte oorzaak, uitschakelen en reactiveren optie. |
| Verbonden maar geen actie | Controleer het huis, de kamer, bijbehorende rekening en kanaalnummer. Probeer het eerst vanuit de app. |

**Uitschakelen**: Controleer de optie uit en ga van toepassing. Voor een permanente intrekking, ontkoppel de service bij Google, verwijder de speciale sleutels van Sinric Pro en verwijder de waarden uit het lokale bestand voordat u opnieuw start. De speler's account heeft toegang tot de spraaktoetsen in het geheugen: n-allow alleen een geverifieerde vork om deze code uit te voeren.

## Jeedom: lokale afstandsbediening

De [PHP-client](../integrations/jeedom/NostalgiaBox.php) gebruikt PHP 7.4 of hoger met cURL en JSON. Het stuurt HTTPS lokale vragen: `GET /api/state` leest de staat, `POST /api/command` handelt op de afspeellijst. Geen nood aan Google Home noch om een internetpoort te openen.

### Op de mini-PC die de video's leest

1. `NBX_ALLOW` is de lijst van **bronnen** adressen die door `nbxweb` dienst zijn toegestaan. Dit is noch een sleutel, noch een veld dat in Jeedom moet worden aangemaakt. Als het Jeedom adres al is gedekt, verander dan niets. Anders, houd bestaande vermeldingen en voeg alleen de IPv4 gevolgd door `/32` (bijv. `,192.0.2.21/32`) in de actieve configuratie van de dienst. Afhankelijk van de installatie: `/etc/nostalgiabox/studio.env` of een `nbxweb.service` supplement als `90-lan-access.conf`. Na een wijziging van de eenheid, herladen systemd; alleen opnieuw opstarten `nbxweb` indien nodig.
2. **Pilootsleutel** behoort toe aan de speler. Dit is geen API Jeedom sleutel, noch Studio administratie sleutel, noch een associatie code. Om de daadwerkelijk gebruikte paden te identificeren, zonder de geheimen te tonen:

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

Regel `LoadCredential=automation:` geeft het bestand aan dat moet worden gekopieerd. Voorbeeld: `/etc/nbxweb/jeedom.token` op een bestaande faciliteit, `/etc/nostalgiabox/automation` op een standaard installatie. Maak geen tweede. Lijn `cert:` geeft certificaat **publiek** aan.

### Op server Jeedom

1. In **Studio → Systeem → Integraties → Lokale API**, kies **Jeedom-kit downloaden** met admin toegang. De ZIP bevat `NostalgiaBox.php` en `NostalgiaBox.crt`, zonder geheim. Buiten de interface, de client is ook in `integrations/jeedom/` **binnen archief Studio**. Nooit kopieer de HTTPS privé sleutel.
2. Maak `/etc/jeedom/nostalgiabox/` op de Jeedom server, uit de web root. Maak beide bestanden los. Vergelijk de publieke afdruk op beide machines met `openssl x509 -in FICHIER -noout -fingerprint -sha256` door `FICHIER` aan te passen.
3. Breng het stuurprogramma bestand apart door SSH, onder de naam `/etc/jeedom/nostalgiabox/automation`, zonder uitbreiding. Reserveer de lezing ervan aan de beheerder en aan de PHP Jeedom account (bijv. root eigenaar, dedicated PHP groep, map `0750`, sleutel `0640`). Plak de inhoud niet in een script, URL of journaal.
4. Probeer eerst alleen te lezen in een **zonder PHP-tag** scenario code blok. Vervang het adres door de IPv4 van de mini-PC die onder het certificaat valt. De onderstaande code verandert de zender of het volume niet.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` bepaalt met name `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` en `revision`. De mogelijke staten zijn `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` selecteert een bestaande zender van 0 tot 999. `command('volume', 25)` stelt het niveau van de speler van 0 tot 100 en verwijdert de mute-modus.
- `up`, `down`, `last`, `info`, `mute` en `standby` nemen geen enkele waarde. **`mute` en `standby` zijn rockers**: Lees de status voordat u ze stuurt. Op stand-by wordt alleen commando `standby` geaccepteerd.
- In geval van TLS-fout, controleer het adres, de datum en de kopie van het certificaat. Schakel de verificatie niet uit. Na een overschrijding van de vertraging, herlees de status voor elke nieuwe bestelling. Neem de sleutel of de inhoud van de volledige status niet op in de logs.

De `php integrations/jeedom/test.php` controle test de lokale validatie zonder contact op te nemen met de TV. Voor het werkelijke recept, beginnen met `state()` sinds Jeedom voor de eerste kanaalverandering. Een certificaat vernieuwing vereist ook om de kopie te vervangen in Jeedom.

## Bronnen

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
