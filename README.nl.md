# NostalgiaBox · Studio

[Français](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md) · [Português](README.pt.md) · **Nederlands**

> Automatische vertaling. Controleer het Franse origineel voordat je beheeropdrachten uitvoert. De afbeeldingen tonen de Franse interface.
>
> **Gebruik het installatieprogramma alleen op een nieuw systeem. Gebruik het nooit om een bestaande installatie bij te werken.**

Maak van je video’s tv-zenders op een **Raspberry Pi, mini-pc, pc of virtuele Linux-machine**. Bedien de speler met de afstandsbediening of via het lokale webpaneel. De tv-opties staan standaard uit. Voor lokaal afspelen heb je geen microfoon of cloudaccount nodig.

**[Studio installeren](docs/INSTALLATION.nl.md)** · **[Geïllustreerde handleiding](docs/GUIDE.nl.md)** · [Migratie en back-ups](docs/MIGRATION.nl.md) · [Opslag en updates](docs/MAINTENANCE.nl.md) · [Google Home en Jeedom](docs/INTEGRATIONS.nl.md)

![Een geïllustreerde gids voor zes demonstratiekanalen](docs/images/mosaique.png)

- Studio werkt offline in zeven talen: Frans, Engels, Duits, Spaans, Italiaans, Nederlands en Portugees. Elke browser onthoudt zijn eigen taalkeuze.
- Gebruik bij de eerste installatie `scripts/install-studio.sh` uit dit pakket, niet het oorspronkelijke installatieprogramma. Het voorbeeld begint op zender 2 met de map `Videos`.
- Is Studio al geïnstalleerd? Lees dan eerst de migratiehandleiding. Voor Git-updates moet de werkkopie vrij zijn van lokale wijzigingen. De kopieermodus werkt zonder externe repository.
- Het HTTPS-paneel is standaard alleen bereikbaar vanaf het apparaat zelf. Voor het koppelen van USB-, SMB- en NFS-schijven en voor updates via Git en APT zijn de optionele agent en goedgekeurde profielen op het apparaat nodig. Schermafbeeldingen maken kan ook zonder agent.
- Controleer het pakket met de [lokale tests](docs/INSTALLATION.nl.md). De schermafbeeldingen tonen voorbeeldgegevens, geen productiesysteem.
