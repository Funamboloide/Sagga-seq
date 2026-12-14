# SAGGA SEQ 0.40.0

L'FM-1 e il Pi. Fa due cose che mi hai chiesto: **toglie PROG** e **finisce la revisione** cominciata con la 0.39. Nella
0.39 avevo riletto metà del firmware; adesso ho letto anche l'altra metà, la parte del Pi e il pacchetto per Zynthian.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.40.0.zip` | prima questo: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.40.0.fwsc` | poi questo: FIRMWARE, Installa |
| lo Zynthian (se lo usi) | `sagga-zynthian-0.40.0.zip` | come dice `SAGGA-ZYNTHIAN.md` |

Lo schermo dice `SAGGA SEQ 0.40.0` per tre secondi dopo l'accensione.

**Non l'ho provata sull'FM-1 vero**, solo nel simulatore. Il live è il 29: decidi tu se metterla prima. La 0.39.0 e la
0.38.0 restano pronte, e i progetti si aprono in tutte e tre ([in fondo](#se-qualcosa-non-va) come tornare indietro).

## In breve

| cosa | prima | adesso |
| --- | --- | --- |
| **SEQ + bianco 11** (PROG) | metteva l'accordo di tonica sulla traccia e accendeva l'armonia | non fa niente. Lo schermo dice `PROG IS GONE: BEAT A CHORD`, il tasto resta spento |
| **la lista di BEAT** (SEQ + SELECT) | le parti del genere, PROG, KIT, KIT+BASS, IN KEY, BAND | le parti del genere, KIT, KIT+BASS, IN KEY, BAND |
| **THEORY** con due generi nella stessa traccia | piegava il pattern che suonava con le regole dell'**ultimo genere caricato** in quella traccia, anche se era in un altro pattern | lo piega con le regole del genere **di quel pattern** |
| **gli accordi di un altro genere caricati in un pattern che non suona** (SEL + PRESETS) | la progressione cambiava subito, sotto il pattern vecchio | cambia quando il pattern nuovo **entra** |
| **la riga di GLO 5** | tagliata per i nomi lunghi | intera: `GLO 5/5 THEORY: DRUMS+MELODIC` |
| **17 tiri di dado di fila, poi OCT-** | tornava al primo tiro, ma con il "seme" di un altro pattern | torna al primo tiro, giusto |

## PROG non c'è più

Avevi ragione: non serve. Quello che faceva lo fai così.

1. **ARP 3, K1 su ON**: accendi l'armonia. Basta una volta per progetto.
2. Vai sulla traccia degli accordi (la 9 o la 10 nel set).
3. **SEQ + bianco 10** (BEAT). La parte è già quella della traccia: CHORD, STAB, PIANO o PAD.

Gli accordi seguono la progressione (ARP 3 K2), come con PROG. Nel simulatore: TECHNO, progressione 4, lo STAB suona
Do minore, Si bemolle, La bemolle, Si bemolle, e il basso lo segue.

Due differenze, per onestà:

* PROG scriveva sempre l'accordo di **tonica** "nudo", tre o quattro note. BEAT carica gli accordi **come li suona il
  genere**. Seguono l'armonia lo stesso.
* PROG accendeva l'armonia da solo. Adesso la accendi tu (punto 1).

**I tasti non si spostano.** COPY resta sul bianco 12, PASTE sul 13 e così via. Il bianco 11 è vuoto e spento. Sul grid
è lo stesso: il pad 11 della riga degli strumenti (vista TRACK) è spento.

**I progetti che usavano PROG si aprono come sono.** Gli step scritti da PROG sono step come gli altri e suonano uguale.
Dove il progetto diceva "PROG" (la parte scelta per BEAT, lo strumento che EVERY ripeteva, la sorgente da cui COOK e
GENRE LIVE ricaricano), adesso dice "la parte di accordi del genere", quella da cui PROG prendeva il ritmo. Quindi COOK
e GENRE LIVE su quelle tracce funzionano ancora: caricano la variante dopo, o il genere nuovo, di quella parte.

**Lo spazio.** Nella 0.39 ti avevo scritto che PROG pesa circa 1 KB e che lo spazio non è il limite. Resta vero: il
conto preciso è [in fondo](#i-numeri).

## Ogni pattern ricorda il suo genere

Questo è un difetto che avevo lasciato io nella 0.39, e l'ho trovato rileggendo.

Nella 0.39 THEORY piegava ogni traccia con le regole del genere da cui l'avevi caricata. Ma la traccia ricordava **un
solo** genere: l'ultimo caricato. Dalla 0.36 puoi caricare in un pattern che non suona (SEL + PRESETS). Quindi:

* il charleston TECHNO suona in P1, con DENSITY un po' su;
* SEL + PRESETS su P5 e ci carichi il charleston DUB, in silenzio;
* da quel momento P1 veniva piegato con le regole del DUB. **Cambiavano i colpi di quello che stavi sentendo**, senza
  che avessi toccato P1.

È la stessa famiglia dell'errore che mi avevi segnalato tu (girare i generi cambiava i pattern). Nel simulatore la 0.39
lo fa davvero: dopo il caricamento spariscono quattro colpi e ne compaiono due.

Adesso **ogni pattern ricorda il genere da cui è stato caricato**, e THEORY guarda il pattern che suona. Nel
simulatore, stessa scena: P1 suona gli stessi colpi prima e dopo; quando lanci P5, P5 segue le regole del DUB.

* Lo ricordano anche UNDO, il "torna indietro" dei dadi, la copia di un pattern sul grid e COPY / PASTE.
* **Si salva nel progetto.** È un pezzo nuovo del file, che le versioni vecchie saltano.
* Un pattern che non hai mai caricato (scritto a mano) segue il genere dell'ultimo caricamento della traccia, come
  nella 0.39.

## L'armonia aspetta quello che si sente

Nelle note della 0.39 ti avevo scritto: "il genere dell'armonia cambia quando carichi, non quando lanci". Era scomodo
proprio nel finale del tuo foglio. Adesso è così:

* carichi gli accordi di un altro genere in un pattern che **non sta suonando**: l'armonia resta quella di prima;
* quando quel pattern **entra** (HOME + tasto nero, una scena, la song), l'armonia prende il suo genere;
* se prima di lanciarlo fai UNDO, non succede niente.

Chi guida l'armonia è come nella 0.39: le tracce di accordi (9 e 10), più quelle che scegli con ARP 3, SEL + K4. Il
basso caricato in silenzio e poi lanciato non la cambia.

**Una cosa che resta com'era.** Caricare in silenzio un pattern di un altro genere cambia **subito** lo swing e il
GROOVE della traccia, perché sono della traccia e non del pattern. È così dalla 0.36 ed è scritto nel manuale. Se ti
dà fastidio dimmelo: si può far arrivare anche quelli quando il pattern entra, ma è una modifica più grande e non
volevo farla a due settimane dal live.

## Cosa ho trovato rivedendo

Ho letto il resto delle modifiche fatte dalla 0.34.2 alla 0.38: la seconda metà del firmware (il pattern che scrivi
mentre un altro suona, il grid, lo schermo, i pattern dal Pi), tutta la parte del Pi (il bridge dei Launchpad, la
libreria dei pattern, l'editor, la pagina del firmware, il convertitore) e il pacchetto per Zynthian.

* **Il difetto dei generi per pattern** (sopra): corretto.
* **L'armonia che cambiava al caricamento in silenzio** (sopra): corretto.
* **La riga di GLO 5** era più lunga dello schermo (29 colonne): l'avevo fatta io nella 0.39. Corretta.
* Cercando altre righe così ne ho trovate **sei, vecchie** (dalla 0.14), tagliate a metà parola: per esempio in ARP 4
  lo schermo diceva `ARP 4/6 HARMONY 2  FOLLOW, TH`. Le ho accorciate perché stiano intere: HOME 2, HOME 3, SEL
  tenuto, ARP 4, SAVE 2 e SAVE 3. Cambia solo il testo, non quello che fanno le pagine.
* **I dadi oltre i sedici tiri.** I dadi ricordano sedici tiri. Al diciassettesimo il primo tiro diventa il punto a cui
  torna OCT-. Ma dal 0.23 il firmware teneva gli step del primo tiro insieme al "seme" del pattern di **prima** dei
  dadi. Con i motori di THEORY accesi, al primo cambio di energia quel pattern veniva rifatto dal seme sbagliato.
  Serve tirare 17 volte senza mai tenere né tornare indietro: raro, ma era un errore. Corretto.
* **Il nome di un accordo con una forma che non esiste.** Se in un progetto arrivava una forma di accordo fuori dalla
  tabella (un file rovinato, per esempio), il firmware leggeva oltre la fine della tabella per decidere se scriverlo
  minuscolo. Non rompeva niente, ma leggeva memoria a caso. L'ha trovato un controllo che ho aggiunto ai test (li ho
  fatti girare con il "controllore della memoria" del compilatore). Corretto, e il controllo resta nella suite.
* Il resto è fatto con cura e **non ci ho trovato errori**: il bridge, l'editor, la libreria del Pi, il pacchetto per
  Zynthian, i pattern scritti a mano dei due generi nuovi (il one drop e lo skank del DUB, le cascara, le progressioni
  dell'HYPERPOP hanno senso musicale). Il pacchetto per Zynthian però **non è mai stato provato su uno Zynthian vero**:
  i suoi test passano sul computer, niente di più.

## Come provarla, in cinque minuti

1. Nuovo progetto, **BAND** di TECHNO (SEQ + nero 7 tenuto), PLAY.
2. **SEQ + bianco 11**: lo schermo dice `PROG IS GONE: BEAT A CHORD` e non cambia niente.
3. **GLO + OCT+** fino alla pagina 5, K1 su di sei scatti (DENSITY +12). Gira **ALG**: la riga in basso dice su quali
   tracce, intera.
4. Traccia 3 (il charleston). **SEL + PRESETS** quattro scatti: `T3 WRITES P5, P1 PLAYS`. SEQ + PRESETS fino a DUB,
   **SEQ + bianco 10**. Il charleston che senti deve tenere gli stessi colpi. Cambia solo un po' l'accento: è il GROOVE
   della traccia, quello di cui parlavo sopra.
5. **HOME + nero 5**: alla fine del giro entra il charleston DUB.
6. Traccia 9 (gli accordi), stessa cosa: SEL + PRESETS su P5, DUB, BEAT. In **ARP 3** il genere dell'armonia è ancora
   TECHNO. HOME + nero 5: quando P5 entra diventa DUB.

Se uno di questi punti non va, dimmi quale.

## Se qualcosa non va

Rimetti `sagga-0.39.0.fwsc` nell'FM-1 e, se vuoi, `sagga-hub-0.39.0.zip` nel Pi.

* Un progetto salvato con la 0.40 **si apre nella 0.39** (e nelle versioni prima) com'è. Si perde solo il genere dei
  singoli pattern: ogni traccia torna ad avere un genere solo. L'ho provato con il codice della 0.39 così com'è uscita:
  60 progetti a caso, tutti aperti, e tornati indietro identici tranne quei generi.
* Un progetto della 0.39 si apre nella 0.40 com'è.
* **Il Pi va aggiornato insieme.** Con il Pi alla 0.39 l'FM-1 0.40 funziona, ma un progetto che passa dall'editor del Pi
  perde il genere dei singoli pattern.

## I test

* Quattro scene nuove nel simulatore: PROG che non c'è più (il tasto, il pad, la lista di BEAT di quattro generi, un
  progetto vecchio pieno di PROG che si apre), il genere per pattern (con il salvataggio e con un file senza il pezzo
  nuovo), l'armonia che aspetta, la riga di GLO 5. Più i diciassette tiri di dado.
* Il cuore del firmware gira anche con il controllore della memoria. THEORY ci è passato tutto: nessun errore.
* Il file dei progetti: il pezzo nuovo c'è solo quando serve, un progetto senza generi è identico byte per byte a
  quello della 0.39, e un file tagliato in qualunque punto non fa leggere oltre la fine.
* L'esploratore (41.168 gesti, uno per uno): nessun errore. Tutta la suite passa.

## I numeri

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.39.0 | 0.40.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 513.468 byte | **512.032 byte** | 581.564 |
| la RAM fissa | 88.704 byte | 88.944 byte | 98.304 |
| la memoria dei progetti (pool) | 341.988 byte | 342.084 byte | 344.064 |

* Il firmware è **più piccolo di 1.436 byte**: è PROG che se ne va, meno il codice nuovo (il genere per pattern,
  l'armonia che aspetta). Restano liberi circa 69,5 KB. Come ti avevo scritto, lo spazio non era il problema: con
  1,4 KB ci stanno una settantina di pattern, e ne avevi già liberi per più di tremila.
* La RAM fissa cresce di 240 byte (i generi che aspettano di entrare, e quelli tenuti da UNDO e dai dadi) e la memoria
  dei progetti di 96 byte (un genere per pattern: 12 tracce per 8).
* Il pacchetto è `sagga-0.40.0.fwsc`, 610.272 byte, identità `FM-1_990`.
