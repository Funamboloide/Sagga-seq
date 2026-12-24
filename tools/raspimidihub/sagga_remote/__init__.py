# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA REMOTE - a RaspiMIDIHub controller for SAGGA SEQ 0.8 on the M-VAVE FM-1.

A page of buttons, knobs and a fader in RaspiMIDIHub's web interface (the phone, full screen) that sends the
commands of SAGGA SEQ as Control Changes on MIDI channel 14 (docs/SAGGA-SEQ.md, "SAGGA REMOTE"). In the hub's
matrix: connect this plugin's OUT to the FM-1 (nothing else needs it). With USB PORTS 2 (the FM-1's USB page): to its
port 2 ("Felucca MIDI 2"), where the FM-1 listens for the remote then.

0.8: the SNAPSHOTS (1-8 recall at the QUANTISE moment, STORE 1-8), CC CAPTURE, SEND, PATCHES (the Pi keeps the
synths' patches), HARMONY on / off, the global ECHO, WRITE LIVE.

0.32.1: the 32 scenes and the 16 snapshots from here too - SCENES picks the eight that SCENE 1-8 are (1-8, 9-16, 17-24,
25-32), SNAPS the eight that SNAP 1-8 and STORE 1-8 are (1-8, 9-16): the tablet's own banks, on channel 12 (CC 37 / 39;
they need REMOTE 13 + 14); MORPH TO reaches scene 32.

0.5.1: LOOP (a tap: it stays) and REPEAT (on while the button is on, it lands in time when you switch it off) share
their CC, as on the FM-1, where a tap is a LOOP and a hold is a REPEAT; EXIT, RESTART, STOP at the bar; the four
macros (INTENSITY, GATE, SWING, FILTER: 64 = 0) and TRANSPOSE (12 = 0).

0.34.2: the page is WIDE (a tablet held sideways): twelve cells a row, seven rows - the transport, the loops and the
tempo; the scenes in one line; MORPH, a long fader, with the macros; the eight snapshots in a line and their STORE
under each. TALL (four a row, nineteen rows) is still here: the Pi's page chooses (below: TALL or WIDE).

Copy this folder next to the hub's own plugins (README in tools/raspimidihub) and restart the hub.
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

CH = 13                                   # MIDI channel 14 (0-based), where the FM-1 listens for the remote
CH12 = 11                                 # channel 12: the tablet's own banks of scenes and snapshots (0.32.1)

QUANT_LABELS = ["AUTO", "NOW", "BEAT", "BAR", "2 BAR", "4 BAR", "8 BAR"]
SCENE_LABELS = ["SC%d" % (i + 1) for i in range(32)]            # 0.32.1: MORPH TO holds the 32 scenes (0.30-0.32: eight)
SCENE_BANKS = ["1-8", "9-16", "17-24", "25-32"]                 # 0.32.1: the eight scenes SCENE 1-8 are
SNAP_BANKS = ["1-8", "9-16"]                                    # ... the eight snapshots SNAP 1-8 and STORE 1-8 are
TRANS_LABELS = ["%+d" % (i - 12) if i != 12 else "0" for i in range(25)]
LOOPS = [("4", "1/4", 24), ("8", "1/8", 25), ("16", "1/16", 26), ("32", "1/32", 27)]


def tap(name, label, cc, col, row, color="green"):
    """a button that acts when it is pressed (the FM-1 gets 127 then 0)"""
    return LayoutCell(Button(name, label, color=color, trigger=True), col=col, row=row, channel=CH, cc=cc)


def hold(name, label, cc, col, row, color="yellow"):
    """a button that is on until it is pressed again (FILL, REPEAT, TEMP: on = held)"""
    return LayoutCell(Button(name, label, color=color), col=col, row=row, channel=CH, cc=cc)


def knob(name, label, cc, col, row, lo=0, hi=127, default=64, labels=None, ch=CH):
    return LayoutCell(Knob(name, label, min=lo, max=hi, default=default, labels=labels or []), col=col, row=row, channel=ch, cc=cc)


