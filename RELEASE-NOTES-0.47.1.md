# SAGGA SEQ 0.47.1

L'FM-1 e il Pi. **Con il giardino acceso il DROP arriva pieno**, quello del pilota e quello che fai tu. E il giardino
parte anche su un set nuovo con MUTATE spento.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.47.1.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.47.1.fwsc` | dalla pagina del Pi: FIRMWARE |

Prima il Pi, poi l'FM-1. I progetti non cambiano. Vanno messi tutti e due: con il solo Pi la correzione vale per il DROP
del pilota, e non sempre; per il tuo no.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
i programmi veri del Pi che si parlano. E nessuno l'ha ancora ascoltata.

## Il DROP pieno

Una traccia del giardino suona qualche frase, fa fade out, va in pausa e torna. Prima della 0.47.1 le uscite e le pause
cadevano dove capitava, anche su un DROP. Ho contato i DROP di 72 serate da dieci minuti con il pilota, e di altre 72
con il DROP fatto a mano:

| su 100 DROP, con la 0.47.0 | tutte le tracce dentro, a volume pieno | una traccia esce proprio lì |
| --- | --- | --- |
| del pilota | 15 | 46 |
| fatto da te | 16 | 51 |

In quelli del pilota, metà delle volte mancava il lead o l'arpeggio.

**Con la 0.47.1 sono 100 su 100, e non esce nessuna.** Quando arriva un DROP:

* le tracce **in pausa rientrano tutte**, anche se la pausa non è finita;
* chi doveva uscire **resta**, e chi era in fade torna a volume pieno;
* **la prima frase del DROP resta piena fino alla fine**. Dalla seconda il giardino riprende a far uscire le tracce e a
  metterle in pausa, come sempre.

Il DROP lo puoi fare in tutti i modi che hai già:

* **sull'FM-1**: MOVES (SEL + GLO), tasto nero 4;
* **sul grid**: vista MOVES o AUTO (il tasto 5: PERF, SONG, MOVES, AUTO), quarta riga, pad 4;
* **con il pilota**: vista AUTO, prima riga, pad 10, oppure lo fa lui quando ci arriva.

Vale anche se lo chiedi **nell'ultima battuta della frase**. E vale se accendi il pilota **mentre il giardino suona già**:
prima, 35 volte su 36, al primo DROP mancavano le tracce che erano in pausa da prima del GROOVE.

**Quello che non cambia.** Fra un DROP e l'altro le pause sono quasi quelle di prima: 95 all'ora invece di 103. Senza un
DROP non cambia niente: le stesse serate danno le stesse note, una per una. Con un tuo **solo** o con **FREEZE** il
giardino non fa entrare niente, neanche al DROP del pilota.

**È anche questione di gusto.** Un DROP sempre pieno è meno vario di prima. Se in un brano lo vuoi con un buco, togli tu
una traccia dopo che è arrivato (MOVES, il suo tasto bianco; sul grid il suo pad).

## Il giardino parte anche senza mutazione

Su un set nuovo, con **MUTATE** spento o il cursore **Mutazione** a zero, i pad delle tracce date al giardino restavano
rossi per sempre, e non succedeva niente. Senza mutazione il giardino può solo far tornare qualcosa che è già finito, e
in un set nuovo non è ancora finito niente.

Adesso quello che la traccia suona diventa la sua voce così com'è: vive, va in pausa e torna. Di nuovo non nasce niente,
finché non riaccendi MUTATE.

## Di chi sono le correzioni

Il DROP del pilota e il giardino che non partiva li ha trovati **chi ha scritto HUMUS**, con le misure e le correzioni.
Le ho rifatte davanti al firmware vero, e i numeri tornano. Il DROP fatto da te, quello chiesto nell'ultima battuta e il
pilota acceso a serata iniziata li ho trovati guardando la sua, e chiedono anche un FM-1 nuovo.

## Cosa ho provato

Tutto sul computer, nel simulatore.

* **La suite intera**, meno di un'ora: lo schermo e il suono dell'FM-1 (2.248 controlli), l'esploratore (43.946 gesti in
  15 situazioni), il grid (536), il pilota (114), il giardino (398), la pagina del Pi (323), l'editor (298), le pagine
  del tablet (199) e quelle dello Zynthian (54), il custode delle celle (52), le righe del foglio delle prove (271).
  Nessun errore.
* **I DROP, davanti al firmware vero**: 576 del pilota, 648 fatti a mano, 324 chiesti nell'ultima battuta della frase, 72
  con il pilota acceso a serata iniziata. Pieni tutti, e l'FM-1 non ha perso nessun messaggio del Pi.
* **Senza un DROP non cambia niente**: quattro serate da dieci minuti con la 0.47.0 e con la 0.47.1 danno gli stessi
  messaggi (2.156) e le stesse note (86.979).
* **Le prove nuove vedono i difetti**: con la 0.47.0 le tre righe del banco e le prove del giardino con il DROP non passano.

## Le prove del banco

Vogliono l'FM-1 alla 0.47.1. Ci sono **tre righe in più**, e le fa tutte la macchina: il DROP del pilota acceso a serata
iniziata, il giardino con MUTATE spento su un set nuovo, il DROP fatto a mano (presto, e nell'ultima battuta). Il banco
ne fa 51, e in tutto la macchina ne fa 114 su 156. Con «solo le righe del foglio» il banco adesso dura 42 minuti. Con la
0.47.0 quelle tre righe non passano: vedono i difetti.

## Per tornare indietro

`sagga-hub-0.47.0.zip` sul Pi e `sagga-0.47.0.fwsc` sull'FM-1. I progetti si aprono in tutte e due le direzioni.

## Il firmware

Sono i numeri della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.47.0 | 0.47.1 | il limite |
| --- | --- | --- | --- |
| il firmware | 526.884 byte | **527.124 byte** | 581.564 |
| la RAM fissa | 92.496 byte | **92.512 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.884 byte | **342.884 byte** | 344.064 |

Il pacchetto è `sagga-0.47.1.fwsc`, 610.272 byte, identità `FM-1_997`, la stessa della 0.47.0. L'ho aperto: dentro c'è la
scritta `SAGGA SEQ 0.47.1`. Il controllo dell'installatore non trova danni.

## Per chi guarda il codice

* `firmware/src/sagga_viaggio.c`: STATO dice un byte in più (un DROP aspetta in coda, un DROP è passato in questa frase; il
  protocollo della regia è 7); il riposo chiesto dal Pi non parte al confine del DROP della mano (`vg_run_queue`), che
  rimette tutte le tracce a voce piena; un DROP in coda chiude la sezione che c'è (`rg_section_rests`).
* `tools/sagga_pilota.py`: `drop_in()`, fra quante frasi arriva un DROP del pilota.
* `tools/giardino/giardino.py`: «THE DROP CALLS EVERYBODY» in `_last_bar`, `_dropped()` per un DROP saputo tardi, e
  `_prepare` per il set nuovo senza mutazione.
* `tools/sagga_grid_bridge.py`: `parse_stato` legge il byte nuovo, `pilot_ending` porta la parola del pilota al giardino.
* Le prove nuove: `t0471_*` nel simulatore, `t_drop*`, `t_vento_zero` e `t_pilota_dopo_sim` nel giardino, `t_drop_in` nel
  pilota, le sessioni `g47a`, `g47b` e `g47c` nel foglio.
