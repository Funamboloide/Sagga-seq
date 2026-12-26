# SAGGA GRID: two Launchpads as one pad grid for the FM-1

```
 Launchpad (left)  ─┐          ┌──────────────── Raspberry Pi ────────────────┐
 Launchpad (right) ─┼─ USB ───►│ sagga_grid_bridge.py  ◄────────►  FM-1 (USB) │
 FM-1              ─┤          │ RaspiMIDIHub:  FM-1  ◄────────►  synths, boxes│
 synths, boxes     ─┘          └───────────────────────────────────────────────┘
```

The FM-1 is a USB device (not a host) and its TRS jack is a MIDI input only, so the Launchpads cannot be plugged
into it. They go to the Pi, next to RaspiMIDIHub. `tools/sagga_grid_bridge.py`, a small program on that Pi, joins them
into one **16 x 8 grid** (left Launchpad = columns 1-8, right = 9-16, row 1 on top) and exchanges plain MIDI with
the FM-1. The firmware knows nothing about Launchpads, only about that grid, so another controller only needs
another bridge.

This is the idea of the **midigrid** mod for norns, which makes two Launchpads one grid: each is a quad of a
virtual grid, the first one the left. What midigrid learned about the Launchpad Mini MK3 is used here as it is
in its source (github.com/jaggednz/midigrid, GPL-3.0, as is this): programmer mode; the flash and pulse layers
of every LED cleared at start; only SysEx sent to the Launchpad; the second USB MIDI interface of the Mini MK3
(the first is for DAWs) is the one that is used; the LED colours go out as 7-bit RGB, 80 LEDs in one message.
What is different: here the "script" that draws on the grid is the FM-1 itself, and the Pi is the norns.
Not taken over: rotating a Launchpad by 90 degrees, and 2 x 2 (16 x 16) layouts.

**The legend**, to leaf through or to print: [SAGGA-GRID-LEGENDA.pdf](SAGGA-GRID-LEGENDA.pdf) (Italian, 19 A4
pages). The two Launchpads in the `--frame` layout with all 32 buttons, then every view on a page of its own, with an
arrow for each row of pads. It is made from section 3 by `tools/grid_legend/`.

**0.47: the names.** Two views have the names everybody uses: **MOVES** (MOSSE until 0.46) and **AUTO** (REGIA); the
pilot's sections are GROOVE, DROP, BREAK, BUILD, OUTRO and the garden's rules AUTO, MUTATE, FREEZE, OUTRO. This page says
the new names also where it tells of older versions; the table of the old ones is in [SAGGA-SEQ.md](SAGGA-SEQ.md).

Status (0.9): tested in the host simulator (the real firmware code) and with fake MIDI ports. The bridge with `--model mini
--frame` runs on a Raspberry Pi 4 with two first-generation Launchpad Minis and the FM-1 (0.7). Three drivers:

| `--model` | for | how |
|---|---|---|
| `mk3` (default) | Launchpad Mini MK3 (RGB, USB-C) | midigrid's driver and Novation's Programmer's Reference: programmer mode, RGB SysEx |
| `mini` | **Launchpad Mini MK1 / MK2** (red, green and amber only, micro / mini USB) and the first Launchpad | the X-Y layout of Novation's Launchpad Programmer's Reference: pads Note y*16+x, right column Note y*16+8, top row CC 104-111, LED = velocity 16*green + red + 12. The 16 roles become 16 shades of red / green / amber |
| `mk2` | Launchpad MK2 (RGB, 9 x 9) | midigrid's driver, palette colours; untested |

Which Mini you have: a Mini MK3 has a USB-C socket and RGB pads. A Mini with red / green / yellow pads only and a
mini-USB socket is an MK1 or MK2: use `--model mini`. (Windows names two of them "Launchpad Mini" and
"Launchpad Mini 10"; on the Pi they are told apart by their ALSA client number.)

## 1. Set-up

### 1.1 The bridge on the Pi that runs RaspiMIDIHub

RaspiMIDIHub's Pi is a Raspberry Pi OS Lite with Python 3.11 and ssh, and its root filesystem is read-only: `rw`
makes it writable, `ro` locks it again. The Pi needs an internet connection for the one-off install (the hub
manual, chapter 13: Ethernet, USB tethering or WiFi client mode). From a computer:

```
scp tools/sagga_grid_bridge.py tools/sagga-grid-bridge.service <you>@raspimidihub-<id>.local:/tmp/
ssh <you>@raspimidihub-<id>.local
rw
sudo apt install python3-mido python3-rtmidi      # or a venv with: pip install mido python-rtmidi
sudo mkdir -p /opt/sagga && sudo cp /tmp/sagga_grid_bridge.py /tmp/sagga-grid-bridge.service /opt/sagga/
python3 /opt/sagga/sagga_grid_bridge.py --list
```

`--list` shows the MIDI ports. With both Launchpads and the FM-1 plugged in, try it by hand:

```
python3 /opt/sagga/sagga_grid_bridge.py --model mini --identify   # left half green, right half red; press a pad of each
python3 /opt/sagga/sagga_grid_bridge.py --model mini              # run (add --swap if the halves are the wrong way round)
```

(`--model mini` for the red / green Minis; leave it out for Mini MK3s. `--frame`: the left one turned, its round buttons
framing the grid.) It prints the ports it chose. Then as a service, so that it starts with the Pi and starts again
after a cable was pulled. The service file says `--model mini --frame`; change that line if your set-up differs (add
`--swap` if you needed it):

```
sudo nano /opt/sagga/sagga-grid-bridge.service    # ExecStart=/usr/bin/python3 /opt/sagga/sagga_grid_bridge.py --model mini --frame
sudo cp /opt/sagga/sagga-grid-bridge.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now sagga-grid-bridge
ro
```

The log: `journalctl -u sagga-grid-bridge -e`. (The unit runs as root like the hub's own; to run it as yourself, add
`User=<you>` and `SupplementaryGroups=audio` to it.)

Stopped (`systemctl stop`, the banco's prova, the Pi shutting down), the bridge turns the Launchpads dark, tells the
FM-1 (GRID LOST) and is gone in a tenth of a second. **0.32.2**: it ends there, without closing its MIDI ports one by
one - closing an input as a message comes in can lock python-rtmidi up for ever, and on the Pi with 0.32.1 a stop did
just that: systemd killed the bridge after 90 s and left it `failed`, the grid dark until the Pi was started again.
Should the goodbye itself get stuck, the bridge ends by itself after 8 s and its log says where it stood; the unit
gives it 15 s (`TimeoutStopSec`). A bridge left `failed`, or stopped while its unit is enabled: **Controlla la
matrice** on the Pi's page starts it again.

* The FM-1 is found by its USB name (Felucca-based firmware, which SAGGA SEQ is, calls itself **"Felucca"**); the
  default pattern is `FM-1|Felucca`. If `--list` shows another name, give it with `--fm1 REGEX`.
* **USB PORTS 2** (0.8, the FM-1's USB page): the FM-1 has two ports, "Felucca MIDI 1" (the synths) and "Felucca MIDI
  2" (the grid). The bridge takes port 2 by itself (`--port auto`; `--port 1` / `--port 2` to choose).
* **Left and right (0.33): the USB sockets.** Two first Launchpad Minis have no serial number: what tells them apart
  is the socket each is plugged in. The first time the bridge takes them as Linux numbered them (the lower ALSA
  client is the left one, as until 0.32) and keeps the two sockets in `grid_sides.json`, with the projects. From then
  on the left one is the one in the left one's socket, whatever order they are switched on or found in (until 0.32
  that order decided: plugged in again in the other order, the halves were exchanged, and with `--frame` the grid
  looked turned). A Launchpad moved to another socket: the one that did not move keeps its side. On the Pi's page,
  **IL GRID → Scambia sinistro e destro** exchanges the two for good. `--swap` still exchanges them on top of that;
  `--left REGEX --right REGEX` names them by hand (no file then). A socket that cannot be read (not a Pi, a kernel
  without sysfs for the card): ALSA's order, as before.
* **Without two Launchpads (0.33)** the bridge runs for the FM-1's side (the library, the editor) and tells the FM-1
  there is NO grid: GRID LOST on its screen. (0.15-0.32 said the grid was there: GRID ATTACHED, and not a pad lit.)
  While `/proc` shows two devices named like the Launchpads, it looks at the ports again - four times a second
  apart, then every ten seconds - and starts again with the grid as soon as it can name their ports. Until 0.32 it
  looked once at each change of ALSA's devices: a Launchpad whose ports had no name yet at that one look was never
  looked for again, and the grid stayed dark until the FM-1 was switched off and on. Two seconds after it starts
  with the grid it says its start again (the Launchpads set up, every light sent, the FM-1 asked for the whole
  grid), and it asks the FM-1 again whenever no light comes for four seconds.
* The bridge writes what it is doing in `/run/sagga-grid.json` (grid, headless, its two ports): the Pi's page shows it
  under **IL GRID**, with **Riavvia il grid** (`systemctl restart sagga-grid-bridge`).
* A Mini MK3 has two MIDI ports per unit. The bridge ignores the ones whose name has `DAW` or `DIN` (`--exclude`)
  and, if two remain, takes the one with the higher port number: the second USB interface, as midigrid does.

On any other Linux, macOS or Windows machine that sees the Launchpads and the FM-1 as MIDI ports it is the same
program with `pip install mido python-rtmidi`.

### 1.1b Projects saved on the Pi: the LIBRARY

While the bridge runs, the EXPORT pad (PROJ view, FM-1 stopped) sends the project over and the bridge saves it as
`sagga-001.sgq`, `sagga-002.sgq` ... in `/boot/firmware/sagga/` (0.32.2: not a project another program on the Pi asked
the FM-1 for - the banco's copy before a prova, `--export` by hand: until 0.32.1 each of those became one more file
here, and its `SAVED ON THE PI` covered the banco's question on the FM-1's screen): RaspiMIDIHub keeps the root file system read-only,
and the boot partition is where it keeps what must survive (`--dump-dir` chooses another folder; the journal shows the
path). The hub mounts that partition read-only as well, so the bridge (0.5) opens it for writing only while it writes
a file, then closes it again, under the hub's own lock (0.4 could not save there). Put the SD card (or the SSD) in a
Windows PC and the files are on the small FAT partition, in `sagga\`: rename them there, `01-techno.sgq`,
`02-gqom.sgq` ..., and that is the order of the setlist.

Those files are the **LIB view** of the grid (SHIFT + REC twice): load one, the next one, save over one - **112 of them** (0.32; 64 until 0.31). On the FM-1 alone, **SAVE + white 14 / 15** (0.32) go through them as a setlist: the file before / after the one loaded, named at the first press, loaded at the second. To send a
file back without the grid (FM-1 stopped; it replaces the project there), and to fetch the project or a slot:

```
sudo python3 /opt/sagga/sagga_grid_bridge.py --import /boot/firmware/sagga/sagga-001.sgq
sudo python3 /opt/sagga/sagga_grid_bridge.py --export          # or --export 3 for slot 3
```

These work while the service runs (ALSA shares the FM-1's port) and from any computer with the FM-1 on USB.

### 1.1e More variations and progressions on the Pi (0.11)

The bridge also keeps, next to the projects, a folder **`patterns/`** and a folder **`progressions/`**: one text file
a genre (`TECHNO.txt` ...). The first time a genre's file changes it is started from the stock one that
`install_hub.sh` put in `/opt/sagga/hub/` (the next 12 / 6 variations of every part after the FM-1's, and 701
progressions by mood); from then on that file is yours.

* `patterns/TECHNO.txt`: a line a variation, `PART <tab> pattern <tab> notes` (`KICK	X...X...X..xX...	-`,
  `BASS	x-..x.x.	0...7.c.`). On the FM-1, SEQ + ALG past the last variation shows `#13/12+PI` ...: BEAT loads it.
  SEQ + SAVE adds the selected track's loop at the end of the file.
* `progressions/TECHNO.txt`: a line a progression, `MOOD <tab> chords [<tab> a name]`; the chords above the key's root,
  small for minor, with their shape, their own length (`:8`) and push (`^1`): `EPIC	i bVI bVII i`,
  `SATISFYING	ii7:8 V7:8 Imaj7^1`. On the FM-1, ARP 3 K2 past the last progression goes into them (those of the HARMONY's
  genre and MOOD, the most like the one playing first). ARP + SAVE adds one.

The SAGGA HUB page (port 8090) lists both, a genre at a time, deletes a line, and adds a progression typed in. The
bridge logs every one it sends or keeps (`journalctl -u sagga-grid-bridge`).

**0.34.** The library's variations are phrases of two bars, and so are the Pi's stock ones: a line of `patterns/` is now
32 steps (`KICK	X...X...Xo..X...X...X...x...X...	-`). On a track of one bar its first bar plays. A pattern of 16 that you kept with SEQ + SAVE still loads as
before (it goes round again in a longer track). The first time the 0.34 bridge starts, a genre file of yours is made
again once: the stock lines of before 0.34 (kept in `/opt/sagga/hub/patterns/before-0.34/` to tell them from yours) give
way to the new phrases, and the lines you added follow them, after a `# 0.34:` note. A stock line you had deleted comes
back with the new stock.

### 1.1c Snapshot patches (0.8)

A snapshot can bring back the synths' own patches: SAVE + black 11 (or the FX view's PATCHES pad) asks the bridge to
keep them, and when the snapshot comes back the bridge sends them to the synths again. The bridge needs to know your
synths: write `/boot/firmware/sagga/patches.json` (on a PC: `sagga\patches.json` on the SD card's FAT partition):

```
{
  "synths": [
    {"name": "MySynth", "port": "MySynth", "request": "F0 .. F7", "wait": 3},
    {"name": "TD-3", "port": "TD-3"}
  ],
  "send_while_playing": true
}
```

* `port`: a part of the synth's MIDI port name as `--list` shows it (a regex). The synth must be plugged into the Pi.
* `request`: the SysEx that asks the synth for its current patch (its MIDI implementation chart says which; `F0 .. F7`
  above stands for it, write the real bytes in hex). Without
  one, the bridge listens for `wait` seconds (default 10): send the patch from the synth by hand (its "send / dump"
  function) in that time.
* The patches are kept in `/boot/firmware/sagga/patches/<project id>/s<snapshot>/<name>.syx`, the same files any
  SysEx librarian reads.
* `send_while_playing: false` sends them only when the FM-1 is stopped (some synths stop sounding while they load a
  patch).
* 0.23.2: the bridge opens each synth's port **when it starts** (or when the synth is plugged in) and keeps it open.
  Until 0.23.1 it looked at the ports and opened and closed one at every snapshot; each of those is an ALSA client
  that comes and goes, and RaspiMIDIHub builds its whole matrix again at every one - a snapshot recalled while playing
  cut the notes that sounded on every synth. The bridge says `snapshot patches: NAME (ports open: NAME)` at its
  start. Of what a synth sends, the bridge takes its SysEx only.

The bridge prints what it kept and sent (`journalctl -u sagga-grid-bridge -e`); the FM-1's screen says it too.

### 1.1d The regista (0.9)

The FM-1 can tell a program on the Pi where the set is, and take phrases from it (SysEx 50-55, see SAGGA-SEQ.md). The
bridge reads SGQ8 and SGQ9 projects, and has a `Regista` class: `frase(track, bars, steps)` sends a phrase that the
FM-1 writes at the next bar, `led(list16)` lights the AUTO view's rules; `on_stato`, `on_risposta`, `on_toccata`,
`on_key` are called with what the FM-1 says. The FM-1 stays silent until the Pi sends one of these (so a plain bridge
costs nothing). `--regista` prints the STATO frames and starts the conversation with the 16 rules off: a regista
script that imports the bridge does the rest.

**0.46.4: one frame at a time.** The FM-1 holds one SysEx frame for its main loop and does not take one that comes
while it waits there. Until 0.46.3 the `Regista` sent its frames back to back - the pilot three moves at a phrase's
last bar, the garden a pattern's piece with its lights - and on the real FM-1 the later ones were sometimes lost: the
energy of the pilot's BREAK and OUTRO, the red pad of the garden's row, now and then a voice's vigour. Now every
frame the `Regista` sends (`send`, and so `mossa`, `led`, `vigore`, `frase`, `leggi`, `semina`) waits its turn: one
out at a time, the next when the FM-1 has answered the one before (a move its ESITO, a pattern asked for its first
frame, a pattern's piece its answer, a phrase its RISPOSTA) or 25 ms after one it does not answer (the lights, the
vigour). A move nobody answers within 0.3 s is sent again, three times in all; then the log says `regista: the FM-1
did not answer move ...`. It costs a few ms a frame; the moves are sent a bar before they run. `tick(now)` must be
called as the time goes, as the bridge's loop does. Nothing changes on the FM-1 (SAGGA-SEQ.md, "One frame at a time").

### 1.1f The pilot (0.42; 0.44: with the journey's moves; 0.46.1: the energy given back; 0.46.3: the OUTRO in the song; 0.47.2: a section's pad always does what it says, your DROP is the pilot's; 0.47.3: second thoughts)

The first regista that comes with SAGGA: **the pilot** (`tools/sagga_pilota.py`, installed next to the bridge) leads
the form of a piece by itself, phrase after phrase, for the minutes chosen. It is off unless the hub's page says so
(IL PILOTA: Acceso writes `pilota.txt` with the projects and starts the bridge again; `--pilota` does the same from
the command line).

**0.44: it plays the journey's own moves** (the regista's MOSSA, SysEx 59): which groups play is an OUT or an IN of
their tracks in the journey's queue, and FILL, RISER and DROP are the MOVES page's. So what the pilot does is what you
would do by hand: you see it in the queue, it runs at the phrase's boundary exactly (the FM-1 times it, not the Pi),
the trail has it - BACK takes a section back, SAVE THE SET makes scenes and a song of a piloted evening. There
is **no REMOTE to set** any more, and it needs **the FM-1 of 0.44** (with an older one the pilot does nothing and the
hub's page says to update it). 0.42 and 0.43 did it with the groups' solos on the remote's channels, timed from the
Pi 40 ms before the boundary: the trail knew nothing of them.

The sections, made of the FM-1's own groups (DRUMS: the DRUM tracks; BASS: the BASS, SUB, RUMBLE, LOG DRUM roles;
MELODIC: the rest) and moves:

