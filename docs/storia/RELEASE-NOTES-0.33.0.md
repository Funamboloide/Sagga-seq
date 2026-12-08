# SAGGA SEQ 0.33.0 - Note di rilascio (l'FM-1 e il Pi: dopo la prova del 7 dicembre)

Questa versione cambia **l'FM-1 e il Pi**. Aggiorna tutti e due, prima il Pi e poi l'FM-1 (`docs/INSTALLA.md`).
I progetti salvati si aprono come sono. Un progetto salvato con la 0.33 si apre anche con la 0.32.

| il pezzo | il file |
| --- | --- |
| l'FM-1 | `sagga-0.33.0.fwsc` |
| il Pi | `sagga-hub-0.33.0.zip` |
| norns, la Gills | niente da fare |

I numeri fra parentesi sono quelli della tua lista del 7 dicembre.

## Il grid: i Launchpad staccati e riattaccati (10, 15) - il Pi

**Cosa non andava.** Tre cose, tutte nel programma del Pi che parla con i Launchpad (il bridge).

* Con un solo Launchpad attaccato il bridge diceva lo stesso all'FM-1 "il grid c'è". Sull'FM-1 compariva **GRID
  ATTACHED** e i pad restavano spenti.
* Quando riattaccavi il Launchpad il bridge guardava le porte **una volta sola**. Se in quel momento il Pi non
  sapeva ancora dare il nome alle porte del Launchpad, il bridge non guardava più: il grid restava spento finché non
  spegnevi e riaccendevi l'FM-1. È quello che ti è successo.
* Sinistra e destra erano decise dall'**ordine in cui il Pi trovava i Launchpad**. Cambiava l'ordine, si
  scambiavano i lati; e il Launchpad girato veniva letto come quello dritto.

**Adesso.**

* Senza due Launchpad il bridge dice all'FM-1 che il grid non c'è: sull'FM-1 leggi **GRID LOST**, non GRID ATTACHED.
* Finché il Pi vede due Launchpad e il grid non è partito, il bridge **guarda di nuovo**: quattro volte, una al
  secondo, poi ogni dieci secondi. Lo stesso mentre aspetta l'FM-1.
* Due secondi dopo la partenza il bridge **ridice tutto**: prepara di nuovo i Launchpad e chiede all'FM-1 tutte le
  luci. Lo richiede anche se l'FM-1 non manda luci per quattro secondi.
* **Sinistra e destra sono le prese USB.** La prima volta il Pi ricorda in quale presa è il Launchpad sinistro e in
  quale il destro (il file `grid_sides.json`, con i progetti). Da lì in poi il sinistro è quello attaccato alla presa
  sinistra, in qualunque ordine li accendi. Se sposti un cavo in un'altra presa, il Launchpad che non hai mosso tiene
  il suo lato.
* Il servizio riparte dopo un secondo (erano due) e **non si arrende mai** (dopo cinque partenze fallite in dieci
  secondi systemd lo lasciava fermo fino al riavvio del Pi).
* La pagina del Pi (`http://<il Pi>:8090`) ha il riquadro **IL GRID**: dice se il grid funziona e quali prese sono
  sinistra e destra. Due bottoni: **Scambia sinistro e destro** (una volta: resta così) e **Riavvia il grid**.

**Cosa devi fare tu.** Attacca ogni Launchpad sempre alla stessa presa USB. Se alla prima accensione sono al
contrario, premi **Scambia** sulla pagina, una volta.

## Un parametro non accende più un passo (17) - l'FM-1

Velocity, chance, ratchet, gate, condizione, nudge e ramp su un passo spento **lo lasciano spento**: sul pannello e
sul grid (le righe di velocity, chance, condizione, ratchet, gate, PLAIN, TIE, il nudge, il gate lungo). Il valore
resta scritto: il passo suona con quello quando lo accendi con il suo tasto. Solo una **nota** accende un passo.

Un **lock** di una lane su un passo spento (ENV + K1, la vista CC del grid) non accende il passo: la lane diventa
**TRIGLESS** da sola, così il CC parte lo stesso, senza nota. Lo schermo lo dice.

## SAVE in un secondo (14)

