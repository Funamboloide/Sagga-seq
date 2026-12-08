# SAGGA SEQ 0.35.0

L'FM-1 e il Pi: **THEORY rifatto da capo** (i punti 24, 28, 29, 31 e la seconda metà del 5 della tua lista).

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.35.0.zip` | per primo, dalla pagina del Pi: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.35.0.fwsc` | poi, dalla pagina del Pi: FIRMWARE (l'FM-1 fermo). Lo schermo dice `SAGGA SEQ 0.35.0` |

Aggiorna tutti e due: la pagina SAGGA Live della 0.35 manda numeri che solo l'FM-1 0.35 capisce.

## Perché

Mi avevi scritto: *THEORY è come la libreria ma peggio. Io volevo modificare dei parametri tecnici live, e quindi
cambiare i pattern senza scriverli.* E: *il SEED è inutile, come un lancio di dadi: toglilo*. *La VARIATION (K4)
funziona poco e a caso.* Volevi una manopola che cambia tutte le tracce in modo organico, *tipo l'energia ma più
sensata*, e parti che rispondono alle altre nel ritmo e nella melodia.

Avevi ragione. THEORY era un posto da cui **prendere** un pattern: un numero (il seme) al posto di un nome. Nella
0.35 non prende più niente: **piega quello che suona**.

## Come è adesso: SEQ pagina 8, quattro manopole per tutte le tracce

Le quattro manopole lavorano su **tutte le tracce insieme**: i tuoi pattern, quelli della libreria, quelli del Pi.
Non scrivono niente. Usano le regole di ogni genere (le stesse dei motori: per TECHNO, HOUSE, DNB, DUBSTEP, REGGAETON
e BALANI scritte a mano, per gli altri contate dalla libreria). **Al centro tutto suona come è scritto**: un progetto
in cui non le giri suona come prima.

* **K1 DENSITY** (da -50 a +50). Giù: ogni parte perde i colpi **leggeri**, quelli nei posti meno importanti per il
  suo genere, i più piano per primi. Non perde mai l'**ossatura**: le quattro casse della techno, l'accordo del pad, un
  passo con il LOCK. Su: ogni parte suona **dove il suo genere la suonerebbe**, prima nei posti che suona già in
  un'altra battuta, più piano di quello che è scritto. Quanto cambia dipende dallo strumento: charleston e percussioni
  respirano tanto, cassa, sub e pad poco, un crash non viene mai aggiunto. È **sempre lo stesso ordine**: quello che
  suona a +20 suona anche a +30, e ogni giro è uguale. Non è un dado. È questa la manopola "tipo energia ma più
  sensata".
* **K2 LISTEN** (da 0 a 100). Le parti **si ascoltano**: una parte lascia spazio a quella a cui risponde dove quella
  suona, e le **risponde** un sedicesimo o due dopo. Il charleston, l'open hat, il ride, il basso, il rumble
  rispondono alla **cassa**; le percussioni (shaker, conga, tom, cowbell) al **rullante** o al **clap**; una melodia
  (lead, voce, balafon) agli **accordi**; l'arpeggio alla melodia. Una melodia che risponde a una melodia ne prende la
  nota. Cassa, rullante e accordi guidano. Le scelte restano uguali per una frase delle MOSSE, alla frase dopo cambiano.
* **K3 MUTATE** (da 0 a 100). Le parti **si muovono da sole**, una battuta alla volta: un colpo un sedicesimo prima o
  dopo, uno in più, uno in meno, una nota di una melodia un grado della scala sopra o sotto (mai sul tempo). Mai
  l'ossatura, mai un passo con il LOCK. Al massimo otto cambi per traccia: oltre, il più vecchio torna a posto. Quando
  riporti MUTATE a 0, quello che si era mosso **torna a casa** un cambio alla volta; **SEL + K3** lo riporta subito
  tutto (`MUTATE: THE PARTS AS WRITTEN AGAIN`). È la parte organica che chiedevi.
* **K4 TENSION** (da -50 a +50). Giù: le note vanno **verso l'accordo** che suona (quello di FOLLOW, se no l'accordo di
  casa della tonalità): prima le note forti di una melodia, poi tutte; un accordo perde le note che non sono sue (un
  minore settima diventa la triade); il basso va sulla fondamentale. Su: le note **escono dall'accordo**: una nota
  debole va alla vicina nella scala, da +25 anche quelle forti; un accordo prende la **settima**, da +35 anche la
  **nona**; il basso esce dalla fondamentale. Solo le tracce IN KEY o FOLLOW, mai la batteria. Senza tonalità: il
  minore della fondamentale, come FOLLOW.
* **SEL + K1**: su quali tracce lavorano le quattro manopole. ALL, DRUMS, BASS, MELODIC, o due gruppi insieme
  (`THEORY ACTS ON: DRUMS`).

Lo schermo e il grid fanno vedere quello che suona: un passo che THEORY aggiunge in azzurro, uno che toglie spento.

### Con le MOSSE

L'**ENERGIA** delle MOSSE (GLO 3 K1, RISER, DROP, la riga dell'energia sul grid, il telecomando) ora aggiunge e toglie
colpi **nello stesso ordine di DENSITY**, su tutte le tracce, e non toglie mai un colpo alla cassa. Il **FILL** suona
di più nella sua battuta, ancora di più nella seconda metà, ogni parte nei posti di quella battuta. Fino alla 0.34
tutti e due aggiungevano e toglievano colpi **a caso**, diversi a ogni giro.