| section | what sounds | how it comes |
|---|---|---|
| GROOVE | the drums and the bass, energy 35 | how the piece opens, and its last phrase but one |
| DROP | everything | the move of the same name, DROP (the fill, **every** track that is out back in, energy 85); out of the section DROP, a FILL |
| BREAK | only the melodic tracks (no kick, no backbeat, no bass), energy 40 | the breakdown (the move called BREAK is another thing: a bar with the selected track alone, or two bars of silence) |
| BUILD | the drums and the melodic tracks (the bass out), energy 60 | a RISER (the snare rolls, the energy climbs in the last bars), then DROP, always |
| OUTRO | only the melodic tracks, energy 0 | the transport stops at the end of the phrase |

The arc: two phrases GROOVE, two DROP, then rounds of BREAK, BUILD and three DROP as long as the minutes
have room (what is left: a shorter round), and at the end GROOVE and OUTRO. The phrases are the MOVES page's (16 bars,
or 4 / 8: GLO 3 K2); the minutes become phrases at the tempo the bridge hears (while the intro plays it counts them
again, in case the tempo was set after the start). The moves go into the queue at the start of a phrase's last bar and
run at the boundary - with MOVES AT on the phrase (the default) or every bar; on every beat they would come up to a
bar early.

**Your hands and the pilot.** A section takes out the tracks of the groups that rest and brings back the ones **it**
had taken out: a track you took out yourself stays out through the sections (only the DROP move the section DROP begins with brings every track
back, as the DROP of the MOVES page always does); a track you bring in plays until a section rests its group. A move of
yours, the energy's knob, a pattern you launch: they stay until the pilot's next change of section (0.47.2: or until you
tap a section's pad).

**0.47.2: a section's pad always does what it says, and your DROP is the pilot's.** The pilot sent a section's moves only
when the section changed, as it thought, so the pad of the section it thought was on did nothing: with the pilot off pad 10
made one DROP and no other (a FILL alone) until another section's pad was tapped, and pad 11 did nothing after a DROP of
yours, or after you had brought the drums back in by hand. Now a section asked for with its pad is said whole - its groups,
its energy - and DROP's is a DROP, every time. And **a DROP you make yourself** (the MOVES page's black 4, row 4 pad 4 of the
MOVES and AUTO views, the remote's CC 20) was no DROP to the pilot: in the last phrase of a DROP the plan's BREAK came at
the same boundary, and only the melodic tracks landed; in a BREAK it took the DROP for the BUILD it had planned, with the
RISER and the energy that climbs. Now it is the section DROP, as if pad 10 had been tapped, and the plan goes on after it -
also when you ask for it in the phrase's last bar, or with NOW. **The last word is yours**: a section's pad tapped after your
DROP comes in its place, and a DROP after a pad in the pad's; a DROP you take back out of the queue (black 10, row 4 pad 16)
leaves everything as it was. It takes the FM-1 of 0.47.1, whose STATO says of its DROPs (SysEx 50); with an older one the
pads do what they say, and your DROP is only yours.

**0.47.3: second thoughts.** The FM-1 says its STATO at the bar lines, so a pad tapped in the same bar as your DROP,
right after it, looked like the first of the two, and the DROP came: now the pilot asks for a STATO at the pad (MOSSA
71, DIMMI). A DROP taken back in the phrase's last bar, when the boundary is prepared: at the end of a DROP the plan's
BREAK was skipped, and in the OUTRO the piece went on with a DROP. Now the plan's section comes at the next bar, and
the piece stops a bar later (with a section's pad tapped in that same bar it goes on with that one). The queue is taken
back from its end, so with the DROP went the moves of a section whose pad you had tapped after it: that section is said
again at the next bar. And BUILD's pad in the DROP before the last GROOVE put its own DROP where the OUTRO was: the
pilot went off and the music went on; now GROOVE and OUTRO come after it. One thing the FM-1 does not say: that you
asked again for a DROP that waits already. DROP, a section's pad, DROP again before it lands: the pad's section comes.
Pad 10 is always heard.

**0.46.1: the energy is given back.** The sections set the journey's energy (35, 85, 40, 60, and 0 in OUTRO), and until
0.46.0 it stayed where the last one had put it: at 0 after an OUTRO, and the next thing you played sounded thin and soft.
Now the FM-1 keeps the energy you had before the pilot first set it - and, if you turn the knob (or the grid's row, or
the tablet's slider) while the pilot leads, the one you set - and the pilot asks for it back when it has done: at once
when you turn it off, four bars after the stop at the end of an OUTRO (the last notes ring out as OUTRO left them; PLAY
before that: with the PLAY). It needs the FM-1 of 0.46.1 (the regista's protocol 6); with an older one the energy stays,
and the bridge's log says so. And **BACK with the pilot on** brings the phrase back with its patterns: a section
that brings a group back in at that boundary brings each track in with the pattern of the phrase called back.

**0.46.1: a SAVE in the middle.** A project saved while a section holds tracks out (or the garden rests a voice)
used to keep them out and to keep the section's energy: loaded another day, with nobody to bring them back, it came
up with tracks missing. The FM-1 of 0.46.1 writes the journey as you have it - your energy, those tracks in; a
track you took out yourself is saved out - in a slot and in an EXPORT (the grid's SAVE). What plays is not touched.

**0.46.3: the OUTRO is in the song.** OUTRO stops the FM-1 at the end of its phrase (STOP AT THE END OF THE BAR), and
until 0.46.2 the FM-1 stopped on that line before it wrote the phrase in the trail: SAVE + white 16 after a piloted
piece made a song that ended on the phrase before the OUTRO. The FM-1 of 0.46.3 writes the phrase the stop ends: one
scene more, and the song's last section is the OUTRO's - the melodic tracks alone, with the energy you have (a scene
keeps who plays, not the energy). After a PLAY, a BACK at the end of the first phrase brings the OUTRO's phrase
back. Nothing of the pilot changed.

The bridge can be started again under it (a Launchpad's cable, the hub's page): the pilot keeps its state in
`/run/sagga-pilota.json` and takes it up where the FM-1 is, the phrases that went by counted and its section said
again. A mistake of the pilot's does not end the bridge: it is printed, the tracks its section had taken out come
back at the next bar, and the pilot is off until the bridge starts again (the hub's page says so). Turned off on the
hub's page, the same: its tracks come back, and the AUTO view's row 1 goes dark (the view stays in the cycle until
the FM-1 is turned off: it forgets a regista only then).

On the grid: the **AUTO** view (button 5: PERF, SONG, MOVES, AUTO), row 1 - see the AUTO view below.

### 1.1g The garden (0.43; 0.44: the humus of the set; 0.45: its manners, the life of a voice; 0.45.1: the end that is heard coming happens; 0.46: the journey's memory; 0.46.1: corrections)

**What ends in your set feeds what is born in it.** The garden (`tools/sagga_giardino.py` and `tools/giardino/`,
installed next to the bridge) keeps a **humus**: every pattern that sounded for a few bars (four: `minimo_battute`)
and then **ended** - another took its place (a launch, a SWAP, a scene), its track was silent for a whole phrase, a
hand wrote over it, the project was changed - is a **seed**, exactly as it was. On the tracks you give it, a **new
pattern is born** from those seeds and from what the track plays: a parent's steps fitted to the track's loop, maybe
crossed with a second parent's, moved a little by the wind. Kicks are born of kicks, snares of snares, the rest of
its own family first and its group after; a seed of another track is moved onto the track's own note or register.
Nothing comes from outside: everything the garden grows is yours.

**Its manners (0.45).** The wind keeps **the backbone**: a hit that carries the pattern - played full (as loud as
THEORY's MUTATE counts full, or nearly as loud as the pattern's loudest), on a beat or an "and" -, a kick on the beat
and a step with STEP LOCK are never moved, dropped or made softer; the wind works on the light hits, and the hits it
adds are ghosts. A turn of the pattern or a swap of its halves passes only if every hit of the backbone finds the same
hit. A born pattern keeps between 60 and 150 % of the hits its line began with, whatever the generation. Every track
keeps **a line of its own**: where the track has one (what it plays, or what it played last), a seed of another track
comes in only if it is of the same family and does the same job - about as busy, notes about as long: a pad is not a
stab, an open hat is not the closed one's sixteenths - and weighs `innesto` (a quarter) of one of its own; an empty
track asked with a tap takes what the humus has, as in 0.44. **A birth is heard**: a child the ear would take for a
pattern the track already holds - less than a hit's worth of difference, or than an eighth of its hits - is not
written; the wind blows harder six times, and if nothing far enough is born that pattern **comes back** instead. A
part nothing audible can be born of (a pad of two long chords: every hit its backbone, no room for another) stays as
it is, and its life is rests and returns. **BACK teaches**: a child of the garden's taken away in its first two
phrases, the pattern it replaced back by your hand, is no seed and never comes again (one of your own patterns the
garden had brought back: it is not brought back again in that set, and stays the seed it was). **Not everything at
once**: at most `insieme` (two) of the garden's tracks come in, change or go out at a boundary, the most overdue
first, and of the kick and the basses one; the ones you ask for with a tap always do. A voice lives by its role: the
phrases of `acqua` times 2.5 for a kick, 2 for a bass, 1.6 for a snare and for chords, 1 for hats and leads, 0.8 for
percussion.

**The life of a voice (0.45, with the FM-1 of 0.45).** A voice of the garden's has a life with a shape. It comes in
**small** - the FM-1 gives the track less of the journey's energy: its backbone, soft, dark (the track's *vigour*,
[SAGGA-SEQ.md](SAGGA-SEQ.md), the journey) - and **grows** to its full voice; it **blooms**; in its last phrase it
**withers** (only when its end is booked for the boundary that phrase ends at - below); it goes out and **rests** for some
phrases - a RIPOSO: an OUT that the FM-1 does not undo at the pilot's DROP and sections (the garden does, at a DROP:
0.47.1, below) -, and its next one, made while it sleeps,
comes in small in its turn. How, by what the track is in the band - its *habit*:

| | | rests | grows |
|---|---|---|---|
| terra (ground) | the kick, the basses | never: the child takes the place at once, whole | - |
| ossa (bones) | the snare, the clap | never | - |
| erba (grass) | hats, percussion | no phrase, or one | a phrase |
| fiori (flowers) | leads, arpeggios, voices, stabs | one to four phrases: they are the ones that are born and die | a phrase |
| aria (air) | pads: a chord part of long notes | none to two | two phrases |

`riposo` (0-1, the page's slider) is how long they rest: 0 never - as until 0.44 -, 0.5 the phrases above, 1 twice;
`respiro` how small a voice is born and how far it withers: 0 whole, 1 forty under the journey's energy (0.75: thirty).
**The last voice of a group** (the drums, the basses, the melodic parts) that is heard never goes to rest: the ear,
and a section of the pilot's, always find somebody there. **The canopy**: a voice whose role comes in high on the
genre's ladder (GLO 3: the energy at which a role enters) sleeps longer when the energy is low - a phrase for every
15 it lacks beyond 20 - and never for ever; at the usual 50 only the very top of a ladder waits. A voice that rests
is woken by the garden, or by you: bring the track in (a tap in the MOVES, your own DROP, its mute taken off) and
what plays is the garden's voice again, at full voice; tap its pad on row 2 and the garden leaves the track - and
gives it back playing. While a section of the pilot's keeps a group out, the garden's voices of that group wait
(the FM-1 refuses to bring them in), and come in with the section that brings the group back. While **a solo** of
yours is on (or a BREAK: some track that is in is kept silent) the garden brings nothing in by itself - on the FM-1 a
track that comes in ends a solo -: who rests rests on, and the page says it waits for the solo. The FM-1 holds to it
too: a move of the garden's that was already in the queue when you set the solo does not end it (a track that is out
stays out and the screen says `T3 WAITS: A SOLO IS ON`; one that is in changes its pattern under the solo).

**The end that is heard coming happens (0.45.1, the Pi alone).** A voice's end is *booked* a phrase ahead, and only
if the boundary it ends at has room for it after what is promised to that boundary already (a voice whose rest is
over by then, a kick's or a bass's child that is due). Along that phrase it withers. At the boundary the booked ends
go **first of all** - the voice goes out to rest, or its child takes its place -, and only then, if the two moves of
a boundary are not taken, come the ones nobody heard coming: a voice that wakes, the ground's children, what
sprouts. Those wait a phrase and nobody knows. A voice whose end finds no room lives a phrase more (after three such
phrases its end is booked whatever is promised, and what was promised waits). In 0.45.0 the ones that came in were
counted first: with many tracks in the garden a voice withered along a phrase, did not go, came up again and withered
again - 37 in 100 with eleven tracks, and with phrases of four bars it was a tremolo. HUMUS's author found it and
measured it; the correction is theirs. What was added to it here: while **a section of the pilot's** keeps a
group out, a voice of that group whose rest is over is asked for again at every boundary *without taking anybody's
place* (the page says it waits for the section), and the others' ends are booked as if it were not there - else
nobody's end was booked while two such voices waited. With **`respiro` at 0** a voice that goes out to rest is booked
the same way, though nothing is heard going down - else it could wait for ever behind the ones that come in. And a
voice whose booked end went by **while it was not heard** (your hands took the track out, a section kept its group
out) and that plays again blooms again: it is not sent to rest at the first boundary after it is back. A booked end
is never turned away at its boundary (if the FM-1 refused a move at the boundary before, three tracks move for once);
and a kick or a bass from which nothing new can be born is promised to no boundary.

**The DROP calls everybody: the pilot's and yours (0.47.1, with the FM-1 of 0.47.1).** DROP means "everything plays". To
the garden its boundary was one like the others: a voice could go out or come in small right there, and at the pilot's who
rested rested on. Measured in front of the real firmware (72 evenings of ten minutes for each, 5, 7 and 11 tracks in the
garden): of 100 of the pilot's DROPs 15 had every voice, whole - 61 had somebody at rest (49 a lead or an arpeggio), at 46
a voice went out -, and of 100 made by hand 16 (nobody at rest: the FM-1 wakes them; at 51 a voice went out). Now the
garden knows that a DROP lands - the pilot says in how many phrases, STATO says that yours waits in the queue - and in the
last bar before it brings in **everybody who rests**, whatever is left of the rest - all of them, `insieme` apart -; who
was to go out stays; nobody comes in small, and a voice that had withered or was still growing is whole at once. No
voice's end is booked for that boundary nor for the one after it: **the DROP's first phrase is whole from its first bar to
its last**, and from the next one on the garden's life goes on. One you make **in the phrase's last bar**, when the
garden's moves have gone already: the FM-1 leaves its rests out and plays everybody at full voice. And **a DROP ends the
section that is on**: the garden's voices that rested since before the pilot's GROOVE (the pilot started in the middle of
an evening) come in with its first DROP - the FM-1 refused them until then. The rests between a DROP and the next are what
they were (103 an hour, now 95); without a DROP nothing changes, frame by frame. With a solo of yours on, or FREEZE, the
garden brings nothing in, at the pilot's DROP neither. With an FM-1 before 0.47.1: the pilot's DROPs alone, and not the
one after a GROOVE begun over voices at rest. HUMUS's author found the pilot's, measured it and wrote it.

**Nothing is left hanging.** What the garden does to a track holds only as long as the garden goes on saying so, a
phrase at a time. A small voice: the FM-1 brings it back to its full voice within a phrase. A rest: in the last bar
of every phrase the garden tells the FM-1 which tracks rest on (VIGORE's 126); a track that rests and is not told so
comes back in at the next boundary, as it was, and the FM-1's screen says `T3 BACK: ITS REST IS OVER`. So the
garden switched off, the grid started again, the Pi unplugged, a track the garden leaves because you wrote on it:
within a phrase nobody is small and nobody is out. **OUTRO** is the one case where a voice that rests stays out: the
garden tells the FM-1 it is out for good, with the others.

**From nothing (0.45).** A track with nothing on it, and nothing in the humus for it: the garden asks the journey for
**its own proposal** for that track's role (PROPONI: the genre's part, as a tap on the track in the MOVES makes one)
and brings it in with a life. So on an empty project, the transport running in silence: give the garden its tracks
and the piece is born - a voice or two a boundary, from the bottom of the genre's ladder up (the kick and a hat, the
bass and the snare, ...), the kick and the bass never together, each role when the energy has reached its step.
Everything is still SAGGA's and the project's: no material from outside.

**It is born the journey's way.** The child goes to the FM-1 as a **proposal** in a free pattern of the track - the
FM-1 chooses which; never a pattern you wrote or changed - and comes in with a **SWAP** (an IN on an empty track)
put in the journey's queue in the phrase's last bar: you see it waiting, it plays at the boundary, the **trail** has
it. So BACK takes a birth back, and SAVE THE SET makes scenes and a song of an evening with the garden. The
pattern it replaced stays in its place: launch it again whenever you like - and it is a seed. A voice lives some
phrases (`acqua`: two to eight), then its child takes its place.

**The song stays true: the journey's memory (0.46, with the FM-1 of 0.46).** A project holds eight patterns a track:
that is all a song is made of. The garden writes first where nothing of the evening is - an empty pattern, or one of
its own that never played. Until 0.45 that was all: at its seventh birth a track was full, and from then on a
pattern it had **came back** (a SWAP and nothing else) - twenty minutes into an evening, five with phrases of four
bars, the garden stopped inventing. Now a full track **goes on being written**. The new pattern takes the place of
**one the garden made**:

* never one you wrote, changed or kept (RACCOGLI), never the one that plays, the track's proposal, one a move in the
  queue brings in;
* never one **a scene of the project plays** - a scene you saved, the scenes of SAVE THE SET: what you saved stays
  what it was;
* never one that any of the last *N* phrases heard - *N* is **`memoria`**, the page's slider: the last 0 to 64
  phrases, 32 as it comes;
* and of those, **the one heard longest ago**.

Then **the trail forgets** the phrases up to the last one that heard it (the FM-1's screen: `GARDEN: T3 P4 WRITTEN,
HISTORY KEEPS 37`). So what BACK brings back and what SAVE THE SET saves is always what was heard - never an old
phrase with a newer pattern in it. (0.44's `ricicla`, which this replaces, took the first pattern of the round and
left the trail as it was: its older phrases found the newer pattern.) What gives its place is not lost to the
garden: it ended, so it is a seed in the humus. With eleven tracks in the garden the trail keeps about the last 35
to 45 phrases; the hub's page says how many it holds. When no pattern may give its place - the memory holds them
all, the scenes do - nothing is written and a pattern the track has comes back, as before.

**0.46.1: the old ones are left to age.** A place is given up only by a pattern that none of the last *N* phrases
heard. 0.46.0, when there was no place, brought back one of the two patterns heard longest ago - the very ones
that were about to be old enough: with voices that live a few phrases (`acqua` low, or `memoria` long) the track's
seven went round for ever, and nothing new was written (a hat alone, `acqua` 0, `memoria` 32 phrases, phrases of 4
bars: 2 to 11 new patterns in 200 phrases; now 24 to 30). Now what comes back while the memory can give places up
is one of **your own** patterns on the track, or one of the garden's **two heard most recently**; the others are
left alone until the FM-1 writes over them - and when there is nothing to bring back the voice that plays lives on
until a place is given up. The mind knows as the garden's own only what it sowed itself since the project came; one
of those that has been silent for longer than the memory and still is not given up is held by something it cannot
see (a scene of a saved set, your hand): from then it comes back as yours do, so after SAVE THE SET the track's
patterns all go round again. **`memoria` at its top**
(1): nothing that played is ever written over, and the whole evening stays in the project - the garden of 0.45. And
a child that would be the same as a pattern the track holds is that pattern coming back. With MUTATE off (or the wind
at 0) nothing is invented at all: what ended comes back as it was. **0.47.1: on a new set too** - with an empty humus
and no wind nothing could be born of what plays, so nothing ended, and the humus never got its first seed: every pad
stayed red for ever. Now what a track plays is the garden's voice as it is: it lives, rests and comes back, and from
its first rest on the humus has something to give (HUMUS's author's again).

**Your hands.** A pattern you launch on a track of the garden's is the garden's voice for a life (a child that waited
in the queue gives way: the last word is yours). A hand that changes a track of the garden's (a step, BEAT, the dice,
COOK, a recording) and the garden leaves that track: it is yours. RACCOGLI on the hub's page keeps what a track
plays: a kept seed, and a pattern of the garden's becomes yours (it never writes there again). Births happen by
themselves only where the track is heard; a tap on a track's pad sows even on a silent or an empty one.

**0.46.1: the way back is yours.** A BACK in a phrase at whose end the garden brings its next pattern in (or
sends a voice to rest): the FM-1 does not run the garden's move on top of it - the phrase comes back as it was
heard, the garden sees that its pattern did not come in and goes on from there. Until 0.46.0 that track played the
garden's new pattern instead of the one called back.

**0.46.1: a bridge started again.** The page's *Riavvia il grid*, a Launchpad's cable, the pilot turned on or off: the
bridge starts again, and the garden with it. It now **keeps its tracks and its rules** (AUTO, MUTATE, FREEZE, OUTRO)
in `/run/sagga-giardino.json` and takes them up again if it starts within a quarter of an hour: the rules at once, each
track when the FM-1 says what its tracks are, if it is still what it was (its group, its role, with notes or without -
on an FM-1 that came back empty, or with another project, a track that is not what it was is not given to the garden
behind your back). What plays on a track taken up again is the garden's voice for a life; a voice that rested comes back
in by itself at the end of the phrase. Turned off on the hub's page, the garden forgets them. And the bridge now **asks
the FM-1 to say its STATO and its TRACCE again** when it starts (MOSSA DIMMI, the FM-1 of 0.46.1): until 0.46.0 an FM-1
that had already talked to a bridge told the next one nothing until a track changed - stopped, or in a quiet set, a
track given to the garden again stayed red and nothing was born. The FM-1 also says **when the music stops** (the page
said the garden was growing while nothing played, and the humus was not written then).

**The humus is the set's, and the set lasts until the player ends it (0.46.1).** The humus is kept on the SD card
(`humus.json.gz` with the projects) until **Set nuovo** on the hub's page: a bridge started again, a Pi turned off for
an hour or a week find it as it was. *Set nuovo* leaves only the seeds that were kept (marked as an older set's). It
does not grow for ever: it holds `semi` seeds (256), the oldest that was not kept gives its place to the new one, and
a fresh seed weighs more than an old one (half as fresh every twenty minutes, never under 0.4). The hub's page shows
the humus; a seed can be kept, left, thrown away. 0.43's humus (HUMUS's own seeds) is left behind.

Until 0.46.0 a humus not touched for six hours was another set the next time the program started, and so was one last
touched *after* "now" - a clock that went back. But a Pi has no clock of its own, and RaspiMIDIHub's (the system mounted
read-only, no network) seems to start again from the same time at every power-on - the files of the bench runs made from
November to December all carry the date of October 26: there every power-on was a new set, between a sound check and the
concert too, and on a Pi that keeps its clock at a clean shutdown the humus stayed for days. Now the time the Pi is off
counts for nothing: when the humus is taken up and anything in it is after "now", all its times move back by as much -
the seeds keep their order and the ages they had, and what ends from now on is newer than all of them (the oldest seed
is the one a full humus lets go: with yesterday's seeds in the future, this evening's would go first). A clock that went
on is believed.

It is written when the music stops, every ten minutes while it plays, at the end; and, 0.46.1, within two seconds of
a change while nothing plays (*Set nuovo*, a seed kept or thrown away, the seeds of a project that was changed): a
Pi on a battery is turned off by its cable, and the end is never reached.

**0.46.1: one OUTRO when the pilot leads.** The AUTO view has two pads called OUTRO. The pilot's (row 1, pad 13)
closes the piece: a phrase of the melodic tracks alone, the energy at 0, and the transport stops; then every track is
back. The garden's (row 2, pad 16) takes the garden's tracks out one by one, and the music goes on. Each works
alone. Together they did not: with the pilot leading, the tracks the garden's OUTRO had taken out came back with the
pilot's next sections - a track that leaves at the same boundary as a section's group is that section's to bring
back, and the section DROP's own DROP move brings every track in - while the pad said "all out" and the garden did nothing more (seen in
the co-simulation: all four back in four phrases). So **while the pilot is on there is one OUTRO, its own**: a tap on
pad 16 is not handed to the garden - the bridge asks the pilot for its OUTRO, as pad 13 does - and the pad shows the
pilot's OUTRO (red while it comes, lit while it plays). And **the garden holds still** from the moment the OUTRO is
coming with the next phrase until the piece is over, as with FREEZE: nothing is born, nothing comes in or goes to rest
in the phrase that ends the piece, no voice grows older - whether the OUTRO was asked from either pad, comes as the
plan's own last phrase, or is tapped on row 1 with the pilot off; the page says so, and when the piece is over the
garden goes on from where it was. An OUTRO of the garden's own that is on when the pilot is turned on is over (a new
garden, as a second tap: the piece that begins has its voices). With the pilot off pad 16 is the garden's own OUTRO,
as ever. The Pi's side alone: `sagga_grid_bridge.py` links the two when both are in it (`pilot_ending`,
`GardenSeat.link_pilot`); the garden's worker is told what the pilot is at (a line `pilota`: guida, fine).

It is off unless the hub's page says so (IL GIARDINO: Acceso writes `giardino.txt` with the projects and starts the
bridge again; `--giardino` from the command line). Its settings, if any, are `giardino.json` there: **the climate** -
`acqua` (0-1: how long a voice lives), `vento` (0-1: how much a child is moved), `incrocio` (0-1: how often it has two
parents), `innesto` (0-1: how much a seed of another track that does the same job weighs; 0 never), `riposo` and
`respiro` (0.45, above), `memoria` (0.46, above: 0-1 - the last 0 to 64 phrases of the journey stay whole; 1: all of
it) - which the page's seven sliders play while the garden runs (taken at once, and written there) -, and `insieme`
(2), `fine_frasi` (4: OUTRO is over in that many phrases), `minimo_battute`, `semi` (how many the humus holds: 256),
`ricicla` (0 / 1: only for an FM-1 before 0.46, which has no memory to keep - 1 lets the garden write over the oldest
of its own, as 0.44 did; a `giardino.json` of 0.44 that says 0 and no `memoria` still means all of it). It runs in a process of its own (another
core of the Pi 4, nice 5): the bridge's timing never waits for it, and a garden that ends or hangs never stops the
bridge - it is off, and the page says so. It needs **the FM-1 of 0.44** (protocol 3: what the tracks play, a pattern
read while it plays, a pattern taken as a proposal, a move queued); with an older FM-1 it takes no track and the page
says to update it. The life of a voice and the proposals from nothing need **the FM-1 of 0.45** (protocol 4: RIPOSO,
PROPONI, VIGORE): with one of 0.44 the garden has its manners and nothing else - nobody rests, every voice comes in
whole, an empty track waits for the humus - and the page says so. The journey's memory needs **the FM-1 of 0.46**
(protocol 5: a sowing says how many phrases stay whole, STATO says how many the trail holds): with an older one a
full track gets nothing new, and the page says so. HUMUS REGISTA 1.0 installed (it puts its own regista in the bridge): the garden and the pilot stay
off - its `disinstalla.sh` takes it away.

On the grid: the **AUTO** view, **row 2**:

| pad | |
|---|---|
| 1-12 | the tracks: lit, the garden's, its voice playing; red (passing), a pattern is on its way - being born, a proposal waiting, queued - or the track waits for something to end (an empty humus). A tap: the track is the garden's (its first child comes at the next boundary) / the garden leaves it (the track plays on what it plays) |
| 13 | AUTO: a voice that has lived its phrases gives way to its child. Off: a voice stays until you ask (leave the track and give it again: one birth) |
| 14 | MUTATE: a child is moved from its parents. Off: what ended comes back as it was |
| 15 | FREEZE: nothing is born, nothing comes in - what plays stays |
| 16 | OUTRO: the garden's tracks go out within four phrases (`fine_frasi`), by role - leads and arpeggios, percussion, hats, the snare, the basses, the kick, and the chords last, the longest notes at the very end; 0.45: the ones that go next wither first (red while they go, lit when all are out); a tap again: a new garden. **0.46.1: while the pilot is on it is the pilot's OUTRO** (red: it comes; lit: it plays) |

### 1.2 What to set in RaspiMIDIHub

The bridge needs **no cell in the routing matrix**: it opens the FM-1 and the two Launchpads itself through ALSA,
next to the hub (ALSA lets several programs listen to one port). RaspiMIDIHub lists only real MIDI devices and its
own plugins, so the bridge does not appear in the matrix, and that is normal. In the matrix, once:

1. **Launchpads: no connections at all**, in either direction. A fresh hub connects new devices to nothing
   (Settings, "Default routing"); if yours is set to all-to-all, or an older config connects them, clear their row
   and column. Otherwise the hub would feed the FM-1's notes into the pads, which a Launchpad in programmer mode takes
   for LED colours, and the pad presses into the FM-1 and the synths.
2. **FM-1 -> synths: block channels 15 and 16** (one USB port). Tap the FM-1 -> synth cell, *Edit*, and in *MIDI
   Channels* tap 15 and 16 so that their dots turn red (red drops the channel). The grid link rides on those two
   channels and a note on channel 16 *is* a note. Do it for every connection that starts at the FM-1. SAGGA SEQ's
   tracks use channels 1-14 only for this reason; clock, start and stop are not channel messages and still pass.
   Nothing at all is sent on 15 / 16 until the bridge has attached. **With USB PORTS 2** none of this: connect the
   synths to the FM-1's **port 1** only (all 16 channels are tracks there) and leave port 2 to the bridge and the
   remote.
3. **Synths -> FM-1**: as you like (notes for recording, clock if the FM-1 is slave), but **block channel 14** there
   too: since 0.5 the CCs on channel 14 are SAGGA REMOTE's commands.
4. **SAGGA Remote / SAGGA Mutes -> FM-1** (if you use the phone remote: tools/raspimidihub/README.md; with USB PORTS 2:
   to port 2). 0.18: and **the FM-1's port 2 -> each SAGGA page** (Remote, Mutes, Engines, Mod, Live): the values
   the FM-1 sends back, so that the tablet's knobs move with the FM-1's.
5. *Save Config.*

The hub sends a MIDI-CI inquiry (a universal SysEx message) to every bidirectional device when it connects. The
FM-1 firmware ignores SysEx that is not its own (the update protocol, and the project dumps that start with
`7D 53 47`). If a Launchpad ever acts oddly right after the hub
starts, the hub can switch the probing off for it (`midi2.ci_disabled`, hub manual chapter 5).

### 1.3 Why it is a program and not a hub plugin (and what the plugins of 0.5 do)

The two plugins of 0.5 (tools/raspimidihub, SAGGA Remote and SAGGA Mutes) are not the grid: they are pages of
buttons and faders for the phone that send SAGGA REMOTE's CCs on channel 14 (docs/SAGGA-SEQ.md).

RaspiMIDIHub plugins can send SysEx (`send_sysex`) and receive notes and CCs, so a plugin could do this job, in two
instances, one per Launchpad. I did not build it: a plugin has one input and one output port per instance, would
have to be copied into the hub's plugin folder on the read-only system, and I cannot run the hub here to try it. The
translation itself (`Bridge` in the script) does no I/O of its own, so it could be wrapped later.

## 2. The protocol (SGP, version 1)

Plain channel messages on the FM-1's USB MIDI port, so any router passes them. x = 0..15 (left to right),
y = 0..7 (top to bottom).

| direction | message | meaning |
|---|---|---|
| to FM-1 | `9F  y*16+x  vel` / `8F ...` | pad down (velocity > 0) / up (velocity 0, or Note Off) |
| to FM-1 | `BE  id  127/0` | button `id` 0..31 down / up |
| to FM-1 | `BF 118 127` | attach: the FM-1 forgets what it sent and repaints every LED |
| to FM-1 | `BF 118 64` | keep-alive, once a second (it also attaches if the FM-1 is not attached, e.g. after a reboot) |
| to FM-1 | `BF 118 0` | detach |
| from FM-1 | `9F  y*16+x  role` | pad LED `role` 0..15 (see below) |
| from FM-1 | `BE  id  role` | button LED |

* **Time-out**: if the FM-1 hears nothing from the grid for 3.5 s it detaches by itself (it lets go of held
  buttons such as FILL, and stops sending LEDs). The bridge's keep-alive prevents that.
* **LED traffic is polite**: changed LEDs only, at most 8 messages every 20 ms, never when fewer than 28 of the
  64 slots of the USB output queue are free (notes and clock always have room), and one LED is sent again every
  100 ms when nothing changed so a dropped message heals itself. The bridge sends every LED to the Launchpads again
  every two seconds, as midigrid refreshes them now and then.
* A full repaint (attach) is 160 messages, about half a second.
* Buttons: 0-7 top row of the left Launchpad, 8-15 top row of the right one, 16-23 and 24-31 the side columns
  (left, right), each from the top.

### LED roles

The colours live in the bridge (`ROLE_RGB`), not in the firmware. (`--model mk2` has no RGB: it takes the nearest of
the palette colours in `MK2_PALETTE`.)

| role | name | used for |
|---|---|---|
| 0 | OFF | nothing |
| 1 | FAINT | a step slot that is off, an unused button |
| 2 | DIM | an inactive control |
| 3 | ON | a step that is on, an active control |
| 4 | ACCENT | a loud step (velocity 110+), the top of a bar |
| 5 | PLAY | the playhead, REC armed |
| 6 | CURSOR | the selected step (on), the current view / track |
| 7 | BLUE | steps on past the pattern length, gate and nudge |
| 8 | MUTED | a muted track |
| 9 | PEND | queued (pattern, scene): the bridge blinks it |
| 10 | FILL | FILL held |
| 11 | WHITE | the current value in a row of choices |
| 12 | CYAN | chance, random density |
| 13 | VIOLET | chord / arp choices |
| 14 | ORANGE | the selected step (off), tools, ratchet |
| 15 | YELLOW | solo, a marker |
| 16 | TAIL (0.12) | a step a long note covers (the note before it still rings): a dark green, so the note reads as one block |
| 17 | TIE (0.12) | a step tied to the next (legato): a lighter green |
| 18 | GHOST (0.24) | a **copy** that plays: the pattern going round again in a track longer than it is (a dim blue-green; on the red-green Launchpads a medium green). A copy at rest is a rest as any other. A bridge older than 0.24 shows it DIM |

## 3. What the pads do

[![The legend's first page: the two Launchpads in the --frame layout, the 32 buttons and the map of the views](grid-legenda.png)](SAGGA-GRID-LEGENDA.pdf)

*The views one page each, with an arrow for every row: [the legend](SAGGA-GRID-LEGENDA.pdf) (Italian).*

Seventeen views share the 128 pads; the 32 buttons never change. **SHIFT** is button 7 (hold): with it, every button
does its second job, and the buttons that have one turn orange while SHIFT is held. **0.5.1: SHIFT tapped twice
quickly, with nothing else pressed, stays held** (yellow): the grid with one hand; tap it once more to let it go. The FM-1's screen shows the
view on its last line (`G:STEP`, `G:CC`, ...).

**0.31, THE GROUPS.** Where a row is the twelve tracks (pad 1 = track 1), **pads 13-16 are the groups**: 13 **DRUMS**
(orange: the DRUM tracks), 14 **BASS** (blue: a BASS, SUB, RUMBLE or LOG DRUM role), 15 **MELODIC** (cyan: the rest),
16 **ALL** (white: every track; on KILL, all but the selected track). A pad does to every track of its group what the
row does to one; a group with no track is dark and its pad says so on the FM-1's screen (`NO DRUM TRACK`). The same
groups are PERF's white keys 13-16 on the FM-1 and the remote's CC 60-63, 76-79, 102-105 (SAGGA-SEQ.md). Until 0.30
those pads, and the rows of tracks 13-16 in the bank of 9-12, were dark.

### Buttons (always)

| id | button | with SHIFT |
|---|---|---|
| 0 | PLAY / STOP | CONTINUE from where it stopped (the receiver gets the Song Position) |
| 1 | REC arm | the **PROJ** view; in PROJ: the **LIB** view |
| 2 | FILL (hold) | the other bank of tracks (1-8 / 9-12: 0.28, twelve tracks) |
| 3 | UNDO / REDO of the last tool (a dice waiting: BACK) | the **FX** view |
| 4 | the **STEP** view; in STEP: the **DRUM** view | the **CC** view; in CC: **FOLLOW** (0.18; PICK until 0.17) |
| 5 | the **PERF** view; in PERF: the **SONG** view; in SONG: **MOVES** (0.30; VIAGGIO until 0.29: only the name changed); in MOVES: **AUTO** (once a regista has spoken), then PERF. (0.9-0.16: with VIAGGIO on, the button opened VIAGGIO first; 0.17: PERF first, always) | the **LFO** view |
| 6 | the **TRACK** view; again: **TRACK 2**, again: **TRACK 3** | the **BEAT** view; again: the **EUCLID** view |
| 7 | SHIFT (0.18: cyan while the grid FOLLOWs the FM-1) | |
| 8-15 | select track 1-8 of the bank (blue: bank 2; 0.28: it has four, 9-12). **0.31: in bank 2, buttons 12-15 (the 5th-8th) are the mutes of tracks 9-12** (green plays, red muted, blinking: waiting for the QUANTISE, yellow: solo) | solo that track (0.31: buttons 12-15 in bank 2, the solo of 9-12) |
| 16-23 | pattern 1-8 of the selected track, queued to the end of its loop (**0.36: violet, the pattern written and not played**) | copy the pattern shown there (UNDO takes it back) **and write it - the track plays on (0.36; until 0.35: the playing pattern copied, the track still written where it played). On the pattern that plays: written where it plays again** |
| 24-31 | scene 1-8 of the bank the scene cursor is in (1-8, 9-16, 17-24, 25-32: 0.30), queued to the next bar | store the scene |

A view button is amber when its view is shown, violet when its SHIFT view is, cyan for DRUM and SONG, accent for MOVES, white for AUTO. While stopped, pattern and scene
changes apply at once.

### STEP (the selected track)

| rows | pads |
|---|---|
| 1-4 | the 64 steps, 16 a row (0.8: what you hear; cyan a hit the live layer adds; **0.24: blue-green, a COPY - the pattern going round again in a track longer than it: it follows the pattern until you write on one, then they are all steps of yours**). Tap: on / off (the step becomes the cursor). **Hold one and press another: the note between them** (0.11: the first step plays that long, both counted; the FM-1's SEL + FX tapped first (0.12; FX alone in 0.11): the track loops between them instead, the first one stays as it was). Hold alone half a second: select without changing it. SHIFT + pad: the pattern ends here. Outside the loop: dark (blue if the step is on). 0.12: the steps a long note covers are dark green (TAIL), a tied step light green (TIE): a long note is one block. On a BREAK track the steps are slices: the note row (row 8) is the 16 slices. |
| 5 | velocity of the cursor step, 16 levels. **0.33: rows 5-7 (and their SHIFT) never switch a step on** - the value is the step's, and it plays with it when a note (row 8) or its pad lights it. Until 0.32 each of them lit a step that was off |
| 6 | chance, 6 % .. 100 %. **SHIFT: the condition** ALL, 1:2, 2:2, 1:4, 2:4, 3:4, 4:4, FILL, !FILL, 1:3, 2:3, 3:3, 1:8, FIRST, PRE, !PRE (0.10) |
| 7 | left: ratchet 1..8; right: gate 12 % .. 100 %. **SHIFT** (0.10): pad 15 **PLAIN** (no EXPO from this step), pad 16 **TIE** (the note holds into the next step, legato) |
| 8 | notes. Chromatic from C3 (SEL + OCT on the FM-1 moves it), or, on a track that follows the key, **the notes of the scale from its root**: two octaves and more, nothing out of key; the roots are white. Tap: that note (you hear it). SHIFT + tap: add / remove a note, a chord of up to 4 |

### DRUM (STEP again: the eight tracks of the bank, one per row; 0.28: bank 2, four rows)

| pads | |
|---|---|
| tap | that track's step on / off (it plays the track's note: which drum it is) |
| hold half a second | select that track and that step (it stays as it was): the FM-1's knobs edit it |
| SHIFT + pad 1-4 (any row) | the page of 16 steps (a track of 16 steps always shows its 16) |
| SHIFT + another pad | select the track of that row |
| **bank 2, rows 5-8** (0.31) | **the force of the steps** of tracks 9-12, row 5 under row 1 (T9) ... row 8 under row 4 (T12). A tap: NORMAL -> ACCENT -> GHOST -> NORMAL (velocity 100, 124, 45: the library's three; `T9 STEP 5: ACCENT`); a step that is off comes on, ACCENT. Bright: an accent, lit: normal, dim: a ghost, dark: off or past the length, red: the playhead. SHIFT + a pad: that row's track |

Lit: green a hit, bright an accent, red the playhead, amber the cursor of the selected track, dark beyond a track's
length, dim red a muted track's hits.

### PERF (the eight tracks of the bank, one per row; 0.28: bank 2 is tracks 9-12, rows 1-4)

| column | pad |
|---|---|
| 1 | mute (blinking: queued, MUTE QUEUE) |
| 2 | solo |
| 3-10 | pattern 1-8 (green = playing, blinking = queued, **violet = written and not played, 0.36**). **SHIFT + a pad (0.36): that track is selected and WRITES that pattern, it plays on** (the FM-1's SEL + PRESETS); SHIFT + it again: written where it plays. **0.41: what is written there is not heard** - a part loaded there (the BEAT view, KIT, BAND, the dice) writes its steps and waits: the track takes its swing, its GROOVE and the rest when that pattern plays ([SAGGA-SEQ.md](SAGGA-SEQ.md), "The pattern you write") |
| 11 | **RETRIG** (0.5.1): the track starts again from its first step on its next step (blinking until then) |
| 12 | **KILL** (0.5.1) while held (SHIFT: latched); its notes stop at once |
| 13-16 | where the track's playhead is (four positions); tap: select the track |

**0.31, bank 2: rows 5-8 are the set at hand** (until 0.30: dark):

| row | pads |
|---|---|
| 5 | scenes 1-16: a tap brings the scene (at the QUANTISE; blinking until then), SHIFT + tap stores it. Lit: the cursor's scene; dim: its bank of eight |
| 6 | scenes 17-32, the same |
| 7 | snapshots 1-16: a tap recalls (at the QUANTISE), SHIFT + tap stores. Cyan: stored, red: the one playing, blinking: waiting; with SHIFT the empty ones orange |
| 8 | the mutes of tracks 1-12 (pads 1-12; red muted, blinking waiting, yellow solo; SHIFT + pad: solo) and **the groups** (13-16): a tap and the group goes quiet if any of it plays, else it comes back; 16: ALL ON (no mute, no solo). Lit while some of the group plays (16: while every track plays). SHIFT: the group's solo (16: no solo); with SHIFT they are lit while all of the group is in solo |

### TRACK (the selected track)

| row | pads |
|---|---|
| 1 | the 16 tools: CLEAR, REVERSE, SHIFT <, SHIFT >, RANDOM (0.27: a roll of the dice), **EUCLID LIVE on / off**, **WRITE LIVE**, UNDO, COOK (0.11: towards the next variation; **SHIFT: the random COOK**), BEAT, **pad 11: nothing** (0.40: dark, `PROG IS GONE: BEAT A CHORD` - PROG until 0.39), COPY, PASTE, DOUBLE, INVERT, HUMANIZE, on the scope (their settings: BEAT view) |
| 2 | arp mode (13: BLOCK, UP, DOWN, UP-DN, DN-UP, UP&DN, CONV, DIV, RND, WALK, PLAYED, THUMB, PINKY); octaves 1-3 (14-16) |
| 3 | swing 50 .. 75 % (1-8); direction FWD, REV, PING, RND (9-12); transpose -12, -1, +1, +12 (13-16; SHIFT: back to 0) |
| 4 | division 1/1 .. 1/32T (1-13); the track FREE / IN KEY (cyan) / DRUM (amber) (14; 0.12-0.36: BREAK too; **0.37: no TAPE, no BREAK** - a TAPE or a BREAK track of a project made before goes to FREE); **0.25, the polyrhythms: five (15) or seven (16) steps in the time of four** - a tap: of the value the track had (four quarters from 1/4, four eighths from 1/8, else four 16ths); again: the next of the three; violet, white the one that is on; a pad 1-13 goes back to a plain step. (Mute and solo: the PERF view) |
| 5 | length 4, 8 .. 64 (0.11: playing, at the bar - 0.25: the metre's bar, GLO 4 on the FM-1 -; **0.24**: a longer track has the pattern go round again in its new steps - the copies, whatever lengths came before - and a shorter one keeps the pattern whole after the loop). SHIFT: the loop start 1, 5 .. 61 |
| 6 | humanise: timing 0 .. 50 % (1-8), velocity 0 .. 50 (9-16) |
| 7 | velocity offset -63 .. +63 (the middle pad: 0); **0.32, pad 16: every track's VEL OFFSET back to 0** (orange while some track has one; 0.32.1: it asks first - the pad again within three seconds does it) |
| 8 | nudge of the cursor step -50 .. +50 % (left of the middle: early); **0.32, pad 16: every step of the pattern back on the grid** (no nudge; orange while one has; UNDO takes it back) |

### CC (the CC lanes of the selected track; SHIFT + STEP)

| row | pads |
|---|---|
| 1-4 | a bar per step of the page: the value the selected lane locks on that step (top row 127, then 80, 48, 16). Tap a level: lock it. **0.33: the step is NOT switched on** (until 0.32 it was: a note with every lock) - on a step that is off the bar is dim, and the lane goes TRIGLESS by itself, so the lock is sent all the same, with no note. Tap the top of a bar again: no lock |
| 5 | lane 1-8 (pads 1-8; 0.28: eight lanes, six until 0.27 - 0.31: lanes 7 and 8 lit like the others, 0.28-0.30 drew them dark); page of steps 1-4 (pads 9-12); **0.32: COPY the lane (13: its locks in the pattern), PASTE it onto the lane shown (14; cyan: one is copied), the lane in every pattern of the track (15)**; clear the lane in the whole pattern (16) |
| 6 | the lane's CC number: 1, 5, 7, 10, 11, 12, 13, 64, 71, 72, 73, 74, 75, 91, 93, 94. **SHIFT + any: LEARN** (move a knob of the synth; the row blinks while it waits) |
| 7 | the lane's base value 0 .. 127 (where it goes back after a lock) |
| 8 | lane off (1); no base value (2); **0.32: the lane's mode - NORMAL (3), SLIDE (4), TRIGLESS (5), NRPN (6), the same as ENV K4 (white: on); its tools, over the pattern's loop: RAMP UP (7), RAMP DOWN (8), UP AND DOWN (9), AT RANDOM (10), UPSIDE DOWN (11), the locks A STEP EARLIER (12) / A STEP LATER (13) round the loop, SMOOTHED with their neighbours (14), HALFWAY TO THE BASE (15; no base: 64), the page shown CLEARED (16)** - UNDO takes each back; a tool that needs locks on a lane with none says `LANE 2: NO LOCK IN THE LOOP` |

### FOLLOW (CC again; PICK in 0.12-0.17): the grid goes with the FM-1

**FOLLOW** (0.18): from SHIFT + STEP twice on, the grid's view **goes with the FM-1's page** - a quarter of a second
after the page changes (a button tapped in passing moves nothing):

| the FM-1 | the grid |
|---|---|
| the steps (no group held, no window) | STEP |
| PERF (GLO tapped, or held) | PERF; on page 3: the MOVES view |
| LFO held or its window | LFO |
| FX held or its window | FX |
| ENV held or its window | CC (the lanes) |
| EDIT held or its window | STEP |
| HOME, SEQ, ARP held or their window | this view: the four knobs of the page |
| SAVE held | the view stays |

The grid is always on the FM-1's track (the tablet has a track of its own: SAGGA-SEQ.md, channel 12). A view chosen
by hand with a button stops FOLLOW; SHIFT + STEP twice: it follows again. While it follows, **SHIFT is cyan**; on this
view STEP is yellow.

The view: the four knobs of the page open on the FM-1 (a group held or the **window** a tap opened - HOME, SEQ, EDIT,
ENV, LFO, ARP; PERF's page when PERF is on; HOME's when nothing is), a knob a row, as the FM-1's PICK keys set them
(SAGGA-SEQ.md, PICK).

| row | pads |
|---|---|
| 1-4 | K1 .. K4: the white keys of PICK. A list or a count: items 1-16; a length: 4, 8 .. 64; a root or a note: the keys from F3; semitones: F3 = -12 .. ; a percentage: 10 .. 100 % on pads 1-10. The pad of the value now is **white**; the valid pads green (K1), blue (K2), violet (K3), orange (K4); a knob the keys cannot set (a velocity, a CC value): a faint row |
| 5-8 | **0.18, a knob of the track: the same knob across the tracks** (0.28: twelve; **0.31: pads 13-16 the groups** - the value to every track of the group, `MELODIC: LENGTH AS T1`; lit when the whole group has it), pad 1 = track 1: the FM-1's track **white**, the tracks with its value lit (green, blue, violet, orange), the others faint. **A tap: that track gets the value** (the knob turned for it, so lengths wait for the bar, patterns for the QUANTISE, and the screen says `T3 LENGTH AS T1`); **SHIFT + a tap: the FM-1 goes to that track**. A knob that is no track's (the key, the energy, the genre, the morph, the LFOs, a step's notes), and the track's MIDI channel and a scene's PROGRAM (a synth's: never copied by a tap): the black keys 1-10 of PICK there, as in 0.12-0.17 (pads 1-10; items 17-26, the odd lengths 3 5 6 7 9 10 11 13 14 15, the sharps); **0.32, pads 11-16 past them (dark until 0.31): items 27-32 of a list or a count (a USER PROG chord's shapes, ARP 5 K4), the lengths 17 18 19 21 22 23 (a chord's length, ARP 6 K3)**; a pad that is no value of the knob says `PUSH: NOT A VALUE OF IT` |

The knobs across the tracks: HOME 1 LENGTH, DIVISION, TRANSPOSE; HOME 2 all four; HOME 4 all four; HOME 5 the note,
velocity and gate lengths; HOME 6 (MIDI FX), HOME 7; PERF 2 PATTERN and LENGTH; SEQ 1 PULSES, ROTATION, FAMILY; SEQ 4
and 5 (EXPO); the BREAK's page (SEQ 7, on a BREAK track of an old project); ARP 1 and 2 all four; ARP 3 FOLLOW; ARP 4 FOLLOW's way; ENV the lane's CC and its
mode.

A pad sets the knob (the knob is turned by the difference, so its messages and the bar line it waits for are the
same) and puts it in focus for the FM-1's keys. Turn the window's pages on the FM-1 (OCT- / OCT+). SHIFT + STEP once
more: CC again (and FOLLOW stops).

### LFO (SHIFT + PERF)

| row | pads |
|---|---|
| 1 | the 16 LFOs: tap one to select it, tap the selected one to switch it on / off (green: on) |
| 2 | shape: sine, triangle, ramp up, ramp down, square, S&H, smooth random, decay (1-8); destination: CC, velocity, gate, chance, timing, swing (9-14); retrigger (15); invert (16) |
| 3 | rate: 16 bars .. 1/32 |
| 4 | depth |
| 5 | centre |
| 6 | phase |
| 7 | target: MIDI channel 1-14 (1-16 with two USB ports) for a CC LFO, else track 1-12 and **0.31: the groups** (13-16: DRUMS, BASS, MELODIC, ALL; white: the one the LFO moves; `LFO ON DRUMS`) |
| 8 | CC number (the same 16 as the CC view). **SHIFT + any: LEARN** |

### BEAT (SHIFT + TRACK): the library, the generators, the dice, EVOLVE (0.8)

| row | pads |
|---|---|
| 1 | genre 1-12 (**0.38: pad 12 of page 1 is DUB, lit again** - 0.33-0.37: EXPERIMENT's pad, dark, no genre to choose). **0.29**: page 1: techno, hard techno, dub techno, house, UK garage, UK funky, dubstep, jungle, reggaeton, batida, gqom, **dub** (0.38; until 0.37 experimental); page 2: **hyperpop** (0.38; until 0.37 electro), drum+bass, balani, footwork, trance, UK drill, hardcore, phonk, baile funk, merengue, **0.31: pad 11 a genre at random** (another one; yellow), **pad 12 THEORY back to as written** (**0.35**: cyan while SEQ 8's DENSITY, LISTEN, MUTATE or TENSION bends the parts, dim at their middle; pressed: the four to their middle, the drift gone; 0.31-0.34: the SOURCE LIBRARY, THEORY, FREE) (22 genres: grime, bassline, afro house and amapiano went into others; until 0.28 25, on three pages; 0.38: experimental and electro left, dub and hyperpop in their places); **PAGE** (13: blue page 1, cyan page 2); **LOAD** (14: BEAT on the scope; again: the next variation); **KIT** (15; SHIFT: **BAND**); **DICE ALL** (16) |
| 2 | the genre's **parts** (0.11: its band, violet, then KIT - **0.40: no PROG between them**; **0.33: then KIT+BASS, IN KEY, BAND** - what BEAT loads of the band: its drums, its drums and basses, all but its drums, all of it, each part on its track of the set; **the part lit is the selected track's instrument**, until a pad says another; more than nine: pads 1-8 a page, pad 9 the next page); **scope**: this track, bank, all, drums, melodic, CUSTOM (10-15); **WRITE LIVE** (16, orange while the track has a live layer) |
| 3 | the genre's **progressions** 1-6 (cyan: playing; 0.29: 7 and 8 are on the MOVES view and ARP 3 K2); **HARMONY** on / off (7); bars a chord (8: the progression's own, 1, 2, 4, 8) - **0.31: fixed, 0.29-0.30 took eight progressions here and pads 7-8 were PROG 7-8**; **FOLLOW** this track (9); **variations 1-6 / 7-12** (10: the page; 11-16). (0.23-0.34, SOURCE THEORY or FREE: the engines' **seeds** were in their place; 0.35: the engines are on no panel) |
| 4 | **DICE** SEQ, CC, LFO, GROOVE, ALL (1-5); **KEEP** (6); **BACK** (7); targets RHYTHM, +NOTES, +CC, +NOTES+CC, +CC+LFO, ALL (9-14); **the roll before / after** (15 / 16, yellow when there is one) |
| 5 | **EUCLID pulses** 1 .. 16 of this track, heard at once if EUCLID LIVE is on (cyan: live; 0.16: off, set up for EUCLID LIVE to start it); with scope CUSTOM, track membership 1-12 (**0.31: 13-16 a group in or out**, `SCOPE + DRUMS`). **SHIFT: rows 5-6 show the pattern LOAD would bring** |
| 6 | EUCLID rotation 0 .. 15 |
| 7 | random density 10 .. 90 % (1-8); heat 5 .. 90 % (9-16) |
| 8 | **EVOLVE** on / off (1); **FREEZE** (2); **REVERT** (3); DRIFT (4; 0.27: EVOLVE's RETURN at 0, and back); every 1, 2, 4, 8, 16 bars (5-9); amount 5 .. 80 % (10-16) |

### EUCLID (BEAT again, 0.8): the eight tracks of the bank (0.28: bank 2, four rows)

| pads | |
|---|---|
| 1 of a row | EUCLID LIVE of that track on / off (red: live and heard, dim red: live but muted) |
| 2-16 | pulses 1-15, heard at once if the row is live (0.16: off, they set it up, READY: pad 1 starts it); **SHIFT**: the rotation 0-14 |
| **bank 2, rows 5-8** (0.31) | under the rows of tracks 9-12: pad 1 **the FAMILY** (EUCLID cyan, TRESILLO orange, NUMERIC violet: SEQ 1 K3), pads 2-16 **the ROTATION** 0-14 without SHIFT (yellow: the one set; `T9 ROTATION 4`) |

Eight tracks of Euclidean rhythms, each its own, played over what is written. WRITE LIVE (TRACK row 1 pad 7, BEAT row
2 pad 16, SEQ + white 7) puts them into the patterns.

### SONG (PERF again)

| row | pads |
|---|---|
| 1 | 16 entries of the song (of 128 - 0.30; 64 until 0.29 -, the page of the one chosen): tap one to edit it (the one after the last: a new one). SHIFT + tap: the song jumps there |
| 2 | the scene of the entry, 1-16; **SHIFT: 17-32** (0.30; the entry's scene in the half not shown is blue). On the new one: it is added, for 4 bars |
| 3 | its length: 1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 16, 20, 24, 32, 48, 64 bars |
| 4 | SONG on / off (1); LOOP (2); INSERT a copy after it (3); DELETE it (4); **0.32: the entry a place earlier / later (5 / 6: `SONG 2 TO 3`); its tempo, the tempo now (7; cyan while it has one) / none of its own (8); SONG TEMPO (9: the song sets the tempo, SAVE 2 K2); its bars halved / doubled (10 / 11); SAVE THE SET (12, as SAVE + white 16)**; the entries' page back / forward (13 / 14: eight pages of 16); **0.32: the free entry after the last (15: to add one there); the song from its first entry now (16)**; SHIFT + 16: clear the song |
| 5-8 | the song bar by bar, 64 bars **from the first entry of the page** (0.30; until 0.29 the song's first 64), a colour per entry, red the bar playing; tap: the song jumps to that entry (off: the entry is chosen) |

The song starts with PLAY from its first entry, and changes scene on the bar line. Turned on while playing, it
starts on the next bar.

### MOVES (SONG again; 0.9, VIAGGIO until 0.29): the journey

The journey always runs (0.17: this view switches nothing on; until 0.16 a tap switched VIAGGIO on). See "The journey
and the MOVES" in SAGGA-SEQ.md for what the moves do; on the FM-1 they are PERF's page 3 (SEL + GLO).

| row | pads |
|---|---|
| 1 | the bars of the phrase (red: playing, lit: past, the last one in the FILL colour when a fill waits); any pad: **NOW** (stopped: the queue at once) |
| 2 | the 12 tracks: faint EMPTY, dim PROPOSED, lit IN, muted OUT; the selected one amber; red: LOOP records on it. **Tap**: a proposal (on an IN track nothing changes); **hold**: the dice; **SHIFT + tap** (0.10): the track's next **role** (KICK SNARE HAT PERC BASS CHORD ARP, or none: by its note) — the proposals follow it. **0.31, pads 13-16: the dice for every track of a group** (`THE DICE: MELODIC, 4 TRACKS`) |
| 3 | the queue: a track with a move waiting is lit; **tap**: IN / OUT at the boundary (the remote's CC 32). **0.31, pads 13-16: a group IN / OUT** - out if some of it is in, else in (16: every track that has notes, in; `QUEUED: DRUMS OUT, 6 TRACKS`); lit while some of it is in (16: all), blinking while a move of it waits |
| 4 | the moves 1-11 (FILL BREAK RISER DROP HALF DOUBLE THIN SWELL SWAP LOOP NOW; SHIFT: BREAK all / LOOP 4 bars; **0.24: SHIFT + HALF = SHORTER, SHIFT + DOUBLE = LONGER: every track's length half / twice**, at the phrase's end, stopped at once); **0.32: the phrase of 4, 8, 16 bars (12-14; white: the one it is; GLO 3 K2)**; 15 **BACK**; 16 **cancel** the last |
| 5 | the energy 0-100 (the bar: what sounds; the target in the waiting colour while it glides) |
| 6 | the patterns of the selected track (1-8): the one playing red, the proposals lit; tap one: SWAP (IN track) or IN at the boundary; **0.32: MOVES AT the phrase, every bar, every beat (9-11; white: the one it is; ALG); the genre - / + (12 / 13; K3), the key - / + (14 / 15; K4) - stopped at once, playing in the queue (blinking while they wait)**; 16: the dice |
| 7 | the progressions: **0.29**: 1-8 the genre's, 9-12 yours (violet; ARP 5 writes them), 13 DICE/PI, queued (0.17: with the HARMONY off, READY); 14-16 the chord playing, in turn (white: the progression's first). Until 0.28: 1-6 the genre's, 7-10 yours. **0.32: pads 14-16 are HARMONY on / off (14), LOCK (15), the bars a chord (16) - ARP 3 K1 and K3; stopped or with the HARMONY off they show those (lit: on, orange: locked); playing they show the chord and still do it** |
| 8 | the trail: 16 = this phrase, 15 = one back ... (queues BACK that far) |

### AUTO (MOVES again, 0.9; only when a regista on the Pi has spoken)

| row | pads |
|---|---|
| 1 | the 16 rules of the regista: off, lit (on), red (passing) as the Pi says (SysEx 54). Tap: SysEx 55 to the Pi; the LED flips at once until the Pi answers |
| 2-8 | **0.32: the MOVES view's rows 2-8** (the tracks, the queue, the moves, the energy, the proposals, the progressions, the trail; dark until 0.31): the journey at hand while the regista's rules are on row 1 |

**0.43: two rows of rules.** When the Pi lights 32 LEDs (SysEx 54), rows 1 and 2 are rules (17-32: REGIA TASTO 16-31)
and the MOVES page's rows 3-8 are under them; 16 LEDs, one row, as until 0.42. SAGGA's own: row 1 the pilot (1.1f), row 2
the garden (1.1g).

**0.42: with the pilot (1.1f) row 1 is the pilot's:**

| pad | |
|---|---|
| 1 | the pilot on / off. Red (passing): on and waiting - for PLAY, or for the phrase it starts at. Off: the tracks its section had taken out come back at the next bar |
| 2-7 | how long: 5, 10, 15, 20 (the default), 30, 60 minutes - lit, the one chosen. Tapped while the pilot runs: from now |
| 8 | nothing |
| 9-13 | GROOVE, DROP, BREAK, BUILD, OUTRO: lit, the section playing; red, the one coming. A tap: that section at the next phrase (in the phrase's last bar it is prepared already: at the one after), then the plan goes on (a BUILD goes into DROP, an OUTRO ends the piece). With the pilot off a section stays until another is tapped. 0.47.2: the pad of the section that plays says it again, whole, and is red until then; pad 10 is red whenever a DROP waits in the queue, yours too (0.47.3: with the pilot off and no section on as well). 0.46.1: with the pilot on, pad 16 of row 2 (the garden's OUTRO) asks for this OUTRO too |
| 14-16 | where the arc is: the intro, the body, the end |

Started with the FM-1 stopped, the first section is set at once and the piece starts at PLAY; started while it plays,
from the next phrase. STOP in the middle: the pilot waits, and at PLAY that phrase begins again.

### FX (SHIFT + UNDO): live

| row | pads |
|---|---|
| 1 | the 16 effects, **while held** (SHIFT + pad: latched, until SHIFT + pad again): FILL, stutter 2 / 4 / 8, half time, double time, reverse, freeze, random, octave up, octave down, fifth, max velocity, staccato (40 % of each note or ratchet), legato, kill all |
| 2 | **LOOP / REPEAT**: 1/32, 1/16, 1/8, 1/4, 1/2, 1 bar, 2 bars, 4 bars (1-8), 1/32T, 1/16T, 1/8T, 1/4T (9-12), **0.32: 1/16 dotted (13), 1/8 dotted (15)**; **ECHO on every track** (14, 0.8); **EXIT** (16). **A tap: a LOOP that stays** (the same pad again: off; another pad: that length). **Held: REPEAT**, and when you let go every track is where it would have been. The tracks of row 4 |
| 3 | **TRANSPOSE** the key -7 .. +8 semitones (pad 8 = 0): the tracks that follow the key, at the QUANTISE moment |
| 4 | which tracks LOOP and REPEAT take, 1-12 (none lit: all); **0.31, 13-16: a group in or out** (`LOOP / REPEAT WITHOUT DRUMS`; 16: every track), lit while all of it is in |
| 5 | **MORPH**: from the scene playing (1) to MORPH TO (16) |
| 6 | **kill** track 1-12 while held (SHIFT: latched); its notes stop at once, long ones too; **0.31, 13-16: kill a group** (16: all but the selected track), held or with SHIFT latched (`KILL BASS (STAYS)`); red while killed |
| 7 | **MORPH TO** scene 1-8 of the cursor's bank (1-8; 0.30: 17-24 with the cursor on 20); **QUANTISE** AUTO, NOW, BEAT, BAR, 2, 4, 8 BARS (9-15); **MUTE QUEUE** (16) |
| 8 | **TEMP** (1, held; SHIFT: latched); **RELOAD** (2); **RESTART** (3); **STOP at the end of the bar** (4); **SNAPSHOT 1-8 or 9-16** (5-12: the bank's eight; tap recalls at the QUANTISE moment, SHIFT + tap stores; green the one playing, blinking the one waiting); **CC CAPTURE** (13; **SHIFT + 13: the other eight snapshots** - 0.30; with SHIFT held pad 13 is yellow for 1-8, blue for 9-16); **SEND** the snapshot's sound (14); **PATCHES** (15, the Pi); PANIC (16) |

### PROJ (SHIFT + REC): the key, the slots, the tempo, the song

| row | pads |
|---|---|
| 1 | root C .. B (1-12); **0.32: the key a fifth down (13), a fifth up (14), its RELATIVE (15: A minor <-> C major), its PARALLEL (16: A minor <-> A major)** - the last two of a major or a minor key |
| 2 | scale: chromatic (key off), major, minor, dorian, phrygian, lydian, mixolydian, locrian, harmonic minor, melodic minor, major pentatonic, minor pentatonic, blues, whole tone, phrygian dominant, hirajoshi; **0.29, SHIFT + pads 1-5**: hungarian minor, double harmonic, lydian dominant, major blues, in sen |
| 3 | shift -24, -12, -7, -5, -3, -2, -1, 0, +1, +2, +3, +5, +7, +12, +24 semitones; **0.32, pad 16: THE KEY BEFORE** - the key as it was before the last change made on this view (root, scale or shift); again: back (yellow when there is one) |
| 4 | the mode of track 1-12: FREE, IN KEY (cyan), DRUM (amber), a tap moves to the next; **0.31, the MIDI channels**: 13 every track on its own (T1 on 1 ... T12 on 12; white while they are), 14 the DRUM tracks on channel 10 (General MIDI; **0.33: each drum track still on C4 takes the General MIDI note of its instrument, its steps with it** - since 0.33 a KIT leaves a drum on its track's note, C4, and on one channel they must differ; orange while they are) - 0.32.1: these two ask first (`EVERY TRACK ON ITS OWN CHANNEL? AGAIN: YES`), the pad again within three seconds does it -, 15 / 16 the selected track's channel - / + (as TRACK 3 row 8); a track that changes channel lets its notes go first |
| 5 | **the MASTER knob: TEMPO, MORPH, FILTER (1-3), 0.32: ENERGY (4)**; **the remote: OFF, CH 14, 13 + 14 (5; accent: 13 + 14)**; **0.32, the project's switches (lit: on): SONG TEMPO (6), MIDI IN PLAYS without REC (7), LONG PATTERNS - a phrase / the pattern repeats (8), the CLICK off, with REC, always (9), the COUNT IN 0, 1, 2 bars (10), MUTE QUEUE (11), SCENE METRE (12), the PROFILE FULL, SIMPLE, STAGE (13)**; BAKE the key into the patterns, press twice (14); all tracks but the drum tracks follow the key (15); none (16) |
| 6 | slot 1-8 (1-8); SAVE, press twice (9); LOAD, press twice (10); **0.32: CLEAR the slot, twice (11)**; **EXPORT** the project to the Pi (12); **0.32: the Pi's setlist - the file before / after the one loaded (13 / 14, as LIB's 1 / 2); SAVE OVER the file loaded from the Pi, twice (15); a NEW PROJECT, twice (16: every setting at its default, as LOAD on an empty slot; the slots stay)** |
| 7 | tempo -10, -1, +1, +10 (1-4); **TAP** tempo (5); REC quantised / free (6); master / slave clock (7); **0.32: the tempo halved (8) / doubled (10), from 30 to 300**; unmute all (9); **0.32: the tempo 90, 100, 120, 128, 140, 174 (11-16; white: the one it is)** |
| 8 | jump to bar 1-16: playing, the tracks go there at once; stopped, SHIFT + PLAY then continues from there. As the master it sends the Song Position |

### TRACK 2 (TRACK again, 0.5): the loops of the parameters, the programs

| row | pads |
|---|---|
| 1 | the loop of the **notes**: 1-16 steps (SHIFT: 17-32; longer: HOME page 4); the length it has, again: back to the track's loop |
| 2 | the loop of the **velocities** |
| 3 | the loop of the **gates** |
| 4 | the **Program Change** of the track's channel in the scene of row 5: 1-16 (SHIFT: 17-32; the rest: HOME page 4); again: none. Sent at once |
| 5 | which scene's program row 4 sets: 1-8 of the bank (0.30: the cursor's bank - 25-32 with the cursor on 30; **0.32: the bank on pads 9-12**, scenes 1-8, 9-16, 17-24, 25-32, opening on the cursor's); **0.32: this scene's programs in every scene (13), this scene without programs (14), this channel's program in every scene (15)** - 0.32.1: 13 and 15 write all 32 scenes and ask first, the pad again within three seconds does it -; 16: send that scene's programs now |
| 6-8 | the three loops: red the step they play, dim how long they are (dark: they follow the track); **0.32: a tap - that loop goes on from that step** (`NOTE LOOP FROM STEP 3`) |

The colour of a bar is its page: green 1-16, cyan 17-32, blue 33-48, violet 49-64.

### TRACK 3 (TRACK 2 again, 0.8): the selected track's chords, MIDI FX, algorithm

| row | pads |
|---|---|
| 1 | voicing CLOSE, INV 1, INV 2, DROP 2, OPEN (1-5); strum -50 .. +50 % (6-16, pad 11 = 0; minus: from the top) |
| 2 | MIDI FX OFF, HARM, OCTAVE, ECHO, VEL CURVE (1-5; 0.16: a tap READY, orange; again: it starts, white; on the one playing: it stops; each with the values it had on the track; 0.19: they play together, in a chain - every one that plays is white; OFF tapped twice: all stop; **0.20: SHIFT + pads 2-6: CHANCE, RANDOM, NOTE FILTER, GATE, GLITCH**; **0.29: SHIFT + pads 7, 8: ROLL, ACCENT**); amount -5 .. +5 (6-16, pad 11 = 0) of the one shown (0.20, a new one: its K2 from its lowest to its highest over pads 6-16) |
| 3 | ECHO time 1/32 .. 1/4 (1-8; OCTAVE: ALT, RANDOM, 3RD, 4TH); how much each ECHO keeps / the HARM voice's velocity 20 .. 100 % (9-16); 0.20, a new effect: its K3 on 1-8 and its K4 on 9-16, each over its range (a short range: a value a pad) |
| 4 | algorithm OFF, TURING, CELL, ACCENT, DENSITY (1-5) of the slot shown (**0.16: a tap READY, orange; again: it starts with what rows 5-6 set, white; a tap on the one playing stops it**); FOLLOW (6); EUCLID LIVE (7); **the slot 1-4** (8, 0.11: tap for the next); C (9-16): TURING rhythm / notes / both, CELL every 1 / 2 / 4 bars / loop, ACCENT offset |
| 5 | A: TURING mutation, CELL rule, ACCENT style, DENSITY (16 levels, 0 .. 200 %) — of the READY algorithm if there is one, else of the one playing. **0.23.1, the sixteen CELL rules from the calm to the wild**: 204 (the row stays as it is: a tap while a CELL plays holds the row of that bar), 170 (it slides a step earlier every row), 240 (a step later), 184 (it slides, hits in a row open up), 51 (hits and rests swap), 90, 150, 105, 60 (loops of a few rows through the written rhythm), 54 (thin and thick in turn), 18, 22, 126, 122, 110 (longer stories), 30 (no loop in sight). A tap says on the FM-1's screen what that rule makes of the track's rhythm (`T1 CELL RULE 90: A LOOP OF 8 ROWS`); so does a pad of row 6 on a CELL |
| 6 | B: TURING length 2-16 (pads 1-15; **0.25, pad 16: TRACK** - as long as the track, and it follows it), CELL cells, ACCENT amount, DENSITY the ghosts' velocity |
| 7 | the cursor step's long gate: 1.5, 2 .. 6, 8 .. 16, 20 .. 64 steps — a whole four-bar pattern (SHIFT: 17 .. 32 one by one) |
| 8 | the MIDI channel 1-16 (15 and 16 need two USB ports) |

### LIB (PROJ again, 0.5): the files on the Pi

| row | pads |
|---|---|
| 1-7 | the files, **112 at most** (0.32; 64 on rows 1-4 until 0.31), in the order of their names: tap one to choose it (the screen shows its name), tap it again to LOAD it. While playing it loads when you press STOP (blinking until then) |
| 8 | PREVIOUS (1), NEXT (2): the file before / after the one loaded (a setlist); **0.32: the FIRST file (3)**; REFRESH the list (4); **0.32: the file loaded AS SAVED on the Pi, twice (5); the track's pattern and the progression to the Pi (6 / 7, as SEQ + SAVE and ARP + SAVE)**; SAVE AS A NEW FILE (8); SAVE OVER the chosen file (9, twice); **0.32: the files loaded last - 10 the one loaded, 11-15 the five before it, the newest first (by their names: a tap chooses it, again loads it; one the Pi has no more: `NOT ON THE PI NOW: 01-techno`)**; LOAD the chosen one (16) |

Lit: green the file loaded, amber the one chosen. After a file loaded from row 8 (0.32), a tap on a file chooses it first. A project loaded from the Pi is not in a slot: SAVE on the FM-1
keeps it there too; RELOAD works from it while nothing else has used the FM-1's buffer (a save, an export).

## 4. Troubleshooting

* *"found 0 (or 1) Launchpad(s), need 2".* `--list` shows what the Pi sees. The default looks for ports with
  `Launchpad Mini` in the name; name them yourself with `--left` / `--right` (a regex, e.g. `20:` for ALSA client
  20). `--model mini` and `--model mk2` look for `Launchpad`.
* *The pads light in the wrong places, or not at all, on red / green Minis.* You are running the MK3 driver: add
  `--model mini` (also in the service file).
* *The FM-1 shows `G:STEP` (or another view) on its last line, but the pads are dark, or the colours are wrong.* The bridge reaches
  the FM-1 but not the right Launchpad port: read the `left Launchpad: in ... out ...` lines it prints. It should
  name the `MIDI` port, not the `DAW` one. Pick the port with `--left` / `--right`, and run `--identify`.
* *The two halves are exchanged.* 0.33: **IL GRID → Scambia sinistro e destro** on the Pi's page, once - the sockets are
  remembered. (By hand: `--swap`, or delete `grid_sides.json` and start the bridge with the left one found first.)
* *GRID LOST on the FM-1 with one Launchpad unplugged.* Right: a grid is two Launchpads. Plug it in again: the grid
  is back in a few seconds, by itself (0.33; until 0.32 it could stay dark until the FM-1 was restarted).
* *Pads act twice.* The bridge opens one port per Launchpad, so this should not happen. If it does, the Launchpad is
  reachable under two names (for example a hub connection, section 1.2): remove the extra one.
* *"GRID LOST" after a few seconds.* The FM-1 stopped hearing the keep-alive: the bridge is stuck, or something
  blocks channel 16 on the way to the FM-1.
* *A synth plays notes while the grid runs.* The hub forwards channel 16 to it: block channels 15 and 16 on that
  connection (section 1.2).
* *Pad presses play notes, or the Launchpad lights by itself.* A Launchpad has a connection in the hub's matrix:
  remove it (section 1.2).
* *The bridge stops with "bridge stopped: ...".* A cable was pulled, or a Launchpad restarted. ALSA gives a program
  no error when the port it writes to disappears, so the bridge looks once a second whether the clients of the
  Launchpads and the FM-1 are still there (it reads `/proc/asound/seq/clients`: asking for the port list would
  create an ALSA client each time, and RaspiMIDIHub takes its whole matrix down and up again whenever a client comes
  or goes). If one is gone it ends with an error, and as a service it comes back by itself after a second (0.33; two
  until 0.32 - and it is started again for ever: systemd's own limit of five starts in ten seconds is off) and
  finds the new ports; by hand, start it again. Without that file (not Linux) there is no such check.
  **0.23.2**: it also looks whether its own connections are still there ("the bridge's connection ... is gone: the
  device was made again"): an FM-1 that restarts is back in half a second under the same number and name, and the
  bridge used to stay there connected to nothing, the grid dead.
* *The bridge says "no FM-1 ... the bridge waits for it"* (0.23.2). The FM-1 is off or not plugged in: the bridge
  waits, without looking at the ports again until a device comes (it used to end, and the service started it again
  every two seconds - each start disturbed RaspiMIDIHub's matrix). The same without two Launchpads ("no grid ...").
* *While a firmware is being installed* (0.25). The FM-1 in update mode is another device, "Felucca Update". Until
  0.24 the bridge (and the keeper of the pages' cells) took it for the FM-1: it attached to it and sent it its
  keep-alive every second through the install. Now the update loader is not the FM-1: the bridge says "no FM-1 ... the
  bridge waits for it" and comes back when the FM-1 restarts with the new firmware.
* *The Launchpads are dark and the FM-1 said GRID LOST* (0.23.2). The bridge was stopped: the Pi's banco stops it for
  a prova and starts it again at the end, and so does a shutdown. A stopped bridge switches the lights off (until
  0.23.1 the grid stayed lit and still, as if it were alive).
* *The LED colours.* Edit `ROLE_RGB` in the bridge (0..127 per channel).
* *"could not save the FM-1's project".* The dump folder is not writable: the bridge runs as a user who cannot
  write to `/boot/firmware`, or the folder is on the read-only root. Give `--dump-dir` a writable folder.
* *`--import` says busy.* Stop the FM-1 first (and let a save finish).
