# SAGGA SEQ 0.47.3

(0.47.3, the Pi only - the FM-1's firmware stays 0.47.1: **the Pi's page is shorter, and the pilot follows second thoughts
too**. The boxes of the pilot and of the garden say in a line what they do, and the grid's pads under it; the list of the
seeds opens with a tap; the manual explains. And the last word is yours in the cases 0.47.2 left: a DROP of yours and
another section's pad in the same bar (the DROP came); a DROP taken back out of the queue in a phrase's last bar, at the end
of a DROP (the plan's BREAK was skipped) and in the OUTRO (the piece did not stop); BUILD's pad in the DROP before the last
GROOVE (the piece lost its OUTRO). HUMUS's author measured 0.47.2, confirmed it and found all but the last, with a
correction. Three rows more in the sheet of the hand tests, all done by the machine (120 of 162). Tried in the simulator
with the real firmware and the Pi's real programs, not on the real FM-1, Pi and grid: `sagga-hub-0.47.3.zip` (the FM-1's
package is still `sagga-0.47.1.fwsc`).
0.47.2, the Pi only - the FM-1's firmware stays 0.47.1: **the pads of the pilot's sections always do what they say, and a
DROP you make yourself is the pilot's**. The pilot sent a section's moves only when the section changed, as it thought: so
pad 10 (DROP) made one DROP and no other until another section's pad was tapped, and pad 11 (BREAK) did nothing after a DROP
of yours, or after you had brought the drums back in by hand. Now the pad of a section says it whole, every time. And the
pilot did not know of a DROP made by hand: in the last phrase of a DROP its plan put the BREAK on top of it, and only the
melodic tracks landed; in a BREAK it took it for the BUILD, with the RISER under it. The FM-1 of 0.47.1 says of its DROPs,
and now the pilot reads it: your DROP is the section DROP, as if pad 10 had been tapped, and the plan goes on after it - the
last word is yours, a pad after the DROP, a DROP after a pad, a DROP taken back. HUMUS's author measured 0.47.1 and found
both, with a correction; what the real firmware showed of it is in this one. Three rows more in the sheet of the hand tests,
all done by the machine (117 of 159). Tried in the simulator with the real firmware and the Pi's real programs, not on the
real FM-1, Pi and grid: `sagga-hub-0.47.2.zip` (the FM-1's package is still `sagga-0.47.1.fwsc`).
0.47.1, the FM-1 and the Pi: **with the garden on, the DROP is whole**. A voice of the garden's lives a few phrases, fades
out, rests, comes back; its ends and its rests fell where they fell, on a DROP too. In front of the real firmware, on 72
evenings of ten minutes for each: of 100 of the pilot's DROPs 15 landed with every track in, at full voice, and of 100
made by hand 16 - at every second one a track of the garden's went out right there. Now the garden knows that a DROP lands:
the pilot tells it of its own, and the FM-1 of yours (STATO says a DROP that waits in the queue, or has run: a byte more,
the regista's protocol 7). Who rests comes in, who was to go out stays, nobody comes in small, and the DROP's first phrase
is whole to its end: 100 of 100, both. The FM-1's part: into the DROP you make no rest of the garden's runs and every track
is at full voice, also when you ask for it in the phrase's last bar; and a DROP ends the pilot's section that is on, so
the voices that rested since before its GROOVE come in with it. **On a new set with MUTATE off, or Mutazione at 0, the
garden begins**: its pads stayed red for ever, waiting for a seed that nothing could give. Without the garden nothing
changes; a project opens as it is in both directions. HUMUS's author found the pilot's DROP and the garden that did not
begin, and wrote both corrections. Three rows more in the sheet of the hand tests, all done by the machine (114 of 156).
Tried in the simulator with the real firmware and the Pi's real programs, not on the real FM-1, Pi and grid:
`sagga-hub-0.47.1.zip`, then `sagga-0.47.1.fwsc`.
0.47.0, the FM-1 and the Pi: **things are called by the names everybody uses**. No function changes, the names do.
On the FM-1's screen and on the grid: the MOSSE are the **MOVES** (PERF 3, the grid's view), the grid's REGIA view is
**AUTO**, the profiles PALCO and SEMPLICE are **STAGE** and **SIMPLE**. The pilot's sections are **GROOVE, DROP, BREAK,
BUILD, OUTRO** (ESSENZIALE, PIENO, RESPIRO, TENSIONE, FINE); the garden's rules **AUTO, MUTATE, FREEZE, OUTRO**
(AUTOSEMINA, VENTO, GELA, FINE) and its sliders on the Pi's page **Durata, Mutazione, Incrocio, Altre tracce, Pausa,
Fade, Memoria** (Acqua, Vento, Incrocio, Innesto, Riposo, Respiro, Memoria); the tablet's page Motori is **SAGGA
Engines**. What is left of the break in slices is gone from what one sees: BREAK IN SLICE on the Pi's page, the
tablet's page SAGGA Break (the update takes it out of RaspiMIDIHub), the page 7 of SEQ that was skipped - SEQ counts
seven pages now, THEORY is `SEQ 7/7`; the editor shows its Tape tab only for a project that has a TAPE track. (The
engines of the BREAK and TAPE tracks stay in the firmware: a project made before 0.37 plays as it did.) And two small
errors put right: **Nuovo** on the Pi's page makes the project the FM-1's own NEW PROJECT makes - twelve tracks of 32
steps, each with its instrument on its channel - where it made a blank one of sixteen steps; and the second page of
PERF says `PERF 2/5` where it said `GLO 2/5`. A project opens as it is in both directions; the pilot takes up a piece
it was leading under the old names. Tried in the simulator with the real firmware and the Pi's real programs, not on
the real FM-1, Pi and grid: `sagga-hub-0.47.0.zip`, then `sagga-0.47.0.fwsc`.
0.46.4, the Pi only - the FM-1's firmware stays 0.46.3: **every frame of the Pi's reaches the FM-1**. The FM-1 holds
ONE SysEx frame for its main loop: a frame that comes whole while the one before still waits there is not taken, and
only counted. The Pi's regista, its pilot and its garden sent their frames back to back, and the test simulator took
them all - so nothing showed until 0.46.3 ran on the real FM-1, the first run of the pilot and the garden on the
hardware: the pilot's ENERGIA lost after a FILL and a SEZIONE (the BREAK did not empty in five phrases of six, the
OUTRO did not go to zero in three of four), once two of the three moves that begin a piece, the garden's red pad every
time, a voice of the garden's that did not wither twice in twenty-six sessions. The garden's patterns and moves, the
notes and the clock were never lost. Now every frame of the regista's goes out ONE AT A TIME (tools/sagga_grid_bridge.py,
OneAtATime): the next when the FM-1 has answered the one before - a MOSSA its ESITO, a LEGGI its PATTERN, a piece of a
pattern its 34, a FRASE its RISPOSTA - or, after the ones it does not answer (REGIA LED, VIGORE), 25 ms later; a MOSSA
nobody answers in 0.3 s is sent again, three times in all. The test simulator holds one frame at a time as the FM-1
does (tests/host.c, HOST_SXSLOT), and with the Pi of 0.46.3 it now loses them as the FM-1 did. The banco reads the
FM-1's own count of the frames it did not take at the end of every session (PRESI in the log and the report), sends
its own frames in the regista's turn, collects no garbage while a session plays and writes down the moments it stood
still itself - the two rows on the clock (0.44/12, 0.45/12) called the clock stumbling where it was the test's own
probes and the test program's own pauses. Two rows more in the sheet of the hand tests, both done by the machine (111
of 148): the pilot's frames all arrive (the BREAK's energy 40, the OUTRO's 0), the garden's too. The plans still want
the FM-1 at 0.46.3. Tried in the simulator with the real firmware and the Pi's real programs; then, on 24 December,
by the banco on the real FM-1 with the Pi at 0.46.4: 48 rows of 48 a posto (37 of 46 the day before, with the Pi at
0.46.3), every one of the Pi's 1469 frames taken (the pilot's, the garden's, the lights, the Pi's patterns), no move
sent again, the FM-1's state the simulator's at all 458 probes and its 53364 notes the simulator's in pitch and
velocity. By hand and ear it is still to try:
`sagga-hub-0.46.4.zip` (the FM-1's package is still `sagga-0.46.3.fwsc`).
0.46.3, the FM-1 and the Pi: **the phrase that ends at the stop is in the journey**. STOP AT THE END OF THE BAR - the
hand's (FX + black 10, the grid, the tablet) and the pilot's at the end of its OUTRO - stops the FM-1 on the bar line,
before the line's own work. When that line was a phrase's boundary, the phrase that had just been heard whole was
never written in the journey's trail: SAVE + white 16 after a piece of the pilot's saved the song WITHOUT the phrase
of its OUTRO - the song ended on the phrase before - and the journey's memory did not count it. Now it is in the
trail as it was heard (`SET SAVED: 6 SCENES AND THE SONG` where it said 5; the song's last section is the OUTRO's,
the melodic tracks alone). A stop inside a phrase is as it was: that phrase is not the journey's. So is everything
else: BACK while stopped there goes to the phrase before the one that ended, and that one is forgotten; what was
queued for that boundary still waits for the next PLAY; a CONTINUE does not write the phrase twice; the grid's trail
shows the phrases it showed. One thing does change with it: after a PLAY, a BACK at the end of the first phrase
brings back the phrase the stop had ended (it used to be the one before it) - that phrase is one of the journey's now.
Four rows more in the sheet of the hand tests, all done by the machine (109 of 146): the pilot's OUTRO in the song, in
"il banco"; the hand's stop on a phrase's line and inside a phrase, and BACK after it, in "l'FM-1 completo". The
plans of 0.46.3 want the FM-1 at 0.46.3. Everything of 0.46.2 is in it. Tried in the simulator with the real firmware
and the Pi's real programs, not on the real FM-1, Pi and grid: `sagga-0.46.3.fwsc` and `sagga-hub-0.46.3.zip`.
0.46.2, the Pi only - the FM-1's firmware stayed 0.46.1: **the hand tests done by the machine**. The sheet of the hand
tests has 142 rows, and until now a person did each with the FM-1 in front. 105 of them are now WRITTEN SESSIONS in
the two plans the Pi's page already runs (tests/sagga_foglio.py): the row's gestures as the test's events, and what
must be seen afterwards as data in the plan - the screen's message, the FM-1's state, the notes laid on the FM-1's
own clock, the grid's lights, what the Pi's page would show. tools/hwtest/sagga_righe.py looks at them on the Pi as
each session ends, and the log and the report say every row: a posto, NON a posto with what was seen, non fatta. The
rows of the panel, the grid and the tablet (0.33-0.41) are in "l'FM-1 completo"; those of the pilot, the garden and
the Pi's patterns (0.42-0.46.1) in "il banco", which now runs the bridge's own regista with the pilot, the garden's
worker and the pattern library inside the round - in a folder of its own: the player's humus and settings are never
touched - and does what a person does on the Pi's page. The garden's dice begin from a number in the plan, so a
session finds the same garden every time, and the plan carries that garden's print: a garden that went another way
on the Pi is said beside its rows. Every row was tried twice in the simulator: with its gestures it is a posto, and
without its own gesture it is not. The page has "solo le righe del foglio" and says each choice's minutes, read from
the plan. To try the Pi's runner against the real firmware without an FM-1 the test simulator can be played live, a
command at a time (tests/host.c HOST_LIVE, tests/sagga_vivo.py). And the rows found a defect: a pattern of the
garden's that the player sent back with BACK - or by launching the pattern before it - was, about one time in
seven, taken for the garden's own return (the mind had just thought of bringing that very pattern back when it heard
it was there): what was refused became a seed of the humus and was not remembered as refused. A return is the
garden's doing once it is in the journey's queue. Tried in the simulator with the real firmware and the Pi's real
programs, not on the real FM-1, Pi and grid: `sagga-hub-0.46.2.zip`.
0.46.1, the FM-1 and the Pi: **corrections to the pilot and the garden**, found while the sheet of the hand tests
was written and tried in the simulator. A BACK brings the whole phrase back even when the garden had its next
pattern in the queue for that boundary (the way back wins over the Pi's own moves that come after it). The pilot
gives the energy back: the FM-1 keeps the one the player had before the pilot's sections set it, and returns it when
the pilot has done - it stayed at 0 after an OUTRO. A bridge that is started again (the page's "Riavvia il grid", a
Launchpad's cable) asks the FM-1 for its STATO and its TRACCE, and the garden takes its tracks and its rules up
again: until now the second bridge was told nothing until a track changed, and its garden stood still. On a full
track the old patterns are left to grow old, so the journey's memory does give their places up with a low water or
a long memory too (a hat alone, the water at 0, twelve half-hour evenings measured: the longest wait with nothing
new was 13 minutes at the median and 24 at worst in 0.46.0, and is under 3 minutes now). The FM-1 says when the
music stops. A project saved while the pilot or the garden holds tracks out and has the energy is written as the
player has it - their energy, those tracks in: it used to come back, another day, with tracks out that nobody
brought back. The humus stays until the player ends the set (the page's Set nuovo): the six hours after which a new
set began by itself could not be measured by a Pi with no clock of its own - on one whose clock starts again at
every power-on each power-on was a new set - and the seeds' times now move back with such a clock, so that this
evening's seeds are the newest. One OUTRO when the pilot leads: the garden's OUTRO pad asks for the pilot's OUTRO (its
own OUTRO was undone by the pilot's next sections and its DROP), and the garden holds still while the piece ends.
The regista's protocol 6. Tried in the simulator with the real firmware and the Pi's real programs,
not on the real FM-1, Pi and grid: `sagga-0.46.1.fwsc` and `sagga-hub-0.46.1.zip`.
0.46.0, the FM-1 and the Pi: **the journey's memory**. A project holds eight patterns a track, and a garden that
wrote only where nothing of the evening was stopped inventing at its seventh birth on a track - twenty minutes into
an evening, five with phrases of four bars - and brought back what the track had. Now a full track goes on being
written: the new pattern takes the place of one the garden made - never the player's, never one that plays or waits
in the queue, never one a scene of the project plays, never one the last phrases heard (how many: the page's Memoria
slider, 32 as it comes) - the one heard longest ago, and the FM-1's trail forgets the phrases that had it, so BACK
and SAVE THE SET go on meaning what was heard (0.44's RICICLA, which this replaces, left the trail with newer
patterns in its older phrases). Measured over simulated evenings: new patterns to the end of the hour on every track
(the last one came at minute 16 to 43), a trail of 33 phrases or more. The regista's protocol 5: a sowing says how
many phrases stay whole, STATO how many the trail holds. Tried in the simulator with the real firmware - a track
that fills and goes on, the trail true phrase by phrase, SAVE THE SET - and not on the real FM-1, Pi and grid.
0.45.1, the Pi alone - the FM-1 stayed at 0.45.0: **the end that is heard coming happens**. In 0.45.0, with many
tracks given to the garden, a voice withered along a phrase and then did not go: at the boundary the ones that came
in were counted first and the two moves were taken; it came up again, and withered again - 37 in 100 with eleven
tracks. HUMUS's author found it and measured it over simulated evenings, and sent the correction: an end is booked a
phrase ahead and only where the boundary has room, and the booked ends go first of all. Taken in, and completed for
what their bench does not have: under a section of the pilot's that keeps a group out the voices that wait take
nobody's place, with `respiro` at 0 a voice that rests is booked as well, a voice back from where it was not heard
blooms again. Measured again here: none in vain with eleven, five and two tracks, with phrases of sixteen and of four
bars. Not tried on the real FM-1, Pi and grid: `sagga-hub-0.45.1.zip`, with `sagga-0.45.0.fwsc`.
0.45.0, the FM-1 and the Pi: **the garden's manners and the life of a voice** - an answer of HUMUS's author to 0.44,
measured over simulated evenings, taken in. The garden's wind keeps the backbone of a pattern (the full hits on the
beat and the "and", as THEORY's MUTATE does), every track keeps a line of its own, a birth must be heard or a pattern
the track has comes back, what BACK sends back does not come again, at most two tracks move at a boundary. And a
voice has a life with a shape: it comes in small and grows, withers, goes out and rests, and the next one wakes - by
what the track is in the band (the kick and the basses never rest; leads are born and die). For that the FM-1 gained
the regista's protocol 4: the vigour of a track (its own share of the journey's energy, ordered phrase by phrase, in
the trail), RIPOSO (an OUT the pilot's DROP and sections leave asleep), PROPONI (the journey's own proposal for a
track's role: on an empty project the garden lets a piece be born from silence, by the genre's ladder). Six sliders
on the hub's page play the climate. Tried in the simulator with the real firmware - voices that grow, rest and wake
for sixteen phrases, a piece born from an empty project, the pilot's sections over resting voices - and not on the
real FM-1, Pi and grid; the thresholds were chosen without ears: `sagga-0.45.0.fwsc` and `sagga-hub-0.45.0.zip`.
0.44.0, the FM-1 and the Pi: **the humus of the set** - what ends in the set feeds what is born in it. Every pattern
that sounded and then ended (another took its place, its track went out, a hand wrote over it) is a seed; on the
tracks given to the garden a new pattern is born from those seeds as a proposal of the journey, brought in by a SWAP
in the queue at the phrase's boundary - in the trail, under BACK, in SAVE THE SET - and never written over what
the player wrote or over what played: a track with no free pattern left gets nothing new, the patterns it has come
back, and the evening stays whole in the project. The pilot leads with the journey's moves too (no REMOTE to set; a
track the hands took out stays out through its sections). For both the FM-1 gained the regista's protocol 3: what
every track plays, a pattern read while it plays, a pattern taken as a proposal where the FM-1 chooses, moves queued.
Two old mistakes of the Pi's patterns found on the way are gone (0.41: one written over a pattern that waited to be
heard; 0.36: one sent anew after a sending that stopped at its first piece). Tried in the simulator with the real
firmware - a whole evening of 72 bars with the garden, up to SAVE THE SET - and not on the real FM-1, Pi and grid:
`sagga-0.44.0.fwsc` and `sagga-hub-0.44.0.zip`. 0.43.0, the FM-1 and the Pi: the regista's wider phrase (one on every
track at the same bar line, chords, notes up to 64 steps, not on UNDO if asked), two rows of rules in the grid's
AUTO view, and a garden that grew HUMUS's own engine over the pattern that played - the one 0.44 replaced:
`sagga-0.43.0.fwsc` and `sagga-hub-0.43.0.zip`. 0.42.0, the Pi alone: **the pilot** - the grid's bridge leads the form
of a piece by itself, phrase after phrase, for the minutes chosen (GROOVE, DROP, BREAK, BUILD, OUTRO), then
through the FM-1's remote, since 0.44 through the journey's moves; off until the hub's page turns it on, steered from
the grid's AUTO view: `sagga-hub-0.42.0.zip`. 0.41.1, the FM-1 and the Pi: **a frame from the Pi no longer falls between two looks of the main loop** - it looked
twice at the USB's flag to say whose a received SysEx frame was, and one that came in between the two looks went to the
updater, which let it go, counted nowhere. Found from 0.41.0's two runs on the real FM-1 (73 sessions, the FM-1 does
what the simulator does): the PC test's BOOT was once received by the FM-1's USB and never handled, and the session
after it ran on a machine that had not restarted - this is the one path found that does it, likely and not proven, and
0.41.1 is not tried on the real FM-1. The test's runners now see an FM-1 that did not restart and send the BOOT again,
and the comparison does such a session of an older collection again from where the one before had ended:
`sagga-0.41.1.fwsc` and `sagga-hub-0.41.1.zip`. 0.41.0, the FM-1 and the Pi: **what is written where the track does not play is not heard** - a part loaded into a
pattern its track does not play (SEL + PRESETS, then BEAT, KIT, BAND, one of the Pi's, the dice) writes its steps and
waits: the track keeps its swing, its GROOVE, IN KEY and FOLLOW, its instrument and its source until that pattern comes
to play, and takes what the load asked then, once (0.36-0.40: at the load, under the pattern that played); COOK,
RANDOM and the dice there write steps only; COOK and GENRE LIVE go on from what the pattern itself was loaded as; TEMP
and the dice's BACK bring the GROOVE back too: `sagga-0.41.0.fwsc` and `sagga-hub-0.41.0.zip`. 0.40.0, the FM-1 and
the Pi: **the review ended, and PROG taken away** - SEQ + white 11 and the BEAT list's PROG are gone
(the HARMONY on and a part of chords loaded do what it did; a project that used it opens as it is); every pattern
keeps the genre it was loaded from, so THEORY bends the pattern that plays by its own genre and not by the track's
last load; a pattern loaded where its track does not play brings the harmony's genre when it comes to play; GLO 5's
line fits the screen; the dice's seventeenth roll and the name of a chord shape there is not put right:
`sagga-0.40.0.fwsc` and `sagga-hub-0.40.0.zip`. 0.39.0, the FM-1 and the Pi: **a review of 0.35-0.38, and THEORY made over** - its four knobs do the same thing in
every bar now, no dice; each track is bent by the rules of the genre its part was loaded from, so the genre knob only
browses (it changed what every track played); the four are on GLO 5 too; and the harmony's genre follows a pattern
loaded only on a track that leads it, of its own a track of chords (ARP 3, SEL + K4): `sagga-0.39.0.fwsc` and
`sagga-hub-0.39.0.zip`. 0.38.0, the FM-1 and the Pi: **two genres for the live, DUB and HYPERPOP, in the places of EXPERIMENT and ELECTRO** -
DUB is genre 11 (the one drop, the skank, the bass that walks, the cascara, the melodica; the grid's page 1 pad 12, lit
again), HYPERPOP genre 12 (the 808 that slides, the snare's rolls, the bells' arpeggios, the hooks; page 2 pad 1); the
roles of the tracks, the set and every gesture as they were. ELECTRO's best bass lines went into BAILE FUNK's and
PHONK's SUB, its arpeggios into TECHNO's ARP; the patterns you kept on the Pi in EXPERIMENT go to FOOTWORK, in ELECTRO to
TECHNO. 0.37.2 (the Pi alone) brought the live's vocabulary, 50
patterns written by hand for the set, first among the Pi's patterns. 0.37.1 kept the message line's text. 0.37.0,
the FM-1 and the Pi: **TAPE and BREAK off the panel** - the modes are FREE, IN KEY, DRUM; old TAPE and BREAK tracks
still play -, **RISER, DROP, ENERGY, FILL and the MIDI FX ROLL made over** - a snare roll that speeds up, the kick and
the bass resting before the one, a charge that does not clutter -, and **BEAT and COOK go on into the Pi's patterns**.
0.36 wrote a pattern while the track plays another, and sent the editor's patterns into the
project the FM-1 plays. 0.35 made THEORY again - four knobs (SEQ's last page: SEQ 7 since 0.47) bend every part while it plays: DENSITY, LISTEN, MUTATE, TENSION. 0.34.2 was the Pi
alone - the six SAGGA pages of RaspiMIDIHub drawn WIDE, for a tablet held sideways. 0.32.2
and 0.32.3 changed only the Pi; 0.32.4 and 0.32.5 only the live effects: FIGO on norns (0.32.4), and on the Gills
VARIAZIONI, FIGO and SCENA in one object, alone or beside Microcosm or Chroma Console (0.32.5).)

![SAGGA SEQ on the FM-1's screen](docs/screen.png)

SAGGA SEQ turns the M-VAVE FM-1 into a MIDI-only performance sequencer: 12 tracks on 16 MIDI channels (0.28: chords of
six notes a step, eight CC lanes a track), 8 patterns of up to 64 steps per track (0.24: the length is the track's - a pattern goes round again in a longer track, a length changed while it plays lands on the bar line), a bar in any metre and tracks in five or seven against four (0.25: 7/8, 5/4, 15/16 ...; the polyrhythms' steps played between the clock's ticks; 0.26: the engines make a part IN that bar, a click on its beats, the scenes bring their metre; 0.27: the profile SIMPLE hides the lab's pages), 32 scenes, 16 snapshots, a song of 128 entries (0.30), the tracks in four groups - drums, bass, melodic, all - on the keys and pads that were tracks 13-16 (0.31), every key and pad with a job (0.32: a step's force and place, the lanes' ramps and tools, the LFOs copied, the Pi's setlist on the panel, the MASTER knob on the ENERGY), 16 LFOs, 16 keys, a library of 22 genres (0.29: BALANI is new, four went into others; 0.38: DUB and HYPERPOP in EXPERIMENT's and ELECTRO's places; a band of 8 to 11 parts each, 12
variations a part in order of likeness, notes of their own length; 0.34: every variation a phrase of two bars), THEORY (0.35: four knobs that bend
every part while it plays, by its genre's rules - thinner or fuller, parts that answer each other, a drift that comes home, notes nearer the chord or
farther; 0.23-0.34: engines that MADE a band from a seed), live Euclidean rhythms and four algorithm slots per
track, a harmony that the tracks follow (the genre's progressions or yours, on any root, with lengths in 16ths, pushes,
the genres' harmonic rhythms and ten moods; more of them, and more variations, kept by the Pi), chords and arpeggios from one note, eleven MIDI effects in a chain on every track, in the order you choose (velocity curve, octave, harmony, echo, chance, random, note filter, gate, glitch; 0.29: roll, accent), envelopes and a MOD MATRIX, eight CC lanes with slides and NRPN, tools that wait for the bar or repeat
every so many, EXPO curves, the journey (every set cut into phrases; the MOVES, PERF's third page,
queue moves for the phrase, the bar or the beat, and what you played becomes a song), TAKE and THROWS, every knob also set from the keys (PICK, from the grid too), the buttons' pages as windows a tap
opens (no button to hold), and a 16 x 8 grid made of two Launchpads through a Raspberry Pi that follows the FM-1's page,
with five controller pages for the Pi's RaspiMIDIHub (and a BeatStep Pro as knobs and pads): the tablet works on a track
of its own, and the FM-1 sends its values back to it.

**MIDI only.** SAGGA SEQ makes no sound: the FM-1's speaker and headphone output stay silent. It plays your synths
over USB MIDI (and listens on the TRS input). It cannot read the projects or samples of other FM-1 firmwares.

## Install

* **In the browser:** [The Firmware Hub](https://thefirmwarehub.com) (Chrome or Edge, FM-1 on USB): one click, and one
  click back to the official firmware or any other.
* **From the Pi:** the hub's page (port 8090), FIRMWARE: upload `sagga-X.fwsc`, Installa. The whole set (the FM-1, the
  Pi, the grid), the first time and every update: [docs/INSTALLA.md](docs/INSTALLA.md) (Italian).
* **From a computer:** download `sagga-X.fwsc` (the `pacchetti` branch has the newest) and run
  `python3 tools/fm1_install.py sagga-X.fwsc` (Python 3 and `mido` + `python-rtmidi`).
* To leave SAGGA SEQ, install another firmware the same way. If anything goes wrong, hold **OCT-** while switching
  the FM-1 on: the USB rescue always takes a new firmware.

The package identity is `FM-1_9` + (50 + the minor version): 0.9 is `FM-1_959`, 0.10 is `FM-1_960`, 0.11 is `FM-1_961`, 0.12 is `FM-1_962` ... 0.18 and 0.18.1 are `FM-1_968`, 0.19 is `FM-1_969`, 0.20 is `FM-1_970`, 0.21 is `FM-1_971`, 0.22 is `FM-1_972`, 0.23, 0.23.1 and 0.23.2 are `FM-1_973`, 0.24 is `FM-1_974`, 0.25 is `FM-1_975`, 0.26 is `FM-1_976`, 0.27 is `FM-1_977`, 0.28 and 0.28.1 are `FM-1_978`, 0.29 is `FM-1_979`, 0.30 is `FM-1_980`, 0.31 is `FM-1_981`, 0.32, 0.32.1 and 0.32.6 are `FM-1_982`, 0.33 is `FM-1_983`, 0.34 and 0.34.1 are `FM-1_984`, 0.35 is `FM-1_985`, 0.36 is `FM-1_986`, 0.37 is `FM-1_987`, 0.38 is `FM-1_988`, 0.39 is `FM-1_989`, 0.40 is `FM-1_990`, 0.41 and 0.41.1 are `FM-1_991`, 0.43 is `FM-1_993` (0.42 was the Pi's alone), 0.44 is `FM-1_994`, 0.45 is `FM-1_995` (0.45.1 was the Pi's alone), 0.46, 0.46.1 and 0.46.3 are `FM-1_996` (0.46.2 and 0.46.4 were the Pi's alone), 0.47 and 0.47.1 are `FM-1_997`.

## Docs

* [docs/SAGGA-SEQ.md](docs/SAGGA-SEQ.md): the reference (every control, the SysEx, the remote's CCs).
* [docs/SAGGA-GRID.md](docs/SAGGA-GRID.md): the grid, the bridge on the Pi, the snapshot patches. Its legend, to
  leaf through or print: [docs/SAGGA-GRID-LEGENDA.pdf](docs/SAGGA-GRID-LEGENDA.pdf) - the 32 buttons and every view on
  a page of its own (Italian).
* [docs/INSTALLA.md](docs/INSTALLA.md): install and update the three parts, the FM-1, the Pi and the grid (Italian).
* [RELEASE-NOTES-0.47.3.md](RELEASE-NOTES-0.47.3.md): what changed in this version (Italian) - **the Pi alone** (the FM-1 stays at 0.47.1): THE PI'S PAGE IS SHORTER (the pilot's box and the garden's say what they do in a line; the seeds' list opens with a tap) and THE PILOT FOLLOWS SECOND THOUGHTS: a DROP and another section's pad in the same bar, a DROP taken back at the last moment, BUILD's pad near the end. Three rows more of the sheet, done by the machine (120 of 162).
* [docs/storia/RELEASE-NOTES-0.47.2.md](docs/storia/RELEASE-NOTES-0.47.2.md): 0.47.2 (Italian) - **the Pi alone** (the FM-1 stayed at 0.47.1): THE PADS OF THE PILOT'S SECTIONS ALWAYS DO WHAT THEY SAY - DROP twice is two DROPs, BREAK takes the drums and the bass out also after a DROP of yours or after your hands brought them back - and YOUR DROP IS THE PILOT'S: no BREAK on top of it, no RISER under it, the plan goes on after it. Three rows more of the sheet, done by the machine (117 of 159).
* [docs/storia/RELEASE-NOTES-0.47.1.md](docs/storia/RELEASE-NOTES-0.47.1.md): 0.47.1 (Italian) - **the FM-1 and the Pi**: THE DROP IS WHOLE with the garden on, the pilot's and yours - who rests comes in, nobody goes out, everybody at full voice for its whole first phrase (it was so 15 times in 100); a DROP ends the section that is on; the garden begins on a new set with MUTATE off. The regista's protocol 7. Three rows more of the sheet, done by the machine (114 of 156).
* [docs/storia/RELEASE-NOTES-0.47.0.md](docs/storia/RELEASE-NOTES-0.47.0.md): 0.47.0 (Italian) - **the FM-1 and the Pi**: THE NAMES EVERYBODY USES (MOVES, AUTO, STAGE, SIMPLE; the pilot's GROOVE, DROP, BREAK, BUILD, OUTRO; the garden's sliders and rules; SAGGA Engines), the break in slices gone from the Pi's page, the tablet and SEQ's pages, Nuovo that makes the FM-1's own new project, `PERF 2/5`.
* [docs/storia/RELEASE-NOTES-0.46.4.md](docs/storia/RELEASE-NOTES-0.46.4.md): 0.46.4 (Italian) - **the Pi alone** (the FM-1 stays at 0.46.3): EVERY FRAME OF THE PI'S REACHES THE FM-1. The FM-1 holds one SysEx frame at a time and drops one that comes while it waits; the regista, the pilot and the garden sent theirs back to back (on the real FM-1: the pilot's energy lost in the BREAK and the OUTRO, the garden's red pad, a voice that did not wither). Now they go out one at a time, the next at the FM-1's answer; the simulator holds one frame as the FM-1 does; the banco counts the frames the FM-1 did not take and no longer takes its own pauses for the clock's. Two rows more of the sheet, done by the machine (111 of 148).
* [docs/storia/RELEASE-NOTES-0.46.3.md](docs/storia/RELEASE-NOTES-0.46.3.md): 0.46.3 (Italian) - **the FM-1 and the Pi**: THE PHRASE THAT ENDS AT THE STOP IS IN THE JOURNEY. STOP AT THE END OF THE BAR on a phrase's boundary (the hand's, the pilot's at the end of OUTRO) used to leave the phrase just heard out of the trail: SAVE + white 16 saved a piloted piece without its OUTRO. Now the phrase is in the trail, in the saved song and in the journey's memory; a stop inside a phrase, BACK while stopped, the queue and CONTINUE are as they were. Four rows more of the sheet, done by the machine (109 of 146).
* [docs/storia/RELEASE-NOTES-0.46.2.md](docs/storia/RELEASE-NOTES-0.46.2.md): 0.46.2 (Italian) - **the Pi alone** (the FM-1 stayed at 0.46.1): THE HAND TESTS DONE BY THE MACHINE. 105 of the sheet's 142 rows as written sessions in the two plans of the Pi's page, each said a posto, NON a posto or non fatta; the pilot, the garden and the Pi's patterns run inside the banco; a correction to the garden (a pattern sent back was sometimes taken for the garden's own return).
* [docs/storia/RELEASE-NOTES-0.46.1.md](docs/storia/RELEASE-NOTES-0.46.1.md): 0.46.1 (Italian) - **the FM-1 and the Pi**: corrections to the pilot and the garden. BACK brings the whole phrase back with the garden on; the pilot gives the energy back; a bridge started again is told the FM-1's tracks and the garden keeps its own; a full track goes on being written with a low water; the stop is said to the Pi; a save keeps the journey as the player has it, not as the Pi holds it; the humus stays until Set nuovo; one OUTRO when the pilot leads. The regista's protocol 6.
* [docs/storia/RELEASE-NOTES-0.46.0.md](docs/storia/RELEASE-NOTES-0.46.0.md): 0.46.0 (Italian) - **the FM-1 and the Pi**: THE JOURNEY'S MEMORY. Eight patterns a track: the garden used to stop inventing when a track was full. Now the new pattern takes the place of the garden's own heard longest ago - never the player's, never one a scene plays, never one of the last phrases (the page's Memoria slider) - and the trail forgets the phrases that had it: what BACK and SAVE THE SET give back is what was heard. The regista's protocol 5. Tested in the simulator with the real firmware; not tried on the real FM-1, Pi and grid.
* [docs/storia/RELEASE-NOTES-0.45.1.md](docs/storia/RELEASE-NOTES-0.45.1.md): 0.45.1 (Italian) - **the Pi alone** (the FM-1 stayed at 0.45.0): THE END THAT IS HEARD COMING HAPPENS. A correction from HUMUS's author, measured on 0.45.0: with many tracks in the garden a voice withered along a phrase and did not go (37 in 100 with eleven tracks) - at a boundary the ones that came in were counted first. Now an end is booked a phrase ahead, only where the boundary has room, and the booked ends go first. Checked here with a bench of our own (the numbers agree), taken in and completed: under a section of the pilot's the voices the FM-1 refuses take nobody's place, with `respiro` at 0 a voice that rests is booked as well, a booked end is never turned away, a voice back from where it was not heard blooms again. A new co-simulation with the real firmware reads it on the FM-1's own trail (seven tracks, twenty phrases: 10 of 23 in vain with 0.45.0's mind, none of 14 now). Not tried on the real FM-1, Pi and grid.
* [docs/storia/RELEASE-NOTES-0.45.0.md](docs/storia/RELEASE-NOTES-0.45.0.md): 0.45.0 (Italian) - **the FM-1 and the Pi**: THE GARDEN'S MANNERS AND THE LIFE OF A VOICE. A proposal from HUMUS's author in answer to 0.44, with its measures (the wind broke the backbone, tracks swapped jobs, everything changed together, BACK taught nothing, OUTRO was long and random), checked here with a harness of our own and taken in: its first step as a patch (the backbone, a line a track, lives by role, OUTRO by role, the climate's command), corrected where it made the children near-copies (a birth is heard: `semi.udibile`) and where BACK was too hard on the player's own patterns; its second and third steps written here - the firmware's protocol 4 (the vigour of a track: `vg_vig_*`, SysEx 5B, in the trail; RIPOSO; PROPONI; the genre's ladder in STATO) and the garden's life of a voice (habits by role, rests, the canopy, growth and withering, proposals on an empty project), the climate's six sliders on the hub's page. Tried in the simulator (six co-simulations with the real firmware), not on the real FM-1.
* [docs/storia/RELEASE-NOTES-0.44.0.md](docs/storia/RELEASE-NOTES-0.44.0.md): 0.44.0 (Italian) - **the FM-1 and the Pi**: THE HUMUS OF THE SET. A review of the union of HUMUS and SAGGA: 0.43's garden grew HUMUS's own material, wrote it over the pattern that played and stayed outside UNDO and the journey's trail. Made over: the seeds are the player's own patterns that ended in the set, a new pattern is born from them as a proposal of the journey (`tools/giardino/`: `semi.py`, `giardino.py`; HUMUS's engine is gone from the tree) and comes in by a SWAP in the queue; nothing is written over what the player wrote or over what played, and a full track gets its own patterns back. The pilot on the journey's moves. The FM-1: the regista's protocol 3 (SysEx 56-5A, 33 with P 126 / 127). Two fixes to the Pi's patterns (0.41, 0.36). What was tried and what was not.
* [docs/storia/RELEASE-NOTES-0.43.0.md](docs/storia/RELEASE-NOTES-0.43.0.md): 0.43.0 (Italian) - **the FM-1 and the Pi**: the wider phrase (FRASE on every track, chords, long notes, not on UNDO), two rows of rules in the AUTO view, and the first garden - HUMUS's engine on SAGGA's tracks, the one 0.44 replaced.
* [docs/storia/RELEASE-NOTES-0.42.0.md](docs/storia/RELEASE-NOTES-0.42.0.md): 0.42.0 (Italian) - **the Pi alone** (the FM-1 stays at 0.41.1): THE PILOT - a regista in the grid's bridge (`tools/sagga_pilota.py`) that leads the form of a piece for 5 to 60 minutes, HUMUS's arc of sections (GROOVE: the drums and the bass; DROP: everything, with a DROP; BREAK: the melodic tracks; BUILD: the drums and the melodic tracks, with a RISER; OUTRO: the melodic tracks, and the transport stops), made of the FM-1's own remote: the groups' solos timed 40 ms before the phrase, the moves and the energy at its last bar. Off until the hub's page turns it on (IL PILOTA: `pilota.txt`); the AUTO view's row 1 starts it, sets the minutes, asks for a section; kept across a restart of the bridge; an error of its own never ends the bridge. Tried in the simulator with the real firmware, not on the real FM-1, Pi and grid; a hand test of ten minutes.
* [docs/storia/RELEASE-NOTES-0.41.1.md](docs/storia/RELEASE-NOTES-0.41.1.md): 0.41.1 (Italian) - **the FM-1 and the Pi**: 0.41.0 on the real FM-1 (the banco and the whole FM-1's plan, 73 sessions: it does what the simulator does; the half of 0.41 that no session came to - a pattern that waited coming to play - is left to try by hand). One fix, found from those runs and not tried on the real FM-1: a SysEx frame from the Pi could be lost inside the FM-1 (the main loop's two looks at the USB's flag, the updater taking what came between them: `firmware/src/frame_poll.h`; `tests/sagga_frame_poll.c` does both ways with the USB's and the updater's own code and the interrupt at every moment); the Pi's and the PC's runners see an FM-1 that did not restart and send the BOOT (and the CLOSE) again; the comparison knows a session that began without a restart and does it again from where the one before had ended (RIAVVIO).
* [docs/storia/RELEASE-NOTES-0.41.0.md](docs/storia/RELEASE-NOTES-0.41.0.md): 0.41.0 (Italian) - **the FM-1 and the Pi**: what is written where the track does not play is not heard. A part loaded into a pattern its track does not play waits there with what it asks of the track - swing, GROOVE, IN KEY and FOLLOW, the instrument, the source, the harmony's genre - until the pattern comes to play (a new chunk of the project's file, which 0.40 skips); the tools and the dice there write steps only; COOK and GENRE LIVE from the pattern's own source; TEMP and the dice's BACK with the GROOVE; the dice and a pattern written elsewhere.
* [docs/storia/RELEASE-NOTES-0.40.0.md](docs/storia/RELEASE-NOTES-0.40.0.md): 0.40.0 (Italian) - **the FM-1 and the Pi**: the review of what 0.35-0.38 brought, ended (the rest of the firmware, the Pi's side, the Zynthian's package). PROG taken away (white 11, the BEAT list); every pattern its genre for THEORY (a new chunk of the project's file, which 0.39 skips); the harmony's genre when the pattern loaded is heard; GLO 5's line; the dice past sixteen rolls; a chord shape there is not.
* [docs/storia/RELEASE-NOTES-0.39.0.md](docs/storia/RELEASE-NOTES-0.39.0.md): 0.39.0 (Italian) - **the FM-1 and the Pi**: a review of what 0.35-0.38 brought. THEORY's four knobs made over (the same in every bar, no dice: DENSITY's order by the place in the bar, LISTEN's answers an eighth after, MUTATE's changes a player's, TENSION that keeps a bass's root), each track bent by the genre its part came from (a bug: the genre knob changed what played), the four on GLO 5, the tracks that lead the harmony's genre (ARP 3, SEL + K4), and why PROG stays.
* [docs/storia/RELEASE-NOTES-0.38.0.md](docs/storia/RELEASE-NOTES-0.38.0.md): 0.38.0 (Italian) - **the FM-1 and the Pi**: DUB (genre 11, in EXPERIMENT's place: a genre to choose again - the grid's page 1 pad 12 lit) and HYPERPOP (genre 12, in ELECTRO's place), each with its band of eleven parts, its progressions (the Pi's too), its GROOVE, its BREAK, THEORY's rules counted from its library and its ladder for the journey; DUB's kick may leave the one (the one drop). ELECTRO's best bass lines in BAILE FUNK's SUB (#8, #9) and PHONK's (#7, #12), its arpeggios in TECHNO's ARP (#3, #4). On the Pi, yours of EXPERIMENT go to FOOTWORK, of ELECTRO to TECHNO; a project in EXPERIMENT opens in DUB, one in ELECTRO in HYPERPOP. And what is left.
* [docs/storia/RELEASE-NOTES-0.37.2.md](docs/storia/RELEASE-NOTES-0.37.2.md): 0.37.2 (Italian) - **the Pi alone** (the FM-1 stays at 0.37.1): the live's vocabulary - 50 patterns written by hand for the set of 29 December, in seven genres (DUB TECHNO's dub bass and skank, REGGAETON's cascara, MERENGUE's guira and tambora, FOOTWORK's kick and 808, BALANI's djembe and balafon, JUNGLE's hyperpop arpeggios, DNB's hooks), the first of the Pi's patterns of their part: on the FM-1 right after its own variations (#13 of a main part, #7 of the others), for SEQ + ALG, BEAT and COOK. The hub puts it into the genre files of yours too, once, before your patterns. And what is left.
* [docs/storia/RELEASE-NOTES-0.37.1.md](docs/storia/RELEASE-NOTES-0.37.1.md): 0.37.1 (Italian) - **the FM-1 alone**: the message line keeps its text (the gate of a grid pad, TRACK 3 row 7, said `1` or `40%` a moment later: its text was in a buffer the screen writes its numbers in - found by the explorer on the real FM-1, ten sessions of the banco and the FM-1 completo of 0.37.0); the comparison with the simulator knows a frame of the test sent again (its events late, all at once: to look at, not an error). And what the two runs of 0.37.0 said.
* [docs/storia/RELEASE-NOTES-0.37.0.md](docs/storia/RELEASE-NOTES-0.37.0.md): 0.37.0 (Italian) - **the FM-1 and the Pi**: TAPE and BREAK off the panel (HOME 4 K1, PICK, the grid, the tablet's MODE and the editor choose FREE, IN KEY, DRUM; a TAPE or BREAK track of a project made before plays as it did, SEQ 7 only for it); the ENERGY over 50 charges the hats and the percussion only (the kick, the bass, the chords as written; +12 velocity, no seventh); RISER: the snare rolls quarters, eighths, 16ths, 32nds, the kick and the bass rest in the last half bar, a phrase of 4 too; DROP: the same lift, the tracks taken out back (no proposals), energy 85; a FILL fills the drums; the MIDI FX ROLL on the steps that lead into a beat (1/32, rising, 25 %); BEAT and COOK go on from the FM-1's last variation into the Pi's and back. And what is left.
* [docs/storia/RELEASE-NOTES-0.36.0.md](docs/storia/RELEASE-NOTES-0.36.0.md): 0.36.0 (Italian) - **the FM-1 and the Pi**: THE PATTERN YOU WRITE - SEL + PRESETS chooses the pattern a track writes while it plays on what it plays (the steps, the knobs, REC, the tools, BEAT, the dice, the grid go there; launched at the QUANTISE it plays, and the track writes what it plays again; the grid's PERF view: SHIFT + a pattern); the editor's DAL VIVO box sends a pattern of the tracks ticked into the project the FM-1 plays, never into the one a track is playing, and launches them together at the QUANTISE (point 6). And what is still to do.
* [docs/storia/RELEASE-NOTES-0.35.0.md](docs/storia/RELEASE-NOTES-0.35.0.md): 0.35.0 (Italian) - **the FM-1 and the Pi**: THEORY made again, from the player's words after 0.34 ("the library again, but worse"): SEQ 8 is four knobs for every track - DENSITY (the light hits go, or the parts play where their genre would: one order, no dice), LISTEN (the parts leave room and answer each other), MUTATE (they drift a bar at a time and come home), TENSION (the notes go to the chord or leave it) -; the MOVES page's ENERGY and FILL move DENSITY's order; WRITE LIVE writes it; the tablet's SAGGA Live and the grid's pad 12 have it. The engines are on no panel now: a project they made opens as the library's. And what is still to do.
* [docs/storia/RELEASE-NOTES-0.34.2.md](docs/storia/RELEASE-NOTES-0.34.2.md): 0.34.2 (Italian) - **the Pi alone**: the six SAGGA pages of RaspiMIDIHub are WIDE, for a tablet held sideways - twelve cells a row (the hub draws a page 900 points wide at the most: a page of four columns was a strip in the middle of the screen), the same cells and wiring; the tall pages still there for a phone (the Pi's page, LE PAGINE DEL TABLET). And what is still to do.
* [docs/storia/RELEASE-NOTES-0.34.1.md](docs/storia/RELEASE-NOTES-0.34.1.md): 0.34.1 (Italian) - **the FM-1 alone**: the spare track 12 is written again, as in 0.33 (0.34.0 never wrote there: the player's answer had been read the wrong way) - a part with no home goes there last, the sixth drum of 16 genres; never a main part, never over what the player wrote there. And what is still to do.
* [docs/storia/RELEASE-NOTES-0.34.0.md](docs/storia/RELEASE-NOTES-0.34.0.md): 0.34.0 (Italian) - **the FM-1 and the Pi**: THE LIBRARY IN TWO BARS - every variation of every part in the 22 genres is a phrase of 32 steps written as two bars (a chord every two bars, a bass that answers itself, a fill at the end of the second), never one bar twice but a four-on-the-floor kick; a track of one bar takes its first bar, one of four the phrase and the next one's (PHRASE) or the phrase twice (COPY). THE SET IN A NEW ORDER - drums on tracks 1 to 5, basses on 6 and 7, the rest on 8 to 11, each instrument on the MIDI channel it had in 0.33; (0.34.0: KIT and BAND never write on track 12;) the genre's main parts find a track first. The Pi's pattern files made again for the new library (yours kept); DA ABLETON's projects in the same track order. And what is not in it yet. (0.33's: [docs/storia](docs/storia/RELEASE-NOTES-0.33.0.md).)
* [docs/MAPPA-GENERATORI.md](docs/MAPPA-GENERATORI.md): the map of the generators (Italian) - who makes a pattern, who changes it, who moves it while it plays; where two ways do the same thing; what was joined and hidden in 0.27 (RANDOM a roll of the dice, DRIFT inside EVOLVE, who is acting, the profile SIMPLE).
* [docs/TEORIA.md](docs/TEORIA.md): the THEORY engines - what each does, why, which instrument it is like - and
  [docs/TEORIA-GENERI.md](docs/TEORIA-GENERI.md): the rules of 16 genres, counted from the library (Italian).
* [docs/SAGGA-ESPLORATORE.md](docs/SAGGA-ESPLORATORE.md): the explorer, on a computer, on the FM-1 and on the banco (Italian).
* [tools/hub/LEGGIMI.md](tools/hub/LEGGIMI.md): the Pi's page - the firmware library, the projects and their editor, the
  update, the keeper of the FM-1's cells, the banco (Italian). [tools/raspimidihub/README.md](tools/raspimidihub/README.md): the
  seven plugins.
* [docs/storia/](docs/storia/): the past - what each version brought ([NOVITA.md](docs/storia/NOVITA.md)), the release
  notes of 0.8 to 0.22, the installation sheets of their time, the design 0.12 started from.
* [docs/SAGGA-GRID-ZYNTHIAN.md](docs/SAGGA-GRID-ZYNTHIAN.md): the minimal stage set-up, the bridge on a Zynthian (Italian).
* [tools/norns/figo/README.md](tools/norns/figo/README.md) and [tools/gills/LEGGIMI.md](tools/gills/LEGGIMI.md): the live
  effects of the set, FIGO on norns (the loop varied by itself, in time) and SCENA on the Ksoloti Gills (one knob from
  break-down to build-up), each in insert or on a mixer's send and return (Italian).
* [tools/m8link/LEGGIMI.md](tools/m8link/LEGGIMI.md): two headless M8s on TrimUI Bricks as MIDI instruments for the
  Pi (Italian).

## What runs where

| | |
| --- | --- |
| FM-1 | the firmware: `firmware/` |
| Raspberry Pi with [RaspiMIDIHub](https://github.com/wamdam/raspimidihub) | the hub's page (`tools/hub/`: firmware, projects, editor, update, the keeper of the FM-1's cells, the banco), the grid bridge (`tools/sagga_grid_bridge.py`), the seven plugins (`tools/raspimidihub/`), the M8 link's Pi side (`tools/m8link/pi/`) |
| TrimUI Brick with KNULLI | the M8 link's Brick side (`tools/m8link/brick/`) |

Everything on the Pi and the Bricks is optional: the FM-1 alone is a complete sequencer.

## Build

```sh
./build.sh --release 0.37.1       # identity FM-1_987
```

Needs the JieLi toolchain and the AC79 SDK (`tools/get_toolchain.sh`; `build.sh` says what is missing). Install with
`tools/fm1_install.py`.

## Test (no FM-1 needed)

```sh
sh tests/run_sagga_tests.sh                 # core, the FM-1's two builds parsed, USB, bridge, plugins (RMH=...), hub, simulator, fuzz (ASan + UBSan), explorer, banco
SANITIZE=1 FUZZ=200 sh tests/run_sagga_tests.sh   # everything with the sanitizers, more random runs
python3 tests/sagga_explore.py              # the explorer, all of it: every gesture in 11 situations, pairs, sessions
```

The explorer ([docs/SAGGA-ESPLORATORE.md](docs/SAGGA-ESPLORATORE.md), Italian) tries every gesture of the panel and the
grid from 11 starting situations, then pairs and long random sessions, and checks rules (browsing never changes the
harmony, nobody but HOME 1 K1 changes a channel, every track in time two bars later, no hung notes ...); it writes
what each gesture changes and how to repeat a broken rule.

## Project format

0.11 and later write `SGQB` (0.12 uses two of a track's reserved bytes for its BREAK settings; what 0.13 - 0.20 added lives in a tagged chunk an older firmware skips) and read 0.10's `SGQA` too (a 0.10 project opens with the new things off); SGQ3 .. SGQ9 slots and
files are refused (keep a 0.9 firmware for 0.9 projects). The format carries the track settings (96 bytes a track: the
four algorithm slots, FOLLOW's way; 0.28 still writes sixteen of them, the last four empty, and puts the notes 5-6 and
the lanes 7-8 in a chunk of their own, so a 0.27 opens its projects), five user progressions (roots, shapes, lengths, pushes, moods), 16 scenes, a song of 64 entries with a tempo
each, the snapshots (sparse; 0.30: scenes 17-32, entries 65-128, snapshots 9-16 and the tapes past 1536 events in a chunk of their own, so a 0.29 opens its projects), the project's id (the Pi keeps the snapshot patches by it) and a tail of tagged chunks,
so a later version can add data without a new format.

## USB

One USB-MIDI port by default (the grid on channels 15 / 16, the tracks on 1-14). USB PORTS 2 (SAVE page 3,
K1; SEL + K1 twice reconnects) gives two: port 1 the synths with 16 channels, port 2 the grid, the remote and the SysEx.

## Credits and licence

GPL-3.0-only (`LICENSE`). SAGGA SEQ stands on [Felucca](https://github.com/hugelton/Felucca) (Leo Kuroshita,
Hügelton Instruments), [SLOOP](https://github.com/isod89/sloop-fm1) (isod89) and Dinghy (zvenson): who made what is in
[LICENSING.md](LICENSING.md).
