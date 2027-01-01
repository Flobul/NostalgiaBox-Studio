# Manutenzione facoltativa di NostalgiaBox

[Français](MAINTENANCE.md) · [English](MAINTENANCE.en.md) · [Deutsch](MAINTENANCE.de.md) · **Italiano** · [Español](MAINTENANCE.es.md) · [Português](MAINTENANCE.pt.md) · [Nederlands](MAINTENANCE.nl.md) · [Guida illustrata](GUIDE.it.md)

> Traduzione automatica. Prima di eseguire comandi amministrativi, verificare l’originale francese. Le schermate mostrano l’interfaccia francese.

Il lettore e il telecomando funzionano senza questo componente. Senza socket, entrambe le schede di amministrazione indicano che la manutenzione non è disponibile e consentono di riprovare. Non sono previsti comandi alternativi tramite `sudo`.

## Amministrazione in Studio 1.5.0

- **Informazioni**: un trattino indica un dato assente. CPU e velocità richiedono due rilevazioni. I registri filtrati mostrano orari, priorità e categorie note, non i messaggi integrali. SMART dipende da disco, permessi e `smartctl`. Un dato assente non garantisce che il disco sia sano. Il pacchetto Debian `smartmontools` fornisce questo strumento. La lettura su richiesta non richiede un monitoraggio continuo.
- **Servizi**: i riavvii sono disabilitati per impostazione predefinita. Un amministratore locale può impostare `NBX_SERVICE_RESTART=1` nell’ambiente di `nbx-maint`. Confermare in Studio con il lettore in standby. Ricaricare e verificare lo stato: l’accettazione non garantisce il successo. Il ripristino della rete è escluso.
- **Archiviazione**: il montaggio automatico di un volume USB autorizzato attende che il lettore sia libero. Dopo lo smontaggio manuale scollegarlo e ricollegarlo. Nessuno smontaggio forzato. Esplora file mostra solo l’indice. Espandi le cartelle nella struttura o scegli un livello del percorso. Indietro e Avanti conservano la pagina consultata.
- **Canali**: senza una selezione esplicita di file, una cartella di riserva distinta può intervenire alla ricostruzione del palinsesto se tutte le cartelle ordinarie sono offline. Nessun cambio istantaneo durante la riproduzione.
- **Backup**: esportazione manuale oppure ogni uno o sette giorni. Pianificazione inizialmente disattivata. Dopo la verifica della scrittura, il gateway conserva da 1 a 30 esportazioni (7 di norma) nella cartella privata `snapshots/`. Scaricare una copia esterna. Non include contenuti multimediali né un’immagine di sistema. Verificare l’anteprima prima del ripristino.

Vedere [strumenti di rete](NETTOOLS.md) e [versioni del lettore](RELEASES.md). Un archivio TAR non basta. Installare `care.py` e `release.py` con gli altri moduli dell’agente.

## Installazione locale (scheda ARM, PC o VM Linux)

Prerequisiti: systemd, Python sistema ≥ 3.9 con libreria standard, conti separati e non privati `nostalgiabox` (player) e `nbxweb` (gruppo `nbxweb` ). Prenota quest'ultimo conto a Bridge HTTPS. Nessuno di essi ha alcun diritto amministrativo, l'accesso al motore del contenitore o la scrittura in unità, eseguibili di sistema o file di politica.

A seconda dei profili: Git e CA certificati per HTTPS, `apt-get` per Debian e derivati, `mount` / `umount` di util-linux, `cifs-utils` per SMB, `nfs-common` per NFS, udev e kernel driver per il file system USB. Gli eseguibili attesi sono al `/usr/bin`. In una VM, trasmettere il dispositivo USB, non solo un disco virtuale.

**Fonti separate di fiducia.** L'operatore esamina il componente e lo distribuisce da un archivio o da un'area di preparazione protetta dalla radice. Non avviare mai questi comandi dal clone che può essere modificato da `nostalgiabox`, né puntare il servizio o un link simbolico ad esso. Il server HTTPS, il pannello assemblato e le loro unità devono essere installati separatamente. Gli aggiornamenti del lettore Git non duplicano nulla di speciale.

