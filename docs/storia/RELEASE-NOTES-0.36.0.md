# SAGGA SEQ 0.36.0

L'FM-1 e il Pi: **scrivere un pattern mentre la traccia ne suona un altro** (il punto 23 della tua lista) e **preparare
la sezione dopo sul tablet mentre l'FM-1 suona, e farla entrare a tempo** (il punto 6).

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.36.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.36.0.fwsc` | poi, dalla pagina del Pi: FIRMWARE (l'FM-1 fermo). Lo schermo dice `SAGGA SEQ 0.36.0` |

Aggiorna tutti e due: l'editor della 0.36 manda all'FM-1 messaggi che solo l'FM-1 0.36 capisce.

## Perché

Mi avevi scritto: *Cambio pattern silenzioso: devo poter scrivere un pattern nuovo live, in play, senza far cambiare
pattern alla traccia.* E: *Mentre l'FM-1 suona, preparare la prossima sezione con il tablet e poi caricarla in modo
che entri a tempo, possibile?*

Fino alla 0.35 una traccia si scriveva solo nel pattern che suonava: per scrivere il P5 dovevi farlo suonare. E
l'editor del Pi mandava all'FM-1 solo un progetto intero, a FM-1 fermo.

## Sull'FM-1: il pattern che scrivi

**SEL + PRESETS** sceglie il pattern che la traccia **scrive**. La traccia continua a suonare il suo. Sullo schermo
leggi `T1 WRITES P5, P1 PLAYS`.

Finché scrivi un pattern che non suona:

* la prima riga dello schermo dice `P1 W5` (suona il P1, scrivi il P5), in arancione;
* il tasto **SEL** resta acceso;
* con HOME tenuto i tasti neri fanno vedere il pattern che suona acceso, quello in coda lampeggiante, quello che scrivi
  acceso piano;
* i tasti bianchi fanno vedere i passi del pattern che scrivi.

Va nel pattern che scrivi tutto quello che scrive un pattern:

* i tasti dei passi, le manopole del passo (K1-K4, EDIT, SEL + EDIT), EDIT + i tasti neri (LOCK, COPIA, INCOLLA,
  SVUOTA, PLAIN, TIE, SLIDE, la forza, prima e dopo, gli extra), le lane di ENV e i loro attrezzi, i tasti del PICK;
* **REC**: le note che suoni (le senti come sempre, mentre le suoni), le manopole e i CC registrati sulle lane, e TAKE
  (REC tenuto). Vanno nel pattern che scrivi, nel punto del loop dove è la traccia;
* gli attrezzi di SEQ (CLEAR, REVERSE, SHIFT, RANDOM, COOK, INVERT, HUMANIZE, COPY e PASTE), BEAT, PROG, KIT e BAND
  (ogni traccia nel pattern che scrive), i dadi, SEQ + SAVE (il loop al Pi);
* sul grid: le viste dei passi (STEP, DRUM, CC, TRACK 2 e 3).

Resta su quello che suona tutto quello che lavora sul suono dal vivo: GENRE LIVE, le quattro manopole di THEORY,
l'energia e le MOSSE, EVOLVE, le ripetizioni di EVERY, WRITE LIVE (scrive quello che senti, nel pattern che suona). Una
scena che salvi tiene i pattern che suonano. Il viaggio non prende mai il pattern che scrivi per una proposta o un
LOOP.

**Per farlo partire** fai come sempre: HOME + il suo tasto nero, oppure PRESETS. Parte alla QUANTISE. Da quel momento
la traccia scrive di nuovo quello che suona. Succede lo stesso se a portarlo è una scena o la song.

**Per tornare indietro senza farlo partire**: SEL + PRESETS fino al pattern che suona (`T1 WRITES WHAT PLAYS: P1`).

Da sapere:

* Su un pattern che non suona un attrezzo agisce **subito**, anche con WHEN acceso (tanto non si sente), ed EVERY
  continua a ripetere il suo attrezzo di prima.
* **DOUBLE non si può** su un pattern che non suona (`DOUBLE: NOT ON A PATTERN THAT DOES NOT PLAY`): allungherebbe la
  traccia, che intanto suona. PASTE scrive tutto quello che hai copiato ma non allunga la traccia.
* I dadi e COOK cambiano anche il suono della traccia, come sempre: lo swing e il GROOVE, i valori base dei CC, gli
  LFO. Quelli si sentono subito. Nel pattern che scrivi vanno solo i passi.
* Una traccia TAPE non ha pattern (`A TAPE TRACK HAS NO PATTERNS`).
* In PERF, SEL + PRESETS resta il cursore delle scene, come prima.
* Il pattern che scrivi non si salva con il progetto: quando apri un progetto, ogni traccia scrive quello che suona.

## Sul grid

* **Vista PERF, SHIFT + un pad dei pattern** (colonne 3-10): quella traccia viene selezionata e scrive quel pattern.
  Lo stesso pad di nuovo: torna a scrivere quello che suona.
* **SHIFT + un tasto dei pattern** (i tasti 16-23 di lato): copia lì il pattern che vedi e da quel momento **scrivi
  quello** (`P1 COPIED TO P2: WRITTEN, P1 PLAYS`). Fino alla 0.35 copiava il pattern che suonava e continuavi a
  scrivere quello. SHIFT + il tasto del pattern che suona: torni a scrivere quello che suona. UNDO toglie la copia.
* Il pattern che scrivi è **viola**, nei pad e nei tasti.

## Dal tablet: il riquadro Dal vivo

Nell'editor del Pi, scheda **Tracce**, sotto gli step c'è il riquadro **Dal vivo**: il pattern che stai guardando
(P1-P8) delle tracce spuntate. All'inizio sono spuntate le tracce che hanno qualcosa in quel pattern. Una TAPE non si
può spuntare.

* **Manda all'FM-1**: salva le modifiche, se ce ne sono, e manda quel pattern di quelle tracce **nel progetto che
  l'FM-1 sta suonando**, anche mentre suona. Quello che si sente non cambia. Il pattern che una traccia **sta
  suonando**, l'FM-1 non lo tocca mai: quella traccia resta fuori e il riquadro te lo dice. Sull'FM-1 leggi
  `PI: T3 P5 IN, P2 PLAYS`.
* **Manda e lancia**: lo stesso, poi i pattern **partono tutti insieme alla QUANTISE** dell'FM-1. Se l'FM-1 è fermo, o
  la QUANTISE è NOW, partono subito. Sull'FM-1: `PI: P5 ON 3 TRACKS AT THE QUANTISE`.

Arrivano i passi (note, velocity, gate, condizioni, ratchet, lock, lane). Le impostazioni della traccia restano quelle
dell'FM-1: lunghezza, canale e il resto. **UNDO** sull'FM-1 toglie tutto quello che è arrivato in una volta.

Come usarlo dal vivo: l'FM-1 suona il P1. Sul tablet scrivi la sezione dopo nel P5 delle tracce che cambiano. Puoi
anche copiare il P1 nel P5 con **Copia in...** e poi cambiarlo. Alla fine della frase premi **Manda e lancia**.
Oppure premi **Manda all'FM-1** e la lanci tu dall'FM-1: traccia per traccia con HOME + nero 5, o con una scena.

Se una traccia sul tablet non ti serve, togli la spunta: resta a suonare il suo pattern.

## Cosa ho provato e cosa no

**Niente sull'FM-1 vero, niente sul Pi vero, niente con il tablet in mano.** Tutto è provato sul simulatore e con
programmi che fanno finta di essere l'FM-1.

* Sul simulatore: SEL + PRESETS su una traccia che suona. Il pattern che scrivi non si sente, i passi ci vanno dentro,
  la traccia suona il suo fino alla fine del loop dopo HOME + nero, poi suona quello nuovo e scrivi quello. Lo schermo
  (`P1 W5`), il tasto SEL acceso, i neri con HOME.
* REC nel pattern che scrivi (la nota si sente una volta, poi non suona); CLEAR subito anche con WHEN a 4 battute;
  REVERSE sul pattern che suona che invece aspetta la battuta; DOUBLE rifiutato; BEAT e i dadi nel pattern che scrivi;
  una proposta del viaggio che salta il pattern che scrivi.
* Il grid: SHIFT + pad in PERF (il pad viola), la copia con SHIFT + tasto e il ritorno.
* I pattern dal Pi: sei pezzi, ognuno con la sua risposta; il pattern che suona rifiutato; un pezzo rovinato; un Pi e
  un FM-1 di versioni diverse; il lancio alla QUANTISE; UNDO di due pattern arrivati insieme; un pattern fatto per un
  loop di 16 passi in una traccia di 32 (le copie giuste); un invio interrotto a metà con byte a caso, poi lanciato:
  suona, con le note e le velocity a posto.
* Il percorso intero, con il firmware vero nel simulatore: il convertitore del Pi prende il pattern dal file, il
  bridge lo spezza, l'FM-1 lo prende e lo suona dopo il lancio.
* L'editor: la pagina in un browser senza schermo, le tracce spuntate, **Manda e lancia** fino alla risposta.
* Il test a caso (fuzz) con i messaggi nuovi, con i controlli della memoria: niente si rompe.
* Tutta la suite dei test passa.

Cosa provare per primo: una traccia che suona il P1, SEL + PRESETS fino al P2, scrivi qualche passo, poi HOME + nero 2
e ascolta quando entra. Poi dal tablet: il P5 di due tracce, **Manda e lancia**.

## La dimensione

Il firmware cresce di 5.160 byte: 503.368 su 581.564 (la 0.35.0: 498.208). La RAM fissa cresce di 464 byte, per il
pattern che ogni traccia scrive, le copie di quello della traccia scelta e il pezzo di pattern che arriva dal Pi:
87.072 su 98.304. Lo spazio grande, dove sta il progetto, non cambia: 341.988 su 344.064.

## Cosa resta

Della tua lista, dopo questa: BREAK e TAPE fuori dal pannello (34-36); RISER, DROP, ENERGY e ROLL (32, 37); COOK ed
EVOLVE con i pattern del Pi (9); le lezioni del manuale e le tabelle dei generi, dopo il 13 dicembre.
