# L'esploratore: il firmware provato tutto, in pochi minuti

`tests/sagga_explore.py` fa al firmware quello che faresti tu provandolo, ma ogni gesto, in ogni situazione, e senza
stancarsi. Gira sul computer, senza l'FM-1: il firmware vero (lo stesso `firmware/src/dinghy.c` che va sull'FM-1) è
compilato per il PC con il simulatore (`tests/host.c`), che va circa 400 volte più veloce del tempo vero.

```sh
python3 tests/sagga_explore.py            # tutto: un quarto d'ora (con due processori; nella 0.11 erano 3 minuti e mezzo)
python3 tests/sagga_explore.py --veloce   # tre minuti: le situazioni e i gesti principali (è nella suite dei test)
```

Alla fine scrive `build/explore/RAPPORTO.md` (cosa non va, e come rifarlo), `build/explore/EFFETTI.md` (per ogni gesto,
cosa cambia) e `build/explore/rapporto.json`.

## Come lavora

1. **Le situazioni.** Prepara la macchina in 35 modi (erano 12 nella 0.12, 23 nella 0.24, 28 nella 0.26, 30 nella 0.28, 34 nella 0.32): vuota ferma e in play, una band TECHNO in play, una HOUSE con
   l'armonia su LOCK, una BALANI ferma (0.29; prima era AMAPIANO), una progressione USER con FOLLOW RETRIG e 3+3+2, GENRE LIVE, VIAGGIO, PERF,
   note lunghe con un loop fra due step, il grid attaccato, e (0.12) una band JUNGLE con la traccia 1 in BREAK; 0.13 e 0.20: tre con le cose nuove di allora (CHAIN LIST e MOTION, gli LFO, i MIDI FX in catena); 0.18: **il
   tablet e il grid insieme** (REMOTE 13 + 14, il grid, la band in play), con una e con due porte USB (con due i valori
   tornano al hub sulla porta 2). 0.23: **cinque con i motori THEORY**: una band TECHNO; una REGGAETON
   (regole scritte a mano dalla 0.29) con GENRE LIVE; SOURCE FREE (nessun genere) con pattern di quattro battute, ferma; una GQOM
   (0.29; prima era AMAPIANO) con il tablet e il grid; una HOUSE sulle MOSSE, dove RISER, DROP e l'energia riempiono e svuotano quello che i motori hanno fatto.
   0.24: **una con le lunghezze**: una band TECHNO con la traccia 1 da 32 step (la seconda battuta sono le copie del
   pattern) e la traccia 9 da 19 (tre copie: il polimetro; dalla 0.33 la 9, perché nel set la band lascia vuota la 8), sulle MOSSE con le mosse **alla battuta**: così una mossa
   chiesta (LONGER e SHORTER comprese) è già successa quando la sonda guarda, due battute dopo. Nelle altre situazioni
   le mosse aspettano la fine della frase, 16 battute, e la sonda le vede solo in coda. E ogni situazione che nel nome
   promette una lunghezza viene controllata prima di cominciare: la 0.24, alla prima stesura, aveva lasciato "pattern
   di quattro battute" a esplorare tracce da una battuta sola (SAVE 2 K4 non era più LIBRARY LENGTH), e niente lo
   diceva.
   0.25: **quattro con le cose nuove**. **Il 7/8** (una battuta di 14 step, 2+2+3): una band TECHNO dei motori fatta in
   quel metro, la traccia 2 da 28 step (due battute) e la traccia 9 da 19 (la polimetria), le mosse alla battuta.
   **Il 5/4** (20 step): la band HOUSE della libreria, l'armonia accesa (un accordo ogni 20 step), la traccia 1 da 40.
   **I poliritmi**: la traccia 3 a 1/4 5:4 con un loop di cinque step, la traccia 5 a 1/16 7:4, un TURING lungo quanto
   la traccia che gira. **La melodia**: la band FREE dei motori, una progressione USER che cambia accordo dentro la
   battuta (3+3+2), il LEAD sulla traccia 8 in MELODY e selezionato, così le manopole della traccia girano sulla
   melodia. E il controllo "una situazione è quello che dice" adesso guarda anche altri valori promessi dal nome: la
   quarta situazione parte solo se la traccia 8 è davvero in MELODY con FOLLOW acceso, e l'armonia accesa e non su LOCK.
   0.26: **una con le cose nuove**. Una battuta di 20 step (5/4), una band FREE dei motori **nata in cinque**, con le
   risposte fatte di note; le scene portano il metro (GLO 4 K3); il CLICK acceso mentre suona, come nota sul canale
   MIDI 10 (SAVE 5); KEYBOARD su CHORDS (SAVE 4). Il nome della situazione promette che il LEAD e il BASS sono pattern
   fatti nel modo nuovo (`thv` 3), e viene controllato prima di cominciare.
   0.27: **una con le cose nuove**. Una band dei motori in un progetto **senza tonalità** (dove l'arpeggio andava una
   quinta sopra), EVOLVE acceso sul banco ogni 16 battute con **RETURN 50**, il profilo **SEMPLICE** (le pagine SEQ 2 e
   SEQ 3 si vedono solo mentre suonano: qui SEQ 3 c'è, EVOLVE è acceso), in play. Il nome promette il profilo, EVOLVE
   e il RETURN, e viene controllato prima di cominciare.
   0.28: **una con le cose nuove**. Le tracce sono dodici: una band TECHNO, la **traccia 12** scelta (la banca 9-12, che
   ne ha quattro), un **accordo di sei note** sul suo primo passo (SEL + sei tasti), i **lock delle lane 7 e 8** (ENV 7
   e 8), in play. Il nome promette la traccia scelta, le sei note e i lock: la sonda ha due valori nuovi per traccia,
   `poly` (quante note ha il passo scritto più pieno del pattern) e `lx` (i passi con un lock sulle lane 7 o 8), e
   viene controllata prima di cominciare. ENV ha otto pagine: l'esploratore gira le manopole anche sulle lane 7 e 8.
   0.30: **due, con le cose della 0.29 e della 0.30**, perché dalla 0.27 si può passare alla 0.30 in un colpo.
   **La 0.29**: una band BALANI dei motori (con il BALAFON), la scala HUNGARIAN MINOR, PROG 7, il groove MALI, e sulla
   traccia 3 ROLL e ACCENT in catena (HOME 6), in play. Prima di cominciare la sonda controlla la scala, la
   progressione, i motori e i due effetti in catena. **La 0.30**: le scene 17 e 32 salvate, una song di 70 entrate che
   suona dalla 65, le snapshot 9 e 16 nella banca 9-16, il tablet e il grid, la band in play. La sonda ha quattro
   valori nuovi, `sbank` (la banca delle snapshot), `son`, `spos` e `slen` (la song accesa, dove suona, quante entrate
   ha), e prima di cominciare controlla quelli e il cursore delle scene sulla 32. Nei gesti sono entrati SHIFT + i pad
   della riga 2 delle viste PROJ (le scale nuove della 0.29) e SONG (le scene 17-32), SHIFT + la riga 8 della vista FX
   (le snapshot 9-16), e sul tablet i valori nuovi di GROOVE, MIDI FX e CHORD.
   0.31: **una, con i gruppi e la banca 9-12**: una band TECHNO, la traccia 10 scelta (la banca 9-12, dove i bottoni
   traccia 12-15 del grid sono i mute di 9-12), la T9 muta dal bottone 12, un LFO VEL sul gruppo BASS (la vista LFO del
   grid, riga 7 pad 14), LOOP e REPEAT senza la batteria (la vista FX, riga 4 pad 13), il tablet e il grid, in play. La
   sonda ha nove valori nuovi: `spage` (la pagina di step), `lmask` (le tracce di LOOP e REPEAT), `gkill` e `rkill` (i
   KILL dei gruppi del grid e del remoto), `lfosel`, `lfot` e `lfod` (l'LFO scelto sul grid, la sua traccia o il suo
   gruppo, la destinazione), `chs` (i canali delle dodici tracce) e `cmask` (lo SCOPE CUSTOM); prima di cominciare
   controlla la traccia, il mute, l'LFO e il LOOP. Nei gesti sono entrati il bottone traccia 6 del grid (nella banca 9-12
   il mute di T10) con e senza SHIFT, SHIFT + le righe 5-8 della vista DRUM (nella banca 9-12 la forza degli step) e
   SHIFT + la riga 6 della vista FX (il KILL di un gruppo che resta). La regola CANALE sa che la riga 4 di PROJ, pad
   13-16, cambia i canali.
   0.32: **una, con i tasti che non facevano niente**: la manopola MASTER sull'ENERGIA (SAVE + K1), una band TECHNO,
   l'LFO 1 su VEL copiato (LFO + nero 7) e incollato sull'LFO 2 (LFO + bianco 2, LFO + nero 8), la lane 2 della vista
   CC in rampa (riga 8 pad 7), su SLIDE (pad 4) e copiata (riga 5 pad 13), la frase di 8 battute (MOSSE, riga 4 pad 13)
   e le mosse a ogni battuta (riga 6 pad 10), il tempo 140 (PROJ, riga 7 pad 15) e MUTE QUEUE (riga 5 pad 11), il
   tablet e il grid, in play. Prima di cominciare la sonda controlla il tempo e l'LFO. Nei gesti sono entrati i 128 pad
   della **vista LIB** (senza un Pi: chiedono, e lo dicono). La regola ARMONIA conosceva la vista MOSSE con il nome di
   prima (VIAGGIO, fino alla 0.29): con le mosse alla battuta i suoi pad delle progressioni, del genere e della chiave
   cambiano l'armonia dentro le due battute che la sonda guarda - a mano, come PRESETS e GLO 3 K3; i pad 14-16 della
   riga 7 (HARMONY, LOCK, le battute) sono ARP 3 K1 e K3, anche sotto LOCK.
   0.32.1: **una, con le 32 scene e le 16 snapshot dal tablet**: una band TECHNO, la scena 11 tenuta dal pannello,
   poi dalla pagina SAGGA Remote le due manopole nuove sulle banche 9-16 (canale 12, CC 37 e 39), STORE 2 (che lì è la
   snapshot 10) e SCENE 3 (che lì è la scena 11), il tablet e il grid, in play. Prima di cominciare la sonda controlla
   la scena, la snapshot e la banca delle snapshot del pannello (che è andata dietro alla snapshot tenuta). Nei gesti
   del tablet sono entrati SCENES (tre valori) e SNAPS (due), e della pagina Remote SCENE 3 e 8, SNAP 2 e STORE 2
   (fino alla 0.32 fra i gesti del tablet i bottoni della pagina Remote non c'erano: li premeva solo il banco, dal Pi).
2. **I gesti.** Più di 5000 (0.23: 5416 con il grid e il tablet, 2901 senza; 0.30: 5641 e 3069; 0.31: 5723 con il grid e il tablet; 0.32: 5851 e 3069; 0.32.1: 7269 e 4119, con le manopole girate fino in fondo e i controller del remoto al massimo): ogni bottone da solo e tenuto con un altro; ogni manopola su ogni pagina di HOME, GLO, SEQ,
   ENV, LFO, ARP e SAVE (le pagine della 0.12), con e senza SEL, avanti, indietro, avanti-e-indietro, e (0.32.1) fino in fondo: 127 scatti in su e 127 in giù; ogni tasto
   della tastiera da solo e con ogni modificatore (SEQ, HOME, FX, EDIT, ARP ... e **ogni gruppo + SEL: il PICK**); i gesti
   a due step (la nota lunga, e con SEL + FX il loop); i tasti tenuti della 0.12 (REC = TAKE, SEL + GLO = viaggio off, GLO +
   SEL + OCT); **le finestre** (un tocco su HOME, SEQ, EDIT, ENV, LFO, ARP o FX, poi un tasto, una manopola o una pagina,
   poi il tocco che chiude); il MASTER; i bottoni e i 128 pad del grid in ogni vista (FOLLOW compresa); 0.18: **i comandi
   del tablet** (SAGGA Live sul canale 12, TRACK sul canale 13: ogni manopola con un paio di valori, ogni interruttore
   acceso e spento, ogni tasto), solo nelle situazioni con il tablet. Nelle sessioni di quelle situazioni pannello, tablet
   e grid sono un terzo dei gesti ciascuno.
3. **Una copia per gesto.** Il simulatore prepara la situazione una volta, poi si copia (`fork`) per ogni gesto:
   ogni copia parte dalla stessa identica macchina, fa il suo gesto e guarda tutto lo stato (ogni impostazione di ogni
   traccia, l'armonia, la tonalità, i canali, i pattern ...) subito dopo, dopo due battute e dopo lo STOP. Una copia
   che non fa niente dice cosa cambia da solo con il tempo (gli accordi che girano, i dadi di EVOLVE ...): l'effetto
   di un gesto è la differenza con lei.
4. **Le coppie.** Poi 400 coppie di gesti per situazione: il secondo misurato contro il primo da solo. Così si vede,
   per esempio, se dopo aver caricato una band sfogliare i generi cambia gli accordi.
5. **Le sessioni.** Poi 200 sessioni di 60 gesti a caso. Se una rompe una regola, l'esploratore la riprova togliendo
   un gesto alla volta finché resta solo quello che basta a farlo succedere: il rapporto dà quella sequenza corta.

## Le regole

| regola | cosa non deve succedere |
| --- | --- |
| SFOGLIARE | sfogliare (pagine, cursore, traccia, genere, parte e variazione della libreria) che cambia la musica o l'armonia |
| ARMONIA | l'armonia che cambia senza che tu la tocchi (ARP 3-6, DICE PROG; erano SEQ 4 e 8 fino alla 0.11) o carichi qualcosa di un genere |
| LOCK | con l'armonia su LOCK, qualcosa che non sia ARP 3-6 o DICE PROG che la cambia |
| CANALE | il canale MIDI di una traccia cambiato da chi non deve (BAND, un dado, una manopola qualunque) |
| NOTE SCRITTE | BAND o KIT che cambiano la nota di una traccia dove hai scritto qualcosa |
| FASE | due battute dopo un gesto, una traccia che non è dove la battuta dice |
| COPIE | 0.24: due battute dopo un gesto (e alla fine), le copie di un pattern fuori posto: nel pattern che suona devono essere la fine del loop, ognuna uguale allo step del pattern che ripete; dopo il loop, in ogni pattern della traccia, solo il segno di dove il pattern finisce (uno step in pausa). Non guardata su una traccia TAPE, né mentre un loop fra due step o un LOOP del viaggio tiene la lunghezza |
| NOTE APPESE | dopo lo STOP, una nota accesa e mai spenta |
| CLOCK | il clock MIDI che salta (tanti tick quanti ne vuole il tempo) |
| MIDI | byte MIDI non validi |
| MORTO | il firmware che si pianta, o (con i sanitizer) un errore di memoria |
| RITORNO | una manopola girata di uno e poi indietro che non rimette la musica dov'era (da guardare) |
| MOTORI | 0.23: da fermo, un pattern fatto dai motori THEORY che non è all'ENERGIA della macchina, o di cui i motori ricordano uno stile che non esiste. 0.25: o che non è nel METRO della macchina (i motori lo rifanno quando il metro cambia); uno cambiato a mano resta nel suo metro, e lì l'energia non lo tocca. Dalla 0.25 la regola guarda anche la fine di ogni sessione |

Le regole sono scritte in fondo al file, una funzione ciascuna, con le eccezioni volute (`HARM_OK`, `CH_OK`,
`ACCETTATI`): aggiungerne una è qualche riga. Con i sanitizer trova anche gli errori di memoria:

```sh
SAGGA_SIM_CFLAGS="-fsanitize=address,undefined -g" python3 tests/sagga_explore.py
```

## Per guardare un caso da vicino

```sh
python3 tests/sagga_explore.py --solo "TECHNO band in play" --gesto "SEQ 1 PRESETS +1" --vedi
```

stampa lo stato prima e ogni campo che il gesto cambia (dopo, dopo due battute, da fermo) e quante note sono uscite.

## Per cercare più a fondo

Le sessioni a caso sono quelle che trovano le cose rare (due o tre gesti che da soli non fanno niente). Con un altro
seme sono altre sessioni; più lunghe ne contengono di più:

```sh
python3 tests/sagga_explore.py --sessioni 2000 --lunghe 150 --seme 58
```

Quattrocento sessioni da 60 gesti girano in circa 30 secondi.

## Cosa ha trovato

* **Sulla 0.10** (`SAGGA_EXPLORE_ROOT` = un albero 0.10): in 19 secondi, `SEQ + PRESETS` che cambia il genere da cui
  vengono gli accordi, cioè il problema delle tue note; e una traccia fuori fase dopo aver cambiato direzione (FWD,
  REV) mentre suona, che nessuno aveva notato.
* **Sulla 0.11**, da soli e in coppia: tre tracce fuori fase, corrette: dopo un cambio di direzione, dopo essere
  passata da TAPE e tornata, dopo un UNDO che rimette l'inizio del loop (`t011_in_time_after`).
* **Sulla 0.11**, nelle sessioni lunghe (cose che nessun gesto da solo fa): un dado rimesso com'era dopo una lunghezza
  cambiata in battuta, o sopra una traccia in TAPE; un loop di VIAGGIO lasciato a mano (in una sessione di 47 gesti che
  non si lascia accorciare: conta quando arriva ogni gesto); STOP dentro un DJ LOOP e poi CONTINUE; una cosa cambiata
  da fermo (la direzione, un dado rimesso) e poi CONTINUE (2 gesti: HOME 2 K1, SEL + PLAY); un RELOAD di una traccia a
  cui VIAGGIO aveva cambiato il loop (3 gesti: salva, HOME 8 ALG, SEL + SAVE). Corrette tutte; ognuna è una sessione di
  `t011_explorer_sessions`, che la rifà a ogni giro dei test.

* **Sulla 0.23**, in una sessione delle situazioni nuove con i motori: uno **snapshot** richiamato dopo aver cambiato
  la DIREZIONE di una traccia la lasciava uno step fuori dalla battuta (3 gesti: SAVE + SEL + nero 1, HOME 2 K1, SAVE +
  nero 1). Non c'entrano i motori: succedeva in ogni situazione, dalla 0.11. Corretto; è il test
  `t023_snapshot_direction`. La regola MOTORI è stata provata rompendo apposta il servizio dei motori in una copia del
  firmware: 17 errori sulle MOSSE, zero sul firmware vero.
  Il giro completo della 0.23, a errore corretto: 73.819 gesti da soli in 22 situazioni, 8.797 coppie, 200 sessioni
  da 60 gesti, nessun errore; la suite di nuovo con AddressSanitizer e UndefinedBehaviorSanitizer, nessun errore.

* **Sulla 0.24** (la lunghezza è della traccia, le copie): la regola nuova **COPIE** e una situazione nuova, con le
  copie nel loop e le mosse alla battuta. Il giro completo: 76.720 gesti da soli in 23 situazioni, 9.197 coppie, 200
  sessioni da 60 gesti, nessun errore, nemmeno di COPIE; in più 200 sessioni tutte nella situazione nuova, nessun
  errore. La regola è stata provata rompendo apposta il servizio delle copie in una copia del firmware: 150 sessioni
  corte, 5 errori COPIE (il primo: `copie fuori posto dopo due battute: T1 (dal gesto 34 ...)`), zero sul firmware
  vero; nella situazione nuova, con la stessa rottura, bastano i gesti da soli: 73 errori COPIE. La situazione nuova, al primo giro, ha fatto vedere due cose che le regole non conoscevano, tutte e due il
  firmware come deve essere: sulle MOSSE **K3 è il genere**, una mossa, e l'armonia lo segue (finché le mosse
  aspettavano la fine della frase nessuna sonda lo vedeva arrivare: adesso ARMONIA lo sa); e l'**inizio del loop**
  spostato e rimesso lascia le copie come step (è fra i "Visti e voluti" del rapporto). Un limite da sapere: un
  errore che vuole tre gesti precisi di fila (uno snapshot salvato, una lunghezza cambiata, lo snapshot richiamato)
  l'esploratore lo trova solo se il caso glieli mette in fila; per quelli ci sono le prove fisse del simulatore
  (`t024_copies`), che lo rifanno a ogni giro.

* **Il banco della 0.23 sull'FM-1 vero** (i file datati 26 ottobre 2026 dall'orologio del Pi, che era indietro: il
  banco, 4 sessioni; l'FM-1 completo, 28): i motori
  THEORY sull'FM-1 fanno le stesse parti del simulatore (le otto sessioni con i motori, uguali sonda per sonda), e
  nelle 28 sessioni le note sono le stesse, 28.068. Il rapporto segnava
  cinque cose; guardate una per una, quattro erano tempo o la prova stessa: un dado dal grid preso 1 ms dopo, il
  saluto del bridge mandato dopo la fine della sessione, il tasto di un loop letto 6 ms dopo a 300 BPM, un THROW
  girato 9 ms dopo. La quinta era vera: **sei messaggi che l'FM-1 aveva mandato e il Pi non aveva sentito** (in s014
  tre tick del clock, in s015 un tick e due note-off nello stesso istante), e una di queste due sessioni il rapporto
  non la segnava nemmeno. Da lì viene la 0.23.1 del confronto: le due prove nuove sul tempo, la regola PERSI, e i
  CONTI, con cui l'FM-1 dice quello che ha mandato e la prova dopo dirà da che lato un messaggio si perde. Rifatto
  sulle stesse due raccolte: il banco 0 errori; l'FM-1 completo 2 errori, i due PERSI.