Esempio per **prima installazione**, root, dalla radice di questa copia verificata:

```sh
install -d -o root -g root -m 0755 /usr/local/lib/nbx-maint /usr/local/lib/nbx-maint/maintenance
install -o root -g root -m 0644 maintenance/*.py /usr/local/lib/nbx-maint/maintenance/
install -o root -g root -m 0644 maintenance/nbx-maint.service /etc/systemd/system/nbx-maint.service
install -d -o root -g root -m 0700 /etc/nbx-maint /etc/nbx-maint/credentials
install -o root -g root -m 0600 maintenance/policy.example.json /etc/nbx-maint/policy.example.json
install -d -o root -g root -m 0755 /srv/nostalgiabox /srv/nostalgiabox/media
```

Crea **Locale locale** `/etc/nbx-maint/policy.json`, root owner, mode `0600`, adattando l'esempio. Non attivare profili fittizi. `{}` è una politica valida senza alcun diritto. Non sovrascrivere mai alcuna politica o segreti esistenti al momento dell'aggiornamento. Tutte le directory dei genitori di file protetti, radice media e clone devono appartenere a root, senza link di gruppo o scrittura o altri. La radice dei media è una directory locale dedicata, non la cartella di dati di configurazione o modificabili.

Dopo la configurazione, la verifica off-grid e poi iniziare:

```sh
/usr/bin/python3 -I -S -B -c 'import sys; sys.path.insert(0,"/usr/local/lib/nbx-maint"); from maintenance.policy import load; load()'
systemctl daemon-reload
systemctl enable --now nbx-maint.service
systemctl status nbx-maint.service
stat -c '%a %U:%G %n' /run/nbx-maint/control.sock
```

Risultato previsto per la presa: `660 root:nbxweb`. L'unità prepara `/run/nbx-maint` e `/var/lib/nbx-maint`; rimane nello spazio di montaggio dell'host. Non aggiungere a esso `PrivateTmp`, `PrivateMounts` o un isolamento dei percorsi che mascherano i suoi montaggi al lettore. Lancia `/usr/bin/python3 -I -S -B /usr/local/lib/nbx-maint/maintenance/__main__.py` dal `/`, senza venv, `site` né importare dal lettore. **Nessun link** dal `/usr/local/lib/nbx-maint` intorno al `/opt/nostalgiabox`.

Qualsiasi cambiamento di politica richiede `systemctl restart nbx-maint.service` **dopo il completamento del lavoro**. Ogni operazione rilegge la politica prima di iniziare; una differenza blocca il lavoro e ricollegamento automatico fino al riavvio. Un riavvio invalida le anteprime e perde la storia in memoria. I supporti già montati rimangono montati. Non rimuovere un profilo prima di essere smontato.

## Politica

Vedere [`maintenance/policy.example.json`](../maintenance/policy.example.json). I quattro campi sono facoltativi: `git` e `mounts` sono per default liste vuote, `apt` è `false`, `media_root` è `/srv/nostalgiabox/media`. Le chiavi sconosciute o ripetute e i tipi errati sono rifiutati. Limiti: 64 Kio, 16 profili per lista, `id` unici nella sua lista (1 a 40 caratteri ASCII, primo alfanumerico poi alfanumerico, `_` o `-` ). Percorsi e fonti sono limitati a 240 caratteri; nessun spazio, opzioni, `..` o metacharacter shell.

### Esempio: la forcella e un disco USB

Sul lettore, sollevare il file system e l'UID del volume di dati con `lsblk -o NAME,TRAN,FSTYPE,UUID,MOUNTPOINTS`. Identificare il volume giusto senza fare affidamento sul nome `sda` o `sdb`. Per l'unità, controllare la cartella di lavoro con `systemctl show nostalgiabox.service -p WorkingDirectory`. Il percorso di repository, radice media e punto di montaggio sono **tre diverse località**.

