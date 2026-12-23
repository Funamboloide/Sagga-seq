# SAGGA SEQ 0.46.2

Solo il Pi. **Le prove a mano le fa la macchina**, quelle che una macchina può fare: 105 righe su 142 del foglio delle
prove. In più una correzione al giardino, trovata proprio così.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.46.2.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.46.1: un firmware 0.46.2 non esiste |

I progetti non cambiano. Il giardino e il pilota arrivano **spenti**, come sempre.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 (la
0.46.1) e i programmi veri del Pi che si parlano. La prima volta che la fai girare sul Pi qualche riga può avere
bisogno di un ritocco: mandami il rapporto e la raccolta.

## Come si usa

Pagina del Pi, **ESPLORATORE DEL BANCO**. Le due prove di sempre adesso cominciano con le righe del foglio:

| la prova | cosa c'è di nuovo | quanto dura |
| --- | --- | --- |
| **l'FM-1 completo** | 60 righe: il pannello, il grid e il tablet (dalla 0.33 alla 0.41, più una della 0.42 e una della 0.44) | un'ora scarsa (81 sessioni); le righe da sole 18 minuti (42 sessioni) |
| **il banco** | 45 righe: il pilota, il giardino, i pattern del Pi (dalla 0.42 alla 0.46.1, più tre della 0.37 e della 0.41.1) | un'ora (52 sessioni); le righe da sole 36 minuti (18 sessioni) |

Nella tendina delle sessioni c'è una voce nuova, **solo le righe del foglio**: fa quelle e salta le sessioni a caso.
La pagina dice quanti minuti servono prima di partire.

Il resto è come prima: SEL sull'FM-1 per dire sì, l'FM-1 che si riavvia a ogni sessione, i synth staccati, il tuo
progetto che torna in memoria alla fine.

**Come leggi il risultato.** Alla fine di ogni sessione il log dice una riga per ogni riga del foglio:

```
     riga 0.44/5    a posto      INDIETRO subito dopo (MOSSE, nero 9): QUEUED: BACK 1 PHRASE. Alla frase dopo ...
     riga 0.44/12   NON a posto  Il tempo: quando un pad della seconda riga e' rosso ...  [la cassa suona gli stessi colpi - NO: ...]
```

* **a posto**: la macchina ha fatto i gesti della riga e ha visto quello che la riga chiede. La puoi spuntare.
* **NON a posto**: ha fatto i gesti e ha visto un'altra cosa. Tra parentesi quadre c'è cosa ha visto.
* **non fatta**: la sessione si è fermata prima, o serve una cosa che lì non c'è (per esempio le due porte USB).

In fondo al log c'è il conto (`LE RIGHE DEL FOGLIO: 45 a posto`), e il **RAPPORTO** ha una tabella con tutte le righe.
Accanto a molte righe la tabella dice anche *Resta a te*: è il pezzo della riga che la macchina non può giudicare
(come suona, i colori dei Launchpad veri, una scritta in un punto dello schermo che la prova non legge).

Nel foglio delle prove le righe che la macchina fa sono segnate, con il nome della prova che le fa.

## Cosa guarda la macchina

Guarda quello che l'FM-1 stesso dice e manda, non quello che il simulatore si aspetta:

* le **scritte sullo schermo** (la riga dei messaggi) e lo stato dell'FM-1, chiesti nel momento giusto;
* la **musica**: le note, messe sul clock dell'FM-1. "Il rullante nelle battute 3 e 4" si conta in tick, non in secondi;
* le **luci del grid**, pad per pad, come l'FM-1 le manda;
* quello che la **pagina del Pi** mostrerebbe del pilota e del giardino (la sezione, le fasi delle voci, i cursori).

Ogni riga è stata provata due volte nel simulatore: con i suoi gesti deve risultare a posto, e **senza il suo gesto
deve risultare non a posto**. Così una riga non può dire "a posto" guardando una cosa che succede comunque.

## Il pilota e il giardino dentro la prova

Fino alla 0.46.1 durante la prova il programma del grid era fermo, e con lui il pilota e il giardino. Adesso la prova
li fa girare lei, con lo stesso codice del bridge: preme i pad della vista REGIA sui Launchpad finti, fa quello che
faresti tu sulla pagina (Acceso, i cursori, Riavvia il grid) e risponde all'FM-1 quando BEAT o COOK chiedono i pattern
del Pi.

