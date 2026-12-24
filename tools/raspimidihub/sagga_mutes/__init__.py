# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA MUTES - a RaspiMIDIHub controller for SAGGA SEQ 0.8: the tracks' mutes, kills and RETRIG, on MIDI channel 14
(0.28: twelve tracks; 0.31: and the groups; 0.33: and the SOLOS, under the mutes - on MIDI channel 12, the tablet's:
channel 14 has no number left. They need REMOTE 13 + 14 on the FM-1 (SAVE + K2), as SAGGA Live does).

MUTE 1-12 switch a track's mute (with MUTE QUEUE on, at the next quantised moment); KILL 1-12 silence a track while
they are on; RETRIG 1-12 send a track back to its first step on the next step. 0.31: under each of the three, the four
GROUPS - the drums, the bass, the melodic ones, all of them (the CCs of tracks 13-16 until 0.27): MUTE a group (it goes
quiet if any of it plays, else it comes back; ALL ON: every track audible), KILL a group while on (the fourth: all but
the tablet's track), RETRIG a group. Wire this plugin's OUT to the FM-1 in RaspiMIDIHub's matrix.

0.34.2: the page is WIDE (a tablet held sideways): SAGGA Mutes Wide's four rows of sixteen - the MUTES, the SOLOS, the
KILLS, the RETRIGS (RTRG); in each the twelve tracks, then the four groups - with its short labels. TALL (four a row,
sixteen rows) is still here: the Pi's page chooses (below: TALL or WIDE). SAGGA Mutes Wide stays what it is, wide
always: whoever has it in the matrix keeps it.
"""

import dataclasses
import os

from raspimidihub.controller_base import ControllerBase
from raspimidihub.plugin_api import Button, LayoutCell, LayoutGrid, Radio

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

CH = 13                                   # MIDI channel 14 (0-based)
CH_TAB = 11                               # MIDI channel 12, the tablet's (0.33: the solos - CC 64-75, 76-78 the groups, 79 none)
TRACKS = 12                               # 0.28: the FM-1's tracks (until 0.27: sixteen)
GROUPS = ("DRUMS", "BASS", "MELODIC", "ALL")   # 0.31: on the CCs of tracks 13-16 - 60-63, 76-79, 102-105

CELLS = [
    *[LayoutCell(Button("m%d" % i, "MUTE %d" % (i + 1), color="green", trigger=True),
                 col=(i % 4) + 1, row=1 + i // 4, channel=CH, cc=48 + i) for i in range(TRACKS)],
    *[LayoutCell(Button("mg%d" % g, "ALL ON" if g == 3 else "MUTE " + GROUPS[g], color="yellow", trigger=True),
                 col=g + 1, row=4, channel=CH, cc=48 + TRACKS + g) for g in range(4)],
    *[LayoutCell(Button("s%d" % i, "SOLO %d" % (i + 1), color="yellow", trigger=True),             # 0.33: the solos, with the mutes (yellow: the page draws green, yellow, red, blue)
                 col=(i % 4) + 1, row=5 + i // 4, channel=CH_TAB, cc=64 + i) for i in range(TRACKS)],
    *[LayoutCell(Button("sg%d" % g, "NO SOLO" if g == 3 else "SOLO " + GROUPS[g], color="yellow", trigger=True),
                 col=g + 1, row=8, channel=CH_TAB, cc=64 + TRACKS + g) for g in range(4)],
    *[LayoutCell(Button("k%d" % i, "KILL %d" % (i + 1), color="red"),
                 col=(i % 4) + 1, row=9 + i // 4, channel=CH, cc=64 + i) for i in range(TRACKS)],
    *[LayoutCell(Button("kg%d" % g, "KILL ALL BUT T" if g == 3 else "KILL " + GROUPS[g], color="red"),
                 col=g + 1, row=12, channel=CH, cc=64 + TRACKS + g) for g in range(4)],
    *[LayoutCell(Button("r%d" % i, "RETRIG %d" % (i + 1), color="blue", trigger=True),
                 col=(i % 4) + 1, row=13 + i // 4, channel=CH, cc=90 + i) for i in range(TRACKS)],
    *[LayoutCell(Button("rg%d" % g, "RETRIG " + GROUPS[g], color="blue", trigger=True),
                 col=g + 1, row=16, channel=CH, cc=90 + TRACKS + g) for g in range(4)],
]


# the WIDE page (0.34.2): SAGGA Mutes Wide's - sixteen cells a row, a row of MUTES, of SOLOS, of KILLS, of RETRIGS; in
# each the twelve tracks, then the four groups; its labels (sixteen buttons in a row: short ones)
WIDE_COLS = 16
WIDE_ROWS = tuple(" ".join(["%s%d" % (x, i) for i in range(TRACKS)] + ["%sg%d" % (x, g) for g in range(4)]) for x in "mskr")
WIDE_LABELS = {"mg2": "MUTE MEL", "sg2": "SOLO MEL", "kg2": "KILL MEL", "kg3": "KILL ALL-T", "rg3": "RTRG ALL",
               **{"rg%d" % g: "RTRG " + ("DRUMS", "BASS", "MEL")[g] for g in range(3)},
               **{"r%d" % i: "RTRG %d" % (i + 1) for i in range(TRACKS)}}
WIDE_WRAP = frozenset("%sg%d" % (x, g) for x in "mskr" for g in range(4))   # (the groups' labels: two lines, a cell here is 49 points wide)

PAGES = _pages()
TALL = LayoutGrid("controller", "", cols=4, rows=16, labels_param="cell_labels", bindings_param="cell_bindings", cells=CELLS)
try:
    WIDE = LayoutGrid("controller", "", cols=WIDE_COLS, rows=len(WIDE_ROWS), labels_param="cell_labels", bindings_param="cell_bindings",
                      cells=_wide(CELLS, WIDE_ROWS, WIDE_COLS, WIDE_LABELS, WIDE_WRAP))
except Exception:                         # (never: the tests draw every page both ways. But a page that fails here is a
    WIDE = TALL                           # page the hub does not load: its instances would be lost. Tall, then)


class SaggaMutes(ControllerBase):
    """SAGGA SEQ's 12 mutes, kills and RETRIG on channel 14."""

    NAME = "SAGGA Mutes"
    DESCRIPTION = "SAGGA SEQ (M-VAVE FM-1): mute, kill, retrigger the 12 tracks, on ch 14"
    AUTHOR = "SAGGA SEQ"
    VERSION = "0.47.0"
    HELP = """\
WIDE (0.34.2): the page is drawn for a tablet held sideways, as SAGGA Mutes Wide is - four rows of sixteen: the MUTES,
the SOLOS, the KILLS, the RETRIGS (RTRG); in each the twelve tracks, then the groups (MEL: the melodic ones; KILL
ALL-T: all but the tablet's track). For a phone held upright the Pi's own page (LE PAGINE DEL TABLET) puts the SAGGA
pages back to four cells a row.
MUTE 1-12: a track's mute on / off (it waits for the QUANTISE if MUTE QUEUE is on in SAGGA SEQ). SOLO 1-12 (0.33): a
track's solo on / off - only the tracks in solo play; SOLO DRUMS / BASS / MELODIC a group's, NO SOLO takes them all away
(the solos go out on MIDI channel 12: the FM-1 hears them with REMOTE 13 + 14, SAVE + K2). KILL 1-12: the track
is silent while the button is on, its notes stop at once. RETRIG 1-12: the track starts again from its first step on
its next step (the others go on). Under each, the GROUPS (0.31): DRUMS (the DRUM tracks), BASS (a BASS, SUB, RUMBLE or
LOG DRUM role), MELODIC (the others), ALL - MUTE a group (quiet if any of it plays, else back; ALL ON: every track
audible), KILL a group (ALL BUT T: every track but the tablet's, the one TRACK picks on SAGGA Live or Engines), RETRIG
a group. CC 48-63, 64-79 and 90-105 on MIDI channel 14; wire OUT to the FM-1."""

    params = [
        Radio("bg", "Background", ControllerBase.BG_OPTIONS, default="Wine", config_only=True),
        WIDE if PAGES == "wide" else TALL,
    ]

    cc_outputs = list(range(48, 64)) + list(range(64, 80)) + list(range(90, 106))
    outputs = ["CC 48-63, 64-79, 90-105 on ch 14: mutes, kills, RETRIG of SAGGA SEQ's tracks and groups",
               "CC 64-79 on ch 12: the solos of the tracks and of the groups (0.33)"]

    TRIGGERS = frozenset(["m%d" % i for i in range(TRACKS)] + ["r%d" % i for i in range(TRACKS)] +
                         ["mg%d" % g for g in range(4)] + ["rg%d" % g for g in range(4)] +
                         ["s%d" % i for i in range(TRACKS)] + ["sg%d" % g for g in range(4)])

    def on_param_change(self, name, value):
        super().on_param_change(name, value)
        if name in self.TRIGGERS and value:
            b = self._effective_binding(name)
            if b is not None:
                self.send_cc(b["channel"], b["cc"], b.get("off", 0))
            self.set_param(name, False, persist=False)

    def panic(self):
        """the hub's PANIC: the KILLs that are held are let go"""
        for cell in CELLS:
            name = cell.param.name
            if isinstance(cell.param, Button) and name not in self.TRIGGERS and self.get_param(name):
                b = self._effective_binding(name)
                if b is not None:
                    self.send_cc(b["channel"], b["cc"], b.get("off", 0))
                self.set_param(name, False, persist=False)