Esempio di `/etc/nbx-maint/policy.json` per un'installazione Git. Sostituire il tipo di conto, ramo, percorso, UUID e volume. In modalità copia, utilizzare `"git": []`; senza disco, `"mounts": []`. Se esiste già una politica, salvala e completa le liste invece di sostituire il file.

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

1. Controllare il file con il comando Python della sezione precedente. Attendere che i compiti siano finiti e avviare o riavviare l'agente. **Aggiornamenti** deve proporre il percorso e il ramo scelto. Per proporre due forchette o due rami, aggiungere una seconda voce in `git` con un altro `id`.
2. In **Libreria → Archiviazione**, monta `archives` e poi attiva la sua ricollegamento se lo desideri. Con questo esempio, la directory è `/srv/nostalgiabox/media/archives`. Nel **Programmazione**, aggiorna le cartelle e apri `archives` per scegliere una sottocartella. Il nome visualizzato è quello del profilo, non il nome hardware del disco.
3. Per aggiungere un NAS, prendere il SMB o NFS voce dal file campione, con un altro `id`. Per rimuovere un profilo, prima disabilitare il suo potenziale ricollegamento, rimuoverlo, quindi rimuovere la sua voce e ricontrollare la politica. I video non vengono eliminati.

### Lettore · Git

Ogni voce approva **un triplo**: `path` assoluta del clone esistente, `repo` HTTPS pubblico senza identificatori, porta esplicita, parametro o reindirizzamento, sorgente `branch`. Aggiungi un profilo con un altro `id` per ogni combinazione aggiuntiva. I tre selettori si filtrano a vicenda. Il browser invia solo l'identificatore.

- Il clone autocontenuto, completo e dedicato appartiene al `nostalgiabox` e non è inscritto dal gruppo o da altri. Preparalo, così come il suo venv modificabile, **sotto questo profilo**, mai come radice. Tenere la configurazione e i dati di lavoro fuori dal clone. Non utilizzare l'albero di lavoro limitato, i sottomoduli, la configurazione personalizzata Git, il filtro o il meccanismo di autenticazione. No Git no è supportato.
- "Controllo versione" richiede un ramo locale e un albero pulito (compresi i file non tracciati). Il riferimento remoto è letto separatamente dal clone. Se necessario, `fetch` scrive oggetti e `FETCH_HEAD` ma non i file dell'unità. La panoramica presenta i due identificatori commit, il ramo locale e il numero di commit. Differenza della storia o del rovescio: rifiuto.
- "Apply" controlla nuovamente il repository, branch e revisioni e poi esegue `merge --ff-only --no-overwrite-ignore` **sul ramo locale corrente** all'impegno previsto. Il ramo di origine può avere un altro nome. Nessun cambio di ramo, reset, stash, push, fork script, installazione Python o preferito Git chiamata. Git viene lanciato con l'UID/GID effettivo del lettore, senza gruppi aggiuntivi, ganci, richieste o configurazione globale. Non modificare il clone in parallelo.
- Dopo il successo, riavviare localmente `nostalgiabox.service` per caricare il nuovo codice. Se le dipendenze sono cambiate, aggiornare il venv sotto il conto del lettore. Né `nbxweb.service` né la manutenzione sono aggiornate o riavviate dall'azione Git.

### Sistema · APT

Attivare esplicitamente `"apt": true` solo su una macchina in cui sorgenti di pacchetto di sistema, chiavi, ganci e script vengono amministrati e approvati localmente. "Aggiorna gli indici e simula" esegue in realtà `apt-get update`, poi simula `upgrade --no-remove`. L'interfaccia mostra il totale e il totale delle modifiche di versione simulate. Nessuna conferma parziale: oltre 512 pacchetti o un elenco di più di 98 304 caratteri, utilizzare la console locale. Una configurazione dpkg di attesa al di fuori dei pacchetti proposti blocca anche la procedura.

