# SAGGA SEQ 0.46.4

Solo il Pi. Una cosa sola: **i messaggi del Pi arrivano tutti all'FM-1**. Il pilota e il giardino adesso glieli
mandano uno alla volta.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.46.4.zip` | dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.46.3: un firmware 0.46.4 non esiste, e non va reinstallato |

I progetti non cambiano. Il giardino e il pilota arrivano **spenti**, come sempre.

Il difetto l'hanno trovato le tue quattro prove sull'FM-1 vero: era la prima volta dalla 0.41.1 che il pilota e il
giardino giravano davanti a un FM-1 vero e non al simulatore.

**Sull'FM-1 vero l'ha provata la prova del banco, il 24 dicembre: 48 righe a posto su 48, nessun messaggio perso.** È
scritto più sotto, in «La prova sull'FM-1 vero». A mano, con le orecchie, sull'FM-1 vero non l'ho provata.

Prima di dartela l'avevo provata nel simulatore, che adesso tiene un messaggio alla volta come l'FM-1 vero. Con il Pi
di prima adesso anche il simulatore perde dei messaggi; con il Pi nuovo non ne perde nessuno, in tutte le 18 sessioni
del banco.

## Cosa non andava

L'FM-1 tiene **un messaggio del Pi alla volta**. Lo guarda al giro dopo del suo programma, qualche millesimo di secondo
più tardi. Se nel frattempo ne arriva un altro, lo lascia cadere senza dire niente: lo conta soltanto.

(Parlo dei messaggi lunghi, i SysEx: le mosse del pilota e del giardino, le luci della REGIA, i pattern. Le note, i CC
e il clock non c'entrano.)

Il Pi mandava i suoi messaggi **uno dietro l'altro**, nello stesso istante. Il primo arrivava, quelli dopo ogni tanto
no. Nel simulatore arrivavano sempre tutti, e per questo nessuna prova se n'era accorta.

Nelle tue due prove del banco:

* **il RESPIRO del pilota non si svuotava.** L'energia doveva scendere a 40 ed è rimasta a 85, cinque frasi su sei.
  All'inizio dell'ultima battuta il pilota manda tre messaggi insieme (il FILL, la sezione, l'energia): il terzo si
  perdeva.
* **il FINE non scendeva a zero**, tre volte su quattro: l'ultima frase restava con l'energia del PIENO, 85.
* una volta si sono persi due messaggi dell'inizio del brano: le prime due frasi hanno suonato con tutte le tracce,
  invece che con batteria e basso soltanto.
* **il pad rosso del giardino** non si accendeva mai. È il pad della seconda riga della REGIA, che diventa rosso
  mentre un pattern passa dal Pi all'FM-1: restava verde.
* due volte in ventisei sessioni una voce del giardino **non si è affievolita** prima di uscire: è rimasta forte per
  una frase.

Quello che **non** si è mai perso: i pattern del giardino e le sue mosse (chi entra, chi esce, chi cambia), le note, il
clock. Nelle 13 sessioni con il solo giardino l'FM-1 ha suonato le stesse note del simulatore, 46.142 a prova: era
diversa solo la forza di 85 note, quelle delle due frasi in cui la voce non si era affievolita.

Ho controllato che la causa fosse proprio questa. Togliendo al simulatore esattamente i messaggi che l'FM-1 vero aveva
perso, il simulatore fa quello che ha fatto il tuo FM-1, sonda per sonda.

## Come va adesso

Il Pi manda **un messaggio alla volta** e aspetta che l'FM-1 l'abbia preso.

* Quasi tutti i messaggi hanno una risposta dell'FM-1 (ogni mossa ce l'ha dalla 0.44). Il Pi manda il messaggio dopo
  quando la risposta è arrivata.
* Le luci della REGIA e il vigore delle voci non hanno risposta: dopo di loro il Pi aspetta 25 millesimi di secondo.
  Il giro più lungo che il tuo FM-1 ha fatto nelle quattro prove è di 13.
* Se una mossa resta senza risposta per tre decimi di secondo, il Pi **la rimanda**. Lo fa fino a tre volte, poi la
  lascia perdere e lo scrive nel log del grid.

Costa qualche millesimo di secondo a messaggio. Le tre mosse che il pilota manda all'inizio dell'ultima battuta
escono in qualche centesimo di secondo, e valgono dalla frase dopo: quello che senti non si sposta.

Vale per il **pilota**, per il **giardino** e per le **luci della REGIA**. La libreria, l'editor e i pattern del Pi
(BEAT, COOK) parlano all'FM-1 come prima: hanno già le loro risposte e chiedono di nuovo da soli.

Con un FM-1 più vecchio della 0.44 le mosse non hanno risposta: il Pi le manda a tre decimi di secondo una
dall'altra e non le rimanda.

## La prova

La prova del banco è cambiata in cinque punti. Tre servono a vedere questo difetto, due tolgono degli errori che
erano della prova e non dell'FM-1.

**Vede i messaggi persi.** L'FM-1 conta da sempre i messaggi che non ha preso. Adesso la prova legge quel conto a ogni
sessione. Se non è zero lo dice nella riga della sessione (`PRESI: l'FM-1 non ha preso 3 messaggi del Pi`) e nel
rapporto, alla voce PRESI.

