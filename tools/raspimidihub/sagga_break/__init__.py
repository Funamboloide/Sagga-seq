# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA BREAK - a RaspiMIDIHub controller for SAGGA SEQ 0.12: a drum break cut into slices, played and re-ordered live.

Sixteen pads (channel 13, CC 76-91: a press plays slice 1-16 of the tablet's track, a BREAK, on its sampler; on any other
track they are the track's notes from C1), and the break's moves on that track (0.18: the track TRACK picks on SAGGA
Live, Motori or Mod; the FM-1 keeps its selected one): ROLL (held: the slice that
played again on every step) and ROLL/2 (twice a step), HALF, DOUBLE, BACKWARDS, DICE (the backbone kept: kick on the
one and three, snare on the two and four, the rest re-ordered), RESET (slices 1..16 in a row), TAKE (what the pads
played in the last loop goes into the pattern). The knobs: CHOP (the library of re-orders, written over the loop:
STRAIGHT, END ROLL, RUSH, REPEAT, DOUBLE, HALF, BACKWARDS, GHOST, LOW, HIGH, SHUFFLE, THINK, APACHE, SNARES,
TRIPLE, BUILD), ROLLS (how many steps the dice rolls), SWAP (how much the dice re-orders), SLICES (8, 16, 32).

Wire this plugin's OUT to the FM-1 (USB PORTS 2: its port 2); SAVE K2 on the FM-1 = REMOTE 13 + 14. The track must be a
BREAK: its PEN note is slice 1 on the sampler. 0.37: the FM-1 makes no new BREAK tracks (HOME 4 K1 and MODE choose FREE,
IN KEY, DRUM): this page is for the BREAK track of a project made before; on any other track the pads play its notes.

0.34.2: the page is WIDE (a tablet held sideways): twelve places a row, four rows - the sixteen pads as on the tall
page (four by four, slice 1 bottom left) on the left, each two places wide, the moves and the knobs beside them. TALL
(four a row, seven rows) is still here: the Pi's page chooses (below: TALL or WIDE).
"""

import dataclasses
import os

from raspimidihub.controller_base import ControllerBase
from raspimidihub.plugin_api import Button, Knob, LayoutCell, LayoutGrid, Radio

# ---- TALL or WIDE (0.34.2): one page, drawn two ways. These lines are the same in every SAGGA page ----------------
# TALL is the page until 0.34.1: four cells a row (Motori: five) and many rows - a phone held upright. WIDE is for a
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

CH13 = 12                                 # MIDI channel 13 (0-based)

CHOP_LABELS = ["STRAIGHT", "END ROLL", "RUSH", "REPEAT", "DOUBLE", "HALF", "BACKWARDS", "GHOST", "LOW", "HIGH",
               "SHUFFLE", "THINK", "APACHE", "SNARES", "TRIPLE", "BUILD"]          # one a white key of the FM-1 (ARP + white 1-16)
SLICE_LABELS = ["8", "16", "32"]


def tap(name, label, cc, col, row, color="green"):
    return LayoutCell(Button(name, label, color=color, trigger=True), col=col, row=row, channel=CH13, cc=cc)


def hold(name, label, cc, col, row, color="yellow"):
    return LayoutCell(Button(name, label, color=color), col=col, row=row, channel=CH13, cc=cc)


def knob(name, label, cc, col, row, lo, hi, default, labels=None):
    return LayoutCell(Knob(name, label, min=lo, max=hi, default=default, labels=labels or []), col=col, row=row, channel=CH13, cc=cc)


CELLS = [
    # the pads: four rows of four, slice 1 bottom left as on a sampler (row 4 = slices 1-4)
    *[tap("s%d" % i, "SLICE %d" % (i + 1), 76 + i, (i % 4) + 1, 4 - i // 4, "blue" if i % 4 == 0 else "green") for i in range(16)],
    hold("roll", "ROLL", 65, 1, 5, "red"),
    hold("roll2", "ROLL/2", 71, 2, 5, "red"),
    tap("half", "HALF", 66, 3, 5, "yellow"),
    tap("double", "DOUBLE", 67, 4, 5, "yellow"),
    tap("back", "BACKWARDS", 68, 1, 6, "yellow"),
    tap("dice", "DICE", 69, 2, 6),
    tap("reset", "RESET", 70, 3, 6),
    tap("take", "TAKE", 107, 4, 6, "red"),
    knob("chop", "CHOP", 72, 1, 7, 0, 15, 0, CHOP_LABELS),
    knob("rolls", "ROLLS", 74, 2, 7, 0, 7, 2),
    knob("swap", "SWAP", 73, 3, 7, 0, 7, 3),
    knob("slices", "SLICES", 75, 4, 7, 0, 2, 1, SLICE_LABELS),
]

# the WIDE page (0.34.2): twelve places a row, as the other wide pages (the hub draws a page as wide as its cells
# ask, 900 points at the most: with fewer columns it would be a narrow page in the middle of the screen). The pads
# where they are on the tall page - four by four, slice 1 bottom left - each two places wide; beside them the
# moves (BACKWARDS two places wide: its label is longer than a place), TAKE, and the knobs in the last row (a row
# with a knob is taller: there, the pads' rows above it are evenly apart)
WIDE_COLS = 12
WIDE_ROWS = (
    "s12*2 s13*2 s14*2 s15*2   roll roll2 half double",
    "s8*2 s9*2 s10*2 s11*2     back*2 dice reset",
    "s4*2 s5*2 s6*2 s7*2       take",
    "s0*2 s1*2 s2*2 s3*2       chop rolls swap slices",
)

PAGES = _pages()
TALL = LayoutGrid("controller", "", cols=4, rows=7, labels_param="cell_labels", bindings_param="cell_bindings", cells=CELLS)
try:
    WIDE = LayoutGrid("controller", "", cols=WIDE_COLS, rows=len(WIDE_ROWS), labels_param="cell_labels", bindings_param="cell_bindings",
                      cells=_wide(CELLS, WIDE_ROWS, WIDE_COLS))
except Exception:                         # (never: the tests draw every page both ways. But a page that fails here is a
    WIDE = TALL                           # page the hub does not load: its instances would be lost. Tall, then)


class SaggaBreak(ControllerBase):
    """SAGGA SEQ's BREAK tracks: the slices as pads, the live moves, the chops."""

    NAME = "SAGGA Break"
    DESCRIPTION = "SAGGA SEQ (M-VAVE FM-1): 16 slice pads, ROLL / HALF / DOUBLE / BACKWARDS / DICE / RESET, the chops - jungle breaks live"
    AUTHOR = "SAGGA SEQ"
    VERSION = "0.34.2"
    HELP = """\
WIDE (0.34.2): the page is drawn for a tablet held sideways - the sixteen pads on the left (four by four, slice 1 bottom
left, as before), the moves and the knobs beside them. For a phone held upright the Pi's own page (LE PAGINE DEL
TABLET) puts the SAGGA pages back to four cells a row.
The tablet's track (TRACK on SAGGA Live, Motori or Mod picks it; the FM-1's screen says TAB T5) in BREAK mode plays a
drum break cut into slices on consecutive notes of your sampler
(slice 1 = the track's PEN note). SLICE 1-16: a pad plays that slice now (with REC on the FM-1 it is written; TAKE writes
what you played in the last loop). ROLL and ROLL/2: while held, the slice that played last comes again on every step
(or twice a step). HALF, DOUBLE, BACKWARDS: the pattern's slices transformed; DICE: re-ordered, the kick and snare kept
on the beats; RESET: 1..16 in a row. CHOP writes a re-order from the library over the loop (UNDO on the FM-1 takes it
back); ROLLS and SWAP set the dice; SLICES says how many the break has (8, 16, 32): the three show the tablet's
track's (SAGGA SEQ 0.21 sends them back; CHOP is a move, it shows the last one you wrote).
Channel 13: CC 76-91 pads, 65 ROLL, 71 ROLL/2, 66-70 the moves, 107 TAKE, 72-75 the knobs. The FM-1: SAVE K2 = REMOTE
13 + 14; wire OUT to it (USB PORTS 2: port 2)."""

    params = [
        Radio("bg", "Background", ControllerBase.BG_OPTIONS, default="Wine", config_only=True),
        WIDE if PAGES == "wide" else TALL,
    ]

    cc_outputs = sorted({c.cc for c in CELLS})
    outputs = ["CC on ch 13: the slices and the moves of a SAGGA SEQ 0.12 BREAK track"]

    TRIGGERS = frozenset(c.param.name for c in CELLS if isinstance(c.param, Button) and c.param.trigger)

    def on_param_change(self, name, value):
        super().on_param_change(name, value)
        if name in self.TRIGGERS and value:          # a pad: 127 (the slice sounds), then 0 (its note-off)
            b = self._effective_binding(name)
            if b is not None:
                self.send_cc(b["channel"], b["cc"], b.get("off", 0))
            self.set_param(name, False, persist=False)

    def panic(self):
        """the hub's PANIC: the ROLLs let go; the knobs stay"""
        for cell in CELLS:
            name = cell.param.name
            if isinstance(cell.param, Button) and name not in self.TRIGGERS and self.get_param(name):
                b = self._effective_binding(name)
                if b is not None:
                    self.send_cc(b["channel"], b["cc"], b.get("off", 0))
                self.set_param(name, False, persist=False)