Il servizio confronta una nuova simulazione completa all'anteprima prima del `apt-get --assume-yes --no-remove … upgrade`. Nessun nome del pacchetto, repository, opzione o comando fornito dal browser; n. `dist-upgrade`, `autoremove` né riavvio della macchina. I pacchetti di sistema possono eseguire i propri script di root e riavviare i servizi. Non lanciare un altro gestore del pacchetto in parallelo: la simulazione e l'installazione non costituiscono una singola transazione. In caso di arresto, guasto o superiore del ritardo di installazione (1 h), controllare localmente APT e dpkg.

### Supporto e condivisione

`media_root` deve essere una sottocartella di `/srv`, `/mnt` o `/media`, distinta dal clone. Ogni destinazione è rigorosamente `<media_root>/<id>`: cartella creata su richiesta, vuota, protetta dalla radice, senza collegamenti. I supporti sono **sola lettura** (`ro,nosuid,nodev,noexec` ). Il servizio consulta `/proc/self/mountinfo`, rifiuta i punti occupati, sovrapposti o non conformi e controlla il risultato dopo ogni azione. Nessuna modifica di `fstab`, smontaggio forzato o ritardato. Prenotate queste destinazioni per il servizio; evitate un secondo auto-montaggio. Aggiungere il percorso visualizzato alla libreria media del lettore, quindi riavviare la sua analisi se necessario.

- **SMB**: `type: "smb"`, `source: "//nas.example.org/Films"`, `credentials: "salon"`. SMB 3.0. Creare sulla casella `/etc/nbx-maint/credentials/salon`, root `0600`, con linee `username=…`, `password=…` e possibilmente `domain=…`, secondo il formato di `mount.cifs`. Utilizzare un account NAS limitato alla riproduzione. Nessun alias, nessun percorso segreto, nessun contenuto trasmesso al pannello. Non mettere gli identificatori nell'URL terminale, nel repository o nella storia.
- **NFS**: `type: "nfs"`, `source: "nas.example.org:/exports/series"`. NFSv4 su TCP, senza identificazione fornita dal pannello. Limitare l'esportazione lato NAS e regolare i diritti di lettura del conto `nostalgiabox`.
- **USB**: `type: "usb"`, `uuid` del file system come mostrato in `/dev/disk/by-uuid`, `fs` tra `ext4`, `exfat`, `vfat`, `ntfs3` (se supportato dal kernel). Utilizzare un mezzo di dati attendibile: un UUID non è la prova di identità materiale. Il servizio controlla il dispositivo di blocco, la sua discesa USB in sysfs e supporti esistenti. A ext4, mantenere i diritti Unix necessari, il proprio volume richiesto ( `noload` ).
- L'assenza di campo USB `reconnect` vieta la regolazione automatica. La sua presenza (`false` o `true` ) consente all'amministratore di modificare l'impostazione e dà il suo valore iniziale. La persistente preferenza di coppia `id:uuid` in `/var/lib/nbx-maint/reconnect.json` è una priorità. La verifica avviene all'avvio e ogni 15 secondi o giù di lì, anche senza un'interfaccia aperta, tranne per l'operazione concomitante. Il servizio cerca normalmente di smantellare un vecchio USB **precedentemente identificati** montaggio se ha perso il suo sostegno, e poi di aumentare il volume approvato quando ritorna. Se l'assemblea è occupata, smettila di leggere. Se l'identità è incerta dopo la disconnessione o riavviare, controllare localmente. Disattivare la riconnessione prima di smontaggio manuale. Uno smontaggio non formatta o disattiva il supporto.

Il punto di montaggio vuoto creato dall'agente rimane leggibile dal lettore dopo lo smantellamento (`0755`, root). I diritti di una cartella già presente non sono cambiati. Controllare separatamente che **Montaggio del volume** permette la riproduzione e l'attraversamento di cartelle da `nostalgiabox`. Evitare directory di sistema e collegamenti a al di fuori del volume.

