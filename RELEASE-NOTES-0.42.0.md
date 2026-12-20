# SAGGA SEQ 0.42.0

Solo il Pi, e una cosa sola: **il pilota**. Il bridge del grid guida da solo la forma del brano, frase dopo frase, per
i minuti che scegli. È l'idea più bella di HUMUS, il firmware gemello che mi hai fatto confrontare: il suo ARCO.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.42.0.zip` | da installare, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.41.1: un firmware 0.42.0 non esiste |

I progetti non cambiano. **Il pilota arriva spento**: finché non lo accendi, il Pi fa esattamente quello che faceva
la 0.41.1.

**Il pilota non l'ho provato sull'FM-1, sul Pi e sul grid veri.** L'ho provato nel simulatore, con il firmware vero
dell'FM-1 (la 0.41.1) che risponde ai suoi comandi. Prima di usarlo al live fai la prova di dieci minuti che trovi [in
fondo](#la-prova-a-mano-prima-del-29).

## Cosa fa

Per il tempo che scegli (5, 10, 15, 20, 30 o 60 minuti) il pilota decide la sezione di ogni frase:

| sezione | cosa suona | come arriva |
| --- | --- | --- |
| **ESSENZIALE** | batteria e basso, energia 35 | l'inizio e la fine |
| **PIENO** | tutto | con un DROP (il fill, le tracce uscite rientrano, energia 85); quando finisce, un FILL |
| **RESPIRO** | solo le melodiche (niente cassa, niente basso), energia 40 | lo stacco |
| **TENSIONE** | batteria e melodiche (il basso fuori), energia 60 | con un RISER: il rullante rulla, l'energia sale nelle ultime battute; dopo viene sempre PIENO |
| **FINE** | solo le melodiche, energia 0 | a fine frase il trasporto si ferma |

L'arco è quello di HUMUS: due frasi ESSENZIALE, due PIENO, poi giri di RESPIRO, TENSIONE e tre PIENO finché c'è tempo,
e alla fine ESSENZIALE e FINE. A 128 BPM con le frasi di 16 battute, 5 minuti sono 10 frasi:

`ESSENZIALE 2, PIENO 2, RESPIRO 1, TENSIONE 1, PIENO 2, ESSENZIALE 1, FINE 1`

e 20 minuti sono 40 frasi, con sei giri in mezzo. Le frasi sono quelle delle MOSSE (16 battute, oppure 4 o 8: GLO 3
K2). I minuti diventano frasi al tempo che il Pi sente; mentre suona l'inizio li riconta, se hai cambiato il tempo dopo
la partenza.

**Il firmware dell'FM-1 non si tocca.** Il pilota suona l'FM-1 con i comandi remoti che ha già: i solo dei gruppi
(batteria, bassi, melodiche: gli stessi tasti di SAGGA Mutes), le mosse del viaggio (FILL, RISER, DROP), l'energia e
STOP a fine battuta. Quindi **i ruoli delle tracce restano quelli che abbiamo deciso**: il pilota sceglie solo quali
gruppi suonano.

## Come si accende

1. Pagina del Pi: **AGGIORNA IL PI** con `sagga-hub-0.42.0.zip`. In alto: `SAGGA HUB 0.42.0`.
2. Pagina del Pi, riquadro **IL PILOTA**: **Acceso**. Il grid si spegne un paio di secondi e riparte; il riquadro dice
   **pronto**.
3. FM-1: il REMOTE su **13 + 14** (SAVE + K2). Il profilo PALCO lo mette da solo; con FULL o SEMPLICE guarda SAVE + K2.
   Con il REMOTE su 14 e basta il pilota manda i comandi ma l'FM-1 non li prende (passa solo l'energia).
4. Grid: il **tasto 5** (quello di PERF) fa PERF, SONG, MOSSE e adesso anche **REGIA**. La prima riga è del pilota; le
   altre sette sono quelle delle MOSSE, a portata di mano. La legenda del grid ha la pagina nuova (pagina 10).

## Il grid: vista REGIA, prima riga

| pad | |
| --- | --- |
| **1** | acceso / spento. Rosso: acceso e in attesa (del PLAY, o della frase da cui parte). Quando lo spegni nessun solo resta |
| **2-7** | quanto dura: 5, 10, 15, 20 (di partenza), 30, 60 minuti. Toccato mentre guida: da adesso |
| 8 | niente |
| **9-13** | ESSENZIALE, PIENO, RESPIRO, TENSIONE, FINE: acceso quello che suona, rosso quello che arriva. Un tocco: quella sezione alla frase dopo, poi il piano va avanti. TENSIONE porta sempre a PIENO, FINE chiude il brano |
| **14-16** | dove è l'arco: l'inizio, il corpo, la fine |

* **Acceso con l'FM-1 fermo**: la prima sezione è subito pronta (premi PLAY e parte con batteria e basso).
* **Acceso mentre suona**: parte dalla frase dopo.
* **STOP a metà**: il pilota aspetta; al PLAY quella frase ricomincia.
* **Una sezione toccata nell'ultima battuta della frase** vale per la frase dopo ancora: quella che arriva è già
  preparata.
* **Con il pilota spento** i tasti 9-13 funzionano lo stesso: la sezione toccata resta finché ne tocchi un'altra.

## Il tempo giusto

Le mosse e l'energia partono all'inizio dell'ultima battuta della frase, così il DROP e il FILL riempiono proprio quella
battuta e scattano sul confine. Questo vale con **MOVES AT** sulla frase (come arriva) o su ogni battuta; su ogni battito
le mosse arriverebbero fino a una battuta prima. I solo invece l'FM-1 li cambia subito, senza aspettare la battuta:
il pilota li manda 40 millesimi prima del primo battito della frase nuova, calcolando il momento dalle battute che sente.

