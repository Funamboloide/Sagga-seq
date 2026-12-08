# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA MUTES WIDE - SAGGA Mutes for a tablet held sideways (0.33): the same buttons, the same numbers, in four rows of
sixteen - a row of MUTES, a row of SOLOS, a row of KILLS, a row of RETRIGS; in each row the twelve tracks, then the four
groups. (SAGGA Mutes is four buttons a row and sixteen rows: on a screen held sideways it is a long page to scroll.
RaspiMIDIHub draws a page's grid as wide as the screen, its columns all the same: sixteen columns fill a wide screen
and the four rows stay in sight.)

Use this page OR SAGGA Mutes, not both wired at once: they send the same numbers. Wire this plugin's OUT to the FM-1 in
RaspiMIDIHub's matrix; the solos go out on MIDI channel 12 (REMOTE 13 + 14 on the FM-1: SAVE + K2).
"""

from raspimidihub.controller_base import ControllerBase
from raspimidihub.plugin_api import Button, LayoutCell, LayoutGrid, Radio

CH = 13                                   # MIDI channel 14 (0-based)
CH_TAB = 11                               # MIDI channel 12, the tablet's: the solos (CC 64-75, 76-78 the groups, 79 none)
TRACKS = 12
GROUPS = ("DRUMS", "BASS", "MEL", "ALL")  # (short: sixteen buttons in a row)

# name prefix, the label's word, colour, a tap (True) or held (False), channel, the first CC of the tracks, of the groups,
# the fourth group's label
ROWS = (
    ("m", "MUTE", "green", True, CH, 48, 60, "ALL ON"),
    ("s", "SOLO", "yellow", True, CH_TAB, 64, 76, "NO SOLO"),      # (the page draws four lights: green, yellow, red, blue)
    ("k", "KILL", "red", False, CH, 64, 76, "KILL ALL-T"),
    ("r", "RTRG", "blue", True, CH, 90, 102, "RTRG ALL"),
)

CELLS = []
for _row, (_p, _word, _colour, _tap, _ch, _cc, _ccg, _last) in enumerate(ROWS):
    for _i in range(TRACKS):
        # (0.34.2: the space of a track's label does not break - MUTE 10 is a hair wider than its cell: in two lines
        # its button sat lower than MUTE 11's)
        CELLS.append(LayoutCell(Button("%s%d" % (_p, _i), "%s\u00a0%d" % (_word, _i + 1), color=_colour, trigger=_tap),
                                col=_i + 1, row=_row + 1, channel=_ch, cc=_cc + _i))
    for _g in range(4):
        CELLS.append(LayoutCell(Button("%sg%d" % (_p, _g), _last if _g == 3 else "%s %s" % (_word, GROUPS[_g]),
                                       color="yellow" if _p == "m" else _colour, trigger=_tap),
                                col=TRACKS + _g + 1, row=_row + 1, channel=_ch, cc=_ccg + _g))


class SaggaMutesWide(ControllerBase):
    """SAGGA SEQ's mutes, solos, kills and RETRIG in four rows of sixteen, for a screen held sideways."""

    NAME = "SAGGA Mutes Wide"
    DESCRIPTION = "SAGGA SEQ (M-VAVE FM-1): mute, solo, kill, retrigger the 12 tracks - four rows of 16, for a wide screen"
    AUTHOR = "SAGGA SEQ"
    VERSION = "0.33"
    HELP = """\
SAGGA Mutes for a tablet held sideways: four rows of sixteen buttons. Row 1 the MUTES, row 2 the SOLOS, row 3 the
KILLS, row 4 the RETRIGS (RTRG); in each row the twelve tracks, then the groups: DRUMS, BASS, MEL (the melodic ones)
and a fourth - ALL ON (every track audible), NO SOLO, KILL ALL-T (every track but the tablet's), RTRG ALL. They are
SAGGA Mutes' buttons and numbers: MUTE and RETRIG taps and KILL held on MIDI channel 14 (CC 48-63, 64-79, 90-105), the
SOLOS taps on channel 12 (CC 64-79; the FM-1 hears them with REMOTE 13 + 14, SAVE + K2). Use this page or SAGGA Mutes,
not the two wired together. Wire OUT to the FM-1."""

    params = [
        Radio("bg", "Background", ControllerBase.BG_OPTIONS, default="Wine", config_only=True),
        LayoutGrid("controller", "", cols=16, rows=4, labels_param="cell_labels", bindings_param="cell_bindings", cells=CELLS),
    ]

    cc_outputs = list(range(48, 64)) + list(range(64, 80)) + list(range(90, 106))
    outputs = ["CC 48-63, 64-79, 90-105 on ch 14: mutes, kills, RETRIG of SAGGA SEQ's tracks and groups",
               "CC 64-79 on ch 12: the solos of the tracks and of the groups"]

    TRIGGERS = frozenset(c.param.name for c in CELLS if c.param.trigger)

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