Il secondo SAVE, LOAD o CLEAR vale entro **un secondo** (erano tre). La domanda sparisce dallo schermo quando non
vale più.

## Le scene dopo le MOSSE (25)

**GLO da solo** apre sempre PERF sulle **scene**: i tasti neri sono le scene, anche se prima eri sulle MOSSE.
Le MOSSE restano su SEL + GLO.

## Gli strumenti sempre allo stesso posto (4, 7, 12, 19, 26, 27)

**Il progetto nuovo.** All'accensione senza niente di salvato, e con NEW PROJECT, le tracce sono già pronte:

| traccia | strumento | modo |
| --- | --- | --- |
| 1 | cassa | DRUM |
| 2 | basso | IN KEY + FOLLOW |
| 3 | secondo basso: sub, rumble, log drum | IN KEY + FOLLOW |
| 4 | rullante, clap, rim | DRUM |
| 5 | hat chiuso | DRUM |
| 6 | percussione: shaker, conga, tom, cowbell | DRUM |
| 7 | open hat, ride, crash | DRUM |
| 8 | lead, vox, balafon | IN KEY + FOLLOW |
| 9 | accordi, stab, piano | IN KEY + FOLLOW |
| 10 | pad | IN KEY + FOLLOW |
| 11 | arpeggio | IN KEY + FOLLOW |
| 12 | libera | DRUM |

Ogni traccia è lunga **32 passi**, sul canale del suo numero, con la nota **C4**. LONG PATTERNS è su PHRASE: un
pattern della libreria di una battuta arriva come frase di due.

Quello che scrivi a mano nella prima battuta **non si ripete da solo** nella seconda. O scrivi anche la seconda
(OCT+ mostra i passi 17-32), o porti la traccia a 16 (HOME 1 K2, o SEL + K1 nella pagina dell'euclideo), scrivi, e la
riporti a 32: lo schermo dice `LENGTH 32: THE 16 STEPS REPEAT` e la seconda battuta copia la prima finché non la
tocchi. Dimmi se preferisci che una traccia nuova faccia così da sola.

**Il genere dà i nomi.** Quando cambi genere, le tracce vuote prendono il nome dello strumento di quel genere (la
traccia 3 è RUMBLE in techno, SUB in dubstep, LOG DRUM in reggaeton). Una traccia che ha già un pattern tiene il suo.

**BEAT è lo strumento della traccia.** Selezioni la traccia 5 e premi BEAT: arriva lo hat, senza toccare la
manopola. SEQ + SELECT sceglie ancora un'altra parte, finché non selezioni un'altra traccia.

**KIT e BAND mettono ogni parte sulla sua traccia**, in tutti i generi: la cassa è sempre la 1, lo hat sempre la 5.
Se il genere ha più parti di un tipo che tracce (tre percussioni), le altre vanno su una traccia dello **stesso
tipo** che il genere lascia libera (una percussione sulla 7 se il genere non ha open hat), poi sulla 12. Una
batteria non va mai su una traccia melodica. Se non c'è posto, la parte resta fuori e lo schermo dice quale
(`BATIDA BAND #1: 9 TRACKS, NO ROOM: RIM TOM`). Per questo BAND in THEORY ora carica tutte le tracce che hanno posto.

**La traccia 12 e lo Zynthian.** Le tracce di batteria sono cinque (1, 4, 5, 6, 7). In 16 generi su 21 il KIT ha
una sesta batteria, e va sulla 12: il ride in techno, hard techno e trance; una percussione in house, UK garage, UK
funky, batida e drum+bass; il crash in jungle e hardcore; la conga in reggaeton, gqom e balani; il tom in footwork e
baile funk; il clap in electro. Sul tuo set il canale 12 è lo Zynthian: se la 12 è vuota, la band la suona lì.
Due modi per decidere tu:

* la vuoi **dalla riserva**: metti la traccia 12 su un canale 13-16 (HOME 1 K1), cioè su una traccia libera dell'M8 2;
* **non la vuoi**: una traccia senza ruolo con qualcosa di scritto non viene toccata. Scrivi i tuoi campioni sulla 12
  prima di caricare una band, e la parte resta fuori (`NO ROOM: RIDE`).

Dimmi se preferisci che KIT e BAND non tocchino mai la 12.

**Fra KIT e BAND** (19). La lista di BEAT (SEQ + SELECT, o la riga 2 della vista BEAT del grid) finisce con:
**KIT** (le batterie), **KIT+BASS** (le batterie e i due bassi), **IN KEY** (tutto tranne le batterie), **BAND**
(tutto). Scegli e premi BEAT. Premi BEAT ancora: la variazione dopo (`TECHNO BAND #2`), sulle stesse tracce.
SEQ + nero 7 resta KIT, tenuto resta BAND.

**Le batterie suonano C4** (7). Una traccia DRUM tiene la sua nota: C4 su una traccia nuova, quella che scegli tu
dopo. KIT e BAND non la cambiano più (prima mettevano la nota General MIDI: 36, 38, 42).
Se usi una drum machine su un canale solo: vista PROJ del grid, riga 4, pad 14 (THE DRUM TRACKS ON CHANNEL 10).
Mette le batterie sul canale 10 e dà a ognuna la sua nota General MIDI, anche ai passi già scritti.

## Le finestre: traccia e pattern (5)

**HOME tenuto** vale in ogni finestra, senza chiuderla: i tasti **bianchi 1-12** sono la traccia, i **neri 1-8**
sono il pattern della traccia (come PRESETS: subito da fermo, al QUANTISE in play). Tenendo HOME anche SELECT e
PRESETS sono traccia e pattern. I neri 9, 10, 11 restano l'altro banco, mute, solo.

## I MIDI FX nella finestra FX (22, 33)

La finestra FX ha **due pagine**. **OCT+** va alla seconda, **FX 2/2: i MIDI FX** della traccia. Lì i tasti
**bianchi 1-11** accendono e spengono subito l'effetto (HARM, OCTAVE, ECHO, VEL CURVE, CHANCE, RANDOM, NOTE FILTER,
GATE, GLITCH, ROLL, ACCENT): il tasto è acceso se l'effetto suona. K1 mostra l'effetto, K2-K4 sono i suoi valori.
OCT- torna alla prima pagina. Non serve più passare da HOME 6 e da SEQ + bianco 6 (che restano).

