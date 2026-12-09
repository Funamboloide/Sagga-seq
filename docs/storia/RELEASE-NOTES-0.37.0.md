# SAGGA SEQ 0.37.0

L'FM-1 e il Pi: gli ultimi punti della tua lista prima che il firmware si fermi per il live. **BREAK e TAPE fuori dal
pannello** (34, 35, 36), **RISER, DROP, ENERGY e ROLL rifatti** (32, 37), **BEAT e COOK vanno avanti nei pattern del
Pi** (9).

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.37.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.37.0.fwsc` | poi, dalla pagina del Pi: FIRMWARE (l'FM-1 fermo). Lo schermo dice `SAGGA SEQ 0.37.0` |

Aggiorna tutti e due: le pagine del tablet e l'editor della 0.37 non offrono più TAPE e BREAK, come l'FM-1. I progetti
non cambiano: la 0.36 apre quelli della 0.37 e la 0.37 apre tutti quelli di prima.

## Perché

Mi avevi scritto:

* *Tape se lo teniamo devo vedere gli step registrati e accesi, al momento non mi serve quindi se serve spazio levalo.*
  *Midi fx nel tape non vanno.* *Break non suona una traccia di 16 step, si ferma prima e aspetta di ricominciare. In
  generale break è un casino, o lo levi tanto ora non lo uso...*
* *Roll fa cagare.*
* *Riser bho, cosa dovrebbe fare, come si rende efficace? Rendilo efficace se è sbagliato, e il Drop è un casino,
  energy a 100 fa un po' baccano, è confusionario. L'energy è più confuso che carico.*
* *Beat e cook devono lavorare anche con i pattern del Pi, da quelli di FM-1, in maniera fluida.*

## TAPE e BREAK: fuori dal pannello

Il modo di una traccia adesso è **FREE, IN KEY o DRUM**. Vale per HOME 4 K1, per il PICK (HOME + SEL + un tasto), per il
grid (vista TRACK pad 14 della riga 4, vista PROJ riga 4) e per la manopola MODE del tablet (SAGGA Live e SAGGA Motori).

* Una traccia TAPE o BREAK di un progetto fatto prima (o di un file MIDI caricato dal Pi, che diventa TAPE) **suona come
  prima** e tiene le sue pagine. SEQ 7 BREAK c'è solo quando la traccia scelta è una BREAK: con le altre, da SEQ 6 si va
  dritti a SEQ 8.
* Se cambi il modo di una traccia TAPE o BREAK, diventa FREE, IN KEY o DRUM e non torna più TAPE o BREAK.
* L'editor del Pi offre FREE, IN KEY, DRUM (e TAPE o BREAK solo sulla traccia che lo è già).
* Le slice di un break si suonano da una traccia **DRUM**: la sua nota PEN è la prima slice, le altre sono le note
  sopra. Il LEGGIMI che fa il taglio sul Pi adesso dice così.
* La pagina **SAGGA Break** del tablet resta (serve a una traccia BREAK di un progetto vecchio; sulle altre tracce i pad
  suonano le loro note). Se non la usi, toglila dal RaspiMIDIHub.

Con questo i punti 34, 35 e 36 sono chiusi: TAPE e BREAK non si scelgono più. Lo spazio in memoria non serviva, quindi
il motore resta: un progetto vecchio non perde niente.

## ENERGY: carica, non confusione

Sopra 50 l'energia adesso **carica** il pezzo invece di riempirlo di tutto:

* **i charleston e le percussioni** suonano più fitti (fino a +40 a 100);
* **il rullante e il clap** prendono al massimo un colpo fantasma o due (+10);
* **la cassa, il basso, gli accordi e le melodie restano come sono scritti**: niente note in più;
* la velocity sale meno (+12 a 100, prima +20), il filtro si apre come prima, le note restano lunghe come sono scritte
  (prima +10 %);
* gli accordi non prendono più la settima (lo fa TENSION, SEQ 8 K4).

Sotto 50 è come prima: tutte le parti più vuote (la cassa mai), più piano, più corte, più scure.

## RISER: il rullante che accelera

RISER (nero 3 nelle MOSSE) adesso fa una salita vera, nelle ultime battute della frase: le ultime 4 di una frase da 8 o
16, **le ultime 2 di una frase da 4** (prima non si poteva).

* L'energia sale fino a 100 (charleston più fitti, filtro che si apre).
* **Il rullante rulla**: la prima traccia IN che è uno SNARE (se non c'è un CLAP, poi un RIM; una batteria in 1/16)
  lascia il suo pattern e suona quarti, poi ottavi, poi sedicesimi, poi sedicesimi con l'ultimo battito in 32esimi,
  da piano a forte. In un riser da 2 battute: ottavi, poi sedicesimi e 32esimi.
* **Lo stacco**: nell'ultima mezza battuta la cassa e il basso tacciono, così l'uno della frase dopo arriva pieno.
* Alla frase dopo il rullante torna al suo pattern e l'energia torna al suo valore.

Lo schermo dice `RISER: T5 ROLLS, ENERGY UP` (oppure `RISER: ENERGY UP (NO SNARE IN TO ROLL)` se non c'è un rullante).

Con un DELAY negativo (HOME 7 K1) sulla cassa o sul rullante, lo stacco e il rullo cadono comunque dove devono. Solo una
cosa: i colpi del rullo che cadono su un passo vuoto del rullante escono a tempo di griglia, non in anticipo come quelli
dei passi scritti (succede lo stesso ai colpi che aggiunge THEORY). Con un DELAY di qualche millisecondo non si sente.

## DROP: tornano quelli che erano usciti

DROP (nero 4) adesso:

* nell'ultima battuta fa il FILL e, nell'ultima mezza battuta, **cassa e basso tacciono** (lo stesso stacco del RISER);
* al confine della frase **tornano dentro le tracce che erano state tolte** (THIN, un OUT, i mute del viaggio). Le
  proposte che non hanno mai suonato **restano fuori**: prima entrava tutto quello che aveva delle note, ed era il caos;
* l'energia va **a 85** subito (prima 100). Se era già più alta resta lì.

Lo schermo dice per esempio `DROP: 2 TRACKS BACK, ENERGY 85`.

## FILL: solo la batteria

Il FILL (nero 1, ed è anche dentro il DROP) adesso riempie **il rullante, i charleston e le percussioni**. La cassa, il
basso e gli accordi suonano come sono scritti. Prima prendevano colpi in più anche loro.

## ROLL: dove serve

Il ROLL degli effetti MIDI (FX 2) adesso mette i rulli **sui passi che portano a un battito**. K4 (HOW OFTEN) dice
quanti passi della battuta rullano, in quest'ordine: prima l'ultimo passo della battuta, poi quelli subito prima di
ogni battito, poi quelli due passi prima, e così via; i passi sul battito per ultimi.

* 5 %: solo l'ultimo passo della battuta;
* 25 %: il passo prima di ogni battito (in 4/4: il 4, l'8, il 12, il 16);
* 50 %: anche gli ottavi in levare;
* 100 %: ogni nota, come prima.

È uguale a ogni battuta. Prima ogni passo tirava i dadi e il rullo cadeva ovunque, anche sul battito. Un ROLL nuovo
parte da **2 colpi (32esimi su una traccia in 1/16), RISING (cresce), 25 %**. Prima: 3 colpi, uguali, sempre.

Ho preso questo ROLL, quello degli effetti MIDI. Se intendevi un altro ROLL (il RATE ROLL dell'arpeggio, o il ROLL di
SCENA sulla Gills), dimmelo.

## BEAT e COOK nei pattern del Pi

Le variazioni dell'FM-1 e quelle del Pi adesso sono **una lista sola**:

* **BEAT di nuovo**, dopo l'ultima variazione dell'FM-1, carica la prima del Pi (`TECHNO KICK #13 (PI)`), poi le altre
  del Pi, e dopo l'ultima del Pi torna alla prima dell'FM-1. Non serve più girare SEQ + ALG.
