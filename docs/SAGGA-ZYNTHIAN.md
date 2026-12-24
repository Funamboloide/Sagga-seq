# SAGGA SEQ sullo Zynthian

Lo Zynthian fa i suoni, SAGGA SEQ fa il sequencer: al posto di zynseq, sullo stesso Raspberry Pi. È lo stesso codice
dell'FM-1 (0.41.1), compilato per il Pi: le stesse tracce, gli stessi generi e generatori, VIAGGIO, THEORY, il grid.
Cambia solo il corpo:

* **tasti, manopole e schermo dell'FM-1** → una pagina web sul tablet, **il pannello**;
* **l'USB dell'FM-1** → due porte MIDI dentro il Pi: **SAGGA SEQ 1** (le tracce, il clock, il PLAY: va alle catene dello
  Zynthian) e **SAGGA SEQ 2** (il grid: va al bridge dei Launchpad);
* **la memoria dell'FM-1** → due file in `/zynthian/sagga/state`;
* **le pagine del tablet di RaspiMIDIHub** (SAGGA Remote, Live, Engines, Mod, Mutes, BeatStep) → le stesse pagine,
  gli stessi plugin, su un'altra pagina web: **le pagine** (§5).

zynseq resta dentro lo Zynthian, semplicemente non lo usi. Toglierlo vorrebbe dire modificare lo Zynthian stesso, e ogni
suo aggiornamento lo rimetterebbe: SAGGA SEQ gira accanto, senza toccarlo.

**Non ancora provato su uno Zynthian vero.** È provato sul computer (il programma, il pannello, le pagine, il tempo del
clock, i progetti salvati). I punti segnati **(da verificare)** sono quelli dove la prima prova sullo Zynthian può chiedere un
ritocco.

## 1. Cosa serve

* lo Zynthian (Pi 5; va anche un Pi 4), collegato a internet la prima volta, per l'installazione;
* i due Launchpad Mini attaccati allo Zynthian **prima di accenderlo**;
* un tablet o un telefono sulla stessa rete dello Zynthian;
* se vuoi, il BeatStep Pro (anche lui attaccato prima di accendere);
* il file `sagga-zynthian-0.40.0.zip`.

## 2. Installare (una volta)

Dal PC, con lo Zynthian acceso e in rete:

```sh
scp sagga-zynthian-0.40.0.zip root@zynthian.local:/root/
ssh root@zynthian.local
unzip sagga-zynthian-0.40.0.zip
cd sagga-zynthian-0.40.0
sh install.sh
reboot
```

La password è quella dello Zynthian (di fabbrica `opensynth`). `install.sh` compila SAGGA SEQ sul Pi (un minuto) e
installa tre servizi: **sagga-zyn** (SAGGA SEQ e il pannello), **sagga-grid-bridge** (il bridge dei Launchpad, lo
stesso del Pi del tavolo grande) e **sagga-pagine** (le pagine del tablet). Il riavvio serve: SAGGA SEQ deve partire
prima di JACK (vedi §8).

* **Aggiornare**: lo stesso giro con lo zip nuovo. I progetti restano.
* **Togliere**: `sh install.sh --remove` dalla cartella dello zip. I progetti restano in `/zynthian/sagga`.
* **Il pilota (0.42) e il giardino (0.43)** ci sono anche qui, nel bridge, e arrivano spenti. Si accendono con un
  file nella cartella dei progetti, poi `systemctl restart sagga-grid-bridge`: `echo acceso >
  /zynthian/sagga/projects/pilota.txt` (il pilota), `echo acceso > /zynthian/sagga/projects/giardino.txt` (il
  giardino; il suo humus è `humus.json.gz` nella stessa cartella). Sul grid: la vista AUTO, la prima riga il pilota,
  la seconda il giardino (`SAGGA-GRID.md`, 1.1f e 1.1g, nel repository). Dalla 0.44 tutti e due vogliono l'**FM-1
  0.44** (il giardino fa nascere pattern da quello che finisce nel tuo set; il pilota usa le mosse del viaggio, senza
  REMOTE da impostare). Dalla 0.45 le voci del giardino hanno una vita (entrano piccole, crescono, riposano) e su un
  progetto vuoto il giardino chiede a SAGGA le proposte del genere: per questo vuole SAGGA **0.45**.

## 3. Cosa dire allo Zynthian (una volta)

