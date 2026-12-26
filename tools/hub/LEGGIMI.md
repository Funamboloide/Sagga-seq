# SAGGA HUB: il Pi di SAGGA SEQ - la pagina (firmware, progetti, editor, aggiornamento, custode delle celle) su RaspiMIDIHub, il bridge del grid, e l'expander dell'FM-1 (moduli pronti + software)

Installare e aggiornare, in breve: `docs/INSTALLA.md` del repository (questo file è il dettaglio del Pi).

**I nomi, dalla 0.47.** Le cose si chiamano con i nomi che usano tutti. La vista del grid **REGIA** si chiama **AUTO**
e **MOSSE** si chiama **MOVES** (anche sullo schermo dell'FM-1: `PERF 3/5 MOVES`); la mossa che torna indietro è
**BACK** (lo schermo lo diceva già; qui era scritta INDIETRO) e SAVE + bianco 16 è **SAVE THE SET** (qui era SALVA
VIAGGIO). Le sezioni del pilota sono **GROOVE, DROP, BREAK, BUILD, OUTRO** (erano ESSENZIALE, PIENO, RESPIRO,
TENSIONE, FINE). Le regole del giardino sono **AUTO, MUTATE, FREEZE, OUTRO** (erano AUTOSEMINA, VENTO, GELA, FINE) e
i suoi cursori **Durata, Mutazione, Incrocio, Altre tracce, Pausa, Fade, Memoria** (erano Acqua, Vento, Incrocio,
Innesto, Riposo, Respiro, Memoria). La pagina del tablet Motori è **Engines**, i profili PALCO e SEMPLICE sono
**STAGE** e **SIMPLE**; la scia delle frasi suonate è la **cronologia** (HISTORY sullo schermo). Fanno tutti quello che facevano: cambia solo il nome. Non ci sono più **BREAK IN SLICE** su
questa pagina né la pagina **Break** del tablet (il break tagliato a fette), e **Nuovo** fa un progetto come lo fa
l'FM-1. Sotto, nei paragrafi delle versioni passate, i nomi sono già quelli nuovi.

È un'aggiunta a RaspiMIDIHub, su qualunque Pi: la pagina web con i firmware dell'FM-1 (li carichi, li installi) e i
progetti esportati dal grid, il bridge dei Launchpad, l'M8 link e, volendo, una porta USB-MIDI verso il computer.
Si usa in due modi:

- **sul Pi 4 di casa, subito**: `sudo sh install_hub.sh --no-pc`. Nessun pezzo da comprare; la pagina è
  all'indirizzo del Pi, porta 8090. È tutto quello che serve finché si suona in casa.
- **come expander**: un Pi 3B sotto l'FM-1 che fa da hub a batteria: ospita i Launchpad e l'FM-1, porta il MIDI
  fuori su TRS, si presenta a un computer come interfaccia MIDI. Niente PCB: moduli che si comprano, un vassoio
  stampato (`case/sagga-hub-case.scad`), e lo stesso software (`sudo sh install_hub.sh`, con la porta PC).
  A casa l'expander si attacca al Pi 4 dalla sua porta PC e compare nella matrice come "SAGGA HUB 1/2".

## I pezzi (solo per l'expander)

| cosa | modello | note |
| --- | --- | --- |
| il cervello | **Raspberry Pi 3B** (quello liberato dal passaggio di RaspiMIDIHub al Pi 4) | 4 USB-A sue: FM-1, 2 Launchpad, MICROMIDITRS. Lo Zero 2 W è introvabile nel 2026; se ricompare (19,50 €) si scambia con la stessa SD, più il Waveshare USB HUB HAT (B) |
| MIDI TRS | **Denki Oto MICROMIDITRS-USB v2** (TRS OUT tipo A, TRS IN auto-sensing A/B, USB-C) | in una USB-A dell'hub con un cavo A→C corto; l'hub guadagna anche un MIDI IN TRS |
| porta PC | **Waveshare RP2040-Zero** | tre fili all'header del Pi (sotto), firmware `rp2040/` |
| batteria | powerbank piatto 10.000 mAh, uscita 5 V 3 A, **ricarica pass-through**, **modalità bassa corrente** | senza quelle due cose si spegne da solo o non carica mentre suona; con il 3B circa 4-6 ore |
| all'FM-1 | cavo USB-A → USB-C **con spina C ad angolo retto**, 25 cm | dall'hub alla presa dell'FM-1 |
| al Pi | cavo USB-A → micro-USB, 20-30 cm | dalla powerbank alla presa PWR del 3B |
| alla MICROMIDITRS | cavo USB-A → USB-C, 15-20 cm | |
| microSD | SanDisk 32 GB | RaspiMIDIHub + tutto questo |

## Installare il software (sul Pi, da SSH, una volta)

1. RaspiMIDIHub installato e funzionante (immagine o `install.sh` su Pi OS Lite).
2. Copia questo zip sul Pi (`scp sagga-hub-0.1.1.zip user@<ip del pi>:/tmp/`), poi:
   ```sh
   cd /tmp && unzip -o sagga-hub-0.1.1.zip && cd sagga-hub-0.1.1
   sudo sh install_hub.sh --no-pc     # il Pi 4 di casa, senza RP2040
   sudo sh install_hub.sh             # l'expander: anche la porta PC, poi: sudo reboot
   ```
   Lo script installa bridge dei Launchpad, M8 link, libreria firmware e, senza `--no-pc`, la porta PC con la
   UART per il RP2040 (console seriale spenta, Bluetooth spento: per questo serve il reboot). Serve internet la
   prima volta per i pacchetti Python (`python3-mido python3-rtmidi python3-serial python3-usb`): il tethering
   del telefono basta. Si può rilanciare dopo un aggiornamento: non rompe nulla.
3. Nella matrice di RaspiMIDIHub compaiono **SAGGAM8A / B** (le Brick) e, con la porta PC, **SAGGAPC1 / SAGGAPC2**
   (il computer): collega `Felucca MIDI 1 → SAGGAPC1` e `SAGGAPC1 → Felucca MIDI 1` e il computer vede l'FM-1
   come "SAGGA HUB 1".
4. La **libreria firmware**: `http://<ip del pi>:8090` (sull'expander `192.168.4.1`, dal telefono sul suo WiFi).
   Carichi i `.fwsc`, vedi quale firmware ha l'FM-1 collegato, premi *Installa*. Non spegnere durante la
   scrittura; se salta, ricollega e installa di nuovo: finisce il lavoro. *Elimina* (0.20.1) toglie un `.fwsc` dalla
   libreria del Pi (il firmware dell'FM-1 non cambia). I progetti esportati dal grid sono nella
   stessa pagina, da scaricare, **anche come `.mid`** (0.11: ogni progetto ha il suo link .mid). Dalla stessa pagina
   carichi un `.sgq` (torna nella libreria) o un **file MIDI**: diventa un progetto di tracce TAPE (un canale = una
   traccia, fino a 16 battute e 1536 note), da caricare sull'FM-1 dal grid (LIB) come gli altri. Tutto sta in
   `/boot/firmware/sagga/` (la partizione FAT: la SD letta da un computer li mostra come file normali).

## AGGIORNA IL PI (0.20.1)

Dalla 0.20.1 il Pi si aggiorna dalla stessa pagina (porta 8090), senza SSH: nella sezione **AGGIORNA IL PI** scegli
uno zip `sagga-hub-X.zip` e premi *Aggiorna il Pi*. La pagina lo controlla (una cartella sola `sagga-hub-X`, nessun
percorso che ne esce, nessun collegamento, dentro `install_hub.sh` e la pagina, e la pagina nuova deve essere Python
valido e sapersi aggiornare: uno zip più vecchio della 0.20.1 si installa solo da SSH), lo apre in `/run/sagga-update` e lancia `install_hub.sh` per conto suo, con `systemd-run` (lo script riavvia
la pagina stessa). Con `--no-pc`, a meno che la porta PC sia accesa su quel Pi. La pagina sparisce per qualche secondo
e torna con la versione nuova in alto (`SAGGA HUB 0.20.1`) e il log dell'installazione sotto il bottone; se qualcosa
non va il log dice dove (`exit N`). Non parte mentre l'FM-1 si sta installando, e l'FM-1 non si installa mentre il Pi
si aggiorna. Si riavvia anche RaspiMIDIHub: non farlo mentre suoni.

Lo può fare chi è sulla rete del Pi, come può installare un firmware: la password del WiFi è la chiave. La prima
volta (per avere questa pagina) si passa ancora da SSH.

Dalla 0.20.2 `install_hub.sh` gira in un servizio a parte anche da SSH: se il WiFi del Pi cade (succede quando
RaspiMIDIHub riparte, adesso alla fine) l'installazione finisce lo stesso. Il registro è in `/run/sagga-install.log`.

## ESPLORATORE DEL BANCO (0.20.3)

L'FM-1, il Pi e il grid provati insieme, per le strade vere (`docs/SAGGA-ESPLORATORE.md`, "Il banco"). Sulla pagina
(porta 8090):

* **Controlla la matrice**: le celle che servono (ogni pagina SAGGA verso la porta 2 dell'FM-1 e ritorno), quelle che
  non devono esserci (un Launchpad nella matrice, la porta 2 dell'FM-1 verso un synth), il Default routing, i servizi.
  Nella matrice non cambia niente. **Dalla 0.32.2, se il bridge del grid è fermo e non dovrebbe (il grid è spento),
  lo fa ripartire** e lo dice: `Il bridge del grid era fermo (failed): l'ho fatto ripartire, il grid torna.` Fino alla
  0.32.1 diceva solo che era fermo, e per riaverlo bisognava riavviare il Pi.
* **Avvia la prova** (tutte le sessioni - 33 dalla 0.32.1, circa ventisette minuti - o 4): serve SAGGA SEQ 0.20.3 sull'FM-1, fermo. La
  pagina chiede di premere SEL sull'FM-1 (0.20.4: il bridge resta acceso finché non dici sì, così lo schermo
  mostra la domanda; se nessuno risponde la domanda torna, fino a tre volte; **0.32.2: la domanda resta sullo schermo
  per tutti i suoi venti secondi** - fino alla 0.32.1 spariva dopo un secondo, coperta da `SAVED ON THE PI`, e la
  prima richiesta andava sempre a vuoto: vedi sotto, "La copia del progetto"); poi l'FM-1 si riavvia nel suo test a ogni sessione (non toccarlo; **0.41.1: il Pi controlla che sia ripartito davvero** -
  il contatore dei riavvii che l'FM-1 dice nella sua risposta deve essere salito - **e se no rimanda il comando, fino a
  tre volte**, e lo scrive: `l'FM-1 non e' ripartito: non ha preso il BOOT. Lo rimando, 1 di 3`. Se non riparte
  nemmeno così la prova si ferma lì. Lo stesso per il comando che alla fine lo fa tornare normale. Fino alla 0.41.0 non
  guardava: una volta su 73 con la 0.41.0, tre su 71 con la 0.38.0, il comando si era perso dentro l'FM-1 e la sessione
  dopo era partita con la musica di quella prima, diversa dal simulatore senza un errore dell'FM-1). Il Pi
  preme le pagine SAGGA dentro RaspiMIDIHub (con la sua API, come il tablet), fa girare il bridge del grid (il codice
  installato, con due Launchpad finti: il servizio del bridge è fermo durante la prova e riparte alla fine - **i
  Launchpad veri in quel tempo sono spenti (dalla 0.23.2; prima restavano accesi e fermi) e l'FM-1 dice GRID LOST: è
  giusto così**, tornano a fine prova) e il
  pannello dell'FM-1 con il test. Con **stacca i synth** (di solito sì) le celle fra l'FM-1 e tutto quello che non è
  una pagina SAGGA sono tolte dalla matrice per la prova: i synth tacciono e niente di estraneo entra nell'FM-1.
  Tornano alla fine; l'elenco sta in `/boot/firmware/sagga/banco/celle-staccate.json` finché non sono tornate, e se
  la prova si interrompe la pagina offre **Rimetti le celle** (la prova dopo le rimette anche da sola). Alla fine il
  progetto che l'FM-1 aveva in memoria torna dov'era (`IMPORTED`: SAVE per tenerlo).
* Nella tendina, al posto del banco, **l'FM-1 completo** (`fm1_piano.json`, 38 sessioni dalla 0.32.1 - con le cose della 0.28, della 0.29, della 0.30, della 0.31, della 0.32 e della 0.32.1 -, quasi quaranta minuti): le sessioni
  dell'esploratore dal PC (ogni situazione dell'FM-1, 60 gesti, il tablet e il grid come eventi del test), dal Pi,
  senza PC. Il resto uguale: SEL, le celle dei synth staccate, il progetto che torna in memoria.
* **I conti** (0.23.1, con SAGGA SEQ 0.23.1 sull'FM-1): l'FM-1 conta quello che manda sull'USB, porta per porta e
  tipo per tipo (tick del clock, note, note-off, CC, il resto, i byte). Il Pi glielo chiede prima di ogni sessione e
  dopo, quando l'FM-1 è fermo e zitto, e lo confronta con quello che ha sentito lui e con quello che ha ricevuto il
  suo driver USB (`/proc/asound/cardN/midi0`). Se i numeri sono uguali non dice niente. Se un messaggio manca, la riga
  della sessione nel log dice `CONTI:` con quanti, di che tipo e **dove si sono persi**: dentro l'FM-1 (i suoi stessi
  conti non tornano, o dice di averne scartati), fra l'FM-1 e il Pi (al driver mancano dei byte), o nel Pi dopo il
  driver (il driver li ha tutti, il programma no). Con ogni sessione restano nella raccolta anche le righe del kernel
  sull'USB di quei secondi. La prova dura una ventina di secondi in più.
* **I messaggi presi** (0.46.4): l'FM-1 tiene **un messaggio SysEx alla volta**, e uno che gli arriva mentre quello di
  prima aspetta lo lascia cadere: lo conta soltanto. La prova legge quel conto a ogni sessione, insieme agli altri. Se
  non è zero la riga della sessione nel log dice `PRESI: l'FM-1 non ha preso 3 messaggi del Pi`, e il rapporto lo
  ripete. Con il regista in prova dice anche quante mosse il regista ha dovuto rimandare, e `MOSSE:` se ne ha lasciata
  perdere una. Durante una sessione i messaggi della prova all'FM-1 passano nel turno del regista, uno alla volta.
* **Le pause della prova** (0.46.4): il programma della prova, ogni tanto, si ferma da solo per uno o tre decimi di
  secondo, e i messaggi arrivati nel frattempo li segna tutti insieme: sembrava il clock dell'FM-1 che inciampa.
  Adesso durante una sessione Python non riordina la memoria, e un guardiano segna i momenti in cui il programma si è
  fermato più di 20 ms (`fermate` nella raccolta; nel log `prova NOME: questo programma si e' fermato ...`). Le righe
  che guardano il clock non contano quei momenti, né i tick tenuti da una sonda della prova (una sonda tiene l'FM-1
  una decina di ms). Quello che è dell'FM-1 lo dice lui: il suo giro più lungo e l'attesa della sua USB.
* **Le righe del foglio** (0.46.2): le due prove cominciano con le **sessioni scritte**, quelle che fanno le prove a mano
  del foglio che una macchina può fare (`docs/SAGGA-ESPLORATORE.md`, "Le righe del foglio"). Nell'FM-1 completo sono
  quelle del pannello, del grid e del tablet; nel banco quelle del **pilota**, del **giardino** e dei **pattern del
  Pi**: la prova fa girare lei il regista del bridge con il pilota e il giardino (lo stesso codice del bridge, che
  durante la prova è fermo), preme i pad della vista AUTO sui Launchpad finti, fa quello che si fa sulla pagina
  (Acceso, i cursori, Riavvia il grid) e risponde all'FM-1 quando BEAT e COOK chiedono i pattern del Pi. Il giardino
  della prova lavora in una **cartella a parte** (`sagga-regia-...` in `/run/sagga-banco`, buttata alla fine): l'humus
  (`humus.json.gz`) e i cursori (`giardino.json`) della libreria non vengono né letti né scritti; i pattern del Pi sono
  quelli di fabbrica, non i tuoi. I suoi dadi partono da un numero scritto nel piano (`--seed`), così il giardino fa
  ogni volta le stesse mosse; se sul Pi le fa in un altro ordine il rapporto lo dice accanto alle righe. Alla fine di
  ogni sessione il log dice ogni riga: `riga 0.44/5  a posto`, `NON a posto` (con quello che ha visto) o `non fatta`;
  in fondo il conto, e nel RAPPORTO la tabella con quello che di ogni riga resta a te. Nella tendina, **solo le righe del
  foglio** fa le sessioni scritte e basta (`--foglio`); la pagina dice i minuti di ogni scelta, letti dal piano.
* Il log sotto i bottoni; alla fine **raccolta-banco-...json**, **RAPPORTO-BANCO-...md** e il log si scaricano dalla
  pagina. Stanno in `/run/sagga-banco` e anche sulla SD (`/boot/firmware/sagga/banco`, le ultime tre prove). La
  raccolta si confronta con il simulatore: `python3 tests/sagga_explore.py --banco raccolta-banco-....json`.

La prova gira in un servizio a parte (`systemd-run`, come l'aggiornamento): se la pagina si riavvia va avanti. Mentre
gira l'FM-1 non si installa, il Pi non si aggiorna e l'editor non parla con l'FM-1. Da SSH:
`sudo python3 /opt/sagga/hub/sagga_banco.py [--piano /opt/sagga/hub/fm1_piano.json] [--solo-matrice] [--sessioni 4]
[--foglio] [--non-staccare] [--rimetti]`.

## LE CELLE DELL'FM-1 (0.20.9)

RaspiMIDIHub 6 perde le celle di un dispositivo che non c'è: il suo salvataggio automatico (ogni 15-30 secondi quando
qualcosa cambia, e le pagine SAGGA cambiano sempre) scrive solo le celle dei dispositivi presenti, e se in quel secondo
l'FM-1 si riavvia o è spento le sue celle spariscono. La pagina del Pi ha un **custode** (`sagga_celle.py`): finché
l'FM-1 c'è ricorda le sue celle (le pagine, i synth, i filtri e le mappature) in `/boot/firmware/sagga/celle-fm1.json`;
quando l'FM-1 (o l'altro capo di una cella) se ne va e torna - il suo numero USB cambia ogni volta - aspetta 5 secondi
che RaspiMIDIHub faccia il suo e rimette quelle che mancano. Una cella tolta con l'FM-1 acceso resta tolta; con l'FM-1
spento torna. **Una pagina SAGGA nuova viene collegata da sola** (0.21): quando la aggiungi in RaspiMIDIHub, o tutte
la prima volta, il custode mette le sue due celle (il suo OUT verso la porta 2 dell'FM-1, la porta 2 verso il suo IN;
per SAGGA BeatStep solo l'OUT), una volta sola, con USB PORTS 2 sull'FM-1: se poi le togli a mano restano tolte. Sulla
pagina, **LE CELLE DELL'FM-1** dice cosa ha rimesso; durante la prova del banco aspetta. Per spegnerlo:
`--senza-custode` in `sagga-fw.service`.

Il banco, dalla 0.20.9, fa lo stesso a ogni riavvio dell'FM-1; se l'FM-1 non risponde per 12 secondi lo fa ritrovare
all'USB; scrive nel log le righe del kernel e i contatori dell'FM-1; e se l'FM-1 non torna mette il progetto di prima
della prova nella libreria (`prima-del-banco-<data>.sgq`: PROGETTI, editor, Manda all'FM-1).

## IL GRID (0.33)

Sulla pagina, sotto l'FM-1, il riquadro **IL GRID** dice cosa sta facendo il bridge dei Launchpad:

* **il grid funziona**, con le due prese USB: quale è il Launchpad sinistro e quale il destro;
* **senza grid**: il Pi non vede due Launchpad. Controlla i cavi. Appena li vede tutti e due il grid si accende da
  solo, in pochi secondi (sull'FM-1 intanto leggi GRID LOST, non GRID ATTACHED);
* **il bridge del grid non gira**: premi **Riavvia il grid**.

**Sinistra e destra sono le prese USB.** I due Launchpad Mini sono uguali e non hanno un numero di serie: il Pi li
distingue dalla presa in cui sono attaccati. La prima volta prende come sinistro quello che trova per primo, e
ricorda le due prese (`/boot/firmware/sagga/grid_sides.json`). Da lì in poi non conta più l'ordine in cui li attacchi
o li accendi. Quindi: **ogni Launchpad sempre nella stessa presa**. Se sono al contrario premi **Scambia sinistro e
destro**: il grid si spegne due secondi e riparte giusto, e resta così. Se sposti un solo cavo in un'altra presa, il
Launchpad che non hai mosso tiene il suo lato.

Fino alla 0.32 decideva l'ordine in cui il Pi trovava i Launchpad: bastava riattaccarli nell'altro ordine per
scambiarli (e il Launchpad girato veniva letto come quello dritto). E dopo aver staccato e riattaccato un Launchpad il
grid poteva restare spento finché non spegnevi l'FM-1: il bridge guardava le porte una volta sola, e se in quel
momento il Launchpad non aveva ancora il suo nome non guardava più. Ora guarda di nuovo finché il Pi vede due
Launchpad, e due secondi dopo la partenza ridice tutto ai Launchpad e all'FM-1.

## IL PILOTA (0.42; dalla 0.44 con le mosse dell'FM-1; 0.46.1: ti restituisce l'energia; 0.46.3: l'OUTRO è nella canzone; 0.46.4: i messaggi uno alla volta; 0.47.2: i pad delle sezioni fanno sempre quello che dicono, e il tuo DROP vale come il suo; 0.47.3: i ripensamenti)

Il pilota guida **da solo la forma del brano**, frase dopo frase, per i minuti che scegli.

**Dalla 0.44 usa le mosse dell'FM-1**, le stesse che fai tu a mano: chi suona (le tracce di un gruppo
escono o rientrano), FILL, RISER, DROP, l'energia, STOP a fine battuta. Quindi quello che fa il pilota **lo vedi in
coda** sull'FM-1, entra **esatto al confine di frase** (lo mette a tempo l'FM-1, non il Pi), e resta nella **cronologia** delle frasi suonate (HISTORY, sullo schermo):
BACK toglie una sezione, SAVE THE SET fa scene e canzone anche di una serata guidata dal pilota. **Non c'è più
REMOTE da impostare.** Serve l'**FM-1 0.44**: con uno più vecchio il pilota non fa niente e il riquadro dice di
aggiornarlo. (Nella 0.42 e 0.43 usava i solo dei gruppi sui canali remoti, messi a tempo dal Pi: la cronologia non ne
sapeva niente.)

**Si accende qui**: riquadro **IL PILOTA**, tasto **Acceso**. Il Pi scrive la scelta (`pilota.txt` nella cartella
`sagga` della scheda, con i progetti) e fa ripartire il bridge del grid: il grid si spegne un paio di secondi e torna.
**Spento** (così arriva) il pilota non c'è. La scelta resta anche dopo un aggiornamento del Pi.

**Sul grid** lo comandi dalla vista **AUTO**: il tasto 5 (quello di PERF) fa PERF, SONG, MOVES, AUTO. La prima riga è
del pilota, la seconda del giardino, le altre sono quelle di MOVES:

* **1** acceso / spento. Rosso: acceso e in attesa (del PLAY, o della frase da cui parte). Spento: le tracce che la
  sua sezione aveva tolto rientrano alla battuta dopo.
* **2-7** quanto dura: 5, 10, 15, 20 (di partenza), 30, 60 minuti. Toccato mentre guida: da adesso.
* **9-13** GROOVE, DROP, BREAK, BUILD, OUTRO: acceso quello che suona, rosso quello che arriva. Un tocco: quella
  sezione alla frase dopo, poi il piano va avanti (BUILD porta sempre a DROP, OUTRO chiude il brano). Dalla 0.47.2 il pad
  della sezione che suona **la rifà**: il 10 è un altro DROP, l'11 toglie di nuovo batteria e basso. Il 10 è rosso ogni
  volta che un DROP sta arrivando, anche se l'hai chiesto tu dall'FM-1. Dalla 0.46.1,
  con il pilota acceso, anche il **pad 16 della seconda riga** (l'OUTRO del giardino) chiede questo OUTRO, e il giardino
  resta fermo finché il brano è finito.
* **14-16** dove è l'arco: l'inizio, il corpo, la fine.

Le sezioni: **GROOVE** batteria e basso, energia 35 (l'inizio e la fine); **DROP** tutto, e comincia con la mossa DROP; **BREAK**
solo le melodiche, energia 40 (lo stacco; la mossa BREAK è un'altra cosa: una battuta con la sola traccia scelta, o con SEL due battute di silenzio); **BUILD** batteria e melodiche, energia 60, con un RISER; **OUTRO** solo le
melodiche, energia 0, e a fine frase il trasporto si ferma. L'arco: due frasi GROOVE, due DROP, poi giri di
BREAK, BUILD e tre DROP finché c'è tempo, e alla fine GROOVE e OUTRO. Le frasi sono quelle di MOVES (16
battute, o 4 / 8: GLO 3 K2). **MOVES AT** (ALG su MOVES) sulla frase, come arriva, o su ogni battuta: su ogni battito le
mosse arrivano fino a una battuta prima.

**Le tue mani e il pilota.** Una sezione toglie le tracce dei gruppi che riposano e fa rientrare quelle che **lei**
aveva tolto. Una traccia che hai tolto **tu** resta fuori anche quando cambia la sezione (solo la mossa DROP con cui comincia la sezione DROP fa
rientrare tutte le tracce, come fa sempre il DROP di MOVES). Una traccia che fai rientrare tu suona finché una
sezione non manda a riposo il suo gruppo. Una mossa tua, la manopola dell'energia, un pattern che lanci: restano fino
al prossimo cambio di sezione, o finché tocchi il pad di una sezione.

**Il tuo DROP vale come il suo (0.47.2, con l'FM-1 0.47.1).** Un DROP fatto da te - sull'FM-1 MOVES, nero 4; sul grid la
quarta riga di MOVES e di AUTO, pad 4 - il pilota non lo vedeva. Nell'ultima frase di un DROP il suo piano ci metteva
sopra il BREAK, e restavano solo le melodiche. Nel BREAK il tuo DROP arrivava pieno, ma il pilota credeva che fosse il
BUILD: la rullata, e l'energia che sale. Adesso è come se avessi toccato il pad 10: la sezione è DROP, e il piano va
avanti da lì. Vale anche se lo chiedi nell'ultima battuta della frase, o con NOW.

**L'ultima parola è la tua**: se dopo il DROP tocchi il pad di un'altra sezione arriva quella, se dopo un pad fai un DROP
arriva il DROP. Se il DROP lo togli dalla coda (MOVES, nero 10; sul grid la quarta riga, pad 16) resta tutto com'era.
Con un FM-1 prima della 0.47.1 i pad fanno lo stesso quello che dicono, ma il tuo DROP il pilota non lo vede.

**I ripensamenti (0.47.3).** L'ultima parola è la tua anche nella stessa battuta: un DROP e subito il pad di un'altra
sezione, arriva la sezione. Se il DROP lo togli dalla coda nell'ultima battuta della frase, la sezione del piano arriva
una battuta dopo, e nell'OUTRO il brano si ferma una battuta dopo; se in quella battuta tocchi un'altra sezione, va
avanti con quella. Se dopo il DROP avevi toccato il pad di una sezione, arriva intera anche se togli il DROP. Il pad 12
(BUILD) verso la fine non fa più sparire l'OUTRO: dopo il suo DROP vengono GROOVE e OUTRO. Se chiedi un DROP, poi una
sezione, poi ancora il DROP prima che arrivi, vale la sezione (per l'FM-1 quel DROP era già in coda): tocca il pad 10,
che il pilota sente sempre.

**L'energia torna tua (0.46.1).** Le sezioni spostano l'energia: 35, 85, 40, 60, e 0 nell'OUTRO. Fino alla 0.46.0, finito
il brano, l'energia restava a 0 e la prima cosa che suonavi era vuota e piano. Adesso l'FM-1 ricorda l'energia che avevi
prima del pilota (e, se la cambi tu mentre il pilota guida, quella che hai messo tu) e il pilota la chiede indietro
quando ha finito: subito se lo spegni, quattro battute dopo lo stop alla fine dell'OUTRO (le ultime note stanno ancora
suonando; se premi PLAY prima, torna con il PLAY). Serve l'**FM-1 0.46.1**; con uno più vecchio l'energia resta dov'è.

**BACK con il pilota.** La frase torna con i suoi pattern, e il pilota va avanti con la sua forma: le tracce che
la sezione fa rientrare a quel confine rientrano con il pattern della frase richiamata (0.46.1).

**L'OUTRO è nella canzone (0.46.3).** L'OUTRO ferma l'FM-1 a fine frase. Fino alla 0.46.2 quella frase restava fuori
dalla cronologia: finito un brano del pilota, SAVE + bianco 16 salvava la canzone senza l'OUTRO, e la canzone finiva con la
frase prima. Con l'**FM-1 0.46.3** la frase dell'OUTRO è nella cronologia: SAVE + bianco 16 conta una scena in più, e la
canzone finisce con le melodiche sole. Nella canzone l'OUTRO suona con l'energia che hai tu: una scena tiene chi
suona, non l'energia. Se dopo il brano riparti con PLAY e fai BACK alla prima frase, torna la frase dell'OUTRO.

**I messaggi arrivano tutti (0.46.4).** L'FM-1 tiene un messaggio del Pi alla volta: uno che arriva mentre quello di
prima aspetta lo lascia cadere, senza dire niente. Fino alla 0.46.3 il pilota e il giardino mandavano i loro messaggi
uno dietro l'altro, e sull'FM-1 vero quelli dopo il primo ogni tanto si perdevano. Con il pilota: il BREAK che non
si svuotava (l'energia restava a 85 invece di scendere a 40) e l'OUTRO che non scendeva a zero. Con il giardino: il
pad rosso della seconda riga che non si accendeva mentre un pattern passava, e ogni tanto una voce che non si
affievoliva prima di uscire. Adesso il Pi manda **un messaggio alla volta** e aspetta la risposta dell'FM-1 (25 ms
per le luci e per il vigore, che non hanno risposta). Una mossa senza risposta per tre decimi di secondo la rimanda,
fino a tre volte; se anche la terza va a vuoto lo scrive nel log del grid (`regista: the FM-1 did not answer move`).
Non c'è niente da regolare, e l'FM-1 resta alla 0.46.3.

**SAVE con il pilota o il giardino (0.46.1).** Fino alla 0.46.0, se salvavi mentre una sezione teneva fuori delle
tracce o il giardino faceva riposare una voce, il progetto le salvava fuori, con l'energia della sezione: ricaricato
un altro giorno gli mancavano delle tracce, e nessuno le riportava dentro. Con l'**FM-1 0.46.1** il SAVE (negli slot
e sul Pi) scrive il progetto come lo hai tu: la tua energia, e dentro le tracce che il Pi sta tenendo fuori. Una
traccia che hai tolto tu resta tolta. Quello che suona non cambia.

Il riquadro dice cosa fa: **pronto** (spento sul grid), **aspetta PLAY**, **parte alla prossima frase**, **guida** con
la sezione e la frase (per esempio `frase 4 di 40 · DROP → BREAK`). Se il bridge riparte sotto di lui (un cavo,
questa pagina) il pilota riprende dove è l'FM-1. Se dice **fermo per un errore**: Riavvia il grid (il pilota si è
spento da solo e ha fatto rientrare le sue tracce; il grid e l'FM-1 vanno avanti).

**Provato nel simulatore con il firmware vero, e sul Pi e sull'FM-1 veri con la prova del banco** (24 dicembre, il Pi
alla 0.46.4: le sezioni, l'energia, l'OUTRO, il grid che riparte). I pad li premeva la prova: con le mani, sui
Launchpad veri, non ancora. La 0.47.1, la 0.47.2 e la 0.47.3 solo nel simulatore.

## IL GIARDINO (0.43; dalla 0.44 l'humus del set; dalla 0.45 le buone maniere e la vita delle voci; 0.45.1: un fade out arriva sempre in fondo; 0.46: la Memoria; 0.46.1: correzioni; 0.46.4: i messaggi uno alla volta, vedi IL PILOTA; 0.47.1: il DROP pieno)

**Quello che finisce nel tuo set nutre quello che ci nasce.** Il giardino tiene un **humus**: ogni pattern che ha
suonato qualche battuta (quattro) e poi è **finito** diventa un **seme**, così com'era. Finito vuol dire: ne hai messo
un altro al suo posto (un lancio, uno SWAP, una scena), la sua traccia è stata zitta una frase intera, ci hai scritto
sopra, hai cambiato progetto. Sulle tracce che gli dai, da quei semi e da quello che la traccia suona **nasce un
pattern nuovo**: i colpi di un genitore adattati al giro della traccia, a volte incrociati con un secondo genitore,
cambiati un poco (il cursore Mutazione). Le casse nascono da casse, i rullanti da rullanti; il resto prima dalla sua traccia, poi
dalla sua famiglia, poi dal suo gruppo. **Niente arriva da fuori**: tutto quello che il giardino fa crescere è tuo.

**Nasce come nascono le cose in SAGGA.** Il pattern nuovo arriva sull'FM-1 come **proposta** in un pattern libero
della traccia (lo sceglie l'FM-1; mai uno che hai scritto o cambiato tu) ed entra con uno **SWAP messo in coda**
nell'ultima battuta della frase. Lo vedi in coda, suona dal confine di frase, e la **cronologia** lo ricorda: BACK
toglie una nascita, SAVE THE SET fa scene e canzone di una serata col giardino. Il pattern che c'era prima **resta al
suo posto**: lo rilanci quando vuoi, ed è un seme. Una voce vive qualche frase, poi il suo figlio prende il suo posto.

**Le buone maniere (0.45).** La Mutazione non sposta, non toglie e non abbassa i **colpi portanti** di un pattern: quelli
suonati pieni sul battere o in levare, la cassa sul battere, i passi con STEP LOCK. Lavora sui colpi leggeri, e quelli
che aggiunge sono colpi fantasma. Ogni traccia tiene **la sua linea**: un seme di un'altra traccia entra solo se è della
stessa famiglia e fa lo stesso mestiere (fitto più o meno uguale, note lunghe più o meno uguali), e pesa un quarto di
uno suo (`innesto`: il cursore Altre tracce; a zero mai). **Una nascita si sente**: un figlio che l'orecchio scambierebbe
per un pattern che la traccia ha già non viene scritto; al suo posto **torna** quel pattern, e gli otto posti della
traccia non si riempiono di copie. Una parte da cui non può nascere niente di diverso (un pad di due accordi lunghi)
resta com'è: la sua vita è uscire e tornare. **BACK insegna**: un figlio del giardino che rimandi indietro nelle
sue prime due frasi non diventa seme e non torna più. Al confine di frase si muovono **al massimo due** tracce del
giardino (entrano, cambiano o escono), mai cassa e basso insieme; quelle che chiedi tu con un tocco entrano sempre.
Una voce vive secondo il ruolo: cassa e basso a lungo, hat e percussioni poco.

**Fade in, fade out, pausa (0.45, con l'FM-1 0.45).** Un pattern del giardino entra in **fade in** (pochi colpi,
piano, scuro: l'FM-1 dà a quella traccia meno energia), arriva alla voce piena, nell'ultima frase fa **fade out**, poi
esce e la traccia resta **in pausa** qualche frase; il pattern successivo, preparato nel frattempo, entra in fade in a
sua volta. Quanto, lo dice il ruolo (sulla pagina del Pi è scritto accanto alla traccia):

| chi | la pagina dice | la pausa | il fade in |
|---|---|---|---|
| cassa, bassi, rullante, clap | nessuna pausa | mai: il pattern nuovo prende il posto subito, intero | - |
| hat, percussioni | pause corte | zero o una frase | una frase |
| lead, arpeggi, voci, stab | pause lunghe | da una a quattro frasi | una frase |
| pad (accordi con note lunghe) | entra piano | da zero a due frasi | due frasi |

Non va mai in pausa **l'ultima traccia di un gruppo** (batteria, bassi, melodia) che si sente: l'orecchio, e una sezione
del pilota, trovano sempre qualcuno. Con l'**energia bassa** le tracce che entrano in alto nella scala del genere hanno
pause più lunghe (mai per sempre); a 50, dove sta di solito, aspetta solo la cima della scala. Una voce che riposa la
sveglia il giardino, oppure **tu**: falla entrare (un tocco sulla traccia in MOVES, il tuo DROP, togli il mute) e
quello che suona torna la voce del giardino, a voce piena; se tocchi il suo tasto sulla seconda riga il giardino
lascia la traccia e te la ridà che suona. Con il pilota la sveglia il suo **DROP** (0.47.1, più sotto), le altre
sezioni no; e finché una sezione tiene fuori un gruppo, le voci del giardino di quel gruppo aspettano. Finché c'è un tuo **solo**
(o un BREAK) il giardino non fa entrare niente da sé, perché sull'FM-1 una traccia che entra toglie il solo: chi
riposa continua a riposare e il riquadro dice che aspetta il solo.

**Un fade out arriva sempre in fondo (0.45.1, solo il Pi).** La fine di una voce viene **prenotata** una frase
prima, e solo se a quel confine c'è posto dopo quello che è già promesso (una voce che finisce la pausa, un figlio
della cassa o del basso). In quella frase la voce fa fade out. Al confine escono **per prime** le voci che hanno una
fine prenotata; solo dopo, se resta posto fra le due mosse del confine, entra chi nessuno ha sentito arrivare (chi si
sveglia, i figli di cassa e basso, il primo pattern di una traccia appena data): aspettano una frase e nessuno se ne accorge. Una voce che
non trova posto vive una frase in più; dopo tre rinvii esce comunque. Nella 0.45.0 si contavano prima le entrate:
con tante tracce al giardino una voce faceva fade out, non usciva, tornava su e lo rifaceva (37 volte su 100 con
undici tracce). L'ha trovato e misurato chi ha scritto HUMUS, e la correzione è sua. Qui c'è qualcosa in più.
Finché **una sezione del pilota** tiene fuori un gruppo, una voce di quel gruppo che ha finito di riposare viene
richiesta a ogni confine **senza occupare un posto** (il riquadro dice che aspetta la sezione), e le fini delle altre
si prenotano lo stesso. Con **Fade a zero** chi esce a riposare viene prenotato allo stesso modo, anche se non si
sente scendere. E una voce la cui fine è passata **mentre non si sentiva** (l'avevi tolta tu, o una sezione teneva
fuori il suo gruppo) e che torna a suonare riparte a voce piena: non esce al primo confine dopo il ritorno.

**Al DROP ci sono tutte: quello del pilota e il tuo (0.47.1, con l'FM-1 0.47.1).** Il DROP vuol dire «suona tutto».
Per il giardino il suo confine era uno come gli altri: una voce poteva uscire o entrare piccola proprio lì, e al DROP
del pilota chi era in pausa restava in pausa. Misurato nel simulatore con il firmware vero, su più di mille DROP in
serate di dieci minuti:

| su 100 DROP, prima della 0.47.1 | tutte dentro, a volume pieno | una voce esce proprio lì |
|---|---|---|
| del pilota | 15 (in 49 mancava il lead o l'arpeggio) | 46 |
| fatto da te | 16 | 51 |

Con la 0.47.1 sono 100 su 100, e non esce nessuno. Il giardino sa quando arriva un DROP (il suo glielo dice il pilota,
il tuo glielo dice l'FM-1), e a quel confine:

* chi è **in pausa rientra**, anche se la pausa non è finita: tutti insieme, non due alla volta;
* chi doveva uscire **resta**, nessuno entra in fade in, e chi era in fade torna a volume pieno;
* **la prima frase del DROP è intera fino alla fine**: nessuno fa fade out e nessuno esce. Dalla seconda le voci
  tornano a uscire e a riposare come sempre.

Vale anche se il DROP lo fai **nell'ultima battuta della frase**, quando il giardino ha già mandato le sue mosse: ci
pensa l'FM-1. E vale se accendi il pilota **a serata iniziata**: le voci che erano in pausa da prima del suo GROOVE
rientrano al primo DROP (prima l'FM-1 le rifiutava, perché la sezione teneva ancora fuori il loro gruppo). Fra un DROP e
l'altro le pause sono quasi quelle di prima (95 all'ora invece di 103). Con un tuo **solo** o con **FREEZE** il giardino
non fa entrare niente, neanche al DROP del pilota. Senza un DROP non cambia niente: le stesse serate danno le stesse
note. Con un FM-1 più vecchio vale solo per il DROP del pilota, e non a serata iniziata. Il DROP del pilota l'ha trovato
e misurato chi ha scritto HUMUS, e la correzione è sua.

**Niente resta appeso.** Quello che il giardino fa a una traccia vale solo finché il Pi lo ripete all'FM-1, frase per
frase. Una voce piccola torna a voce piena entro una frase; una traccia che riposa rientra da sola al confine dopo,
com'era, e lo schermo dell'FM-1 dice `T3 BACK: ITS REST IS OVER`. Vale se spegni il giardino, se riavvii il grid, se
il Pi si spegne, e se il giardino lascia una traccia perché ci hai scritto sopra. Solo con **OUTRO** una voce che
riposa resta fuori, con le altre.

**Da zero (0.45).** Su una traccia **vuota**, se l'humus non ha niente per lei, il giardino chiede a SAGGA la
**proposta del genere** per quel ruolo (quella che fa un tocco sulla traccia in MOVES) e la fa entrare con la sua
vita. Quindi: progetto vuoto, PLAY nel silenzio, dai le tracce al giardino e il brano nasce da solo, una o due voci
per frase, dal basso della scala del genere (cassa e un hat, poi basso e rullante, e così via). Tutto resta di SAGGA
e del progetto: nessun materiale da fuori.

**La canzone resta vera: la Memoria (0.46, con l'FM-1 0.46).** Un progetto ha otto pattern per traccia:
una canzone è fatta di quelli. Il giardino scrive prima dove non c'è niente della serata: un pattern vuoto, o uno suo
che non ha mai suonato. Fino alla 0.45 finiva lì: alla settima nascita la traccia era piena, e da quel momento
**tornavano** i pattern che aveva. Dopo una ventina di minuti (cinque con frasi di 4 battute) il giardino non
inventava più niente. Adesso una traccia piena **continua a ricevere pattern nuovi**. Il pattern nuovo prende il
posto di **uno del giardino**:

* mai uno tuo (scritto, cambiato o raccolto da te), mai quello che suona, mai uno che aspetta in coda;
* mai uno che **una scena del progetto usa** (una scena salvata da te, le scene di SAVE THE SET): quello che hai
  salvato resta com'era;
* mai uno che si è sentito nelle ultime frasi. Quante, lo dice il cursore **Memoria**: da 0 a 64 frasi, di partenza
  32;
* e fra quelli che restano, **quello che non si sente da più tempo**.

Poi **la cronologia dimentica** le frasi che avevano quel pattern (lo schermo dell'FM-1 dice `GARDEN: T3 P4 WRITTEN,
HISTORY KEEPS 37`). Così BACK e SAVE THE SET ti ridanno sempre quello che hai sentito: mai una frase vecchia con dentro un
pattern più nuovo. Quello che lascia il posto non è perso: era finito, quindi è un seme dell'humus. Con undici tracce
al giardino la cronologia tiene più o meno le ultime 35-45 frasi; il riquadro dice quante ne ricorda. Se nessun pattern può
lasciare il posto (la Memoria li protegge tutti, o le scene) il giardino non scrive niente e fa tornare un pattern
che la traccia ha, come prima.

**Chi torna, quando non c'è posto (0.46.1).** Un pattern lascia il posto solo quando non si sente da tante frasi
quante dice la Memoria. La 0.46.0 faceva tornare proprio i più vecchi, cioè quelli che stavano per liberarsi: con
la Durata bassa o la Memoria lunga nessuno invecchiava abbastanza e non arrivava più niente di nuovo. Adesso tornano i
**tuoi** pattern della traccia e **i due più recenti** del giardino; gli altri restano fermi finché l'FM-1 ci scrive
sopra il pattern nuovo. Se non c'è niente da far tornare, la voce che suona resta finché si libera un posto (il
riquadro lo dice). Dopo un SAVE THE SET le scene tengono i pattern del giardino: lui se ne accorge e li fa girare
tutti, come prima. **Memoria al massimo**: il giardino non scrive mai sopra un pattern che ha suonato, e
tutta la serata resta nel progetto, come nella 0.45. Con MUTATE spento, o la Mutazione a zero, non inventa niente:
quello che è finito torna com'era. **Anche in un set nuovo (0.47.1)**: con l'humus ancora vuoto quello che una traccia
suona è la sua voce, che vive, riposa e torna. Fino alla 0.47.0 i pad restavano rossi per sempre: senza mutazione, dal
pattern che suona non nasce niente, quindi non finiva niente, e l'humus non aveva mai il suo primo seme. Anche questo
l'ha trovato chi ha scritto HUMUS.

**Le tue mani.** Se lanci tu un pattern su una traccia del giardino, quello è la sua voce per una vita (un figlio
che aspettava in coda si fa da parte: l'ultima parola è tua). Se cambi a mano una traccia del giardino (uno step,
BEAT, il dado, COOK, una registrazione) il giardino se ne va da lì: è tua. Da solo il giardino fa nascere solo dove
la traccia si sente; un tocco sul tasto della traccia semina anche su una traccia zitta o vuota.

**BACK è tuo (0.46.1).** Se fai BACK in una frase alla cui fine il giardino aveva già in coda il suo pattern
nuovo (o un riposo), la mossa del giardino a quel confine non parte: la frase torna com'era, e il giardino riprova
dopo. Fino alla 0.46.0 su quella traccia sentivi il pattern nuovo al posto di quello richiamato. Serve l'FM-1 0.46.1.

**Se il grid riparte (0.46.1).** Riavvia il grid, un Launchpad staccato, il pilota acceso o spento da questa pagina: il
programma del grid riparte, e il giardino con lui. Adesso **ritrova da solo le sue tracce e le sue regole** (AUTO,
MUTATE, FREEZE, OUTRO): le tiene in un file che dura finché il Pi è acceso, e le riprende se riparte entro un quarto d'ora.
Riprende solo le tracce che sono ancora quelle di prima (stesso ruolo, con le note o senza): se nel frattempo l'FM-1 è
ripartito vuoto, o hai aperto un progetto diverso, non si prende tracce che non riconosce. Quello che suona su quelle
tracce è la sua voce e ricomincia una vita; una voce che riposava rientra da sola a fine frase. Se lo spegni qui
(**Spento**) e lo riaccendi, riparte senza tracce. E il programma che riparte adesso **chiede all'FM-1 di ridirgli le
tracce**: fino alla 0.46.0 l'FM-1 le diceva solo al primo programma dopo l'accensione, e a quello ripartito solo quando
una traccia cambiava. Da fermo, o in un set tranquillo, ridavi una traccia al giardino e non nasceva niente. Serve
l'FM-1 0.46.1. Con la 0.46.1 l'FM-1 dice anche **quando fermi la musica**: il riquadro dice `aspetta PLAY` e l'humus
viene scritto sulla scheda.

**L'humus è del set, e il set finisce quando lo dici tu (0.46.1).** L'humus resta sulla scheda (`humus.json.gz` nella
cartella `sagga`, con i progetti) **finché non premi Set nuovo** nel riquadro: se riavvii il grid, se spegni il Pi per
un'ora o per una settimana, lo ritrovi com'era. Con **Set nuovo** restano solo i semi che hai conservato. Non cresce
per sempre: tiene al massimo 256 semi (`semi` in `giardino.json`), e quando è pieno il seme più vecchio non conservato
lascia il posto al nuovo. Un seme pesa di più quando è fresco: quello che è finito da poco conta più di quello di ieri.
L'humus della 0.43 (i semi di HUMUS) viene lasciato da parte.

Fino alla 0.46.0 c'era una regola a tempo: se non lo toccavi per sei ore, la volta dopo cominciava un set nuovo da solo.
Ma il Pi non ha un orologio suo (più sotto: «L'orologio del Pi»), e quello di RaspiMIDIHub sembra ripartire a ogni
accensione dalla stessa ora (i file delle prove fatte da novembre a dicembre portano tutti la data del 26 ottobre): lì
il set nuovo cominciava **ogni volta che spegnevi il Pi**, anche tra la prova e il concerto. Adesso il tempo in cui il
Pi è spento non conta: i semi ripartono con l'età che avevano, e quello che finisce stasera è sempre più nuovo di quello
di ieri.

**Quando viene scritto.** Quando fermi la musica, ogni dieci minuti mentre suona, quando il bridge si ferma. Dalla
0.46.1 anche **da fermo, entro un paio di secondi** da quando cambia: Set nuovo, un seme conservato o tolto. Così, se
premi Set nuovo e poi stacchi la corrente, il set nuovo resta. Aspetta qualche secondo prima di staccare.

**Si accende qui**: riquadro **IL GIARDINO**, tasto **Acceso**. Il Pi scrive la scelta (`giardino.txt` nella cartella
`sagga`) e fa ripartire il bridge del grid: il grid si spegne un paio di secondi e torna. **Spento** (così arriva) il
giardino non c'è. **Serve l'FM-1 0.44**: con uno più vecchio il giardino non prende nessuna traccia e il riquadro dice
di aggiornarlo. Per **la vita delle voci** e le proposte da zero serve l'**FM-1 0.45**: con la 0.44 il giardino ha le
buone maniere e basta (nessuno riposa, le voci entrano intere, una traccia vuota aspetta l'humus), e il riquadro lo dice.
Per **la Memoria** serve l'**FM-1 0.46**: con uno più vecchio una traccia piena non riceve niente di nuovo
(tornano i pattern che ha), e il riquadro lo dice.

**Sul grid** lo comandi dalla vista **AUTO**, la **seconda riga** (la prima è del pilota; dalla terza in giù la pagina MOVES):

* **1-12** le tracce. Accesa: è del giardino e la sua voce suona. Rossa: sta arrivando un pattern (nasce, aspetta, è
  in coda), oppure la traccia aspetta che qualcosa finisca (humus vuoto). Un tocco: la traccia è del giardino (il
  primo pattern arriva al prossimo confine di frase) oppure il giardino la lascia (la traccia continua a suonare
  quello che suona).
* **13** AUTO: una voce che ha vissuto le sue frasi lascia il posto al figlio. Spento: una voce resta finché non
  lo chiedi tu (lascia la traccia e ridagliela: una nascita).
* **14** MUTATE: il figlio è mosso rispetto ai genitori. Spento: quello che è finito torna com'era.
* **15** FREEZE: non nasce niente e non entra niente; resta quello che suona.
* **16** OUTRO: le tracce del giardino escono in quattro frasi, per ruolo: lead e arpeggi, percussioni, hat, rullante,
  bassi, cassa, e gli accordi per ultimi (rosso mentre escono, acceso quando sono tutte fuori). Dalla 0.45 quelle che
  stanno per uscire prima fanno fade out. Un altro tocco: un giardino nuovo. **Con il pilota acceso è l'OUTRO del
  pilota** (0.46.1, qui sotto).

**Un OUTRO solo quando il pilota guida (0.46.1).** Nella vista AUTO ci sono due OUTRO. Quello del pilota (riga 1, pad
13) chiude il brano: una frase con le sole melodiche, l'energia a 0, e la musica si ferma. Quello del giardino (riga
2, pad 16) fa uscire le sue tracce una alla volta e la musica continua. Da soli funzionano tutti e due. Insieme no:
con il pilota che guidava, le tracce tolte dall'OUTRO del giardino rientravano con le sezioni dopo (nella sezione DROP la mossa DROP
riporta dentro tutto), e il pad 16 diceva ancora «tutte fuori». Adesso, **mentre il pilota è acceso**:

* il **pad 16 chiede l'OUTRO del pilota**, come il pad 13. Si accende come lui: rosso mentre l'OUTRO arriva, acceso
  mentre suona;
* **il giardino resta fermo** da quando l'OUTRO è chiesto a quando il brano è finito: non nasce niente, non entra e
  non va a riposare nessuno, le voci non invecchiano (come con FREEZE). Vale anche per l'OUTRO che arriva da solo alla
  fine del piano, e per l'OUTRO chiesto dalla riga 1 a pilota spento. Il riquadro dice **fermo**, `l'OUTRO del pilota
  arriva` (o `suona`). Finito il brano il giardino riprende da dov'era;
* se l'OUTRO del giardino era acceso quando accendi il pilota, **si spegne**: è un giardino nuovo, come con un secondo
  tocco sul pad 16. Il brano che comincia ha le sue voci.

Con il **pilota spento** il pad 16 è l'OUTRO del giardino, come prima. Non serve un FM-1 nuovo: è tutto nel Pi.

**Il riquadro** dice cosa fa: **attivo** o **aspetta PLAY**, su quali tracce, e le regole (AUTO spento, MUTATE
spento, FREEZE, OUTRO). Sotto ci sono i sette **cursori** (dalla 0.47 hanno nomi piani; tra parentesi quello di prima):
**Durata** (Acqua: per quante frasi suona un pattern del giardino prima del successivo), **Mutazione** (Vento: quanto
il pattern nuovo cambia rispetto a quelli da cui nasce), **Incrocio** (quanto spesso nasce da due pattern invece che
da uno), **Altre tracce** (Innesto: quanto usa i semi di altre tracce con lo stesso ruolo), **Pausa** (Riposo: quante
frasi di silenzio tra un pattern e il successivo; a zero nessuna traccia riposa, come nella 0.44), **Fade** (Respiro:
quanto piano entra un pattern nuovo e quanto sfuma prima di uscire; a zero entrano ed escono interi) e **Memoria**
(quante delle ultime frasi suonate restano intere quando una traccia piena riceve un pattern nuovo: accanto al cursore le
vedi in frasi e in battute; al massimo dice `tutto`). Valgono **subito** e restano salvati sulla scheda: i valori che
avevi restano quelli. Sotto i
cursori il riquadro dice quante frasi ricorda la cronologia dell'FM-1 e quanti pattern del giardino hanno lasciato il posto
a uno nuovo in questo set. Il tasto **Ricicla** della 0.44 non c'è più: lo sostituisce Memoria. Per ogni traccia del giardino: come si comporta (nessuna pausa, pause corte, pause lunghe, entra piano), il pattern
che suona, come è nato, la generazione, a che frase della sua durata è e se è in **fade in** o in **fade out**, se dopo
c'è una pausa, da quali semi viene, se è **in pausa** e per quante frasi ancora, e cosa arriva dopo (un pattern nuovo, o quale
torna, o la proposta chiesta a SAGGA). **Raccogli** tiene il pattern che
la traccia suona: diventa un seme conservato, e se era del giardino diventa tuo (il giardino non ci scrive più).
Sotto, l'**humus del set**: quanti semi, quanti conservati, come sono finiti (sostituito, uscito, riscritto, voce del
giardino, raccolto). L'elenco dei più nuovi si apre con un tocco (0.47.3): ognuno ha **conserva** (resta anche nei set dopo), **lascia** e **togli**. Se dice
**fermo**: Riavvia il grid (il giardino si è fermato da solo; il grid e l'FM-1 vanno avanti).

**Le impostazioni** stanno in `giardino.json` nella cartella `sagga`. Le scrivono i cursori, e nel file hanno ancora
i nomi di prima (così un file che hai già resta buono): `acqua` è Durata (da 0 a 1: da due a otto frasi per il suo
ruolo; di partenza 0.5), `vento` è Mutazione (0.3), `incrocio` (0.35), `innesto` è Altre tracce (0.25), `riposo` è
Pausa (0.5), `respiro` è Fade (0.75), `memoria` (0.5: 32 frasi; 1: tutto). A mano puoi
cambiare anche `insieme` (quante tracce del giardino si muovono a un confine: 2), `fine_frasi` (in quante frasi finisce
OUTRO: 4), `minimo_battute` (4), `semi` (quanti ne tiene l'humus: 256), `ricicla` (0 o 1: vale solo con un FM-1 prima
della 0.46, che la memoria non ce l'ha; se il file dice 0 e non dice `memoria`, vuol dire ancora «tutto»).
Per esempio `{"acqua": 0.8, "vento": 0.2}`. Il giardino non ha un suo
ordine delle tracce né una sua tonalità: prende ruoli, note e giri **dalle tue tracce**, come sono.

**Il giardino e il pilota** vanno insieme: il pilota guida la forma (quali gruppi suonano, le mosse, l'energia), il
giardino cambia quello che suonano le tracce; tutti e due passano dalla coda di MOVES. Il giardino gira in un
programma suo, su un altro core del Pi 4: il tempo del grid non lo aspetta mai, e se il giardino si ferma il grid va
avanti.

**Provato nel simulatore con il firmware vero (una serata di 72 battute fino a SAVE THE SET; dalla 0.45 anche sedici
frasi di voci che crescono, riposano e tornano, un brano nato da un progetto vuoto, e il pilota con le voci che
riposano), e sul Pi e sull'FM-1 veri con la prova del banco (24 dicembre, il Pi alla 0.46.4). Con le mani, sui
Launchpad veri, non ancora; la 0.47.1 solo nel simulatore. Le soglie (quanto piccola nasce una voce, quanto riposa) sono
scelte senza averle ascoltate: i cursori sono lì per questo.**

**HUMUS REGISTA 1.0** installato sul Pi mette il suo regista dentro il bridge: allora il giardino e il pilota restano
spenti. Toglilo (`sudo sh disinstalla.sh` nella sua cartella) prima di accendere il giardino.

## LE PAGINE DEL TABLET (0.34.2)

Le cinque pagine SAGGA dentro RaspiMIDIHub (Live, Remote, Engines, Mod, Mutes) si disegnano in due modi. (Dalla 0.47
la pagina Motori si chiama **Engines** e la pagina **Break non c'è più**: l'aggiornamento la toglie da RaspiMIDIHub
con le sue celle e dà il nome nuovo alla pagina che avevi.)

* **Larghe** (così arrivano): per il tablet di traverso. Dodici celle per riga, da quattro a sette righe: la pagina
  sta quasi tutta nello schermo. RaspiMIDIHub disegna una pagina larga al massimo 900 punti, anche su uno schermo più
  grande: una pagina di quattro colonne era una striscia stretta in mezzo allo schermo, da scorrere a lungo.
* **Strette**: com'erano fino alla 0.34.1, quattro celle per riga. Per un telefono tenuto in piedi.

Sono **le stesse pagine**: stesse celle, stessi numeri MIDI, stessi collegamenti nella matrice, stesse etichette che
avevi cambiato. Cambia solo dove stanno le celle. Sulle pagine larghe qualche etichetta è più corta, perché deve stare
nella sua cella (per esempio GRV AMT, FX AMT, STOP@BAR, MUTE Q, PAT 1, LEN 1).

Per cambiare: sulla pagina del Pi, **LE PAGINE DEL TABLET**, tasto **Larghe** o **Strette**. Il Pi scrive la scelta
(`pagine.txt` nella cartella `sagga` della scheda, con i progetti) e **fa ripartire RaspiMIDIHub**: per una decina di
secondi il MIDI che passa dal Pi si ferma e le pagine di RaspiMIDIHub spariscono. Non farlo mentre suoni; se hai
cambiato la matrice e non l'hai salvata, salvala prima. Tutte e sei le pagine cambiano insieme. La scelta resta anche
dopo un aggiornamento del Pi.

**SAGGA Mutes Wide** resta com'è, sempre larga: se l'hai nella matrice continua a funzionare. Con le pagine larghe è
uguale a SAGGA Mutes: puoi tenerne una sola.

## PATTERN SUL PI (0.11; le frasi di due battute: 0.34)

Il Pi tiene, per ogni genere, le variazioni **in più** di ogni parte: quelle che sull'FM-1 trovi con SEQ + ALG dopo
l'ultima dell'FM-1 (`#13/12+PI`), e quelle che salvi tu dall'FM-1 con SEQ + SAVE. Sulla pagina, **PATTERN SUL PI**: scegli
il genere, vedi ogni parte con i suoi pattern, e puoi cancellarne uno. I file sono testo, uno per genere, in
`/boot/firmware/sagga/patterns/` (`TECHNO.txt` ...): una riga per pattern.

**Dalla 0.34** ogni pattern di serie è una **frase di due battute** (32 passi), come quelli dell'FM-1. Al primo avvio
della 0.34 il Pi rifà da solo, una volta, i file dei generi che avevi già toccato: le righe di serie di prima lasciano
il posto alle frasi nuove, e **le righe che avevi salvato tu restano**, in fondo al file, dopo una riga che comincia con
`# 0.34:`. Un pattern di serie che avevi cancellato torna, perché le frasi di serie sono tutte nuove. I tuoi pattern di
16 passi si caricano come prima.

**Dalla 0.37.2 c'è il vocabolario del live**: 50 pattern scritti a mano per il set del 29 dicembre, in sette generi.
Vengono **primi** tra quelli del Pi, cioè subito dopo le varianti dell'FM-1: con SEQ + ALG, BEAT e COOK li trovi appena
passata l'ultima variante dell'FM-1.

| genere | parte | cosa | sull'FM-1 |
| --- | --- | --- | --- |
| DUB TECHNO | BASS | il basso dub | #13-#18 |
| DUB TECHNO | CHORD | lo skank | #13-#18 |
| REGGAETON | CONGA | la cascara | #13-#18 |
| MERENGUE | HAT | la güira | #13-#16 |
| MERENGUE | PERC | la tambora | #13-#16 |
| FOOTWORK | KICK | la cassa | #13-#16 |
| FOOTWORK | SUB | l'808 | #13-#16 |
| BALANI | PERC | il djembe | #13-#15 |
| BALANI | BALAFON | il balafon | #13-#16 |
| JUNGLE | ARP | gli arpeggi hyperpop | #7-#12 |
| DNB | LEAD | gli hook hyperpop | #7-#9 |

I file sono in `patterns/vocabolario/` accanto a quelli di serie, con un commento sopra ogni pattern che dice il suo
numero e cosa è. Al primo avvio della 0.37.2 il Pi mette il vocabolario, una volta, anche nei file dei generi che avevi
già toccato: in cima, prima dei pattern di serie, chiuso da una riga che comincia con `# 0.37.2:`. **I pattern che
avevi salvato tu restano**, nello stesso ordine, ma sull'FM-1 il loro numero cresce di quanti pattern del vocabolario ha
quella parte (un tuo basso DUB TECHNO che era #25 diventa #31). Dalla pagina un pattern del vocabolario si cancella
come gli altri.

**Dalla 0.38 ci sono DUB e HYPERPOP**, due generi interi (sull'FM-1 e qui: `DUB.txt`, `HYPERPOP.txt`), al posto di
EXPERIMENT ed ELECTRO. Il vocabolario della 0.37.2 resta dov'è: il materiale principale del dub e dell'hyperpop ora è
nei due generi. **I pattern che avevi salvato tu** in EXPERIMENT passano in FOOTWORK, quelli di ELECTRO in TECHNO:
una volta, al primo avvio, in fondo al file del genere, dopo una riga che comincia con `# 0.29:` e dice da dove
vengono; ognuno sotto la sua parte, o sotto quella della stessa famiglia (un tuo basso va nel SUB di FOOTWORK). Le
progressioni salvate fanno la stessa strada. Le righe di serie dei due generi tolti restano in `patterns/retired/` (servono
solo a riconoscere le tue). In TECHNO (ARP), PHONK e BAILE FUNK (SUB) i pattern di serie del Pi sono rifatti: dentro
ci sono gli arpeggi e i bassi migliori di ELECTRO.

## IL PI NON DISTURBA LA MUSICA (0.23.2)

RaspiMIDIHub rifà tutta la sua matrice ogni volta che sul Pi un programma apre o chiude una porta MIDI (per ALSA: un
client che arriva o se ne va). Chiude le note che stanno suonando, stacca ogni collegamento, guarda i dispositivi e
ricollega: per un momento niente passa. E un programma che chiede l'elenco delle porte MIDI ne apre e chiude due.
Fino alla 0.23.1 tre cose di SAGGA lo facevano anche mentre suonavi:

* **la pagina del Pi** chiedeva all'FM-1 chi è (per scrivere `FM-1_973` in alto) la prima volta che la aprivi, e poi
  ogni dieci minuti finché restava aperta: ogni volta una mezza dozzina di client. Adesso lo chiede un pezzo del
  servizio per conto suo, **solo quando l'FM-1 è appena tornato** (acceso, riavviato, aggiornato: lo vede dal suo
  numero USB, senza aprire niente). Aprire la pagina non chiede più niente a nessuno. Un FM-1 che c'è e non risponde
  ancora viene richiamato dopo 6, 20 e 60 secondi, poi basta;
* **il bridge senza i due Launchpad** guardava le porte ogni 3 secondi, per vedere se erano arrivati: la matrice
  rifatta ogni 3 secondi. Adesso guarda `/proc` (non apre niente) e chiede le porte solo quando un dispositivo è
  arrivato o se n'è andato;
* **il bridge senza l'FM-1** finiva, e il servizio lo faceva ripartire ogni 2 secondi, ogni volta con uno sguardo alle
  porte. Adesso aspetta lì, fermo (`no FM-1 ...: the bridge waits for it`).

E una quarta, solo per chi tiene le patch dei synth con gli snapshot (`patches.json`): a ogni snapshot che tornava con
le sue patch il bridge apriva e chiudeva la porta di ogni synth, in mezzo alla musica. Adesso le porte dei synth le
apre quando parte (o quando attacchi il synth) e le tiene aperte.

In più il bridge **si accorge di un FM-1 che si riavvia in mezzo secondo**. Guardava i client ALSA una volta al
secondo, per numero e nome; l'FM-1 torna in 0,44 secondi con lo stesso numero e lo stesso nome (lo dice il log della
tua prova): il bridge restava lì collegato a niente, il grid morto finché qualcosa non lo faceva ripartire. Adesso
guarda anche i suoi collegamenti (`/proc/asound/seq/clients` li elenca porta per porta) e riparte se non ci sono più.
E un bridge che viene fermato (lo fa la prova del banco, e lo spegnimento del Pi) **spegne i Launchpad** e avvisa
l'FM-1: prima il grid restava acceso e fermo, e sembrava vivo.

**0.25: mentre aggiorni l'FM-1 il Pi lo lascia in pace.** Durante un aggiornamento l'FM-1 è un altro dispositivo,
"Felucca Update": il suo programma di caricamento. Fino alla 0.24 il bridge e il custode delle celle lo prendevano per
l'FM-1: il bridge si attaccava e gli mandava il suo saluto ogni secondo per tutta l'installazione (si vede nel log di
un'installazione vera). Adesso il caricatore non è l'FM-1: il bridge aspetta (`no FM-1 ...: the bridge waits for it`)
e torna quando l'FM-1 riparte con il firmware nuovo.

Quello che resta: quando attacchi o stacchi un dispositivo USB (un Launchpad, un synth, l'FM-1), RaspiMIDIHub rifà la
matrice, e il bridge riparte. È di RaspiMIDIHub, e succede in un momento in cui hai le mani sui cavi.

**Come sta il bridge.** *Controlla la matrice* (qualche secondo) e la prova del banco scrivono nel loro file anche le
ultime righe del bridge: le porte che ha preso, se aspetta l'FM-1, se gira senza i Launchpad, perché si è fermato. Alla
fine della prova, anche quello che dice quando riparte. Se il grid fa qualcosa di strano, quel file dice cosa.

**Il bridge che non si fermava (0.32.2).** Con la 0.32.1 sul Pi vero, una prova su cinque: il banco ferma il bridge
(`systemctl stop`), il bridge non finisce, dopo 90 secondi il sistema lo uccide e lo lascia `failed`. La prova
finiva con un errore di Python e il grid restava spento fino al riavvio del Pi. La causa è nel modo in cui la
libreria MIDI (python-rtmidi, sotto mido) chiude una porta d'ingresso: se un messaggio arriva proprio in quel momento,
la chiusura aspetta il filo della porta e il filo della porta aspetta la chiusura, per sempre. Tre cose, una dietro
l'altra:

* **il bridge, quando gli dici di fermarsi, saluta e se ne va**: spegne i Launchpad, avvisa l'FM-1, e il programma
  finisce lì, in un decimo di secondo, senza chiudere le porte una per una (le chiude il sistema, che non aspetta
  nessuno). Se anche il saluto si piantasse, dopo 8 secondi il programma finisce da solo e scrive nel suo registro
  dov'era fermo;
* **il sistema gli dà 15 secondi, non 90** (`TimeoutStopSec` nel file del servizio);
* **il banco non si fida**: se lo stop non torna, o il bridge c'è ancora, lo fa chiudere dal sistema e va avanti con
  la prova; alla fine lo fa ripartire sempre, e se non riparte lo dice (`ATTENZIONE: il bridge del grid non e'
  ripartito`) insieme a cosa premere: *Controlla la matrice*.

Lo stesso modo sicuro di chiudere una porta è nell'installatore (`fm1_install.py`) e nel test dell'FM-1.

**La copia del progetto (0.32.2).** Prima della prova il banco chiede all'FM-1 il progetto che ha in memoria, per
rimetterglielo alla fine. Il bridge sentiva passare quel progetto e lo salvava anche lui nella libreria, come se
avessi premuto EXPORT: **un file `sagga-NNN.sgq` in più a ogni prova**. E rispondeva all'FM-1 `SAVED ON THE PI`,
che copriva la domanda `PC TEST? SEL = YES` un secondo dopo che era comparsa: per questo la prima richiesta di
premere SEL non riceveva mai risposta, e la prova partiva alla seconda, venti secondi dopo. Adesso il banco avvisa il
bridge prima di chiedere (`/run/sagga/export-elsewhere`), e il bridge quella copia la lascia passare: niente file,
niente scritta. Lo stesso per `sagga_grid_bridge.py --export` lanciato a mano mentre il servizio gira. Il SAVE dal grid
(vista LIB), l'EXPORT dai tasti dell'FM-1 e l'editor della pagina salvano come prima. I file in più lasciati dalle
prove già fatte restano dove sono (uno per prova: copie del progetto che l'FM-1 aveva in memoria quel giorno); la
pagina non ha un bottone per cancellare un progetto: si tolgono mettendo la SD nel PC, cartella `sagga`.

**L'orologio del Pi.** Un Pi non ha orologio: senza internet resta indietro (i file della prova del 17 novembre 2026
portano la data del 26 ottobre), e dopo uno spegnimento può ripartire da un'ora già passata. I file della prova e le
versioni dell'editor prendono il nome dall'ora, e venivano ordinati per nome: una versione salvata "adesso" poteva
contare come la più vecchia ed essere buttata. Dalla 0.23.2 il nome di una versione è sempre dopo quello della più nuova che c'è, e della
prova appena fatta i file sulla SD restano sempre (con le due più nuove delle altre). Le date che leggi restano quelle
dell'orologio del Pi: sbagliate, ma in ordine.

## L'EDITOR DEI PROGETTI (0.14)

Nella pagina (porta 8090), accanto a ogni progetto della libreria, **editor**: tutto il progetto su telefono o PC -
le tracce con i loro step (0.28: dodici), lo step con note (fino a sei), velocity, gate, condizioni, ratchet, TIE, SLIDE e lock, le impostazioni
di ogni traccia, le lane disegnate col dito, le scene, la song, le catene, gli LFO, la chiave e il resto del progetto.
**Salva** lo riscrive nella libreria (la versione prima resta in `versioni/`, si ripristina dalla pagina); **Manda
all'FM-1** lo carica sull'FM-1 fermo (SAVE sull'FM-1 lo tiene). Sotto la lista dei progetti: **Nuovo** (un progetto
nuovo con il nome che scrivi; dalla 0.47 è **quello che fa l'FM-1 con NEW PROJECT**: dodici tracce da 32 step, ognuna
con il suo strumento e il suo canale - cassa sulla 1, basso sulla 6 sul canale 2, e così via; fino alla 0.46 era un
progetto bianco da 16 step con la traccia N sul canale N, senza strumenti) e **Ricevi dall'FM-1** (quello che l'FM-1 ha adesso). I progetti li legge e li scrive
`sagga_sgqjson`, compilato sul Pi dallo stesso codice del firmware: l'editor non può fare un progetto che l'FM-1 non
prende. Con il bridge del grid acceso l'hub chiede a lui (ha la porta dell'FM-1, file in `/run/sagga`); senza, usa
`sagga_grid_bridge.py --export / --import`.

0.23, i motori THEORY (fino alla 0.34: dalla 0.35 l'FM-1 apre un progetto fatto dai motori come uno della libreria, e
il segno non c'è più dopo che l'FM-1 lo ha salvato): una traccia il cui pattern è **fatto dai motori** ha accanto al nome un segno con il seme
(`◆8`: seme 8), e in alto leggi `sorgente THEORY (prossimo seme N)`, oppure `sorgente FREE` quando i motori sono
liberi dal genere (SEQ 8 K1 su FREE). Il fumetto del segno dice se il pattern è di nessun genere. L'editor tiene quello che i motori sanno di ogni
pattern (da quale seme, a che variazione): un passo che cambi resta, e l'ENERGIA dell'FM-1 continua a riempire e
svuotare il resto (non in un RUMBLE o in un SUB che segue la cassa: quelli, quando l'energia cambia, vengono rifatti
interi). Se **svuoti** o **sposti** un pattern, i motori lo dimenticano: è un pattern scritto a mano.
**Copia in...** su un altro pattern della stessa traccia porta con sé il seme; su un'altra traccia no.

0.32: nella scheda Progetto la **manopola MASTER** ha anche **ENERGY** (l'energia di MOVES, come sull'FM-1), e
**MORPH verso la scena** va su tutte le 32 scene (fino alla 0.31 l'editor ne offriva solo 8). La libreria del Pi arriva
all'FM-1 fino a 112 file (le righe 1-7 della vista LIB del grid; erano 64).

**0.24, le copie.** Sull'FM-1 la lunghezza è della traccia: quando una traccia è più lunga del suo pattern, negli step
in più il pattern gira di nuovo. Quegli step sono le sue **copie**, e l'editor le mostra in **verde-azzurro** (gli step
scritti da te restano verdi). Se ne selezioni una, sotto leggi di quale step è la copia.
Quando premi **Salva** il Pi rimette tutto a posto come farebbe l'FM-1 (lo fa `sagga_sgqjson`, con lo stesso codice
del firmware):

* cambi uno **step del pattern**: le sue copie cambiano con lui;
* cambi una **copia**: tutte le copie di quel pattern diventano step tuoi (il pattern è lungo quanto la traccia);
* **allunghi la traccia** (scheda Traccia, *lunghezza*): il pattern gira nei nuovi step, in tutti e 8 i pattern della
  traccia. Se dopo la fine del loop avevi scritto qualcosa, vale quello che hai scritto e non si copia niente;
* **accorci la traccia**: il pattern resta intero dopo il loop e torna com'era quando la riallunghi.

**0.25:** le copie nuove le vedi **subito**, mentre scrivi il numero della lunghezza, prima del Salva (fino alla 0.24
solo dopo). La pagina fa il conto come lo fa l'FM-1: quello che vedi prima del Salva è quello che trovi dopo.
Uno step copiato o incollato, o un pattern copiato su un altro, arriva sempre come step tuo, mai come copia.

**0.25, il metro e il resto.** Nella scheda **Progetto** c'è il **METRO**: la *battuta* in step (da 3 a 32; 16 è il 4/4,
14 il 7/8, 20 il 5/4) e *i suoi tempi* (i modi in cui quella battuta si divide: 7/8 = 2+2+3, 2+3+2, 3+2+2). Quando
cambi la battuta, le tracce lunghe un numero di battute la seguono (16 → 14, 32 → 28), come sull'FM-1; i pattern
restano scritti come sono. Su ogni riga di step un segno mostra dove cominciano i tempi e le battute. In alto, accanto
al nome, leggi il metro quando non è 4/4. Nella scheda **Traccia** la lista dello *step* ha i sei **poliritmi** (1/4
5:4 ... 1/16 7:4: cinque o sette step nel tempo di quattro) e *FOLLOW: le note* ha il quarto modo, **MELODY** (una
melodia resta dove è scritta e le sue note forti vanno sull'accordo). Il TURING lungo quanto la traccia è B = 17.
Un file MIDI esce e rientra con il metro del progetto.

**0.26.** Nella scheda **Progetto** c'è **IL CLICK** (la pagina SAVE 5 dell'FM-1): CLICK (OFF, REC, PLAY), COUNT IN,
CLICK OUT (il suono dell'FM-1 o un canale MIDI), il livello, la nota, e *le scene portano il metro*. La lista
**KEYBOARD** ha i due modi nuovi, CHORDS e CHORD <C3 (gli accordi della tastiera sono l'armonia), e i nomi dell'FM-1
per i due di prima (TRANSPOSE, TRANS <C3). Nella scheda **Traccia**, *FOLLOW: le note* ha il quinto modo, **SMOOTH**
(gli accordi si muovono poco). Un pattern dei motori copiato su un altro pattern porta con sé anche il metro in cui è
stato fatto.

**0.27.** Il convertitore conosce il **RETURN** di EVOLVE (SEQ 3, SEL + K2 sull'FM-1): un progetto aperto e salvato
nell'editor lo tiene. L'editor non mostra EVOLVE, come prima. Il profilo SIMPLE sta nelle impostazioni dell'FM-1,
non nel progetto: l'editor non lo vede.

**0.28.** Le tracce sono **dodici**, uno step ha fino a **sei note**, una traccia **otto lane**: l'editor li prende dal
progetto e li mostra tutti (nello step: nota 1-6, lane 1-8; nella scheda Lane: lane 1-8). Un progetto della 0.27 o di
prima si apre con le sue prime dodici tracce. Un file MIDI caricato nella pagina: i canali 1-12 diventano le tracce
1-12, le note dei canali 13-16 restano fuori. **ascolta** suona fino a sei note.

0.37: nella scheda **Traccia** il **modo** è FREE, IN KEY o DRUM, come sull'FM-1 (TAPE e BREAK solo sulla traccia che lo
è già: un progetto vecchio, un file MIDI). Le manopole MODE delle pagine SAGGA Live e SAGGA Engines del tablet lo stesso.

0.15: nella scheda **Progetto** il **NOME** del progetto (fino a 16 caratteri: l'FM-1 lo mostra con SAVE + PRESETS e
quando carica uno slot; **Nuovo** lo prende dal nome del file). La scheda **Tape** (dalla 0.47 c'è solo se il progetto ha una traccia TAPE) è il piano roll delle tracce TAPE:
tocchi il vuoto e c'è una nota da un sedicesimo, la trascini per spostarla, dal bordo destro la allunghi, Canc la toglie;
battute e quantize del loop sulla stessa riga. Nella scheda **Traccia** il **GROOVE** (il template e quanto). In alto:
**segui l'FM-1** (mentre suona, lo step di ogni traccia ha una cornice bianca, il Tape una linea che corre) e
**ascolta** (lo step che accendi, la nota del roll che tocchi la suona l'FM-1 su quella traccia; nello step c'è anche
**♪ ascolta**). Segui e ascolta passano dal bridge del grid: deve essere acceso, con l'FM-1 collegato. Dalla 0.15 il
bridge gira anche senza i Launchpad (per la libreria e l'editor) e riparte da solo, col grid, quando li attacchi.

**0.36, DAL VIVO: i pattern all'FM-1 mentre suona.** Nella scheda **Tracce**, sotto gli step, il riquadro **Dal vivo**:
il pattern che stai guardando (P1-P8) delle tracce spuntate. All'inizio sono spuntate le tracce che hanno qualcosa in
quel pattern; una TAPE non si può spuntare (non ha pattern).

* **Manda all'FM-1**: salva le modifiche (se ce ne sono) e manda quel pattern di quelle tracce **nel progetto che
  l'FM-1 sta suonando**, anche mentre suona. Quello che si sente non cambia. Il pattern che una traccia **sta
  suonando** l'FM-1 non lo tocca mai: quella traccia resta fuori, e il riquadro lo dice (`T1: il P1 sta suonando`).
  Sull'FM-1 leggi `PI: T3 P5 IN, P2 PLAYS`.
* **Manda e lancia**: lo stesso, e poi i pattern **partono insieme alla QUANTISE** dell'FM-1 (fermo, o con QUANTISE
  NOW: subito). Sull'FM-1: `PI: P5 ON 3 TRACKS AT THE QUANTISE`.

Arrivano gli step (note, velocity, gate, condizioni, ratchet, lock, lane) e quello che i motori sapevano del pattern.
Le impostazioni della traccia restano quelle dell'FM-1 (lunghezza, canale ...): le copie si fanno per il loop della
traccia sull'FM-1. **UNDO** sull'FM-1 toglie tutto quello che è arrivato in una volta. Passa dal bridge del grid quando
gira, altrimenti la pagina usa `sagga_grid_bridge.py --patterns`. Servono un FM-1 e un Pi della 0.36.

Il modo di usarlo dal vivo: mentre l'FM-1 suona il P1, sul tablet scrivi la sezione dopo nel P5 delle tracce che
cambiano (o copia il P1 nel P5 con **Copia in...** e cambialo), poi **Manda e lancia** alla fine della frase. Oppure
**Manda all'FM-1** e lanci tu dall'FM-1, traccia per traccia (HOME + nero 5) o con una scena.

**0.23.2: il vecchio piano roll non c'è più.** Accanto a ogni progetto c'era anche il link *piano roll* (la pagina
della 0.11). Il suo *Salva* passava da un file MIDI, e il progetto che tornava non era lo stesso: una traccia TAPE su
un canale MIDI diverso dal suo numero finiva sulla traccia con quel numero (che diventava una TAPE, svuotata, mentre
la traccia giusta restava com'era); una traccia TAPE trasposta veniva trasposta un'altra volta; un loop di una battuta
tornava di quattro, con le note ripetute (e una nota che cambiavi restava quella di prima nelle altre tre). Bastava
premere *Salva*, anche senza toccare niente. La scheda **Tape** dell'editor fa le stesse cose e scrive le note così
come l'FM-1 le tiene, traccia per traccia. Un vecchio indirizzo `/roll/...` apre l'editor sulla scheda Tape.

## DA ABLETON (0.32.3; la nota M8: 0.32.6; le tracce nell'ordine del set: 0.34)

Nella pagina (porta 8090), sotto PROGETTI, la sezione **DA ABLETON**: i clip MIDI esportati da Ableton diventano un
progetto **a passi** nella libreria, già pronto per il set. Una traccia per parte, un pattern per clip, ogni traccia sul
canale della macchina che suona quella parte. Da lì: **editor**, **Manda all'FM-1**, SAVE sull'FM-1.

**In Ableton**: tasto destro su un clip MIDI, **Export MIDI Clip**. Il nome del file dice la parte e il pattern:
`palette-parte-numero`, per esempio `A-basso-2.mid` (il basso, pattern 2) o `A-kick-1.mid`. Senza numero il clip va nel
primo pattern libero; un numero già preso va nel primo libero dopo, e il rapporto lo dice. Le parole sono in italiano
e in inglese:

| traccia | parte | parole nel nome | macchina | canale |
| --- | --- | --- | --- | --- |
| 1 | CASSA | kick, cassa, bd | M8 1 | 1 |
| 2 | RULLANTE | rullante, snare, sd, clap, rim | M8 2 | 4 |
| 3 | HAT | hat, hats, hh, hihat, charleston | M8 2 | 5 |
| 4 | PERC | perc, percussioni, shaker, tom, conga, bongo, cowbell | M8 2 | 6 |
| 5 | TOP | top, ride, crash, cymbal, piatti | M8 2 | 7 |
| 6 | BASSO | basso, bass, bassline, sub, 808, reese | M8 1 | 2 |
| 7 | BASSO 2 | basso2, bass2, sub2, acid | M8 1 | 3 |
| 8 | LEAD | lead, melodia, melody, hook, synth | MicroDexed | 8 |
| 9 | ACCORDI | accordi, chord, chords, stab, keys, piano | MicroDexed | 9 |
| 10 | PAD | pad, atmo, atmosfera, drone, strings, archi | MicroDexed | 10 |
| 11 | ARP | arp, arpeggio, seq, pluck | MicroDexed | 11 |
| 12 | SAMPLE | sample, campione, intro, interludio, outro, vox, fx | Zynthian | 12 |

**Dalla 0.34 le tracce sono nell'ordine del set dell'FM-1**: le batterie da 1 a 5, i bassi su 6 e 7, il resto da 8 a 12.
**I canali non sono cambiati**: ogni parte esce sul canale di prima (fino alla 0.33 traccia e canale erano lo stesso
numero: il basso sulla 2, il rullante sulla 4). Un progetto già importato resta com'era; per averlo nell'ordine nuovo
importa di nuovo i suoi clip. I canali che avevi salvato dalla pagina valgono ancora: sono della parte, non della traccia.

I canali si cambiano dalla pagina (la tabella sotto il modulo, **Salva canali e nota**): restano nella libreria del Pi
(`ableton.json`) e valgono dal progetto dopo. La matrice di RaspiMIDIHub manda i canali alle macchine: 1-3 l'M8 1, 4-7 e
13-16 l'M8 2, 8-11 il MicroDexed, 12 lo Zynthian. Dalla 0.32.6 la tabella dice la macchina del canale che scrivi (la
PERC sul 12 dice Zynthian). Le batterie sono tracce DRUM, i bassi del gruppo BASS, il resto MELODIC: i gruppi dell'FM-1
(mute per gruppo) funzionano subito.

**Un clip di tutta la batteria** (`drums`, `batteria`, `beat`, `kit`, `groove` nel nome) si divide da solo per nota, come
nei Drum Rack: 35-36 la cassa, 37-40 il rullante, 42 44 46 gli hat, i piatti su TOP, il resto su PERC.

**Cosa diventa ogni clip:**

- ogni nota va sul sedicesimo più vicino, e quanto era spostata resta nel **NUDGE** del passo (fino a mezzo passo): lo
  swing e le spinte del clip restano come erano;
- la stessa nota due o più volte in un sedicesimo (un rullo di 1/32) è un **RATCHET**;
- fino a sei note insieme sono un accordo; di più: restano le sei più basse (le più forti, sulle batterie);
- una nota che tiene oltre l'inizio della nota del sedicesimo dopo è un **TIE** (legato: un synth mono scivola); più
  lontano, la nota dura quanto dice il clip (fino a 64 passi);
- un clip di 1, 2 o 4 battute è un pattern. In una traccia più lunga i clip più corti ricominciano da capo: sono le
  **copie** dell'FM-1, come quando allunghi una traccia. Un clip di 3 battute va bene da solo (traccia di 48 passi);
- da 5 a 8 battute: una coppia di pattern (1+2, 3+4 ...), la traccia in **CHAIN**;
- l'unico clip di una parte, più lungo di 8 battute (fino a 16): una traccia **TAPE**, con il suo tempo esatto;
- il tempo è quello dei clip (se è diverso, quello della maggioranza; o lo scrivi tu nel campo BPM);
- la **scena N** suona il clip N di ogni parte (una parte con meno clip: il suo ultimo).

Non entrano i CC e il pitch bend dei clip, e un tempo diverso da 4/4 viene letto in 4/4: il rapporto lo dice, file per
file. Un progetto con lo stesso nome lascia il vecchio fra le sue versioni (si ripristina dall'editor).

Sugli M8 ogni nota suona il campione alla sua altezza: **TRANSP OFF** toglie solo le trasposizioni dell'M8 stesso (la
scala, il transpose della chain e del progetto), non quella della nota che arriva. (Fino a novembre qui c'era scritto il
contrario: per il manuale dell'M8 non è così.) Il campione suona alla sua altezza vera sulla nota che l'M8 chiama
**C-4**: quel numero è la tua **nota M8 (N)**. Il manuale (capitolo «Il tuo set», «La nota giusta») ha la prova per
trovarla.

**La nota M8 (0.32.6).** Sotto la tabella c'è la casella **nota M8 (N)**: scrivi N (accanto compare come la chiama
l'FM-1: 48 è C3) e premi **Salva canali e nota**. Da lì ogni parte di batteria che va a un M8 (canali 1-7 e 13-16)
arriva su N: la sua nota più usata diventa N, le altre si spostano con lei della stessa distanza (come farebbe il
TRANSPOSE della traccia), e la PEN della traccia è N, così anche i passi nuovi che scrivi sull'FM-1 suonano giusti. Una
nota che uscirebbe da 0-127 rientra di un'ottava. Una parte di batteria su un canale che non va a un M8 resta com'è, e
il rapporto lo dice traccia per traccia. Casella vuota: le note restano quelle del clip (36, 38, 42 ...), e il rullante
può uscire più alto o più basso di come lo senti in Ableton; il rapporto te lo ricorda.

Una parte con suoni diversi sullo stesso canale (PERC con conga e shaker) sull'M8 vuole uno strumento a slice, o un clip
per suono: il rapporto la segnala. Con N le note diverse restano diverse (la più usata su N, le altre intorno).

Lo stesso da un terminale, anche sul PC (con `sagga_sgqjson` compilato):
`python3 sagga_ableton.py -o PALETTE-A.sgq A-*.mid [--bpm 124] [--canali ableton.json] [--nota-m8 48]`.

## Il RP2040-Zero (porta PC, solo per l'expander o se vuoi collegare un computer al Pi 4 senza passare dall'FM-1)

Firmware in `rp2040/`: si compila su WSL con il Pico SDK (`rp2040/README.md`, cinque comandi) e si copia il `.uf2`
sulla schedina tenendo premuto BOOT. Fili: GP0 → pin 10 del Pi, GP1 → pin 8, GND → pin 6 (stessi pin su 3B e Zero;
l'installatore spegne il Bluetooth, che sul 3B usa quella UART). Il LED: verde quando
arriva dal computer, blu dal Pi, rosso se la UART trabocca.

## Il vassoio

`case/sagga-hub-case.scad`: in testa al file ci sono le misure da sostituire (l'FM-1, la powerbank, la MICROMIDITRS,
la posizione della USB-C dell'FM-1). Il 3B poggia su quattro perni nei suoi fori M2.5, con le USB-A verso la parete
sinistra: lì una finestra per i cavi dei Launchpad, e nell'incavo davanti alle porte si infilano anche i cavi interni.
Sul retro: USB-C del RP2040 (porta PC), i due jack TRS. Sulla parete della powerbank (`pb_wall`): la finestra della
sua presa di ricarica, così si carica senza aprire nulla, e il foro del pulsante. L'FM-1 appoggia sopra e chiude il
vassoio; la spina ad angolo scende dentro da una fessura nel bordo. Se i moduli chiedono più spazio dell'impronta
dell'FM-1 il vassoio cresce da solo (lo dice la console di OpenSCAD).

## Cosa non c'è (ancora)

L'audio: l'FM-1 manda il suo audio via USB al Pi, quindi registrarlo si può; l'ingresso audio analogico e l'audio
dell'FM-1 verso il computer no. La porta PC porta MIDI, non audio.

## Test

`python3 tests/sagga_hub_tests.py` nel repository: pacchetti USB-MIDI e SLIP (anche contro il C del RP2040), il link
della porta PC su una pseudo-seriale, la pagina dei firmware con un installatore finto, l'aggiornamento del Pi, la
sezione del banco. `python3 tests/sagga_banco_tests.py`: il programma del banco contro un FM-1, un RaspiMIDIHub e un
systemctl finti. `python3 tests/sagga_celle_tests.py`: il custode delle celle contro un RaspiMIDIHub finto che le perde
come il vero. `python3 tests/sagga_ableton_tests.py` (0.32.3): DA ABLETON, i clip letti, le parti, i passi, e il progetto
suonato dal firmware nel simulatore, nota per nota contro i clip; dalla 0.32.6 anche la nota M8 (le batterie su N, la
casella della pagina in un browser vero).
