# SAGGA SEQ 0.34.1

Una cosa sola: **la traccia 12 torna a essere scritta**, come nella 0.33.

Nella 0.34.0 KIT e BAND non scrivevano più sulla 12. Avevo capito male la tua risposta: «per la traccia 12 va bene»
voleva dire che ti andava bene com'era. L'ho rimessa.

| il pezzo | il file | |
| --- | --- | --- |
| **l'FM-1** | `sagga-0.34.1.fwsc` | da installare |
| **il Pi** | `sagga-hub-0.34.1.zip` | è uguale alla 0.34.0, cambia solo il numero: se sul Pi hai già la 0.34.0 puoi lasciarla |

## Cosa cambia

* **La batteria in più va sulla 12.** KIT, KIT+BASS, IN KEY e BAND: le tracce di batteria sono cinque (da 1 a 5). Se il
  genere ha una sesta batteria, va sulla traccia 12. In techno è il ride: lo schermo dice `TECHNO BAND #1: 10 TRACKS`.
* **Sulla 12 non va mai una parte principale del genere.** Le parti principali scelgono per prime le tracce da 1 a 5.
* **Se il genere ha più di sei batterie**, quelle dopo restano fuori e lo schermo le nomina:
  `BATIDA BAND #1: 9 TRACKS, NO ROOM: RIM TOM`. Succede in sei generi (la tabella sotto).
* **Una traccia 12 che hai scritto tu resta tua.** Se sulla 12 c'è qualcosa di scritto e la traccia non ha un ruolo,
  BAND non la tocca.
* **Il canale.** In un progetto nuovo la traccia 12 esce sul canale 12, che sul tuo set è lo Zynthian. Per farla suonare
  dalla riserva dell'M8 2 mettila su un canale da 13 a 16 (HOME 1 K1).

Tutto il resto della 0.34.0 non cambia: l'ordine delle tracce (batterie, bassi, il resto), i canali di prima, la
libreria su due battute, DA ABLETON nello stesso ordine.

## Genere per genere (progetto nuovo, BAND)

| genere | traccia 4 | traccia 5 | traccia 12 | restano fuori |
| --- | --- | --- | --- | --- |
| TECHNO | PERC | OPEN HAT | RIDE | |
| HARDTECHNO | PERC | OPEN HAT | RIDE | |
| DUB TECHNO | SHAKER | PERC | | |
| HOUSE | SHAKER | OPEN HAT | PERC | |
| UK GARAGE | PERC | OPEN HAT | SHAKER | |
| UK FUNKY | CONGA | PERC | RIM | TOM |
| DUBSTEP | PERC | CRASH | | |
| JUNGLE | PERC | RIDE | CRASH | |
| REGGAETON | CONGA | SHAKER | RIM | PERC |
| BATIDA | CONGA | PERC | SHAKER | RIM, TOM |
| GQOM | PERC | TOM | SHAKER | CONGA |
| ELECTRO | COWBELL | OPEN HAT | CLAP | |
| DRUM+BASS | PERC | RIDE | SHAKER | |
| BALANI | PERC | SHAKER | CONGA | TOM |
| FOOTWORK | PERC | CLAP | TOM | |
| TRANCE | PERC | OPEN HAT | RIDE | CRASH |
| UK DRILL | PERC | RIM | | |
| HARDCORE | PERC | OPEN HAT | CRASH | |
| PHONK | COWBELL | PERC | | |
| BAILE FUNK | PERC | CONGA | TOM | |
| MERENGUE | PERC | CONGA | | |

Per avere una parte rimasta fuori: seleziona una traccia libera, scegli la parte con SEQ + SELECT e premi BEAT.

## Cosa ho provato e cosa no

Tutto sul simulatore, con il codice del firmware. **Niente sull'FM-1 vero.**

* BAND e KIT in tutti i 21 generi su un progetto nuovo: la prima batteria senza posto è sulla 12, con la sua frase.
* Lo stesso su un progetto con le tracce della 0.33.
* Una traccia 12 con un passo scritto da te e senza ruolo: BAND la lascia com'è.
* I gruppi DRUMS, BASS e MELODIC: la 12, quando ha una batteria, è nel gruppo delle batterie.
* Tutta la suite dei test passa.

## La dimensione

I numeri li dà GitHub quando compila il firmware: li scrivo qui appena ci sono.

## Le tue risposte e cosa manca

* **I tasti con SEL nelle finestre**: vanno bene, il punto è chiuso.
* **Le scene**: ti consiglio di tenerle. DA ABLETON fa i progetti in scene. Una scena cambia la sezione senza toccare il
  suono che stai girando a mano; una snapshot riporta anche macro, LFO e impostazioni delle tracce. E toglierle adesso
  vorrebbe dire rifare il formato dei progetti, l'importatore, il grid, il tablet e il manuale a pochi giorni dal blocco.
  Decidi tu.
* **MORPH**: non hai un motivo per tenerlo. Serve solo se prepari scene con valori diversi delle lane CC e vuoi passare
  dall'una all'altra con una manopola: per quel gesto hai già le macro, FILTER ed ENERGY. Lo tolgo dal pannello se mi
  dici di sì.

Ancora da fare, in quest'ordine:

1. Le altre pagine SAGGA del tablet larghe, come SAGGA Mutes Wide (solo il Pi).
2. Scrivere un pattern nuovo mentre la traccia suona il suo.
3. BREAK e TAPE via dal pannello.
4. THEORY rifatta: parametri dal vivo al posto dei seed, una traccia che risponde a un'altra, pensata su due battute.
5. RISER, DROP, ENERGY e ROLL rivisti.
6. COOK ed EVOLVE anche con i pattern del Pi.
7. Il manuale: le lezioni e le tabelle dei generi con i numeri di traccia nuovi, a firmware fermo.

Il firmware si ferma il 13 dicembre e il live è il 29: non ci sta tutto. Dimmi quali di questi punti ti servono di
sicuro per il live.