1. **Il MIDI di SAGGA.** Tra i dispositivi MIDI in ingresso dello Zynthian compare **SAGGA SEQ 1** (con un numero e la
   parola `capture` nel nome) **(da verificare: il nome esatto nel menu)**. Attivalo e mettilo in **modo multitimbrico**
   (l'opzione "Input mode (Multitimbral)"): così ogni canale va alla sua catena. Puoi rinominarlo "SAGGA SEQ".
   SAGGA SEQ 2 non compare, ed è giusto così: è il grid.
2. **I Launchpad non devono comparire** tra i dispositivi dello Zynthian: li tiene SAGGA SEQ per il bridge. Se
   compaiono, vedi §7.
3. **Il clock.** Lo Zynthian segua il clock esterno di SAGGA SEQ 1: delay e LFO a tempo seguono SAGGA.
4. **Le catene**, una per canale. Un progetto nuovo di SAGGA (il set) suona così: cassa 1, basso 2, secondo basso 3,
   rullante (clap) 4, hat 5, percussione 6, top (open hat) 7, lead 8, accordi 9, pad 10, arp 11; il 12 è libero.
5. **Non rimandare indietro** l'uscita MIDI delle catene verso SAGGA SEQ 1: le note rientrerebbero in SAGGA.

## 4. Il pannello

Sul tablet apri **http://zynthian.local:8091/** (oppure `http://<indirizzo dello Zynthian>:8091/`). Aggiungilo alla
schermata Home: si apre a tutto schermo, come un'app.

* **Lo schermo** è quello dell'FM-1, pixel per pixel.
* **Le manopole** (SELECT, ALGORITHM, PRESETS, K1-K4): trascina col dito (in su o a destra = avanti) oppure usa − e +.
  Ogni passo è uno scatto della manopola vera; girata in fretta accelera, come sull'FM-1.
* **MASTER** è il cursore.
* **I 14 tasti** hanno le loro luci; **i 27 tasti in basso** sono numerati come li conta il manuale: bianchi 1-16, neri
  1-11 ("bianco 11", "nero 3").
* **Le combinazioni** (HOME + PLAY, SEL + ALG, SAVE + K4…) si fanno con due dita, come sull'FM-1. Con un dito solo:
  tocca **TIENI** e poi il primo tasto, che resta premuto finché non lo ritocchi.
* Se il tablet si blocca o cambi app, i tasti premuti si rilasciano da soli.
* Più pannelli insieme vanno bene (il tablet e il telefono).

## 5. Le pagine (SAGGA Remote, Live, Engines, Mod, Mutes, BeatStep)

Le stesse pagine che hai su RaspiMIDIHub, su **http://zynthian.local:8092/**: dal pannello c'è il tasto **PAGINE**, dalle
pagine il tasto **PANNELLO** torna indietro. Sono proprio i plugin di RaspiMIDIHub, gli stessi file: le stesse celle,
gli stessi canali e CC, e i valori che SAGGA rimanda indietro muovono manopole e tasti come sull'hub.

* In alto le linguette: REMOTE, LIVE, ENGINES, MOD, MUTES, BEATSTEP (dalla 0.47: ENGINES era MOTORI, e BREAK non c'è più).
* **Larghe o strette**: sul tablet di traverso le pagine sono larghe (dodici celle per riga), sul telefono in piedi
  strette. Lo sceglie da sola; il tasto AUTO / LARGHE / STRETTE lo forza, senza riavviare niente.
* Le manopole si girano trascinando (in su o a destra = avanti); MORPH è una barra da toccare.
* **PANIC** in alto lascia andare quello che è tenuto (FILL, REPEAT, TEMP, KILL), come il PANIC dell'hub.
* Come sull'FM-1, **LIVE, ENGINES e MOD** (e SCENES, SNAPS e TAKE di REMOTE) parlano sui canali 12 e 13, che il progetto
  ascolta solo con **REMOTE 13 + 14**: SAVE + K2 dal pannello, una volta per progetto (passare al profilo STAGE con
  SAVE + K4 lo mette da solo sul progetto aperto).
* **SAGGA BeatStep**: il BeatStep Pro attaccato allo Zynthian prima di accenderlo (SAGGA se lo tiene, come i
  Launchpad). Sulla linguetta BEATSTEP ci sono Pads, Encoders, LEARN e il contatore, come sull'hub; quello che impara
  resta anche dopo un riavvio.

Rispetto all'hub mancano: la matrice (qui i collegamenti sono già fatti), rinominare o ricollegare le celle, i plugin
di RaspiMIDIHub stesso (MIDI Delay e gli altri: sullo Zynthian ci sono i suoi effetti MIDI nelle catene) e le uscite CV
del BeatStep suonate da SAGGA.

## 6. Cosa cambia rispetto all'FM-1

* **Niente tasti fisici**: il pannello e il grid.
* **Il click del metronomo come suono dell'FM-1** qui non c'è: usa il click MIDI su un canale, con una catena dello
  Zynthian che fa il suono.
* **I progetti** stanno nello Zynthian, separati da quelli dell'FM-1. Per portarli da una parte all'altra si esportano
  come `.sgq` (vanno in `/zynthian/sagga/projects`, dove la vista LIB del grid li vede) e si copiano i file
  **(da verificare: il giro completo)**.
* **La pagina del Pi del tavolo grande** (porta 8090: l'editor dei progetti, le celle di RaspiMIDIHub) qui non c'è; le
  pagine del tablet sì (§5).
* **Aggiornare SAGGA** si fa con lo zip nuovo e `install.sh`, non dal pannello.
* La batteria sullo schermo è sempre piena; "USB reconnect" non fa niente; il test dal PC (il banco) è per l'FM-1.

## 7. Se qualcosa non va

* **Il pannello non si apre**: `systemctl status sagga-zyn` e `journalctl -u sagga-zyn -e`.
* **Il grid è spento**: `journalctl -u sagga-grid-bridge -e`. Se i Launchpad risultano occupati, JACK li ha presi prima
  di SAGGA: nel log di sagga-zyn, all'avvio, deve esserci `held Launchpad Mini ...`. Se c'è `could not hold`, riavvia
  lo Zynthian con i Launchpad già attaccati. Un Launchpad attaccato a Zynthian già acceso dovrebbe andare comunque:
  SAGGA lo prende entro due secondi **(da verificare)**.
* **Nessun suono**: SAGGA SEQ 1 è attivo e multitimbrico? Le catene sono sui canali giusti? La pagina
  **http://zynthian.local:8091/info** dice se il MIDI c'è (`"alsa":1`) e quali Launchpad sono tenuti.
* **Le pagine non muovono niente**: in alto a destra deve esserci il pallino verde "SAGGA SEQ 2 collegato"; se no,
  `journalctl -u sagga-pagine -e`. LIVE, ENGINES e MOD vogliono REMOTE 13 + 14 nel progetto (§5).
* **Note in ritardo o irregolari**: `journalctl -u sagga-zyn` dice se SAGGA ha avuto la priorità real-time.

## 8. Come funziona (per chi vuole sapere)

* **sagga-zyn** è il codice dell'FM-1 con, al posto dell'hardware, l'orologio del Pi, il MIDI di ALSA, il pannello web e
  due file. Il ciclo del sequencer gira una volta al millisecondo, in real-time.
* **Parte prima di JACK.** Lo Zynthian avvia JACK con `-X raw`, che apre ogni dispositivo USB MIDI in esclusiva: il
  bridge, che parla ai Launchpad attraverso il sequencer ALSA, li troverebbe occupati. sagga-zyn si collega ai Launchpad
  prima di JACK attraverso il sequencer ALSA, che invece li condivide: JACK li salta, e il bridge li apre come sul Pi del
  tavolo grande. Lo Zynthian così non li vede proprio: nessun suo driver sopra, nessun pad trasformato in nota.
* **SAGGA SEQ 1** è dichiarata come porta "fisica": a2jmidid la porta in JACK e lo Zynthian la elenca tra i suoi
  dispositivi MIDI. **SAGGA SEQ 2** non viene mai mostrata a JACK: il traffico del grid non arriva alle catene.
* **Il pannello** è servito da sagga-zyn stesso, sulla porta 8091: niente internet, niente librerie esterne.
* **Le pagine** (sagga-pagine, porta 8092) caricano i plugin di RaspiMIDIHub così come sono: un piccolo programma fa le
  veci dell'hub (la parte che i plugin usano: le celle, i loro CC in andata e ritorno, le impostazioni) e le collega alla
  porta SAGGA SEQ 2. SAGGA tiene anche il BeatStep Pro prima di JACK, come i Launchpad.
* I file: il programma, il pannello e le pagine in `/zynthian/sagga` (i plugin in `/zynthian/sagga/pagine`), i
  progetti e le impostazioni delle pagine in `/zynthian/sagga/state`, gli export e la libreria del grid in
  `/zynthian/sagga/projects`, i pattern e le progressioni del Pi in `/zynthian/sagga/hub`.
