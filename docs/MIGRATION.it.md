# Migrare senza perdere i canali e le impostazioni del telecomando

[Français](MIGRATION.md) · [English](MIGRATION.en.md) · [Deutsch](MIGRATION.de.md) · **Italiano** · [Español](MIGRATION.es.md) · [Português](MIGRATION.pt.md) · [Nederlands](MIGRATION.nl.md)

> Traduzione automatica. Prima di eseguire comandi amministrativi, verificare l’originale francese. Le schermate mostrano l’interfaccia francese.

[Installazione](INSTALLATION.it.md) · [Guida illustrata](GUIDE.it.md) · [Manutenzione](MAINTENANCE.it.md)

**Non avviare la nuova installazione su un'unità esistente.** Rifiuta i percorsi e i conti già presenti. La modalità `--stage` non distribuisce nulla. In caso di dubbio, preparare un'altra scheda SD, un disco di prova o una VM e mantenere il vecchio sistema pronto a riavviare è il metodo più semplice.

## Trasferimento tra due lettori Studio

1. Sull'unità originale **Amministrazione**, salvare le modifiche. Nel **Sistema → Backup → Impostazioni trasferibili**, cliccare su **Esporta impostazioni**. Mantenere il file JSON privato: contiene i nomi delle canali e delle cartelle.
2. Sul nuovo lettore, rendere le stesse cartelle, episodi e jingles disponibili sotto la nuova radice, e poi finire l'analisi. Impostare il ricevitore dedicato se si trasferiscono chiavi personalizzate. L'uscita audio rimane quella della destinazione.
3. Impostare il lettore in standby. Scegliere **Importa e mostra anteprima** (max. 3.5 Mio). Canali di controllo, selezioni, orari, loghi, regole di trasmissione, impostazioni audio/video, opzioni TV e chiavi Studio. Confermare entro due minuti. L'anteprima da solo non cambia nulla.
4. Controlla il risultato. Per annullare l'ultimo trasferimento, torna a dormire e usa **Anteprima delle impostazioni precedenti all’ultima importazione** e conferma. Questo ritorno è distinto dal restauro dell'ultima edizione locale.

Questo file non clona la macchina. I video, jingles, i record di catalogo, le posizioni e la storia, le impostazioni di sistema e YAML, la programmazione interna di FLIRC, le chiavi e gli accessi associati rimangono separati. I servizi esterni utilizzano la configurazione locale. Per conservare anche i dati privati, pianificare il backup separato descritto di seguito.

## 1. inventario pre-stop

- Annota modalità di riproduzione, canale, episodio, volume, stato di standby, profilo video e dispositivo audio. Prendi nota dei percorsi effettivi dei contenuti, dei punti di montaggio, delle versioni e dell’eventuale ramo Git. Distingui i file locali dalle condivisioni di rete e i montaggi automatici da quelli manuali.
- Su Linux, consultare `systemctl status nostalgiabox nbxweb nbx-maint`, `systemctl cat nostalgiabox`, `findmnt` e `lsblk -f` localmente. Un servizio assente è normale su alcune versioni. Non pubblicare uscite o file di ambiente.
- Controllare che non ci siano aggiornamenti o messaggi di supporto in corso. Una fermata interrompe la riproduzione. Decidi una finestra di spegnimento e come rivedere la TV se la nuova installazione fallisce.

## 2. Protezione privata

Per un backup coerente, lasciare che il lavoro sia completato, prevenire i comandi remoti durante l'operazione e spegnere l'unità correttamente durante la copia del suo stato. Una fermata pulita registra il recupero. Non scollegare un volume attivo. Rispetta i nomi e le posizioni della tua struttura, non solo quelle dell'esempio.

| Elemento di base | Da conservare |
| --- | --- |
| Giocatore precedente | `config.yaml`, possibile `state_file`, `key_overrides`, font, visuals, clip personalizzate, script e unità locali, riferimento Git e non impegno. |
| Configurazione Studio | `/etc/nostalgiabox/config.yaml`, `studio.env`, eventualmente `voice.env`, certificati e due chiavi di accesso. I segreti non entrano nel Git o in un archivio pubblico. |
| Dati Studio | `/var/lib/nostalgiabox/settings.json`, `settings.previous.json`, `resume.json`, possibilmente `playback.json`, `remote.json`, `features.json` e file `backups`. Il marcatore temporaneo `standby.once` non è una configurazione permanente. |
| Diffusione e monitoraggio | In `/var/lib/nostalgiabox/`, tenere i file presenti: `station.json` (opzioni), `airing.json` (marks), `durations.json` (cache), `viewing.json` (sconte privato e tempo consumato) e la cartella `logos/`. Copiarli separatamente dalle impostazioni della canale. Non pubblicare questi dati personali. |
| Manutenzione | `/etc/nbx-maint/` include policy e identificativi, `/var/lib/nbx-maint/reconnect.json`, add-on a systemd e regole di montaggio che ti appartengono. |
| Contenuti multimediali | Backup separato dei video originali, `tile.jpg`, `tile.png` e `_breaks`. Non passare attraverso ricorsivamente il NAS o volumi montati inavvertitamente. |