**Il tuo humus e i tuoi cursori non vengono toccati.** Il giardino della prova lavora in una cartella a parte, che
alla fine viene buttata. I pattern del Pi che la prova usa sono quelli di fabbrica: i tuoi salvati non vengono letti.

**I dadi del giardino.** Il giardino tira i dadi: una sera non è mai uguale a un'altra. Per una prova scritta è un
problema, perché la riga dice "due battute dopo il pattern nuovo è nel P2" e una sera su dieci il giardino non ha
ancora niente da dare. Nella prova i dadi partono sempre dallo stesso numero, e il giardino fa ogni volta le stesse
mosse. Se sul tuo Pi le fa in un altro ordine (basta un messaggio arrivato un attimo prima), il rapporto lo dice
accanto alle righe di quella sessione: prima di credere a un NON a posto, rifai la prova.

## Una correzione al giardino

L'ha trovata la riga 0.44/5 del foglio, quella di INDIETRO.

Dai una traccia al giardino, lui ci mette un pattern nuovo, e tu lo rimandi indietro con INDIETRO (o lanciando a mano
il pattern di prima). Il giardino deve ricordarselo: quel pattern non è un seme e non te lo ripropone più. Circa una
volta su sette non andava così. Se in quel momento il giardino stava già pensando di far tornare proprio il tuo pattern
di prima, prendeva il ritorno per una mossa sua: il pattern che avevi rifiutato **finiva nell'humus come seme** e
poteva tornarti, cambiato, più avanti.

Adesso un ritorno è del giardino solo quando è in coda (l'ultima battuta della frase). Prima di allora, se il pattern
di prima torna al suo posto sotto una voce giovane, sei stato tu. All'orecchio in quel momento non cambia niente.

## Le righe che restano a te

37 righe su 142, più il set intero (18) e l'installazione (9).

| perché | le righe |
| --- | --- |
| cavi e Launchpad veri | 0.33/1, 0.33/2, 0.42/7 |
| SAVE in uno slot, spegnere e riaccendere | 0.33/5, 0.41.0/6, 0.46/9, 0.46.1/7, 0.46.1/8 |
| progetti tuoi di prima | 0.37/3, 0.38/7, 0.40/7 |
| il tablet vero | 0.34/7, 0.34/8 |
| l'editor del Pi, Dal vivo | 0.36/8, 0.36/9, 0.36/10, 0.44/1 |
| conta il tuo orecchio | 0.37.2/1-7 (il vocabolario), 0.38/6, 0.45/1, 0.45/3 |
| la pagina PATTERN SUL PI | 0.37.2/8 |
| una riga intera dello schermo | 0.39/4, 0.40/6 |
| l'installatore che vede l'FM-1 | 0.41.1/1 |
| il set salvato in scene e canzone, la Memoria al massimo, tante tracce piene | 0.46/6, 0.46/7, 0.46/8, 0.46/10, 0.46/11 |

La 0.41.1/2 è già fatta (il 15 dicembre).

## Una cosa che ho visto e non ho toccato

Dopo un FINE del pilota, SAVE + bianco 16 salva le scene e la canzone (`SET SAVED: 5 SCENES AND THE SONG`), ma **la
frase del FINE non è nella canzone**: la canzone finisce con la frase prima. È così dalla 0.44. Dimmi se la vuoi
dentro.

## Per chi guarda il codice

* `tests/sagga_foglio.py`: le righe come sessioni scritte (i gesti, le sonde, i controlli come dati nel piano).
  `tools/hwtest/sagga_righe.py` le guarda, sul Pi e nel confronto.
* `tools/hub/sagga_banco.py`: il progetto di una sessione importato prima del GO; `Regia`, il regista del bridge con
  il pilota, il giardino e i pattern del Pi dentro la prova; `--foglio`.
* `tests/host.c` (il simulatore, non il firmware): si può suonare dal vivo, un comando alla volta
  (`tests/sagga_vivo.py`). Serve a provare il programma del Pi contro il firmware vero senza l'FM-1.
* `tools/sagga_giardino.py --seed N`: i dadi del giardino. Il bridge non lo usa mai.
* `tools/giardino/giardino.py`: la correzione qui sopra.
* I test: `tests/sagga_foglio_tests.py` (ogni riga a posto, e non a posto senza il suo gesto), nella suite.