**Manda i suoi messaggi a turno con quelli del regista.** Anche la prova scrive all'FM-1 (gli eventi della sessione).
Adesso un messaggio della prova e uno del regista non partono più nello stesso istante.

**Il simulatore tiene un messaggio alla volta.** Così le prove che faccio qui prima di darti un file vedono quello che
vede il tuo FM-1. Con il Pi che manda i messaggi insieme, come fino alla 0.46.3, nel simulatore la sessione del pilota
ne perde 14 e quella del giardino con sette tracce 66. In più, nel simulatore una sonda della prova adesso tiene
fermo l'FM-1 per 11 millesimi di secondo, come sul tuo.

**Non conta più le sue pause come inciampi del clock.** Le righe 0.44/12 e 0.45/12 guardano se il clock inciampa. Nelle
tue prove risultavano NON a posto, ma il clock dell'FM-1 era giusto:

* ogni sonda della prova tiene fermo l'FM-1 una decina di millesimi di secondo, e il tick che cade lì parte in
  ritardo. Nel simulatore una sonda non costa niente;
* il programma della prova, sul Pi, ogni tanto si ferma da solo per uno o tre decimi di secondo (Python che riordina
  la sua memoria) e segna tutti insieme i tick arrivati nel frattempo.

Adesso i tick tenuti da una sonda non si contano. Durante una sessione Python non riordina più la memoria, e la prova
segna da sé i momenti in cui si è fermata. Quello che è dell'FM-1 lo dice l'FM-1: la riga è NON a posto se il suo
giro più lungo arriva a 25 millesimi, o se l'USB lo ha tenuto in attesa per 20. Sulle tue due raccolte, con la regola
nuova, la 0.45/12 è a posto.

**Due righe guardavano la cosa sbagliata.**

* La 0.42/11 (il grid riparte) leggeva l'ultima scritta dello schermo, e sull'FM-1 vero l'ultima era un'altra.
  Adesso conta le luci che l'FM-1 riaccende. Sulle tue due raccolte, con la riga nuova, è a posto.
* Il confronto con il simulatore segnava due celle del tablet come VALORI sbagliati. Le pagine avevano il valore
  giusto: il confronto le paragonava con una cosa che l'FM-1 aveva detto prima. Con la regola nuova, sulle tue
  raccolte dell'FM-1 completo quei due errori non ci sono più: la prova con le sole righe dà 0 errori, e in quella
  con tutte le sessioni resta solo la s014, di cui dico più sotto.

