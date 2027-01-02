# NostalgiaBox Studio · Gebruikershandleiding

[Français](GUIDE.md) · [English](GUIDE.en.md) · [Deutsch](GUIDE.de.md) · [Italiano](GUIDE.it.md) · [Español](GUIDE.es.md) · [Português](GUIDE.pt.md) · **Nederlands**

> Automatische vertaling. Controleer het Franse origineel voordat je beheeropdrachten uitvoert. De afbeeldingen tonen de Franse interface.

Met Studio kan een kanaal een hele map, een selectie van afleveringen of een mix van verschillende collecties afspelen. U kunt een show kiezen met de afstandsbediening, de week voorbereiden vanaf uw telefoon en de afbeelding bedienen zonder voor de tv te staan.

[Studio installeren](INSTALLATION.nl.md) · [Migratie en back-ups](MIGRATION.nl.md) · [Opslag en updates configureren](MAINTENANCE.nl.md) · [Voice control en externe controle](INTEGRATIONS.nl.md)

De afbeeldingen in deze gids zijn geproduceerd met het HTTPS paneel en de TV menu rendering engine, op demonstratie media. IR ontvangst en opslag media worden gesimuleerd. Kanaal titels en sample profielen worden niet opgelegd aan uw installatie.

## 01 · Je eerste zender

**Om te beginnen**, na installatie, plaats een video in `/srv/nostalgiabox/media/Videos/`. De naam `Videos` begint met een hoofdletter en neemt geen enkel accent op zich. De eerste zender is **2**. Het werkt zelfs als je geen NAS of IR ontvanger hebt.

1. Open het HTTPS-adres van de speler. Standaard: `https://127.0.0.1:8443/` op de machine of tunnel beschreven in de installatie. Vanaf de telefoon, gebruik de geautoriseerde IP-box en controleer het certificaat.
2. In de **Interfacetaal** banner, kies **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** of **Português** (Portugal). De eerste keer, Studio maakt gebruik van de browser taal, met inbegrip van de regionale varianten, of Engels als het niet wordt aangeboden. Uw keuze wordt opgeslagen in deze browser als lokale opslag is toegestaan. Vertalingen zijn geïntegreerd met Studio, inclusief onderhoud degenen. Deze keuze verandert niet de menu's op de tv, audio tracks of ondertitels. Voer sleutel **admin** in **Toegangssleutel**, kies dan **Aanmelden**. De sleutel blijft in dit tabblad: een volledige update van de pagina of een loskoppeling van de pagina.
3. In **Bibliotheek → Scannen**, kies **Mappen vernieuwen** en wacht tot het einde van de zoekopdracht. Controleer het bestand in **Programmering → Zenders → Alle video’s**, kies dan **Concept opslaan**. Als uw media elders zijn, vervang dan de map van deze eerste zender in plaats van een lege zender.
4. In **Live**, kies kanaal 2. Controleer het geluid, dan **Beeld vastleggen**. Een eerste JPEG bevestigt dat de speler de video decodeert, niet dat kabel HDMI of luidsprekers werken.

**Live** opent vanaf het moment van de verbinding. Kies met de administratie toegang, kies een categorie in de banner: **Live**, **Programmering**, **Bibliotheek**, **Speler** of **Systeem**. De eerste pagina van de categorie opent en de andere pagina's verschijnen net onder. De sleutelbediening geeft alleen toegang tot de afstandsbediening.

**Een instelling zoeken**, typ bijvoorbeeld `luminosite` in de zoekbalk rechts van de categorieën. Hiermee kunt u een pagina of instelling van een rubriek vinden. Selecteer het resultaat om direct toegang te krijgen tot de cursor; Enter kiest het eerste resultaat en Escape sluit de lijst. In **Bibliotheek → Catalogus** wordt een aparte zoekopdracht gemaakt voor video's, zelfs die welke niet aan een zender zijn toegewezen.

| Omschrijving | Pagina’s |
| --- | --- |
| Live | Zappen |
| Programmering | Kanalen, schema's, TV-raster, omroep |
| Bibliotheek | Catalogus, Geschiedenis, Analyse, Opslag |
| Speler | Lezen, Geluid en Ondertiteling, Afbeelding, TV Weergave, Afstandsbediening, Kijk |
| Systeem | Toegang, integraties, updates, informatie, back-up |

**Waar moet ik opnemen?** Kanalen, schema's en instellingen delen een concept. De lijst van gewijzigde pagina's blijft zichtbaar tijdens het bladeren. **Concept opslaan** past de set toe, **Concept opnieuw laden** geeft wijzigingen op al deze pagina's na bevestiging af. TV-opties hebben hun eigen knoppen, sleutels worden één voor één opgeslagen en zapping commando's zijn onmiddellijk. Er wordt geen onderhoud gestart bij het opnemen van het ontwerp.

De taalkeuze blijft vóór het aanmelden en op elk tabblad bovenaan zichtbaar. Meld je af om de toegangssleutel te wijzigen.

### Taal van de tv-menu’s

De tv-menu’s hebben een eigen taalinstelling. Voer op de speler `sudo systemctl edit nostalgiabox.service` uit en voeg de volgende regels toe in het bewerkbare gedeelte:

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Vervang `de` door de gewenste code: `fr`, `en`, `de`, `es`, `it`, `nl` of `pt`. Frans wordt standaard gebruikt. Sla dan na het afspelen `sudo systemctl restart nostalgiabox.service` op. Dit commando onderbreekt het afspelen. Uw tekenreeksnamen en bestanden worden niet vertaald.

**Mobiel**, open de keuzetoets links van de zoekopdracht om de categorie te wijzigen. Eindig met **Afmelden** op een gedeeld apparaat.

![Tv-opties op een telefoonscherm](images/mobile.png)

### Een browser koppelen zonder een sleutel in te voeren

**Geen afstandsbediening.** Laat de tv aanstaan op de ingang van de speler. De speler mag in de afspeelmodus of in stand-by staan. Sluit de tv-menu’s. Kies op de HTTPS-aanmeldpagina **Beheer** (alle instellingen) of **Afstandsbediening** (alleen bediening), gevolgd door **Code op tv tonen**. De zes cijfers zijn alleen op de tv zichtbaar, gedurende **5 seconden**. Voer op hetzelfde apparaat de code en een browsernaam in en klik op **Koppelen**. Je hebt **2 minuten** en maximaal vijf pogingen. Een nieuwe aanvraag vervangt de vorige code. Er kunnen maximaal drie codes per minuut verschijnen. Deel deze code nooit. Heb je geen code aangevraagd? Vul dan niets in.

**Alternatief zonder OK-knop**: Laat de tv aanstaan en zet de **speler** op stand-by. Houd **Dempen** drie seconden vast, en laat deze los. Kies de rol met **P+ / P−** en start opnieuw de lange ondersteuning om de code weer te geven. Als u **Info** als sneltoets hebt gekozen, gebruik dan deze sleutel in plaats van Muet. Als de snelkoppeling uitgeschakeld is, gebruik dan OK.

Bij het afspelen, sluit de tv-menu's en wacht tot het kanaal is ingevoerd. Op de fysieke afstandsbediening, drukt u op **OK**. Kies **Afstandsbediening** of **Beheer** met de pijlen of **P+ / P−**. Op dezelfde afstandsbediening, bevestig met **OK** of houd de aangegeven sleutel drie seconden en vervolgens los. Een korte druk op de laatste annuleert de keuze. In Studio, in HTTPS, geef een naam aan de browser (bijv. "tablet van de woonkamer") en voer de zescijferige code weergegeven op de tv. Deze naam wordt alleen gebruikt om een toegang te herkennen en in te trekken, niet te loggen. Kies **Koppelen**. De code kan slechts eenmaal worden gebruikt voor twee minuten. Alleen de fysieke afstandsbediening opent de intrekkingsmenu op de tv.

