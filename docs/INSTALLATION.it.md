# Installazione di NostalgiaBox Studio

[Français](INSTALLATION.md) · [English](INSTALLATION.en.md) · [Deutsch](INSTALLATION.de.md) · **Italiano** · [Español](INSTALLATION.es.md) · [Português](INSTALLATION.pt.md) · [Nederlands](INSTALLATION.nl.md)

> Traduzione automatica. Prima di eseguire comandi amministrativi, verificare l’originale francese. Le schermate mostrano l’interfaccia francese.
>
> **Usare il programma di installazione solo su un sistema nuovo. Non usarlo mai per aggiornare un’installazione esistente.**

[Guida illustrata](GUIDE.it.md) · [Migrazione e backup](MIGRATION.it.md) · [Manutenzione](MAINTENANCE.it.md) · [Integrazioni](INTEGRATIONS.it.md)

**Obiettivo: Linux con systemd, su attrezzature fisiche o virtuali.** Questa edizione non impone alcun marchio di processore, scheda grafica, telecomando o disco. L'installatore è riservato a una macchina vuota. Crea utenti, genera segreti, installa il lettore e il pannello, e poi attiva i loro servizi. Non lanciarlo su una scatola esistente per "aggiornamento".

## Quale profilo scegliere?

| Obiettivo | Primo test | Cosa controllare |
| --- | --- | --- |
| Raspberry Pi con Linux e schermo HDMI, senza ambiente desktop | `drm` | Driver KMS, uscita HDMI e audio. Il profilo riserva la console tty1. Mantieni un altro accesso al dispositivo. |
| Mini PC, PC o scheda ARM dedicata con schermo | `drm` senza ambiente desktop o `auto` se mpv dispone già di un’uscita video accessibile | L’account del servizio deve poter accedere al dispositivo grafico e all’uscita audio. Non è richiesta una marca specifica. |
| Macchina virtuale Linux senza schermo o server di prova | `headless` | Riproduzione e pannello web senza immagini né audio sull’host. Verifica le schermate acquisite. Per gli infrarossi, assegna il ricevitore USB alla macchina virtuale. |
| Macchina virtuale con schermo o dispositivo con problemi di decodifica hardware | `software` | Disattiva la decodifica hardware, non la visualizzazione. Servono comunque un’uscita video funzionante e una CPU abbastanza potente. |

`auto` non forza un motore video e non consente al servizio di accedere al desktop di un altro utente. `drm` utilizza `vo=gpu` con il contesto DRM di mpv, per controllare la scheda e il suo driver.[14] Non scegliere questo profilo se una sessione grafica ha già il dispositivo. `headless` utilizza uscite video e audio nulle; non trasmette a un browser. Gli effetti CRT e il display fisico richiedono un output compatibile. Per un nuovo dispositivo, prima convalidare un singolo file, senza un filtro.

## Prerequisito

- Linux con systemd come gestore di sistema, Python sistema 3.9 o successivo (3.10 voce minima), `venv`, OpenSSL con `-addext`, FFmpeg, libmpv e utilità di creazione di account. Le unità utilizzano `LoadCredential=` per restituire segreti a HTTPS; fornire un systemd che lo supporta (247 o versioni successive).[13]
- Esempio seguente per **Debian 13** con `libmpv2`.[9] Adapt il nome della libreria, strumenti di compilazione, intestazioni e pacchetti al repository di distribuzione. Gli aggiornamenti del pacchetto del pannello gestiscono solo **APT** sistemi.
- Connessione necessaria per recuperare le dipendenze durante l'installazione, a meno che non sia già in atto uno specchio o una cache adatti. Riproduzione locale e controllo remoto quindi indipendente dal cloud.

```sh
python3 --version
systemctl --version
sudo apt-get update
sudo apt-get install python3 python3-venv python3-dev build-essential linux-libc-dev \
  libmpv2 mpv ffmpeg fonts-dejavu-core ca-certificates openssl git util-linux curl
```

Per lo stoccaggio, installare anche `cifs-utils` per SMB e/o `nfs-common` per NFS se necessario. Per HDMI -CEC, fornire un adattatore compatibile e `cec-client`. L'installazione di base favorisce il telecontrollo web e un possibile ricevitore FLIRC, senza la CCE obbligatoria.

## Preparare le fonti

