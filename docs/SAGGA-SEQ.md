# SAGGA SEQ 0.47

A MIDI-only performance sequencer for the M-VAVE FM-1, built on Dinghy's platform. No synthesis: the FM-1 sends
notes, CCs and clock over USB to a hub (RaspiMIDIHub on a Raspberry Pi) that feeds the instruments. **Twelve
tracks** on sixteen MIDI channels, eight patterns of up to 64 steps per track (a step: up to **six notes**, **eight CC
lanes** a track), **32 scenes**, **sixteen snapshots**, a song of **128
entries**, sixteen LFOs, **sixteen keys**, eight project slots, a library of **22 genres** (0.34: every pattern a phrase
of two bars), **THEORY** - four knobs that bend every part while it plays, by its genre's rules: thinner or fuller,
parts that answer each other, a drift that comes home, notes nearer the chord or farther -, a bar in **any
metre** and tracks in **five or seven against four**, a **click** with a count-in, the keyboard's chords as the harmony,
its pedal and wheels recorded, and **the journey**: every set is cut into phrases, the **MOVES** (PERF's third page)
queue moves for the phrase's end (or the bar, or the beat), and what you played can become a song. With two Launchpads through the Pi it becomes a 16 x 8
grid sequencer ([SAGGA-GRID.md](SAGGA-GRID.md)); almost everything is also on the FM-1's own panel.

The screen says `SAGGA SEQ 0.47.1` for three seconds after power-on: that is how you know the update took.

This page is the reference: every control, every message. [MAPPA-GENERATORI.md](MAPPA-GENERATORI.md) (Italian) is the map of everything that makes or changes a pattern - which to use for what. The manual (Italian, a Claude Doc the author keeps) builds
a song step by step; [INSTALLA.md](INSTALLA.md) installs and updates the three parts (the FM-1, the Pi, the grid);
[storia/NOVITA.md](storia/NOVITA.md) is what each version brought, from 0.8 to 0.31.

## What is new in 0.47

**0.47.3** ([RELEASE-NOTES-0.47.3.md](../RELEASE-NOTES-0.47.3.md), Italian) is the Pi alone - the firmware is 0.47.1's,
unchanged, and the screen goes on saying 0.47.1: **the Pi's page is shorter, and the pilot follows second thoughts**. A
section's pad tapped in the same bar as a DROP of yours, right after it, wins (the Pi asks this firmware for its STATO with
MOSSA 71, DIMMI); a DROP taken back out of the queue in a phrase's last bar leaves the plan as it was, also at the end of a
DROP and in the OUTRO; BUILD's pad near the end no longer takes the OUTRO away.

**0.47.2** ([RELEASE-NOTES-0.47.2.md](storia/RELEASE-NOTES-0.47.2.md), Italian) is the Pi alone - the firmware is 0.47.1's: **the pads of the pilot's sections always do what they say, and your DROP
is the pilot's**. Until 0.47.1 the pad of a section the pilot thought was on did nothing (a second DROP, a BREAK after a DROP
of yours or after the drums brought back by hand), and a DROP you made yourself was no DROP to the pilot: its BREAK came on
top of it, or its BUILD's RISER. The Pi reads what this firmware's STATO already says of a DROP (below, 50; SAGGA-GRID.md,
1.1f).

**0.47.1** ([RELEASE-NOTES-0.47.1.md](storia/RELEASE-NOTES-0.47.1.md), Italian), the FM-1 and the Pi: **the DROP is whole**.
With the Pi's garden on, a voice of its could rest, go out or come in small right at a DROP. The garden now knows that a
DROP lands (the pilot tells it of its own; **STATO says one byte more**: a DROP waits in the queue, or has run in the
phrase that plays) and brings everybody in, at full voice, for the DROP's whole first phrase. This firmware's part:
**into the DROP you make nobody rests** - a rest the Pi asked for at that boundary does not run, whenever in the phrase you
ask for the DROP - **and every track plays at full voice**; and **a DROP ends the pilot's section that is on**: the garden's
voices of a group that section kept out are taken with it. The regista's protocol is **7** (below, 50 and 59). Without the
Pi's garden the DROP does what it did.

**0.47.0** ([RELEASE-NOTES-0.47.0.md](storia/RELEASE-NOTES-0.47.0.md), Italian), the FM-1 and the Pi: **the names everybody
uses**. What each thing does is as it was; this page and the others say the new names also where they tell what an
older version did.

| until 0.46 | since 0.47 | where |
|---|---|---|
| MOSSE | **MOVES** | PERF 3 (`PERF 3/5 MOVES`), the grid's view, HOME 4's line, PICK's |
| REGIA | **AUTO** | the grid's view of the pilot and the garden (`AUTO PAD n` for a tap; it was `REGIA RULE n`) |
| PALCO, SEMPLICE | **STAGE**, **SIMPLE** | the profiles, SAVE + K4 |
| INDIETRO | **BACK** | the move, in these pages (the screen always said `QUEUED: BACK 1 PHRASE`) |
| SALVA VIAGGIO | **SAVE THE SET** | SAVE + white 16, in these pages (the screen says `SET SAVED`) |
| the trail | **HISTORY** | the phrases BACK can bring back, on the screen (`THE HISTORY IS EMPTY`; these pages go on saying the trail) |
| SOWN | **WRITTEN** | the garden's pattern on the FM-1: `GARDEN: T3 P2 WRITTEN` |
| ESSENZIALE, PIENO, RESPIRO, TENSIONE, FINE | **GROOVE, DROP, BREAK, BUILD, OUTRO** | the pilot's sections (AUTO row 1, the Pi's page) |
| AUTOSEMINA, VENTO, GELA, FINE | **AUTO, MUTATE, FREEZE, OUTRO** | the garden's rules (AUTO row 2, pads 13-16) |
| Acqua, Vento, Innesto, Riposo, Respiro | **Durata, Mutazione, Altre tracce, Pausa, Fade** | the garden's sliders on the Pi's page (Incrocio and Memoria stay; giardino.json keeps its keys) |
| SAGGA Motori | **SAGGA Engines** | the tablet's page (its folder is still `sagga_motori`) |

The SysEx names of the regista (STATO, FRASE, REGIA LED, MOSSA ...) are the protocol's and stay: nothing on the wire
changed. **SEQ counts its pages as they are shown**: seven on every track that is no BREAK (`SEQ 1/7` .. `SEQ 7/7`,
THEORY the last); until 0.46 it said `/8` and went from 6 to 8, past a page there for the BREAK tracks of old projects
only. On such a track there are eight, as before. The second page of PERF says **`PERF 2/5`** in PERF (`GLO 2/5` with
GLO held), as the others did. The Pi's **Nuovo** makes the project this firmware's NEW PROJECT makes (`sagga_sgqjson
set`), not the blank image a project is read onto; BREAK IN SLICE and the tablet's Break page are gone; the editor
shows its Tape tab for a project with a TAPE track only. The BREAK and TAPE engines are still here, for the projects
that have such a track.

## What was new in 0.46

