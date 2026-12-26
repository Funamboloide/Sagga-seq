# SAGGA SEQ 0.47.3

Solo il Pi. **La pagina del Pi è più corta**, e **il pilota segue anche i ripensamenti dell'ultimo momento**.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.47.3.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.47.1: un firmware 0.47.3 non esiste, e non va reinstallato |

Se il tuo FM-1 è ancora prima della 0.47.1, dopo il Pi metti anche `sagga-0.47.1.fwsc` (FIRMWARE). I progetti non cambiano.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
i programmi veri del Pi che si parlano. E nessuno l'ha ancora ascoltata.

## La pagina del Pi

I riquadri **IL PILOTA** e **IL GIARDINO** erano pieni di spiegazioni. Adesso dicono in una riga che cosa fanno, e sotto ci sono i
pad del grid. L'elenco dei semi è chiuso: si apre con un tocco. I comandi sono gli stessi. Le spiegazioni stanno nel manuale.

## Il pilota e i ripensamenti

La 0.47.2 diceva: l'ultima parola è la tua. Mancavano questi casi.

| quando | prima | adesso |
| --- | --- | --- |
| fai un DROP e **nella stessa battuta** tocchi il pad di un'altra sezione | arrivava il DROP | arriva la sezione |
| in fondo a un DROP ne chiedi un altro, e lo togli dalla coda **nell'ultima battuta** della frase | il BREAK del pilota saltava | arriva il BREAK, una battuta dopo |
| lo stesso nell'OUTRO | il brano non si fermava più | si ferma, una battuta dopo |
| lo stesso, ma dopo il DROP avevi toccato il pad di una sezione | la sezione non cambiava chi suona | arriva intera, una battuta dopo |
| verso la fine tocchi il pad 12 (BUILD) nel DROP prima dell'ultimo GROOVE | spariva l'OUTRO: il pilota si spegneva e la musica andava avanti | BUILD, DROP, poi GROOVE e OUTRO |
| il pilota è spento e nessuna sezione è accesa: fai un DROP tu | il pad 10 restava spento | è rosso finché il DROP aspetta |

Il DROP lo fai **sull'FM-1** con MOVES (SEL + GLO), nero 4, e lo togli dalla coda con il nero 10. **Sul grid** è la quarta riga
delle viste MOVES e AUTO: pad 4, e pad 16. Le sezioni sono i pad 9-13 della prima riga di AUTO.

**Un caso resta.** Chiedi un DROP, tocchi il pad di un'altra sezione, e prima che arrivi richiedi il DROP: per l'FM-1 era già
in coda, e al Pi non lo dice. Arriva la sezione. Se vuoi il DROP tocca il pad 10: quello lo sente sempre.

Se non fai niente di tutto questo il pilota si comporta come nella 0.47.2.

## Quante volte

Ogni caso 12 volte (6 generi, 2 set per genere) davanti al firmware vero, con la 0.47.2 e con questa. Dove c'è 48 o 24 i casi
sono quattro e due.

| il gesto | la 0.47.2 | la 0.47.3 |
| --- | --- | --- |
| un DROP e il pad di un'altra sezione nella stessa battuta: arriva la sezione | 0 su 48 | 48 su 48 |
| il DROP tolto all'ultimo in fondo a un DROP: arriva quello che doveva arrivare | 0 su 24 | 24 su 24 |
| il DROP tolto all'ultimo nell'OUTRO: il brano si ferma | 0 su 12 | 12 su 12 |
| ... e in quella battuta un'altra sezione: arriva quella | 0 su 12 | 12 su 12 |
| un DROP, il pad di una sezione, il DROP tolto all'ultimo: la sezione arriva intera | 0 su 12 | 12 su 12 |
| il pad 12 (BUILD) nel DROP prima dell'ultimo GROOVE: il brano ha il suo OUTRO | 0 su 12 | 12 su 12 |
| il pad 10 rosso a pilota spento, senza sezioni | 0 su 12 | 12 su 12 |
| altri 19 casi vicini, che andavano già | 228 su 228 | 228 su 228 |