Utilizzare la copia completa **Studio**, non un clone vergine a monte. Controllare la presenza di `deploy/config.yaml`, `nbxweb.py`, `web/`, `maintenance/` e `scripts/install-studio.sh`. Se si lascia l'archivio sorgente, non comprimerlo sul bersaglio e poi posizionarsi alla sua radice. Contiene file di lavoro e non storia Git. Per un'installazione privilegiata, utilizzare una copia rivista che né il lettore né altri utenti possono modificare. L'installatore non esegue lo script scaricato dal browser.

**Ripetizione senza privilegi, opzionale**:

```sh
essai=$(mktemp -d)
bash scripts/install-studio.sh --stage "$essai/racine"
```

La destinazione deve essere assente. Questa modalità prepara i file, non venv, account, segreti o servizi. Non passare questa cartella come bersaglio per una vera installazione. I percorsi di produzione sono quelli nella sezione seguente.

## Solo per la prima installazione

### A. Da copia o archivio, senza Git

Su un **nuovo obiettivo**, dalla radice di Studio, scegliere il comando **solo uno**. La modalità copia può essere utilizzata immediatamente, anche se le modifiche a questa forcella non sono ancora state commesse. Non crea `.git`. Il pulsante di aggiornamento Git non sarà quindi in grado di aggiornare questa copia; utilizzare B se ne hai bisogno.

```sh
# TV dédiée sans bureau :
sudo bash scripts/install-studio.sh --install drm
```

```sh
# OU VM de test sans écran ni son :
sudo bash scripts/install-studio.sh --install headless
```

Sono accettati anche `auto` e `software`. In caso di fallimento, alzare il passo e i percorsi esistenti. L-installer non cancella nulla per ricominciare; non forzarlo su un'installazione parziale.

### B. Con un clone Git aggiornato dal pannello

Questo metodo richiede che **I file Studio sono già stati versioneti** in un repository di fiducia, sul ramo locale `studio`. Un bundle creato sul commit originale da solo non contiene modifiche alla directory di lavoro. Non trasformare un'installazione senza Git in clone aggiungendo un arbitrario `.git`.

Sulla stazione di preparazione, **Senza sudo**, nel clone pulito:

```sh
bash scripts/install-studio.sh --git-check && \
  git cat-file -e HEAD:scripts/install-studio.sh && \
  git cat-file -e HEAD:nbxweb.py && \
  git bundle create ../studio.bundle refs/heads/studio && \
  git bundle verify ../studio.bundle
```

Trasferire il bundle e una copia del **Stessa revisione** al bersaglio. Confrontare le impronte dei file trasferiti e lo SHA del controllo al risultato di `git bundle list-heads /chemin/absolu/studio.bundle`. Il bundle è un archivio di codice, non un contenitore di segreti. Sul bersaglio, utilizzare un percorso assoluto fuori dal clone, e sostituire `drm` se necessario:

```sh
sudo bash scripts/install-studio.sh --install drm /chemin/absolu/studio.bundle
sudo -u nostalgiabox -H git -C /opt/nostalgiabox status --short --branch
```

Il repository locale del lettore non ha bisogno di un `origin` o ID. Il percorso del clone creato è `/opt/nostalgiabox`. Nella politica di manutenzione, consentire il deposito HTTPS della vostra forcella e la sua filiale. Per cambiare fonte, dichiarare le combinazioni accettate; solo la storia compatibile, in anticipo, può applicarsi. Scegliere un altro clone **Non muoverti.** il servizio: se effettivamente spostare il lettore, anche adattare il suo `WorkingDirectory`, `ExecStart` e venv. Non dare mai i diritti di amministratore al conto del lettore.

## Primo inizio

I percorsi predefiniti sono visualizzati in [deploy](../deploy). `nostalgiabox.service` esegue l'unità, `nbxweb.service` il server HTTPS sotto un account separato. Entrambi comunicano da `/run/nbx-control/remote.sock`. Le cartelle di stato e di configurazione sono separate dal codice.

```sh
sudo systemctl status nostalgiabox.service nbxweb.service --no-pager
sudo journalctl -u nostalgiabox -u nbxweb -b -n 60 --no-pager
sudo openssl x509 -in /etc/nostalgiabox/cert -noout -dates -fingerprint -sha256
```