* **COOK** cammina dall'ultima variazione dell'FM-1 verso la prima del Pi (`COOK KICK #13 (PI) ...`: la chiede al Pi e
  fa i suoi passi quando arriva), poi avanti nel Pi, e dall'ultima del Pi torna alla prima dell'FM-1.
* Una traccia caricata dal Pi va avanti con la variazione dopo del Pi (prima tornava alla prima dell'FM-1).
* Il Pi dice quante variazioni ha al primo BEAT o COOK di quella parte: quando arrivi all'ultima dell'FM-1 lo sa già.
* Se il Pi non risponde: `PI: NO ANSWER - COOK GOES ON WITH THE FM-1'S`, e COOK continua con quelle dell'FM-1.

EVOLVE non usa le variazioni della libreria (cambia il loop da solo, giro dopo giro), quindi non c'è niente da
collegare ai pattern del Pi. Il tuo punto 9 diceva BEAT e COOK: ci sono tutti e due.

## Una cosa piccola

L'editor del Pi, quando l'FM-1 non risponde all'invio dei pattern, adesso lo dice in italiano (`non risponde: è
acceso, con SAGGA SEQ 0.36 o dopo?`).

## Cosa ho provato e cosa no

**Niente sull'FM-1 vero, niente sul Pi vero, niente con il tablet in mano.** Tutto è provato sul simulatore e con
programmi che fanno finta di essere l'FM-1 e il Pi.

* I modi: HOME 4 K1, il PICK, i due pad del grid e il CC 113 del tablet arrivano solo a FREE, IN KEY, DRUM. Un progetto
  salvato con una TAPE e una BREAK (fatte con il pannello vecchio, che il simulatore sa ancora fare per le prove), riaperto
  con la 0.37: la TAPE suona la sua nota dove era, la BREAK suona il suo chop; SEQ 7 c'è solo con la BREAK; girando K1
  sulla TAPE diventa DRUM e non torna TAPE.
* L'energia a 0, 50 e 100 con cassa, basso, percussioni e rullante: la cassa e il basso uguali, le percussioni più fitte
  a 100 e più vuote a 0, il rullante al massimo due colpi in più, il basso 12 più forte.
* RISER su una frase da 8 e da 4: i colpi del rullante battuta per battuta (quarti, ottavi, sedicesimi, 32esimi), il
  volume che sale, la cassa e il basso che tacciono nell'ultima mezza battuta, la frase dopo come prima; nessun CC
  in più sul canale del rullante; lo stesso con cassa e rullante 15 ms in anticipo (DELAY -15).
* DROP dopo un THIN: le due tracce uscite tornano, la proposta resta fuori, l'energia a 85, lo stacco della cassa.
* Il FILL su cassa, basso e percussioni: le percussioni più fitte, cassa e basso uguali.
* ROLL a 5, 25, 50 e 100 %: i passi giusti, i due colpi che crescono; su una traccia in anticipo, gli stessi passi.
* BEAT dal #11 al #12, poi i tre del Pi, poi il #1; COOK dal #12 verso il #13 del Pi, arrivato, poi verso il #14 e il
  #15; il Pi che non risponde.
* L'editor nel browser senza schermo: i tre modi, una TAPE e una BREAK che mostrano il loro.
* Tutta la suite dei test passa, con il test a caso (fuzz) e i controlli della memoria.

Cosa provare per primo: una frase da 8 con cassa, basso, percussioni e rullante, RISER, e ascolta le ultime 4 battute.
Poi THIN, e alla frase dopo DROP. Poi l'energia a 100: deve suonare più carica, non più confusa.

## La dimensione

Il firmware cresce di 3.676 byte: 507.044 su 581.564 (la 0.36.0: 503.368). La RAM fissa cresce di 1.584 byte, quasi
tutti per il pattern del Pi che COOK aspetta: 88.656 su 98.304. Lo spazio grande, dove sta il progetto, non cambia:
341.988 su 344.064.

## Cosa resta

Il firmware si ferma il 13 dicembre: questa è l'ultima versione con cose nuove della tua lista. Dopo il 13: le lezioni
del manuale e le tabelle dei generi (solo testo, niente firmware). Se provando trovi qualcosa che non va, lo sistemo
fino al 13.
