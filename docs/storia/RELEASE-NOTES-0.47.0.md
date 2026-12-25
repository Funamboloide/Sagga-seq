# SAGGA SEQ 0.47.0

L'FM-1 e il Pi. **Le cose si chiamano con i nomi che usano tutti.** Fanno quello che facevano: cambia il nome. In più
non c'è più niente del break tagliato a fette, e due piccoli errori sono corretti.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.47.0.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.47.0.fwsc` | dalla pagina del Pi: FIRMWARE |

Prima il Pi, poi l'FM-1. I progetti non cambiano. Vanno messi tutti e due: con uno solo vedresti i nomi nuovi da una
parte e quelli vecchi dall'altra (funziona lo stesso).

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
i programmi veri del Pi che si parlano.

## I nomi

**Sullo schermo dell'FM-1 e sul grid**

| prima | adesso | dove |
| --- | --- | --- |
| MOSSE | **MOVES** | la terza pagina di PERF (`PERF 3/5 MOVES`), la vista del grid |
| REGIA | **AUTO** | la vista del grid con il pilota e il giardino |
| PALCO, SEMPLICE | **STAGE**, **SIMPLE** | i profili (SAVE + K4) |
| INDIETRO | **BACK** | la mossa che riporta la frase di prima. Lo schermo lo diceva già |
| SALVA VIAGGIO | **SAVE THE SET** | SAVE + bianco 16 |
| la scia, TRAIL | **la cronologia, HISTORY** | le frasi suonate, quelle che BACK può riportare |
| SOWN | **WRITTEN** | `GARDEN: T3 P2 WRITTEN`: il giardino ha scritto il suo pattern nel P2 |

**Le sezioni del pilota**

| prima | adesso | cosa suona |
| --- | --- | --- |
| ESSENZIALE | **GROOVE** | batteria e basso |
| PIENO | **DROP** | tutto |
| RESPIRO | **BREAK** | solo le tracce melodiche |
| TENSIONE | **BUILD** | batteria e melodiche senza il basso, con il RISER |
| FINE | **OUTRO** | solo le melodiche, poi il brano si ferma |

**Il giardino**

| prima | adesso | |
| --- | --- | --- |
| Acqua | **Durata** | per quante frasi suona un pattern del giardino |
| Vento | **Mutazione** | quanto il pattern nuovo cambia |
| Incrocio | Incrocio | quanto spesso nasce da due pattern |
| Innesto | **Altre tracce** | quanto usa i semi di altre tracce con lo stesso ruolo |
| Riposo | **Pausa** | le frasi di silenzio fra un pattern e il successivo |
| Respiro | **Fade** | quanto piano entra, quanto sfuma prima di uscire |
| Memoria | Memoria | quante delle ultime frasi restano intere |
| AUTOSEMINA, VENTO, GELA, FINE | **AUTO, MUTATE, FREEZE, OUTRO** | i pad 13-16 della seconda riga |
| cresce, appassisce, riposa | **fade in, fade out, in pausa** | quello che la pagina dice di ogni traccia |

I valori dei cursori restano quelli che avevi, e il file `giardino.json` è lo stesso.

**Sul tablet** la pagina SAGGA Motori si chiama **SAGGA Engines**. L'aggiornamento cambia il nome alla pagina che hai
già, con le sue celle; se il nome gliel'hai dato tu, resta il tuo.

Restano com'erano «pilota», «giardino», «humus» e «semi».

## Il break a fette non c'è più

* **La pagina del Pi**: via il riquadro BREAK IN SLICE.
* **Il tablet**: via la pagina SAGGA Break. L'aggiornamento la toglie da RaspiMIDIHub insieme alle sue celle.
* **L'FM-1**: le pagine di SEQ si contano come si vedono, da `SEQ 1/7` a `SEQ 7/7`. Prima diceva `/8` e dalla 6 saltava
  alla 8: la 7 era quella delle vecchie tracce BREAK. THEORY adesso è SEQ 7.
* **L'editor**: la scheda Tape c'è solo se il progetto ha una traccia TAPE.
* **La legenda del grid** non parla più di fette.

Le parole BREAK che restano sono due, e sono quelle di tutti: la **mossa** BREAK (una battuta con la sola
traccia scelta; con SEL, due battute di silenzio) e la **sezione** BREAK del pilota (solo le tracce melodiche).

