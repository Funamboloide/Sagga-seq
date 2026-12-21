# SAGGA SEQ 0.45.1

**Solo il Pi.** Corregge un difetto del giardino della 0.45.0: **l'altalena**. L'FM-1 resta alla 0.45.0.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.45.1.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.45.0.fwsc` | **non cambia**. Se non l'avevi ancora messo: dopo lo zip, dalla pagina del Pi: FIRMWARE |

Dopo l'aggiornamento la pagina del Pi dice `SAGGA HUB 0.45.1`. Lo schermo dell'FM-1 continua a dire
`SAGGA SEQ 0.45.0`, ed è giusto. Se non avevi ancora installato la 0.45.0, salta il suo zip: metti questo e poi il
firmware 0.45.0. I progetti non cambiano. Il giardino e il pilota arrivano spenti, come prima.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri**, e nessuno l'ha ancora ascoltata. Vale quello che dicevano le
note della 0.45.0: è provata nel simulatore, con il firmware vero dell'FM-1 e il lato del Pi che gli parla.

## Il difetto: l'altalena

Nella 0.45.0 una voce del giardino appassisce lungo la sua ultima frase, poi esce. Nelle note avevo scritto che lo fa
«solo se la sua fine è sicura». **Non era vero.** Al confine il giardino contava prima chi entrava (una voce che si
sveglia, un figlio della cassa o del basso, una traccia che germoglia) e solo dopo chi usciva. Al confine si muovono
al massimo due tracce: con tante tracce date al giardino, quando toccava alla voce appassita i due posti erano già
presi. La voce restava, l'FM-1 la riportava a voce piena lungo la frase dopo, e poi appassiva di nuovo. Giù, su, giù.

L'ha trovato chi ha scritto HUMUS, rimisurando la 0.45.0, e mi ha mandato la misura e la correzione. Non ho eseguito
niente del suo pacchetto: l'ho letto, e ho rifatto la misura con il mio banco (serate finte da un'ora, sei generi, il
codice vero del giardino). **I suoi numeri tornano.**

| tracce date al giardino | 0.45.0: voci appassite che poi non escono | 0.45.1 |
| --- | --- | --- |
| 11, frasi di 16 battute | **37 su 100** (2.066 su 5.528) | nessuna (su 3.483) |
| 11, frasi di 4 battute | **38 su 100** (2.163 su 5.676), fino a 13 volte di fila | nessuna (su 3.528) |
| 5 | 10 su 100 (321 su 3.240) | nessuna (su 2.955) |
| 2 | nessuna (su 1.230) | nessuna (su 1.230) |

Con frasi di 4 battute è un tremolo: la stessa voce che scende e risale ogni otto battute.

**Perché non l'avevo visto.** La mia prova controllava proprio questo («ogni frase che porta giù una voce è la sua
ultima»), ma con due sole tracce al giardino, dove il confine non si riempie mai. Adesso lo controlla con undici
tracce, e con sette sul firmware vero.

## La correzione (di chi ha scritto HUMUS)

1. **Al confine esce per primo chi si è sentito appassire.** Solo dopo, se resta posto, entra chi nessuno ha sentito
   arrivare: chi si sveglia, i figli di cassa e basso, quello che germoglia. Quelli aspettano una frase e nessuno se ne
   accorge.
2. **La fine si prenota una frase prima, e solo se al confine c'è posto** dopo quello che è già promesso. Se non c'è,
   la voce vive una frase in più, a voce piena. Chi ha aspettato di più passa per primo.
3. Una voce il cui riposo salta (l'FM-1 lo rifiuta) fa una frase per tornare su, ne suona una intera, e solo dopo
   riappassisce. Prima riappassiva subito.
4. Una proposta chiesta a SAGGA per una traccia vuota nasce quando suona.

## Cosa ho aggiunto io

Il banco di chi ha scritto HUMUS non ha il pilota e non prova i cursori agli estremi. Lì la correzione, così com'era,
aveva dei buchi. Li ho chiusi.

* **Sotto una sezione del pilota le fini si fermavano.** Se una sezione tiene fuori la melodia mentre due voci
  melodiche riposano, l'FM-1 rifiuta di farle entrare. La correzione le contava lo stesso come «promesse» al confine:
  i due posti risultavano sempre presi e non si prenotava più la fine di nessuno. Hat e percussioni restavano fermi
  per tutta la sezione. (Succedeva in parte anche nella 0.45.0, per un altro motivo: i tentativi rifiutati
  occupavano i posti.) Adesso una voce che l'FM-1 ha rifiutato viene richiesta a ogni confine **senza occupare un
  posto**, e non conta fra le promesse. La pagina del Pi dice che aspetta la sezione.
* **Con Respiro a zero una voce poteva non uscire più.** A zero le voci non appassiscono, quindi nessuna fine veniva
  prenotata, e chi doveva uscire a riposare restava in coda dietro le entrate. Adesso chi esce a riposare viene
  prenotato comunque.
* **Una fine prenotata non viene più respinta.** Se al suo confine c'è un imprevisto, si muovono tre tracce invece di
  due, piuttosto che far morire una voce e lasciarla lì. Resta una sola eccezione: l'ultima voce di un gruppo che si
  sente non esce mai.
* **Nessuna voce aspetta per sempre.** Dopo tre rinvii la fine viene prenotata comunque, e quello che era promesso
  aspetta una frase.
* **Una voce che torna resta.** Se la fine di una voce passa mentre non si sente (l'avevi tolta tu, o una sezione
  teneva fuori il suo gruppo) e poi la traccia torna a suonare, la voce rifiorisce. Prima usciva a riposare al primo
  confine dopo il ritorno: nella prova con il pilota l'hat tornava con TENSIONE e al PIENO dopo taceva. Se invece un
  solo o un BREAK la zittisce solo per un momento nella sua ultima frase, la fine resta: ha continuato ad appassire,
  ed esce.
* **Una cassa da cui non può nascere niente non occupa un posto.** Il figlio di cassa, basso e rullante è fra le cose
  «promesse» a un confine. Ma se da quello che suonano non può nascere niente di nuovo (succede all'inizio, con
  l'humus vuoto), il figlio non arriva mai e il posto restava promesso per sempre: le altre voci finivano una alla
  volta invece di due. Adesso non conta. (In quaranta frasi con una cassa così: 28 voci appassiscono ed escono, contro
  19.)

Le misure, tutte con il mio banco:

| | 0.45.0 | la correzione com'era | 0.45.1 |
| --- | --- | --- | --- |
| una sezione di 24 frasi tiene fuori la melodia: quante volte cambiano hat e percussioni (media di 24 serate) | 12,9 | 10,5 | **20,4** |
| ... nella serata peggiore | 1 | 0 (in quattro serate) | 16 |
| Respiro a zero: il pattern più longevo di un lead | 42 frasi | 64 frasi | **9 frasi** |
| ... e di accordi e pad | 26 frasi | 40 frasi | 13 frasi |

## Cosa cambia all'ascolto

Poco, a parte l'altalena. I cursori sono gli stessi e valgono quello che valevano. Con il clima come arriva (12
serate da un'ora, undici tracce al giardino, frasi di 16 battute):

| | hat | percussioni | accordi e pad | lead e arpeggi |
| --- | --- | --- | --- | --- |
| riposi all'ora, per traccia | da 9 a 8,5 | da 12 a 10 | da 7,5 a 8,5 | da 10 a 11,5 |
| frasi in cui tace | dal 9 all'8 % | dall'11 al 9 % | dal 16 al 17 % | dal 30 al 33 % |
| il pattern più longevo | da 13 a 9 frasi | da 12 a 8 | da 24 a 13 | da 25 a 9 |

Cassa, rullante e basso restano come erano: non riposano e non appassiscono. I pattern più longevi si accorciano
perché nella 0.45.0 erano le voci in altalena: appassivano, restavano, e intanto il loro pattern continuava.

**Con i cursori all'estremo** (Acqua a zero, Riposo al massimo, undici tracce) la differenza è grande, ed è giusto
saperlo. Nella 0.45.0 i lead tacevano in 17 frasi su 100, ma solo perché restavano in altalena: un loro pattern
arrivava a suonare 60 frasi di fila. Adesso tacciono in 53 frasi su 100, che è quello che quei due cursori chiedono
(vite brevi, riposi lunghi): i riposi sono quasi tre volte più numerosi e durano più o meno come prima (sei frasi in
media), e un loro pattern non suona più di 11 frasi. In cambio cassa, basso e rullante cambiano più di rado: quando i
due posti del confine non bastano, passano prima le voci che devono uscire.

## I punti che chi ha scritto HUMUS ha lasciato aperti

* **Dove l'FM-1 mette la proposta chiesta dal Pi.** Temeva che potesse finire nel pattern che la traccia vuota ha
  già sotto. Ho guardato il firmware: la proposta va sempre in un pattern *diverso* da quello della traccia, quindi
  sull'FM-1 vero il caso non c'è. La sua riga di sicurezza resta, non costa niente.
* **Quanto piccola nasce una voce.** Da decidere dopo aver ascoltato. Il cursore Respiro c'è per questo.
* **Gli otto pattern di una traccia finiscono.** È vero, e non l'ho toccato. Con frasi di 16 battute l'ultimo
  pattern nuovo arriva fra il minuto 16 (percussioni) e il 43 (cassa, accordi); con frasi di 4 battute fra il minuto
  4 e il 13. Dopo tornano i pattern che la traccia ha già. Per un set lungo serve il Ricicla che sceglie cosa
  sostituire: è la prossima cosa che vale la pena fare.
* **Con undici tracce il confine è quasi sempre pieno** (due mosse a 84 confini su 100). Non è un errore: è il tetto
  di due mosse per confine che detta il passo. Chi dà al giardino tutta la banda può portare `insieme` a 3 in
  `giardino.json` (sul banco: nessuna voce appassisce a vuoto nemmeno così, e i confini pieni scendono a 39 su 100).

## Cosa è stato provato

* **Il giardino: 205 controlli** (erano 176). Una prova nuova con undici tracce al giardino: 300 frasi, nessuna
  voce appassisce a vuoto, mai più di due mosse a confine, nessuna voce dimenticata; Respiro a zero; la sezione del
  pilota con due voci a riposo; un riposo rifiutato; un figlio rifiutato una volta; la voce tolta a mano che torna; il
  solo nell'ultima frase; la cassa senza figli. La prova fallisce sul giardino della 0.45.0 e sulla correzione
  com'era. Poi ho tolto una alla volta dodici regole dal giardino corretto: ogni volta la prova se ne accorge. (Una
  tredicesima riga è una doppia sicurezza: toglierla non cambia niente, e resta.)
* **Con il firmware vero nel simulatore**, una prova nuova: sette tracce al giardino, venti frasi di 4 battute, ogni
  confine pieno. Letta sulla scia dell'FM-1: con il giardino della 0.45.0, 23 frasi portano giù una voce e **10 a
  vuoto** (le percussioni una frase sì e una no); con la 0.45.1, 14 frasi e **nessuna a vuoto**. Le altre sei prove
  con il firmware vero passano come prima; in quella del pilota l'hat che torna con il PIENO adesso resta.
* **Tutta la suite** passa: il firmware nel simulatore (2.152 controlli), il bridge, la pagina del Pi (303
  controlli), il pilota, Zynthian, il nucleo. Il firmware non è cambiato di una riga.

**Non provato**: niente sull'FM-1, sul Pi e sul grid veri; come suona. Dalla 0.41.1 niente ha girato sullo strumento.

## La prova a mano

Vale quella delle note della 0.45.0 (`docs/storia/RELEASE-NOTES-0.45.0.md`), con il punto 1 così: installa lo zip
0.45.1, poi il firmware 0.45.0. E un punto in più, dopo il 5:

* **5 bis. L'altalena.** Dai al giardino sei o sette tracce (seconda riga della REGIA) e ascolta per una decina di
  frasi. Una voce che si assottiglia, al confine dopo deve uscire o cambiare pattern. Se la senti tornare su uguale a
  prima, dimmelo: è il difetto che questa versione toglie.

## Per tornare indietro

`sagga-hub-0.45.0.zip`. L'FM-1 non va toccato. `giardino.json` e l'humus restano quelli che sono in tutte e due le
direzioni.

## Cosa resta

* La prova a mano, sull'FM-1 vero. Le soglie vanno ascoltate.
* Il **Ricicla che sceglie** (il pattern meno amato invece del più vecchio): vedi sopra.
* Le altre idee non fatte: un solo FINE al posto dei due, un gesto «Innesta» sulla pagina.
* Le prove a mano ancora aperte della 0.41.