### WRITE LIVE

SEQ + bianco 7 scrive nei pattern delle tracce dello SCOPE quello che fanno **DENSITY e MUTATE** (un colpo aggiunto
arriva con le note e la velocity con cui suonava). Poi DENSITY torna a 0 (è una manopola sola per tutte le tracce) e
i movimenti di MUTATE delle tracce scritte spariscono: suonano quello che c'è scritto (`LIVE WRITTEN TO 1 TRACK,
DENSITY BACK TO 0`). TENSION e LISTEN non si scrivono: suonano con la musica.

THEORY lascia stare una traccia il cui ritmo non è il suo pattern (EUCLID LIVE, un algoritmo che fa il ritmo), una
TAPE e una BREAK.

### Sul tablet e sul grid

* **SAGGA Live**: la riga THEORY è **DENSITY, LISTEN, MUTATE, TENSION** (canale 12, CC 56-59, da 0 a 100; DENSITY e
  TENSION si leggono da -50 a +50 come sull'FM-1). Sono gli stessi numeri di prima: non c'è niente da ricollegare.
  L'FM-1 rimanda i suoi valori al tablet.
* **Il grid**: vista BEAT, pagina 2 dei generi, **pad 12** (prima era il SOURCE). È azzurro quando THEORY sta piegando
  qualcosa; premuto, rimette le quattro manopole al centro e toglie i movimenti (`THEORY: EVERY PART AS WRITTEN`).

## Cosa non c'è più

Il **SOURCE** (LIBRARY, THEORY, FREE), il **PROSSIMO SEME**, il **SEME** e la **VARIAZIONE** della traccia: i motori
non sono più sul pannello. BEAT, KIT e BAND caricano sempre dalla libreria (e dal Pi).

Un progetto della 0.23-0.34 fatto dai motori **si apre come uno della libreria**: i pattern come li avevi salvati,
suonati come sono scritti. Niente viene rifatto. Le quattro manopole si salvano con il progetto (un pezzo nuovo del
file: la 0.34 apre i progetti della 0.35 e lo salta). I movimenti di MUTATE non si salvano: un progetto si apre come è
scritto.

## Il punto 26, seconda metà

*Impostato un genere, le tracce devono già essere IN KEY o no, con lo strumento giusto, FOLLOW...* Ho controllato: in
un progetto nuovo è già così dalla 0.33. Le tracce 1-5 sono batteria (DRUM), le 6-11 sono IN KEY e FOLLOW. Quando
scegli un genere, ogni traccia ancora vuota prende lo strumento di quel genere (con HOUSE la 4 diventa SHAKER, la 7
SUB, la 8 VOX, la 9 PIANO). Una traccia con qualcosa di scritto tiene il suo nome. Se ti è capitato un caso in cui non
succede, dimmi quale e lo sistemo.

## Cosa ho provato e cosa no

**Niente sull'FM-1 vero, niente sul Pi vero, niente con il tablet in mano.** Tutto è provato sul simulatore.

* Le regole di DENSITY su tutti i 2154 pattern della libreria della 0.33, in ogni genere: lo stesso ordine a ogni
  valore, l'ossatura e i LOCK mai tolti, niente aggiunto dove una nota lunga suona ancora, mai un crash o un pad
  aggiunto, il FILL nella sua battuta. MUTATE: mai l'ossatura, una nota mai sul tempo. TENSION: in tre scale e dodici
  tonalità, la settima e la nona sugli accordi, le note sull'accordo a -50.
* Sul simulatore con la band TECHNO: DENSITY giù e su, lo stesso ordine; LISTEN (il basso e il charleston rispondono
  alla cassa, il ride le lascia spazio, le percussioni rispondono al clap); MUTATE che si muove e torna; TENSION sulle
  note dello stab, del pad e del basso; WRITE LIVE; i CC del tablet e i valori che tornano; il salvataggio e la
  riaccensione; un progetto della 0.34 fatto dai motori che si apre come uno della libreria.
* L'ENERGIA e il FILL delle MOSSE con l'ordine nuovo.
* L'esploratore: le sue situazioni con i motori sono diventate situazioni con THEORY. Due situazioni che si chiamavano
  BALANI dalla 0.33 erano in realtà FOOTWORK (il genere EXPERIMENT non ha più posto sulla manopola e il conto era
  sbagliato di uno): ora sono BALANI.
* Tutta la suite dei test passa.

Cosa ascoltare per primo quando la provi: DENSITY a -50 e a +50 sulla band TECHNO, e LISTEN a 100 sul basso. Se una
parte perde un colpo che per te è ossatura, o ne aggiunge uno dove non va, dimmi il genere e lo strumento: le regole
sono tabelle e si correggono.

## La dimensione

Il firmware cresce di 8.204 byte: 498.208 su 581.564 (la 0.34.1: 490.004). La RAM fissa cresce di 1.200 byte, per
il piano di ogni traccia e per quello che THEORY ricorda mentre suona: 86.608 su 98.304. Lo spazio grande, dove sta il
progetto, cresce di 8 byte (le quattro manopole): 341.988 su 344.064.

## Cosa resta

Della tua lista, dopo questa: scrivere un pattern nuovo mentre la traccia suona il suo (23, con il 6); BREAK e TAPE
fuori dal pannello (34-36); RISER, DROP, ENERGY e ROLL (32, 37); COOK ed EVOLVE con i pattern del Pi (9); le lezioni
del manuale e le tabelle dei generi, dopo il 13 dicembre.
