# SAGGA SEQ 0.47.2

Solo il Pi. **I pad delle sezioni del pilota fanno sempre quello che dicono**, e **un DROP fatto da te vale come il suo**.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.47.2.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.47.1: un firmware 0.47.2 non esiste, e non va reinstallato |

Se il tuo FM-1 è ancora prima della 0.47.1, dopo il Pi metti anche `sagga-0.47.1.fwsc` (FIRMWARE). Con un FM-1 più vecchio
i pad vanno lo stesso, ma il tuo DROP il pilota non lo vede. I progetti non cambiano.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
i programmi veri del Pi che si parlano. E nessuno l'ha ancora ascoltata.

## I pad delle sezioni

Sono i pad 9-13 della prima riga, nella vista AUTO del grid (il tasto 5: PERF, SONG, MOVES, AUTO): GROOVE, DROP, BREAK,
BUILD, OUTRO. Dalla 0.44 il pilota mandava le mosse di una sezione solo se la sezione **cambiava, secondo lui**. Il pad della
sezione che credeva già accesa non faceva niente:

* **pad 10 (DROP) una seconda volta**: arrivava solo un FILL. Con il pilota spento potevi fare un DROP solo, finché non
  toccavi un'altra sezione;
* **pad 11 (BREAK) dopo un DROP tuo**, o dopo che avevi rimesso dentro la batteria a mano: niente, restavano dentro.

Adesso il pad di una sezione la rifà sempre da capo. Il 10 è ogni volta un DROP, l'11 toglie ogni volta batteria e basso. Il
pad che ritocchi diventa rosso: arriva alla frase dopo.

## Il tuo DROP vale come il pad 10

Un DROP lo puoi fare anche senza passare dal pilota: **sull'FM-1** con MOVES (SEL + GLO), nero 4; **sul grid** nella vista
MOVES o AUTO, quarta riga, pad 4. Di questi il pilota non sapeva niente, e se stava guidando andava avanti con il suo piano:

| il pilota guida, e il DROP lo fai tu | prima | adesso |
| --- | --- | --- |
| nell'ultima frase di un DROP | alla frase dopo il suo BREAK, sopra al tuo DROP: restavano solo le melodiche | suonano tutti |
| nel BREAK | suonavano tutti, ma con la rullata e l'energia del suo BUILD | è un DROP anche per lui |

Adesso è come se avessi toccato il pad 10: la sezione è DROP, e il piano va avanti da lì. Vale anche se lo chiedi
nell'ultima battuta della frase, o con NOW. Il pad 10 è rosso ogni volta che un DROP sta arrivando, anche se l'hai chiesto
dall'FM-1.

**L'ultima parola è la tua.** Se dopo il DROP tocchi il pad di un'altra sezione arriva quella. Se dopo un pad fai un DROP
arriva il DROP. Se il DROP lo togli dalla coda (MOVES, nero 10; sul grid la quarta riga, pad 16) resta tutto com'era.

**Quello che non cambia.** Se non tocchi niente il pilota fa gli stessi brani, messaggio per messaggio e nota per nota. Una
traccia che togli o rimetti tu resta come l'hai messa fino al prossimo cambio di sezione, come prima: solo adesso anche il pad
della sezione che suona vale come un cambio.

## Quante volte succedeva

Ho rifatto ogni caso 12 volte (6 generi, 2 set per genere) davanti al firmware vero, con la 0.47.1 e con questa. Dove sotto
c'è 24, i casi sono due.

| il gesto | la 0.47.1 | la 0.47.2 |
| --- | --- | --- |
| il pad 10 la seconda volta fa un DROP, a pilota spento | 0 su 12 | 12 su 12 |
| lo stesso, a pilota acceso a metà di un DROP | 0 su 12 | 12 su 12 |
| il pad 11 dopo un DROP tuo toglie batteria e basso | 0 su 24 | 24 su 24 |
| il pad 11 dopo la batteria rimessa a mano la toglie | 0 su 12 | 12 su 12 |
| il tuo DROP nell'ultima frase di un DROP: suonano tutti | 0 su 24 | 24 su 24 |
| il tuo DROP nel BREAK: il pilota sa che è un DROP | 0 su 24 | 24 su 24 |

