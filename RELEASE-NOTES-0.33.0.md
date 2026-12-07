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

**La traccia 12 e lo Zynthian.** In techno il ride finisce sulla 12 (la 7 è dell'open hat). Sul tuo set il canale 12
è lo Zynthian: se la 12 è vuota, la band ci suona il ride. Una traccia **senza ruolo con qualcosa di scritto** non
viene toccata: scrivi i tuoi campioni sulla 12 prima di caricare una band, e il ride resta fuori (`NO ROOM: RIDE`).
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

## Cosa NON c'è in questa versione

Non ho fatto tutto. Queste cose restano da fare, in quest'ordine:

1. **Scrivere un pattern nuovo mentre un altro suona** (23). Tocca duecento punti del firmware: va fatto con calma.
2. **THEORY rifatta** (24, 28, 29, 31, 26 per i seed): parametri tecnici da girare dal vivo al posto dei seed, sul
   modello di JIANT, e una manopola che muove tutte le tracce insieme. Il seed per ora resta com'era.
3. **RISER, DROP, ENERGY, ROLL** (32, 37).
4. **BEAT e COOK dentro i pattern del Pi** (9).
5. **TAPE**: vedere i passi registrati, i MIDI FX (34, 35). Hai scritto che adesso non ti serve: va per ultimo.
6. **BREAK** (36): nel simulatore una traccia BREAK di 16 passi li suona tutti. Mi serve sapere cosa dice lo schermo
   (SLICES, il chop) quando si ferma.
7. **La pagina del Pi in orizzontale** (21): non ho capito se è una richiesta. Non ho cambiato niente.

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

La scrivo qui quando GitHub ha costruito il pacchetto.