* **Il banco della 0.24 sull'FM-1 vero** (17 novembre 2026; i file portano la data del 26 ottobre, quella
  dell'orologio del Pi): il banco, 21 sessioni, e l'FM-1 completo, 28. **Zero errori in tutte e 49 le sessioni**, niente
  da guardare, 47 note di TEMPO (sonde prese sul confine di uno step, tasti letti qualche millisecondo dopo: gli stessi
  casi della prova della 0.23). Il codice nuovo ha girato davvero sull'FM-1: nei messaggi si leggono `LENGTH 32: THE 16
  STEPS REPEAT`, `THE COPIES ARE YOUR STEPS NOW`, `LENGTH n AT THE BAR`. I sei messaggi persi della 0.23 non si sono
  ripetuti: PERSI 0, e l'FM-1 dice di aver mandato 402.973 messaggi senza scartarne uno (la causa di allora resta
  sconosciuta). Due cose sono venute fuori da quella prova. **LONGER e SHORTER non sono capitati in nessuna delle 49
  sessioni**: restano da provare a mano sull'FM-1. E durante l'installazione del firmware il bridge del grid si era
  attaccato al programma di caricamento ("Felucca Update") e gli mandava il suo saluto ogni secondo: non ha fatto
  danni, ed è corretto nella 0.25.

* **Sulla 0.25** (il metro, i poliritmi, i motori che si ascoltano, la melodia che conosce l'accordo): quattro
  situazioni nuove (sopra), e il controllo che una situazione sia quello che il suo nome dice guarda anche altri
  valori (`want`: l'armonia accesa e non su LOCK, la traccia 8 in MELODY). Il giro completo: **89.842 gesti da soli in
  27 situazioni, 10.796 coppie, 200 sessioni da 60 gesti, nessun errore, niente da guardare**. Al primo giro c'era una
  cosa da guardare, e si è vista perché la situazione della melodia lascia selezionata la traccia 8 e non la 1: la nota
  di uno step girata e rimessa (EDIT, SEL + K1) lascia la penna su quella nota. È il firmware come deve essere (la penna
  è l'ultima nota scritta): adesso è fra i "Visti e voluti", solo per quel campo. La regola **MOTORI** adesso
  guarda anche il metro, e la fine di ogni sessione: provata rompendo apposta il servizio che rifà i pattern dei motori
  nel metro nuovo, nella situazione del 7/8 ha dato 14 errori (le manopole di GLO 4, e sei sessioni ridotte a due
  gesti: `T1: fatto nel metro 21, la macchina e' nel metro 24`), zero sul firmware vero. Un limite da sapere: se al
  cambio di metro le tracce non ripartissero insieme dalla battuta nuova, l'esploratore **non** lo vedrebbe. La sua
  regola FASE misura ogni traccia contro il suo punto di partenza, non contro la battuta, e una traccia può stare
  fuori dalla battuta anche per scelta (RETRIG, un pattern che entra al BEAT). Quel caso lo guardano le prove fisse
  (`t025_metre`: rotto apposta, tre prove falliscono).
  Le prove fisse della 0.25 (`t025_*`, 68 controlli nel simulatore, più quelle del cuore e dei motori) sono state
  provate rompendo il firmware in dodici punti, uno alla volta: tutte e dodici le rotture trovate. Le prove del
  simulatore di nuovo con AddressSanitizer e UndefinedBehaviorSanitizer: nessun errore.