1. Posizionare un video personale compatibile in `/srv/nostalgiabox/media/Videos/` (majuscule, senza accento). Il lettore deve essere in grado di attraversare tutte le directory e riprodurre il file. Non modificare i diritti di tutti NAS. La cartella `_breaks` è riservata per interludi.
2. Aprire **`https://127.0.0.1:8443/`** sul lettore. Da un altro computer, è possibile mantenere la connessione locale con `ssh -N -L 127.0.0.1:8443:127.0.0.1:8443 utilisateur@adresse-de-la-box`, quindi utilizzare lo stesso URL su questo computer. Utilizzare un account personale SSH, non conti di servizio. Controllare l'identità dell'host SSH. Il porto locale deve rimanere 8443, altrimenti l'intestazione host sarà diversa.
3. Il certificato autofirmato viene creato per `127.0.0.1` e valido per 365 giorni. Controllare la stampa su un canale di fiducia prima di entrare nella chiave. Per un controllo della riga di comando sul lettore: `sudo curl --cacert /etc/nostalgiabox/cert https://127.0.0.1:8443/ -o /dev/null -w '%{http_code}\n'` deve mostrare `200`. Non disabilitare il controllo TLS.
4. Su una console privata, vedi `/etc/nostalgiabox/admin` con `sudo less /etc/nostalgiabox/admin`. Scegli la lingua del pannello, quindi inserisci la chiave in **Chiave di accesso** → **Accedi**. Non usare il file `automation` per amministrare Studio. Non inviare alcuna chiave per e-mail o in un URL.
5. Aprire **Libreria → Scansiona → Aggiorna cartelle** e attendere fino alla fine della ricerca. Nel **Programmazione → Canali**, controllare il canale **02 · Vidéos**, quindi fare clic su **Salva bozza**. Prova **Cambia canale → Acquisisci fotogramma**. Vedi [guida](GUIDE.it.md) per sostituire la cartella originale, aggiungere altri canali e attivare le opzioni TV.

## Aprire il pannello a un telefono di rete locale

Tenere l'anello locale se non avete bisogno di LAN. Altrimenti, riservate un IPv4 stabile al lettore e uno ai clienti. In `/etc/nostalgiabox/studio.env`, i seguenti valori sono **esempi da sostituire**:

```ini
NBX_BIND=192.0.2.10
NBX_ALLOW=192.0.2.21/32,192.0.2.22/32
NBX_PORT=8443
```

`NBX_BIND` è l'indirizzo del lettore, `NBX_ALLOW` contiene gli indirizzi di origine autorizzati, separati da una virgola senza spazi. Tieni le altre battute. Il ponte controlla l'indirizzo di coppia, il nome host e l'origine: utilizzare l'esatto IPv4 e la porta, non `0.0.0.0`, un alias DNS o la reindirizzamento della porta. Il vecchio URL sul loop locale non funzionerà più dopo questo interruttore. Mantenere un accesso di amministrazione locale o SSH.

Se il Wi-Fi ottiene il suo indirizzo dopo l'avvio del servizio, Studio aspetta fino a dieci minuti per l'indirizzo configurato da essere disponibile, senza ascoltare su altre interfacce. Una porta già usata rimane un errore immediato.

**Registrazione automatica dei dati.** Installare `nbx_metadata.py` e `nbx_public.py` accanto a `nbxweb.py`, così come i file e l'unità web corrispondenti. Aggiornare solo la pagina non è sufficiente. La scelta dell'amministratore viene salvata nel `metadata.enabled` nella directory privata del servizio web. Senza attivazione, nessuna ricerca automatica su Internet. I record rimangono nella base del lettore, non sulla condivisione.

**Opzionale TMDB chiave.** Installare anche la nuova unità `nbxweb.service` durante l'aggiornamento: `StateDirectory=nbxweb-studio` Riserva `/var/lib/nbxweb-studio` in servizio (0700). La chiave inserita nel catalogo viene salvata in `tmdb` (0600), al di fuori dei file multimediali e del codice. Un identificativo systemd `LoadCredential=tmdb:…` già configurato rimane una priorità. Non collegare questa directory alla diagnostica.

Installare un certificato e una chiave corrispondente all'indirizzo scelto. Per un certificato autofirmato, in un **radice di shell sul lettore**, dopo aver salvato la coppia esistente e il file ambiente, adattare l'IP e preparare una coppia separata:

