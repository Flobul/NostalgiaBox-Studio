# NostalgiaBox Studio · Guida per l’utente

[Français](GUIDE.md) · [English](GUIDE.en.md) · [Deutsch](GUIDE.de.md) · **Italiano** · [Español](GUIDE.es.md) · [Português](GUIDE.pt.md) · [Nederlands](GUIDE.nl.md)

> Traduzione automatica. Prima di eseguire comandi amministrativi, verificare l’originale francese. Le schermate mostrano l’interfaccia francese.

Con Studio, un canale può riprodurre un'intera cartella, una selezione di episodi o un mix di diverse collezioni. È possibile scegliere uno spettacolo con il telecomando, preparare la settimana dal telefono e controllare l'immagine senza essere davanti alla TV.

[Installare Studio](INSTALLATION.it.md) · [Migrazione e backup](MIGRATION.it.md) · [Configurare lo storage e gli aggiornamenti](MAINTENANCE.it.md) · [Controllo vocale e controllo esterno](INTEGRATIONS.it.md)

Le immagini di questa guida sono state prodotte con il pannello HTTPS e il motore di rendering del menu TV, su supporti dimostrativi. I supporti di ricezione e archiviazione IR sono simulati. Le intestazioni di canale e il profilo dell'esempio non sono imposte alla vostra installazione.

## 01 · Il primo canale

**Iniziare**, dopo l'installazione, posizionare un video in `/srv/nostalgiabox/media/Videos/`. Il nome `Videos` inizia con un capitale e non assume alcun accento. La canale iniziale è **2**. Funziona anche se non si dispone di NAS o ricevitore IR.

1. Aprire l'indirizzo HTTPS del lettore. Per impostazione predefinita: `https://127.0.0.1:8443/` sulla macchina o tunnel descritto nell'installazione. Dal telefono, utilizzare la casella IP autorizzata e controllare il certificato.
2. Nel banner **Lingua dell’interfaccia**, scegliere **Français**, **English**, **Deutsch**, **Español**, **Italiano**, **Nederlands** o **Português** (Portogallo). La prima volta, Studio utilizza la lingua del browser, comprese le sue varianti regionali, o l'inglese se non viene offerto. La vostra scelta viene memorizzata su questo browser se è consentito l'archiviazione locale. Le traduzioni sono integrate con Studio, compresi quelli di manutenzione. Questa scelta non cambia i menu in TV, tracce audio o sottotitoli. Inserisci la chiave **admin** in **Chiave di accesso**, quindi scegli **Accedi**. La chiave rimane in questa scheda: un aggiornamento completo della pagina o una disconnessione della pagina.
3. In **Libreria → Scansiona**, scegliere **Aggiorna cartelle** e attendere fino alla fine della ricerca. Controllare il file in **Programmazione → Canali → Tutti i video**, quindi scegliere **Salva bozza**. Se i media sono altrove, sostituire la cartella di questa prima canale piuttosto che mantenere una canale vuota.
4. In **In diretta**, scegliere canale 2. Controllare il suono, poi **Acquisisci fotogramma**. Un primo JPEG conferma che il lettore decodifica il video, non quel cavo HDMI o altoparlanti funzionano.

**In diretta** si apre dal momento della connessione. Con l'accesso dell'Amministrazione, scegliere una categoria nel banner: **In diretta**, **Programmazione**, **Libreria**, **Lettore** o **Sistema**. La prima pagina della categoria si apre e le altre pagine appaiono appena sotto. Il controllo chiave dà solo accesso al telecomando.

**Per trovare un ambiente**, digita per esempio `luminosite` nella barra di ricerca a destra delle categorie. Consente di trovare una pagina o di impostare da qualsiasi voce. Selezionare il risultato per accedere direttamente al cursore; Inserisce il primo risultato e Escape chiude l'elenco. In **Libreria → Catalogo**, viene effettuata una ricerca separata per i video, anche quelli che non sono assegnati a nessuna canale.

| Denominazione | Pagine |
| --- | --- |
| In diretta | Cambia canale |
| Programmazione | Canali, Orari, TV Griglia, Trasmissione |
| Libreria | Catalogo, Storia, Analisi, Stoccaggio |
| Lettore | Lettura, suono e sottotitoli, immagine, visualizzazione TV, telecomando, guardare |
| Sistema | Accesso, integrazioni, aggiornamenti, informazioni, backup |

**Dove registrare?** Catene, orari e impostazioni condividono una bozza. L'elenco delle pagine modificate rimane visibile durante la navigazione. **Salva bozza** applica il set, **Ricarica bozza** abbandona le modifiche di tutte queste pagine dopo la conferma. Le opzioni TV hanno i propri pulsanti, le chiavi vengono salvate una per una e i comandi di zapping sono immediati. Non viene avviata alcuna operazione di manutenzione quando il progetto viene registrato.

Il selettore della lingua rimane visibile nella barra superiore prima di accedere e in tutte le schede. Per cambiare la chiave di accesso, disconnettersi.

### Lingua dei menu TV

La lingua dei menu TV si imposta separatamente. Sul lettore eseguire `sudo systemctl edit nostalgiabox.service` e inserire queste righe nella sezione modificabile:

```ini
[Service]
Environment=NBX_UI_LOCALE=de
```

Sostituisci `de` con il codice desiderato: `fr`, `en`, `de`, `es`, `it`, `nl` o `pt`. Il francese viene utilizzato per impostazione predefinita. Salva quindi, dopo la riproduzione, eseguire `sudo systemctl restart nostalgiabox.service`. Questo comando interrompe la riproduzione. I nomi delle canali e i file non vengono tradotti.

**Mobile**, apri il selettore a sinistra della ricerca per modificare la categoria. Finisci con **Esci** su un dispositivo condiviso.

![Opzioni TV su uno schermo del telefono](images/mobile.png)

### Collegare un browser senza inserire una chiave

**Niente da remoto.** Lasciare la TV accesa sull’ingresso del lettore, in riproduzione o in standby. Chiudere i menu della TV. Nella pagina di accesso HTTPS scegliere **Amministrazione** (tutte le impostazioni) oppure **Telecomando** (solo comandi), quindi **Mostra codice sulla TV**. Le sei cifre sono visibili per **5 secondi** solo sulla TV. Sullo stesso dispositivo inserire il codice e il nome del browser, quindi fare clic su **Abbina**. Si hanno **2 minuti** e al massimo cinque tentativi. Una nuova richiesta sostituisce il codice precedente. Si possono visualizzare al massimo tre codici al minuto. Non condividere mai il codice. Se non è stato richiesto, non inserire nulla.

**Alternativa senza tasto OK**: Lasciare la TV e mettere il **lettore** in standby. Tenere **Muto** tre secondi, quindi rilasciare. Scegli il ruolo con **P+ / P−** e ricominciare il supporto lungo per visualizzare il codice. Se hai selezionato **Info** come una scorciatoia, utilizzare questa chiave invece di Muet. Se la scorciatoia è disabilitata, utilizzare OK.

Quando si gioca, chiudi i menu TV e aspetta che il canale sia inserito. Sul telecomando fisico, premere **OK**. Scegliere **Telecomando** o **Amministrazione** con le frecce o **P+ / P−**. Sullo stesso telecomando, confermare con **OK** o tenere la chiave indicata tre secondi e quindi rilasciare. Una breve stampa su quest'ultimo annulla la scelta. In Studio, nel HTTPS, dare un nome al browser (ad es. "tablet del soggiorno") e inserire il codice a sei cifre visualizzato in TV. Questo nome è usato solo per riconoscere e revocare un accesso, non per essere connesso. Scegli **Abbina**. Il codice può essere utilizzato solo una volta per due minuti. Solo il telecomando fisico apre il menu di revoca in TV.

