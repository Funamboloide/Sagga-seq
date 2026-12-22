# SAGGA SEQ 0.46.0

L'FM-1 e il Pi. Una cosa sola: **la memoria del viaggio**. Gli otto pattern per traccia non fermano più il giardino.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.46.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.46.0.fwsc` | dopo, dalla pagina del Pi: FIRMWARE |

**Conviene metterli tutti e due.** Con il Pi alla 0.46 e l'FM-1 ancora alla 0.45 il giardino va come nella 0.45.1:
a traccia piena non scrive niente di nuovo, e la pagina del Pi lo dice. Con l'FM-1 alla 0.46 e il Pi più vecchio è
tutto come prima; solo se sul Pi vecchio avevi acceso Ricicla, l'FM-1 nuovo lo fa nel modo nuovo, tenendo 32 frasi.
I progetti non cambiano: niente di questa versione sta nel progetto. Il giardino e il pilota
arrivano **spenti**, come sempre. Dentro c'è anche la correzione della 0.45.1 (l'altalena).

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri**, e nessuno l'ha ancora ascoltata. L'ho provata nel simulatore,
con il firmware vero dell'FM-1 e il lato del Pi che gli parla.

## Il problema

Un progetto ha otto pattern per traccia. Fino alla 0.45 il giardino scriveva solo dove non aveva suonato niente: un
pattern vuoto, o uno suo mai sentito. Alla settima nascita la traccia era piena, e da quel momento il giardino faceva
solo **tornare** i pattern che la traccia aveva già.

Misurato su serate finte da un'ora, con undici tracce al giardino:

| | cassa | rullante | hat | percussioni | basso | accordi e pad | lead e arpeggi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ultimo pattern nuovo, frasi di 16 battute | minuto 43 | 26 | 22 | 16 | 35 | 43 | 30 |
| ultimo pattern nuovo, frasi di 4 battute | minuto 11 | 7 | 6 | 4 | 9 | 16 | 7 |

Dopo, per il resto della serata, sempre gli stessi otto.

C'era già un tasto, **Ricicla**, che faceva riscrivere al giardino il più vecchio dei suoi. Ma aveva un difetto
serio, e per questo arrivava spento: non lo diceva alla **scia**. Le frasi vecchie della scia puntavano ancora a quel
pattern, che intanto era diventato un altro. INDIETRO ti riportava a una frase che non era quella che avevi sentito,
e SALVA VIAGGIO salvava una canzone con dentro pattern sbagliati.

## Cosa fa adesso