### Sorgente Assistente (opzionale, disabilitato senza autorizzazione locale)

Non abilitare la procedura guidata solo per il display del catalogo. Un supporto esistente rimane rilevato dal lettore senza profilo. L'assistente sostituisce i profili classici, non si sovrappongono con loro. Qualsiasi modifica di queste autorizzazioni viene effettuata localmente con i diritti di sistema, al di fuori del pannello.

1. Salvare le politiche e le preferenze. Verificare che il servizio utilizza un account di azionamento separato dal pannello, che `/run/nbx-maint` è visibile dal lettore e che l'agente può allegare la presa `/run/nbx-control/remote.sock`. Preparare `/srv/nostalgiabox/sources` (radice, 0755, non correlato), dalla radice principale e qualsiasi clone. Non creare nulla nella condivisione principale.
2. In `/etc/nbx-maint/policy.json`, tenere `media_root` uguale alla radice principale, `mounts: []` e aggiungere `sources`, elenco di solo supporti approvati (16 massimo). Stesso formato SMB, NFS o USB come sopra, senza `reconnect`. Per osservare un input di sistema, solo un elemento può assumere il modulo `{"id":"principal","type":"smb","source":"//nas.example.org/Films","fstab":true}`; la sua fonte deve corrispondere esattamente all'ingresso esistente. Non duplicare il montaggio. Un supporto host di scrittura rimane protetto contro le azioni di montaggio e smontaggio; l'adozione richiede la conferma e non riscrive `fstab`.
3. Se la directory principale dei contenuti è un punto di montaggio, imposta `NBX_STORAGE=1` e `NBX_REQUIRE_MOUNT=1` nel servizio del lettore. Verifica che la directory sia di sola lettura e che i montaggi secondari siano visibili e di sola lettura. Ricarica le unità dopo la modifica. Riavvia l’agente e il lettore solo quando non sono in corso riproduzioni o attività, mantenendo lo stato di standby. Prima di aggiungere una sorgente, controlla le variabili del processo, i montaggi visibili al lettore e l’accesso al catalogo.
4. Nel **Archiviazione**, in standby e senza analisi, testare la riproduzione prima di aggiungere una fonte. Il montaggio in sola lettura di un disco USB autorizzato verifica la lettura e salva la sorgente in modalità manuale. La condivisione principale di `fstab` autorizzata in `sources` può essere montata e smontata senza adottarla. Sia `fstab` sia il montaggio attivo richiedono `ro,nosuid,nodev,noexec`. In modalità su richiesta il comando agisce anche sull’unità `.automount`. Il solo rilevamento non autorizza queste operazioni. Le preferenze sono in `/var/lib/nbx-maint/sources.json`; il lettore riceve solo gli ID approvati via `/run/nbx-maint/sources.json`. Un ulteriore supporto è montato sotto `/srv/nostalgiabox/sources/<id>`. Dimostrare in modo pulito e rimuovere la preferenza prima di eliminare l'autorizzazione. Non forzare mai uno smontaggio rifiutato.

## Contratto di integrazione

`web/maintenance.js` è concatenato prima dello script principale in HTML protetto da CSP. Dopo l'autenticazione dell'amministratore, chiama una volta `const cleanup = window.initMaintenance({api, notice})` con `#updatesContent` e `#storageContent` presente. A disconnessione, chiama `cleanup()`: stop tracking, cancella entrambi i pannelli, ignoranza delle risposte tardive. Un'azione già iniziata continua. `api('maintenance', corps)` restituisce l'oggetto JSON o solleva un errore con `message`; `notice(texte, erreur)` riceve il risultato del lavoro seguito.

