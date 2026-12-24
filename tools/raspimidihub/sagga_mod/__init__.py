# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA MOD - a RaspiMIDIHub controller for SAGGA SEQ 0.12: the LFOs, the CC lanes of the tablet's track, the THROWS
and the MOVES page's knobs (0.30: the name VIAGGIO is gone).

One LFO at a time (channel 13, CC 92: which), its ON / OFF (97), SHAPE (93), RATE (94), DEPTH (95), DEST (96). The eight
lanes of the tablet's track (0.18: the track TRACK picks on SAGGA Live or Engines; before: the FM-1's selected one):
their base value, sent to the synth as you move them - lanes 1-6 on channel 13 CC 101-106, lanes 7 and 8 (0.28.1) on
channel 12 CC 62 / 63. The THROWS (108-111):
INTENSITY, GATE, SWING, FILTER thrown and springing back to 0 over a bar on their own. MOVES: ENERGY (114), GENRE
(115), KEY (116), the HARMONY's progression (117) and state (118). The sixteen LFO switches L1-L16 (rows 10-13): each
is a note on channel 13 (100 + the LFO, note on = on, note off = off), all sixteen at hand at once; their CC 0 binding
is a placeholder the FM-1 ignores (the hub wants a CC on every cell).

Wire this plugin's OUT to the FM-1 (USB PORTS 2: its port 2); SAVE K2 on the FM-1 = REMOTE 13 + 14. 0.18: the FM-1's port 2
to this plugin's IN, and the knobs and switches follow the FM-1 (the tablet's LFO, its track's lanes, the MOVES).