Cambia una cosa: **ECHO ALL** era FX + OCT+. Ora è **OCT+ dalla seconda pagina** (dalla prima: OCT+ due volte).
MACROS 0 resta FX + OCT- dalla prima pagina.

## La scelta rapida dice quante sono (1)

Le luci c'erano già: con una finestra aperta, tenendo SEL, i tasti che scelgono qualcosa sono accesi e il valore di
adesso lampeggia. Ora, quando premi SEL, lo schermo dice anche **cosa scegli e quanti tasti sono accesi**
(`PICK CHANNEL: 14 KEYS LIT`). Resta poco più di mezzo secondo; poi, se tieni ancora SEL, torna la riga che dice
quanto vale ogni tasto (`SEL+W1-10 10-100%  B 5-95%`). Il nero 11 passa alla manopola dopo. Se sul tuo FM-1 le luci
non si vedono, dimmi in quale finestra: nel simulatore si accendono.

## L'euclideo: i passi dalla sua pagina (11)

Nella pagina dell'euclideo (SEQ 1/8) lo schermo dice `5/16`: 5 colpi su 16 passi. Il 16 è la **lunghezza della
traccia**. Ora la cambi da lì: **SEL + K1**, da 1 a 64. Da fermo vale subito, in play alla battuta (come LENGTH di
HOME). K1 da solo resta il numero dei colpi. Con il progetto nuovo a 32 passi vedi `5/32`: SEL + K1 indietro fino
a 16 e hai `5/16`.

Non c'è ancora un ciclo più corto della traccia (5 colpi su 12 passi dentro una traccia da 32).

## EXPERIMENT non si sceglie più (30)

SEQ + PRESETS, i pad dei generi sul grid e il genere delle MOSSE lo saltano. Un progetto fatto con EXPERIMENT si
apre e suona come prima.

## SAGGA Mutes ha i solo (13) - il Pi e l'FM-1

