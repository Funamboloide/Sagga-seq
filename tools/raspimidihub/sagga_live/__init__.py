# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA LIVE - a RaspiMIDIHub controller for SAGGA SEQ 0.18 - 0.25: the tablet's own track, while the FM-1 works on another.

The tablet has a track of its own on the FM-1 (TRACK, channel 13 CC 112, the same as SAGGA Engines' and Mod's): what
this page sends acts there, and the FM-1's screen says so ("TAB T5: ..."); the FM-1's track, page and cursor stay as
they are. Channel 12 (firmware/src/sagga_tablet.c): MUTE, SOLO, PATTERN, LENGTH, OCTAVE, RETRIG; SWING, GROOVE and its
amount, FOLLOW; the ARP (mode, octaves, rate, run) and the CHORD; the MIDI FX (one of the four - 0.20: of the nine -, its
amount, GO: 0.19, it joins the track's chain or leaves it); an ALGORITHM
(READY, A B C, GO); EUCLID (pulses, rotation, on / off); COOK, BEAT, a PROPOSAL and QUEUE (it enters at the
QUANTISE), DICE, KEEP / BACK, UNDO; 0.35, THEORY (SEQ 8 on the FM-1, every track at once): DENSITY, LISTEN, MUTATE,
TENSION - the parts as they are written, bent while they play (0.23-0.34: the engines' SOURCE, NEXT SEED, SEED,
VARIATION); 0.25: SHORTER / LONGER (every track's length); the MUTES (0.28: twelve).

The FM-1 sends its values back (USB PORTS 2: on its port 2): turn a knob on the FM-1 and the knob here moves too.
Wire this plugin's OUT to the FM-1's port 2 and the FM-1's port 2 to this plugin's IN; SAVE K2 on the FM-1 = REMOTE 13 + 14.

0.34.2: the page is WIDE (a tablet held sideways): twelve cells a row, five rows - the rows of four of the tall page
three to a line, the twelve MUTES in a line of their own at the bottom. TALL (four a row, fourteen rows) is still
here: the Pi's page chooses (below: TALL or WIDE).
"""

import dataclasses
import os

from raspimidihub.controller_base import ControllerBase
from raspimidihub.plugin_api import Button, Knob, LayoutCell, LayoutGrid, Radio

# ---- TALL or WIDE (0.34.2): one page, drawn two ways. These lines are the same in every SAGGA page ----------------
# TALL is the page until 0.34.1: four cells a row (Engines: five) and many rows - a phone held upright. WIDE is for a
# tablet held sideways: RaspiMIDIHub keeps a page 900 points wide at the most there, twelve cells a row fill it and
# the whole page stays in sight. Which one, the Pi's sagga folder says: pagine.txt holds "larghe" (wide: so it is
# with no file too) or "strette" (tall). The Pi's own page writes it (LE PAGINE DEL TABLET) and starts RaspiMIDIHub
# again: a page is drawn when the hub starts. The cells are the same either way - their names, their numbers, the
# labels and bindings the hub keeps of them - only their places change.
def _pages():
    words = {"larghe": "wide", "wide": "wide", "strette": "tall", "tall": "tall"}
    own = os.environ.get("SAGGA_PAGINE")                  # (the tests: another file)
    for path in ([own] if own else ["/boot/firmware/sagga/pagine.txt", "/boot/sagga/pagine.txt"]):
        try:
            with open(path) as f:
                word = words.get(f.read(40).strip().lower())
        except (OSError, ValueError):
            continue
        if word:
            return word
    return "wide"


def _wide(cells, rows, cols, labels=None, wrap=()):
    """the cells in their places on the wide page. rows is the page in words, a line a row: a cell's name; a dot, an
    empty place; name*3, a cell three places wide. labels: the cells whose label is shorter here. A label is kept in
    one line (its spaces do not break: a label in two lines pushes its knob or button down, under its neighbours')
    but those of the cells in wrap. Every cell once and no row past the last column, or ValueError"""
    by = {c.param.name: c for c in cells}
    out, seen = [], set()
    for r, line in enumerate(rows):
        col = 1
        for word in line.split():
            name, _, n = word.partition("*")
            n = int(n or 1)
            if name != ".":
                if name not in by or name in seen:
                    raise ValueError("wide page: %s" % name)
                seen.add(name)
                c = by[name]
                label = labels[name] if labels and name in labels else c.param.label
                if name not in wrap:
                    label = label.replace(" ", "\u00a0")
                p = c.param if label == c.param.label else dataclasses.replace(c.param, label=label)
                out.append(LayoutCell(p, col=col, row=r + 1, span_cols=n, channel=c.channel, cc=c.cc))
            col += n
        if col - 1 > cols:
            raise ValueError("wide page: row %d is %d places wide" % (r + 1, col - 1))
    if len(seen) != len(by):
        raise ValueError("wide page: no place for %s" % sorted(set(by) - seen))
    return out
# ---- (the end of the lines that are the same in every SAGGA page) ------------------------------------------------

CH12 = 11                                 # MIDI channel 12 (0-based): the LIVE page
CH13 = 12                                 # channel 13: the tablet's track (CC 112) and its mode (113)
CH14 = 13                                 # channel 14: SAGGA REMOTE (KEEP / BACK of a dice)

TRACKS = 12                               # 0.28: the FM-1's tracks (until 0.27: sixteen; CC 52-55 stay unsent)
TRACK_LABELS = ["T%d" % (i + 1) for i in range(TRACKS)]
MODE_LABELS = ["FREE", "IN KEY", "DRUM"]                  # (0.37: TAPE and BREAK no more)
PATTERN_LABELS = ["P%d" % (i + 1) for i in range(8)]
OCT_LABELS = ["-3", "-2", "-1", "0", "+1", "+2", "+3"]
GROOVE_LABELS = ["OFF", "HOUSE", "GARAGE", "DILLA", "AFRO", "SAMBA", "LAID BACK", "PUSH", "HUMAN", "TRAP",
                 "MALI", "DEMBOW", "BROKEN"]                         # 0.29: three more
ARP_LABELS = ["BLOCK", "UP", "DOWN", "UP-DN", "DN-UP", "UP&DN", "CONV", "DIV", "RND", "WALK", "PLAYED", "THUMB", "PINKY"]
ARP_OCT_LABELS = ["X1", "X2", "X3"]                           # (0.34.2: the hub names a knob's values from its lowest - 1 was shown blank, 2 as X1)
RATE_LABELS = ["1/4", "1/2", "ROLL", "1", "2", "3", "4"]       # the FM-1's knob order: a note every 4 / 2 steps .. 4 a step
RUN_LABELS = ["OFF", "RETRIG", "HOLD", "HOLD+RT"]
CHORD_LABELS = ["OFF", "OCTAVE", "POWER", "5-8", "MAJOR", "MINOR", "DIM", "AUG", "SUS2", "SUS4",
                "MAJ6", "MIN6", "DOM7", "MIN7", "MAJ7", "MINMAJ7", "DIM7", "M7B5", "7SUS4", "ADD9", "MINADD9", "DOM9", "MIN9", "MAJ9",
                "9SUS4", "6/9", "MIN6/9", "MIN11", "DOM13", "SHELL7", "MINSHELL", "1-3-5-8",
                "7#9", "7B9", "MAJ7#11", "QUARTAL"]                  # 0.29: four more
MFX_LABELS = ["OFF", "HARM", "OCTAVE", "ECHO", "VEL CURVE", "CHANCE", "RANDOM", "NOTE FILTER", "GATE", "GLITCH",
              "ROLL", "ACCENT"]                                      # 0.20: nine; 0.29: eleven
MFX_AMT_LABELS = ["%+d" % (i - 12) if i != 12 else "0" for i in range(25)]
ALGO_LABELS = ["OFF", "TURING", "CELL", "ACCENT", "DENSITY"]
SIGNED_LABELS = ["%+d" % (i - 50) if i != 50 else "0" for i in range(101)]   # 0.35: DENSITY and TENSION, -50 .. +50 as the FM-1 says them


def tap(name, label, cc, col, row, color="green", ch=CH12):
    return LayoutCell(Button(name, label, color=color, trigger=True), col=col, row=row, channel=ch, cc=cc)


def switch(name, label, cc, col, row, color="red"):
    return LayoutCell(Button(name, label, color=color), col=col, row=row, channel=CH12, cc=cc)


def knob(name, label, cc, col, row, lo, hi, default, labels=None, ch=CH12):
    return LayoutCell(Knob(name, label, min=lo, max=hi, default=default, labels=labels or []), col=col, row=row, channel=ch, cc=cc)


CELLS = [
    knob("track", "TRACK", 112, 1, 1, 0, TRACKS - 1, 0, TRACK_LABELS, ch=CH13),
    knob("mode", "MODE", 113, 2, 1, 0, 2, 0, MODE_LABELS, ch=CH13),       # 0.37: FREE IN KEY DRUM
    switch("mute", "MUTE", 1, 3, 1),
    switch("solo", "SOLO", 2, 4, 1, "yellow"),

    knob("pattern", "PATTERN", 3, 1, 2, 0, 7, 0, PATTERN_LABELS),
    knob("length", "LENGTH", 4, 2, 2, 1, 64, 16),
    knob("octave", "OCTAVE", 5, 3, 2, 0, 6, 3, OCT_LABELS),
    tap("retrig", "RETRIG", 30, 4, 2, "blue"),

    knob("swing", "SWING", 6, 1, 3, 50, 75, 50),
    knob("groove", "GROOVE", 7, 2, 3, 0, len(GROOVE_LABELS) - 1, 0, GROOVE_LABELS),
    knob("groove_amt", "GROOVE AMT", 8, 3, 3, 0, 100, 100),
    switch("follow", "FOLLOW", 25, 4, 3, "blue"),

    knob("arp", "ARP", 20, 1, 4, 0, 12, 0, ARP_LABELS),
    knob("arp_oct", "OCTAVES", 21, 2, 4, 1, 3, 1, ARP_OCT_LABELS),
    knob("arp_rate", "RATE", 22, 3, 4, 0, 6, 3, RATE_LABELS),
    knob("arp_run", "RUN", 23, 4, 4, 0, 3, 0, RUN_LABELS),

    knob("chord", "CHORD", 24, 1, 5, 0, len(CHORD_LABELS) - 1, 0, CHORD_LABELS),
    knob("mfx", "MIDI FX", 9, 2, 5, 0, len(MFX_LABELS) - 1, 0, MFX_LABELS),
    knob("mfx_amt", "FX AMOUNT", 10, 3, 5, 0, 24, 12, MFX_AMT_LABELS),
    tap("mfx_go", "FX GO", 11, 4, 5, "yellow"),

    knob("algo", "ALGO", 12, 1, 6, 0, 4, 0, ALGO_LABELS),
    knob("algo_a", "A", 13, 2, 6, 0, 127, 64),
    knob("algo_b", "B", 14, 3, 6, 0, 127, 64),
    knob("algo_c", "C", 15, 4, 6, 0, 127, 0),

    tap("algo_go", "ALGO GO", 16, 1, 7, "yellow"),
    knob("euc_pulses", "PULSES", 17, 2, 7, 1, 64, 4),
    knob("euc_rot", "ROTATION", 18, 3, 7, 0, 63, 0),
    switch("euclid", "EUCLID", 19, 4, 7, "green"),

    tap("cook", "COOK", 26, 1, 8),
    tap("beat", "BEAT", 27, 2, 8),
    tap("proposal", "PROPOSAL", 28, 3, 8, "yellow"),
    tap("queue", "QUEUE", 29, 4, 8, "yellow"),

    tap("dice", "DICE", 31, 1, 9, "blue"),
    tap("keep", "KEEP", 85, 2, 9, "green", ch=CH14),
    tap("back", "BACK", 86, 3, 9, "red", ch=CH14),
    tap("undo", "UNDO", 32, 4, 9, "red"),

    knob("density", "DENSITY", 56, 1, 10, 0, 100, 50, SIGNED_LABELS),   # 0.35 THEORY: 0 as written; down the light hits go,
    knob("listen", "LISTEN", 57, 2, 10, 0, 100, 0),                     # up the parts play where their genre would; the
    knob("mutate", "MUTATE", 58, 3, 10, 0, 100, 0),                     # parts leave room and answer; they drift; the
    knob("tension", "TENSION", 59, 4, 10, 0, 100, 50, SIGNED_LABELS),   # notes go to the chord or leave it

    tap("shorter", "SHORTER", 60, 1, 11, "blue"),                   # 0.25: every track half / twice as long (the MOVES page's
    tap("longer", "LONGER", 61, 2, 11, "blue"),                     # SHORTER / LONGER): at the bar while it plays

    *[switch("m%d" % t, "MUTE %d" % (t + 1), 40 + t, 1 + t % 4, 12 + t // 4) for t in range(TRACKS)],
]

# the WIDE page (0.34.2): twelve cells a row. The tall page's rows of four stay together, three to a line, in the
# same order; the twelve MUTES in one line, track 1 on the left
WIDE_COLS = 12
WIDE_ROWS = (
    "track mode mute solo             pattern length octave retrig   swing groove groove_amt follow",
    "arp arp_oct arp_rate arp_run     chord mfx mfx_amt mfx_go       algo algo_a algo_b algo_c",
    "algo_go euc_pulses euc_rot euclid   cook beat proposal queue    dice keep back undo",
    "density listen mutate tension  shorter longer",
    " ".join("m%d" % t for t in range(TRACKS)),
)
WIDE_LABELS = {"groove_amt": "GRV AMT", "mfx_amt": "FX AMT"}      # (a cell is 67 points wide: a label longer than that lies over the next one)

PAGES = _pages()
TALL = LayoutGrid("controller", "", cols=4, rows=14, labels_param="cell_labels", bindings_param="cell_bindings", cells=CELLS)
try:
    WIDE = LayoutGrid("controller", "", cols=WIDE_COLS, rows=len(WIDE_ROWS), labels_param="cell_labels", bindings_param="cell_bindings",
                      cells=_wide(CELLS, WIDE_ROWS, WIDE_COLS, WIDE_LABELS))
except Exception:                         # (never: the tests draw every page both ways. But a page that fails here is a
    WIDE = TALL                           # page the hub does not load: its instances would be lost. Tall, then)


class SaggaLive(ControllerBase):
    """SAGGA SEQ's tablet track: everything of one track at hand while the FM-1 works on another."""

    NAME = "SAGGA Live"
    DESCRIPTION = "SAGGA SEQ (M-VAVE FM-1): a track of the tablet's own - pattern, length, ARP, chord, MIDI FX, algorithm, euclid, cook, beat -, THEORY's four knobs and the 12 mutes"
    AUTHOR = "SAGGA SEQ"
    VERSION = "0.47.0"
    HELP = """\
WIDE (0.34.2): the page is drawn for a tablet held sideways - twelve cells a row, the MUTES in a line at the bottom. For
a phone held upright the Pi's own page (LE PAGINE DEL TABLET) puts the SAGGA pages back to four cells a row.
TRACK picks the tablet's own track on the FM-1 (the FM-1 keeps its own: one hand there, one here); MODE is its mode.
MUTE, SOLO, PATTERN (at the QUANTISE), LENGTH (at the bar), OCTAVE, RETRIG; SWING, GROOVE, GROOVE AMT, FOLLOW (the
harmony); ARP, OCTAVES, RATE (1/4 and 1/2: a note every 4 / 2 steps), RUN; CHORD (one note becomes a chord); MIDI FX
(one of the nine with FM-1 0.20: HARM, OCTAVE, ECHO, VEL CURVE, CHANCE, RANDOM, NOTE FILTER, GATE, GLITCH), FX AMOUNT (the
four of 0.19: -12..+12; the new five: their whole range, the FM-1's screen says the value), FX GO (the effect shown
joins the track's chain - again: it leaves; on OFF: they all stop); ALGO (READY), A B C, ALGO GO (on a CELL, with FM-1
0.23.2, A is the rule: twice the knob - 85 is rule 170, 102 is 204, 120 is 240 - and the FM-1's screen says what the
rule makes of the track's rhythm); EUCLID's PULSES and ROTATION, EUCLID
on / off. COOK, BEAT, DICE (KEEP / BACK), UNDO on this track only (FM-1 0.41: into the pattern the track writes - one
it does not play gets the steps and waits, the track takes the rest when it plays); PROPOSAL writes a variation on a
free pattern, QUEUE sends it in. THEORY (FM-1 0.35: SEQ 8's four knobs - 0.39: GLO 5's too -, for EVERY track - or the ones SEL + K1 chose
there): DENSITY 0 is the parts as written - down, each loses its light hits (never its backbone), up, each plays where
its genre plays it, the same in every bar (0.39; 0.40: the genre of the pattern that plays, each its own); LISTEN lets a part leave room to the one it answers and answer it an
eighth after (0.39; the hat and the bass the kick, the percussion the clap, a tune the chords); MUTATE lets the parts
drift a bar at a time and, back at 0, come home; TENSION 0 is as written - down, the notes go to the chord, up, they
leave it (a chord takes its seventh and its ninth, a bass keeps its root where the bar begins). Nothing is written:
WRITE LIVE (SEQ + white 7) writes what DENSITY and MUTATE play. With FM-1 0.25, SHORTER and LONGER: EVERY track
half / twice as long (the MOVES page's moves; at the next bar while it plays - the other one pressed before that takes it
back; a track that cannot - past 64 steps, an odd number - stays). MUTE 1-12: every track (0.28: twelve).
The FM-1 sends its values back: wire OUT to the FM-1's port 2 and the FM-1's port 2 to IN (USB PORTS 2); SAVE K2 on
the FM-1 = REMOTE 13 + 14. Channel 12: CC 1-32, 40-51, 56-61 (56-59: THEORY, 0-100); channel 13: 112, 113; channel 14: 85, 86."""

    params = [
        Radio("bg", "Background", ControllerBase.BG_OPTIONS, default="Wine", config_only=True),
        WIDE if PAGES == "wide" else TALL,
    ]

    cc_outputs = sorted({c.cc for c in CELLS})
    outputs = ["CC on ch 12, 13 and 14: the tablet's track of SAGGA SEQ 0.18"]

    TRIGGERS = frozenset(c.param.name for c in CELLS if isinstance(c.param, Button) and c.param.trigger)

    def on_cc(self, channel, cc, value):
        """0.20.6: the FM-1 sends this cell's value back on channel 12 CC 33 (its own CC 6 is, in MIDI 2.0, part of an
        RPN / NRPN: RaspiMIDIHub 6's pages never get it from the FM-1 as a CC): taken as the cell's"""
        if channel == 11 and cc == 33:
            b = self._effective_binding('swing')
            if b is not None:
                channel, cc = b["channel"], b["cc"]
        super().on_cc(channel, cc, value)

    def on_param_change(self, name, value):
        super().on_param_change(name, value)
        if name in self.TRIGGERS and value:          # a press: 127, then 0 (the FM-1 acts on the press)
            b = self._effective_binding(name)
            if b is not None:
                self.send_cc(b["channel"], b["cc"], b.get("off", 0))
            self.set_param(name, False, persist=False)

    def panic(self):
        """the hub's PANIC: nothing here (the switches are the FM-1's mutes, solo, EUCLID: a reset would change them;
        the FM-1's own PANIC stops its notes)"""
        return