* **Sulla 0.26** (il click, gli accordi dal vivo, il metro delle scene, SMOOTH, il pedale e le rotelle, i motori nella
  battuta, le risposte con le note): una situazione nuova (sopra), e SAVE ha una pagina in più da sfogliare. Il giro
  completo: **94.367 gesti da soli in 28 situazioni, 11.197 coppie, 200 sessioni da 60 gesti, nessun errore, niente da
  guardare**. Un falso allarme del giro della 0.25 è stato capito e tolto: nelle coppie, dopo un gesto che apre le
  MOSSE, la manopola ALG non sfoglia niente: sceglie *quando* parte una mossa in coda (PHRASE, BAR, BEAT). L'esploratore
  la trattava come "sfogliare" e segnalava che la musica era cambiata; adesso lì è un comando. Il piano per l'FM-1 vero
  che va nello zip del Pi prende **ogni** situazione una volta (il numero era scritto a mano, 24, e le ultime
  situazioni della 0.25 ne restavano fuori): 27 sessioni più 4 con il tablet. Il banco: 26.
  Le prove fisse della 0.26 (`t026_*`, 83 controlli nel simulatore, più quelle del cuore e dei motori) sono state
  provate rompendo il firmware in diciannove punti, uno alla volta: tutte e diciannove le rotture trovate. Le stesse
  prove con AddressSanitizer e UndefinedBehaviorSanitizer: nessun errore. L'analizzatore statico di clang su tutto il
  firmware: quattro avvisi, nessuno vero (li ho guardati uno per uno).

