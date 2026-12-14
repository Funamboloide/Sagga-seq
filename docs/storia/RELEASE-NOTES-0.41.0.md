# SAGGA SEQ 0.41.0

L'FM-1 e il Pi. Fa una cosa sola, quella che mi hai chiesto: **quello che scrivi in un pattern che non suona non cambia
più niente di quello che senti**. La traccia resta com'è finché quel pattern non entra.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.41.0.zip` | prima questo: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.41.0.fwsc` | poi questo: FIRMWARE, Installa |
| lo Zynthian (se lo usi) | `sagga-zynthian-0.41.0.zip` | come dice `SAGGA-ZYNTHIAN.md` |

Lo schermo dice `SAGGA SEQ 0.41.0` per tre secondi dopo l'accensione.

**Non l'ho provata sull'FM-1 vero**, solo nel simulatore. Il live è il 29: decidi tu se metterla prima. La 0.40.0, la
0.39.0 e la 0.38.0 restano pronte, e i progetti si aprono in tutte ([in fondo](#se-qualcosa-non-va) come tornare
indietro).

## Avevi ragione

Nelle note della 0.40 avevo scritto che caricare in silenzio un pattern cambiava subito lo swing e il GROOVE della
traccia, e l'avevo lasciato così. Era sbagliato lasciarlo. E rileggendo il codice ho visto che cambiava **più cose** di
quelle che ti avevo detto. Dalla 0.36 alla 0.40, caricare una parte in un pattern che non suonava cambiava subito,
sotto il pattern che stavi sentendo:

* lo **swing** e il **GROOVE** della traccia;
* **IN KEY** e **FOLLOW** (una parte melodica li accendeva, una di batteria li spegneva);
* il **punto da cui parte il loop**, che tornava allo step 1;
* la **sorgente** della traccia: COOK e GENRE LIVE ripartivano dalla parte nuova, anche sul pattern vecchio;
* con KIT e BAND anche lo **strumento** della traccia e l'**armonia accesa**;
* con i dadi e con COOK anche le **basi dei CC** (mandate subito al synth) e gli **LFO**.

Adesso non cambia più niente di tutto questo.

## In breve

| cosa fai, su un pattern che **non suona** | prima | adesso |
| --- | --- | --- |
| **BEAT** (SEQ + bianco 10) | cambiava subito swing, GROOVE, IN KEY, FOLLOW, sorgente | scrive gli step e basta. Lo schermo dice dove: `DUB HAT #1 > P5` |
| **KIT, BAND** | come BEAT, più lo strumento della traccia e l'armonia | scrive gli step e basta, su ogni traccia che scrive altrove |
| **i dadi, COOK, RANDOM** | cambiavano swing, GROOVE, basi dei CC, LFO, progressione | scrivono gli step e basta |
| **quando il pattern entra** | niente: era già cambiato tutto al caricamento | la traccia prende quello che il caricamento chiedeva, **in quel momento** |
| **UNDO** prima di lanciarlo | toglieva gli step, ma la traccia restava cambiata | non resta niente |

## Come funziona adesso

1. La traccia suona P1. **SEL + PRESETS** su P5: `T3 WRITES P5, P1 PLAYS`.
2. Carichi qualcosa: BEAT, KIT, BAND, un pattern del Pi, i dadi. Gli step vanno in P5. **Di P1 e della traccia non cambia
   niente**: nel simulatore ho confrontato ogni messaggio MIDI che esce con quelli che escono se non fai niente. Sono
   gli stessi, uno per uno, con gli stessi tempi e le stesse velocity.
3. P5 **aspetta**. Si salva con il progetto: se spegni e riaccendi, aspetta ancora.
4. Lanci P5 (**HOME + nero 5**, PRESETS, una scena, uno snapshot, la song, una chain). **Quando entra**, la traccia
   prende quello che il caricamento chiedeva: swing, GROOVE, IN KEY e FOLLOW, la sorgente, e l'armonia se quella traccia
   la guida. Diventa la stessa traccia che avresti avuto caricando la stessa cosa dove suona: nel simulatore ho
   confrontato anche questo, impostazione per impostazione e nota per nota.

Succede **una volta sola**: se poi torni a P1 e rilanci P5, P5 non porta più niente.

## KIT e BAND

Vale traccia per traccia.

* Le tracce che **scrivono dove suonano** cambiano subito, come sempre.
* Le tracce che **scrivono altrove** ricevono gli step e aspettano. Lo strumento della traccia e l'armonia accesa
  arrivano quando il loro pattern entra. Lo schermo dice quante sono: `DUB KIT #1: 6 TRACKS, 1 WAIT`.
* Se **tutte** le tracce scrivono altrove, una BAND intera non cambia una nota. Quando le hai lanciate tutte, il set è
  quello che la stessa BAND fa caricata dove suona (provato: le undici parti della BAND di UK GARAGE, una per una).
* L'armonia di una BAND: se almeno una traccia la sente subito, il genere dell'armonia cambia subito, come prima. Se
  nessuna la sente, cambia quando entra la traccia che guida l'armonia (gli accordi).

## I dadi, COOK e RANDOM

Su un pattern che non suona scrivono gli step e non toccano la traccia.

* **DICE GROOVE**: scrive le durate e gli accenti. Lo swing e il GROOVE restano.
* **DICE CC**: scrive i CC negli step, se hai acceso il bersaglio CC. Le basi non si muovono e al synth non arriva
  niente. Senza il bersaglio CC non ha niente da scrivere e lo dice.
* **DICE SEQ**: carica la parte, che aspetta come con BEAT. Non tira una progressione nuova.
* **DICE LFO**: lì non ha niente da fare. Lo schermo dice `DICE LFO: NOT ON A PATTERN THAT DOES NOT PLAY`.
* **DICE ALL**: rifà otto tracce intere (tonalità, armonia, modi). Se una di quelle otto scrive altrove non parte:
  `DICE ALL: NOT WHILE A TRACK WRITES A PATTERN IT DOES NOT PLAY`.
* **COOK** su un pattern che non suona cammina verso la variante dopo **di quel pattern**. La traccia non si sposta.

## COOK e GENRE LIVE ripartono dal pattern giusto

Ogni pattern adesso ricorda non solo il genere (0.40) ma anche **la parte e la variante** da cui è stato caricato.

Prima COOK ripartiva dall'ultimo caricamento della traccia, qualunque pattern fosse. Esempio: P1 è il charleston TECHNO,
in P5 carichi quello DUB e lo suoni, poi torni a P1. COOK su P1 camminava verso il charleston **DUB**. Adesso cammina
verso la variante dopo del TECHNO, come su una traccia che non ha mai avuto altro.

## Se ci ripensi

* **UNDO**, **CLEAR**, o degli step **incollati sopra** (PASTE): il pattern non aspetta più. Lanciato, non porta niente.
* I dadi tirati sopra una parte che aspettava, poi **OCT-**: torna la parte di prima, e aspetta di nuovo.
* Sul grid, **SHIFT + un bottone dei pattern** copia il pattern che scrivi in un altro: se aspettava, aspetta anche la
  copia.
* **TEMP**: se lanci il pattern mentre tieni TEMP, la traccia prende le sue impostazioni finché tieni. Quando lasci
  torna tutto com'era, e il pattern aspetta di nuovo.

## Altre cose trovate cercando

Per fare questa modifica ho riletto tutto quello che scrive in un pattern. Ho trovato quattro errori vecchi.

* **TEMP non rimetteva a posto il GROOVE** (dalla 0.16) né il genere del pattern (dalla 0.40). Un BEAT fatto tenendo
  TEMP lasciava il GROOVE nuovo anche dopo. Adesso torna tutto.
* **OCT- dopo un DICE GROOVE non rimetteva il GROOVE**, solo lo swing (dalla 0.16). Adesso li rimette tutti e due.
* **I dadi e il pattern che scrivi** (dalla 0.36). Tiri i dadi su P1, poi vai a scrivere P5 con i dadi ancora in
  attesa, e tiri di nuovo: i tiri venivano rifatti dentro P5, che nessuno aveva messo da parte. OCT- rimetteva P1 e
  lasciava P5 pieno. Adesso, se la traccia è andata a scrivere un altro pattern, il tiro di prima viene tenuto (come
  quando usi un altro strumento dopo i dadi) e quello nuovo è solo di P5.
* **I dadi su una traccia BREAK che scrive altrove** (dalla 0.36) cambiavano il pattern che **suonava**, e OCT- non lo
  rimetteva. Adesso tirano nel pattern che scrivi. Non credo tu usi le tracce BREAK nel set, ma era lo stesso errore.

## Quello che resta com'è

* **Lo swing e il GROOVE sono della traccia**, uno solo qualunque pattern suoni. Un pattern che aspettava li porta
  una volta, quando entra. Se poi torni al pattern di prima, quello suona con lo swing che la traccia ha in quel
  momento. Fare in modo che **ogni** pattern rientri sempre con il suo swing è una modifica più grande (cambierebbe
  anche lo swing che metti a mano): se la vuoi, la faccio dopo il live.
* Gli step scritti a mano, RANDOM e i ritmi dei dadi senza genere non chiedono niente alla traccia: entrano e basta.
* Su un pattern che non suona, il bersaglio CC di COOK, RANDOM e DICE CC scrive solo sulle lane che hanno già una
  base. Prima, se non ce n'era nessuna, davano alla traccia la base 64 sulla lane 1: è un'impostazione della traccia,
  e non la toccano più.
* Uno **snapshot** riporta lo swing ma non il GROOVE (non l'ha mai tenuto). **RELOAD** lo stesso.
* Su una traccia BREAK, COOK su un pattern che non suona cambia il **nome** del CHOP sullo schermo. Quello che suona
  non cambia.

## Come provarla, in cinque minuti

1. Nuovo progetto, **BAND** di TECHNO (SEQ + nero 7 tenuto), PLAY.
2. Traccia 3 (il charleston). **SEL + PRESETS** quattro scatti: `T3 WRITES P5, P1 PLAYS`.
3. SEQ + PRESETS fino a DUB, **SEQ + bianco 10**: `DUB HAT #1 > P5`. Il charleston che senti **non deve cambiare in
   niente**, nemmeno negli accenti (nella 0.40 gli accenti cambiavano).
4. Tieni **HOME**: lo swing (pagina 2, K2) e il GROOVE (pagina 7, K3 e K4) sono ancora quelli di prima.
5. **HOME + nero 5**: alla fine del giro entra il charleston DUB, con il suo swing e il suo GROOVE.
6. Traccia 6 (il basso), stessa cosa con UK GARAGE: finché P5 non entra il basso non swinga. Quando entra, sì.
7. Se vuoi: SEL + PRESETS su P5 di un'altra traccia, BEAT, poi **SEQ + bianco 8** (UNDO) e HOME + nero 5. Entra un
   pattern vuoto e la traccia resta com'era.

Se uno di questi punti non va, dimmi quale.

## Se qualcosa non va

Rimetti `sagga-0.40.0.fwsc` nell'FM-1 e, se vuoi, `sagga-hub-0.40.0.zip` nel Pi.

* Un progetto salvato con la 0.41 **si apre nella 0.40** (e nelle versioni prima) com'è. Si perde una cosa sola: un
  pattern che aspettava entra con i suoi step e la traccia resta com'è. L'ho provato con il codice della 0.40.0 così
  com'è uscita: 40 progetti a caso, 30 con pattern che aspettano, tutti aperti e tornati indietro identici tranne
  quello.
* Un progetto della 0.40 si apre nella 0.41 com'è.
* **Il Pi va aggiornato insieme.** Con il Pi alla 0.40 l'FM-1 0.41 funziona, ma un progetto che passa dall'editor del Pi
  dimentica quali pattern aspettano.

## I test

* Otto scene nuove nel simulatore. Le due principali: tutto quello che si può caricare o tirare su pattern che non
  suonano, confrontando **ogni messaggio MIDI** con quelli di una prova dove non si fa niente; e una BAND intera
  caricata in silenzio su tutte le tracce, lanciate una per una e confrontate con la stessa BAND caricata dove suona.
  Poi: il lancio da scena, da snapshot, dopo un salvataggio e uno spegnimento; un pattern del Pi di dodici step; UNDO,
  CLEAR, PASTE, la copia del grid, TEMP; COOK; i dadi.
* Una regola nuova nell'esploratore (il programma che prova i gesti uno per uno): con una traccia che scrive un pattern
  che non suona, nessuno strumento, BEAT, KIT, BAND o dado può cambiare le impostazioni di quella traccia, gli step che
  suona o l'armonia. E una situazione nuova fatta così, con tutti i gesti.
* Il file dei progetti: il pezzo nuovo c'è solo quando serve; un file tagliato in qualunque punto non fa leggere oltre
  la fine. Una prova nuova contro la 0.40.0 vera (sopra).
* L'esploratore: 43.946 gesti, uno per uno, più 600 coppie. Nessun errore.
* Tutta la suite passa (nel simulatore 2.016 controlli).

## I numeri

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.40.0 | 0.41.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 512.032 byte | **517.552 byte** | 581.564 |
| la RAM fissa | 88.944 byte | 89.088 byte | 98.304 |
| la memoria dei progetti (pool) | 342.084 byte | 342.372 byte | 344.064 |

* Il firmware cresce di 5.520 byte: è il codice che fa aspettare i pattern e che tiene fermi gli strumenti e i dadi.
  Restano liberi circa 64 KB.
* La RAM fissa cresce di 144 byte. La memoria dei progetti cresce di 288 byte: tre per pattern (12 tracce per 8), per
  ricordare la parte, la variante e se il pattern aspetta.
* Il pacchetto è `sagga-0.41.0.fwsc`, 610.272 byte, identità `FM-1_991`.
