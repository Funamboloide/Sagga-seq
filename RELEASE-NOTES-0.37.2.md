# SAGGA SEQ 0.37.2

Solo il Pi, e una cosa sola: **il vocabolario del live**. Sono 50 pattern scritti a mano per il set del 29 dicembre:
il basso dub, lo skank, la cascara, la güira e la tambora, il footwork, il balani, gli arpeggi e gli hook hyperpop.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.37.2.zip` | da installare, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.37.1: un firmware 0.37.2 non esiste |

I progetti non cambiano.

## Dove sono

Il vocabolario sta nel Pi, e i suoi pattern sono **i primi del Pi** della loro parte. Sull'FM-1 quindi vengono subito
dopo le sue varianti: la #13 di una parte che sull'FM-1 ne ha 12, la #7 di una che ne ha 6.

| genere | parte | cosa | sull'FM-1 | nel set |
| --- | --- | --- | --- | --- |
| DUB TECHNO | BASS | il basso dub: uno e la risalita, one drop, rockers, il sub che scende, il tumbao, il tresillo | #13-#18 | traccia 6 |
| DUB TECHNO | CHORD | lo skank: in levare, sul 2 e sul 4, il bubble, con lo spazio per l'eco, il sus, l'accordo lungo | #13-#18 | traccia 9 |
| REGGAETON | CONGA | la cascara: 3-2, 2-3, lenta, con le note fantasma, con il tresillo, che si sfalda | #13-#18 | traccia 4 |
| MERENGUE | HAT | la güira: in levare, a metà, con i silenzi, sul break | #13-#16 | traccia 3 |
| MERENGUE | PERC | la tambora: a metà, sui levare, rullata, con il vuoto | #13-#16 | traccia 4 |
| FOOTWORK | KICK | la cassa: 3-3-2, il giro, spezzata, tre contro quattro | #13-#16 | traccia 1 |
| FOOTWORK | SUB | l'808: sul 3-3-2, lungo, tre contro quattro, con il silenzio | #13-#16 | traccia 7 |
| BALANI | PERC | il djembe: tre contro quattro, sui levare, la chiamata | #13-#15 | traccia 4 |
| BALANI | BALAFON | il balafon: pentatonico, in tre, con i buchi, che sale | #13-#16 | traccia 8 |
| JUNGLE | ARP | gli arpeggi hyperpop: la scaletta, i salti d'ottava, lo stutter, le campane, la salita, in tre | #7-#12 | traccia 11 |
| DNB | LEAD | gli hook hyperpop, che la voce in Caramello canta: tre note, la salita, in levare | #7-#9 | traccia 8 |

Tutti sono di due battute, 32 sedicesimi, come la libreria dell'FM-1. Le linee e gli accordi sono scritti in minore.

## Come si trovano dal vivo

* **SEQ + ALG** oltre l'ultima variante dell'FM-1: lo schermo dice `#13/12+PI`. Poi SEQ + bianco 10 (BEAT) la carica, e
  BEAT di nuovo carica la successiva.
* **BEAT** premuto più volte arriva lì da solo: dopo l'ultima dell'FM-1 viene il primo del vocabolario.
* **COOK** cammina dall'ultima variante dell'FM-1 verso il primo del vocabolario.
* **BEAT carica la parte del ruolo della traccia**, e lo schermo la dice. In REGGAETON la traccia 4 vuota prende il
  nome CONGA: per questo la cascara è nella CONGA. Nel finale, per la tambora e il djembe, alla traccia 4 serve il
  ruolo PERC (HOME 4 K2), oppure SEQ + SEL sulla parte PERC prima di BEAT.
* **Nelle batterie il pattern è il ritmo.** La nota della traccia non cambia (dalla 0.33 è così): il suono lo fa lo
  strumento sul suo canale.

## I tuoi pattern

Se in un genere avevi salvato dei pattern tuoi (SEQ + SAVE), al primo avvio della 0.37.2 il Pi mette il vocabolario
anche nel tuo file di quel genere, una volta: in cima, prima dei pattern di serie, chiuso da una riga che comincia con
`# 0.37.2:`. **I tuoi pattern restano**, nello stesso ordine. Sull'FM-1 però il loro numero cresce di quanti pattern
del vocabolario ha quella parte: un tuo basso DUB TECHNO che era la #25 diventa la #31. Così i numeri del vocabolario
sono gli stessi per tutti, e sul foglio del live valgono.

Sulla pagina del Pi, **PATTERN SUL PI**, i pattern del vocabolario stanno in cima alla loro parte e si cancellano come
gli altri. I file sono in `patterns/vocabolario/`, uno per genere, con un commento sopra ogni pattern che dice il suo
numero e cosa è.

## Cosa ho provato e cosa no

* **I pattern.** Ognuno è di 32 passi ed è di una parte che l'FM-1 ha in quel genere: se non la avesse, BEAT e COOK
  non arriverebbero mai ai pattern del Pi di quella parte. Nessuno è uguale a una variante che c'era già. Il numero
  scritto nel commento è quello che lo schermo mostra.
* **Il Pi.** I test controllano: il vocabolario viene prima dei pattern di serie, che restano com'erano; entra una volta
  sola nei file tuoi, prima dei tuoi pattern, anche in un file di prima della 0.34; un file che non si legge resta
  com'è; il bridge dà come primo pattern del Pi il primo del vocabolario (per il basso DUB TECHNO: 18 pattern, 6 più 12).
  Tutta la suite passa.
* **Il generatore della libreria** (quello che scrive la libreria dell'FM-1 e i pattern di serie del Pi) l'ho fatto
  girare di nuovo: dà gli stessi file di prima. Il vocabolario sta in una cartella sua, quindi il generatore non lo
  cancella.
* **Non provato:** sul Pi e sull'FM-1 veri, e con le orecchie. I pattern li ho scritti pensando a come suonano, ma non
  li ho potuti sentire. Se uno non funziona, cancellalo dalla pagina o dimmelo e lo cambio.

## Cosa resta

* Il foglio del live (il documento "Il live del 29 — il foglio"): le tre parti, i gesti, le reti di sicurezza e dove
  trovare il vocabolario.
* Prima del 13 dicembre, quando il firmware si ferma: la prova della 0.37.1 sull'FM-1.
* Dopo: le lezioni del manuale e le tabelle dei generi (solo testo).