* **Sulla 0.27** (il profilo SEMPLICE, RANDOM come un dado, il RETURN di EVOLVE, chi sta agendo, l'arpeggio senza
  tonalità): una situazione nuova (sopra). Il primo giro completo ha trovato **un errore vecchio**, della 0.24, in una
  sessione della HOUSE dei motori sulle MOSSE, ridotta a tre gesti: la traccia uno step più corta del suo pattern
  (HOME 1 K2 -1: il pattern aspetta intero dopo il loop, con il segno della sua fine), la finestra EDIT e OCT+ (il
  cursore sul segno), ENV 5 K1 -1. Due battute dopo le copie erano fuori posto (regola COPIE). ENV K1 girato verso il
  basso su un passo senza lock non scriveva niente, ma segnava il passo come scritto: il segno non era più un segno, e
  un passo così, acceso dopo con un tasto, suonava la nota 60 e non la penna della traccia (su una cassa, un altro
  suono). Corretto: sono i test `t027_mark` (il simulatore) e `test_v027_mark` (il cuore). La stessa sequenza con un
  lock vero (ENV 5 K1 +1) o con EDIT K1 sul segno falliva sulla 0.26 e passa sulla 0.27. Il giro completo, a errore
  corretto: **97.380 gesti da soli in 29 situazioni, 11.597 coppie, 200 sessioni da 60 gesti, nessun errore, niente
  da guardare**. Le prove fisse della 0.27 (`t027_*`, 32 controlli nel simulatore, più quelle del cuore e
  dell'editor) sono state provate rompendo il firmware in ventitré punti, uno alla volta: tutte e ventitré le rotture
  trovate. Le stesse prove con AddressSanitizer e UndefinedBehaviorSanitizer: nessun errore. Il piano del banco: 27
  sessioni.

* **Sulla 0.28** (dodici tracce, accordi di sei note, otto lane): una situazione nuova (sopra), e ENV ha otto pagine.
  La fuzz con i rilevatori (UndefinedBehaviorSanitizer) ha trovato subito **un errore della 0.28 stessa**: in HOME e in
  PERF la striscia dello schermo disegnava le celle 13-16 come tracce, leggendo oltre le dodici (senza i rilevatori non
  si vedeva). Corretto: le celle 13-16 sono spente, e lo guarda il test `t028_panel`. Il primo giro completo ha segnato
  una coppia sulle MOSSE (ARMONIA: GLO 3 SEL + K3, poi ALG): il genere chiesto con K3 aspetta la fine della frase, ALG
  porta le mosse alla battuta e il genere, con l'armonia che lo segue, arriva dentro le due battute della sonda. Il
  cambio è di K3, una mossa: è fra i "Visti e voluti". E i due valori nuovi della sonda, `poly` e `lx`, vedono lo step
  che una manopola ha scritto e riscritto (SET, un lock al valore di prima): come gli hash, RITORNO non li guarda. Il
  giro completo: **102.073 gesti da soli in 30 situazioni, 11.995 coppie, 200 sessioni da 60 gesti, nessun errore,
  niente da guardare**. Le prove fisse della 0.28 (`t028_panel` nel simulatore, `test_v028_image` nel cuore, la 0.27
  vera presa da git in `tests/sagga_compat27.sh`, l'editor, il convertitore MIDI, le pagine SAGGA) sono state provate
  rompendo il firmware e il Pi in dieci punti, uno alla volta: tutte e dieci le rotture trovate. Il piano del banco: 28
  sessioni; l'FM-1 completo: 33.

* **Sulla 0.29 e la 0.30** (22 generi con il BALANI, 8 progressioni, ROLL e ACCENT; 32 scene, 16 snapshot, la song
  da 128 entrate, le TAPE da 3072 eventi, UNDO a 32 righe): due situazioni nuove (sopra) e i gesti nuovi. Scrivendo la
  prova delle 32 scene è venuto fuori **un errore vecchio, della 0.9**: all'accensione l'FM-1 caricava l'ultimo slot
  ma lasciava fuori i suoi mute e il cursore delle scene (il LOAD li rimetteva). Corretto; lo guarda `t030_banks`, che
  spegne e riaccende il simulatore. Al primo giro la situazione della song ha segnato un RITORNO su LFO 6 e ARP 6 con
  PRESETS: il pattern in coda cambia alla fine del loop, e l'entrata fatta suonare subito mette la fine del loop fra
  l'andata e il ritorno. È la stessa cosa già fra i "Visti e voluti" per le altre pagine. Il giro completo: **110.996
  gesti da soli in 32 situazioni, 12.794 coppie, 200 sessioni da 60 gesti, nessun errore, niente da guardare** (13
  minuti con due processori). Le prove fisse della 0.30 (`t030_banks` e `t030_tape` nel simulatore, l'immagine nel
  cuore, la 0.29 vera presa da git in `tests/sagga_compat29.sh`, la song da 128 dell'editor) sono state provate
  rompendo il firmware e l'editor in tredici punti, uno alla volta: tutte e tredici le rotture trovate. Il piano del
  banco: 30 sessioni; l'FM-1 completo: 35.

* **Sulla 0.31** (i tasti delle tracce 13-16 sono i gruppi: batteria, bassi, melodiche, tutte; nella banca 9-12 i mute,
  le scene, le snapshot, la forza degli step e la rotazione sul grid): una situazione nuova (sopra) e i gesti nuovi.
  Rileggendo il codice di ogni pad, per dare un lavoro a quelli spenti, sono venuti fuori **due errori vecchi del
  grid**: dalla 0.29 la riga 3 di BEAT prendeva otto progressioni, e i suoi pad 7 e 8 (HARMONY e le battute di un
  accordo) non c'erano più; dalla 0.28 la vista CC disegnava spenti i pad delle lane 7 e 8. Corretti; li guarda
  `t031_grid`. Il giro
  completo: **117.129 gesti da soli in 33 situazioni, 13.194 coppie, 200 sessioni da 60 gesti, nessun errore, niente
  da guardare** (10 minuti con due processori). Le prove fisse della 0.31 (`t031_panel`, `t031_grid`,
  `t031_lfo_group` e `t031_group_retrig` nel simulatore, l'LFO sui gruppi nel cuore, la 0.30 vera presa da git in
  `tests/sagga_compat30.sh`, i gruppi nell'editor e nella pagina Mutes) sono state provate rompendo il firmware,
  l'editor e la pagina in quarantuno punti, uno alla volta: le prove le hanno trovate tutte e quarantuno (una, il solo
  di un gruppo che non si spegneva mai, solo dopo aver aggiunto il controllo che mancava). Il piano del banco: 31
  sessioni; l'FM-1 completo: 36.

* **Sulla 0.32** (i tasti e i pad che non facevano niente da sempre: con EDIT, ENV, LFO e SAVE tenuti i neri e i bianchi
  che restavano, la manopola MASTER sull'ENERGIA, e i pad spenti di quasi ogni vista del grid): una situazione nuova
  (sopra) e i pad della vista LIB nei gesti. Il primo giro completo ha segnato **26 volte ARMONIA, tutte sulla vista
  MOSSE**: la regola la conosceva come VIAGGIO, il suo nome fino alla 0.29, e con le mosse alla battuta della
  situazione nuova i pad delle progressioni, del genere e della chiave cambiano l'armonia dentro le due battute che la
  sonda guarda; i pad nuovi HARMONY e LOCK la cambiano subito. È a mano: la regola ora lo sa. Rileggendo i pad è venuto
  fuori anche un errore della 0.32 prima di uscire: su REGIA, che ha le righe delle MOSSE, un pad di traccia tenuto non
  tirava i dadi (il servizio guardava solo la vista MOSSE). Corretto; lo guarda `t032_grid3`. Il giro completo:
  **123.748 gesti da soli in 34 situazioni, 13.594 coppie, 200 sessioni da 60 gesti, nessun errore, niente da
  guardare** (13 minuti con due processori). Le prove fisse della 0.32 (`t032_panel`, `t032_grid`, `t032_grid2`,
  `t032_grid3` e `t032_maps` nel simulatore, l'ENERGIA nel cuore, la 0.31 vera presa da git in
  `tests/sagga_compat31.sh`, l'ENERGIA e le 32 scene nell'editor, i 112 file nel bridge) sono state provate rompendo il
  firmware, l'editor e il bridge in settantanove punti, uno alla volta: le prove le hanno trovate tutte. Il piano del
  banco: 32 sessioni; l'FM-1 completo: 37 (con una sessione per ogni situazione della 0.28, della 0.29, della 0.30,
  della 0.31 e della 0.32).

* **Sulla 0.32.1** (le banche del tablet per le 32 scene e le 16 snapshot, i pad del grid che chiedono due volte, il
  RESET di un LFO chiesto per quell'LFO, la song all'entrata 128, i nomi delle quattro forme di accordo della 0.29): una
  situazione nuova (sopra), nove gesti del tablet, e **ogni manopola girata fino in fondo**.
  * **L'errore che l'esploratore non vedeva.** La 0.29 aveva aggiunto quattro forme di accordo (7#9, 7B9, MAJ7#11,
    QUARTAL) e la tabella dei nomi degli accordi era rimasta a 32 righe su 36: C riempie il resto di zeri senza dire
    niente. In una progressione USER (ARP 5 K4) il nome di un accordo di quelle forme veniva letto dall'indirizzo 0: il
    simulatore muore lì, l'FM-1 mostra lo schermo del crash o lettere a caso. Dalla 0.29 alla 0.32 nessuna prova c'era
    arrivata, perché l'esploratore girava ogni manopola di uno scatto in su e uno in giù, e la fine di una lista sta a
    quaranta scatti. Adesso ogni manopola di ogni pagina, con e senza SEL, gira anche di 127 scatti in su e in giù
    (`FONDO`, 1050 gesti in più per situazione): con il firmware della 0.32 trova l'errore al primo giro (`MORTO`,
    `ARP 5 K4 +127`, nella situazione con la progressione USER).
  * **Il secondo errore, trovato dai gesti nuovi.** `GLO 3 K4 -127` nella situazione con due porte USB: `MIDI`, un byte
    che il MIDI non ha (249) mandato alla pagina. La chiave delle MOSSE girava intorno alle dodici note con un conto
    che reggeva due ottave in giù; oltre, la radice non era più una nota. Nessuna mano gira 25 scatti in un solo giro
    di lettura dei tasti, e dal tablet il salto è al più di undici: l'ha trovato solo il gesto nuovo. Corretto, con il
    genere e la progressione delle MOSSE (che restavano nella lista, ma sull'elemento sbagliato).
  * **I controller del remoto al massimo.** Lo stesso pensiero dal lato del tablet: ogni controller (0-119) dei tre
    canali che l'FM-1 ascolta (12 la traccia del tablet, 13 le pagine, 14 il remoto) mandato a 127, il valore che una
    manopola delle pagine non manda mai e un controller tuo può mandare. 359 gesti nelle sette situazioni con il
    tablet: nessun errore (la regola ARMONIA ora sa quali di quei numeri sono comandi dell'armonia). Con `--gesti` si
    fa girare solo una parte dei gesti (`--gesti "^tablet CH"`).
  * **Le tabelle contate dal compilatore** (`tests/sagga_tables.py`, nella suite): in una copia dei sorgenti ogni
    tabella dichiarata con una misura perde la misura e guadagna un `_Static_assert` della sua lunghezza; la copia si
    compila come il simulatore. 243 tabelle, più tre accorciate apposta per provare la prova. È così che è venuta fuori
    la tabella dei nomi: quattro righe in meno.
  * **Il giro veloce** (quello della suite) prendeva le situazioni delle ultime versioni contando dalla fine
    dell'elenco, e ogni situazione nuova spingeva fuori la più vecchia: con la 0.32 era uscita quella della 0.28, e
    niente lo diceva. Adesso le prende per nome: 0.28, 0.29, 0.30, 0.31, 0.32 e 0.32.1.
  * **Sotto i controllori della memoria.** Il giro completo è stato fatto anche con il simulatore costruito con
    AddressSanitizer e UndefinedBehaviorSanitizer (`SAGGA_SIM_CFLAGS`), per la prima volta tutto intero: **166.412
    gesti da soli in 35 situazioni, 14.000 coppie, 200 sessioni da 60 gesti, nessun errore** (un'ora e dieci con due
    processori), più i controller del remoto al massimo nelle sette situazioni con il tablet (2.534 gesti, nessun
    errore). Una lettura oltre la fine di una tabella, messa apposta dietro `GLO 3 K4 -127`, sotto i controllori
    è `MORTO`; senza, non si vede.
    Con il firmware di prima AddressSanitizer conferma anche un errore più vecchio, sulla pagina ARP 3: lo spazio per
    l'accordo che suona teneva 12 byte, e un nome di nove lettere con un posto a due cifre (`bVII9sus4 10`) ne scriveva
    13. Adesso ne tiene 16.
  * Il giro completo: **168.925 gesti da soli in 35 situazioni, 14.000 coppie, 200 sessioni da 60 gesti, nessun errore, niente da
    guardare** (14 minuti con due processori). Le prove fisse della 0.32.1 (`t0321_tablet_banks`, `t0321_chord_names` e
    `t0321_knobs_far` nuove; `t031_grid`, `t032_grid`, `t032_grid2`, `t032_panel`, `t032_maps` e `t015_link` con i casi
    nuovi; i nomi degli accordi nel cuore; le pagine; il programma del banco; le tre regole nuove del confronto) sono
    state provate rompendo il firmware, la pagina, il bridge, il programma del Pi e il confronto in cinquantuno punti,
    uno alla volta. Al primo giro due rotture erano passate (il valore della banca rimandato alla pagina; quale
    pressione di una cella conta): erano le prove a essere deboli, e sono state rinforzate. Adesso le trovano tutte.
  * I gesti a fondo e i controller al massimo sono del simulatore: i piani per l'FM-1 vero non li hanno (un tempo
    buttato a 300 o a 30, un clock passato a EXT, un PANIC fanno dei tempi di una sessione un'altra faccenda), e sono
    byte per byte quelli di prima più la situazione nuova. Il piano del banco: 33 sessioni; l'FM-1 completo: 38.

* **La 0.46.4 sull'FM-1 vero** (24 dicembre 2026; l'FM-1 è sempre alla 0.46.3): il banco con le sole righe del
  foglio, 18 sessioni, **48 righe a posto su 48** (il giorno prima, con il Pi alla 0.46.3, 37 su 46). I conti di ogni
  sessione: nessun messaggio non preso (`sx_missed` 0), nessuna mossa rimandata o lasciata perdere su 1.469 messaggi
  del Pi, la risposta dell'FM-1 al più tardi dopo 12 ms, nessun messaggio della prova rimandato, il programma
  della prova mai fermo 20 ms (`fermate` vuoto in tutte le sessioni), il giro più lungo dell'FM-1 15 ms, l'USB mai in
  attesa. Davanti al simulatore: lo stato dell'FM-1 uguale in tutte le 458 sonde (la g44d al passo vero, come
  sempre), le 53.364 note uguali in altezza e forza, le 586 righe che il pilota e il giardino dicono di sé uguali e
  nello stesso ordine. Il clock: il tick più lontano 6,4 ms dopo il suo momento, con sette tracce al giardino (la
  riga ne tollera 8: da tenere d'occhio). Con l'FM-1 completo del 23 dicembre, le 111 righe della macchina sono
  passate tutte sull'FM-1 vero. Restano i riavvii lenti: 8 su 19, da 3 a 17 secondi - in tutti il primo reset del
  bus arriva puntuale (711 ms dall'avvio) e la configurazione dopo, e il kernel del Pi mostra una sola enumerazione.

* **La 0.46.3 sull'FM-1 vero** (23 dicembre 2026; i file portano la data del 26 ottobre, l'orologio del Pi): l'FM-1
  completo due volte (43 sessioni delle righe, poi tutte e 82) e il banco due volte (18, poi 52). Era la prima volta
  dalla 0.41.1 che il pilota e il giardino giravano davanti a un FM-1 vero. 195 sessioni, 44.490 eventi della prova,
  nessuno in ritardo. L'FM-1 completo: 63 righe su 63 tutte e due le volte. Il banco: 37 su 46 e 42 su 46.
  * **Un difetto vero, del Pi: i messaggi mandati insieme.** L'FM-1 tiene un SysEx alla volta per il suo ciclo
    (`firmware/src/usb.c`: `sx_ready`), e uno che arriva intero mentre quello di prima aspetta non lo prende: lo conta
    soltanto (`sx_missed`). Il regista, il pilota e il giardino mandavano i loro uno dietro l'altro. Persi: l'ENERGIA
    del pilota dopo un FILL e una SEZIONE (il 40 del RESPIRO cinque volte su sei, lo 0 del FINE tre su quattro), una
    volta la SEZIONE e l'ADESSO dell'inizio del brano, il REGIA LED che fa rosso il pad del giardino ogni volta, un
    VIGORE due volte in 26 sessioni. Mai persi i pattern del giardino e le sue mosse: nelle 13 sessioni con il solo
    giardino le note sono le stesse del simulatore, 46.142 a prova (diversa solo la forza di 85). Il simulatore
    prendeva ogni messaggio, e per questo nessuna prova l'aveva visto. La conferma: tolti al simulatore esattamente
    quei messaggi, fa quello che ha fatto l'FM-1, sonda per sonda, e falliscono le stesse cinque righe. Corretto nella
    **0.46.4** (solo il Pi): il regista manda un messaggio alla volta (`OneAtATime` nel bridge), il simulatore tiene un
    messaggio alla volta (`HOST_SXSLOT`), e i conti di una sessione dicono quanti messaggi l'FM-1 non ha preso.
  * **Tre cose che erano della prova.** Le righe del clock (0.44/12, 0.45/12): ogni sonda tiene il ciclo dell'FM-1
    10-11 ms, e le sessioni scritte ne mettono una sul primo passo di una frase, così quel tick parte 12 ms dopo; e il
    programma della prova sul Pi si ferma intero ogni tanto (124 e 127 ms nello stesso punto delle due prove del
    banco, 237 e 370 ms in quelle dell'FM-1 completo: Python che raccoglie la sua memoria, con le raccolte di tutte le
    sessioni in mano) e segna insieme i tick arrivati nel frattempo. Le misure dell'FM-1 erano pulite: il suo giro
    più lungo 13 ms, l'USB mai in attesa. La riga 0.42/11 voleva `GRID ATTACHED` come ultima scritta, e sull'FM-1 vero
    dopo quella arriva `NOW: AT THE NEXT BAR`. I VALORI di due celle del tablet (t35a, g37a): le pagine avevano il
    valore giusto, il confronto guardava l'ultima cosa detta dall'FM-1 e non contava gli eventi del piano che la
    cambiano dopo. Corrette tutte e tre nella 0.46.4: sulle stesse raccolte la 0.45/12 e la 0.42/11 sono a posto, e
    il confronto dell'FM-1 completo non segna più i due VALORI.
  * **Non capita:** una sessione a caso su 82 (s014) con sei note in meno sull'FM-1 che nel simulatore (canale 1: due
    note con due echi ciascuna, dopo un tasto toccato 40 ms); dalla nota dopo di nuovo uguali.
  * **Vista:** l'FM-1 che riparte fra due sessioni e il Pi che lo ritrova dopo 5-17 secondi, circa una volta su cinque.

* **La 0.41.0 sull'FM-1 vero** (14 dicembre 2026; i file portano la data del 26 ottobre, l'orologio del Pi): il banco,
  34 sessioni, e l'FM-1 completo, 39, senza i Launchpad (il banco usa i suoi due finti). **L'FM-1 fa quello che fa il
  simulatore in tutte e 73**: il banco 0 errori e niente da guardare; l'FM-1 completo 0 errori e niente da guardare
  una volta capita la sessione 36 (sotto). Nessun blocco, nessuna nota appesa, nessun messaggio perso per strada, il
  clock giusto; il progetto tornato in memoria e le celle a posto alla fine di tutti e due i giri.
  * **La 0.41 (quello che si scrive dove la traccia non suona non si sente)**: i caricamenti nuovi sono girati in sei
    sessioni (`DUB HAT #n > P5`, `TAB T1: TECHNO KICK #n > P8`, `DUB KIT #n: 6 TRACKS, 1 WAIT`, `DUB BAND #n: 11
    TRACKS, 1 WAIT`, `DICE ALL: NOT WHILE A TRACK WRITES A PATTERN IT DOES NOT PLAY`) e cinque volte un pattern ha
    cominciato ad aspettare. **In nessuna delle 73 un pattern che aspettava è poi entrato a suonare**: quella metà
    sull'FM-1 vero non è provata (a mano: i punti 5 e 6 di "Come provarla" nelle note della 0.41.0).
  * **La sessione 36, e le tre del 9 dicembre.** Con i programmi della 0.41.0 il rapporto dell'FM-1 completo diceva 2
    errori e 4 da guardare, tutti sulla s036 (1266 note dall'FM-1, 986 dal simulatore). Prima di lei **l'FM-1 non era
    ripartito**: la sua risposta diceva ancora il riavvio numero 35, acceso da 64 secondi, e il kernel del Pi non aveva
    visto nessun distacco. La s036 era partita sulla musica della s035. Era già successo il 9 dicembre con la 0.38.0
    (b006 e b009 nel banco, s026 nell'FM-1 completo) e mai con la 0.37.0 (0 su 71); allora erano state lette come un
    comando perso sul Pi. Il confronto adesso riconosce queste sessioni e le rifà da dove era finita quella prima
    (la regola RIAVVIO, più sotto): la s036 è uguale al simulatore, con le stesse 1266 note; la s026 della 0.38.0 anche
    (38 sessioni, 0 errori, niente da guardare); nel banco della 0.38.0 la b006 è uguale e nella b009 resta una cosa
    da guardare, un campo degli LFO diverso alla prima sonda (33 sessioni, 0 errori, 1 da guardare).
  * **Dove si perde il comando.** Non sul Pi: i contatori dell'FM-1, chiesti due secondi dopo, dicono che la sua USB
    ha ricevuto **un pacchetto in più** dei messaggi che il suo test ha lavorato (918 e 917 con la 0.41.0, 875 e 874
    con la 0.38.0; in 211 riavvii riusciti i due numeri sono uguali), nessuno scartato (`sx_missed`, `xport`, `bad`,
    `held` a zero), e nessuna risposta al BOOT è partita. Il BOOT è arrivato intero e il test non l'ha mai visto.
    Nel firmware c'è una strada sola dove un messaggio ricevuto intero non viene lavorato e nessun contatore lo
    vede: il ciclo principale guardava **due volte** se la USB aveva un messaggio pronto, prima per l'app e poi per
    l'installatore, e l'installatore prende qualunque messaggio e lo lascia andare se non è suo. Un messaggio finito
    dall'interrupt della USB fra le due guardate andava perso così. Lo stesso per i messaggi della prova: in ognuno
    dei sei giri (0.37.0, 0.38.0, 0.41.0) il Pi ne ha dovuti rimandare da 2 a 14, **43 su circa 112.000**, e tutti e 43
    erano messaggi che l'FM-1 non aveva mai lavorato la prima volta (il loro evento è arrivato fra 406 e 417 ms in
    ritardo: il secondo di attesa meno i 600 ms di anticipo; una risposta persa al ritorno l'avrebbe lasciato in
    orario). Che sia questa la strada è **probabile, non provato**: non spiega perché il BOOT si perda più spesso
    degli altri (4 su 215, contro 43 su circa 112.000), e lo può dire solo l'FM-1 vero.
  * **Corretto nella 0.41.1** (`firmware/src/frame_poll.h`): il ciclo guarda una volta sola, e il messaggio pronto va
    all'app o all'installatore secondo di chi è. `tests/sagga_frame_poll.c` prova le due maniere con il codice vero
    della USB e dell'installatore e l'interrupt fatto scattare in ogni punto: con le due guardate il messaggio si perde,
    con una mai, e la stretta di mano dell'installatore ha la sua risposta in tutte e due. E i
    programmi della prova (il Pi e il PC) controllano che l'FM-1 sia ripartito e, se no, rimandano il comando. Tutto
    provato rompendo i pezzi nuovi in quattordici punti, uno alla volta: al primo giro una rottura era passata (il
    confronto che teneva la parte sbagliata di quello che fa il simulatore): era la prova a essere debole, ed è stata
    rinforzata. **La 0.41.1 non è stata provata sull'FM-1 vero**: un nuovo giro della prova dirà se era quella la
    strada (nessun messaggio rimandato, nessun BOOT rimandato).
  * Visti: nel banco RaspiMIDIHub ha perso una cella dell'FM-1 in un riavvio, e il Pi l'ha rimessa; nell'FM-1 completo
    in un riavvio su 39 l'FM-1 ha risposto dopo i 12 secondi e il Pi lo ha fatto ritrovare all'USB.

* **La 0.32.2 del Pi con l'FM-1 vero** (23 novembre 2026, sera; il file porta la data del 26 ottobre, l'orologio del Pi):
  il banco, 33 sessioni, con l'FM-1 ancora alla 0.32.1. **Sul Pi le tre correzioni della 0.32.2 si vedono**: la domanda
  `PC TEST? SEL = YES` ha avuto il sì alla prima richiesta (nelle prove di prima, mai); il bridge del grid si è fermato
  subito per la prova (il primo riavvio dell'FM-1 è partito 5 secondi dopo la risposta del Pi) ed è ripartito alla fine;
  la libreria aveva 13 file prima e 13 dopo (il backup del banco non ci è finito). **L'FM-1 fa quello che fa il simulatore in tutte e 33.** Il confronto
  segnava una cosa sola, ed era tempo:
  * **SIMULATORE, b031** (il profilo SEMPLICE, la band dei motori con EVOLVE): dalla sonda dopo il DICE della pagina
    SAGGA Break i pattern e l'accordo erano diversi. Il dice prende i suoi numeri dal ms in cui tira. L'FM-1 ha preso il
    messaggio un ms prima di un tick di clock e l'ha lavorato dopo il tick, nel giro del suo programma: il dice del
    simulatore tirato lì, un ms dopo e senza il tick, è il suo. Il confronto spostava i messaggi tenendo il loro tick, e
    così non poteva metterli dopo quel tick (la regola nuova di TEMPO, nella tabella più sotto). Con la regola nuova: **0
    errori, niente da guardare**; le due raccolte della 0.32.1 danno lo stesso rapporto di prima, parola per parola, e la
    prova del confronto ha un caso in più (un dice preso prima del tick e tirato dopo: tempo; tirato 40 ms dopo: errore).
  * Visti: in 5 riavvii su 33 l'FM-1 ha risposto dopo i 12 secondi e il Pi lo ha fatto ritrovare all'USB (erano 9 su 33);
    in un riavvio RaspiMIDIHub ha perso 12 celle dell'FM-1, e il Pi le ha rimesse.

* **La 0.32.1 sull'FM-1 vero** (23 novembre 2026; i file portano ancora la data del 26 ottobre, l'orologio del Pi): il
  banco (33 sessioni) e l'FM-1 completo (38). **In tutte e 71 l'FM-1 fa quello che fa il simulatore**, con le correzioni
  della 0.32.1 dentro (i nomi delle quattro forme d'accordo, le banche del tablet, i pad che chiedono due volte). Il
  confronto aveva segnato una cosa per raccolta, e tutte e due erano tempo. Corrette nella 0.32.2 (il firmware non
  cambia: la 0.32.2 è solo del Pi e di questi strumenti):
  * **SIMULATORE, s024** (l'accordo che suona: `iv9` dove il simulatore diceva `i7`) e **SIMULATORE, b014**
    (un THROW sul FILTER che torna indietro: 27 dove il simulatore diceva 26). L'FM-1 fa il lavoro di un millisecondo
    fino a 9 ms dopo, nel giro del suo programma (lo dice lui stesso: ogni sonda porta il suo ritardo più lungo, `lag`),
    e queste sonde sono cadute lì in mezzo: lette prima che quel tick di clock, o quel passo del THROW, fosse fatto. Il
    simulatore fa tutto al millisecondo. Rilette dal simulatore 6 e 5 ms prima sono identiche (e così una terza, in
    b013, 3 ms prima: quella il confronto la spiegava già, spostando i tasti). È la regola nuova di
    TEMPO (la tabella più sotto); una sonda che per tornare uguale andrebbe letta 300 ms prima resta un errore, e la
    prova del confronto lo controlla.
  * Con la regola nuova le due raccolte danno **0 errori, niente da guardare**. Restano, visti: in 9 riavvii su 33 e in
    8 su 38 l'FM-1 ha risposto dopo i 12 secondi, e il Pi lo ha fatto ritrovare all'USB (come dalla 0.20.9); in un
    riavvio RaspiMIDIHub ha perso 15 celle dell'FM-1, e il Pi le ha rimesse.
  * **Quello che i log hanno mostrato del Pi**, non dell'FM-1 (corretto nella 0.32.2, `tools/hub/LEGGIMI.md`): una
    prova su cinque il bridge del grid non si è fermato quando il banco lo ha fermato, e la prova è finita lì con il grid
    spento fino al riavvio del Pi; in tutte e cinque (e nelle due della 0.32) la prima richiesta di premere SEL è andata
    a vuoto, perché `SAVED ON THE PI` copriva la domanda sullo schermo dell'FM-1; ogni prova ha lasciato un progetto in
    più nella libreria.
  * Le prove della 0.32.2 (`tests/sagga_wayout_tests.py` e `tests/sagga_lockup.py` nuove: il blocco della libreria MIDI
    rifatto in quaranta righe di C, il bridge vero con porte finte che non finiscono mai di chiudersi; `t0322_elsewhere`
    nel bridge; `t_bridge_stop` e `t_backup_not_library` nel programma del banco; il sesto caso di `prova_tempo`) sono
    state provate rompendo il bridge, il programma del banco, l'installatore, gli strumenti del test, il file del servizio
    e il confronto in cinquantanove punti, uno alla volta. Al primo giro due rotture erano passate: la controfigura di
    mido non chiudeva le porte da sola quando Python le lascia, come fa mido vero. Resa fedele, ha mostrato un altro
    punto dove il blocco poteva tornare (un programma che finisce dopo aver lasciato le porte): corretto. Adesso le
    trovano tutte. **Sul Pi vero niente di questo è stato provato**: qui non ci sono né porte MIDI né systemd.

* **La 0.32 sull'FM-1 vero** (fra il 20 e il 22 novembre 2026; i file portano ancora la data del 26 ottobre, l'orologio del Pi): il
  banco (32 sessioni) e l'FM-1 completo (37). **In tutte e 69 l'FM-1 fa quello che fa il simulatore.** Il confronto aveva
  segnato quattro cose, e tutte e quattro erano sue, non dell'FM-1. Corrette nella 0.32.1:
  * **SIMULATORE, s024**: a 128 BPM le sonde (una ogni 700 ms) cadono 36 tick di clock una dall'altra quasi al
    millisecondo, e restano sul confine di un tick per sei sonde di fila. L'FM-1 ne ha letta una un tick prima del
    simulatore, proprio sulla battuta dove atterrava una scena in coda (con i suoi mute); la sonda dopo era ancora un
    tick prima, uguale tranne gli step. La regola voleva la sonda dopo tutta uguale: adesso le basta che abbia solo gli
    step, letta anche lei un tick prima o dopo. È TEMPO.
  * **PERSI, b012**: una nota (canale 2) quattro millisecondi prima di un KILL arrivato dalle pagine. Per far tornare
    una sonda più avanti il confronto aveva spostato tutti i tasti di 2 ms, e spostato così il simulatore quella nota la
    suona; con i millisecondi che l'FM-1 ha detto non la suona nemmeno lui. Adesso una nota è persa solo se la mandano
    tutti e due i replay (quello spostato e quello con i millisecondi dell'FM-1); se no è vista, con TEMPO. (I conti
    dell'FM-1, CONTI, lo dicevano già: quello che ha mandato il Pi l'ha sentito tutto.)
  * **VALORI, b030**: un pad del grid (PROJ) aveva spento il REMOTE: da lì l'FM-1 non ascolta le pagine e non rimanda
    niente, e due celle premute dopo restavano sulla pagina con il valore del Pi. **VALORI, b032**: il SEED di SAGGA
    Live su un pattern che non è dei motori: l'FM-1 lì non ha un valore da mostrare, e tace. Adesso una cella si
    confronta solo se l'FM-1 ha parlato dopo l'ultima pressione del Pi (il programma del Pi tiene i tempi; per le
    raccolte di prima il confronto li ricava da quello che la raccolta tiene).
  * Con le regole nuove le due raccolte danno **0 errori**. Resta, vista: in 7 riavvii su 32 l'FM-1 ha risposto dopo i
    12 secondi, e il Pi lo ha fatto ritrovare all'USB (come dalla 0.20.9); la corsa è durata 31 minuti invece di 26.

* **Il banco della 0.27 sull'FM-1 vero** (19 novembre 2026; i file portano la data del 26 ottobre, quella dell'orologio
  del Pi): il banco, 27 sessioni, e l'FM-1 completo, 32. Nessun blocco, nessuna nota appesa, nessun messaggio perso
  dall'FM-1, il clock giusto. Al primo confronto 6 cose diverse dal simulatore e un comando di una pagina mai arrivato;
  guardate una per una, **nessuna era un errore del firmware**:
  * s021 e b020: la sonda letta un tick di clock prima dal FM-1, proprio sul tick che cambia qualcosa (il pattern che
    una coda cambia sulla battuta; il THROW FILTER che scivola: -10 e -9). Alla sonda dopo, uguali.
  * b027: il dado della pagina Motori. L'FM-1 prende un messaggio dall'USB e lo lavora nel suo giro del ciclo, fino a
    8-9 ms dopo (il simulatore: 1 ms); con il messaggio spostato così, il simulatore tira lo stesso dado.
  * b024: la traccia 5 in 7:4 dentro un loop DJ di un 16esimo, uno step indietro per cinque sonde di fila: il passo di
    un poliritmo comincia fra due tick, e l'FM-1 lo fa al suo giro, pochi ms dopo. Poi di nuovo uguali.
  * b007: due note del simulatore 23 e 30 ms dopo l'ultimo messaggio che il Pi ha sentito (aveva chiuso le porte): il
    bordo della finestra.
  * b022: il tasto PROPOSAL della pagina Live manda 127 e 0 nello stesso istante; l'FM-1 ha sentito il 127, lo 0 si è
    perso per strada (8 coppie su 9 della sessione sono arrivate intere). L'FM-1 agisce alla pressione: non ha fatto
    niente di meno.
  Il confronto ora riconosce questi casi, e le prove del confronto controllano che resti un errore quello che
  non torna uguale. Sulle stesse due raccolte: **il banco 0 errori, 1 da guardare (il rilascio di PROPOSAL); l'FM-1
  completo 0 errori**. Restano da capire i riavvii lenti: 6 volte su 59 l'FM-1 non ha risposto entro 12 secondi dopo il
  riavvio fra due sessioni, e il Pi l'ha fatto ritrovare all'USB; alla fine il kernel del Pi ha scritto degli errori
  USB (`urb status -32`). È sempre tornato, e il firmware non si è mai piantato.

Il modo di lavorare è quello: l'esploratore trova una sequenza corta, la sequenza diventa un test, il test fallisce
sul firmware vecchio e passa su quello corretto.

## Sull'FM-1 vero

Il simulatore ha il codice dell'FM-1 ma non il suo compilatore (un errore come quello del flag DENSITY della 0.11 si
vedeva solo ottimizzando), né i suoi tempi (lo schermo che si disegna, l'USB). Per questo la 0.11 ha il **test dal PC**
(`firmware/src/sagga_test.c`): con il tuo sì (SEL sull'FM-1) il PC preme i tasti, gira le manopole e suona la tastiera
dell'FM-1 vero, e l'FM-1 gli manda tutto il suo stato, la stessa sonda del simulatore.

```sh
python3 tests/sagga_explore.py --hw-piano /mnt/c/Users/user/Downloads/sagga-esploratore    # il piano, i file per Windows
#   ... su Windows: run_hw_explore.ps1 (tools/hwtest/LEGGIMI.md): l'FM-1 fa le sessioni, il PC tiene tutto ...
python3 tests/sagga_explore.py --hw /mnt/c/Users/user/Downloads/sagga-esploratore/raccolta-<data>.json
```

Il piano sono le sessioni a caso dell'esploratore (una situazione, 60 gesti, una sonda dopo ognuno), con quello che una
mano fa sul pannello e (0.18) il MIDI che entra: i comandi del tablet e i pad e i bottoni del grid, che il PC manda come
eventi del test e l'FM-1 prende come se arrivassero dalla porta del remoto (il PC al posto del Pi; il keep-alive del
grid ogni 1,5 s). `--hw-tablet N` aggiunge N sessioni con il tablet e il grid; un piano con eventi MIDI vuole sull'FM-1
la versione con cui è fatto, la 0.20 o più recente (il programma di Windows lo controlla). Ogni sessione parte da un riavvio dell'FM-1 nel test: nessun progetto, nessuno slot letto
o scritto, come il simulatore appena acceso (0.41.1: il programma **controlla che sia ripartito davvero** - il contatore dei riavvii nella risposta dell'FM-1 deve essere salito - e se no rimanda il comando, fino a tre volte, e lo dice; la raccolta tiene quante volte, `rimandato` nel banco e `boot_rimandati` dal PC. Fino alla 0.41.0 non guardava). L'FM-1 dice dove ha preso ogni evento: il suo millisecondo e il suo tick di
clock. Il confronto rifà la sessione nel simulatore con ogni evento esattamente lì (fra gli stessi due tick), quindi le
due macchine devono essere uguali sonda per sonda, anche se il PC o l'FM-1 sono arrivati in ritardo. Il rapporto
(`build/explore/RAPPORTO-HW.md`) dice:

| regola | cosa |
| --- | --- |
| SIMULATORE | l'FM-1 diverso dal simulatore, dalla sonda dove comincia: il campo, i due valori, gli ultimi gesti |
| MORTO | il firmware piantato (vettore e PC del crash), un riavvio da solo, l'FM-1 che non risponde più |
| FASE, NOTE APPESE, COPIE (0.24) | le stesse regole, sui dati dell'FM-1 |
| PERSI | 0.23.1: un tick, una nota o un note-off che il simulatore manda e il computer non ha sentito dall'FM-1, **uno per uno, con il momento**. Le due liste sono messe una accanto all'altra, tipo per tipo e nota per nota; un messaggio arrivato in ritardo e quello che lo raggiunge si cancellano. Fino alla 0.23 le note si contavano dai note-on e i tick con due di margine: un note-off perso non si vedeva |
| PRESI | 0.46.4: quello che l'FM-1 **ha preso** di quello che gli è stato mandato. Tiene un SysEx alla volta, e uno che arriva mentre quello di prima aspetta il suo ciclo non lo prende: lo conta (`sx_missed`, nel DIAG). I conti di una sessione adesso lo tengono: se non è zero, **da guardare**, con quanti; una mossa che il regista ha lasciato perdere dopo averla mandata tre volte è un **errore** |
| PROVA | 0.46.4, visto: i momenti in cui il programma della prova si è fermato da solo più di 20 ms (`fermate` nella raccolta): l'ora dei messaggi di quei momenti non conta |
| CONTI | 0.23.1, con SAGGA SEQ 0.23.1 sull'FM-1: quello che l'FM-1 **dice di aver mandato** (lo conta lui, per porta e per tipo, e tiene i conti della sua coda USB) contro quello che il computer ha sentito e quello che ha ricevuto il suo driver USB. Dice dove un messaggio si è perso: dentro l'FM-1, per strada, o nel computer |
| NOTE, CLOCK | le note e i tick che escono dall'USB contro quelli del simulatore: nessuno perso per strada (0.18: non le luci del grid sul canale 16, ne' gli interruttori degli LFO che tornano al tablet, note 100-115 sul canale 13) |
| CICLO | il ciclo principale fermo più di 60 ms |
| RIAVVIO | 0.41.1, visto: una sessione partita **senza che l'FM-1 fosse ripartito** (la sua risposta prima della sessione dice lo stesso avvio di quella prima: lo stesso contatore dei riavvii, e i suoi millisecondi oltre l'ultimo evento di quella). Non si può confrontare con un simulatore appena acceso: il confronto la rifà da dove era finita la sessione prima (quella, con ogni evento dove l'FM-1 l'aveva preso; il comando che lo ferma; poi lei) e tiene solo la sua parte. Se anche così è diversa, per quella sessione SIMULATORE, NOTE, CLOCK e PERSI sono da guardare e non errori: quello che l'FM-1 ha sentito fra le due sessioni non è nella raccolta. Con i programmi della 0.41.1 non succede più: vedi sotto |
| TEMPO | visto, non un errore: una sonda presa sul tick in cui comincia uno step (gli step soli, di uno, e di nuovo uguali entro tre sonde; con loro il pattern che una coda cambia alla fine del loop), un messaggio che su una macchina è appena scaduto, o un gesto che l'FM-1 ha letto pochi ms dopo: il confronto prova a spostare gli eventi di quel gesto di 1-15 ms e se con uno spostamento il simulatore fa la stessa cosa lo tiene e va avanti (REC e TAKE scrivono le note al millisecondo). 0.23.1, due prove in più quando quelle non bastano: i messaggi che l'FM-1 ha **sentito dalle porte** prima di quella sonda (un pad del grid, un comando di una pagina) presi 1-3 ms prima o dopo; e **un solo evento di uno dei cinque gesti prima**, fino a 20 ms dopo, perché quello che un gesto mette in moto a volte si vede solo più tardi (il tasto di un loop tenuto a cavallo di un tick a 300 BPM, un THROW che finisce di scivolare una battuta dopo). Se una prova toglie una parte delle differenze senza farne di nuove, la tiene e cerca il resto da capo. Dal banco della 0.27: una sonda letta un tick di clock prima o dopo, **qualunque cosa mostri**, se alla sonda dopo è di nuovo uguale (il tick che cambia il pattern sulla battuta, un THROW che scivola); il passo di un **poliritmo** uno step avanti o indietro anche per più sonde di fila, se torna uguale mentre suona (l'FM-1 lo fa al suo giro del ciclo); i messaggi sentiti dalle porte spostati **fino a 9 ms** (l'FM-1 li lavora nel suo giro, fino a 8-9 ms dopo averli presi). 0.32.2, dalla 0.32.1 sull'FM-1 vero: **una sonda letta prima che l'FM-1 avesse finito il suo giro** - il lavoro di un millisecondo (un tick di clock, un passo di un THROW che scivola) l'FM-1 lo fa fino a 9 ms dopo, e una sonda può cadere lì in mezzo. Prima di ogni altra prova il confronto la fa rileggere al simulatore 1, 2, ... ms prima, fino al ritardo più lungo che l'FM-1 dice di sé in quella sonda (`lag`) più 4, mai più di 14: se così è uguale la tiene, e il rapporto dice quale sonda e di quanti ms. 0.32.3, dal banco della 0.32.2: **un messaggio delle porte preso un ms prima di un tick di clock e lavorato dopo** - il simulatore rimette ogni messaggio fra gli stessi due tick dove l'FM-1 l'ha preso, un ms prima se il tick è dovuto, e così non lo può mettere dopo quel tick: se spostarlo con il suo tick non basta, lo sposta senza (da 0 a 9 ms, o fino a 3 prima), e il rapporto dice `senza il loro tick` |