De browser behoudt zijn toegang tot maximaal 90 dagen. Op een gedeeld apparaat sluit u de sessie na gebruik af. Om een toegang te verwijderen, opent u **Systeem → Toegang → Gekoppelde browsers**. In geval van verlies van toegang kunt u alle browsers uit hetzelfde fysieke menu herroepen en vervolgens een nieuwe associëren. Bestaande sleutels en administratie SSH zijn onafhankelijk van deze associatie.

## 02 · Zappen en schermafbeeldingen maken

Klik op een kanaal of gebruik **P − / P +**. De **Terug** knop tussenin herinnert het laatste kanaal. **Tv-info** geeft de informatie op de TV, in tegenstelling tot de **Systeem → Informatie** tab die ze in de browser. Stel het volume met de cursor of gebruik **Dempen**. **Stand-by** en het alarm gaat over de speler, niet de hele machine.

**Tv-navigatie** regelt de menu's die op de tv worden weergegeven. Activeer eerst hun opties. De pijlen verplaatsen de selectie, **OK** geldig, **Terug** in dit pad sluit het menu of keert terug naar het vorige niveau.

**Tv-beeld** is beschikbaar op twee locaties: **Live** en **Systeem → Updates**. Klik op **Beeld vastleggen**, dan **JPEG downloaden**. De legende specificeert de tijd en modus: het spelervenster als de uitvoer het toelaat, zo niet video alleen, zonder de menu's. De foto wordt bewaard in 1.280 × 720 pixels. Het wordt bewaard in de browsersessie, niet gearchiveerd op de speler. Het gedownloade bestand blijft op uw apparaat.

Het is geen live-uitzending of een kopie van het Linux bureau. Op stand-by of zonder een programma, wordt gevangenneming geweigerd. Wacht even tussen twee aanvragen. De sleutel van de piloot staat geen opname toe.

![Zapper, navigatiepad en afbeelding genomen in mpv](images/zapper.png)

## 03 · Meerdere mappen kiezen

**Voorbeeld: voeg een verzameling toe die nog niet aan een zender is toegewezen.** Kopieer de video's naar `Archives/Voyages` onder de root van de mediabibliotheek of mount de ondersteuning van **Bibliotheek → Opslag**. Maak het ontwerp af, kies dan **Bibliotheek → Scannen → Mappen vernieuwen**. Zodra de zoekopdracht is voltooid, open **Programmering → Zenders**.

1. Kies de zender in **Zender bewerken**, of maak er een met **+ Zender**. Het nummer moet uniek zijn tussen 0 en 999. De naam is beperkt tot 36 tekens.
2. Onder **Zendermappen**, open **› Archieven** en dan **› Reizen**. Het pad, submappen, het aantal video's en maximaal acht tracks verschijnen. **↑ Eén niveau hoger** keert terug naar de ouder.
3. **Vervangen** gebruikt de geopende map als enige bron. Om anderen te houden, ga naar één niveau en klik op **+ Toevoegen** naast `Voyages`. Het kruis van een map verwijdert deze bron zonder bestanden te verwijderen.
4. Controleer de relevante afleveringen en schema's voordat u een opname bevestigt. **Concept opslaan** past het nieuwe raster toe. Een nieuwe lezing van de configuratie bevestigt de opname.

Tot **16 mappen per zender** en **32 kanalen**. Het zelfde pad aanwezig onder twee geneste selecties wordt slechts één keer geteld in het kanaal. De browser loopt door de opgegeven media root, niet de telefoonschijf of het gehele systeem Linux. Symbolische links, verborgen elementen en `_breaks` zijn geen kanaalbronnen. Alleen mappen die de speler kan bladeren verschijnen: een privé directory van NAS of de systeemmap `lost+found` van een schijf mag niet verhinderen dat de rest van de mediabibliotheek te zien.

**Wat als de plaat ergens anders is?** Voor een volume of een NAS, declareer een nieuw [opslag](MAINTENANCE.nl.md) profiel en mount het. Om de hele lokale mediabibliotheek te verplaatsen, volg "Other Media Root" in [Installatie](INSTALLATION.nl.md). De map-selector verplaatst of kopieert de bestanden niet.

![Twee bronnen op het Horizons kanaal: Horizons map en Archief/Reizen submap](images/programmes.png)

## 04 · Episodes, lijsten en gemengde kanalen

**Enige afleveringen of vaste lijst?** Zolang de selectie leeg is, maakt het kanaal gebruik van alle in aanmerking komende video's van de mappen. De eerste klik op **Toevoegen** in de afleveringenlijst gaat door handmatige selectie. Het is anders dan **+ Toevoegen** in de mapverkenner.

- Zoek een titel, voeg toe, en gebruik dan **↑** en **↓** om het te verplaatsen. Kies **Op volgorde** om deze lijst te volgen; **Willekeurige volgorde** mengt afleveringen. Handmatige selectie accepteert maximaal 1.000 afleveringen per zender.
- **Verwijderen** verwijdert de titel uit de lijst, nooit het bestand. Verwijder de laatste titel of kies **Alle mappen gebruiken** keert terug naar de automatische selectie. **Zender verwijderen** verwijdert ook de schema's na bevestiging, zonder de video's te verwijderen.
- Open **Uitsluitingsfilters** om seizoenen (`1, 3`) of patronen (`*bonus* ; *bande-annonce*`) te negeren. Houd ten minste één video bruikbaar per kanaal. Controleer of formaten en recursies in **Bibliotheek → Scannen** een gekozen titel niet uitsluiten.
- Om **Afspelen** te starten, maak de editie af, maak de speler zo nodig wakker en kies een aflevering uit het opgeslagen raster. Bevestig: de titel herstart vanaf het begin op de tv.

**Maak een mengsel in twee minuten**

1. In **Programmering → Zenders**, controleer **Mixzenders maken**, dan **Tv-opties toepassen**. Verzamel de gewenste mappen op de bron zender.
2. In **Mixzenders**, typ het voorvoegsel, bijvoorbeeld `Mix`, en vervolgens het aantal nieuwe kanalen. Kies **Concept genereren**. De wizard verspreidt de video's van de mappen, niet alleen de handmatige selectie van de bron zender.
3. Controleer de voorgestelde zenders, nummers en titels, dan **Concept opslaan**. De wizard overschrijft de originele zender niet. Een niet opgenomen concept kan worden opgegeven met **Concept opnieuw laden**.

De generator accepteert van 1 tot 16 nieuwe kanalen binnen de grenzen van de beschikbare zitplaatsen, ten minste één video per kanaal en een totaal van 4.000 titels per generatie. De geproduceerde lijsten zijn vast. Een nieuwe video wordt niet ingevoerd zonder een nieuwe selectie. Schakel de wizard niet verwijderen van de aangemaakte kanalen.

### Slimme mediabibliotheek · 1.6.0

Kies in de **Catalogus** voor **Activeren en analyseren**. De lokale analyse werkt bij volgende indexeringen en na een herstart. Schakel uit om het lezen te stoppen zonder resultaten te wissen. Originelen blijven ongewijzigd. SHA-256 vergelijkt de volledige inhoud van even grote bestanden. Start de eerste analyse op een rustig moment. Meldingen van `ffprobe` vervangen geen volledige decodering. Ontbrekende afleveringen worden afgeleid tot het laatst bekende nummer, niet tot het einde van het seizoen.

Open de details om sporen te bekijken en tags, collecties, poster, banner of achtergrond toe te voegen (JPEG tot 64 KiB per afbeelding). Alle afbeeldingen delen de lokale cache. Geef gecombineerde filters een naam voor hergebruik. Bij herkende introhoofdstukken en ingeschakelde afspeelbediening biedt de webafstandsbediening **Intro overslaan** aan. Handmatige tijden in seconden hebben voorrang. Overslaan gebeurt nooit automatisch.

