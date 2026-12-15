# SAGGA SEQ 0.41.1

L'FM-1 e il Pi. È la 0.41.0 con una correzione sola, trovata dalle tue prove del 14 dicembre. **Non è obbligatoria.**

| il pezzo | il file | |
| --- | --- | --- |
| **il Pi** | `sagga-hub-0.41.1.zip` | prima questo: AGGIORNA IL PI |
| **l'FM-1** | `sagga-0.41.1.fwsc` | poi questo: FIRMWARE, Installa |
| lo Zynthian (se lo usi) | `sagga-zynthian-0.41.1.zip` | come dice `SAGGA-ZYNTHIAN.md` |

Lo schermo dice `SAGGA SEQ 0.41.1` per tre secondi dopo l'accensione.

**Aggiornamento del 15 dicembre: provata sull'FM-1 vero.** Hai rifatto l'FM-1 completo con la 0.41.1 nell'FM-1 e nel
Pi: 39 sessioni, tutte come il simulatore. Nessun messaggio della prova rimandato (con la 0.41.0, nello stesso giro,
erano 9) e nessun comando di riavvio perso: per i messaggi della prova la strada era quella. Puoi tenerla per il live.
Da qui in giù le note sono come le avevo scritte il 14, prima della tua prova.

**La 0.41.1 non l'ho provata sull'FM-1 vero.** La 0.41.0 l'hai provata tu, e va. Per il live del 29 puoi restare sulla
0.41.0: quello che suoni è identico nelle due. Se metti la 0.41.1, fai un giro della prova prima del live ([più
sotto](#come-si-vede-se-funziona) cosa guardare).

## Le tue prove della 0.41.0

Hai fatto i due giri sull'FM-1 vero. I Launchpad non servivano: la prova usa due Launchpad finti.

* **Il banco, 34 sessioni**: l'FM-1 fa quello che fa il simulatore in tutte. 0 errori, niente da guardare.
* **L'FM-1 completo, 39 sessioni**: uguale al simulatore in 38. La numero 36 usciva diversa, per il motivo che trovi
  qui sotto. Rifatta nel modo giusto è uguale anche lei.
* Nessun blocco, nessuna nota appesa, nessun messaggio perso per strada, il clock giusto. Alla fine dei due giri il tuo
  progetto è tornato in memoria e le celle di RaspiMIDIHub erano a posto.
* Della 0.41 è girata una metà. I caricamenti nuovi sono usciti in sei sessioni, e cinque volte un pattern ha
  cominciato ad aspettare, come deve. **In nessuna sessione però un pattern che aspettava è poi entrato a suonare.**
  Quel pezzo sull'FM-1 vero resta da provare a mano, in due minuti:
  1. Nuovo progetto, **BAND** di TECHNO (SEQ + nero 7 tenuto), PLAY.
  2. Traccia 3 (il charleston). **SEL + PRESETS** quattro scatti: `T3 WRITES P5, P1 PLAYS`.
  3. SEQ + PRESETS fino a DUB, **SEQ + bianco 10**: `DUB HAT #1 > P5`. Il charleston che senti non cambia.
  4. **HOME + nero 5**: alla fine del giro entra il charleston DUB, con il suo swing e il suo GROOVE.
  5. Traccia 6 (il basso), stessa cosa con UK GARAGE: finché P5 non entra il basso non swinga. Quando entra, sì.

  Sono i punti 1, 2, 3, 5 e 6 di "Come provarla" nelle note della 0.41.0. Se il 4 o il 5 non vanno, dimmelo.

## La sessione 36

Prima di ogni sessione il Pi manda all'FM-1 un comando che lo fa ripartire pulito. Prima della 36 l'FM-1 non è
ripartito: quando il Pi gli ha chiesto chi era, ha risposto che era ancora al riavvio numero 35, acceso da 64 secondi.
La 36 è partita con la musica della 35 ancora dentro, e il simulatore, che parte sempre pulito, suonava un'altra cosa.
Rifatta nel simulatore partendo da dove era finita la 35, è uguale: le stesse 1266 note.

Era già successo tre volte il 9 dicembre, con la 0.38.0. Allora ti avevo scritto che il comando si perdeva
"probabilmente sul Pi". **Non era così.** L'FM-1 conta quello che riceve dalla USB, e il Pi glielo chiede due secondi
dopo: il comando gli è arrivato, intero, e il suo test non l'ha mai visto.

Nel firmware c'è un posto solo dove un messaggio arrivato intero può sparire senza che nessun contatore lo veda. Il
programma dell'FM-1 guardava **due volte di seguito** se la USB aveva un messaggio pronto: una volta per SAGGA SEQ, una
per l'installatore degli aggiornamenti. L'installatore prende qualunque messaggio e, se non è suo, lo butta. Un
messaggio che arrivava proprio fra le due guardate lo prendeva l'installatore, e andava perso.

Lo stesso succedeva ai messaggi della prova. In ognuno dei sei giri che hai fatto (0.37.0, 0.38.0, 0.41.0) il Pi ne ha
dovuti rimandare da 2 a 14, in tutto 43 su circa 112.000. Li ho controllati uno per uno: tutti e 43 erano messaggi che
l'FM-1 non aveva mai lavorato la prima volta.

**Che la strada sia questa è probabile, non provato.** Non spiega perché il comando di riavvio si perda più spesso
degli altri (4 volte su 215, contro 43 su 112.000). Lo può dire solo il tuo FM-1.

## Cosa cambia nell'FM-1

Una cosa: il programma guarda una volta sola, e il messaggio pronto va a SAGGA SEQ o all'installatore secondo di chi
è. Niente di quello che suoni cambia. I progetti sono gli stessi: passi dalla 0.41.0 alla 0.41.1 e indietro senza fare
niente.

Nel live questo difetto toccava poco. Da lì passano solo i messaggi lunghi che il Pi manda all'FM-1: i pattern e le
progressioni del Pi, la libreria (i progetti che carichi dal Pi), l'editor, la prova. I tasti, le manopole, le pagine
del tablet e il grid non passano da lì. Qualche volta ogni diecimila, un messaggio del Pi poteva non arrivare.

## Cosa cambia nel Pi

* **Il programma della prova controlla che l'FM-1 sia ripartito davvero** prima di ogni sessione. Se non è ripartito
  rimanda il comando, fino a tre volte, e lo scrive: `l'FM-1 non e' ripartito: non ha preso il BOOT. Lo rimando, 1 di
  3`. Se non riparte nemmeno così, si ferma lì. Una sessione non parte più sulla musica di quella prima, qualunque sia
  il motivo. Lo stesso fa il programma della prova dal PC.
* **Il confronto riconosce una sessione partita senza riavvio** nelle raccolte già fatte e la rifà da dove era finita
  quella prima. È così che ho potuto dire che la tua 36 è uguale.
* Lo zip del Pi lo puoi mettere **anche da solo**, con l'FM-1 lasciato alla 0.41.0: la prova funziona lo stesso, e il
  resto del Pi non cambia.

## Come si vede se funziona

Metti tutti e due i pezzi e rifai l'FM-1 completo dalla pagina del Pi (quaranta minuti circa). Poi mandami i file come hai
fatto finora. Guardo due cose:

* nessuna riga `Lo rimando` nel log: nessun comando di riavvio perso;
* nessun messaggio della prova rimandato (erano da 2 a 14 per giro).

Se i messaggi rimandati spariscono, la strada era quella. Se ne resta qualcuno c'è dell'altro, e te lo dico. In tutti e
due i casi il Pi adesso se ne accorge e rimanda.

## Cosa ho provato e cosa no

* Un test nuovo (`tests/sagga_frame_poll.c`) con il codice vero della USB e dell'installatore dell'FM-1, al computer:
  fa arrivare il messaggio in ogni momento possibile. Con le due guardate si perde, con una mai. E l'installatore
  risponde come prima, in ogni momento: dalla 0.41.1 si installa un'altra versione come sempre.
* Le prove dei due programmi della prova (il Pi e il PC) con un FM-1 finto che non prende il comando: lo rimandano, lo
  dicono, e si fermano se non riparte mai.
* Ho rotto apposta i pezzi nuovi in quattordici punti, uno alla volta, per vedere se i test se ne accorgono. Tredici
  li hanno visti subito. Uno era passato: era un test troppo debole. L'ho rinforzato e adesso lo vede.
* Ho rifatto il confronto delle tue raccolte con il programma nuovo. La 0.41.0: il banco 34 sessioni, 0 errori; l'FM-1
  completo 39 sessioni, 0 errori, niente da guardare. La 0.38.0 del 9 dicembre: l'FM-1 completo 38 sessioni, 0 errori,
  niente da guardare; il banco 33 sessioni, 0 errori, una cosa da guardare (un campo degli LFO diverso all'inizio di
  una delle due sessioni partite senza riavvio: fra una sessione e l'altra il banco tocca le pagine, e quello non è
  nella raccolta).
* Tutta la suite passa (nel simulatore 2.016 controlli, nel test nuovo 56).

**Non provato:** la 0.41.1 sull'FM-1 vero. E il pacchetto per lo Zynthian non è mai stato provato su uno Zynthian
vero.

## Lo Zynthian

`sagga-zynthian-0.41.1.zip` è quello della 0.41.0 con il numero nuovo. La correzione è nel programma dell'FM-1, che lo
Zynthian non usa.

## Se qualcosa non va

Rimetti `sagga-0.41.0.fwsc` nell'FM-1 (FIRMWARE, Installa). I progetti sono gli stessi, non c'è niente da convertire.
Lo zip del Pi 0.41.1 può restare.

## I numeri

Sono quelli della build di GitHub, che è andata a buon fine senza avvisi del compilatore.

| | 0.41.0 | 0.41.1 | il limite |
| --- | --- | --- | --- |
| il firmware | 517.552 byte | **517.552 byte** | 581.564 |
| la RAM fissa | 89.088 byte | 89.088 byte | 98.304 |
| la memoria dei progetti (pool) | 342.372 byte | 342.372 byte | 344.064 |

* Le tre misure sono le stesse della 0.41.0: la correzione cambia poche istruzioni e non aggiunge memoria.
* Il pacchetto è `sagga-0.41.1.fwsc`, 610.272 byte, identità `FM-1_991`. Il contenuto è diverso da quello della
  0.41.0 (li ho confrontati): il codice nuovo c'è.