### Le righe del foglio

Due righe nuove, **tutte e due fatte dalla macchina**. In tutto la macchina fa 111 righe su 148.

| la riga | cosa guarda | dove |
| --- | --- | --- |
| 0.46.4/1 | i messaggi del pilota arrivano tutti: nel RESPIRO l'energia scende a 40, nella TENSIONE risale da lì, nel FINE va a zero, e l'FM-1 non ha lasciato cadere nessun messaggio | il banco |
| 0.46.4/2 | i messaggi del giardino arrivano tutti: sette tracce al giardino per due minuti, e l'FM-1 non ha lasciato cadere nessun messaggio | il banco |

Tutte e due le ho provate anche con il Pi che manda i messaggi insieme, come fino alla 0.46.3: lì risultano NON a
posto. La 0.46.4/1, guardata sulle tue due raccolte, dice quello che era successo: `nel RESPIRO l'energia scende a 40 -
NO: G en = 85`.

| la prova | le righe del foglio | quanto dura |
| --- | --- | --- |
| **l'FM-1 completo** | 63 righe, come prima | un'ora scarsa (82 sessioni); le righe da sole 20 minuti (43 sessioni) |
| **il banco** | 48 righe (erano 46) | un'ora (52 sessioni); le righe da sole 36 minuti (18 sessioni) |

## La prova sull'FM-1 vero (24 dicembre)

Il banco con «solo le righe del foglio», sul tuo FM-1 (0.46.3) con il Pi alla 0.46.4: 18 sessioni, **48 righe a posto
su 48**. Il 23 dicembre, con le stesse sessioni e il Pi alla 0.46.3, erano 37 su 46.

* **Nessun messaggio perso.** Il Pi ha mandato all'FM-1 1.469 messaggi, fra pilota, giardino, luci e pattern, e
  l'FM-1 li ha presi tutti. Il Pi non ha dovuto rimandare nessuna mossa: la risposta dell'FM-1 è arrivata al più
  tardi dopo 12 millesimi di secondo.
* **Le nove righe che erano NON a posto sono a posto**, e anche le due nuove:

| le righe | perché non andavano | il 24 dicembre |
| --- | --- | --- |
| 0.42/4, 0.42/8, 0.42/9, 0.46.1/3, 0.46.3/1 | un messaggio del pilota perso | a posto: nel RESPIRO l'energia scende a 40, nel FINE va a zero, la canzone salvata ha 6 scene |
| 0.44/4 e 0.44/12 | il pad rosso del giardino mai arrivato | a posto: il pad diventa rosso |
| 0.45/12 | la prova contava le sue pause | a posto: il programma della prova non si è mai fermato |
| 0.42/11 | la riga leggeva la scritta sbagliata | a posto: l'FM-1 riaccende 158 luci |
| 0.46.4/1 e 0.46.4/2 | sono nuove | a posto |

* **Uguale al simulatore.** Ho rifatto le 18 sessioni nel simulatore. Lo stato dell'FM-1 è lo stesso in tutte le 458
  sonde. Le note sono le stesse, 53.364, altezza e forza. Il pilota e il giardino hanno preso le stesse decisioni,
  nello stesso ordine.
* **Il clock.** Il tick più in ritardo è arrivato 6 millesimi di secondo dopo il suo momento (la riga ne tollera 8).
  Il giro più lungo dell'FM-1 è stato di 15 millesimi; il Pi, dopo un messaggio senza risposta, ne aspetta 25.

Con questa prova e le due dell'FM-1 completo del 23 dicembre (63 righe su 63), **tutte le 111 righe che fa la macchina
sono passate sull'FM-1 vero**. Restano le 37 righe a mano e il set intero.

## Due cose che ho visto e non ho risolto

