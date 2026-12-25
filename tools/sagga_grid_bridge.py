#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA GRID bridge: two Launchpad Minis <-> the FM-1 running SAGGA SEQ.

The FM-1 has a single USB MIDI cable, so the two Launchpads cannot plug into it. They plug into the Raspberry Pi
(next to RaspiMIDIHub); this script turns them into one 16 x 8 pad grid (left Launchpad = columns 1-8, right =
9-16) and talks the SAGGA GRID protocol with the FM-1 (docs/SAGGA-GRID.md):

    to the FM-1    channel 16 Note On/Off   note = y * 16 + x   pad down / up            (y = 0 is the top row)
                   channel 15 CC id 0..31   127 / 0             the 16 top + 16 side buttons
                   channel 16 CC 118        127 attach, 64 keep-alive, 0 detach
    from the FM-1  channel 16 Note On       note = y * 16 + x   velocity = LED role 0..15
                   channel 15 CC id 0..31   value = LED role

The FM-1 only says which role a pad has; the colours are in ROLE_RGB below: change them here, no reflash.

This is the idea of the midigrid mod for norns (github.com/jaggednz/midigrid, GPL-3.0): a virtual grid made of
two 8 x 8 quads, the first Launchpad the left one, the second the right one. What it learned about the
Launchpad Mini MK3 is used here: programmer mode, the flash and pulse layers cleared at start, only SysEx sent
to the Launchpad, the MIDI port of the second USB interface, up to 80 LEDs in one message.

    python3 sagga_grid_bridge.py --list
    python3 sagga_grid_bridge.py --identify                  # left half green, right half red: check which is which
    python3 sagga_grid_bridge.py [--swap] [--frame]          # run ('--fm1 REGEX' if the FM-1's port is named otherwise)

--frame: the left Launchpad turned a quarter anticlockwise (its round buttons down the left side and along the top,
its USB cable out at the top left), as midigrid does with a rotated quad: the round buttons frame the grid, 16 on top
and 8 on each side, and no cable sits between the two Launchpads.

Projects (SysEx, docs/SAGGA-SEQ.md): while the bridge runs, a project the FM-1 exports (EXPORT pad in the PROJ view)
is saved as a .sgq file in --dump-dir (default /boot/firmware/sagga: RaspiMIDIHub keeps the root file system
read-only, the boot partition is where it keeps what must survive; it is also the partition a Windows PC sees when
the SD card is put in it). RaspiMIDIHub mounts that partition read-only too: the bridge opens it for writing only while
it writes a file, as RaspiMIDIHub itself does (0.5; 0.4 could not save there). The files of that folder are the
LIBRARY the FM-1 shows on the grid's LIB view (0.5): load one, the next one (a setlist, in the order of the names),
save a project as a new file or over one. With the FM-1 stopped, from the Pi (or any computer with the FM-1 on USB):

    python3 sagga_grid_bridge.py --export [SLOT]             # the current project (or saved slot 1-8) to a file
    python3 sagga_grid_bridge.py --import FILE.sgq           # a file back into the FM-1 (it replaces the project)
    python3 sagga_grid_bridge.py --patterns FILE.json        # 0.36: patterns into the project that plays (the hub's editor)