Le note e il clock si contano solo fin dove il PC ha ascoltato (chiude le porte quando riavvia l'FM-1 per la sessione dopo);
dal banco della 0.27: se le note non tornano, si contano di nuovo senza gli ultimi 40 ms, il bordo di quella finestra.
La prima volta sull'FM-1 vero (9 novembre 2026, 0.12): 20 sessioni, 0 errori; 19 di TEMPO, uno solo di un tasto letto 2 ms dopo.

`--hw-prova` fa tutto con il simulatore al posto dell'FM-1, con il costo dello schermo acceso (gli eventi arrivano in
ritardo come sul vero): deve dire che è tutto uguale, ed è nella suite dei test.

## Il banco: l'FM-1, il Pi e il grid insieme (0.20.3)

Dal PC il tablet e il grid sono finti: il PC manda i loro messaggi come eventi del test. Il **banco** gira sul Pi e
passa per le strade vere: le sei pagine SAGGA premute dentro RaspiMIDIHub con la sua API (il comando esce dalla pagina e
arriva all'FM-1 dalla matrice), il bridge del grid vero con due Launchpad finti, il pannello e le sonde con il test
dell'FM-1. Si lancia dalla pagina del Pi (**ESPLORATORE DEL BANCO**, `tools/hub/LEGGIMI.md`).

```sh
python3 tests/sagga_explore.py --banco-piano tools/hub/banco_piano.json    # il piano (make_release lo mette nello zip)
#   ... sul Pi: la pagina del hub, Avvia la prova ...
python3 tests/sagga_explore.py --banco raccolta-banco-<data>.json         # -> build/explore/RAPPORTO-BANCO.md
```

Il piano: una sessione da 40 gesti per ogni situazione con il tablet e il grid (REMOTE 13 + 14 e il grid attaccato,
poi ognuna delle situazioni dell'FM-1: 33 dalla 0.32.1, 32 nella 0.32, 31 nella 0.31, 30 nella 0.30, 28 nella 0.28, 27 nella 0.27, erano 26 nella 0.26, 25 nella 0.25, 21 nella 0.24 e 20 prima); un gesto su due è una cella di una pagina (ogni cella di ogni pagina almeno una
volta nel giro), gli altri il pannello e il grid. Dalla 0.20.3 l'FM-1, se il test glielo chiede, ascolta le sue porte e
dice ogni messaggio che ha sentito, dove (il millisecondo, il tick del clock, la porta): il confronto rifà la sessione
con quei messaggi negli stessi punti, come gli eventi del test. In più del rapporto dal PC:

| regola | cosa |
| --- | --- |
| MATRICE | le celle che servono (ogni pagina verso la porta 2, la porta 2 verso le pagine) e quelle che non devono esserci |
| PAGINE | un comando che il Pi ha dato a una pagina e che l'FM-1 non ha mai sentito (la cella nella matrice?); una pagina che non risponde all'API; una cella con il CC cambiato da te (visto). Dal banco della 0.27: il rilascio di un tasto (lo 0 dopo il 127) perso per strada, con la pressione arrivata, è da guardare e non un errore: l'FM-1 agisce alla pressione |
| GRID | un messaggio del bridge che l'FM-1 non ha mai sentito |
| PONTE | un pad o un bottone che il bridge ha tradotto male |
| LUCI | le luci del bridge diverse da quelle che l'FM-1 aveva mandato; da guardare: le luci ferme dell'FM-1 diverse da quelle del simulatore |
| VALORI | un valore che l'FM-1 rimanda e che la cella della pagina non segue. Dalla 0.32.1 si confronta solo se l'FM-1 ha parlato per ultimo: una cella che il Pi ha premuto DOPO l'ultima parola dell'FM-1 su di lei è vista, non un errore (il REMOTE spento da un gesto: l'FM-1 non ascolta più le pagine e non rimanda niente; una cella che lì non ha un valore, come il SEED di un pattern che non è dei motori) |
| SENTITI | l'FM-1 che non ascolta (firmware vecchio), pezzi di quello che ha sentito persi per strada, messaggi da un altro dispositivo |
| CELLE | 0.20.9: le celle dell'FM-1 che RaspiMIDIHub ha perso in un riavvio (il suo salvataggio automatico mentre l'FM-1 non c'era) e che il Pi ha rimesso (visto), o che non sono tornate (errore: allora VALORI è da guardare) |

Dalla 0.20.9, a ogni riavvio dell'FM-1, il programma del Pi: controlla che le celle dell'FM-1 siano tornate e rimette
quelle che RaspiMIDIHub ha perso; se l'FM-1 non risponde per 12 secondi lo fa ritrovare all'USB (un reset della sua
porta, come staccato e riattaccato) e aspetta altri 30 secondi; scrive nel log le righe del kernel sull'USB e i contatori
dell'FM-1 (il test risponde alla DIAG: i HELLO che ha sentito dal suo avvio, le risposte non partite, quando il Pi l'ha
configurato, quanto è rimasto fermo il suo giro principale), per capire da che parte stava un FM-1 che non rispondeva; e se l'FM-1 non torna, mette il progetto che aveva in memoria nella libreria del Pi
(`prima-del-banco-<data>.sgq`). Nel confronto una sonda letta un tick di clock prima o dopo, sul confine di uno step, è
TEMPO anche quando quelle dopo cadono sul confine come lei (le sonde vengono ogni 700 ms, sei step).

Dalla stessa pagina c'è anche **l'FM-1 completo**: il piano dell'esploratore dal PC (`--hw-piano`: ogni situazione una volta, 33
sessioni dalla 0.32, più 4 con il tablet e il grid; make_release lo mette nello zip come `hub/fm1_piano.json`) fatto girare dal Pi con lo stesso
programma, senza Windows. La raccolta si confronta con `--banco` come quella del banco.

