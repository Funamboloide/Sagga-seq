# SAGGA SEQ 0.44.0

L'FM-1 e il Pi. Due cose: **l'humus del set**, cioè il giardino rifatto come lo intendevi tu, e **una revisione** di
tutto il lavoro delle ultime versioni, con due errori veri trovati e corretti.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.44.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.44.0.fwsc` | dopo, dalla pagina del Pi: FIRMWARE |

**Vanno messi tutti e due.** Il giardino e il pilota nuovi parlano con l'FM-1 in un modo che solo la 0.44 conosce: con
il Pi nuovo e l'FM-1 vecchio restano fermi, e la pagina del Pi dice di aggiornare l'FM-1. I progetti non cambiano: si
aprono come sono, e un progetto salvato con la 0.44 si apre anche nella 0.41. Il giardino e il pilota arrivano
**spenti**, come prima. I ruoli delle tracce restano quelli che abbiamo deciso: il giardino non ha più un suo ordine
delle tracce, prende i ruoli dalle tue.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1 e
il programma vero del Pi che si parlano. Prima di usarla fai la prova a mano che trovi [in fondo](#la-prova-a-mano).

## Il giudizio: HUMUS dentro SAGGA ha senso?

**L'idea sì. Come l'avevo fatta nella 0.43 no: aveva incasinato SAGGA.** Te lo dico chiaro, perché me l'hai chiesto.

Cosa non andava nel giardino della 0.43:

* **Faceva crescere roba di HUMUS, non tua.** Le sue specie, i suoi generi, i suoi semi. Tu volevi che il nuovo
  nascesse da quello che finisce nel tuo set.
* **Scriveva sopra il pattern che suonava.** Quello che c'era prima spariva.
* **Stava fuori da tutto quello che rende SAGGA uno strumento.** Fuori da UNDO, fuori dalla coda, fuori dalla scia:
  INDIETRO non lo vedeva e SALVA VIAGGIO non lo salvava. Una serata col giardino non diventava una canzone.
* **Cambiava le tue tracce**: ogni frase rimetteva la lunghezza, l'inizio e la divisione della traccia.
* **Era un doppione**: aveva i suoi generi, la sua tonalità, il suo ordine delle tracce, accanto a quelli di SAGGA.
  Erano circa 4.300 righe di HUMUS copiate dentro SAGGA.

Il tuo obiettivo è un sequencer dove **scrivere una canzone da zero e suonare siano la stessa cosa**. SAGGA questa
cosa ce l'ha già, ed è il **viaggio**: le frasi, la coda delle mosse, le proposte, la scia, INDIETRO, SALVA VIAGGIO.
Suoni, e quello che hai suonato diventa scene e canzone. Il giardino della 0.43 passava di fianco a tutto questo.

Quindi non ho aggiustato quel giardino: **l'ho rifatto dentro il viaggio**. Di HUMUS resta l'idea che ti piaceva,
quello che muore nutre quello che nasce. Il codice di HUMUS non c'è più.

## L'humus del set: cosa fa adesso il giardino

**I semi sono i tuoi pattern.** Ogni pattern che ha suonato almeno quattro battute e poi è **finito** diventa un seme
dell'humus, così com'era. Finito vuol dire:

* ne hai messo un altro al suo posto (un lancio, uno SWAP, una scena);
* la sua traccia è stata zitta per una frase intera (l'hai tolta, o l'ha tolta il pilota);
* ci hai scritto sopra;
* hai cambiato progetto;
* era una voce del giardino e il suo tempo è passato.

**Dai semi nasce un pattern nuovo**, sulle tracce che dai al giardino. Prende un genitore (prima i semi della stessa
traccia, poi della stessa famiglia, poi dello stesso gruppo; le casse nascono solo da casse e i rullanti da
rullanti), lo adatta al giro della traccia, a volte lo incrocia con un secondo genitore, e il vento lo muove un
poco: sposta un colpo, ne toglie o ne aggiunge uno, cambia un accento, una nota. Gli step con STEP LOCK restano.

**Nasce come nascono le cose in SAGGA.** Il pattern nuovo arriva come **proposta** in un pattern libero della
traccia: lo sceglie l'FM-1, e non è mai uno che hai scritto o cambiato tu. Nell'ultima battuta della frase il
giardino mette in coda uno **SWAP**. Lo vedi in coda, entra al confine di frase, e la scia lo ricorda. Quindi:

* **INDIETRO** toglie una nascita, come toglie una mossa tua.
* **SALVA VIAGGIO** fa scene e canzone di una serata col giardino.
* Il pattern che c'era prima **resta al suo posto**: lo rilanci quando vuoi.

**La canzone resta intera.** Un progetto ha otto pattern per traccia, e una canzone è fatta di quelli. Per questo il
giardino scrive solo dove non c'è niente della serata: un pattern vuoto, o uno suo che non ha mai suonato. Quando la
traccia non ha più posti così, **non scrive più niente: fa tornare i pattern che la traccia ha già**, di solito quello
che non suona da più tempo. Così a fine serata ogni frase della scia punta a un pattern che contiene ancora quello
che hai sentito. Se invece vuoi che continui a inventare all'infinito c'è **Ricicla** (pagina del Pi): su una traccia
piena riscrive il più vecchio dei suoi, e le frasi vecchie della scia trovano il pattern nuovo.

**L'ultima parola è tua.**

* Lanci tu un pattern su una traccia del giardino: quello resta per una vita, e il figlio che aspettava in coda si fa
  da parte.
* Cambi a mano una traccia del giardino (uno step, BEAT, il dado, COOK): il giardino se ne va da lì.
* **Raccogli** (pagina del Pi) tiene il pattern che la traccia suona: seme conservato, e se era del giardino diventa
  tuo.
* Da solo il giardino fa nascere solo dove la traccia si sente. Un tocco sul suo tasto semina anche su una traccia
  zitta o vuota.

**L'humus è del set.** Resta sulla scheda (`humus.json.gz`), così se riavvii il grid o spegni il Pi tra la prova e il
set non perdi niente. Se non lo tocchi per sei ore, la volta dopo è un set nuovo: restano solo i semi che hai
conservato. **Set nuovo** sulla pagina lo fa subito.

**Sul grid**: vista REGIA, seconda riga, come prima. Tasti 1-12 le tracce (accesa: la sua voce suona; rossa: sta
arrivando un pattern), 13 AUTOSEMINA, 14 VENTO (spento: quello che è finito torna com'era, niente di inventato), 15
GELA, 16 FINE (le tracce del giardino escono una per frase).

## Il pilota

Il pilota adesso **usa le mosse del viaggio**, le stesse che fai tu: le tracce di un gruppo escono o rientrano, FILL,
RISER, DROP, l'energia. Prima usava i solo dei gruppi sui canali remoti, messi a tempo dal Pi 40 millisecondi prima
del confine. Cosa cambia per te:

* **Non serve più il REMOTE su 13 + 14.**
* Quello che fa lo vedi **in coda**, ed entra **esatto** al confine (lo mette a tempo l'FM-1).
* È nella **scia**: INDIETRO toglie una sezione, SALVA VIAGGIO salva anche una serata guidata dal pilota. Prima i
  solo non finivano nella scia, e una serata col pilota si salvava sbagliata.
* **Una traccia che togli tu resta fuori** anche quando cambia la sezione. Una sezione fa rientrare solo le tracce
  che aveva tolto lei. (Solo il DROP del PIENO fa rientrare tutto, come fa sempre il DROP.)

## Gli errori trovati nella revisione

Ho riletto il lavoro delle ultime versioni e ho fatto girare tutti i test con due strumenti che trovano gli errori di
memoria. Ecco cosa è uscito.

**1. Un pattern mandato dal Pi sopra uno che "aspettava" (0.41).** Dalla 0.41, se carichi un BEAT in un pattern che la
traccia non sta suonando, le sue impostazioni (swing, GROOVE, ruolo) aspettano che quel pattern suoni. Se in quel
posto l'editor del Pi scriveva un suo pattern, l'attesa non finiva: quando lanciavi il pattern del Pi, la traccia
prendeva lo swing e il GROOVE del BEAT vecchio. Corretto, con un test che senza la correzione fallisce.

**2. Un pattern mandato di nuovo dopo un invio interrotto (0.36).** Se un invio dal Pi si fermava dopo il primo pezzo
e poi arrivava un altro pattern per lo stesso posto, il primo pezzo del nuovo veniva scambiato per una ripetizione
del vecchio. Il pattern usciva metà dell'uno e metà dell'altro. Corretto, con un test.

**3. Uno SWAP toglieva i solo.** Uno SWAP su una traccia che già suonava azzerava i solo, anche se non cambiava chi
suona. Corretto.

**4. Il pilota e la scia (0.42).** Già detto sopra: i suoi solo non finivano nella scia. Risolto passando alle mosse.

**5. Il README** diceva ancora che l'FM-1 era alla 0.41.1. Corretto.

**Cosa ho controllato senza trovare errori**: tutta la suite del simulatore con i controlli di memoria accesi, e 400
sessioni a caso (mani, grid, tablet, messaggi del Pi, e adesso anche il regista nuovo) con gli stessi controlli. Zero
errori. Il compilatore con tutti gli avvisi accesi segnala solo nomi di variabili ripetuti, che non sono errori.

**Una cosa che resta com'è**: la FRASE del regista (quella larga della 0.43) c'è ancora e occupa 3 KB di RAM. Il
giardino non la usa più, ma serve a un regista esterno come HUMUS REGISTA, quindi non l'ho tolta.

## Cosa cambia nell'FM-1

Il regista ha cinque messaggi nuovi (il "protocollo 3"; i dettagli sono in `docs/SAGGA-SEQ.md`):

* **TRACCE**: l'FM-1 dice al Pi cosa suona ogni traccia, quando cambia.
* **LEGGI / PATTERN**: il Pi legge un pattern mentre suona, a pezzi piccoli, senza far aspettare le note.
* **Un pattern del giardino**: l'FM-1 sceglie dove metterlo, non lo mette in UNDO, ed è la proposta della traccia.
* **MOSSA / ESITO**: il Pi mette una mossa nella coda del viaggio, e l'FM-1 risponde se l'ha presa.

Niente di tutto questo si muove se il giardino e il pilota sono spenti.

## Cosa è stato provato

* **Nel simulatore con il firmware vero**, 56 controlli nuovi sull'FM-1: cosa dice TRACCE, un pattern letto mentre
  suona con la cassa che resta a tempo, dove va un pattern del giardino, che non va mai sopra uno tuo né sopra uno che
  ha suonato, le mosse, i due errori corretti.
* **Il firmware vero e il programma vero del Pi insieme** (li faccio parlare nel simulatore finché sono d'accordo):
  una serata di 72 battute con il giardino sull'hat. Due pattern scritti, poi ritorni. Alla fine **ogni frase della
  scia punta a un pattern che contiene ancora esattamente i colpi sentiti in quella frase**, SALVA VIAGGIO dà i pattern
  e le battute suonate, i tuoi pattern sono come li avevi scritti, e la cassa non ha perso il tempo.
* **Il pilota e il giardino insieme**, sempre con il firmware vero: le sezioni si sentono come le vuole il pilota, e
  il giardino non fa mai rientrare una traccia che una sezione manda a riposo. Il suo SWAP in quel momento viene
  rifiutato e riprova quando la traccia torna.
* **Il giardino**, 109 controlli: i semi, le nascite, i ritorni, Ricicla, le tue mani, il set nuovo, il programma a
  parte, l'humus sulla scheda.
* **Il pilota**, 77 controlli, anche con il firmware vero: le sezioni si sentono come prima, e sono nella scia.
* **La pagina del Pi**, 287 controlli: il riquadro del giardino in tutti i suoi stati, ogni tasto.
* **Tutta la suite** passa, e i controlli di memoria non segnalano niente.
* **Non provato:** sull'FM-1, sul Pi e sul grid veri, e con le orecchie. La 0.42 e la 0.43 non le hai mai provate
  sull'hardware, quindi il pilota e tutto il regista nuovo girano per la prima volta sull'FM-1 vero con questa. Non
  ho visto il carico sul Pi 4, né quanto ci mette l'USB vero a far passare i pezzi di un pattern. E soprattutto: se i
  pattern che nascono **suonano bene** lo puoi dire solo tu.

## La prova a mano

Una mezz'ora, con l'FM-1, il Pi e il grid, le frasi di **4 battute** per fare prima (GLO 3 K2).

1. Installa lo zip e poi il firmware. Lo schermo dell'FM-1 dice `SAGGA SEQ 0.44.0`. Con giardino e pilota **spenti**
   suona un tuo progetto per un minuto: tutto come prima.
2. Dall'editor del Pi manda un pattern in un posto che non suona, poi lancialo: suona quello che hai mandato.
3. Pagina del Pi: IL GIARDINO → **Acceso**. Il riquadro dice **aspetta PLAY**.
4. Un progetto con cassa, hat e basso che suonano. **PLAY**, e aspetta due frasi.
5. Grid: tasto 5 fino a REGIA. Seconda riga, tocca il **pad 3** (l'hat). Il pad diventa rosso. Sullo schermo
   dell'FM-1 passa `GARDEN: T3 P2 SOWN` (o un altro numero di pattern: il primo libero). Nell'ultima battuta della
   frase in coda c'è uno **SWAP**.
6. Al confine di frase l'hat cambia, e il pad 3 resta acceso fisso. Guarda i pattern della T3: **P1 è ancora lì**.
7. **INDIETRO**: torna P1.
8. Lascialo andare dieci minuti. Nascono altri pattern; quando la traccia è piena, tornano quelli di prima. Sulla
   pagina del Pi vedi cosa suona, da quali semi viene, e cosa arriva dopo.
9. **Lancia tu** un pattern sulla T3: resta lui, per qualche frase.
10. **Scrivi uno step** sulla T3: il pad 3 si spegne. La traccia è tua.
11. **SALVA VIAGGIO**, poi STOP, poi fai suonare la canzone: deve essere la serata che hai fatto.
12. Pagina del Pi: **raccogli** su una traccia, e guarda l'humus. Poi **Riavvia il grid**: l'humus è lo stesso.
13. Pagina del Pi: IL PILOTA → **Acceso** (REMOTE lascialo com'è). REGIA, prima riga, pad 1. Le sezioni cambiano e in
    coda vedi le tracce che escono e rientrano. **Togli tu una traccia**: al cambio di sezione resta fuori.
14. Per tutta la prova **ascolta il tempo**, soprattutto quando un pad della seconda riga è rosso: la cassa non deve
    mai inciampare. È la cosa che il simulatore non può dirmi.

Se un passo non va come scritto, scrivimi cosa hai visto e sentito. Se puoi, dal Pi: `journalctl -u sagga-grid-bridge
-e`. Le righe che cominciano con `garden:` e `pilot:` dicono cosa hanno fatto.

## Se avevi la 0.43

* Il giardino, se era acceso, resta acceso ma riparte con l'**humus vuoto**: quello vecchio era fatto di semi di
  HUMUS, e viene lasciato da parte.
* `giardino.json`, se lo avevi scritto, ha parole nuove: `acqua`, `vento`, `incrocio`, `minimo_battute`, `semi`,
  `ricicla`. Le vecchie (`ordine`, `battute`, `generi`...) non servono più e sono ignorate.
* Il REMOTE su 13 + 14 al pilota non serve più. Se lo usi per altro, lascialo.

## Per tornare indietro

`sagga-0.41.1.fwsc` sull'FM-1 e `sagga-hub-0.42.0.zip` sul Pi (oppure la coppia 0.43.0). I progetti non cambiano in
nessuna direzione.

## I numeri

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.43.0 | 0.44.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 518.188 byte | **523.568 byte** | 581.564 |
| la RAM fissa | 92.208 byte | **92.368 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.116 byte | 342.116 byte | 344.064 |

* Il firmware cresce di 5.380 byte: i cinque messaggi nuovi del regista e le regole del giardino sull'FM-1.
* La RAM fissa cresce di 160 byte. Restano 5.936 byte liberi.
* Il pacchetto è `sagga-0.44.0.fwsc`, 610.272 byte, identità `FM-1_994`.

## Cosa resta

* La prova a mano qui sopra, sull'FM-1 vero.
* Le prove a mano ancora aperte della 0.41 (un pattern che aspetta e poi suona).