0.42 THE PILOT (sagga_pilota.py, next to this file): with --pilota, or pilota.txt in --dump-dir saying "acceso" (the
hub's page writes it), the bridge leads the form of a piece on the FM-1 - an arc of sections, phrase after phrase, for
the minutes chosen; the grid's AUTO view, row 1, starts and steers it. 0.44: with the journey's own moves (MOSSA: which
groups play, a FILL, a RISER, a DROP, the energy) - in the FM-1's queue, at the phrase's boundary, in its trail; no
REMOTE to set (0.42-0.43 timed solos on the remote's channels from here).
THE GARDEN (sagga_giardino.py and giardino/): with --giardino, or giardino.txt saying "acceso", in a process of its own;
the AUTO view's row 2 is its tracks and rules. 0.44: THE HUMUS OF THE SET - every pattern that sounded and ended is a
seed, and on the tracks you give it a new pattern is born from those seeds as a PROPOSAL of the journey, brought in by a
SWAP at the phrase's boundary; nothing is written over what you wrote or over what played (0.43 grew HUMUS's own
species over the pattern that played). Both need the FM-1 of 0.44 (the regista's protocol 3: TRACCE, LEGGI, MOSSA).

needs mido and python-rtmidi (apt install python3-mido python3-rtmidi, or pip install mido python-rtmidi).
Launchpad Mini MK3 is what this was written for. --model mini drives the red / green Launchpad Mini (MK1, MK2)
and the first Launchpad. --model mk2 follows midigrid's driver for the Launchpad MK2
(note LEDs, palette colours) and is untested.
"""
import argparse
import json
import contextlib
import os
import queue
import re
import signal
import subprocess
import sys
import time
import zlib

# ----------------------------------------------------------------------------------------------- roles
# the order is the GL_* enum in firmware/src/sagga_grid.c (tests/sagga_bridge_tests.py checks it)
ROLE_NAMES = ["OFF", "FAINT", "DIM", "ON", "ACCENT", "PLAY", "CURSOR", "BLUE",
              "MUTED", "PEND", "FILL", "WHITE", "CYAN", "VIOLET", "ORANGE", "YELLOW",
              "TAIL", "TIE",                  # 0.12: a step a long note covers (a dark green), a step tied to the next
              "GHOST"]                        # 0.24: a COPY that plays (the pattern going round again in a longer track)
ROLE_PEND = ROLE_NAMES.index("PEND")          # blinks

# Launchpad RGB, 0..127 per channel
ROLE_RGB = {
    "OFF": (0, 0, 0),
    "FAINT": (5, 5, 8),
    "DIM": (14, 14, 18),
    "ON": (0, 70, 28),
    "ACCENT": (10, 127, 50),
    "PLAY": (127, 6, 6),
    "CURSOR": (127, 80, 0),
    "BLUE": (8, 30, 110),
    "MUTED": (40, 0, 0),
    "PEND": (127, 90, 0),
    "FILL": (100, 0, 90),
    "WHITE": (100, 100, 110),
    "CYAN": (0, 90, 100),
    "VIOLET": (60, 16, 110),
    "ORANGE": (80, 26, 0),
    "YELLOW": (100, 100, 0),
    "TAIL": (0, 28, 12),
    "TIE": (40, 110, 60),
    "GHOST": (0, 38, 48),         # a dim blue-green: the same pattern, not written there (an older bridge shows it DIM)
}
RGB = [ROLE_RGB[n] for n in ROLE_NAMES]

CH_PAD = 0x0F                     # MIDI channel 16 (pads, attach)
CH_CTL = 0x0E                     # MIDI channel 15 (buttons)
CC_ATTACH = 118
HEARTBEAT_S = 1.0
BLINK_S = 0.25
HEAL_S = 2.0                      # every LED is sent again now and then (a lost message cannot stay wrong for long)
FLUSH_MAX = 80                    # LEDs per SysEx message (the Launchpad takes 81; midigrid sends 80 as well)


# ----------------------------------------------------------------------------------------------- drivers
class Launchpad:
    """What the models share: an 8 x 8 pad field (notes 11..88, bottom left = 11), 8 buttons above, 8 on the right."""

    @staticmethod
    def pad_led(col, y): return 11 + 10 * (7 - y) + col         # y = 0 is the top row
    @staticmethod
    def side_led(j): return 89 - 10 * j                         # j = 0 is the top one

    def all_leds(self):
        return ([self.pad_led(c, y) for y in range(8) for c in range(8)]
                + [self.top_led(j) for j in range(8)] + [self.side_led(j) for j in range(8)])


class MK3(Launchpad):
    """Launchpad Mini [MK3], programmer mode: pads are notes 11..88, top row CC 91..98, side CC 89,79..19.
    SysEx header with device id 0Dh, RGB LED = command 03h, spec type 3 (led, r, g, b, each 0..127)."""
    name = "mk3"
    HEADER = [0xF0, 0x00, 0x20, 0x29, 0x02, 0x0D]

    @staticmethod
    def top_led(j): return 91 + j

    def init(self):
        """programmer mode, then (as midigrid does) the flash and pulse layers cleared: an LED that was left
        flashing or pulsing by something else would otherwise keep doing so under our static colours"""
        leds = self.all_leds()
        flash = [b for led in leds for b in (0x01, led, 0, 0)]
        pulse = [b for led in leds for b in (0x02, led, 0)]
        return [self.HEADER + [0x0E, 0x01, 0xF7],
                self.HEADER + [0x03] + flash + [0xF7],
                self.HEADER + [0x03] + pulse + [0xF7]]

    def exit(self): return [self.HEADER + [0x0E, 0x00, 0xF7]]       # back to live mode

    def decode(self, msg):
        """-> ('pad', col, y, velocity) | ('top', j, value) | ('side', j, value) | None"""
        if len(msg) != 3:
            return None
        st, d1, d2 = msg[0] & 0xF0, msg[1], msg[2]
        if st in (0x90, 0x80):
            r, c = divmod(d1, 10)
            if 1 <= r <= 8 and 1 <= c <= 8:
                return ("pad", c - 1, 8 - r, d2 if st == 0x90 else 0)
        elif st == 0xB0:
            if 91 <= d1 <= 98:
                return ("top", d1 - 91, d2)
            r, c = divmod(d1, 10)
            if c == 9 and 1 <= r <= 8:
                return ("side", 8 - r, d2)
        return None

    def leds(self, items):
        """items: [(led index, (r, g, b) 0..127)] -> SysEx messages"""
        out = []
        for i in range(0, len(items), FLUSH_MAX):
            body = []
            for led, (r, g, b) in items[i:i + FLUSH_MAX]:
                body += [0x03, led, r, g, b]
            out.append(self.HEADER + [0x03] + body + [0xF7])
        return out


# Launchpad MK2 / Pro / MK3 palette entries (index: approximate RGB, 0..127), from Novation's colour chart as
# I remember it: only used by the MK2 driver, which picks the nearest one
MK2_PALETTE = {
    0: (0, 0, 0), 1: (14, 14, 14), 2: (62, 62, 62), 3: (127, 127, 127),
    5: (127, 0, 0), 6: (44, 0, 0), 9: (127, 42, 0), 10: (44, 14, 0), 13: (127, 127, 0), 14: (44, 44, 0),
    21: (0, 127, 0), 22: (0, 44, 0), 37: (0, 84, 127), 38: (0, 32, 41), 45: (0, 0, 127), 46: (0, 0, 44),
    49: (42, 0, 127), 53: (127, 0, 127), 54: (44, 0, 44), 57: (127, 0, 42),
}


class MK2(Launchpad):
    """Launchpad [MK2] in its Session layout, driven the way midigrid drives 'launchpad mk2': no set-up message,
    pads are notes 11..88, an LED takes a Note On whose velocity is a palette index. The top row (CC 104..111,
    LED by Control Change) and the side buttons (notes 89,79..19) are my reading of the manual, not midigrid's.
    UNTESTED, and not for the first-generation Mini (that one has its own 0..127 red / green codes)."""
    name = "mk2"

    @staticmethod
    def top_led(j): return 104 + j

    def init(self): return []
    def exit(self): return []

    def decode(self, msg):
        if len(msg) != 3:
            return None
        st, d1, d2 = msg[0] & 0xF0, msg[1], msg[2]
        if st in (0x90, 0x80):
            r, c = divmod(d1, 10)
            v = d2 if st == 0x90 else 0
            if 1 <= r <= 8 and 1 <= c <= 8:
                return ("pad", c - 1, 8 - r, v)
            if c == 9 and 1 <= r <= 8:
                return ("side", 8 - r, v)
        elif st == 0xB0 and 104 <= d1 <= 111:
            return ("top", d1 - 104, d2)
        return None

    @staticmethod
    def nearest(rgb):
        """the palette index whose colour is closest; never black for a colour that is not black"""
        best, best_d = 0, None
        for idx, (r, g, b) in MK2_PALETTE.items():
            if idx == 0 and tuple(rgb) != (0, 0, 0):
                continue
            d = (r - rgb[0]) ** 2 + (g - rgb[1]) ** 2 + (b - rgb[2]) ** 2
            if best_d is None or d < best_d:
                best, best_d = idx, d
        return best

    def leds(self, items):
        return [[0xB0, led, self.nearest(rgb)] if led >= 104 else [0x90, led, self.nearest(rgb)] for led, rgb in items]


# first-generation Launchpad / Launchpad Mini (MK1 and the "MK2" Mini): red + green LEDs, 2 bits each
MINI_RG = {"OFF": (0, 0), "FAINT": (0, 1), "DIM": (1, 1), "ON": (0, 3), "ACCENT": (2, 3), "PLAY": (3, 0),
           "CURSOR": (3, 2), "BLUE": (0, 2), "MUTED": (1, 0), "PEND": (3, 3), "FILL": (3, 1), "WHITE": (3, 3),
           "CYAN": (1, 3), "VIOLET": (2, 1), "ORANGE": (2, 2), "YELLOW": (3, 3), "TAIL": (0, 1), "TIE": (1, 3),
           "GHOST": (0, 2)}


class Mini(Launchpad):
    """Launchpad Mini (MK1 / MK2, red-green) and the first Launchpad, in their X-Y layout (Programmer's Reference):
    pad = Note y*16+x, the right column Note y*16+8, the top row CC 104..111; an LED takes velocity
    16*green + red + 12 (both 0..3). Reset: CC 0 value 0."""
    name = "mini"

    @staticmethod
    def pad_led(col, y): return y * 16 + col
    @staticmethod
    def side_led(j): return j * 16 + 8
    @staticmethod
    def top_led(j): return 200 + j                 # (an id of ours; on the wire CC 104 + j)

    def init(self): return [[0xB0, 0, 0], [0xB0, 0, 1]]
    def exit(self): return [[0xB0, 0, 0]]

    def decode(self, msg):
        if len(msg) != 3:
            return None
        st, d1, d2 = msg[0] & 0xF0, msg[1], msg[2]
        if st in (0x90, 0x80) and d1 < 128:
            y, x = d1 >> 4, d1 & 15
            v = d2 if st == 0x90 else 0
            if y < 8 and x < 8:
                return ("pad", x, y, v)
            if y < 8 and x == 8:
                return ("side", y, v)
        elif st == 0xB0 and 104 <= d1 <= 111:
            return ("top", d1 - 104, d2)
        return None

    @staticmethod
    def velocity(rgb):
        r, g = MINI_RG.get(RGB_NAME.get(tuple(rgb), "OFF"), (0, 0))
        return 16 * g + r + 12

    def leds(self, items):
        return [[0xB0, 104 + led - 200, self.velocity(rgb)] if led >= 200 else [0x90, led, self.velocity(rgb)]
                for led, rgb in items]


RGB_NAME = {tuple(v): k for k, v in ROLE_RGB.items()}
DRIVERS = {"mk3": MK3, "mk2": MK2, "mini": Mini}
DEFAULT_PATTERN = {"mk3": "Launchpad Mini", "mk2": "Launchpad", "mini": "Launchpad"}
FM1_PATTERN = "FM-1|Felucca"      # the USB name of the FM-1; the Felucca-based firmware (and so SAGGA SEQ) calls itself "Felucca 2"
FM1_UPDATE = r"Felucca Update"    # 0.25: ... but NOT this one: the FM-1 while a firmware is being installed (its update loader,
                                  # another USB device with one MIDI port, the installer's). Until 0.24 the name matched: the
                                  # bridge, started again when "Felucca" became "Felucca Update", attached to the loader and sent
                                  # it its keep-alive every second for the whole install - on the port the firmware goes
                                  # through, where a channel message ends the SysEx being received (usb.c). Seen in a log of a
                                  # real install (it went well: the messages fell between two frames). Now the bridge waits.


# ----------------------------------------------------------------------------------------------- the bridge
class Bridge:
    """The translation, with no I/O: it is given send functions and is fed messages (lists of ints) and time.
    send_lp(idx, msg): idx 0 = left Launchpad, 1 = right.  send_fm1(msg)."""

    def __init__(self, send_lp, send_fm1, model="mk3", swap=False, heal_s=HEAL_S, turned=(False, False), grid=True):
        self.lp = DRIVERS[model]()
        self.send_lp, self.send_fm1 = send_lp, send_fm1
        self.swap = swap
        self.grid = grid               # 0.33: False - there are no Launchpads (the bridge runs for the library): the FM-1 is
                                       # never told a grid is there. Until 0.32 it was told so all the same: GRID ATTACHED on
                                       # its screen, and not a pad lit
        self.turned = tuple(bool(t) for t in turned)    # (left, right): turned a quarter anticlockwise (--frame)
        self.heal_s = heal_s
        self.role = {}                 # (idx, led index) -> role wanted
        self.shown = {}                # (idx, led index) -> rgb on the Launchpad
        self.dirty = set()
        self.phase = True              # blink
        self.next_beat = 0.0
        self.next_blink = 0.0
        self.next_heal = 0.0
        self.last_in = {}              # for the double-port guard

    # -- ends
    def _side(self, idx): return idx ^ 1 if self.swap else idx

    # -- where things are. A Launchpad, as it is built: pads (c, r), c and r 0..7 from the top left; the round
    # buttons above at (j, -1), those on the right at (8, j). Turned a quarter anticlockwise (--frame) a point
    # (c, r) is at (r, 7 - c): the top row of round buttons runs down the left side (its first one at the bottom),
    # the right column runs along the top (its first one on the left), and the USB socket, on the right edge near
    # the top, ends up on the top edge at the left, out of the way of the other Launchpad.
    def _to_grid(self, half, c, r):
        return (r, 7 - c) if self.turned[half] else (c, r)

    def _from_grid(self, half, x, y):
        return (7 - y, x) if self.turned[half] else (x, y)

    def _led(self, c, r):
        """the LED of a point of the Launchpad as it is built"""
        if r < 0:
            return self.lp.top_led(c)
        if c > 7:
            return self.lp.side_led(r)
        return self.lp.pad_led(c, r)

    def _button(self, half, ident):
        """button 0..31 of the grid -> (c, r) on that half's Launchpad: 0-15 the row on top (8 each), 16-23 / 24-31 the
        column of each half (on the right of an upright Launchpad, on the left of a turned one), each from the top"""
        if ident < 16:
            x, y = ident & 7, -1
        else:
            x, y = (-1 if self.turned[half] else 8), ident & 7
        return self._from_grid(half, x, y)

    def _blank(self, idx):
        leds = self.lp.all_leds()
        for m in self.lp.leds([(led, (0, 0, 0)) for led in leds]):
            self.send_lp(idx, m)
        for led in leds:
            self.shown[(idx, led)] = (0, 0, 0)

    def start(self, now=0.0):
        self.next_beat = now + HEARTBEAT_S
        self.next_blink = now + BLINK_S
        self.next_heal = now + self.heal_s
        if not self.grid:
            self.send_fm1([0xB0 | CH_PAD, CC_ATTACH, 0])     # (a grid the FM-1 still believes in: GRID LOST, at once)
            return
        for idx in (0, 1):
            for m in self.lp.init():
                self.send_lp(idx, m)
            self._blank(idx)
        self.send_fm1([0xB0 | CH_PAD, CC_ATTACH, 127])

    def again(self, init=True):
        """0.33: the start once more, a moment after it - a Launchpad just plugged in may have lost its first messages,
        and so may the FM-1 its own: the Launchpads are set up again (init), every light is sent again, and the FM-1 is
        asked for all of them (an attach of 127: it paints the whole grid)"""
        if not self.grid:
            return
        for idx in (0, 1):
            for m in (self.lp.init() if init else []):
                self.send_lp(idx, m)
        self.shown.clear()
        self.dirty.update(self.role)
        self.send_fm1([0xB0 | CH_PAD, CC_ATTACH, 127])

    def stop(self):
        if not self.grid:
            return
        self.send_fm1([0xB0 | CH_PAD, CC_ATTACH, 0])
        for idx in (0, 1):
            self._blank(idx)
            for m in self.lp.exit():
                self.send_lp(idx, m)

    # -- Launchpad -> FM-1
    def lp_in(self, idx, msg, port=None, now=0.0):
        """a message from Launchpad idx (0 left, 1 right); returns what it was, or None"""
        ev = self.lp.decode(list(msg))
        if ev is None:
            return None
        key = (idx, tuple(msg))
        last = self.last_in.get(key)
        if last and port is not None and last[0] != port and now - last[1] < 0.004:
            return None                 # the same press from a second MIDI port of the same Launchpad
        self.last_in[key] = (port, now)
        side = self._side(idx)
        if ev[0] == "pad":
            _, col, y, vel = ev
            x, y = self._to_grid(side, col, y)
            self.send_fm1([0x90 | CH_PAD, y * 16 + x + 8 * side, vel & 0x7F])
        else:
            kind, j, val = ev
            x, y = self._to_grid(side, *((j, -1) if kind == "top" else (8, j)))
            ident = (x if y < 0 else 16 + y) + 8 * side
            self.send_fm1([0xB0 | CH_CTL, ident, 127 if val >= 64 else 0])
        return ev

    # -- FM-1 -> Launchpads
    def fm1_in(self, msg):
        msg = list(msg)
        if len(msg) != 3:
            return
        st, d1, d2 = msg[0] & 0xF0, msg[1], msg[2]
        ch = msg[0] & 0x0F
        if ch == CH_PAD and st in (0x90, 0x80) and d1 < 128:
            x, y = d1 & 15, d1 >> 4
            if y < 8:
                half = x >> 3
                self._set(half, self._led(*self._from_grid(half, x & 7, y)), d2 if st == 0x90 else 0)
        elif ch == CH_CTL and st == 0xB0 and d1 < 32:      # 0-7 / 8-15 top row, 16-23 / 24-31 side column: left / right
            half = (d1 >> 3) & 1
            self._set(half, self._led(*self._button(half, d1)), d2)

    def _set(self, fm_half, led, role):
        idx = self._side(fm_half)
        if role >= len(RGB):
            role = 2                                 # (a role of a newer firmware this bridge does not know: DIM, not dark)
        if self.role.get((idx, led)) != role:
            self.role[(idx, led)] = role
            self.dirty.add((idx, led))

    def tick(self, now):
        """flush LED changes, blink, heal, keep-alive; call every few ms"""
        if now >= self.next_beat:
            self.next_beat = now + HEARTBEAT_S
            if self.grid:
                self.send_fm1([0xB0 | CH_PAD, CC_ATTACH, 64])
        if now >= self.next_blink:
            self.next_blink = now + BLINK_S
            self.phase = not self.phase
            for k, role in self.role.items():
                if role == ROLE_PEND:
                    self.dirty.add(k)
        if self.heal_s and now >= self.next_heal:
            self.next_heal = now + self.heal_s
            self.shown.clear()                       # forget what the Launchpads show: every LED is sent again
            self.dirty.update(self.role)
        if not self.dirty:
            return
        todo = {0: [], 1: []}
        for idx, led in sorted(self.dirty):
            role = self.role[(idx, led)]
            rgb = RGB[role] if (role != ROLE_PEND or self.phase) else (0, 0, 0)
            if self.shown.get((idx, led)) != rgb:
                self.shown[(idx, led)] = rgb
                todo[idx].append((led, rgb))
        self.dirty.clear()
        for idx in (0, 1):
            for m in self.lp.leds(todo[idx]):
                self.send_lp(idx, m)

    def identify(self):
        """left half ON (green), right half PLAY (red; the first Launchpad Mini has no blue): which is the left one?
        The top left pad of each half is amber, and so are the first round button of each half's top row and the top
        one of each side column: if one of them is somewhere else, the layout (--frame, --swap) is not the one on the
        table"""
        for y in range(8):
            for x in range(16):
                self.fm1_in([0x90 | CH_PAD, y * 16 + x, 6 if y == 0 and x in (0, 8) else 3 if x < 8 else 5])
        for ident in (0, 8, 16, 24):
            self.fm1_in([0xB0 | CH_CTL, ident, 6])


# ----------------------------------------------------------------------------------------------- projects (SysEx)
# F0 7D 53 47 CMD ... F7, every byte 7-bit (firmware/src/sagga_store.c has the same description)
SX_HEAD = [0xF0, 0x7D, 0x53, 0x47]
SX_EXPORT, SX_DATA, SX_END, SX_STATUS = 0x01, 0x02, 0x03, 0x10
SX_CHUNK = 256
SX_MAX = 0x8000 - 0x100                     # the biggest image a slot takes
SX_LAST = 0x3FFF                            # the index a status for the END frame carries
SX_TEXT = {0: "ok", 1: "the FM-1 is busy: stop it (and let a save finish) first", 2: "a chunk arrived damaged",
           3: "a chunk came out of order", 4: "the image does not check out", 5: "it is not a SAGGA SEQ project",
           6: "that slot is empty", 7: "nobody listens"}
PROJECT_MAGIC = b"SGQB"                     # SAGGA SEQ 0.11 project image
PROJECT_MAGICS = (PROJECT_MAGIC, b"SGQA")   # ... and 0.10's, which 0.11 reads; nothing older (0.10 started the format over: SGQ3..SGQ9 are refused)
SX_LIB_LIST, SX_LIB_ENTRY, SX_LIB_LOAD, SX_LIB_SAVE, SX_LIB_ANSWER = 0x20, 0x21, 0x22, 0x23, 0x24
LIB_MAX = 112                               # the files the FM-1 shows (0.32: rows 1-7 of the LIB view; 0.5-0.31: 64)
LIB_NAME = 16                               # ... and the characters of a name
LIB_NEW = 0x3FFF                            # SX_LIB_SAVE: a new file


def pack7(data):
    """8-to-7, LSB first (as the FM-1's update protocol packs)"""
    out, acc, nb = [], 0, 0
    for b in data:
        acc |= b << nb
        nb += 8
        while nb >= 7:
            out.append(acc & 0x7F)
            acc >>= 7
            nb -= 7
    if nb:
        out.append(acc & 0x7F)
    return out


def unpack7(data):
    out, acc, nb = [], 0, 0
    for b in data:
        acc |= (b & 0x7F) << nb
        nb += 7
        if nb >= 8:
            out.append(acc & 0xFF)
            acc >>= 8
            nb -= 8
    return bytes(out)


def put7(v, n): return [(v >> (7 * i)) & 0x7F for i in range(n)]
def get7(b): return sum((x & 0x7F) << (7 * i) for i, x in enumerate(b))


def sx_cmd(msg):
    """the command of one of our SysEx messages, else None"""
    msg = list(msg)
    return msg[4] if len(msg) >= 6 and msg[:4] == SX_HEAD and msg[-1] == 0xF7 else None


def export_request(slot=None):
    """slot None: the project as it is now; 0-7: a saved slot"""
    return SX_HEAD + [SX_EXPORT] + ([slot] if slot is not None else []) + [0xF7]


def dump_frames(image):
    """the SysEx messages that carry an image: the chunks, then the end"""
    image = bytes(image)
    cnt = (len(image) + SX_CHUNK - 1) // SX_CHUNK
    out = []
    for i in range(cnt):
        data = pack7(image[i * SX_CHUNK:(i + 1) * SX_CHUNK])
        out.append(SX_HEAD + [SX_DATA] + put7(i, 2) + put7(cnt, 2) + data + [sum(data) & 0x7F, 0xF7])
    out.append(SX_HEAD + [SX_END] + put7(len(image), 3) + put7(zlib.crc32(image), 5) + [0xF7])
    return out


def check_image(image):
    """None if this looks like a project the FM-1 takes, else why not"""
    if len(image) < 8 or bytes(image[:4]) not in PROJECT_MAGICS:
        return "not a SAGGA SEQ project (no SGQB or SGQA at the start; 0.11 reads 0.10's projects, nothing older)"
    if len(image) > SX_MAX:
        return "too big (%d bytes, a slot takes %d)" % (len(image), SX_MAX)
    return None


class DumpReceiver:
    """Puts an export together. feed() every SysEx message from the FM-1: None while it is not complete (or not
    ours), ('image', bytes) when it is, ('error', text) when it went wrong or the FM-1 said no."""

    def __init__(self):
        self.chunks, self.count = {}, None

    def feed(self, msg):
        msg = list(msg)
        cmd = sx_cmd(msg)
        if cmd == SX_DATA and len(msg) >= 11:
            body = msg[5:-1]
            idx, cnt, data, s = get7(body[0:2]), get7(body[2:4]), body[4:-1], body[-1]
            if sum(data) & 0x7F != s:
                self.__init__()
                return ("error", "chunk %d arrived damaged" % idx)
            if idx == 0:
                self.chunks, self.count = {}, cnt
            if self.count != cnt:
                self.__init__()
                return ("error", "chunk %d does not belong to this export" % idx)
            self.chunks[idx] = unpack7(data)
        elif cmd == SX_END and len(msg) >= 14:
            body = msg[5:-1]
            length, crc = get7(body[0:3]), get7(body[3:8])
            have = self.count is not None and all(i in self.chunks for i in range(self.count))
            image = b"".join(self.chunks[i] for i in range(self.count))[:length] if have else b""
            self.__init__()
            if not have or len(image) != length:
                return ("error", "chunks are missing")
            if zlib.crc32(image) != crc:
                return ("error", "the export does not check out (CRC)")
            return ("image", image)
        elif cmd == SX_STATUS and len(msg) >= 9 and msg[5] != 0 and msg[5] in (1, 6):
            return ("error", "the FM-1 says: " + SX_TEXT.get(msg[5], "code %d" % msg[5]))
        return None


class DumpSender:
    """An import: chunk by chunk, each answered by the FM-1 (it has room for one SysEx frame), a damaged or
    unanswered one sent again (up to `tries` times), then the end. feed() the FM-1's messages, tick() the time;
    state is 'sending', then 'done' or 'failed' (error says why)."""

    def __init__(self, image, send, timeout=1.5, tries=3):
        self.frames, self.send = dump_frames(image), send
        self.timeout, self.tries = timeout, tries
        self.i, self.again, self.deadline = 0, 0, 0.0
        self.state, self.error = "idle", None

    def start(self, now):
        self.state = "sending"
        self._send(now)

    def _send(self, now):
        self.send(self.frames[self.i])
        self.deadline = now + self.timeout

    def _retry(self, now, why):
        if self.again < self.tries:
            self.again += 1
            self._send(now)
        else:
            self.state, self.error = "failed", why

    def feed(self, msg, now):
        msg = list(msg)
        if self.state != "sending" or sx_cmd(msg) != SX_STATUS or len(msg) < 9:
            return
        code, idx = msg[5], get7(msg[6:8])
        last = self.i == len(self.frames) - 1
        if idx != (SX_LAST if last else self.i):
            return                                   # (an answer to an earlier try)
        if code == 0:
            if last:
                self.state = "done"
            else:
                self.i, self.again = self.i + 1, 0
                self._send(now)
        elif code == 2:
            self._retry(now, SX_TEXT[2])
        else:
            self.state, self.error = "failed", "the FM-1 says: " + SX_TEXT.get(code, "code %d" % code)

    def tick(self, now):
        if self.state == "sending" and now >= self.deadline:
            self._retry(now, "the FM-1 does not answer (is it SAGGA SEQ 0.3 or later, and on?)")

    def progress(self): return "%d/%d" % (min(self.i + 1, len(self.frames)), len(self.frames))


# ----------------------------------------------------------------------------------------------- 0.36: the editor's patterns
# into the project the FM-1 plays, while it plays (firmware/src/sagga_link.c has the same description):
#   33 T P IDX CNT SZ S L DATA... SUM   a piece of pattern P of track T (its 64 steps and the engines' record, raw as the
#                                       core lays them out, LP_PIECE bytes a piece packed 8-to-7); S L the track's loop
#   34 CODE T P IDX                     the FM-1's answer to each (T 127: to a launch, IDX the tracks it queued)
#   35 P M M                            pattern P on the tracks of M (14 bits) at the QUANTISE
SX_LP_PUT, SX_LP_ANS, SX_LP_GO = 0x33, 0x34, 0x35
LP_PIECE = 256
LP_TEXT = {0: "kept", 1: "the track plays that pattern: the FM-1 does not write it", 2: "a TAPE track: it has no patterns",
           3: "a piece arrived damaged", 4: "the FM-1 is busy (a project coming in, a RELOAD)",
           5: "this FM-1 and the Pi's software are not of the same version", 6: "no pattern of the track is free"}


def lp_frames(t, p, data, start, length, step_size):
    """the SysEx messages that carry pattern p of track t (data: its bytes as the core has them)"""
    data = bytes(data)
    pieces = [data[i:i + LP_PIECE] for i in range(0, len(data), LP_PIECE)]
    out = []
    for i, pc in enumerate(pieces):
        body = pack7(pc)
        out.append(SX_HEAD + [SX_LP_PUT, t & 0x7F, p & 0x7F, i, len(pieces), step_size & 0x7F, start & 0x7F, length & 0x7F]
                   + body + [sum(body) & 0x7F, 0xF7])
    return out


def lp_go_frame(p, mask):
    return SX_HEAD + [SX_LP_GO, p & 0x7F, mask & 0x7F, (mask >> 7) & 0x7F, 0xF7]


class PatternSender:
    """0.36: patterns into the project the FM-1 plays, piece by piece, each answered (SysEx 34). A damaged piece: the
    pattern again from its first (up to `tries`); an unanswered one sent again. A pattern the FM-1 does not take (it
    plays it, a TAPE track) is left out and said; then, if asked, the launch. pats: [(t, p, data, start, length,
    step_size)]; go: (p, mask) or None. feed() the FM-1's messages, tick() the time; state 'sending', then 'done'
    (results: [(t, p, code)], went: the tracks the launch queued, or None) or 'failed' (error says why)."""

    def __init__(self, pats, send, go=None, timeout=1.5, tries=3):
        self.jobs = [(t, p, lp_frames(t, p, data, s, l, sz)) for (t, p, data, s, l, sz) in pats]
        self.send, self.go, self.timeout, self.tries = send, go, timeout, tries
        self.j, self.i, self.again, self.deadline = 0, 0, 0, 0.0
        self.state, self.error, self.results, self.went = "idle", None, [], None
        self.code = None                         # (failed: the FM-1's answer that stopped it; None: no answer)
        self.going = False

    def start(self, now):
        self.state = "sending"
        self._next_job(now)

    def _next_job(self, now):
        self.i, self.again = 0, 0
        if self.j < len(self.jobs):
            return self._send(now)
        if self.go is not None and not self.going:
            self.going = True
            self.send(lp_go_frame(*self.go))
            self.deadline = now + self.timeout
            return
        self.state = "done"

    def _send(self, now):
        self.send(self.jobs[self.j][2][self.i])
        self.deadline = now + self.timeout

    def _again(self, now, why, restart=False):
        if self.again >= self.tries:
            self.state, self.error = "failed", why
            return
        self.again += 1
        if restart:
            self.i = 0
        if self.going:
            self.send(lp_go_frame(*self.go))
            self.deadline = now + self.timeout
        else:
            self._send(now)

    def feed(self, msg, now):
        msg = list(msg)
        if self.state != "sending" or sx_cmd(msg) != SX_LP_ANS or len(msg) < 10:
            return
        code, t, p, idx = msg[5:9]
        if self.going:
            if t == 127:
                self.went = idx if code == 0 else 0
                self.state = "done"
            return
        jt, jp, frames = self.jobs[self.j]
        if (t, p) != (jt & 0x7F, jp & 0x7F) or idx != self.i:
            return                                   # (an answer to an earlier try)
        if code == 0:
            if self.i + 1 < len(frames):
                self.i += 1
                self.again = 0
                return self._send(now)
            self.results.append((jt, jp, 0))
            self.j += 1
            return self._next_job(now)
        if code == 3:
            self.code = 3
            return self._again(now, LP_TEXT[3], restart=True)
        if code in (1, 2):                           # (that one is left out; the others go)
            self.results.append((jt, jp, code))
            self.j += 1
            return self._next_job(now)
        self.state, self.error, self.code = "failed", "the FM-1 says: " + LP_TEXT.get(code, "code %d" % code), code

    def tick(self, now):
        if self.state == "sending" and now >= self.deadline:
            self._again(now, "the FM-1 does not answer (is it SAGGA SEQ 0.36 or later, and on?)")

    def summary(self):
        """what happened, for the hub's page: the patterns in, those left out (and why), the launch"""
        ok = [(t, p) for t, p, c in self.results if c == 0]
        out = []
        if ok:
            out.append("in the FM-1: " + ", ".join("T%d P%d" % (t + 1, p + 1) for t, p in ok))
        for t, p, c in self.results:
            if c:
                out.append("T%d P%d left out: %s" % (t + 1, p + 1, LP_TEXT.get(c, "code %d" % c)))
        if self.go is not None and self.went is not None:
            out.append("P%d launched on %d track%s at the QUANTISE" % (self.go[0] + 1, self.went, "" if self.went == 1 else "s"))
        return "; ".join(out) or "nothing sent"


def lp_request(req):
    """the hub's request (a dict: pats [{t, p, s, l, sz, hex}], go {p, mask} or None) as PatternSender's arguments;
    ValueError if it is not one"""
    pats = []
    for x in req.get("pats") or []:
        t, p, s, l, sz = (int(x[k]) for k in ("t", "p", "s", "l", "sz"))
        data = bytes.fromhex(str(x["hex"]))
        if not (0 <= t < 12 and 0 <= p < 8 and 0 <= s < 64 and 1 <= l <= 64 and 1 <= sz < 128 and 0 < len(data) <= 64 * sz + 64):
            raise ValueError("pattern %r" % ({k: x.get(k) for k in ("t", "p", "s", "l", "sz")},))
        pats.append((t, p, data, s, l, sz))
    go = req.get("go")
    if go is not None:
        go = (int(go["p"]), int(go["mask"]))
        if not (0 <= go[0] < 8 and 0 <= go[1] < (1 << 14)):
            raise ValueError("launch %r" % (go,))
    if not pats and go is None:
        raise ValueError("nothing to send")
    return pats, go


def default_dump_dir():
    """where exports go: the boot partition (RaspiMIDIHub's Pi: mounted read-only, BootWriter opens it for a write),
    else ~/sagga-projects"""
    for d in ("/boot/firmware", "/boot"):
        if os.path.ismount(d):
            return os.path.join(d, "sagga")
    return os.path.expanduser("~/sagga-projects")


def read_mounts(path="/proc/mounts"):
    """[(mount point, options)] of the mounted file systems, or [] where there is no such file"""
    try:
        with open(path) as f:
            out = []
            for line in f:
                parts = line.split()
                if len(parts) >= 4:
                    out.append((parts[1].replace("\\040", " "), parts[3].split(",")))
            return out
    except OSError:
        return []


class BootWriter:
    """Writes files in a folder that may be on a partition mounted read-only (RaspiMIDIHub's /boot/firmware). Such a
    partition is remounted read-write for the write only, then read-only again, as RaspiMIDIHub does for its own
    config: under the same lock (/run/raspimidihub/boot-rw.lock), so that its window and ours never overlap. Needs
    root for that (the service runs as root; on the command line: sudo)."""

    LOCK = "/run/raspimidihub/boot-rw.lock"

    def __init__(self, folder, run=None, mounts=None, lock=LOCK):
        self.folder = folder
        self.run = run or (lambda cmd: subprocess.run(cmd, check=True, capture_output=True, timeout=10))
        self.mounts = mounts or read_mounts
        self.lock = lock

    def _mount_of(self, path):
        """(mount point, read-only?) of the file system path is on"""
        path = os.path.abspath(path)
        best, ro = "/", False
        for mp, opts in self.mounts():
            if (path == mp or path.startswith(mp.rstrip("/") + "/")) and len(mp) >= len(best):
                best, ro = mp, "ro" in opts
        return best, ro

    @contextlib.contextmanager
    def _locked(self):
        fd = None
        if self.lock and os.path.isdir(os.path.dirname(self.lock)):
            try:
                import fcntl
                fd = os.open(self.lock, os.O_CREAT | os.O_WRONLY, 0o600)
                fcntl.flock(fd, fcntl.LOCK_EX)
            except (OSError, ImportError):
                fd = None
        try:
            yield
        finally:
            if fd is not None:
                os.close(fd)                     # (releases the lock)

    @contextlib.contextmanager
    def writable(self):
        """the folder exists and can be written while inside"""
        mp, ro = self._mount_of(self.folder)
        if not ro:
            os.makedirs(self.folder, exist_ok=True)
            yield
            return
        if mp == "/":
            raise OSError("%s is on the read-only root file system" % self.folder)
        with self._locked():
            self.run(["mount", "-o", "remount,rw", mp])
            try:
                os.makedirs(self.folder, exist_ok=True)
                yield
                try:
                    self.run(["sync"])
                except Exception:
                    pass
            finally:
                try:
                    self.run(["mount", "-o", "remount,ro", mp])
                except Exception:
                    pass

    def write(self, path, data):
        """writes path (in the folder) in one go: a power cut leaves the old file or the new one, never half"""
        with self.writable():
            tmp = path + ".part"
            with open(tmp, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        return path


def new_name(folder):
    """sagga-001.sgq, sagga-002.sgq ...: the first number after the highest one there (never over an older file)"""
    hi = 0
    try:
        for n in os.listdir(folder):
            m = re.match(r"sagga-(\d+)\.sgq$", n, re.I)
            if m:
                hi = max(hi, int(m.group(1)))
    except OSError:
        pass
    return os.path.join(folder, "sagga-%03d.sgq" % (hi + 1))


def save_image(image, folder, when=None, writer=None):
    """writes the image as a new file (sagga-NNN.sgq) in folder; returns the path"""
    writer = writer or BootWriter(folder)
    with writer.writable():
        path = new_name(folder)
    return writer.write(path, image)


def natural_key(name):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]


def library_files(folder):
    """the .sgq files of the folder, in the order of their names (2-x before 10-x), at most LIB_MAX"""
    try:
        names = [n for n in os.listdir(folder) if n.lower().endswith(".sgq") and os.path.isfile(os.path.join(folder, n))]
    except OSError:
        return []
    return sorted(names, key=natural_key)[:LIB_MAX]


def lib_label(name):
    """what the FM-1 shows of a file name: without .sgq, 7-bit ASCII, at most LIB_NAME characters"""
    base = name[:-4] if name.lower().endswith(".sgq") else name
    return "".join(c if 32 <= ord(c) < 127 else "?" for c in base)[:LIB_NAME]


MINE_S = 15.0                     # an image is the library's for this long after it was asked for (SAVE on the grid, the editor)


class Library:
    """The FM-1's side of the files (docs/SAGGA-GRID.md, the LIB view): the list, a file sent to the FM-1 (an import),
    an export written as a new file or over one. fm1_sysex() every SysEx message from the FM-1, tick() the time.
    send_fm1(msg) sends to the FM-1; log(text) says what happened."""

    def __init__(self, folder, send_fm1, writer=None, log=print):
        self.folder, self.send, self.log = folder, send_fm1, log
        self.writer = writer or BootWriter(folder)
        self.receiver = DumpReceiver()
        self.sender = None
        self.target = None                       # where the next export goes: a file name, or None (a new file)
        self.mine_until = -1e9                   # 0.32.2: an image that comes before this was asked for the library
        self.elsewhere = lambda: False           # ... and one that was not: is it another program's? (Control.export_elsewhere)
        self.files = []
        self.saved_n, self.saved_path, self.export_error = 0, None, None   # 0.14: what Control (the hub's editor) waits for
        self.sent_n, self.sent_error = 0, None

    def answer(self, code, idx=0):
        self.send(SX_HEAD + [SX_LIB_ANSWER, code] + put7(idx, 2) + [0xF7])

    def entry(self, idx):
        if idx == 0:
            self.files = library_files(self.folder)
        n = len(self.files)
        if not n:
            self.send(SX_HEAD + [SX_LIB_ENTRY, 0, 0, 0xF7])
        elif idx < n:
            self.send(SX_HEAD + [SX_LIB_ENTRY, idx, n] + [ord(c) for c in lib_label(self.files[idx])] + [0xF7])

    def load(self, idx, now):
        files = self.files or library_files(self.folder)
        if idx >= len(files):
            return self.answer(2, idx)
        self.load_path(os.path.join(self.folder, files[idx]), now, idx)

    def load_path(self, path, now, idx=0):
        """a file of the library to the FM-1 (0.14: also asked by the hub's editor, by name)"""
        try:
            with open(path, "rb") as f:
                image = f.read()
        except OSError as e:
            self.log("library: cannot read %s: %s" % (path, e))
            return self.answer(3, idx)
        why = check_image(image)
        if why:
            self.log("library: %s: %s" % (path, why))
            self.sent_n, self.sent_error = self.sent_n + 1, why
            return self.answer(3, idx)
        self.sender = DumpSender(image, self.send)
        self.sender.start(now)
        self.sending = os.path.basename(path)
        self.log("library: %s -> the FM-1" % self.sending)

    def save(self, image):
        try:
            if self.target:
                path = self.writer.write(os.path.join(self.folder, self.target), image)
            else:
                path = save_image(image, self.folder, writer=self.writer)
        except (OSError, subprocess.SubprocessError) as e:
            self.log("could not save the FM-1's project in %s: %s" % (self.folder, e))
            self.target = None
            self.export_error = str(e)
            return self.answer(1)
        self.target = None
        self.saved_n, self.saved_path = self.saved_n + 1, path
        self.log("project from the FM-1 saved: %s" % path)
        self.answer(0)

    def fm1_sysex(self, msg, now=0.0):
        msg = list(msg)
        cmd = sx_cmd(msg)
        if cmd is None:
            return
        body = msg[5:-1]
        if cmd == SX_LIB_LIST:
            self.entry(get7(body[0:2]) if len(body) >= 2 else 0)
        elif cmd == SX_LIB_LOAD and len(body) >= 2:
            self.load(get7(body[0:2]), now)
        elif cmd == SX_LIB_SAVE and len(body) >= 2:
            idx = get7(body[0:2])
            files = self.files or library_files(self.folder)
            self.target = files[idx] if idx != LIB_NEW and idx < len(files) else None
            self.mine_until = now + MINE_S
        elif cmd == SX_STATUS and self.sender is not None and self.sender.state == "sending":
            self.sender.feed(msg, now)
            self._sender_done()
        else:
            got = self.receiver.feed(msg)
            if got and got[0] == "image":
                mine, self.mine_until = now < self.mine_until, -1e9
                if not mine and self.elsewhere():        # 0.32.2: the banco's copy before a prova, an --export by hand
                    self.log("project from the FM-1: asked for by another program on the Pi (%d bytes), not saved in the library" % len(got[1]))
                else:
                    self.save(got[1])
            elif got:
                self.export_error = got[1]
                self.log("export: %s" % got[1])

    def _sender_done(self):
        if self.sender is not None and self.sender.state in ("done", "failed"):
            if self.sender.state == "failed":
                self.log("library: %s did not go to the FM-1: %s" % (self.sending, self.sender.error))
            self.sent_n, self.sent_error = self.sent_n + 1, (self.sender.error if self.sender.state == "failed" else None)
            self.sender = None

    def tick(self, now):
        if self.sender is not None:
            self.sender.tick(now)
            self._sender_done()


CONTROL_DIR = os.environ.get("SAGGA_CONTROL", "/run/sagga")
ELSEWHERE = "export-elsewhere"    # 0.32.2: in CONTROL_DIR - "the project the FM-1 is about to give is mine, not the library's"
ELSEWHERE_S = 20.0                # ... said no longer ago than this


def export_elsewhere_mark(folder=None, clock=time.monotonic):
    """0.32.2: a program that asks the FM-1 for its project for itself (the banco's copy before a prova, --export) says
    so here first, for the bridge that may be running: it hears the same image, and until now saved it in the library
    as a new file - one more sagga-NNN.sgq at every prova - and told the FM-1 SAVED ON THE PI, which took the banco's
    question (PC TEST? SEL = YES) off the FM-1's screen a second after it came: the first asking of every prova went
    unanswered. The file holds this computer's monotonic clock (the same for every program; the Pi's date can jump when
    the network gives it the time). True when it is written (no CONTROL_DIR: no bridge has run - nothing to tell)"""
    folder = CONTROL_DIR if folder is None else folder
    try:
        p = os.path.join(folder, ELSEWHERE)
        with open(p + ".part", "w") as f:
            f.write("%.3f\n" % clock())
        os.replace(p + ".part", p)
        return True
    except OSError:
        return False


class Control:
    """0.14: the hub's web editor (tools/hub/sagga_editor.py) asks the running bridge - it holds the FM-1's port - for
    the FM-1's project into a file of the library (export) or a file of the library into the FM-1 (import). It writes
    CONTROL_DIR/bridge-req.json ({"id", "op", "file"}); the bridge answers in bridge-ans-<id>.json ({"id", "ok", "msg"})
    and touches bridge-alive every second (the hub uses the bridge only while that is fresh).
    0.15, the editor follows the music and plays what it touches: while CONTROL_DIR/pos-want is fresh (the page asks
    the hub for positions), the bridge asks the FM-1 for them (SysEx 30) and writes each one that comes (31) into
    pos.json; bridge-preview.json ({"t", "notes", "vel", "gate", "tape"}) becomes a PREVIEW for the FM-1 (32).
    0.36, the patterns while it plays: op "patterns", file a .json of CONTROL_DIR (lp_request: the patterns, the
    launch) - PatternSender sends them (SysEx 33-35); the answer has "results" [[t, p, code]] and "went" too."""
    TIMEOUT = 12.0
    POS_WANT = 5.0                               # 0.15: pos-want younger than this: the positions are asked for
    POS_RENEW = 2.0                              # ... again this often (the FM-1 stops after 6 s without)

    def __init__(self, lib, folder=CONTROL_DIR, log=print):
        self.lib, self.folder, self.log = lib, folder, log
        self.job = None                          # (id, op, deadline, the count it waits past)
        self.alive_at = self.poll_at = -1e9
        self.pos_on, self.pos_at, self.pos_check_at, self.prev_at = False, -1e9, -1e9, -1e9   # 0.15
        self.pos_n = self.preview_n = 0
        self.lp = None                           # 0.36: the editor's patterns going to the FM-1 (PatternSender)
        try:
            os.makedirs(self.folder, exist_ok=True)
        except OSError as e:
            self.log("control: %s: %s (the hub's editor will use --export / --import)" % (self.folder, e))

    def export_elsewhere(self, clock=time.monotonic):
        """0.32.2: True, once, when another program has just said the FM-1's next project is its own
        (export_elsewhere_mark): the Library asks before it saves an image nobody asked it for"""
        p = os.path.join(self.folder, ELSEWHERE)
        try:
            with open(p) as f:
                text = f.read()
            os.unlink(p)                         # (once: the image after this one is the library's again)
            return 0.0 <= clock() - float(text.strip()) < ELSEWHERE_S
        except (OSError, ValueError):
            return False

    def _answer(self, rid, ok, msg, **extra):
        try:
            p = os.path.join(self.folder, "bridge-ans-%s.json" % re.sub(r"[^0-9A-Za-z-]", "", str(rid))[:40])
            with open(p + ".part", "w") as f:
                f.write(json.dumps(dict(id=rid, ok=ok, msg=msg, **extra)))
            os.replace(p + ".part", p)
        except OSError as e:
            self.log("control: cannot answer: %s" % e)

    def _start(self, req, now):
        rid, op, name = req.get("id", "0"), req.get("op"), os.path.basename(str(req.get("file", "")))
        if op == "patterns":                     # 0.36: the editor's patterns into the project that plays
            return self._start_patterns(rid, name, now)
        if not name.lower().endswith(".sgq"):
            return self._answer(rid, False, "not a .sgq file")
        if self.lib.sender is not None:
            return self._answer(rid, False, "a project is already going to the FM-1")
        if op == "export":
            self.lib.target, self.lib.export_error = name, None
            self.lib.mine_until = now + self.TIMEOUT
            self.job = (rid, op, now + self.TIMEOUT, self.lib.saved_n)
            self.lib.send(export_request(None))
            self.log("control: the FM-1's project -> %s" % name)
        elif op == "import":
            path = os.path.join(self.lib.folder, name)
            if not os.path.isfile(path):
                return self._answer(rid, False, "%s is not in the library" % name)
            n0 = self.lib.sent_n
            self.lib.load_path(path, now)
            self.job = (rid, op, now + self.TIMEOUT, n0)
        else:
            self._answer(rid, False, "op %r" % op)

    def _start_patterns(self, rid, name, now):
        if self.lp is not None or self.lib.sender is not None:
            return self._answer(rid, False, "something is already going to the FM-1")
        if not name.lower().endswith(".json"):
            return self._answer(rid, False, "not a .json request")
        path = os.path.join(self.folder, name)
        try:
            with open(path) as f:
                req = json.loads(f.read())
            pats, go = lp_request(req)
        except (OSError, ValueError, KeyError, TypeError) as e:
            return self._answer(rid, False, "not a request of patterns: %s" % e)
        finally:
            try:
                os.unlink(path)
            except OSError:
                pass
        self.lp = PatternSender(pats, self.lib.send, go)
        self.lp.start(now)
        self.job = (rid, "patterns", now + 4.0 + 0.5 * len(pats), 0)
        self.log("control: %d pattern(s) -> the FM-1%s" % (len(pats), " and a launch" if go else ""))

    # ---- 0.15: positions and previews
    def fm1_sysex(self, raw, now):
        """a position from the FM-1 (31) into pos.json; True if it was one (0.36: or an answer to the patterns)"""
        raw = list(raw)
        if raw[:5] == SX_HEAD + [SX_LP_ANS]:
            if self.lp is not None:
                self.lp.feed(raw, now)
            return True
        if raw[:5] != SX_HEAD + [SX_POS] or len(raw) < 5 + 8 + 32 + 1:
            return False
        b = raw[5:-1]
        # (0.32.1: 127 is "no song" and, since 0.30's 128 entries, the song's last one - the FM-1 0.32.1 says the song is
        #  on in the sixteenth place's step, which no track uses; an older FM-1: 127 is no song, as before)
        song_on = b[2] != 127 or bool(b[8 + 2 * 15] & 1)
        d = dict(playing=b[0], scene=b[1], song=b[2] if song_on else -1, clock=get7(b[3:6]), bpm=get7(b[6:8]),
                 steps=[b[8 + 2 * t] for t in range(16)], pats=[b[9 + 2 * t] for t in range(16)], at=round(time.time(), 3))
        try:
            p = os.path.join(self.folder, "pos.json")
            with open(p + ".part", "w") as f:
                f.write(json.dumps(d))
            os.replace(p + ".part", p)
            self.pos_n += 1
        except OSError:
            pass
        return True

    def _pos_tick(self, now):
        if now - self.pos_check_at < 0.5:
            return
        self.pos_check_at = now
        try:
            want = time.time() - os.path.getmtime(os.path.join(self.folder, "pos-want")) < self.POS_WANT
        except OSError:
            want = False
        if want and (not self.pos_on or now - self.pos_at >= self.POS_RENEW):
            self.lib.send(SX_HEAD + [SX_POS_SUB, 1, 0xF7])
            self.pos_on, self.pos_at = True, now
        elif not want and self.pos_on:
            self.lib.send(SX_HEAD + [SX_POS_SUB, 0, 0xF7])
            self.pos_on = False

    def _preview_tick(self, now):
        if now - self.prev_at < 0.02:
            return
        self.prev_at = now
        p = os.path.join(self.folder, "bridge-preview.json")
        try:
            with open(p) as f:
                req = json.loads(f.read())
            os.unlink(p)
        except (OSError, ValueError):
            return
        frame = preview_frame(req)
        if frame:
            self.lib.send(frame)
            self.preview_n += 1

    def tick(self, now):
        self._pos_tick(now)
        self._preview_tick(now)
        if now - self.alive_at >= 1.0:
            self.alive_at = now
            try:
                p = os.path.join(self.folder, "bridge-alive")
                with open(p, "w") as f:
                    f.write("%.0f\n" % time.time())
            except OSError:
                pass
        if self.job and self.job[1] == "patterns":
            rid, op, deadline, n0 = self.job
            self.lp.tick(now)
            if self.lp.state in ("done", "failed") or now > deadline:
                lp, self.lp, self.job = self.lp, None, None
                if lp.state == "done":
                    return self._answer(rid, True, lp.summary(), results=[list(r) for r in lp.results], went=lp.went)
                return self._answer(rid, False, lp.error or "no answer from the FM-1", results=[list(r) for r in lp.results], code=lp.code)
            return
        if self.job:
            rid, op, deadline, n0 = self.job
            if op == "export":
                if self.lib.saved_n > n0:
                    self.job = None
                    return self._answer(rid, True, "saved %s" % os.path.basename(self.lib.saved_path or ""))
                if self.lib.export_error:
                    self.job, self.lib.target = None, None
                    return self._answer(rid, False, self.lib.export_error)
            elif self.lib.sent_n > n0:
                self.job = None
                return self._answer(rid, self.lib.sent_error is None, self.lib.sent_error or "it is the FM-1's project now")
            if now > deadline:
                self.job = None
                if op == "export":
                    self.lib.target = None
                return self._answer(rid, False, "no answer from the FM-1 (is it stopped?)")
            return
        if now - self.poll_at < 0.2:
            return
        self.poll_at = now
        req = os.path.join(self.folder, "bridge-req.json")
        try:
            with open(req) as f:
                data = json.loads(f.read())
            os.unlink(req)
        except (OSError, ValueError):
            return
        if isinstance(data, dict):
            self._start(data, now)


SX_POS_SUB, SX_POS, SX_PREVIEW = 0x30, 0x31, 0x32      # 0.15 (firmware/src/sagga_link.c)


def preview_frame(req):
    """{"t", "notes", "vel", "gate" (10 ms), "tape"} as the FM-1's PREVIEW: 32 T VEL GATE FLAGS N NOTE*N; None if it
    is not one"""
    try:
        t, notes = int(req.get("t")), [int(n) for n in req.get("notes", [])][:6]    # (0.28: six notes a step)
        vel, gate, tape = int(req.get("vel", 100)), int(req.get("gate", 25)), 1 if req.get("tape") else 0
    except (TypeError, ValueError, AttributeError):
        return None
    if not 0 <= t < 12 or not notes or any(not 0 <= n < 128 for n in notes):   # (0.28: twelve tracks)
        return None
    return SX_HEAD + [SX_PREVIEW, t, max(1, min(127, vel)), max(1, min(100, gate)), tape, len(notes)] + notes + [0xF7]


# ----------------------------------------------------------------------------------------------- 0.11 the patterns
SX_PAT_ASK, SX_PAT_COUNT, SX_PAT_GET, SX_PAT, SX_PAT_PUT, SX_PAT_SAVED = 0x60, 0x61, 0x62, 0x63, 0x64, 0x65


PILOT_FILE = "pilota.txt"                         # 0.42: the pilot wanted (the hub's page writes it), with the projects
PILOT_ON = ("acceso", "on", "si", "s\u00ec", "1", "yes")
PILOT_STATE = "/run/sagga-pilota.json"            # (sagga_pilota.STATE_FILE: what the pilot keeps for a restart of the bridge)


def pilot_wanted(folder):
    """0.42: pilota.txt in the library's folder says "acceso" (no file, or another word: the pilot is not loaded)"""
    try:
        with open(os.path.join(folder, PILOT_FILE), encoding="utf-8") as f:
            return f.read(40).strip().lower() in PILOT_ON
    except (OSError, ValueError):
        return False


def pilot_leftover(path):
    """0.42: the bridge starts without the pilot (the hub's page turned it off) after the pilot ran -> (it ran, its
    section had taken tracks out). The FM-1 keeps them out (the music would go on with half of the tracks for no
    reason one can see) and the LEDs of the AUTO view's row 1 (until it is turned off: it forgets a regista only
    then): the bridge brings the tracks back (0.44: a MOSSA SEZIONE for every group, at the next bar; until 0.43
    they were solos) and darkens the row. The file is removed: it says so once.
    0.46.1: -> (it ran, its section had taken tracks out, it had set the energy): the energy the player had before
    the pilot is asked back too (ENERGIA 127: the FM-1 of 0.46.1 kept it; an older one answers that it cannot)."""
    try:
        with open(path) as f:
            d = json.load(f)
    except (OSError, ValueError):
        return False, False, False
    try:
        os.remove(path)
    except OSError:
        pass
    ok = isinstance(d, dict)
    return True, ok and bool(d.get("on") or d.get("section") or d.get("groups") not in (None, 7)), ok and bool(d.get("lent"))


GARDEN_FILE = "giardino.txt"                      # 0.43: the garden wanted (the hub's page writes it), with the projects
GARDEN_STATE = "/run/sagga-giardino.json"         # 0.46.1: (sagga_giardino.STATE_FILE: what the garden keeps for a restart of the bridge)


def garden_wanted(folder):
    """0.43: giardino.txt in the library's folder says "acceso" (the pilot's words)"""
    try:
        with open(os.path.join(folder, GARDEN_FILE), encoding="utf-8") as f:
            return f.read(40).strip().lower() in PILOT_ON
    except (OSError, ValueError):
        return False


def _giardino_module():
    """tools/sagga_giardino.py (installed in /opt/sagga next to the bridge, its giardino/ folder too)"""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.isfile(os.path.join(here, "sagga_giardino.py")) and here not in sys.path:
        sys.path.insert(0, here)
    import sagga_giardino
    return sagga_giardino


class PilotSeat:
    """0.43: the pilot as one of the regista's players (row 1 of the AUTO view)"""

    def __init__(self):
        self.guard = None

    def on_stato(self, st):
        if self.guard is not None:
            self.guard.call("on_stato", st, time.monotonic())

    def on_key(self, r):
        if self.guard is not None:
            self.guard.call("on_key", r, time.monotonic())


def _pilota_module():
    """tools/sagga_pilota.py (installed in /opt/sagga next to the bridge)"""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.isfile(os.path.join(here, "sagga_pilota.py")) and here not in sys.path:
        sys.path.insert(0, here)
    import sagga_pilota
    return sagga_pilota


class PilotGuard:
    """0.42: the bridge's calls to the pilot. A mistake of the pilot's must never end the bridge (the grid would go dark
    in the middle of a live, and the service would start it again into the same mistake): the first error is printed,
    the tracks its section took out come back (0.44: a MOSSA; until 0.43 its solos were taken away), and the pilot is
    off until the bridge starts again. A port that is gone (OSError) is the bridge's business: it goes on up, and the
    service starts the bridge again with the ports that are there."""

    def __init__(self, pilot, mossa, log=print):
        self.pilot, self.mossa, self.log = pilot, mossa, log
        self.error = None

    def call(self, name, *args):
        if self.error is not None:
            return None
        try:
            return getattr(self.pilot, name)(*args)
        except OSError:
            raise
        except Exception as e:
            import traceback
            self.error = "%s: %s" % (type(e).__name__, e)
            self.log("pilot: %s - the pilot is off until the bridge starts again\n%s" % (self.error, traceback.format_exc()))
            try:
                self.mossa(MV_SEZIONE, 7, 0)              # (every group plays: what it took out comes back ...)
                self.mossa(MV_ADESSO, 0, 0)               # (... at the next bar)
                if getattr(self.pilot, "lent", False):
                    self.mossa(MV_ENERGIA, 127, 0)        # (0.46.1: ... and the energy the player had before the pilot)
            except OSError:
                raise
            except Exception:
                pass
            return None

    def status(self):
        st = self.call("status")
        return st if st is not None else dict(on=False, error=self.error)

    def idle(self, now, idle=None):
        """how long the loop may wait for a message: less than IDLE_S when the pilot has something due sooner (the end
        of the piece, after OUTRO's stop)"""
        idle = IDLE_S if idle is None else idle
        w = self.call("wait", now)
        return idle if w is None else min(idle, max(0.0005, w))


PILOT_FINE_KEY = 12                               # 0.46.1: the pilot's row, pad 13: OUTRO (sagga_pilota: 8 + SECTIONS.index(OUTRO); 0.47: its name - FINE until 0.46)


def pilot_ending(st):
    """0.46.1, ONE OUTRO WHEN THE PILOT LEADS (sagga_giardino.py, giardino.py: on_pilota): what the garden is told of
    the pilot, from its status (PilotGuard.status) -> (it leads, its OUTRO: 0 no, 1 it comes with the next phrase, 2 it
    plays; 0.47.1: in how many phrases a DROP of its lands - 1, 2, or 0: giardino.py, THE DROP CALLS EVERYBODY). A pilot
    that failed leads nothing. (0.47: the section and both pads are called OUTRO - FINE until 0.46)"""
    st = st if isinstance(st, dict) else {}
    return (bool(st.get("on")), 2 if st.get("section") == "OUTRO" else 1 if st.get("coming") == "OUTRO" else 0,
            st.get("drop") if st.get("drop") in (1, 2) else 0)


def _patterns_module():
    """tools/hub/sagga_patterns.py (installed in /opt/sagga/hub next to the hub)"""
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.path.join(here, "hub"), here):
        if os.path.isfile(os.path.join(d, "sagga_patterns.py")) and d not in sys.path:
            sys.path.insert(0, d)
    import sagga_patterns
    return sagga_patterns


class PatternLib:
    """0.11: the FM-1 asks for the Pi's patterns of a genre's part (firmware/src/sagga_pipat.c): how many, one of them,
    and sends one to keep (SEQ + SAVE). The files: <folder>/<GENRE>.txt (sagga_patterns.py). fm1_sysex() returns True
    if the message was one of these."""

    def __init__(self, folder, send_fm1, writer=None, log=print, stock=None):
        P = _patterns_module()
        self.P = P
        self.send, self.log = send_fm1, log
        self.lib = P.Patterns(folder, stock=stock if stock is not None else P.STOCK, writer=writer.write if writer else None)

    def _names(self, body):
        g, f = body[0], body[1]
        if g >= len(self.P.GENRES) or f >= len(self.P.PARTS):
            return None, None
        return self.P.GENRES[g], self.P.PARTS[f]

    def fm1_sysex(self, msg, now=0.0):
        msg = list(msg)
        cmd = sx_cmd(msg)
        if cmd not in (SX_PAT_ASK, SX_PAT_GET, SX_PAT_PUT):
            return False
        body = msg[5:-1]
        if len(body) < 2:
            return True
        genre, part = self._names(body)
        if genre is None:
            return True
        if cmd == SX_PAT_ASK:
            n = len(self.lib.of(genre, part))
            self.send(SX_HEAD + [SX_PAT_COUNT, body[0], body[1]] + put7(min(n, 0x3FFF), 2) + [0xF7])
        elif cmd == SX_PAT_GET and len(body) >= 4:
            k = get7(body[2:4])
            pats = self.lib.of(genre, part)
            if k < len(pats):
                text, notes = pats[k]
                has = 1 if notes else 0
                out = [ord(c) & 0x7F for c in text] + ([ord(c) & 0x7F for c in notes] if has else [])
                self.send(SX_HEAD + [SX_PAT, body[0], body[1]] + put7(k, 2) + [len(text), has] + out + [0xF7])
                self.log("patterns: %s %s #%d -> the FM-1" % (genre, part, k + 1))
            else:
                self.send(SX_HEAD + [SX_PAT, body[0], body[1]] + put7(k, 2) + [0, 0, 0xF7])
        elif cmd == SX_PAT_PUT and len(body) >= 4:
            n, has = body[2], body[3]
            text = "".join(chr(b) for b in body[4:4 + n])
            notes = "".join(chr(b) for b in body[4 + n:4 + 2 * n]) if has else None
            code, k = 2, 0
            if len(text) == n and (not has or (notes and len(notes) == n)):
                try:
                    k = self.lib.add(genre, part, text, notes)
                    code = 0
                    self.log("patterns: %s %s kept as #%d of the Pi's" % (genre, part, k + 1))
                except ValueError as e:
                    self.log("patterns: %s %s not kept: %s" % (genre, part, e))
                except (OSError, subprocess.SubprocessError) as e:
                    code = 1
                    self.log("could not write the pattern: %s" % e)
            self.send(SX_HEAD + [SX_PAT_SAVED, body[0], body[1], code] + put7(k, 2) + [0xF7])
        return True


# ----------------------------------------------------------------------------------------------- 0.11 the progressions
SX_PROG_ASK, SX_PROG_COUNT, SX_PROG_GET, SX_PROG, SX_PROG_PUT, SX_PROG_SAVED = 0x66, 0x67, 0x68, 0x69, 0x6A, 0x6B


def _progs_module():
    """tools/hub/sagga_progs.py (installed in /opt/sagga/hub next to the hub)"""
    _patterns_module()                                             # (the same folder on the path)
    import sagga_progs
    return sagga_progs


class ProgLib:
    """0.11: the FM-1 asks for the Pi's chord progressions of a genre and a mood (firmware/src/sagga_pipat.c): how many,
    the I-th in order of likeness to the chords it sends, and sends one to keep (ARP + SAVE). The files:
    <folder>/<GENRE>.txt (sagga_progs.py). fm1_sysex() returns True if the message was one of these."""

    def __init__(self, folder, send_fm1, writer=None, log=print, stock=None):
        P = _progs_module()
        self.P = P
        self.send, self.log = send_fm1, log
        self.lib = P.Progressions(folder, stock=stock if stock is not None else P.STOCK, writer=writer.write if writer else None)

    def fm1_sysex(self, msg, now=0.0):
        msg = list(msg)
        cmd = sx_cmd(msg)
        if cmd not in (SX_PROG_ASK, SX_PROG_GET, SX_PROG_PUT):
            return False
        body = msg[5:-1]
        if len(body) < 2 or body[0] >= len(self.P.GENRES) or body[1] >= len(self.P.MOODS):
            return True
        genre, mood = self.P.GENRES[body[0]], self.P.MOODS[body[1]]
        if cmd == SX_PROG_ASK:
            n = len(self.lib.of(genre, mood))
            self.send(SX_HEAD + [SX_PROG_COUNT, body[0], body[1]] + put7(min(n, 0x3FFF), 2) + [0xF7])
        elif cmd == SX_PROG_GET and len(body) >= 5:
            k, rn = get7(body[2:4]), body[4]
            ref = [(body[5 + 2 * i], body[6 + 2 * i]) for i in range(rn) if 6 + 2 * i < len(body)]
            got = self.lib.ordered(genre, mood, ref)
            if k < len(got):
                m, rows, _ = got[k]
                out = [v & 0x7F for r in rows for v in r]
                self.send(SX_HEAD + [SX_PROG, body[0], body[1]] + put7(k, 2) + [len(rows), self.P.MOODS.index(m)] + out + [0xF7])
                self.log("progressions: %s %s #%d -> the FM-1: %s" % (genre, mood, k + 1, self.P.name(rows)))
            else:
                self.send(SX_HEAD + [SX_PROG, body[0], body[1]] + put7(k, 2) + [0, 0, 0xF7])
        elif cmd == SX_PROG_PUT and len(body) >= 3:
            n = body[2]
            rows = [tuple(body[3 + 4 * i:7 + 4 * i]) for i in range(n)]
            code, k = 2, 0
            if all(len(r) == 4 for r in rows):
                try:
                    k = self.lib.add(genre, mood, rows)
                    code = 0
                    self.log("progressions: %s %s kept as #%d: %s" % (genre, mood, k + 1, self.P.name(rows)))
                except ValueError as e:
                    self.log("progressions: %s %s not kept: %s" % (genre, mood, e))
                except (OSError, subprocess.SubprocessError) as e:
                    code = 1
                    self.log("could not write the progression: %s" % e)
            self.send(SX_HEAD + [SX_PROG_SAVED, body[0], body[1], code] + put7(k, 2) + [0xF7])
        return True


# ----------------------------------------------------------------------------------------------- snapshot patches
SX_SNAP_PLAY, SX_SNAP_KEEP, SX_SNAP_ANSWER = 0x40, 0x41, 0x42


def load_patch_config(path):
    """patches.json: {"synths": [{"name": "MicroFreak", "port": "MicroFreak", "request": "F0 .. F7", "wait": 3}, ...],
    "send_while_playing": true}. port: a regex of the synth's MIDI port; request: the SysEx that asks the synth for its
    patch (its manual says which; none: the bridge listens, send the patch from the synth by hand); wait: seconds to
    listen (default 3 with a request, 10 without). Returns (synths, send_while_playing); a missing file: ([], True)."""
    import json
    try:
        with open(path) as f:
            cfg = json.load(f)
    except FileNotFoundError:
        return [], True
    synths = []
    for e in cfg.get("synths", []):
        if not e.get("name") or not e.get("port"):
            continue
        req = e.get("request")
        if isinstance(req, str):
            req = [int(x, 16) for x in req.split()]
        if req and (req[0] != 0xF0 or req[-1] != 0xF7 or any(b > 0x7F for b in req[1:-1])):
            raise ValueError("%s: the request is not a SysEx message (F0 .. F7)" % e["name"])
        synths.append(dict(name=re.sub(r"[^A-Za-z0-9_.-]+", "_", e["name"]), port=e["port"], request=req or None,
                           wait=float(e.get("wait", 3.0 if req else 10.0))))
    return synths, bool(cfg.get("send_while_playing", True))


def split_sysex(data):
    """the F0 .. F7 messages in a .syx file's bytes"""
    out, cur = [], None
    for b in data:
        if b == 0xF0:
            cur = [b]
        elif cur is not None:
            cur.append(b)
            if b == 0xF7:
                out.append(cur)
                cur = None
    return out


class PatchKeeper:
    """0.8 SNAPSHOT PATCHES. The FM-1 says KEEP (SysEx 41: snapshot n, the project's id): the bridge asks each synth of
    patches.json for its patch (or listens while you send it from the synth) and keeps what comes in
    <dump dir>/patches/<project id>/s<n>/<synth>.syx, then answers (42: 0 kept, count; 1 nothing came). The FM-1 says
    PLAY (40, when a snapshot comes back or its sound is SENT): the bridge sends the patches it keeps for that
    snapshot to their synths and answers (42: 2, count). open_port(regex, name) -> (send, close) or None; the
    synths' SysEx comes in through synth_in(name, bytes)."""

    def __init__(self, folder, synths, send_fm1, open_port, writer=None, log=print, send_while_playing=True):
        self.folder, self.synths, self.send, self.open_port, self.log = folder, synths, send_fm1, open_port, log
        self.writer = writer                              # writer(folder) -> a BootWriter (tests: one that needs no root)
        self.send_while_playing = send_while_playing
        self.job = None                                   # a KEEP that listens: dict(n, pid, until, got, ports)

    def snap_dir(self, pid, n):
        return os.path.join(self.folder, "patches", "%08x" % pid, "s%d" % (n + 1))

    def answer(self, code, count):
        self.send(SX_HEAD + [SX_SNAP_ANSWER, code, min(count, 127), 0xF7])

    def fm1_sysex(self, msg, now):
        """a SysEx from the FM-1: True if it was the keeper's"""
        cmd = sx_cmd(msg)
        body = msg[5:-1]
        if cmd not in (SX_SNAP_PLAY, SX_SNAP_KEEP) or len(body) < 7:
            return False
        n, pid, playing = body[0], get7(body[1:6]), body[6]
        if cmd == SX_SNAP_KEEP:
            self.keep(n, pid, now)
        else:
            self.play(n, pid, playing)
        return True

    def keep(self, n, pid, now):
        if self.job:
            self.finish()
        if not self.synths:
            self.log("snapshot %d: no synths in patches.json, no patches to keep" % (n + 1))
            self.answer(1, 0)
            return
        ports, wait = {}, 0.0
        for sy in self.synths:
            p = self.open_port(sy["port"], sy["name"])
            if p is None:
                self.log("snapshot %d: %s is not connected" % (n + 1, sy["name"]))
                continue
            ports[sy["name"]] = p
            wait = max(wait, sy["wait"])
        self.job = dict(n=n, pid=pid, until=now + wait, got={k: [] for k in ports}, ports=ports)
        for sy in self.synths:                            # (the job first: an answer may come at once)
            if sy["name"] in ports and sy["request"]:
                ports[sy["name"]][0](sy["request"])
        if not ports:
            self.finish()
        else:
            self.log("snapshot %d: listening to %s for %.0f s" % (n + 1, ", ".join(ports), wait))

    def synth_in(self, name, msg):
        if self.job and name in self.job["got"] and msg and msg[0] == 0xF0:
            self.job["got"][name].append(list(msg))

    def tick(self, now):
        if self.job and now >= self.job["until"]:
            self.finish()

    def finish(self):
        job, self.job = self.job, None
        for send_close in job["ports"].values():
            try:
                send_close[1]()
            except Exception:
                pass
        kept = {k: v for k, v in job["got"].items() if v}
        if not kept:
            self.answer(1, 0)
            self.log("snapshot %d: no synth sent a patch" % (job["n"] + 1))
            return
        d = self.snap_dir(job["pid"], job["n"])
        w = self.writer(d) if self.writer else BootWriter(d)
        try:
            with w.writable():
                for old in os.listdir(d):
                    if old.endswith(".syx"):
                        os.remove(os.path.join(d, old))
                for name, msgs in kept.items():
                    path = os.path.join(d, name + ".syx")
                    with open(path + ".part", "wb") as f:
                        f.write(bytes(b for m in msgs for b in m))
                        f.flush()
                        os.fsync(f.fileno())
                    os.replace(path + ".part", path)
        except Exception as e:
            self.log("snapshot %d: the patches could not be written: %s" % (job["n"] + 1, e))
            self.answer(1, 0)
            return
        self.answer(0, len(kept))
        self.log("snapshot %d: kept the patches of %s" % (job["n"] + 1, ", ".join(sorted(kept))))

    def play(self, n, pid, playing):
        d = self.snap_dir(pid, n)
        try:
            files = sorted(f for f in os.listdir(d) if f.endswith(".syx"))
        except OSError:
            return                                        # (nothing kept for this snapshot: no answer, no noise)
        if playing and not self.send_while_playing:
            return
        sent = 0
        for f in files:
            name = f[:-4]
            sy = next((x for x in self.synths if x["name"] == name), None)
            p = self.open_port(sy["port"] if sy else re.escape(name), name)
            if p is None:
                self.log("snapshot %d: %s is not connected, its patch stays" % (n + 1, name))
                continue
            try:
                with open(os.path.join(d, f), "rb") as fh:
                    for m in split_sysex(fh.read()):
                        p[0](m)
                sent += 1
            finally:
                p[1]()
        if sent:
            self.answer(2, sent)
            self.log("snapshot %d: patches sent to %d synth(s)" % (n + 1, sent))


def links_touch(links, ids):
    """whether ALSA's connections (alsa_links(): two maps, port -> the ports at its other end) still show one of the
    clients `ids` at either end of one"""
    return any(k[0] in ids or any(c in ids for c, _ in peers) for d in links for k, peers in d.items())


class SynthPorts:
    """0.23.2: the synths' ports of the snapshot patches (the PatchKeeper's), opened once and kept. Every port opened
    or closed is an ALSA client that comes or goes, and RaspiMIDIHub takes its whole matrix down and up again at each
    one (its hotplug scan: the notes that sound are ended, every road is away for a moment). Until 0.23.1 a snapshot
    that brought its patches back while the FM-1 played did that: two looks at the port names and a port or two opened
    and closed, for every synth. Now a synth's port is opened when the bridge starts, or when a device comes, and
    stays. open(pattern, name) is the PatchKeeper's open_port: (send, close) - a close that does nothing - or None
    when the synth is not there. A port whose connections ALSA no longer shows (the synth unplugged, or made again by
    the kernel under the same number) is opened again when it is asked for. Where /proc has no ALSA (not a Pi) nothing
    is kept: a port is opened and closed each time, as before.
    look() -> (input names, output names); open_out(name) -> (send(bytes list), close); open_in(name, on_bytes) ->
    close; exclude: a regex of ports that are never a synth's (the FM-1's); put(name, bytes): a synth's SysEx in."""

    def __init__(self, look, open_out, open_in, exclude, put, clients=None, links=None):
        self.look, self.open_out, self.open_in, self.exclude, self.put = look, open_out, open_in, exclude, put
        self.clients, self.links = clients or alsa_clients, links or alsa_links
        self.kept = {}                                        # name -> (send, [close, ...], the ALSA clients of its ports)

    def _open(self, pattern, name, names=None):
        before = self.clients()
        closes = []
        try:
            ins, outs = names if names is not None else self.look()
            o = [n for n in outs if re.search(pattern, n, re.I) and not re.search(self.exclude, n, re.I)]
            i = [n for n in ins if re.search(pattern, n, re.I) and not re.search(self.exclude, n, re.I)]
            if not o:
                return None
            send, close = self.open_out(o[0])
            closes.append(close)
            if i:
                closes.append(self.open_in(i[0], lambda raw, nm=name: self.put(nm, raw) if raw and raw[0] == 0xF0 else None))
        except Exception:
            self._close(closes)
            return None
        after = self.clients()
        ids = set(after) - set(before) if before is not None and after is not None else set()
        return send, closes, ids

    @staticmethod
    def _close(closes):
        for c in closes:
            try:
                c()
            except Exception:
                pass

    def gone(self, ids):
        """a kept port's connections are no longer in ALSA's list (False where that cannot be told)"""
        if not ids:
            return False
        lk = self.links()
        return lk is not None and not links_touch(lk, ids)

    def open(self, pattern, name):
        if self.clients() is None:                            # not a Pi: no way to watch a kept port - as before
            k = self._open(pattern, name)
            return None if k is None else (k[0], lambda: self._close(k[1]))
        k = self.kept.get(name)
        if k is not None and self.gone(k[2]):
            self.drop(name)
            k = None
        if k is None:
            k = self._open(pattern, name)
            if k is None:
                return None
            self.kept[name] = k
        return k[0], (lambda: None)

    def drop(self, name=None):
        """a kept port closed (all of them without a name)"""
        for nm in ([name] if name is not None else list(self.kept)):
            k = self.kept.pop(nm, None)
            if k is not None:
                self._close(k[1])

    def open_all(self, synths):
        """patches.json's synths: the kept ports that are gone closed, the ones not open looked for (one look for all
        of them; none when every synth's port is open) -> the names of those open. What main() does at its start and
        when a device came or went"""
        if self.clients() is None:
            return []
        for nm in list(self.kept):
            if self.gone(self.kept[nm][2]):
                self.drop(nm)
        missing = [sy for sy in synths if sy["name"] not in self.kept]
        if missing:
            try:
                names = self.look()
            except Exception:
                names = None
            for sy in (missing if names is not None else []):
                k = self._open(sy["port"], sy["name"], names)
                if k is not None:
                    self.kept[sy["name"]] = k
        return [sy["name"] for sy in synths if sy["name"] in self.kept]


# ----------------------------------------------------------------------------------------------- ports
def port_number(name):
    """the ALSA port number at the end of a port name ('... 28:1'), or 0"""
    m = re.search(r"\b\d+:(\d+)\s*$", name)
    return int(m.group(1)) if m else 0


def fm1_ports(names, pattern):
    """the FM-1's ports among `names` (never its update loader's: FM1_UPDATE), as split_ports gives them"""
    return split_ports(names, pattern, FM1_UPDATE)


def split_ports(names, pattern, exclude):
    """the ports whose name matches pattern, grouped by ALSA client number (or by name), in client order"""
    rx, ex = re.compile(pattern, re.I), re.compile(exclude, re.I) if exclude else None
    groups = {}
    for n in names:
        if not rx.search(n) or (ex and ex.search(n)):
            continue
        m = re.search(r"\b(\d+):(\d+)\s*$", n)
        key = (int(m.group(1)), 0) if m else (0, n)
        groups.setdefault(key, []).append(n)
    return [groups[k] for k in sorted(groups)]


def pick_port(group):
    """One port of a Launchpad. A Mini MK3 has two USB MIDI interfaces: the first is the DAW one, the second
    (the higher ALSA port number) takes programmer mode and the LED messages: midigrid uses that one only."""
    return sorted(group, key=port_number)[-1]


def fm1_port(group, which="auto"):
    """0.8: the FM-1's port for the bridge. With USB PORTS 2 the FM-1 has two ports (one ALSA client, ports 0 and 1):
    port 2 is the grid's (and the remote's, and the SysEx's), port 1 the synths'. auto: port 2 when there are two."""
    ports = sorted(group, key=port_number)
    if which == "1" or len(ports) < 2:
        return ports[0]
    return ports[1]


def client_number(name):
    """the ALSA client number in a port name ('... 28:1' -> 28), or None"""
    m = re.search(r"\b(\d+):\d+\s*$", name)
    return int(m.group(1)) if m else None


def alsa_clients(path="/proc/asound/seq/clients"):
    """{client number: name} of the ALSA sequencer clients, or None where there is no such file. It is read from /proc
    on purpose: asking mido for the port names would create an ALSA client each time, and RaspiMIDIHub rescans its
    devices whenever a client appears or leaves."""
    try:
        with open(path) as f:
            return {int(m.group(1)): m.group(2) for m in re.finditer(r'^Client\s+(\d+)\s*:\s*"(.*?)"', f.read(), re.M)}
    except OSError:
        return None


RTMIDI_CLIENTS = ("RtMidiIn Client", "RtMidiOut Client", "RtMidi Input Client", "RtMidi Output Client")


def device_clients(read=None):
    """0.23.2: ALSA's clients without the ones programs make through RtMidi under its own names (this bridge's ports,
    its looks at the port names, the installer's): what is left changes when a device comes or goes, and only then.
    None where /proc has no ALSA."""
    c = (read or alsa_clients)()
    return None if c is None else {k: v for k, v in c.items() if v not in RTMIDI_CLIENTS}


def alsa_links(path="/proc/asound/seq/clients"):
    """0.23.2: ALSA's connections as /proc shows them under each port - ({(client, port): set of (client, port) it
    sends to}, {(client, port): set of (client, port) it hears}), or None where there is no such file. The kernel
    writes "    Connecting To: 129:0[r:0], 128:1" and "    Connected From: 130:0" under a "  Port   1 : ..." line."""
    try:
        with open(path) as f:
            text = f.read()
    except OSError:
        return None
    to, frm, client, port = {}, {}, None, None
    for line in text.splitlines():
        m = re.match(r'^Client\s+(\d+)\s*:', line)
        if m:
            client, port = int(m.group(1)), None
            continue
        m = re.match(r'^\s+Port\s+(\d+)\s*:', line)
        if m and client is not None:
            port = int(m.group(1))
            continue
        m = re.match(r'^\s+(Connecting To|Connected From):(.*)$', line)
        if m and client is not None and port is not None:
            peers = {(int(c), int(q)) for c, q in re.findall(r'(\d+):(\d+)', re.sub(r'\[[^\]]*\]', '', m.group(2)))}
            (to if m.group(1) == "Connecting To" else frm).setdefault((client, port), set()).update(peers)
    return to, frm


WAIT_EVERY_S, WAIT_SETTLE_S = 1.0, 0.5
LOOK_AGAIN, LOOK_SLOW = 4, 10     # 0.33: a look that did not find a device /proc shows: this many more, a second apart, then
                                  # one every LOOK_SLOW seconds (wait_ports, GridWait)
NOPROC_S = 3.0                    # where there is no /proc to read (not a Pi): a look this often, as 0.15 did


def clients_like(clients, pattern, exclude=None):
    """how many of ALSA's devices ({number: name}) are named like pattern (and not like exclude)"""
    rx, ex = re.compile(pattern, re.I), re.compile(exclude, re.I) if exclude else None
    return sum(1 for v in (clients or {}).values() if rx.search(v) and not (ex and ex.search(v)))


class GridWait:
    """0.33: the bridge runs without the Launchpads (headless): when to look whether the two are there. A look makes
    two ALSA clients that come and go (RaspiMIDIHub rescans at each), so, as 0.23.2 had it: a look when ALSA's list of
    devices changed. And now: while /proc itself shows `need` devices named like the Launchpads and the bridge is
    still without them, the look is done again - LOOK_AGAIN times a second apart, then every LOOK_SLOW seconds. Until
    0.32 it was one look a change: a Launchpad whose ports mido could not name yet at that look was never looked for
    again - on the Pi, GRID ATTACHED on the FM-1 and not a pad lit until the FM-1 was switched off and on."""

    def __init__(self, seen, pattern, need=2, step=1.0, slow=float(LOOK_SLOW)):
        self.seen, self.pattern, self.need = seen, pattern, need
        self.step, self.slow = step, slow
        self.tries = 0
        self.at = 0.0

    def due(self, now, clients):
        """clients: device_clients() now (None: no /proc). True: look at the ports now"""
        if clients is None:
            if now < self.at:
                return False
            self.at = now + NOPROC_S
            return True
        if clients != self.seen:
            self.seen, self.tries, self.at = clients, 0, now + self.step
            return True
        if clients_like(clients, self.pattern) >= self.need and now >= self.at:
            self.tries += 1
            self.at = now + (self.step if self.tries <= LOOK_AGAIN else self.slow)
            return True
        return False


# 0.33: WHICH LAUNCHPAD IS THE LEFT ONE. Until 0.32: the one ALSA numbered first - the one the Pi saw first. Plug them in
# the other order, or let the Pi find them in another order at a power-on, and left and right were exchanged (and with
# --frame the grid looked turned: the Launchpad that is turned on the table was read as the one that is not). Two first
# Launchpad Minis have no serial number: what tells them apart is the USB socket each is plugged in. So the bridge
# remembers the sockets (grid_sides.json, with the projects): the Launchpad in the socket it knows as the left one is the
# left one, whatever the order they came in. A Launchpad moved to another socket: the one still in its socket keeps its
# side. The first time (no file): as until 0.32, and that is remembered.
SIDES_FILE = "grid_sides.json"


def usb_socket(client, sysfs="/sys/class/sound"):
    """the USB socket ('1-1.3': bus and ports, the same until the cable moves) of the device behind an ALSA sequencer
    client of the kernel's, or None. A card's client number is 16 + 4 * its card number (+ the MIDI device's): the
    kernel's own rule, what `aconnect -l` shows as card=N."""
    if client is None or client < 16:
        return None
    link = os.path.join(sysfs, "card%d" % ((client - 16) // 4), "device")
    try:
        real = os.path.realpath(link)
        if not os.path.exists(real) or real == link:
            return None
    except OSError:
        return None
    name = os.path.basename(real).split(":")[0]           # ".../1-1.3/1-1.3:1.0" -> "1-1.3"
    return name if re.match(r"^\d+-\d+(\.\d+)*$", name) else None


def load_sides(path):
    """{"left": socket, "right": socket} as kept, or None"""
    try:
        with open(path) as f:
            d = json.load(f)
        if isinstance(d, dict) and isinstance(d.get("left"), str) and isinstance(d.get("right"), str) and d["left"] != d["right"]:
            return {"left": d["left"], "right": d["right"]}
    except (OSError, ValueError):
        pass
    return None


def plan_sides(sockets, saved):
    """sockets: of the two Launchpads in ALSA's order (None: not known). saved: load_sides(). -> (exchange them?, what
    to keep now or None when nothing changed / nothing is known)"""
    a, b = sockets
    if not a or not b or a == b:
        return False, None
    if not saved:
        return False, {"left": a, "right": b}
    if saved["left"] == a and saved["right"] == b:
        return False, None
    if saved["left"] == b and saved["right"] == a:
        return True, None
    if saved["left"] == a or saved["right"] == b:           # one is where it was: the other moved
        return False, {"left": a, "right": b}
    if saved["left"] == b or saved["right"] == a:
        return True, {"left": b, "right": a}
    return False, {"left": a, "right": b}                   # both elsewhere: as they come, and that is kept


STATE_FILE = "/run/sagga-grid.json"


def write_state(state, path=None):
    """what the bridge is doing, for the hub's page (a file in /run: memory, nothing is worn); never an error"""
    try:
        path = path or os.environ.get("SAGGA_GRID_STATE") or STATE_FILE
        tmp = path + ".part"
        with open(tmp, "w") as f:
            json.dump(state, f)
        os.replace(tmp, path)
    except (OSError, TypeError, ValueError):
        pass


def wait_ports(have, look, seen, read=None, sleep=None, every=None, settle=None, there=None):
    """0.23.2: (ins, outs) once have(ins, outs) says the ports that are needed are there. Looking at the ports (look():
    mido) makes two ALSA clients that come and go, and RaspiMIDIHub takes its whole matrix down and up again at every
    client that comes or goes (its hotplug scan: the notes that sound are cut, the roads are away for a moment). So the
    ports are looked at again only when ALSA's own list of devices (read(): /proc, no client made) is not `seen` any
    more - a device came, or went. Returns (ins, outs, the list as it was just before that look). Until 0.23.1 the
    bridge ended when the FM-1 was not there and the service started it again every two seconds, each time with a
    look: the matrix rebuilt every few seconds for as long as the FM-1 was off.
    0.33 `there(list)`: True when /proc itself shows the device that is waited for. Then one look that did not find it
    is not the last: another a second later, LOOK_AGAIN of them, then one every LOOK_SLOW seconds. Until 0.32 it was
    one look a change, for good: a device whose ports mido could not name yet at that very look was never looked for
    again, and the bridge waited for ever for something that was there."""
    read, sleep = read or device_clients, sleep or time.sleep
    every, settle = WAIT_EVERY_S if every is None else every, WAIT_SETTLE_S if settle is None else settle
    tries, idle = 0, 0
    while True:
        sleep(every)
        cur = read()
        if cur is not None and cur == seen:
            if there is None or not there(cur):
                continue
            idle += 1
            if tries >= LOOK_AGAIN and idle < LOOK_SLOW:
                continue
            tries, idle = tries + 1, 0
        else:
            tries, idle = 0, 0
        sleep(settle)                               # (a device that is coming makes its ports one after the other)
        seen = read()                               # before the look: what comes during it is seen at the next turn
        ins, outs = look()
        if have(ins, outs):
            return ins, outs, seen


SX_STATO, SX_FRASE, SX_RISPOSTA, SX_TOCCATA, SX_REGIA_LED, SX_REGIA_KEY = 0x50, 0x51, 0x52, 0x53, 0x54, 0x55
RISPOSTA_TEXT = {0: "written", 1: "busy: a phrase is waiting", 2: "the track is locked", 3: "the frame is broken"}
FRASE_NOUNDO = 0x10                               # 0.43: FRASE's BARS | this - the phrase is not put on UNDO (STATO's version 2)
FRASE_LEN_MAX = {1: 100, 2: 164}                  # 0.43: LEN 101 = 1.5 steps, 102..164 = 2..64 steps (the FM-1's version 2)
STATO_FIELDS = ("bar", "scene", "snap", "root", "scale", "deg", "col", "harm", "phrase_bar", "phrase_bars", "energy",
                "set_genre", "queue", "playing")


def frase_frame(track, bars, steps, flags=0, version=1):
    """SysEx 51: a phrase onto track (0-11: 0.28 has twelve), bars 1-4 of 16 steps; steps = [(step, note, vel, len%),
    ...] with len 1..100 the gate, 0 = two steps long. None if it cannot be said in a frame.
    0.43, an FM-1 of the regista's version 2 (STATO says it): entries of one step are a chord (up to six notes; an
    older FM-1 keeps the last one), len 101 = 1.5 steps and 102..164 = 2..64 steps, flags FRASE_NOUNDO"""
    if not 0 <= track < 12 or not 1 <= bars <= 4 or len(steps) > 64 or flags & ~FRASE_NOUNDO or (flags and version < 2):
        return None
    top = FRASE_LEN_MAX.get(version, 164 if version > 2 else 100)
    body = [track, bars | flags, len(steps)]
    for st, note, vel, ln in steps:
        if not (0 <= st < 16 * bars and 0 <= note <= 127 and 0 <= vel <= 127 and 0 <= ln <= top):
            return None
        body += [st, note, vel, ln]
    return SX_HEAD + [SX_FRASE] + body + [0xF7]


def regia_led_frame(leds):
    """SysEx 54: the LEDs of the AUTO view (0 off, 1 on, 2 passing): 16, row 1; 0.43: 32, rows 1 and 2 (an FM-1
    before 0.43 takes the first 16)"""
    leds = [min(max(int(v), 0), 2) for v in list(leds)[:32]]
    return SX_HEAD + [SX_REGIA_LED] + leds + [0xF7]


# ---- 0.44, the regista's protocol 3: THE HUMUS OF THE SET (firmware/src/sagga_viaggio.c has the same description)
#   56 TRACCE   FM-1 -> Pi  GEN (B0 B1 LEN-1 START DIV PEN)*12: what every track plays, when it changed
#   57 LEGGI    Pi -> FM-1  T P: send me pattern P of track T (127: the one playing)
#   58 PATTERN  FM-1 -> Pi  T P IDX CNT SZ S L DIV DATA... SUM: a piece of it (the bytes SysEx 33 carries); CNT 0: no
#   33 with P 126, 127       the garden's pattern: the FM-1 chooses where (never over the player's), no UNDO, the
#                            track's proposal; its answers (34) say the pattern | 64; code 6: no room, 4: the editor's
#                            pattern is on its way. 126: only an empty pattern or one of the garden's that never played
#                            (the trail's phrases keep what they had); 127: else the oldest of the garden's own
#   59 MOSSA    Pi -> FM-1  KIND A B: a move into the journey's queue;  5A ESITO  FM-1 -> Pi  KIND A CODE (0 done, 1
#                            refused, 2 an IN or a SWAP to an empty pattern, 3 broken)
# ---- 0.45, protocol 4: THE LIFE OF A VOICE
#   50 STATO                 ends with the LADDER of the set's genre: the energy 0-100 at which KICK SNARE HAT PERC BASS
#                            CHORD ARP come in (parse_stato: "ladder", None from an older FM-1)
# ---- 0.46, protocol 5: THE JOURNEY'S MEMORY
#   33 with P 64..125        the garden's pattern, as P 127 - and the last (P - 64) * 2 phrases of the trail stay whole: on
#                            a full track it takes the place of the garden's own heard longest ago (never one of those
#                            phrases', never one a scene plays), and the trail forgets the phrases up to the last that
#                            heard it. An FM-1 before 0.46 answers 3 (broken) to these: only for protocol 5
#   50 STATO                 one byte more: the phrases the FM-1's trail holds (parse_stato: "trail", None before 0.46)
#   56 TRACCE                B1 | 64: the track RESTS (parse_tracce: "rest")
#   59 MOSSA                 69 RIPOSO (A the track): an OUT - and once out the regista's DROP, SWELL and a SEZIONE leave
#                            it asleep; an IN or a SWAP, the hands' DROP, a mute taken off wake it - and so does the
#                            FM-1 itself, at the first phrase boundary nobody tells the track to rest on (5B's
#                            VIG_REST): a rest lasts as long as it is kept. An OUT for a track that rests: out for
#                            good. 70 PROPONI (A the track): the journey's own proposal for its role, into an empty
#                            pattern - ESITO's code is 64 + that pattern (1: none made); MOSSA IN with B 127 brings it in
#   5B VIGORE   Pi -> FM-1   V*12: every track's own share of the energy for the phrase to come (vigore_frame); a track
#                            with no order (VIG_KEEP) goes back to its full voice by the end of that phrase; VIG_REST:
#                            the track rests on through the boundary to come (a later frame may still order its vigour)
SX_TRACCE, SX_LEGGI, SX_PATTERN, SX_MOSSA, SX_ESITO, SX_VIGORE = 0x56, 0x57, 0x58, 0x59, 0x5A, 0x5B
MV_IN, MV_OUT, MV_SWAP, MV_FILL, MV_BREAK, MV_RISER, MV_DROP, MV_THIN, MV_SWELL, MV_ENERGY = 1, 2, 3, 4, 5, 6, 7, 13, 14, 17
MV_SEZIONE, MV_STOP, MV_TIENI, MV_ADESSO, MV_ENERGIA = 0x40, 0x41, 0x42, 0x43, 0x44     # the regista's own kinds
MV_RIPOSO, MV_PROPONI = 0x45, 0x46                # 0.45
MV_DIMMI = 0x47                                   # 0.46.1 (protocol 6): say it again - STATO and TRACCE, now (Regista.dimmi)
REGISTA_V_DIMMI = 6                               # ... the FM-1 of 0.46.1 answers it; ENERGIA 127 gives the player's energy back
DIMMI_EVERY_S = 1.0                               # ... asked again this often while no TRACCE has come
DIMMI_BLIND = 3                                   # ... this many times before any STATO has said which FM-1 it is
DIMMI_TRIES = 10                                  # ... and this many in all
REGISTA_V_VITA = 4                                # the protocol RIPOSO, PROPONI and VIGORE came with (the FM-1 of 0.45)
VIG_MIN, VIG_MAX, VIG_KEEP, VIG_REST = -40, 20, 127, 126     # (VIG_KEEP: no order; VIG_REST: it rests on)
VIG_START_MAX = 10                                # (where a track may be told to start: the byte's top code is VIG_REST's and VIG_KEEP's)
GROUPS = ("DRUMS", "BASS", "MELODIC")             # SEZIONE's A: 1, 2, 4
FAMILIES = ("KICK", "SNARE", "HAT", "PERC", "BASS", "CHORD", "ARP")
TS_EMPTY, TS_PROPOSED, TS_IN, TS_OUT = 0, 1, 2, 3
ESITO_TEXT = {0: "done", 1: "refused", 2: "that pattern is empty", 3: "the frame is broken"}


def esito_text(kind, code, a=None):
    """what an ESITO says (0.45: PROPONI's code is 64 + the pattern the proposal went to)"""
    if kind == MV_PROPONI and 64 <= code < 72:
        return "a proposal in P%d" % ((code & 7) + 1)
    if code == 3 and kind == MV_DIMMI:                    # 0.46.1: what an FM-1 before it makes of the two new things
        return "the FM-1 is before 0.46.1: it says its tracks again only when they change"
    if code == 3 and kind == MV_ENERGIA and a == 127:
        return "the FM-1 is before 0.46.1: it kept no energy to give back"
    return ESITO_TEXT.get(code, "code %d" % code)


def vig_byte(target, start=None):
    """a byte of VIGORE: the vigour the track reaches at the end of the next phrase (-40 .. +20, to the nearest five)
    and where it starts at that boundary (None: from where it is; else -40 .. +10, to the nearest ten)"""
    tg = int(round(min(VIG_MAX, max(VIG_MIN, target)) / 5.0))
    st = 0 if start is None else int(round(min(VIG_START_MAX, max(VIG_MIN, start)) / 10.0)) + 5
    return (st << 4) | (tg & 15)


def vigore_frame(vig):
    """SysEx 5B: twelve bytes, one a track (vig_byte; VIG_REST: it rests on; VIG_KEEP or None: no order)"""
    v = [VIG_KEEP if x is None else int(x) & 0x7F for x in list(vig)[:12]]
    return SX_HEAD + [SX_VIGORE] + v + [VIG_KEEP] * (12 - len(v)) + [0xF7]
LP_P_GARDEN, LP_P_GARDEN_NEW, LP_P_MINE, LPA_ROOM = 127, 126, 64, 6
LP_P_KEEP0 = 64                                             # 0.46: 64..125 - as 127, keeping the last (P - 64) * 2 phrases of the trail
REGISTA_V_HUMUS = 3                               # the protocol TRACCE, LEGGI and MOSSA came with (the FM-1 of 0.44)


def parse_tracce(msg):
    """SysEx 56 -> dict(gen, tracks: 12 x dict(pattern, state, silent, nopat, group, family, notes, rest, length,
    start, div, pen)), None if it is not one"""
    if sx_cmd(msg) != SX_TRACCE:
        return None
    body = list(msg)[5:-1]
    if len(body) < 73:
        return None
    tracks = []
    for k in range(12):
        b = body[1 + 6 * k:7 + 6 * k]
        tracks.append(dict(pattern=b[0] & 7, state=(b[0] >> 3) & 3, silent=bool(b[0] & 32), nopat=bool(b[0] & 64), group=b[1] & 3,
                           family=(b[1] >> 2) & 7, notes=bool(b[1] & 32), rest=bool(b[1] & 64), length=b[2] + 1, start=b[3], div=b[4],
                           pen=b[5]))                         # (rest: 0.45 - a RIPOSO took it out)
    return dict(gen=body[0], tracks=tracks)


def leggi_frame(t, p=127):
    return SX_HEAD + [SX_LEGGI, t & 0x7F, p & 0x7F, 0xF7]


def mossa_frame(kind, a=0, b=0):
    return SX_HEAD + [SX_MOSSA, kind & 0x7F, a & 0x7F, b & 0x7F, 0xF7]


class PatternReader:
    """0.44: a pattern of the FM-1's read while it plays (LEGGI / PATTERN), one at a time. ask(t, p, done): done(dict(t,
    p, data, start, length, div, sz)) when all its pieces came in order, each sum right - or done(None): it cannot be
    read, or nothing came (asked again `tries` times first)."""

    def __init__(self, send, timeout=1.0, tries=2):
        self.send, self.timeout, self.tries = send, timeout, tries
        self.queue, self.cur = [], None                    # cur: [t, p, done, pieces, next idx, deadline, tries left, meta]

    def ask(self, t, p, done, now):
        self.queue.append((t, p, done))
        if self.cur is None:
            self._next(now)

    def busy(self):
        return self.cur is not None or bool(self.queue)

    def _next(self, now):
        self.cur = None
        if self.queue:
            t, p, done = self.queue.pop(0)
            self.cur = dict(t=t, p=p, done=done, data=b"", idx=0, left=self.tries, meta=None, deadline=now + self.timeout)
            self.send(leggi_frame(t, p))

    def _again(self, now):
        c = self.cur
        if c["left"] <= 0:
            done = c["done"]
            self._next(now)
            done(None)
            return
        c["left"] -= 1
        c["data"], c["idx"], c["meta"], c["deadline"] = b"", 0, None, now + self.timeout
        self.send(leggi_frame(c["t"], c["p"]))

    def feed(self, msg, now):
        msg, c = list(msg), self.cur
        if c is None or len(msg) < 15 or msg[5] != c["t"]:
            return
        t, p, idx, cnt, sz, st, ln, dv = msg[5:13]
        body, sm = msg[13:-2], msg[-2]
        if cnt == 0:                                       # it cannot be read
            done = c["done"]
            self._next(now)
            done(None)
            return
        if idx != c["idx"] or (sum(body) & 0x7F) != sm or (c["meta"] is not None and c["meta"][0] != p):
            if idx == 0 and (sum(body) & 0x7F) == sm:      # (it began again: ours, asked twice)
                c["data"], c["idx"], c["meta"] = b"", 0, None
            else:
                return                                     # (a piece lost or damaged: the time runs out, it is asked again)
        total = 64 * sz + 8
        c["meta"] = (p, st, ln, dv, sz)
        c["data"] += unpack7(body)
        c["idx"] += 1
        c["deadline"] = now + self.timeout
        if idx + 1 >= cnt:
            done, res = c["done"], None
            if len(c["data"]) >= total:
                res = dict(t=t, p=p, data=bytes(c["data"][:total]), start=st, length=ln, div=dv, sz=sz)
            self._next(now)
            done(res)

    def tick(self, now):
        if self.cur is not None and now >= self.cur["deadline"]:
            self._again(now)


def garden_p(recycle=False, keep=None):
    """SysEx 33's P for a pattern of the garden's: 126 - never over what played; 127 - on a full track the place of one of
    the garden's own (an FM-1 before 0.46: the oldest, and its trail is not told); keep (0.46, protocol 5): 64..125 - as
    127, and the last `keep` phrases of the trail stay whole (in twos, 122 at most)"""
    if not recycle:
        return LP_P_GARDEN_NEW
    if keep is None:
        return LP_P_GARDEN
    return LP_P_KEEP0 + min(61, max(0, int(keep)) // 2)


class GardenSender:
    """0.44: a pattern of the garden's into the FM-1 (SysEx 33 with P 126 or 127), one at a time, piece by piece, each
    answered (34). sow(t, data, start, length, sz, done): done(code, p) - 0 and the pattern the FM-1 chose, or what
    stopped it (6 no room, 2 a TAPE track, 4 busy, 5 not the same version, 3 damaged three times; None: no answer).
    recycle: with no empty pattern on the track the FM-1 may take one the garden made (P 127); without (P 126) it
    never writes over a pattern that played - the trail's phrases keep what they had. keep (0.46): with recycle, how
    many phrases of the trail stay whole (garden_p: P 64..125) - only for an FM-1 that speaks protocol 5."""

    def __init__(self, send, timeout=1.5, tries=3):
        self.send, self.timeout, self.tries = send, timeout, tries
        self.queue, self.cur = [], None

    def sow(self, t, data, start, length, sz, done, now, recycle=False, keep=None):
        self.queue.append((t, lp_frames(t, garden_p(recycle, keep), data, start, length, sz), done))
        if self.cur is None:
            self._next(now)

    def busy(self):
        return self.cur is not None or bool(self.queue)

    def _next(self, now):
        self.cur = None
        if self.queue:
            t, frames, done = self.queue.pop(0)
            self.cur = dict(t=t, frames=frames, done=done, i=0, again=0, deadline=now + self.timeout)
            self.send(frames[0])

    def _end(self, now, code, p=None):
        done = self.cur["done"]
        self._next(now)
        done(code, p)

    def _again(self, now, code, restart=False):
        c = self.cur
        if c["again"] >= self.tries:
            return self._end(now, code)
        c["again"] += 1
        if restart:
            c["i"] = 0
        c["deadline"] = now + self.timeout
        self.send(c["frames"][c["i"]])

    def feed(self, msg, now):
        msg, c = list(msg), self.cur
        if c is None or len(msg) < 10:
            return
        code, t, p, idx = msg[5:9]
        if t != c["t"] or idx != c["i"]:
            return                                         # (an answer to an earlier try)
        if code == 0:
            if c["i"] + 1 < len(c["frames"]):
                c["i"] += 1
                c["again"] = 0
                c["deadline"] = now + self.timeout
                return self.send(c["frames"][c["i"]])
            return self._end(now, 0, p & 7)
        if code == 3:
            return self._again(now, 3, restart=True)
        self._end(now, code)

    def tick(self, now):
        if self.cur is not None and now >= self.cur["deadline"]:
            self._again(now, None)


def parse_stato(msg):
    """SysEx 50 -> dict, None if it is not one"""
    if sx_cmd(msg) != SX_STATO:
        return None
    body = list(msg)[5:-1]
    if len(body) < 15:
        return None
    vals = [get7(body[0:2])] + body[2:15]
    d = dict(zip(STATO_FIELDS, vals))
    d["deg"] -= 64
    if d["snap"] == 127:
        d["snap"] = None
    d["version"] = body[15] if len(body) >= 16 else 1    # 0.43: the regista's protocol the FM-1 speaks (0.9-0.42: 1, no byte)
    d["ladder"] = list(body[16:23]) if len(body) >= 23 else None   # 0.45: the energy at which each role comes in (FAMILIES)
    d["trail"] = body[23] if len(body) >= 24 else None    # 0.46: the phrases the FM-1's trail holds (BACK, SAVE THE SET)
    d["drop"] = body[24] if len(body) >= 25 else 0        # 0.47.1: a DROP: 1 one waits in the queue, 2 one has run in this phrase
    return d


# ---- 0.46.4: ONE FRAME AT A TIME ------------------------------------------------------------------------------------
# The FM-1 holds ONE SysEx frame for its main loop (firmware/src/usb.c: sx_frame, sx_ready; frame_poll.h takes it once a
# pass). A frame that comes whole while the one before it still waits there is not taken - no error, no answer: the
# FM-1 only counts it (usb.sx_missed, the test's DIAG). Until 0.46.3 the regista and its players sent their frames one
# after the other: the pilot a FILL, a SEZIONE and an ENERGIA at the last bar of a phrase; the garden a LEGGI or a piece
# of a pattern with the REGIA LED that turns the pad red, two moves with a VIGORE. The simulator took every frame (the
# tests gave it one at a time), so nothing showed until 0.46.3 ran on the user's FM-1 - the first run of anything after
# 0.41.1 on the real one: the pilot's ENERGIA lost after the other two (BREAK's 40 in five phrases of six, OUTRO's 0 in
# three of four), once the SEZIONE and the ADESSO of its start, the garden's red pad every time, a VIGORE twice in
# twenty-six sessions (a voice that did not wither for a phrase). What a lost frame does is what the phrase then does:
# with exactly those frames left out the simulator did what the FM-1 had done, probe for probe.
# Now every frame of the regista's goes through this: one out at a time, the next when the FM-1 has TAKEN the one
# before -
#   * a frame the FM-1 answers, when the answer comes: a MOSSA its ESITO (the same KIND and A), a LEGGI the first
#     PATTERN of that track, a piece of a pattern (33) its 34 (the track, the piece), a FRASE its RISPOSTA. No answer
#     in ONE_WAIT_S: the frame was not taken (the answer of one that was comes in a few ms). A MOSSA is then sent again
#     (ONE_TRIES times in all, and only to an FM-1 that has said it knows them: an older one answers nothing); the
#     others' owners ask again by themselves (PatternReader, GardenSender), so the next frame goes;
#   * a frame it does not answer (REGIA LED, VIGORE), ONE_GAP_S after it left: the main loop has turned by then (the
#     longest pass the FM-1 measured in 195 sessions of the test: 13 ms - and that with the test's own probes).
# The time is the regista's own (tick, fm1_sysex): a frame's wait counts from the first of those after it left, never
# from before. The REGIA LEDs say the whole rows each time: of the ones that still wait only the last is sent.
# What it costs: a few ms a frame (the answer's way back) - three moves of the pilot's are out in 15 ms instead of 1,
# a bar before they run (the pilot sends them as a phrase's last bar begins).
# Whose frames: the regista's - the pilot's, the garden's, the lights, the pattern reader's and the sower's. The
# library's, the editor's and the Pi's patterns' go to the FM-1 as they did (each has its own answers and asks again):
# a move of the regista's that one of them covers is the one sent again.
ONE_GAP_S = 0.025                                 # after a frame the FM-1 does not answer
ONE_WAIT_S = 0.3                                  # an answer's time: after it the frame was not taken
ONE_TRIES = 3                                     # a MOSSA is sent this many times at the most
ONE_QUEUE = 128                                   # frames that may wait (more: the oldest lights go, then the oldest frame)


def frame_answer(frame):
    """what the FM-1 says when it has taken this frame of the regista's: (the answer's command, the bytes after the
    command it must begin with as {index: value}) - or None: it says nothing (REGIA LED, VIGORE)"""
    f = list(frame)
    cmd = sx_cmd(f)
    if cmd == SX_MOSSA and len(f) >= 9:
        return (SX_ESITO, {0: f[5], 1: f[6]})             # KIND A
    if cmd == SX_LEGGI and len(f) >= 8:
        return (SX_PATTERN, {0: f[5]})                    # T
    if cmd == SX_LP_PUT and len(f) >= 9:
        return (SX_LP_ANS, {1: f[5], 3: f[7]})            # (CODE) T (P) IDX
    if cmd == SX_FRASE and len(f) >= 7:
        return (SX_RISPOSTA, {0: f[5]})                   # T
    return None


class OneAtATime:
    """0.46.4: the regista's frames to the FM-1, one at a time (above). send(frame) - out now if nothing is out, else
    in its turn; heard(msg, now) - a SysEx of the FM-1's; tick(now). may_again(): a MOSSA nobody answered may be sent
    again (the regista: the FM-1 has said it knows them). sent, again, lost: frames out, moves sent again, moves given
    up; waited: the longest an answer took (s)"""

    def __init__(self, send, log=None, may_again=None, gap=ONE_GAP_S, wait=ONE_WAIT_S, tries=ONE_TRIES):
        self.raw, self.log = send, log or (lambda text: None)
        self.may_again = may_again or (lambda: True)
        self.gap, self.wait, self.tries = gap, wait, tries
        self.queue, self.cur = [], None                   # cur: [frame, answer, since (None: the next time said), times sent]
        self.sent = self.again = self.lost = self.dropped = 0
        self.waited = 0.0

    def busy(self):
        return self.cur is not None or bool(self.queue)

    def send(self, frame):
        frame = list(frame)
        if sx_cmd(frame) == SX_REGIA_LED:                 # the lights that still wait are old: these are the rows now
            for i, f in enumerate(self.queue):
                if sx_cmd(f) == SX_REGIA_LED:
                    self.queue[i] = frame
                    return
        if len(self.queue) >= ONE_QUEUE:                  # (an FM-1 that takes nothing, for a long time: never seen)
            old = next((i for i, f in enumerate(self.queue) if sx_cmd(f) == SX_REGIA_LED), 0)
            self.queue.pop(old)
            self.dropped += 1
            if self.dropped == 1:
                self.log("regista: more than %d frames wait for the FM-1 - the oldest are let go" % ONE_QUEUE)
        self.queue.append(frame)
        self._go()

    def first(self, frame):
        """a frame of someone else's in the regista's turn, before the ones that wait (the banco's own frames to the
        FM-1 while the regista plays: they are due at their time, and must not come while one of the regista's is in
        the FM-1's hand - nor the regista's next while theirs is). The gate knows no answer of theirs: the next frame
        goes `gap` after it"""
        self.queue.insert(0, list(frame))
        self._go()

    def _go(self):
        if self.cur is None and self.queue:
            frame = self.queue.pop(0)
            self.cur = [frame, frame_answer(frame), None, 1]
            self.sent += 1
            self.raw(frame)

    def heard(self, msg, now):
        """a SysEx from the FM-1: the answer to the frame that is out lets the next one go"""
        c = self.cur
        if c is None:
            return
        if c[2] is None:
            c[2] = now                                    # (the first time said after it left)
        if c[1] is None:
            return
        m = list(msg)
        cmd, want = c[1]
        if sx_cmd(m) == cmd and all(len(m) > 5 + i and m[5 + i] == v for i, v in want.items()):
            if now - c[2] > self.waited:
                self.waited = now - c[2]
            self.cur = None
            self._go()                                    # (its own time: from the next one said - `now` is from before it left)

    def tick(self, now):
        c = self.cur
        if c is None:
            return self._go()
        if c[2] is None:
            c[2] = now
            return
        if c[1] is None:
            if now - c[2] >= self.gap:
                self.cur = None
                self._go()
            return
        if now - c[2] < self.wait:
            return
        if sx_cmd(c[0]) == SX_MOSSA:
            if c[3] < self.tries and self.may_again():
                c[3] += 1
                c[2] = None
                self.again += 1
                self.raw(c[0])                            # (not taken: a frame of someone else's was in its way)
                return
            if self.may_again():
                self.lost += 1
                self.log("regista: the FM-1 did not answer move %d (%d), sent %d times: let go" % (c[0][5], c[0][6], c[3]))
        self.cur = None                                   # (a LEGGI, a piece, a FRASE: whose it is asks again; a MOSSA to an
        self._go()                                        #  FM-1 before 0.44: it answers none)


class Regista:
    """0.9 the REGISTA: the Pi talks to the FM-1 as a second musician (docs/SAGGA-SEQ.md). The FM-1 sends STATO (50)
    at every bar line and at a change of scene, snapshot or chord, RISPOSTA (52) to a FRASE, TOCCATA (53) when a hand
    changes a track, REGIA TASTO (55) when a rule is tapped on the grid; the bridge sends FRASE (51, a phrase onto a
    track at the next bar) and REGIA LED (54, the rules' LEDs). The FM-1 only talks once it has heard a FRASE or a
    REGIA LED. on_* hooks are for a regista running on the Pi (a script that imports the bridge).
    0.43: PLAYERS. More than one regista at once - the pilot on the AUTO view's row 1, the garden on row 2: each
    joins with its row and gets every STATO, RISPOSTA and TOCCATA and the taps of its own row's pads (0-15); its LEDs
    are its row's (led_row). With a player on row 2 the FM-1 is sent 32 LEDs (an FM-1 before 0.43 shows row 1 only).
    0.46.4: every frame it sends, and its reader's and its sower's, goes out ONE AT A TIME (OneAtATime, above): `send`
    is the gate's; tick() must be called as the time goes (the bridge's loop, the banco's: every turn)."""

    def __init__(self, send_fm1, log=print, verbose=False):
        self.log, self.verbose = log, verbose
        self.gate = OneAtATime(send_fm1, log=log, may_again=lambda: self.version >= REGISTA_V_HUMUS)   # 0.46.4
        self.send = self.gate.send
        self.stato = None                                 # the last STATO, as parse_stato gives it
        self.on_stato = self.on_risposta = self.on_toccata = self.on_key = None
        self.pending = {}                                 # track -> steps of a FRASE sent, until RISPOSTA
        self.leds = [0] * 16
        self.players = {}                                 # 0.43: row (0, 1) -> a player
        self.rows = [[0] * 16, [0] * 16]
        self.tracce = None                                # 0.44: the last TRACCE, as parse_tracce gives it
        self.reader = PatternReader(self.send)            # ... a pattern read (LEGGI), one at a time
        self.sower = GardenSender(self.send)              # ... a pattern of the garden's sown (33 with P 126 / 127)
        self.now = 0.0                                    # (the bridge's clock, as the last message or tick had it)
        self.asked, self.asked_at = 0, None               # 0.46.1: DIMMI - how many times asked, and when last

    @property
    def version(self):
        """the regista's protocol the FM-1 speaks (STATO; 1 until one has come)"""
        return (self.stato or {}).get("version", 1)

    def start(self):
        """say hello: the LEDs off, so that the FM-1 starts sending STATO"""
        self.led(self.leds)

    def frase(self, track, bars, steps, flags=0):
        """0.43: to an FM-1 that does not know them yet (version 1: before 0.43, or no STATO yet) flags are left
        out and long notes are two steps, as it understands them"""
        v = self.version
        if v < 2 and not any(ln > FRASE_LEN_MAX[2] for _, _, _, ln in steps):
            flags = 0
            steps = [(st, n, vl, 0 if ln > 100 else ln) for st, n, vl, ln in steps]
        f = frase_frame(track, bars, steps, flags=flags, version=v)
        if f is None:
            raise ValueError("a phrase that does not fit a frame (track %r, %r bars, %d steps)" % (track, bars, len(steps)))
        self.pending[track] = steps
        self.send(f)

    def led(self, leds):
        vals = [min(max(int(v), 0), 2) for v in list(leds)[:32]]
        vals += [0] * ((32 if len(vals) > 16 else 16) - len(vals))
        self.leds = vals
        self.send(regia_led_frame(self.leds))

    # 0.43: the players
    def join(self, player, row):
        """a player on row 0 (the AUTO view's row 1) or 1 (row 2). Its methods, each if it has it: on_stato(st),
        on_risposta(t, code), on_toccata(t), on_key(r) with r 0-15 on its row"""
        if row not in (0, 1) or row in self.players:
            raise ValueError("row %r is taken or is not a row" % (row,))
        self.players[row] = player
        return lambda leds, _row=row: self.led_row(_row, leds)

    def led_row(self, row, leds):
        self.rows[row] = [min(max(int(v), 0), 2) for v in list(leds)[:16]] + [0] * (16 - min(len(leds), 16))
        self.led(self.rows[0] + self.rows[1] if 1 in self.players else self.rows[0])

    def _players(self, name, *args):
        for row in sorted(self.players):
            fn = getattr(self.players[row], name, None)
            if fn is not None:
                fn(*args)

    # 0.44: the humus of the set (the FM-1's protocol 3: self.version says it)
    def leggi(self, t, p, done):
        """read pattern p of track t (127: the one playing): done(dict(t, p, data, start, length, div, sz) or None)"""
        self.reader.ask(t, p, done, self.now)

    def semina(self, t, data, start, length, sz, done, recycle=False, keep=None):
        """a pattern of the garden's onto track t - the FM-1 chooses where: done(code, p). recycle, keep: see GardenSender"""
        self.sower.sow(t, data, start, length, sz, done, self.now, recycle=recycle, keep=keep)

    def mossa(self, kind, a=0, b=0):
        """a move into the journey's queue (MV_*): ESITO comes to the players' on_esito(kind, a, code)"""
        self.send(mossa_frame(kind, a, b))

    def dimmi(self, now=None):
        """0.46.1: SAY IT AGAIN. The FM-1 tells a regista its STATO and its TRACCE when the first one speaks after it
        was switched on; a bridge that starts again later (the page's "Riavvia il grid", a Launchpad's cable) heard a
        STATO at the next bar line and the tracks only when one of them changed - stopped, or with nothing changing,
        its garden knew nothing and did nothing. The bridge asks when it starts (MOSSA DIMMI: the FM-1 of 0.46.1), and
        tick() asks again while no TRACCE has come: a few times blind, then only an FM-1 that can answer (an older one
        is not asked: it says its tracks when they change, as it did)"""
        self.asked += 1
        self.asked_at = self.now if now is None else now
        self.send(mossa_frame(MV_DIMMI, 0, 0))

    def vigore(self, vig):
        """0.45: every track's vigour for the phrase to come (twelve vig_byte; VIG_REST: the track rests on; None: no
        order) - no answer; an FM-1 before 0.45 is not sent it"""
        if self.stato is not None and self.stato.get("version", 1) >= REGISTA_V_VITA:
            self.send(vigore_frame(vig))

    def tick(self, now):
        self.now = now
        self.gate.tick(now)                               # 0.46.4: the frame that is out, the ones that wait
        self.reader.tick(now)
        self.sower.tick(now)
        if self.asked_at is not None and self.tracce is None and now - self.asked_at >= DIMMI_EVERY_S:   # 0.46.1: (dimmi)
            if (self.asked < DIMMI_BLIND) if self.stato is None else (self.version >= REGISTA_V_DIMMI and self.asked < DIMMI_TRIES):
                self.dimmi(now)

    def fm1_sysex(self, msg, now=None):
        """a SysEx from the FM-1: True if it was the regista's"""
        cmd = sx_cmd(msg)
        if now is not None:
            self.now = now
        self.gate.heard(msg, self.now)                   # 0.46.4: the answer to the frame that is out (the next one goes)
        if cmd == SX_LP_ANS:                             # 0.44: an answer to a pattern of the garden's (its P says so)
            if len(msg) >= 10 and list(msg)[7] >= LP_P_MINE:
                self.sower.feed(msg, self.now)
                return True
            return False
        if cmd not in (SX_STATO, SX_RISPOSTA, SX_TOCCATA, SX_REGIA_KEY, SX_TRACCE, SX_PATTERN, SX_ESITO):
            return False
        body = list(msg)[5:-1]
        if cmd == SX_TRACCE:
            tr = parse_tracce(msg)
            if tr is not None:
                self.tracce = tr
                self._players("on_tracce", tr)
            return True
        if cmd == SX_PATTERN:
            self.reader.feed(msg, self.now)
            return True
        if cmd == SX_ESITO:
            if len(body) >= 3:
                if body[2] or self.verbose:               # (done: only with --regista)
                    self.log("regista: move %d (%d): %s" % (body[0], body[1], esito_text(body[0], body[2], body[1])))
                self._players("on_esito", body[0], body[1], body[2])
            return True
        if cmd == SX_STATO:
            st = parse_stato(msg)
            if st is None:
                return True
            self.stato = st
            if self.verbose:
                self.log("STATO: bar %d scene %d snap %s key %d/%d deg %+d col %d harm %d phrase %d/%d energy %d genre %d queue %d %s"
                         % (st["bar"], st["scene"] + 1, "-" if st["snap"] is None else st["snap"] + 1, st["root"], st["scale"],
                            st["deg"], st["col"], st["harm"], st["phrase_bar"] + 1, st["phrase_bars"], st["energy"],
                            st["set_genre"], st["queue"], "playing" if st["playing"] else "stopped"))
            if self.on_stato:
                self.on_stato(st)
            self._players("on_stato", st)
        elif cmd == SX_RISPOSTA and len(body) >= 2:
            t, code = body[0], body[1]
            self.pending.pop(t, None)
            if code or self.verbose:                     # (0.43: "written" only with --regista: a garden writes at every loop)
                self.log("regista: track %d: %s" % (t + 1, RISPOSTA_TEXT.get(code, "code %d" % code)))
            if self.on_risposta:
                self.on_risposta(t, code)
            self._players("on_risposta", t, code)
        elif cmd == SX_TOCCATA and len(body) >= 1:
            if self.verbose:
                self.log("regista: track %d touched by hand" % (body[0] + 1))
            if self.on_toccata:
                self.on_toccata(body[0])
            self._players("on_toccata", body[0])
        elif cmd == SX_REGIA_KEY and len(body) >= 1:
            self.log("regista: rule %d tapped" % (body[0] + 1))
            if self.on_key:
                self.on_key(body[0])
            row, r = divmod(body[0], 16)
            p = self.players.get(row)
            if p is not None and getattr(p, "on_key", None) is not None:
                p.on_key(r)
            elif self.players and self.on_key is None:
                self.led(self.leds)                      # (0.43: a row nobody plays - the FM-1 lit the pad on its own: dark again)
        return True


OWN_REGISTA = Regista                             # 0.43: the bridge's own (a script may put another in its place: HUMUS REGISTA)


def regista_tick(regista, now):
    """the regista's turn of the bridge's loop. 0.46.4: the turn of its frames (OneAtATime) is ticked from here too. A
    regista another program put in the bridge may be a subclass with a tick of its own that never calls the class's
    (HUMUS REGISTA 1.0 is): without this every frame after its first lights - which no answer lets go - would wait for
    ever. Twice in the same instant, for the bridge's own: the second finds nothing to do"""
    regista.tick(now)
    gate = getattr(regista, "gate", None)
    if isinstance(gate, OneAtATime):
        gate.tick(now)


class PortWatch:
    """Notices that a Launchpad or the FM-1 has gone. ALSA drops the connections of a client that leaves, and a
    program that goes on writing to a port nobody listens to gets no error: without this the bridge would sit
    there mute after a cable was pulled. Ends in a restart (the service) that finds the new ports.
    0.23.2: it also watches the bridge's own connections. A device the kernel makes again in less than a second (a USB
    port reset: the same client number, the same name) was never seen to go, and the bridge sat there with connections
    that were not there any more - the grid dead until the next restart. `mine`: the ALSA clients of the bridge's own
    ports; `links`: alsa_links. A watched port that had a connection with one of them at the start must keep one."""

    def __init__(self, port_names, read=None, every=1.0, links=None, mine=()):
        self.read = read or (lambda: alsa_clients())
        self.every = every
        self.next = 0.0
        self.want = {}
        self.links, self.mine, self.armed = links, set(mine), []
        now = self.read()
        if now is not None:
            for n in port_names:
                c = client_number(n)
                if c is not None and c in now:
                    self.want[c] = now[c]
        got = self.links() if (self.links and self.mine) else None
        if got:
            for n in port_names:
                c = client_number(n)
                if c in self.want:
                    for k, way in enumerate(got):
                        key = (k, c, port_number(n))
                        if key not in self.armed and any(pc in self.mine for pc, _ in way.get((c, port_number(n)), ())):
                            self.armed.append(key)

    def check(self, now):
        """None while all is well, else a sentence about the client that has gone"""
        if not self.want or now < self.next:
            return None
        self.next = now + self.every
        cur = self.read()
        if cur is None:
            return None
        for c, name in sorted(self.want.items()):
            if cur.get(c) != name:
                return "ALSA client %d (%s) %s" % (c, name, "is gone" if c not in cur else "is now %r" % cur[c])
        got = self.links() if self.armed else None
        if got:
            for k, c, p in self.armed:
                if not any(pc in self.mine for pc, _ in got[k].get((c, p), ())):
                    return "the bridge's connection %s ALSA port %d:%d (%s) is gone: the device was made again" % (
                        ("from", "to")[k], c, p, self.want.get(c, "?"))
        return None


def plan_ports(ins, outs, left=None, right=None, exclude="DAW|DIN", pattern="Launchpad Mini"):
    """-> [(input port, output port)] for the left and the right Launchpad; SystemExit with advice if that fails"""
    if left or right:
        if not (left and right):
            raise SystemExit("give both --left and --right")
        pairs = []
        for p in (left, right):
            g_in, g_out = split_ports(ins, p, exclude), split_ports(outs, p, exclude)
            if not g_in or not g_out:
                raise SystemExit("no Launchpad port matches %r; try --list" % p)
            pairs.append((pick_port(g_in[0]), pick_port(g_out[0])))
        return pairs
    g_in, g_out = split_ports(ins, pattern, exclude), split_ports(outs, pattern, exclude)
    if len(g_in) < 2 or len(g_out) < 2:
        raise SystemExit("found %d Launchpad(s), need 2: plug both in, or name them with --left / --right (see --list)"
                         % min(len(g_in), len(g_out)))
    return [(pick_port(g_in[i]), pick_port(g_out[i])) for i in (0, 1)]


# ------------------------------------------------------------------------------------------------ the way out
# 0.32.2. python-rtmidi (under mido) calls every function of its driver with the Python interpreter in its hand (the
# GIL), and gives the driver a Python callback for what comes in. Closing an input, it waits - interpreter in hand - for
# the port's thread to end; that thread, when a message has just come in, is waiting for the interpreter to hand it to
# the callback. Each waits for the other, for ever, and nothing in Python runs again: no signal handler, no other thread.
# It takes a message in the milliseconds before the closing. On the Pi, 0.32.1, the banco stopped the bridge and the
# bridge never ended: `systemctl stop` waited its 90 s, systemd killed it - its main thread and one port's thread were
# all that was left of it, which is this lock-up as far as a journal can show - and left the service failed, the grid
# dark until the Pi was started again. (The first run of the FM-1's test on Windows had stopped the same way: the
# test's tools have asked the driver themselves, with no callback, ever since; tests/sagga_lockup.py has the lock-up
# in forty lines of C.) So:
#   - the program told to stop says its goodbye (Launchpads dark, the FM-1 told) and is gone: hard_exit(), no port
#     closed - the kernel closes them with the process, and that cannot wait for anybody;
#   - from the moment it is told, it is gone within WAY_OUT_S whatever it runs into (arm_way_out);
#   - a port that must be closed while the program goes on (a synth's, a test's) is closed by close_inputs().
SETTLE_S = 0.05                   # between an input's callback taken out and its port closed
BEFORE_S = 0.002                  # ... and before that: a callback already asked for runs now
GOODBYE_S = 0.1                   # the last messages on their way before the process ends
WAY_OUT_S = 8.0                   # told to stop, the bridge is gone within this
SPARE = []                        # (close_inputs: the tuples that take the place of python-rtmidi's)


def _nothing(*a, **kw):
    return None


def close_inputs(ports, sleep=time.sleep, before=BEFORE_S, settle=SETTLE_S):
    """Inputs closed so that the closing does not lock up (see above): a moment for a callback already asked for to
    get the interpreter and end; at once every callback taken out of the driver itself (mido's `callback = None` puts
    its own wrapper straight back in); a moment more; and only then the ports closed - by the driver: mido's close()
    would put the callback back in for the instant before it closes. A message that comes in the microseconds between
    the first moment and the taking out is still one too many: python-rtmidi then frees the tuple (callback, data) its
    thread holds a bare pointer to - a tuple of the same size made at once takes that very place (CPython's free
    list), so the callback on its way finds a function that does nothing instead of freed memory.
    A port without that driver under it (another backend, a test's stand-in) is closed with its own close(); one that
    is closed already is left alone (python-rtmidi's object must not be touched once it is freed)."""
    ports = [p for p in ports if p is not None and not getattr(p, "closed", False)]
    rts = [getattr(p, "_rt", None) for p in ports]
    live = [rt for rt in rts if hasattr(rt, "cancel_callback") and hasattr(rt, "close_port") and hasattr(rt, "delete")]
    if live:
        sleep(before)
        for rt in live:
            try:
                rt.cancel_callback()
                SPARE.append((_nothing, None))
            except Exception:
                pass
        sleep(settle)
    for p, rt in zip(ports, rts):
        try:
            if any(rt is x for x in live):
                rt.close_port()
                rt.delete()
                p.closed = True                  # (mido: closed already - its close() and its __del__ do nothing more)
            else:
                p.close()
        except Exception:
            pass
    del SPARE[:-64]                              # (the callbacks that could meet them are long over)


def arm_way_out(seconds=None, out=None):
    """From now the process is over within `seconds` (WAY_OUT_S) whatever its way out runs into: a thread of C's that
    needs no interpreter (faulthandler's) writes where every Python thread stands - on stderr: the journal, the banco
    shows it - and ends the process with code 1. True when it is armed"""
    try:
        import faulthandler
        faulthandler.dump_traceback_later(WAY_OUT_S if seconds is None else seconds, exit=True,
                                          file=out if out is not None else sys.__stderr__)
        return True
    except Exception:
        return False


def hard_exit(rc):
    """The program's end, at once: what is written is out, then the process ends - no port closed, no Python object
    taken apart (the interpreter's own way out closes the ports still open with the closing that can lock up)"""
    for f in (sys.stdout, sys.stderr):
        try:
            f.flush()
        except Exception:
            pass
    os._exit(rc if isinstance(rc, int) else 1)


def program(argv=None, leave=None):
    """the bridge as a program (the service, the command line): main() ended with hard_exit(). Where main() ends with
    an exception, the end comes inside the handler: the exception still holds main()'s ports - once it is over Python
    lets go of them, and mido closes a port it is let go of, its own way"""
    leave = leave or hard_exit
    try:
        rc = main(argv, leave=leave)
    except SystemExit as e:                      # (argparse; sys.exit("no port matches ..."): its words, then 1)
        if e.code is not None and not isinstance(e.code, int):
            print(e.code, file=sys.stderr)
        return leave(e.code if isinstance(e.code, int) else 0 if e.code is None else 1)
    except KeyboardInterrupt:                    # (told to stop while it was starting: nothing lit yet, nothing wrong)
        return leave(0)
    except BaseException:
        import traceback
        traceback.print_exc()
        return leave(1)
    return leave(rc)


def one_shot(a, mido, ins, outs, leave=None):
    """--export / --import / --patterns: only the FM-1's ports, no Launchpads (the bridge may be running too: ALSA shares ports)"""
    names_in, names_out = fm1_ports(ins, a.fm1), fm1_ports(outs, a.fm1)
    if not names_in or not names_out:
        sys.exit("no port matches --fm1 %r; try --list" % a.fm1)
    q = queue.Queue()
    inp = mido.open_input(fm1_port(names_in[0], a.port), callback=lambda m: q.put(m.bytes()))
    out = mido.open_output(fm1_port(names_out[0], a.port))

    def send(msg):
        out.send(mido.Message.from_bytes(msg))

    def next_sysex(timeout):
        try:
            raw = q.get(timeout=timeout)
        except queue.Empty:
            return None
        return raw if raw and raw[0] == 0xF0 else None

    def work():
        if getattr(a, "patterns_file", None):    # 0.36: the editor's patterns into the project that plays
            try:
                with open(a.patterns_file) as f:
                    pats, go = lp_request(json.loads(f.read()))
            except (OSError, ValueError, KeyError, TypeError) as e:
                print("%s: not a request of patterns: %s" % (a.patterns_file, e), file=sys.stderr)
                return 2
            snd = PatternSender(pats, send, go)
            snd.start(time.monotonic())
            while snd.state == "sending":
                raw = next_sysex(0.02)
                now = time.monotonic()
                if raw:
                    snd.feed(raw, now)
                snd.tick(now)
            if snd.state != "done":
                print("patterns: %s" % snd.error, file=sys.stderr)
                print(json.dumps(dict(ok=False, msg=snd.error, results=[list(r) for r in snd.results], code=snd.code)))
                return 1
            print(json.dumps(dict(ok=True, msg=snd.summary(), results=[list(r) for r in snd.results], went=snd.went)))
            return 0
        if a.import_file:
            with open(a.import_file, "rb") as f:
                image = f.read()
            why = check_image(image)
            if why:
                print("%s: %s" % (a.import_file, why), file=sys.stderr)
                return 2
            snd = DumpSender(image, send)
            snd.start(time.monotonic())
            while snd.state == "sending":
                raw = next_sysex(0.02)
                now = time.monotonic()
                if raw:
                    snd.feed(raw, now)
                snd.tick(now)
            if snd.state != "done":
                print("import failed: %s" % snd.error, file=sys.stderr)
                return 1
            print("imported %s (%d bytes): it is the FM-1's project now; SAVE on the FM-1 keeps it" % (a.import_file, len(image)))
            return 0
        rcv = DumpReceiver()
        export_elsewhere_mark()                  # (0.32.2: a bridge that runs hears this image too: it is not its library's)
        send(export_request(None if a.export == 0 else a.export - 1))
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            raw = next_sysex(0.05)
            got = rcv.feed(raw) if raw else None
            if got and got[0] == "image":
                if a.out:
                    path = BootWriter(os.path.dirname(os.path.abspath(a.out))).write(os.path.abspath(a.out), got[1])
                else:
                    path = save_image(got[1], a.dump_dir or default_dump_dir())
                print("saved %s (%d bytes)" % (path, len(got[1])))
                return 0
            if got:
                print("export failed: %s" % got[1], file=sys.stderr)
                return 1
        print("no answer from the FM-1 (is it SAGGA SEQ 0.3 or later?)", file=sys.stderr)
        return 1

    try:
        rc = work()
        if leave is not None:                    # 0.32.2: the program itself ends HERE, while this function still holds
            leave(rc)                            # the FM-1's ports: let go of, mido closes them at once, its own way
        return rc
    finally:
        if leave is None:
            close_inputs([inp])
            out.close()


AGAIN_S = 2.0                     # 0.33: the start is said once more this long after it (Bridge.again)
SILENT_S = 4.0                    # ... and whenever the FM-1 has sent nothing for this long
IDLE_S = 0.02                     # the loop's turn when nothing comes (0.22: it was 5 ms: 200 wakeups a second for nothing)
LINGER_S = 0.001                  # ... and how long it waits for the rest of a frame of lights


def pump(q, handle, lights_changing, idle=IDLE_S, linger=LINGER_S, limit=64):
    """One turn of the bridge's loop: the next message off the queue (waiting `idle` for one) and, with it, the others
    that are there already - or that come within a millisecond while the lights are changing. The FM-1 sends a frame
    of lights as eight messages in one USB packet: taken one a turn (until 0.21) each became a SysEx of its own for the
    Launchpad, eight of 13 bytes instead of one of 48. A pad pressed is never kept waiting: it is in the queue, it is
    handled. Returns how many it handled (at most `limit`, so that the ticks run under a flood too)."""
    try:
        item = q.get(timeout=idle)
    except queue.Empty:
        return 0
    n = 0
    while True:
        handle(item)
        n += 1
        if n >= limit:
            return n
        try:
            item = q.get(timeout=linger) if lights_changing() else q.get_nowait()
        except queue.Empty:
            return n


def main(argv=None, leave=None):
    """leave: the program's own end (program(): hard_exit) - given, the bridge told to stop says its goodbye and calls
    it, with no port closed (the way out, above); without (a test that calls main()): the ports are closed, and main
    returns"""
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--list", action="store_true", help="show the MIDI ports and exit")
    ap.add_argument("--model", choices=sorted(DRIVERS), default="mk3")
    ap.add_argument("--fm1", default=FM1_PATTERN, help="regex of the FM-1's port name (default: %s; a Felucca-based build"
                    " shows up as 'Felucca 2')" % FM1_PATTERN)
    ap.add_argument("--port", choices=("auto", "1", "2"), default="auto", help="the FM-1's port to use: with USB PORTS 2 "
                    "(the FM-1's USB page) port 2 carries the grid; auto takes port 2 when the FM-1 has two (default)")
    ap.add_argument("--patches", help="the synths whose patches the snapshots keep (default: patches.json in --dump-dir)")
    ap.add_argument("--left", help="regex of the LEFT Launchpad's port (default: the first two 'Launchpad Mini' devices)")
    ap.add_argument("--right", help="regex of the RIGHT Launchpad's port")
    ap.add_argument("--exclude", default="DAW|DIN", help="ports to leave alone (default: DAW|DIN, the Mini MK3's DAW interface)")
    ap.add_argument("--swap", action="store_true", help="exchange left and right")
    ap.add_argument("--frame", action="store_true", help="the LEFT Launchpad is turned a quarter anticlockwise, as in "
                    "midigrid with a rotated quad: the round buttons frame the grid (16 on top, 8 on each side) and its "
                    "cable leaves at the top, out of the way")
    ap.add_argument("--identify", action="store_true", help="light the left half green and the right half red, no FM-1")
    ap.add_argument("--dump-dir", help="where exported projects are saved (default: /boot/firmware/sagga if writable, "
                    "else ~/sagga-projects)")
    ap.add_argument("--export", nargs="?", const=0, type=int, metavar="SLOT",
                    help="ask the FM-1 (stopped) for its project, or for saved slot 1-8, save it as a file and exit")
    ap.add_argument("--out", help="with --export: the file to write (default: a new one in --dump-dir)")
    ap.add_argument("--import", dest="import_file", metavar="FILE",
                    help="send a .sgq project to the FM-1 (stopped): it replaces the project there (SAVE keeps it); then exit")
    ap.add_argument("--patterns", dest="patterns_file", metavar="FILE.json",
                    help="0.36: patterns into the project the FM-1 plays (while it plays too: never the pattern a track "
                    "plays), and a launch at the QUANTISE - the hub's editor writes the file; then exit")
    ap.add_argument("--regista", action="store_true", help="0.9: print the FM-1's STATO frames (bar, scene, key, chord, "
                    "phrase, energy) and the tracks touched by hand; the REGIA LEDs start off")
    ap.add_argument("--pilota", action="store_true", help="0.42: the pilot on (sagga_pilota.py) whatever pilota.txt in "
                    "--dump-dir says")
    ap.add_argument("--giardino", action="store_true", help="0.43: the garden on (sagga_giardino.py) whatever giardino.txt "
                    "in --dump-dir says")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    if a.export is not None and not 0 <= a.export <= 8:
        ap.error("--export takes a slot 1-8 (or nothing: the current project)")

    try:
        import mido
    except ImportError:
        sys.exit("needs mido and python-rtmidi:  apt install python3-mido python3-rtmidi   (or: pip install mido python-rtmidi)")

    def look():                                  # (each look: two ALSA clients that come and go - see wait_ports)
        return mido.get_input_names(), mido.get_output_names()

    def on_term(signum, frame):                  # 0.23.2: stopped (systemctl stop, the banco, a shutdown): as Ctrl-C - the
        if leave is not None:                    # Launchpads go dark and the FM-1 is told. Until now the process just
            arm_way_out()                        # died: the grid stayed lit and still, looking alive
        raise KeyboardInterrupt                  # (0.32.2: and from now it is gone within WAY_OUT_S whatever happens)
    try:
        signal.signal(signal.SIGTERM, on_term)
    except (ValueError, OSError, AttributeError):   # (not the main thread: a test)
        pass

    clients_seen = device_clients()              # before the look: a device that comes during it is seen afterwards
    ins, outs = look()
    if a.list:
        print("inputs:");  [print("  ", n) for n in ins]
        print("outputs:"); [print("  ", n) for n in outs]
        return 0

    if a.export is not None or a.import_file or a.patterns_file:
        return one_shot(a, mido, ins, outs, leave)

    def fm1_there(i, o):
        return bool(fm1_ports(i, a.fm1) and fm1_ports(o, a.fm1))

    if not a.identify and not fm1_there(ins, outs):
        if clients_seen is None:                 # (no /proc to watch, not a Pi: end, as before)
            sys.exit("no port matches --fm1 %r; try --list" % a.fm1)
        print("no FM-1 (no port matches --fm1 %r; --list shows the ports): the bridge waits for it" % a.fm1, file=sys.stderr, flush=True)
        try:                                     # 0.23.2: it waits here, quietly (it ended, and the service started it again every 2 s)
            ins, outs, clients_seen = wait_ports(fm1_there, look, clients_seen,
                                                 there=lambda c: clients_like(c, a.fm1, FM1_UPDATE) > 0)
        except KeyboardInterrupt:
            return 0
    try:
        pairs = plan_ports(ins, outs, a.left, a.right, a.exclude, DEFAULT_PATTERN[a.model])
    except SystemExit as e:                      # 0.15: no grid: the FM-1's side still runs (the library, the editor's
        if a.identify:                           # positions and previews); two Launchpads plugged in: a restart with them
            raise
        print("no grid (%s): the bridge runs for the library and the editor; it restarts when two Launchpads are there" % e, file=sys.stderr)
        pairs = []
    headless, grid_check_at, synth_again = not pairs, 0.0, False
    dump_dir = a.dump_dir or default_dump_dir()
    sides_note = ""
    if pairs and not (a.left or a.right):        # 0.33: left and right by the USB socket, not by who came first
        sockets = [usb_socket(client_number(pin)) for pin, _ in pairs]
        sides_path = os.path.join(dump_dir, SIDES_FILE)
        exchange, keep = plan_sides(sockets, load_sides(sides_path))
        if exchange:
            pairs.reverse()
            sockets.reverse()
        if keep:
            try:
                BootWriter(dump_dir).write(sides_path, (json.dumps(keep) + "\n").encode())
            except Exception as e:               # (not kept: the sides are ALSA's order again at the next start)
                print("grid sides: could not keep them (%s: %s)" % (type(e).__name__, e), file=sys.stderr)
        sides_note = " (USB sockets: left %s, right %s%s)" % (sockets[0] or "?", sockets[1] or "?",
                                                              "; kept now" if keep else "; as kept" if all(sockets) else "; not known: ALSA's order")
    q = queue.Queue()
    opened = []
    lp_out = []
    mine = set()                                 # 0.23.2: the ALSA clients of the bridge's own ports (PortWatch)

    def opening(open_fn, name, **kw):
        """a port opened; the ALSA clients that came with it (python-rtmidi makes one for each port) are the bridge's"""
        before = alsa_clients()
        port = open_fn(name, **kw)
        after = alsa_clients()
        if before is not None and after is not None:
            mine.update(set(after) - set(before))
        return port

    if sides_note:
        print("grid sides" + sides_note)
    for idx, (pin, pout) in enumerate(pairs):
        print("%s Launchpad: in %r, out %r" % (("left", "right")[idx], pin, pout))
        opened.append(opening(mido.open_input, pin, callback=(lambda m, i=idx, nm=pin: q.put(("lp", i, nm, m.bytes())))))
        lp_out.append(opening(mido.open_output, pout))

    fm1_out = None
    watched = [p for pair in pairs for p in pair]
    if a.identify:
        fm1_out = None
    else:
        names_in, names_out = fm1_ports(ins, a.fm1), fm1_ports(outs, a.fm1)
        if not names_in or not names_out:
            sys.exit("no port matches --fm1 %r; try --list" % a.fm1)
        fin, fout = fm1_port(names_in[0], a.port), fm1_port(names_out[0], a.port)
        print("FM-1: in %r, out %r%s" % (fin, fout, " (USB PORTS 2: port 2)" if len(names_in[0]) > 1 and a.port != "1" else ""))
        opened.append(opening(mido.open_input, fin, callback=lambda m: q.put(("fm1", 0, "", m.bytes()))))
        fm1_out = opening(mido.open_output, fout)
        watched += [fin, fout]
    watch = PortWatch(watched, links=alsa_links, mine=mine)

    def send_lp(idx, msg):
        if idx < len(lp_out):
            lp_out[idx].send(mido.Message.from_bytes(msg))

    def send_fm1(msg):
        if fm1_out is not None:
            fm1_out.send(mido.Message.from_bytes(msg))
        if a.verbose:
            print("-> FM-1", msg)

    br = Bridge(send_lp, send_fm1, model=a.model, swap=a.swap, turned=(a.frame, False), grid=bool(pairs) or a.identify)
    lib = Library(dump_dir, send_fm1, log=lambda text: print(text, file=sys.stderr if "could not" in text or "cannot" in text else sys.stdout))
    print("library: %s (%d files)" % (dump_dir, len(library_files(dump_dir))))
    control = Control(lib, log=lambda text: print(text, file=sys.stderr if "cannot" in text else sys.stdout))   # 0.14: the hub's editor
    lib.elsewhere = control.export_elsewhere     # 0.32.2: the banco's copy of the project is not the library's
    try:
        synths, send_playing = load_patch_config(a.patches or os.path.join(dump_dir, "patches.json"))
    except (ValueError, OSError) as e:
        print("patches.json: %s (snapshot patches off)" % e, file=sys.stderr)
        synths, send_playing = [], True

    def synth_out(name):
        p = mido.open_output(name)
        return (lambda msg: p.send(mido.Message.from_bytes(msg))), p.close

    def synth_in(name, on_bytes):
        port = mido.open_input(name, callback=lambda m: on_bytes(m.bytes()))
        return lambda: close_inputs([port])          # (0.32.2: closed while the bridge goes on - the way out, above)
    synth_ports = SynthPorts(look, synth_out, synth_in, a.fm1, lambda name, raw: q.put(("syn", 0, name, raw)))   # 0.23.2: kept open
    keeper = PatchKeeper(dump_dir, synths, send_fm1, synth_ports.open, send_while_playing=send_playing,
                         log=lambda text: print(text, file=sys.stderr if "could not" in text else sys.stdout))
    if synths:
        here = synth_ports.open_all(synths)          # (now, while the bridge's own ports open: not at a snapshot, in the music)
        print("snapshot patches: %s (ports open: %s)" % (", ".join(sy["name"] for sy in synths), ", ".join(here) or "none"))
    regista = Regista(send_fm1, verbose=a.regista)                 # 0.9: STATO / RISPOSTA / TOCCATA / REGIA TASTO in
    foreign = type(regista) is not OWN_REGISTA                     # 0.43: another program's regista in the bridge (HUMUS REGISTA)
    pilot, pilot_gone = None, (False, False, False)
    refused = {}                                                   # 0.43: why the pilot or the garden, wanted, is off (the hub's page says it)
    pilot_state = os.environ.get("SAGGA_PILOTA_STATE") or PILOT_STATE
    if not a.identify and (a.pilota or pilot_wanted(dump_dir)):    # 0.42: the pilot leads the regista's AUTO view
        try:
            P = _pilota_module()
        except ImportError:
            print("pilot: sagga_pilota.py not found (the pilot off)", file=sys.stderr)
            refused["pilota"] = "file"
        else:
            if foreign:
                print("pilot: another regista is in the bridge (%s): the pilot stays off" % type(regista).__name__, file=sys.stderr)
                refused["pilota"] = "regista"
            else:
                seat = PilotSeat()                                 # 0.43: a player of the regista, row 1
                pilot = PilotGuard(P.Pilota(regista.mossa, regista.join(seat, 0), log=print, state_path=pilot_state), regista.mossa,
                                   log=lambda text: print(text, file=sys.stderr))   # (0.44: it plays the journey's moves, MOSSA)
                seat.guard = pilot
                print("pilot: ready - the grid's AUTO view, pad 1 of row 1 (%d minutes)" % pilot.pilot.minutes)
    elif not a.identify:
        pilot_gone = pilot_leftover(pilot_state)
    garden = None
    garden_state = os.environ.get("SAGGA_GIARDINO_STATE") or GARDEN_STATE
    if not a.identify and not (a.giardino or garden_wanted(dump_dir)):
        try:                                                        # 0.46.1: the garden is off: what it was doing is not kept for
            os.remove(garden_state)                                 # the next time it is turned on (its tracks are given anew)
        except OSError:
            pass
    if not a.identify and (a.giardino or garden_wanted(dump_dir)):  # 0.43: the garden, row 2
        try:
            G = _giardino_module()
        except ImportError:
            print("garden: sagga_giardino.py not found (the garden off)", file=sys.stderr)
            refused["giardino"] = "file"
        else:
            if foreign:
                print("garden: another regista is in the bridge (%s): the garden stays off" % type(regista).__name__, file=sys.stderr)
                refused["giardino"] = "regista"
            else:
                try:
                    garden = G.GardenSeat(regista, dump_dir, CONTROL_DIR, log=lambda text: print(text, file=sys.stderr if "garden: the" in text else sys.stdout),
                                          state_path=garden_state)  # (0.46.1: its tracks and rules, across a restart of the bridge)
                    print("garden: ready - the grid's AUTO view, row 2: the tracks it grows on (1-12)")
                except (OSError, ValueError) as e:
                    print("garden: it does not start (%s: %s): the garden off" % (type(e).__name__, e), file=sys.stderr)
                    garden = None
                    refused["giardino"] = "%s: %s" % (type(e).__name__, e)
    if pilot is not None and garden is not None and hasattr(garden, "link_pilot"):
        # 0.46.1: ONE OUTRO WHEN THE PILOT LEADS - the garden's pad 16 asks the pilot for its OUTRO, and the garden holds
        # still while that OUTRO comes and plays (with both leading, the garden's own OUTRO was undone by the pilot's DROP)
        garden.link_pilot(lambda: pilot_ending(pilot.status()), lambda: pilot.call("on_key", PILOT_FINE_KEY, time.monotonic()))
    try:                                                           # 0.11: the patterns of the genres
        patterns = PatternLib(os.path.join(dump_dir, "patterns"), send_fm1, writer=BootWriter(os.path.join(dump_dir, "patterns")),
                              log=lambda text: print(text, file=sys.stderr if "could not" in text else sys.stdout))
    except ImportError:
        patterns = None
        print("patterns: sagga_patterns.py not found (the Pi's patterns off)", file=sys.stderr)
    try:                                                           # 0.11: the progressions of the genres
        progs = ProgLib(os.path.join(dump_dir, "progressions"), send_fm1, writer=BootWriter(os.path.join(dump_dir, "progressions")),
                        log=lambda text: print(text, file=sys.stderr if "could not" in text else sys.stdout))
    except ImportError:
        progs = None
        print("progressions: sagga_progs.py not found (the Pi's progressions off)", file=sys.stderr)

    rc = 0
    grid_wait = GridWait(clients_seen, DEFAULT_PATTERN[a.model])      # 0.33 (headless: when to look for the Launchpads)
    state = {"mode": "identify" if a.identify else "headless" if headless else "grid", "since": time.time(), "model": a.model,
             "left": pairs[0][1] if pairs else None, "right": pairs[1][1] if pairs else None, "sides": sides_note.strip(" ()"),
             "pid": os.getpid()}
    if pilot is not None:
        state["pilota"] = pilot.status()
    if garden is not None:
        state["giardino"] = garden.status()
    for k, why in refused.items():
        state[k] = {"on": False, "refused": why}
    write_state(state)
    pilot_shown = [state.get("pilota"), 0.0]                       # (0.42: the pilot's state for the hub's page, when it changes)
    garden_shown = [state.get("giardino"), 0.0]                    # (0.43: the garden's)
    try:
        t_start = time.monotonic()
        br.start(t_start)
        again_at = [t_start + AGAIN_S] if (pairs and not a.identify) else []     # 0.33: the start once more (Bridge.again)
        fm1_heard, fm1_asked = t_start, t_start                                # ... and when the FM-1 last said something
        if a.identify:
            br.identify()
        if pilot is not None:
            pilot.call("show", True)                   # 0.42: the regista's hello - the FM-1 sends STATO, its AUTO view comes
        elif pilot_gone[0]:
            regista.led_row(0, [0] * 16)               # (the AUTO view's row 1 dark: the pilot is not there to answer it)
            if pilot_gone[1]:
                regista.mossa(MV_SEZIONE, 7, 0)        # (0.44: every group plays - the tracks its section took out come back ...)
                regista.mossa(MV_ADESSO, 0, 0)         # (... at the next bar; stopped: at once)
            if pilot_gone[2]:
                regista.mossa(MV_ENERGIA, 127, 0)      # (0.46.1: ... and the energy the player had before the pilot set it)
            print("pilot: off%s" % (" - the tracks its section had taken out come back" if pilot_gone[1] else ""))
        if garden is not None:
            garden.hello()                             # 0.43: its LEDs on row 2 (the worker answers) - the FM-1 talks
            if pilot is None and not pilot_gone[0]:
                regista.led_row(0, [0] * 16)           # (the regista speaks at once, row 1 dark, while the worker starts)
        if (pilot is not None or garden is not None) and hasattr(regista, "dimmi"):
            regista.dimmi(t_start)                     # 0.46.1: the FM-1 says its STATO and its TRACCE again (a bridge that
                                                       # starts again under an FM-1 that already talked to one was told nothing)
        print("bridge running (Ctrl-C to stop)")
        def handle(item):
            kind, idx, port, raw = item
            now = time.monotonic()
            if kind == "lp":
                ev = br.lp_in(idx, raw, port, now)
                if a.identify and ev and ev[0] == "pad" and ev[3]:
                    print("pad pressed on the %s Launchpad (columns %s)" % (("left", "right")[idx ^ a.swap], ("1-8", "9-16")[idx ^ a.swap]))
            elif kind == "fm1" and raw and raw[0] == 0xF0:          # SysEx: the library, a project the FM-1 exports
                if not keeper.fm1_sysex(raw, now) and not regista.fm1_sysex(raw, now) and not (patterns and patterns.fm1_sysex(raw, now)) \
                        and not (progs and progs.fm1_sysex(raw, now)) and not control.fm1_sysex(raw, now):
                    lib.fm1_sysex(raw, now)                                  # (a snapshot's patches, the regista, 0.11 the patterns, the progressions)
            elif kind == "syn":
                keeper.synth_in(port, raw)
            elif kind == "fm1" and not a.identify:
                heard[0] = now
                br.fm1_in(raw)

        heard = [fm1_heard]
        while True:
            pump(q, handle, lambda: bool(br.dirty),                # 0.22: a frame of lights at a time, then the ticks once
                 idle=pilot.idle(time.monotonic()) if pilot is not None else IDLE_S)
            now = time.monotonic()
            if pilot is not None:
                pilot.call("tick", now)                   # 0.42: the end of the piece
                if now - pilot_shown[1] >= 0.25:
                    pilot_shown[1] = now
                    cur = pilot.status()
                    if cur != pilot_shown[0]:
                        pilot_shown[0] = state["pilota"] = cur
                        write_state(state)
            if garden is not None:
                try:
                    garden.tick(now)                       # 0.43: the garden's phrases and lights to the FM-1
                except OSError:
                    raise
                except Exception as e:                     # (a mistake of the garden's never ends the bridge)
                    garden._dead("%s: %s" % (type(e).__name__, e))
                if now - garden_shown[1] >= 0.25:
                    garden_shown[1] = now
                    cur = garden.status()
                    if cur != garden_shown[0]:
                        garden_shown[0] = state["giardino"] = cur
                        write_state(state)
            br.tick(now)
            if again_at and now >= again_at[0]:
                again_at.pop(0)
                br.again()
                fm1_asked = now
            if pairs and not a.identify and now - heard[0] > SILENT_S and now - fm1_asked > SILENT_S:
                fm1_asked = now                           # 0.33: the FM-1 lights a pad again every tenth of a second while it
                br.again(init=False)                      # believes in the grid - silence: it does not. Asked again (not ended:
                print("the FM-1 sends no light: asked for the grid again", file=sys.stderr)   # nothing here needs a restart)
            lib.tick(now)
            control.tick(now)
            keeper.tick(now)
            regista_tick(regista, now)                    # 0.44: a pattern read or sown that got no answer; 0.46.4: the frames' turn
            gone = watch.check(now)
            if gone:
                raise RuntimeError(gone)
            if (headless or synths) and now >= grid_check_at:   # 0.15: the Launchpads came: start again, with them
                grid_check_at = now + 1.0                  # (0.33: every second - it is /proc that is read, no ALSA client made)
                cur = device_clients()                     # 0.23.2: the ports are looked at only when ALSA's devices have
                if headless and grid_wait.due(now, cur):   # changed (a look every 3 s rebuilt RaspiMIDIHub's matrix every 3 s);
                    try:                                   # 0.33: and again after that, GridWait - one look was not enough
                        plan_ports(*look(), a.left, a.right, a.exclude, DEFAULT_PATTERN[a.model])
                        raise RuntimeError("two Launchpads are here now: again with the grid")
                    except SystemExit:
                        pass
                if cur is None or cur != clients_seen:
                    clients_seen = cur
                    synth_again = bool(synths) and cur is not None
            if synth_again and not keeper.job:             # a device came or went: a synth just plugged in is opened now,
                synth_again = False                        # not at the next snapshot in the music; one that went is let
                was = sorted(synth_ports.kept)             # go (once a KEEP that listens on them is through). The ports
                here = synth_ports.open_all(synths)        # that are still good are not touched: no look, no client
                if sorted(here) != was:
                    print("snapshot patches: ports open: %s" % (", ".join(here) or "none"))
    except KeyboardInterrupt:
        pass
    except Exception as e:                       # a Launchpad or the FM-1 went away: stop, so that a service restarts us
        print("bridge stopped: %s: %s" % (type(e).__name__, e), file=sys.stderr)
        rc = 1
    finally:
        if leave is not None:
            arm_way_out()                        # (Ctrl-C, an error: the same bound as a stop's)
        try:
            br.stop()
        except Exception:
            pass
        if garden is not None:
            try:
                garden.stop()                    # 0.43: the worker writes the humus and ends
            except Exception:
                pass
        if leave is not None:                    # 0.32.2: the program itself: the goodbye is on its way, and it is gone -
            time.sleep(GOODBYE_S)                # no port closed (the way out, above)
            leave(rc)
        close_inputs(opened)
        for p in lp_out + ([fm1_out] if fm1_out is not None else []):
            try:
                p.close()
            except Exception:
                pass
        synth_ports.drop()
    return rc


if __name__ == "__main__":
    program()