0.34.2: the page is WIDE (a tablet held sideways): twelve cells a row, five rows - the LFO's six and the MOVES page's five
in the first; L1-L8 and L9-L16 in two rows of eight with the four THROWS beside them; the eight lanes in two rows
of four, each three places wide. TALL (four a row, thirteen rows: the rows said above) is still here: the Pi's page
chooses (below: TALL or WIDE).
"""

import dataclasses
import os

from raspimidihub.controller_base import ControllerBase
from raspimidihub.plugin_api import Button, Fader, Knob, LayoutCell, LayoutGrid, Radio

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

CH12, CH13 = 11, 12                       # MIDI channels 12 and 13 (0-based)

LFO_LABELS = ["LFO %d" % (i + 1) for i in range(16)]
SHAPE_LABELS = ["SINE", "TRI", "RAMP+", "RAMP-", "SQUARE", "S&H", "SMOOTH", "DECAY", "ENV"]   # 0.28.1: + ENV (the FM-1's since 0.20)
RATE_LABELS = ["16 BAR", "8 BAR", "4 BAR", "3 BAR", "2 BAR", "1.5 BAR", "1 BAR", "3/4 BAR",
               "1/2 BAR", "3/8 BAR", "1/4 BAR", "3/16", "1/8 BAR", "3/32", "1/16", "1/32",
               "1/4T", "1/8T", "1/16T", "1/32T"]                     # 0.13: the triplets (the FM-1's LFO RATE after 1/32)
DEST_LABELS = ["CC", "VEL", "GATE", "CHANCE", "TIMING", "SWING", "MOD ONLY"]          # 0.28.1: + MOD ONLY (the panel's since 0.20)
# 0.29: 22 (GRIME into DUBSTEP, BASSLINE into UK GARAGE, AMAPIANO into REGGAETON, AFRO HOUSE out, BALANI in);
# 0.38: DUB in EXPERIMENT's place, HYPERPOP in ELECTRO's
GENRE_LABELS = ["TECHNO", "HARDTECHNO", "DUB TECHNO", "HOUSE", "UK GARAGE", "UK FUNKY", "DUBSTEP", "JUNGLE",
                "REGGAETON", "BATIDA", "GQOM", "DUB", "HYPERPOP", "DRUM+BASS", "BALANI",
                "FOOTWORK", "TRANCE", "UK DRILL", "HARDCORE", "PHONK", "BAILE FUNK",
                "MERENGUE"]
KEY_LABELS = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
# 0.29: the genre's eight (until 0.28: six), then the player's four and the Pi's - the FM-1's harm_prog 0..12
PROG_LABELS = ["PROG %d" % (i + 1) for i in range(8)] + ["USER 1", "USER 2", "USER 3", "USER 4", "DICE/PI"]
HARM_LABELS = ["OFF", "ON", "LOCK"]


def hold(name, label, cc, col, row, color="yellow"):
    return LayoutCell(Button(name, label, color=color), col=col, row=row, channel=CH13, cc=cc)


def knob(name, label, cc, col, row, lo, hi, default, labels=None):
    return LayoutCell(Knob(name, label, min=lo, max=hi, default=default, labels=labels or []), col=col, row=row, channel=CH13, cc=cc)


def fader(name, label, cc, col, row, default=64, ch=CH13):
    return LayoutCell(Fader(name, label, min=0, max=127, default=default), col=col, row=row, channel=ch, cc=cc)


# the lanes' base values: 1-6 on channel 13 CC 101-106; 0.28.1, lanes 7 and 8 on channel 12 CC 62 / 63 (channel 13 has
# one CC free, 119, and CC 98-100 do not come back to a MIDI 2.0 page)
LANES = [(CH13, 101 + i) for i in range(6)] + [(CH12, 62), (CH12, 63)]


CELLS = [
    knob("lfo", "LFO", 92, 1, 1, 0, 15, 0, LFO_LABELS),
    hold("lfo_on", "LFO ON", 97, 2, 1, "green"),
    knob("shape", "SHAPE", 93, 3, 1, 0, len(SHAPE_LABELS) - 1, 0, SHAPE_LABELS),
    knob("rate", "RATE", 94, 4, 1, 0, len(RATE_LABELS) - 1, 6, RATE_LABELS),
    knob("depth", "DEPTH", 95, 1, 2, 0, 127, 64),
    knob("dest", "DEST", 96, 2, 2, 0, len(DEST_LABELS) - 1, 0, DEST_LABELS),

    *[fader("lane%d" % i, "LANE %d" % (i + 1), LANES[i][1], 1 + (i % 2) * 2, 3 + i // 2, 64, LANES[i][0]) for i in range(8)],

    fader("th_int", "THROW INT", 108, 1, 7),
    fader("th_gate", "THROW GATE", 109, 3, 7),
    fader("th_swing", "THROW SWING", 110, 1, 8),
    fader("th_filt", "THROW FILTER", 111, 3, 8),

    knob("energy", "ENERGY", 114, 1, 9, 0, 127, 64),
    knob("genre", "GENRE", 115, 2, 9, 0, len(GENRE_LABELS) - 1, 0, GENRE_LABELS),
    knob("key", "KEY", 116, 3, 9, 0, 11, 0, KEY_LABELS),
    knob("prog", "PROGRESSION", 117, 4, 9, 0, len(PROG_LABELS) - 1, 0, PROG_LABELS),
    knob("harm", "HARMONY", 118, 4, 2, 0, 2, 0, HARM_LABELS),

    *[LayoutCell(Button("lfo_sw%d" % i, "L%d" % (i + 1), color="green"), col=1 + i % 4, row=10 + i // 4, channel=CH13, cc=0) for i in range(16)],
]
for c in CELLS:
    if isinstance(c.param, Fader):
        c.span_cols = 2

# the WIDE page (0.34.2): twelve cells a row. The LFO's knobs and the MOVES page's in one line; the sixteen LFO switches
# in two lines of eight under the LFO's knobs, the four THROWS beside them (two places each, two a line as on the
# tall page); the eight lanes in two lines of four, each three places wide (a longer fader than a throw's)
WIDE_COLS = 12
WIDE_ROWS = (
    "lfo lfo_on shape rate depth dest  .  energy genre key prog harm",
    " ".join("lfo_sw%d" % i for i in range(8)) + "   th_int*2 th_gate*2",
    " ".join("lfo_sw%d" % i for i in range(8, 16)) + "   th_swing*2 th_filt*2",
    "lane0*3 lane1*3 lane2*3 lane3*3",
    "lane4*3 lane5*3 lane6*3 lane7*3",
)
WIDE_LABELS = {"prog": "PROGR."}          # (a cell is 67 points wide: PROGRESSION, 85, would lie over HARMONY's label)

PAGES = _pages()
TALL = LayoutGrid("controller", "", cols=4, rows=13, labels_param="cell_labels", bindings_param="cell_bindings", cells=CELLS)
try:
    WIDE = LayoutGrid("controller", "", cols=WIDE_COLS, rows=len(WIDE_ROWS), labels_param="cell_labels", bindings_param="cell_bindings",
                      cells=_wide(CELLS, WIDE_ROWS, WIDE_COLS, WIDE_LABELS))
except Exception:                         # (never: the tests draw every page both ways. But a page that fails here is a
    WIDE = TALL                           # page the hub does not load: its instances would be lost. Tall, then)

LFO_SW_NOTE = 100                         # L1-L16: notes 100-115 on channel 13 (on = note on, off = note off)


class SaggaMod(ControllerBase):
    """SAGGA SEQ's modulation: an LFO, the tablet's track's lanes, the THROWS, the MOVES page's knobs."""

    NAME = "SAGGA Mod"
    DESCRIPTION = "SAGGA SEQ (M-VAVE FM-1): the LFOs, the track's CC lanes, the THROWS that spring back, the MOVES page's energy, genre, key, harmony"
    AUTHOR = "SAGGA SEQ"
    VERSION = "0.47.0"
    HELP = """\