Il browser conserva l'accesso per un massimo di 90 giorni. Su un dispositivo condiviso, chiudere la sessione dopo l'uso. Per rimuovere un accesso, aprire **Sistema → Accesso → Browser abbinati**. In caso di perdita di accesso, è possibile revocare tutti i browser dallo stesso menu fisico e quindi associare un nuovo. Le chiavi esistenti e l'amministrazione SSH sono indipendenti da questa associazione.

## 02 · Cambiare canale e acquisire immagini

Fare clic su un canale o utilizzare **P − / P +**. Il pulsante **Indietro** tra ricorda l'ultimo canale. **Informazioni TV** visualizza le informazioni sulla TV, a differenza della scheda **Sistema → Informazioni** che li presenta nel browser. Impostare il volume con il cursore o utilizzare **Muto**. **Standby** e l'allarme riguarda il lettore, non l'intera macchina.

**Navigazione TV** controlla i menu visualizzati in TV. Prima attiva le opzioni. Le frecce spostano la selezione, **OK** valida, **Indietro** in questo pad chiude il menu o ritorna al livello precedente.

**Immagine TV** è disponibile in due posizioni: **In diretta** e **Sistema → Aggiornamenti**. Clicca su **Acquisisci fotogramma**, poi **Scarica JPEG**. La leggenda specifica il tempo e la modalità: la finestra del lettore se l'output gli permette, se non video da solo, senza i menu. La fotografia è tenuta in 1.280 × 720 pixel. È conservato nella sessione del browser, non archiviato sul lettore. Il file scaricato rimane sul dispositivo.

Non si tratta di una trasmissione in diretta o di una copia della scrivania del Linux. In standby o senza un programma, la cattura è rifiutata. Attendere circa un secondo tra due applicazioni. La chiave pilota non consente la cattura.

![Zapper, pad di navigazione e immagine scattata nel mpv](images/zapper.png)

## 03 · Selezionare più cartelle

**Esempio: aggiungi una collezione che non è ancora assegnata a nessuna canale.** Copiare i video a `Archives/Voyages` sotto la radice della libreria media o montare il supporto da **Libreria → Archiviazione**. Finire il progetto, quindi scegliere **Libreria → Scansiona → Aggiorna cartelle**. Una volta che la ricerca è completa, aprire **Programmazione → Canali**.

1. Scegliere la canale in **Modifica canale**, o crearne una con **+ Canale**. Il numero deve essere unico tra 0 e 999. Il nome è limitato a 36 caratteri.
2. Sotto **Cartelle del canale**, aperto **› Archivio** e poi **› Viaggi**. Il percorso, sottocartelle, il numero di video e fino a otto tracce appaiono. **↑ Sali di un livello** ritorna al genitore.
3. **Sostituisci** utilizza la cartella aperta come unica fonte. Per mantenere altri, salire su un livello e fare clic su **+ Aggiungi** accanto a `Voyages`. La croce di una cartella rimuove questa sorgente senza cancellare alcun file.
4. Controllare gli episodi e gli orari pertinenti prima di confermare un prelievo. **Salva bozza** applica la nuova griglia. Una nuova lettura della configurazione conferma la registrazione.

Fino a **16 cartelle per canale** e **32 canali**. Lo stesso percorso presente sotto due selezioni nidificate è contato solo una volta nel canale. Il browser scorre attraverso la radice media dichiarata, non il disco del telefono o l'intero sistema Linux. I link simbolici, gli elementi nascosti e `_breaks` non sono sorgenti di canale. Solo le cartelle che il lettore può navigare appaiono: una directory privata di NAS o la cartella di sistema `lost+found` di un disco non dovrebbero impedire al resto della libreria media di vedere.

**E se il disco fosse da qualche altra parte?** Per un volume o un NAS, dichiarare un nuovo profilo [stoccaggio](MAINTENANCE.it.md) e quindi montarlo. Per spostare l'intera libreria multimediale locale, seguire "Altra radice media" nel [Installazione](INSTALLATION.it.md). Il selettore della cartella non sposta o copia i file.

![Due fonti sul canale Horizons: cartella Horizons e sottocartella Archives/Travel](images/programmes.png)

## 04 · Episodio, liste e canali misti

**Qualche episodio o elenco fisso?** Finché la selezione è vuota, il canale utilizza tutti i video idonei delle sue cartelle. Il primo clic su **Aggiungi** nell'elenco degli episodi passa attraverso la selezione manuale. E' diverso dal **+ Aggiungi** nell'esploratore della cartella.

- Trova un titolo, aggiungilo e poi usa **↑** e **↓** per spostarlo. Scegli **In ordine** per seguire questa lista; **Ordine casuale** mixa gli episodi. La selezione manuale accetta fino a 1.000 episodi per canale.
- **Rimuovi** rimuove il titolo dall'elenco, mai il file. Rimuovere l'ultimo titolo o scegliere **Usa tutte le cartelle** torna alla selezione automatica. **Rimuovi canale** rimuove anche i suoi orari dopo la conferma, senza cancellare i video.
- Aprire **Filtri di esclusione** per ignorare le stagioni (`1, 3` ) o i modelli (`*bonus* ; *bande-annonce*` ). Mantenere almeno un video utilizzabile per canale. Controllare che i formati e le referenze in **Libreria → Scansiona** non escludano un titolo scelto.
- Per iniziare **Riproduci**, terminare l'edizione, svegliare il lettore se necessario e scegliere un episodio dalla griglia salvata. Conferma: il titolo riparte dall'inizio della TV.

**Creare una miscela in due minuti**

1. In **Programmazione → Canali**, controllare **Crea canali misti**, poi **Applica opzioni TV**. Raccogliere le cartelle desiderate sulla canale di origine.
2. In **Canali misti**, digitare il prefisso, per esempio `Mix`, e poi il numero di nuovi canali. Scegliere **Genera bozza**. La procedura guidata distribuisce i video delle cartelle, non solo la selezione manuale della canale sorgente.
3. Controllare le canali, i numeri e i titoli proposti, poi **Salva bozza**. La procedura guidata non sovrascrive la canale originale. Una bozza non registrata può essere abbandonata con **Ricarica bozza**.

Il generatore accetta da 1 a 16 nuovi canali entro i limiti dei posti disponibili, almeno un video per canale e un totale di 4.000 titoli per generazione. Le liste prodotte sono fisse. Un nuovo video non entra senza una nuova selezione. Disattivare la procedura guidata non rimuove i canali creati.

### Mediateca intelligente · 1.6.0

Nel **Catalogo**, scegli **Attiva e analizza**. L’analisi locale continua alle successive indicizzazioni e dopo il riavvio. Disattivala per fermare le letture senza cancellare i risultati. Gli originali restano invariati. SHA-256 confronta l’intero contenuto dei file di pari dimensioni. Esegui la prima analisi nei momenti di minor utilizzo. Gli avvisi di `ffprobe` non sostituiscono la decodifica integrale. Gli episodi mancanti si deducono fino all’ultimo numero noto, non fino alla fine della stagione.