`--banco-prova` fa tutto con il simulatore al posto dell'FM-1 (il bridge vero, i ritardi del Pi a caso) e deve dire
che è tutto uguale; poi perde i comandi delle pagine, e un pezzo di quello che l'FM-1 ha sentito, e deve trovarli. È
nella suite dei test, con `tests/sagga_banco_tests.py` (il programma del Pi contro un FM-1 e un RaspiMIDIHub finti).

## Le righe del foglio: le prove a mano fatte dalla macchina (0.46.2)

L'esploratore preme tasti a caso e chiede una cosa sola: l'FM-1 fa come il simulatore? Il foglio delle prove a mano ne
chiede un'altra: questo gesto fa quello che la riga dice? Fino alla 0.46.1 lo chiedeva una persona, riga per riga. Dalla
0.46.2 una riga può essere una **sessione scritta**: i suoi gesti come eventi della prova, e quello che dopo si deve
vedere come **dati nel piano**.

```sh
python3 tests/sagga_foglio.py [nome ...] [--senza 0.37/5] [--vedi]   # le righe dell'FM-1 completo, con il simulatore al posto dell'FM-1
python3 tests/sagga_foglio_tests.py                                  # tutte: a posto, e non a posto senza il loro gesto (nella suite)
python3 tests/sagga_explore.py --hw-piano fm1_piano.json --hw-tablet 4 --foglio      # i piani con le sessioni scritte in testa
python3 tests/sagga_explore.py --banco-piano banco_piano.json --foglio               # (make_release li fa cosi')
```