Il HTTPS Bridge si riserva `POST /api/maintenance` agli amministratori e utilizza una connessione Unix per richiesta su `/run/nbx-maint/control.sock`. Controllo locale della coppia da `SO_PEERCRED` (UID `nbxweb` o root). Solo una linea UTF-8 completata da LF, richiesta di 4.096 byte massima LF inclusa: `["maintenance",{...}]`. Risposta: `[code,{...}]` seguito da LF. Il ponte restituisce il codice e l'oggetto, non la busta. Se manca il servizio, rispondere `503` con una chiave `error`. Nessun passaggio attraverso la presa del lettore.

| Esatto corpo (nessun altro campo accettato) | Effetti |
| --- | --- |
| `{"action":"status"}` | `200`: `{git, apt, mounts, busy, job}`. |
| `{"action":"git_preview","id":"studio"}` | Controlla la tripletta approvata. |
| `{"action":"apt_preview"}` | Aggiorna gli indici e simula. |
| `{"action":"apply","token":"…","confirm":true}` | Confermare esattamente l'ultima anteprima valida. |
| `{"action":"mount","id":"films","confirm":true}` | Fai un profilo. |
| `{"action":"unmount","id":"films","confirm":true}` | Dimostra un profilo. |
| `{"action":"reconnect","id":"archives","enabled":true,"confirm":true}` | Abilitare o disabilitare USB ricollegamento; `enabled` è un booleano. |

- A parte `status`, accettazione asincrona `202` con `{job}`. **Non confondere l'accettazione con il successo.** Chiedi a `status` fino a `busy:false` e controlla `job.id`. Solo un lavoro alla volta, inclusa la riconnessione. Quest'ultimo può rendere vero `busy` senza sostituire l'ultimo manuale `job`. Solo una storia in memoria, condivisa tra amministratori.
- `job` è originariamente `null`, altrimenti `{id, action, profile, state}`. `profile`: Identificazione o `null` per APT. `action`: azione richiesta, salvo `apply` risolta in `git_apply` o `apt_apply`. `state`: `running`, `failed` con il messaggio `error` o `done` con `result`. Panoramica Git: `{local_branch,current,target,count}`; APT: `{count,packages}`. Altri successi: `{message}` e `current` per Git. Se `count > 0`, `job.token` e `job.expires_in` (secondi) sono presenti per un massimo di 600 secondi. Uso singolo, invalidazione dal prossimo lavoro manuale accettato. Il token non sostituisce l'autenticazione.
- `git` contiene profili `{id,path,repo,branch}`, `apt` un booleano. `mounts`: `{id,type,target,mounted,conflict,issue}` più `source` per NAS o `{uuid,fs,available,stale,reconnect}` per USB. `issue` è `null` o un messaggio; `reconnect:null` significa non autorizzato.
- Rifiuto immediato: `400` modulo, `403` opzione/profilo vietato, `409` lavoro concomitante o anteprima non valida, `503` indisponibilità, sempre `{error: "…"}`. Dopo una pausa, leggere lo stato di nuovo; **non riproduci una mutazione automaticamente**.

## Verifica e ritiro

Dalle fonti, senza privilegi:

```sh
python3 -B -m unittest discover -s tests -p 'test_maintenance*.py'
node --check web/maintenance.js
```

I test utilizzano directory temporanee, un paio di prese e comandi simulati per operazioni preferite. Git locale è facoltativo e ignorato nella radice; Node è facoltativo per il test di interazione JS. Nessun accesso NAS, APT o modifica reale. Su una confezione di ricette, controlla separatamente i diritti, la visibilità del volume da parte del lettore, il ritiro/ritorno USB, entrambe le anteprime e l'esclusione durante un lavoro. Diagnostica: `journalctl -u nbx-maint.service`, APT /dpkg logs e stato di montaggio host.

Per rimuovere il componente: attendere che le operazioni siano finite, disabilitare la riconnessione, smontare i profili e poi `systemctl disable --now nbx-maint.service`. Tenere o rimuovere separatamente l'unità, il codice installato, la politica, le preferenze e i segreti sotto controllo dell'operatore. Non rimuovere mai ricorsivamente la radice dei media.