Apri la scheda per vedere le tracce e aggiungere tag, raccolte, locandina, banner o sfondo (JPEG da 64 KiB al massimo ciascuno). Usano la stessa cache locale. Assegna un nome ai filtri combinati per riutilizzarli. Con i capitoli di apertura riconosciuti e i controlli di riproduzione attivi, il telecomando web offre **Salta sigla**. I tempi manuali in secondi hanno priorità. Il salto non è automatico.

In **Canali → Canale dinamico**, combina ad esempio Animazione e gli anni dal 1990 al 1999. Verifica l’anteprima prima delle esclusioni, applica la regola e salva la bozza. La regola sostituisce la selezione fissa. Attiva la ricerca automatica dei nuovi video. La data di aggiunta indica la prima indicizzazione dalla 1.6.0. La lingua usa il codice della traccia analizzata e Mai visto usa la cronologia.

## 05 · Programmare la settimana

**Esempio: il primo episodio di sabato e domenica alle 10:30** In **Programmazione → Orari**, fare clic su **+ Fascia oraria**, impostare **Ora di inizio** a `10:30`, scegliere **Fine settimana**, canale e titolo in **Programma**. Finire con **Salva bozza**. È anche possibile controllare ogni giorno o applicare **Da lunedì a venerdì** o **Tutti i giorni**.

**In base al canale** segue la modalità di riproduzione del canale. Un episodio specifico riparte dall’inizio. La programmazione usa l’ora locale del lettore e non lo riattiva. Senza un’ora di fine si imposta solo l’inizio. Con una fine, anche dopo mezzanotte, si può interrompere all’ora prevista o lasciar terminare il video. Un trailer dello stesso canale può precedere il programma se la durata è nota. Gli intermezzi locali possono riempire spazi fino a cinque minuti se la durata lo consente.

Sono ammessi 96 orari. Trascina un programma su un’ora oppure selezionalo con la tastiera o il tocco per impostare i minuti. Lo spostamento di un giorno ricorrente vale ogni settimana. Una data precisa sostituisce le ricorrenze sovrapposte, salvo quelle bloccate. Due date o due ricorrenze non possono sovrapporsi, nemmeno fra canali. Sblocca e salva prima di modificare o eliminare una fascia bloccata.

Nel generatore di bozze copia un giorno o una settimana oppure prepara una settimana automatica, una serata a tema, una maratona, festività o episodi stagionali. Controlla date e titoli nell’anteprima, aggiungili alla bozza e salva. La maratona segue l’ordine del canale, la serata a tema quello di selezione.

![Un appuntamento del weekend nella settimana tipica](images/horaires.png)

### Visualizza la griglia e trova un episodio

In **Programmazione → Palinsesto TV**, scegli uno dei prossimi 14 giorni e avanza di tre ore alla volta. **Ora** torna all’ora attuale. Per esportare un canale, scegli 7 o 14 giorni e **Esporta in XMLTV**. Il file inizia adesso, non dal giorno visualizzato. Se la previsione è incompleta, prova con 7 giorni.

Selezionare un programma per visualizzare il suo record sotto la griglia, con l'immagine e il sommario disponibili. Le slot troppo brevi per un pulsante sono nel menu **Programmazione** sotto il nome del canale. Il nome del canale e **Guarda canale** consentono di zap immediatamente, senza programmare un appuntamento.

**≈** indica una stima e **◆** una pausa di cui si include la durata nota. Pause, cambi di canale e nuove misurazioni possono modificare la previsione. Con la cronologia attiva puoi rivedere dall’inizio i titoli trasmessi ancora disponibili. **Torna alla diretta** tiene conto del tempo trascorso. Cancellando la cronologia si svuota anche l’elenco, non si eliminano i video.

![Demonstration TV Grid in Chrome con i video di test locali](images/epg.png)

Ricercare il banner accetta diverse parole senza accenti, per esempio `depart planetes`. raggruppa pagine e impostazioni, canali per numero o nome, programmi e video attuali. Un risultato video apre il suo file; un risultato di canale consente di zap.

### Configurazione della diffusione

Con accesso all'amministrazione, aperto **Programmazione → Impostazioni di trasmissione**. Scegli il numero di canale per rotazione, tagli e logo. I comandi di riproduzione, la storia e il tempo dello schermo sono tutti circa l'intero disco. Usa **Salva impostazioni di trasmissione**: queste impostazioni non fanno parte della bozza di canale. L'invio e la cancellazione del logo sono immediati.

**Ordine cronologico** completa ogni serie prima di passare alla successiva. Esempio: A S01E02 → A S01E10 → A S02E01 → B S01E01. Per i film, la classifica utilizza i nomi di cartelle e file (2 prima 10), non la data di rilascio TMDB. Questa modalità ignora la priorità dell'invisibile, senza cancellare la storia. Non resetta la lettura a zero.

**Ordine attuale** mantiene il comportamento precedente. **Rimescola a ogni ciclo** cambia il mix ad ogni ciclo. **Rotazione bilanciata** alterna la serie, **A blocchi** canali diversi episodi della stessa serie, **Cronologia intrecciata** interlaces la serie seguendo i numeri di stagione e di episodio. **Evita ripetizioni** spazio viene eseguito entro il limite dei file disponibili. Eccetto in ordine rigoroso o cronologico, con storia attiva, **Dai la precedenza agli episodi non visti** dà la priorità agli episodi ancora da scoprire.

La cornice sotto **Rotazione** mostra fino a otto titoli del canale con il loro numero nell'elenco originale. Questa non è la posizione del diretto: vedi **Palinsesto TV** per gli orari. L'impostazione **Identità visiva** mostra il nome o PNG della canale con la posizione e l'opacità prescelti. Nel **Riproduzione e monitoraggio**, provare salti, offset audio e riprendere su un esempio a 12 min 30. Le anteprime non cambiano la lettura. Il caricamento e la rimozione del PNG sono immediati.

![Panoramica di rotazione, condimento e recupero in Chrome](images/policies.png)

Le seguenti opzioni sono disabilitate all'inizio. Attiva solo quelle che ti interessano:

- **Pause personalizzate**: Gettare le clip in `_breaks` o le sue sottocartelle, quindi aggiornare la libreria. Scegliere la cartella, la frequenza in episodi, jingles, il numero massimo di clip e durata. Il minimo è un obiettivo secondo le clip disponibili e la loro durata nota; il massimo interrompe la clipping. Senza personalizzazione, l'impostazione generale rimane applicabile a meno che non si verifica **Ignora gli intervalli globali su questo canale**.
- **Mostra logo o nome**: Scegli l'angolo e l'opacità. Senza il logo PNG (640 × 360 massimo, circa 67 KB), il nome del canale serve come un dressing.
- **Comandi di riproduzione**: Dal **In diretta**, pausa, riprendere, spostare o fare un passo indietro dal numero selezionato di secondi, ripetere o modificare l'episodio. Il cambio audio viene memorizzato in millisecondi. Abbina le chiavi di tua scelta nel **Lettore → Telecomando**; le associazioni esistenti non cambiano automaticamente. In streaming, il ritorno a un canale si unisce al diretto.
- **Cronologia di visione locale e ripresa**: Trova gli episodi iniziati nel **In diretta → Continua a guardare**. **Libreria → Cronologia** presenta la progressione, le date e le statistiche per serie e canale. Segna un episodio visto o non visto, o cancella la storia. Disabilita il tracciamento non cancella i dati già registrati.
- **Limita il tempo di visione**: Impostare i minuti e la settimana e il fine settimana consentiti variano separatamente, all'ora locale del lettore. Esempio: `08:00-11:00,16:30-20:00`. Impostare il reset e l'avvertenza. Le pause, i salti e gli interludi non consumano il budget. Alla scadenza, il lettore sarà in standby, eventualmente alla fine dell'episodio iniziato. Il tempo rimanente è visibile nel **In diretta**. Le esenzioni 15 o 60 minuti sono temporanee e annullabili nel **Impostazioni di trasmissione**.

