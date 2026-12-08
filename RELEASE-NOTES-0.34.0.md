# SAGGA SEQ 0.34.0 - Note di rilascio (l'FM-1 e il Pi: le tracce in un altro ordine, la libreria su due battute)

Questa versione cambia **l'FM-1 e il Pi**. Aggiorna tutti e due, prima il Pi e poi l'FM-1 (`docs/INSTALLA.md`).
I progetti salvati si aprono come sono. Un progetto salvato con la 0.34 si apre anche con la 0.33.

| il pezzo | il file |
| --- | --- |
| l'FM-1 | `sagga-0.34.0.fwsc` |
| il Pi | `sagga-hub-0.34.0.zip` |
| norns, la Gills | niente da fare |

Sono le tre cose che hai chiesto l'8 dicembre: l'ordine delle tracce, la traccia 12, i pattern pensati su 32 step.

## L'ordine delle tracce: batterie, bassi, il resto

Un progetto nuovo ha le tracce così:

| traccia | strumento | canale MIDI | nella 0.33 era la traccia |
| --- | --- | --- | --- |
| 1 | KICK | 1 | 1 |
| 2 | SNARE (o CLAP, RIM) | 4 | 4 |
| 3 | HAT | 5 | 5 |
| 4 | percussioni (PERC, SHAKER, CONGA, TOM, COWBELL) | 6 | 6 |
| 5 | piatti (OPEN HAT, RIDE, CRASH) | 7 | 7 |
| 6 | BASS | 2 | 2 |
| 7 | secondo basso (SUB, RUMBLE, LOG DRUM) | 3 | 3 |
| 8 | LEAD (o VOX, BALAFON) | 8 | 8 |
| 9 | accordi (CHORD, STAB, PIANO) | 9 | 9 |
| 10 | PAD | 10 | 10 |
| 11 | ARP | 11 | 11 |
| 12 | libera | 12 | 12 |

**I canali MIDI non sono cambiati.** È la scelta più importante di questa versione, quindi la dico chiara. Nella 0.33
la traccia N usciva sul canale N. Adesso le tracce hanno cambiato posto, ma **ogni strumento esce sul canale che aveva**:
lo snare è la traccia 2 e suona ancora sul canale 4, il basso è la traccia 6 e suona ancora sul canale 2. Così gli M8,
il MicroDexed, lo Zynthian e i filtri del Pi restano come sono: non devi toccare niente.