Poi 24 serate con le mani a caso (DROP, pad delle sezioni, il DROP tolto dalla coda, in qualsiasi momento): le frasi in cui non
arrivava l'ultima cosa chiesta, o suonava anche altro, erano 39 su 844. Adesso nessuna, su 830.

## Di chi sono le correzioni

**Chi ha scritto HUMUS** ha ricontrollato la 0.47.2, l'ha confermata, e ha trovato gli altri quattro casi, con una correzione. L'ho
provata davanti al firmware vero: i casi ci sono, e la sua correzione li toglie. Gli altri due, la sezione che non cambiava niente e
il BUILD verso la fine, li ho trovati facendo quelle prove. E se nell'OUTRO togli il DROP e nella stessa battuta tocchi un'altra
sezione, adesso il brano va avanti con quella.

## Cosa ho provato

Tutto sul computer, nel simulatore.

* **La suite intera**, poco meno di un'ora: lo schermo e il suono dell'FM-1 (2.248 controlli), l'esploratore (43.946 gesti in
  15 situazioni), il grid (536), il pilota (209, erano 163), il giardino (398), la pagina del Pi (326), l'editor (298), le
  pagine del tablet (199) e quelle dello Zynthian (54), il custode delle celle (52), il banco (141), le righe del foglio delle
  prove (282). Nessun errore.
* **I ripensamenti davanti al firmware vero**: 360 giri dei casi qui sopra, 252 dei casi della 0.47.2, e le 24 serate. L'FM-1 non ha
  perso nessun messaggio del Pi.
* **La regola da sola**: 300.000 frasi con gesti a caso, e arriva sempre l'ultima cosa chiesta.
* **Se non tocchi niente non cambia niente**: sei serate da dieci minuti danno, con la 0.47.2 e con la 0.47.3, gli stessi messaggi
  (2.036) e le stesse note (109.943). Dodici serate in cui tocchi solo i pad delle sezioni: anche quelle uguali, nota per nota
  (215.216).
* **Le prove nuove vedono i difetti**: con il pilota della 0.47.2 le tre righe del banco non passano.

## Le prove del banco

Vogliono l'FM-1 alla 0.47.1. Ci sono **tre righe in più**, e le fa tutte la macchina: il banco ne fa 57, e in tutto la macchina ne fa
120 su 162. Con «solo le righe del foglio» il banco adesso dura 48 minuti.

## Per tornare indietro

`sagga-hub-0.47.2.zip` sul Pi. L'FM-1 resta com'è.

## Per chi guarda il codice

* `tools/sagga_pilota.py`: «SECOND THOUGHTS». Al pad di una sezione il pilota chiede all'FM-1 il suo STATO (MOSSA 71, DIMMI), se
  l'ultima battuta non diceva già di un DROP in coda; il primo STATO che arriva dice se c'era (`tell`, `last_word`). `undrop`
  vale anche quando la sezione è DROP; `_stop()` ferma l'OUTRO una battuta dopo. La coda si toglie dal fondo: con il DROP se ne vanno
  le mosse della sezione messe dopo, e a inizio frase il pilota la ripete (`again`). `ask()` rimette GROOVE e OUTRO dopo un
  BUILD messo al posto dell'ultimo GROOVE.
* `tools/hub/sagga_fw.py`: i due riquadri, e l'elenco dei semi in un `<details>`.
* Le prove nuove: `t_one_bar`, `t_taken_back` e `t_last_word` nel pilota (l'ultima fa 3.600 frasi con gesti a caso e controlla che
  arrivi l'ultima cosa chiesta), la sessione `p47b` nel foglio, la lunghezza dei due riquadri nelle prove della pagina.
* Per il prossimo firmware: uno STATO anche quando un DROP entra o esce dalla coda.