Sotto i mute ci sono **SOLO 1-12**, **SOLO DRUMS / BASS / MELODIC** e **NO SOLO**. Vanno sul canale 12 (sul 14 non
c'erano più numeri liberi): sull'FM-1 serve **REMOTE 13 + 14** (SAVE + K2), come per SAGGA Live. Dopo
l'aggiornamento del Pi controlla che la cella SAGGA Mutes → FM-1 lasci passare il canale 12.

## Una pagina larga di prova: SAGGA Mutes Wide (21) - il Pi

Le pagine SAGGA sono strette e lunghe: quattro bottoni per riga, tante righe. In orizzontale si scorrono. Rifarle
larghe è il primo lavoro dopo questa versione. Intanto ce n'è **una di prova**: **SAGGA Mutes Wide**. Ha gli stessi
bottoni e gli stessi numeri di SAGGA Mutes, in **quattro righe da sedici**: i MUTE, i SOLO, i KILL, i RETRIG (RTRG);
in ogni riga le dodici tracce e poi i quattro gruppi. Aggiungila in RaspiMIDIHub come le altre pagine e collega la sua
uscita all'FM-1; usa lei o SAGGA Mutes, non tutte e due collegate.

Non l'ho vista su un tablet: so dal codice di RaspiMIDIHub che una pagina è larga quanto lo schermo, con le colonne
tutte uguali. **Guardala e dimmi** se è così che vuoi anche le altre (Live, Remote, Motori, Mod, Break).

Una correzione sulla stessa pagina: i bottoni SOLO avevano la luce arancione, che RaspiMIDIHub non disegna (ha verde,
giallo, rosso, blu): la luce non si sarebbe mai accesa. Ora sono gialli.

## Le risposte alle tue domande (2, 3, 6, 8, 16, 20)

**Perché le scene, se ci sono le snapshot? (2)** Una scena tiene: il pattern di ogni traccia, i mute, il Program
Change di ogni canale, i valori base delle lane, la tonalità. Una snapshot tiene tutto questo e in più le macro, le
impostazioni delle tracce, gli LFO, l'armonia, il tempo, i CC catturati e le patch. Per richiamare uno stato le
snapshot fanno di più. Le scene servono a tre cose che le snapshot non fanno: la **song** (è una fila di scene),
**MORPH** e il Program Change per scena. Se non usi la song, posso mettere le snapshot sui neri di PERF al posto
delle scene: dimmelo.

**MORPH (3).** Porta i valori base delle lane CC dalla scena che suona a un'altra (MORPH TO): è un passaggio lento
dei CC fra due scene, con la manopola MASTER o con PERF K1. Serve solo se due scene hanno le lane diverse. Nel
tutorial non c'è. Se non lo usi lo tolgo, e la manopola MASTER resta su TEMPO, FILTER, ENERGY: dimmelo.

**Preparare la sezione dopo sul tablet mentre l'FM-1 suona (6).** Oggi no: un progetto mandato dal Pi entra solo
allo STOP. Oggi puoi scrivere la sezione nei pattern 2-8 delle stesse tracce e lanciarla a tempo con una scena. Per
farlo dal tablet l'editor deve mandare i pattern nei pattern liberi del progetto che suona: lo faccio insieme al
punto 23.

**Annulla (8).** UNDO è SEQ + bianco 8 (tenuto: REDO); sul grid ha il suo bottone; dal remote è il CC 36. Torna
indietro di 32 righe di pattern: quello che riscrive gli step (gli strumenti di SEQ, i dadi, BEAT, KIT, BAND, COOK,
i chop, le lane cancellate). **Non** riporta indietro le manopole delle impostazioni, i mute, le scene, SAVE, LOAD,
CLEAR. Per quelle c'è RELOAD (SEL + SAVE): ricarica il progetto com'era all'ultimo SAVE. Quello che fai dall'editor
del Pi arriva come progetto intero: finché non fai SAVE sull'FM-1, lo slot è quello di prima.

**Allungare tutti i pattern insieme (16).** LONGER: nelle MOSSE (SEL + GLO) è SEL + nero 6, e SHORTER è SEL + nero 5.
Tutte le tracce diventano lunghe il doppio, alla fine della frase; ogni pattern ricomincia nella parte nuova. Dal
grid: SHIFT + DOUBLE. Dal tablet: LONGER su SAGGA Live, alla battuta.

**Lane CC e LFO su un canale solo (20).** Controllato nel codice e nel simulatore: una lane manda solo sul canale
della sua traccia; un LFO su CC manda solo sul canale scelto (LFO pagina 2, K2). Sull'M8 un CC arriva solo dopo il
MIDI learn della mappatura, sul canale dello strumento (manuale, «I due M8»). Una cosa nuova aiuta: un lock su un
passo spento ora parte lo stesso (prima no, se la lane non era TRIGLESS).

## Cosa NON c'è in questa versione

Queste cose le hai chieste e non sono fatte. Le faccio in quest'ordine (cambialo se vuoi):

1. **Le pagine SAGGA del tablet larghe in orizzontale** (21). Solo il Pi: non tocca l'FM-1. C'è già la prima, di
   prova (SAGGA Mutes Wide, qui sopra).
2. **Scrivere un pattern nuovo mentre la traccia suona il suo** (23). Tocca duecento punti del firmware: va fatto
   con calma e provato bene.
3. **BREAK e TAPE** (34, 35, 36): li tolgo dal pannello, come hai proposto (i progetti che li usano suonano ancora).
   Si possono rifare dopo il live.
4. **THEORY rifatta** (24, 28, 29, 31, i seed del 26, la seconda metà del 5): parametri tecnici da girare dal vivo al
   posto dei seed, e tracce che rispondono a quello che fa un'altra traccia. Se non viene bene, la tolgo dal pannello.
5. **RISER, DROP, ENERGY, ROLL** (32, 37).
6. **COOK ed EVOLVE con i pattern del Pi**, partendo da quelli dell'FM-1 (9).

Il firmware si ferma il 13 dicembre. Non so se ci sta tutto: quello che quel giorno non è pronto e provato resta fuori
dal firmware del live.

Due cose restano come sono:

* **I pattern della libreria** stanno nell'FM-1 come pattern di una battuta: è PHRASE che ne fa una frase di due, con
  la sua variazione. Pattern scritti da 32 passi sul Pi sono il punto 6.
* **Il taglio dell'audio sulla pagina del Pi** (18): d'accordo, il taglio lo fa il campionatore. La sezione resta
  sulla pagina, non la tocco; se vuoi la tolgo.

## Cosa non è provato

Niente di questa versione è stato provato sull'FM-1 vero, sui Launchpad veri o sul Pi vero. È provato nel
simulatore, che fa girare il codice dell'FM-1 stesso, e con Launchpad finti per il bridge.

* Il guasto del grid non l'ho potuto rifare qui. Ho trovato nel codice tre cause che danno proprio quello che hai
  visto, e le ho tolte. **Prova tu**: stacca e riattacca un Launchpad, poi tutti e due, con l'FM-1 acceso. Il grid
  deve tornare in pochi secondi. Se non torna, apri la pagina del Pi, guarda cosa dice IL GRID e premi Controlla la
  matrice: il file che esce mi dice cosa è successo.
* Test nuovi: cinque del simulatore (`t033_*`: i parametri sui passi spenti, SAVE e le scene, gli strumenti al
  loro posto in tutti i generi, HOME + neri, FX 2, la scelta rapida, EXPERIMENT, i solo, i passi dell'euclideo), uno
  del bridge (`t033_grid`), quelli della pagina del Pi e di SAGGA Mutes.
* Le mani a caso (il fuzz, con i controlli di memoria) ora girano due volte: dal progetto vuoto di prima e dal
  progetto nuovo della 0.33, quello che trovi sull'FM-1.
* Molti test vecchi sono cambiati, perché provavano il comportamento di prima (le parti in ordine di genere dalla
  traccia 1, le note General MIDI, una manopola che accende il passo).

## La dimensione

Il firmware cresce di 5.028 byte: 506.544 su 581.564 (la 0.32.6: 501.516). La RAM fissa cresce di 16 byte: 85.296 su
98.304 (la 0.32.6: 85.280). Lo spazio grande, dove sta il progetto, non cambia: 341.980 su 344.064 byte.
