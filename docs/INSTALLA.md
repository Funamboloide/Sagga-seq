# SAGGA SEQ - Installare e aggiornare

SAGGA SEQ è fatto di tre pezzi, e si installa con **due file**:

| il pezzo | il file | dove va |
| --- | --- | --- |
| **l'FM-1** (il sequencer, e il cervello del grid) | `sagga-X.fwsc` | nell'FM-1, dalla pagina del Pi |
| **il Pi** (la pagina, l'editor, la libreria, le pagine SAGGA di RaspiMIDIHub, il custode delle celle) | `sagga-hub-X.zip` | nel Pi |
| **il grid** (i due Launchpad) | lo stesso `sagga-hub-X.zip`: il bridge dei Launchpad è lì dentro | nel Pi |

Oggi l'FM-1 è alla **0.47.1** (`sagga-0.47.1.fwsc`) e il Pi alla **0.47.3** (`sagga-hub-0.47.3.zip`): la 0.47.3 e la 0.47.2
cambiano solo il Pi. Di solito i due file hanno lo stesso numero, non sempre: anche la 0.46.4 e la 0.46.2 cambiavano solo il Pi, e
così la 0.45.1, la 0.42.0, la 0.37.2, la 0.34.2 e quelle dalla 0.32.2 alla 0.32.5. Il manuale d'uso è il documento «SAGGA SEQ — Il manuale»; il
riferimento completo di ogni comando è [SAGGA-SEQ.md](SAGGA-SEQ.md); il grid è in [SAGGA-GRID.md](SAGGA-GRID.md); la pagina del Pi
in `tools/hub/LEGGIMI.md` (nello zip: `LEGGIMI.md`).

## Aggiornare (il caso normale)

Il tablet o il telefono sulla rete del Pi (`RaspiMIDIHub-XXXX`), la pagina `http://192.168.4.1:8090` (l'indirizzo del
Pi, porta 8090). Non mentre suoni: l'FM-1 si riavvia, e si riavvia anche RaspiMIDIHub.

1. **Il Pi**: **AGGIORNA IL PI**, scegli `sagga-hub-X.zip`, **Aggiorna il Pi**, conferma. La pagina sparisce per qualche
   secondo e torna con `SAGGA HUB X` in alto e il registro dell'installazione sotto il bottone, che finisce con
   `exit 0`.
2. **L'FM-1**: fermo (non in PLAY), collegato al Pi. **FIRMWARE**: carica `sagga-X.fwsc`, **Installa**. Non staccare il
   cavo. L'FM-1 si riavvia e lo schermo dice `SAGGA SEQ X` per tre secondi.
3. **Guarda** la sezione **LE CELLE DELL'FM-1**: dice se il Pi ha dovuto rimettere dei collegamenti fra l'FM-1 e le
   pagine dopo il riavvio (RaspiMIDIHub 6 li perde quando un dispositivo manca mentre salva: il Pi li rimette da solo).

I progetti negli slot dell'FM-1 e nella libreria del Pi restano. Il formato dei progetti è `SGQB` dalla 0.10. Si
possono saltare le versioni (dalla 0.27 alla 0.32 in un colpo, per esempio): valgono tutte le note qui sotto.
**Dalla 0.28** le tracce sono dodici: un progetto di prima si apre con le sue prime dodici tracce. Se torni alla 0.27,
apre i progetti della 0.28, senza le note 5-6 e le lane 7-8.
**Dalla 0.29** i generi sono 22: un progetto di prima si apre con ogni genere dove è andato (AMAPIANO come REGGAETON,
BASSLINE come UK GARAGE, GRIME come DUBSTEP, AFRO HOUSE come GQOM). Se torni alla 0.28, apre i progetti della 0.29:
BALANI come AFRO HOUSE, il BALAFON come un LEAD, PROG 7 e 8 come PROG 1, senza ROLL e ACCENT; le scale, i groove e le
forme d'accordo nuove tornano a quelle di partenza. Sul Pi i pattern e le progressioni che avevi salvato nei generi
tolti passano nei generi dove sono andati.
**Dalla 0.30** le scene sono 32, le snapshot 16, la song ha 128 entrate e le TAPE 3072 eventi: i progetti di prima si
aprono come erano. Se torni alla 0.29, apre i progetti della 0.30 con le prime 16 scene, 8 snapshot, 64 entrate e 1536
eventi. All'accensione l'FM-1 rimette anche i mute e la scena del progetto salvato (fino alla 0.29 solo il LOAD lo
faceva).
**Dalla 0.31** i tasti che erano delle tracce 13-16 sono i quattro gruppi (batteria, bassi, melodiche, tutte) e un LFO
può muovere un gruppo: i progetti di prima si aprono come erano. Se torni alla 0.30, apre i progetti della 0.31; un LFO
messo su un gruppo lo trova spento, sulla traccia 1.
**Dalla 0.32** i tasti e i pad che non facevano niente hanno un lavoro, e la manopola MASTER può muovere l'ENERGIA: i
progetti di prima si aprono come erano. Se torni alla 0.31, apre i progetti della 0.32; la manopola messa sull'ENERGIA
la trova sul TEMPO. La libreria del Pi mostra sul grid fino a 112 file (erano 64): aggiorna il Pi insieme all'FM-1.
**Dalla 0.32.1** la pagina SAGGA Remote arriva alle 32 scene e alle 16 snapshot (le manopole SCENES e SNAPS): mandano
numeri che solo l'FM-1 0.32.1 capisce, quindi aggiorna tutti e due. I progetti non cambiano.
**La 0.32.2 è solo del Pi**: fai solo il passo 1 (`sagga-hub-0.32.2.zip`); l'FM-1 non si tocca. Il bridge del grid si
ferma sempre quando deve (una prova del banco poteva lasciarlo fermo, con il grid spento fino al riavvio del Pi), la
domanda `PC TEST? SEL = YES` della prova resta sullo schermo, e le prove non lasciano più un progetto in più nella
libreria. Durante questo aggiornamento il Pi può metterci fino a un quarto di minuto in più: sta fermando il bridge
vecchio.
**La 0.32.3 è solo del Pi** anche lei: fai solo il passo 1 (`sagga-hub-0.32.3.zip`). Porta **DA ABLETON** sulla pagina:
i clip MIDI esportati da Ableton diventano un progetto a passi, ogni parte sul canale della sua macchina. Controlla la
tabella dei canali in quella sezione la prima volta (deve essere come la matrice di RaspiMIDIHub).
**La 0.32.4 non tocca né l'FM-1 né il Pi**: cambiano solo gli effetti del live. Su norns copia il nuovo `figo.lua`
(`tools/norns/figo/README.md`), sulla Gills carica `scena_aux.axp` se la usi su un bus o `scena.axp` in insert
(`tools/gills/LEGGIMI.md`).
**La 0.32.5 è solo della Gills**: FIGO e SCENA insieme (VARIAZIONI). Sul bus carica la patch del tuo effetto con le
variazioni (`tools/gills/microcosm_figo_scena.axp` o `chroma_console_figo_scena.axp`), o `figo_scena_aux.axp` da
sola. Gli effetti da soli sono in `tools/gills/effetti/` (Gills) e `tools/norns/effetti/` (norns). La prima volta con **Live**, guardando il carico DSP; poi **Upload to Internal
Flash** (`tools/gills/LEGGIMI.md`). L'FM-1, il Pi e norns restano come sono.
**La 0.32.6 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.32.6.zip`, poi `sagga-0.32.6.fwsc`).
L'FM-1: un passo che parte in anticipo (un DELAY, un NUDGE o un humanize negativo) arriva giusto al cambio di scena,
con il Program Change della scena prima di lui, dal pattern della scena; una traccia che la scena accende suona il suo
primo passo. Da qui i DELAY negativi si possono usare. Il Pi: in **DA ABLETON** la casella **nota M8 (N)**, e le
batterie per gli M8 arrivano già su N. I progetti non cambiano; se torni alla 0.32.1, si aprono come sono.
**La 0.33.0 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.33.0.zip`, poi `sagga-0.33.0.fwsc`).
Il Pi: il grid torna da solo quando stacchi e riattacchi un Launchpad, e sinistra e destra sono le **prese USB**
(attacca ogni Launchpad sempre alla stessa presa; se sono al contrario, sulla pagina del Pi **IL GRID → Scambia
sinistro e destro**, una volta). SAGGA Mutes ha i **solo**. L'FM-1: un parametro non accende più un passo spento; un
progetto nuovo ha già gli strumenti al loro posto (cassa 1, basso 2 ... arpeggio 11), 32 passi; KIT e BAND li mettono
sempre lì; le batterie suonano C4; i MIDI FX sono la seconda pagina di FX; HOME tenuto è traccia e pattern in ogni
finestra. I progetti salvati si aprono come sono, anche tornando alla 0.32.
**La 0.47.3 è solo del Pi** (`sagga-hub-0.47.3.zip`, AGGIORNA IL PI; l'FM-1 resta alla 0.47.1 e non va reinstallato).
**La pagina del Pi è più corta**: i riquadri del pilota e del giardino dicono in una riga che cosa fanno, e l'elenco dei semi si
apre con un tocco. **Il pilota segue anche i ripensamenti**: un DROP tuo e subito il pad di un'altra sezione, nella stessa
battuta; un DROP tolto dalla coda all'ultimo; il pad BUILD verso la fine, che faceva sparire l'OUTRO. Se hai già la 0.47.1 o la
0.47.2 metti solo lo zip. Se sei più indietro metti anche `sagga-0.47.1.fwsc`, dopo il Pi. I progetti non cambiano. Le prove del
banco hanno tre righe in più: 57, e in tutto 120 su 162. Per tornare indietro: `sagga-hub-0.47.2.zip`.
**La 0.47.2 era solo del Pi** (`sagga-hub-0.47.2.zip`, AGGIORNA IL PI; l'FM-1 restava alla 0.47.1).
**I pad delle sezioni del pilota fanno sempre quello che dicono**: il pad 10 (DROP) toccato una seconda volta fa un altro
DROP, il pad 11 (BREAK) toglie batteria e basso anche dopo un DROP tuo o dopo che li hai rimessi a mano. E **un DROP fatto da
te vale come il suo**: il pilota non ci mette più sopra il BREAK o la rullata del BUILD, e va avanti da lì. Se hai già la
0.47.1 metti solo lo zip. Se sei più indietro metti anche `sagga-0.47.1.fwsc`, dopo il Pi: con un FM-1 più vecchio i pad
vanno, ma il tuo DROP il pilota non lo vede. I progetti non cambiano. Le prove del banco vogliono l'FM-1 alla 0.47.1 e avevano
tre righe in più: 54, e in tutto 117 su 159. Per tornare indietro: `sagga-hub-0.47.1.zip`.
**La 0.47.1 era dell'FM-1 e del Pi**: prima lo zip del Pi (AGGIORNA IL PI), poi `sagga-0.47.1.fwsc` (FIRMWARE).
**Con il giardino acceso il DROP arriva pieno**, quello del pilota e il tuo: rientrano tutte le tracce in pausa, a volume
pieno, e per la prima frase del DROP non ne esce nessuna. Prima succedeva 15 volte su 100. E **su un set nuovo, con MUTATE
spento o la Mutazione a zero, il giardino parte**: i pad restavano rossi per sempre, adesso i tuoi pattern restano com'erano,
vanno in pausa e tornano. Senza giardino non cambia niente. Se metti solo il Pi, vale solo per il DROP del pilota, e non
sempre. I progetti non cambiano. Per tornare indietro: `sagga-hub-0.47.0.zip` e `sagga-0.47.0.fwsc`.
**La 0.47.0 era dell'FM-1 e del Pi** (`sagga-hub-0.47.0.zip`, poi `sagga-0.47.0.fwsc`).
**Le cose si chiamano con i nomi che usano tutti**, e fanno quello che facevano. Sull'FM-1 e sul grid MOSSE è MOVES,
REGIA è AUTO, i profili PALCO e SEMPLICE sono STAGE e SIMPLE. Le sezioni del pilota sono GROOVE, DROP, BREAK, BUILD,
OUTRO; le regole del giardino AUTO, MUTATE, FREEZE, OUTRO, e i suoi cursori Durata, Mutazione, Incrocio, Altre tracce,
Pausa, Fade, Memoria (i valori che avevi restano). Sul tablet la pagina Motori si chiama SAGGA Engines: l'aggiornamento
cambia il nome alla pagina che hai (se il nome gliel'hai dato tu, resta il tuo). **Il break tagliato a fette non c'è
più**: via il riquadro BREAK IN SLICE dalla pagina del Pi e la pagina SAGGA Break dal tablet, che l'aggiornamento toglie
da RaspiMIDIHub con le sue celle. **Nuovo**, sulla pagina del Pi, fa un progetto come lo fa l'FM-1. I progetti non
cambiano. Chi viene dalla 0.46 trova nella 0.47.3 anche tutto questo.
**La 0.46.4 era solo del Pi** (`sagga-hub-0.46.4.zip`, AGGIORNA IL PI; l'FM-1 restava alla 0.46.3):
**i messaggi del Pi arrivano tutti all'FM-1**. L'FM-1 tiene un messaggio del Pi alla volta, e uno che arriva mentre
quello di prima aspetta lo lascia cadere. Il pilota e il giardino li mandavano uno dietro l'altro: sull'FM-1 vero il
BREAK non si svuotava, l'OUTRO non scendeva a zero, il pad rosso del giardino non si accendeva. Adesso il Pi ne
manda uno alla volta e aspetta la risposta dell'FM-1; una mossa senza risposta la rimanda. La prova del banco conta i
messaggi che l'FM-1 non ha preso (`PRESI`, nel log e nel rapporto) e ha due righe in più: 48, e in tutto 111 su 148.
I progetti non cambiano.
**La 0.46.3 era dell'FM-1 e del Pi**: prima lo zip del Pi (AGGIORNA IL PI), poi `sagga-0.46.3.fwsc` (FIRMWARE).
Una correzione sola: **la frase che finisce con lo stop è nella cronologia**. Quando lo stop a fine battuta (FX + nero 10,
o l'OUTRO del pilota) cadeva sulla fine di una frase, quella frase restava fuori: dopo un brano del pilota SAVE +
bianco 16 salvava la canzone senza la frase dell'OUTRO. Adesso c'è (`SET SAVED: 6 SCENES AND THE SONG` dove diceva 5).
Uno stop a metà frase, BACK da fermo e la coda sono come prima. Dentro c'è tutta la 0.46.2. Le prove del Pi
dalla 0.46.3 in poi vogliono l'FM-1 alla 0.46.3. I progetti non cambiano.
**La 0.46.2 era solo del Pi** (`sagga-hub-0.46.2.zip`, AGGIORNA IL PI; l'FM-1 restava alla 0.46.1): **le prove a mano
le fa la macchina**. 105 righe su 142 del foglio delle prove sono dentro le due prove dell'ESPLORATORE DEL BANCO: quelle del
pannello, del grid e del tablet nell'FM-1 completo, quelle del pilota, del giardino e dei pattern del Pi nel banco. Il
log e il rapporto dicono riga per riga **a posto**, **NON a posto** o **non fatta**; nella tendina c'è **solo le righe
del foglio** (18 minuti l'FM-1 completo, 36 il banco). Il giardino della prova lavora in una cartella a parte: il tuo
humus e i tuoi cursori non vengono toccati. In più una correzione al giardino: un pattern che rimandi indietro con
BACK non finisce più, ogni tanto, nell'humus come seme.
**La 0.46.1 è dell'FM-1 e del Pi**: prima `sagga-hub-0.46.1.zip` (AGGIORNA IL PI), poi `sagga-0.46.1.fwsc` (FIRMWARE).
Sono correzioni al pilota e al giardino, niente di nuovo da imparare: BACK ti ridà la frase intera anche con il
giardino; il pilota ti restituisce l'energia quando ha finito (prima restava a 0 dopo l'OUTRO); se il grid riparte
il giardino ritrova da solo le sue tracce, e l'FM-1 gli ridice cosa suona (prima restava fermo finché una traccia
non cambiava); una traccia piena continua a ricevere pattern nuovi anche con la Durata bassa; l'FM-1 dice al Pi quando
fermi la musica. Mettili tutti e due: metà delle correzioni sta nell'FM-1 e metà nel Pi. I progetti non cambiano.
**La 0.46.0** era **la Memoria del giardino**: un progetto ha otto pattern per traccia, e fino alla 0.45 il giardino alla settima
nascita su una traccia smetteva di inventare (dopo una ventina di minuti; cinque con frasi di 4 battute). Adesso una
traccia piena continua a ricevere pattern nuovi: il nuovo prende il posto di uno **del giardino** - mai uno tuo, mai
uno che suona, mai uno che una scena usa, mai uno delle ultime frasi - quello che non si sente da più tempo, e la
cronologia dell'FM-1 dimentica le frasi che lo avevano. Così BACK e SAVE THE SET ti ridanno sempre quello che hai
sentito. Quante frasi restano intere lo dice il cursore **Memoria** sulla pagina del Pi (di partenza 32; al massimo:
tutto, com'era nella 0.45). Il tasto Ricicla non c'è più. Con il Pi alla 0.46 e l'FM-1 alla 0.45 tutto funziona come
nella 0.45.1 (la memoria no, e la pagina lo dice); con l'FM-1 alla 0.46 e il Pi più vecchio è tutto come prima. I
progetti si aprono come sono, anche tornando indietro. Dentro c'è anche la correzione della 0.45.1. Provata nel
simulatore con il firmware vero, **non ancora sull'FM-1, sul Pi e sul grid veri** ([SAGGA-GRID.md](SAGGA-GRID.md),
1.1g; `tools/hub/LEGGIMI.md`; le note della versione).
**La 0.45.1 era solo del Pi**: `sagga-hub-0.45.1.zip`, con l'FM-1 alla 0.45.0. Correggeva **l'altalena** del giardino
della 0.45.0: con tante tracce date al giardino una voce faceva fade out lungo una frase e poi non usciva, tornava su e
lo rifaceva (37 volte su 100 con undici tracce; con frasi di 4 battute era un tremolo). L'ha trovato e misurato
chi ha scritto HUMUS, e la correzione è sua. Da allora una voce fa fade out solo se la sua fine è prenotata, e al
confine chi ha la fine prenotata esce per primo.
**La 0.45.0 era dell'FM-1 e del Pi**: `sagga-hub-0.45.0.zip` e `sagga-0.45.0.fwsc`.
Sono **le buone maniere del giardino e la vita delle voci**. Le buone maniere sono del solo Pi (vanno anche con l'FM-1
alla 0.44): la Mutazione non tocca più i colpi portanti di un pattern, ogni traccia tiene la sua linea, una nascita deve
sentirsi (altrimenti torna un pattern che la traccia ha già), un figlio che rimandi con BACK non torna più, al
confine si muovono al massimo due tracce, OUTRO finisce in quattro frasi per ruolo. La vita delle voci vuole l'FM-1 alla
0.45: un pattern entra in fade in, fa fade out, esce, la traccia resta **in pausa** qualche frase e poi entra il successivo; su un
progetto **vuoto** il giardino chiede a SAGGA le proposte del genere e il brano nasce dal silenzio. Sulla pagina del Pi
il riquadro del giardino ha sei cursori: valgono subito e restano salvati (**Pausa** e **Fade** a
zero: il giardino com'era nella 0.44, con le buone maniere). Niente resta appeso: se spegni il giardino, riavvii il
grid o il Pi si spegne, entro una frase chi era in fade torna a voce piena e chi era in pausa rientra da solo. Con il Pi alla 0.45 e l'FM-1 alla 0.44 tutto funziona
tranne la vita delle voci, e la pagina lo dice; con l'FM-1 alla 0.45 e il Pi alla 0.44 è tutto come nella 0.44. I
progetti si aprono come sono, anche tornando indietro: niente di questo sta nel progetto. Provata nel simulatore con il
firmware vero, **non ancora sull'FM-1, sul Pi e sul grid veri**; le soglie (quanto piccola nasce una voce, quanto
riposa) sono scelte **senza averle ascoltate** ([SAGGA-GRID.md](SAGGA-GRID.md), 1.1g; `tools/hub/LEGGIMI.md`; le note
della versione).
**La 0.44.0 era dell'FM-1 e del Pi, e andavano messi tutti e due**: prima `sagga-hub-0.44.0.zip` (AGGIORNA IL PI), poi
`sagga-0.44.0.fwsc` (FIRMWARE). Il giardino e il pilota nuovi parlano con l'FM-1 in un modo che solo la 0.44 conosce:
con il Pi alla 0.44 e l'FM-1 più vecchio restano fermi, e la pagina del Pi dice di aggiornare l'FM-1. Porta **l'humus
del set**: il giardino non fa più crescere materiale di HUMUS sopra il pattern che suona, ma fa nascere pattern nuovi
da **quello che finisce nel tuo set** - ogni pattern che ha suonato e poi è finito è un seme - e li fa entrare come
proposte, con uno SWAP in coda al confine di frase: li vedi in coda, BACK li toglie, SAVE THE SET li
tiene. Non scrive mai sopra i tuoi pattern né sopra quelli che hanno suonato. **Il pilota** guida con le mosse
dell'FM-1: **non serve più il REMOTE su 13 + 14**. Tutti e due arrivano **spenti**, come prima: pagina del Pi, **IL
GIARDINO → Acceso** e **IL PILOTA → Acceso** ([SAGGA-GRID.md](SAGGA-GRID.md), 1.1f e 1.1g; `tools/hub/LEGGIMI.md`). Se
avevi acceso il giardino della 0.43: resta acceso, ma riparte con l'humus vuoto (quello vecchio, fatto di semi di
HUMUS, viene lasciato da parte) e `giardino.json`, se lo avevi scritto, ha parole nuove (le vecchie sono ignorate).
Corregge anche due errori vecchi dei pattern mandati dal Pi (l'editor): vedi le note della versione. I progetti si
aprono come sono, anche tornando alla 0.41. Provata nel simulatore con il firmware vero, **non ancora sull'FM-1, sul Pi
e sul grid veri**. **Se hai installato HUMUS REGISTA 1.0**: toglilo prima (dalla sua cartella, `sudo sh
disinstalla.sh`), altrimenti il giardino e il pilota restano spenti (la pagina lo dice).
**La 0.43.0 era dell'FM-1 e del Pi**: la frase del regista più larga (una per traccia nella stessa battuta, accordi,
note lunghe fino a 64 step) e due righe di regole nella vista AUTO; il suo giardino (HUMUS dentro SAGGA) è quello che
la 0.44 ha rifatto.
**La 0.42.0 era solo del Pi**: installa `sagga-hub-0.42.0.zip` (AGGIORNA IL PI); l'FM-1 resta alla 0.41.1. Porta **il
pilota**: il bridge del grid guida da solo la forma del brano, frase dopo frase, per i minuti che scegli (l'idea
dell'ARCO di HUMUS: GROOVE, DROP, BREAK, BUILD, OUTRO). È **spento** finché non lo accendi: pagina del Pi, **IL
PILOTA → Acceso** (il grid si spegne un paio di secondi e riparte). Nella 0.42 e 0.43 sull'FM-1 il REMOTE doveva essere
su **13 + 14** (dalla 0.44 non serve più), e sul grid lo comandi dalla vista **AUTO**, prima riga
([SAGGA-GRID.md](SAGGA-GRID.md), 1.1f). Spento, tutto è come nella 0.41.1. Il pilota è provato nel simulatore con il
firmware vero, **non ancora sull'FM-1, sul Pi e sul grid veri**.
**La 0.41.1 è dell'FM-1 e del Pi** (`sagga-hub-0.41.1.zip`, poi `sagga-0.41.1.fwsc`), e non è obbligatoria: è la 0.41.0
con una correzione, **non provata sull'FM-1 vero**. Un messaggio che il Pi manda all'FM-1 (un pattern del Pi, la libreria, l'editor, la prova) poteva
perdersi dentro l'FM-1, qualche volta ogni diecimila; e il programma della prova sul Pi adesso si accorge se l'FM-1 non
è ripartito fra una sessione e l'altra, e rimanda il comando. I progetti non cambiano: fra la 0.41.0 e la 0.41.1 passi
avanti e indietro senza fare niente, e puoi anche mettere solo lo zip del Pi.
**La 0.41.0 era dell'FM-1 e del Pi** (`sagga-hub-0.41.0.zip`, poi `sagga-0.41.0.fwsc`), provata sull'FM-1 vero il 14
dicembre 2026. Fa una
cosa: **quello che scrivi in un pattern che non suona non cambia più niente di quello che senti**. Una parte caricata
lì (SEL + PRESETS, poi BEAT, KIT, BAND, un pattern del Pi, i dadi) scrive gli step e aspetta: swing, GROOVE, IN KEY,
FOLLOW, strumento e sorgente della traccia restano quelli di prima finché quel pattern non entra, e arrivano in quel
momento (dalla 0.36 alla 0.40 cambiavano al caricamento, sotto il pattern che suonava). COOK, RANDOM e i dadi lì
scrivono solo gli step. I progetti si aprono come sono; la 0.40 apre quelli della 0.41 (un pattern che aspettava entra
con i suoi step e basta). Il Pi va aggiornato insieme perché l'editor non dimentichi quali pattern aspettano.
**La 0.40.0 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.40.0.zip`, poi `sagga-0.40.0.fwsc`). Finisce la
revisione della 0.39 e **toglie PROG**: SEQ + bianco 11 non fa più niente (lo schermo dice `PROG IS GONE: BEAT A CHORD`)
e la lista di BEAT non ha più quella voce. Per avere gli accordi che seguono l'armonia: ARP 3 K1 su ON, poi BEAT con la
parte di accordi della traccia. **Ogni pattern ricorda il suo genere**: THEORY piega quello che suona con le regole del
suo genere, anche se nella stessa traccia ne hai caricato un altro in un pattern che non suona; e il genere
dell'armonia arriva quando quel pattern entra, non quando lo carichi. I progetti si aprono come sono, anche quelli che
usavano PROG; la 0.39 apre quelli della 0.40 (dimentica solo il genere dei singoli pattern). Il Pi va aggiornato
insieme perché l'editor non perda quei generi.
**La 0.39.0 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.39.0.zip`, poi `sagga-0.39.0.fwsc`). È una
revisione. **THEORY è rifatto**: le quattro manopole fanno la stessa cosa in tutte le battute, senza scelte a caso, e
sono anche in **GLO pagina 5**. Girare la manopola dei generi senza caricare niente non cambia più quello che suona
(era un errore). Il genere dell'armonia lo cambia solo una traccia **master**: di serie le tracce di accordi; per le
altre ARP 3, SEL + K4. I progetti non cambiano: la 0.38 apre quelli della 0.39 (dimentica solo le tracce master e
slave che avevi scelto), e la 0.39 quelli della 0.38. Il Pi va aggiornato insieme perché l'editor tenga quella scelta.
**La 0.38.0 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.38.0.zip`, poi `sagga-0.38.0.fwsc`). Porta
due generi per il live: **DUB** al posto di EXPERIMENT (il genere 11: si sceglie di nuovo, e sul grid il pad 12 della
pagina 1 torna acceso) e **HYPERPOP** al posto di ELECTRO (il genere 12, pagina 2 pad 1). I ruoli delle tracce, il set
e i gesti non cambiano. Le linee di basso migliori di ELECTRO sono nei SUB di BAILE FUNK (#8 e #9) e di PHONK (#7 e
#12), i suoi arpeggi nell'ARP di TECHNO (#3 e #4). Al primo avvio il Pi sposta i pattern e le progressioni che avevi
salvato in EXPERIMENT dentro FOOTWORK, quelli di ELECTRO dentro TECHNO. Un progetto fatto in EXPERIMENT si apre in DUB,
uno in ELECTRO in HYPERPOP: le tracce suonano i passi che hanno. Se torni alla 0.37.1, apre i progetti della 0.38: DUB
come EXPERIMENT, HYPERPOP come ELECTRO, con i loro passi.
**La 0.37.2 è solo del Pi**: installa `sagga-hub-0.37.2.zip` (AGGIORNA IL PI); l'FM-1 resta alla 0.37.1. Porta il
**vocabolario del live**: 50 pattern scritti per il set, primi tra quelli del Pi, quindi sull'FM-1 subito dopo le sue
varianti (SEQ + ALG, BEAT, COOK). Al primo avvio il Pi lo mette anche nei file dei generi dove avevi salvato dei
pattern, prima dei tuoi: i tuoi restano, con il numero spostato in avanti (`tools/hub/LEGGIMI.md`, PATTERN SUL PI).
**La 0.37.1 è dell'FM-1**: installa `sagga-0.37.1.fwsc` (il Pi della 0.37.0 va bene, ma prendi la 0.37.2). La riga dei messaggi non perde più il suo testo: il gate di un pad del grid diceva `1` al posto di
`31 STEP`. **La 0.37.0 è dell'FM-1 e del Pi**: se vieni da prima, fai tutti e due i passi (`sagga-hub-0.37.2.zip`, poi
`sagga-0.37.1.fwsc`).
L'FM-1: il modo di una traccia è **FREE, IN KEY o DRUM** (TAPE e BREAK non si scelgono più; una traccia TAPE o BREAK di
un progetto vecchio suona come prima); l'ENERGIA sopra 50 carica charleston e percussioni e lascia com'è il resto;
**RISER** fa rullare il rullante sempre più fitto e ferma cassa e basso nell'ultima mezza battuta; **DROP** rimette
dentro le tracce che erano uscite, energia 85; il FILL riempie la batteria; il ROLL degli effetti MIDI rulla sui passi
prima dei battiti; BEAT e COOK vanno avanti nei pattern del Pi. Il Pi: le manopole MODE del tablet e l'editor offrono
FREE, IN KEY, DRUM. Aggiorna tutti e due insieme. I progetti non cambiano: la 0.36 apre quelli della 0.37.
**La 0.36.0 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.36.0.zip`, poi `sagga-0.36.0.fwsc`).
L'FM-1: **SEL + PRESETS** sceglie il pattern che una traccia **scrive** mentre continua a suonare il suo (lo schermo
dice per esempio `P2 W5`, SEL resta acceso); lo lanci come sempre (HOME + un nero, PRESETS) e parte alla QUANTISE. Sul
grid: vista PERF, SHIFT + un pattern. Il Pi: nell'editor, scheda **Tracce**, il riquadro **Dal vivo** manda il pattern
scelto delle tracce spuntate nel progetto che l'FM-1 sta suonando, anche mentre suona, e con **Manda e lancia** li fa
partire insieme alla QUANTISE. Per questo servono tutti e due: un Pi 0.36 con un FM-1 0.35 non trova risposta (la
pagina dice che l'FM-1 non risponde). I progetti non cambiano: la 0.35 apre quelli della 0.36.
**La 0.35.0 è dell'FM-1 e del Pi**: fai tutti e due i passi (`sagga-hub-0.35.0.zip`, poi `sagga-0.35.0.fwsc`).
L'FM-1: **SEQ pagina 8 è THEORY**, quattro manopole per tutte le tracce insieme - DENSITY, LISTEN, MUTATE, TENSION -
che piegano le parti mentre suonano, con le regole del genere, senza scrivere niente; al centro tutto suona come è
scritto. Il SOURCE, il PROSSIMO SEME, il SEME e la VARIAZIONE dei motori non ci sono più: un progetto fatto dai motori
si apre come uno della libreria, con i pattern come li avevi salvati (niente viene rifatto). L'ENERGIA e il FILL delle
MOVES aggiungono e tolgono colpi nell'ordine di DENSITY, non più a caso. Il Pi: la riga THEORY di **SAGGA Live** diventa
DENSITY, LISTEN, MUTATE, TENSION (gli stessi CC 56-59: non c'è niente da ricollegare); aggiorna tutti e due insieme,
perché una SAGGA Live 0.35 con un FM-1 0.34 muoverebbe i semi dei motori. I progetti salvati dalla 0.35 si aprono anche
con la 0.34 (senza le quattro manopole).
**La 0.34.2 è solo del Pi**: `sagga-hub-0.34.2.zip`, dalla pagina del Pi (AGGIORNA IL PI). Le sei pagine SAGGA di
RaspiMIDIHub diventano **larghe**, per il tablet di traverso: dodici celle per riga invece di quattro. Non c'è niente da
ricollegare: sono le stesse pagine, con le stesse celle. Per riaverle strette (un telefono in piedi): pagina del Pi,
**LE PAGINE DEL TABLET → Strette**.
**La 0.34.1**: `sagga-hub-0.34.1.zip` sul Pi, poi `sagga-0.34.1.fwsc` nell'FM-1. Rispetto alla 0.34.0 cambia solo
l'FM-1 (la traccia 12 torna a essere scritta da KIT e BAND, come nella 0.33): il pacchetto del Pi è lo stesso con il
numero nuovo, e se sul Pi hai già la 0.34.0 puoi saltare quel passo.
**La 0.34 è dell'FM-1 e del Pi**: venendo dalla 0.33 fai tutti e due i passi.
L'FM-1: ogni pattern della libreria è una **frase di due battute** (32 passi), e un progetto nuovo ha le tracce in un
altro ordine: le batterie da 1 a 5, i bassi su 6 e 7, il resto da 8 a 11, la 12 di riserva (la batteria in più va lì,
come nella 0.33). **I canali MIDI non cambiano**: ogni strumento resta sul canale che aveva nella 0.33, quindi sui synth non c'è niente da
rifare. Il Pi: al primo avvio rifà da solo i file dei pattern in più con le frasi nuove; quelli che avevi salvato tu
restano, in fondo a ogni file. **DA ABLETON** fa i progetti con le tracce nello stesso ordine nuovo (i canali restano). I progetti salvati si aprono come sono (le loro tracce restano dove le avevi messe);
tornando alla 0.33 si aprono lo stesso.

## La prima volta sul Pi

Serve RaspiMIDIHub già installato e funzionante, e una volta sola un terminale sul Pi (SSH: dal PC, o da un tablet
Android con Termux, quello di GitHub, `pkg install openssh`). Da lì in poi il Pi si aggiorna dalla sua pagina.

```sh
scp sagga-hub-X.zip user@192.168.4.1:/tmp/
ssh user@192.168.4.1
cd /tmp && unzip -o sagga-hub-X.zip && cd sagga-hub-X
sudo sh install_hub.sh --no-pc
```

* `--no-pc` è per un Pi qualunque. Senza `--no-pc` lo script prepara anche la porta PC dell'expander (un RP2040-Zero
  sulla UART: spegne il Bluetooth e la console seriale, vuole un riavvio): solo se quel pezzo c'è (`LEGGIMI.md`).
* Lo script deve dire `sagga_sgqmid built`, `sagga_sgqjson built` e `the SAGGA pages installed in ...`. La prima volta
  gli serve internet per quattro pacchetti Python (il tethering del telefono basta); se dice `apt failed` ma le righe
  `built` ci sono, quei pacchetti c'erano già.
* Alla fine RaspiMIDIHub si riavvia (il suo WiFi può cadere per qualche secondo: l'installazione finisce lo stesso, il
  registro è in `/run/sagga-install.log`).

Poi, nell'interfaccia di RaspiMIDIHub: **aggiungi le pagine SAGGA che vuoi** (SAGGA Live, Remote, Mutes, Engines,
Mod; SAGGA BeatStep se hai una BeatStep Pro). **I collegamenti fra le pagine e l'FM-1 li mette il Pi**: qualche secondo
dopo che hai aggiunto una pagina (con l'FM-1 acceso e USB PORTS 2), **LE CELLE DELL'FM-1** dice `pagina nuova,
collegata`: il suo OUT verso la porta 2 dell'FM-1 (`Felucca MIDI 2`), la porta 2 verso il suo IN. Lo fa una volta per
pagina: se poi togli una cella a mano, resta tolta. A mano restano i synth (l'uscita `Felucca MIDI 1` verso ognuno) e,
per SAGGA BeatStep, la BeatStep Pro verso il suo IN.

## La prima volta sull'FM-1

Come un aggiornamento: dalla pagina del Pi, **FIRMWARE**, carica `sagga-X.fwsc`, **Installa**. Oppure dal computer, con
il cavo nell'FM-1: `py fm1_install.py sagga-X.fwsc` (Windows) o `python3 fm1_install.py sagga-X.fwsc`. L'installatore
controlla il pacchetto prima di scrivere: un file danneggiato, o che non è per l'FM-1, viene rifiutato e la memoria non
si tocca.

Dopo il primo avvio, due impostazioni (tieni SAVE):

* **SAVE 3 K1 = USB PORTS 2**, poi **SEL + K1 due volte** (riconnette senza staccare il cavo): la porta 1 porta i synth,
  la porta 2 il grid, le pagine e il Pi. Serve per il grid, per le pagine e per l'editor.
* **SAVE 1 K2 = REMOTE 13 + 14**: le pagine SAGGA parlano sui canali 12, 13 e 14 della porta 2.

## Il grid

Due Launchpad nelle USB del Pi: il bridge (`sagga-grid-bridge`, installato con lo zip) li trova da solo, li mette uno
accanto all'altro (16 x 8) e li collega alla porta 2 dell'FM-1. Niente da collegare nella matrice di RaspiMIDIHub: i
Launchpad parlano solo con il bridge. Quali Launchpad, come si accendono, tutte le viste: [SAGGA-GRID.md](SAGGA-GRID.md).
Se l'FM-1 o un Launchpad non c'è, il bridge aspetta in silenzio e riparte da solo quando torna. Se i Launchpad sono
spenti, il bridge è fermo: succede durante la prova del banco (alla fine riparte) e quando spegni il Pi.

## Controllare che sia tutto a posto

1. Lo schermo dell'FM-1 all'accensione: `SAGGA SEQ X`. La pagina del Pi in alto: `SAGGA HUB X`. Lo stesso numero.
2. PLAY: la prima riga dice `RUN 128`. Un bianco: uno step acceso, il synth sul canale della traccia suona.
3. Una pagina SAGGA sul tablet (per esempio SAGGA Live): gira TRACK, lo schermo dell'FM-1 dice `TAB T..`; gira una
   manopola sull'FM-1 (PERF, K4: QUANTISE), sulla pagina SAGGA Remote si muove da sola.
4. I Launchpad si accendono e la griglia mostra la traccia selezionata sull'FM-1.
5. Se vuoi una prova completa: sulla pagina del Pi, **ESPLORATORE DEL BANCO** (`SAGGA-ESPLORATORE.md`): il Pi suona
   l'FM-1, le pagine e il grid per una mezz'ora e confronta tutto con il simulatore.

## Se qualcosa non va

* La pagina del Pi non si apre: sei sulla rete del Pi? L'indirizzo è quello del Pi, porta 8090.
* `AGGIORNA IL PI` rifiuta lo zip: dice perché (deve essere un `sagga-hub-X.zip`, non il sorgente).
* Le pagine non comandano l'FM-1, o l'FM-1 non muove le pagine: **LE CELLE DELL'FM-1** sulla pagina del Pi dice quali
  collegamenti ci sono e quali ha rimesso; sull'FM-1 controlla USB PORTS 2 e REMOTE 13 + 14.
* Il grid non si accende, o fa cose strane: sulla pagina del Pi guarda **IL GRID** (0.33). Dice se il grid funziona,
  se il Pi non vede due Launchpad (controlla i cavi: appena li vede il grid si accende da solo, in pochi secondi), o
  se il bridge è fermo (**Riavvia il grid**). Se non basta premi **Controlla la matrice** (qualche secondo): il suo
  file dice anche cosa ha detto il bridge - le porte che ha preso, se aspetta l'FM-1, perché si è fermato - e, se il
  bridge è fermo, lo fa ripartire.
* I due Launchpad sono scambiati (o il grid sembra girato): **IL GRID → Scambia sinistro e destro**, una volta. Il Pi
  ricorda le prese USB: resta giusto finché non sposti i cavi in altre prese.
* Un'installazione dell'FM-1 interrotta (il cavo staccato, il Pi spento): l'FM-1 resta in modalità di aggiornamento
  finché non è finita. Ricollega il cavo e premi di nuovo **Installa**: riprende da capo e finisce.
* L'FM-1 non parte più: spegnilo, tieni **OCT-** mentre lo accendi. È il soccorso USB: prende sempre un firmware nuovo
  (dalla pagina del Pi o da `fm1_install.py`).

## Compilare da sé

Il firmware si compila su GitHub a ogni push (Actions, "build firmware"); il pacchetto finisce nel ramo `pacchetti`
con `fm1_install.py`. Lo zip del Pi e il sorgente: `sh tools/make_release.sh X`. I test, tutti, su un computer senza
FM-1: `sh tests/run_sagga_tests.sh`.

Le versioni passate, con le loro note e i loro fogli di installazione: [storia/](storia/).