Una sessione scritta è una funzione di `tests/sagga_foglio.py`:

```python
@prova("g45f", "0.45: mentre una voce riposa fai DROP: alla frase dopo rientrano tutti", dove="banco")
def p_g45f(pr):
    at, suona = _lead_riposa(pr)                     # il giardino, il lead dato al giardino, PLAY
    tm = E._mosse(pr.s, at(21, 0))
    if pr.fa("0.45/6"):                              # il gesto della riga (senza: deve risultare NON a posto)
        pr.s.tap_key(tm, S.bk(MOSSA["DROP"]))
    pr.sonda(tm + 250, "drop")                       # una sonda con un nome
    ...
    pr.riga("0.45/6", "Mentre una voce riposa fai DROP ...", [
        ["msg", {"sonda": "drop", "ha": "QUEUED: DROP", "dico": "il DROP e' in coda"}],
        ["note", {"traccia": D_LEAD, "win": F4("via", 6), "op": ">", "n": 0, "dico": "adesso suona"}]],
        orecchio="il fill del DROP")
```

`dove="fm1"` (il piano dell'FM-1 completo: tutto passa dal test dell'FM-1, il grid e il tablet come eventi) oppure
`dove="banco"` (serve il Pi: il regista del bridge con il pilota e il giardino, i pattern del Pi). Una sessione
comincia dal progetto che un Progetto nuovo dà (`"progetto": "set"`): il piano ne porta l'immagine e il Pi la importa
prima del GO, perché l'avvio di prova dell'FM-1 parte dal progetto vuoto della 0.32 e non ha gli slot.