* **Sei note in meno in una sessione a caso.** In una delle 82 sessioni dell'FM-1 completo (la s014) l'FM-1 vero ha
  suonato sei note in meno del simulatore, tutte sul canale 1, dopo un tasto toccato per 40 millesimi di secondo. Non
  ho capito perché. È una volta su 195 sessioni. La prova del 24 dicembre era il banco, e quella sessione non c'è: se
  torna in una prova dell'FM-1 completo la guardo di nuovo.
* **L'FM-1 che riparte lento.** Durante la prova l'FM-1 si riavvia a ogni sessione. Ogni tanto il Pi ci mette da 3 a
  17 secondi a ritrovarlo sull'USB, invece di uno: circa una volta su cinque il 23 dicembre, 8 volte su 19 il 24. La
  prova aspetta e va avanti. Succede almeno dalla 0.27 e non so ancora da cosa dipende.

## Per tornare indietro

`sagga-hub-0.46.3.zip` sul Pi. L'FM-1 non si tocca. I progetti non cambiano in nessuna direzione.

## Il firmware

Non cambia: resta `sagga-0.46.3.fwsc`, quello che hai già (610.272 byte, identità `FM-1_996`). Lo schermo dell'FM-1
continua a dire `SAGGA SEQ 0.46.3`, ed è giusto così. La pagina del Pi dice 0.46.4.

## Per chi guarda il codice

* `tools/sagga_grid_bridge.py`: `OneAtATime`, il turno. Ogni messaggio del `Regista`, del suo lettore di pattern
  (`PatternReader`) e del suo seminatore (`GardenSender`) passa da lì: uno fuori alla volta, il prossimo alla risposta
  (`frame_answer`: una MOSSA il suo ESITO con lo stesso KIND e A, un LEGGI il primo PATTERN di quella traccia, un pezzo
  di pattern il suo 34, una FRASE la sua RISPOSTA) o dopo `ONE_GAP_S` (25 ms) per REGIA LED e VIGORE. Una MOSSA senza
  risposta in `ONE_WAIT_S` (0,3 s) riparte, `ONE_TRIES` (3) volte in tutto. Delle luci che aspettano parte solo
  l'ultima. Il ciclo del bridge fa girare il turno da sé (`regista_tick`): un regista di un altro programma, con un
  `tick` suo, non resta fermo. Il protocollo del regista resta il 6: sull'FM-1 non cambia niente.
* `tests/host.c`: il simulatore tiene un messaggio alla volta come `firmware/src/usb.c` (`HOST_SXSLOT`, la parola
  `sxslot` nei copioni) e conta quelli che non prende; con `HOST_PROBE_MS` una sonda della prova costa un giro del
  ciclo. `tests/sagga_vivo.py` accende tutti e due.
* `tools/hub/sagga_banco.py`: i messaggi della prova nel turno del regista (`Regia.proprio`), e 3 ms fra due messaggi
  sulla stessa porta (`frames_apart`); `Guardia` segna i momenti in cui il programma si ferma (`fermate` nella
  raccolta); Python non riordina la memoria durante una sessione; `plan_set_last` per i VALORI.
  `tools/hwtest/sagga_hw_explore.py`: nei conti di una sessione entrano `sx_missed` e `gap_max`.
* `tools/hwtest/sagga_righe.py`: la regola nuova di `tempo` e il controllo `conto` (i conti di una sessione).
  `tests/sagga_explore_hw.py` e `tests/sagga_banco.py`: le voci PRESI e PROVA nel rapporto.
* `tests/sagga_foglio.py`: le righe 0.46.4/1 (sessione `p42a`) e 0.46.4/2 (sessione `g45a`); la 0.42/11 guarda le
  luci. Le impronte dei giardini delle prove non sono cambiate.
* I test: `t0464_one_at_a_time` nel bridge (37 controlli), `t0464_one_frame_slot` nel simulatore (10),
  `t0464_presi` nel programma del banco (22), i casi nuovi di `tempo` e `conto` nelle righe (11), i conti
  nell'esploratore dell'FM-1.