```sh
cd /etc/nostalgiabox
umask 077
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj '/CN=NostalgiaBox' \
  -addext 'subjectAltName=IP:192.0.2.10' -keyout key.new -out cert.new
openssl x509 -in cert.new -noout -dates -fingerprint -sha256 -ext subjectAltName
```

Dopo aver controllato l'IP e il certificato, posizionare i nuovi file sotto i nomi `key` e `cert` (root, `0600` ) e riavviare **solo solo** `nbxweb.service`. Controllare la nuova impronta sul telefono. Se viene utilizzato Jeedom, anche sostituire la copia del certificato pubblico. Limitare il firewall locale ai clienti attesi. Mai reindirizzare questa porta da Internet. In caso di problema, ripristinare la coppia vecchia e `studio.env` insieme, quindi riavviare il ponte.

### Rete e accesso HTTPS

Impostare `NBX_BIND=auto` invece di un indirizzo fisso per avviare Studio anche senza Wi-Fi. Studio segue gli IPv4 privati delle schede Ethernet e Wi-Fi attive anche al cambio di indirizzo. Mantenere le restrizioni di `NBX_ALLOW`. Riservare gli indirizzi e includerli nel certificato, che non viene rigenerato automaticamente.

Installare `nbx_network.py` accanto a `nbxweb.py`. Conservare `NBX_BIND` e `NBX_ALLOW`. Includere entrambi gli IP nel certificato (esempio: `subjectAltName=IP:192.0.2.10,IP:192.0.2.11`) mantenendo i nomi esistenti. Studio non cambia il certificato né le impostazioni di fiducia del client.

La modifica facoltativa richiede una configurazione Debian semplice con `ifupdown` e `iproute2`. Salvare una copia di `/etc/network/interfaces` e mantenere un accesso locale. Le inclusioni non vuote e i profili complessi non sono modificabili. Usare `dhclient` per la metrica DHCP e `resolvconf` con integrazione ifupdown per i DNS.

Il servizio privilegiato è disabilitato per impostazione predefinita. Dopo aver installato i file di proprietà di root, verificare i percorsi nelle unità prima di attivarlo. La scheda con ascolto HTTPS fisso è protetta. Non arrestare il servizio durante la prova.

```sh
sudo install -o root -g root -m 0644 nbx_net_admin.py /usr/local/lib/nbxweb/
sudo install -o root -g root -m 0644 deploy/nbx-net-admin.service deploy/nbx-net-admin.socket /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now nbx-net-admin.socket
```

## Adattare la macchina

- **Telecomando**: in `/etc/nostalgiabox/config.yaml`, `input.keyboard: true` e `keyboard_name_filter: flirc` mirano al ricevitore predefinito. Trova il nome esatto con `sudo -u nostalgiabox /opt/nostalgiabox/.venv/bin/python -m evdev.evtest` se questo modulo è disponibile, o vedi `/proc/bus/input/devices`. Per un altro ricevitore, specificare una parte specifica del suo nome o un `keyboard_devices` esplicito invece del filtro. Non catturare la tastiera generale. Un ricevitore aggiunto dopo l'avvio può richiedere un riavvio del lettore. Vedere [Giocatore → Telecomando](GUIDE.it.md).
- **Altre radici mediatiche**: Regolare insieme `NBX_MEDIA_ROOT` in `studio.env`, `media_root` e i percorsi `channels[].path` assoluti nella YAML, così come `media_root` di manutenzione. Ogni canale deve inizialmente designare una sottocartella. Lascia `prefer_usb: false` con profili USB. Mantenere lo stesso albero relativo per trovare gli episodi. Non selezionare `/` o una cartella personale mascherata da `ProtectHome`.
- **Controllo vocale**: vedi [Google Home e Jeedom](INTEGRATIONS.it.md). Il file `voice.env` è dato solo al lettore. Non memorizzare alcun segreto in YAML o in `studio.env`.
- **Stoccaggio/aggiornamento**: Seguire il [procedura per l'installazione dell'agente](MAINTENANCE.it.md) per attivarli. È separato dal lettore; nessun diritto di sistema è concesso al pannello di default. `apt` è disabilitato fino a quando la politica lo permette. I percorsi e gli esempi di NAS del repository non sono i vostri profili.
- **Cambiamento del profilo**: Modifica `NBX_DISPLAY` nel `studio.env`. Andando a `drm`, installa `deploy/drm.conf` come `/etc/systemd/system/nostalgiabox.service.d/console.conf`; lasciando `drm`, salva e rimuove questo unico supplemento. Usa `sudo systemctl daemon-reload` dopo aver cambiato l'unità. Riavviare `nostalgiabox.service` dopo qualsiasi cambiamento nella configurazione locale del lettore. Non è necessario riavviarlo per edizioni regolari web.

