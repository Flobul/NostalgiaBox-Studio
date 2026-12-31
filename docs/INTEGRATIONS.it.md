# Google Home e Jeedom

[Français](INTEGRATIONS.md) · [English](INTEGRATIONS.en.md) · [Deutsch](INTEGRATIONS.de.md) · **Italiano** · [Español](INTEGRATIONS.es.md) · [Português](INTEGRATIONS.pt.md) · [Nederlands](INTEGRATIONS.nl.md)

> Traduzione automatica. Prima di eseguire comandi amministrativi, verificare l’originale francese. Le schermate mostrano l’interfaccia francese.

[Guida](GUIDE.it.md) · [Installazione](INSTALLATION.it.md) · [Manutenzione](MAINTENANCE.it.md)

Entrambe le integrazioni sono indipendenti. Il pannello web, le cartelle locali e il lavoro di controllo remoto senza di loro. Un ordine vocale o Jeedom controlla il **lettore**, non il settore di alimentazione dello schermo.

## Google Home via Sinric Pro

**Cosa sta uscendo dalla rete.** L-option, inizialmente disabilitato, apre una connessione al servizio Sinric Pro. Non si imbarca alcun microfono o riconoscimento vocale locale. Nessuna porta della scatola è aperta su Internet. L'SDK scelto è `sinricpro` 6.0.0 (minimo Python 3.10). [6]

1. In Sinric Pro, creare un dispositivo **TV** e dargli un nome separato, per esempio "Retro TV". Prendere il vostro ID e le due chiavi per l'applicazione. Non pubblicare questi valori.
2. Sulla macchina che esegue Studio, controllare l'interprete e poi installare l'estensione vocale sotto il conto del lettore, dalla copia attendibile. Fallo su una fermata programmata, non nel bel mezzo di una lettura.

```sh
cd /opt/nostalgiabox
sudo -u nostalgiabox -H .venv/bin/python -c 'import sys; assert sys.version_info >= (3,10)'
sudo -u nostalgiabox -H .venv/bin/python -m pip install -e '.[studio,voice]'
sudo -u nostalgiabox -H .venv/bin/python -c 'from sinricpro import SinricProTV'
```

3. Sul lettore, creare o modificare `/etc/nostalgiabox/voice.env` con un editor locale, proprietario `root:root`, diritti `0600`. Sostituire i tre valori nel file, non nella riga di comando. Non copiare le chiavi nel browser, log o Git.

```ini
SINRICPRO_APP_KEY=REMPLACER_PAR_LA_CLE_APPLICATION
SINRICPRO_APP_SECRET=REMPLACER_PAR_LE_SECRET_APPLICATION
SINRICPRO_DEVICE_ID=REMPLACER_PAR_IDENTIFIANT_TV
```

4. Lanciare `sudo systemctl restart nostalgiabox.service` per leggere nuovamente l'ambiente. In **Sistema → Integrazioni**, controllare **Google Home via Sinric Pro** → **Applica opzioni TV** → confermare la connessione esterna. **Ricarica opzioni TV** deve quindi indicare "connessione".
5. Nel Google Home, aggiungere un dispositivo di terze parti compatibile Google Home, cercare **Sinric Pro**, corrispondere allo stesso account, quindi posizionare la TV nella stanza giusta. I titoli dell'applicazione variano in base alla sua versione.[4][11]
6. Inizia con un comando verificabile: «Imposta il volume di Retro TV al 20%». Controlla il risultato in **Cambia canale**. Prova quindi lo standby e la riattivazione. Le formule e i comandi dei canali supportati dipendono dal servizio e dalla lingua.

Il ponte comprende passo/sight, livello assoluto e variazione di volume, sordità, canale **per numero** e relativo movimento tra i canali. Un volume o ordine del canale non sveglia la TV. Le azioni ricevute vengono filtrate e elaborate nel loop del lettore; nessun comando di manutenzione è esposto. Un successo locale della SDK non attesta l'associazione del tuo account.

| Indicazione | Verifica |
| --- | --- |
| Le chiavi da fornire | Accurate nomi, corretto ID dispositivo, diritti di file; riavviare l'unità dopo la modifica. |
| Modulo per installare | Controlla Python e importa in `/opt/nostalgiabox/.venv`, non in Python del terminale. |
| Connessione in corso o impossibile | Controllare la connessione, l'ora, i certificati e lo stato del servizio. Causa corretta, disabilitare e poi riattivare l'opzione. |
| Connesso ma nessuna azione | Controllare la casa, la camera, il conto associato e il numero di canale. Prova prima dall'applicazione. |

**Disattiva**: deseleziona l'opzione e applica. Per un prelievo permanente, scollega il servizio a Google, rimuovere le chiavi dedicate dal Sinric Pro e rimuovere i valori dal file locale prima di riavviare. L'account del lettore ha accesso ai tasti vocali in memoria: n-allow solo una forcella verificata per eseguire questo codice.