**Identità del canale.** Scegli Vintage 70, VHS 80, TV 90, Satellite 2000, Moderno o Personalizzato. L’anteprima non modifica la trasmissione. Regola carattere e colore oppure usa i colori stagionali. Attiva il logo per animare il PNG o il nome. Il banner appare cambiando canale o premendo Info. Se la durata è nota, il programma successivo viene annunciato negli ultimi 30 secondi.

Il video di apertura proviene da `_breaks` e dura fino a 15 secondi quando si seleziona il canale. Scorrimento e ricerca della frequenza sono effetti visivi. In assenza di programmi, scegli il monoscopio o la schermata di chiusura e scrivi fino a 48 caratteri. Disattiva il tema per ripristinare la vista abituale.

Dopo la scansione, scegli un video o un file audio (WAV, MP3, FLAC, M4A, OGG) da `_breaks` per la sigla. I file audio sono esclusi dagli intermezzi automatici.

## 06 · Abilitare le 12 opzioni TV

Tutti sono **Disattivato all'inizio**. Controllare una funzione per vedere il suo effetto sul bersaglio. **Anteprima** consente di confrontare le opzioni controllate o tornare a **Solo monoscopio**. I programmi sono fittizi: l'anteprima non controlla la TV e non collega il servizio vocale.

**Applica opzioni TV** attiva senza riavviare tutte le scelte in sospeso, comprese quelle delle altre pagine indicate nella conferma. Essi sono tenuti cambiando le pagine e rimangono indipendenti dal progetto. **Ricarica opzioni TV** permette di abbandonarli dopo la conferma. Questo pulsante rilegge anche lo stato della voce.

| Opzione | Pagina di regolazione | Utilizzazione |
| --- | --- | --- |
| Guida illustrata | Lettore → Vista TV | 4 o 6 canali per pagina, con o senza la trama del programma selezionato. |
| Mosaico | Lettore → Vista TV | 4 o 6 miniature locali per pagina con il nome del canale o il titolo del programma. Non sono flussi video simultanei. |
| Televideo | Lettore → Vista TV | Colori classici o ambra, testo normale o grande. ↑ ↓ per scorrere i canali, ← → per sfogliare le descrizioni del programma attuale e del successivo. |
| In onda | Giocatore → Vista TV | **Ora** o `KEY_EPG`: programma di ogni canale. |
| Programma successivo al cambio di canale | Giocatore → Vista TV | Fascia automatica con titolo attuale e successivo. |
| Selettore episodi sulla TV | Giocatore → Vista TV | **Episodi** o `KEY_F2`: scelta nel canale appuntito. |
| Pubblicità e jingle | Programmi → Catene | Una clip locale tra due episodi. |
| Profili CRT a distanza | Giocatore → Immagine | **CRT** o `KEY_F3`: modifica temporaneamente il rendering. |
| Modalità notte | Lettore → Standby | **Ora di andare a letto** o `KEY_F6`: programmare o annullare il passaggio allo standby. |
| Crea canali misti | Programmi → Catene | Genera liste da controllare. |
| Rileva nuovi video | Libreria mediatica → Analisi | Doppio cambio automatico. |
| Controllo vocale remoto | Sistema → Integrazioni | Controllo vocale opzionale dopo la configurazione del conto. |

![Display TV: fascia, volume e impostazioni](images/options.png)

## 07 · Mostrare la guida TV illustrata

In **In diretta**, premere **Guida**, o utilizzare la chiave assegnata sul telecomando. Il menu appare in TV. Il mosaico appare direttamente se le illustrazioni sono pronte. Se il primo rendering supera i 350 ms o se il carico non riesce, la guida rimane in modalità testo fino a quando non è chiusa per evitare l'alternanza tra le due presentazioni. Chiudere e riaprire la guida per riprovare il mosaico. Il pulsante **Ora** apre un'altra vista: l'elenco dei programmi per canale. Le frecce attraversano il mosaico, **OK** apre il canale. Per visualizzare i suoi episodi senza zapper, posizionare sulla sua piastrella e quindi premere **Episodi**. Il menu si chiude dopo circa un minuto senza interazione.

Ogni vista si configura separatamente e si può provare in anteprima anche se disattivata. Dopo aver applicato le modifiche, **Guida** (`KEY_HOME`) mostra solo le viste attive nell’ordine indicato, poi chiude il menu.

Il mosaico adatta le dimensioni delle miniature al numero di canali: 2 × 2 per quattro, 3 × 2 per sei. Il contatore indica la pagina. Dettagli sotto la selezione e la barra di avanzamento utilizzano le informazioni disponibili sul lettore.

![Esempio Studio calcolato con il motore di rendering TV e le miniature dimostrative](images/guide-preview.png)

![Mosaic TV con illustrazioni dei sei canali dimostrativi](images/mosaique.png)

**Metti le sue illustrazioni.** Posto `tile.jpg` o `tile.png` vicino al video, nel file stagionale o seriale. Il lettore cerca prima vicino all'episodio, torna alla libreria e poi prova la cartella del canale. Questo permette di avere diverse illustrazioni su un canale misto. Senza un file idoneo, viene prodotta localmente una miniatura numerata.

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

Ad esempio, utilizzare un'immagine di paesaggio di 1.280 × 720, con il soggetto al centro. Immagini oversize (più di 8 Mio, più di 8.388,608 pixel o un lato superiore a 8.192 pixel) e collegamenti simbolici vengono scartati. Non è richiesto alcun download di poster.

## 08 · In onda adesso

**Ora** visualizza l'elenco delle canali con il programma corrente o quello che si trova selezionandole. La linea attiva indica il canale che si sta guardando. Con le frecce, scegliere un'altra linea e poi **OK** a zap. Utilizzare **Indietro** per chiudere senza cambiare la canale.

![Guida TV ai programmi attuali](images/direct.png)

La guida è costruita dai tuoi video. Non è una guida del canale radio o un file EPG fornito da Internet. **Ripresa per canale** trova il punto memorizzato. **Trasmissione continua simulata** calcola l'emissione dall'orologio; finché la lunghezza di un file non è stata misurata, è una stima.

**Zapping**, attiva **Programma successivo al cambio di canale** per leggere i titoli attuali e successivi. L'anteprima non consuma un episodio della lista casuale. Un cambio manuale, l'orario o la nuova griglia possono cambiare ciò che verrà effettivamente rilasciato. Le bande sono distinte dalla guida e dai tasti del volume.

**Risoluzione dei problemi veloce.** Se **Ora** non risponde, controlla che questa specifica opzione venga controllata, che la TV sia sveglia e che la transizione sia completata. In un profilo della VM `headless`, il video viene decodificato senza una superficie di visualizzazione: la cattura video da sola non consente di vedere la guida.

## 09 · Seleziona un episodio in TV