**0.46.4** ([RELEASE-NOTES-0.46.4.md](storia/RELEASE-NOTES-0.46.4.md), Italian) is the Pi alone - the firmware is 0.46.3's,
unchanged, and the screen goes on saying 0.46.3: **every frame of the Pi's reaches the FM-1**. The FM-1 holds one SysEx
frame for its main loop, and a frame that comes while the one before still waits there is dropped (below, "One frame at
a time"). The bridge's regista, its pilot and its garden sent theirs back to back, and on the real FM-1 the later ones
were sometimes lost: the pilot's energy for the BREAK and the OUTRO, the red pad of the garden's row, now and then a
voice's vigour. From 0.46.4 the regista sends one frame at a time, the next when the FM-1 has answered, and a move
nobody answers again. The test simulator holds one frame as the FM-1 does, and the banco reads the FM-1's count of the
frames it did not take ([SAGGA-ESPLORATORE.md](SAGGA-ESPLORATORE.md)). The regista's protocol is still 6.

**0.46.3** ([RELEASE-NOTES-0.46.3.md](storia/RELEASE-NOTES-0.46.3.md), Italian), the FM-1 and the Pi: **the phrase that
ends at the stop is in the journey**. STOP AT THE END OF THE BAR (FX + black 10, the grid, the remote's CC 87, the Pi's
MOSSA STOP - the pilot's OUTRO) stops the transport on the bar line, before the line's own work: when that line is a
phrase's boundary the phrase that was just heard whole used to be left out of the trail, so SAVE + white 16 after a
piloted piece saved the song without its OUTRO, and the journey's memory did not count that phrase. Now it is written
in the trail there, as it was heard (before the stop applies what was queued; a BREAK that ends on that line is over
first, as at a boundary). Nothing else of the boundary happens: the queue waits for the next PLAY. A stop inside a
phrase - STOP AT THE END OF THE BAR asked before the phrase's last bar, PLAY, another master's stop - is as it was:
that phrase is not in the trail. While it stands stopped on the line the trail's head is the phrase that stands, and
the rest is as before: BACK run there (NOW) brings back the phrase before it and forgets it, there is one phrase
less to go back to (the panel's THE HISTORY IS EMPTY, the grid's row 8), a CONTINUE - whose first tick is that line
again - does not write it twice. A PLAY begins a phrase that is not in the trail; a BACK at its end brings back
the phrase the stop had ended (until 0.46.2: the one before it). Four rows of the sheet of the hand tests look at it,
done by the machine: the pilot's OUTRO in the song, the hand's stop on a phrase's line and inside a phrase, BACK
after it. The regista's protocol is still 6.

**0.46.2** ([RELEASE-NOTES-0.46.2.md](storia/RELEASE-NOTES-0.46.2.md), Italian) is the Pi alone - the firmware is 0.46.1's,
unchanged: **the hand tests done by the machine**. 105 of the 142 rows of the sheet of the hand tests are written
sessions in the two plans of the Pi's ESPLORATORE DEL BANCO ([SAGGA-ESPLORATORE.md](SAGGA-ESPLORATORE.md), "Le righe del
foglio"): the row's gestures as the test's events, what must be seen as data in the plan, looked at on the Pi as each
session ends - a posto, NON a posto, non fatta. The banco runs the bridge's regista with the pilot, the garden and the
Pi's patterns inside the round, in a folder of its own. And a correction to the garden's mind: a pattern of its own
that the player sends back (BACK, or a launch of the pattern before it) is the player's doing even when the mind
had just thought of returning that very pattern - it used to take it for its own return, about one time in seven,
and what was refused became a seed.

**0.46.1** ([storia/RELEASE-NOTES-0.46.1.md](storia/RELEASE-NOTES-0.46.1.md), Italian) is the FM-1 and the Pi: corrections to the
pilot and the garden. In the firmware: **the way back is the player's** - a BACK in the queue is not followed, at
that boundary, by the Pi's own moves for a track (the garden's next pattern, its rest): the phrase comes back as it was
heard, and the Pi asks again; a SEZIONE's IN brings the track in with the pattern it has at the boundary. **The energy
is lent**: the first time the regista sets the energy the FM-1 keeps the one the player had (and what the hands set
meanwhile), and gives it back when asked - the pilot asks when it is turned off, and four bars after the end of an OUTRO
(until now the energy stayed at 0). **Say it again**: a bridge that starts again under an FM-1 that already talked to
one asks for the STATO and the TRACCE, and gets them at once (until now it was told nothing until a track changed: its
garden stood still). **The stop is said**: a STATO when the transport stops. **A save keeps the journey as the player
has it**: a project saved (a slot, an EXPORT) while the regista has the energy and holds tracks out - a section's, a
rest's - is written with the player's energy and without the mutes of those tracks, as a save never kept a BREAK's
silence; until now it came back, another day, with tracks out that nobody brought back and the energy of a section. This
is the regista's **protocol 6** (MOSSA 68 with a = 127, MOSSA 71). On the Pi: the garden keeps its tracks and its rules
across a restart of the bridge, and on a full track it leaves the old patterns to grow old, so the memory does give
their places up when the voices live a few phrases ([SAGGA-GRID.md](SAGGA-GRID.md), 1.1f and 1.1g).

**0.46.0** ([storia/RELEASE-NOTES-0.46.0.md](storia/RELEASE-NOTES-0.46.0.md), Italian) is the FM-1 and the Pi: **the journey's
memory**. A project holds eight patterns a track, and until 0.45 the garden wrote only where nothing of the evening
was: at its seventh birth on a track it stopped inventing and brought back what the track had - twenty minutes into
an evening, five with phrases of four bars. Now a full track goes on being written. The new pattern takes the place
of **one the garden made** - never one you wrote, changed or kept, never one that plays or waits in the queue, never
one a scene of the project plays, never one that any of the last *N* phrases heard - and of those **the one heard
longest ago**; and **the trail forgets** the phrases up to the last one that heard it. So what BACK brings back
and what SAVE THE SET saves is always what was heard, never an old phrase with a newer pattern in it (0.44's RICICLA,
which this replaces, took the first of the round and left the trail as it was). *N* is the **Memoria** slider on the
hub's page - the last 0 to 64 phrases, 32 as it comes; at its top nothing that played is ever written over, as until
0.45. The screen says `GARDEN: T3 P4 WRITTEN, HISTORY KEEPS 37`; what gave its place is a seed in the garden's humus.
For this the FM-1 speaks the regista's **protocol 5**: SysEx 33 with P 64-125 says how many phrases stay whole, and
STATO says how many the trail holds. Nothing else of the firmware changed; the projects are as they were
([SAGGA-GRID.md](SAGGA-GRID.md), 1.1g).

## What was new in 0.45

**0.45.1** ([storia/RELEASE-NOTES-0.45.1.md](storia/RELEASE-NOTES-0.45.1.md), Italian) is the Pi alone - the firmware is 0.45.0's, unchanged: the
garden's mind books a voice's end a phrase ahead and lets the booked ends go first at a boundary, so a voice that
withers does go (in 0.45.0, with many tracks in the garden, it often withered and stayed: [SAGGA-GRID.md](SAGGA-GRID.md), 1.1g).

**0.45.0** ([storia/RELEASE-NOTES-0.45.0.md](storia/RELEASE-NOTES-0.45.0.md), Italian) is the FM-1 and the Pi: **the garden's
manners and the life of a voice**. It began as an answer from HUMUS's author to 0.44, with measures of what 0.44's
garden did over simulated evenings; its first step came as a patch, the other two were written here.

*The manners* (the Pi alone; they work with an FM-1 of 0.44 too). The wind no longer moves, drops or softens a hit
that carries the pattern - played full, on a beat or an "and" - nor a kick on the beat, as THEORY's MUTATE has kept
them since 0.39: it works on the light hits, and the hits it adds are ghosts. Every track keeps **a line of its own**:
a seed of another track is grafted only if it is of the same family and does the same job (about as busy, notes about
as long). **A birth is heard**: a child the ear would take for a pattern the track already holds is not written -
that pattern comes back instead, and the track's eight are not spent on copies. A child sent back with BACK in
its first phrases is no seed and does not come again. At most two of the garden's tracks change at a boundary, the
kick and the basses never together. A voice lives by its role (the kick and the bass long, hats and percussion
short). OUTRO is over in four phrases, by role: leads, percussion, hats, snare, basses, kick, the chords last.

*The life of a voice* (with the FM-1 of 0.45: the regista's **protocol 4**). Until now a voice of the garden's never
left silence behind it: its child took its place at the same boundary, whole. Now a voice comes in **small** - its
backbone, soft, dark - and **grows** for a phrase or two, blooms, **withers** in its last phrase, goes out and
**rests** for some phrases; then the next one comes in. How, by what the track is in the band: the kick and the
basses (the ground) and the snare (the bones) never rest and are always whole; hats and percussion (grass) may rest a
phrase; leads, arpeggios, voices and stabs (flowers) are the ones that are born and die; pads (air) come slowly. For
that the FM-1 gained three things. **The vigour of a track**: its own share of the journey's ENERGY (-40 .. +20),
added to it for that track alone wherever the energy acts - THEORY's DENSITY, the velocity, the filter, the gate -
gliding along the phrase; the regista orders it phrase by phrase (SysEx 5B VIGORE), a track nobody orders goes back to
its full voice within a phrase, a track a hand changes is at full voice at once, and the trail keeps it (BACK
puts it back). **RIPOSO**: an OUT after which the track *rests* - the pilot's DROP and sections leave it asleep; an
IN (the garden's, yours), your own DROP, a mute taken off wake it. A rest, too, lasts only as long as the regista
keeps it, a phrase at a time: the garden switched off, the bridge started again, the Pi unplugged - at the next
boundary the track is back as it was, at full voice. Nothing the Pi does is left hanging on the FM-1. **PROPONI**: the journey's own proposal for a
track's role, asked for by the Pi - so on an **empty project** the garden, given the tracks, lets a piece be born
from silence with SAGGA's own parts, two voices a boundary, from the bottom of the genre's ladder (STATO now says the
ladder). The last voice of a group (drums, basses, melodic) never rests; while a section of the pilot's keeps a group
out, the garden's voices of that group wait. Six sliders on the hub's page play **the climate** (how long a voice
lives, the wind, crossings, grafts, how long the voices rest, how small they are born) and are kept on the card.
Projects are as they were: nothing of this is in the project's image ([SAGGA-GRID.md](SAGGA-GRID.md), 1.1g).

## What was new in 0.44

**0.44.0** ([storia/RELEASE-NOTES-0.44.0.md](storia/RELEASE-NOTES-0.44.0.md), Italian) is the FM-1 and the Pi, and one idea put
right: **the humus of the set**. 0.43's garden grew HUMUS's own material and wrote it over the pattern that played -
outside UNDO, outside the journey's trail. Now what the garden grows is **yours**: every pattern that sounded and
then ended (another took its place, its track went out, a hand wrote over it) is a seed, and on the tracks you give
it a new pattern is born from those seeds the journey's own way - a **proposal** in a free pattern of the track,
brought in by a **SWAP in the queue** at the phrase's boundary: the queue shows it, the trail remembers it, BACK
takes it back, SAVE THE SET keeps it. Nothing is written over what you wrote or over what played: a track with no
free pattern left gets nothing new - the patterns it has **come back** - so the evening stays whole in the project.
**The pilot** leads with the journey's moves too (which groups play, FILL, RISER, DROP, the energy), no REMOTE to
set, and a track your hands took out stays out through its sections. For both the FM-1 gained the regista's
**protocol 3** (SysEx 56-5A below): it says what every track plays, lets a pattern be read while it plays, takes a
pattern as a proposal where it chooses, and queues moves. Two old mistakes found on the way are gone: a pattern of
the Pi's written over one that waited to be heard (0.41) left that load's settings to fall on the track later, and
a pattern sent anew after a sending that stopped at its first piece (0.36) came out half of each. Projects of 0.41-0.43
open as they are; a 0.44 project opens in 0.41 ([SAGGA-GRID.md](SAGGA-GRID.md), 1.1f and 1.1g).

## What was new in 0.43

**0.43.0** ([storia/RELEASE-NOTES-0.43.0.md](storia/RELEASE-NOTES-0.43.0.md), Italian): **the wider phrase** - the
regista's FRASE (SysEx 51) waits on every track, carries chords (up to six notes a step) and notes up to 64 steps
long, and can ask not to be put on UNDO; STATO says the protocol; the grid's AUTO view has **two rows of rules**
when the Pi lights 32. Its garden (HUMUS's own engine on SAGGA's tracks) is the one 0.44 replaced.

## What is new in 0.41

**0.42.0** ([storia/RELEASE-NOTES-0.42.0.md](storia/RELEASE-NOTES-0.42.0.md), Italian) is the Pi alone - the FM-1 stays at 0.41.1 -
and one thing: **the pilot**, a regista in the grid's bridge that leads the form of a piece by itself for the minutes
chosen (HUMUS's ARCO: two phrases GROOVE, two DROP, rounds of BREAK, BUILD and DROP, then GROOVE and
OUTRO, where the transport stops), with this firmware's own remote - the groups' solos, FILL, RISER, DROP, the energy,
STOP at the end of the bar (REMOTE 13 + 14). Off until the hub's page turns it on; the grid's AUTO view, row 1,
steers it ([SAGGA-GRID.md](SAGGA-GRID.md), 1.1f; the regista's SysEx below).

0.41.1 ([storia/RELEASE-NOTES-0.41.1.md](storia/RELEASE-NOTES-0.41.1.md), Italian) changes nothing that is played: a SysEx frame from the Pi
(one of its patterns, the library, the editor, the PC test) could be lost inside the FM-1 when it came between two looks
of the main loop at the USB, and now cannot (on the real FM-1 3 to 8 in 10000 of the test's own frames had to be sent
again; that this was their path is likely, not proven: 0.41.1 is not tried on the real FM-1).

0.41 ([RELEASE-NOTES-0.41.0.md](storia/RELEASE-NOTES-0.41.0.md), Italian) is one rule, asked by the player: **what is written
where the track does not play is not heard**.

* **A pattern loaded where its track does not play changes nothing of the track.** A track can write a pattern it does
  not play (SEL + PRESETS, 0.36). Until 0.40 a part LOADED there - BEAT, KIT, BAND, one of the Pi's, the dice - changed
  the track at once: the swing and the GROOVE of the new part, IN KEY and FOLLOW, the instrument's name, the source COOK
  and GENRE LIVE go back to, and the place its loop starts from. The pattern that played changed its feel under the
  player's hands. Now the load writes **the steps, and the pattern waits**: the track is as it is until that pattern
  **comes to play** (HOME + its black key, PRESETS, a scene, a snapshot, the song, a chain), and takes what the load
  asked then, once. BEAT says where it went: `DUB HAT #1 > P5`; a KIT, a BAND how many of their parts wait (`... 10
  TRACKS, 2 WAIT`). Saved with the project.
* **The tools and the dice there write steps only.** COOK, RANDOM and the dice on a pattern that does not play leave
  the track's swing and GROOVE, its CC bases (nothing is sent), its LFOs and the harmony as they are. `DICE LFO` has
  nothing to do there and says so; `DICE ALL`, which makes a piece of eight tracks - their modes, the key, the harmony -
  is not done while one of them writes elsewhere.
* **COOK and GENRE LIVE go on from what the PATTERN is** - the part and the variation IT was loaded as, not the track's
  last load: after another pattern of the track was loaded and played, COOK on the first one still walks to that one's
  next variation.
* **A load taken back brings nothing**: UNDO, CLEAR, steps pasted over it. The dice put BACK over it: it waits again.
  The grid's copy of a pattern that waits (SHIFT + a pattern button) waits too.
* **TEMP and the dice's BACK put everything back.** They brought back the track's settings but not its GROOVE (since
  0.16) nor - TEMP - the genre and the part of the pattern (0.23, 0.40). They do now; a pattern that came to play
  under TEMP waits again when TEMP is let go.
* **The dice and the pattern written.** A dice waits and the track goes to write another pattern: the next roll, or
  ALG, keeps the dice first (0.36-0.40 made the rolls again in the new pattern, which nothing had kept: OCT- did not
  empty it). On a BREAK track that writes another pattern the dice roll the pattern written (they rolled the one that
  played).
* **Projects**: a project of 0.40 opens as it is. Back on 0.40 (or before) a project of 0.41 opens too: a pattern that
  waited there enters as steps, the track as it is - nothing else is lost.

[The pattern you write](#the-pattern-you-write-036) says all of it.

## What is new in 0.40

0.40 ([RELEASE-NOTES-0.40.0.md](storia/RELEASE-NOTES-0.40.0.md), Italian) ends the review that 0.39 began - the rest of the
firmware, the Pi's side, the package for the Zynthian - and takes PROG away.

* **PROG is gone.** From 0.8 to 0.39 SEQ + white 11 (and an entry of the BEAT list) put the key's tonic chord on a track
  in the rhythm of the genre's chord part, with FOLLOW, and turned the HARMONY on. A part of chords loaded with the
  HARMONY on does that, with the chords the genre plays: **ARP 3 K1 to ON, then BEAT with the track's CHORD, STAB, PIANO
  or PAD** (a melodic part loaded while the HARMONY is on follows it). White 11 and the grid's pad 11 are dark and say
  `PROG IS GONE: BEAT A CHORD`; the other tools keep their keys and pads. The BEAT list goes from the genre's parts
  straight to KIT. **A project that used PROG opens as it is**: its steps are steps as any other; where the project named
  PROG - the BEAT part, the tool EVERY repeats, the source COOK and GENRE LIVE go back to - it names the genre's chord
  part (the one PROG took its rhythm from), and EVERY waits for the next tool you use.
* **Every pattern its genre.** THEORY bends a part by the rules of the genre it was loaded from, and 0.39 kept ONE
  genre a track, its last load's: a pattern of another genre loaded where the track does not play (SEL + PRESETS, 0.36),
  or loaded and left for another pattern, changed the rules of the pattern that played - other hits, at the load. Now
  **each pattern keeps the genre it was loaded from**, and THEORY reads the one that plays. UNDO, the dice's BACK, the
  grid's copy of a pattern and PASTE carry it. It is saved with the project (a new chunk of the file: 0.39 skips it).
* **The harmony waits for what is heard.** A pattern loaded where its track does not play brought its genre's
  progressions at the load, under the pattern that was still playing. Now it brings them **when it comes to play** (a
  launch, a scene, the song); a load taken back with UNDO before that brings nothing. Who leads the harmony's genre is
  as in 0.39 (a track of chords; ARP 3, SEL + K4). (In 0.40 what a load does to the TRACK - its swing and GROOVE - was
  still heard at once: 0.41 makes that wait too - [the pattern you write](#the-pattern-you-write-036).)
* **GLO 5's line fits the screen**: `GLO 5/5 THEORY: DRUMS+MELODIC` (0.39 wrote `THEORY ON ... (ALG)`, cut at the 29th
  column for the longer names). `(ALG)` is there when there is room. Six older lines that were cut mid-word (since
  0.14: HOME 2 and 3, SEL held, ARP 4, SAVE 2 and 3 - `ARP 4/6 HARMONY 2  FOLLOW, TH`) say less and fit.
* **The dice, seventeen rolls.** The dice remember sixteen rolls; at the seventeenth the first becomes the place OCT-
  goes back to. 0.23-0.39 kept its steps with what the THEORY engines knew of the pattern of BEFORE the dice: OCT- gave
  the first roll with another pattern's seed, and the engines made that other pattern again at the next change of
  energy. Now the first roll comes back whole, with the parts that answer it.
* **The name of a chord shape there is not** (a file from elsewhere, a progression damaged) was read past the end of
  the table of the shapes: it is a plain chord now, as its notes already were. The tests' core runs with the memory
  checker too, which found it.
* **Projects**: a project of 0.39 opens as it is. Back on 0.39 a project of 0.40 opens too: it forgets the genre of
  each pattern (its tracks have one genre each again), nothing else.

## What is new in 0.39

0.39 ([RELEASE-NOTES-0.39.0.md](storia/RELEASE-NOTES-0.39.0.md), Italian) is a review of what 0.35-0.38 brought, and of
THEORY most of all: its four knobs keep their names and their places, and what they do is made over.

* **A bug: the genre knob changed what played.** THEORY bent every track by the rules of the genre ON THE KNOB (SEQ +
  PRESETS), not of the genre the track's part came from: with DENSITY, LISTEN or the MOVES page's ENERGY off their middle,
  turning the knob past other genres - loading nothing - changed what every track played. Now each track is bent by
  **the genre its part was loaded from**; a part written by hand, by the genre most of the band came from (no part
  loaded at all: the metre and the families, as GENRE FREE). The knob only browses.
* **THEORY, the same in every bar.** 0.35-0.38 told two equal hits apart by a number made from the step: a part lost
  its backbeat in bar 1 and kept it in bar 2, a hat was filled a 16th here and one there, a bass became a wall of
  16ths. Now the places of a bar have an order of their own, and the same hit in the bars of a loop goes or comes
  **together**: a part that says the same thing every bar still does, thinner or busier.
  ([THEORY](#theory-the-parts-bent-while-they-play) has the four knobs as they are now.)
  * **DENSITY**: a ghost goes before a hit, a hit before an accent, then the lighter place first; a hit it adds is a
    share of the pattern's **loudest** hit (it was a share of the hit before it: a "hit" after a ghost was a ghost) and
    takes its notes from **its own bar**. The MOVES' ENERGY and FILL move through the same order; a FILL rises to the
    bar line.
  * **LISTEN**: no dice. A part leaves room on the lighter places first and answers **an eighth after** the one it
    answers, where its genre has it; the same every loop (it was a chance for every step, drawn again each phrase:
    single hits here and there).
  * **MUTATE**: the changes a player makes - only light hits move or go (never a hit played full on a beat or an
    off-beat), a new hit is a ghost, **a chord is never moved in pitch**, a sub and a rumble hold their note, and a
    part carries a change for every four hits it has (it was eight for any part). In a project with no key its notes
    step in the harmony's scale (they stepped by semitones, out of the chord).
  * **TENSION**: a bass **keeps the note each bar begins with** and its strong notes - its root is always heard - and
    its last note of the bar leans into the next one; a tune's weak notes become the step before the note they go to
    (a passing note, an approach), not a step up or down by chance; the chords take the seventh and the ninth by the
    knob's place, all of them alike.
* **THEORY on GLO too: page 5.** The four knobs act on every track, so they are where the set's other moves are: GLO
  held and OCT+ to page 5, or PERF (GLO tapped) - there the knobs work without holding anything. **ALG** on that page:
  the tracks they act on. They are still on SEQ's last page (0.47: SEQ 7 - it was SEQ 8): the same four.
* **MASTER AND SLAVE: who leads the harmony's genre.** Until 0.38 ANY pattern loaded brought its genre's progressions -
  a bass or a kick of another genre changed the chords' progression. Now only a track that **leads**: of its own, a
  track of chords (CHORD, STAB, PAD, PIANO); **ARP 3, SEL + K4** makes any track lead, or not (`T2 LEADS THE HARMONY'S
  GENRE`, `T9 LEAVES THE HARMONY'S GENRE AS IT IS`; with SEL held the fourth cell says `T LEADS` or `T LEAVES`). BAND,
  GENRE LIVE, the MOVES page's genre and a snapshot bring their harmony as before; HARMONY LOCK still keeps it whatever
  happens. While no leading track has a note, the last pattern loaded leads, as it always did.
* A track that plays its part while you write an empty pattern of it (0.36) counted as empty: turning the genre knob
  renamed its instrument. It keeps its name now.
* The loop is a ring for THEORY too: a part whose notes stand apart (a pad, a sub) takes no hit on the loop's last step
  when its first one plays, and a note held over the loop's end keeps the first steps (they counted as free).
* **Projects**: nothing changes in the file; a project of 0.38 opens as it is. Back on 0.38 a project of 0.39 opens
  too (the tracks you made lead, or not, are forgotten there).

## What is new in 0.38

0.38 ([RELEASE-NOTES-0.38.0.md](storia/RELEASE-NOTES-0.38.0.md), Italian) is the FM-1 and the Pi together, and one thing:
**two genres for the live, DUB and HYPERPOP, in the places of EXPERIMENT and ELECTRO**. The roles of the tracks, the
set, every view and every gesture are as they were; the genres are still 22, in the same order.

* **DUB is genre 11**, EXPERIMENT's place - and a genre to choose again: SEQ + PRESETS (11 turns from TECHNO), GLO 3
  K3, the MOVES, **the grid's page 1, pad 12** (dark since 0.33, lit now). The one drop - the kick alone on the third
  beat, the rim with it (DUB's KICK #1) -, steppers and rockers; the bass that holds and walks, the skank of the chords
  on the offbeats, the cascara and the shaker, a melodica's lead, the pad. 70-95 BPM, swing 54, MINOR, DORIAN or
  PHRYGIAN, half-time, afro / latin percussion; the dice's neighbour REGGAETON. Its band: KICK RIM HAT PERC SHAKER OPEN
  HAT BASS SUB CHORD LEAD PAD (the kick, the rim, the hat, the perc, the bass, the chord and the lead twelve variations,
  the others six). **DUB's kick may leave the one**: the only genre where a kick's first step can be empty.
* **HYPERPOP is genre 12**, ELECTRO's place (**the grid's page 2, pad 1**): the kick and the 808 that slides, the snare
  with its rolls of 2, 3, 4 into the next bar, hats that stutter, the bells' arpeggios, the lead's hooks, chords of four
  notes. 140-180 BPM, straight, MAJOR, MINOR or LYDIAN, half-time; the dice's neighbour DRUM+BASS. Its band: KICK SNARE
  CLAP HAT PERC CRASH BASS SUB CHORD LEAD ARP (the kick, the snare, the hat, the sub, the chord, the lead and the arp
  twelve).
* Each has what every genre has: eight progressions (and the Pi's: DUB dark, sad, melancholy, dreamy; HYPERPOP
  euphoric, energetic, dreamy, sad), its GROOVE (DUB: the rim, the bass, the skank and the tops laid back, the hats
  human, the percussion AFRO; HYPERPOP: TRAP hats, the rest tight), its BREAK, THEORY's rules (counted from its library,
  as every genre's since 0.33), its ladder for the journey (the table in [The journey and the MOVES](#the-journey-and-the-mosse)).
* **ELECTRO's best stay**: two of its bass lines are BAILE FUNK's SUB #8 and #9 and PHONK's SUB #7 and #12, two of its
  arpeggios TECHNO's ARP #3 and #4. The first variation of every part is the one it was; in those three parts some of
  the others moved a place or two, and their patterns on the Pi (#13 on) are made again.
* **The Pi**: the patterns and the progressions you kept in EXPERIMENT go to FOOTWORK, the ones in ELECTRO to TECHNO
  (once, at the first start: each under its part, or its family's - a bass of yours into FOOTWORK's SUB). The
  vocabulary of 0.37.2 stays where it is.
* **Projects**: a project made in EXPERIMENT opens in DUB, one in ELECTRO in HYPERPOP - its tracks play the steps they
  have; the library, the progressions, THEORY and the journey are the new genre's. Back to 0.37.1, a project of 0.38
  in DUB opens in EXPERIMENT, one in HYPERPOP in ELECTRO (the same numbers), its steps the same.

## What is new in 0.37

**0.37.2** ([storia/RELEASE-NOTES-0.37.2.md](storia/RELEASE-NOTES-0.37.2.md), Italian) is the Pi alone - the FM-1 stays at 0.37.1 -
and one thing: **the live's vocabulary**, 50 patterns written by hand for the set (the dub bass, the skank, the cascara,
the guira and the tambora, footwork's kick and 808, balani's djembe and balafon, the hyperpop arpeggios and hooks). They
are the Pi's FIRST patterns of their part, so on the FM-1 they come right after its own variations: SEQ + ALG past the
last, BEAT on past it, COOK walking from it. DUB TECHNO's BASS and CHORD #13-#18, REGGAETON's CONGA #13-#18, MERENGUE's
HAT and PERC #13-#16, FOOTWORK's KICK and SUB #13-#16, BALANI's PERC #13-#15 and BALAFON #13-#16, JUNGLE's ARP #7-#12,
DNB's LEAD #7-#9 ([tools/hub/LEGGIMI.md](../tools/hub/LEGGIMI.md), PATTERN SUL PI). The hub puts it into the genre files
you have kept patterns in too, once, before their patterns: yours keep their order, their numbers on the FM-1 move on by
the vocabulary's.

0.37 ([storia/RELEASE-NOTES-0.37.0.md](storia/RELEASE-NOTES-0.37.0.md), Italian; 0.37.1,
[storia/RELEASE-NOTES-0.37.1.md](storia/RELEASE-NOTES-0.37.1.md), keeps the message line's text) is the last points of the player's list before the
firmware stops for the live: **TAPE and BREAK off the panel** (34, 35, 36), **RISER, DROP, the ENERGY and the ROLL made
over** (32, 37), **BEAT and COOK go on into the Pi's patterns** (9).

* **The modes are FREE, IN KEY, DRUM** (HOME 4 K1, PICK, the grid's TRACK pad 14 and PROJ row 4, the tablet's CC 113).
  A TAPE or a BREAK track of a project made before - or of a MIDI file through the Pi - plays as it did and keeps what
  it had (the tape's pages, SEQ 7 BREAK: there for a BREAK track only - 0.47: and only there THEORY is still SEQ 8, of eight); its mode changed, it is one of the three and
  stays so. The Pi's editor offers the three (and the track's own TAPE or BREAK). (0.47: the Pi's slicer, BREAK IN SLICE, and the tablet's Break page are gone.)
* **The ENERGY over 50 is a charge, not more of everything**: the hats and the percussion busier (+40 at 100), the
  snare and the clap a ghost or two (+10), the kick, the bass, the chords and the tunes as written; the velocity up to
  +12 (until 0.36: +20), the filter open, the notes as long as written (until 0.36: +10 %), no seventh on the chords
  (TENSION gives them). Under 50 as before: every part thinner (never the kick), softer, shorter, darker.
* **RISER** (black 3 on the MOVES): in its bars - the last 4 of a phrase of 8 or 16, **the last 2 of a phrase of 4**
  (until 0.36: none) - the energy climbs to 100 and **the snare rolls**: the first track IN that is a SNARE (else a
  CLAP, else a RIM; a drum of 1/16) leaves its pattern for quarters, eighths, 16ths, then 16ths with the last beat in
  32nds, from soft to loud (a riser of 2: eighths, then 16ths and 32nds). `RISER: T5 ROLLS, ENERGY UP` (no snare IN:
  `RISER: ENERGY UP (NO SNARE IN TO ROLL)`). **The lift**: in the last half of its last bar the kick and the bass rest,
  so that the one of the next phrase lands. The next phrase: the snare's pattern, the energy back to its target. A
  step decided ahead of its slot (a negative DELAY, NUDGE, a GROOVE that pushes it) is placed by its slot - the roll,
  the lift, the ROLL's rolls; the roll's hits on the snare's empty steps go out on the grid (as THEORY's do).
* **DROP** (black 4): the same lift in the last half bar, then **the tracks taken out come back** (THIN, an OUT, the
  mutes of the journey - not the proposals: until 0.36 every track with notes came in), **energy 85** at once (until
  0.36: 100), `DROP: 2 TRACKS BACK, ENERGY 85`. Its FILL is the new FILL.
* **A FILL fills the drums**: the snare's, the hats', the percussion's places (until 0.36 every track got hits: the
  bass and the chords too); the kick, the bass, the chords play as written.
* **The MIDI FX ROLL**: K4 HOW OFTEN says which steps roll, in an order: **the steps that lead into a beat first** (the
  bar's last of all), then the ones two steps before a beat, three ... the steps on the beat last; K4 is the share of
  the bar's steps (of the track's size). 5 %: the bar's last step; 25 %: the step before each beat of 4/4; 50 %: the
  eighths' offbeats too; 100 %: every note. The same every bar (until 0.36: a throw a step, the roll anywhere - on the
  beat itself). A new ROLL starts at **2 hits (1/32 on a 1/16 track), RISING, 25 %** (until 0.36: 3, LEVEL, 100 %).
* **BEAT and COOK go on into the Pi's patterns**: past the FM-1's last variation of a part, BEAT again loads the Pi's
  first (`TECHNO KICK #13 (PI)`), then the Pi's next, and after the Pi's last the FM-1's first - one list. **COOK walks
  from the FM-1's last towards the Pi's first** (`COOK KICK #13 (PI) ...`: asked, its steps come with the answer), on
  through the Pi's, and back to the FM-1's first. A track loaded from the Pi walks on to the Pi's next (until 0.36:
  back to the FM-1's first). No answer: `PI: NO ANSWER - COOK GOES ON WITH THE FM-1'S`. (The Pi says how many it has
  at the first BEAT or COOK of the part: by the FM-1's last it is known.)
* Projects are as they were: the image has not changed, 0.36 opens what 0.37 saves.

## What is new in 0.36

0.36 ([RELEASE-NOTES-0.36.0.md](storia/RELEASE-NOTES-0.36.0.md), Italian) is two points of the player's list: **write a
new pattern live, while the track plays on what it plays** (23), and **prepare the next section on the tablet while
the FM-1 plays, then load it so it comes in on time** (6). ([The pattern you write](#the-pattern-you-write-036) and
[the editor's patterns](#export-and-import-sysex) say all of it.)

* **SEL + PRESETS: the pattern a track WRITES.** The track plays on what it plays; the step keys and knobs, REC, the
  step tools, the SEQ tools, BEAT, the dice and the grid's steps go into the pattern written. The screen's first line
  says `P2 W5` (P2 plays, P5 is written) in the warning's colour, SEL is lit, HOME's black keys show it dim. Launched
  as any pattern (HOME + a black key, PRESETS: at the QUANTISE), it plays, and the track writes what it plays again.
  SEL + PRESETS back to the pattern that plays: written where it plays.
* **The grid**: PERF, **SHIFT + a pattern pad** - that track writes that pattern (violet). SHIFT + a pattern button
  copies the pattern shown there and **writes it** (until 0.35 the track went on being written where it played).
* **The editor sends patterns to the FM-1 while it plays.** The Tracce tab's **Dal vivo** box: the pattern shown, of
  the tracks ticked, goes into the project the FM-1 plays (**Manda all'FM-1**) - never into the pattern a track is
  playing: that one is left out, and said -, and with **Manda e lancia** they start together at the FM-1's QUANTISE.
  UNDO on the FM-1 takes a sending back. SysEx 33-35; the bridge's `--patterns`.
* Projects are as they were: the image has not changed, 0.35 opens what 0.36 saves.

## What is new in 0.35

(**0.39** made the four knobs over - what they do now is in [THEORY](#theory-the-parts-bent-while-they-play); below, 0.35 as it came.)

0.35 ([RELEASE-NOTES-0.35.0.md](storia/RELEASE-NOTES-0.35.0.md), Italian) is **THEORY made again**, from the player's words
after 0.34: THEORY was "the library again, but worse" - a SOURCE that made a part from a seed, numbers in the place of
names, a VARIATION that did little and at random. What was wanted: to move a few technical parameters live and so
change the patterns without writing them, a knob that changes all the tracks in a sensible way, parts that answer each
other in rhythm and melody. Now **SEQ 8 (0.47: SEQ 7) is four knobs for every track at once** - DENSITY, LISTEN, MUTATE, TENSION -,
and they bend what PLAYS - your patterns, the library's, the Pi's - by the rules of its genre, without writing a step.
At the middle every part is as written. ([THEORY](#theory-the-parts-bent-while-they-play) says what each does.)

* **DENSITY** (K1, -50 .. +50): down, every part loses its light hits, never its backbone; up, it plays where its
  genre plays it. One order, the same every loop - no dice.
* **LISTEN** (K2, 0 .. 100): a part leaves room to the one it answers and answers it a 16th after - the hat and the
  bass the kick, the percussion the clap, a tune the chords.
* **MUTATE** (K3, 0 .. 100): the parts drift a bar at a time - a hit earlier or later, one more, one less, a note a
  step away -, and come home when it is back at 0 (SEL + K3: at once).
* **TENSION** (K4, -50 .. +50): the notes go to the chord or leave it - a chord takes its seventh and its ninth.
* **SEL + K1**: the tracks the four act on - ALL, DRUMS, BASS, MELODIC, or two of them.
* **The MOVES' ENERGY and FILL move DENSITY's order** (until 0.34 they added and took hits at random, other ones
  every loop): the energy on every track, the FILL in its bar, its second half most.
* **WRITE LIVE** (SEQ + white 7) writes what DENSITY and MUTATE play.
* **The tablet**: SAGGA Live's row of THEORY is DENSITY, LISTEN, MUTATE, TENSION (channel 12 CC 56-59, 0-100); the
  grid's pad 12 of the genres' page 2 puts the four back to the middle.
* **Gone from the panel: the engines** - the SOURCE, NEXT SEED, the track's SEED and VARIATION. A project of 0.23-0.34
  made by them opens as the library's: its patterns as they were saved, nothing made again. Their rules are the ones
  THEORY reads now.
* The project keeps the four (a chunk of its own: 0.34 opens what 0.35 saves and skips it).

## What is new in 0.34

0.34 is the player's two answers to 0.33 ([RELEASE-NOTES-0.34.0.md](storia/RELEASE-NOTES-0.34.0.md), Italian): the tracks of
the set in another order, and a library that thinks in two bars. Projects are as they were: the image has not changed,
0.33 opens what 0.34 saves.

**0.34.2** ([RELEASE-NOTES-0.34.2.md](storia/RELEASE-NOTES-0.34.2.md)) is the Pi alone - the FM-1 stays at 0.34.1 - and one
thing: **the six SAGGA pages of RaspiMIDIHub are WIDE**, for a tablet held sideways. RaspiMIDIHub draws a page as wide
as its cells ask, 900 points at the most: a page of four columns is a strip in the middle of the screen, fourteen to
nineteen rows long. Now SAGGA Live, Remote, Engines, Mod and (until 0.46) Break are twelve cells a row (four to seven rows) and
SAGGA Mutes sixteen (SAGGA Mutes Wide's page): the same cells and numbers, the wiring and the labels the hub keeps -
only their places change ([tools/raspimidihub/README.md](../tools/raspimidihub/README.md) says where each one is). The
tall pages are still there, for a phone held upright: the Pi's page, **LE PAGINE DEL TABLET**, Larghe / Strette (it
starts RaspiMIDIHub again). And SAGGA Live's OCTAVES knob names its values X1, X2, X3 (1 was shown blank, 2 as X1).

**0.34.1** ([RELEASE-NOTES-0.34.1.md](storia/RELEASE-NOTES-0.34.1.md)) is the FM-1 alone, and one thing: **the spare track 12
is written again**, as in 0.33. 0.34.0 never wrote there - the player had said that track 12 was fine as it was, and it
was read the other way. A part with no home goes there last: the sixth drum of 16 genres (techno's ride, the house's
percussion). The rest of 0.34 is as below.

**THE LIBRARY THINKS IN TWO BARS.** Every pattern of the library is a phrase of **32 steps**, written as one. Until
0.33 most were a bar of 16, and a track of 32 steps (the set's) played it twice - the second time as the next
variation's bar with a fill: a mirror with a turn. A chord in a loop of one bar is frantic, a tom every bar a machine
gun. Now:

* **A phrase, by instrument.** A kick on every beat is the same in both bars (the only pattern that is one bar twice);
  a broken kick is the bar and its sibling (UK garage: `X.........X.....|X......x..X.....`). A snare or a clap turns at
  the end of the second bar (a ghost, a pick-up); a hat gets its 16th into the one there. Percussion calls and
  answers. A **tom** closes the phrase (nothing in its first bar - but the toms that are a genre's groove: gqom, baile
  funk, footwork), a **crash** opens it. A bass is the riff and its turnaround; a sub follows the kick's two bars.
  **Chords** leave room: dub techno's first is two stabs in bar one, one in bar two, and the rest is the echo's
  (`...x.......x....|...x............`); a **pad** is one chord for the two bars, or one a bar; a lead says its line
  and holds the last note; a vocal chop says its word and leaves the second bar free.
* **Written, not copied.** The phrases of the pitched parts and of the cymbals and toms are written by hand, genre
  by genre (tools/beat_two.py); the other drums are the genre's one-bar patterns - still its vocabulary - made into
  phrases by rule (tools/beat_parts.py: a pattern and its nearest sibling as the answer, else the bar with its turn).
  The variations are then small changes on the 32 steps, in order of likeness as before: BEAT again and COOK take
  small steps.
* **On a track.** 32 steps (the set's): the phrase as it is written, whatever LONG PATTERNS says. 64 steps: LONG
  PATTERNS PHRASE - the phrase, then **the next variation's** after it, the genre's fill at the very end (drums);
  COPY - the phrase twice. One bar (16 steps or less): the phrase's first bar - and since many phrases of a part begin
  with the same bar, **BEAT again and COOK go on to the next variation that begins with another bar** there (the
  screen says its number: `TECHNO KICK #8` after `#1`).
* **As many as before**: 12 variations of a main part and 6 of the others in the FM-1, the next 12 / 6 on the Pi (its
  pattern files are phrases of 32 steps too; a pattern saved from the FM-1 is as long as its track).
* The grid's BEAT view with SHIFT shows the whole phrase, a bar a row.
* In the firmware the patterns are kept packed (a nibble a step): the library of phrases takes less flash than 0.33's
  of bars.
* **Not changed: THEORY.** The engines' rules stay counted from the library of 0.33 (kept as text:
  tools/theory/corpus-0.33.txt), so a seed makes the part it made and a project's THEORY tracks are what they were.
  Their chords and pads still say the bar twice; the engines are to be made again.

**THE SET IN ANOTHER ORDER: the drums, then the basses, then the rest.** A new project:

| track | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| its class | KICK | SNARE, CLAP, RIM | HAT | PERC, SHAKER, CONGA, TOM, COWBELL | OPEN HAT, RIDE, CRASH | BASS | SUB, RUMBLE, LOG DRUM | LEAD, VOX, BALAFON | CHORD, STAB, PIANO | PAD | ARP | spare |
| its channel | 1 | 4 | 5 | 6 | 7 | 2 | 3 | 8 | 9 | 10 | 11 | 12 |
| 0.33's track | 1 | 4 | 5 | 6 | 7 | 2 | 3 | 8 | 9 | 10 | 11 | 12 |

* **The channels did not move with the tracks.** In 0.33 track N was channel N; in 0.34 each instrument keeps *that*
  channel (the kick 1, the bass 2, the second bass 3, the snare 4, the hat 5, the percussion 6, the top 7): what is
  plugged in plays what it played, only the FM-1's tracks changed places. To have every track on the channel of its
  number instead: the grid's PROJ view, row 4 pad 13, twice (`EVERY TRACK ON ITS OWN CHANNEL`), or HOME 1 K1 a track.
* **Track 12 is the spare.** No class has its home there: a part with no home goes there last, as in 0.33 - the sixth
  drum of 16 genres (0.34.0 never wrote there; 0.34.1 does again). A part goes there first when the track has its very
  role (where it went the time before). Never over a spare track with no role and something written: that is the
  player's own. BEAT on track 12 itself loads its part.
* **The homes are the main parts'.** Five drum tracks, and many genres have six drums or more: in (b) and (c) of 0.33's
  placement the genre's **main parts** (the ones with 12 variations) now choose first, so what finds no track is never
  a main part. UK garage's percussion has track 4 and its shaker waits (0.33: the other way round); gqom's toms have
  track 5. The free homes a part may take: a drum a drum's (5, 4, 2, 3), a tune a tune's (11, 10, 9, 8, 7, 6), then
  the spare 12. The screen names what was left out: `BATIDA BAND #1: 9 TRACKS, NO ROOM: RIM TOM` (its shaker is on 12;
  techno's ride too: `TECHNO BAND #1: 10 TRACKS`). Six genres still leave a drum out: UK funky and balani a tom,
  reggaeton a percussion, the batida its rim and tom, gqom a conga, trance its crash.
* **A home is the track that is that instrument, not a number.** A project made with 0.33 (or laid out by the
  player: a stencil with the roles and channels of one's own machines) keeps its tracks, and KIT and BAND read
  them by their **roles**: a part goes first where its very role is (the bass on track 2 there); a part of the same
  class goes to that class's track wherever it sits - a clap to the snare's track 4, a rumble to the sub's track
  3 - and a part with no place takes a free track of its kind by role too (a drum never the bass's or a synth's
  track). The set's numbers (track 2 the snare ...) count only where a track has no role and nothing written. A
  genre that comes names the empty homes the same way: the sub's track becomes the LOG DRUM in reggaeton wherever
  it is.
* BEAT's part follows a track's role as soon as HOME 4 K2 changes it (0.33: when the track was selected again).
* The Pi's **DA ABLETON** makes its projects in the same order (the kick 1, the snare 2, the hat 3, the percussion 4,
  the top 5, the basses 6 and 7 ...), each part on its channel of before; a project imported earlier is as it was.

## What is new in 0.33

0.33 is what a day of playing 0.32.6 asked for (the list is in [RELEASE-NOTES-0.33.0.md](storia/RELEASE-NOTES-0.33.0.md),
Italian, with what is NOT done yet). Projects are as they were: the image has not changed, 0.32 opens what 0.33 saves.

**THE SET: every instrument has its track.** A new project (power-on with nothing saved, NEW PROJECT, an empty slot
loaded) is no longer blank. Track 1 the KICK, 2 the BASS, 3 the second bass (SUB, RUMBLE, LOG DRUM), 4 the SNARE (CLAP,
RIM), 5 the HAT, 6 the percussion (PERC, SHAKER, CONGA, TOM, COWBELL), 7 the top (OPEN HAT, RIDE, CRASH), 8 the LEAD
(VOX, BALAFON), 9 the chords (CHORD, STAB, PIANO), 10 the PAD, 11 the ARP, 12 spare (**0.34: another order - above**).
Each has its role (HOME 4 K2), the
drums are DRUM tracks, the others IN KEY + FOLLOW; every track is **32 steps** on the channel of its number, its note
C4; LONG PATTERNS (SAVE 2 K4) is PHRASE. A track's place is its *class* (the list above):

* **A change of genre names the empty tracks**: a home track with nothing written takes the role of the genre's first
  part of its class (track 3 is the RUMBLE in techno, the SUB in dubstep). A track that has a pattern keeps its role.
* **BEAT is the selected track's instrument.** Selecting a track that has a role sets the BEAT part to the genre's part
  for it (its own, else the genre's first of the same class, else its family's). SEQ + SELECT still chooses another,
  until another track is selected. (Until 0.32 the part was the knob's alone: BEAT on the hat's track loaded a kick.)
* **KIT and BAND place each part** (a) on the track that has its very role - the player's choice at HOME 4 K2, or where
  it went the time before; (b) on the home of its class; (c) a part with no place of its own (a genre with three
  percussions has one home for them) on a home *of its kind* the genre leaves free - a drum on a drum's (7, 6, 4, 5),
  a tune on a tune's (11, 10, 9, 8, 3, 2) - then on track 12; never over a track with no role and something written,
  never a TAPE or a BREAK; (d) else it is left out, and the screen names it (`BATIDA BAND #1: 9 TRACKS, NO ROOM: RIM
  TOM`). The track takes the part's role. Until 0.32 a band filled the tracks from the first in the genre's order.
* **The BEAT list** (SEQ + SELECT; the grid's BEAT row 2) ends with **KIT, KIT+BASS, IN KEY, BAND**: the band's drums;
  its drums and its basses; all but its drums; all of it. BEAT loads the one chosen, and BEAT again its next
  variation on the same tracks (the set stays chosen until another track is selected). SEQ + black 7 is still KIT,
  held BAND.
* **A drum's note is its track's.** KIT, BAND, BEAT and a proposal of the journey no longer move a DRUM track's note
  to the part's General MIDI drum: it stays C4 (where a sampler has its sample) or what the player set. A melodic part
  on a new track still takes its register. The grid's PROJ row 4 pad 14 (THE DRUM TRACKS ON CHANNEL 10) now also gives
  each drum track still on C4 its General MIDI note, its written steps with it.
* THEORY: a part answers the first part of the family it answers **in the band's order** that a track plays (the
  tracks' order said that until 0.32, when a band lay on them in its order), and never a track with nothing on it.

**A knob never lights a step.** Velocity, chance, ratchet (K2-K4), gate, condition, nudge, ramp (EDIT + K1-K4) and the
grid's rows for them, PLAIN, TIE, the NUDGE row, the long gate: on a step that is off they write the value and leave
it off. Only a note lights a step. A lane's **lock** on a step that is off (ENV K1, the grid's CC view) lights nothing
either: the lane goes **TRIGLESS** by itself, and the lock is sent with no note (`LOCK ON AN OFF STEP: THE LANE IS
TRIGLESS NOW`).

**EUCLID's steps from its page.** On SEQ 1 (EUCLID) **SEL + K1** is the number the hits are spread on - the track's
LENGTH, 1-64 (the 16 of `5/16`): stopped at once, in play at the bar, as HOME's LENGTH. K1 alone is still the hits. (A
new project is 32 steps long: `5/32` until the track is made 16.) There is no cycle shorter than the track yet.

**SAVE, LOAD, CLEAR: the second press within one second** (three until 0.32), and the question leaves the screen then.

**GLO alone is PERF on its scenes**: after the MOVES (SEL + GLO) a tap on GLO opens PERF's page 1, the black keys the
scenes (it came back on the MOVES page until 0.32).

**HOME held is the track and the pattern, in every window**: whites 1-12 the track (as since 0.28), **blacks 1-8 the
selected track's pattern** (as PRESETS queues it; until 0.32 the tracks again). Blacks 9-11: the other bank, mute,
solo. A window that is open stays open. Held, HOME also gives SELECT and PRESETS their plain jobs (track, pattern)
in the SEQ and LFO windows, where they are the part / the genre and the LFO.

**FX has two pages.** OCT+ on FX turns to **FX 2/2, the MIDI FX** of the selected track: K1 the effect shown, K2-K4 its
values (SEL + K1 its place in the chain), as HOME 6; **white 1-11 switch HARM, OCTAVE, ECHO, VEL CURVE, CHANCE,
RANDOM, NOTE FILTER, GATE, GLITCH, ROLL, ACCENT on / off at once** (lit: it plays). OCT- goes back to FX 1 (the macros,
the momentary effects). ECHO ALL is OCT+ *on FX 2* (it was FX + OCT+); MACROS 0 is OCT- on FX 1, as ever. HOME 6 and
SEQ + white 6 work as before.

**PICK says how many.** SEL going down with a group held or its window open: `PICK CHANNEL: 14 KEYS LIT (BLACK 11:
NEXT)` - what the keys choose and how many of them are lit: for 0.6 s, a glance (the map of the keys, with what each is
worth, comes after it as ever), and gone when SEL is let go.

**EXPERIMENT is no genre to choose**: SEQ + PRESETS, the grid's genre pads (its pad is dark) and the MOVES page's genre pass
over it. Its patterns stay: a project made in it opens and plays. (0.38: EXPERIMENT left the library; DUB has its
place, and is a genre to choose.)

**The tablet's channel (12): CC 64-75 the SOLO of track 1-12** (a tap; again: off), **76 / 77 / 78 the solo of the
drums, the bass, the melodic ones, 79 NO SOLO** - SAGGA Mutes has them under its mutes (REMOTE 13 + 14).

**The Pi's side** ([SAGGA-GRID.md](SAGGA-GRID.md), section 1.1): a bridge without two Launchpads never says a grid is
there; looks repeated while the system shows the Launchpads; the start said again; left and right by USB socket;
IL GRID on the hub's page.

## What is new in 0.32.1

0.32 ran on a real FM-1 for the first time (the bench's two plans, 69 sessions): the FM-1 did what the simulator does in
every one. Then everything written since 0.27 was read again, the FM-1, the Pi and the bridge. What changed:

* **The four chord shapes of 0.29 no longer bring the FM-1 down.** 7#9, 7B9, MAJ7#11 and QUARTAL work on a track (ARP 2)
  since 0.29; as the shape of a chord of a **USER progression** (ARP 5 K4) they had no name: the table of the names had
  kept its 32 rows, and the page read the name of the 33rd to the 36th from nowhere - the simulator dies there, the FM-1
  shows its crash screen or letters that are not a name (0.29 to 0.32). They are named now (`I7#9`, `I7b9`, `Imaj7#11`,
  `Iq4`), the compiler counts that table, and the explorer turns every knob of every page all the way up and down: one
  click each way, as it did, never reached the end of a list. Beside it, ARP 3's cell of the chord playing has room for
  the longest name and its place (a name of nine letters at the tenth place or later wrote one byte past the cell).
* **The tablet reaches the 32 scenes and the 16 snapshots.** SAGGA Remote has two new knobs, **SCENES** (1-8, 9-16,
  17-24, 25-32) and **SNAPS** (1-8, 9-16): they say which eight its SCENE 1-8, SNAP 1-8 and STORE 1-8 are (channel 12
  CC 37 / 39; the tablet's own banks, as its track - choosing one moves nothing on the panel or the grid; they need
  REMOTE 13 + 14). **MORPH TO** holds the 32 scenes, and follows the FM-1 past scene 8. 0.30 made the scenes 32 and the snapshots
  16; the page had stayed at eight of each.
* **A pad that changes every track or every scene asks first.** On the grid: PROJ row 4 pad 13 (every track on its own
  channel) and 14 (the drums on channel 10), TRACK row 7 pad 16 (every VEL OFFSET to 0), TRACK 2 row 5 pads 13 and 15 (a
  scene's programs, a channel's program, in every scene). The first tap asks (`EVERY TRACK ON ITS OWN CHANNEL? AGAIN:
  YES`), the same pad again within three seconds does it - as CLEAR and a NEW PROJECT. They had no UNDO, and one tap.
* **LFO + black 11** (RESET) asks for the LFO chosen: another LFO chosen before the second press is asked again (0.32
  reset it without asking).
* **The map of the keys** (a button held half a second): HOME and GLO say what 0.31 gave their whites 13-16 (`W TRK
  13-16 STEP PG`, `W MUTE 13-16 GROUPS`).
* **The Pi's editor** shows the song's place at its 128th entry too (the position message said "no song" there: 127
  is both, since 0.30's 128 entries).
* **The bench's comparison** (docs/SAGGA-ESPLORATORE.md) no longer calls three kinds of timing an error: a probe read a
  clock tick apart twice in a row, a note only the moved replay plays, a page's cell the Pi pressed after the FM-1's
  last word on it.

Install the FM-1 and the Pi together (the page's new knobs send numbers only the FM-1 0.32.1 knows).

## What is new in 0.32

**The keys and pads that did nothing since before have a job** - not the ones the twelve tracks freed (0.31 gave them
one), the ones that never had any. Every key with a button held, and every pad of the grid, now does what fits where
it is:

* **EDIT + black 8-11**, on the cursor step: **8 FORCE** - NORMAL (velocity 100) -> ACCENT (124) -> GHOST (45) ->
  NORMAL; a step that is off comes on as an ACCENT (`STEP 2: ACCENT`; lit on an accent). **9 / 10 the step a place
  earlier / later** in the loop: it changes place with its neighbour (on the loop's first step 9 goes round to the
  last), the cursor goes with it, UNDO takes it back (`STEP 1 TO 16`). **11 PLAIN EXTRAS**: the step's chance back to
  100, its condition ALL, no nudge, one ratchet, no ramp - the notes, the velocity and the gate stay (lit while the
  step has one of them).
* **ENV + black 1-8: the lane** of the page (as OCT- / OCT+; lit: the lane shown, dim: the lanes with a CC). **Black 9
  RAMP UP, 10 RAMP DOWN**: the lane's locks rise from 0 to 127 (fall from 127 to 0) over the pattern's loop; **11 CLEAR
  the lane** in the loop (`LANE 3 CLEARED`; nothing there: `LANE 3: NO LOCK IN THE LOOP`). UNDO takes them back.
* **LFO + black 1-6: the LFO's page** (as OCT- / OCT+). **7 COPY** the LFO selected (with its RATE SEQ, TRIG and ENV),
  **8 PASTE** it onto the selected one (`LFO PASTED 2`; lit: one is copied); **9 ALL LFOS OFF - again: back on, the
  ones that were**; **10 THE NEXT FREE LFO** (the next one that is off: to set up a new one); **11 RESET the LFO**,
  twice within 3 s (as a new project has it; blinking: asked).
* **SAVE + white 11 EXPORT** (the project to the Pi, as PROJ's pad 12), **12 the track's pattern to the Pi** (as SEQ +
  SAVE), **13 the progression** (as ARP + SAVE), **14 / 15 the Pi's setlist: the file before / after** the one loaded -
  the first press names it (`NEXT, AGAIN TO LOAD: 2 TWO`, the key blinking), the second within 3 s loads it (playing:
  at STOP). Dim while SAVE is held.
* **The MASTER knob's fourth job: ENERGY** (SAVE + K1, or the grid's PROJ row 5 pad 4): the knob sets the MOVES page's
  energy 0-100 (`ENERGY 50: THE WHOLE SET`), as GLO 3 K1 does - playing it glides there. A 0.31 opens such a project
  with the knob on the TEMPO.
* **The grid** (SAGGA-GRID.md has every pad):
  * **TRACK** row 7 pad 16: every track's VEL OFFSET back to 0; row 8 pad 16: every step of the pattern back on the
    grid, no nudge (UNDO). Orange while there is one.
  * **CC** row 5 pads 13-15: **COPY the lane** (its locks in the pattern), **PASTE** it onto the lane shown, **the lane
    in every pattern** of the track; row 8 pads 3-6 **the lane's mode** (NORMAL, SLIDE, TRIGLESS, NRPN - as ENV K4), pads
    7-16 **its tools** over the loop: RAMP UP, RAMP DOWN, UP AND DOWN, AT RANDOM, UPSIDE DOWN, A STEP EARLIER, A STEP
    LATER (round the loop), SMOOTHED (each lock with its neighbours), HALFWAY TO THE BASE, the page CLEARED. UNDO takes
    each back.
  * **BEAT** row 4 pad 8: **DICE PROG** (SEQ + black 1 held).
  * **SONG** row 4: 5 / 6 the entry a place earlier / later, 7 its tempo = the tempo now, 8 no tempo of its own, 9 SONG
    TEMPO, 10 / 11 its bars halved / doubled, 12 SAVE THE SET, 15 the free entry after the last, 16 the song from its
    first entry (SHIFT + 16 still clears it).
  * **FX** row 2 pads 13 / 15: LOOP / REPEAT **1/16 dotted** and **1/8 dotted**.
  * **PROJ**: row 1 pads 13-16 the key **a fifth down, a fifth up, its RELATIVE** (A minor <-> C major), **its
    PARALLEL** (A minor <-> A major); row 3 pad 16 **THE KEY BEFORE** (back and forth); row 5 pad 4 the MASTER knob's
    ENERGY, pads 6-13 **SONG TEMPO, MIDI IN PLAYS, LONG PATTERNS, CLICK, COUNT IN, MUTE QUEUE, SCENE METRE, the
    PROFILE**; row 6 pad 11 CLEAR the slot (twice), 13 / 14 the setlist's file before / after, 15 SAVE OVER the file
    loaded from the Pi (twice), 16 a **NEW PROJECT** (twice); row 7 pad 8 the tempo halved, 10 doubled, **11-16 the tempo
    90 100 120 128 140 174**.
  * **TRACK 2** row 5 pads 9-12 the **bank of scenes** of pads 1-8 (1-8 ... 25-32), 13 the scene's programs **in every
    scene**, 14 the scene **without programs**, 15 this channel's program in every scene; rows 6-8: **a tap moves that
    loop's playhead** to the step (`NOTE LOOP FROM STEP 3`).
  * **LIB**: **112 files**, rows 1-7 (64 until 0.31); row 8 pad 3 the **FIRST** file, 5 the file loaded **AS SAVED**
    (twice), 6 / 7 the pattern and the progression to the Pi, **10-15 the files loaded last** (10 the one loaded, 11-15
    the five before it; by name).
  * **MOVES** row 4 pads 12-14 the **phrase** of 4 / 8 / 16 bars; row 6 pads 9-11 **MOVES AT** the phrase / every bar /
    every beat, 12 / 13 the genre - / +, 14 / 15 the key - / + (playing: queued); row 7 pads 14-16 **HARMONY** on / off,
    **LOCK**, its bars a chord.
  * **AUTO** rows 2-8: the MOVES page's (the regista's rules stay on row 1).
  * **FOLLOW** rows 5-8 pads 11-16, on a knob that is no track's: past the FM-1's black keys - items 27-32 of a list or
    a count (a USER PROG chord's shapes), the lengths 17 18 19 21 22 23 (a chord's length).
* **The projects.** Nothing new in the image but the MASTER knob's fourth job (live.master_fn 3); a 0.31 opens it with
  the knob on the TEMPO, the rest as it is.

On the Pi: the bridge gives the FM-1 up to 112 files (64 until 0.31); the editor's MASTER knob has ENERGY, and its
MORPH TO goes to all 32 scenes (1-8 until 0.31: **fixed**). Install the FM-1 and the Pi together. **0.31** (the groups
of tracks, the bank of 9-12's mutes, the page of steps): [storia/NOVITA.md](storia/NOVITA.md).

## The FM-1 panel

The rule: **the button you hold says what you work on; the white keys pick, the black keys act, the knobs set**.
OCT- / OCT+ with a button held turn that button's pages (the page is remembered). **0.12: a tap on HOME, SEQ, EDIT, ENV,
LFO, ARP or FX opens its window** - the button counts as held until the same tap closes it or another window opens;
a button really held wins meanwhile. The rows below read the same way for a window.

| held | white keys 1-16 | black keys 1-11 | K1 K2 K3 K4 |
|---|---|---|---|
| nothing | the steps (**0.11: hold one, press another: the note between them**; **SEL + FX** tapped first (0.12; FX alone in 0.11): a step loop between them, EXIT puts the length back) | 1-8 track of the bank, 9 other bank (**0.28: the banks are 1-8 and 9-12**; **0.31: in 9-12, black 5-8 the mutes of tracks 9-12**), 10 mute, 11 solo | note (an off step: its note and the pen, a preview, not lit), velocity, chance, ratchet of the cursor step |
| SEL | the keys are notes for the cursor step (within 0.45 s: a chord of up to 6 - 0.28; 4 until 0.27) | (notes) | velocity offset, humanise timing, humanise velocity, **pen note** |
| **a group + SEL** (0.12) | **PICK**: the key is the value of the knob in focus (lists, lengths, roots, semitones, percentages: see PICK) | 1-10 items 17-26; **11: the focus to the next knob** | |
| HOME | **track 1-12** (0.28); **whites 13-16 (0.31): the page of steps** 1-16, 17-32, 33-48, 49-64 | **0.33: 1-8 the selected track's PATTERN** (lit: the one playing; blinking: the one that waits), 9-11 as with nothing held (until 0.32: 1-8 too); in PERF: the song (1-8 add a scene of the cursor's bank, 9 loop, 10 take the last away, 11 clear) | see HOME pages (8) |
| EDIT | the cursor to that step (not switched) | **1 STEP LOCK**, 2 COPY, 3 PASTE, 4 CLEAR the step, **5 PLAIN** (no EXPO from this step), **6 TIE** (legato into the next step), **7 SLIDE** (0.13: TIE, and the next note glides: CC 65); **0.32: 8 FORCE** (NORMAL 100, ACCENT 124, GHOST 45; an off step comes on, ACCENT), **9 / 10 the step a place earlier / later** in the loop (it changes place with its neighbour; UNDO), **11 PLAIN EXTRAS** (chance 100, condition ALL, no nudge, one ratchet, no ramp) | gate (1 % .. 100 %, 1.5 .. 64 STEP), condition (16), nudge, ramp; **SEL + K1-K4 (0.12): the step's notes 1-4** (a knob below the first: the note taken away; 0.28: the line shows notes 5 and 6, written by playing - SEL + keys, MIDI REC, the grid, the Pi's editor) |
| ENV | the cursor to that step | **0.32: 1-8 the lane** (the page); **9 RAMP UP, 10 RAMP DOWN** over the loop, **11 CLEAR the lane** in the loop (UNDO) | **one lane a page (OCT- / OCT+: lanes 1-8; 0.28, six until 0.27)**: K1 the lock on the step, K2 the CC number (SEL + K2: the NRPN MSB), K3 the base, K4 the mode NORMAL / SLIDE / TRIGLESS / NRPN |
| LFO | that LFO on / off | **0.32: 1-6 the page**; **7 COPY** the LFO, **8 PASTE** it on the selected one; **9 ALL OFF** (again: back on); **10 the next free LFO**; **11 RESET** it (twice) | page 1 shape (**0.20: + ENV**), rate (**0.13: then 1/4T 1/8T 1/16T 1/32T**), depth, centre; page 2 destination (**0.20: + MOD ONLY**), target (**0.31: after T12 the groups DRUMS, BASS, MELODIC, ALL**), CC, phase; page 3 on, retrigger, invert, **TRIG** (0.13: CLOCK or T1-T12, the sidechain); **page 4 RATE SEQ** (0.13): steps, every, position, its rate; **0.20: page 5 ENV** attack, decay, sustain, release; **page 6 MOD** slot, source (SEL: which), destination (SEL: which), amount |
| SEQ | the 16 tools (WHEN / EVERY: when they happen; **0.12: UNDO held 0.6 s = REDO, COOK held = the random COOK**; **0.17: BEAT held = a PROPOSAL** in a free pattern; the tap acts when the key is let go) | dice SEQ CC LFO GROOVE ALL (**0.12: black 1 held = DICE PROG**), SCOPE, KIT (**held: BAND**), DRIFT, EVOLVE, FREEZE, REVERT | see SEQ pages (7) |
| FX | the 16 effects while held (**0.33, FX 2 - OCT+: MIDI FX 1-11 of the track on / off**) | 1-8 LOOP (tap) / REPEAT (hold) 1/32 .. 4 bars, 9 RESTART, 10 STOP at the bar, 11 EXIT (a DJ loop, or the step loop of the selected track; SEL also held: the selected track only) | INTENSITY, GATE, SWING, FILTER (the macros, saved); **SEL + K1-K4 (0.12): the THROWS** (the same four, gliding back to 0 over a bar); FX + OCT-: to 0; **FX + OCT+ (0.33): FX 2, the MIDI FX** (K1 the effect, K2-K4 its values; there OCT+ again: ECHO ALL, OCT-: back - until 0.32 FX + OCT+ was ECHO ALL); **FX + ARP twice: BAKE**; **FX + HOME: PANIC** |
| ARP | **0.12: the keys play the selected track** (its notes, a drum's hits), REC on: written; **on a BREAK track: the chops 1-16** (tapped: stays; held: while held, then back) | on a BREAK track: 1 ROLL, 2 ROLL 1/32 (held), 3 HALF, 4 DOUBLE, 5 BACKWARDS, 6 DICE, 7 RESET, 8 / 9 the chop after / before; **on a DRUM track, playing (0.13): 1-4 NOTE REPEAT 1/16, 1/32, 1/32T, 1/8 of the white held**; else the keys play | see ARP pages (6) |
| SAVE | slot 1-8; **white 9 / 10 (0.30): the snapshots 1-8 / 9-16**; **0.32: white 11 EXPORT, 12 the track's pattern and 13 the progression to the Pi, 14 / 15 the Pi's setlist - the file before / after (the first press names it, the second loads it)**; **white 16: the set played becomes scenes and the song** (SAVE THE SET; SAVE THE SET until 0.29) | **1-8 SNAPSHOT of the bank** (SEL also held: store), **9 CC CAPTURE, 10 SEND, 11 PATCHES** | see SAVE pages (5); PRESETS: the slot |
| GLO (PERF) | **0.12: mute 1-12 in any mode** (0.28: twelve tracks) (PERF: SEL + OCT+ first: solo, SEL + OCT-: mute); **13-16 (0.31): the groups** DRUMS, BASS, MELODIC (quiet / back; solo: their solo), ALL (ALL ON; solo: no solo) | pages 1-2: scenes 1-8 of the cursor's bank (SEL: store), 9 all on, 10 only the selected, 11 invert; **page 3 (0.17): the MOVES** (below) | see GLO pages (4); PRESETS: the scene cursor 1-32 (0.30; the black keys are its bank: 1-8, 9-16, 17-24, 25-32); **GLO + OCT- / OCT+ (PERF: OCT- / OCT+ alone): the pages; GLO + SEL + OCT- / OCT+: the track's octave** |
| **MOVES** (SEL + GLO: PERF on page 3; 0.17) | PERF's mutes (SEL: solo), and the groups on 13-16 (0.31) | the moves at the phrase's end: FILL, BREAK, RISER, DROP, HALF, DOUBLE (0.24, with SEL: SHORTER, LONGER - every track's length), THIN, SWELL, 9 BACK, 10 the last cancelled, 11 NOW | K1 the energy, K2 the phrase, K3 the genre, K4 the key; **ALG MOVES AT**; SEL + ALG the tempo; **PRESETS the progression** (queued) |

A group **held half a second** with nothing else shows the map of its keys on the screen's message lines, and what
SEL + a key does for the knob in focus (in a window the map stays four seconds, then the key and genre lines come back).
0.32: EDIT, ENV and LFO name their new black keys on the second line (`B8 FORCE 9/10 MOVE 11 EXTRAS`) - with SEL held
too, that line says what PICK does, as before; SAVE (on its pages 2-5: page 1 shows the slots) says `11-15 PI`.

### HOME pages (OCT- / OCT+ with HOME held)

| page | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| 1 TRACK | MIDI channel (1-14; 1-16 with two USB ports) | length 1-64 (playing: at the bar - 0.25: the metre's -, from the bar line; **0.24**: longer, the pattern goes round again in the new steps - its copies; shorter, it waits whole after the loop) | step: 1/1 .. 1/32T, **0.25: then the polyrhythms** 1/4 5:4, 1/8 5:4, 1/16 5:4, 1/4 7:4, 1/8 7:4, 1/16 7:4 (five, seven steps in the time of four) | transpose: IN KEY -24 .. +24 **steps of the scale**, FREE -48 .. +48 semitones |
| 2 PLAY | direction FWD REV PING RND | swing 50 % (straight) .. 75 % | **OCTAVE** -3 .. +3 | **FOLLOW** the harmony |
| 3 KEY | **SLOT** 1-16 (the key that plays) | root | scale | shift -24 .. +24 |
| 4 MODE | mode: FREE / IN KEY / DRUM (**0.37**; 0.11-0.36: TAPE and BREAK too - a track that is one plays as it did, K1 turned it is one of the three) | **ROLE**: none, KICK SNARE HAT PERC BASS CHORD ARP, CLAP OPEN HAT RIDE SHAKER CONGA TOM RIM CRASH COWBELL RUMBLE SUB LOG DRUM STAB PAD PIANO LEAD VOX BALAFON (0.29) | **CHORD**: OFF, or one of 36 shapes (0.29; 32 until 0.28) (ARP page 2 has it too, with the KEY mode) | **KEY**: follows the slot that plays, or pinned to slot 1-16 |
| 5 LOOPS | the notes' loop | the velocities' loop | the gates' loop | the program of the track's channel in the PERF cursor's scene |
| 6 MIDI FX | effect shown: OFF HARM OCTAVE ECHO VEL (**0.16: READY, SEQ + white 6 starts it, with the values it had on the track; 0.19: the four in a chain, VEL > OCTAVE > HARM > ECHO: SEQ + white 6 adds the one shown, or takes it out if it plays; OFF: all stop**; **0.20: + CHANCE RANDOM NOTE FILTER GATE GLITCH; SEL + K1: the one shown earlier / later in the ORDER**; **0.29: + ROLL ACCENT**) | amount (of the one shown) | time (ECHO) / which steps (OCTAVE) / the new ones' K3 | how much each keeps (ECHO) / its velocity (HARM) / the new ones' K4 |
| 7 TIMING | DELAY -30 .. +30 ms | CHAIN **OFF / P1+2 / LIST** (0.13) | **GROOVE** OFF HOUSE GARAGE DILLA AFRO SAMBA LAID BACK PUSH HUMAN TRAP (0.15) MALI DEMBOW BROKEN (0.29; a TAPE track: TAPE BARS 1-16) | **GROOVE AMT** 0-100 % (a TAPE track: TAPE QUANT 0-100 %) |
| **8 CHAIN LIST** (0.13) | LENGTH 1-8 entries | ENTRY (the one the knobs set) | its PATTERN 1-8 | how many TIMES 1-8 |

(VIAGGIO's knobs, HOME 8 until 0.11, are **GLO 3**: 0.17 the MOVES.)

**0.32.6, a step that starts early at a boundary.** A step that starts before its slot (a negative DELAY, NUDGE or
humanise, the GROOVE or an LFO that pushes it) is decided a step ahead and goes out before its slot begins. Until
0.32.5 that decision did not see what the boundary its slot begins on brings: at a scene's bar line the step went out
before the scene's Program Change and from the pattern before, and a track the scene switched on lost its first step
(a mute that waited for the bar, a pattern, RESTART: the same). Now it looks: the song's next entry, the scene queued,
the mutes, the patterns and RESTART that wait for that moment. The step goes out from the scene's pattern, the scene's
program just before it on its channel, and a track the scene switches on plays it; a track the scene mutes does not.
What cannot be decided ahead - another key with the scene for a track in the key, another metre, a SNAPSHOT, the key's
TRANSPOSE, STOP at the bar, a length that waits for the bar - makes that one step play in its slot, on the grid, without
its lead. The step is looked at again when its early time comes: changed since it was decided (a scene queued late, a
scene with QUANTISE NOW, a mute, the step written), it is decided again there, as things are, and goes out early all the
same. A step that has gone out stays - never two notes for one step; it stops only if its track is silent when its
slot begins. When the slot begins, a step that was decided silent and should play now (a track VIAGGIO switched on, a
pattern EVOLVE changed on the line) is decided there and plays, on the grid. (A polyrhythm's track does not look at the
boundary ahead: it gets the two later looks only.)

MIDI FX amounts: HARM -7 .. +7 steps of the key (a FREE track: -12 .. +12 semitones); OCTAVE -2 .. +2 octaves, on
ALT (every other step), RANDOM, 3RD, 4TH; ECHO 0-4 repeats, every 1/32, 1/16, 1/8T, 1/16 dotted, 1/8, 1/4T, 1/8 dotted
(the default), 1/4, each keeping 10-100 % of the velocity of the one before; VEL -8 .. +8 (soft .. hard). The
effect's notes are ornaments: STOP, PANIC, a mute or a KILL cancel the ones waiting. **0.19, the chain**: VEL CURVE
first (the velocity every other effect starts from), then OCTAVE (the note), HARM (its voice on the moved note, at its
velocity %), ECHO (the note and the voice, each repeat keeping its %). 128 ornaments wait at most: past that the
softest are dropped. **0.20**: nine effects (**0.29: eleven**, with ROLL and ACCENT), in the track's ORDER (SEL + K1); "What is new in 0.20" has their knobs.

### SEQ pages

| page | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| 1 EUCLID | pulses (**0.33: SEL + K1 the steps - the track's LENGTH**; this track; **0.16: EUCLID LIVE off: READY, SEQ + white 6 starts it**; **0.23.1, NUMERIC: one of sixteen rhythms**, **0.25: fit to the bar**) | rotation | **FAMILY**: EUCLID, TRESILLO, NUMERIC (turned: the screen says what K1 and K2 do in it) | heat (COOK, the dice) |
| 2 ALGORITHM | OFF TURING CELL ACCENT DENSITY (the slot shown; **SEL + K1: the slot 1-4**; **0.16: READY, SEQ + white 6 starts / stops it**) | A (of the READY one, else the one playing) | B | C |
| 3 EVOLVE | targets RHYTHM .. ALL | amount (**0.27, SEL + K2: RETURN** 0-100 %, how much of the seed comes back before each change: 100 stays near it, 0 is DRIFT) | every 1 2 4 8 16 bars | scope |
| 4 EXPO | HITS 2-64 (SETTLE: RATE a beat) | CURVE -8 .. +8 (SETTLE: DEPTH) | SPAN STEP, BEAT, 2 BEATS, BAR, 2 BARS, 4 BARS | SHAPE OFF, RAMP, BOUNCE, SETTLE (**0.16: the one that starts it**; K1-K3 set it up while OFF) |
| 5 EXPO 2 | VEL FLAT, FALL, RISE, BOUNCE, GRACE (the first hit at 75 %) | GATE 5-100 % | JITTER 0-50 % | NOTES CHORD, ARP, ARP +1 .. +3 OCT |
| 6 TOOLS | random density 0-100 % | **WHEN**: NOW, BAR, 2, 4, 8, 16 BARS | **EVERY**: OFF, 1, 2, 4, 8, 16, 32 BARS | **GENRE**: FREE, ON, LIVE |
| **7 BREAK** (0.12; **0.37: there for a BREAK track only** - one of a project made before: the panel makes none; **0.47: on any other track the page is not counted - SEQ has seven pages there, `SEQ 1/7` .. `SEQ 7/7`**) | **CHOP**: the re-order written over the loop (16, one a white key: STRAIGHT .. BUILD; UNDO takes it back) | **ROLLS** 0-7: how many steps the dice rolls | **SWAP** 0-100 %: how much of the bar the dice re-orders | **SLICES** 8 / 16 / 32 |
| **THEORY** (**0.47: SEQ 7** on every track that is no BREAK - `SEQ 7/7 THEORY: ALL`; SEQ 8 until 0.46, and still on a BREAK track of an old project. **0.35**, every track: [THEORY](#theory-the-parts-bent-while-they-play); **0.39: on GLO 5 too**) | **DENSITY** -50 .. +50 (0: as written; **SEL + K1: the tracks the four act on** - ALL, DRUMS, BASS, MELODIC, two of them) | **LISTEN** 0-100: the parts leave room to the one they answer and answer it | **MUTATE** 0-100: the parts drift a bar at a time (**SEL + K3: the drift goes, at once**) | **TENSION** -50 .. +50: the notes to the chord or away from it |

(The harmony, SEQ 4 and SEQ 8 until 0.11, is **ARP 3-6**.)

| algorithm | A | B | C |
|---|---|---|---|
| TURING | mutation 0-100 % (0: a locked loop) | length 2-16 steps, **0.25: then TRACK** (as long as the track, up to 64; it grows and shrinks with it) | moves the RHYTHM, the NOTES (0-7 steps up the key), or BOTH |
| CELL | rule 0-255 (**0.23.1**: turned, the screen says what it makes of the track's rhythm; the ones to start from are below) | cells 4-64 (the row repeats every so many steps) | a new generation every 1, 2, 4 bars, or every loop |
| ACCENT | BEAT, OFFBEAT, POLY3, SYNC 3+3+2, RANDOM | amount 0-63 | offset 0-15 steps |
| DENSITY | 0-200 % (100: as written; under: fewer, the beat last; over: ghost notes added) | the ghosts' velocity 10-100 % | |

Turning EUCLID's knobs while EUCLID LIVE is off sets it up (0.16: READY; until 0.15 it switched it on); SEQ + white 6
switches it on / off (on the scope). On SEQ 2 K1 makes an algorithm READY, K2-K4 set it, SEQ + white 6 starts it with
those values (and stops it). A new algorithm starts from the written rhythm; its knobs never restart it. The families: EUCLID spreads the pulses as evenly
as they go (E(5,16) = x..x..x..x..x...); TRESILLO fills 3-3-2 cells, half a bar at a time; NUMERIC (0.23.1) is sixteen
base rhythms of 16 steps: K1 picks one (1 four on the floor ... 7 the son clave, 8 the rumba, 9 the bossa ... 12 the
tresillo twice ... 16 the busiest; the table is in "What is new in 0.23.1"), K2 turns it. The rhythms are written on
16 steps. **0.25: a rhythm is fit to the steps it has**: the metre's bar (14 steps in 7/8, 20 in 5/4), or the loop
when the loop is shorter than a bar - every hit at its place in proportion; a hit that would fall on the one before
it, or right beside it, is left out, so the rhythm keeps its rests. A track of several bars repeats the bar's rhythm.
(Until 0.24 a loop shorter than 16 played the beginning of the rhythm.)

**CELL** is a row of cells on a ring, one a step: a cell of the next row is on or off by what itself and its two
neighbours are now, and the RULE (0-255) is the table of the eight cases. Its first row is the rhythm written on the
track (nothing written: one hit in the middle); the same rhythm and the same rule always tell the same story - there
is no chance in it. 0.23.1: a row that comes out empty is the written rhythm again. Rules to start from, on 16 cells:
**204** the row stays as it is; **170** it slides a step earlier every row, **240** a step later; **184** and **226**
slide too, and hits in a row open up; **51** swaps hits and rests; **90** and **150** open the rhythm up and come back
to it in at most 8 rows; **60** and **102** longer phrases (up to 16 rows); **54** thin and thick in turn; **18**,
**22** sparse stories; **110**, **30** long ones, 30 with no loop in sight. Most of the other rules freeze, fill
every step or do nothing: the screen says which as you turn. With fewer CELLS than steps the row repeats inside the
loop (8 cells: half a bar, twice).

WHEN and EVERY apply to the tools that change a pattern (CLEAR, REVERSE, SHIFT, RANDOM, COOK, BEAT, PASTE,
DOUBLE, INVERT, HUMANIZE; not UNDO, WRITE LIVE, EUCLID LIVE, COPY). With WHEN on BAR a tool pressed while playing waits
for the bar line (the screen counts the bars); EVERY repeats the last tool used every so many bars from the next one.

### SEQ held: keys

| | |
|---|---|
| white keys 1-16 | CLEAR, REVERSE, SHIFT <, SHIFT >, RANDOM (**0.27: a roll of the dice**: OCT+ keeps it, OCT- puts it back, ALG goes through the rolls), **EUCLID LIVE on / off** (**0.16: on SEQ 2 the slot's algorithm: the READY one starts, else the one playing stops; a MIDI FX READY on the track (HOME 6): it starts**), **WRITE LIVE**, UNDO (a dice waiting: BACK; **held 0.6 s: REDO**), COOK (by the track's role; **held: the random COOK**; on a BREAK: the next chop of the library's genre, held: one of them at random), BEAT, **white 11: nothing** (0.40: `PROG IS GONE: BEAT A CHORD` - PROG until 0.39; the key is dark), COPY, PASTE, DOUBLE, INVERT (on an empty row: all on), HUMANIZE. UNDO, COOK, DICE SEQ and KIT act when the key is let go. On a TAPE track: CLEAR, SHIFT <, SHIFT >, DOUBLE |
| black keys 1-11 | DICE SEQ (**held: DICE PROG**; on a BREAK: the backbone kept), DICE CC, DICE LFO, DICE GROOVE, DICE ALL (**0.41: on a track that writes a pattern it does not play the dice write steps only, DICE LFO and DICE ALL are not done** - [the pattern you write](#the-pattern-you-write-036)), SCOPE (next; held + white keys: the CUSTOM tracks), KIT (**held: BAND**), DRIFT (**0.27: EVOLVE's RETURN at 0**, and back to the one it had), EVOLVE on / off, FREEZE, REVERT |
| SELECT / ALG / PRESETS | BEAT part (the genre's band, then KIT, KIT + BASS, IN KEY, BAND; 0.40: no PROG) / variation 1-12 (1-6), **then the Pi's** (0.23-0.34, SOURCE THEORY: the NEXT SEED) / **the genre** (of everything; the harmony follows only what is loaded - **0.39: on a track that leads it**, ARP 3) |
| SAVE | **the selected track's loop to the Pi** as a variation of its part (**ARP + SAVE**: the progression, the one being written on ARP 5 / 6, else the one playing) |

BEAT on one track loads the part chosen for the track's length (0.24: the track keeps it; a pattern shorter than the track comes with its copies) (KIT: the genre's drums; they become drum tracks; BAND:
the genre's whole band, on the tracks with those roles, else on free tracks; channels are kept); pressed again, the
next variation. A BASS or ARP loaded while HARMONY is on gets FOLLOW; **0.25: a LEAD or a VOX follows as a MELODY** (ARP 4 K1). A loaded track remembers where it came from:
GENRE LIVE reloads it from the new genre at the bar line. The tools apply to the scope (the screen says on how many
tracks). (0.23-0.34, SOURCE THEORY on SEQ 8 K1: the part was not loaded, the engines made it from a seed in the genre's
style. **0.35**: the parts are always loaded - [THEORY](#theory-the-parts-bent-while-they-play) bends them as they play.)

### Other controls

| control | does |
|---|---|
| PLAY | start / stop. SEL + PLAY: continue. HOME + PLAY: master / slave clock |
| REC | tap: arm (the keys and incoming notes are played and recorded, with the length held; stopped: step recording; a TAPE track: overdub). **Held 0.6 s (0.12): TAKE**, what was played in the last loop of the selected track into its pattern. SEL + REC: quantised / free. HOME + REC: tap tempo. ENV + REC / LFO + REC: LEARN the CC number. **0.13: with MOTION on (SAVE 4 K1), REC writes the macros' moves too**; MIDI IN ALWAYS (SAVE 4 K4): the incoming notes play without REC |
| ARP | **tap (0.12): its window** (the keys play the track until the next tap; a BREAK: the chops on the whites, its moves on the blacks); **SEL + ARP tapped: the arpeggio on / off** (the tap alone in 0.11). HOME + ARP, twice: BAKE the key into the patterns. **FX + ARP, twice: BAKE the macros**. **ARP + SAVE: the progression to the Pi** |
| HOME, SEQ, EDIT, ENV, LFO, FX | **tap (0.12): the window** of the button (closed by the same tap, or by another window; a button really held wins). **SEL + FX tapped: the next two steps are a LOOP** (FX alone in 0.11) |
| OCT - / + | page of 16 steps; SEL: octave of the keys; HOME / ENV / LFO / SEQ / ARP / SAVE / **GLO** held, **or their window open**: the pages. A dice waiting: OCT+ keeps it, OCT- puts it back. **FX + OCT-: the macros to 0. FX + OCT+: ECHO ALL on / off** (off: the repeats waiting go too). **GLO + SEL held: the track an octave down / up**. **PERF: GLO's pages; SEL + OCT-: the white keys mute, SEL + OCT+: solo** |
| SELECT encoder | the track (LFO held: the LFO; SEQ held: the BEAT function) |
| ALG encoder | the cursor; **a dice waiting: the rolls**; SEL + ALG: tempo; HOME + ALG: loop start; SEQ + ALG: BEAT variation; **the MOVES: MOVES AT** |
| PRESETS encoder | the track's pattern (queued while playing; **0.17: a PROPOSAL waiting is queued first**); **SEL + PRESETS (0.36): the pattern WRITTEN** - the track plays on ([the pattern you write](#the-pattern-you-write-036)); PERF: the scene cursor (**the MOVES: the progression**); SAVE + PRESETS: the slot; SEQ + PRESETS: the genre |
| GLO | a tap: PERF on / off - **its window** (another window tapped leaves it; SEQ pressed leaves it). Held: its pages' knobs and the PERF keys. HOME + GLO: the song on / off. **SEL + GLO (0.17): PERF on page 3, the MOVES; again: the studio** (0.12-0.16: VIAGGIO's keyboard; held: the journey off) |
| SAVE | tap, then again within **1 s (0.33; 3 s until 0.32)**: saved. HOME + SAVE, twice: load the slot (0.14: an empty slot = a new project). SEL + SAVE: RELOAD |
| **FX + HOME** | **PANIC**: sustain up, All Notes Off, All Sound Off on every channel; again within 2 s: the transport stops too |
| HOME + EDIT | the button lights: OFF, LOW, MID, HIGH, MAX (SAVE 3 K2 too) |
| SAVE 3 SYSTEM | K1 one or two USB ports; **SEL + K1 twice: reconnect** (and the ports change); K2 the button lights |
| MASTER knob | TEMPO 30 .. 300 BPM (the default), MORPH, FILTER or (0.32) **ENERGY**, the MOVES page's 0-100 (SAVE + K1). It takes over only after you move it; FILTER has a dead zone in the middle (0) |

Conditions: ALL, 1:2, 2:2, 1:4, 2:4, 3:4, 4:4 (which loop of the track), FILL, !FILL, 1:3, 2:3, 3:3, 1:8, FIRST (the
first loop after PLAY only), PRE (only after a step of the track that played), !PRE. Chance is per step. A step that
is switched on for the first time plays the track's **pen note** (SEL + K4; saved with the project).

### Knobs

Values that move by more than one a detent (gate and strum 5 %, filter 2, morph 4, heat, density, EVOLVE amount 5)
move on a grid of that step: from an odd value (set by the grid or the remote) the first detent goes to the next
multiple, so 0 and the round values are always reached. Turned fast (detents under 45 ms apart) a knob moves 2x after
3 detents and 4x after 6; the first detent after a pause and every change of direction is one step.

### ARP pages (the notes, the chords, the harmony)

| page | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| 1 ARP | mode (13: BLOCK, UP, DOWN, UP-DN, DN-UP, UP&DN, CONV, DIV, RND, WALK, PLAYED, THUMB, PINKY) | octaves 1-3 | **RATE**: **1/4**, **1/2** (0.18: a note every 4 / 2 steps), ROLL (the chord inside its step), 1-4 notes a step | **RUN**: OFF / RETRIG / HOLD / HOLD+RT |
| 2 CHORD | **shape** (36: 0.29) | **KEY**: DIATONIC / FREE / STRICT | voicing | strum |
| 3 HARMONY | **OFF / ON / LOCK** | progression 1-8 of the genre (**0.29**; 1-6 until 0.28), USER 1-4, DICE/PI, **then the Pi's** (of the MOOD); **0.16: with the HARMONY off it is READY, K1 starts it** | bars a chord: the progression's own, 1, 2, 4, 8 | FOLLOW this track. **0.39, SEL + K4: this track LEADS the harmony's genre, or leaves it** (a track of chords leads of its own; **0.40**: a pattern loaded where the track does not play brings its genre when it comes to play) |
| 4 HARMONY 2 | **FOLLOW**: HOLD, RETRIG, LEGATO, **MELODY** (0.25: a tune - it stays where it is written, its strong notes go to the chord), **SMOOTH** (0.26: chords - the notes two chords share stay, the others go to the nearest) (this track) | **the harmony's genre** (**0.16: FREE**, left of the first: no genre, ARP 3 K2 through all 150) | **MOOD**: ANY, SAD .. SUSPENDED | **RHYTHM**: BARS, GENRE, PUSH 16TH, PUSH 8TH, 3+3+2, TWO A BAR, 3+5, 3+1, 2 BARS |
| 5 USER PROG | the progression USER 1-4, DICE/PI | the chord 1-8 | **its root**: I bII II bIII III IV #IV V bVI VI bVII VII, or `--` (the progression ends before it) | **its shape**: the key's chord with a colour (TRIAD, 7, 9, SUS4, SUS2, 6), then the chord shapes OCT .. 1-3-5-8, 7#9, 7B9, MAJ7#11, QUARTAL (0.29) |
| 6 USER PROG 2 | **MOOD** (GUESSED: the machine's) | the lengths of a RHYTHM written into the chords | **the chord's length**: 1-64 16ths (0: the HARMONY's rhythm) | **PUSH** 0-4 16ths |

### GLO pages (the live; GLO + OCT- / OCT+, or tap GLO for PERF: OCT- / OCT+ alone turn them)

| page | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| 1 LIVE | MORPH | MORPH TO (the scene) | TRANSPOSE (the key) | QUANTISE |
| 2 TRACK LIVE | the track's pattern (queued) | its length | the scale | MUTE QUEUE |
| 3 MOVES (0.17; VIAGGIO until 0.16) | the energy (the target) | the phrase: 4, 8, 16 bars | the genre (queued while playing) | the key's root (queued while playing) |
| **4 THE METRE** (0.25) | **BAR**: 3-32 steps (16ths). Stopped: at once; playing: at the bar line (`BAR 14: 7/8 2+2+3 AT THE BAR`, the cell says `BAR >`) | **BEATS**: the ways that bar divides (14 steps: 2+2+3, 2+3+2, 3+2+2) | **SCENE METRE** (0.26): OFF / BRING IT - a scene stored keeps the metre, and brings it when recalled (the metre's name - 7/8, 5/4, 15/16 - is in the line under the cells: `GLO 4/5 METRE 7/8 = 2+2+3`) | (shows BAR.STEP: where the music is) |
| **5 THEORY** (0.39: the four of SEQ's THEORY page, every track) | **DENSITY** -50 .. +50 | **LISTEN** 0-100 | **MUTATE** 0-100 | **TENSION** -50 .. +50 |

In PERF mode (GLO tapped), **SEL + the knobs are TRACK LIVE** whatever page is shown, as in 0.11; SEL + ALG the tempo;
**OCT- / OCT+ turn the pages** and **SEL + OCT- / OCT+** make the white keys mutes / solos. On page 3 (the MOVES) ALG is
MOVES AT and PRESETS the progression; the black keys are the moves. Page 4 with PICK: the white and black keys are
the bar's steps (white 1 = 3 steps), or the ways it divides. On page 5 (THEORY, 0.39) **ALG is the tracks the four act
on**; with GLO held, SEL + K1 is that too and SEL + K3 sends the drift home (`GLO 5/5 THEORY: DRUMS (ALG)`; 0.40: the
line fits the screen for every name - `GLO 5/5 THEORY: DRUMS+MELODIC`).

### SAVE pages

| page | K1 | K2 | K3 | K4 |
|---|---|---|---|---|
| 1 | MASTER knob function (TEMPO, MORPH, FILTER, **ENERGY**: 0.32) | the remote OFF / CH 14 / 13 + 14 | snapshots bring their tempo | the PROFILE: FULL, SIMPLE, STAGE |
| 2 | **CC LEAD** 0-30 ms | **SONG TEMPO** | **DEVICE** of the track's channel (GENERIC, ELEKTRON) | **LONG PATTERNS** (0.24; LIBRARY LEN until 0.23): on a track of four bars, COPY (the library's phrase of two bars, twice) / PHRASE (the phrase and the next variation's after it, the genre's fill at the end). **0.34**: a track of two bars gets the phrase as written either way |
| 3 SYSTEM (0.12) | **USB PORTS** 1 / 2 (SEL + K1 twice: reconnect) | the button lights | | |
| **4 LIVE IN** (0.13) | **MOTION** OFF / 1 / 2 / 4 BARS (REC + FX K: written) | **KEYBOARD** OFF / TRANSPOSE / TRANS <C3 (the MIDI IN transposes), **0.26: CHORDS / CHORD <C3** (its chords are the harmony) | **KEYB CH** ANY / 1-16 | **MIDI IN** REC ONLY / ALWAYS |
| **5 THE CLICK** (0.26) | **CLICK** OFF / REC / PLAY | **COUNT IN** OFF / 1 BAR / 2 BARS | **CLICK OUT** FM-1 / CH 1-16 | **LEVEL** 1-10 (SEL + K4: the MIDI note) |

SAVE held, whatever the page: PRESETS or whites 1-8 choose the slot, **whites 9 / 10 the snapshots 1-8 / 9-16** (0.30), **0.32: white 11 EXPORT, 12 / 13 the pattern / the progression to the Pi, 14 / 15 the Pi's setlist**; SAVE tapped twice saves; HOME + SAVE twice loads;
**SAVE + REC twice clears the slot** (0.15). Page 1 shows the slot's project name and the one in the FM-1 (0.15).

### PICK: the keys set the knobs

Hold a group button (HOME, GLO, SEQ, ARP, EDIT, ENV, LFO) - **or open its window with a tap** - and SEL: the keys set
the knob **in focus** of the page shown, the one turned last on that page (K1 at first); the screen marks it with `>`
before its label (`>-` when the keys cannot set it: a continuous value such as a velocity or a CC value stays on the
knob). **Black 11** moves the focus to the next knob. The knob is then turned by the difference, so what a knob does
(its messages, its limits, the bar line it waits for) happens the same way; the keys that mean something are lit and
the key of the value now blinks. **On the grid** the FOLLOW view (SHIFT + STEP, twice: CC, then FOLLOW; PICK until
0.17) shows the four knobs of the page open (a group held or its window; PERF's page when PERF is on, HOME's when
nothing is), a knob a row: pads 1-16 of rows 1-4 are the white keys of PICK, the pad of the value now white, a knob the
keys cannot set a faint row; a pad sets the knob (the focus goes to it). Rows 5-8 (0.18): a knob of the track across
the twelve tracks (a tap: that track gets the value; SHIFT + a tap: the FM-1 goes there), a knob that is no track's
(and the channel, a scene's program) its black keys 1-10. While it FOLLOWs, the grid's view goes with the FM-1's page
(SAGGA-GRID.md).

| the knob is | the keys |
|---|---|
| a list (a mode, a scale, a shape, a genre, a chop ...) | whites 1-16 = items 1-16, blacks 1-10 = items 17-26 |
| a count (pulses, hits, a track, a scene, a pattern) | whites 1-16, blacks 17-26 |
| a length in steps (LENGTH, a loop, a chord's 16ths) | whites 4, 8, 12 .. 64; blacks 3 5 6 7 9 10 11 13 14 15 (the polymeters) |
| a root (the KEY, the MOVES page's key, a chord's root) | the key is the note: F3 .. G5, chromatic |
| semitones or scale steps (TRANSPOSE, SHIFT, a CURVE) | F4 = 0, F3 = -12, G5 = +14 |
| a percentage (heat, density, a gate, the energy ...) | whites 1-10 = 10 .. 100 %, blacks 1-10 = 5, 15 .. 95 % |
| a note (EDIT + SEL: NOTE 1-4 of the step, the one in focus) | the key is the note, with the keyboard's octave (SEL + OCT); the gate and the condition stay on EDIT's knobs |
| a CC number (a lane's, an LFO's) | 26 common CCs: 1 MOD 2 BREATH 5 PORTA 7 VOL 10 PAN 11 EXPR 12 13 71 RES 72 REL 73 ATT 74 CUTOFF 75 DEC 76 77 78 (whites); 64 SUSTAIN 65 PORTA ON 91 REV 93 CHO 16-19 GP 128 BEND 129 AFTERTOUCH (blacks) |

### BREAK: a drum break in slices

**0.37: the panel makes no new BREAK track** (nor a TAPE): HOME 4 K1 chooses FREE, IN KEY, DRUM. What follows is for a
BREAK track of a project made before, which plays as it did. Slices on a sampler are played by a DRUM track: its PEN
note the first slice, the slices the notes from there up.

A sampler (an M8, a Digitakt, Simpler ...) has the break on consecutive notes, a slice a note, from the track's **PEN**
note (SEL + K4). A track in mode **BREAK** (HOME 4 K1) plays slices: every step is one (its number in the NOTE cell,
and in the STEP page's SLICE cell), the gate how long it rings, the ratchet a roll, the BEND lane its pitch; the key never
touches it. The chops (SEQ 7 K1, COOK, ARP + white 1-16, ARP + black 8 / 9) write a re-order over the loop, counting
the bar from the loop's first step; a step with STEP LOCK (EDIT + black 1) stays as written through the chops, the
dice and the moves; UNDO takes them back. The sixteen, one a white key: 1 STRAIGHT (the slices in a row), 2 END ROLL
(the last two steps roll), 3 RUSH (two rushes into the snares), 4 REPEAT (the first half twice), 5 DOUBLE (every other
slice, twice over), 6 HALF (every slice held two steps), 7 BACKWARDS, 8 GHOST (rests between the hits), 9 LOW (kicks
only), 10 HIGH (no kicks), 11 SHUFFLE (the pairs swapped), 12 THINK, 13 APACHE (the first two slices back on the three),
14 SNARES (the snare everywhere), 15 TRIPLE (threes against the four), 16 BUILD (every slice four times). **COOK** walks
the chops of the library's genre (SEQ + PRESETS), the ones that belong to it, in its order - JUNGLE: STRAIGHT, THINK,
APACHE, SHUFFLE, SNARES, TRIPLE, END ROLL; TECHNO: STRAIGHT, GHOST, HALF, LOW, END ROLL; FOOTWORK: TRIPLE, RUSH, REPEAT,
DOUBLE, SNARES, BUILD ... (the screen says `END ROLL (JUNGLE 7/7)`); COOK held picks one of them at random. The dice
(SEQ + black 1, RANDOM) keeps the backbone: slice 1 on the one and three, slice 5 on the two and four (a 16-slice bar:
the kick and the snare), re-orders SWAP % of the rest and rolls ROLLS steps; HEAT (SEQ 1 K4) says how far.

**ARP held, or its window open**: **whites 1-16 are the chops, live**: a tap writes the chop and it stays (UNDO takes it
back); a key **held** longer than 0.6 s plays its chop while you hold it and the pattern as it was comes back when you
let go (another white meanwhile: its chop, the same pattern underneath); the chop written blinks on the keys. Blacks
1 ROLL and 2 ROLL 1/32 (the slice played last on this track, else the step that plays, again on every step boundary,
with the swing, while held; each repeat rings for half its time), 3 HALF (every slice two steps), 4 DOUBLE, 5 BACKWARDS,
6 DICE, 7 RESET (STRAIGHT), 8 / 9 the chop after / before. **The slices are played with REC armed** (no ARP): whites
1-16, blacks 17-27 (a 32-slice break), written as you play (TAKE remembers them), and from the remote (channel 13 notes 36-51 or CC 76-91: the tablet's Break
page sent them until 0.46) and the grid's STEP view note row. With 8 or 32 SLICES the slices wrap on the
notes the break has.

### TAKE and THROWS (from Skiff)

**TAKE** (REC held 0.6 s, or CC 107 on channel 13): the FM-1 always remembers the last 96 notes played on the keys, the
Pi's pads or sent in over MIDI since PLAY (the step each began on and where in it). TAKE writes the ones from the last
loop of the selected track into its pattern, on the step REC would have put them (a note in the second half of a step
goes to the next, as an early one): quantised (REC QUANTISED) or with the nudge (REC FREE), the gate as long as the
note was held, the velocity as played; a chord on a step adds its notes (up to four). UNDO takes it back. Not on a TAPE
(it records by itself) and only while playing; a STOP forgets what was played. **THROWS** (FX + SEL + K1-K4): INTENSITY, GATE, SWING, FILTER as throws:
from the moment the knob stops they glide back to 0 over a bar. FX + K alone: the macro stays, as always.

## The live features

* **QUANTISE** (PERF K4): when a queued pattern, scene, mute, snapshot or TRANSPOSE happens. AUTO (a pattern at the end
  of its track's loop, a scene or snapshot at the bar), NOW, BEAT, BAR, 2, 4, 8 BARS. **MUTE QUEUE**: mutes wait too.
* **LOOP / REPEAT** (FX + black 1-8, the grid's FX view): a tap is a LOOP that stays, held a REPEAT that lands in time.
* **MORPH**: a scene keeps the CC lanes' base values; MORPH glides from the scene playing to MORPH TO.
* **The macros** (FX + K1..K4): INTENSITY (velocity +/-), GATE (%), SWING, FILTER (lane 1 of every track), on every
  track at once, saved with the project; FX + OCT- puts them back to 0; FX + ARP twice bakes them into the patterns.
* **TRANSPOSE the key** (PERF K3, FX view row 3, remote CC 11): the key moves (root and shift), the tracks in key with
  it, at the QUANTISE moment.
* **Program Change per scene** (HOME page 5 K4), **RELOAD** (SEL + SAVE), **TEMP** (grid FX view), **song mode**,
  **tap tempo**, **step recording**, **finger drumming** on drum tracks, **MIDI LEARN** of CC numbers: as in 0.5.
* **The dice**: DICE SEQ (patterns of the genre with the progression of the roll), CC (the lanes' bases), LFO, GROOVE,
  ALL (the bank becomes a piece of the genre - 0.28: the eight tracks on the selected one's side, 1-8 or 5-12); 0.27: RANDOM too. Up to 16 rolls are remembered: ALG goes through them.
  OCT+ keeps, OCT- (or UNDO) puts back what was there before the first roll.
* **EVOLVE** every 1-16 bars, by the amount, around the seed; how near, its RETURN says (SEQ 3, SEL + K2: 100 from the
  seed every time, 0 away from it - DRIFT -, between part of the way back); FREEZE, REVERT. Rhythm-heavy genres
  move the rhythm more, melodic ones the notes; on FOLLOW tracks the beats get chord tones of the tonic, the steps
  between move by step. A locked step (EDIT + black 1) never changes.

## The click

SAVE page 5. The click sounds on the **beats of the metre** (GLO 4): in 7/8 as 2+2+3 three clicks a bar, the bar line
higher (2000 Hz against 1000) and louder. All of it is saved with the project; a new project has the click OFF.

| | |
|---|---|
| **CLICK** (K1) | OFF; **REC**: while it plays with REC on; **PLAY**: whenever it plays |
| **COUNT IN** (K2) | OFF, 1 BAR, 2 BARS. With REC on, PLAY first counts so many bars of the metre at the tempo - the screen says `COUNT IN 1.1`, `1.2` ..., the PLAY light blinks, the click sounds whatever K1 says - and then starts. PLAY during the count stops it (`COUNT IN STOPPED`). Nothing is recorded during the count. Only when the FM-1 gives the tempo (a clock from outside starts when it starts) |
| **CLICK OUT** (K3) | **FM-1**: the FM-1's own sound, from its audio output. **CH 1-16**: a MIDI note on that channel (40 ms; the bar line louder), for a synth or a drum machine |
| **LEVEL** (K4) | 1-10. **SEL + K4**: the MIDI note (75, a clave, unless changed) |

The FM-1's own sound is asked for a few milliseconds ahead, so that it lands on the beat; the audio output is otherwise
silent, as since 0.22.

## The keyboard's expression

Until 0.25 a keyboard played through the FM-1 (MIDI IN) lost everything but its notes. Now, whenever its notes are played
through - REC on, or MIDI IN ALWAYS (SAVE 4 K4):

| | |
|---|---|
| through | the **pitch wheel**, the channel's **aftertouch**, a key's own aftertouch (to the note that key plays), the **pedal** and every controller go to the channel of the track the notes play (the selected one; a LOOP's). LEARN, CC CAPTURE and the MOD MATRIX's CC IN still see a controller first |
| nothing left on | the pedal's release goes to the channel its press went to, wherever the track is by then; a wheel off its centre is centred there when the next move goes to another channel; STOP and PANIC let the pedal go, centre the wheel, take the aftertouch off |
| recorded: the wheels | REC on, while it plays, a track of steps: the pitch wheel, the aftertouch and a controller are written in the track's **LANES** as a knob is (the value on the steps as they play): in the lane that already sends that control, else in one that is off or was never written - from the last, never lane 1 - which is taken for it with SLIDE on. `LANE 6 RECORDS THE PITCH WHEEL`, `LANE 3 RECORDS CC 1`; `NO FREE LANE FOR CC 23` when there is none. The switches (CC 64-69), the bank and the channel's mode messages get no lane by themselves |
| recorded: the pedal | not a lane: the notes played while it is down are recorded **as long as they sound** - to the pedal's release -, on a track of steps, on a TAPE and in TAKE. Played back they need no pedal |
| a TAPE track | the wheel and the controllers pass and are not kept: a tape keeps notes |

## The length of a track, and its patterns

A track has ONE length (1-64 steps) and a loop start, for its eight patterns; a pattern is 64 steps of storage. What
plays is steps START .. LENGTH of the pattern.

| | |
|---|---|
| a length changes | **Playing: at the bar** (0.25: the metre's bar - in 7/8, every 14 steps) (`LENGTH 32 AT THE BAR`; the knob, the grid's SHIFT + step and TRACK row, the pages), and from that bar line the track is where the clock says a loop of that length is: two tracks of the same length are always in step, however they got there. Stopped: at once. LONGER / SHORTER: at the phrase's end |
| longer than the pattern | the pattern goes round again in the steps the track has more: its **COPIES**. Step i plays the step of the pattern that would play there, whatever lengths came before (16 -> 19 -> 32: the sixteen twice). `LENGTH 32: THE 16 STEPS REPEAT` |
| the copies | follow the pattern: a step of it changed by anyone (a key, the grid, a page, a tool, an engine, the energy) changes its copies within a moment. **A copy changed** (written, turned off, its note): all the copies are steps of yours from then on, the pattern is as long as the track (`THE COPIES ARE YOUR STEPS NOW`). The grid: a copy that plays is GHOST (a dim blue-green); the Pi's editor: the same colour |
| shorter than the pattern | the track plays its first steps; the pattern stays whole after the loop (the grid shows those steps blue, as ever), with a MARK where it ends. Longer again: the pattern as it was, its silences too, then round again from its own end (16 -> 12 -> 32: the sixteen twice) |
| written after the loop | steps you write after the loop are part of the pattern: made longer, the track plays them, and the pattern ends with the round of itself the last of them is in. The 64th step alone: silence up to it. A second bar written while the first loops, then LENGTH 64: the two bars twice |
| an empty pattern | has no copies: a longer empty track is a longer empty track |
| all eight patterns | fit the track's length, the ones that do not play too. A snapshot, UNDO, a dice put back, RELOAD, the end of TEMP bring a length back: the patterns fit it (the pattern that came back with it is as it was) |
| a tool on the loop | works on the loop as it sounds (REVERSE, SHIFT, INVERT, EUCLID, HUMANIZE, COOK, RANDOM): after it a loop that still is a pattern and its rounds keeps its copies, one that is not is steps. DOUBLE writes the loop again as STEPS (no copies: to be changed by hand); COPY / PASTE carry steps |
| a loop between two steps | (two keys, the grid's row) holds the track for a while: the copies wait as they are, EXIT brings the loop back |
| the loop's START moves | (HOME + ALG, the grid, a pattern that comes and puts it back on step 1, a snapshot): no copy stands for the step it stood for any more - the copies of the track's patterns are kept as steps, as they sound |
| a pattern that comes | **keeps the track's length**: the library, the engines, the Pi's patterns, the dice, the proposals, GENRE LIVE. It is made for the track - 64 steps for a track of 64, 32 for one of 32 .. 63, 16 for a shorter one - and what the track has more is its copies, what it has less waits after the loop. Only a pattern that does not fit a bar (the bembé's twelve steps, a Pi pattern of 12 or 24) makes the track as long as itself; the Pi's regia brings its own bars |
| LONG PATTERNS (SAVE 2 K4) | **0.34**: every library variation is a phrase of two bars. On a track of two bars it comes as written; on one of four: COPY, it repeats (its copies); PHRASE, the phrase and then the next variation's, the genre's fill at the end of the fourth bar. (Until 0.33 a variation of one bar repeated, or - PHRASE - took the next variation's bar with the fill as its last.) An old project's LIBRARY LEN 16 reads as COPY, 32 and 64 as PHRASE |
| LONGER / SHORTER | the MOVES page's SEL + black 6 / SEL + black 5: every track twice / half as long, at the phrase's end. **0.25: the tablet's LONGER / SHORTER** (SAGGA Live, channel 12 CC 61 / 60): the same, at the next bar |
| saved | the copies and the mark are saved (a list of which steps are copies: a copied rest takes no room). Steps kept after a loop take room in the project as any step |

What each generator makes of a track longer than a bar:

| | on 32 or 64 steps |
|---|---|
| the library (BEAT, KIT, BAND, GENRE LIVE) | 0.34: on 32 the variation's phrase of two bars as written; on 64 COPY (twice) or PHRASE (then the next variation's, a fill at the end): LONG PATTERNS |
| the THEORY engines | their own phrase: two bars a a', four bars a a' a b (the turn-around, the fill) |
| DICE SEQ | the library: a variation as a PHRASE, every bar a light take of its own; the engines: a new seed's phrase; GENRE FREE: a bar of chance and its phrase (as RANDOM) |
| RANDOM | (0.27: a roll of the dice, it waits for OCT+ or OCT-) a bar of chance, then its phrase: A A' on two bars, A A' A B on four. A' is the bar with its second half cooked (by the track's role, in the key), B the bar cooked harder but for its first beat; HEAT says how much. An answer the cook left as the question gets a pickup at its end (or loses one) |
| COOK | at random: every bar by the role's rules, its beats kept - the bars drift apart. Towards the next variation: the variation as a phrase as long as the track, a few steps a press (**0.37: past the FM-1's last, the Pi's - each as long as it is, again in what the track has more**) |
| EVOLVE | cooks the whole loop: the bars evolve each their own way |
| EUCLID (live, and the tool) | its pulses are spread over the loop: 5 over 32 steps is not 5 over 16 twice |
| NUMERIC | a rhythm of one bar (0.25: the metre's bar, the rhythm fit to its steps), repeated; a loop shorter than a bar: the rhythm fit to the loop |
| TRESILLO | its 3 3 2 groups run along the whole loop: PULSES counts them over it |
| TURING | its phrase is its register (B: 2-16 steps): it goes round inside the track, whatever the length. **0.25, B on TRACK**: the register is the track's loop, as long as the track is now |
| CELL | its row is B cells (4-64): set B to the track's length for one row a loop; a new generation every 1 / 2 / 4 bars or every loop |
| ACCENT, DENSITY, the ARP, EXPO | by step and by beat: the same on any length (POLY3 runs across the bars) |
| the HARMONY, FOLLOW | by bars (0.25: of the metre): a track of 64 steps in 4/4 hears four bars of chords |
| a BREAK's chops | written over the track's loop |

## The pattern you write (0.36)

A track can be **written in a pattern it does not play**. **SEL + PRESETS** (out of PERF) chooses it: `T1 WRITES P5,
P1 PLAYS`. The track plays on what it plays; what writes a pattern writes that one:

* the step keys, the step knobs (K1-K4, EDIT, SEL + EDIT), EDIT + the black keys (LOCK, COPY, PASTE, CLEAR, PLAIN,
  TIE, SLIDE, FORCE, EARLIER / LATER, the extras), ENV's lanes and their tools, the PICK keys;
* **REC**: the notes played (heard as they are played, as always) and the knobs and CCs recorded on the lanes, and
  TAKE (REC held) - into the pattern written, at the place the track is in its loop;
* the SEQ tools (CLEAR, REVERSE, SHIFT, RANDOM, COOK, INVERT, HUMANIZE, COPY / PASTE), BEAT, KIT and BAND (each
  track the pattern it writes), the dice, SEQ + SAVE (the loop to the Pi);
* the grid's step views (STEP, DRUM, CC, TRACK 2 / 3, BEAT's preview).

On a pattern that does not play a tool works **at once** (WHEN is for what is heard), and EVERY keeps the tool it
repeats. **DOUBLE is refused** there (`DOUBLE: NOT ON A PATTERN THAT DOES NOT PLAY`: the track would grow, and it
plays); PASTE writes the whole of what it copied but does not make the track longer.

**What is written there is not heard (0.41).** Until the pattern written comes to play, **nothing of the track
changes**: not a note that goes out, not a setting. (0.36-0.40: a part loaded there changed the track's swing, GROOVE,
IN KEY and FOLLOW at the load, under the pattern that played; the dice and COOK its swing, its CC bases, its LFOs.)

* **A part loaded there** - BEAT, KIT, KIT + BASS, IN KEY, BAND, one of the Pi's, the dice's parts - writes its steps
  and **waits**. BEAT says where it went: `DUB HAT #1 > P5`; a set how many of its parts wait: `DUB KIT #1: 6 TRACKS, 1
  WAIT`. The pattern keeps what it was loaded as: its genre, its part, its variation.
* **When that pattern comes to play** - HOME + its black key, PRESETS, a scene, a snapshot, the song, a chain - the track
  takes what the load asked, **once**: the part's swing and GROOVE, IN KEY and FOLLOW for a melodic part (a drum's
  track for a drum), the instrument's name (a KIT, a BAND: always; BEAT: on a track with none), the source COOK and
  GENRE LIVE go back to, its loop from step 1, and - one of the Pi's of twelve steps, of twenty-four - its length.
  A melodic part of a set or of the dice turns the HARMONY on, as it does where it plays; **the harmony takes the
  pattern's genre** if its track leads it (ARP 3, SEL + K4). It is the track the same load makes where it plays.
* **A set with some tracks playing and some not**: the tracks that play change at once, as ever, and bring the
  HARMONY (a BAND: its genre's progressions); the others wait. Which track a part goes to is decided by the tracks as
  they are now.
* **The tools and the dice** write the steps and nothing of the track: COOK and RANDOM with the CC target write the
  lanes the track has a base for (they do not give it one), with the LFO target they leave the LFOs; DICE GROOVE writes
  the gates and the accents and leaves the swing and the GROOVE; DICE CC writes the lanes' steps (the CC target) and
  moves no base, sends nothing - with the CC target off it has nothing to write there (`DICE CC: NOT ON A PATTERN THAT
  DOES NOT PLAY`); DICE SEQ rolls no progression unless a melodic part of the roll is heard. `DICE LFO:
  NOT ON A PATTERN THAT DOES NOT PLAY`; `DICE ALL: NOT WHILE A TRACK WRITES A PATTERN IT DOES NOT PLAY` (one of the
  eight tracks of its bank).
* **COOK there** walks the pattern written to the next variation of what IT was loaded as; the track's own place in
  its part does not move.
* **Taken back, it brings nothing**: UNDO, CLEAR, steps PASTEd over it (a paste is steps: it never brings settings).
  The dice put BACK (OCT-) over a part that waited: it waits again. **SHIFT + a pattern button** on the grid copies
  it with its wait. Under **TEMP** a pattern launched takes its settings while TEMP is held and waits again after.
* **Saved** with the project (chunk 9 of the file: 0.40 and the ones before skip it - there the pattern enters as
  steps).

**THEORY bends the pattern that plays by ITS genre** (0.40; 0.39: by the track's last load).

A track has **one** swing and one GROOVE, whatever pattern it plays: a pattern that waited brings them once, when it
first plays. Back on the pattern of before, the feel is the last one brought (or set by hand): a snapshot keeps the
swing with the patterns - [the limits](#limits-you-should-know).

What plays stays on the pattern that plays: GENRE LIVE, THEORY's four knobs, the energy and the MOVES, EVOLVE,
EVERY's repeats, WRITE LIVE (it writes what is heard, into what plays), a scene stored (the patterns that play), a
snapshot. The journey never takes the pattern written for a proposal or a LOOP.

The screen's first line says `P1 W5` (P1 plays, P5 is written) in the warning's colour; **SEL is lit** while the
selected track writes a pattern it does not play; with HOME held the black keys show the pattern that plays lit, the
one queued blinking, the one written dim. The step keys show the pattern written as it is written (no live layer on
it: it is not heard).

**Launch it** as any pattern - HOME + its black key, PRESETS, a scene, the song, the grid - and it plays at the
QUANTISE; from then the track writes what it plays again (the same when a scene or the song brings it). **Back
without launching**: SEL + PRESETS to the pattern that plays (`T1 WRITES WHAT PLAYS: P1`). A project loaded: every
track writes what it plays. A TAPE track has no patterns (`A TAPE TRACK HAS NO PATTERNS`).

On the grid: the PERF view, **SHIFT + a pattern pad** (columns 3-10): that row's track is selected and writes that
pattern; again on the same pad, it writes what it plays. **SHIFT + a pattern button** (16-23): the pattern shown is
copied there (UNDO takes it back), and the track writes it (`P1 COPIED TO P2: WRITTEN, P1 PLAYS`); SHIFT + the button
of the pattern that plays: written where it plays. The pattern written is **violet** on both.

## The metre

The bar is N **steps** (16ths), 3 to 32, and its **beats** are groups of those steps. GLO page 4 (PERF: its fourth
page) sets both: K1 the bar, K2 the way it divides. Sixteen steps in four quarters is 4/4, as it always was, and a
project that never touches the page is as it was.

| | |
|---|---|
| the bar (K1) | 3-32 steps. An even bar is counted in eighths (14: 7/8, 20: 5/4 or 10/8, 12: 3/4 or 6/8, 18: 9/8), an odd one in sixteenths (7: 7/16, 15: 15/16). The message says what it is: `BAR 14: 7/8 2+2+3, 12 TRACKS FOLLOW` |
| the beats (K2) | every way the bar divides in beats of 2 and 3 eighths (an odd bar: of 3, 4, 5 sixteenths), 217 in all: 14 steps are 2+2+3, 2+3+2 or 3+2+2; 16 are 4/4, or 8/8 as 3+3+2, 3+2+3, 2+3+3; 20 are 5/4 or six ways of 10/8; 12 are 3/4 (2+2+2) or 6/8 (3+3). The first way is the usual one. The beats move no track |
| when | stopped: at once. Playing: at the next bar line of the bar that plays (`BAR 14: 7/8 2+2+3 AT THE BAR`, the cells show `BAR >`, `BEATS >`), and every track begins again on that line: the new metre is counted from its first bar |
| the tracks | a track that is a number of bars long **follows**: 16 steps become 14, 32 become 28, 64 become 56 (in a bar of 20: 20, 40, 60 - three bars, the fourth does not fit 64 steps). Its patterns are not rewritten: a shorter track plays their first steps and keeps the rest after the loop, a longer one goes round in the steps it has more (their copies), and the old bar gives every pattern back whole. A track of any other length - 19 steps against the bar, your polymetre - stays as it is. A TAPE's loop is bars of the metre |
| what waits for the bar | a LENGTH, a queued pattern or scene or snapshot or mute (QUANTISE BAR, 2, 4, 8 BARS; BEAT: the metre's next beat), the transpose, WHEN and EVERY, EVOLVE's bars, STOP at the bar, GENRE LIVE, a proposal, the song, the MOVES page's moves at the BAR and at the BEAT and their phrase (4, 8, 16 bars of the metre) |
| what is counted in bars | the harmony (a chord a bar of the metre; the rhythms 3+3+2, PUSH, TWO A BAR keep their places in it), LOOP and REPEAT's 1, 2, 4 bars, EXPO's BAR spans, MOTION's bars, TAPE BARS, the grid's and the editor's bars, the place the Pi's pages show |
| a pattern that comes | **is made in the metre's bars.** The library's variations are written in 4/4: each beat of the bar that plays takes a beat of the written bar - the first the first, the last the last, the ones between the second and the third in turn - with as many of its steps as the beat has (a beat of three eighths: the quarter and its last two 16ths again). The engines make their patterns the same way, and theirs **follow a new metre**: made in 4/4 and the bar becomes 14, they are made again in 7/8 from their seed (one a pass; a pattern of theirs you changed by hand stays as you made it, in its own metre, and the ENERGY leaves it alone until the bar is that metre's again). RANDOM, COOK, the dice and the proposals work in the bar that plays |
| the feel | GROOVE, ACCENT (BEAT, OFFBEAT, SYNC), DENSITY, the cook and EVOLVE read a step by its place in the metre's bar: the beat is the metre's beat |
| NUMERIC, EUCLID | NUMERIC's rhythm is fit to the bar; EUCLID spreads its pulses over the loop, as ever |
| saved | with the project (the bar and a mask of its beats; 4/4 is written as nothing at all). The editor on the Pi has both (Project: METRO), the marks of the beats on every row, and a MIDI file carries the time signature |

## THEORY: the parts bent while they play

**0.35; 0.39: made over.** Until 0.34 THEORY was a SOURCE of patterns: SEQ 8 K1 on THEORY, and BEAT, KIT, BAND made
their parts from the rules of the genre and a seed. Since 0.35 it is four knobs for **every track at once** (or the ones
SEL + K1 chooses), on **SEQ's last page** (SEQ 7 since 0.47; SEQ 8 until 0.46) and (0.39) on **GLO 5**, and they bend what PLAYS - your patterns, the library's, the
Pi's - without writing a step. At their middle (DENSITY 0, LISTEN 0, MUTATE 0, TENSION 0) every part is as written,
and a project that never turns them plays as it always did. The screen and the grid show what plays: a step THEORY adds
in cyan, one it silences dim.

**Whose rules.** Each track is bent by the rules of **the genre the pattern it plays was loaded from** (BEAT, BAND, the
Pi's patterns, GENRE LIVE: **0.40, every pattern remembers its own** - 0.39 kept one genre a track, the last loaded);
a pattern nobody loaded, by the genre of the track's last load; a track with nothing loaded, by the genre most of the
band plays; a project with nothing loaded, or GENRE FREE (SEQ 6 K4): the metre and the families of the parts. The genre on the knob
(SEQ + PRESETS) changes nothing until something is loaded (0.35-0.38 used the knob's genre: browsing changed what
played). The rules are the genres' ([TEORIA.md](TEORIA.md), Italian): written by hand for TECHNO, HOUSE, DNB, DUBSTEP,
REGGAETON and BALANI, counted from the library for the others ([TEORIA-GENERI.md](TEORIA-GENERI.md)).

**The same in every bar (0.39).** The places of a bar have an order - among places of the same weight the 'e's go
first, then the 'a's, the '&'s, the beats, the one last; they come in the other order, the 16th before the bar line
first - and the same hit in the bars of a loop is ONE choice: it goes, or comes, in all of them together. Nothing is
drawn: the same knobs give the same music, every loop.

| knob | what it does |
|---|---|
| **K1 DENSITY** -50 .. +50 | 0: as written. **Down**, each part loses its light hits - a ghost before a soft hit, a soft hit before a hit, a hit before an accent; of the same kind, the lighter place of its genre first - and never its backbone (a techno kick's four, a pad's chord, a step LOCKed). **Up**, each plays where its genre plays it most - a place it already plays in another bar first -, softer than what is written: a ghost, a soft hit, a hit are 45, 70, 90 % of the pattern's loudest hit; its notes are those of the written hit of its bar before it. How much, by the part: a hat and a percussion breathe (at -50 all their light hits go, at +50 they play every place they may), a kick, a sub, a pad hold, a crash is never added, nor a pad. **One order**: what plays at +20 plays at +30 |
| **K2 LISTEN** 0 .. 100 | 0: every part by itself. Up, a part **leaves room** to the one it answers where that one plays - the lighter the place the sooner: a 16th between two beats from 19, an off-beat from 37, a beat from 61, the backbone never - and **answers it an eighth after**, where it wrote nothing and has not played since, if its genre has the part there (a place it plays often from 10, a rare one from 88; a 16th after only where the genre plays it most). The answer is soft. The **hat, the open hat, the ride, the bass, the rumble, the log drum** answer the kick; the **percussion, the shaker, the conga, the tom, the cowbell** the snare or the clap; a **lead, a voice, a balafon** the chords; an **arpeggio** the tune. A tune that answers a tune takes its note. The kick, the snare, the chords lead. A band whose parts already play each other's gaps (techno's off-beat bass and hats) changes little: that is LISTEN finding nothing to mend |
| **K3 MUTATE** 0 .. 100 | 0: the parts as written. Up, they drift, a bar at a time, the way a player varies a part: a light hit goes to the step beside it, or goes; a ghost comes where the genre has the part (soft where it has it often); a single note of a tune steps in the key (never on a beat, never the first of its bar). Never the backbone, never a hit played full on a beat or an off-beat, never a LOCKed step; a chord keeps its notes; a sub and a rumble hold theirs. A part carries one change for every four hits it has (one at least, eight at most) - past that the oldest goes back. Back at 0, what drifted comes home, a change at a time; **SEL + K3**: all at once (`MUTATE: THE PARTS AS WRITTEN AGAIN`) |
| **K4 TENSION** -50 .. +50 | 0: as written. **Down**, the notes go to the chord playing (a FOLLOW track's; else the key's first chord): a tune's strong notes first, then all of them; a chord loses the notes that are not the chord's (a minor seventh becomes its triad); a bass's strong notes go to the root. **Up**, they leave it as a player leaves it. A chord takes its seventh (off the beat from +13, every chord from +25) and its ninth (+38, +45). A **bass** keeps the note each bar begins with and its strong notes - the root is always heard -; from +15 the last note of its bar leans into the next (the step of the key before the note it goes to, as that note will play under the chord of then), from +36 another weak note now and then (3 in 10 at +50); a sub and a rumble hold their note. A **tune**: a weak note of the chord becomes the step before the note it goes to - a passing note, an approach; a note said twice turns to its neighbour - 6 in 10 at +50; from +37 a strong note now and then is the step above (an appoggiatura). The note a bar begins with stays, and one the line stops on, and one before a leap of more than a fifth. Tracks IN KEY or FOLLOW, never a drum; no key: the minor of the root, as FOLLOW's |
| **SEL + K1** (GLO 5: **ALG**) | the tracks THEORY acts on: ALL, DRUMS, BASS, MELODIC, DRUMS+BASS, BASS+MELODIC, DRUMS+MELODIC (`THEORY ACTS ON: DRUMS`) |

* **The MOVES.** The ENERGY (GLO 3 K1, RISER, DROP, the grid's energy row, the remote) adds and takes hits in
  DENSITY's order, whatever SEL + K1 says: under 50 every part thinner (-40 at 0, never a kick's hit taken); **0.37:
  over 50 only the hats and the percussion busier (+40 at 100) and the snare and the clap a little (+10)** - the kick,
  the bass, the chords and the tunes as written (0.35-0.36: +30 on every part). The FILL's bar plays more (+25 at
  least), its second half the most (+50 at least), **0.37: the drums only - the snare's, the hats', the percussion's
  places** (0.35-0.36: every part), **0.39: rising to the bar line** - its last quarter full hits, the one before at least
  soft. Until 0.34 both added and took hits at random, other ones every loop.
* **WRITE LIVE** (SEQ + white 7) writes what DENSITY and MUTATE play into the patterns of the SCOPE's tracks (a hit
  THEORY added comes with the notes and the velocity it played); then DENSITY - one knob for all the tracks - is 0
  again and the written tracks' drift is gone: `LIVE WRITTEN TO 1 TRACK, DENSITY BACK TO 0`. TENSION and LISTEN are not
  written: they play with the music.
* **Left alone**: a track whose rhythm is not its pattern's - EUCLID LIVE, an algorithm that makes the rhythm (TURING
  on the rhythm, CELL, DENSITY) -, a TAPE, a BREAK.
* **The tablet**: SAGGA Live's DENSITY, LISTEN, MUTATE, TENSION (channel 12 CC 56-59, the value itself, 0-100:
  DENSITY and TENSION are 0 at 50); the FM-1 sends its own back. **The grid**: the BEAT view, the genres' page 2, pad
  12 - cyan while THEORY bends something - puts the four back to the middle and the drift away
  (`THEORY: EVERY PART AS WRITTEN`).
* **Saved** with the project (chunk 7: an older firmware skips it; 0.40: the genre of each pattern in chunk 8, which
  0.39 and the ones before skip - there a track has the one genre of its last load; 0.41: the part and the variation
  of each pattern, and whether it waits to be heard, in chunk 9). The drift is not saved: a project opens as written.
  A project of 0.23-0.34 made by the engines opens as the library's - its patterns as they were saved, playing as they
  are written; nothing is made again.
* **Until 0.34**, THEORY was the engines ([RELEASE-NOTES-0.23.md](storia/RELEASE-NOTES-0.23.md)): a part made from a
  seed by the rules of its style, its variations, the energy filling and emptying it. They are on no panel now; their
  rules are the ones THEORY reads.

## The journey and the MOVES

**The journey always runs** (0.17): there is nothing to switch on. **SEL + GLO** opens PERF on its third page, **the
MOVES**; SEL + GLO again goes back to the studio; GLO + OCT reaches the page too, and GLO held on it gives its black
keys from any mode. The white keys are PERF's mutes, as on every PERF page. The black keys light what waits in the
queue (black 10: something to cancel; black 11 blinks while NOW waits for the bar).

**The phrase.** 16 bars (GLO 3 K2: 4, 8, 16), counted from PLAY. At its end (the **boundary**) the queue runs, in
the order it was filled, and the phrase is written into the trail. **MOVES AT** (ALG on the MOVES) chooses when the
queue runs: the phrase boundary (the default), **every bar**, or **every beat** (you decide when things happen; the
phrase still counts for FILL, RISER, DROP and the trail). The screen shows the energy, the bar of the phrase, the genre
and key (with `>` when one is queued) and the queue; the grid's MOVES view (VIAGGIO until 0.29) shows it all at once.

**Roles.** A track's role (HOME 4 K2: KICK SNARE HAT PERC BASS CHORD ARP ..., or none) says what it is in the genre:
the proposals follow it, THIN and SWELL read its place on the genre's ladder (a track with no role takes the next free
one).

**The tracks** have a state: EMPTY, PROPOSED (it has patterns that do not play), IN (it plays), OUT (it has notes and
is muted). It follows the hands: a mute in PERF, a scene, a pattern changed, a row written or cleared.

* **On the panel** a track goes in and out with PERF's mutes (MUTE QUEUE and QUANTISE make them wait for the bar or
  the phrase), and a **proposal** is made in SEQ: **SEQ + BEAT held 0.6 s** writes what BEAT would (SEQ's genre, part
  and variation) into a free pattern of the selected track, the one playing untouched; held again: the next
  variation; **PRESETS** queues the proposal waiting first, and it enters at the QUANTISE with its settings.
* **On the grid's MOVES view and the remote on channel 13** the journey has its tracks as VIAGGIO mode had them: a
  tap on an EMPTY track, a proposal from the library of the genre (`T1 KICK P2 READY`), with the track's role, else
  the next free one on the genre's ladder, and its note; a tap on a PROPOSED track goes through its proposals
  (`T1 KICK P3 (2/3)`); **held** (the grid, 0.45 s): the dice (another variant, maybe the genre's neighbour; for PERC in
  the afro / latin genres a tresillo, son clave 3-2 and 2-3, rumba, cascara, bossa, cinquillo, bembé 12/8). Up to seven
  proposals a track, each with the settings it asks for; when the patterns are full the oldest proposal goes. A tap on
  a track that is IN changes nothing in the sound. Queued (the grid's row 3, CC 32): IN at the boundary (an OUT track,
  or a proposal); on an IN track: OUT at the boundary, its last bar fading out; the opposite move cancels the queued
  one. SWAP queues the proposal chosen in place of what plays.

**The moves** (the MOVES page's black keys; the grid's row 4; remote channel 13 CC 17-27, in the old order: 9 SWAP, 10 LOOP,
11 NOW):

| black | move | at the boundary |
|---|---|---|
| 1 | FILL | the last bar of the phrase fills: the steps' FILL conditions play, and the drums get ghost hits - the snare's, the hats', the percussion's (0.37; until 0.36 every track) -, more in the bar's second half. Asked in the last bar itself: at once |
| 2 | BREAK | 1 bar with only the selected track; with SEL: 2 bars of silence, then everything back. A track that enters during a break waits for its end |
| 3 | RISER | the last 4 bars of an 8- or 16-bar phrase (**0.37: the last 2 of a phrase of 4**) climb to energy 100, then back to the target; **0.37: the snare rolls** - the first track IN that is a SNARE, else a CLAP, else a RIM (a drum of 1/16): quarters, eighths, 16ths, 16ths with the last beat in 32nds, soft to loud - and in the last half of the last bar the kick and the bass rest (the lift) |
| 4 | DROP | a fill in the last bar, **0.37: the kick and the bass resting in its last half**; then **the tracks taken out come back** (not the proposals) and **energy 85** at once (until 0.36: every track with notes, energy 100) |
| 5 / 6 | HALF / DOUBLE | every track at half / double speed for one phrase (the tempo and the tracks' divisions stay; every track restarts on the bar line at both ends) |
| SEL + 5 / SEL + 6 | **SHORTER / LONGER** (0.24) | the LENGTH of every track, half or twice (not the speed): longer, each pattern goes round again in what its track has more; shorter, the tracks play their first half and the rest waits after the loop - LONGER brings it back as it was. A track that cannot (twice would pass 64 steps; an odd number of steps) stays as it is; not a TAPE track, not a track in a LOOP of the journey. Stopped: at once. The grid: SHIFT + the pads |
| 7 | THIN | two tracks out: the two highest on the genre's ladder (never the last one); they fade in the last bar |
| 8 | SWELL | two tracks back in, the nearest to the energy |
| 9 | BACK | the phrase before the one that ends plays again (patterns, mutes, key, genre, progression, energy; not the tempo); again before the boundary: one more back; with NOW (or stopped) it is the phrase before the one playing (0.9-0.16: OCT-) |
| 10 | cancel | the last move queued goes (0.9-0.16: OCT+) |
| 11 | NOW | the queue runs at the next bar instead (stopped: at once) |
| grid / CC 25 | SWAP | the selected track's proposal replaces what it plays |
| grid / CC 26 | LOOP | from the boundary the keys play and record on the selected track (64 steps of 1/16, in key; on a drum track every white key is that drum; an external keyboard records there too); the next boundary closes it and it loops. With SHIFT on the grid: 4 bars repeated. The track's length and division come back when it leaves the loop (BACK, SWAP) and return with it; a loop nothing was played into is forgotten |

GLO 3 K3 / K4 and PRESETS on the MOVES queue a new GENRE, KEY, PROGRESSION (stopped: at once; the PROGRESSION with the
HARMONY off is READY, ARP 3 K1 starts it).

**The energy** (GLO 3 K1, the grid's row 5, remote CC 3 on channel 14): 0-100, 50 is neutral (0.17: at 50 nothing changes). It moves velocity (-20 ..
+12; 0.17-0.36: +20), the FILTER macro (-40 .. +40), gate (-10 % .. as written; 0.17-0.36: +10 %), density (THEORY's
DENSITY: under 50 every part thinner, the kick whole; **0.37: over 50 the hats and the percussion busier, the snare a
little, the rest as written**; tracks with their own DENSITY algorithm keep it), the LFOs' depth (50-100 % up to 50,
then 100 %). (0.17-0.36: from 70 the chords took their 7th; 0.37: TENSION does that.) A new target glides there over
the rest of the phrase, a step a bar; DROP jumps (to 85, or higher if it was).

**The vigour of a track** (0.45): the energy is one for the whole band; a track can have its own share of it, -40 ..
+20, added to the journey's for that track alone - its hits (THEORY's DENSITY: the backbone last, never the kick), its
velocity, its filter (lane 1), its gate, EXPO's hits. There is no knob for it: the regista on the Pi orders it, phrase
by phrase (SysEx 5B), and that is how the garden's voices come in small, grow and wither. It glides along the phrase
as the energy does. A track nobody orders goes back to its full voice within a phrase (a Pi that goes away, a garden
switched off leave nobody small); a track that comes in by hand, by a DROP or by a section comes in at full voice; a
track a hand changes or launches a pattern on is at full voice at once. **0.47.1: your DROP puts every track at full
voice**, for the whole phrase it begins. The trail keeps every phrase's: BACK puts them back with the phrase.

**A track that rests** (0.45): the regista may take a track out to *rest* (RIPOSO) - an OUT in the queue, as yours -
and wake it later. A rest is the regista's to keep, a phrase at a time: at a phrase boundary a track that rests and
that the Pi did not tell to rest on comes back in by itself, as it was, at full voice, and the screen says
`T3 BACK: ITS REST IS OVER`. It waits while a solo is on (a track that comes in ends a solo, and the solo is yours),
and where a section of the pilot's keeps its group out it stays out with the group, back when the section brings the
group back. Your hands always wake it: an IN, your DROP, its mute taken off. **0.47.1: into your DROP nobody goes to
rest** - a RIPOSO queued for that boundary, before your DROP or after it, is not run - and a DROP, the pilot's too, ends
the section that was on: the Pi can wake with it the tracks of a group that section kept out.

**A solo is yours** (0.45): a track that comes in ends a solo - when *you* bring it in. Nothing of the Pi's does: at the
boundary a SWAP of the garden's on a track that is in changes its pattern under the solo, and an IN of the garden's
for a track that is out is not run (`T3 WAITS: A SOLO IS ON`; the garden asks again when the solo is over). (A section
of the pilot's that brings tracks back in still ends a solo, and so does its DROP: a section says who plays.)

**The genres** (GLO 3 K3, SEQ + PRESETS, the BEAT view: one genre for the library, the progressions and the journey):
each has a neighbour the dice may borrow from, a swing, and a ladder: the energy at which a role enters, in the order
kick snare hat perc bass chord arp (THIN takes the roles with the highest thresholds out, SWELL puts the nearest to
the energy back).

| genre | the dice's neighbour | swing | ladder |
|---|---|---|---|
| TECHNO | HARDTECHNO | 50 | 0 50 20 45 35 60 75 |
| HARDTECHNO | TECHNO | 50 | 5 45 20 35 15 70 55 |
| DUB TECHNO | TECHNO | 54 | 10 60 25 45 35 30 70 |
| HOUSE | UK GARAGE | 54 | 0 30 15 50 25 40 70 |
| UK GARAGE | UK FUNKY | 60 | 5 20 15 45 30 50 65 |
| UK FUNKY | UK GARAGE | 56 | 5 30 20 15 35 55 70; afro / latin percussion |
| DUBSTEP | UK DRILL | 52 | 15 20 35 50 10 60 75; half-time |
| JUNGLE | DRUM+BASS | 50 | 10 5 30 45 20 65 75 |
| REGGAETON | BATIDA | 50 | 0 10 40 25 35 55 75; afro / latin percussion |
| BATIDA | GQOM | 52 | 0 35 30 10 40 60 70; afro / latin percussion |
| GQOM | BATIDA | 54 | 0 45 35 15 30 65 80; afro / latin percussion |
| DUB | REGGAETON | 54 | 10 25 40 55 15 20 70; half-time, afro / latin percussion (0.38; the bass and the skank right after the kick) |
| HYPERPOP | DRUM+BASS | 50 | 0 15 20 50 10 30 25; half-time (0.38; the 808 after the kick, the bells early) |
| DRUM+BASS | JUNGLE | 50 | 10 5 25 50 15 60 75 |
| BALANI | BATIDA | 52 | 0 35 25 15 45 70 10; afro / latin percussion (0.29; the balafon right after the kick) |
| FOOTWORK | JUNGLE | 50 | 0 30 35 15 25 70 55 |
| TRANCE | TECHNO | 50 | 0 45 20 60 15 50 30 |
| UK DRILL | DUBSTEP | 54 | 5 15 10 50 25 45 70; half-time |
| HARDCORE | HARDTECHNO | 50 | 0 35 15 55 20 40 70 |
| PHONK | UK DRILL | 52 | 0 20 15 45 10 55 30; half-time (the cowbell riff is the ARP) |
| BAILE FUNK | REGGAETON | 54 | 0 25 30 10 20 60 70; afro / latin percussion |
| MERENGUE | BATIDA | 50 | 0 40 5 10 25 35 55; afro / latin percussion |

**SEL + PLAY** on the MOVES while stopped: the SEED, a dice on the set genre, the key and a tempo of the genre.

**The trail and SAVE THE SET** (SALVA VIAGGIO until 0.29). Every phrase is kept (the last 128), always (0.17). **SAVE +
white 16** makes the set a song: the runs of equal phrases become scenes 1.. (at most 32 - 0.30, 16 until 0.29 -, the
shortest runs left out), the song plays them for as many bars as they lasted (`SET SAVED: 5 SCENES AND THE SONG`).
Then save the project as usual. **0.46.3**: a phrase that ends where STOP AT THE END OF THE BAR stops the music - the
last phrase of a piloted piece, its OUTRO - is in the trail and in the saved song (until 0.46.2 the trail, and the
song, ended with the phrase before it); a phrase the stop cut short is not. **0.46, the journey's memory**: when a pattern of the garden's takes the place of an
older one of its own on a full track, the phrases up to the last one that heard the older pattern leave the trail
(`GARDEN: T3 P4 WRITTEN, HISTORY KEEPS 37`): every phrase the trail has is one that can still be played as it was,
and BACK goes back no further. The patterns a scene of the project plays are never the ones that give their
place: a set you saved stays what it was while the garden goes on.

**The remote on channel 13** (SAVE + K2 on 13 + 14; with two USB ports on port 2): CC 1-12 a tap on track 1-12 (0.28; 13-16 nothing), CC
17-27 the moves (FILL BREAK RISER DROP HALF DOUBLE THIN SWELL SWAP LOOP NOW), 28 BACK, 29 cancel the last, 30 the
phrase's length (0-95 shorter, 96-127 longer), 31 the next progression, 32 track value / 8 queued in / out (0-95: tracks 1-12). A button:
64-127.

**The profiles** (SAVE + K4, in this order): FULL, SIMPLE (0.27) and STAGE. SIMPLE is FULL with SEQ's pages
2 (the four algorithms) and 3 (EVOLVE) hidden while nothing of theirs plays: SEQ + OCT- / OCT+ skips them; an
algorithm on the selected track brings SEQ 2 back, EVOLVE on brings SEQ 3, and nothing is switched off
(`PROFILE SIMPLE: SEQ 2 AND 3 HIDDEN WHILE OFF`). STAGE opens the MOVES, shows HOME pages 1 and 3 only, refuses SEQ,
EDIT and ENV (the screen says so) and puts the remote on 13 + 14. The profile is kept in the FM-1's settings, not in
the project: power-on comes back in it.

## SNAPSHOTS

| | panel | grid (FX view) | remote |
|---|---|---|---|
| **the bank: 1-8 or 9-16** (0.30) | SAVE + white 9 / white 10 | SHIFT + row 8 pad 13 | |
| recall (the bank's eight; at the QUANTISE moment; again before then: cancelled) | SAVE + black 1-8 | row 8 pads 5-12 | CC 106-113 (1-8) |
| store (the bank's eight) | SAVE + SEL + black 1-8 | SHIFT + row 8 pads 5-12 | CC 12-19 (1-8) |
| CC CAPTURE on / off | SAVE + black 9 | row 8 pad 13 | CC 114 |
| SEND the snapshot's sound | SAVE + black 10 | row 8 pad 14 | CC 115 |
| PATCHES (the Pi keeps the synths' patches) | SAVE + black 11 | row 8 pad 15 | CC 116 |

A snapshot keeps: the pattern of every track (not the steps: the patterns are the project's), mutes and solos, the
four macros, the key (its slot, root, scale, shift) and TRANSPOSE, HARMONY (on, the genre, progression, bars), every track's
settings (0.19: not the MIDI FX chain: it stays as it is), the 16 LFOs, MORPH TO, the tempo (if SAVE + K3 says "snapshots bring their tempo"), and up to 48 captured
CC values (channel, CC, value). When it comes back its sound goes out: the lanes' base values, then the captured CCs
(a CC a lane already sends is not sent twice), and a SysEx 40 tells the Pi to send the patches it keeps.

**CC CAPTURE**: store a snapshot, switch capture on (SAVE + black 9 blinks), turn the synths' knobs: every CC that
comes in (any channel; not the channel mode messages 120-127, not RPN / NRPN) goes into the snapshot playing, and a
lane of a track on that channel with that CC takes it as its base. Switch it off when done.

**PATCHES**: the Pi (the bridge, `patches.json`, see SAGGA-GRID.md) asks each synth for its patch, or listens for 10 s
while you send it from the synth, and keeps it with the snapshot and the project's id. The screen says how many synths
it kept; when the snapshot comes back the Pi sends them again and says so.

## USB: one port or two

The USB page (0.12: SAVE 3 SYSTEM; before, HOME + SEL) shows the link; K1 chooses **USB PORTS 1 or 2**, SEL + K1
twice reconnects with that.
Saved in the FM-1's settings (not the project), so the computer sees the same device from power-on.

* **1 port** (the default): everything on one port; channels 15 and 16 carry the grid, the tracks use 1-14 (14 is the
  remote's unless SAVE + K2 switches the remote off).
* **2 ports**: the FM-1 shows "Felucca MIDI 1" and "Felucca MIDI 2". **Port 1**: the synths, the tracks on **channels
  1-16**, clock, transport, incoming notes and CCs (REC, CC CAPTURE, LEARN), the TRS input. **Port 2**: the grid, the
  remote (channel 14), the project / library / snapshot SysEx. The bridge takes port 2 by itself. In RaspiMIDIHub's
  matrix connect the synths to port 1 only, and the remote plugins to port 2.

## Saving

Eight slots. The slot saved last is loaded at power-on. 0.15: SAVE + REC twice clears the chosen slot (stopped); the
slot's header page carries the project's name. Saving never stops the music (nine areas of flash, erased while
stopped; a save writes into an erased one and is read back before it counts; a power cut never loses a slot). Saved
with the project: everything above (the macros too, from 0.10) but the dice and EVOLVE state, TEMP and the song's
position; the journey's settings (on, phrase, energy, genre, the tracks' states), the patterns playing, the mutes and
the scene cursor. **0.10 reads 0.10 projects only** (SGQA): the format was laid out again (sixteen keys, six lanes,
roles, the tools' schedule, user progressions ...) and nothing older loads; keep a 0.9 firmware to play 0.9 projects.
**0.28** saves a project as 0.27 does (sixteen places for tracks, the last four empty), plus a chunk of its own for the
notes 5-6 and the lanes 7-8: a 0.27 opens it without them; 0.28 opens one of 0.27 or before with its first twelve
tracks.

## Export and import (SysEx)

With the transport stopped, the EXPORT pad of the grid's PROJ view sends the project to the Pi, where the bridge saves
it as a `.sgq` file (`/boot/firmware/sagga/`). From the Pi, or any computer with the FM-1 on USB and Python:

```
python3 sagga_grid_bridge.py --export          # the current project -> a new .sgq file
python3 sagga_grid_bridge.py --export 3        # saved slot 3
python3 sagga_grid_bridge.py --import FILE.sgq # into the FM-1: it replaces the project there; SAVE keeps it
python3 sagga_grid_bridge.py --patterns F.json # 0.36: patterns into the project that plays (the hub's editor writes F)
```

**0.36, patterns while it plays**: the hub's editor (the Tracce tab, **Dal vivo**) sends a pattern of some tracks of a
project of its library into the project the FM-1 plays - while it plays too - and may launch them at the QUANTISE. The
FM-1 never writes the pattern a track is playing: it answers 1 and that track is left out. The pattern comes as the
converter (`sagga_sgqjson patterns`, the firmware's core) has it: its 64 steps and what the engines knew of it; the
track keeps its settings (length, channel ...) and the copies are made for its loop (as the Pi's project had them when
the loop starts on the same step, else they are steps). Every piece is put in its ranges as it comes. The patterns of
one sending (each less than 3 s after the one before) are one edit: UNDO takes them back together. The FM-1 says
`PI: T3 P5 IN, P2 PLAYS` for each, and `PI: P5 ON 3 TRACKS AT THE QUANTISE` (or `NOW`) for a launch.

Every frame is `F0 7D 53 47 <cmd> ... F7`, all bytes 7-bit. With two USB ports, all of them are on port 2.

| cmd | frame | |
|---|---|---|
| 01 | `[slot 0-7]` | ask for an export (no slot: the project as it is) |
| 02 | `idx idx cnt cnt data... sum` | a chunk: 256 bytes of the image packed 8-to-7, LSB first; idx and cnt 14-bit; sum = the sum of the data bytes & 7F |
| 03 | `len*3 crc*5` | the end: length (21 bits) and CRC-32 of the image |
| 10 | `code idx idx` | the FM-1's answer to each import chunk and to the end (idx 3FFF): 0 ok, 1 busy, 2 damaged chunk, 3 out of order, 4 the image does not check out, 5 not a project, 6 slot empty |
| 20 | `idx idx` | (to the Pi) entry idx of the library, please |
| 21 | `idx cnt name...` | (from the Pi) entry idx of cnt (cnt 0: no file), the name up to 16 characters |
| 22 | `idx idx` | (to the Pi) load file idx: the Pi sends it as an import |
| 23 | `idx idx` | (to the Pi) the export that follows goes over file idx (3FFF: a new file) |
| 24 | `code idx idx` | (from the Pi) 0 saved, 1 could not save, 2 no such file, 3 could not read it |
| **40** | `n id*5 playing` | (to the Pi) snapshot n came back (or SEND): send the patches you keep for it |
| **41** | `n id*5 playing` | (to the Pi) keep the synths' patches for snapshot n |
| **42** | `code count` | (from the Pi) 0 kept, count synths; 1 nothing came; 2 sent to count synths |
| **50** | `bar*2 scene snap root scale deg+64 col harm pbar pbars energy genre queue play ver` | (to the Pi, 0.9 STATO) at every bar line and at a change of scene, snapshot or chord. bar: bars since PLAY (14 bits); snap 127: none; deg: the chord's step of the key; pbar / pbars: the phrase; queue: moves waiting; **ver: the regista's protocol** - 0.43: 2, 0.44: 3, 0.45: 4, 0.46: 5, 0.46.1: 6, **0.47.1: 7** (0.9-0.42 had no such byte: 1). **0.46.1: also when the transport stops** (play 0), and when the Pi asks (59, DIMMI). **0.45: seven bytes more, the ladder** of the set's genre - the energy 0-100 at which KICK SNARE HAT PERC BASS CHORD ARP come in (the families of 56's b1). **0.46: one byte more - the phrases the trail holds, 0-127.** **0.47.1: one byte more at the very end, a DROP** - bit 0 one waits in the queue (the hands', the regista's), bit 1 one has run in the phrase that plays (at its line, or inside it with MOVES AT on the bar or the beat) |
| **51** | `t bars n (step note vel len)*n` | (from the Pi, FRASE) a phrase onto track t's playing pattern at the next bar (stopped: at once); bars 1-4 of 16 steps; len 1-100 the gate %, 0 = a long note; vel 0 = 100. UNDO takes it back; STEP LOCK steps stay. **0.43: a phrase waits on every track** (until 0.42 one in all: another track's in the same bar was told busy); entries of one step are **a chord** (up to six notes, the loudest's velocity, the longest's length; until 0.42 the last one stayed alone); **len 101 = 1.5 steps, 102-164 = 2-64 steps** (a step's own lengths; until 0.42 two steps at the most); **bars + 16: not put on UNDO** (a regista that writes all the time would fill it) |
| **52** | `t code` | (to the Pi, RISPOSTA) 0 written, 1 busy (one waits on that track), 2 the track is locked (LOOP records on it, or every step locked), 3 the frame is broken (0.43: an unknown flag, a len over 164 too). 0.43: a RISPOSTA to send waits per track (until 0.42 one in all: the newest) |
| **53** | `t` | (to the Pi, TOCCATA) a hand changed track t |
| **54** | `led*16` or `led*32` | (from the Pi, REGIA LED) the 16 rules of the grid's AUTO view: 0 off, 1 on, 2 passing. **0.43: 32 - two rows of rules** (rows 1 and 2; the MOVES page's rows 3-8 under them); 16 again: one row |
| **55** | `r` | (to the Pi, REGIA TASTO) rule r tapped on the grid (0.43: 16-31 the second row) |
| **56** | `gen (b0 b1 len-1 start div pen)*12` | (to the Pi, **0.44 TRACCE**) what every track plays, sent when it changed (looked at after every bar line, at PLAY, at a touch; twice a second while stopped). gen: the projects loaded since power-on (0-127, round). b0 = the pattern playing \| the journey's state << 3 (0 EMPTY, 1 PROPOSED, 2 IN, 3 OUT) \| 32 if the track is not heard (a mute, another's solo) \| 64 if it has no patterns (TAPE, BREAK); b1 = the group (0 DRUMS, 1 BASS, 2 MELODIC) \| the role's family << 2 (0 KICK 1 SNARE 2 HAT 3 PERC 4 BASS 5 CHORD 6 ARP) \| 32 if the pattern playing has notes; then the track's loop (length - 1, start, division) and its own note **0.45: b1 \| 64 - the track RESTS** (a RIPOSO took it out and nothing has brought it back) |
| **57** | `t p` | (from the Pi, **0.44 LEGGI**) send me pattern p of track t (127: the one playing) |
| **58** | `t p idx cnt sz s l div data... sum` | (to the Pi, **0.44 PATTERN**) piece idx of cnt of that pattern: the bytes SysEx 33 carries, 66 a piece (three whole steps) packed 8-to-7; s l div: the track's loop. A piece goes only when no other SysEx waits and 5 ms after the one before: the notes are never kept waiting more than one piece. cnt 0: it cannot be read |
| **59** | `kind a b` | (from the Pi, **0.44 MOSSA**) a move into the journey's queue, as the hands queue it. kind: the journey's own - 1 IN (a the track, b the pattern, 127 its proposal), 2 OUT, 3 SWAP (a, b), 4 FILL, 5 BREAK (a the track that stays or 127, b the bars), 6 RISER, 7 DROP, 13 THIN, 14 SWELL, 17 ENERGY (a 0-100, at the boundary) - or 64 **SEZIONE** (a = the groups that play, 1 DRUMS + 2 BASS + 4 MELODIC: an OUT for every track in of the others, an IN for every track a SEZIONE had taken out - a track the hands took out stays out), 65 STOP at the end of the bar (a 1, 0 not any more), 66 TIENI (pattern b of track a is the player's: the garden never writes there again), 67 ADESSO (the queue at the next bar, as NOW), 68 ENERGIA (a 0-100, from now). An IN or a SWAP waiting for a track gives way to a pattern launched on that track before the boundary, and is refused while a launch waits there or while an OUT of that track is in the queue (it would bring the track back in) **0.45:** 69 **RIPOSO** (a the track): an OUT in the queue - and once out the track *rests*: the regista's own DROP and SWELL (this MOSSA's: b 1 in the queue) and a SEZIONE leave it out; an IN or a SWAP (the Pi's, the hands'), the hands' DROP, a mute taken off wake it - and the FM-1 itself does, at the first phrase boundary the Pi does not tell the track to rest on (5B's 126; the boundary a RIPOSO runs at is its own): back as it was, at full voice (a solo is on: when it is over; a SEZIONE keeps its group out: it is that section's from then on); on a track that is out already it rests from now. 2 OUT for a track that rests: it is out and rests no more - nobody wakes it. While a solo is on, the Pi's SWAP on a track that is in changes the pattern under the solo and its IN or SWAP for a track that is not in is not run at the boundary (the Pi asks again): nothing of the Pi's ends a solo but a SEZIONE that brings tracks in, and its DROP. While a SEZIONE keeps a group out and nothing in the queue brings it back, the Pi's IN or SWAP for a track of that group that is not in is refused (1). 70 **PROPONI** (a the track): the journey's own proposal for the track's role, as a tap on the track in the MOVES makes one - only into an empty pattern; IN with b 127 brings it in **0.46.1 (protocol 6):** 68 ENERGIA with **a 127** gives back the energy the player had before the regista first set it (an ENERGIA, an ENERGY, its own DROP), or what the hands set since (the knob, the grid, the remote); nothing kept: nothing done. 71 **DIMMI**: a STATO and a TRACCE now, playing or stopped, whatever was sent last - for a bridge that starts again (an FM-1 before 0.46.1 answers 3). **The way back wins:** a BACK in the queue - the Pi's own IN or SWAP for a track and the OUT of a RIPOSO that come after it are not run at that boundary; a SEZIONE's IN brings the track in with the pattern it has then **0.47.1 (protocol 7):** **a DROP in the queue ends the section that is on** - the Pi's IN or SWAP for a track of the group it keeps out is taken with it, unless a SEZIONE asked for after the DROP takes that group out; and **into the hands' DROP nobody rests**: the OUT of a RIPOSO is not run at its boundary, whichever of the two was queued first, and every track's vigour (5B) is 0 from there |
| **5A** | `kind a code` | (to the Pi, **0.44 ESITO**) what the MOSSA came to: 0 queued, 1 refused (the queue is full, the profile does not allow it, a launch or an OUT waits on that track), 2 an IN or a SWAP to an empty pattern, 3 the frame is broken **0.45:** of a PROPONI: 64 + the pattern the proposal went to (1: none made - no part for that role, no empty pattern) |
| **5B** | `v*12` | (from the Pi, **0.45 VIGORE**) every track's vigour for the phrase to come, a byte a track: bits 0-3 where the phrase takes it (a signed nibble, in fives: -40 .. +20), bits 4-6 where it starts at the boundary (0: from where it is; 1-6: -40 -30 -20 -10 0 +10); 127: no order; 126: the track **rests on** through the boundary to come (it says nothing of its vigour: a later frame may). Taken at the next phrase boundary (stopped: at once). What the regista orders holds only as long as it goes on ordering it, a phrase at a time: a track with no order goes back to its full voice by the end of that phrase, a track that rests and was not told to rest on comes back in (59, RIPOSO). No answer |
| **60** | `G P` | (to the Pi, 0.11) how many variations of genre G, part P (SQ_FUNC_*) do you keep? |
| **61** | `G P n*2` | (from the Pi) that many |
| **62** | `G P i*2` | (to the Pi) variation i of yours (the first is 0) |
| **63** | `G P i*2 len has text*len notes*len` | (from the Pi) it, in the library's text (`. x X o g 2 3 4 -`; notes: a semitone above the root in hex, or a chord letter); len 0: none; has 0: a drum |
| **64** | `G P len has text*len notes*len` | (to the Pi) keep this one (SEQ + SAVE) |
| **65** | `G P code i*2` | (from the Pi) kept as variation i (0), could not write it (1), not a pattern (2) |
| **66** | `G M` | (to the Pi, 0.11) how many progressions of genre G and mood M (0: any)? |
| **67** | `G M n*2` | (from the Pi) that many |
| **68** | `G M i*2 r (semi shape)*r` | (to the Pi) the i-th, in order of likeness to these r chords (the one playing) |
| **69** | `G M i*2 n mood (semi shape dur push)*n` | (from the Pi) it: semi 0-11 the root above the key's, shape 6-40 a chord shape (5 + SQ_CH_*; 0.29: 36 shapes), dur 0-64 16ths, push 0-4; n 0: none |
| **6A** | `G mood n (semi shape dur push)*n` | (to the Pi) keep this one (ARP + SAVE) |
| **6B** | `G mood code i*2` | (from the Pi) kept as the i-th of its mood (0), could not write it (1), not a progression (2) |
| **70** | `sub ...` | (from the PC, 0.11: the PC test, `firmware/src/sagga_test.c`) 0 HELLO; 1 OPEN (the screen asks, SEL on the FM-1 = yes); 2 BOOT (a reboot into the test: no project, no slot read or written, a hand on any key stops it); 3 GO; 4 EV `idx*2 n (t*4 kind a*2 b*2 gc*4)*n` (presses at t ms after GO: 1 press, 2 release, 3 knob `b` = detents + 8192, 4 MASTER, 5 keys `a \| b<<14`, 6 probe, 7 end); 5 CLOSE (a normal reboot); 6 AGAIN `idx*2`; 7 TAKEN `idx*2 n`; 8 DIAG (0.20.9); 9 QUIET (0.23.1: the session is over - the FM-1 stops, every note off, takes no more events and sends nothing more, so that DIAG's counts stand still) |
| **71** | `sub ...` | (to the PC) the answers: 0 `state booted playing boots*2 vec*5 pc*5 ms*4 usb_ports profile version`; 1 `state` (1 asking, 2 yes, 3 no, 4 no answer, 5 playing); 2 `ok`; 3 `ms*4`; 4 `ok next*2 free`; 5 `ok`; 6 DONE `applied*2 late*2 lag*2 lost`; 7 ABORT; 8 DIAG (0.20.9) 19 numbers of 4 bytes, since the boot: the HELLOs and the test's frames that came in, the answers the USB had no room for, the ms of the main loop's first pass, the longest it stood still (ms); the USB's bus resets, SET_CONFIGURATIONs, the ms of the last, suspends, starts tried again, OUT packets taken, held back, malformed events, SysEx packets lost to the other port's SysEx, SysEx frames lost because the one before still waited for the main loop, IN packets sent, the most polls (2 kHz) one waited for the host, MIDI events dropped with the ring full; the ms now; **0.23.1, 16 more**: what the program handed to the USB on port 1, then on port 2 (each: clock ticks, note-ons, note-offs - a note-on of velocity 0 too -, control changes, the rest, the bytes of them all and of the SysEx frames), then the output ring's account (events put into IN packets, dropped unconfigured, thrown away by a bus reset, waiting now); 9 `ok` (QUIET) |
| **72** | `idx*2 k last text...` | (to the PC) the probe event idx asked for, in pieces of 150 characters: the explorer's `PROBE G`, `PROBE T1..16`, `PROBE H` lines |
| **73** | `n (idx*2 ms*4 gc*4)*n` | (to the PC) where each event was taken: the FM-1's ms and clock tick (the explorer replays the session in the simulator at those places) |
| **74** | `seq*2 n (ms*4 gc*4 st d1 d2 cable)*n` | (to the PC, 0.20.3, when GO's byte 1 bit 0 asked to hear the ports) every MIDI message that came in from the ports and was played: the ms, the clock tick before it, the status without bit 7, the cable (0 port 1, 1 port 2); seq = the number of the first in the session. DONE then also carries `heard*2 lost` |
| **30** | `on` | (from the Pi, 0.15) 1: send the positions for the next 6 s (the bridge asks again every 2 s while an editor page follows); 0: stop |
| **31** | `play scene song clk*3 bpm*2 (step pat)*16` | (to the Pi) where everything is: every 16th while asked, and at START / STOP. song 127: no song (0.32.1: or the song's 128th entry - then the sixteenth place's step, which no track uses, is 1: the song is on); clk: clock ticks since START (24 a beat, 21 bits: a TAPE track's place in its loop); each track's step sounding (0-63) and the pattern it plays |
| **32** | `t vel gate flags n note*n` | (from the Pi) play these notes on track t as the track plays a step (its channel, key, CHORD, voicing) for gate x 10 ms; flags bit 0: a TAPE note (the key only). A new one ends the one before; PANIC and STOP end it |
| **33** | `t p idx cnt sz s l data... sum` | (from the Pi, 0.36) piece idx (0 .. cnt-1) of pattern p of track t: its 64 steps and its engines' record (`sq_thpat_t`), raw, 256 bytes a piece (the last: what is left) packed 8-to-7, LSB first; sz = the size of a step (22: both sides built from one core), cnt = 6; s l: the track's loop start and length in the Pi's project; sum = the sum of the data bytes & 7F. In order, each answered (34); a piece again whose answer was lost is answered again |
| **34** | `code t p idx` | (to the Pi) the answer: 0 kept (the last piece: the pattern is in), 1 the track plays that pattern - not written, 2 a TAPE track, 3 a bad piece (sum, length, order: the pattern again from piece 0), 4 busy (a project coming in, a RELOAD; 0.44, to the garden: another pattern is on its way in), 5 not the same step (sz, cnt: the Pi's software and this firmware are not of one version), 6 (0.44, to the garden) no free pattern on that track. To a launch: t = 127, idx = the tracks it queued. **0.44**: to a pattern of the garden's (33 with p 126 or 127) p is the pattern the FM-1 chose \| 64 |
| **35** | `p m m` | (from the Pi) pattern p on the tracks of m (14 bits, track 1 the lowest) at the QUANTISE, as HOME + a black key queues it (stopped, or QUANTISE NOW: at once); a TAPE track is skipped |

The FM-1 sends 31 only while asked (30), with the same rule: a position that does not fit the USB queue is skipped.
The FM-1 sends 50, 52, 53, 55 (0.44: and 56, 58, 5A) only after the Pi has spoken as the regista (a 51, a 54, a 57, a
59 or a 5B; the bridge's `Regista` class; `--regista` prints the STATO frames), and never waits for them to go: a frame that
does not fit the USB queue is dropped and the next bar sends a new STATO.

**One frame at a time** (what the FM-1 has always done; the Pi keeps to it from 0.46.4). The FM-1 holds ONE SysEx frame
for its main loop, which takes it once a pass. A frame that arrives whole while the one before still waits there is
**not taken**: no error, no answer - the FM-1 only counts it (`sx_missed`, in the test port's DIAG). So whoever writes
frames to the FM-1 sends the next when the one before was taken: at its answer - a 59 its 5A (the same kind and a), a 57
the first 58 of that track, a 33 its 34, a 51 its 52 - or, after a frame that has none (54, 5B), 25 ms later (the
longest pass of the main loop measured on the hardware, with the test's probes: 13 ms). The bridge's `Regista` does it
for every frame of its own, its pattern reader's and its sower's (`OneAtATime`): one frame out at a time; a 59 nobody
answers within 0.3 s is sent again, three times in all (to an FM-1 that answers them, 0.44 on - an older one gets
them 0.3 s apart); of the 54s that wait only the last is sent. Until 0.46.3 it sent them back to back, and the FM-1
dropped the later ones: the pilot's ENERGIA after a FILL and a SEZIONE, the garden's 54 with a 57 or a 33, a 5B after
two moves. A regista of your own in the bridge - a subclass of `Regista` - keeps to it by sending through
`Regista.send` (`frase`, `led`, `mossa` ... do): the bridge's loop ticks the turn itself (`regista_tick`), so a `tick`
of your own need not call the class's; the answers are heard in the class's `fm1_sysex`. The library's, the editor's
and the Pi's patterns' frames (30-35, 61-6B) are answers and requests with their own turn, and go as they did.

**0.44: 33 with p = 126 or 127 is a pattern of the garden's.** The FM-1 chooses where it goes - one of the garden's own
that never played, else an empty pattern; never a pattern the player wrote or changed (whatever goes on UNDO is the
player's) -, does not put it on UNDO, and makes it the track's **proposal**. With 126 that is all: a track with no
such place answers 6, and nothing that played is ever written over - the trail's phrases (BACK, SAVE THE SET)
keep what they had. With 127 the FM-1 may then take a pattern the garden made on that track (until 0.45: the first of
the round, and the trail was not told).

**0.46: 33 with p = 64-125 - the journey's memory.** As 127, and the last (p - 64) x 2 phrases of the trail stay
whole: on a track with no free place the new pattern takes the place of one the garden made that nothing holds (it
does not play, it is not the proposal, no move in the queue brings it in), that no scene of the project plays, and
that none of those phrases heard - of these **the one heard longest ago** (one the trail never heard first) - and
**the trail forgets** the phrases up to the last that heard it. No such pattern: 6, nothing written. 127 is the
same with 32 phrases (what a Pi of 0.44 or 0.45 that asks to recycle gets). An FM-1 before 0.46 answers 3 to these
p: the bridge sends them only to one that says protocol 5.

**The pilot** (0.42) and **the garden** (0.43; 0.44: the humus of the set; 0.45: the life of a voice) are registas that
come with the bridge, off unless the hub's page turns them on. Since 0.44 both act through MOSSA - in the queue, at the
boundary, in the trail - and need protocol 3; the garden's rests, vigour and proposals need protocol 4, its memory
protocol 5; the pilot's energy given back and a bridge's DIMMI need protocol 6 (this firmware); with an older FM-1
they do without them. Their rules and the AUTO view's two rows: docs/SAGGA-GRID.md, 1.1f and 1.1g.

`id` is the project's 32-bit id (made when a project is new), 7 bits a byte, LSB first: the Pi keeps the patches per
project and snapshot. The image starts with `SGQB` (0.11; 0.10's `SGQA` is read too), at most 32,512 bytes: a header
(tempo, clock, the current key and its slot), the 16 keys, the 16 channels' devices, the 5 user progressions (52 bytes
each: the chords by step and colour, or by root and shape, their lengths and pushes, the mood), the tracks (96 bytes
each: with their lanes, role, chord, octave, key slot, EXPO, TAPE, the four algorithm slots, FOLLOW's way), the scenes (with a Program Change per channel and their key slot),
the LFOs, the generators (with the harmony's genre, LOCK, RHYTHM and MOOD), the song (with a tempo per entry), the live settings (the macros, CC LEAD, SONG TEMPO), the
journey, the tapes' counts, the snapshots that are used (a track is stored only where it differs from the project),
then the steps (a 24-bit mask of the bytes that differ from an empty step, then those bytes), the tape events, then a
tail of chunks `tag len*2 data`, ended by a 0. Chunk 1 (0.13) holds what 0.13 added (RATE SEQ and TRIG, the CHAIN
LISTs, MOTION, LIVE IN): 780 bytes, 796 from 0.15 (the GROOVE in two bytes that were reserved, the name at the end); it is
written only when it is not at its defaults, and a firmware reads as much of it as it knows. A later version can add chunks; 0.11 skips the ones it does
not know. Chunk 2 (0.23) is the THEORY engines': the SOURCE, the next seed (two bytes), a count, then ten bytes for each pattern the engines made
(track, pattern, seed, style + 1 with the length in bits 5-6, part, variation, its size, energy, a reserved byte); written only when there is something to say
(0.35 reads it and makes its patterns the library's). Chunk 7 (0.35) is THEORY's four knobs and the tracks they act on: DENSITY, LISTEN, MUTATE, TENSION
(0-100) and a mask of DRUMS, BASS, MELODIC, five bytes; written only when one of them is off its middle. An `SGQA` image is read with 80-byte tracks, 18-byte progressions (four) and 24-byte generators, the rest
put to what 0.10 did. SGQ3 .. SGQ9 images are refused.

## SAGGA REMOTE: the commands on MIDI channel 14

Control Changes on channel 14 are commands (with two USB ports: on port 2, and channel 14 of port 1 is a track
channel). A knob: 0-127. A button: 64-127 pressed, 0-63 let go. SAVE + K2: OFF, CH 14, 13 + 14 (the MOVES and the
pages on channel 13, see the journey and the MOVES).

| CC | | CC | |
|---|---|---|---|
| 1 | MORPH position | 2 | MORPH TO scene 1-32 (0-31; 32-127: value / 4 - 0.30; until 0.29 0-15, or value / 8) |
| **3** | **the MOVES page's energy** (0-127: 0-100) | | |
| 4 | EVOLVE amount | 5 | heat |
| 6 | QUANTISE 0-6 (AUTO NOW BEAT BAR 2 4 8 BARS) | 7 | INTENSITY (64 = 0) |
| 8 | GATE (64 = 0; 0 = -90 %, 127 = +100 %) | 9 | SWING (64 = 0, -25 .. +25) |
| 10 | FILTER (64 = 0) | 11 | TRANSPOSE the key (12 = 0, 0-24: -12 .. +12) |
| **12-19** | **store SNAPSHOT 1-8** | 20 | PLAY / STOP |
| 21 | CONTINUE | 22 | RELOAD |
| 23 | FILL (held) | 24-27 | LOOP / REPEAT 1/4, 1/8, 1/16, 1/32 (a tap: LOOP, held: REPEAT) |
| 28 / 29 | scene - / + (1-32) | 30 / 31 | tempo -1 / +1 |
| 32 | TAP | 33 / 34 / 35 | EVOLVE, FREEZE, REVERT |
| 36 | UNDO (a dice waiting: BACK) | 37 | TEMP (held) |
| 38 | PANIC | 39 | MUTE QUEUE on / off |
| 40-47 | scene 1-8 (0.32.1: of the tablet's bank of eight - channel 12 CC 37) | 48-59 | mute track 1-12; **60-63 (0.31): the groups' mutes** - DRUMS, BASS, MELODIC, ALL ON |
| 64-75 | kill track 1-12 (held); **76-79 (0.31): kill a group** - DRUMS, BASS, MELODIC, all but the tablet's track | 80-84 | DICE SEQ, CC, LFO, GROOVE, ALL |
| 85 / 86 | keep the dice / put it back | 87 | STOP at the end of the bar |
| 88 | RESTART every track | 89 | EXIT the loop |
| 90-101 | RETRIG track 1-12; **102-105 (0.31): RETRIG a group** (stopped: PLAY FIRST) | **106-113** | **SNAPSHOT 1-8** (at the QUANTISE moment; 0.32.1: of the tablet's bank - channel 12 CC 39) |
| **114** | **CC CAPTURE on / off** | **115** | **SEND the snapshot's sound** |
| **116** | **PATCHES** (the Pi) | **117** | **HARMONY on / off** |
| **118** | **ECHO on every track** | **119** | **WRITE LIVE** |

CC 120-127 are never commands: they are MIDI's channel mode messages (a PANIC's All Notes Off must not store a
snapshot). The plugins for RaspiMIDIHub are in `tools/raspimidihub`.

### Channel 13 (0.12): more commands beside the MOVES page's

With REMOTE 13 + 14, channel 13's CC 1-32 are the MOVES page's (see the journey and the MOVES) and **CC 33 and up** these; **notes** on channel
13 play the selected track as the keys do with ARP held (on a BREAK, notes 36-51 are the slices 1-16), and **notes
100-115 switch LFO 1-16 on (note on) and off (note off)**: SAGGA Mod's sixteen switches. A knob: 0-127 (a short list
takes the value as the index when it is under its size, else value / its share). A button: 64-127 pressed, 0-63 let go.

| CC | | CC | |
|---|---|---|---|
| 33-44 | track 1-12: the pattern 0-7 (or value / 16), at the QUANTISE moment (0.28: 45-48 nothing) | 49-60 | track 1-12: LENGTH 1-64 (61-64 nothing) |
| 65 | ROLL (held; a BREAK) | 66 / 67 / 68 | HALF, DOUBLE, BACKWARDS (a BREAK) |
| 69 | DICE SEQ | 70 | RESET (STRAIGHT; a BREAK) |
| 71 | ROLL 1/32 (held) | 72 | CHOP 0-15 (or value / 8; a BREAK) |
| 73 / 74 | the dice's SWAP 0-7, ROLLS 0-7 | 75 | SLICES 8 / 16 / 32 (0-42 / 43-85 / 86-127) |
| 76-91 | the slices 1-16 as pads (the value is the velocity, 0 = off) | 92 | which LFO (0-15, or value / 8) |
| 93 / 94 / 95 / 96 | that LFO's SHAPE (0-8, ENV the last), RATE, DEPTH, DEST (0-6; 0.28.1: MOD ONLY the last, as on the panel) | 97 | that LFO on / off |
| 101-106 | lane 1-6 of the selected track: the base, sent at once (0.28.1: lanes 7-8 on channel 12 CC 62 / 63) | 107 | TAKE |
| 108-111 | THROWS: INTENSITY, GATE, SWING, FILTER (64 = 0), gliding back | 112 | the selected track (0-11; 12-15 nothing; 16-127: the twelve over the range) |
| 113 | its MODE (FREE IN KEY DRUM TAPE BREAK) | 114 | the journey's energy 0-100 |
| 115 | the set's genre 0-24 | 116 | the set's key, the root 0-11 |
| 117 | the harmony's progression | 118 | HARMONY OFF / ON / LOCK |

The pages: **SAGGA Engines** (the tracks: 33-64, 112, 113, 69 and channel 14's mutes, kills, RETRIG), (SAGGA Break until 0.46:
65-91, 107 - the FM-1 still takes them, no page sends them), **SAGGA Mod** (92-97, 101-106, 108-111, 114-118, and the notes 100-115: the sixteen LFO switches; 0.28.1: lanes 7 and 8
on channel 12 CC 62 / 63).

0.18: what channels 13 and 14 do on "the selected track" (the pads, the lanes, TAKE, MODE, the LFO chosen, BREAK) they
do on **the tablet's track**: CC 112 chooses it, and the FM-1's own track stays as it is (the screen: `TAB T5: ...`).

### Channel 12 (0.18): SAGGA Live, the tablet's track

With REMOTE 13 + 14, Control Changes on channel 12 are the LIVE page's (with two USB ports: on port 2, and channel 12
of port 1 stays a track channel; with one port, channel 12's CCs coming in are the tablet's, its notes still record).
All on the tablet's track. A switch: 64-127 on, 0-63 off. A tap: it acts at 64-127.

| CC | | CC | |
|---|---|---|---|
| 1 | MUTE (a switch) | 2 | SOLO (a switch) |
| 3 | PATTERN 0-7, at the QUANTISE moment | 4 | LENGTH 1-64, at the bar |
| 5 | OCTAVE 0-6 (3 = 0) | 6 | SWING 50-75 |
| 7 | GROOVE 0-12 (OFF HOUSE GARAGE DILLA AFRO SAMBA LAID BACK PUSH HUMAN TRAP MALI DEMBOW BROKEN) | 8 | GROOVE AMOUNT 0-100 |
| 9 | MIDI FX 0-11 shown (OFF HARM OCTAVE ECHO VEL CURVE CHANCE RANDOM NOTE FILTER GATE GLITCH ROLL ACCENT; not playing: READY) | 10 | its AMOUNT 0-24 (the first four: 12 = 0, -12..+12; the others: over the effect's range) |
| 11 | FX GO (a tap; 0.19: the one shown joins the chain, or leaves it if it plays; OFF: all stop) | 12 | ALGO 0-4 READY on the slot shown |
| 13 / 14 / 15 | its A / B / C, 0-127 over the algorithm's range | 16 | ALGO GO (a tap) |
| 17 | EUCLID PULSES 1-64 | 18 | ROTATION 0-63 |
| 19 | EUCLID LIVE on / off (a switch; this track only) | 20 | ARP 0-12 (BLOCK UP DOWN ... PINKY) |
| 21 | OCTAVES 1-3 | 22 | RATE 0-6 (1/4 1/2 ROLL 1 2 3 4) |
| 23 | RUN 0-3 (OFF RETRIG HOLD HOLD+RT) | 24 | CHORD 0-35 (the 36 shapes) |
| 25 | FOLLOW (a switch) | 26 / 27 | COOK, BEAT (taps; this track only, now) |
| 28 | PROPOSAL (as SEQ + BEAT held) | 29 | QUEUE the proposal (as PRESETS) |
| 30 | RETRIG | 31 / 32 | DICE SEQ, UNDO (taps; this track only) |
| 40-51 | MUTE of track 1-12 (switches; 0.28: 52-55 nothing) | 56 | **DENSITY** (0.35, every track): 0-100, 50 as written (a higher value: 100) |
| 57 | **LISTEN** (0.35) 0-100 | 58 / 59 | **MUTATE** 0-100 / **TENSION** 0-100, 50 as written (0.35; 0.23-0.34: 56-59 were the engines' SOURCE, NEXT SEED, the track's SEED and VARIATION) |
| 60 | **SHORTER** (0.25; a tap): every track half as long, at the next bar (stopped: at once) | 61 | **LONGER** (0.25; a tap): every track twice as long. Each takes the other back |
| 62 / 63 | **LANE 7 / 8** (0.28.1, SAGGA Mod): the lane's base value, sent at once (lanes 1-6: channel 13 CC 101-106) | 64-75 | **SOLO of track 1-12** (0.33, SAGGA Mutes; taps - again: off) |
| 76 / 77 / 78 | **the SOLO of a group** (0.33): the drums, the bass, the melodic ones (taps) | 79 | **NO SOLO** (0.33; a tap) |
| 37 | **SCENES** (0.32.1, SAGGA Remote): the tablet's bank of scenes 0-3 - the eight that channel 14's CC 40-47 are (1-8, 9-16, 17-24, 25-32; a higher value: over the four) | 39 | **SNAPS** (0.32.1): its bank of snapshots, 0 (1-8) or 1 (9-16; a switch's "on" too) - the eight that channel 14's CC 106-113 and 12-19 are |

The two banks are the tablet's own, as its track: choosing one moves nothing on the panel or the grid (a scene or a
snapshot then brought back or stored takes the panel's cursor and bank there, as from anywhere). They start at 1-8 with
the FM-1, and are not saved. (CC 38 is left alone: a Data Entry in MIDI 2.0.)

### What goes back to the hub (0.18)

With **USB PORTS 2**, once the hub has said something on port 2 since the FM-1 started (0.20.8: anything - the grid
bridge's keep-alive comes every second, with or without Launchpads - so the pages follow from the start; before 0.20.8 a
page had to send a command first), the FM-1 sends on its port 2 what the
hub's pages show: when it changes (a few messages a millisecond, with room left for the clock and the notes), and
slowly all of it again (one value every 40 ms: a hub that restarted, a page reopened, catch up within seconds). A page
of RaspiMIDIHub takes a CC that comes in on a cell's channel and number as that cell's value and sends nothing back.
A value the tablet has just moved is left alone for 0.4 s (no fight with the hand); a value the FM-1 did not take (a
LENGTH past the pattern, an OCTAVE on a drum track) comes back corrected after that.

* channel 12: CC 1-10, 12-15, 17-25 (the tablet's track as above), 40-55 (the mutes as meant: MUTE QUEUE's waiting ones
  included, a BREAK's silence not), 56-59 (0.35: THEORY's DENSITY, LISTEN, MUTATE, TENSION, 0-100), 62 / 63 (0.28.1: lanes 7 and 8; nothing for a lane
  with no base), 37 / 39 (0.32.1: the tablet's banks of scenes and snapshots);
* channel 13: CC 33-48 (the patterns: the one queued, else the one playing), 49-64 (the lengths: the one waiting for
  the bar, else the length), 73-75 (0.21: the BREAK's SWAP, ROLLS and SLICES 0-2 of the tablet's track), 92-97 (the tablet's LFO), 101-106 (the tablet's track's lanes), 112 (the tablet's track),
  113 (its MODE), 114-118 (energy 0-127, genre, key, progression, HARMONY); notes 100-115 (the LFOs on / off: note on
  127 / note off);
* channel 14: CC 1 (MORPH), 2 (MORPH TO, the 32 scenes: 0.32.1 - until 0.32 scenes 1-8, nothing past them), 4 / 5 (EVOLVE amount, heat), 6 (QUANTISE), 7-10 (the macros, 64 =
  0: a THROW gliding back moves them), 11 (TRANSPOSE).

0.20.6: four of these come back on **channel 12 CC 33-36** instead: 33 SWING (channel 12 CC 6), 34 QUANTISE (channel 14
CC 6), 35 the pattern of track 6 (channel 13 CC 38), 36 lane 1 (channel 13 CC 101). In MIDI 2.0, CC 6 and 38 are the Data
Entry of an RPN / NRPN and CC 98-101 choose one; RaspiMIDIHub 6 runs its pages as MIDI 2.0 clients where the Pi's kernel
speaks MIDI 2.0, and the kernel then turns the FM-1's CC 6 / 38 / 101 into RPN parts that never reach the page. The
SAGGA pages take channel 12 CC 33-36 as those four cells (so a binding of yours on them still works). QUANTISE goes back
with REMOTE 14 too (0.20.7), the other three with REMOTE 13 + 14. Coming in nothing
changed: the pages, the BeatStep plugin and any controller still send CC 6, 38 and 101.

In RaspiMIDIHub's matrix: the FM-1's port 2 ("Felucca MIDI 2") to the IN of each SAGGA page, beside their OUT to the
FM-1 (tools/raspimidihub/README.md). With one USB port nothing goes back (port 1 goes to the synths).

## Limits you should know

* The pattern written and not played (0.41): the swing, the GROOVE, IN KEY and FOLLOW are the TRACK's - one of each,
  whatever pattern plays. A pattern that waited brings them once, when it first plays; launched again later it
  brings nothing, and the pattern of before, launched again, plays with the feel the track has then (a snapshot
  brings a swing back, not a GROOVE: it never kept it). Steps written by hand, RANDOM, the dice's own rhythms ask
  nothing of the track. On a pattern that does not play the CC target of COOK, RANDOM and DICE CC writes only the
  lanes the track already has a base for. On a BREAK track COOK there moves the CHOP's name (a name: what plays is
  as it was). RELOAD brings a track's settings back from the slot, not its GROOVE.

* THEORY (0.35, 0.39): a part answers ONE group of parts (the hat the kick, not the snare too), the first audible
  track of it; its rules are read in sixteens of a 4/4 bar - in another metre DENSITY ranks the places by the metre
  alone (the one, the beats, their 8ths); a step of a 32nd is never added. A pattern knows the genre it was LOADED
  from (0.40; 0.39: one genre a track): steps written by hand over it, or pasted from a pattern with no genre, leave
  it that genre. MUTATE's drift and LISTEN's answers are not saved, and WRITE
  LIVE does not write LISTEN nor TENSION. The counted genres' rules are their library's habits, not more. TENSION's
  approach notes look one note ahead: under a chord that changes with a LIVE CHORD played later, the note aimed at is
  the one the progression said.
* The metre (0.25): one metre for the whole project (a track in another metre is a track of another length: a
  polymetre); a track exactly one bar long follows the bar back and forth (a track of 14 in 4/4, the bar made 14 and
  then 16 again: 16); the BEATS cell holds nine characters (the line under it and the message have them whole); the
  bar is not on the tablet; an engines' pattern changed by hand does not follow a new metre.
* The polyrhythms (0.25): five and seven in the time of four, no other ratio; EXPO's spans on such a track are those
  of a plain 1/16 track; a 0.24 firmware plays them as 1/16.
* MELODY (0.25): what is strong is decided by the step's place in the track's own loop and by its length, not by its
  velocity; the notes between the beats are not checked against the chord (over a borrowed chord a passing note of
  the key can rub for a 16th); TURING moving the notes comes after it.

* A TAPE note plays its note, velocity and length (with the track's transpose, key, mute, kill, INTENSITY and a positive
  DELAY): no conditions, ratchets, lanes or EXPO on a tape. A TAPE track's steps rest while it is a TAPE and are back
  when it is not. The DELAY of an EXPO span is not applied (spans start on the grid).

* The lengths (0.24): LONGER cannot make a track pass 64 steps and SHORTER cannot halve an odd number of steps (those
  tracks stay as they are, and the screen counts them); a TURING's phrase is its register (16 steps, or the track with
  B on TRACK: 0.25) and NUMERIC a rhythm of one bar, whatever the track's length; a pattern kept whole after a
  shortened loop takes room in the project as any other steps.
* An export blocks the FM-1 for about half a second (stopped only); a file of the library loads only while stopped.
* EVOLVE changes the patterns that were playing when it started.
* The parameter loops always go forward, whatever the track's direction.
* FILTER moves lane 1 of every track (put the synth's cutoff on lane 1); a lane with no base value is not moved.
* The ornaments (HARM, ECHO) share 128 places: when they are full the faintest echo waiting gives way.
* A snapshot keeps which pattern plays, not the pattern's steps.
* The proposals (SEQ + BEAT held, the grid's MOVES view, the remote) take free patterns of the track (8 per track):
  when none is free the oldest proposal is replaced (SEQ + BEAT never takes a pattern written by hand). The trail
  lives in RAM: a power cycle starts it again (SAVE + white 16 before that).
* The remote's scene CCs 40-47 are eight scenes, its snapshot CCs (12-19, 106-113) eight snapshots: the first eight,
  or (0.32.1) the eight of the tablet's banks - channel 12 CC 37 / 39, which need REMOTE 13 + 14. With REMOTE 14 alone:
  scenes 9-32 through CC 28 / 29 or the panel, snapshots 9-16 through the panel or the grid. CC 2 (MORPH TO) reaches
  all 32.
* 0.30: the eight black keys of PERF and the grid's eight scene buttons reach the bank the scene cursor is in (PERF's
  PRESETS, a scene recalled, the song, the remote's CC 28 / 29 move it); the screen says the cursor's scene, not the
  bank. A 0.29 opens a project of 0.30 with its first 16 scenes, 8 snapshots, 64 entries of the song and 1536 tape
  events. A slot holds 32 KB: a project very full of everything may not fit (`TOO BIG FOR A SLOT`: the slot stays as it
  was; an export to the Pi says the same) - take a snapshot or a long tape away.
* The patches need the bridge running on the Pi and the synths connected to the Pi; a synth that cannot send its patch
  over MIDI cannot have it kept.
* A SLIDE lane glides a step at a time (one value per step of the track): smooth enough for a filter sweep, not for a
  pitch bend; an NRPN lane sends its three CCs on every change.
* The eight lanes of a track share the step: a step is 22 bytes, a project about 188 KB of the FM-1's RAM (0.30:
  32 scenes, 16 snapshots, 128 entries, 3072 tape events; 0.28-0.29: 163 KB; sixteen tracks, six lanes and four notes
  were 178 KB).
* A written step holds six notes (0.28: SEL + keys, MIDI REC, the grid, the Pi's editor; EDIT + SEL's knobs set notes
  1-4); a CHORD shape plays up to six, and the arpeggio, the strum and the voicing work on all six: at most six sound
  from a step.
* 0.28: twelve tracks. A project of 0.27 or before keeps its first twelve (its tracks 13-16 are left out); a 0.27 opens
  a project of 0.28 without its notes 5-6 and lanes 7-8. The tablet's commands for tracks 13-16 do nothing; the
  remote's on channel 14 are the four groups since 0.31 (CC 60-63, 76-79, 102-105); the remote's lane knobs reach all
  eight lanes (0.28.1: lanes 7 and 8 on channel 12 CC 62 / 63; with 0.28, lanes 1-6 only).
* 0.28.1: an LFO whose DEST changes keeps a target that kind has: from CC on channel 13-16 to a track's VEL, GATE ...
  the target becomes track 12 (0.28 kept the number: the screen said TRACK 16 and the LFO moved track 1). The grid's
  LFO view lights the track row 1-12 only (0.31: and 13-16, the groups). An LFO on a group (0.31) whose DEST goes to
  CC takes the last channel the same way (14; 16 with two USB ports).
* 0.31: an LFO on a group moves the parameter of each track in it by the same amount, as if it were on each; a group
  is the tracks it has now (a track turned DRUM is with the drums from the next step). A 0.30 that opens the project
  switches that LFO off and puts it on T1.
* 0.11: the Pi's variations and progressions need the grid bridge running (it answers for the hub's folders); without
  it SEQ + ALG stops at the FM-1's last variation and SEQ 4 K2 at its last progression (`PI: NO ANSWER`, then `NO MORE
  <MOOD>` without asking again for a while). A progression has up to 8 chords; one from the Pi takes the DICE/PI slot,
  and DICE PROG writes over it (SEQ + SAVE keeps it on the Pi first).
* 0.11: RETRIG and LEGATO (0.25: and MELODY) move the held notes of a FOLLOW track (long gates, TIE, held notes); an
  arpeggio's notes and a strum keep the chord they began on.
* 0.13: MOTION has 64 cells a macro (4 bars of 16ths): a move between two 16ths is written on the one it falls in. The
  KEYBOARD transposes the key (the IN KEY tracks), as TRANSPOSE does: FREE and DRUM tracks stay. A SLIDE sends CC 65 on
  the track's channel: a synth that ignores CC 65 still gets the legato (most mono synths glide on overlapping notes
  in their legato mode). A CHAIN LIST and the song's scenes are two ways of choosing patterns: a scene that gives the
  track a pattern not in its list switches the list off. The RATE SEQ, TRIG, CHAIN LISTs, MOTION, the KEYBOARD and MIDI
  IN settings are in the project, not in the snapshots.
* No audio: the speaker and the headphone output are silent by design.
* Tested on a computer: the real firmware code in a simulator (timing, MIDI, the screen, the flash, random input under
  AddressSanitizer), the USB descriptors, the bridge and the hub plugins with fake ports; and on a real FM-1 with the
  two Launchpads, two USB ports and an M8 through the link.