## Jeedom: telecomando locale

Il [client PHP](../integrations/jeedom/NostalgiaBox.php) utilizza PHP 7.4 o versioni successive con cURL e JSON. Invia HTTPS query locali: `GET /api/state` legge lo stato, `POST /api/command` agisce sulla riproduzione. Non c'è bisogno di Google Home né di aprire una porta Internet.

### Sul mini-PC che legge i video

1. `NBX_ALLOW` è l'elenco di **fonti** indirizzi autorizzati dal servizio `nbxweb`. Questo non è né una chiave né un campo da creare nel Jeedom. Se l'indirizzo Jeedom è già coperto, non cambiare nulla. In caso contrario, mantenere le voci esistenti e aggiungere solo il suo IPv4 seguito da `/32` (ad es. `,192.0.2.21/32` ) nella configurazione attiva del servizio. A seconda dell'installazione: `/etc/nostalgiabox/studio.env` o `nbxweb.service` supplemento come `90-lan-access.conf`. Dopo una modifica dell'unità, ricaricare systemd; riavviare il `nbxweb` solo se necessario.
2. **Chiave pilota** appartiene al lettore. Non è né la chiave API Jeedom, né la chiave di amministrazione Studio, né un codice di associazione. Per identificare i percorsi effettivamente utilizzati, senza visualizzare i segreti:

```sh
systemctl cat nbxweb.service | grep -E '^LoadCredential=(automation|cert):/'
```

La linea `LoadCredential=automation:` indica il file da copiare. Esempio: `/etc/nbxweb/jeedom.token` su un impianto esistente, `/etc/nostalgiabox/automation` su un'installazione standard. Non crearne una seconda. La linea `cert:` indica il certificato **pubblico pubblico**.

### Sul server Jeedom

1. Nel **Studio → Sistema → Integrazioni → API locale**, scegliere **Scarica il kit Jeedom** con accesso a admin. Lo ZIP contiene `NostalgiaBox.php` e `NostalgiaBox.crt`, senza segreto. All'esterno dell'interfaccia, il client è anche nel `integrations/jeedom/` **interno archivio Studio**. Mai copiare la chiave privata HTTPS.
2. Crea `/etc/jeedom/nostalgiabox/` sul server Jeedom, fuori dal web root. Disattiva entrambi i file. Confronta la stampa pubblica su entrambe le macchine con `openssl x509 -in FICHIER -noout -fingerprint -sha256` adattando `FICHIER`.
3. Trasferire il file driver separatamente da SSH, con il nome `/etc/jeedom/nostalgiabox/automation`, senza estensione. Prenota la tua lettura all'amministratore e all'account PHP Jeedom (ad esempio root owner, dedicato gruppo PHP, cartella `0750`, chiave `0640` ). Non incollare il suo contenuto in uno script, URL o giornale.
4. Prima prova a leggere da solo in un blocco di codice scenario **senza tag PHP**. Sostituire l'indirizzo con l'IPv4 del mini-PC coperto dal suo certificato. Il codice qui sotto non cambia la canale o il volume.

```php
$dir = '/etc/jeedom/nostalgiabox';
require_once $dir . '/NostalgiaBox.php';
$tv = new NostalgiaBox(trim(file_get_contents($dir . '/automation')), '192.0.2.10', 8443);
$etat = $tv->state();
$scenario->setLog('État du lecteur : ' . $etat['status']);
```

- `state()` fornisce in particolare `status`, `standby`, `channel`, `channels`, `volume`, `muted`, `schedule` e `revision`. I possibili stati sono `playing`, `switching`, `waiting`, `standby`.
- `command('channel', 2)` seleziona una canale esistente da 0 a 999. `command('volume', 25)` imposta il livello del lettore da 0 a 100 e rimuove la modalità mute.
- `up`, `down`, `last`, `info`, `mute` e `standby` non prendono alcun valore. **`mute` e `standby` sono rockers**: Leggi lo stato prima di inviarli. In standby, viene accettato solo il comando `standby`.
- In caso di errore TLS, controllare l'indirizzo, la data e la copia del certificato. Non disabilitare la verifica. Dopo un ritardo superato, rileggere lo stato prima di un nuovo ordine. Non registrare la chiave o il contenuto di stato completo nei registri.

Il controllo `php integrations/jeedom/test.php` testa la validazione locale senza contattare la TV. Per la ricetta reale, iniziare con `state()` dal Jeedom prima che il primo canale cambi. Un rinnovo del certificato richiede anche di sostituire la sua copia in Jeedom.

## Fonti

[4] https://help.sinric.pro/de/pages/google-home
[6] https://pypi.org/project/sinricpro/6.0.0
[11] https://support.google.com/googlehome/answer/9159862?hl=fr