1. Attiva **Selettore episodi sulla TV**. Dalla riproduzione normale, **Episodi** visualizza i titoli della canale corrente. Da una guida, il pulsante utilizza la canale evidenziata, anche se non è quella che stai guardando.
2. Vai su o giù per scegliere un titolo. Utilizzare a sinistra o a destra per passare da una pagina all'altra se l'elenco è lungo. **OK** inizia l'episodio scelto. **Indietro** torna alla guida madre o alla lettura.
3. Se il lettore dice "Episodio non disponibile", controlla il supporto e le esclusioni. Nel **Libreria → Scansiona**, aggiorna le cartelle e poi salva. Un episodio assente non viene sostituito da un percorso arbitrario.

![Selettore di episodi in TV, con titolo attivo evidenziato](images/episodes.png)

**Pubblicità e jingles.** Posizionare i clip brevi in `_breaks` sotto la radice media. Dopo l'aggiornamento, controllare il contatore clip in **Programmazione → Canali**, attivare **Pubblicità e jingle** e applicare. Alla fine naturale di un episodio, il lettore intercal un clip, quindi lancia l'episodio programmato. Le clip passano a turno. Non c'è inserimento a ogni zapping o controllo pubblicitario esterno. Un taglio bloccato è limitato a cinque minuti.

**Modalità notte.** Premi **Ora di andare a letto**. Se mancano al massimo 25 minuti, il lettore passa in standby a fine episodio. Altrimenti, o se la durata è sconosciuta, l’attesa è di 15 minuti al massimo. Se la riproduzione termina naturalmente prima, lo standby può iniziare in anticipo. Premi di nuovo per annullare il timer. Cambiare canale non lo annulla. Il timer non arresta Linux.

## 10 · Associare i tasti del telecomando IR

Imparare si riferisce ai codici chiave Linuxdsun **ricevitore dedicato** configurati sul lettore, ad esempio un FLIRC. Non riprogramma il ricevitore e non registra i segnali infrarossi grezzi. Se due pulsanti emettono lo stesso codice, prima assegnare loro due codici separati nel ricevitore.

**Qualche codice ricevuto?** Testare una chiave conosciuta, quindi riavviare l'ascoltatore per il nuovo pulsante. Se solo il pulsante rimane silenzioso, programmalo nel software FLIRC su una chiave tastiera gratuita prima di ricominciare. Per ottenere OK direttamente con le impostazioni predefinite, selezionare **Invio** in FLIRC e quindi premere questo pulsante. Non eliminare il resto delle associazioni. Se nessun pulsante risponde, controlla che il ricevitore sia aperto. Una chiave ricevuta (`KEY_…` o `BTN_…` ) senza azione appare provvisoriamente nell'elenco; viene memorizzata solo dopo la registrazione.

**Un tasto non risponde?** Prova prima un tasto funzionante e poi quello nuovo. Avvia l’ascolto separatamente per ciascuno. Se solo il nuovo tasto non viene rilevato, seleziona un tasto libero della tastiera nel software del ricevitore USB e premi il pulsante fisico. Per confermare scegli Invio (`KEY_ENTER`). Usa l’apprendimento manuale senza azzerare il ricevitore per conservare le associazioni. Ricollega il ricevitore, verifica che sia aperto e riavvia l’ascolto. Inserire un codice in Studio non programma il ricevitore.

**OK / Convalida.** In **Lettore → Telecomando**, fare clic su **Ascolta un tasto**, premere un pulsante gratuito, scegliere **OK / Conferma** e fare clic **Salva tasto**. Non selezionare la chiave dell'orologio.

**Guida TV e associazione.** Attiva **Guida illustrata** in **Lettore → Schermo TV**. In **Lettore → Telecomando**, scegliere **Muto** (default), **Info** o **Disattivato**, quindi **Salva scorciatoia**. Durante la riproduzione, fuori menu, tenere premuto il pulsante per tre secondi e poi rilasciare per aprire la Guida. Una breve pressa su Muet taglia o ripristina il suono. In standby, la stessa lunga stampa apre l'associazione. Nella schermata di selezione dei ruoli, convalida la scelta. Se il ricevitore emette diversi clic invece di una presa, assegna un pulsante gratuito a **OK / Conferma**.

**Associazioni dei tasti** visualizza una riga per codice riconosciuto, anche senza personalizzazione. « 0 Studio · 0 YAML · 57 per impostazione predefinita » significa che 57 codici tastiera hanno un'azione predefinita, non sono stati rilevati 57 pulsanti. Pulsante infrarosso → le associazioni di codice della tastiera rimangono nel ricevitore programmabile. **Mostra codici per azione** permette loro di essere raggruppati per funzione. Il filtro `keyboard_name_filter` seleziona il ricevitore; non descrive i suoi pulsanti fisici. **Studio** è dato priorità su `input.key_overrides` (**YAML** ), quindi sull'azione **Predefinito**. Per identificare un pulsante senza cambiarlo, utilizzare **Ascolta un tasto** e non fare clic su **Salva tasto**.

**Standby / riattivazione** sospende o riprende la riproduzione senza spegnere il dispositivo. Cercare standby per vedere i tasti associati. Con il volume del lettore, `power_off_on_min_volume` attivo e `power_off_command` vuoto, premere di nuovo **Volume −** a volume zero con il muto disattivato mette anche Studio in standby. Un comando di arresto locale può cambiare questo comportamento. **Esci dal lettore** non spegne Linux.

**Spegnere il dispositivo (opzione FLIRC).** Chiudere prima la guida o il mosaico. Se la scheda consente lo spegnimento, tenere premuto un tasto di standby per **3 secondi** e rilasciarlo al messaggio. Attendere il conto alla rovescia sul televisore. Per confermare, **premere brevemente lo stesso tasto entro 10 secondi**. Senza messaggio sulla TV non confermare. Un altro tasto o la scadenza annulla la richiesta. Per una prova senza spegnimento, lasciare scadere il tempo. Né il telecomando web né HDMI-CEC possono confermare. Una pressione breve normalmente attiva o disattiva lo standby. Dopo lo spegnimento completo serve un modo per riaccendere il dispositivo.

1. Aprire **Lettore → Telecomando**. Controllare lo stato del ricevitore. Fare clic su **Ascolta un tasto**, quindi premere il pulsante una volta nel **15 secondi**. La chiave catturata non esegue la sua vecchia azione durante l'apprendimento. **Interrompi ascolto** interrompe la richiesta.
2. Controlla **Codice Linux**. Ad esempio, utilizzare `KEY_F4` per un pulsante gratuito. Se il codice è noto, inseriscilo manualmente. Scegliere **Azione TV** → **Guida illustrata** e fare clic su **Salva tasto**. Attivare anche l'opzione corrispondente.
3. Metti alla prova il pulsante. In **Associazioni dei tasti**, **Modifica** riprende la linea; **Ripristina** rimuove la personalizzazione e rende la funzione di base. L'azione **Disattiva** neutralizza la chiave. I messaggi rimangono dopo il riavvio.

![Esempio di personalizzazione di KEY_F4 come guida illustrata](images/telecommande.png)

All'esterno dei menu, le frecce in alto / giù cambiano canale e sinistra / destra regolare il volume. In un menu, spostano la selezione. `KEY_OK` e `KEY_ENTER` validano; `KEY_BACK` invertisce o richiama l'ultima canale. Evitare `KEY_ESC` e `KEY_Q` chiavi di uscita per funzioni comuni.

Se **Ascolta** non è disponibile, controllare `keyboard_name_filter` o `keyboard_devices`, i diritti del conto sul ricevitore e modulo `evdev`. Il codice ricevuto scade sul lato lettore dopo 30 secondi; solo un incarico esplicitamente registrato diventa permanente.