Se invece vuoi la traccia N sul canale N: sul grid, vista PROJ, riga 4, pad 13, due volte (`EVERY TRACK ON ITS OWN
CHANNEL`). Oppure una traccia alla volta: HOME pagina 1, K1. In quel caso però devi spostare gli strumenti sulle
macchine (lo snare finirebbe sul canale 2, che oggi è il basso dell'M8).

Altre cose da sapere:

* **I progetti già salvati non cambiano**: tengono le tracce dove erano. L'ordine nuovo vale per i progetti nuovi.
* **KIT e BAND guardano il ruolo della traccia, non il suo numero.** In un progetto della 0.33, e nel tuo stampo
  IL SET se l'hai salvato, il basso resta sulla 2, il clap va sulla traccia dello snare (la 4), il rumble su quella del
  sub (la 3). Una batteria non finisce mai sulla traccia di un basso o di un synth, e il contrario. Le tabelle «Sul tuo
  set» del manuale valgono ancora per quei progetti.
* **SAGGA Mutes** sul tablet mostra i numeri delle tracce: adesso 1-5 sono le batterie, 6-7 i bassi, 8-11 il resto.
  I gruppi DRUMS, BASS e MELODIC funzionano come prima.
* **DA ABLETON** (la pagina del Pi) fa i progetti nello stesso ordine: cassa 1, rullante 2, hat 3, perc 4, top 5,
  basso 6, basso 2 sulla 7, poi lead, accordi, pad, arp, sample. Anche qui **i canali sono quelli di prima**, e quelli
  che avevi salvato dalla pagina restano. Un progetto già importato resta com'era: per averlo nell'ordine nuovo importa
  di nuovo i suoi clip. Se preferisci che DA ABLETON resti nell'ordine vecchio dimmelo: si rimette subito.

## La traccia 12 è tua

KIT, KIT+BASS, IN KEY e BAND **non scrivono più sulla traccia 12**, in nessun genere e qualunque ruolo abbia.

Le tracce di batteria sono cinque. Molti generi hanno sei batterie o più: quella che non trova posto resta fuori e lo
schermo lo dice, per esempio `TECHNO BAND #1: 9 TRACKS, NO ROOM: RIDE`.

**Non resta mai fuori una parte principale** (quelle con 12 variazioni). Nella 0.33 il posto andava alla prima parte
nell'ordine della band; adesso scelgono prima le parti principali. Esempio: in UK garage la traccia 4 è della PERC
(principale) e lo SHAKER resta fuori; nella 0.33 era il contrario.

| genere | traccia 4 | traccia 5 | restano fuori |
| --- | --- | --- | --- |
| TECHNO | PERC | OPEN HAT | RIDE |
| HARDTECHNO | PERC | OPEN HAT | RIDE |
| DUB TECHNO | SHAKER | PERC | nessuna |
| HOUSE | SHAKER | OPEN HAT | PERC |
| UK GARAGE | PERC | OPEN HAT | SHAKER |
| UK FUNKY | CONGA | PERC | RIM, TOM |
| DUBSTEP | PERC | CRASH | nessuna |
| JUNGLE | PERC | RIDE | CRASH |
| REGGAETON | CONGA | SHAKER | RIM, PERC |
| BATIDA | CONGA | PERC | SHAKER, RIM, TOM |
| GQOM | PERC | TOM | SHAKER, CONGA |
| ELECTRO | COWBELL | OPEN HAT | CLAP |
| DRUM+BASS | PERC | RIDE | SHAKER |
| BALANI | PERC | SHAKER | CONGA, TOM |
| FOOTWORK | PERC | CLAP | TOM |
| TRANCE | PERC | OPEN HAT | RIDE, CRASH |
| UK DRILL | PERC | RIM | nessuna |
| HARDCORE | PERC | OPEN HAT | CRASH |
| PHONK | COWBELL | PERC | nessuna |
| BAILE FUNK | PERC | CONGA | TOM |
| MERENGUE | PERC | CONGA | nessuna |

Per avere una parte rimasta fuori: seleziona la traccia 12 (o un'altra libera), con SEQ + SELECT scegli la parte e
premi BEAT. Quello lo decidi tu, e l'FM-1 lo fa.

## La libreria ragiona su due battute

**Prima.** Quasi tutti i pattern della libreria erano una battuta da 16 step. Su una traccia da 32 la battuta veniva
ripetuta, e nella seconda entrava la battuta della variazione dopo con un fill. Era uno specchio con una coda. Con gli
accordi dava proprio quello che hai sentito: troppo fitto e sempre uguale.

**Adesso.** Ogni pattern è **una frase di 32 step scritta così**. Nessun pattern è una battuta ripetuta due volte.
L'unica eccezione è la cassa in quattro, che è giusto sia uguale in tutte le battute.

Cosa vuol dire, strumento per strumento:

* **Accordi e stab**: lasciano spazio. Dub techno n. 1: due colpi nella prima battuta, uno nella seconda, il resto
  è per l'eco (`...x.......x....|...x............`). Il n. 3: un colpo all'inizio e uno verso la fine della seconda.
* **Pad**: un accordo tenuto per tutte e due le battute, oppure uno per battuta.
* **Bassi**: il giro e la sua chiusura. La seconda battuta finisce in un altro modo e riporta all'uno.
* **Sub**: segue le due battute della cassa (dubstep, drill, phonk).
* **Lead, arp, balafon**: la frase e la risposta. Spesso la seconda battuta finisce su una nota tenuta.
* **Voci**: dicono la loro parola e lasciano libera la seconda battuta (o aspettano la seconda per dirla).
* **Cassa spezzata** (garage, dubstep, jungle, drill, phonk): la battuta e la sua sorella, come si scrive davvero
  (`X.........X.....|X......x..X.....`).
* **Snare e clap**: il colpo resta dov'è, la seconda battuta gira alla fine (un ghost, un colpo in levare).
* **Hat, shaker, ride**: il sedicesimo che porta all'uno arriva alla fine della seconda battuta, non di ogni battuta.
* **Percussioni**: domanda nella prima battuta, risposta nella seconda.
* **Tom**: chiudono la frase. Niente nella prima battuta, il fill alla fine della seconda. (Dove i tom sono il
  groove - gqom, baile funk, footwork - suonano in tutte e due.)
* **Crash**: apre la frase. Un colpo ogni due battute, non ogni battuta.

Le frasi degli strumenti con le note (bassi, accordi, pad, lead, voci) e quelle di crash e tom le ho scritte a mano,
genere per genere. Le altre batterie sono fatte con le battute che il genere aveva già, messe in frase con una regola
(la battuta e la sua sorella più vicina come risposta). Le variazioni sono piccoli cambi sui 32 step, in ordine di
somiglianza come prima: BEAT di nuovo e COOK fanno passi piccoli.

**Sulle tracce.**

* **32 step** (quelle del set): la frase così com'è scritta.
* **64 step**: con LONG PATTERNS su PHRASE, la frase e poi **quella della variazione dopo**, con il fill del genere
  alla fine della quarta battuta. Su COPY, la frase due volte.
* **16 step**: la prima battuta della frase. Molte frasi di una parte cominciano con la stessa battuta: per questo, su
  una traccia da 16, **BEAT e COOK passano alla prima variazione che comincia con un'altra battuta** (dopo
  `TECHNO KICK #1` leggi `#8`, non `#2`). Così non ricarichi la stessa battuta.

**Quante sono.** Come prima: 12 variazioni per le parti principali, 6 per le altre. Sul Pi ce ne sono altre 12 e 6,
anche loro frasi di 32 step.

**Sul Pi: i tuoi file di pattern.** Se in un genere hai salvato dei pattern tuoi (SEQ + SAVE), il file di quel genere
conteneva anche i pattern di serie di allora, da 16 step. Alla prima partenza la pagina del Pi li sostituisce con le
frasi nuove e **tiene i tuoi dopo, nello stesso ordine**. Lo fa una volta sola. Un pattern di serie che avevi
cancellato torna (come frase): lo ricancelli dalla pagina.

**Sul grid.** La vista BEAT con SHIFT mostra tutta la frase, una battuta per riga.

**Una battuta scritta a mano** resta com'è: non viene copiata nella seconda battuta. Me l'hai detto tu: niente specchi.

## THEORY non è cambiata

I motori di THEORY non li ho toccati. I loro accordi e pad ripetono ancora la battuta. Le loro regole restano quelle
contate dalla libreria della 0.33 (tenuta come testo in `tools/theory/corpus-0.33.txt`): così un seme fa la stessa
parte di prima e i progetti con tracce di THEORY non cambiano. THEORY va rifatta, è nella lista qui sotto.

## Due cose piccole

* **BEAT segue il ruolo appena lo cambi.** Se cambi il ruolo della traccia con HOME 4 K2, BEAT carica subito quella
  parte. Nella 0.33 dovevi selezionare di nuovo la traccia.
* **La libreria occupa meno memoria** di prima, anche se ogni pattern è lungo il doppio: nel firmware i pattern sono
  scritti in forma compatta.

## La dimensione

Il firmware scende di 16.636 byte: 489.908 su 581.564 (la 0.33.0: 506.544). I pattern sono lunghi il doppio, ma nel
firmware sono scritti in forma compatta. La RAM fissa cresce di 112 byte: 85.408 su 98.304 (la 0.33.0: 85.296). Lo
spazio grande, dove sta il progetto, non cambia: 341.980 su 344.064 byte.

## Cosa ho provato e cosa no

Tutto è provato **sul simulatore**, non su un FM-1 vero, né su Launchpad, Pi o tablet.

* Ogni variazione della libreria (2154): è lunga 32 step, non è una battuta ripetuta (tranne la cassa in quattro), le
  note stanno sotto i colpi, e il firmware la legge identica a come l'ho scritta.
* BAND in tutti i 21 generi su un progetto nuovo: ogni parte sulla sua traccia, la frase giusta, niente sulla 12, e
  chi resta fuori non è mai una parte principale.
* I canali del progetto nuovo, anche dopo spento e riacceso.
* La traccia 12 con un ruolo: BAND non ci scrive, BEAT sì.
* BAND in tutti i 21 generi su un progetto con le tracce della 0.33: ogni parte sulla traccia del suo strumento, una
  batteria mai su un basso o un synth.
* Le tracce da 16, 32 e 64 step, COPY e PHRASE, BEAT e COOK che saltano le battute uguali.
* THEORY: stessi risultati della 0.33 (200 milioni di controlli).
* Sul Pi: i file di pattern rifatti con i tuoi tenuti in fondo, partendo dai file di serie di tutte le versioni passate.
* DA ABLETON: un progetto fatto dai clip ha le tracce nell'ordine nuovo e i canali di prima.

Non ho potuto ascoltare i pattern. Ho riletto la prima variazione di ogni parte in tutti i generi, e tutte le
variazioni di tre generi (techno, dub techno, UK garage). Le altre le ha fatte il programma con le regole dette sopra
e le ho controllate solo con le prove. Il giudizio sul suono è tuo: se una frase non ti piace dimmi genere, parte e
numero e la riscrivo.

## Cosa manca ancora, nell'ordine in cui lo faccio

1. Le altre pagine SAGGA larghe per il tablet in orizzontale, come SAGGA Mutes Wide (solo il Pi).
2. Scrivere un pattern nuovo mentre la traccia suona il suo (23).
3. BREAK e TAPE via dal pannello (34, 35, 36).
4. THEORY rifatta: parametri vivi, una traccia che risponde a un'altra, e pensata su due battute (24, 28, 29, 31).
   Se non viene bene la tolgo dal pannello.
5. RISER, DROP, ENERGY, ROLL (32, 37).
6. COOK ed EVOLVE con i pattern del Pi (9).

Il firmware si ferma il 13 dicembre. Quello che quel giorno non è pronto e provato resta fuori.

Mi servono ancora due risposte: in quale finestra i tasti non si accendono con SEL (il primo punto della tua lista), e
se le scene e MORPH le tengo o le tolgo.