**Chi guarda** è `tools/hwtest/sagga_righe.py` (solo la libreria standard: gira sul Pi accanto alla prova, e di nuovo
nel confronto). Guarda quello che l'FM-1 ha detto e mandato:

| controllo | cosa vede |
| --- | --- |
| `msg`, `campo`, `cambia` | la scritta sullo schermo e ogni valore di una sonda (anche una parte, o i bit di una maschera), a una sonda o fra due |
| `note`, `per_battuta`, `stesso`, `passi`, `suonano`, `vel`, `piu`, `altezze`, `prima_nota`, `anticipo` | la musica messa sul clock dell'FM-1 (FA, un F8 a tick): quante note, in quali battute, chi suona e chi tace, uguale o diversa da un'altra frase |
| `cc`, `manda` | i CC e i messaggi sulla porta del tablet (con una porta USB sola: `non fatta`) |
| `luci` | le luci del grid come l'FM-1 le manda: un pad, un tasto, quanti pad di una riga con certi colori |
| `tempo` | il clock non inciampa: i tick tutti alla stessa distanza. Dalla 0.46.4 non conta i tick tenuti da una sonda della prova né i momenti in cui la prova stessa si è fermata, e guarda quello che l'FM-1 dice di sé: il suo giro più lungo (sotto i 25 ms) e l'attesa della sua USB (sotto i 20) |
| `conto` | 0.46.4: un numero dei conti della sessione (`conti`: `usb.sx_missed`, i messaggi che l'FM-1 non ha preso) o del regista (`regia`: `persi`, le mosse lasciate perdere; `di_nuovo`, quelle rimandate). Con una raccolta di prima: `non fatta` |
| `regia`, `detto` | quello che la pagina del Pi mostrerebbe del pilota e del giardino a una sonda; una riga che hanno detto |
| `altalena` | 0.45.1: nessuna voce appassita torna su com'era |
| `uno_di`, `versione` | un controllo su una sonda fra tante (almeno una, o tutte); la versione che l'FM-1 dice |

Una riga è **a posto** se lo è ogni suo controllo; **non fatta** se la sessione si è fermata prima o manca una cosa
che serve. Un controllo dice sempre cosa ha visto: è quello che finisce nel log e nel rapporto.

**Il banco con il regista.** Una sessione con `"regia"` nel piano fa partire, dentro `tools/hub/sagga_banco.py`, quello
che il `main()` del bridge fa partire: il `Regista`, il pilota (`PilotSeat`, `PilotGuard`), il giardino (`GardenSeat`
con il suo processo) e la libreria dei pattern (`PatternLib`). I loro file stanno in una cartella fatta per il giro.
Le righe `regia ...` della sessione sono quello che una persona fa sulla pagina: `regia pilota acceso`, `regia
riavvia`, `regia chiedi {"cmd": "clima", "acqua": 0}`. Il confronto con il simulatore queste sessioni non le rifà (i
SysEx del Pi l'FM-1 non dice dove li ha presi): dice `REGIA: visto` e guarda le righe.

**I dadi.** `"dadi"` nel piano è il numero da cui partono i dadi del giardino (`sagga_giardino.py --seed`), `"atteso"`
l'impronta del giardino che ne esce (`sagga_righe.impronta`: quello che il giardino ha detto, riga dopo riga). Con un
giardino diverso le righe della sessione portano un avviso. Se cambi la mente del giardino le impronte cambiano:
`python3 tests/sagga_foglio_tests.py impronte` le ristampa.

**Il simulatore suonato dal vivo.** Per provare il programma del Pi senza l'FM-1, `tests/host.c` ha un modo in cui non
legge un copione: aspetta un comando alla volta (`HOST_LIVE`), e `tests/sagga_vivo.py` gli mette davanti il
`run_session` vero del Pi con un orologio finto. I test delle righe del banco girano così, cinque volte più veloci
del vero.

**Un messaggio alla volta (0.46.4).** L'FM-1 vero tiene un SysEx alla volta per il suo ciclo; il simulatore li prendeva
tutti appena arrivavano, e il difetto dei messaggi mandati insieme non si vedeva. Adesso `tests/host.c` ha lo stesso
posto solo (`HOST_SXSLOT=1`, o la parola `sxslot` in un copione): un messaggio che arriva mentre un altro aspetta il
giro dopo non viene preso, viene contato (il `sx_missed` del DIAG) e scritto (`SYSEX in MISSED`). Il simulatore
suonato dal vivo lo tiene sempre acceso. E **una sonda costa un giro**: sull'FM-1 vero scrivere una sonda tiene il
ciclo 10-12 ms, e in quel tempo il posto non viene guardato; nel simulatore non costava niente. Con `HOST_PROBE_MS=11`
(il simulatore dal vivo lo mette da sé) per 11 ms dopo una sonda il messaggio che arriva aspetta, e un secondo si perde,
come là. Ogni riga del banco ha un "senza": per le due righe della 0.46.4 è il regista che manda i messaggi insieme,
come fino alla 0.46.3 (`"insieme"` nella regia del piano), e lì il simulatore li perde.

## Cosa non vede
* Il suono e lo schermo: guarda lo stato e il MIDI, non come è disegnata una pagina.
* Le cose che succedono più in là di due battute (una mossa di VIAGGIO in coda per la fine della frase).
* Se una cosa è bella: dice cosa cambia e cosa rompe una regola. Se un effetto è giusto lo decidi tu, guardando la
  mappa degli effetti.