**Esporta** salva solo incarichi personalizzati da Studio nel `nostalgiabox-ir.json`. Non è né una copia del ricevitore né un backup del file YAML. Prima d-**Importa**, esportare le impostazioni correnti. Controllare le modifiche proposte: confermare sostituisce Studio assegnazioni; un tasto omesso ritorna alla sua definizione o default YAML.

## 11 · Regolare l’immagine e i profili CRT

In **Lettore → Immagine**, scegliere **Senza CRT · colori originali**, **CRT attenuato**, **Arcade**, **Videocassetta VHS**, **Bianco e nero**, **Pellicola da 35 mm**, **Cartoni animati** o **TV portatile**. Ogni profilo regola gli effetti e i colori, senza toccare il formato o le transizioni. L'attenzione è indicativa: la TV cambia solo dopo **Salva bozza**. **Inquadra in 4:3** mantiene le proporzioni aggiungendo bande.

La curvatura e gli angoli disegnano il tubo; la viticoltura oscura i bordi. Impostare le linee di scansione, fosfori RGB, alo, sfocatura, grano e colore offset separatamente. Quindi regolare luminosità, contrasto, saturazione, gamma e tinta. Per un dispositivo a bassa potenza, avviare senza effetto e gradualmente salire. Disattivare il tubo mantiene i valori.

Nella parte superiore di **Lettore → Schermo TV**, lo schermo reagisce a caratteri, punti di colore del testo e volume spenti, e halo. Clicca su **Banner**, **Volume e messaggio** o **Cambia canale** per testare le durate; zero secondo mantiene la benda o il volume visualizzato. **Vista fissa** unisce il banner e il volume. Le guide sono generate con il motore TV e programmi fittizi. L'animazione degli effetti e i testi rimangono simulazioni, non cattura televisivi.

**Fonti retrò inclusi.** Nel **Lettore → Schermo TV**, scegli un carattere e confronta il banner, i numeri e il volume sull'anteprima offline.

- **Arcade e pixel**: Premere Start 2P, Silkscreen, Jersey 10 e Tiny5.
- **Terminale e VHS**: VT323 e Share Tech Mono.
- **generici**: Audiowide, più veloce e Rubik Mono One.
- **Manoscritti e scanalature**: Pacifico, Aragoste e Modak.
- **Linee, rilievo e contorni**: Monoton, Bungee Inline, Bungee Shade e Bungee Outline.

Il menu offre solo caratteri disponibili sul lettore. I font privati già riconosciuti rimangono utilizzabili. Il browser riceve le anteprime in immagine, mai i file di carattere. Se un font privato selezionato scompare, l'unità ritorna a VT323 all'avvio senza perdere le canali.

