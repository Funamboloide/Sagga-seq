# SAGGA SEQ 0.46.1

L'FM-1 e il Pi. Non c'è niente di nuovo da imparare: sono **correzioni** al pilota e al giardino, trovate scrivendo e
provando il foglio delle prove a mano.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.46.1.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.46.1.fwsc` | dopo, dalla pagina del Pi: FIRMWARE |

**Mettili tutti e due.** Metà delle correzioni sta nell'FM-1 e metà nel Pi. Con uno solo dei due funziona tutto come
nella 0.46.0, e in più le correzioni che stanno solo da quella parte (la tabella in fondo dice quali).
I progetti non cambiano. Il giardino e il pilota arrivano **spenti**, come sempre.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
i programmi veri del Pi che si parlano.

## Cosa è stato corretto

### 1. INDIETRO ti ridà la frase intera, anche con il giardino

Con il giardino acceso, INDIETRO poteva sbagliare una traccia. Se nella stessa frase il giardino aveva già messo in
coda il suo pattern nuovo, alla fine della frase le due mosse partivano una dopo l'altra: prima INDIETRO rimetteva la
frase di prima, poi il pattern del giardino ci entrava sopra. Su quella traccia sentivi il pattern nuovo, non quello
che avevi richiamato. Con molte tracce al giardino succedeva spesso.

Adesso **INDIETRO vince**. Le mosse del giardino che in coda vengono dopo di lui (un pattern nuovo, un riposo) a quel
confine non partono. La frase torna com'era, e il giardino riprova alla frase dopo. Una mossa che chiedi tu a mano
dopo INDIETRO parte, come prima.

Vale anche per il pilota: quando una sua sezione fa rientrare delle tracce, rientrano con il pattern della frase
richiamata, non con quello che avevano quando la sezione è stata chiesta.

### 2. Il pilota ti restituisce l'energia

Le sezioni del pilota spostano l'energia: 35, 85, 40, 60, e 0 nel FINE. Finito il brano l'energia **restava a 0**, e la
prima cosa che suonavi dopo era vuota e piano. Spegnendo il pilota a metà restava quella della sezione.

Adesso l'FM-1 **ricorda l'energia che avevi** prima che il pilota la toccasse. Se intanto la cambi tu (la manopola,
il grid, il tablet), ricorda la tua. Il pilota la chiede indietro quando ha finito:

* se lo **spegni**, subito, insieme alle tracce che rientrano;
* dopo il **FINE**, quattro battute dopo lo stop. Non subito: le ultime note stanno ancora suonando, e si aprirebbero.
  Se premi PLAY prima, torna con il PLAY.

Lo schermo dell'FM-1 non dice niente; l'energia la vedi nelle MOSSE (K1).

### 3. Riavviare il grid non ferma più il giardino

Erano due difetti insieme.

**Il giardino dimenticava le sue tracce.** Quando il programma del grid ripartiva (il tasto **Riavvia il grid**, un
Launchpad staccato, il pilota acceso o spento dalla pagina) la seconda riga della REGIA tornava spenta e le tracce
andavano ridate una per una. Adesso il giardino **le ritrova da solo**, con le sue regole (AUTOSEMINA, VENTO, GELA,
FINE). Quello che suona su quelle tracce diventa la sua voce e ricomincia una vita: al riavvio non cambia niente
all'orecchio. Una voce che stava riposando rientra da sola a fine frase, come prima.

Lo fa solo se il riavvio è dentro un quarto d'ora, e solo per le tracce che sono ancora quelle di prima (stesso
ruolo, con le note o senza). Così, se nel frattempo l'FM-1 è ripartito vuoto o hai aperto un progetto diverso, il
giardino non si prende tracce che non riconosce. Se spegni il giardino dalla pagina e lo riaccendi, riparte senza
tracce, come sempre.

**L'FM-1 non diceva più niente al programma ripartito.** Questo era il più serio, e c'era dalla 0.44. L'FM-1 diceva
quali tracce ha e cosa suonano solo al primo programma che gli parlava dopo l'accensione. A quello ripartito lo
ridiceva soltanto quando una traccia cambiava. Con un set tranquillo, o da fermo, non cambiava niente: ridavi una
traccia al giardino, il pad restava rosso e non nasceva nulla, finché sull'FM-1 non cambiava qualcosa.

Adesso il programma che riparte **lo chiede**, e l'FM-1 risponde subito, fermo o mentre suona.

### 4. Una traccia piena continua a ricevere pattern nuovi anche con l'Acqua bassa

È la correzione alla novità della 0.46. Con le voci che vivono poco (Acqua bassa) o con la Memoria lunga, una traccia
piena quasi non riceveva più pattern nuovi. Il motivo: un pattern lascia il posto solo quando non si sente da tante
frasi quante dice la Memoria. Ma quando non c'era un posto libero, il giardino faceva tornare proprio i pattern più
vecchi, cioè quelli che stavano per liberarsi. Così nessuno invecchiava mai abbastanza.

Adesso, quando non c'è posto, tornano **i tuoi pattern** (che il posto non lo lasciano comunque) e **i due più
recenti del giardino**. Gli altri restano fermi a invecchiare, finché l'FM-1 ci scrive sopra il pattern nuovo. Se non
c'è niente da far tornare, la voce che suona resta finché si libera un posto.

Misurato su serate finte di 200 frasi di 4 battute (25 minuti a 128 BPM), il solo hat dato al giardino. Pattern nuovi
dopo che la traccia si è riempita:

| | 0.46.0 | 0.46.1 |
| --- | --- | --- |
| Acqua a zero, Memoria a 32 frasi | da 2 a 11 | **da 24 a 30** |
| Acqua 25 %, Memoria a 32 frasi | da 11 a 17 | **da 24 a 27** |
| Acqua 50 % (com'è di fabbrica), Memoria a 32 frasi | da 22 a 27 | da 22 a 26 |
| Acqua a zero, Memoria a 48 frasi | 1 | **da 15 a 17** |
| Acqua 50 %, Memoria a 48 frasi | da 3 a 8 | **da 12 a 18** |

Con undici tracce al giardino e la Memoria a 32 frasi non cambia niente (854 pattern nuovi contro 852 in sei serate):
lì le voci cambiano più di rado e il difetto non si vedeva. Con la Memoria a 48 frasi si vedeva anche lì: 702 contro
568. La scia resta vera in tutte le prove: ogni frase che ricorda è quella che si è sentita.

Dopo un SALVA VIAGGIO le scene tengono i pattern del giardino, e nessuno può più lasciare il posto. Il giardino se ne
accorge da solo (un pattern fermo da più frasi della Memoria che non viene sostituito è tenuto da qualcosa) e torna a
farli girare tutti, come prima.

### 5. L'FM-1 dice al Pi quando fermi la musica

Allo STOP l'FM-1 non avvisava il Pi. Il riquadro del giardino continuava a dire `cresce` anche da fermo, l'humus non
veniva scritto sulla scheda «quando fermi la musica» (solo ogni dieci minuti) e il pilota si accorgeva dello stop dal
silenzio, due battute e mezza dopo. Adesso lo dice subito: il riquadro dice `aspetta PLAY` e l'humus viene scritto.

### 6. SAVE tiene il viaggio come lo hai tu

Se salvavi il progetto mentre il pilota o il giardino stavano lavorando, nel progetto finiva quello che stavano
facendo loro in quel momento: le tracce che una sezione del pilota aveva tolto, le voci che il giardino faceva
riposare, e l'energia della sezione (35, oppure 0 nel FINE). Con il giardino su molte tracce c'è quasi sempre una
voce che riposa. Finché il Pi è lì quelle tracce rientrano da sole. Ma se ricaricavi quel progetto un altro giorno
restavano **fuori**, con l'energia bassa, e nessuno le riportava dentro.

Adesso SAVE scrive il viaggio **come lo hai tu**: la tua energia, e dentro le tracce che il Pi sta tenendo fuori. Una
traccia che hai tolto tu resta tolta, come sempre. Vale per il SAVE negli slot dell'FM-1 e per quello sul Pi (EXPORT,
SAVE dal grid). Quello che sta suonando non cambia.

I progetti già salvati restano come sono. Se ne ricarichi uno e manca qualcosa, rimetti dentro le tracce a mano,
riporta l'energia (MOSSE, K1) e salva di nuovo.

### 7. L'humus resta finché non premi Set nuovo

Fino alla 0.46.0 c'era una regola a tempo: se non toccavi l'humus per sei ore, la volta dopo cominciava un set nuovo
da solo, e restavano solo i semi conservati. Ma il Pi non ha un orologio suo. Dai file delle tue prove (portano tutti
la data del 26 ottobre, da novembre a dicembre) il suo orologio sembra ripartire a ogni accensione dalla stessa ora.
Se è così, il set nuovo cominciava **ogni volta che spegnevi il Pi**, anche tra la prova e il concerto. La guida del
Pi diceva il contrario.

Adesso, come hai scelto tu, **il set finisce solo quando premi Set nuovo** sulla pagina del Pi. Se riavvii il grid,
se spegni il Pi per un'ora o per una settimana, l'humus lo ritrovi com'era.

* **Non cresce per sempre.** Tiene al massimo 256 semi. Quando è pieno, il seme più vecchio non conservato lascia il
  posto al nuovo. E un seme fresco pesa più di uno vecchio: quello che è finito stasera conta più di quello di ieri.
* **Il tempo in cui il Pi è spento non conta.** I semi ripartono con l'età che avevano quando l'hai spento. Senza
  questo, con l'orologio che riparte, i semi di ieri sarebbero sembrati più nuovi di quelli di stasera, e a humus
  pieno i semi di stasera sarebbero stati i primi a uscire.
* **Set nuovo viene scritto subito.** Da fermo, quello che cambia nell'humus (Set nuovo, un seme conservato o tolto)
  va sulla scheda entro un paio di secondi. Prima veniva scritto solo al prossimo stop: se premevi Set nuovo e
  staccavi la corrente, alla riaccensione tornava l'humus vecchio. Aspetta qualche secondo prima di staccare.

Quindi ricordati di premere **Set nuovo** quando cominci una serata nuova e non vuoi il materiale della volta prima.

### 8. Un FINE solo quando il pilota guida

Nella vista REGIA ci sono due pad che si chiamano FINE. Quello del **pilota** (riga 1, pad 13) chiude il brano: una
frase con le sole melodiche, l'energia a 0, poi la musica si ferma. Quello del **giardino** (riga 2, pad 16) fa uscire
le tracce del giardino una alla volta, e la musica continua.

Da soli funzionano. Insieme no: l'ho provato nel simulatore con il pilota e il giardino accesi. Premuto il FINE del
giardino mentre il pilota guidava, le tracce uscivano, ma il pilota le faceva rientrare con le sezioni dopo (al PIENO
il suo DROP riporta dentro tutto). Dopo quattro frasi suonavano di nuovo tutte, e il pad 16 diceva ancora «tutte
fuori».

Adesso, **mentre il pilota è acceso, c'è un FINE solo: il suo**.

* **Il pad 16 chiede il FINE del pilota**, come il pad 13: alla frase dopo suonano solo le melodiche, e a fine frase
  la musica si ferma. I due pad si accendono insieme: rossi mentre il FINE arriva, accesi mentre suona.
* **Il giardino resta fermo** da quando il FINE è chiesto a quando il brano è finito: non nasce niente, non entra e
  non va a riposare nessuno. Vale anche per il FINE che arriva da solo alla fine del piano. Prima, nell'ultima frase
  poteva entrare un pattern nuovo. La pagina dice **fermo**. Finito il brano il giardino riprende da dov'era.
* Se il FINE del giardino era acceso quando accendi il pilota, **si spegne**: è un giardino nuovo, come con un secondo
  tocco sul pad 16.

Con il **pilota spento** il pad 16 è il FINE del giardino, come prima. È tutto nel Pi: funziona anche con l'FM-1
0.46.0.

### 9. Tre cose piccole

* **La prova della traccia piena era sbagliata** nelle note della 0.46.0 e nel manuale: con l'Acqua a zero e la
  Memoria a 32 frasi potevi aspettare venti minuti senza vedere niente. Era proprio il difetto del punto 4. Adesso la
  prova va com'era scritta; nel foglio delle prove è la riga della 0.46.
* Dopo un riavvio del grid il pilota non misura più la battuta dal messaggio che arriva a metà battuta (avrebbe
  creduto il tempo più veloce per qualche battuta).
* `docs/SAGGA-SEQ.md` diceva ancora 0.45 nel titolo e `SAGGA SEQ 0.41.1` come scritta all'accensione.

## Cosa cambia nell'FM-1

Poco, e solo per chi usa il pilota o il giardino. Suonato a mano, senza il Pi, l'FM-1 è quello della 0.46.0.

* La coda delle mosse: dopo un INDIETRO non partono le mosse del Pi per quella traccia; il rientro di una sezione usa
  il pattern che la traccia ha in quel momento.
* L'energia prestata: l'FM-1 tiene da parte l'energia che avevi e la restituisce quando il Pi la chiede.
* SAVE ed EXPORT scrivono la tua energia, e non i silenzi che il Pi sta tenendo in quel momento.
* Risponde alla domanda «dimmi di nuovo» e manda lo stato anche allo STOP.
* È il **protocollo 6** del regista (lo dice STATO). La tabella è in `docs/SAGGA-SEQ.md`: MOSSA 68 con A = 127, MOSSA
  71.
* Il formato dei progetti non cambia.

## Con uno solo dei due

| | cosa funziona |
| --- | --- |
| Pi 0.46.1, FM-1 0.46.0 | il punto 4 (la traccia piena), il punto 7 (l'humus) e il punto 8 (un FINE solo). Il giardino ritrova le tracce dopo un riavvio, ma solo quando una traccia dell'FM-1 cambia. L'energia non torna (il registro del Pi lo dice), INDIETRO è quello di prima. |
| FM-1 0.46.1, Pi 0.46.0 | INDIETRO intero, il SAVE (punto 6) e lo STOP detto al Pi. Il resto come prima. |

## Cosa è stato provato

* **Il firmware nel simulatore**: sei prove nuove, 41 controlli. INDIETRO con una mossa del Pi dopo e prima di lui,
  con un riposo, con la stessa mossa richiesta a mano; il rientro di una sezione dopo INDIETRO; l'energia prestata,
  seguita e restituita, con il DROP del pilota e con il tuo; «dimmi di nuovo» da fermo e mentre suona; lo STOP detto;
  il SAVE in mezzo a una sezione e a un riposo, poi l'FM-1 spento e riacceso, e l'EXPORT da fermo rimandato dentro.
  Ho tolto una alla volta le diciotto regole nuove dal firmware: ogni volta una prova fallisce.
* **Il firmware vero con il giardino vero**: due prove nuove. Il programma riparte a metà di una battuta mentre niente
  cambia: l'FM-1 ridice le tracce entro 150 millisecondi, il giardino ritrova l'hat e fa nascere il pattern dopo. Un
  INDIETRO di due frasi nella frase in cui il giardino mette in coda il suo pattern: l'hat risuona i colpi di due
  frasi prima. Senza le due correzioni nel firmware, tutte e due le prove falliscono.
* **Il firmware vero con il pilota vero**: un brano fino al FINE. Tre battute dopo lo stop l'energia è ancora 0, cinque
  battute dopo è quella di prima.
* **Il firmware vero con il pilota vero e il giardino**: una prova nuova, 9 controlli. Il pilota guida, l'hat e gli
  accordi sono del giardino, un tocco sul pad 16 in un PIENO: la frase dopo ha solo le melodiche, la musica si ferma a
  fine frase, i due pad FINE sono rossi, poi accesi, poi spenti, il giardino non manda nessuna mossa dal tocco alla
  fine. Senza la regola nuova il giardino metteva in coda due mosse nell'ultima battuta prima del FINE.
* **La mente del giardino**: 89 controlli nuovi (la traccia piena con cinque climi, le scene, la scelta di chi torna,
  il riavvio con il programma vero fatto partire quattro volte; l'humus mezz'ora dopo, il giorno dopo e con
  l'orologio tornato indietro, a humus pieno, con dei tempi rovinati nel file; il programma vero con l'orologio
  tornato indietro di due ore; Set nuovo e un seme conservato scritti sulla scheda da fermo; un FINE solo: il
  giardino fermo, i pad, il giardino nuovo quando il pilota parte, il tocco che va al pilota). Ho tolto una alla
  volta le cinque regole nuove dell'humus e le undici del FINE: ogni volta una prova fallisce.
* **Il pilota**: 22 controlli nuovi. **Il bridge**: 19 controlli nuovi.
* **Le mani a caso**: il test che preme tasti e manda messaggi a caso adesso manda anche i due messaggi nuovi.
  304 sessioni con i controlli di memoria accesi, nessun errore.
* **Tutta la suite** passa (il firmware: 2.203 controlli; il giardino: 351; il bridge: 497; il pilota: 99; la pagina:
  309).

**Non provato**: niente sull'FM-1, sul Pi e sul grid veri; come suona. Dalla 0.41.1 niente ha girato sullo strumento.

## La prova a mano

Sta nel foglio delle prove («SAGGA SEQ — le prove»), sezione della 0.46.1. In breve:

1. Lo schermo dell'FM-1 dice `SAGGA SEQ 0.46.1`, la pagina del Pi `SAGGA HUB 0.46.1`.
2. **INDIETRO con il giardino.** Dai al giardino l'hat con l'Acqua a zero. Dopo qualche minuto fai INDIETRO di tre
   frasi (REGIA, riga 8, pad 13): risenti l'hat di tre frasi prima?
3. **L'energia.** Segna l'energia che hai (MOSSE, K1). Fai fare al pilota un brano di 5 minuti fino al FINE. Quattro
   battute dopo lo stop l'energia è tornata quella?
4. **Il riavvio.** Dai al giardino due tracce, spegni il VENTO (pad 14) e premi **Riavvia il grid** sulla pagina. I
   due pad tornano accesi da soli e il 14 resta spento. Riaccendi il VENTO: dopo qualche frase nasce un pattern
   nuovo. Provalo anche da fermo.
5. **La traccia piena.** Frasi di 4 battute, Acqua a zero, Memoria com'è (32 frasi), solo l'hat. In una decina di
   minuti devono arrivare parecchi pattern nuovi, e lo schermo dice `GARDEN: T3 P4 SOWN, THE TRAIL KEEPS ...`.
6. **Lo stop.** Ferma la musica: il riquadro del giardino dice `aspetta PLAY`.
7. **Il SAVE.** Segna l'energia che hai. Accendi il pilota e aspetta una sezione che toglie delle tracce (RESPIRO).
   Salva in uno slot (SAVE due volte). Spegni il pilota, poi spegni e riaccendi l'FM-1. Al PLAY suonano tutte le
   tracce, e l'energia è quella che avevi segnato?
8. **L'humus.** Con il giardino acceso suona qualche minuto, ferma la musica e guarda sulla pagina quanti semi ha
   l'humus. Stacca la corrente al Pi e riaccendilo: i semi sono gli stessi? Premi **Set nuovo**, aspetta cinque
   secondi, stacca e riaccendi ancora: sono rimasti solo i conservati?
9. **Un FINE solo.** Pilota acceso, due o tre tracce al giardino, PLAY. In un PIENO premi il **pad 16 della seconda
   riga**: i pad 13 e 16 diventano rossi, alla frase dopo suonano solo le melodiche, e a fine frase la musica si
   ferma. Poi spegni il pilota, PLAY, e premi di nuovo il pad 16: le tracce del giardino escono una alla volta e la
   musica continua.

## Cosa resta

* La prova a mano, sull'FM-1 vero.
* Le idee non fatte: il Pi che ricorda tutta la serata, il gesto «Innesta».
* Le prove a mano ancora aperte dalla 0.41 in poi.

## Per tornare indietro

`sagga-0.46.0.fwsc` e `sagga-hub-0.46.0.zip`. I progetti non cambiano in nessuna direzione.

## I numeri della build

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.46.0 | 0.46.1 | il limite |
| --- | --- | --- | --- |
| il firmware | 524.400 byte | **526.628 byte** | 581.564 |
| la RAM fissa | 92.496 byte | **92.496 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.884 byte | **342.884 byte** | 344.064 |

* Il firmware cresce di 2.228 byte: la coda dopo un INDIETRO, l'energia prestata, il SAVE che tiene il viaggio come
  lo hai tu, «dimmi di nuovo» e lo STOP detto al Pi.
* La RAM fissa e il pool misurano come prima. Nel pool restano liberi 1.180 byte.
* Il pacchetto è `sagga-0.46.1.fwsc`, 610.272 byte, identità `FM-1_996` (la stessa della 0.46.0). L'ho aperto: dentro
  c'è la scritta `SAGGA SEQ 0.46.1`.
