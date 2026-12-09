# SAGGA SEQ 0.37.1

L'FM-1: una cosa sola, trovata dalle tue prove. **La riga dei messaggi non perde più il suo testo.**

| il pezzo | il file | |
| --- | --- | --- |
| **l'FM-1** | `sagga-0.37.1.fwsc` | da installare, dalla pagina del Pi: FIRMWARE (l'FM-1 fermo). Lo schermo dice `SAGGA SEQ 0.37.1` |
| **il Pi** | `sagga-hub-0.37.1.zip` | è uguale alla 0.37.0, cambia solo il numero: se sul Pi hai già la 0.37.0 puoi lasciarla |

I progetti non cambiano.

## Cosa cambia

Quando dal grid sceglievi la lunghezza di una nota (la vista TRACK 3, riga 7: il gate del passo sotto il cursore), lo
schermo doveva dire per un secondo e mezzo `31 STEP`, `1.5 STEP`, `8 STEP`. Invece a volte diceva un numero che non
c'entrava: `1`, `51`. Il testo stava in un posto che lo schermo usa anche per scrivere i suoi numeri, e il numero
successivo ci finiva sopra. Adesso il messaggio ha il suo posto e resta quello che deve essere.

Era solo la scritta: la lunghezza della nota veniva messa giusta anche prima.

Ho guardato anche gli altri messaggi. Uno era nella stessa situazione, la lunghezza di un LOOP in battute (`2 BARS`):
lì il numero sopra era sempre lo stesso, quindi non si vedeva, ma adesso ha il suo posto anche lui.

## Le tue prove: cosa hanno detto

Hai fatto girare l'esploratore due volte con la 0.37.0: **il banco** (33 sessioni, pagine, grid e pannello) e
**l'FM-1 completo** (38 sessioni). Le ho rifatte tutte nel simulatore con gli stessi eventi negli stessi millisecondi.

* **Il banco:** tutto uguale al simulatore tranne una sessione, la b028: dopo il gate di un pad del grid l'FM-1 diceva
  `31 STEP` e il simulatore `51`. Era questo errore: c'era tutte e due le volte, solo in momenti diversi.
* **Con il simulatore corretto** l'errore si vede sull'FM-1 vero in dieci sessioni: cinque del banco (b006, b015, b020,
  b030, b032) e quattro dell'FM-1 completo (s031, s035, s036, s038), più la b028. L'FM-1 diceva `1` o `40%` dove doveva
  dire `32 STEP`, `1.5 STEP`, `12 STEP`, `40 STEP`, `20 STEP`, `8 STEP`. Con la 0.37.1 sparisce.
* **Una differenza che non è del firmware (s035):** un pacchetto della prova si è perso per strada e il Pi l'ha
  rimandato dopo un secondo. Dodici eventi sono arrivati insieme, fino a 400 millisecondi dopo il loro momento, e l'FM-1
  ha letto nello stesso giro il SEQ lasciato, PRESETS +1 e SEL premuto: ha scritto il pattern 2 (SEL + PRESETS). Una
  mano non fa mai così. Il confronto adesso riconosce questo caso e lo segna come "da guardare", non come errore.
* **Il resto è tempo, non errori:** sonde lette sul confine di uno step, tasti letti qualche millisecondo dopo. Come
  sempre.
* **Le celle:** due volte RaspiMIDIHub ha perso le celle dell'FM-1 nel riavvio, e il Pi le ha rimesse. Va bene così.

Una cosa che si vede solo nella prova: dopo ogni riavvio l'FM-1 ci mette da 11 a 17 secondi a ricomparire sul Pi, e
spesso il Pi deve "staccarlo e riattaccarlo" dall'USB. La prova lo aspetta e va avanti. Dal vivo non ti tocca: l'FM-1
si riavvia solo se lo spegni.

## Cosa ho provato e cosa no

* **Nel simulatore:** una prova nuova preme SHIFT + il pad 15 della riga 7 nella vista TRACK 3 mentre la musica gira e
  legge lo schermo sei volte in un secondo e mezzo: dice sempre `31 STEP`. Con la 0.37.0 la stessa prova legge `1`.
  Poi un LOOP di 2 battute: il messaggio resta lo stesso. Tutte le altre prove passano.
* **Le due raccolte rifatte con la 0.37.1:** b028 torna uguale all'FM-1. Le dieci sessioni sopra diventano diverse, ed è
  giusto: l'FM-1 delle raccolte era ancora la 0.37.0, con la scritta sbagliata. Tutto il resto resta uguale.
* **Sull'FM-1 vero non l'ho provata:** non posso. Se vuoi una conferma, nel grid TRACK 3 tieni SHIFT e premi un pad della
  riga 7 mentre la musica gira: lo schermo deve dire `N STEP` finché il messaggio non sparisce.

## La dimensione

Il firmware cresce di 64 byte: 507.108 su 581.564 (la 0.37.0: 507.044). La RAM fissa e lo spazio grande, dove
sta il progetto, non cambiano: 88.656 su 98.304 e 341.988 su 344.064.

## Cosa resta

Il firmware si ferma il 13 dicembre. Dopo il 13: le lezioni del manuale e le tabelle dei generi (solo testo). Se
provando trovi ancora qualcosa, lo sistemo fino al 13.