CELLS = [
    tap("play", "PLAY/STOP", 20, 1, 1),
    tap("cont", "CONTINUE", 21, 2, 1),
    tap("stopbar", "STOP @BAR", 87, 3, 1, "red"),
    tap("restart", "RESTART", 88, 4, 1, "yellow"),

    hold("fill", "FILL", 23, 1, 2, "blue"),
    tap("reload", "RELOAD", 22, 2, 2, "yellow"),
    hold("temp", "TEMP", 37, 3, 2, "red"),
    tap("panic", "PANIC", 38, 4, 2, "red"),

    *[tap("loop" + n, "LOOP " + lab, cc, i + 1, 3) for i, (n, lab, cc) in enumerate(LOOPS)],
    *[hold("rep" + n, "REP " + lab, cc, i + 1, 4) for i, (n, lab, cc) in enumerate(LOOPS)],

    tap("exit", "EXIT LOOP", 89, 1, 5, "yellow"),
    tap("undo", "UNDO", 36, 2, 5, "yellow"),
    tap("dice_keep", "KEEP DICE", 85, 3, 5),
    tap("muteq", "MUTE QUEUE", 39, 4, 5, "yellow"),

    tap("scdn", "SCENE -", 28, 1, 6, "blue"),
    tap("scup", "SCENE +", 29, 2, 6, "blue"),
    tap("evolve", "EVOLVE", 33, 3, 6),
    tap("freeze", "FREEZE", 34, 4, 6),

    *[tap("sc%d" % i, "SCENE %d" % (i + 1), 40 + i, (i % 4) + 1, 7 + i // 4, "blue") for i in range(8)],
    knob("scene_bank", "SCENES", 37, 1, 9, 0, 3, 0, SCENE_BANKS, ch=CH12),          # 0.32.1: which eight SCENE 1-8 are

    LayoutCell(Fader("morph", "MORPH", min=0, max=127, default=0), col=1, row=10, span_cols=3, channel=CH, cc=1),
    knob("morph_to", "MORPH TO", 2, 4, 10, 0, 31, 1, SCENE_LABELS),

    knob("intensity", "INTENSITY", 7, 1, 11),
    knob("gate", "GATE", 8, 2, 11),
    knob("swing", "SWING", 9, 3, 11),
    knob("filter", "FILTER", 10, 4, 11),

    knob("transpose", "TRANSPOSE", 11, 1, 12, 0, 24, 12, TRANS_LABELS),
    knob("quant", "QUANTISE", 6, 2, 12, 0, 6, 0, QUANT_LABELS),
    knob("evo_amt", "EVOLVE AMT", 4, 3, 12, default=32),
    knob("heat", "HEAT", 5, 4, 12, default=50),

    tap("bpm_dn", "TEMPO -1", 30, 1, 13),
    tap("bpm_up", "TEMPO +1", 31, 2, 13),
    tap("taptempo", "TAP", 32, 3, 13),
    tap("revert", "REVERT", 35, 4, 13),

    *[tap("snap%d" % i, "SNAP %d" % (i + 1), 106 + i, (i % 4) + 1, 14 + i // 4, "green") for i in range(8)],
    *[tap("store%d" % i, "STORE %d" % (i + 1), 12 + i, (i % 4) + 1, 16 + i // 4, "red") for i in range(8)],
    tap("capture", "CC CAPTURE", 114, 1, 18, "yellow"),
    tap("snd", "SEND SOUND", 115, 2, 18, "yellow"),
    tap("patches", "PATCHES", 116, 3, 18, "yellow"),
    tap("harmony", "HARMONY", 117, 4, 18, "blue"),
    tap("echo", "ECHO", 118, 1, 19, "blue"),
    tap("write", "WRITE LIVE", 119, 2, 19, "red"),
    LayoutCell(Button("take", "TAKE", color="red", trigger=True), col=3, row=19, channel=12, cc=107),   # 0.12: on channel 13
    knob("snap_bank", "SNAPS", 39, 4, 19, 0, 1, 0, SNAP_BANKS, ch=CH12),            # 0.32.1: which eight SNAP / STORE 1-8 are
]

# the WIDE page (0.34.2): twelve cells a row. The tall page's rows of four stay together, three to a line: the
# transport, FILL .. PANIC, EXIT LOOP .. MUTE QUEUE; the loops, the repeats, the tempo; SCENE - / + .. FREEZE and the
# eight scenes in one line; SCENES (which eight), MORPH six places wide, MORPH TO, the macros; SNAPS (which eight)
# over SNAP 1, the four knobs under the macros (eight knobs together); SNAP 1-8 and under each its STORE; beside the snapshots what is switched while playing
# (HARMONY, ECHO, WRITE LIVE, TAKE), beside the STOREs what is set up before (CC CAPTURE, SEND SOUND, PATCHES): the
# last row is the one a low screen cuts
WIDE_COLS = 12
WIDE_ROWS = (
    "play cont stopbar restart     fill reload temp panic     exit undo dice_keep muteq",
    "loop4 loop8 loop16 loop32     rep4 rep8 rep16 rep32      bpm_dn bpm_up taptempo revert",
    "scdn scup evolve freeze       sc0 sc1 sc2 sc3            sc4 sc5 sc6 sc7",
    "scene_bank morph*6 morph_to                              intensity gate swing filter",
    "snap_bank . . .               . . . .                    transpose quant evo_amt heat",
    "snap0 snap1 snap2 snap3       snap4 snap5 snap6 snap7    harmony echo write take",
    "store0 store1 store2 store3   store4 store5 store6 store7   capture snd patches",
)
# (a cell is 67 points wide: a label longer than that lies over the next one - measured in a browser with the hub's
# own style sheet; PLAY/STOP fits by a point and would break after its slash in a font a little wider)
WIDE_LABELS = {"play": "PLAY", "stopbar": "STOP@BAR", "muteq": "MUTE Q", "evo_amt": "EVO AMT", "transpose": "TRANSP.", "capture": "CC CAPT.",
               "snd": "SEND SND"}

PAGES = _pages()
TALL = LayoutGrid("controller", "", cols=4, rows=19, labels_param="cell_labels", bindings_param="cell_bindings", cells=CELLS)
try:
    WIDE = LayoutGrid("controller", "", cols=WIDE_COLS, rows=len(WIDE_ROWS), labels_param="cell_labels", bindings_param="cell_bindings",
                      cells=_wide(CELLS, WIDE_ROWS, WIDE_COLS, WIDE_LABELS))
except Exception:                         # (never: the tests draw every page both ways. But a page that fails here is a
    WIDE = TALL                           # page the hub does not load: its instances would be lost. Tall, then)


class SaggaRemote(ControllerBase):
    """SAGGA SEQ's live commands on channel 14."""

    NAME = "SAGGA Remote"
    DESCRIPTION = "SAGGA SEQ (M-VAVE FM-1): transport, LOOP / REPEAT, scenes, snapshots, MORPH, macros, TRANSPOSE on ch 14"
    AUTHOR = "SAGGA SEQ"
    VERSION = "0.47.0"
    HELP = """\
WIDE (0.34.2): the page is drawn for a tablet held sideways - twelve cells a row; the scenes in one line, MORPH a long
fader, each STORE under its SNAP. For a phone held upright the Pi's own page (LE PAGINE DEL TABLET) puts the SAGGA
pages back to four cells a row.
The live commands of SAGGA SEQ 0.8 on the M-VAVE FM-1, as Control Changes on MIDI channel 14. Wire this plugin's
OUT to the FM-1 in the matrix (with USB PORTS 2: to its port 2, "Felucca MIDI 2").

PLAY/STOP, CONTINUE, STOP @BAR (the end of the bar; again: no), RESTART (every track from step 1 at the QUANTISE
moment). FILL and TEMP are on until you press them again (on = held); RELOAD, PANIC.
LOOP 1/4 .. 1/32: a loop that stays (the same LOOP again, or EXIT LOOP: off). REP 1/4 .. 1/32: the same CC held: a
REPEAT while the button is on; switch it off and the music lands where it would have been.
UNDO (a dice waiting: back), KEEP DICE, MUTE QUEUE. SCENE - / + (all 32: 0.30) and 1-8 (QUANTISE decides when), EVOLVE,
FREEZE, REVERT. SCENES (0.32.1): which eight scenes SCENE 1-8 are - 1-8, 9-16, 17-24, 25-32 (on 9-16, SCENE 3 is scene
11; the FM-1's screen says the scene). MORPH glides the CC values from the scene playing to MORPH TO (any of the 32).
The macros act on every track (64 = 0): INTENSITY (velocity), GATE, SWING, FILTER (the CC lane 1 of every track).
TRANSPOSE moves the key (the tracks in key), 0 in the middle, at the QUANTISE moment. QUANTISE, EVOLVE AMT, HEAT.
TEMPO -1 / +1, TAP.
SNAP 1-8: a snapshot comes back (at the QUANTISE moment); STORE 1-8 keeps what plays now in it; SNAPS (0.32.1): which
eight they are - 1-8 or 9-16. SCENES and SNAPS are the tablet's own: turning them moves nothing on the FM-1 (a scene
or a snapshot then brought back takes the FM-1's cursor there, as from its own keys). They are on channel 12: they need
SAVE K2 = REMOTE 13 + 14 on the FM-1 (with REMOTE 14 alone: the first eight). CC CAPTURE: the CCs
your synths send go into the snapshot playing (again: off). SEND SOUND: its CC values out again. PATCHES: the Pi keeps
the synths' patches for it (patches.json on the Pi). HARMONY on / off, ECHO (every track), WRITE LIVE (what the live
EUCLID and algorithms play goes into the patterns). TAKE (0.12, channel 13): what was played on the keys or the pads
in the last loop of the tablet's track (TRACK on SAGGA Live, Engines or Mod) goes into its pattern.

The tracks' mutes, kills and RETRIG are in the SAGGA Mutes plugin; SAGGA Engines has the tracks as engines (mute,
pattern, length, retrig, kill) and SAGGA Mod the LFOs, the lanes, the throws and the knobs of the MOVES page."""

    params = [
        Radio("bg", "Background", ControllerBase.BG_OPTIONS, default="Slate", config_only=True),
        WIDE if PAGES == "wide" else TALL,
    ]

    cc_outputs = sorted({c.cc for c in CELLS})
    outputs = ["CC on ch 14 (TAKE on ch 13; SCENES and SNAPS on ch 12): the commands of SAGGA SEQ"]

    TRIGGERS = frozenset(c.param.name for c in CELLS if isinstance(c.param, Button) and c.param.trigger)

    def on_cc(self, channel, cc, value):
        """0.20.6: the FM-1 sends this cell's value back on channel 12 CC 34 (its own CC 6 is, in MIDI 2.0, part of an
        RPN / NRPN: RaspiMIDIHub 6's pages never get it from the FM-1 as a CC): taken as the cell's"""
        if channel == 11 and cc == 34:
            b = self._effective_binding('quant')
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
        """the hub's PANIC: what is held is let go (FILL, REPEAT, TEMP, KILL); the knobs stay where they are (a reset
        would change the FM-1's settings: QUANTISE, MORPH ...)"""
        for cell in CELLS:
            name = cell.param.name
            if isinstance(cell.param, Button) and name not in self.TRIGGERS and self.get_param(name):
                b = self._effective_binding(name)
                if b is not None:
                    self.send_cc(b["channel"], b["cc"], b.get("off", 0))
                self.set_param(name, False, persist=False)