WIDE (0.34.2): the page is drawn for a tablet held sideways - twelve cells a row: the LFO's knobs and the MOVES page's in the
first, L1-L16 in two rows of eight with the THROWS beside them, the eight lanes in two rows of four. For a phone
held upright the Pi's own page (LE PAGINE DEL TABLET) puts the SAGGA pages back to four cells a row.
LFO picks one of the sixteen (the one the FM-1 shows under LFO); LFO ON, SHAPE (ENV: the envelope), RATE, DEPTH, DEST
(MOD ONLY: a source for the MOD MATRIX, it sends nothing) set it.
LANE 1-8: the base value of the CC lanes of the tablet's track (the one TRACK picks on SAGGA Live or Engines; the
FM-1's screen says TAB T5), sent to the synth as you move it (what the lane's steps add rides on it). THROW INT / GATE / SWING / FILTER: the four macros as throws (64 = 0): move one and let it go, it
glides back to 0 within a bar on its own. ENERGY, GENRE, KEY: the MOVES page's (queued at the phrase boundary while it
plays, at once when stopped); PROGRESSION and HARMONY (OFF, ON, LOCK): the harmony. L1-L16: the sixteen LFOs on / off,
all at hand (a switch is a note on channel 13: 100 + the LFO).
Channel 13: CC 92-97 the LFO, 101-106 lanes 1-6, 108-111 the throws, 114-118 the MOVES and the harmony, notes 100-115 the
switches; channel 12: CC 62 / 63 lanes 7 and 8 (0.28.1: the FM-1 0.28.1 or later). The FM-1: SAVE K2 = REMOTE 13 + 14;
wire OUT to it (USB PORTS 2: port 2)."""

    params = [
        Radio("bg", "Background", ControllerBase.BG_OPTIONS, default="Teal", config_only=True),
        WIDE if PAGES == "wide" else TALL,
    ]

    cc_outputs = sorted({c.cc for c in CELLS} - {0})
    outputs = ["CC and notes on ch 13 (lanes 7 and 8: CC on ch 12): the LFOs, lanes, throws and MOVES of SAGGA SEQ"]

    THROWS = ("th_int", "th_gate", "th_swing", "th_filt")

    def on_cc(self, channel, cc, value):
        """0.20.6: the FM-1 sends this cell's value back on channel 12 CC 36 (its own CC 101 is, in MIDI 2.0, part of an
        RPN / NRPN: RaspiMIDIHub 6's pages never get it from the FM-1 as a CC): taken as the cell's"""
        if channel == 11 and cc == 36:
            b = self._effective_binding('lane0')
            if b is not None:
                channel, cc = b["channel"], b["cc"]
        super().on_cc(channel, cc, value)

    def on_param_change(self, name, value):
        if name.startswith("lfo_sw"):                      # an LFO switch: a note, not the cell's CC
            n = int(name[6:])
            if value:
                self.send_note_on(CH13, LFO_SW_NOTE + n, 127)
            else:
                self.send_note_off(CH13, LFO_SW_NOTE + n)
            return
        super().on_param_change(name, value)
        if name in self.THROWS and value != 64:          # a throw: the FM-1 glides it back; the fader follows, back to the middle
            self.set_param(name, 64, persist=False)

    def on_note_on(self, channel, note, velocity):
        """0.18: the FM-1 says which LFOs are on (notes 100-115 on channel 13, its port 2): the switches follow"""
        if channel == CH13 and LFO_SW_NOTE <= note < LFO_SW_NOTE + 16 and velocity > 0:
            self.set_param("lfo_sw%d" % (note - LFO_SW_NOTE), True, persist=False)
            return
        super().on_note_on(channel, note, velocity)

    def on_note_off(self, channel, note):
        if channel == CH13 and LFO_SW_NOTE <= note < LFO_SW_NOTE + 16:
            self.set_param("lfo_sw%d" % (note - LFO_SW_NOTE), False, persist=False)
            return
        super().on_note_off(channel, note)

    def panic(self):
        """the hub's PANIC: nothing here (0.20.9: LFO ON is the FM-1's state, as SAGGA Live's switches: a reset would
        switch the tablet's LFO off; the FM-1's own PANIC stops its notes)"""
        return
