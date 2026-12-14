# SAGGA SEQ 0.39.0

L'FM-1 e il Pi. È una **revisione**: ho riletto quello che è entrato dalla 0.34.2 alla 0.38 e ho rifatto le regole di
**THEORY**, che non suonava bene. Dentro ci sono anche le risposte alle tue domande: le manopole di THEORY in GLO, i
generi che cambiavano i pattern, le tracce master e slave per l'armonia, e PROG.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.39.0.zip` | prima questo: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.39.0.fwsc` | poi questo: FIRMWARE, Installa |

Lo schermo dice `SAGGA SEQ 0.39.0` per tre secondi dopo l'accensione.

**Non l'ho provata sull'FM-1 vero**, solo nel simulatore. Il 13 dicembre, la data in cui volevamo fermare il firmware,
è passato: decidi tu se metterla prima del 29. La 0.38.0 resta pronta, e i progetti si aprono in tutte e due
([in fondo](#se-qualcosa-non-va) come tornare indietro).

## In breve

| cosa | prima | adesso |
| --- | --- | --- |
| **girare la manopola dei generi** (SEQ + PRESETS) senza caricare niente | con DENSITY, LISTEN o l'ENERGIA fuori dal centro cambiava quello che suonavano tutte le tracce | non cambia niente: sfoglia e basta |
| **THEORY** (DENSITY, LISTEN, MUTATE, TENSION) | sceglieva i colpi con un numero a caso per ogni step: un colpo qui nella battuta 1, uno là nella battuta 2 | fa la stessa cosa in tutte le battute; niente dadi |
| **dove sono le quattro manopole** | SEQ 8 | SEQ 8 e **GLO 5** |
| **il genere dell'armonia** | lo cambiava qualunque pattern caricato, anche una cassa o un basso | lo cambia solo una traccia **master** |
| **una traccia che suona mentre ne scrivi un pattern vuoto** | girando i generi cambiava nome (da LEAD a VOX, per esempio) | tiene il suo nome |

## Le tue domande

**Le manopole di THEORY valgono per tutte le tracce: è voluto?**
Sì. Sono nate così nella 0.35: quattro manopole per tutto il set. Lo SCOPE di SEQ non c'entra, non era quello. THEORY
ha un suo "su quali tracce": ALL, DRUMS, BASS, MELODIC o due insieme.
Hai ragione che stanno meglio in GLO. Adesso sono in **GLO pagina 5**: tieni GLO e premi OCT+ fino alla 5, oppure in
PERF (GLO toccato) giri le manopole senza tenere niente. Lì **ALG** sceglie su quali tracce agiscono.
Le ho lasciate anche in SEQ 8, uguali. Se le vuoi solo in GLO, dimmelo e le tolgo da SEQ.

**Scorrere i generi e gli strumenti modifica i pattern?**
I pattern scritti no, ma quello che **sentivi** sì. Era un errore della 0.35, simile a quello vecchio della
progressione.
THEORY piegava ogni traccia con le regole del genere **sulla manopola**, non del genere da cui la traccia era stata
caricata. Con DENSITY o LISTEN fuori dal centro, o con le MOSSE accese e l'ENERGIA diversa da 50, bastava girare SEQ +
PRESETS e cambiavano i colpi di quasi tutte le tracce.
Adesso ogni traccia segue le regole del **genere da cui l'hai caricata**. Una traccia scritta a mano segue il genere
della maggior parte della band. Nel simulatore il giro dopo aver girato la manopola è uguale al giro prima, nota per
nota.
Scorrere gli **strumenti** (SEQ + SELECT) da solo non cambiava e non cambia niente.
Due casi cambiano ancora, perché lo dicono loro: con **GENRE LIVE** (SEQ 6 K4) le tracce si ricaricano alla battuta, e
con **EVERY** acceso dopo un BEAT il BEAT si ripete con il genere e lo strumento che ci sono sulla manopola.

**Caricare un pattern di un altro genere cambia il genere della progressione. Si può evitare?**
Due modi.
Il primo c'era già: **ARP 3, K1 su LOCK**. L'armonia cambia solo quando la cambi tu.
Il secondo è nuovo, ed è quello che chiedevi: le tracce **master** e **slave**.

* Una traccia **master** porta con sé il genere dell'armonia quando ci carichi un pattern. Di serie sono master le
  tracce di accordi: la 9 (CHORD) e la 10 (PAD).
* Tutte le altre sono **slave**: carichi un basso DUBSTEP sulla 6 e la progressione resta quella di prima.
* Per cambiare una traccia: **ARP 3, tieni SEL e gira K4**. Lo schermo dice `T2 LEADS THE HARMONY'S GENRE` oppure
  `T9 LEAVES THE HARMONY'S GENRE AS IT IS`. Con SEL tenuto la quarta cella dice `T LEADS` o `T LEAVES`.
* Quello che cambia tutto il set porta ancora la sua armonia: **BAND**, **GENRE LIVE**, il genere delle **MOSSE**, una
  snapshot.
* Finché nessuna traccia master ha una nota, guida l'ultimo pattern caricato, come prima. Così un progetto che parte
  dalla cassa e dal basso ha le progressioni del suo genere.
* Una cosa che non è cambiata: il genere dell'armonia cambia **quando carichi**, non quando lanci. Se carichi gli
  accordi nuovi in un pattern che non sta suonando (SEL + PRESETS, come nel finale del foglio), la progressione cambia
  subito. Se non lo vuoi, metti LOCK finché non lanci.

Attenzione: questo cambia anche i progetti che hai già. Se contavi sul fatto che caricare un basso cambiasse la
progressione, adesso quella traccia va fatta master.

**PROG serve davvero? Non basta CHORD con il FOLLOW?**
Basta. Se carichi la parte CHORD (o STAB, PAD, PIANO) con l'ARMONIA accesa, la traccia va IN KEY e in FOLLOW da sola e
segue la progressione.
PROG fa tre cose in un gesto: mette il ritmo degli accordi del genere, ci scrive l'accordo di **tonica della tua
tonalità** (la parte CHORD ha gli accordi come li ha scritti la libreria), e **accende l'ARMONIA** se era spenta. Con
lo SCOPE su ALL lo fa su tutte le tracce melodiche insieme.
Toglierlo però non libera spazio che serva: PROG pesa circa 1 KB (stima fatta sul computer, non sull'FM-1), cioè una
cinquantina di pattern, e nella memoria del firmware ci sono già circa 68 KB liberi, posto per più di tremila pattern.
Lo spazio non è il limite. In più i progetti che lo usano (GENRE LIVE, COOK) si romperebbero. L'ho lasciato.
Se vuoi altri pattern nella libreria, dimmi quali: il posto c'è già.

## THEORY, manopola per manopola

Le manopole, i nomi e i numeri sono gli stessi. Cambia cosa fanno.

| manopola | prima (0.35-0.38) | adesso |
| --- | --- | --- |
| **DENSITY** giù | toglieva i colpi leggeri, ma fra due colpi uguali sceglieva con un numero a caso: il clap perdeva il battere nella battuta 1 e non nella 2 | toglie prima i ghost, poi i colpi piano, poi quelli pieni, poi gli accenti. Lo stesso colpo va via in tutte le battute insieme. A -50 il clap tiene tutti e due i suoi battiti e perde solo il ghost |
| **DENSITY** su | aggiungeva colpi sparsi: un sedicesimo qui, uno là; il basso diventava un muro | aggiunge lo stesso colpo in tutte le battute. Il charleston diventa sedicesimi regolari, il basso in levare diventa il basso che rotola |
| il volume di un colpo aggiunto | una parte del colpo **prima**: dopo un ghost anche un colpo "pieno" era un ghost | una parte del colpo **più forte** del pattern (45, 70, 90 %) |
| la nota di un colpo aggiunto | quella del colpo scritto prima, anche se era l'ultima nota del giro | quella del colpo scritto prima **nella sua battuta** |
| **LISTEN** | per ogni step tirava un dado, diverso a ogni frase: colpi singoli qua e là, il basso al galoppo a 100 | niente dadi. Una parte lascia il posto dove suona quella a cui risponde, prima nei posti leggeri; e le risponde **un ottavo dopo**, piano, dove non aveva scritto niente. Uguale a ogni giro |
| **MUTATE** | spostava, toglieva e aggiungeva colpi qualunque: il rullante fuori dal battere, ghost di cassa in fila, uno stab trasposto, note fuori tonalità | si muovono solo i colpi leggeri. Un colpo pieno sul battere o in levare non si tocca. I colpi nuovi sono ghost. Un accordo non cambia mai note. Sub e rumble tengono la loro nota. Una parte ha un cambio ogni quattro colpi (la cassa: due al massimo) |
| **TENSION** su, il basso | ogni nota debole saliva o scendeva di un grado a caso: a +50 il basso non suonava più la tonica | tiene la **prima nota di ogni battuta** e le note sul battere. Da +15 l'ultima nota della battuta si appoggia sulla battuta dopo. Sub e rumble fermi |
| **TENSION** su, una melodia | ogni nota debole un grado su o giù a caso | una nota debole diventa il grado prima della nota che viene dopo (nota di passaggio). Tiene la prima nota della battuta |
| **TENSION** su, gli accordi | la settima e la nona a sorte, un accordo sì e uno no | la settima da +13 (in levare) e da +25 (tutti), la nona da +38 e +45: tutti gli accordi uguali |
| **FILL** delle MOSSE | i colpi aggiunti tutti allo stesso livello | sale verso la fine della battuta |

In una band dove le parti si incastrano già (il basso e i charleston in levare della TECHNO) LISTEN cambia poco: non
trova niente da sistemare. Lo senti di più dove le parti si pestano i piedi.

## Cosa ho trovato rivedendo

Ho riletto le modifiche dalla 0.34.2 alla 0.38 (39 commit) e i registri delle build su GitHub, che sono tutti verdi.
Prima di toccare niente ho fatto girare tutti i test: passavano.

* **Il genere della manopola usato da THEORY** (sopra): errore, corretto.
* **THEORY sceglieva a caso** (sopra): rifatto.
* **MUTATE in un progetto senza scala**: "un grado della tonalità" era un semitono, quindi note fuori dall'accordo.
  Ora conta nella scala dell'armonia.
* **Una traccia che suona mentre scrivi un suo pattern vuoto** (la novità della 0.36) contava come vuota: girando i
  generi le cambiava il nome dello strumento, e THEORY la piegava con le regole di un altro strumento. Corretto.
* Il resto che ho letto (il pattern che scrivi mentre un altro suona, i pattern dal Pi mentre suona, RISER e DROP, i due
  generi nuovi, la riga dei messaggi) è fatto con cura e non ci ho trovato errori. Non ho riletto riga per riga le
  pagine del Pi e il pacchetto per Zynthian: i loro test passano.

## Come provarla, in cinque minuti

1. Nuovo progetto, **BAND** di TECHNO (SEQ + nero 7 tenuto), PLAY.
2. **GLO + OCT+** fino alla pagina 5. K1 su fino a +30: il charleston e le percussioni si riempiono **uguali nelle due
   battute**.
3. Con DENSITY ancora a +30, **SEQ + PRESETS** avanti e indietro: non deve cambiare niente.
4. K1 al centro, **K4** su fino a +30: lo stab prende la settima, il basso tiene la tonica all'inizio di ogni battuta.
5. Traccia 6 (il basso), SEQ + PRESETS su DUBSTEP, **SEQ + bianco 10** (BEAT): il basso cambia, la progressione no
   (ARP 3: il genere è ancora TECHNO).
6. Il pad 12 della pagina 2 dei generi sul grid, o le manopole al centro: tutto torna come scritto.

Se uno di questi punti non va, dimmi quale.

## Se qualcosa non va

Rimetti `sagga-0.38.0.fwsc` nell'FM-1 e, se vuoi, `sagga-hub-0.38.0.zip` nel Pi. Un progetto salvato con la 0.39 si apre
nella 0.38 com'è; si perde solo la scelta master o slave delle tracce. Un progetto della 0.38 si apre nella 0.39 com'è.

Il Pi va aggiornato insieme: con il Pi alla 0.38 l'FM-1 0.39 funziona, ma un progetto che passa dall'editor del Pi
perde la scelta master o slave delle tracce.

## I test

* Le regole di THEORY sono provate su tutte le 2.184 varianti della libreria: chi dice la stessa cosa in ogni battuta lo
  fa a ogni densità, un ghost va via prima di un colpo pieno, l'ossatura non si tocca, un accordo non cambia note, il
  basso tiene la prima nota. E su pattern a caso in 7/8, 5/4 e 9/8: lì il test nuovo ha trovato un altro difetto
  (l'ultimo step del giro non contava come vicino al primo), corretto.
* Nel simulatore: sei scene nuove (la manopola dei generi che sfoglia soltanto, le battute uguali, LISTEN che risponde
  un ottavo dopo, MUTATE che non sposta il battere, GLO 5, master e slave) e quelle della 0.35 aggiornate.
* L'esploratore prova anche i gesti della pagina nuova. Tutta la suite passa.

## La dimensione

Il firmware cresce di 3.604 byte: 513.468 su 581.564 (la 0.38.0: 509.864). Sono le regole nuove di THEORY, la pagina
GLO 5 e le tracce master e slave. Restano liberi circa 68 KB. La RAM fissa cresce di 48 byte: 88.704 su 98.304. Lo
spazio grande, dove sta il progetto, non cambia: 341.988 su 344.064.