## Quello che fai tu

**Ogni tuo gesto resta fino al prossimo cambio di sezione del pilota**: un mute, un solo dal tablet, una mossa, la
manopola dell'energia. Al cambio di sezione il pilota rimette i suoi solo e la sua energia.

## Se qualcosa va storto

* **Il bridge riparte** (un cavo di un Launchpad, la pagina del Pi): il pilota tiene il suo stato e riprende dove è
  l'FM-1, contando le frasi passate e rimandando i suoi solo.
* **Un errore del pilota** non ferma il bridge: il pilota si spegne da solo e toglie i solo, il grid e l'FM-1 vanno
  avanti. Il riquadro IL PILOTA dice **fermo per un errore**: Riavvia il grid.
* **Spento dalla pagina del Pi**: il bridge riparte senza pilota, toglie i solo che aveva messo e spegne la prima riga
  della vista REGIA. La vista REGIA resta nel giro finché non spegni l'FM-1.

## Cosa ho provato e cosa no

* **Il piano.** L'arco per ogni durata, i minuti cambiati a metà (contano da adesso, anche la frase già preparata), le
  sezioni toccate (alla frase dopo, o a quella dopo ancora nell'ultima battuta), TENSIONE che porta a PIENO, FINE che
  chiude.
* **I tempi**, con un orologio finto: i solo 40 ms prima del confine, le mosse all'inizio dell'ultima battuta, STOP a
  fine frase in FINE e poi più nessun solo; lo STOP a metà (2,5 battute senza battute), il PLAY che rifà la frase.
* **Il bridge che riparte**: due frasi passate mentre non c'era (il piano va avanti di due, i solo rimandati), l'FM-1
  fermo a metà brano (al PLAY i solo rimandati), lo STOP già chiesto in FINE (il brano finisce lo stesso), una battuta
  persa (la sezione arriva in ritardo, sul confine, con la sua energia).
* **Nel bridge**: si carica solo con `pilota.txt` acceso (o `--pilota`), il suo saluto all'FM-1, uno STATO e un tasto
  della REGIA che arrivano e i comandi che tornano, quello che la pagina vede; un errore del pilota che non ferma il
  bridge; spento, i solo tolti una volta sola.
* **La pagina del Pi**: Acceso e Spento, la scelta scritta con i progetti, il bridge che riparte, cosa dice il riquadro;
  lo zip ha il pilota e `install_hub.sh` lo installa accanto al bridge.
* **Con il firmware vero dell'FM-1**, nel simulatore: un brano di sei frasi da 4 battute (ESSENZIALE, PIENO,
  RESPIRO, TENSIONE, PIENO, FINE) con sette tracce. In ogni frase suonano i canali giusti (batteria e basso; tutto;
  solo le melodiche; batteria e melodiche; tutto; solo le melodiche), l'energia va dove deve (35, 85, 40, 60, 85, 0),
  il RISER fa rullare il rullante nelle ultime battute di TENSIONE, e dopo FINE non suona più niente.
* Tutta la suite passa.
* **Non provato:** sull'FM-1, sul Pi e sul grid veri, e con le orecchie. In particolare non ho visto i tempi veri dei
  solo sul Pi (il simulatore li prende al millisecondo; il Pi ha l'USB e il suo carico), né il pilota con i tuoi dodici
  canali del set.

## La prova a mano prima del 29

Dieci minuti, con l'FM-1, il Pi e il grid come al live, frasi da 4 battute per fare prima:

1. Pagina del Pi: AGGIORNA IL PI (`sagga-hub-0.42.0.zip`), poi IL PILOTA → **Acceso**. Il riquadro dice **pronto**.
2. FM-1: REMOTE 13 + 14 (SAVE + K2). Sulle MOSSE la frase di **4 battute** (GLO 3 K2).
3. Grid: tasto 5 quattro volte, fino a REGIA. Prima riga: il **5 minuti** (pad 2), poi il **pad 1**: diventa rosso, il pad 9
   (ESSENZIALE) si accende.
4. **PLAY**. Ascolta: prime due frasi solo batteria e basso; alla terza tutto entra con il DROP; poi RESPIRO (niente
   cassa e niente basso), TENSIONE (il rullante rulla alla fine), PIENO con il DROP. Sul grid il pad della sezione che
   suona è acceso e quello che arriva è rosso; sulla pagina del Pi il riquadro dice `guida`, la frase e la sezione.
5. Tocca il **pad 13 (FINE)**: alla frase dopo restano le melodiche, l'energia scende, e a fine frase l'FM-1 si ferma
   da solo. Il pad 1 si spegne. Premi PLAY: tutto suona come sempre, senza solo.
6. Riaccendi il pilota con l'FM-1 che suona (pad 1): parte alla frase dopo. Spegnilo a metà (pad 1): tutte le tracce
   tornano subito.
7. Pagina del Pi: IL PILOTA → **Spento**. Il grid riparte, la prima riga della REGIA è spenta, l'FM-1 suona tutto.

Se un passo non va come scritto, scrivimi cosa hai visto e sentito (e se puoi `journalctl -u sagga-grid-bridge -e` dal
Pi: le righe che cominciano con `pilot:` dicono cosa ha fatto).

## Cosa resta

* La prova a mano qui sopra, sull'FM-1 vero.
* La prova della 0.41 che aspettava (un pattern che aspetta e poi entra), se non l'hai ancora fatta.
* Il manuale: il capitolo «La 0.42: il pilota».