Combineer onder **Zenders → Dynamische zender** bijvoorbeeld Animatie met de jaren 1990 tot 1999. Bekijk het voorbeeld vóór uitsluitingen, pas de regel toe en sla het concept op. De regel vervangt de vaste selectie. Schakel automatisch zoeken naar nieuwe video’s in. De toevoegingsdatum is de eerste indexering vanaf 1.6.0. De taal gebruikt de geanalyseerde spoorcode en Onbekeken gebruikt de geschiedenis.

## 05 · De week plannen

**Voorbeeld: de eerste aflevering op zaterdag en zondag om 10.30 uur.** In **Programmering → Uitzendschema**, klik op **+ Tijdvak**, set **Begintijd** tot `10:30`, kies **Weekend**, zender en titel in **Programma**. Eindig met **Concept opslaan**. U kunt ook elke dag controleren of van toepassing **Ma–vr** of **Elke dag**.

**Zender volgen** gebruikt de afspeelmodus van de zender. Een gekozen aflevering begint vooraan. Het schema gebruikt de lokale tijd van de speler en haalt deze niet uit stand-by. Zonder eindtijd ligt alleen het begin vast. Met een eindtijd, ook na middernacht, kunt u op tijd stoppen of de video laten uitspelen. Een trailer van dezelfde zender kan vooraf worden afgespeeld als de duur bekend is. Passende lokale tussenfilmpjes kunnen gaten van maximaal vijf minuten vullen.

U kunt 96 tijden plannen. Sleep een programma naar een uur of selecteer het met het toetsenbord of door het aan te raken om de minuten in te stellen. Een terugkerende dag verplaatsen geldt voor elke week. Een specifieke datum vervangt overlappende herhalingen, behalve vergrendelde. Twee eenmalige uitzendingen of twee herhalingen mogen elkaar ook op verschillende zenders niet overlappen. Ontgrendel en sla op voordat u een vergrendeld tijdvak wijzigt of verwijdert.

Kopieer in de conceptgenerator een dag of week of plan een automatische week, thema-avond, marathon, feestdagen of seizoensafleveringen. Controleer de datums en titels in het voorbeeld, voeg ze toe aan het concept en sla op. Een marathon volgt de zendervolgorde, een thema-avond de selectievolgorde.

![Een weekend afspraak in de typische week](images/horaires.png)

### Bekijk het raster en vind een aflevering

Kies bij **Programmering → Tv-schema** een van de komende 14 dagen en blader in stappen van drie uur. **Nu** toont de huidige tijd. Kies voor één zender 7 of 14 dagen en **Exporteren als XMLTV**. Het bestand begint nu, niet op de getoonde dag. Probeer 7 dagen als de prognose onvolledig is.

Selecteer een programma om de opname onder het raster te tonen, met de afbeelding en samenvatting beschikbaar. De slots te kort voor een knop zijn in menu **Programmering** onder de naam van het kanaal. De naam van het kanaal en **Zender bekijken** kunt u zap onmiddellijk, zonder het plannen van een afspraak.

**≈** geeft een schatting aan. Bij **◆** is de bekende duur van de onderbreking meegerekend. Pauzes, zenderwissels en nieuwe metingen kunnen het schema verschuiven. Met ingeschakelde geschiedenis kunt u uitgezonden titels die nog beschikbaar zijn vanaf het begin bekijken. **Terug naar live-tv** houdt rekening met de verstreken tijd. Als u de geschiedenis wist, verdwijnt ook deze lijst, niet de video’s.

