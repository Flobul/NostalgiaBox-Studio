# NostalgiaBox · Studio

[Français](README.md) · [English](README.en.md) · [Deutsch](README.de.md) · **Italiano** · [Español](README.es.md) · [Português](README.pt.md) · [Nederlands](README.nl.md)

> Traduzione automatica. Prima di eseguire comandi amministrativi, verificare l’originale francese. Le schermate mostrano l’interfaccia francese.
>
> **Usare il programma di installazione solo su un sistema nuovo. Non usarlo mai per aggiornare un’installazione esistente.**

Trasforma i tuoi video in canali televisivi su **Raspberry Pi, mini PC, PC o macchina virtuale Linux**. Controlla la riproduzione con il telecomando o dal pannello web locale. Le opzioni TV sono inizialmente disattivate. La riproduzione locale non richiede microfono né account cloud.

**[Installare Studio](docs/INSTALLATION.it.md)** · **[Guida illustrata](docs/GUIDE.it.md)** · [Migrazione e backup](docs/MIGRATION.it.md) · [Archiviazione e aggiornamenti](docs/MAINTENANCE.it.md) · [Google Home e Jeedom](docs/INTEGRATIONS.it.md)

![Una guida illustrata a sei canali dimostrativi](docs/images/mosaique.png)

- Studio funziona offline in sette lingue: francese, inglese, tedesco, spagnolo, italiano, olandese e portoghese. Ogni browser memorizza la propria preferenza.
- Per la prima installazione usa `scripts/install-studio.sh` incluso in questo pacchetto, non il programma di installazione originale. L’esempio parte dal canale 2, nella cartella `Videos`.
- Studio è già installato? Consulta prima la guida alla migrazione. Gli aggiornamenti con Git richiedono una copia di lavoro senza modifiche locali. La modalità copia funziona senza un repository remoto.
- Per impostazione predefinita il pannello HTTPS è accessibile solo dal dispositivo stesso. Per montare unità USB, SMB e NFS e aggiornare tramite Git o APT servono l’agente facoltativo e i profili autorizzati sul dispositivo. Per acquisire schermate non serve l’agente.
- Per verificare il pacchetto, esegui le [prove locali](docs/INSTALLATION.it.md). Le schermate mostrano dati di esempio, non un sistema in produzione.
