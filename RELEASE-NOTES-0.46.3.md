# SAGGA SEQ 0.46.3

L'FM-1 e il Pi. Una cosa sola: **la frase che finisce con lo stop è nel viaggio**. Dopo un FINE del pilota, SAVE +
bianco 16 salva la canzone **con la frase del FINE**.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.46.3.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.46.3.fwsc` | dalla pagina del Pi: FIRMWARE |

Prima il Pi, poi l'FM-1. I progetti non cambiano. Il giardino e il pilota arrivano **spenti**, come sempre.

Dentro c'è tutta la 0.46.2 (le prove a mano fatte dalla macchina): se non l'avevi messa, passi direttamente a questa.
Se l'avevi messa, sul Pi cambiano solo le prove (le quattro righe nuove qui sotto).

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
i programmi veri del Pi che si parlano.

## Cosa non andava

Lo **stop a fine battuta** (`STOP AT THE END OF THE BAR`) ferma l'FM-1 proprio sulla riga della battuta. Lo chiedi tu
(FX + nero 10, il pad del grid, STOP @BAR sul tablet) e lo chiede il pilota alla fine del suo FINE.

Quando quella riga era anche la fine di una frase, l'FM-1 si fermava un attimo prima di segnare la frase nel viaggio.
La frase l'avevi sentita tutta, ma per il viaggio non c'era mai stata:

* **SAVE + bianco 16** la lasciava fuori. Dopo un brano del pilota la canzone finiva con la frase prima del FINE.
* la **Memoria** del viaggio (0.46) non la contava: i pattern sentiti solo lì passavano per non sentiti.

Succedeva anche con lo stop a fine battuta fatto a mano (almeno dalla 0.27). Con il pilota succedeva a ogni brano,
perché il FINE si ferma sempre a fine frase.

## Come va adesso

Se lo stop a fine battuta cade sulla fine di una frase, **la frase entra nel viaggio**, com'era quando l'hai sentita.

* Dopo un FINE del pilota, **SAVE + bianco 16 conta una scena in più**. Nel brano della prova: `SET SAVED: 6 SCENES AND
  THE SONG` (erano 5). La canzone (HOME + GLO, PLAY) finisce con la frase del FINE: solo le melodiche.
* Vale anche senza pilota: FX + nero 10 nell'ultima battuta di una frase.
* Uno stop **a metà frase** è come prima: quella frase non l'hai sentita intera e nel viaggio non c'è. Vale per lo
  stop a fine battuta chiesto prima dell'ultima battuta della frase, per lo stop con PLAY, e per lo stop che arriva
  da un altro apparecchio quando l'FM-1 segue il suo tempo.

Il resto è come prima:

* **INDIETRO da fermo** (MOSSE, nero 9 e poi nero 11) fa quello che faceva: torna la frase prima di quella appena
  finita, e quella appena finita esce dal viaggio, come sempre con INDIETRO. Sul grid la riga della scia mostra le
  stesse frasi di prima.
* Quello che era in coda per quel confine **resta in coda**: parte al prossimo PLAY.
* Con **CONTINUE** (SEL + PLAY fuori dalle MOSSE, o dal tablet) si riparte dalla frase dopo, e la frase finita è
  nel viaggio una volta sola.

Due cose da sapere:

* **INDIETRO dopo un PLAY nuovo.** Ti fermi a fine frase, riparti con PLAY, e alla fine della prima frase fai
  INDIETRO: torna la frase che lo stop aveva chiuso. Prima tornava quella ancora prima. Dopo un FINE del pilota è la
  frase del FINE: solo le melodiche, con l'energia a zero.
* **Nella canzone il FINE non scende.** Una scena tiene chi suona e con quale pattern, non l'energia. È così per
  tutte le sezioni dalla 0.42: nella canzone il FINE suona con l'energia che hai tu.

## Le prove

Quattro righe nuove nel foglio, **tutte fatte dalla macchina**. In tutto la macchina fa 109 righe su 146.

| la riga | cosa guarda | dove |
| --- | --- | --- |
| 0.46.3/1 | il FINE del pilota è nella canzone: 6 scene, e l'ultima frase della canzone ha solo le melodiche | il banco |
| 0.46.3/2 | lo stop a metà frase: `SET SAVED: 1 SCENES AND THE SONG`, la frase tagliata non c'è | l'FM-1 completo |
| 0.46.3/3 | lo stop a mano sul confine di una frase: `SET SAVED: 2 SCENES AND THE SONG`, e la canzone finisce con quella frase | l'FM-1 completo |
| 0.46.3/4 | INDIETRO da fermo, dopo quello stop: torna la frase di prima | l'FM-1 completo |

Le righe 0.46.3/1 e 0.46.3/3 le ho provate anche contro il firmware di prima: lì risultano NON a posto (`SET SAVED: 5
SCENES`, `SET SAVED: 1 SCENES`). Le righe 0.46.3/2 e 0.46.3/4 guardano due cose che non dovevano cambiare, e non sono
cambiate.

**Le prove della 0.46.3 vogliono l'FM-1 alla 0.46.3.** Con il Pi nuovo e l'FM-1 vecchio la prova si ferma subito e
dice: `Il piano vuole SAGGA SEQ 0.46.3 sull'FM-1, che ha la 0.46.1: aggiorna l'FM-1.` Aggiorna tutti e due.

| la prova | le righe del foglio | quanto dura |
| --- | --- | --- |
| **l'FM-1 completo** | 63 righe (erano 60) | un'ora scarsa (82 sessioni); le righe da sole 20 minuti (43 sessioni) |
| **il banco** | 46 righe (erano 45) | un'ora (52 sessioni); le righe da sole 36 minuti (18 sessioni) |

## Per tornare indietro

`sagga-0.46.1.fwsc` sull'FM-1 e `sagga-hub-0.46.2.zip` (o `sagga-hub-0.46.1.zip`) sul Pi. I progetti non cambiano in
nessuna direzione.

## I numeri della build

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.46.1 | 0.46.3 | il limite |
| --- | --- | --- | --- |
| il firmware | 526.628 byte | **526.868 byte** | 581.564 |
| la RAM fissa | 92.496 byte | **92.496 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.884 byte | **342.884 byte** | 344.064 |

* Il firmware cresce di 240 byte: la frase segnata allo stop.
* La RAM fissa e il pool misurano come prima. Nel pool restano liberi 1.180 byte.
* Il pacchetto è `sagga-0.46.3.fwsc`, 610.272 byte, identità `FM-1_996` (la stessa della 0.46.1). L'ho aperto: dentro
  c'è la scritta `SAGGA SEQ 0.46.3`. Il controllo dell'installatore non trova danni.

## Per chi guarda il codice

* `firmware/src/sagga_viaggio.c`: `vg_stop_line()` segna la frase quando lo stop a fine battuta cade sul suo confine;
  `firmware/src/dinghy.c` (`seq_clock_tick`) la chiama prima di fermare. `vg_ended` dice che la testa della scia è
  la frase che sta ferma lì: INDIETRO da fermo conta da quella, `vg_back_max()` toglie una frase a quelle a cui si
  può tornare (il pannello e il grid), e un CONTINUE non la segna due volte.
* `tests/sagga_sim_tests.py`: `t0463_stop_line`, 16 controlli. Tolto ognuno dei quattro pezzi della correzione, il
  test fallisce.
* `tests/sagga_foglio.py`: la sessione `v463` (l'FM-1 completo) e la riga 0.46.3/1 nella sessione `p42a` (il banco),
  che adesso ascolta la canzone fino in fondo.
* Il protocollo del regista resta il 6. Le impronte dei giardini delle prove non sono cambiate.