### Opzione: Stop confermato da un dedicato FLIRC

Disabilitativo predefinito. Per un ricevitore USB `20a0:0001` dedicato solo al lettore, con `keyboard_name_filter: flirc`, un servizio `nostalgiabox.service` sotto utente `nostalgiabox` e il suo gruppo omonimo privato, lasciare `power_off_command: []`. Il lettore deve appartenere a questo gruppo, non al server web. Durante una finestra di manutenzione, salvare in precedenza i file interessati, controllare che nessun'altra applicazione dovrebbe ricevere le chiavi di questo ricevitore, e quindi installare i file dalla stessa versione di origine:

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

Sostituire `eventN` con il nodo identificato; ripetere per ogni interfaccia ricevitore. Su Debian 12, richiedono `NBX_IR_DEDICATED=1`, **`nbx-flirc` presente e `power-switch` assente dal `CURRENT_TAGS`** (non storia `TAGS` ). La regola conserva un'etichetta esplicita: con udev 252, rimuovere l'ultima etichetta senza sostituirla può lasciare il vecchio in caso. Controllare che i `systemd-logind` in `/proc` descrittori non puntano più a questo FLIRC, e che i pulsanti nel caso non sono cambiati. Se un controllo fallisce, non attivare la fermata e non provare la chiave di alimentazione. Non cambiare il comportamento di login generale.

Il complemento inizia la presa con l'unità. Solo il processo principale, controllato da UID e PID, può richiedere una sosta. All'apertura del ricevitore l'unità invia solo `CHECK`. Controllare il registro e **Lettore → Telecomando**; la conferma è disabilitata senza uscita video utilizzabile o se il controllo non riesce. Non convalidare mai l'arresto effettivo da remoto senza un modo per attivare la macchina. Per disabilitare, rimuovere `99-ir-power.conf`, ricaricare systemd, riavviare l'unità fuori programma e poi fermare `nbx-power.socket`. Mantenere la regola fino a quando il FLIRC è utilizzato per non fare la chiave per accedere.

## Verifiche finali

Su un obiettivo di prova, controllare l'inizio senza NAS, il HDMI, il suono e le chiavi, poi lo zapping, la cattura e la ripresa di due canali dopo il riavvio. Controllare separatamente il ritorno di stoccaggio e il rifiuto di altri clienti. Su una VM senza uscita, convalidare il JPEG e API senza concludere che l'output HDMI funziona. Non testare gli aggiornamenti effettivi su un sistema di produzione senza finestra di backup e shutdown.

Controlli da una copia di sviluppo isolata, **senza privilegi**:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,studio]'
.venv/bin/python -m pytest -q
bash -n scripts/install-studio.sh
shellcheck scripts/install-studio.sh
node --check web/controls.js && node --check web/maintenance.js
php integrations/jeedom/test.php
```

Per includere i test SDK, aggiungere ulteriori `voice` con Python 3.10+. Per riprodurre schermi, installare Playwright nel venv poi Chromium, o fornire `CHROME` con il percorso Chrome installato e saltare l'installazione Chromium. Utilizzare una directory temporanea privata e **corto corto** per prese Unix. Questi comandi utilizzano contenuti generati localmente, non i tuoi video:

```sh
.venv/bin/python -m pip install playwright
export PLAYWRIGHT_BROWSERS_PATH="${PLAYWRIGHT_BROWSERS_PATH:-$HOME/.cache/ms-playwright}"
.venv/bin/python -m playwright install chromium
sortie=$(mktemp -d)
HOME="$sortie" TMPDIR="$sortie" NBX_SHOTS="$sortie/images" \
  .venv/bin/python tests/studio_browser.py
```

La ricetta del browser esercita API HTTPS, mpv senza schermo e download JPEG. Il segnale IR è simulato; il menu TV cattura provengono dal rendering del lettore. Nessuna installazione, `apt-get upgrade`, flash remoto, chiamata account Google o distribuzione hardware è fatta.

## Fonti

[9] https://packages.debian.org/trixie/libmpv2
[13] https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html
[14] https://mpv.io/manual/stable