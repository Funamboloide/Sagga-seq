# SAGGA SEQ 0.43.0

L'FM-1 e il Pi, e una cosa grande: **il giardino**. È HUMUS dentro SAGGA, senza i suoni di HUMUS: un grande EVOLVE
delle tue tracce. Sulle tracce che gli dai nascono delle voci, crescono, mutano, appassiscono e muoiono con le regole
del genere che suona, e al loro posto ne nascono altre. Quello che muore va nell'**humus**, i semi da cui nascono le
voci nuove, e l'humus resta sulla scheda da una sera all'altra.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.43.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.43.0.fwsc` | dopo, dalla pagina del Pi: FIRMWARE |

I progetti non cambiano: si aprono come sono, e un progetto salvato con la 0.43 si apre anche nella 0.41. **Il
giardino arriva spento**: finché non lo accendi, SAGGA fa quello che faceva la 0.42. I ruoli delle tracce restano
quelli che abbiamo deciso: il giardino scrive sulle tracce che accendi tu, e la T12 (la tua VOX) non è di nessuno.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri.** L'ho provata nel simulatore, con il firmware vero dell'FM-1
(la 0.43.0) che prende le frasi del giardino e le suona. Prima di usarla fai la prova a mano che trovi [in
fondo](#la-prova-a-mano).

## Cosa fa il giardino

Accendi una traccia e il giardino ci semina: all'inizio della frase dopo (le frasi delle MOSSE: 16 battute, oppure 4
o 8) nasce una voce. Cresce, e i suoi strati entrano sul confine delle frasi; passa per **seme, germoglio, fiore,
frutto** e **declino**, e muore. Quanto vive dipende dai suoi geni e dall'acqua; mentre vive il vento la fa mutare un
poco. Quando muore, a una delle frasi dopo ne nasce un'altra al suo posto (AUTOSEMINA). Il giardino segue
il genere che SAGGA suona (TECHNO fa crescere techno, GQOM gqom, DUB dancehall), la tonalità di SAGGA e i suoi
accordi: le tracce melodiche sono scritte sulla tonica, e se seguono l'accordo (FOLLOW) si muovono con lui come le
parti di SAGGA.

Il giardino **scrive frasi nei pattern delle tue tracce**, di due battute. Suonano i tuoi synth, con i tuoi canali, i
tuoi mute, le MOSSE, l'energia e gli effetti: il giardino cambia solo **cosa** suonano. Le tracce ricevono la loro
frase tutte alla stessa battuta, con gli accordi interi e le note lunghe quanto devono suonare. Niente di quello che
scrive finisce in UNDO: UNDO resta tuo.

## L'humus: la memoria di quello che muore

L'humus è la parte di HUMUS che ti piace di più, e adesso resta. Quello che muore ci va dentro:

* il **compost**: ogni voce che muore;
* le **spore**: una voce in frutto lascia un seme;
* il **raccolto**: le voci che raccogli tu dalla pagina del Pi (vedi sotto), conservate.

È una banca di 128 semi al massimo; i semi vecchi sbiadiscono e lasciano il posto ai nuovi, quelli conservati no.
Una voce nuova nasce, quando può, da un seme del suo genere e del suo tipo (una cassa da una cassa, un pad da un pad),
cambiato un poco: è figlia di quella che è morta. Se nell'humus non c'è niente per lei nasce dai semi del genere.

La 0.43 **tiene l'humus sulla scheda**: `humus.json.gz` nella cartella `sagga`, con i progetti. Si salva quando fermi
la musica, ogni dieci minuti mentre suona e quando il bridge si ferma. La prima sera il giardino parte dai semi di
HUMUS; la sera dopo parte da quello che è morto la sera prima. Il giardino della settimana dopo è figlio di quello di
stasera.

## Come si accende

1. Pagina del Pi: **AGGIORNA IL PI** con `sagga-hub-0.43.0.zip`. In alto: `SAGGA HUB 0.43.0`.
2. Pagina del Pi, **FIRMWARE**: `sagga-0.43.0.fwsc`, **Installa** (l'FM-1 fermo). Lo schermo dice `SAGGA SEQ 0.43.0`.
3. Pagina del Pi, riquadro **IL GIARDINO**: **Acceso**. Il grid si spegne un paio di secondi e riparte; il riquadro
   dice **aspetta PLAY**.
4. Grid: il **tasto 5** fino alla vista **REGIA**. La **seconda riga** è del giardino; la prima resta del pilota.

## Il grid: vista REGIA, seconda riga

| pad | |
| --- | --- |
| **1-12** | le tracce. Accesa: il giardino cresce lì; rossa: la sua voce sta morendo. Un tocco: ci semina (la voce nasce alla frase dopo; fino ad allora la traccia suona quello che aveva) oppure la lascia (la traccia tiene l'ultima frase) |
| **13** | AUTOSEMINA: quando una voce muore, a una delle frasi dopo ne nasce un'altra (acceso all'inizio) |
| **14** | VENTO: le voci mutano; spento, restano come sono nate (acceso all'inizio) |
| **15** | GELA: le vite si fermano e il giardino non scrive più niente; resta quello che suona |
| **16** | FINE: il giardino appassisce, una voce alla volta, finché le sue tracce tacciono (rosso mentre appassisce). Un tocco quando ha finito: un giardino nuovo |

Con due righe di regole le MOSSE sono dalla terza riga in giù (le tracce delle MOSSE sono sempre nella vista MOSSE).
La legenda del grid ha la riga nuova (pagina 10).

* **Una mano su una traccia del giardino** (uno step, BEAT, il dado, COOK): il giardino se ne va da lì. Il pad si
  spegne e la traccia tiene l'ultima frase scritta. Un tocco sul pad e il giardino ci torna.
* **Un genere nuovo** in SAGGA (BAND, GENRE LIVE, le MOSSE): le voci se ne vanno una alla volta e nascono quelle del
  genere nuovo.
* **STOP**: il giardino aspetta; al PLAY riprende.

## La pagina del Pi: IL GIARDINO

* In alto cosa fa: **cresce** o **aspetta PLAY**, su quali tracce, il genere di HUMUS, se è gelato o alla FINE.
* Per ogni traccia del giardino: la voce che ci vive e il suo stadio, con **raccogli**: quella voce diventa un seme
  conservato dell'humus, e da lei nasceranno altre voci, anche le sere dopo.
* L'humus: quanti semi, quanti conservati, da dove vengono (compost, spora, raccolto), e i più nuovi, ognuno con
  **conserva** (non sbiadisce mai), **lascia** (torna a sbiadire col tempo) e **togli**.
* **Terra nuova**: tutte le voci tornano nell'humus e il giardino riparte da lì.
* **Spento**: il bridge riparte senza giardino. Le tracce tengono l'ultima frase scritta.

## La frase più larga (l'FM-1 0.43)

Per il giardino l'FM-1 0.43 prende dal Pi frasi più ricche. Anche il pilota della 0.42 va come prima.

* **Una frase per ogni traccia**: le frasi di otto tracce, mandate nella stessa battuta, entrano tutte insieme al
  confine. Fino alla 0.42 ne aspettava una sola in tutto e alle altre rispondeva "occupato".
* **Gli accordi**: fino a sei note nello stesso step, come i tuoi. Prima restava solo l'ultima nota.
* **Le note lunghe**: da un passo e mezzo a 64 step, come le lunghezze di uno step. Prima al massimo due step.
* **Fuori da UNDO**: il Pi può chiedere che una frase non vada in UNDO (il giardino lo chiede sempre).
* **Due righe di regole** nella vista REGIA, quando il Pi ne accende 32.
* L'FM-1 dice al Pi quale versione delle frasi parla. Con un FM-1 più vecchio il riquadro IL GIARDINO dice di
  aggiornarlo, e il giardino scrive come può (una frase alla volta, note di due step al massimo).
* Il resto dell'FM-1 non cambia. Usa 3 KB di RAM in più: le frasi che aspettano, una per traccia.

## Le impostazioni

Di solito non serve niente. Se vuoi cambiare qualcosa, metti un file `giardino.json` nella cartella `sagga` della
scheda, con le stesse parole di `humus-regista.json` di HUMUS REGISTA. Le principali:

| la parola | di partenza | |
| --- | --- | --- |
| `"ordine"` | `"nuovo"` | quale traccia è cosa. `"nuovo"`: i progetti dalla 0.34 (T1 cassa, T2 rullante, T3 hat, T4 percussioni, T5 piatti, T6 basso, T7 sub, T8 lead, T9 accordi, T10 pad, T11 arpeggio, T12 di nessuno); `"il_set"`; oppure dodici parole |
| `"battute"` | `2` | quante battute ha una frase scritta: 1, 2 o 4 (`"battute_traccia": {"9": 4}` per una traccia sola) |
| `"nota_batterie"` | `60` | la nota delle batterie, la PEN dei progetti nuovi (`"note_traccia": {"1": 36}` per una traccia sola) |
| `"acqua"` | `0.7` | quanto vivono le voci |
| `"vento"` | `0.3` | quanto mutano |
| `"forma"` | `0.85` | quanto il giardino è coltivato: i livelli entrano ed escono sulla frase |
| `"generi"` | | quale specie di HUMUS cresce in un genere di SAGGA: `{"DUB": "minimal"}` |

Per esempio `{"battute": 4, "acqua": 0.9}`. Poi Riavvia il grid dalla pagina del Pi.

## Il Pi 4 lavora

Il giardino è un programma a parte, su un altro core del Pi 4, con priorità più bassa del bridge. Il tempo del grid e
dell'FM-1 non lo aspetta mai: il giardino prepara le frasi mentre la battuta suona, e l'FM-1 le mette al confine dopo.
Qui, su un core di un computer a 2,3 GHz, una battuta del giardino con undici tracce costa circa 11 millesimi; sul Pi 4
stimo da tre a cinque volte tanto, cioè meno di un decimo di secondo su quasi due secondi di battuta a 128 BPM. Non
l'ho misurato sul Pi.

Se il giardino si ferma o non risponde, il bridge e l'FM-1 vanno avanti; il riquadro dice **fermo**: Riavvia il grid.

## Se hai installato HUMUS REGISTA

HUMUS REGISTA 1.0 mette il suo regista dentro il bridge del grid. Con lui il giardino e il pilota restano spenti, e
i loro riquadri ti dicono perché. Il giardino fa quello che faceva HUMUS REGISTA, e in più tiene l'humus e scrive
accordi e note lunghe. Toglilo prima: dalla sua cartella, `sudo sh disinstalla.sh`. Se avevi cambiato il suo
`humus-regista.json`, rinominalo `giardino.json` nella stessa cartella `sagga`.

## Cosa ho provato e cosa no

* **Il firmware nel simulatore**: tre tracce con la loro frase nella stessa battuta, scritte tutte al confine; un
  accordo di tre note; note di 8 step, di un passo e mezzo e di 64; una frase fuori da UNDO; le frasi sbagliate
  rifiutate; la versione nello STATO; le due righe della vista REGIA.
* **Il giardino da solo**: cosa scrive, dove e quando; i tasti della seconda riga; una mano su una traccia; un genere
  nuovo; FINE e GELA.
* **L'humus fra due sere**: la prima sera i semi di HUMUS, lo STOP che scrive il file; la seconda sera il giardino
  riparte dal file, e le voci nuove sono figlie di quelle morte la prima sera.
* **Il programma a parte**, quello vero: le frasi che tornano e vanno all'FM-1 fuori da UNDO, i LED della seconda
  riga, il RACCOGLI della pagina, un giardino che muore (il bridge va avanti e la pagina lo dice).
* **Nel bridge**: il giardino si carica solo con `giardino.txt` acceso; HUMUS REGISTA lo tiene spento e la pagina lo
  dice; la prima riga resta del pilota.
* **La pagina del Pi**: Acceso e Spento, i comandi del giardino (solo dalla pagina stessa), cosa disegna il riquadro
  con un giardino che cresce, spento, fermo, con un FM-1 vecchio o con HUMUS REGISTA; ogni suo tasto è giusto.
* **Con il firmware vero dell'FM-1**, nel simulatore: il giardino su quattro tracce (la cassa, il basso, gli accordi,
  il pad), le sue frasi rimandate all'FM-1 al loro millisecondo. Tutte scritte, nessuna "occupato"; gli accordi suonano
  sul canale 9, le note lunghe del pad suonano lunghe.
* Tutta la suite passa (nel simulatore 2.031 controlli, nel giardino 43, nella pagina del Pi 273, nel bridge 438).
* **Non provato:** sull'FM-1, sul Pi e sul grid veri, e con le orecchie. Non ho visto il giardino sul Pi 4 (il suo
  carico, i suoi tempi), né l'humus su una scheda vera, né il giardino con i tuoi dodici canali del set.

## La prova a mano

Una ventina di minuti, con l'FM-1, il Pi e il grid come al live, le frasi di 4 battute per fare prima:

1. Installa lo zip e poi il firmware (vedi sopra). Senza giardino suona un tuo progetto per un minuto: tutto come
   prima. Con il pilota acceso la prima riga della REGIA va come nella 0.42.
2. Pagina del Pi: IL GIARDINO → **Acceso**. Il riquadro dice **aspetta PLAY**. Sulle MOSSE la frase di **4 battute**
   (GLO 3 K2).
3. Un progetto nuovo in TECHNO (o il tuo). Grid: tasto 5 fino a REGIA. Seconda riga: i pad 13 e 14 sono accesi
   (AUTOSEMINA, VENTO). Tocca i pad **1, 6, 9 e 10** (cassa, basso, accordi, pad).
4. **PLAY**. Alla frase dopo le quattro tracce cambiano insieme, sulla stessa battuta. Sulla T9 accordi interi, sulla
   T10 note lunghe. Frase dopo frase le voci crescono, mutano, a un certo punto un pad diventa rosso, e poi alla frase
   dopo quella traccia cambia voce. Sulla pagina del Pi: **cresce**, le quattro tracce, le voci con il loro stadio.
5. Scrivi tu uno step sulla **T2**, poi UNDO: torna via il tuo step, le frasi del giardino restano.
6. Metti mano alla **T6** (uno step): il pad 6 si spegne, la T6 tiene l'ultima frase. Ritocca il pad 6: alla frase
   dopo ci rinasce una voce.
7. Pagina del Pi: **raccogli** sulla T9. L'humus ha un seme in più, conservato, "raccolto".
8. **STOP**. Poi pagina del Pi: **Riavvia il grid**. Il giardino torna con lo stesso humus (gli stessi semi).
9. **PLAY**, poi il **pad 16 (FINE)**: le voci appassiscono una alla volta e le tracce tacciono. Un tocco sul pad 16:
   un giardino nuovo. Prova anche **GELA** (pad 15): niente cambia più finché non lo ritocchi.
10. Cambia genere (GENRE LIVE): le voci se ne vanno una alla volta e nascono quelle del genere nuovo.
11. Mentre il giardino scrive ascolta il tempo: il grid e il clock devono restare fermi come sempre, anche sul
    confine delle frasi.

Se un passo non va come scritto, scrivimi cosa hai visto e sentito (e se puoi `journalctl -u sagga-grid-bridge -e` dal
Pi: le righe che cominciano con `garden:` dicono cosa ha fatto).

## Per tornare indietro

`sagga-0.41.1.fwsc` sull'FM-1 e `sagga-hub-0.42.0.zip` sul Pi, come prima. I progetti non cambiano in nessuna delle due
direzioni. L'humus resta sulla scheda, e torna buono se rimetti la 0.43.

## I numeri

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.41.1 | 0.43.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 517.552 byte | **518.188 byte** | 581.564 |
| la RAM fissa | 89.088 byte | **92.208 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.372 byte | 342.116 byte | 344.064 |

* La RAM fissa cresce di 3.120 byte: le frasi che aspettano, una per traccia (fino alla 0.42 una sola, nella memoria
  dei progetti: per questo il pool scende di 256 byte). Restano 6.096 byte liberi.
* Il pacchetto è `sagga-0.43.0.fwsc`, 610.272 byte, identità `FM-1_993`.

## Cosa resta

* La prova a mano qui sopra, sull'FM-1 vero.
* Il manuale: il capitolo «La 0.43: il giardino».
* Altre idee per il Pi 4 (te le scrivo a parte).