Poi 24 serate con le mani a caso: DROP in qualsiasi momento, pad, BACK, solo, muti, STOP, il pilota spento e riacceso.

| 24 serate, 40 frasi ciascuna | la 0.47.1 | la 0.47.2 |
| --- | --- | --- |
| le frasi in cui il pilota dice una sezione e suona anche altro (senza un altro tuo gesto di mezzo) | 44 su 371 | 2 su 406 |
| i tuoi DROP arrivati con qualcuno fuori | 27 su 129 | 5 su 138 |

In quelle poche che restano l'ultima parola era tua: un pad, un BACK o un muto dopo il DROP.

## Di chi sono le correzioni

I due difetti li ha trovati **chi ha scritto HUMUS**, misurando la 0.47.1, e ha mandato una correzione. L'ho provata davanti
al firmware vero: i difetti ci sono, e la sua correzione li toglie. Una cosa era diversa da come diceva: il tuo DROP nel BREAK
arrivava già pieno, sbagliava solo il pilota. E nella sua restavano aperti quattro casi, che questa chiude: il pilota
acceso e il DROP nella stessa frase, un pad e il DROP con il pilota spento, il DROP e poi il pad di un'altra sezione (suonava con
l'energia del DROP), il DROP tolto dalla coda all'ultimo (batteria e basso restavano fuori).

## Cosa ho provato

Tutto sul computer, nel simulatore.

* **La suite intera**, poco meno di un'ora: lo schermo e il suono dell'FM-1 (2.248 controlli), l'esploratore (43.946 gesti in
  15 situazioni), il grid (536), il pilota (163, erano 114), il giardino (398), la pagina del Pi (323), l'editor (298), le
  pagine del tablet (199) e quelle dello Zynthian (54), il custode delle celle (52), il banco (141), le righe del foglio delle
  prove (277). Nessun errore.
* **I pad e il DROP fatto a mano, davanti al firmware vero**: 252 giri (i casi della prima tabella, e il tuo DROP in ogni altra
  frase del piano) e le 24 serate della seconda. L'FM-1 non ha perso nessun messaggio del Pi.
* **Se non tocchi niente non cambia niente**: sei serate da dieci minuti con il pilota e il giardino danno, con la 0.47.1 e con
  la 0.47.2, gli stessi messaggi (2.564) e le stesse note (115.128).
* **Le prove nuove vedono i difetti**: con il pilota della 0.47.1 le tre righe del banco non passano.

## Le prove del banco

Vogliono l'FM-1 alla 0.47.1. Ci sono **tre righe in più**, e le fa tutte la macchina: il pad DROP due volte, il pad BREAK dopo un
DROP tuo e dopo la batteria rimessa a mano, il DROP fatto da te mentre il pilota guida. Il banco ne fa 54, e in tutto la
macchina ne fa 117 su 159. Con «solo le righe del foglio» il banco adesso dura 46 minuti. Con la 0.47.1 quelle tre righe
non passano: vedono i difetti.

## Per tornare indietro

`sagga-hub-0.47.1.zip` sul Pi. L'FM-1 resta com'è.

## Per chi guarda il codice

* `tools/sagga_pilota.py`: «WHAT IS ASKED FOR IS DONE, AND THE PLAYER'S DROP IS THE PILOT'S». `asked`, la sezione chiesta con il
  suo pad, detta per intero; `_drop_waits()` e `_dropped()`, un DROP tuo che aspetta in coda o che è passato; `last_word`,
  l'ultima parola; `undrop`, un DROP che non è arrivato. Legge l'ultimo byte di STATO, che c'è dalla 0.47.1.
* Il firmware non sa che un DROP in coda riporterà dentro le tracce fuori: una sezione messa in coda dopo un DROP non toglie
  quelle che sono già fuori. Il pilota lo rimette a posto alla battuta dopo.
* Le prove nuove: `t_asked` e `t_not_come` nel pilota, le sessioni `g47d` e `p47a` nel foglio. Nel simulatore il pilota adesso
  rifà il suo brano anche davanti a quello che l'FM-1 ha detto mentre lo faceva.
