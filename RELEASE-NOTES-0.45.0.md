# SAGGA SEQ 0.45.0

L'FM-1 e il Pi. Due cose: **le buone maniere del giardino** e **la vita delle voci**. Nasce dalla risposta che l'AI che
aveva scritto HUMUS ha dato alla 0.44: una proposta in tre passi, con le misure di cosa faceva il giardino della 0.44.
Il primo passo l'ho preso com'era e corretto in tre punti; il secondo e il terzo li ho scritti qui.

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.45.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.45.0.fwsc` | dopo, dalla pagina del Pi: FIRMWARE |

**Conviene metterli tutti e due.** Con il Pi alla 0.45 e l'FM-1 ancora alla 0.44 il giardino ha le buone maniere ma non
la vita delle voci (nessuno riposa, le voci entrano intere, una traccia vuota aspetta), e la pagina del Pi lo dice. Con
l'FM-1 alla 0.45 e il Pi alla 0.44 è tutto come nella 0.44. I progetti non cambiano: niente di questa versione sta nel
progetto, si aprono come sono in tutte e due le direzioni. Il giardino e il pilota arrivano **spenti**, come prima. I
ruoli delle tracce restano quelli che abbiamo deciso: anzi adesso ogni traccia tiene il suo.

**Non l'ho provata sull'FM-1, sul Pi e sul grid veri**, e nessuno l'ha ancora **ascoltata**. L'ho provata nel
simulatore, con il firmware vero dell'FM-1 e il lato del Pi che gli parla. Le soglie (quanto piccola nasce una voce,
quanto riposa, cosa conta come colpo portante) sono scelte senza orecchie: per questo sulla pagina del Pi ci sono sei
cursori, e due di loro a zero ti ridanno il giardino senza vita delle voci.

## Da dove viene

L'AI di HUMUS ha letto la 0.44 e ha detto due cose. La prima: il giardino adesso è nel posto giusto, dentro il viaggio,
e non va toccato. La seconda: avevo preso metà dell'idea di HUMUS (quello che muore nutre quello che nasce) e lasciato
fuori l'altra metà (una voce **nasce piccola, cresce, appassisce e muore**, una alla volta). In più aveva misurato il
giardino della 0.44 su serate finte e trovato difetti veri.

Non ho eseguito niente del suo pacchetto. Ho letto tutto, ho rifatto le misure con un banco scritto da me (36 serate
finte da un'ora, sei generi, il codice vero del giardino) e **i suoi numeri tornano quasi identici**. Aveva ragione, e
su un punto aveva trovato un errore mio: nella 0.44 il vento del giardino spostava e toglieva anche i colpi che reggono
un pattern. Il firmware li protegge dalla 0.39 (in MUTATE); sul Pi non l'avevo fatto.

## Le buone maniere (anche con l'FM-1 alla 0.44)

* **I colpi portanti restano.** Il vento non sposta, non toglie e non abbassa un colpo suonato pieno sul battere o in
  levare, né la cassa sul battere, né un passo con STEP LOCK. Lavora sui colpi leggeri, e quelli che aggiunge sono
  colpi fantasma.
* **Ogni traccia tiene la sua linea.** Un seme di un'altra traccia entra solo se è della stessa famiglia e fa lo stesso
  mestiere (un pad non diventa uno stab, un hat aperto non prende i sedicesimi di quello chiuso), e pesa un quarto di
  uno suo. Cursore **Innesto**: a zero mai.
* **INDIETRO insegna.** Un figlio del giardino che rimandi indietro nelle sue prime due frasi non diventa seme e non
  torna più.
* **Non tutto insieme.** Al confine di frase si muovono al massimo due tracce del giardino, mai cassa e basso insieme.
  Quelle che chiedi tu con un tocco entrano sempre.
* **La vita dipende dal ruolo.** Cassa e basso cambiano di rado, hat e percussioni spesso.
* **FINE** finisce in quattro frasi, per ruolo: lead, percussioni, hat, rullante, bassi, cassa, e gli accordi per
  ultimi. Prima erano undici frasi in ordine d'età, e la cassa poteva uscire per prima.

Le misure, con il mio banco (36 serate da un'ora, 2.700 pattern nati):

| | 0.44 | 0.45 |
| --- | --- | --- |
| colpi portanti dell'originale che restano | dal 48 % (accordi) all'83 % (cassa) | dal 93 al 100 % |
| nati da un pattern di un'altra traccia | 37 % | 15 %, e solo se fa lo stesso mestiere |
| confini di frase con 3 o più tracce che cambiano | 38 %, fino a 11 insieme | solo quello in cui le chiedi tu |
| un figlio rimandato con INDIETRO torna come genitore | in 17 serate su 20 | mai |
| FINE con undici tracce | 11 frasi (5,6 minuti), ordine a caso | 4 frasi (2 minuti), per ruolo |

**Tre cose che ho corretto nella proposta.**

1. **Una nascita deve sentirsi.** Con i colpi portanti protetti, i figli diventavano quasi copie: l'11 % dei pattern
   scritti aveva gli stessi colpi e le stesse note di uno che la traccia aveva già (il 26 % sugli accordi), e ognuno
   occupa uno degli otto posti della traccia. Adesso un figlio che l'orecchio scambierebbe per un pattern che c'è già
   non viene scritto: il vento riprova più forte, e se non nasce niente di diverso **torna quel pattern**. Le copie
   scendono all'1 %. Una parte da cui non può nascere niente di diverso (un pad di due accordi lunghi: ogni colpo è
   portante e non c'è spazio per altri) resta com'è; la sua vita è uscire e tornare.
2. **INDIETRO era troppo severo con i tuoi pattern.** Se il giardino riportava un tuo pattern e tu lo rimandavi
   indietro, quel pattern veniva escluso per sempre, anche come genitore. Adesso non viene più riportato in quel set,
   ma resta il seme che era. E la lista dei rimandati si azzera a set nuovo e quando cambi progetto.
3. **«Colpo pieno» è quello che intende il firmware** (più la regola della proposta, che vale per i pattern suonati
   piano): MUTATE sull'FM-1 e il giardino sul Pi sono d'accordo su cosa regge un pattern.

## La vita di una voce (con l'FM-1 alla 0.45)

Fino alla 0.44 una voce del giardino non lasciava mai silenzio dietro di sé: il figlio prendeva il posto del genitore
allo stesso confine, tutto intero. Adesso una voce ha una vita con una forma:

* entra **piccola**: pochi colpi (restano quelli portanti), piano, più scura;
* **cresce** in una frase o due fino alla voce piena, e **fiorisce**;
* nell'ultima frase **appassisce** (solo se la sua fine è sicura: riposerà, o il figlio è pronto);
* esce e **riposa** qualche frase;
* poi entra la successiva, preparata mentre dormiva, piccola a sua volta.

Come, lo dice quello che la traccia è nella banda:

| | chi | riposa | cresce in |
| --- | --- | --- | --- |
| **terra** | cassa, bassi | mai: il figlio prende il posto subito, intero | - |
| **ossa** | rullante, clap | mai | - |
| **erba** | hat, percussioni | zero o una frase | una frase |
| **fiori** | lead, arpeggi, voci, stab | da una a quattro frasi: sono loro che nascono e muoiono | una frase |
| **aria** | pad (accordi con note lunghe) | da zero a due frasi | due frasi |

Le regole che ho messo perché non ti rovini il brano:

* **Non riposa mai l'ultima voce di un gruppo** (batteria, bassi, melodia) che si sente. L'orecchio, e una sezione del
  pilota, trovano sempre qualcuno.
* **Entrate e uscite insieme non sono mai più di due** per confine (lo stesso tetto di prima). Una voce che non trova
  posto fiorisce un po' più a lungo.
* **Le tue mani vincono sempre.** Una voce che riposa la svegli tu quando vuoi: falla entrare (un tocco sulla traccia
  nelle MOSSE, il tuo DROP, togli il mute) e suona a voce piena; quello che suona torna la voce del giardino. Se tocchi
  il suo tasto sulla seconda riga della REGIA, il giardino lascia la traccia e te la ridà che suona. Una traccia che
  cambi a mano, o su cui lanci un pattern, torna subito a voce piena.
* **Il pilota comanda le sezioni.** Il suo PIENO e le sue sezioni non svegliano una voce che riposa. E finché una
  sezione tiene fuori un gruppo, le voci del giardino di quel gruppo aspettano: l'FM-1 rifiuta di farle entrare, e
  rientrano insieme alla sezione che riporta il gruppo.
* **L'energia conta.** Una voce il cui ruolo entra in alto nella scala del genere dorme più a lungo quando l'energia è
  bassa (mai per sempre). A 50, dove sta di solito, aspetta solo la cima della scala.
* **Un tuo solo non lo tocca nessuno.** Sull'FM-1 una traccia che entra toglie il solo. Quindi finché c'è un solo (o
  un BREAK) il giardino non fa entrare niente da sé: chi riposa continua a riposare, e la pagina del Pi dice che
  aspetta il solo. Lo garantisce anche l'FM-1: una mossa del giardino che era già in coda quando hai messo il solo non
  lo toglie (lo schermo dice `T3 WAITS: A SOLO IS ON`). Lo toglie solo quello che fai entrare tu, e una sezione del
  pilota.
* **Niente resta appeso.** Quello che il giardino fa a una traccia vale solo finché il Pi lo ripete, frase per frase.
  Una voce piccola: entro una frase torna a voce piena. Un riposo: la traccia rientra da sola al confine dopo, com'era,
  e lo schermo dell'FM-1 dice `T3 BACK: ITS REST IS OVER`. Vale se il Pi si spegne, se riavvii il grid, se spegni il
  giardino, e se il giardino lascia una traccia perché ci hai scritto sopra. Solo con **FINE** una voce che riposa
  resta fuori, con le altre.

Cosa esce, misurato su 12 serate finte da un'ora con i cursori come arrivano (frasi di 16 battute a 124 BPM):

| | cassa | rullante | hat | percussioni | basso | accordi e pad | lead e arpeggi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| riposi all'ora, per traccia | 0 | 0 | 9 | 12 | 0 | 8 | 10 |
| frasi in cui tace | 0 % | 0 % | 9 % | 11 % | 0 % | 16 % | 30 % |

Un guadagno in più: con i riposi le nascite sono più rare, e gli otto pattern di una traccia durano di più. In una
serata HOUSE l'ultimo pattern nuovo dell'arpeggio arrivava al minuto 18, adesso al 36; quello del pad dal 29 al 38.

## Da zero

Su una traccia **vuota**, se l'humus non ha niente per lei, il giardino chiede a SAGGA la **proposta del genere** per
quel ruolo: la stessa che fa un tocco sulla traccia nelle MOSSE. La fa entrare con la sua vita.

Quindi: progetto vuoto, PLAY nel silenzio, dai le tracce al giardino dalla REGIA. Il brano nasce da solo, una o due
voci per frase, dal basso della scala del genere (cassa e un hat, poi basso e rullante, e così via), cassa e basso mai
insieme. Tutto resta di SAGGA e del progetto: nessun materiale da fuori. La proposta va solo in un pattern vuoto: non
scrive mai sopra niente.

## Il clima

Nel riquadro IL GIARDINO della pagina del Pi ci sono sei cursori. Valgono **subito** e restano salvati sulla scheda
(`giardino.json`).

| cursore | cosa fa | arriva a |
| --- | --- | --- |
| **Acqua** | quanto vive una voce | 50 % |
| **Vento** | quanto un figlio cambia dai genitori | 30 % |
| **Incrocio** | quanto spesso ha due genitori | 35 % |
| **Innesto** | i semi di un'altra traccia che fa lo stesso mestiere (a zero mai) | 25 % |
| **Riposo** | quanto riposano le voci (a zero nessuno riposa, come nella 0.44) | 50 % |
| **Respiro** | quanto piccola nasce una voce e quanto appassisce (a zero entrano ed escono intere) | 75 % |

Il riquadro dice anche, per ogni traccia, cos'è nella banda, se la sua voce cresce o appassisce, se riposa e per quante
frasi ancora, e cosa arriva dopo.

## Cosa cambia nell'FM-1

* **Il vigore di una traccia.** L'energia del viaggio è una per tutta la banda. Adesso una traccia può averne una parte
  sua, da -40 a +20, che si somma a quella del viaggio solo per lei, dove l'energia agisce: i colpi (DENSITY di THEORY:
  i portanti per ultimi, mai la cassa), la velocity, il filtro (la lane 1), il gate. Scivola lungo la frase come
  l'energia. Non ha una manopola: la ordina il regista sul Pi. La scia la ricorda, quindi INDIETRO la rimette.
* **RIPOSO**: un'uscita dopo la quale la traccia *riposa*. Nella coda è un OUT come gli altri. Un riposo dura finché
  il Pi lo tiene, una frase alla volta: se non lo dice più, al confine dopo la traccia rientra da sola (non mentre
  c'è un solo; se una sezione del pilota tiene fuori il suo gruppo, rientra con il gruppo).
* **PROPONI**: il Pi chiede la proposta del viaggio per il ruolo di una traccia. Sullo schermo vedi il solito
  `T3 HAT P2 READY`.
* Il messaggio di ogni battuta dice anche la **scala del genere**, e quello delle tracce dice chi riposa. È il
  protocollo 4 del regista (SysEx 5B VIGORE, MOSSA 69 e 70): la tabella è in `docs/SAGGA-SEQ.md`.
* **Il DROP fatto da te** riporta dentro tutti, anche chi riposa. Quello del pilota no.
* **Il solo resta tuo**: al confine una mossa del Pi non toglie più un solo. Su una traccia che suona cambia il
  pattern sotto il solo; una traccia che è fuori non entra finché il solo c'è.
* Il formato dei progetti non cambia.

## Cosa è stato provato

* **Il giardino**: 176 controlli. Dentro ci sono sei prove col **firmware vero** nel simulatore e il lato del Pi che gli
  parla: la serata di 72 battute fino a SALVA VIAGGIO, il pilota e il giardino insieme, e tre nuove: sedici frasi di
  voci che crescono, appassiscono, riposano e tornano (quello che si sente è più piano dove una voce è piccola, e di
  una voce che riposa non si sente niente; la scia ha ogni riposo e ogni vigore; ogni riposo è tenuto dal giardino
  frase per frase); un brano nato da un progetto vuoto; il pilota con le voci che riposano (ogni frase suona come
  vuole la sezione).
* **Il firmware nel simulatore**: 2.152 controlli, anche con i controlli di memoria accesi, nessun errore. 65 sono
  nuovi (vigore, scia, RIPOSO, sezioni, PROPONI; il riposo che nessuno tiene: rientra da solo, aspetta un solo, resta
  con la sezione; il solo che nessuna mossa del Pi toglie).
* **Mani a caso** (fuzz) con i controlli di memoria: 400 corse, con i messaggi nuovi dentro, nessun errore.
* **Il bridge** 474 controlli, **la pagina del Pi** 302 (i cursori sono provati nel loro script), **il pilota** 77,
  **Zynthian** 28.
* **Tutta la suite** passa (il nucleo, i progetti delle versioni vecchie che si aprono come prima, l'editor, le
  pagine, il banco, l'esploratore), e i controlli di memoria non segnalano niente.

**Non provato**: niente sull'FM-1, sul Pi e sul grid veri; i tempi dell'USB con i messaggi nuovi; come suona. Dalla
0.41.1 niente ha girato sullo strumento.

## La prova a mano

Una quarantina di minuti. Vale anche per la 0.44, che non avevi ancora provato.

1. Installa lo zip e poi il firmware. Lo schermo dell'FM-1 dice `SAGGA SEQ 0.45.0`. Con giardino e pilota **spenti**
   suona un progetto: tutto come prima.
2. Pagina del Pi, IL GIARDINO → Acceso. Un progetto con cassa, hat, basso, un lead e un pad. Sul grid, vista REGIA,
   seconda riga: dai al giardino l'hat e il lead (tasti 3 e 8).
3. **Le buone maniere.** Ascolta i pattern nuovi dell'hat: i colpi forti sono rimasti dov'erano? Ti sembrano copie o
   variazioni che si sentono? In coda vedi lo SWAP; al confine non cambiano mai più di due tracce.
4. **INDIETRO** subito dopo una nascita: torna il pattern di prima. Quel figlio non deve più tornare.
5. **La vita.** L'hat nuovo entra più piano e con meno colpi, e in una frase arriva alla voce piena? Prima di uscire
   si assottiglia? Ogni tanto esce per una frase (nelle MOSSE lo vedi OUT) e poi rientra? Il lead sparisce per
   qualche frase e torna con un pattern nuovo? La pagina del Pi dice `cresce`, `appassisce`, `riposa ancora N frasi`.
6. **Le tue mani.** Mentre il lead riposa, fallo entrare tu dalle MOSSE: suona a voce piena. Poi, mentre riposa di
   nuovo, tocca il suo tasto sulla seconda riga della REGIA: torna a suonare e il giardino lo lascia.
7. **Il tuo DROP** riporta dentro tutti, anche chi riposa.
8. **Il pilota insieme.** Accendi anche il pilota. In RESPIRO non deve sentirsi la batteria, nemmeno se il riposo
   dell'hat è finito lì. In PIENO una voce che riposa resta fuori finché il giardino non la sveglia.
9. **Da zero.** Progetto nuovo, PLAY nel silenzio, dai al giardino cassa, hat, basso e accordi (tasti 1, 3, 6, 9).
   Entrano due alla volta, cassa e hat per primi, con le parti del genere.
10. **Il clima.** Porta Riposo a zero: nessuno riposa più. Porta Respiro a zero: le voci entrano intere. Riavvia il
    grid: i cursori sono dove li avevi lasciati.
11. **Niente resta appeso.** Mentre una voce è piccola, premi Riavvia il grid sulla pagina del Pi: entro una frase
    la traccia è a voce piena. Rifallo mentre una voce **riposa**: al confine dopo rientra da sola, e lo schermo
    dell'FM-1 dice `BACK: ITS REST IS OVER`.
12. **Il tuo solo.** Mentre una voce riposa metti in solo un'altra traccia e aspetta qualche frase: non entra niente,
    il solo resta. Toglilo: al confine dopo la voce si sveglia.
13. **Il tempo.** Con il giardino che lavora la cassa resta a tempo? Nessuna nota persa o in ritardo?
14. **SALVA VIAGGIO** dopo una decina di minuti di giardino: la canzone ha i riposi (le tracce mute in quelle frasi) e
    i pattern che hai sentito.

Se qualcosa non va, dimmi il numero del punto e cosa hai sentito o visto.

## Se avevi la 0.44

* Il giardino acceso resta acceso. L'humus resta quello che è.
* `giardino.json` ha quattro parole in più (`innesto`, `riposo`, `respiro`, e a mano `insieme` e `fine_frasi`). Quelle
  di prima valgono ancora.
* Se sul Pi avevi installato HUMUS REGISTA 1.0 va tolto, come già dicevano le note della 0.44: altrimenti giardino e
  pilota restano spenti.

## Per tornare indietro

`sagga-0.44.0.fwsc` e `sagga-hub-0.44.0.zip`, oppure la coppia 0.41.1 e 0.42.0. I progetti non cambiano in nessuna
direzione. Senza tornare indietro: **Riposo** e **Respiro** a zero ti ridanno il giardino senza vita delle voci.

## I numeri

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.44.0 | 0.45.0 | il limite |
| --- | --- | --- | --- |
| il firmware | 523.568 byte | **523.820 byte** | 581.564 |
| la RAM fissa | 92.368 byte | **92.496 byte** | 98.304 |
| la memoria dei progetti (pool) | 342.116 byte | **342.884 byte** | 344.064 |

* Il firmware cresce di soli 252 byte. È poco, quindi ho controllato. Compilato qui con un altro compilatore il
  codice nuovo pesa fra 1.600 e 4.300 byte, secondo quanto il compilatore ricopia le funzioni piccole dentro le
  grandi: la differenza fra due versioni dipende molto da quello, e il compilatore dell'FM-1 gira solo su GitHub. Poi
  ho aperto il pacchetto di GitHub: dentro c'è la 0.45 (la scritta `0.45.0`, i due messaggi nuovi dello schermo), e
  RAM e pool crescono esattamente di quanto deve il codice nuovo.
* La RAM fissa cresce di 128 byte (il vigore di ogni traccia). Restano 5.808 byte liberi.
* Il pool cresce di 768 byte: la scia ricorda il vigore di ogni traccia in ogni frase. Ne restano liberi **1.180**:
  è quasi pieno, e la prossima cosa che vorrà memoria lì dovrà prima farle posto.
* Il pacchetto è `sagga-0.45.0.fwsc`, 610.272 byte, identità `FM-1_995`.

## Cosa resta

* La prova a mano qui sopra, sull'FM-1 vero. Soprattutto l'orecchio: le soglie vanno ascoltate.
* Le prove a mano ancora aperte della 0.41 (un pattern che aspetta e poi suona).
* Idee della proposta che non ho fatto, perché vanno decise dopo aver ascoltato: un Ricicla che sceglie il pattern
  meno amato invece del più vecchio; un solo FINE al posto dei due (pilota e giardino); un gesto «Innesta» sulla
  pagina (questo seme su quella traccia).