Dentro il firmware il motore delle vecchie tracce BREAK e TAPE c'è ancora: un progetto fatto prima della 0.37 che ne ha
una la suona come prima. Dal pannello non se ne fanno più dalla 0.37.

## Le correzioni

* **Nuovo**, sulla pagina del Pi, fa un progetto **come lo fa l'FM-1**: dodici tracce da 32 step, ognuna con il suo
  strumento e il suo canale. Prima faceva un progetto bianco: 16 step, la traccia N sul canale N, nessuno strumento.
* La seconda pagina di PERF dice **`PERF 2/5`**. Diceva `GLO 2/5` anche in PERF, a differenza delle altre.
* Sulla pagina del Pi, PROGRESSIONI SUL PI spiegava i tasti di una versione vecchia. Quelli giusti: **ARP 3 K2** arriva
  alle progressioni del Pi, **ARP + SAVE** ne aggiunge una.

## Cosa ho provato

Tutto sul computer, nel simulatore.

* **La suite intera**, un'ora: lo schermo e il suono dell'FM-1 (2.232 controlli), l'esploratore (43.946 gesti in 15
  situazioni), il grid (535), il pilota (100), il giardino (353), la pagina del Pi (323), l'editor (298), le pagine del
  tablet (199) e quelle dello Zynthian (54), il custode delle celle (52), le righe del foglio delle prove (262).
  Nessun errore.
* Due prove del banco contavano ancora la pagina Break. Erano sbagliate le prove, non i programmi: le ho corrette e
  rifatte, e sono a posto (141 controlli, più i 13 sul tempo e sui messaggi persi).
* **Il giardino suona come prima.** Nelle 14 sessioni scritte del pilota e del giardino, con le parole vecchie rimesse
  al loro posto, tutto quello che dicono e suonano è uguale alla 0.46.4.
* **Nuovo** fa lo stesso progetto dell'FM-1, byte per byte. Cambia solo il numero che ogni progetto ha di suo.

## Dopo l'aggiornamento

* Le prove del banco vogliono l'FM-1 alla 0.47.0.
* Se il pilota sta guidando un brano mentre aggiorni il Pi, lo riprende: riconosce anche i nomi di prima.
* Se RaspiMIDIHub non risponde durante l'aggiornamento, la pagina Break sparisce al suo riavvio, e alla pagina Motori
  il nome lo cambi tu dalla sua interfaccia. Il registro dell'installazione lo dice.

## Per tornare indietro

`sagga-hub-0.46.4.zip` sul Pi e `sagga-0.46.3.fwsc` sull'FM-1. I progetti si aprono in tutte e due le direzioni. La
pagina SAGGA Break non torna da sola: la riaggiungi in RaspiMIDIHub.

## Il firmware

Sono i numeri della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.46.3 | 0.47.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 526.868 byte | **526.884 byte** | 581.564 |
| la RAM fissa | 92.496 byte | **92.496 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.884 byte | **342.884 byte** | 344.064 |

Il pacchetto è `sagga-0.47.0.fwsc`, 610.272 byte, identità `FM-1_997`. L'ho aperto: dentro ci sono la scritta
`SAGGA SEQ 0.47.0` e i nomi nuovi, e quelli vecchi non ci sono più. Il controllo dell'installatore non trova danni.

## Per chi guarda il codice

* `firmware/src`: solo testi dello schermo, commenti e il conto delle pagine di SEQ (`sagga_ui.c`). Il resto del codice
  dell'FM-1 è quello della 0.46.3.
* `tools/sagga_pilota.py`: i nomi delle sezioni; `OLD_NAMES` legge uno stato salvato dalla 0.46.
* `tools/sgqmid/sagga_sgqjson.c`: `set`, il progetto che fa l'FM-1 (`project_set`). `new` resta il progetto bianco: serve
  a DA ABLETON.
* `tools/hub/install_hub.sh`: toglie le pagine `sagga_break` da RaspiMIDIHub con la sua API e rinomina quelle che si
  chiamano ancora «SAGGA Motori N». La cartella resta `sagga_motori`: è l'identità della pagina in RaspiMIDIHub.
* `tools/hub/sagga_celle.py`: `RETIRED`, le pagine che il custode delle celle dimentica.
* I messaggi SysEx fra il Pi e l'FM-1 non cambiano, nemmeno nei nomi (REGIA LED, MOSSA, STATO).