I font retrò e le loro licenze SIL OFL 1.1 appaiono nel `nostalgiabox/assets/fonts/`. I file provengono da [Google Fonts](https://github.com/google/fonts/tree/d50d12f162efc7bde4ce60f64b03949c56c9f317/ofl), con [versione statica di Tiny5](https://github.com/google/fonts/tree/f265cc2d8e08067dac782ba633458b97661ab85d/ofl/tiny5) per il rendering TV.

In **Lettore → Schermo TV**, scegliere il **Nessun effetto**, **Effetto neve** o **Disturbo digitale** transizione, la sua durata e la manutenzione dell'immagine senza effetto. In **Immagine**, **Reimposta anche le proporzioni e le transizioni** restituisce gli effetti, i colori, l'inquadratura e le transizioni al loro valore di partenza nella bozza. Controllare entrambe le pagine prima di salvare.

**Profili CRT a distanza** temporaneamente scorre Soft Tube, VHS, Nessun filtro poi Studio. Una modifica in Studio o disattivazione dell'opzione rende l'impostazione salvata. Questa scorciatoia non sostituisce il profilo permanente o l'uscita audio.

![Immagine: filtri di messa a fuoco, preimpostazione, inquadratura e tubo](images/image.png)

## 12 · Configurare riproduzione, audio e rete

**Lettore → Leggendo.** Scegliere la canale di partenza e, in modalità di recupero, la possibile priorità all'ultima canale memorizzata. Le modalità sono **Ripresa per canale**, **Avvia con scostamento** e **Trasmissione continua simulata**. Gli offset minimi e massimi si applicano a nuovi episodi di recupero e diffusione continua. In **Programmazione → Canali**, lasciare vuoto il seme per cambiare la miscela ad ogni inizio.

**Lettore → Suono e sottotitoli.** Impostare il volume di avvio, nessun volume, uscita, traccia audio preferita e sottotitoli in base alle tracce disponibili. Prova **Automatico** dopo aver cambiato hardware. In **Lettore → Standby**, l'orologio di volume minimo richiede un ulteriore supporto zero sul telecomando. Un vecchio comando di arresto del sistema configurato localmente può rimanere una priorità. Sotto **Lettore → Schermo TV**, scegliere font, colori, halo e durata del messaggio.

**Lettore → Leggendo.** Regolare la cache in secondi e il suo limite di memoria. Il prossimo precarico è per il recupero. Il riavvio dopo il blocco e l'intervallo di backup sono separati. In **Libreria → Scansiona**, **Includi sottocartelle** e le estensioni si applicano a tutte le canali. Controllare che nessuno diventa vuoto.

**Sistema → Backup → configurazione portatile.** In amministrazione, salvare la bozza e le opzioni TV e quindi scegliere **Esporta impostazioni**. Sul nuovo lettore, preparare i media e andare in standby. Con **Importa e mostra anteprima**, controllare i nomi dei canali e le opzioni prima di confermare. **Anteprima delle impostazioni precedenti all’ultima importazione** consente di tornare alle impostazioni pre-import. Vedere [Ambito di trasferimento](MIGRATION.it.md).

![Esportazione e importazione delle impostazioni Studio](images/backups.png)

**Ripristina versione precedente** cancella solo un'edizione locale dei canali, degli orari e delle impostazioni del lettore. Questa operazione può cambiare il programma corrente. Non cambia software, file video, chiavi, opzioni TV o chiavi.

![Giocatore: Boot, cache e salvare le posizioni](images/settings.png)

**Sistema → Rete**. Come amministratore, scegliere Ethernet o Wi-Fi e poi DHCP o IPv4 statico. Per un indirizzo fisso, inserire un IP privato libero, la maschera ed eventualmente gateway e DNS. La metrica imposta la priorità delle rotte.

- **Accesso HTTPS automatico**. Impostare `NBX_BIND=auto` invece di un indirizzo fisso per avviare Studio anche senza Wi-Fi. Studio segue gli IPv4 privati delle schede Ethernet e Wi-Fi attive anche al cambio di indirizzo. Mantenere le restrizioni di `NBX_ALLOW`. Riservare gli indirizzi e includerli nel certificato, che non viene rigenerato automaticamente.
- **Accesso HTTPS aggiuntivo**. Dall’indirizzo principale confermare un altro IPv4 privato attivo. Riservarlo sul router e verificare il certificato per entrambi gli IP. I client autorizzati non cambiano. L’IP principale rimane necessario all’avvio. Se l’IP cambia, l’accesso non viene trasferito automaticamente.
- **[IPv4](INSTALLATION.it.md)**. Eseguire la prova senza riproduzione e con un accesso alternativo. Dopo la riconnessione, controllare indirizzo e certificato e confermare entro 120 secondi. Senza conferma il servizio tenta di ripristinare le impostazioni precedenti. DHCP può assegnare un altro indirizzo.

## 13 · Monitorare la riproduzione e i nuovi video

**Sistema → Informazioni** si aggiorna ogni cinque secondi quando la scheda è visibile. **Aggiorna** richiede una lettura immediata. La parte superiore indica la trasmissione e la sua progressione durante la riproduzione. Questa consultazione non sveglia il lettore. Un trattino indica una misura non disponibile, non un valore zero.

**Biblioteca** totalizza gli episodi dei canali: un video condiviso da diversi canali può contare più volte. Confrontare la definizione, il formato, la decodifica, il buffer e le immagini perse. Su una fonte di rete che schizza, confrontare lo stesso file localmente prima di aumentare la cache. I sensori disponibili dipendono dalla scheda e dal sistema. **Montaggio esterno** non garantisce che ogni NAS risponde; vedi **Archiviazione** per i dettagli.

![Record di lettura, canali, macchina, connessioni e versioni](images/information.png)

**Libreria → Scansiona → Rilevazione di nuovi video.** Una volta abilitata questa opzione, il lettore confronta due scansioni stabili a circa un minuto d'interval prima di applicare una modifica. Lasciare la finitura della copia. Le liste manuali rimangono fissi e l'opzione non crea una canale per ogni nuova cartella. Una condivisione mancante non deve svuotare una canale corrente. Se l'editor era già aperto, ricaricarla dopo aver salvato la vostra bozza.

Per un risultato immediato, lanciare **Libreria → Scansiona → Aggiorna cartelle**, controllare i titoli poi **Salva bozza**. Lasciare 15 secondi tra due richieste. I formati riconosciuti sono MP4, MKV, AVI, M4V, MOV, WebM, MPG, MPEG e TS, soggetti al filtro di estensione e decoder. Posizionare i file in una sottocartella radice. Il catalogo accetta fino a 30.000 voci sotto i file di primo livello e 16 livelli aggiuntivi. Oltre a questo, ridurre la radice o dividere le collezioni prima di riavviare la ricerca.

### Trovare o correggere un film

In **Libreria → Catalogo**, ogni video occupa una linea. Il titolo, l'anno e il numero di episodio sono dedotti dal nome se possibile. Estratti e risoluzioni rimangono accessibili. Filtro per anno, genere o stato del file. In **Scheda → File**, è possibile controllare il nome completo prima di effettuare una correzione. Una correzione è locale: non rinomina il video e non cambia il programma.

Una carta può ricevere un poster JPEG (fino a 64 Kio). Svuotare la cache del poster conserva i file e i file video. In caso di fonte non disponibile, l'ultimo catalogo noto viene utilizzato per la consultazione, non per la lettura. Studio non mette in discussione TVDB o IMDb.

**Metadati automatici** → **Attiva**: Basta confermare le ricerche online una volta. Non è richiesto nessun account. Il lettore elabora video già indicizzati e poi nuovi file dopo la scansione, anche browser chiuso. Per rilevare le aggiunte senza intervento, attivare anche **Rileva nuovi video**. Il gateway invia il titolo dedotto, l'anno e il numero di episodio quando sono noti, mai il percorso completo o il video. Un titolo dedotto può derivare dal nome del file. Disabilita ricerche mantiene i record e non ricorda una richiesta già andato.

Sono esclusi estratti riconosciuti, fonti offline e record già registrati. I risultati incerti rimangono invariati; gli errori temporanei vengono recuperati. Il filtro **Metadati automatici** distingue i risultati registrati automaticamente dalle correzioni manuali. I campi e la lingua dipendono dalla fonte. **Schede incomplete** consente di individuare i video mancanti il riassunto o il genere. Per correggere un record, modificarlo e salvarlo: non sarà sostituito da un ulteriore trattamento.

**Fonti senza chiave.** Per un film, [Wikidata](https://www.wikidata.org/) fornisce dati strutturati in francese (CC0), tra cui una descrizione spesso breve, senza un poster. Per un episodio, [TVmaze](https://www.tvmaze.com/) fornisce, sulla disponibilità, il titolo, il sommario a volte in inglese, la data, la durata, il genere e un poster seriale. I testi TVmaze sono convertiti in testo normale e possono essere abbreviati; i dati e gli adattamenti sono sotto [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Il riferimento del record indica la fonte. Un anno conosciuto deve corrispondere. In caso contrario, è accettato un solo titolo tra le partite esatte. Per una serie, indicare anche la stagione e il numero, ad esempio. `Sherlock (2010)/Saison 1/02 - Le Banquier aveugle.mp4` o `Sherlock.S01E02.mp4`.

**TMDB è facoltativo.** Se una chiave è presente, Studio prova prima TMDB. Nel catalogo, **Lingua delle schede TMDB** definisce la lingua della successiva ricerca manuale e automatica per tutti gli utenti del lettore. French is used by default. I registri esistenti non sono riscritti. Per cambiare la lingua di un file esistente, riavviare una ricerca manuale e controllare il risultato prima di salvarlo. Alcune traduzioni potrebbero mancare dal fornitore. Le classifiche di età rimangono francesi. Nella parte superiore del **Catalogo**, aperto **TMDB · aggiungi una chiave API**. Con l'accesso di amministratore, immettere il tasto API v3 o il token TMDB e quindi scegliere **Salva chiave**. Il valore rimane sull'unità e non visualizza più. La registrazione non controlla la chiave online. **Rimuovi chiave** tiene i registri. Se la chiave è gestita dal sistema, è la priorità e solo l'amministratore di sistema può cambiarla.

Nella registrazione, **Titolo da cercare su TMDB** e **Anno (facoltativo)** prendono i valori del record senza cambiarli. Scegliere **Film** o **Serie TV**. Per un episodio, controllare il suo numero nel record (ad esempio `S01E03` ) e utilizzare il primo anno di trasmissione della serie. Cliccare su **Cerca su TMDB** o premere **Invio** in un campo di ricerca. Senza risultato, il titolo è selezionato: correggere o cancellare l'anno, quindi premere **Invio** di nuovo.

Un singolo risultato pre-riempisce il modulo e carica il poster se disponibile. Se ci sono più di uno, fare clic su quello appropriato. I campi e il poster modificato a mano dall'apertura del disco sono tenuti. Se i dettagli non sono disponibili, scegli un altro risultato o riavvia la ricerca. Controllare le informazioni, quindi fare clic su **Salva scheda** per tenerlo. L'applicazione ad altri episodi rimane facoltativa.

L'apertura di un record non inizia una ricerca. Senza l'attivazione dei record di dati automatici, l'aggiornamento delle cartelle non richiede ai fornitori. È sempre possibile inserire manualmente i campi su una scatola il cui database locale è disponibile.

## 14 · Montare una condivisione NAS o individuare un’unità USB

**Libreria → Archiviazione** indica il **Supporti rilevati dall'unità** nella cartella media: percorso locale, tipo (ad esempio SMB / CIFS) e modalità di montaggio. Una partizione già montata da Linux rimane utilizzabile anche senza profilo Studio. Solo il **Profili gestiti** permette di agire su un mezzo. Per rivedere lo stato, fare clic su **Aggiorna**. La preparazione iniziale è fatta sulla macchina: vedi [politica e diritti](MAINTENANCE.it.md). L'interfaccia non richiede la password di NAS.

1. Nella mappa del profilo, controllare la fonte e la destinazione. Cliccare su **Monta** e confermare. Attendere **Montato in sola lettura**. Se un punto è già occupato o non conforme, non forzare il suo smantellamento.
2. Aggiornare le cartelle in **Libreria → Scansiona**, quindi aprire il nome del profilo in **Programmazione → Canali**. Selezionare il suo sotto-albero, salvare ed eseguire un titolo. Il montaggio del disco non lo associa automaticamente a una canale.
3. Su un profilo USB autorizzato, scegliere **Attiva riconnessione**. Preferenza viene mantenuta per l'identificatore di volume e UID. L'agente controlla la sua presenza all'avvio e circa ogni 15 secondi. Per aggiornare anche i titoli, attivare separatamente **Nuovi video**.
4. Prima della rimozione, posizionare l'unità in standby e attendere che le analisi siano completate. **Disattiva riconnessione** → **Smonta** → attendere la conferma. Se il supporto è occupato, smettila di leggerlo. Un altro disco non è automaticamente accettato invece di quello precedente.

Se la procedura guidata sorgente è stata attivata al posto dei profili convenzionali, scegliere un mezzo autorizzato, testare la riproduzione, quindi specificare un nome e una modalità di connessione. Rimuovere una configurazione non elimina i video. Un supporto gestito dal sistema che è accessibile nella scrittura host non può essere smontato da Studio, anche se il lettore lo vede come in sola lettura.

Quando si monta un disco USB autorizzato, la procedura guidata verifica la lettura e salva la sorgente in modalità manuale. Una condivisione di sistema protetta e autorizzata si può montare o smontare senza aggiungerla a Studio. Il solo rilevamento non autorizza queste operazioni.

![Dimostrazione delle mappe dei profili SMB, NFS e USB](images/storage.png)

L'agente non installa la condivisione del server e non formatta i media. In VM, controlla il trasferimento USB. Un profilo assente è diverso da un mezzo assente: il primo è una preoccupazione politica, quest'ultimo è un problema materiale o di connessione.

## 15 · Scegliere la procedura di aggiornamento corretta

**Sistema → Aggiornamenti → Giocatore.** La versione e la modalità di installazione riguardano l'unità corrente. Una copia non-deposit Git viene aggiornata implementando un nuovo archivio, preservando la configurazione e i dati. Un clone presente altrove non aggiorna questa copia.

**Vedere rami e uscite GitHub.** Il repository proposto è `Flobul/NostalgiaBox-Studio`. Se GitHub lo riferisce in privato o inosservabile, Studio non passa automaticamente a un altro progetto. Scegli un repository e poi avvia la consultazione. Seleziona una filiale per vedere la data dell'ultimo commit, anche senza rilascio. Le versioni sono comuni al repository. Questa consultazione non installa nulla e non consente un nuovo profilo di aggiornamento.

**Avvertenza: Installazione del progetto originale `landonbtw/NostalgiaBox` invece di Studio rimuove l'interfaccia web.** Lo spettatore non cambia il lettore.

**Profili Git.** Selezionare **Cartella del clone**, **Repository HTTPS** e **Ramo di origine** da combinazioni approvate. Per la forcella, aggiungere il profilo in `/etc/nbx-maint/policy.json` come spiegato in [Manutenzione](MAINTENANCE.it.md). **Verifica versione** confronta le revisioni senza sostituire i file dall'unità. Controllare gli ID e il numero di commit. **Applica questa versione** richiede conferma. Viene rifiutata una storia clona o divergente modificata. Dopo il successo, riavviare l'unità localmente per caricare la nuova versione. Il pannello e i componenti preferiti rimangono separati.

**Sistema operativo.** Il numero di aggiornamenti noti proviene da dati locali. **Dettagli tecnici** raggruppa la loro data, le versioni e l'elenco dei pacchetti. In modalità **Solo la consultazione**, Studio non può installare nulla. Altrimenti, fare clic su **Verifica aggiornamenti** per ottenere una proposta senza installare nulla. Controllare il risultato e confermare **Applica gli aggiornamenti di Linux**. I servizi possono riavviare: lasciare che l'unità si accende. Studio non riavvia automaticamente la macchina.

Un solo lavoro alla volta. Un'anteprima è valida per un massimo di dieci minuti, per una sola conferma. Se la connessione cade, utilizzare **Aggiorna** per controllare ciò che è successo prima di ricominciare. Anche senza l'agente, **Immagine TV** funziona con la chiave di amministrazione.

![Aggiornamenti, selezione forche e vera cattura JPEG; APT disabilitati in questo esempio](images/updates.png)

## 16 · Integrazione e risoluzione dei problemi

**Comandi vocali.** Il collegamento a Google Home usa Sinric Pro, un servizio esterno facoltativo. Configura il dispositivo TV, il modulo e le tre chiavi locali come indicato in [Integrazioni](INTEGRATIONS.it.md). Attiva l’opzione in **Sistema → Integrazioni**, applica e conferma la connessione. Collega l’account in Google Home. Chiedi un volume preciso e verifica il risultato in **Cambia canale**. Il lettore supporta anche standby, riattivazione, disattivazione dell’audio e selezione dei canali per numero. Le formule disponibili dipendono dal servizio.

**Pilotaggio esterno.** Aperto **Sistema → Integrazioni → API locale**. Sono inclusi l'indirizzo del lettore e gli esempi HTTP, Jeedom (blocco script PHP) e Home Assistant (comando REST e `secrets.yaml` ). Il pulsante **Scarica il kit Jeedom** fornisce il client PHP e il certificato pubblico. Trasferire la chiave del conducente indicata dal `LoadCredential=automation:` al lettore (ad es. `/etc/nbxweb/jeedom.token` ), mai la chiave di amministrazione. Avere il certificato HTTPS del lettore riconosciuto dal server di casa. Inizia con `GET /api/state` prima di inviare `POST /api/command`: l'esempio del volume restituisce il suono al 25%. I comandi `mute` e `standby` invertono lo stato; dopo un periodo di tempo superiore, rileggerlo prima di riprovare. Questo diritto non consente di modificare le canali, prendere una cattura, o eseguire un aggiornamento. Vedere [Integrazioni](INTEGRATIONS.it.md).

| Sintomi | Azione da provare |
| --- | --- |
| Nessun accesso dal telefono | Controllare l'IP del lettore, la porta, il certificato e l'elenco dei clienti accettati. La configurazione iniziale ascolta solo il loop locale. |
| Chiave negata o accesso limitato | Utilizzare la chiave di amministrazione. Non incollarlo in URL. Dopo il rinnovo, riconnettersi. |
| File mancante | Controllare il punto di montaggio, i diritti del lettore e la radice. Terminare la bozza, quindi aggiornare le cartelle. |
| Registrazione rifiutata | Controllare i numeri vuoti, i giorni, le esclusioni e le canali. In caso di conflitto, scrivere il progetto prima di ricaricare. |
| Nessuna cattura | Sveglia il lettore, esegui un programma, aspetta che la transizione sia finita. Il profilo senza schermo può fornire solo video. |
| Una chiave non reagisce | Controlla il ricevitore, il suo codice Linux e l'opzione TV associata. Prova lo stesso comando da Zapper. |
| Manutenzione non disponibile | Controllare l'agente, i suoi diritti e la sua politica locale, poi **Riprova**. Le altre schede non dipendono da esso. |
| Un ambiente è scomparso | Verificare quale pagina salva e se un'altra sessione è salvata. Visualizza **Sistema → Backup** prima di sostituire i dati. |

**Prima della migrazione**, salva configurazione, posizioni, incarichi IR, profili e supporti separatamente. La procedura completa è in [Migrazione](MIGRATION.it.md).