Una traccia piena **continua a ricevere pattern nuovi**. Lo decide l'FM-1, che è l'unico a sapere tutto (cosa suona,
cosa c'è in coda, la scia, le scene). Il pattern nuovo prende il posto di **uno del giardino**:

* **mai uno tuo**: scritto, cambiato o raccolto da te;
* mai quello che suona, mai uno che aspetta in coda;
* mai uno che **una scena del progetto usa**. Quindi quello che salvi con SALVA VIAGGIO, o in una scena, resta com'era
  anche se il giardino va avanti;
* mai uno che si è sentito nelle **ultime frasi**. Quante, lo dici tu con il cursore **Memoria**;
* e fra quelli che restano, **quello che non si sente da più tempo**.

Poi **la scia dimentica** le frasi che avevano quel pattern. Così la scia contiene solo frasi che si possono ancora
risuonare identiche: INDIETRO e SALVA VIAGGIO ti ridanno sempre quello che hai sentito. Lo schermo dell'FM-1 lo dice:
`GARDEN: T3 P4 SOWN, THE TRAIL KEEPS 37`.

Quello che lascia il posto **non è perso per il giardino**: era finito, quindi è un seme dell'humus e può rinascere.

Se nessun pattern può lasciare il posto (la Memoria li protegge tutti, o le scene), il giardino non scrive niente e fa
tornare un pattern che la traccia ha, come prima.

## Il cursore Memoria

Sta con gli altri cursori del clima, sulla pagina del Pi, nel riquadro del giardino. Vale subito e resta salvato.
Dice **quante frasi del viaggio restano intere**: da 0 a 64, di partenza **32**. Accanto al cursore le vedi in frasi e
in battute. **Al massimo dice `tutto`**: il giardino non scrive mai sopra un pattern che ha suonato, come nella 0.45.

Ho scelto 32 perché è quante scene può avere una canzone di SALVA VIAGGIO. Sotto i cursori il riquadro dice quante
frasi ricorda la scia dell'FM-1 in quel momento, e quanti pattern del giardino hanno lasciato il posto a uno nuovo.

Il tasto **Ricicla** non c'è più: lo sostituisce Memoria.

Cosa cambia muovendolo (undici tracce al giardino, clima come arriva, frasi di 16 battute, un'ora):

| Memoria | frasi intere garantite | pattern nuovi all'ora: hat / percussioni | la scia ricorda (di solito) |
| --- | --- | --- | --- |
| 25 % | 16 | 17 / 21 | 35 frasi |
| **50 %** | **32** | **17,5 / 19** | **38 frasi** (mai meno di 33) |
| 75 % | 48 | 11 / 8 | 54 frasi |
| 95 % | 60 | 8 / 7 | 65 frasi |
| 100 % | tutto | 7 / 7, poi basta | tutta la serata (128 frasi al massimo) |

Più memoria, meno invenzione: è lo scambio vero, e adesso lo decidi tu.

## I numeri

Dodici serate finte da un'ora, undici tracce al giardino, clima come arriva, Memoria a 32 frasi:

| | cassa | rullante | hat | percussioni | basso | accordi e pad | lead e arpeggi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pattern nuovi in un'ora, **prima** | 7 | 7 | 7 | 7 | 7 | 6 | 7 |
| pattern nuovi in un'ora, **adesso** (frasi di 16) | 9 | 14 | 17,5 | 19 | 11 | 7,5 | 12 |
| ... con frasi di 4 battute | 34 | 56 | 68 | 70 | 43 | 27 | 48 |
| ultimo pattern nuovo, **adesso** | minuto 58 | 57 | 58 | 58 | 56 | 51 | 57 |

La scia, nella seconda metà della serata, ricorda da 33 a 46 frasi (di solito 38). Con frasi di 16 battute sono da 17
a 24 minuti; con frasi di 4 battute da 4 a 6 minuti. È la canzone che SALVA VIAGGIO può salvare in quel momento.

La correzione della 0.45.1 tiene anche così: su dodici serate nessuna voce appassisce a vuoto (1.165 volte con frasi
di 16 battute, 2.349 con frasi di 4).

## Cosa vuol dire per te

* **Per salvare una canzone**: SALVA VIAGGIO quando l'hai suonata. Salva le frasi che la scia ricorda, vere. Da quel
  momento i pattern di quelle scene sono protetti.
* **Per tenere un pattern** che ti piace: **Raccogli** sulla pagina del Pi. Diventa tuo, il giardino non lo tocca più.
* **Per tenere tutta la serata** nel progetto, come prima: Memoria al massimo.
* Dopo un SALVA VIAGGIO le scene tengono molti pattern, e su quelle tracce il giardino può tornare a far girare quelli
  che ha. È giusto così: un progetto è una canzone. Per continuare a inventare, salva il progetto e passa a un
  progetto nuovo, oppure svuota qualche pattern su quelle tracce: un pattern vuoto è sempre un posto per il giardino.
* Un progetto **caricato** è tutto tuo: i suoi pattern il giardino non li sostituisce mai, scrive solo in quelli
  vuoti. La Memoria lavora sui pattern che il giardino ha scritto da quando hai aperto il progetto.

## Cosa cambia nell'FM-1

Poco, e solo per il giardino. Suonato a mano, senza il Pi, l'FM-1 è quello della 0.45.

* La scelta del posto per il pattern del giardino (`rg_slot_for`): prima il primo del giro, adesso quello sentito da
  più tempo, con le protezioni scritte sopra.
* La scia che dimentica le frasi con il pattern sostituito.
* È il **protocollo 5** del regista: il messaggio che porta un pattern del giardino dice quante frasi restano intere
  (SysEx 33 con P da 64 a 125), e STATO dice quante frasi ha la scia. La tabella è in `docs/SAGGA-SEQ.md`.
* Il formato dei progetti non cambia, e la memoria dei progetti nemmeno: la scia è quella di prima.

## Cosa è stato provato

* **Il firmware nel simulatore**: una prova nuova, dieci controlli. Una traccia si riempie con sette pattern del
  giardino; il nuovo prende il posto di quello sentito da più tempo, non del primo del giro; la Memoria protegge; la
  scia dimentica le frasi giuste; SALVA VIAGGIO fa le scene di quello che resta; un pattern in una scena non viene
  toccato. Ho tolto una alla volta le cinque regole nuove dal firmware: ogni volta la prova fallisce.
* **Con il firmware vero e il lato del Pi insieme**: una serata di cento battute, l'hat con tre posti per il
  giardino. Nove pattern scritti, sei al posto di uno vecchio. Alla fine ogni frase che la scia ricorda contiene, per
  l'hat, esattamente i colpi che si sono sentiti in quella frase, e SALVA VIAGGIO ne fa le scene. Con un firmware la
  cui scia non dimentica, questa prova fallisce (è il difetto del vecchio Ricicla).
* **La mente del giardino**: 19 controlli nuovi. Undici tracce per 150 frasi: 90 pattern sostituiti, mai uno sentito
  nelle ultime 32 frasi, la scia vera a ogni confine; Memoria al massimo, a zero, con cinque pattern tuoi su otto, con
  le scene, con un FM-1 della 0.45.
* **Il nucleo** (la scia): dieci controlli nuovi. **Il bridge**: 478 controlli. **La pagina del Pi**: 309, con il
  cursore nuovo provato nel suo script.
* **Le mani a caso**: il test che preme tasti e manda messaggi a caso adesso manda anche i messaggi nuovi del
  giardino. 400 sessioni con i controlli di memoria accesi, nessun errore. Anche tutta la prova del firmware è
  passata con i controlli di memoria accesi.
* **Tutta la suite** passa.

**Non provato**: niente sull'FM-1, sul Pi e sul grid veri; come suona. Dalla 0.41.1 niente ha girato sullo strumento.

## La prova a mano

Vale quella delle note della 0.45.0 (`docs/storia/RELEASE-NOTES-0.45.0.md`), con i file della 0.46.0. In più:

1. Lo schermo dell'FM-1 dice `SAGGA SEQ 0.46.0`, la pagina del Pi `SAGGA HUB 0.46.0`. Nel riquadro del giardino c'è il
   cursore **Memoria** e non c'è più il tasto Ricicla.
2. **La traccia piena.** Frasi di 4 battute, Acqua a zero e **Memoria al 25 %**. Dai al giardino l'hat e lascialo
   andare una decina di minuti. Dopo la settima nascita devono continuare ad arrivare pattern nuovi, e lo schermo
   ogni tanto dice `GARDEN: T3 P4 SOWN, THE TRAIL KEEPS ...`. I tuoi pattern su quella traccia devono restare come li
   hai scritti. *(Corretto il 22 dicembre. Prima qui c'era scritto di lasciare la Memoria com'è, a 32 frasi: con
   l'Acqua a zero i posti si liberano di rado, e potevi aspettare venti minuti senza vedere niente. È un difetto della
   0.46.0, corretto nella 0.46.1: lì la prova riesce anche con la Memoria a 32 frasi.)*
3. **La scia è vera.** Dopo quei dieci minuti fai INDIETRO di qualche frase: devi risentire quello che c'era. Poi
   SALVA VIAGGIO, e suona la canzone: è quello che hai sentito nelle ultime frasi?
4. **Quello che salvi resta.** Dopo SALVA VIAGGIO lascia andare il giardino ancora qualche minuto e risuona la
   canzone: deve essere uguale.
5. **Memoria al massimo**: dopo la settima nascita su una traccia il giardino fa solo tornare i pattern che ha.
6. **Il tempo.** Con il giardino che scrive su tracce piene, la cassa resta a tempo? Nessuna nota persa?

Se qualcosa non va, dimmi il numero del punto e cosa hai sentito o visto.

## Se avevi la 0.45

* `giardino.json` ha una parola in più, `memoria` (da 0 a 1: 0.5 sono 32 frasi; 1 è tutto). La scrive il cursore.
* Se nel file c'era `"ricicla": 0` scritto dal tasto della 0.44, vuol dire ancora «non scrivere mai sopra»: Memoria
  parte dal massimo, finché non muovi il cursore.
* L'humus resta quello che è.

## Per tornare indietro

`sagga-0.45.0.fwsc` e `sagga-hub-0.45.1.zip`. I progetti non cambiano in nessuna direzione. Senza tornare indietro:
**Memoria al massimo** ti ridà il giardino della 0.45.

## I numeri della build

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.45.0 | 0.46.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 523.820 byte | **524.400 byte** | 581.564 |
| la RAM fissa | 92.496 byte | **92.496 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.884 byte | **342.884 byte** | 344.064 |

* Il firmware cresce di 580 byte: la scelta del posto, la scia che dimentica, il messaggio nuovo dello schermo.
* RAM e pool non cambiano di un byte: la memoria del viaggio usa la scia che c'era già. Nel pool restano liberi
  1.180 byte, come prima.
* Il pacchetto è `sagga-0.46.0.fwsc`, 610.272 byte, identità `FM-1_996`. L'ho aperto: dentro ci sono la scritta
  `0.46.0` e il messaggio nuovo (`THE TRAIL KEEPS`).

## Cosa resta

* La prova a mano, sull'FM-1 vero.
* **Un'idea più grande, non fatta.** Gli otto pattern restano otto: una canzone salvata non può averne di più. Il Pi
  però può ricordare **tutta la serata**, pattern per pattern, e risuonarla sull'FM-1 scrivendo ogni pattern nel suo
  posto una frase prima che serva. Sarebbe una canzone lunga quanto vuoi. È un lavoro a parte: dimmi se ti interessa.
* Le altre idee non fatte: un solo FINE al posto dei due, un gesto «Innesta» sulla pagina.
* Le prove a mano ancora aperte della 0.41.
