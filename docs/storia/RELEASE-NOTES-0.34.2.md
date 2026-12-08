# SAGGA SEQ 0.34.2

Solo il Pi, e una cosa sola: **le pagine SAGGA sul tablet sono larghe** (il punto 21 della tua lista).

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.34.2.zip` | da installare, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | nessuno | resta alla 0.34.1: un firmware 0.34.2 non esiste |

## Perché erano strette

Ho guardato come RaspiMIDIHub disegna una pagina. Su un tablet la fa larga **quanto chiedono le sue celle**, e mai più
di 900 punti. Una pagina con quattro celle per riga chiede poco: veniva una striscia larga circa 360 punti in mezzo
allo schermo, lunga da 14 a 19 righe (SAGGA Remote: più di due schermi). Per questo scorrevi tanto.

Nelle note della 0.33 avevo scritto che RaspiMIDIHub fa una pagina larga quanto lo schermo. Era sbagliato: si ferma a
900 punti. Più larghe di così le pagine non possono essere, a meno di cambiare RaspiMIDIHub.

## Come sono adesso

Dodici celle per riga, che riempiono tutti i 900 punti. Le righe sono poche e la pagina sta quasi tutta nello schermo.

| la pagina | righe | com'è fatta |
| --- | --- | --- |
| **SAGGA Live** | 5 | Le righe da quattro di prima restano gruppi da quattro, tre per riga, nello stesso ordine. I 12 MUTE in una riga sola, in fondo. |
| **SAGGA Remote** | 7 | Riga 1: PLAY, CONTINUE, STOP@BAR, RESTART, poi FILL .. PANIC, poi EXIT LOOP .. MUTE Q. Riga 2: i LOOP, i REP, il tempo. Riga 3: SCENE - / +, EVOLVE, FREEZE e **le otto scene**. Riga 4: SCENES, **MORPH lungo sei celle**, MORPH TO, le quattro macro. Riga 5: SNAPS e le manopole TRANSP. .. HEAT. Riga 6: **SNAP 1-8** con HARMONY, ECHO, WRITE LIVE, TAKE. Riga 7: **ogni STORE sotto il suo SNAP**, con CC CAPT., SEND SND, PATCHES. |
| **SAGGA Motori** | 6 | **Una colonna per traccia**, la traccia 1 a sinistra: una riga di MUTE, una di pattern (PAT), una di lunghezze (LEN), una di RETRIG, una di KILL. Sotto: TRACK, MODE, DICE, UNDO, KEEP DICE. |
| **SAGGA Mod** | 5 | Le manopole dell'LFO e quelle delle MOSSE in una riga. Sotto, L1-L8 e L9-L16 con i quattro THROW accanto. Poi le otto LANE in due righe da quattro, più lunghe di prima. |
| **SAGGA Break** | 4 | I sedici pad quattro per quattro come prima (la slice 1 in basso a sinistra), larghi il doppio. Accanto le mosse, TAKE e le manopole. |
| **SAGGA Mutes** | 4 | La pagina di SAGGA Mutes Wide: una riga di MUTE, una di SOLO, una di KILL, una di RETRIG. |

SAGGA Remote è la più lunga: su uno schermo basso l'ultima riga (gli STORE) resta appena sotto, con un piccolo scorrimento.

La figura `pagine-larghe-0.34.2.png` le mostra tutte e sei. È un disegno fatto con il foglio di stile di RaspiMIDIHub,
non una foto del tablet.

## Non c'è niente da ricollegare

Sono **le stesse pagine**: stesse celle, stessi numeri MIDI. Restano i collegamenti nella matrice, le etichette che
avevi cambiato e i numeri che avevi riassegnato. Aggiorni il Pi e le trovi larghe.

Qualche etichetta è più corta, perché sulle pagine larghe deve stare nella sua cella:

* Live: GRV AMT (GROOVE AMT), FX AMT (FX AMOUNT).
* Remote: PLAY (PLAY/STOP), STOP@BAR, MUTE Q (MUTE QUEUE), TRANSP. (TRANSPOSE), EVO AMT (EVOLVE AMT), CC CAPT.
  (CC CAPTURE), SEND SND (SEND SOUND).
* Motori: PAT 1-12 e LEN 1-12 (PATTERN, LENGTH).
* Mod: PROGR. (PROGRESSION).

## Se le vuoi strette

Le pagine di prima ci sono ancora, per un telefono tenuto in piedi. Sulla pagina del Pi c'è una sezione nuova,
**LE PAGINE DEL TABLET**, con due tasti: **Larghe** e **Strette**. Cambiano tutte e sei insieme.

Quando cambi, **RaspiMIDIHub riparte**: per una decina di secondi il MIDI che passa dal Pi si ferma e le sue pagine
spariscono. Non farlo mentre suoni. Se hai cambiato la matrice e non l'hai salvata, salvala prima.

**SAGGA Mutes Wide** resta com'è. Adesso è uguale a SAGGA Mutes: puoi tenerne una sola. Nella mia prova in browser
MUTE 10 e MUTE 12 erano un filo più larghe della cella: andavano su due righe e il loro tasto scendeva più in basso
degli altri. Se sul tuo tablet succedeva, ora non succede più, su tutte e due le pagine.

## Una correzione su SAGGA Live

La manopola **OCTAVES** dell'ARP mostrava i nomi sbagliati: con 1 ottava era vuota, con 2 diceva X1, con 3 diceva X2.
Ora dice X1, X2, X3. Il valore che mandava all'FM-1 era giusto: era sbagliata solo la scritta.

## Cosa ho provato e cosa no

**Non le ho viste su un tablet e non le ho provate su un Pi vero.**

* Ho disegnato ogni pagina in un browser con il foglio di stile di RaspiMIDIHub 6.0.1, e ho fatto misurare al browser
  la larghezza di ogni etichetta: stanno tutte nella loro cella, su una riga. Il carattere di quella prova è largo
  circa come quello di un iPad; su Android è un po' più stretto, quindi lì c'è più margine.
* I test controllano che le pagine larghe abbiano le stesse celle delle strette (nome, canale, numero, tipo), che
  nessuna cella stia sopra un'altra, e che le pagine strette siano identiche a quelle della 0.34.1, cella per cella.
* Il tasto Larghe / Strette è provato con un RaspiMIDIHub finto: scrive la scelta, chiede di far ripartire
  RaspiMIDIHub, e la pagina SAGGA legge la stessa scelta. Il riavvio vero non l'ho provato.
* Tutta la suite dei test passa.

Se sul tuo tablet un'etichetta va su due righe o tocca quella accanto, dimmi quale e la accorcio.

## Cosa manca

Adesso faccio **THEORY**, come mi hai ricordato. È il lavoro più grosso e tocca il firmware, quindi viene prima degli
altri.

1. THEORY rifatta: parametri dal vivo al posto dei seed, una manopola che cambia tutte le tracce insieme, una traccia
   che risponde a un'altra, pensata su due battute.
2. Scrivere un pattern nuovo mentre la traccia suona il suo.
3. BREAK e TAPE via dal pannello.
4. RISER, DROP, ENERGY e ROLL rivisti.
5. COOK ed EVOLVE anche con i pattern del Pi.
6. Il manuale: le lezioni e le tabelle dei generi con i numeri di traccia nuovi, a firmware fermo.

Il firmware si ferma il 13 dicembre e il live è il 29.