![Demonstratie TV Net in Chrome met lokale test video's](images/epg.png)

Zoeken op de banner accepteert meerdere woorden zonder accenten, bijvoorbeeld `depart planetes`. Het groepeert pagina's en instellingen, kanalen op nummer of naam, huidige programma's en video's. Een videoresultaat opent zijn bestand; een zender resultaat kunt u zap.

### De diffusie configureren

Met admin toegang, open **Programmering → Uitzendinstellingen**. Kies het tekenreeksnummer voor rotatie, knipsels en logo. Het afspelen, geschiedenis en scherm tijd commando's hebben betrekking op de hele speler. Gebruik **Uitzendinstellingen opslaan**: deze instellingen zijn geen onderdeel van de zender ontwerp. Verzenden en verwijderen van het logo zijn onmiddellijk.

**Chronologische volgorde** completeert elke serie voordat u verder gaat naar de volgende. Voorbeeld: A S01E02 → A S01E10 → A S02E01 → B S01E01. Voor films gebruikt de ranking de namen van mappen en bestanden (2 vóór 10), niet de releasedatum TMDB. Deze modus negeert de prioriteit van ongeziene, zonder de geschiedenis te verwijderen. Het zet de weergave niet terug naar nul.

**Bestaande volgorde** houdt het vorige gedrag. **Elke ronde opnieuw schudden** verandert de mix bij elke cyclus. **Evenwichtige rotatie** vervangt de serie, **In blokken** kanalen verschillende afleveringen van dezelfde serie, **Verweven chronologie** interlaces de serie door na het seizoen en aflevering nummers. **Herhalingen vermijden** ruimte herhalingen binnen de limiet van de beschikbare bestanden. Behalve in strikte volgorde of chronologisch, met actieve geschiedenis, **Voorrang voor niet-bekeken afleveringen** geeft prioriteit aan de afleveringen nog te ontdekken.

Het frame onder **Rotatie** toont maximaal acht titels van de zender met hun nummer in de oorspronkelijke lijst. Dit is niet de positie van de directe: zie **Tv-schema** voor schema's. De instelling **Zendervormgeving** toont de naam of PNG van de zender met de geselecteerde positie en dekking. Probeer in **Afspelen en voortgang bijhouden** sprongen, audio offset en hervat op een voorbeeld op 12 min 30. Voorbeeld verandert de afspeelopdracht niet. Uploaden en verwijderen van de PNG zijn onmiddellijk.

![Overzichten van rotatie, verband en herstel in Chrome](images/policies.png)

De volgende opties zijn uitgeschakeld aan het begin. Activeer alleen degenen die u interesseren:

- **Aangepaste onderbrekingen**: Laat de clips vallen in `_breaks` of de submappen, en update vervolgens de bibliotheek. Kies de map, frequentie in afleveringen, jingles, maximum aantal clips en duur. Het minimum is een doel volgens de beschikbare clips en hun bekende duur; het maximum onderbreekt het knippen. Zonder aanpassing blijft de algemene instelling van toepassing tenzij u **Algemene intermezzo’s op deze zender negeren** checkt.
- **Logo of naam tonen**: Kies de hoek en de dekking. Zonder PNG-logo (maximale 640 × 360, ongeveer 67 KB) dient de naam van het kanaal als verband.
- **Afspeelbediening**: Sinds **Live**, pauzeer, hervat, beweeg of stap terug van het geselecteerde aantal seconden, herhaal of wijzig de aflevering. De audioverschuiving wordt opgeslagen in milliseconden. Pas de sleutels van uw keuze aan in **Speler → Afstandsbediening**; de bestaande associaties veranderen niet automatisch. In streaming, keert u terug naar een kanaal voegt zich bij de directe.
- **Lokale kijkgeschiedenis en hervatten**: Zoek de afleveringen gestart in **Live → Verder kijken**. **Bibliotheek → Geschiedenis** presenteert de progressie, data en statistieken per serie en zender. Markeer een episode gezien of niet gezien, of wissen geschiedenis. Schakel tracking niet wissen reeds opgenomen gegevens.
- **Kijktijd beperken**: Stel de minuten en de week en het weekend toegestane reeksen afzonderlijk, op de lokale tijd van de speler. Voorbeeld: `08:00-11:00,16:30-20:00`. Stel de reset en waarschuwing. Breken, sprongen en interludes niet verbruiken het budget. Na afloop, de speler zal stand-by, mogelijk aan het einde van de aflevering gestart. De resterende tijd is zichtbaar in **Live**. De 15 of 60 minuten vrijstellingen zijn tijdelijk en te annuleren in **Uitzendinstellingen**.

**Vormgeving per zender.** Kies Vintage 70, VHS 80, TV 90, Satelliet 2000, Modern of Aangepast. Het voorbeeld wijzigt de uitzending niet. Kies een lettertype en kleur of gebruik seizoenskleuren. Schakel het logo in om de PNG of naam te laten pulseren. De balk verschijnt bij het zappen en via Info. Als de duur bekend is, wordt het volgende programma in de laatste 30 seconden aangekondigd.

Het openingsfilmpje uit `_breaks` duurt bij het inschakelen van de zender maximaal 15 seconden. De veegbeweging en het zoeken naar een frequentie zijn visuele effecten. Kies bij gebrek aan programma’s het testbeeld of het eindscherm met een tekst van maximaal 48 tekens. Schakel het thema uit voor de normale weergave.

Kies na de scan een video- of audiobestand (WAV, MP3, FLAC, M4A, OGG) uit `_breaks` als opening. Audiobestanden worden niet automatisch tijdens pauzes afgespeeld.

## 06 · De 12 tv-opties inschakelen

Allen zijn **Uitgeschakeld bij het begin**. Controleer een functie om het effect op het doel te zien. **Getoond voorbeeld** kunt u de aangevinkte opties te vergelijken of terug te keren naar **Alleen testbeeld**. De programma's zijn fictief: de preview heeft geen controle over de tv en sluit de spraakdienst niet aan.

**Tv-opties toepassen** activeert zonder alle in behandeling zijnde keuzes te herstarten, inclusief die van de andere pagina's die in de bevestiging zijn aangegeven. Ze worden bewaard door de pagina te wijzigen en blijven onafhankelijk van het ontwerp. **Tv-opties opnieuw laden** laat toe om ze na bevestiging te verlaten. Deze knop herleest ook de status van de stem.

| Optie | Pagina aanpassen | Gebruik |
| --- | --- | --- |
| Geïllustreerde gids | Speler → TV-weergave | 4 of 6 zenders per pagina, met of zonder samenvatting van het gekozen programma. |
| Mozaïek | Speler → TV-weergave | 4 of 6 lokale afbeeldingen per pagina met de zendernaam of programmatitel. Dit zijn geen gelijktijdige videostreams. |
| Teletekst | Speler → TV-weergave | Klassiek of amberkleurig, met normale of grote tekst. Met ↑ ↓ kies je een zender, met ← → blader je door de samenvattingen van het huidige en volgende programma. |
| Nu op tv | Speler → TV-weergave | **Nu** of `KEY_EPG`: programma van elk kanaal. |
| Volgend programma tonen bij het zappen | Speler → TV-weergave | Automatische infobalk met huidige en volgende titel. |
| Afleveringen kiezen op tv | Speler → TV-weergave | **Afleveringen** of `KEY_F2`: keuze in het puntige kanaal. |
| Reclame en jingles | Programma's → Kettingen | Een lokale clip tussen twee afleveringen. |
| Beeldbuisprofielen op afstand | Speler → Afbeelding | **CRT** of `KEY_F3`: verander de weergave tijdelijk. |
| Bedtijdmodus | Speler → Stand-by | **Bedtijd** of `KEY_F6`: stand-by plannen of annuleren. |
| Mixzenders maken | Programma's → Kettingen | Genereer lijsten om te controleren. |
| Nieuwe video’s detecteren | Mediabibliotheek → Analyse | Dubbele automatische wisselcontrole. |
| Spraakbediening op afstand | Systeem → Integraties | Optionele spraakbediening na accountconfiguratie. |

![TV-display: infobalk, volume en instellingen](images/options.png)

## 07 · De geïllustreerde tv-gids openen

Druk in **Live** op **Gids**, of gebruik de toegewezen sleutel op de afstandsbediening. Het menu verschijnt op de tv. Het mozaïek verschijnt direct als de illustraties klaar zijn. Als de eerste weergave groter is dan 350 ms of als de lading mislukt, blijft de gids in tekstmodus totdat het gesloten is om afwisselend tussen de twee presentaties te voorkomen. Sluit en heropenen van de gids om opnieuw te proberen het mozaïek. De knop **Nu** opent een ander beeld: de lijst van programma's per kanaal. De pijlen lopen door het mozaïek, **OK** opent het kanaal. Om de afleveringen zonder rits te bekijken, plaatst u op de tegel en drukt u op **Afleveringen**. Het menu sluit na ongeveer een minuut zonder interactie.

Elke weergave heeft eigen instellingen en een voorbeeld, ook als ze uit staat. Na het toepassen doorloopt **Gids** (`KEY_HOME`) alleen de ingeschakelde weergaven in de volgorde hierboven en sluit daarna het menu.

Het mozaïek past de grootte van miniaturen aan het aantal zenders: 2 × 2 voor vier, 3 × 2 voor zes. De teller geeft de pagina aan. De details onder de selectie en de voortgangsbalk gebruiken de informatie die beschikbaar is op de speler.

![Voorbeeld Studio berekend met de TV rendering motor en demonstratie miniaturen](images/guide-preview.png)

![Mozaïek TV met illustraties van de zes demonstratiekanalen](images/mosaique.png)

**Zet zijn eigen illustraties.** Place `tile.jpg` of `tile.png` in de buurt van de video, in het seizoens- of seriële bestand. De speler zoekt eerst in de buurt van de aflevering, gaat terug naar de bibliotheek en probeert vervolgens de kanaalmap. Dit maakt het mogelijk om verschillende illustraties op een gemengd kanaal te hebben. Zonder een in aanmerking komend bestand wordt een genummerde miniatuur lokaal geproduceerd.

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

Gebruik bijvoorbeeld een landschapsafbeelding van 1,280 × 720, met het onderwerp in het midden. Oversized afbeeldingen (meer dan 8 Mio, meer dan 8,388,608 pixels of een zijde groter dan 8,192 pixels) en symbolische links worden weggegooid. Er is geen posterdownload nodig.

## 08 · Wat is er nu op tv?

**Nu** toont de lijst van zenders met het huidige programma of degene die u zou vinden door ze te selecteren. De actieve regel geeft het kanaal aan waar u naar kijkt. Met de pijlen kiest u een andere regel en dan **OK** om te zap. Gebruik **Terug** om te sluiten zonder de zender te veranderen.

![Tv-gids voor lopende programma's](images/direct.png)

De gids is opgebouwd uit uw video's. Het is geen radiokanaalgids of een EPG-bestand dat door het internet wordt verstrekt. **Per zender hervatten** vindt het opgeslagen punt. **Gesimuleerde doorlopende uitzending** berekent de uitstoot van de klok; zolang de lengte van een bestand niet is gemeten, is het een schatting.

**Zapping**, activeer **Volgend programma tonen bij het zappen** om de huidige en volgende titels te lezen. Het voorbeeld gebruikt geen aflevering van de willekeurige lijst. Een handmatige wijziging, schema of nieuw raster kan veranderen wat daadwerkelijk zal worden vrijgegeven. Bands zijn onderscheiden van de gids en volumetoetsen.

**Snel problemen oplossen.** Als **Nu** niet reageert, controleer dan of deze specifieke optie is aangevinkt, dat de TV wakker is en dat de overgang is voltooid. In een VM-profiel `headless` wordt de video gedecodeerd zonder een beeldschermoppervlak: de video-opname alleen staat u niet toe om de gids te zien.

## 09 · Selecteer een aflevering op TV

1. Activeer **Afleveringen kiezen op tv**. Sinds normaal afspelen, **Afleveringen** toont de titels van de huidige zender. Vanaf een gids, de knop gebruikt de gemarkeerde zender, zelfs als het niet degene die u kijkt.
2. Ga omhoog of omlaag om een titel te kiezen. Gebruik links of rechts om van de ene pagina naar de andere te gaan als de lijst lang is. **OK** start de gekozen aflevering. **Terug** keert terug naar de oudergids of naar het toneelstuk.
3. Als de speler zegt "Onbeschikbaar Episode," controleer dan de ondersteuning en uitsluitingen. In **Bibliotheek → Scannen**, update de mappen en sla vervolgens op. Een afwezige aflevering wordt niet vervangen door een willekeurig pad.

![Selectie van afleveringen op tv, met actieve titel gemarkeerd](images/episodes.png)

**Reclame en jingles.** Plaats uw korte clips in `_breaks` onder de mediawortel. Controleer na het updaten de clipteller in **Programmering → Zenders**, activeer **Reclame en jingles** en van toepassing. Aan het natuurlijke einde van een aflevering, de intercale speler een clip, dan start de geplande aflevering. De clips passeren op zijn beurt. Er is geen inbrenging bij elke zapping of externe reclame controle. Een geblokkeerde snit is beperkt tot vijf minuten.

**Bedtijdmodus.** Druk op **Bedtijd**. Als er nog hooguit 25 minuten over zijn, gaat de speler aan het einde van de aflevering in stand-by. Anders, of als de duur onbekend is, wacht de speler maximaal 15 minuten. Eindigt het afspelen vanzelf eerder, dan kan stand-by ook eerder ingaan. Druk opnieuw om de timer te annuleren. De timer blijft actief bij het zappen en sluit Linux niet af.

## 10 · Knoppen van de infraroodafstandsbediening instellen

Leren verwijst naar sleutelcodes Linuxdsun **speciale ontvanger** geconfigureerd op de speler, bijvoorbeeld een FLIRC. Het herprogrammeert de ontvanger niet en neemt geen ruwe infraroodsignalen op. Als twee knoppen dezelfde code uitzenden, eerst twee aparte codes in de ontvanger toewijzen.

**Is er een code ontvangen?** Test een bekende sleutel en herstart vervolgens de luisteraar voor de nieuwe knop. Als alleen de knop stil blijft, programmeer het in de FLIRC software op een gratis toetsenbordtoets voordat u opnieuw begint. Om OK te krijgen direct met de standaardinstellingen, selecteert u **Enter** in FLIRC en drukt u op deze knop. Verwijder de rest van de associaties niet. Als geen knop reageert, controleer dan of de ontvanger geopend is. Een toets ontvangen (`KEY_…` of `BTN_…`) zonder actie verschijnt voorlopig in de lijst; het wordt alleen opgeslagen na opname.

**Reageert een knop niet?** Test eerst een werkende knop en dan de nieuwe. Start de detectie voor elke knop apart. Wordt alleen de nieuwe knop niet herkend, selecteer dan in de software van de USB-ontvanger een ongebruikte toetsenbordtoets en druk op de fysieke knop. Kies Enter (`KEY_ENTER`) om te bevestigen. Gebruik de handmatige leermodus en reset de ontvanger niet, zodat bestaande koppelingen behouden blijven. Sluit de ontvanger opnieuw aan, controleer of hij geopend is en start de detectie opnieuw. Een code invoeren in Studio programmeert de ontvanger niet.

**OK / Valideren.** In **Speler → Afstandsbediening**, klik op **Naar een toets luisteren**, druk op een gratis knop, kies **OK / Bevestigen** en klik op **Toets opslaan**. Niet selecteren van de sleutel van het horloge.

**TV gids en vereniging.** Activeer **Geïllustreerde handleiding** in **Speler → Tv-weergave**. In **Speler → Afstandsbediening**, kies **Dempen** (standaard), **Info** of **Uitgeschakeld**, dan **Snelkoppeling opslaan**. Tijdens het afspelen, uit menu 's, houd de knop voor drie seconden en vervolgens los te laten om de gids te openen. Een korte druk op Muet snijdt of herstelt het geluid. Op stand-by, dezelfde lange druk opent de associatie. Op de rolselectie scherm, het valideert de keuze. Als de ontvanger zendt meerdere klikken in plaats van een hold, toewijzen van een gratis knop aan **OK / Bevestigen**.

**Toetstoewijzingen** geeft een regel per erkende code, zelfs zonder aanpassing. « 0 Studio · 0 YAML · 57 standaard betekent dat 57 toetsenbordcodes een standaard actie hebben, geen 57 knoppen zijn gedetecteerd. Infrarood knop → toetsenbord code associaties blijven in de programmeerbare ontvanger. **Codes per actie tonen** maakt het mogelijk ze te groeperen op functie. Het `keyboard_name_filter` filter selecteert de ontvanger; het beschrijft de fysieke knoppen niet. **Studio** krijgt voorrang op `input.key_overrides` (**YAML**), vervolgens op actie **Standaard**. Om een knop te identificeren zonder deze te wijzigen, gebruik **Naar een toets luisteren** en klik niet op **Toets opslaan**.

**In / uit stand-by** pauzeert of hervat de weergave zonder het apparaat uit te schakelen. Zoek op stand-by om de toegewezen knoppen te zien. Als de speler het volume regelt, `power_off_on_min_volume` aanstaat en `power_off_command` leeg is, zet nogmaals drukken op **Volume −** bij volume nul zonder demping ook Studio in stand-by. Een lokaal uitschakelcommando kan dit wijzigen. **Speler afsluiten** sluit Linux niet af.

**Apparaat uitschakelen (optie FLIRC).** Sluit eerst de gids of het mozaïek. Als de kaart de optie biedt om uit te schakelen, houd dan een stand-byknop **3 seconden** ingedrukt en laat los zodra de melding verschijnt. Wacht tot de tv aftelt. Om te bevestigen: **druk binnen 10 seconden kort op dezelfde knop**. Bevestig nooit zonder melding op de tv. Een andere knop of het verstrijken van de tijd annuleert het verzoek. Laat voor een test de tijd verstrijken. Bevestigen kan niet via de webbediening of HDMI-CEC. Kort drukken schakelt normaal de stand-bymodus in of uit. Na volledig uitschakelen moet je het apparaat weer kunnen aanzetten.

1. Open **Speler → Afstandsbediening**. Controleer de status van de ontvanger. Klik op **Naar een toets luisteren** en druk dan eenmaal op de knop in de **15 seconden**. De gevangen toets voert zijn oude actie tijdens het leren niet uit. **Stoppen met luisteren** stopt het verzoek.
2. Controleer **Linux-code**. Bijvoorbeeld, gebruik `KEY_F4` voor een gratis knop. Als de code bekend is, voer het handmatig in. Kies **Tv-actie** → **Geïllustreerde handleiding** en klik op **Toets opslaan**. Ook activeer de bijbehorende optie.
3. Test de knop. In **Toetstoewijzingen**, **Bewerken** hervat de lijn; **Herstellen** verwijdert de maatwerk en maakt de basisfunctie. De actie **Uitschakelen** neutraliseert de sleutel. Opdrachten blijven na het herstarten.

![Voorbeeld van aanpassing van KEY_F4 als geïllustreerde gids](images/telecommande.png)

Afgezien van de menu's, veranderen de pijlen omhoog/omlaag de zender en links/rechts het volume. In een menu verplaatsen ze de selectie. `KEY_OK` en `KEY_ENTER` valideren; `KEY_BACK` keert terug of roept de laatste zender terug. Vermijd `KEY_ESC` en `KEY_Q` uitvoertoetsen voor de huidige functies.

Als **Luisteren** niet beschikbaar is, controleer dan `keyboard_name_filter` of `keyboard_devices`, de accountrechten op de ontvanger en module `evdev`. De ontvangen code verloopt aan de spelerkant na 30 seconden; alleen een expliciet opgenomen opdracht wordt permanent.

**Exporteren** slaat alleen aangepaste opdrachten op van Studio in `nostalgiabox-ir.json`. Het is noch een kopie van de ontvanger, noch een back-up van het YAML-bestand. Voor d-**Importeren**, exporteer uw huidige instellingen. Controleer de voorgestelde wijzigingen: bevestig vervangt Studio opdrachten; een weggelaten sleutel keert terug naar de YAML definitie of standaard.

## 11 · Beeld en CRT-profielen instellen

In **Speler → Beeld**, kies **Zonder beeldbuiseffect · originele kleuren**, **Zacht beeldbuiseffect**, **Arcade**, **VHS-band**, **Zwart-wit**, **35 mm-film**, **Tekenfilm** of **Draagbare tv**. Elk profiel past de effecten en kleuren, zonder het formaat of overgangen aan te raken. De focus is indicatief: de TV verandert alleen na **Concept opslaan**. **Beeld bijsnijden tot 4:3** behoudt de verhoudingen door het toevoegen van banden.

De kromming en hoeken trekken de buis; de wijnstok-maak verduistert de randen. Stel de scanlijnen, RGB fosforen, halo, vervaging, graan en kleur offset afzonderlijk. Vervolgens pas helderheid, contrast, verzadiging, gamma en tint. Voor een onkrachtig apparaat, start zonder effect en geleidelijk aan te monteren. Het uitschakelen van de buis houdt de waarden.

Aan de bovenkant van **Speler → Tv-weergave**, het scherm reageert op lettertype, tekstkleur en volumepunten uitgeschakeld, en halo. Klik op **Balk**, **Volume en melding** of **Zappen** om de duur te testen; nul seconde houdt de blinddoek of het volume weergegeven. **Stilstaand beeld** verenigt de banner en het volume. De gidsen worden gegenereerd met de tv-motor en fictieve programma's. De animatie van de effecten en de teksten blijven simulaties, niet televisie captures.

**Retro lettertypen inbegrepen.** Kies in **Speler → Tv-weergave** een lettertype en vergelijk de banner, nummers en het volume op de offline preview.

- **Arcade en pixels**: Press Start 2P, Silkscreen, Jersey 10 en Tiny5.
- **Terminal en VHS**: VT323 en Share Tech Mono.
- **Generics**: Audiowide, Sneller One en Rubik Mono One.
- **Manuscripten en groovy**: Pacifico, Lobster en Modak.
- **Lijnen, reliëf en contouren**: Monoton, Bungee Inline, Bungee Shade en Bungee Outline.

Het menu biedt alleen lettertypen beschikbaar op de speler. Privé-lettertypen die al herkend zijn blijven bruikbaar. De browser ontvangt previews in afbeelding, nooit lettertypebestanden. Als een geselecteerd privé-lettertype verdwijnt, keert de drive terug naar VT323 aan het opstarten zonder je zenders te verliezen.

De retro lettertypen en hun SIL OFL 1.1 licenties verschijnen in `nostalgiabox/assets/fonts/`. De bestanden komen uit [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), met [statische versie van Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) voor de TV rendering.

In **Speler → Tv-weergave**, kies de **Geen effect**, **Beeldruis** of **Digitale storing** overgang, de duur en het onderhoud van de afbeelding zonder effect. In **Beeld**, **Ook beeldverhouding en overgangen terugzetten** geeft de effecten, kleuren, kaders en overgangen naar hun startwaarde in de ontwerp. Controleer beide pagina's voordat u opslaat.

**Beeldbuisprofielen op afstand** scrolt tijdelijk Soft Tube, VHS, Geen filter dan Studio. Een wijziging in Studio of deactivering van de optie maakt de instelling opgeslagen. Deze snelkoppeling vervangt niet het permanente profiel of audio-uitvoer.

![Afbeelding: focus, voorinstelling, framing en buisfilters](images/image.png)

## 12 · Afspelen, geluid en netwerk instellen

**Speler → Lezen.** Kies de startzender en, in herstelmodus, de mogelijke prioriteit aan de laatst opgeslagen zender. De modi zijn **Per zender hervatten**, **Met tijdverschuiving starten** en **Gesimuleerde doorlopende uitzending**. De minimale en maximale offsets gelden voor nieuwe episodes uit herstel en continue diffusie. In **Programmering → Zenders**, laat het zaad leeg om het mengsel te veranderen bij elke start.

**Speler → Geluid en ondertiteling.** Stel startvolume in, geen volume, uitvoer, voorkeur voor audiotrack en ondertiteling volgens de beschikbare tracks. Test **Automatisch** na het wijzigen van hardware. In **Speler → Stand-by**, het minimale volume horloge vereist extra nul ondersteuning op de afstandsbediening. Een oud lokaal geconfigureerd systeem afsluiten commando kan een prioriteit blijven. Onder **Speler → Tv-weergave**, kies lettertype, kleuren, halo en berichtduur.

**Speler → Lezen.** Pas de cache aan in seconden en zijn geheugenlimiet. De volgende voorbelasting is voor herstel. De herstart na het blokkeren en het reserve-interval worden gescheiden. In **Bibliotheek → Scannen**, **Submappen meenemen** en de uitbreidingen gelden voor alle zenders. Controleer of er geen lege wordt.

**Systeem → Back-ups → Draagbare configuratie.** In het beheer, sla de concept- en tv-opties en kies dan **Instellingen exporteren**. Op de nieuwe speler, bereid de media en ga naar stand-by. Met **Importeren en voorbeeld bekijken**, controleer de kanaalnamen en opties voordat u bevestigt. **Instellingen van vóór de laatste import bekijken** kunt u terugkeren naar pre-import instellingen. Zie [Toepassingsgebied van de overdracht](MIGRATION.nl.md).

![Exporteren en importeren van instellingen Studio](images/backups.png)

**Vorige versie herstellen** annuleert slechts één lokale editie van de kanalen, schema's en instellingen van de speler. Deze bewerking kan het huidige programma wijzigen. Het verandert de software, videobestanden, sleutels, tv-opties of sleutels niet.

![Speler: Opstarten, cache en posities opslaan](images/settings.png)

**Systeem → Netwerk**. Kies als beheerder Ethernet of wifi en vervolgens DHCP of een vast IPv4-adres. Vul voor een vast adres een vrij privé-IP, het subnetmasker en eventueel de gateway en DNS-servers in. De metriek bepaalt de routeprioriteit.

- **Automatische HTTPS-toegang**. Gebruik `NBX_BIND=auto` in plaats van een vast adres om zonder wifi te starten. Studio volgt de privé-IPv4-adressen van actieve ethernet- en wifi-adapters, ook als het adres verandert. Behoud de beperkingen van `NBX_ALLOW`. Reserveer de adressen en neem ze op in het certificaat. Dit gebeurt niet automatisch.
- **Extra HTTPS-toegang**. Bevestig vanaf het hoofdadres een tweede actief privé-IPv4-adres. Reserveer het op de router en controleer het certificaat voor beide adressen. De toegestane clients blijven gelijk. Het hoofdadres blijft nodig bij het starten. De toegang verhuist niet vanzelf mee naar een ander IP.
- **[IPv4](INSTALLATION.nl.md)**. Test buiten het afspelen en houd een andere toegang beschikbaar. Controleer na het opnieuw verbinden het adres en certificaat en bevestig binnen 120 seconden. Zonder bevestiging probeert de dienst de vorige instellingen te herstellen. DHCP kan een ander adres toewijzen.

## 13 · Afspelen en nieuwe video’s volgen

**Systeem → Informatie** ververst elke vijf seconden wanneer het tabblad zichtbaar is. **Vernieuwen** moet onmiddellijk worden gelezen. Bovenaan staat de uitzending en de voortgang ervan tijdens het afspelen. Dit consult maakt de speler niet wakker. Een streepje geeft een niet-beschikbare maat aan, geen nulwaarde.

**Bibliotheek** totaal de afleveringen van de kanalen: een video gedeeld door meerdere kanalen kan meerdere keren tellen. Vergelijk de definitie, formaat, decoderen, bufferen en verloren beelden. Op een netwerkbron die smacks, vergelijk hetzelfde bestand lokaal voor het verhogen van de cache. Beschikbare sensoren zijn afhankelijk van de kaart en het systeem. **Externe koppeling** garandeert niet dat elke NAS reageert; zie **Opslag** voor details.

![Lezen record, zenders, machine, verbindingen en versies](images/information.png)

**Bibliotheek → Scannen → Detectie van nieuwe video's.** Zodra deze optie is ingeschakeld, vergelijkt de speler twee stabiele scans met ongeveer één minuut d'interval voordat u een wijziging toepast. Laat de kopie eindigen. Handmatige lijsten blijven vast en de optie maakt geen zender aan voor elke nieuwe map. Een ontbrekende sharing mag geen huidige zender leegmaken. Als de editor al geopend is, herlaadt u deze nadat u uw concept hebt opgeslagen.

Voor een direct resultaat, voer **Bibliotheek → Scannen → Mappen vernieuwen**, controleer de titels dan **Concept opslaan**. Laat 15 seconden tussen twee verzoeken. De erkende formaten zijn MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG en TS, onder voorbehoud van de d-extension filter en decoder. Plaats de bestanden in een root submap. De catalogus accepteert maximaal 30.000 items die onder de eerste niveau mappen en 16 extra niveaus. Verder, verminderen de root of verspreiden van de collecties voordat de zoekopdracht opnieuw.

### Een film zoeken of corrigeren

In **Bibliotheek → Catalogus** neemt elke video een regel in beslag. De titel, het jaar- en het afleveringsnummer worden afgeleid van de naam indien mogelijk. Uittreksels en resoluties blijven toegankelijk. Filter op jaar, genre of status van het bestand. In **Gegevens → Bestand** kunt u de volledige naam controleren alvorens een correctie te maken. Een correctie is lokaal: het geeft geen nieuwe naam van de video en verandert het schema niet.

Een kaart kan een JPEG-poster ontvangen (tot 64 Kio). Het legen van de postercache bewaart de bestanden en videobestanden. In het geval van niet-beschikbare bron, wordt de laatst bekende catalogus gebruikt voor overleg, niet voor lezen. Studio stelt geen vraagtekens bij TVDB of IMDb.

**Automatische metadata** → **Inschakelen**: Bevestig online zoekopdrachten eenmaal. Er is geen account vereist. De speler verwerkt de video's al geïndexeerd en vervolgens de nieuwe bestanden na analyse, zelfs de browser gesloten. Om toevoegingen zonder interventie te detecteren, activeer ook **Nieuwe video’s detecteren**. De gateway stuurt de afgeleide titel, jaar en aflevering nummer wanneer ze bekend zijn, nooit het volledige pad of video. Een afgeleide titel kan afkomstig zijn van de naam van de map. Het uitschakelen van zoekopdrachten houdt de records en herinnert zich niet een verzoek al partij.

Erkende extracten, offline bronnen en reeds opgeslagen records zijn uitgesloten. Onbepaalde resultaten blijven ongewijzigd; tijdelijke fouten worden opgehaald. Filter **Automatische metadata** onderscheidt automatisch opgenomen resultaten van handmatige correcties. Velden en taal hangen af van de bron. **Onvolledige gegevens** kunt u zien video's ontbreken van de samenvatting of genre. Om een bestand te corrigeren, wijzigen en opslaan: het zal niet worden vervangen door een latere verwerking.

**Bronnen zonder sleutel.** Voor een film, [Wikidata](https://www.wikidata.org/) geeft gestructureerde gegevens in het Frans (CC0), met inbegrip van een vaak korte beschrijving, zonder poster. Voor een aflevering, [TVmaze](https://www.tvmaze.com/) biedt, op beschikbaarheid, de titel, de samenvatting soms in het Engels, de datum, de duur, het genre en een serieposter. Teksten TVmaze worden omgezet in platte tekst en kan worden ingekort; gegevens en aanpassingen zijn onder [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). De referentie van de record geeft de bron aan. Een bekend jaar moet overeenkomen. Anders, slechts één titel van de exacte wedstrijden wordt geaccepteerd. Voor een reeks, ook het seizoen en nummer, bijv. `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` of `Sherlock.S01E02.mp4` aangeven.

**TMDB is facultatief.** Als er een sleutel aanwezig is, probeert Studio eerst TMDB. In de catalogus, **Taal van TMDB-gegevens** definieert de taal van de volgende handleiding en automatische zoekopdrachten voor alle gebruikers van de speler. Frans wordt standaard gebruikt. Bestaande records worden niet herschreven. Om de taal van een bestaand bestand te wijzigen, herstart u een handmatige zoekopdracht en controleer het resultaat voordat u het opslaat. Sommige vertalingen kunnen ontbreken van de provider. Leeftijdsclassificaties blijven Frans. Bovenaan **Catalogus**, open **TMDB · API-sleutel toevoegen**. Met admin toegang, voer de API v3 sleutel of de TMDB token en kies dan **Sleutel opslaan**. De waarde blijft op de schijf en wordt niet meer weergegeven. De registratie controleert niet de online sleutel. **Sleutel verwijderen** houdt de records. Als de sleutel wordt beheerd door het systeem, is het prioriteit en alleen de systeembeheerder kan wijzigen.

In de record, **Titel voor de TMDB-zoekopdracht** en **Jaar (optioneel)** nemen de waarden van het record zonder ze te veranderen. Kies **Film** of **Tv-serie**. Voor een aflevering, controleer het nummer in het record (bijv. `S01E03` ) en gebruik het eerste uitzendingsjaar van de serie. Klik op **Zoeken op TMDB** of druk op **Enter** in een zoekveld. Zonder resultaat wordt de titel geselecteerd: corrigeren of wissen van het jaar, dan drukt u op **Enter** opnieuw.

Slechts één resultaat vult het record voor en laadt de poster als deze beschikbaar is. Als er meerdere zijn, klik dan op degene die geschikt is. De velden en de poster aangepast met de hand sinds het openen van de record worden bewaard. Als de details niet beschikbaar zijn, kies een ander resultaat of herstart de zoekopdracht. Controleer de informatie, klik op **Gegevens opslaan** om het te houden. Toepassing op andere afleveringen blijft optioneel.

Het openen van een record start geen zoekopdracht. Zonder activering van de automatische gegevensrecords wordt het bijwerken van de mappen niet gevraagd aan de leveranciers. U kunt altijd handmatig de velden invoeren in een vak waarvan de lokale database beschikbaar is.

## 14 · Een NAS-share koppelen of een USB-schijf terugvinden

**Bibliotheek → Opslag** geeft de **Mounts gedetecteerd door het station** aan in de mediamap: lokaal pad, type (bijv. SMB / CIFS) en montagemodus. Een reeds door Linux gemonteerde partitie blijft bruikbaar zelfs zonder profiel Studio. Alleen de **Behandelde profielen** staat toe om op een medium te handelen. Om de status te bekijken, klik op **Vernieuwen**. De eerste voorbereiding wordt gedaan op de machine: zie [Politiek en rechten](MAINTENANCE.nl.md). De interface vraagt niet om het wachtwoord van NAS.

1. Controleer op de profielkaart de bron en bestemming. Klik op **Koppelen** en bevestig. Wacht op **Aangekoppeld als alleen-lezen**. Als een punt al bezet is of niet voldoet, forceer dan niet de ontmanteling ervan.
2. Vernieuw mappen in **Bibliotheek → Scannen** en open vervolgens de profielnaam in **Programmering → Zenders**. Selecteer de subboom, sla op en voer een titel uit. Aankoppelen van de schijf linkt niet automatisch naar een zender.
3. Kies op een geautoriseerd USB profiel **Opnieuw verbinden inschakelen**. Voorkeur wordt behouden voor volume-identifier en UID. Agent controleert de aanwezigheid bij opstarten en ongeveer elke 15 seconden. Om ook titels te updaten, activeert u apart **Nieuwe video's**.
4. Voor verwijdering, zet de schijf op stand-by en wacht tot de analyses zijn voltooid. **Opnieuw verbinden uitschakelen** → **Ontkoppelen** → wacht op bevestiging. Als de ondersteuning is bezet, stop dan de weergave die het bevat. Een andere schijf wordt niet automatisch geaccepteerd in plaats van de vorige.

Als de bronwizard geactiveerd is in plaats van de conventionele profielen, kies dan een geautoriseerd medium, test het afspelen, geef dan een naam en verbindingsmodus op. Verwijder een configuratie verwijdert geen video's. Een systeembeheerde mount die toegankelijk is in hostschrift kan niet worden gedemonteerd door Studio, zelfs als de speler het ziet als alleen-lezen.

Bij het koppelen van een goedgekeurde USB-schijf controleert de wizard de leestoegang en slaat hij de bron op in de handmatige modus. Een beveiligde, goedgekeurde systeemshare kan zonder toevoeging aan Studio worden gekoppeld of ontkoppeld. Detectie alleen geeft geen bedieningsrechten.

![Demonstratieprofielkaarten SMB, NFS en USB](images/storage.png)

De agent installeert geen server sharing en formatteert geen media. Controleer in VM de USB transfer. Een afwezig profiel is anders dan een afwezige ondersteuning: het eerste is een beleidsprobleem, het laatste is een hardware- of verbindingsprobleem.

## 15 · De juiste updatemethode kiezen

**Systeem → Updates → Speler.** De versie en de installatiemodus hebben betrekking op de huidige schijf. Een kopie zonder een Git repository wordt bijgewerkt door een nieuw archief te implementeren, configuratie en gegevens te bewaren. Een kloon die elders aanwezig is, werkt deze kopie niet bij.

**Zie branches en releases GitHub.** De voorgestelde repository is `Flobul/NostalgiaBox-Studio`. Als GitHub het privé of niet bereikbaar rapporteert, schakelt Studio niet automatisch over naar een ander project. Kies een repository en start vervolgens het overleg. Selecteer een branch om de datum van zijn laatste commit te zien, zelfs zonder release. Releases zijn gebruikelijk in de repository. Deze raadpleging installeert niets en staat geen nieuw updateprofiel toe.

**Waarschuwing: het installeren van het originele `landonbtw/NostalgiaBox` project in plaats van Studio verwijdert de webinterface.** De kijker verandert de speler niet.

**Profielen Git.** Selecteer **Kloonmap**, **HTTPS-repository** en **Bronbranch** uit de goedgekeurde combinaties. Voor uw vork, voeg het profiel in `/etc/nbx-maint/policy.json` zoals uitgelegd in [Onderhoud](MAINTENANCE.nl.md). **Versie controleren** vergelijkt revisies zonder vervanging van de speler bestanden. Controleer ID's en aantal commits. **Deze versie toepassen** vereist bevestiging. Een aangepaste kloon of uiteenlopende geschiedenis wordt geweigerd. Na succes, herstart de schijf lokaal om de nieuwe versie te laden. Het paneel en voorkeurscomponenten blijven gescheiden.

**Operating system.** Het aantal bekende updates komt uit lokale gegevens. **Technische gegevens** groepen hun datum, versies en de pakketlijst. In modus **Uitsluitend raadpleging**, Studio kan niets installeren. Anders, klik op **Controleren op updates** om een voorstel te krijgen zonder iets te installeren. Controleer het resultaat en bevestig **Linux-updates installeren**. Diensten kunnen herstarten: laat de drive aan. Studio niet automatisch opnieuw opstarten van de machine.

Eén klus tegelijk. Een preview is geldig voor maximaal tien minuten, voor een enkele bevestiging. Als de verbinding valt, gebruik **Vernieuwen** om te controleren wat er daadwerkelijk gebeurd is voordat opnieuw te beginnen. Zelfs zonder de agent, **Tv-beeld** werkt met de admin sleutel.

![Updates, vorkselectie en echte JPEG-vangst; APT uitgeschakeld in dit voorbeeld](images/updates.png)

## 16 · Integratie en probleemoplossing

**Spraakbediening.** De koppeling met Google Home gebruikt Sinric Pro, een optionele externe dienst. Stel het tv-apparaat, de module en de drie lokale sleutels in volgens [Integraties](INTEGRATIONS.nl.md). Schakel de optie in onder **Systeem → Integraties**, pas de wijziging toe en bevestig de verbinding. Koppel het account in Google Home. Vraag om een specifiek volume en kijk bij **Zappen**. Je kunt de speler ook in stand-by zetten, weer inschakelen, het geluid dempen en zenders kiezen op nummer. De ondersteunde formuleringen hangen af van de dienst.

**Externe piloot.** Open **Systeem → Integraties → Lokale API**. Het adres van uw speler en HTTP voorbeelden, Jeedom (Script PHP blok) en Home Assistant (REST commando en `secrets.yaml`.) zijn inbegrepen. De **Jeedom-kit downloaden** knop geeft de PHP client en het publieke certificaat. Breng de stuurprogramma sleutel die door `LoadCredential=automation:` wordt aangegeven naar de speler (bijv. `/etc/nbxweb/jeedom.token` ), nooit de admin sleutel. Laat het HTTPS certificaat van de speler herkend door uw home server. Begin met `GET /api/state` voordat u `POST /api/command` verstuurt: het volume voorbeeld geeft het geluid terug naar 25%. De `mute` en `standby` commando's keren de status terug; na een langere periode, herlezen voordat u opnieuw probeert. Dit recht staat u niet toe om de zenders te wijzigen, een opname te nemen, of een update uit te voeren. Zie [Integraties](INTEGRATIONS.nl.md).

| Symptomen | Eerst uit te proberen actie |
| --- | --- |
| Geen toegang vanaf de telefoon | Controleer het IP-adres van de speler, poort, certificaat en lijst van geaccepteerde klanten. De initiële configuratie luistert alleen naar het lokale lusje. |
| Sleutel geweigerd of beperkte toegang | Gebruik de admin-sleutel. Plak deze niet in URL. Na vernieuwing, opnieuw verbinden. |
| Bestand ontbreekt | Controleer het aankoppelpunt, de rechten van de speler en de root. Maak het ontwerp af en update vervolgens de mappen. |
| Inschrijving geweigerd | Controleer lege nummers, dagen, uitsluitingen en zenders. Schrijf in geval van conflict het concept op voordat u het herlaadt. |
| Geen vangst | Word wakker van de speler, voer een programma uit, wacht tot de overgang voorbij is. Het profiel zonder scherm kan alleen video leveren. |
| Een sleutel reageert niet | Controleer de ontvanger, de code Linux en de bijbehorende tv-optie. Probeer hetzelfde commando van Zapper. |
| Onderhoud niet beschikbaar | Controleer de agent, zijn rechten en zijn lokale beleid, dan **Opnieuw proberen**. De andere tabbladen hangen er niet van af. |
| Er is een instelling verdwenen | Controleer welke pagina de opgeslagen is en of een andere sessie is opgeslagen. Bekijk **Systeem → Back-ups** voordat u de gegevens vervangt. |

**Vóór migratie**, opslaan configuratie, posities, IR opdrachten, profielen en media afzonderlijk. De volledige procedure is in [Migratie](MIGRATION.nl.md).