Esempio **su un'installazione Studio**: Da un guscio di root, per un nuovo file in una posizione di backup già privata e protetta. Adapt l'elenco ai percorsi attuali. I seguenti comandi non salvano video o manutenzione.

```sh
umask 077
archive=/root/nostalgiabox-avant-migration.tar.gz
test ! -e "$archive" && tar --one-file-system -C / -czf "$archive" etc/nostalgiabox var/lib/nostalgiabox
tar -tzf "$archive" >/dev/null
sha256sum "$archive"
```

Mantenere una copia crittografata dal lettore e verificare che i file possono essere rileggeti in una cartella privata. Non ripristinare mai un archivio sopra `/` senza esame. Le snapshot automatiche del YAML (fino a cinque copie modificate, controlli circa ogni minuto) non sostituire questo backup.

## 3. Diffusione sul nuovo obiettivo

1. Installare Studio sul bersaglio vuoto. Lasciare la voce e la manutenzione fuori servizio. Prima prova con un video locale non sensibile, il pannello loop locale e nuove chiavi.
2. Riprodurre le **percorsi relativi** cartelle sotto la radice media. In caso di cambiamento radicale, concedere `NBX_MEDIA_ROOT`, `media_root`, YAML `path` e la politica di manutenzione. Non usare un link simbolico per uscire dalla radice. Una cartella o un file rinominano cambia l'identificatore dell'episodio.
3. Prendi solo le impostazioni YAML utili: numeri, nomi, percorsi, ordine, filtri, periferiche, chiavi. Mantenere un canale esplicito per iniziare anche con un disco assente. Lascia `power_off_command: []` a meno che non abbia esaminato specificamente questo vecchio comando. Non riutilizzare account, UID o driver di un'altra macchina cieca.
4. Per **da Studio a Studio** migrazione, interrompere l'unità di destinazione prima di ripristinare i file di stato. Restituite i JSON necessari sotto `/var/lib/nostalgiabox` con il proprietario `nostalgiabox`, diritti `0600`, file `0700`. Non copiare `.venv` o orbite binarie, cache o estensioni da un'altra architettura. Le impostazioni web valide prevalgono sui valori di partenza della YAML.
5. Per una vecchia configurazione senza Studio, alzare le canali e le chiavi nella YAML e poi ricreare le scelte specifiche in **Programmazione → Canali** e **Lettore → Telecomando**. La lettura di vecchie impostazioni semplici cerca di abbinare i numeri esistenti; i formati esteri, i titoli rinomati e le posizioni di un'altra biblioteca non sono garantiti. Il file `remote.json` non è il microprogramma FLIRC.
6. Controllare i diritti dell'account del lettore, riavviare sull'obiettivo e controllare **Sistema → Informazioni**. Controllare anche lo stato di standby: Fermare e girare il lettore indietro non garantisce che l'unità rimarrà spenta. Selezionare **Automatico** se la vecchia uscita non esiste più.
7. Riattivare una memoria alla volta, quindi le opzioni. Disattivare qualsiasi ex automounter concorrente prima di assegnare lo stesso volume all'agente. Trasferire i tasti di integrazione in modo selettivo e aggiornare il lato del certificato Jeedom. Solo un dispositivo dovrebbe utilizzare lo stesso ID TV Sinric Pro.

## 4. Verifica e ripristino

Controllare una ripetizione su due canali dopo il riavvio, la pressione di una chiave reale, la navigazione di una cartella inutilizzata, un programma ravvicinato, un rifiuto di catturare su standby e la riproduzione di un video NAS. Sul disco della ricetta, testare la riconnessione dopo lo smantellamento sicuro e la riconnessione. Non causare una disconnessione improvvisa durante la lettura. Confronta le risoluzioni, il carico del suono e del processore sull'obiettivo.

**Annulla Modifica**: nel **Sistema → Backup**, ripristinare la versione precedente. Questo non restituisce il vecchio software, opzioni TV, telecomando o chiavi.

**Annulla migrazione**: Fermare la nuova istanza dopo il lavoro, disabilitare la sua ricollegamento USB e rimuovere i suoi supporti. Sostituire la scheda originale, il disco o l'istante, controllare i supporti e riattivare solo un'istanza. In caso di modifica della versione del software, anche ripristinare i dati dallo stesso backup. Non utilizzare `reset` Git cancellazione forzata o ricorsiva della cartella multimediale. Un aggiornamento APT sss cancella con gli strumenti o il backup di sistema, non in Studio.
