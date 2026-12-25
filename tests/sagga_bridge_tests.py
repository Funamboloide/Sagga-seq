#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""Tests of tools/sagga_grid_bridge.py with fake ports (no MIDI hardware, no mido needed):
the translation both ways, batching, blink, keep-alive, left/right, and that the LED roles match the firmware.

    python3 tests/sagga_bridge_tests.py        (from the repository root)
"""
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sagga_grid_bridge as B   # noqa: E402

import tempfile                 # noqa: E402
# 0.33: nothing of the machine the tests run on - the bridge's state file is /run's on a Pi, the USB sockets are sysfs's
os.environ["SAGGA_GRID_STATE"] = os.path.join(tempfile.mkdtemp(), "sagga-grid.json")
os.environ["SAGGA_GIARDINO_STATE"] = os.path.join(tempfile.mkdtemp(), "sagga-giardino.json")   # (0.46.1: not the Pi's own in /run)
REAL_SOCKET = B.usb_socket
B.usb_socket = lambda client, sysfs=None: None

N = [0]
FAILS = []


def check(cond, what):
    N[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


class Rig:
    def __init__(self, model="mk3", swap=False):
        self.lp = {0: [], 1: []}
        self.fm = []
        self.b = B.Bridge(lambda i, m: self.lp[i].append(list(m)), lambda m: self.fm.append(list(m)), model=model, swap=swap)

    def specs(self, idx):
        """every LED spec of every SysEx sent to Launchpad idx (MK3 format): [(type, led, data...)]; a spec that
        is not 1 (flash, 2 data), 2 (pulse, 1 data) or 3 (RGB, 3 data) fails the test"""
        size = {1: 4, 2: 3, 3: 5}
        out = []
        for m in self.lp[idx]:
            if m[:7] == B.MK3.HEADER + [0x03]:
                assert m[-1] == 0xF7
                body = m[7:-1]
                i = 0
                while i < len(body):
                    out.append(tuple(body[i:i + size[body[i]]]))
                    i += size[body[i]]
        return out

    def leds(self, idx):
        """led index -> the last static rgb sent to Launchpad idx (MK3 format)"""
        return {s[1]: tuple(s[2:5]) for s in self.specs(idx) if s[0] == 3}


def t_roles_match_firmware():
    src = open(os.path.join(ROOT, "firmware/src/sagga_grid.c")).read()
    m = re.search(r"enum \{ GL_OFF = 0,(.*?)\};", src, re.S)
    body = re.sub(r"/\*.*?\*/", "", m.group(1), flags=re.S)                 # (0.12: a comment inside the enum)
    names = ["OFF"] + [x.strip()[3:] for x in body.replace("\n", " ").split(",") if x.strip()]
    check(names == B.ROLE_NAMES, "LED roles in the bridge are the GL_* of the firmware (%s)" % names)
    check(len(B.RGB) == 19 and all(len(c) == 3 and max(c) <= 127 for c in B.RGB), "19 colours, 0..127 (0.12: TAIL, TIE; 0.24: GHOST)")
    check(len(set(B.RGB)) == len(B.RGB), "no two roles of one colour (the red-green Launchpad finds a role by its colour)")
    check(all(n in B.MINI_RG for n in B.ROLE_NAMES), "the red-green Launchpad has every role")
    m = re.search(r"enum \{ GC_PLAY = 0, (.*?)GC_TRK0 = 8, GC_PAT0 = 16, GC_SCN0 = 24", src, re.S)
    check(len([x for x in m.group(1).split(",") if x.strip()]) == 7, "buttons 0-7 are the transport / view / shift ones")


def t_start_stop():
    r = Rig()
    r.b.start(0.0)
    check(r.fm == [[0xBF, 118, 127]], "start attaches (CC 118 = 127 on channel 16)")
    check(all(r.lp[i][0] == B.MK3.HEADER + [0x0E, 0x01, 0xF7] for i in (0, 1)), "both Launchpads go to programmer mode first")
    check(all(r.lp[i][:3] == B.MK3().init() and len(r.lp[i]) == 4 for i in (0, 1)),
          "then midigrid's reset (flash and pulse layers) and one blanking message, nothing else")
    leds = set(B.MK3().all_leds())
    check(len(leds) == 80 and 11 in leds and 88 in leds and 91 in leds and 98 in leds and 89 in leds and 19 in leds,
          "the 80 LEDs: 64 pads, 8 top, 8 side")
    for i in (0, 1):
        sp = r.specs(i)
        check({s[1] for s in sp if s[0] == 1} == leds and all(s[2:] == (0, 0) for s in sp if s[0] == 1),
              "flash layer of every LED cleared (%d)" % i)
        check({s[1] for s in sp if s[0] == 2} == leds and all(s[2:] == (0,) for s in sp if s[0] == 2),
              "pulse layer of every LED cleared (%d)" % i)
        check(r.leds(i) == {led: (0, 0, 0) for led in leds}, "and every LED dark (%d)" % i)
        check(all(len(m) <= 7 + 81 * 5 + 1 for m in r.lp[i]), "no message with more than 81 LED specs")
    r.b.fm1_in([0x9F, 0, 0]); r.b.tick(0.01)
    check(len(r.lp[0]) == 4 and len(r.lp[1]) == 4, "an LED that is off stays unsent after the blanking")
    r.b.tick(0.5)
    check(r.fm == [[0xBF, 118, 127]], "no keep-alive too early")
    r.b.tick(1.01)
    check(r.fm[-1] == [0xBF, 118, 64], "keep-alive after a second")
    r.b.tick(1.5); r.b.tick(2.02)
    check(r.fm[-1] == [0xBF, 118, 64] and len(r.fm) == 3, "and every second")
    r.b.stop()
    check(r.fm[-1] == [0xBF, 118, 0], "stop detaches")
    check(r.lp[0][-1] == B.MK3.HEADER + [0x0E, 0x00, 0xF7], "and puts the Launchpads back to live mode")
    check(all(v == (0, 0, 0) for v in r.leds(0).values()) and len(r.leds(0)) == 64 + 16, "and blanks their LEDs")


def t_pads_in():
    r = Rig()
    for lp, note, vel, want in ((0, 81, 100, [0x9F, 0, 100]), (1, 88, 90, [0x9F, 15, 90]), (0, 11, 64, [0x9F, 112, 64]),
                                (1, 18, 1, [0x9F, 127, 1]), (0, 44, 70, [0x9F, 3 + 4 * 16, 70]), (1, 55, 70, [0x9F, 8 + 4 + 3 * 16, 70])):
        r.fm.clear(); r.b.lp_in(lp, [0x90, note, vel])
        check(r.fm == [want], "LP%d note %d -> %s (%s)" % (lp, note, want, r.fm))
    r.fm.clear(); r.b.lp_in(0, [0x80, 81, 0]); r.b.lp_in(0, [0x90, 81, 0])
    check(r.fm == [[0x9F, 0, 0], [0x9F, 0, 0]], "release = velocity 0, whichever way the Launchpad says it")
    r.fm.clear()
    for junk in ([0x90, 19, 5], [0x90, 89, 5], [0x90, 90, 5], [0x90, 9, 5], [0xA0, 81, 5], [0xD0, 5], [0xF8]):
        r.b.lp_in(0, junk)
    check(r.fm == [], "side-column notes, out-of-range notes, pressure and clock are ignored")


def t_buttons_in():
    r = Rig()
    for lp, cc, val, want in ((0, 91, 127, [0xBE, 0, 127]), (0, 98, 0, [0xBE, 7, 0]), (1, 91, 127, [0xBE, 8, 127]),
                              (1, 98, 127, [0xBE, 15, 127]), (0, 89, 127, [0xBE, 16, 127]), (0, 19, 127, [0xBE, 23, 127]),
                              (1, 89, 127, [0xBE, 24, 127]), (1, 19, 127, [0xBE, 31, 127]), (0, 79, 40, [0xBE, 17, 0])):
        r.fm.clear(); r.b.lp_in(lp, [0xB0, cc, val])
        check(r.fm == [want], "LP%d CC %d -> %s (%s)" % (lp, cc, want, r.fm))
    r.fm.clear(); r.b.lp_in(0, [0xB0, 99, 127]); r.b.lp_in(0, [0xB0, 7, 127])
    check(r.fm == [], "the logo and unknown CCs are ignored")


def t_leds_out():
    r = Rig()
    on, blue = B.ROLE_NAMES.index("ON"), B.ROLE_NAMES.index("BLUE")
    for fm, lp, led in (([0x9F, 0, on], 0, 81), ([0x9F, 15, on], 1, 88), ([0x9F, 112, on], 0, 11), ([0x9F, 127, on], 1, 18),
                        ([0x9F, 8, on], 1, 81), ([0x9F, 7 + 16, on], 0, 78),
                        ([0xBE, 0, blue], 0, 91), ([0xBE, 7, blue], 0, 98), ([0xBE, 8, blue], 1, 91), ([0xBE, 15, blue], 1, 98),
                        ([0xBE, 16, blue], 0, 89), ([0xBE, 23, blue], 0, 19), ([0xBE, 24, blue], 1, 89), ([0xBE, 31, blue], 1, 19)):
        r2 = Rig()
        r2.b.fm1_in(fm); r2.b.tick(0.0)
        got = r2.leds(lp)
        want = B.RGB[fm[2]]
        check(got == {led: want}, "FM-1 %s -> Launchpad %d LED %d (%s)" % (fm, lp, led, got))
        check(not r2.lp[1 - lp], "and nothing on the other Launchpad")
    r.b.fm1_in([0x9F, 0, on]); r.b.tick(0.0); n = len(r.lp[0])
    r.b.fm1_in([0x9F, 0, on]); r.b.tick(0.01)
    check(len(r.lp[0]) == n, "an unchanged LED is not sent again")
    r.b.fm1_in([0x9F, 0, 0]); r.b.tick(0.02)
    check(r.leds(0)[81] == (0, 0, 0), "role 0 switches the LED off")
    r.b.fm1_in([0x9F, 0, 99]); r.b.tick(0.03)
    check(r.leds(0)[81] == B.RGB[2], "a role the bridge does not know (a newer firmware's) is DIM, not dark (0.23.2: what 0.12 meant) (%s)" % (r.leds(0)[81],))
    for junk in ([0x91, 0, 3], [0x9F, 8 * 16, 3], [0xBE, 32, 3], [0xBF, 118, 127], [0xF8]):
        r.b.fm1_in(junk)
    r.b.tick(0.04)


def t_batching():
    r = Rig()
    for y in range(8):
        for x in range(8):
            r.b.fm1_in([0x9F, y * 16 + x, 4])
    for j in range(8):
        r.b.fm1_in([0xBE, j, 3]); r.b.fm1_in([0xBE, 16 + j, 3])
    r.b.tick(0.0)
    check(len(r.leds(0)) == 80 and not r.lp[1], "80 LEDs of one Launchpad")
    check(len(r.lp[0]) == 1 and len(r.lp[0][0]) == 7 + 80 * 5 + 1, "...in one SysEx message")
    r.b.fm1_in([0x9F, 0, 2]); r.b.tick(0.1)
    # with 81 distinct changes the message is split
    r2 = Rig()
    items = [(i, (i % 100, 1, 2)) for i in range(11, 11 + 85)]
    msgs = r2.b.lp.leds(items)
    check(len(msgs) == 2 and all(m[0] == 0xF0 and m[-1] == 0xF7 for m in msgs) and all(b < 0x80 for m in msgs for b in m[1:-1]),
          "long LED lists are split, every byte is 7-bit")
    check(all(b < 0x80 for m in r.lp[0] for b in m[1:-1]), "all SysEx bytes are 7-bit")


def t_pump():
    """0.22: one turn of the loop takes what is waiting: a frame of the FM-1's lights (eight messages in one USB packet)
    is one SysEx for the Launchpad, not eight; a pad is handled at once; a flood ends at the limit (the ticks run)"""
    import queue
    import time
    r = Rig()
    q = queue.Queue()
    for i in range(8):
        q.put(("fm1", 0, "", [0x9F, i, 4]))
    n = B.pump(q, lambda it: r.b.fm1_in(it[3]), lambda: bool(r.b.dirty), idle=0.01)
    r.b.tick(0.0)
    check(n == 8 and len(r.lp[0]) == 1 and len(r.leds(0)) == 8, "eight lights waiting: one turn, one SysEx with the eight (%d handled, %d messages)" % (n, len(r.lp[0])))
    got = []
    q.put(("lp", 0, "x", [0x90, 11, 100]))
    check(B.pump(q, got.append, lambda: False, idle=0.01) == 1 and got[0][0] == "lp", "a pad pressed: handled in the turn it comes")
    t0 = time.monotonic()
    check(B.pump(q, got.append, lambda: False, idle=0.02) == 0 and time.monotonic() - t0 < 0.5, "nothing waiting: the turn ends by itself")
    for i in range(200):
        q.put(("fm1", 0, "", [0x9F, i % 64, 1 + i % 5]))
    check(B.pump(q, lambda it: r.b.fm1_in(it[3]), lambda: bool(r.b.dirty), idle=0.01) == 64 and q.qsize() == 136, "a flood: 64 a turn, the rest at the next")
    check(B.IDLE_S >= 0.01, "the idle turn is not a busy loop (%s s)" % B.IDLE_S)


def t_blink():
    r = Rig()
    r.b.start(0.0)
    pend = B.ROLE_PEND
    r.b.fm1_in([0x9F, 5, pend]); r.b.tick(0.01)
    led = 81 + 5
    check(r.leds(0)[led] == B.RGB[pend], "PEND starts lit")
    r.b.tick(0.3)
    check(r.leds(0)[led] == (0, 0, 0), "PEND blinks off after a quarter second")
    r.b.tick(0.6)
    check(r.leds(0)[led] == B.RGB[pend], "and on again")
    r.b.fm1_in([0x9F, 5, 3]); r.b.tick(0.61); r.b.tick(0.9); r.b.tick(1.2)
    check(r.leds(0)[led] == B.RGB[3], "a pad that stops being PEND stops blinking")


def t_swap_and_guard():
    r = Rig(swap=True)
    r.b.lp_in(0, [0x90, 81, 100]); r.b.lp_in(1, [0x90, 81, 100])
    check(r.fm == [[0x9F, 8, 100], [0x9F, 0, 100]], "--swap exchanges the halves on the way in (%s)" % r.fm)
    r.fm.clear(); r.b.lp_in(0, [0xB0, 91, 127])
    check(r.fm == [[0xBE, 8, 127]], "and for the buttons")
    r.b.fm1_in([0x9F, 0, 3]); r.b.tick(0)
    check(list(r.leds(1)) == [81] and not r.lp[0], "and on the way out")
    r = Rig()
    r.b.lp_in(0, [0x90, 81, 100], port="A", now=1.000)
    r.b.lp_in(0, [0x90, 81, 100], port="B", now=1.001)
    check(len(r.fm) == 1, "the same press on a Launchpad's second MIDI port is dropped")
    r.b.lp_in(0, [0x90, 81, 100], port="A", now=1.5)
    check(len(r.fm) == 2, "a real second press is not")


def t_mk2():
    r = Rig(model="mk2")
    r.b.start(0.0)
    check(all(r.lp[i][0] == [0x90, 81, 0] for i in (0, 1)), "MK2: no set-up message (midigrid sends none), straight to blanking LEDs")
    check(all(len(r.lp[i]) == 80 and all(len(m) == 3 and m[2] == 0 for m in r.lp[i]) for i in (0, 1)),
          "MK2: 80 blank LEDs, one 3-byte message each, nothing flashing")
    check(sum(1 for m in r.lp[0] if m[0] == 0xB0) == 8 and {m[1] for m in r.lp[0] if m[0] == 0xB0} == set(range(104, 112)),
          "MK2: the top row lights by CC 104..111")
    r.fm.clear()
    r.b.lp_in(0, [0xB0, 104, 127]); r.b.lp_in(1, [0x90, 89, 127]); r.b.lp_in(0, [0x90, 81, 50])
    check(r.fm == [[0xBE, 0, 127], [0xBE, 24, 127], [0x9F, 0, 50]], "MK2: top CC 104.., side notes, pads (%s)" % r.fm)
    r.lp[0].clear()
    r.b.fm1_in([0x9F, 0, B.ROLE_NAMES.index("PLAY")]); r.b.fm1_in([0xBE, 3, B.ROLE_NAMES.index("ON")])
    r.b.tick(0.01)
    check(r.lp[0] == [[0x90, 81, 5], [0xB0, 107, 22]], "MK2: PLAY is palette 5 (red), a button LED goes by CC (%s)" % r.lp[0])
    check(B.MK2.nearest((0, 0, 0)) == 0 and B.MK2.nearest(B.ROLE_RGB["FAINT"]) != 0, "MK2: only black is black")
    check(all(B.MK2.nearest(c) in B.MK2_PALETTE for c in B.RGB) and B.MK2.nearest(B.ROLE_RGB["BLUE"]) in (45, 46),
          "MK2: every role has a palette colour, blue is blue")
    r.b.stop()
    check(r.lp[0][-80:][0][2] == 0, "MK2: stop blanks")


def t_mini():
    """the first Launchpad Mini (red / green LEDs, the X-Y layout)"""
    r = Rig(model="mini")
    r.b.start(0.0)
    check(all(r.lp[i][:2] == [[0xB0, 0, 0], [0xB0, 0, 1]] for i in (0, 1)), "Mini: reset, then the X-Y layout")
    check(all(len(r.lp[i]) == 82 and all(m[2] == 12 for m in r.lp[i][2:]) for i in (0, 1)), "Mini: 80 LEDs blanked (velocity 12 = off)")
    r.fm.clear()
    r.b.lp_in(0, [0x90, 0, 127]); r.b.lp_in(0, [0x90, 8, 127]); r.b.lp_in(1, [0xB0, 104, 127]); r.b.lp_in(1, [0x90, 7 * 16 + 7, 0])
    r.b.lp_in(0, [0x80, 0x18, 0])
    check(r.fm == [[0x9F, 0, 127], [0xBE, 16, 127], [0xBE, 8, 127], [0x9F, 127, 0], [0xBE, 17, 0]],
          "Mini: pads, the side column (note y*16+8), the top row (CC 104..111) (%s)" % r.fm)
    r.lp[0].clear(); r.lp[1].clear()
    r.b.fm1_in([0x9F, 0, B.ROLE_NAMES.index("PLAY")]); r.b.fm1_in([0xBE, 3, B.ROLE_NAMES.index("ON")])
    r.b.fm1_in([0xBE, 24, B.ROLE_NAMES.index("ON")]); r.b.tick(0.01)
    check(r.lp == {0: [[0x90, 0, 15], [0xB0, 107, 60]], 1: [[0x90, 8, 60]]}, "Mini: PLAY is red, ON green, by velocity 16*g + r + 12 (%s)" % r.lp)
    check(all(0 <= B.Mini.velocity(c) - 12 < 64 for c in B.RGB), "Mini: every role has a red / green colour")
    r.b.stop()
    check(r.lp[0][-1] == [0xB0, 0, 0], "Mini: stop resets it")


def t_heal():
    r = Rig()
    r.b.start(0.0)
    r.b.fm1_in([0x9F, 0, 3]); r.b.fm1_in([0xBE, 8, 6]); r.b.tick(0.01)
    n = [len(r.lp[0]), len(r.lp[1])]
    r.b.tick(1.99)
    check([len(r.lp[0]), len(r.lp[1])] == n, "no repaint before two seconds")
    r.b.tick(2.01)
    check(len(r.lp[0]) == n[0] + 1 and len(r.lp[1]) == n[1] + 1, "after two seconds every LED that has a role is sent again")
    check(r.leds(0)[81] == B.RGB[3] and r.leds(1)[91] == B.RGB[6], "with its colour")
    r.b.tick(2.5)
    check(len(r.lp[0]) == n[0] + 1, "and then it is quiet again")
    r.b.tick(4.02)
    check(len(r.lp[0]) == n[0] + 2, "until the next round")
    r = Rig()
    r.b.heal_s = 0
    r.b.start(0.0); r.b.fm1_in([0x9F, 0, 3]); r.b.tick(0.01); n = len(r.lp[0])
    r.b.tick(10.0); r.b.tick(20.0)
    check(len(r.lp[0]) == n, "heal_s = 0 switches it off")


def t_ports():
    names = ["Midi Through:Midi Through Port-0 14:0", "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 MIDI In 32:1",
             "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 DAW In 32:0",
             "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 MIDI In 28:1", "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 DAW In 28:0",
             "M-VAVE FM-1:M-VAVE FM-1 MIDI 1 36:0"]
    g = B.split_ports(names, "Launchpad Mini", "DAW|DIN")
    check(len(g) == 2 and "28:1" in g[0][0] and "32:1" in g[1][0], "two Launchpads, ALSA client order, DAW ports left alone (%s)" % g)
    check(B.split_ports(names, "FM-1", None) == [[names[5]]], "the FM-1 by name")
    felucca = names + ["Felucca 2:Felucca 2 MIDI 1 40:0"]
    check(B.split_ports(felucca, B.FM1_PATTERN, None) == [[names[5]], [felucca[6]]] or B.split_ports(felucca, B.FM1_PATTERN, None) == [[felucca[6]], [names[5]]],
          "the default FM-1 pattern finds both the 'FM-1' and the 'Felucca 2' name")
    check(B.split_ports(names, B.FM1_PATTERN, None) == [[names[5]]] and not B.split_ports(names[:5], B.FM1_PATTERN, None),
          "and nothing that is a Launchpad")
    check(B.plan_ports(names, names) == [(names[3], names[3]), (names[1], names[1])], "plan: one port per Launchpad, the MIDI one")
    # ALSA names without 'DAW' in them: the two ports of one client are told apart by number, the second one wins
    bare = ["Launchpad Mini MK3:Launchpad Mini MK3 MIDI 1 20:0", "Launchpad Mini MK3:Launchpad Mini MK3 MIDI 2 20:1",
            "Launchpad Mini MK3:Launchpad Mini MK3 MIDI 1 24:0", "Launchpad Mini MK3:Launchpad Mini MK3 MIDI 2 24:1"]
    p = B.plan_ports(bare, bare)
    check(p == [(bare[1], bare[1]), (bare[3], bare[3])], "plan: the second USB MIDI interface when the names do not say (%s)" % p)
    check(B.plan_ports(bare, bare, left="20:", right="24:") == p, "plan: --left / --right by pattern")
    check(B.pick_port(["x 5:0", "x 5:2", "x 5:1"]) == "x 5:2" and B.pick_port(["name only"]) == "name only", "pick_port")
    for bad, why in ((dict(), "none present"), (dict(left="20:"), "only --left")):
        try:
            B.plan_ports([names[0]] if not bad else bare, [names[0]] if not bad else bare, **bad)
            check(False, "plan must refuse: " + why)
        except SystemExit as e:
            check(bool(str(e)), "plan refuses (%s): %s" % (why, e))
    try:
        B.plan_ports(bare[:2], bare[:2])
        check(False, "one Launchpad is not enough")
    except SystemExit as e:
        check("found 1" in str(e), "plan refuses a single Launchpad: %s" % e)
    try:
        B.plan_ports(bare, bare, left="20:", right="99:")
        check(False, "a pattern that matches nothing")
    except SystemExit as e:
        check("99:" in str(e), "plan names the pattern that matched nothing")


def t_portwatch():
    state = {20: "Launchpad Mini MK3", 24: "Launchpad Mini MK3", 36: "M-VAVE FM-1", 14: "Midi Through"}
    ports = ["Launchpad Mini MK3:Launchpad Mini MK3 MIDI 2 20:1", "Launchpad Mini MK3:Launchpad Mini MK3 MIDI 2 24:1", "M-VAVE FM-1:M-VAVE FM-1 MIDI 1 36:0"]
    w = B.PortWatch(ports, read=lambda: state)
    check(sorted(w.want) == [20, 24, 36], "it watches the three clients that are in use, not the others (%s)" % w.want)
    check(w.check(0.0) is None and w.check(0.5) is None and w.check(5.0) is None, "all there: quiet")
    del state[24]
    check(w.check(5.5) is None, "it looks once a second, not more often")
    msg = w.check(6.1)
    check(msg and "24" in msg and "gone" in msg, "a client that left is reported (%s)" % msg)
    state[24] = "Launchpad Mini MK3"
    check(w.check(7.2) is None, "and when it is back under the same number it is fine again")
    state[24] = "Something else"
    msg = w.check(8.3)
    check(msg and "24" in msg and "Something else" in msg, "a number taken by another device is reported (%s)" % msg)
    check(B.PortWatch(ports, read=lambda: None).check(100.0) is None, "without /proc (not Linux) it does nothing")
    check(B.PortWatch(["no numbers in this name"], read=lambda: state).check(100.0) is None, "and with names it cannot read")
    import tempfile
    sample = 'Client info\n  cur  clients : 4\n\nClient   0 : "System" [Kernel]\n  Port   0 : "Timer" (Rwe-)\nClient  20 : "Launchpad Mini MK3" [Kernel]\n  Port   0 : "Launchpad Mini MK3 MIDI 1" (RWe-)\n  Port   1 : "Launchpad Mini MK3 MIDI 2" (RWe-)\nClient 130 : "RtMidi Input Client" [User]\n'
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
        f.write(sample); f.flush()
        check(B.alsa_clients(f.name) == {0: "System", 20: "Launchpad Mini MK3", 130: "RtMidi Input Client"}, "/proc/asound/seq/clients is read (%s)" % B.alsa_clients(f.name))
    check(B.alsa_clients("/nonexistent/clients") is None, "a missing file is None")
    check(B.client_number("x MIDI 2 24:1") == 24 and B.client_number("no numbers") is None, "client_number")


def t_main():
    """main() wired to a fake mido: which ports it opens and uses, a clean stop, and the exit on a port error"""
    import contextlib
    import io
    import types
    import time as real_time

    lp = ["Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 DAW In 20:0", "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 MIDI In 20:1",
          "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 DAW In 24:0", "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 MIDI In 24:1"]
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"                     # what Felucca-based firmware calls itself
    names = lp + [fm]
    import tempfile
    dump = tempfile.mkdtemp()                                  # (0.33: the bridge keeps the grid's sides with the projects)

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    def run(fail_fm1_at, args=(), clients=None, stop_at=None, state=None):
        """stop_at: Ctrl-C when the fake clock gets there (0.33: a bridge with no grid sends the FM-1 no keep-alive to count)"""
        log, closed = [], []

        class Port:
            def __init__(self, name): self.name = name
            def send(self, m):
                log.append((self.name, m.bytes()))
                n = sum(1 for p, _ in log if p == fm)
                if self.name == fm and n == fail_fm1_at:
                    raise (KeyboardInterrupt() if fail_fm1_at == 3 else OSError("port gone"))
            def close(self): closed.append(self.name)

        first = {lp[1]: [[0x90, 81, 100]], fm: [[0x9F, 0, 3]]}      # waiting in the queue when the loop starts

        def open_input(name, callback=None, virtual=False):
            for b in first.get(name, []):
                callback(Msg(b))
            return Port(name)

        fake = types.SimpleNamespace(get_input_names=lambda: list(names), get_output_names=lambda: list(names),
                                     open_input=open_input, open_output=lambda name, virtual=False: Port(name), Message=Msg)
        clock = [0.0]

        def monotonic():
            clock[0] += 0.3
            if stop_at is not None and clock[0] >= stop_at and not stopped:
                stopped.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        stopped = []
        sys.modules["mido"] = fake
        real, real_clients, real_state = real_time.monotonic, B.alsa_clients, B.write_state
        real_time.monotonic = monotonic
        B.alsa_clients = (lambda *a, **k: clients(clock[0])) if clients else (lambda *a, **k: None)   # not the /proc of the machine the test runs on (clients: by the fake time)
        if state is not None:
            B.write_state = lambda st, path=None: state.append(dict(st))
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(list(args) + ["--dump-dir", dump])
        finally:
            real_time.monotonic = real
            B.alsa_clients = real_clients
            B.write_state = real_state
            del sys.modules["mido"]
        return rc, log, closed, out.getvalue(), err.getvalue()

    rc, log, closed, out, err = run(3)
    check(rc == 0, "Ctrl-C ends the bridge cleanly, FM-1 found by its Felucca name with the default pattern (%s)" % rc)
    check(log[0][0] == lp[1] and log[0][1] == B.MK3.HEADER + [0x0E, 0x01, 0xF7], "the first thing the left Launchpad gets is programmer mode")
    check(not any(p in (lp[0], lp[2]) for p, _ in log), "nothing is ever sent to a Launchpad's DAW port")
    check({p for p, _ in log} == {lp[1], lp[3], fm}, "only the three ports in use are written to")
    fm1 = [m for p, m in log if p == fm]
    check(fm1 == [[0xBF, 118, 127], [0x9F, 0, 100], [0xBF, 118, 64], [0xBF, 118, 0]],
          "FM-1 gets attach, the pad press from the queue, a keep-alive, and at the end detach (%s)" % fm1)
    history = []                                     # (led, rgb) in the order the left Launchpad was told
    for p, m in log:
        if p == lp[1] and m[:7] == B.MK3.HEADER + [0x03]:
            body, i = m[7:-1], 0
            while i < len(body):
                size = {1: 4, 2: 3, 3: 5}[body[i]]
                if body[i] == 3:
                    history.append((body[i + 1], tuple(body[i + 2:i + 5])))
                i += size
    check((81, B.RGB[3]) in history, "the FM-1's LED (pad 1 = ON) showed up on the left Launchpad")
    check([rgb for led, rgb in history if led == 81][-1] == (0, 0, 0), "and it was blanked again at the end")
    check(sorted(closed) == sorted([lp[1], lp[3], fm, lp[1], lp[3], fm]), "all six ports closed (%s)" % len(closed))
    check("left Launchpad" in out and "bridge running" in out, "it says which ports it chose")

    rc, log, closed, out, err = run(1)
    check(rc == 1 and "bridge stopped: OSError" in err, "a port error ends it with exit code 1, for the service to restart it (%s, %r)" % (rc, err))
    check(len(closed) == 6, "and closes the ports")

    # 0.15: no Launchpads: the bridge runs for the FM-1's side (the library, the editor's link); two plugged in: it ends,
    # for the service to start it again with them
    real_plan, calls = B.plan_ports, [0]

    def plan(*a, **k):
        calls[0] += 1
        if calls[0] < 3:
            raise SystemExit("found 0 Launchpad(s), need 2")
        return real_plan(*a, **k)
    B.plan_ports = plan
    try:
        rc, log, closed, out, err = run(99)
    finally:
        B.plan_ports = real_plan
    check(rc == 1 and "no grid" in err and "two Launchpads are here now" in err and calls[0] == 3, "no grid: it runs; the Launchpads come: it ends for a restart (%s %r)" % (rc, err))
    check(not [p for p, _ in log if p in lp] and closed == [fm, fm], "meanwhile only the FM-1's port is used (%s)" % sorted({p for p, _ in log}))
    check([m for p, m in log if p == fm] == [[0xBF, 118, 0]],
          "0.33: with no Launchpads the FM-1 is never told a grid is there - one detach, no attach, no keep-alive (0.15-0.32: "
          "GRID ATTACHED on its screen and not a pad lit) (%s)" % [m for p, m in log if p == fm])

    try:
        run(0, args=("--fm1", "NoSuchDevice"))
        check(False, "an --fm1 pattern that matches nothing")
    except SystemExit as e:
        check("NoSuchDevice" in str(e), "--fm1 that matches nothing is refused, naming the pattern")
    # a Launchpad is unplugged while the bridge runs: ALSA gives no error, the bridge must notice and end
    def clients(t):
        c = {20: "Launchpad Mini MK3", 24: "Launchpad Mini MK3", 36: "M-VAVE FM-1", 14: "Midi Through"}
        if t > 1.5:
            del c[24]
        return c
    rc, log, closed, out, err = run(0, clients=clients)
    check(rc == 1 and "ALSA client 24" in err and "is gone" in err, "an unplugged Launchpad ends the bridge with exit code 1 (%s, %r)" % (rc, err))
    check(len(closed) == 6, "and it closes the ports")

    try:                                         # (0.15: one Launchpad is no grid: the bridge runs without it, Ctrl-C at the 3rd FM-1 message)
        names.remove(lp[3]); names.remove(lp[2])
        rc, log, closed, out, err = run(99, stop_at=6.0)
        check(rc == 0 and "no grid (found 1" in err and not [p for p, _ in log if p in lp], "one Launchpad is not a grid: it runs without (%s %r)" % (rc, err))
        check([m for p, m in log if p == fm] == [[0xBF, 118, 0]], "... and tells the FM-1 there is none (%s)" % [m for p, m in log if p == fm])
    finally:
        names[:] = lp + [fm]


def t_quiet_wait():
    """0.23.2: the bridge makes no ALSA client while it waits - RaspiMIDIHub takes its whole matrix down and up again at
    every client that comes or goes. It waits for the FM-1 and for the Launchpads on /proc; and it watches its own
    connections (a device the kernel made again in less than a second)."""
    raw = {0: "System", 14: "Midi Through", 20: "Launchpad Mini MK3", 36: "Felucca 2", 128: "RaspiMIDIHub", 129: "RtMidiIn Client",
           130: "RtMidiOut Client", 131: "RtMidi Input Client", 132: "RtMidi Output Client"}
    check(B.device_clients(lambda: dict(raw)) == {0: "System", 14: "Midi Through", 20: "Launchpad Mini MK3", 36: "Felucca 2", 128: "RaspiMIDIHub"}
          and B.device_clients(lambda: None) is None, "the devices: ALSA's clients without RtMidi's own (the bridge's ports, a look at the names)")
    # wait_ports: a look only when the devices changed
    state = {"clients": {14: "Midi Through"}, "names": ["Midi Through:Midi Through Port-0 14:0"]}
    looks, sleeps, turns = [], [], [0]

    def read():
        turns[0] += 1
        if turns[0] == 4:                                       # an RtMidi client (another program's look): not a device
            c = dict(state["clients"]); c[129] = "RtMidiIn Client"
            return B.device_clients(lambda: c)
        if turns[0] == 6:                                       # a synth is plugged in: a device, not the FM-1
            state["clients"][40] = "MicroFreak"
            state["names"].append("MicroFreak:MicroFreak MIDI 1 40:0")
        if turns[0] == 11:                                      # the FM-1 comes
            state["clients"][36] = "Felucca 2"
            state["names"].append("Felucca 2:Felucca 2 MIDI 1 36:0")
        return B.device_clients(lambda: dict(state["clients"]))

    def look():
        looks.append(turns[0])
        return list(state["names"]), list(state["names"])
    have = lambda i, o: bool(B.split_ports(i, B.FM1_PATTERN, None) and B.split_ports(o, B.FM1_PATTERN, None))
    got = B.wait_ports(have, look, {14: "Midi Through"}, read=read, sleep=sleeps.append, every=1.0, settle=0.5)
    check(len(looks) == 2 and have(got[0], got[1]) and got[2] == {14: "Midi Through", 40: "MicroFreak", 36: "Felucca 2"},
          "waiting for the FM-1: the ports are looked at twice in all - when the synth came, when the FM-1 came - never in between (%s looks, at reads %s)" % (len(looks), looks))
    check(sleeps.count(0.5) == 2 and sleeps.count(1.0) >= 8, "a read of /proc every second, half a second for a device to settle before a look (%s)" % sleeps[:6])
    got = B.wait_ports(lambda i, o: True, lambda: (["x"], ["y"]), None, read=lambda: None, sleep=lambda s: None, every=0, settle=0)
    check(got[:2] == (["x"], ["y"]), "no /proc: a look every turn, as before")
    # ALSA's connections as /proc shows them
    import tempfile
    sample = ('Client info\n  cur  clients : 6\n  peak clients : 9\n  max  clients : 192\n\n'
              'Client   0 : "System" [Kernel Legacy]\n  Port   0 : "Timer" (Rwe-) [In/Out]\n  Port   1 : "Announce" (R-e-) [In/Out]\n    Connecting To: 128:1\n'
              'Client  20 : "Launchpad Mini" [Kernel Legacy]\n  Port   0 : "Launchpad Mini MIDI 1" (RWeX) [In/Out]\n    Connecting To: 129:0[r:0]\n    Connected From: 130:0\n'
              'Client  36 : "Felucca 2" [Kernel Legacy]\n  Port   0 : "Felucca 2 MIDI 1" (RWeX) [In/Out]\n    Connecting To: 128:0, 140:0\n'
              '  Port   1 : "Felucca 2 MIDI 2" (RWeX) [In/Out]\n    Connecting To: 131:0[r:1], 128:0[ex]\n    Connected From: 132:0, 128:3\n'
              'Client 128 : "RaspiMIDIHub" [User Legacy]\n  Port   0 : "monitor" (-We-) [In]\n    Connected From: 36:0, 36:1\n  Input pool :\n    Pool size          : 2000\n'
              'Client 131 : "RtMidiIn Client" [User Legacy]\n  Port   0 : "RtMidi input" (-We-) [In]\n    Connected From: 36:1\n')
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
        f.write(sample); f.flush()
        to, frm = B.alsa_links(f.name)
    check(to.get((36, 1)) == {(131, 0), (128, 0)} and frm.get((36, 1)) == {(132, 0), (128, 3)} and to.get((20, 0)) == {(129, 0)} and frm.get((20, 0)) == {(130, 0)}
          and to.get((36, 0)) == {(128, 0), (140, 0)} and (36, 0) not in frm and to.get((0, 1)) == {(128, 1)},
          "/proc/asound/seq/clients: who each port sends to and hears, the [r:0] and [ex] marks left out (%s)" % sorted(to.items()))
    check(B.alsa_links("/nonexistent/clients") is None, "a missing file is None")
    # PortWatch: the bridge's own connections
    clients = {20: "Launchpad Mini", 36: "Felucca 2", 128: "RaspiMIDIHub", 129: "RtMidiIn Client", 130: "RtMidiOut Client", 131: "RtMidiIn Client", 132: "RtMidiOut Client"}
    links = [dict((k, set(v)) for k, v in to.items()), dict((k, set(v)) for k, v in frm.items())]
    ports = ["Launchpad Mini:Launchpad Mini MIDI 1 20:0", "Felucca 2:Felucca 2 MIDI 2 36:1"]
    w = B.PortWatch(ports, read=lambda: clients, links=lambda: tuple(links), mine={129, 130, 131, 132})
    check(sorted(w.armed) == [(0, 20, 0), (0, 36, 1), (1, 20, 0), (1, 36, 1)], "the four connections of the bridge's own are watched (%s)" % sorted(w.armed))
    check(w.check(0.0) is None and w.check(1.1) is None, "all there: quiet")
    links[0][(128, 9)] = {(20, 0)}                              # RaspiMIDIHub rebuilding its matrix: not the bridge's business
    links[0][(36, 0)] = set()
    check(w.check(2.2) is None, "RaspiMIDIHub's own connections come and go: nothing said")
    links[0][(36, 1)] = {(128, 0)}                              # the FM-1 made again by the kernel: same number, same name, the bridge's connections gone
    links[1][(36, 1)] = {(128, 3)}
    msg = w.check(3.3)
    check(msg and "36:1" in msg and "Felucca 2" in msg and "made again" in msg, "the FM-1 made again in less than a second (same client, same name): the bridge's connection is gone, said (%s)" % msg)
    links[0][(36, 1)], links[1][(36, 1)] = {(131, 0), (128, 0)}, {(132, 0)}
    links[1][(20, 0)] = set()
    msg = w.check(4.4)
    check(msg and "to ALSA port 20:0" in msg, "a Launchpad's light road gone: said (%s)" % msg)
    w = B.PortWatch(ports, read=lambda: clients, links=lambda: tuple(links), mine=set())
    check(not w.armed and w.check(9.0) is None, "the bridge's clients not known (no /proc at the start, a mido that makes none): only the devices are watched")
    w = B.PortWatch(ports, read=lambda: clients, links=lambda: None, mine={131})
    check(not w.armed and w.check(9.0) is None, "connections that cannot be read: only the devices are watched")
    w = B.PortWatch(ports, read=lambda: clients, links=lambda: ({}, {}), mine={131, 132})
    check(not w.armed, "connections /proc does not show at the start are never asked for later (no restart for a file read wrong)")
    # main(): no FM-1 at the start - it waits (it ended, and the service started it again every two seconds); no Launchpads -
    # the ports are looked at again only when a device comes
    import contextlib
    import io
    import types
    import time as real_time
    lp = ["Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 MIDI In 20:1", "Launchpad Mini MK3:Launchpad Mini MK3 LPMiniMK3 MIDI In 24:1"]
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    dump = tempfile.mkdtemp()

    def run_main(world, stop_at, stop_time=None):
        """world(reads of /proc so far, fake time) -> (ALSA clients, port names); Ctrl-C at the FM-1's stop_at-th message
        (stop_time: or when the fake clock gets there - 0.33: a bridge with no grid sends the FM-1 no keep-alive to count)"""
        log, looks, reads, clock, stopped = [], [0], [0], [0.0], []

        class Port:
            def __init__(self, name): self.name = name
            def send(self, m):
                log.append((self.name, m.bytes()))
                if self.name == fm and sum(1 for q, _ in log if q == fm) == stop_at:
                    raise KeyboardInterrupt()
            def close(self): pass

        def names():
            looks[0] += 1
            return list(world(reads[0], clock[0])[1])

        def clients(*a, **k):
            reads[0] += 1
            return dict(world(reads[0], clock[0])[0])

        def monotonic():
            clock[0] += 0.3
            if stop_time is not None and clock[0] >= stop_time and not stopped:
                stopped.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        fake = types.SimpleNamespace(get_input_names=names, get_output_names=lambda: list(world(reads[0], clock[0])[1]),
                                     open_input=lambda name, callback=None, virtual=False: Port(name),
                                     open_output=lambda name, virtual=False: Port(name), Message=Msg)
        sys.modules["mido"] = fake
        keep = (real_time.monotonic, B.alsa_clients, B.WAIT_EVERY_S, B.WAIT_SETTLE_S)
        real_time.monotonic, B.alsa_clients, B.WAIT_EVERY_S, B.WAIT_SETTLE_S = monotonic, clients, 0.0, 0.0
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--dump-dir", dump])
        finally:
            real_time.monotonic, B.alsa_clients, B.WAIT_EVERY_S, B.WAIT_SETTLE_S = keep
            del sys.modules["mido"]
        return rc, log, looks[0], reads[0], err.getvalue()

    base = {14: "Midi Through", 20: "Launchpad Mini MK3", 24: "Launchpad Mini MK3"}

    def fm1_later(n, t):
        if n < 40:
            return base, lp
        return {**base, 36: "Felucca 2"}, lp + [fm]
    rc, log, looks, reads, err = run_main(fm1_later, 3)
    check(rc == 0 and "the bridge waits for it" in err and looks == 2 and reads >= 40,
          "no FM-1: the bridge waits on /proc (%d reads) and looks at the ports twice in all - at the start, when the FM-1 came (%d looks; rc %s)" % (reads, looks, rc))
    check([m for q, m in log if q == fm][:1] == [[0xBF, 118, 127]] and {q for q, _ in log} == set(lp + [fm]), "then it runs with the grid: the FM-1 gets its attach (%s)" % sorted({q for q, _ in log}))

    # 0.25: the FM-1 while a firmware is being installed is another USB device, "Felucca Update" (its update loader), on
    # the client number the FM-1 had. It is NOT the FM-1: the bridge waits (0.24 attached to it: an attach and a
    # keep-alive a second on the port the firmware goes through - seen in a log of a real install)
    upd = "Felucca Update:Felucca Update MIDI 1 36:0"

    def updating(n, t):
        if n < 40:
            return {**base, 36: "Felucca Update"}, lp + [upd]
        return {**base, 36: "Felucca 2"}, lp + [fm]
    rc, log, looks, reads, err = run_main(updating, 3)
    check(rc == 0 and "the bridge waits for it" in err and not [m for q, m in log if q == upd],
          "the FM-1 in update mode is not the FM-1: nothing is sent to it, the bridge waits (%s; %d messages to it)" % (
              err.strip().splitlines()[0][:40] if err.strip() else "", len([m for q, m in log if q == upd])))
    check([m for q, m in log if q == fm][:1] == [[0xBF, 118, 127]] and reads >= 40,
          "... and when the FM-1 is back with its firmware it gets its attach (%d reads)" % reads)
    check(B.fm1_ports([upd, fm], B.FM1_PATTERN) == [[fm]] and not B.fm1_ports([upd], B.FM1_PATTERN) and B.split_ports([upd], B.FM1_PATTERN, None),
          "fm1_ports: the loader's port is left out (the bare pattern still matches it: a synth's port it is not either)")

    def no_grid(n, t):
        return {14: "Midi Through", 36: "Felucca 2"}, [fm]
    rc, log, looks, reads, err = run_main(no_grid, 99, stop_time=12.0)   # (twelve fake seconds)
    check(rc == 0 and "no grid" in err and looks == 1 and reads > 4,
          "no Launchpads, nothing changing: the ports are looked at once, at the start - not every 3 s (%d looks in %d reads of /proc)" % (looks, reads))
    check([m for q, m in log if q == fm] == [[0xBF, 118, 0]], "... and the FM-1 is told there is no grid, once (0.33) (%s)" % [m for q, m in log if q == fm])

    def grid_later(n, t):
        if t < 8.0:
            return {14: "Midi Through", 36: "Felucca 2"}, [fm]
        if t < 16.0:                                            # a synth first: a look, no grid yet
            return {14: "Midi Through", 36: "Felucca 2", 40: "MicroFreak"}, [fm, "MicroFreak:MicroFreak MIDI 1 40:0"]
        return {14: "Midi Through", 36: "Felucca 2", 40: "MicroFreak", 20: "Launchpad Mini MK3", 24: "Launchpad Mini MK3"}, [fm, "MicroFreak:MicroFreak MIDI 1 40:0"] + lp
    rc, log, looks, reads, err = run_main(grid_later, 99)
    check(rc == 1 and "two Launchpads are here now" in err and looks == 3,
          "a synth comes: one look; the Launchpads come: one look, and the bridge ends for a restart with them (%d looks; %r)" % (looks, err[-90:]))
    # stopped by the service (systemctl stop: the banco does it, a shutdown): the Launchpads dark, the FM-1 told - as Ctrl-C
    import signal
    import threading

    def all_there(n, t):
        return {**base, 36: "Felucca 2"}, lp + [fm]
    before = signal.getsignal(signal.SIGTERM)

    def stopper():                                              # (once main() has its own handler, a moment in its loop)
        t0 = real_time.time()
        while signal.getsignal(signal.SIGTERM) is before and real_time.time() - t0 < 20.0:
            real_time.sleep(0.01)
        real_time.sleep(0.3)
        os.kill(os.getpid(), signal.SIGTERM)
    threading.Thread(target=stopper, daemon=True).start()
    try:
        rc, log, looks, reads, err = run_main(all_there, 10 ** 9)
    finally:
        signal.signal(signal.SIGTERM, before)
    last = {q: [m for qq, m in log if qq == q][-1] for q in lp + [fm]}
    check(rc == 0 and last[fm] == [0xBF, 118, 0] and all(last[q] == B.MK3.HEADER + [0x0E, 0x00, 0xF7] for q in lp) and "bridge stopped" not in err,
          "SIGTERM: the bridge ends as with Ctrl-C - the FM-1 gets the detach, the Launchpads are blanked and back in live mode (rc %s, %s)" % (rc, last[fm]))
    blank = [m for q, m in log if q == lp[0] and m[:7] == B.MK3.HEADER + [0x03]][-1]
    check(len(blank) > 100 and all(v == 0 for i in range(7, len(blank) - 1, 5) for v in blank[i + 2:i + 5]), "... every light of a Launchpad off before it goes (%d bytes)" % len(blank))


def t_synth_ports():
    """0.23.2: the snapshot patches' synth ports are opened once and kept - a port opened or closed at every snapshot
    was an ALSA client that came and went in the music (RaspiMIDIHub takes its matrix down and up again at each)."""
    import contextlib
    import io
    import json
    import tempfile
    import types
    import time as real_time
    check(B.links_touch(({(36, 1): {(131, 0)}}, {}), {131}) and B.links_touch(({}, {(131, 0): {(36, 1)}}), {131})
          and not B.links_touch(({(36, 1): {(128, 0)}}, {(128, 3): {(36, 1)}}), {131}) and not B.links_touch(({}, {}), {131}),
          "a client is in ALSA's connections when it is at either end of one")

    class World:
        """a fake ALSA: the synth ports there, the clients (a port opened makes one), the connections of those"""
        def __init__(self, proc=True):
            self.names, self.proc = ["MicroFreak:MicroFreak MIDI 1 40:0", "Felucca 2:Felucca 2 MIDI 2 36:1"], proc
            self.looks, self.opened, self.closed, self.sent, self.cb, self.next, self.live = 0, [], [], [], {}, 140, {}

        def look(self):
            self.looks += 1
            return list(self.names), list(self.names)

        def _port(self, name):
            if name not in self.names:
                raise IOError("no such port")
            cid, self.next = self.next, self.next + 1
            self.opened.append(name)
            self.live[cid] = name
            return cid

        def open_out(self, name):
            cid = self._port(name)
            return (lambda m: self.sent.append((cid, list(m)))), (lambda: (self.closed.append(cid), self.live.pop(cid, None)))

        def open_in(self, name, on_bytes):
            cid = self._port(name)
            self.cb[cid] = on_bytes
            return lambda: (self.closed.append(cid), self.live.pop(cid, None))

        def clients(self):
            if not self.proc:
                return None
            out = {40: "MicroFreak", 36: "Felucca 2"}
            out.update({c: "RtMidiOut Client" for c in self.live})
            return out

        def links(self):
            return ({(c, 0): {(40, 0)} for c in self.live}, {}) if self.proc else None
    got = []
    w = World()
    sp = B.SynthPorts(w.look, w.open_out, w.open_in, B.FM1_PATTERN, lambda nm, raw: got.append((nm, raw)), clients=w.clients, links=w.links)
    a = sp.open("MicroFreak", "MF")
    check(a is not None and w.looks == 1 and w.opened == [w.names[0]] * 2, "a synth's port opened: one look, its output and its input (%s)" % w.opened)
    a[0]([0xF0, 1, 0xF7]); a[1]()
    b = sp.open("MicroFreak", "MF"); b[0]([0xF0, 2, 0xF7]); b[1]()
    c = sp.open("MicroFreak", "MF"); c[0]([0xF0, 3, 0xF7]); c[1]()
    check(w.looks == 1 and len(w.opened) == 2 and not w.closed and [m for _, m in w.sent] == [[0xF0, 1, 0xF7], [0xF0, 2, 0xF7], [0xF0, 3, 0xF7]],
          "asked for again and again (a snapshot, another): no look, nothing opened, nothing closed - the same port carries them (%d looks, %d opened, %d closed)"
          % (w.looks, len(w.opened), len(w.closed)))
    cid_in = [k for k in w.cb][0]
    w.cb[cid_in]([0xF0, 0x41, 0xF7]); w.cb[cid_in]([0xF8]); w.cb[cid_in]([0x90, 60, 100]); w.cb[cid_in]([])
    check(got == [("MF", [0xF0, 0x41, 0xF7])], "the kept input hands on the synth's SysEx only - not its clock or its notes (%s)" % got)
    check(sp.open("Nothing here", "Absent") is None and "Absent" not in sp.kept and w.looks == 2, "a synth that is not there: None, nothing kept")
    check(sp.open("Felucca", "FM") is None, "the FM-1's own port is never a synth's")
    # the synth unplugged and back under the same number: ALSA no longer shows the kept port's connections
    old = dict(w.live)
    w.live.clear()                                              # (the kernel dropped them; the port objects are still held)
    looks0 = w.looks
    d2 = sp.open("MicroFreak", "MF")
    check(d2 is not None and w.looks == looks0 + 1 and len(w.opened) == 4 and sorted(w.closed) == sorted(old),
          "a kept port whose connections are gone: closed, and opened again when it is asked for (%d opened, closed %s)" % (len(w.opened), w.closed))
    d2[0]([0xF0, 9, 0xF7])
    check(w.sent[-1][1] == [0xF0, 9, 0xF7] and w.sent[-1][0] not in old, "... and the patch goes out of the new one")
    # open_all / drop: what main() does at its start and when a device comes or goes
    sp.drop()
    check(not sp.kept and not w.live, "drop: every kept port closed")
    two = [dict(name="MF", port="MicroFreak"), dict(name="TD3", port="TD-3")]
    looks0 = w.looks
    here = sp.open_all(two)
    check(here == ["MF"] and list(sp.kept) == ["MF"] and w.looks == looks0 + 1, "open_all: the synths that are there, one look for all of them (%s)" % here)
    opened0, closed0 = len(w.opened), len(w.closed)
    w.names.append("TD-3:TD-3 MIDI 1 44:0")                     # another synth plugged in: a device came
    here = sp.open_all(two)
    check(here == ["MF", "TD3"] and w.looks == looks0 + 2 and len(w.opened) == opened0 + 2 and len(w.closed) == closed0,
          "a device came: the synth not open yet is opened; the port that was good is not touched (%s, %d opened, %d closed)" % (here, len(w.opened) - opened0, len(w.closed) - closed0))
    here = sp.open_all(two)
    check(here == ["MF", "TD3"] and w.looks == looks0 + 2 and len(w.opened) == opened0 + 2, "a device came and every synth's port is open: no look, nothing opened")
    td = [c for c, nm in w.live.items() if nm.startswith("TD-3")]
    for c in td:
        del w.live[c]                                           # the TD-3 unplugged: its connections gone
    w.names.pop()
    here = sp.open_all(two)
    check(here == ["MF"] and sorted(w.closed[closed0:]) == sorted(td) and w.looks == looks0 + 3,
          "a synth went: its kept port is closed, it is looked for (not there); the other stays (%s)" % here)
    # an input that cannot be opened: the output opened before it is closed, nothing kept
    w2 = World()
    def bad_in(name, on_bytes):
        raise IOError("busy")
    sp2 = B.SynthPorts(w2.look, w2.open_out, bad_in, B.FM1_PATTERN, lambda nm, raw: None, clients=w2.clients, links=w2.links)
    check(sp2.open("MicroFreak", "MF") is None and not sp2.kept and not w2.live and len(w2.closed) == 1, "a port that fails to open: None, what was opened is closed")
    # not a Pi (no /proc to watch a kept port with): opened and closed each time, as before
    w3 = World(proc=False)
    sp3 = B.SynthPorts(w3.look, w3.open_out, w3.open_in, B.FM1_PATTERN, lambda nm, raw: None, clients=w3.clients, links=w3.links)
    for k in range(2):
        e = sp3.open("MicroFreak", "MF"); e[0]([0xF0, k, 0xF7]); e[1]()
    check(w3.looks == 2 and len(w3.opened) == 4 and len(w3.closed) == 4 and not sp3.kept and sp3.open_all([dict(name="MF", port="MicroFreak")]) == [],
          "no /proc: nothing kept - a look, the ports opened and closed, every time (%d looks, %d closed)" % (w3.looks, len(w3.closed)))
    # the PatchKeeper on kept ports: KEEP listens and its finish closes nothing; PLAY after PLAY, not a look
    d = tempfile.mkdtemp()
    w4 = World()
    to_fm1 = []
    wr = lambda folder: B.BootWriter(folder, run=lambda cmd: None, mounts=lambda: [("/", ["rw"])])
    synths = [dict(name="MF", port="MicroFreak", request=[0xF0, 0x7E, 0xF7], wait=3.0)]
    holder = {}
    sp4 = B.SynthPorts(w4.look, w4.open_out, w4.open_in, B.FM1_PATTERN, lambda nm, raw: holder["k"].synth_in(nm, raw), clients=w4.clients, links=w4.links)
    k = holder["k"] = B.PatchKeeper(d, synths, to_fm1.append, sp4.open, writer=wr, log=lambda x: None)
    sp4.open_all(synths)
    looks0, opened0 = w4.looks, len(w4.opened)
    pid = 0x00ABCDEF
    k.fm1_sysex(B.SX_HEAD + [0x41, 0] + B.put7(pid, 5) + [1, 0xF7], 10.0)
    check([m for _, m in w4.sent] == [[0xF0, 0x7E, 0xF7]], "KEEP: the request goes out of the kept port")
    w4.cb[[c for c in w4.cb][0]]([0xF0, 0x00, 0x20, 0x6B, 0x55, 0xF7])   # the synth answers
    k.tick(14.0)
    check(to_fm1 == [B.SX_HEAD + [0x42, 0, 1, 0xF7]] and not w4.closed, "its answer is kept; the KEEP's end closes no port (%s, closed %s)" % (to_fm1, w4.closed))
    for n in range(3):
        k.fm1_sysex(B.SX_HEAD + [0x40, 0] + B.put7(pid, 5) + [1, 0xF7], 20.0 + n)
    check([m for _, m in w4.sent][1:] == [[0xF0, 0x00, 0x20, 0x6B, 0x55, 0xF7]] * 3 and w4.looks == looks0 and len(w4.opened) == opened0 and not w4.closed,
          "the snapshot back three times while playing: the patch sent three times, no look, no port opened or closed (%d looks, %d opened)" % (w4.looks - looks0, len(w4.opened) - opened0))
    # main(): with a patches.json the synth's port is opened at the start, and again when a device comes - no look in between
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"
    mf = "MicroFreak:MicroFreak MIDI 1 40:0"
    cfg = os.path.join(d, "patches.json")
    json.dump({"synths": [{"name": "MF", "port": "MicroFreak"}]}, open(cfg, "w"))
    sdir = os.path.join(d, "patches", "%08x" % pid, "s1")
    os.makedirs(sdir, exist_ok=True)
    open(os.path.join(sdir, "MF.syx"), "wb").write(bytes([0xF0, 0x00, 0x20, 0x6B, 0x66, 0xF7]))

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    def run_main(world, stop_at, plays):
        """world(fake time) -> (ALSA devices, port names); a PLAY of snapshot 1 from the FM-1 at each of the fake
        seconds `plays`; Ctrl-C at fake second stop_at (0.33: by the clock - a bridge with no Launchpads sends the FM-1
        no keep-alive any more, and these were counted)"""
        log, looks, opened, clock, cbs, todo, stopped = [], [0], [], [0.0], {}, sorted(plays), []

        class Port:
            def __init__(self, name, callback=None):
                self.name = name
                opened.append(name)
                if callback is not None:
                    cbs[name] = callback
            def send(self, m):
                log.append((self.name, m.bytes(), looks[0]))
            def close(self): pass

        def names():
            looks[0] += 1
            return list(world(clock[0])[1])

        def monotonic():
            clock[0] += 0.3
            while todo and clock[0] >= todo[0] and fm in cbs:
                todo.pop(0)
                cbs[fm](Msg(B.SX_HEAD + [0x40, 0] + B.put7(pid, 5) + [1, 0xF7]))
            if clock[0] >= stop_at and not stopped:
                stopped.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        fake = types.SimpleNamespace(get_input_names=names, get_output_names=lambda: list(world(clock[0])[1]),
                                     open_input=lambda name, callback=None, virtual=False: Port(name, callback),
                                     open_output=lambda name, virtual=False: Port(name), Message=Msg)
        sys.modules["mido"] = fake
        keep = (real_time.monotonic, B.alsa_clients, B.alsa_links)
        real_time.monotonic, B.alsa_clients, B.alsa_links = monotonic, (lambda *a, **k: dict(world(clock[0])[0])), (lambda *a, **k: None)
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--dump-dir", d, "--patches", cfg])
        finally:
            real_time.monotonic, B.alsa_clients, B.alsa_links = keep
            del sys.modules["mido"]
        return rc, log, looks[0], opened, out.getvalue(), err.getvalue()

    rc, log, looks, opened, out, err = run_main(lambda t: ({14: "Midi Through", 36: "Felucca 2", 40: "MicroFreak"}, [fm, mf]), 14, {3, 6, 9})
    patches = [(m, lk) for q, m, lk in log if q == mf]
    check(rc == 0 and "snapshot patches: MF (ports open: MF)" in out and [m for m, _ in patches] == [[0xF0, 0x00, 0x20, 0x6B, 0x66, 0xF7]] * 3,
          "main() with a patches.json: the synth's port opened at the start, the snapshot's patch sent at each of three PLAYs (%s; %r)" % (len(patches), err[-120:]))
    check(looks == 2 and opened.count(mf) == 2 and all(lk == 2 for _, lk in patches),
          "... two looks at the ports in all (the bridge's start, the synth's port), none at a PLAY; the synth's port opened once (%d looks, %s)" % (looks, opened))

    def synth_later(t):
        if t < 9.0:
            return {14: "Midi Through", 36: "Felucca 2"}, [fm]
        return {14: "Midi Through", 36: "Felucca 2", 40: "MicroFreak"}, [fm, mf]
    rc, log, looks, opened, out, err = run_main(synth_later, 30, {25, 27})
    patches = [(m, lk) for q, m, lk in log if q == mf]
    check(rc == 0 and "snapshot patches: MF (ports open: none)" in out and "snapshot patches: ports open: MF" in out and len(patches) == 2,
          "a synth plugged in later: its port is opened when it comes (said), and the patches go (%d; %r)" % (len(patches), out[-160:]))
    check(len({lk for _, lk in patches}) == 1 and opened.count(mf) == 2,
          "... opened then, once - not at the snapshots (%s looks at the two PLAYs, %s)" % ([lk for _, lk in patches], opened))


def t_end_to_end():
    """Launchpad presses -> bridge -> the real firmware (host simulator) -> its LED messages -> bridge -> Launchpad LEDs"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    r = Rig()
    presses = [(300, 0, [0x90, 81, 100]), (360, 0, [0x90, 81, 0]),          # left Launchpad, top-left pad: step 1
               (500, 1, [0x90, 88, 90]), (560, 1, [0x80, 88, 0]),           # right Launchpad, top-right pad: step 16
               (1000, 0, [0xB0, 91, 127]), (1040, 0, [0xB0, 91, 0])]        # top button 1: PLAY
    script = S.Script()
    r.b.start(0.0)
    for m in r.fm:
        script.raw(100, "attach")
    for t, lp, msg in presses:
        r.fm.clear()
        r.b.lp_in(lp, msg)
        for st, d1, d2 in r.fm:
            if st == 0x9F:
                script.at(t, "pad", d1 & 15, d1 >> 4, d2)
            elif st == 0xBE:
                script.at(t, "ctl", d1, d2)
    S.build()
    try:
        log = S.run(script, 1700)
    finally:
        os.remove(S.BIN)
    r2 = Rig()
    for t, st, d1, d2 in log.msgs:
        if st in (0x9F, 0xBE):
            r2.b.fm1_in([st, d1, d2])
    r2.b.tick(0.0)
    names = {v: k for k, v in enumerate(B.ROLE_NAMES)}
    check(r2.leds(0)[81] == B.RGB[names["ON"]], "step 1 is green on the left Launchpad (%s)" % (r2.leds(0).get(81),))
    check(r2.leds(1)[88] == B.RGB[names["CURSOR"]], "step 16, the cursor, is amber on the right Launchpad (%s)" % (r2.leds(1).get(88),))
    check(r2.leds(0)[91] == B.RGB[names["ON"]], "the PLAY button lights up after the press that started the transport")
    check(len(log.clock()) > 20, "the press on the Launchpad did start the transport")
    check(len(r2.leds(0)) >= 80 and len(r2.leds(1)) >= 80, "both Launchpads got a full repaint")


# ----------------------------------------------------------------------------------------------- project dumps
class FakeFM1:
    """the FM-1's side of an import, as firmware/src/sagga_store.c does it (to test the sender without hardware)"""

    def __init__(self, playing=False, lose=(), damage=()):
        self.img, self.on, self.next, self.count, self.got = bytearray(0x8000), False, 0, 0, 0
        self.playing, self.lose, self.damage, self.replies, self.project = playing, set(lose), set(damage), [], None
        # 0.36: the patterns while it plays (firmware/src/sagga_link.c): what each track plays, the TAPE tracks, the
        # patterns taken, a launch; pieces whose answer is lost / that arrive damaged, once each
        self.play, self.tape, self.pats, self.went = {}, set(), {}, []
        self.lp, self.fin, self.buf, self.lp_lose, self.lp_damage, self.lp_n = None, None, bytearray(), set(), set(), 0

    def status(self, code, idx):
        self.replies.append(B.SX_HEAD + [B.SX_STATUS, code] + B.put7(idx, 2) + [0xF7])

    def rx(self, msg):
        cmd, body = B.sx_cmd(msg), msg[5:-1]
        if cmd == B.SX_DATA:
            idx, cnt = B.get7(body[0:2]), B.get7(body[2:4])
            if idx in self.damage:
                self.damage.discard(idx)
                return self.status(2, idx)
            if idx == 0 and self.playing:
                return self.status(1, idx)
            if self.on and idx and idx + 1 == self.next and cnt == self.count:
                return self.status(0, idx)
            if idx == 0:
                self.on, self.next, self.count = True, 0, cnt
            if not self.on or idx != self.next:
                return self.status(3, idx)
            data = B.unpack7(body[4:-1])
            self.img[idx * 256:idx * 256 + len(data)] = data
            self.got, self.next = idx * 256 + len(data), self.next + 1
            if idx in self.lose:
                self.lose.discard(idx)
                return                                   # the answer is lost on the way
            self.status(0, idx)
        elif cmd == B.SX_LP_PUT:
            t, p, idx, cnt, sz = body[:5]
            data, sm = body[7:-1], body[-1]
            self.lp_n += 1

            def ans(code):
                self.replies.append(B.SX_HEAD + [B.SX_LP_ANS, code, t, p, idx, 0xF7])
            if sz != 22 or cnt != 6:
                return ans(5)
            if t in self.tape:
                return ans(2)
            if self.play.get(t, 0) == p:
                return ans(1)
            if idx in self.lp_damage or sum(data) & 0x7F != sm:
                self.lp_damage.discard(idx)
                return ans(3)
            if self.lp and self.lp[:2] == [t, p] and idx + 1 == self.lp[2]:
                return ans(0)
            if not self.lp and idx + 1 == cnt and self.fin == (t, p):
                return ans(0)
            if idx == 0:
                self.lp, self.fin, self.buf = [t, p, 0], None, bytearray()
            if not self.lp or self.lp[:2] != [t, p] or idx != self.lp[2]:
                self.lp = None
                return ans(3)
            self.buf += B.unpack7(data)
            self.lp[2] += 1
            if self.lp[2] == cnt:
                self.pats[(t, p)], self.lp, self.fin = bytes(self.buf), None, (t, p)
            if idx in self.lp_lose:
                self.lp_lose.discard(idx)
                return
            ans(0)
        elif cmd == B.SX_LP_GO:
            p, m = body[0], body[1] | body[2] << 7
            n = sum(1 for t in range(12) if m >> t & 1 and t not in self.tape)
            self.went.append((p, m))
            self.replies.append(B.SX_HEAD + [B.SX_LP_ANS, 0 if n else 3, 127, p, n, 0xF7])
        elif cmd == B.SX_END:
            ln, crc = B.get7(body[0:3]), B.get7(body[3:8])
            ok = self.on and self.next == self.count and ln == self.got and B.zlib.crc32(bytes(self.img[:ln])) == crc
            self.on = False
            if ok:
                self.project = bytes(self.img[:ln])
            self.status(0 if ok else 4, B.SX_LAST)


def t_dump_codec():
    import random
    rnd = random.Random(7)
    for n in list(range(0, 20)) + [255, 256, 257, 1000]:
        data = bytes(rnd.randrange(256) for _ in range(n))
        packed = B.pack7(data)
        if not (all(b < 128 for b in packed) and B.unpack7(packed)[:n] == data and len(B.unpack7(packed)) == n):
            check(False, "pack7 / unpack7 round trip of %d bytes" % n)
            return
    check(True, "pack7 / unpack7: 7-bit, and back to the same bytes, any length")
    check(len(B.pack7(bytes(256))) == 293, "256 bytes pack into 293 (a frame of 304 fits the FM-1's 640)")
    check(B.get7(B.put7(0xCBF43926, 5)) == 0xCBF43926 and B.put7(300, 2) == [44, 2], "7-bit numbers, LSB first")
    image = B.PROJECT_MAGIC + bytes(rnd.randrange(256) for _ in range(1500))
    frames = B.dump_frames(image)
    check(len(frames) == 7 and all(f[0] == 0xF0 and f[-1] == 0xF7 and all(b < 128 for b in f[1:-1]) for f in frames),
          "an image of 1504 bytes: 6 chunks and the end, all SysEx-safe")
    check(max(len(f) for f in frames) == 304, "no frame over 304 bytes (%d)" % max(len(f) for f in frames))
    check(B.export_request() == [0xF0, 0x7D, 0x53, 0x47, 0x01, 0xF7] and B.export_request(2)[5] == 2, "the export request")


def t_dump_receiver():
    image = B.PROJECT_MAGIC + bytes(range(256)) * 5
    r = B.DumpReceiver()
    got = [r.feed(f) for f in B.dump_frames(image)]
    check(got[:-1] == [None] * (len(got) - 1) and got[-1] == ("image", image), "the receiver puts an export back together")
    frames = B.dump_frames(image)
    bad = list(frames[2]); bad[20] ^= 1
    r = B.DumpReceiver()
    got = [r.feed(f) for f in frames[:2] + [bad]]
    check(got[-1][0] == "error" and "damaged" in got[-1][1], "a damaged chunk is reported (%s)" % (got[-1],))
    r = B.DumpReceiver()
    got = [r.feed(f) for f in frames[:2] + frames[3:]]
    check(got[-1] == ("error", "chunks are missing"), "a missing chunk is reported")
    r = B.DumpReceiver()
    got = [r.feed(f) for f in frames[:-1]] + [r.feed(frames[-1][:9] + [frames[-1][9] ^ 1] + frames[-1][10:])]
    check(got[-1][0] == "error" and "CRC" in got[-1][1], "a wrong CRC is reported")
    r = B.DumpReceiver()
    check(r.feed(B.SX_HEAD + [B.SX_STATUS, 1, 0, 0, 0xF7])[0] == "error", "the FM-1's 'busy' answer to an export is reported")
    check(r.feed([0xF0, 0x00, 0x20, 0x29, 0x02, 0x0D, 0x0E, 0x01, 0xF7]) is None and r.feed([0xF8]) is None, "other SysEx and bytes are none of its business")


def t_dump_sender():
    def run(fm, image, timeout=1.0):
        t = [0.0]
        snd = B.DumpSender(image, fm.rx, timeout=timeout)
        snd.start(t[0])
        for _ in range(500):
            t[0] += 0.05
            while fm.replies:
                snd.feed(fm.replies.pop(0), t[0])
            snd.tick(t[0])
            if snd.state != "sending":
                break
        return snd
    image = B.PROJECT_MAGIC + bytes(range(256)) * 9
    fm = FakeFM1()
    snd = run(fm, image)
    check(snd.state == "done" and fm.project == image, "an import arrives whole (%s %s)" % (snd.state, snd.error))
    fm = FakeFM1(lose=[3])
    snd = run(fm, image)
    check(snd.state == "done" and fm.project == image, "an answer lost on the way: the chunk goes again and is taken (%s)" % snd.error)
    fm = FakeFM1(damage=[0, 5])
    snd = run(fm, image)
    check(snd.state == "done" and fm.project == image, "damaged chunks are sent again (%s)" % snd.error)
    fm = FakeFM1(playing=True)
    snd = run(fm, image)
    check(snd.state == "failed" and "busy" in snd.error and fm.project is None, "a playing FM-1 says busy: nothing is changed (%s)" % snd.error)
    snd = run(type("Dead", (), {"rx": lambda self, m: None, "replies": []})(), image)
    check(snd.state == "failed" and "does not answer" in snd.error, "no answer: it gives up after the retries")


def t_dump_files():
    import tempfile
    d = tempfile.mkdtemp()
    a = B.save_image(B.PROJECT_MAGIC + b"abc", d, when=1700000000)
    b = B.save_image(B.PROJECT_MAGIC + b"def", d, when=1700000000)
    check(os.path.basename(a) == "sagga-001.sgq" and os.path.basename(b) == "sagga-002.sgq", "a new file each time, numbered, never over another (%s, %s)" % (os.path.basename(a), os.path.basename(b)))
    open(os.path.join(d, "sagga-041.sgq"), "wb").write(b"x")
    check(os.path.basename(B.save_image(B.PROJECT_MAGIC, d)) == "sagga-042.sgq", "the number after the highest one")
    check(open(a, "rb").read() == B.PROJECT_MAGIC + b"abc" and not [f for f in os.listdir(d) if f.endswith(".part")], "written whole, nothing half-written left")
    check(B.check_image(B.PROJECT_MAGIC + bytes(100)) is None and B.check_image(b"SGQ5" + bytes(100))
          and B.check_image(b"RIFF" + bytes(100)) and B.check_image(B.PROJECT_MAGIC + bytes(40000)), "check_image: SGQA only, not a project, too big")


def t_bootwriter():
    """RaspiMIDIHub's boot partition is read-only: it is opened for a write, closed again, under the hub's lock"""
    import tempfile
    d = tempfile.mkdtemp()
    folder = os.path.join(d, "boot", "sagga")
    os.makedirs(os.path.join(d, "boot"))
    cmds = []
    w = B.BootWriter(folder, run=lambda c: cmds.append(c), mounts=lambda: [("/", ["ro"]), (os.path.join(d, "boot"), ["ro", "noatime"])],
                     lock=os.path.join(d, "run", "boot-rw.lock"))
    path = w.write(os.path.join(folder, "a.sgq"), B.PROJECT_MAGIC + b"x")
    mp = os.path.join(d, "boot")
    check(cmds == [["mount", "-o", "remount,rw", mp], ["sync"], ["mount", "-o", "remount,ro", mp]], "read-only: remount rw, write, sync, remount ro (%s)" % cmds)
    check(open(path, "rb").read() == B.PROJECT_MAGIC + b"x", "the file is there")
    cmds.clear()
    w = B.BootWriter(folder, run=lambda c: cmds.append(c), mounts=lambda: [("/", ["rw"])])
    w.write(os.path.join(folder, "b.sgq"), b"SGQ5y")
    check(cmds == [] and os.path.exists(os.path.join(folder, "b.sgq")), "a writable folder: no remount")
    w = B.BootWriter(folder, run=lambda c: cmds.append(c), mounts=lambda: [("/", ["ro"])])
    try:
        w.write(os.path.join(folder, "c.sgq"), b"x"); ok = False
    except OSError:
        ok = True
    check(ok and cmds == [], "the read-only root: refused, nothing remounted")

    def fail(c):
        cmds.append(c)
        if "remount,rw" in c[2]:
            raise B.subprocess.CalledProcessError(32, c)
    cmds.clear()
    w = B.BootWriter(folder, run=fail, mounts=lambda: [("/", ["ro"]), (mp, ["ro"])], lock=None)
    try:
        w.write(os.path.join(folder, "d.sgq"), b"x"); ok = False
    except B.subprocess.CalledProcessError:
        ok = True
    check(ok and not os.path.exists(os.path.join(folder, "d.sgq")) and cmds == [["mount", "-o", "remount,rw", mp]],
          "the remount fails (not root): nothing written, it stays read-only (%s)" % cmds)
    check(B.default_dump_dir() in ("/boot/firmware/sagga", "/boot/sagga", os.path.expanduser("~/sagga-projects")), "the default folder")


def t_library():
    """the files, the list for the FM-1, a file to the FM-1, an export over a file or as a new one"""
    import tempfile
    d = tempfile.mkdtemp()
    for n, data in (("10-house.sgq", B.PROJECT_MAGIC + bytes(300)), ("2-techno.sgq", b"SGQ4" + bytes(600)), ("notes.txt", b"x"),
                    ("a very long name for a project.sgq", b"SGQ5" + bytes(20)), ("bad.sgq", b"MThd" + bytes(9))):
        open(os.path.join(d, n), "wb").write(data)
    check(B.library_files(d) == ["2-techno.sgq", "10-house.sgq", "a very long name for a project.sgq", "bad.sgq"], "the files in the order of their names (%s)" % B.library_files(d))
    sent, logs = [], []
    w = B.BootWriter(d, run=lambda c: None, mounts=lambda: [("/", ["rw"])])
    lib = B.Library(d, sent.append, writer=w, log=logs.append)
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_LIST, 0, 0, 0xF7])
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_LIST, 2, 0, 0xF7])
    check(sent[0] == B.SX_HEAD + [B.SX_LIB_ENTRY, 0, 4] + list(b"2-techno") + [0xF7], "entry 0 of 4: 2-techno (%s)" % sent[:1])
    check(sent[1][5:7] == [2, 4] and bytes(sent[1][7:-1]) == b"a very long name", "a name: 16 characters (%r)" % bytes(sent[1][7:-1]))
    sent.clear()
    fm = FakeFM1()
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_LOAD, 1, 0, 0xF7], 0.0)
    for i in range(40):
        msgs, sent[:] = list(sent), []
        for m in msgs:
            fm.rx(m)
        replies, fm.replies = fm.replies, []
        for r in replies:
            lib.fm1_sysex(r, 0.01 * i)
        if fm.project:
            break
    check(fm.project == B.PROJECT_MAGIC + bytes(300) and lib.sender is None, "LOAD 1: 10-house goes to the FM-1 as an import")
    sent.clear()
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_LOAD, 3, 0, 0xF7])
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_LOAD, 9, 0, 0xF7])
    check(sent == [B.SX_HEAD + [B.SX_LIB_ANSWER, 3, 3, 0, 0xF7], B.SX_HEAD + [B.SX_LIB_ANSWER, 2, 9, 0, 0xF7]], "not a project: 3; no such file: 2 (%s)" % sent)
    sent.clear()
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_SAVE, 0, 0, 0xF7])                      # over 2-techno
    for m in B.dump_frames(B.PROJECT_MAGIC + b"new"):
        lib.fm1_sysex(m)
    check(open(os.path.join(d, "2-techno.sgq"), "rb").read() == B.PROJECT_MAGIC + b"new" and sent == [B.SX_HEAD + [B.SX_LIB_ANSWER, 0, 0, 0, 0xF7]], "SAVE OVER file 1: written, answered 0")
    sent.clear()
    for m in B.dump_frames(B.PROJECT_MAGIC + b"plain"):                                          # an export with no 23 before: a new file
        lib.fm1_sysex(m)
    check(open(os.path.join(d, "sagga-001.sgq"), "rb").read() == B.PROJECT_MAGIC + b"plain" and sent[-1][5] == 0, "a plain EXPORT: a new file")
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_SAVE] + B.put7(B.LIB_NEW, 2) + [0xF7])
    for m in B.dump_frames(B.PROJECT_MAGIC + b"new2"):
        lib.fm1_sysex(m)
    check(open(os.path.join(d, "sagga-002.sgq"), "rb").read() == B.PROJECT_MAGIC + b"new2", "SAVE NEW: the next number")
    sent.clear()

    def bad(c):
        raise OSError("read-only")
    lib.writer = B.BootWriter(d, run=bad, mounts=lambda: [("/", ["rw"]), (d, ["ro"])], lock=None)
    for m in B.dump_frames(B.PROJECT_MAGIC + b"x"):
        lib.fm1_sysex(m)
    check(sent and sent[-1][5] == 1 and any("could not" in x for x in logs), "the write fails: answered 1, said so")
    e = tempfile.mkdtemp()
    sent.clear()
    B.Library(e, sent.append, log=logs.append).fm1_sysex(B.SX_HEAD + [B.SX_LIB_LIST, 0, 0, 0xF7])
    check(sent == [B.SX_HEAD + [B.SX_LIB_ENTRY, 0, 0, 0xF7]], "no files: 21 00 00")


def t_dump_cli():
    """--export and --import with a fake mido whose FM-1 port is the Python model"""
    import contextlib
    import io
    import tempfile
    import types
    fm_name = "Felucca 2:Felucca 2 MIDI 1 36:0"
    image = B.PROJECT_MAGIC + bytes(range(256)) * 4 + b"end"

    def run(args, model):
        cb = []

        class Msg:
            def __init__(self, b): self.b = list(b)
            def bytes(self): return self.b
            @classmethod
            def from_bytes(cls, b): return cls(b)

        class In:
            def __init__(self, name, callback): cb.append(callback)
            def close(self): pass

        class Out:
            def __init__(self, name): pass
            def send(self, m):
                for r in model(m.bytes()):
                    cb[0](Msg(r))
            def close(self): pass

        fake = types.SimpleNamespace(get_input_names=lambda: [fm_name], get_output_names=lambda: [fm_name],
                                     open_input=lambda name, callback=None: In(name, callback), open_output=Out, Message=Msg)
        sys.modules["mido"] = fake
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(list(args))
        finally:
            del sys.modules["mido"]
        return rc, out.getvalue(), err.getvalue()

    d = tempfile.mkdtemp()
    asked = []

    def exporter(m):
        asked.append(m)
        return B.dump_frames(image) if B.sx_cmd(m) == B.SX_EXPORT else []
    rc, out, err = run(["--export", "--dump-dir", d], exporter)
    files = os.listdir(d)
    check(rc == 0 and len(files) == 1 and open(os.path.join(d, files[0]), "rb").read() == image, "--export saves the project in --dump-dir (%s %r)" % (rc, err))
    check(asked == [B.export_request()], "and asked for the current project")
    rc, out, err = run(["--export", "3", "--out", os.path.join(d, "x.sgq")], exporter)
    check(rc == 0 and asked[-1] == B.export_request(2) and open(os.path.join(d, "x.sgq"), "rb").read() == image, "--export 3 asks for slot 3, --out names the file")
    rc, out, err = run(["--export", "9"], exporter) if False else (None, None, None)
    path = os.path.join(d, "in.sgq")
    open(path, "wb").write(image)
    fm = FakeFM1()

    def importer(m):
        fm.rx(m)
        r, fm.replies = fm.replies, []
        return r
    rc, out, err = run(["--import", path], importer)
    check(rc == 0 and fm.project == image and "imported" in out, "--import sends a file and the FM-1 takes it (%s %r)" % (rc, err))
    fm = FakeFM1(playing=True)
    rc, out, err = run(["--import", path], importer)
    check(rc == 1 and "busy" in err, "--import to a playing FM-1: refused, said so (%r)" % err)
    open(path, "wb").write(b"MThd" + bytes(50))
    rc, out, err = run(["--import", path], importer)
    check(rc == 2 and "not a SAGGA" in err, "--import of something else: refused before sending")


def t_dump_firmware():
    """export from the real firmware (host simulator), import the file into another run of it: the same project"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    try:
        s = S.Script()
        s.steps(100, [0, 6, 11])                                         # steps 1, 7, 12
        s.enc(400, S.K2, -20)                                            # (velocity of the cursor step: 80)
        s.at(600, "sx", "7D 53 47 01")
        log = S.run(s, 1500)
        r = B.DumpReceiver()
        got = [g for g in (r.feed(m) for _, m in log.sysex) if g]
        check(got and got[0][0] == "image" and got[0][1][:4] == B.PROJECT_MAGIC, "the firmware's export is taken by the bridge (%s)" % (got[:1] and got[0][0],))
        image = got[0][1] if got and got[0][0] == "image" else b""
        # import into a fresh FM-1, then play it
        s = S.Script()
        t = 100
        for f in B.dump_frames(image):
            s.at(t, "sx", " ".join("%02X" % b for b in f[1:-1]))
            t += 15
        s.tap_btn(t + 100, S.PLAY)
        log = S.run(s, t + 100 + int(16 * S.STEP_MS))
        st = [m for _, m in log.sysex if B.sx_cmd(m) == B.SX_STATUS]
        check(st and all(m[5] == 0 for m in st) and B.get7(st[-1][6:8]) == B.SX_LAST, "every chunk answered OK, and the end (%d answers)" % len(st))
        n = log.notes(ch=0, after=t + 100)
        gaps = [round((b[0] - a[0]) / S.STEP_MS) for a, b in zip(n, n[1:])]
        check(gaps == [6, 5] and n[2][2] == 80, "the imported project plays steps 1, 7, 12, the last at velocity 80 (%s %s)" % (gaps, n[-1:]))
        # while playing: export and import are refused, the show goes on
        s = S.Script()
        s.steps(100, [0, 4, 8, 12])
        s.tap_btn(400, S.PLAY)
        s.at(600, "sx", "7D 53 47 01")
        s.at(700, "sx", " ".join("%02X" % b for b in B.dump_frames(image)[0][1:-1]))
        log = S.run(s, 2500)
        st = [m for _, m in log.sysex]
        check(len(st) == 2 and all(B.sx_cmd(m) == B.SX_STATUS and m[5] == 1 for m in st), "while playing: export and import answer 'busy' (%s)" % st)
        n = log.notes(ch=0, after=400)
        gaps = [round((b[0] - a[0]) / S.STEP_MS) for a, b in zip(n, n[1:])]
        check(len(n) >= 4 and set(gaps) == {4}, "and the sequencer plays on, in time (%s)" % gaps)
        # nobody listens: the export gives up
        s = S.Script()
        s.at(100, "sxdead", 1); s.at(200, "sx", "7D 53 47 01"); s.at(400, "sxdead", 0); s.tap_btn(500, S.PLAY)
        log = S.run(s, 900)
        check(not log.sysex and len(log.clock()) > 5, "an export nobody reads gives up, and the FM-1 goes on")
        # a slot: save slot 1, then export slot 1 (01 00)
        import tempfile
        fd, flash = tempfile.mkstemp(); os.close(fd); os.remove(flash)
        s = S.Script()
        s.steps(100, [0, 4])
        s.tap_btn(300, S.SAVE); s.tap_btn(500, S.SAVE)
        s.at(1500, "sx", "7D 53 47 01 00")
        s.at(1600, "sx", "7D 53 47 01 05")                                # slot 6: empty
        log = S.run(s, 2000, flash)
        r = B.DumpReceiver()
        got = [g for g in (r.feed(m) for _, m in log.sysex) if g]
        check(len(got) == 2 and got[0][0] == "image" and got[1][0] == "error" and "empty" in got[1][1], "export of slot 1, and of an empty slot (%s)" % [g[0] for g in got])
        os.remove(flash)
    finally:
        os.remove(S.BIN)


def converse(S, base, end, bridge_of, rounds=32):
    """the host simulator and a bridge model, talking: the firmware runs the script; each SysEx it sends is given to a
    (0.11: a round a frame, and a project is 18 chunks now: 32 rounds)
    fresh model in order, whose answers are put into the script 5 ms later; again, until nothing new is answered"""
    sched = []
    for _ in range(rounds):
        s = S.Script()
        s.lines = list(base.lines)
        for t, m in sched:
            s.at(t, "sx", " ".join("%02X" % b for b in m[1:-1]))
        log = S.run(s, end)
        out = []
        send_t = [0]
        model = bridge_of(lambda m: out.append((send_t[0], list(m))))
        for t, m in log.sysex:
            send_t[0] = t + 5
            model(m, t / 1000.0)
        new, last = [], {}
        for t, m in out:                              # (frames one after another: 15 ms apart)
            t = max(t, last.get("t", 0) + 15)
            last["t"] = t
            new.append((t, m))
        if new == sched:
            return log
        sched = new
    return log


def t_library_firmware():
    """the real firmware's LIB view and the bridge's Library: the list, a file loaded and played, SAVE OVER"""
    import tempfile
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    try:
        # a project to put on the Pi: steps 1, 5, 9, 13 at velocity 70 (exported by the firmware)
        s = S.Script()
        s.steps(100, [0, 4, 8, 12])
        s.enc(400, S.K2, -30)                            # (the cursor is on step 13: it plays at 70)
        s.at(600, "sx", "7D 53 47 01")
        log = S.run(s, 1500)
        r = B.DumpReceiver()
        image = [g for g in (r.feed(m) for _, m in log.sysex) if g][0][1]
        d = tempfile.mkdtemp()
        open(os.path.join(d, "01-empty.sgq"), "wb").write(image[:4] + image[4:])   # (the same project twice, a name each)
        open(os.path.join(d, "02-four.sgq"), "wb").write(image)
        w = B.BootWriter(d, run=lambda c: None, mounts=lambda: [("/", ["rw"])])

        def bridge_of(send):
            lib = B.Library(d, send, writer=w, log=lambda x: None)
            return lambda m, now: (lib.fm1_sysex(m, now), lib.tick(now))
        base = S.Script()
        base.raw(100, "attach")
        for k in range(1000, 9000, 900):
            base.raw(k, "hb")
        t = S.view(base, 200, S.GC_REC, alt=True)
        t = S.view(base, t, S.GC_REC, alt=True)          # LIB
        base.pad(1200, 1, 0); base.pad(1400, 1, 0)       # file 2: choose, load
        base.tap_btn(4000, S.PLAY)
        base.tap_btn(4000 + int(16 * S.STEP_MS), S.PLAY)
        log = converse(S, base, 7000, bridge_of)
        n = log.notes(ch=0, after=4000, before=4000 + int(16 * S.STEP_MS))
        check([v for _, _, v in n] == [100, 100, 100, 70], "LIB: file 2 is loaded from the Pi and plays, its last step at 70 (%s)" % n)
        pads, _ = log.leds()
        check(pads.get(0) is not None and pads.get(1) in (S.GL_CURSOR, S.GL_ON) and pads.get(2) == S.GL_OFF, "two files on the pads (%s)" % [pads.get(i) for i in range(3)])
        # SAVE OVER file 1 (pad 9 of row 8, twice) after a change: file 1 gets the new project
        base2 = S.Script()
        base2.lines = list(base.lines)
        base2.lines = [l for l in base2.lines if "4000" not in l[2] and str(4000 + int(16 * S.STEP_MS)) not in l[2]]
        base2.pad(2500, 0, 0); base2.pad(2700, 0, 0)     # (choose file 1: the second tap would load it ...)
        base2.pad(2600, 8, 7)                            # ... so SAVE OVER after the first: asks
        base2.pad(2650, 8, 7)                            # again: saves over 01-empty
        log = converse(S, base2, 6000, bridge_of)
        check(open(os.path.join(d, "01-empty.sgq"), "rb").read()[:4] == B.PROJECT_MAGIC and
              any(B.sx_cmd(m) == B.SX_LIB_SAVE for _, m in log.sysex), "SAVE OVER: the FM-1 says where, then exports; the file is written")
    finally:
        os.remove(S.BIN)


def t_fm1_port():
    """0.8: USB PORTS 2: the bridge takes the FM-1's port 2 (the second ALSA port of its client)"""
    one = ["Felucca:Felucca MIDI 1 24:0"]
    two = ["Felucca:Felucca MIDI 1 24:0", "Felucca:Felucca MIDI 2 24:1"]
    check(B.fm1_port(one) == one[0] and B.fm1_port(two) == two[1] and B.fm1_port(list(reversed(two))) == two[1],
          "auto: port 2 when there are two, else the only one")
    check(B.fm1_port(two, "1") == two[0] and B.fm1_port(one, "2") == one[0], "--port 1 / --port 2")


class FakeSynths:
    """synth ports for the PatchKeeper: what is sent to each, a patch each one answers a request with"""
    def __init__(self, present, answers):
        self.present, self.answers, self.sent, self.opened, self.keeper = present, answers, {}, [], None

    def open(self, pattern, name):
        hit = [n for n in self.present if re.search(pattern, n, re.I)]
        if not hit:
            return None
        self.opened.append(name)

        def send(m, nm=name):
            self.sent.setdefault(nm, []).append(list(m))
            if m[0] == 0xF0 and nm in self.answers and self.keeper and self.keeper.job:
                for a in self.answers[nm]:
                    self.keeper.synth_in(nm, a)
        return send, (lambda: None)


def t_patch_keeper():
    """0.8 snapshot patches: KEEP asks the synths, keeps their answers per project and snapshot; PLAY sends them back"""
    import json
    import tempfile
    d = tempfile.mkdtemp()
    cfg = os.path.join(d, "patches.json")
    json.dump({"synths": [{"name": "Micro Freak", "port": "MicroFreak", "request": "F0 00 20 6B 07 01 00 F7"},
                          {"name": "TD3", "port": "TD-3"},
                          {"name": "Absent", "port": "Nothing here", "request": "F0 7E 7F 06 01 F7"}]}, open(cfg, "w"))
    synths, playing = B.load_patch_config(cfg)
    check([x["name"] for x in synths] == ["Micro_Freak", "TD3", "Absent"] and synths[0]["request"][:2] == [0xF0, 0x00]
          and synths[1]["request"] is None and synths[1]["wait"] == 10.0 and playing, "patches.json read (%s)" % synths)
    bad = os.path.join(d, "bad.json")
    json.dump({"synths": [{"name": "X", "port": "X", "request": "90 3C 40"}]}, open(bad, "w"))
    try:
        B.load_patch_config(bad)
        check(False, "a request that is not SysEx is refused")
    except ValueError:
        check(True, "")
    check(B.load_patch_config(os.path.join(d, "none.json")) == ([], True), "no patches.json: no synths")
    patch = [[0xF0, 0x00, 0x20, 0x6B, 0x07, 0x01, 0x11, 0x22, 0xF7], [0xF0, 0x00, 0x20, 0x6B, 0x07, 0x02, 0x33, 0xF7]]
    fs = FakeSynths(["MicroFreak:MicroFreak MIDI 1 28:0", "TD-3:TD-3 MIDI 1 32:0"], {"Micro_Freak": patch})
    to_fm1 = []
    w = lambda folder: B.BootWriter(folder, run=lambda c: None, mounts=lambda: [("/", ["rw"])])
    k = B.PatchKeeper(d, synths, to_fm1.append, fs.open, writer=w, log=lambda x: None)
    fs.keeper = k
    pid = 0x12345678
    keep = B.SX_HEAD + [0x41, 2] + B.put7(pid, 5) + [1, 0xF7]
    check(k.fm1_sysex(keep, 10.0), "KEEP is the keeper's")
    check(fs.sent.get("Micro_Freak") == [synths[0]["request"]] and "TD3" not in fs.sent, "the request goes to the synth that has one")
    k.synth_in("TD3", [0xF0, 0x41, 0x10, 0xF7])                 # (sent by hand from the TD-3)
    k.synth_in("TD3", [0x90, 60, 100])                          # (not a SysEx: not kept)
    k.tick(12.0)
    check(k.job is not None and not to_fm1, "it listens as long as the slowest synth needs (10 s)")
    k.tick(20.5)
    sd = os.path.join(d, "patches", "12345678", "s3")
    check(to_fm1 == [B.SX_HEAD + [0x42, 0, 2, 0xF7]], "the answer: kept, 2 synths (%s)" % to_fm1)
    check(sorted(os.listdir(sd)) == ["Micro_Freak.syx", "TD3.syx"] and
          open(os.path.join(sd, "Micro_Freak.syx"), "rb").read() == bytes(patch[0] + patch[1]), "kept in patches/<id>/s3")
    fs.sent.clear(); del to_fm1[:]
    play = B.SX_HEAD + [0x40, 2] + B.put7(pid, 5) + [0, 0xF7]
    k.fm1_sysex(play, 30.0)
    check(fs.sent.get("Micro_Freak") == patch and fs.sent.get("TD3") == [[0xF0, 0x41, 0x10, 0xF7]], "PLAY: the patches go back (%s)" % fs.sent)
    check(to_fm1 == [B.SX_HEAD + [0x42, 2, 2, 0xF7]], "the answer: sent to 2")
    del to_fm1[:]
    k.fm1_sysex(B.SX_HEAD + [0x40, 5] + B.put7(pid, 5) + [0, 0xF7], 31.0)
    check(not to_fm1, "a snapshot with no patches: no answer")
    k.send_while_playing = False
    fs.sent.clear()
    k.fm1_sysex(B.SX_HEAD + [0x40, 2] + B.put7(pid, 5) + [1, 0xF7], 32.0)
    check(not fs.sent, "send_while_playing false: nothing while the FM-1 plays")
    k2 = B.PatchKeeper(d, [], to_fm1.append, fs.open, writer=w, log=lambda x: None)
    del to_fm1[:]
    k2.fm1_sysex(keep, 0.0)
    check(to_fm1 == [B.SX_HEAD + [0x42, 1, 0, 0xF7]], "no synths: the FM-1 hears that nothing was kept")


def t_patch_firmware():
    """the real firmware: SAVE + SEL + black 1 stores snapshot 1, SAVE + black 11 asks the Pi to keep the patches; the
    keeper answers, the FM-1 shows it; the snapshot recalled: the patches go out again"""
    import tempfile
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    try:
        d = tempfile.mkdtemp()
        synths = [dict(name="Synth", port="Synth", request=[0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7], wait=0.5)]
        fs = FakeSynths(["Synth:Synth MIDI 1 30:0"], {"Synth": [[0xF0, 0x43, 0x00, 0x01, 0x7F, 0xF7]]})
        w = lambda folder: B.BootWriter(folder, run=lambda c: None, mounts=lambda: [("/", ["rw"])])

        def bridge_of(send):
            k = B.PatchKeeper(d, synths, send, fs.open, writer=w, log=lambda x: None)
            fs.keeper = k

            def feed(m, now):
                k.fm1_sysex(m, now)
                k.tick(now + 1.0)                       # (the synth answered at once)
            return feed
        base = S.Script()
        base.press(100, S.SAVE); base.press(120, S.SEL); base.tap_key(140, S.bk(0)); base.release(200, S.SEL); base.release(220, S.SAVE)
        base.press(400, S.SAVE); base.tap_key(420, S.bk(10)); base.release(500, S.SAVE)
        base.at(900, "dump", 0)
        base.press(1500, S.SAVE); base.tap_key(1520, S.bk(0)); base.release(1600, S.SAVE)     # recall snapshot 1
        base.at(1900, "dump", 0)
        log = S.converse(S, base, 2200, bridge_of) if hasattr(S, "converse") else converse(S, base, 2200, bridge_of)
        msgs = [x["msg"] for x in log.states]
        check(msgs[:1] == ["PI KEPT THE PATCHES OF 1 SYNTH"], "the FM-1 shows the Pi's answer (%s)" % msgs)
        check(msgs[1:] == ["PI SENT THE PATCHES TO 1 SYNTH"], "recalled: the Pi sent the patch back (%s)" % msgs)
        check([0xF0, 0x43, 0x00, 0x01, 0x7F, 0xF7] in fs.sent.get("Synth", []), "the synth got its patch again")
    finally:
        os.remove(S.BIN)


def gate_out(r, clock=[1000.0]):
    """0.46.4: the regista's frames out, each in its turn (ONE AT A TIME), in front of an FM-1 that takes them and
    says nothing: the time goes on half a second a step until none waits - a frame nobody answers after its gap, one
    whose answer does not come after its wait (the tests of the frames themselves; the gate's own: t0464_one_at_a_time)"""
    for _ in range(600):
        if not r.gate.busy():
            return
        clock[0] += 0.5
        r.gate.tick(clock[0])
    raise AssertionError("the regista's frames never end")


def t_regista():
    """0.9 the regista's frames: STATO decoded, FRASE / REGIA LED built and checked, the answers logged and handed on"""
    sent, logged, got = [], [], []
    r = B.Regista(sent.append, log=logged.append, verbose=True)
    r.on_stato = lambda st: got.append(("stato", st["bar"]))
    r.on_risposta = lambda t, c: got.append(("risp", t, c))
    r.on_toccata = lambda t: got.append(("tocc", t))
    r.on_key = lambda k: got.append(("key", k))
    r.start()
    check(sent == [B.SX_HEAD + [0x54] + [0] * 16 + [0xF7]], "start: REGIA LED all off, so that the FM-1 starts talking")
    stato = B.SX_HEAD + [0x50] + B.put7(300, 2) + [2, 127, 9, 1, 64 + 4, 2, 1, 5, 16, 72, 3, 2, 1, 0xF7]
    check(r.fm1_sysex(stato) and r.stato == dict(bar=300, scene=2, snap=None, root=9, scale=1, deg=4, col=2, harm=1, phrase_bar=5,
                                                 phrase_bars=16, energy=72, set_genre=3, queue=2, playing=1, version=1, ladder=None, trail=None, drop=0), "STATO decoded (%s)" % r.stato)
    check(got == [("stato", 300)] and logged and logged[0].startswith("STATO: bar 300 scene 3 snap - key 9/1 deg +4"), "... logged and handed on (%s)" % logged)
    check(not r.fm1_sysex(B.SX_HEAD + [0x50, 1, 0xF7]) is False and r.stato["bar"] == 300, "a short STATO is swallowed, the last one stays")
    check(not r.fm1_sysex(B.SX_HEAD + [0x40, 1, 0xF7]) and not r.fm1_sysex([0x90, 60, 100]), "a snapshot frame or a note is not the regista's")
    gate_out(r)
    del sent[:]
    r.frase(3, 2, [(0, 60, 100, 50), (8, 63, 90, 0), (31, 67, 80, 100)])
    check(sent == [B.SX_HEAD + [0x51, 3, 2, 3, 0, 60, 100, 50, 8, 63, 90, 0, 31, 67, 80, 100, 0xF7]] and r.pending == {3: [(0, 60, 100, 50), (8, 63, 90, 0), (31, 67, 80, 100)]},
          "FRASE: T BARS N then STEP NOTE VEL LEN per step (%s)" % sent)
    for bad in [(16, 1, []), (0, 0, []), (0, 5, []), (0, 1, [(16, 60, 100, 50)]), (0, 1, [(0, 128, 100, 50)]), (0, 1, [(0, 60, 100, 165)]),
                (0, 4, [(i, 60, 100, 50) for i in range(65)])]:
        try:
            r.frase(*bad)
            check(False, "a phrase that does not fit is refused (%r)" % (bad,))
        except ValueError:
            pass
    check(B.frase_frame(0, 4, [(63, 0, 0, 0)]) is not None, "step 63 of a 4-bar phrase, note 0, vel 0 (the FM-1 makes it 100), len 0 (long)")
    check(r.fm1_sysex(B.SX_HEAD + [0x52, 3, 0, 0xF7]) and got[-1] == ("risp", 3, 0) and r.pending == {} and logged[-1] == "regista: track 4: written",
          "RISPOSTA 0: written, the pending phrase is done")
    r.fm1_sysex(B.SX_HEAD + [0x52, 3, 2, 0xF7])
    check(logged[-1] == "regista: track 4: the track is locked", "RISPOSTA 2: locked")
    check(r.fm1_sysex(B.SX_HEAD + [0x53, 7, 0xF7]) and got[-1] == ("tocc", 7) and logged[-1] == "regista: track 8 touched by hand", "TOCCATA")
    check(r.fm1_sysex(B.SX_HEAD + [0x55, 11, 0xF7]) and got[-1] == ("key", 11) and logged[-1] == "regista: rule 12 tapped", "REGIA TASTO")
    gate_out(r)
    del sent[:]
    r.led([1, 2, 3, -1] + [1] * 12)
    check(sent == [B.SX_HEAD + [0x54, 1, 2, 2, 0] + [1] * 12 + [0xF7]] and r.leds[:4] == [1, 2, 2, 0], "REGIA LED: 16 values clipped to 0-2")
    r.led([2])
    gate_out(r)
    check(sent[-1] == B.SX_HEAD + [0x54, 2] + [0] * 15 + [0xF7], "a short list: the rest off")
    r.led([1] * 20)
    gate_out(r)
    check(sent[-1] == B.SX_HEAD + [0x54] + [1] * 20 + [0] * 12 + [0xF7], "0.43: more than 16: two rows, 32 LEDs")
    # 0.43: an FM-1 of the regista's version 1 (no STATO byte): a long note goes as two steps, no flags
    del sent[:]
    r.frase(2, 1, [(0, 60, 100, 120), (0, 64, 90, 50)], flags=B.FRASE_NOUNDO)
    gate_out(r)
    check(sent == [B.SX_HEAD + [0x51, 2, 1, 2, 0, 60, 100, 0, 0, 64, 90, 50, 0xF7]],
          "0.43, to an FM-1 before 0.43: the long note two steps, no flag, the chord's notes as they are (%s)" % sent)
    st2 = B.SX_HEAD + [0x50] + B.put7(301, 2) + [2, 127, 9, 1, 64 + 4, 2, 1, 6, 16, 72, 3, 2, 1, 2, 0xF7]
    check(r.fm1_sysex(st2) and r.stato["version"] == 2 and r.version == 2 and r.stato["bar"] == 301, "0.43: STATO's 16th byte, the version (%s)" % r.stato)
    gate_out(r)
    del sent[:]
    r.frase(2, 4, [(0, 60, 100, 164), (0, 64, 90, 101), (63, 67, 80, 50)], flags=B.FRASE_NOUNDO)
    check(sent == [B.SX_HEAD + [0x51, 2, 4 | 0x10, 3, 0, 60, 100, 164, 0, 64, 90, 101, 63, 67, 80, 50, 0xF7]],
          "... to one of 0.43: 64 steps long, a step and a half, a chord, not on UNDO (%s)" % sent)
    for bad, kw in [((2, 1, [(0, 60, 100, 165)]), {}), ((2, 1, []), dict(flags=0x20))]:
        try:
            r.frase(*bad, **kw)
            check(False, "0.43: a length over 64 steps, an unknown flag: refused (%r %r)" % (bad, kw))
        except ValueError:
            pass
    check(B.frase_frame(0, 1, [], flags=B.FRASE_NOUNDO, version=1) is None and B.frase_frame(0, 1, [(0, 60, 1, 101)], version=1) is None,
          "frase_frame for version 1: no flags, no lengths over 100")
    check(B.regia_led_frame([1] * 40) == B.SX_HEAD + [0x54] + [1] * 32 + [0xF7], "REGIA LED: 32 at the most")
    # 0.43: players - the pilot on row 1, the garden on row 2
    class Player:
        def __init__(self, name): self.name, self.got = name, []
        def on_stato(self, st): self.got.append(("stato", st["bar"]))
        def on_key(self, k): self.got.append(("key", k))
        def on_risposta(self, t, c): self.got.append(("risp", t, c))
    sent2 = []
    q = B.Regista(sent2.append, log=lambda x: None)
    a, b = Player("a"), Player("b")
    led_a = q.join(a, 0)
    led_a([1] * 16)
    check(sent2[-1] == B.SX_HEAD + [0x54] + [1] * 16 + [0xF7], "a player on row 1 alone: 16 LEDs (an FM-1 before 0.43 sees them all)")
    led_b = q.join(b, 1)
    led_b([2, 0, 1])
    gate_out(q)
    check(sent2[-1] == B.SX_HEAD + [0x54] + [1] * 16 + [2, 0, 1] + [0] * 13 + [0xF7], "and one on row 2: 32 LEDs, each row its player's (%s)" % sent2[-1])
    led_a([0] * 16)
    gate_out(q)
    check(sent2[-1] == B.SX_HEAD + [0x54] + [0] * 16 + [2, 0, 1] + [0] * 13 + [0xF7], "row 1 changed, row 2 kept")
    try:
        q.join(Player("c"), 1)
        check(False, "a row has one player")
    except ValueError:
        pass
    q.fm1_sysex(st2)
    q.fm1_sysex(B.SX_HEAD + [0x55, 3, 0xF7])
    q.fm1_sysex(B.SX_HEAD + [0x55, 19, 0xF7])
    q.fm1_sysex(B.SX_HEAD + [0x52, 5, 1, 0xF7])
    check(a.got == [("stato", 301), ("key", 3), ("risp", 5, 1)] and b.got == [("stato", 301), ("key", 3), ("risp", 5, 1)][:1] + [("key", 3), ("risp", 5, 1)],
          "STATO and RISPOSTA to both; a tap of row 1 to its player, of row 2 (rule 20) to the other as its pad 4 (%s %s)" % (a.got, b.got))
    check(type(q) is B.OWN_REGISTA, "the bridge's own Regista (a script that puts another in its place is told apart)")
    sent3 = []
    g = B.Regista(sent3.append, log=lambda x: None)
    gb = Player("garden")
    g.join(gb, 1)
    g.led_row(0, [0] * 16)
    g.led_row(1, [1, 1])
    gate_out(g)
    n = len(sent3)
    g.fm1_sysex(B.SX_HEAD + [0x55, 4, 0xF7])
    check(len(sent3) == n + 1 and sent3[-1] == B.SX_HEAD + [0x54] + [0] * 16 + [1, 1] + [0] * 14 + [0xF7] and gb.got == [],
          "the garden alone: a tap on row 1 (nobody's) - the LEDs again, the pad the FM-1 lit dark (%s)" % sent3[n:])
    check(B.check_image(b"SGQB" + bytes(100)) is None and B.check_image(b"SGQA" + bytes(100)) is None and B.check_image(b"SGQ9" + bytes(100))
          and "SGQA" in B.check_image(b"SGQ8" + bytes(100)), "the bridge takes SGQB and SGQA images, not SGQ8 / SGQ9 (0.10 started over)")


def t_regista_firmware():
    """the real firmware: silent until the Pi speaks; a FRASE while stopped is written at once (RISPOSTA 0), one while
    it plays waits for the bar line; STATO comes at every bar; a hand on a track sends TOCCATA; a rule tapped on the
    grid's AUTO view sends REGIA TASTO; a FRASE on the track LOOP records on is refused (2)"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    try:
        base = S.Script()
        base.at(100, "sx", "7D 53 47 51 00 01 03 00 3C 64 32 04 40 50 00 0F 43 46 64")     # FRASE: track 1, 1 bar, 3 steps (C4, E4 long, G4)
        base.at(300, "dump", 0)
        base.tap_btn(500, S.PLAY)
        base.at(600, "sx", "7D 53 47 51 01 01 01 02 2A 60 32")                                # FRASE track 2 while playing: at the bar line
        base.at(700, "dump", 1)
        base.at(2500, "dump", 1)                                                             # (a bar at 128 BPM = 1875 ms)
        base.tap_key(2600, S.wk(5))                                                          # a hand on track 1, step 6: TOCCATA
        base.at(2700, "sx", "7D 53 47 51 00 09 00")                                          # FRASE with 9 bars: broken (3)
        base.tap_btn(4200, S.PLAY)
        log = S.run(base, 4700)
        sx = [(t, m[4], m[5:-1]) for t, m in log.sysex]
        risp = [(t, b) for t, c, b in sx if c == 0x52]
        stato = [(t, b) for t, c, b in sx if c == 0x50]
        check(risp[:1] == [(100, [0, 0])], "FRASE while stopped: written at once (%s)" % risp[:3])
        check(log.dumps[0]["on"] == "x...x..........x" and log.dumps[0]["length"] == 16, "track 1 holds the phrase (%s)" % log.dumps[0])
        check(log.dumps[1]["on"] == "." * 16 or not log.dumps[1]["on"].startswith("..x"), "track 2 waits for the bar (%s)" % log.dumps[1]["on"])
        check(log.dumps[2]["on"].startswith("..x.") and len(risp) >= 2 and risp[1][1] == [1, 0] and 2300 <= risp[1][0] <= 2500,
              "... and gets it at the bar line, with RISPOSTA 0 (%s, %s)" % (log.dumps[2]["on"], risp))
        lad = [0, 50, 20, 45, 35, 60, 75]                                   # (0.45: TECHNO's ladder, after the protocol)
        check(stato[:2] == [(100, [0, 0, 0, 127, 0, 0, 64, 0, 0, 0, 16, 50, 0, 0, 0, 7] + lad + [0, 0]), (500, [0, 0, 0, 127, 0, 0, 64, 0, 0, 0, 16, 50, 0, 0, 1, 7] + lad + [0, 0])],
              "STATO when the Pi first speaks and at PLAY: bar 0, scene 1, no snapshot, phrase 0/16, energy 50, TECHNO (0.10: the project's genre); "
              "the protocol (0.43: 2; 0.44: 3; 0.45: 4; 0.46: 5; 0.46.1: 6; 0.47.1: 7), the genre's ladder, (0.46) the trail's length and (0.47.1) no DROP (%s)" % stato[:2])
        bars = [(t, B.get7(b[0:2]), b[8], b[14]) for t, b in stato if t > 600]
        check(bars == [(2375, 1, 0, 1), (4200, 1, 0, 0)],
              "... then at every bar line: bar 1 (the phrase bar stays 0: the journey is off) - and, 0.46.1, when the transport stops: "
              "a STATO that says stopped (%s)" % bars)
        tocc = [(t, b) for t, c, b in sx if c == 0x53]
        check(tocc and tocc[0][1] == [0] and 2600 <= tocc[0][0] <= 2700, "TOCCATA: track 1 touched by hand (%s)" % tocc)
        check([b for t, b in risp if t >= 2700][:1] == [[0, 3]], "a FRASE of 9 bars: broken (3) (%s)" % risp)
        notes = log.notes(ch=0, after=500)
        check([n for _, n, _ in notes][:3] == [60, 64, 67], "the phrase plays: C4 E4 G4 (%s)" % [n for _, n, _ in notes][:6])
        # REGIA LED and REGIA TASTO on the grid
        g = S.Script()
        g.at(50, "attach")
        g.at(100, "sx", "7D 53 47 54 01 02 00 00 00 00 00 00 01 00 00 00 00 00 00 00")
        g.at(200, "ctl", S.GC_VPERF, 127); g.at(240, "ctl", S.GC_VPERF, 0)      # PERF
        g.at(300, "ctl", S.GC_VPERF, 127); g.at(340, "ctl", S.GC_VPERF, 0)      # SONG
        g.at(400, "ctl", S.GC_VPERF, 127); g.at(440, "ctl", S.GC_VPERF, 0)      # VIAGGIO
        g.at(500, "ctl", S.GC_VPERF, 127); g.at(540, "ctl", S.GC_VPERF, 0)      # AUTO (the regista has spoken)
        g.pad(700, 3, 0)                                                          # rule 4 tapped
        log = S.run(g, 1200)
        check(log.sysex and any(m[4] == 0x50 for _, m in log.sysex), "a REGIA LED wakes the regista: a STATO goes out (%s)" % [m[4] for _, m in log.sysex][:4])
        pads, _ = log.leds(until=690)
        check(pads.get(0) == S.GL_ON and pads.get(1) == S.GL_PLAY and pads.get(2) == S.GL_DIM and pads.get(8) == S.GL_ON,
              "the AUTO view shows the LEDs the Pi sent: on, passing, off (%s)" % [pads.get(i) for i in range(16)])
        keys = [m[5] for _, m in log.sysex if m[4] == 0x55]
        check(keys == [3], "rule 4 tapped on the grid: REGIA TASTO 3 (%s)" % keys)
        pads, _ = log.leds()
        check(pads.get(3) == S.GL_ON, "... and its LED lights at once, until the Pi says otherwise")
        g2 = S.Script()
        g2.at(50, "attach")
        g2.at(200, "ctl", S.GC_VPERF, 127); g2.at(240, "ctl", S.GC_VPERF, 0)
        g2.at(300, "ctl", S.GC_VPERF, 127); g2.at(340, "ctl", S.GC_VPERF, 0)
        g2.at(400, "ctl", S.GC_VPERF, 127); g2.at(440, "ctl", S.GC_VPERF, 0)
        g2.pad(700, 3, 0)
        log = S.run(g2, 1200)
        check(not log.sysex, "no regista on the Pi: no AUTO view in the cycle, and the FM-1 sends nothing (%s)" % [m[4] for _, m in log.sysex][:4])
    finally:
        os.remove(S.BIN)


def t_patterns():
    """0.11: the Pi's patterns over SysEx: how many, one of them, one to keep"""
    import tempfile
    d = tempfile.mkdtemp()
    stock = os.path.join(d, "stock")
    os.makedirs(stock)
    open(os.path.join(stock, "TECHNO.txt"), "w").write("KICK\tX...X...X..xX...\t-\nKICK\tX.x.X...\t-\nBASS\tx-..x.x.\t0...7.c.\n")
    out = []
    lib = B.PatternLib(os.path.join(d, "mine"), out.append, log=lambda x: None, stock=stock)
    H = B.SX_HEAD
    check(lib.fm1_sysex(H + [0x60, 0, 0, 0xF7]) and out[-1] == H + [0x61, 0, 0, 2, 0, 0xF7], "how many TECHNO KICKs: 2 (%s)" % out[-1:])
    check(lib.fm1_sysex(H + [0x60, 0, 9, 0xF7]) and out[-1] == H + [0x61, 0, 9, 0, 0, 0xF7], "no CLAP: 0")
    lib.fm1_sysex(H + [0x62, 0, 0, 1, 0, 0xF7])
    check(out[-1] == H + [0x63, 0, 0, 1, 0, 8, 0] + [ord(c) for c in "X.x.X..."] + [0xF7], "KICK 1: its text, no notes (%s)" % out[-1])
    lib.fm1_sysex(H + [0x62, 0, 4, 0, 0, 0xF7])
    check(out[-1] == H + [0x63, 0, 4, 0, 0, 8, 1] + [ord(c) for c in "x-..x.x."] + [ord(c) for c in "0...7.c."] + [0xF7], "BASS 0: text and notes")
    lib.fm1_sysex(H + [0x62, 0, 0, 7, 0, 0xF7])
    check(out[-1] == H + [0x63, 0, 0, 7, 0, 0, 0, 0xF7], "no such one: LEN 0")
    lib.fm1_sysex(H + [0x64, 0, 0, 16, 0] + [ord(c) for c in "X...X...X...X.x."] + [0xF7])
    check(out[-1] == H + [0x65, 0, 0, 0, 2, 0, 0xF7] and os.path.isfile(os.path.join(d, "mine", "TECHNO.txt")), "a kick kept as the Pi's 3rd (%s)" % out[-1])
    lib.fm1_sysex(H + [0x64, 0, 4, 4, 1] + [ord(c) for c in "x..."] + [ord(c) for c in "z..."] + [0xF7])
    check(out[-1][:8] == H + [0x65, 0, 4, 2], "a bass with a note that is not one: not kept (CODE 2)")
    check(not lib.fm1_sysex(H + [0x21, 0, 0, 0xF7]) and not lib.fm1_sysex(H + [0x40, 1, 0xF7]), "other frames are not the patterns'")
    check(lib.fm1_sysex(H + [0x60, 99, 0, 0xF7]) and out[-1][4] == 0x65, "a genre that does not exist: nothing answered")
    P = B._patterns_module()
    check(P.GENRES[0] == "TECHNO" and P.GENRES[14] == "BALANI" and P.GENRES[20] == "BAILEFUNK" and P.GENRES[21] == "MERENGUE" and len(P.GENRES) == 22 and P.PARTS.index("VOX") == 25 and P.PARTS.index("BALAFON") == 26 and P.PARTS.index("CLAP") == 9, "the names in the FM-1's order (0.29: the BALAFON)")
    gen = os.path.join(ROOT, "tools", "hub", "patterns")
    check(sorted(f for f in os.listdir(gen) if f.endswith(".txt")) == sorted("%s.txt" % g for g in P.GENRES) and P.Patterns(d, stock=gen).summary()["TECHNO"].get("KICK") == 12,
          "the stock library: a file a genre, 12 more kicks for TECHNO (%s)" % P.Patterns(d, stock=gen).summary()["TECHNO"].get("KICK"))
    check(sorted(os.listdir(os.path.join(gen, "retired"))) == sorted("%s.txt" % g for g in P.RETIRED) and set(P.RETIRED.values()) <= set(P.GENRES),
          "0.29: the genres that left, as the last version that had them had them - 0.28's four, and (0.38) EXPERIMENTAL and ELECTRO (to tell yours from the stock's)")
    # 0.37.2: the live's vocabulary is the Pi's first of a part: DUB TECHNO's BASS #13 on the FM-1 is its first dub bass
    out2 = []
    real = B.PatternLib(os.path.join(d, "nobody"), out2.append, log=lambda x: None, stock=gen)
    dt, bass = P.GENRES.index("DUBTECHNO"), P.PARTS.index("BASS")
    real.fm1_sysex(H + [0x60, dt, bass, 0xF7])
    vb = [(t, n) for _, p, t, n in P.parse(P.Patterns(d, stock=gen).vocab("DUBTECHNO")) if p == "BASS"]
    check(len(vb) == 6 and out2[-1] == H + [0x61, dt, bass, 18, 0, 0xF7], "0.37.2: DUB TECHNO's bass on the Pi: the vocabulary's 6 and the stock's 12 (%s)" % out2[-1:])
    real.fm1_sysex(H + [0x62, dt, bass, 0, 0, 0xF7])
    check(out2[-1] == H + [0x63, dt, bass, 0, 0, 32, 1] + [ord(c) for c in vb[0][0]] + [ord(c) for c in vb[0][1]] + [0xF7],
          "... the Pi's first is the vocabulary's first: the FM-1's BASS #13 (%s)" % out2[-1][7:15])


def t_progressions():
    """0.11: the Pi's chord progressions over SysEx: how many of a genre and mood, the I-th by likeness, one to keep"""
    import tempfile
    import re as _re
    d = tempfile.mkdtemp()
    stock = os.path.join(d, "stock")
    os.makedirs(stock)
    open(os.path.join(stock, "TECHNO.txt"), "w").write(
        "# a comment\nDARK\ti bII\nEPIC\ti bVI bVII i\tthe big one\nDARK\ti\nEPIC\tbVI bVII i i\nSAD\ti iv bVI v\nNOPE\ti\nDARK\tnot a chord\n")
    out = []
    lib = B.ProgLib(os.path.join(d, "mine"), out.append, log=lambda x: None, stock=stock)
    P = lib.P
    H = B.SX_HEAD
    EPIC, DARK, ANY = P.MOODS.index("EPIC"), P.MOODS.index("DARK"), 0
    check(lib.fm1_sysex(H + [0x66, 0, EPIC, 0xF7]) and out[-1] == H + [0x67, 0, EPIC, 2, 0, 0xF7], "how many TECHNO EPIC: 2 (%s)" % out[-1:])
    check(lib.fm1_sysex(H + [0x66, 0, ANY, 0xF7]) and out[-1] == H + [0x67, 0, ANY, 5, 0, 0xF7], "all of TECHNO: 5 (the lines that are none left out)")
    sh = lambda k: P.SHAPE_CH + k
    MIN, MAJ = 5, 4
    # ref: bVI bVII i (the order of likeness: 'bVI bVII i i' before 'i bVI bVII i')
    ref = [8, sh(MAJ), 10, sh(MAJ), 0, sh(MIN)]
    lib.fm1_sysex(H + [0x68, 0, EPIC, 0, 0, 3] + ref + [0xF7])
    check(out[-1] == H + [0x69, 0, EPIC, 0, 0, 4, EPIC] + [8, sh(MAJ), 0, 0, 10, sh(MAJ), 0, 0, 0, sh(MIN), 0, 0, 0, sh(MIN), 0, 0] + [0xF7],
          "the EPIC most like bVI bVII i first (%s)" % out[-1])
    lib.fm1_sysex(H + [0x68, 0, EPIC, 0, 0, 0, 0xF7])
    check(out[-1][9:11] == [4, EPIC] and out[-1][11:13] == [0, sh(MIN)], "no chords to be like: the file's order (%s)" % out[-1])
    lib.fm1_sysex(H + [0x68, 0, EPIC, 5, 0, 0, 0xF7])
    check(out[-1] == H + [0x69, 0, EPIC, 5, 0, 0, 0, 0xF7], "no such one: N 0")
    # keep one: ii7:8 V7:8 Imaj7 pushed, SATISFYING
    SAT = P.MOODS.index("SATISFYING")
    rows = [2, sh(13), 8, 0, 7, sh(12), 8, 0, 0, sh(14), 16, 1]
    lib.fm1_sysex(H + [0x6A, 0, SAT, 3] + rows + [0xF7])
    check(out[-1] == H + [0x6B, 0, SAT, 0, 0, 0, 0xF7] and os.path.isfile(os.path.join(d, "mine", "TECHNO.txt")), "kept as the first SATISFYING (%s)" % out[-1])
    text = open(os.path.join(d, "mine", "TECHNO.txt")).read()
    check("SATISFYING\tii7:8 V7:8 Imaj7:16^1" in text and "EPIC\ti bVI bVII i\tthe big one" in text, "written as words, the stock's lines kept (%s)" % text.splitlines()[-1])
    lib.fm1_sysex(H + [0x6A, 0, SAT, 1, 40, sh(MAJ), 0, 0, 0xF7])
    check(out[-1][:8] == H + [0x6B, 0, SAT, 2], "a root that is none: not kept (CODE 2)")
    check(not lib.fm1_sysex(H + [0x60, 0, 0, 0xF7]) and not lib.fm1_sysex(H + [0x21, 0, 0xF7]), "the patterns' frames are not the progressions'")
    # the words: every shape there and back; the FM-1's names
    for k in P.SHAPES:
        for semi in range(12):
            r = (semi, P.SHAPE_CH + k, 0, 0)
            if P.chord(P.chord_name(*r)) != r:
                check(False, "shape %d semi %d: %s" % (k, semi, P.chord_name(*r)))
    check(P.parse("bVImaj7:8^1 i9 Vsus4 #ivo viim7b5") == [(8, sh(14), 8, 1), (0, sh(22), 0, 0), (7, sh(9), 0, 0), (6, sh(6), 0, 0), (11, sh(17), 0, 0)], "the words")
    src = open(os.path.join(ROOT, "firmware", "src", "sagga_seq_core.c")).read()
    names = _re.search(r'sq_mood_name\(uint8_t m\)\s*\{\s*static const char \*const N\[SQ_MOODS\] = \{([^}]*)\}', src)
    check(names and [x.strip().strip('"') for x in names.group(1).replace("\n", " ").split(",") if x.strip()] == P.MOODS, "the moods in the FM-1's order")
    hdr = open(os.path.join(ROOT, "firmware", "src", "sagga_seq_core.h")).read()
    ch = _re.search(r"enum \{ SQ_CH_OFF = 0,([^}]*)SQ_CH_COUNT \}", hdr).group(1)
    check(len([x for x in ch.split(",") if x.strip()]) == len(P.SHAPES) and _re.search(r"#define SQ_HSHAPE_CH (\d+)u", hdr).group(1) == str(P.SHAPE_CH),
          "the shapes: as many as the FM-1's, from SQ_HSHAPE_CH + 1")
    pip = open(os.path.join(ROOT, "firmware", "src", "sagga_pipat.c")).read()
    check("SX_PROG_ASK = 0x66, SX_PROG_COUNT = 0x67, SX_PROG_GET = 0x68, SX_PROG = 0x69, SX_PROG_PUT = 0x6A, SX_PROG_SAVED = 0x6B" in pip
          and (B.SX_PROG_ASK, B.SX_PROG_SAVED) == (0x66, 0x6B), "the commands as the FM-1 has them")
    gen = os.path.join(ROOT, "tools", "hub", "progressions")
    summ = P.Progressions(d, stock=gen).summary()
    check(sorted(f for f in os.listdir(gen) if f.endswith(".txt")) == sorted("%s.txt" % g for g in P.GENRES) and sum(summ["TECHNO"].values()) >= 30 and summ["TRANCE"].get("EPIC", 0) >= 6
          and sorted(os.listdir(os.path.join(gen, "retired"))) == sorted("%s.txt" % g for g in P.RETIRED),
          "the stock: a file a genre, 30 or more for TECHNO, EPIC ones for TRANCE (%s)" % summ["TRANCE"])



def t032_library_112():
    """0.32: the FM-1's LIB view shows 112 files (rows 1-7): the list the bridge gives goes to 112 (0.5-0.31: 64)"""
    import tempfile
    d = tempfile.mkdtemp()
    for k in range(1, 121):
        open(os.path.join(d, "%d-set.sgq" % k), "wb").write(B.PROJECT_MAGIC + bytes(10))
    names = B.library_files(d)
    check(B.LIB_MAX == 112 and len(names) == 112 and names[0] == "1-set.sgq" and names[-1] == "112-set.sgq",
          "120 files: the first 112 by their names (%d, %s .. %s)" % (len(names), names[:1], names[-1:]))
    sent = []
    lib = B.Library(d, sent.append, writer=B.BootWriter(d, run=lambda c: None, mounts=lambda: [("/", ["rw"])]), log=lambda x: None)
    for i in (0, 111, 112):                                       # (the FM-1 asks from 0: the list is read then)
        lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_LIST, i, 0, 0xF7])
    check(len(sent) == 2 and sent[0][5:7] == [0, 112] and sent[1][5:7] == [111, 112] and bytes(sent[1][7:-1]) == b"112-set",
          "the list: 112 files; entry 112 (its index 111) is there, one past it is not answered (%s)" % [x[5:7] for x in sent])

def t0322_elsewhere():
    """0.32.2: a project another program on the Pi asked the FM-1 for (the banco's copy before a prova, an --export by
    hand) is not the library's - no file, and no SAVED ON THE PI on the FM-1's screen (it covered the banco's question:
    the first asking of every prova went unanswered). The grid's own SAVE and the editor's export always are."""
    import contextlib
    import io
    import json
    import tempfile
    import types
    d = tempfile.mkdtemp()
    ctl, lib_dir = os.path.join(d, "control"), os.path.join(d, "lib")
    os.makedirs(lib_dir)
    word = os.path.join(ctl, B.ELSEWHERE)
    sent, said = [], []
    w = B.BootWriter(lib_dir, run=lambda c: None, mounts=lambda: [("/", ["rw"])])
    lib = B.Library(lib_dir, sent.append, writer=w, log=said.append)
    control = B.Control(lib, folder=ctl, log=said.append)
    lib.elsewhere = control.export_elsewhere
    frames = B.dump_frames(B.PROJECT_MAGIC + bytes(range(256)) * 20)

    def dump(now):
        for f in frames:
            lib.fm1_sysex(f, now)

    def files():
        return sorted(n for n in os.listdir(lib_dir) if n.endswith(".sgq"))
    answers = lambda: [m for m in sent if m[:5] == B.SX_HEAD + [B.SX_LIB_ANSWER]]
    check(len(frames) > 3, "(a project in several messages: %d)" % len(frames))
    dump(1.0)
    check(len(files()) == 1 and len(answers()) == 1 and answers()[-1][5] == 0,
          "nobody said anything: a project the FM-1 gives by itself (EXPORT on its keys) is saved and answered, as always (%s)" % files())
    check(B.export_elsewhere_mark(ctl) is True and os.path.exists(word), "another program says the next project is its own: the word is in the bridge's folder")
    dump(2.0)
    check(len(files()) == 1 and len(answers()) == 1 and not os.path.exists(word) and "another program" in said[-1] and "not saved" in said[-1],
          "... that project: no file, no answer to the FM-1 (no SAVED ON THE PI), said in the log; the word is used up (%s; %r)" % (files(), said[-1]))
    dump(3.0)
    check(len(files()) == 2 and len(answers()) == 2, "... once: the project after it is the library's again (%s)" % files())
    # the grid's own SAVE while a word waits: the library's - and the word still waits for the image it was said for
    B.export_elsewhere_mark(ctl)
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_SAVE] + B.put7(B.LIB_NEW, 2) + [0xF7], 4.0)
    dump(4.5)
    check(len(files()) == 3 and os.path.exists(word), "SAVE on the grid (a new file) with a word waiting: saved; the word is not used (%s)" % files())
    dump(5.0)
    check(len(files()) == 3 and not os.path.exists(word), "... the next one, which nobody asked the library for, is the other program's")
    names = B.library_files(lib_dir)
    B.export_elsewhere_mark(ctl)
    lib.files = []
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_SAVE] + B.put7(1, 2) + [0xF7], 6.0)
    dump(6.5)
    check(len(files()) == 3 and lib.saved_path and os.path.basename(lib.saved_path) == names[1] and os.path.exists(word),
          "SAVE on the grid over a file, a word waiting: written over (%s)" % os.path.basename(lib.saved_path or ""))
    # the hub's editor (the control folder's own request)
    with open(os.path.join(ctl, "bridge-req.json"), "w") as f:
        f.write(json.dumps({"id": "e1", "op": "export", "file": "from-the-editor.sgq"}))
    control.tick(10.0)
    check(sent[-1] == B.export_request(None), "the editor asks for the FM-1's project: the bridge asks the FM-1")
    dump(10.5)
    control.tick(10.6)
    ans = json.loads(open(os.path.join(ctl, "bridge-ans-e1.json")).read())
    check("from-the-editor.sgq" in files() and ans["ok"] is True and os.path.exists(word),
          "... the image is saved under the editor's name, a word waiting or not (%s %s)" % (ans, files()))
    os.unlink(word)
    # a SAVE whose project never came (the FM-1 was busy), long ago: it does not make a later image the library's
    lib.fm1_sysex(B.SX_HEAD + [B.SX_LIB_SAVE] + B.put7(B.LIB_NEW, 2) + [0xF7], 20.0)
    B.export_elsewhere_mark(ctl)
    n = len(files())
    dump(20.0 + B.MINE_S + 1.0)
    check(len(files()) == n and not os.path.exists(word), "a SAVE whose project never came, MINE_S ago: the image that comes now is the other program's")
    # the word's age, by this computer's monotonic clock
    B.export_elsewhere_mark(ctl, clock=lambda: 500.0)
    check(control.export_elsewhere(clock=lambda: 500.0 + B.ELSEWHERE_S - 1.0) is True and not os.path.exists(word), "a word said %.0f s ago still counts" % (B.ELSEWHERE_S - 1))
    B.export_elsewhere_mark(ctl, clock=lambda: 500.0)
    check(control.export_elsewhere(clock=lambda: 500.0 + B.ELSEWHERE_S + 1.0) is False and not os.path.exists(word), "... an older one does not, and is taken away")
    B.export_elsewhere_mark(ctl, clock=lambda: 500.0)
    check(control.export_elsewhere(clock=lambda: 20.0) is False and not os.path.exists(word), "... nor one from before this start of the Pi (the clock began again)")
    with open(word, "w") as f:
        f.write("not a number")
    check(control.export_elsewhere() is False and not os.path.exists(word), "a word that says nothing: taken away, not counted")
    check(control.export_elsewhere() is False, "no word: no")
    check(B.export_elsewhere_mark(os.path.join(d, "no-such-folder")) is False, "no bridge has run on this computer (no folder): nothing to tell, no error")
    n = len(files())
    dump(30.0)
    check(len(files()) == n + 1, "and after all that, a project the FM-1 gives by itself is saved")
    # --export by hand says the word before it asks (a bridge that runs hears the same image)
    lp = "Felucca 2:Felucca 2 MIDI 1 36:0"

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)
    seen = []

    class Port:
        def __init__(self, cb=None): self.cb = cb
        def send(self, m):
            seen.append((os.path.exists(word), m.bytes()))
        def close(self): pass
    fake = types.SimpleNamespace(get_input_names=lambda: [lp], get_output_names=lambda: [lp], Message=Msg,
                                 open_input=lambda name, callback=None: Port(callback), open_output=lambda name: Port())
    a = types.SimpleNamespace(fm1=B.FM1_PATTERN, port="auto", import_file=None, export=0, out=None, dump_dir=lib_dir)
    real_dir, real_time = B.CONTROL_DIR, B.time.monotonic
    B.CONTROL_DIR = ctl
    t = [0.0]

    def fast():                                                  # (--export waits ten seconds for the FM-1: not here)
        t[0] += 1.0
        return real_time() + t[0]
    B.time.monotonic = fast
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            rc = B.one_shot(a, fake, [lp], [lp])
    finally:
        B.CONTROL_DIR, B.time.monotonic = real_dir, real_time
    check(rc == 1 and seen and seen[0] == (True, B.export_request(None)), "--export: the word is said before the FM-1 is asked (%s %s)" % (rc, seen[:1]))


def t033_grid():
    """0.33: what left the grid dark on the Pi after a Launchpad was plugged in again. A bridge with no Launchpads never
    tells the FM-1 a grid is there; a look that did not find a device /proc shows is done again; the start is said
    again a moment later, and whenever the FM-1 falls silent; left and right are the USB sockets', not the order the
    Launchpads came in."""
    import contextlib
    import io
    import types
    import time as real_time
    # -- the Bridge with no grid, and the start said again
    lp_log, fm_log = [], []
    b = B.Bridge(lambda i, m: lp_log.append((i, list(m))), lambda m: fm_log.append(list(m)), model="mini", grid=False)
    b.start(0.0)
    for k in range(1, 40):
        b.tick(k * 0.25)
    b.again()
    b.stop()
    check(fm_log == [[0xBF, 118, 0]] and not lp_log, "a bridge with no Launchpads: the FM-1 hears one detach - no attach, no keep-alive in ten "
          "seconds, nothing at the end - and no Launchpad is written to (%s, %d)" % (fm_log, len(lp_log)))
    lp_log, fm_log = [], []
    b = B.Bridge(lambda i, m: lp_log.append((i, list(m))), lambda m: fm_log.append(list(m)), model="mini", heal_s=0)
    b.start(0.0)
    b.fm1_in([0x9F, 0, 3]); b.fm1_in([0x9F, 8, 5])              # a pad of each half lit
    b.tick(0.1)
    n0 = len(lp_log)
    b.again()
    b.tick(0.2)
    after = lp_log[n0:]
    check(fm_log == [[0xBF, 118, 127], [0xBF, 118, 127]], "again(): the FM-1 is asked for the whole grid once more, an attach of 127 (%s)" % fm_log)
    check([m for i, m in after if i == 0][:2] == [[0xB0, 0, 0], [0xB0, 0, 1]] and [m for i, m in after if i == 1][:2] == [[0xB0, 0, 0], [0xB0, 0, 1]],
          "... each Launchpad is set up again (the first Mini: its reset, its layout) (%s)" % after[:4])
    lit = [m for i, m in after if m[0] == 0x90 and m[2] != 12]
    check(len(lit) == 2, "... and the lights that were on are sent again (%s)" % lit)
    n1, f1 = len(lp_log), len(fm_log)
    b.again(init=False)
    b.tick(0.3)
    check(not [m for i, m in lp_log[n1:] if m[0] == 0xB0] and fm_log[f1:] == [[0xBF, 118, 127]] and len([m for i, m in lp_log[n1:] if m[0] == 0x90 and m[2] != 12]) == 2,
          "again(init=False), the FM-1 silent: asked again, the lights sent again, the Launchpads not reset (no flash)")

    # -- GridWait: when a bridge with no grid looks at the ports
    one = {14: "Midi Through", 36: "Felucca 2", 20: "Launchpad Mini"}
    two = dict(one); two[24] = "Launchpad Mini"
    w = B.GridWait(dict(one), "Launchpad")
    looks = [t for t in range(0, 40) if w.due(float(t), dict(one))]
    check(looks == [], "one Launchpad, nothing changing: no look, ever (%s)" % looks)
    looks = [t for t in range(40, 100) if w.due(float(t), dict(two))]
    check(looks[:6] == [40, 41, 42, 43, 44, 45] and looks[6:] == [55, 65, 75, 85, 95],
          "the second one comes, and the looks do not find it: a look at once, %d more a second apart, then one every %d s - until 0.32 "
          "it was that one look, for good (%s)" % (B.LOOK_AGAIN, B.LOOK_SLOW, looks))
    w = B.GridWait(dict(one), "Launchpad")
    synth = dict(one); synth[40] = "MicroFreak"
    looks = [t for t in range(0, 30) if w.due(float(t), dict(synth))]
    check(looks == [0], "a synth comes (one Launchpad still): the one look of a change, as since 0.23.2 (%s)" % looks)
    w = B.GridWait(None, "Launchpad")
    looks = [t for t in range(0, 10) if w.due(float(t), None)]
    check(looks == [0, 3, 6, 9], "no /proc (not a Pi): a look every three seconds, as 0.15 did (%s)" % looks)
    check(B.clients_like(two, "Launchpad") == 2 and B.clients_like({36: "Felucca Update"}, B.FM1_PATTERN, B.FM1_UPDATE) == 0
          and B.clients_like({36: "Felucca 2"}, B.FM1_PATTERN, B.FM1_UPDATE) == 1 and B.clients_like(None, "x") == 0,
          "clients_like: the devices of a name (the FM-1's update loader is not the FM-1)")

    # -- wait_ports: the FM-1 is in /proc and the look did not name its ports yet
    seen = {14: "Midi Through"}
    world = {14: "Midi Through", 36: "Felucca 2"}
    looks, n = [], [0]

    def look():
        looks.append(n[0])
        return (["Felucca 2:Felucca 2 MIDI 1 36:0"], ["Felucca 2:Felucca 2 MIDI 1 36:0"]) if len(looks) >= 3 else ([], [])

    def read():
        n[0] += 1
        return dict(world)
    have = lambda i, o: bool(B.fm1_ports(i, B.FM1_PATTERN) and B.fm1_ports(o, B.FM1_PATTERN))
    got = B.wait_ports(have, look, dict(seen), read=read, sleep=lambda x: None, every=1.0, settle=0.5,
                       there=lambda c: B.clients_like(c, B.FM1_PATTERN, B.FM1_UPDATE) > 0)
    check(len(looks) == 3 and have(got[0], got[1]), "the FM-1 came and two looks did not name its ports: looked at again, found at the third "
          "(until 0.32: one look, and the bridge waited for ever) (%s)" % looks)
    looks[:] = []; n[0] = 0
    world2 = {14: "Midi Through", 36: "Felucca Update"}
    turns = [0]

    def read2():
        turns[0] += 1
        if turns[0] > 60:
            raise KeyboardInterrupt()
        return dict(world2)
    try:
        B.wait_ports(have, lambda: (looks.append(1), ([], []))[1], dict(seen), read=read2, sleep=lambda x: None, every=1.0, settle=0.5,
                     there=lambda c: B.clients_like(c, B.FM1_PATTERN, B.FM1_UPDATE) > 0)
    except KeyboardInterrupt:
        pass
    check(len(looks) == 1, "the FM-1's update loader comes (a firmware being installed): the one look of a change and no more - no ALSA "
          "client is made again and again next to an install (%d looks)" % len(looks))

    # -- the sides: the USB sockets
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "devices", "usb1", "1-1", "1-1.3", "1-1.3:1.0"))
    os.makedirs(os.path.join(d, "devices", "usb1", "1-1", "1-1.2", "1-1.2:1.0"))
    os.makedirs(os.path.join(d, "devices", "platform", "soc", "bcm2835-audio"))
    os.makedirs(os.path.join(d, "sound", "card0")); os.makedirs(os.path.join(d, "sound", "card1")); os.makedirs(os.path.join(d, "sound", "card2"))
    os.symlink(os.path.join(d, "devices", "platform", "soc", "bcm2835-audio"), os.path.join(d, "sound", "card0", "device"))
    os.symlink(os.path.join(d, "devices", "usb1", "1-1", "1-1.3", "1-1.3:1.0"), os.path.join(d, "sound", "card1", "device"))
    os.symlink(os.path.join(d, "devices", "usb1", "1-1", "1-1.2", "1-1.2:1.0"), os.path.join(d, "sound", "card2", "device"))
    sys_snd = os.path.join(d, "sound")
    check(REAL_SOCKET(20, sys_snd) == "1-1.3" and REAL_SOCKET(24, sys_snd) == "1-1.2" and REAL_SOCKET(25, sys_snd) == "1-1.2",
          "usb_socket: ALSA client 20 is card 1, 24 (and 25) card 2 - the socket is the USB path of the card's device (%s %s)"
          % (REAL_SOCKET(20, sys_snd), REAL_SOCKET(24, sys_snd)))
    check(REAL_SOCKET(16, sys_snd) is None and REAL_SOCKET(28, sys_snd) is None and REAL_SOCKET(14, sys_snd) is None and REAL_SOCKET(None, sys_snd) is None
          and REAL_SOCKET(129, sys_snd) is None, "... a card that is not on USB, a card that is not there, a client that is no card's: None")
    P = B.plan_sides
    kept = {"left": "1-1.2", "right": "1-1.3"}
    check(P(["1-1.2", "1-1.3"], None) == (False, kept), "no file yet: as they come (ALSA's order, as until 0.32), and that is kept")
    check(P(["1-1.2", "1-1.3"], kept) == (False, None), "as kept: nothing to do")
    check(P(["1-1.3", "1-1.2"], kept) == (True, None), "they came in the other order: exchanged - the left one is the one in the left one's socket")
    check(P(["1-1.2", "1-1.4"], kept) == (False, {"left": "1-1.2", "right": "1-1.4"}) and P(["1-1.4", "1-1.2"], kept) == (True, {"left": "1-1.2", "right": "1-1.4"}),
          "the right one moved to another socket: the left one keeps its side, the new socket is kept")
    check(P(["1-1.3", "1-1.5"], kept) == (True, {"left": "1-1.5", "right": "1-1.3"}) and P(["1-1.5", "1-1.3"], kept) == (False, {"left": "1-1.5", "right": "1-1.3"}),
          "the left one moved: the right one keeps its side")
    check(P(["1-1.5", "1-1.6"], kept) == (False, {"left": "1-1.5", "right": "1-1.6"}), "both elsewhere: as they come, kept")
    check(P([None, "1-1.3"], kept) == (False, None) and P(["1-1.3", None], kept) == (False, None) and P(["1-1.3", "1-1.3"], kept) == (False, None),
          "a socket that is not known: ALSA's order, nothing kept")
    sf = os.path.join(d, "grid_sides.json")
    open(sf, "w").write('{"left": "1-1.2", "right": "1-1.3"}\n')
    check(B.load_sides(sf) == kept and B.load_sides(os.path.join(d, "nothing.json")) is None, "load_sides: the file, or None")
    for bad in ('{"left": "1-1.2"}', '{"left": "a", "right": "a"}', 'not json', '[1, 2]', '{"left": 1, "right": 2}'):
        open(sf, "w").write(bad)
        check(B.load_sides(sf) is None, "load_sides: a file that is not right is no file (%s)" % bad)

    # -- main(): the whole of it
    lp = ["Launchpad Mini:Launchpad Mini MIDI 1 20:0", "Launchpad Mini:Launchpad Mini MIDI 1 24:0"]
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    def run_main(world, stop_time, dump, sockets=None, fm1_says=None):
        """world(fake time) -> (ALSA devices, port names); Ctrl-C at fake second stop_time; sockets: {client: USB socket};
        fm1_says(fake time): the FM-1 sends a light then (its tenth-of-a-second refresh)"""
        log, looks, clock, stopped, cbs, states, said = [], [0], [0.0], [], {}, [], [-1]

        class Port:
            def __init__(self, name, callback=None):
                self.name = name
                if callback is not None:
                    cbs[name] = callback
            def send(self, m): log.append((self.name, m.bytes(), clock[0]))
            def close(self): pass

        def names():
            looks[0] += 1
            return list(world(clock[0])[1])

        def monotonic():
            clock[0] += 0.25
            if fm1_says and fm in cbs and int(clock[0]) != said[0] and fm1_says(clock[0]):   # (once a fake second)
                said[0] = int(clock[0])
                cbs[fm](Msg([0x9F, 0, 3]))
            if clock[0] >= stop_time and not stopped:
                stopped.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        fake = types.SimpleNamespace(get_input_names=names, get_output_names=lambda: list(world(clock[0])[1]),
                                     open_input=lambda name, callback=None, virtual=False: Port(name, callback),
                                     open_output=lambda name, virtual=False: Port(name), Message=Msg)
        sys.modules["mido"] = fake
        keep = (real_time.monotonic, B.alsa_clients, B.alsa_links, B.usb_socket, B.write_state, B.WAIT_EVERY_S, B.WAIT_SETTLE_S)
        real_time.monotonic, B.alsa_clients, B.alsa_links = monotonic, (lambda *a, **k: dict(world(clock[0])[0])), (lambda *a, **k: None)
        B.usb_socket = (lambda client, sysfs=None: (sockets or {}).get(client))
        B.write_state = lambda st, path=None: states.append(dict(st))
        B.WAIT_EVERY_S, B.WAIT_SETTLE_S = 0.0, 0.0
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--model", "mini", "--frame", "--dump-dir", dump])
        finally:
            real_time.monotonic, B.alsa_clients, B.alsa_links, B.usb_socket, B.write_state, B.WAIT_EVERY_S, B.WAIT_SETTLE_S = keep
            del sys.modules["mido"]
        return rc, log, looks[0], out.getvalue(), err.getvalue(), states

    full = ({14: "Midi Through", 20: "Launchpad Mini", 24: "Launchpad Mini", 36: "Felucca 2"}, lp + [fm])
    # the Launchpads are in /proc, mido names their ports only later: a restart with the grid all the same
    def late_names(t):
        return (full[0], [fm]) if t < 6.0 else full
    rc, log, looks, out, err, states = run_main(late_names, 60.0, tempfile.mkdtemp())
    check(rc == 1 and "two Launchpads are here now" in err and 2 < looks <= 2 + B.LOOK_AGAIN + 1,
          "two Launchpads in /proc whose ports mido cannot name yet: the bridge runs without a grid, looks again, and ends for a restart with "
          "them when it can - until 0.32 it looked once and stayed without a grid until the FM-1 was switched off (rc %s, %d looks, %r)" % (rc, looks, err[-70:]))
    check([m for q, m, _ in log if q == fm] == [[0xBF, 118, 0]] and states and states[0]["mode"] == "headless",
          "... and meanwhile the FM-1 was told there is no grid (GRID LOST, not GRID ATTACHED) (%s)" % [m for q, m, _ in log if q == fm])
    # the sides: kept the first time, kept to at the next start whatever the order
    dump = tempfile.mkdtemp()
    rc, log, looks, out, err, states = run_main(lambda t: full, 1.5, dump, sockets={20: "1-1.2", 24: "1-1.3"})
    check(rc == 0 and B.load_sides(os.path.join(dump, B.SIDES_FILE)) == {"left": "1-1.2", "right": "1-1.3"} and "left Launchpad: in %r" % lp[0] in out
          and "kept now" in out, "the first start: the Launchpad ALSA numbers first is the left one, and its socket is kept (%r)" % out[:140])
    check(states and states[0]["mode"] == "grid" and states[0]["left"] == lp[0] and states[0]["right"] == lp[1], "the state for the hub's page: grid, the two ports")
    rc, log, looks, out, err, states = run_main(lambda t: full, 1.5, dump, sockets={20: "1-1.3", 24: "1-1.2"})
    check(rc == 0 and "left Launchpad: in %r" % lp[1] in out and "right Launchpad: in %r" % lp[0] in out and "as kept" in out,
          "the next start the Pi finds them in the other order: the left one is still the one in the left socket (until 0.32: exchanged, and "
          "with --frame the grid looked turned) (%r)" % out[:200])
    first = [(q, m) for q, m, _ in log if q in lp][:2]
    check(states[0]["left"] == lp[1], "... the state says so")
    rc, log, looks, out, err, states = run_main(lambda t: full, 1.5, dump)
    check(rc == 0 and "left Launchpad: in %r" % lp[0] in out and "not known" in out and B.load_sides(os.path.join(dump, B.SIDES_FILE)) == {"left": "1-1.2", "right": "1-1.3"},
          "sockets that cannot be read: ALSA's order as until 0.32, and the file is not touched")
    # the start said again; the FM-1 silent
    rc, log, looks, out, err, states = run_main(lambda t: full, 14.0, tempfile.mkdtemp(), fm1_says=lambda t: t < 6.0)
    attaches = [round(t, 2) for q, m, t in log if q == fm and m == [0xBF, 118, 127]]
    check(len(attaches) >= 2 and attaches[1] - attaches[0] <= B.AGAIN_S + 1.0, "the grid's start is said again %g s after it: a second attach of 127 (%s)" % (B.AGAIN_S, attaches))
    quiet = [t for t in attaches if t > 6.0]
    check(len(quiet) >= 1 and quiet[0] - 6.0 <= B.SILENT_S + 1.5 and "the FM-1 sends no light" in err and rc == 0,
          "the FM-1 sends no light for %g s: it is asked for the grid again - the bridge goes on (%s; rc %s)" % (B.SILENT_S, quiet, rc))
    resets = [t for q, m, t in log if q == lp[0] and m == [0xB0, 0, 0]]
    check(len(resets) == 3, "... the Launchpads are reset at the start, at the start said again, at the end - not when the FM-1 is silent (%s)" % resets)
    rc, log, looks, out, err, states = run_main(lambda t: full, 14.0, tempfile.mkdtemp(), fm1_says=lambda t: True)
    check(len([1 for q, m, t in log if q == fm and m == [0xBF, 118, 127]]) == 2 and "sends no light" not in err,
          "an FM-1 that goes on sending its lights is asked twice in all: the start, the start again")


def t036_pattern_sender():
    """0.36: the editor's patterns into the project that plays - frames, answers, a pattern left out, retries, a launch"""
    data = bytes(range(256)) * 5 + bytes(136)                                # 64 steps of 22 bytes and the record of 8: 1416
    fr = B.lp_frames(2, 4, data, 0, 16, 22)
    check(len(fr) == 6 and all(len(f) <= 320 for f in fr) and fr[0][:12] == B.SX_HEAD + [B.SX_LP_PUT, 2, 4, 0, 6, 22, 0, 16]
          and b"".join(B.unpack7(f[12:-2]) for f in fr) == data,
          "a pattern is six pieces, each well under the FM-1's 640 bytes, the bytes as they were (%s)" % [len(f) for f in fr])
    check(B.lp_go_frame(4, 0b100000000011) == B.SX_HEAD + [B.SX_LP_GO, 4, 3, 16, 0xF7], "the launch: the pattern, the tracks in 14 bits")

    def go(fm, pats, launch=None, until=5.0):
        sent, t = [], 0.0

        def send(m):
            sent.append(m)
            fm.rx(list(m))
        snd = B.PatternSender(pats, send, launch, timeout=0.5)
        snd.start(t)
        while snd.state == "sending" and t < until:
            replies, fm.replies = fm.replies, []
            for r in replies:
                snd.feed(r, t)
            t += 0.05
            snd.tick(t)
        return snd, sent
    a, b2 = bytes(1416), bytes([1]) * 1416
    fm = FakeFM1()
    fm.play = {0: 0, 1: 0}
    snd, sent = go(fm, [(0, 4, a, 0, 16, 22), (1, 4, b2, 0, 32, 22)], (4, 3))
    check(snd.state == "done" and fm.pats == {(0, 4): a, (1, 4): b2} and snd.results == [(0, 4, 0), (1, 4, 0)] and snd.went == 2
          and fm.went == [(4, 3)] and len(sent) == 13,
          "two patterns, then the launch: all in, launched on 2 tracks, 13 messages (%s %s %d)" % (snd.state, snd.results, len(sent)))
    check(snd.summary() == "in the FM-1: T1 P5, T2 P5; P5 launched on 2 tracks at the QUANTISE", "... said (%s)" % snd.summary())
    fm = FakeFM1()
    fm.play = {0: 4}
    snd, sent = go(fm, [(0, 4, a, 0, 16, 22), (1, 4, b2, 0, 16, 22)])
    check(snd.state == "done" and snd.results == [(0, 4, 1), (1, 4, 0)] and list(fm.pats) == [(1, 4)] and "T1 P5 left out: the track plays that pattern" in snd.summary(),
          "the pattern track 1 plays: left out (it answers 1 at the first piece), the other goes (%s)" % snd.summary())
    fm = FakeFM1()
    fm.lp_damage, fm.lp_lose = {2}, {5}
    snd, sent = go(fm, [(0, 2, a, 0, 16, 22)])
    check(snd.state == "done" and fm.pats == {(0, 2): a} and len(sent) == 6 + 3 + 1,
          "a damaged piece: the pattern again from its first; the last one's answer lost: sent again, kept once (%d messages)" % len(sent))
    fm = FakeFM1()
    snd, sent = go(fm, [(0, 2, a[:64 * 18 + 8], 0, 16, 18)])
    check(snd.state == "failed" and snd.code == 5 and "same version" in snd.error and not fm.pats, "another step size: it stops, said (%s)" % snd.error)
    snd, sent = go(FakeFM1(), [], (2, 1))
    check(snd.state == "done" and snd.went == 1 and snd.summary() == "P3 launched on 1 track at the QUANTISE", "a launch alone (%s)" % snd.summary())
    snd = B.PatternSender([(0, 2, a, 0, 16, 22)], lambda m: None, timeout=0.5, tries=2)
    snd.start(0.0)
    for k in range(1, 8):
        snd.tick(k * 0.5)
    check(snd.state == "failed" and "does not answer" in snd.error, "an FM-1 that does not answer: given up after the tries (%s)" % snd.error)
    for bad in ({"pats": [{"t": 12, "p": 0, "s": 0, "l": 16, "sz": 22, "hex": "00"}]}, {"pats": [{"t": 0, "p": 8, "s": 0, "l": 16, "sz": 22, "hex": "00"}]},
                {"pats": []}, {"go": {"p": 9, "mask": 1}}, {"pats": [{"t": 0, "p": 0, "s": 0, "l": 16, "sz": 22, "hex": "zz"}]}):
        try:
            B.lp_request(bad)
            check(False, "refused: %s" % bad)
        except (ValueError, KeyError, TypeError):
            check(True, "refused")
    pats, launch = B.lp_request({"pats": [{"t": 1, "p": 3, "s": 0, "l": 32, "sz": 22, "hex": "00" * 1416}], "go": {"p": 3, "mask": 2}})
    check(pats == [(1, 3, bytes(1416), 0, 32, 22)] and launch == (3, 2), "a request read (%s %s)" % (pats[0][:2], launch))


def t036_patterns_firmware():
    """0.36: the converter's bytes, the bridge's frames, the real firmware (host simulator): the pattern goes in while the
    FM-1 plays, the one it plays refused, the launch at the QUANTISE"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    try:
        image = S.sgq_image(["step 0,4,%d flags - 3" % k for k in (2, 6, 10)] + ["step 0,4,%d note 0 67" % k for k in (2, 6, 10)])
        d = tempfile.mkdtemp()
        with open(os.path.join(d, "p.sgq"), "wb") as f:
            f.write(image)
        j = json.loads(subprocess.run([S.sgq_tool(), "patterns", os.path.join(d, "p.sgq"), "0,4", "0,0"], check=True, capture_output=True, text=True).stdout)
        x5, x1 = j["patterns"]
        check(j["step_size"] == 22 and len(x5["hex"]) == 2 * 1416 and x5["length"] == 16, "the converter: P5 of track 1, 1416 bytes (%s)" % (j["step_size"],))
        s = S.Script()
        t = s.steps(100, [0, 4, 8, 12])
        t0 = t + 100
        s.tap_btn(t0, S.PLAY)
        t = t0 + 300
        for f in B.lp_frames(0, 4, bytes.fromhex(x5["hex"]), x5["start"], x5["length"], j["step_size"]):
            s.at(t, "sx", " ".join("%02X" % b for b in f[1:-1])); t += 25
        for f in B.lp_frames(0, 0, bytes.fromhex(x1["hex"]), 0, 16, 22)[:1]:
            s.at(t, "sx", " ".join("%02X" % b for b in f[1:-1])); t += 25
        tg = t0 + int(16 * S.STEP_MS + 3.5 * S.STEP_MS)
        s.at(tg, "sx", " ".join("%02X" % b for b in B.lp_go_frame(4, 1)[1:-1]))
        log = S.run(s, t0 + int(3 * 16 * S.STEP_MS))
        ans = [m[5:9] for _, m in log.sysex if m[:5] == B.SX_HEAD + [B.SX_LP_ANS]]
        check(ans == [[0, 0, 4, i] for i in range(6)] + [[1, 0, 0, 0], [0, 127, 4, 1]],
              "the FM-1 keeps the six pieces of P5, refuses P1 (it plays it), queues the launch (%s)" % ans)
        L = {}
        for tt, n, v in log.notes(ch=0, after=t0 - 20):
            k = int(round((tt - t0) / S.STEP_MS))
            L.setdefault(k // 16, []).append((k % 16, n))
        check(L.get(0) == [(0, 60), (4, 60), (8, 60), (12, 60)] and L.get(1) == L.get(0) and L.get(2) == [(2, 67), (6, 67), (10, 67)],
              "heard: P1 in loops 1-2, the editor's P5 from loop 3 (%s)" % [L.get(k) for k in range(3)])
    finally:
        if os.path.exists(S.BIN):
            os.remove(S.BIN)

def t042_pilota():
    """0.42 the pilot in the bridge: loaded only when pilota.txt with the projects says "acceso" (or --pilota); its hello
    (a REGIA LED: the FM-1 starts sending STATO); a STATO and a REGIA TASTO from the FM-1 reach it and its commands go
    back; the hub's page sees what it does in the bridge's state; a mistake of the pilot's does not end the bridge"""
    import contextlib
    import io
    import types
    import time as real_time
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import sagga_pilota as P

    lp = ["Launchpad Mini:Launchpad Mini MIDI 1 20:0", "Launchpad Mini:Launchpad Mini MIDI 1 24:0"]
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"
    names = lp + [fm]

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    stopped = B.SX_HEAD + [0x50] + B.put7(0, 2) + [0, 127, 0, 0, 64, 0, 0, 0, 16, 50, 0, 0, 0, 3, 0xF7]   # (0.44: the protocol, 3)
    stopped_old = B.SX_HEAD + [0x50] + B.put7(0, 2) + [0, 127, 0, 0, 64, 0, 0, 0, 16, 50, 0, 0, 0, 2, 0xF7]   # an FM-1 of 0.43
    tap1 = B.SX_HEAD + [0x55, 0, 0xF7]                               # pad 1 of the AUTO view's row 1
    mossa = lambda fm1: [m[5:8] for m in fm1 if m[:5] == B.SX_HEAD + [B.SX_MOSSA] and m[5] != B.MV_DIMMI]   # the pilot's moves (SysEx 59)
    dimmi = lambda fm1: [k for k, m in enumerate(fm1) if m[:6] == B.SX_HEAD + [B.SX_MOSSA, B.MV_DIMMI]]   # 0.46.1: the bridge asks
    midi = lambda fm1: [m for m in fm1 if m[0] in (0xBB, 0xBC, 0xBD)]              # (the remote's CCs of 0.42-0.43: none any more)

    def run(dump, args=(), first=(), stop_at=6.0):
        log, states, back = [], [], {}

        class Port:
            def __init__(self, name): self.name = name
            def send(self, m):
                b = m.bytes()
                log.append((self.name, b))
                # 0.46.4: the FM-1 answers every MOSSA it takes with an ESITO (firmware/src/sagga_viaggio.c: rg_mossa_in) -
                # the bridge sends the next frame when it comes. One of 0.44-0.46.0 does not know DIMMI: code 3
                if self.name == fm and b[:5] == B.SX_HEAD + [B.SX_MOSSA] and fm in back and stopped_old not in first:
                    back[fm](Msg(B.SX_HEAD + [B.SX_ESITO, b[5], b[6], 3 if b[5] == B.MV_DIMMI else 0, 0xF7]))
            def close(self): pass

        def open_input(name, callback=None, virtual=False):
            if name == fm:
                back[fm] = callback
                for b in first:
                    callback(Msg(b))
            return Port(name)
        fake = types.SimpleNamespace(get_input_names=lambda: list(names), get_output_names=lambda: list(names),
                                     open_input=open_input, open_output=lambda name, virtual=False: Port(name), Message=Msg)
        clock, gone = [0.0], []

        def monotonic():
            clock[0] += 0.05
            if clock[0] >= stop_at and not gone:
                gone.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        sys.modules["mido"] = fake
        real, real_clients, real_state = real_time.monotonic, B.alsa_clients, B.write_state
        real_time.monotonic = monotonic
        B.alsa_clients = lambda *a, **k: None
        B.write_state = lambda st, path=None: states.append(json.loads(json.dumps(st)))
        os.environ["SAGGA_PILOTA_STATE"] = os.path.join(dump, "pilota-state.json")
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--model", "mini", "--dump-dir", dump] + list(args))
        finally:
            real_time.monotonic = real
            B.alsa_clients, B.write_state = real_clients, real_state
            del sys.modules["mido"]
            del os.environ["SAGGA_PILOTA_STATE"]
        return rc, [m for p, m in log if p == fm], states, out.getvalue(), err.getvalue()

    def regia_led(m):
        return m[:5] == B.SX_HEAD + [0x54]

    d = tempfile.mkdtemp()
    rc, fm1, states, out, err = run(d, first=[stopped, tap1])
    check(rc == 0 and not any(regia_led(m) for m in fm1) and "pilot" not in out + err and "pilota" not in states[-1],
          "no pilota.txt: no pilot - no REGIA LED, nothing said (%s %r)" % (rc, err))
    check(not B.pilot_wanted(d), "pilot_wanted: no file, no pilot")
    for word, want in (("acceso\n", True), ("ACCESO", True), ("spento\n", False), ("", False)):
        with open(os.path.join(d, B.PILOT_FILE), "w") as f:
            f.write(word)
        check(B.pilot_wanted(d) is want, "pilota.txt %r: %s" % (word, want))
    with open(os.path.join(d, B.PILOT_FILE), "w") as f:
        f.write("acceso\n")
    rc, fm1, states, out, err = run(d, first=[stopped, tap1])
    hello = [k for k, m in enumerate(fm1) if regia_led(m)]
    check(rc == 0 and hello and fm1[hello[0]] == B.SX_HEAD + [0x54] + [0, 0, 0, 0, 1] + [0] * 11 + [0xF7] and "pilot: ready" in out,
          "pilota.txt acceso: the pilot's hello, its LEDs (20 minutes) (%s %r)" % (rc, err))
    cmds = mossa(fm1)
    check(dimmi(fm1) and dimmi(fm1)[0] > hello[0] and len(dimmi(fm1)) <= B.DIMMI_BLIND,
          "0.46.1: after its hello the bridge asks the FM-1 to say its STATO and its TRACCE again - an FM-1 of 0.44 cannot: asked "
          "a few times, no more (%s)" % dimmi(fm1))
    check(cmds == [[B.MV_ENERGIA, 35, 0], [B.MV_SEZIONE, 3, 0], [B.MV_ADESSO, 0, 0]] and not midi(fm1),
          "the FM-1 stopped, pad 1 tapped: GROOVE at once - 0.44, the journey's moves: energy 35, the drums and the bass play, "
          "the queue now; nothing on the remote's channels (%s %s)" % (cmds, midi(fm1)))
    pl = states[-1].get("pilota") or {}
    check(pl.get("on") and pl.get("section") == "GROOVE" and pl.get("minutes") == 20 and not pl.get("playing"),
          "the hub's state: on, GROOVE, 20 minutes, waiting for PLAY (%s)" % pl)
    check(os.path.exists(os.path.join(d, "pilota-state.json")), "the pilot keeps its state (for a restart of the bridge)")
    os.remove(os.path.join(d, "pilota-state.json"))
    # --pilota: the same with no file
    os.remove(os.path.join(d, B.PILOT_FILE))
    rc, fm1, states, out, err = run(d, args=["--pilota"], first=[stopped])
    check(rc == 0 and any(regia_led(m) for m in fm1) and (states[-1].get("pilota") or {}).get("on") is False,
          "--pilota: the pilot with no file, ready and off (%s)" % states[-1].get("pilota"))
    # an FM-1 before 0.44 takes no MOSSA: the pilot sends nothing and the page is told
    rc, fm1, states, out, err = run(d, args=["--pilota"], first=[stopped_old, tap1, stopped_old])
    check(rc == 0 and not mossa(fm1) and not midi(fm1) and (states[-1].get("pilota") or {}).get("old_fm1") is True,
          "an FM-1 of 0.43: no move sent, the page told to update it (%s)" % states[-1].get("pilota"))
    # a mistake of the pilot's: the bridge goes on, the tracks its section took out come back, the page is told
    real_on = P.Pilota.on_stato

    def broken(self, st, now=None):
        raise ValueError("a test")
    P.Pilota.on_stato = broken
    try:
        rc, fm1, states, out, err = run(d, args=["--pilota"], first=[stopped, tap1, stopped])
    finally:
        P.Pilota.on_stato = real_on
    check(rc == 0 and "pilot: ValueError: a test" in err and "bridge stopped" not in err, "a pilot's error: printed, the bridge goes on (%s %r)" % (rc, err[-200:]))
    check(mossa(fm1) == [[B.MV_SEZIONE, 7, 0], [B.MV_ADESSO, 0, 0]] and (states[-1].get("pilota") or {}).get("error") == "ValueError: a test",
          "... every group plays again at the next bar, the page told (%s %s)" % (mossa(fm1), states[-1].get("pilota")))
    # the hub's page turns the pilot off while its section had tracks out: the bridge starts without it and brings them back, once
    check(B.PILOT_STATE == P.STATE_FILE, "the bridge looks for the pilot's state where the pilot keeps it (%s)" % B.PILOT_STATE)
    with open(os.path.join(d, "pilota-state.json"), "w") as f:
        json.dump(dict(t=1.0, on=True, groups=3, section="GROOVE"), f)
    rc, fm1, states, out, err = run(d, first=[stopped])
    check(rc == 0 and mossa(fm1) == [[B.MV_SEZIONE, 7, 0], [B.MV_ADESSO, 0, 0]] and not midi(fm1)
          and [m for m in fm1 if regia_led(m)] == [B.SX_HEAD + [0x54] + [0] * 16 + [0xF7]]
          and "come back" in out and not os.path.exists(os.path.join(d, "pilota-state.json")),
          "no pilot, its state left in GROOVE: every group plays again, once, the AUTO view's row 1 dark, the file gone (%s)" % mossa(fm1))
    check(not dimmi(fm1), "... and with no pilot and no garden the bridge asks the FM-1 nothing (%s)" % dimmi(fm1))
    with open(os.path.join(d, "pilota-state.json"), "w") as f:   # 0.46.1: ... and it had set the energy: the player's is asked back
        json.dump(dict(t=1.0, on=True, groups=3, section="GROOVE", lent=True), f)
    rc, fm1, states, out, err = run(d, first=[stopped])
    check(rc == 0 and mossa(fm1) == [[B.MV_SEZIONE, 7, 0], [B.MV_ADESSO, 0, 0], [B.MV_ENERGIA, 127, 0]],
          "0.46.1: ... the pilot had set the energy: the tracks back, and the energy the player had asked back (ENERGIA 127) (%s)" % mossa(fm1))
    rc, fm1, states, out, err = run(d, first=[stopped])
    check(rc == 0 and not mossa(fm1) and not midi(fm1) and not any(regia_led(m) for m in fm1),
          "... and the next start nothing (the player's own tracks out are left alone, no regista)")
    with open(os.path.join(d, "pilota-state.json"), "w") as f:
        json.dump(dict(t=1.0, on=False, groups=7, section=None), f)
    rc, fm1, states, out, err = run(d, first=[stopped])
    check(rc == 0 and not mossa(fm1) and [m for m in fm1 if regia_led(m)] == [B.SX_HEAD + [0x54] + [0] * 16 + [0xF7]],
          "a pilot that was only ready: no move, the row dark (its LEDs stay on the FM-1 otherwise) (%s)" % mossa(fm1))
    for x in (os.path.join(d, "pilota-state.json"),):
        if os.path.exists(x):
            os.remove(x)



def t044_regista_humus():
    """0.44 the regista's protocol 3 in the bridge: TRACCE decoded and handed to the players; a pattern READ piece by
    piece (a piece lost: asked again; one that cannot be read; no answer); a pattern of the garden's SOWN piece by
    piece (P 126, or 127 to recycle; the FM-1's choice handed back; a damaged piece: from the start; no room, busy);
    MOSSA built and ESITO handed on; an answer to the editor's own sending is not the regista's"""
    sent, logged, got = [], [], []
    r = B.Regista(sent.append, log=logged.append)

    class Player:
        def on_tracce(self, tr): got.append(("tracce", tr["gen"], tr["tracks"][2]))
        def on_esito(self, kind, a, code): got.append(("esito", kind, a, code))
    r.join(Player(), 1)
    # TRACCE
    rows = []
    for t in range(12):
        rows += [(t % 8) | (2 << 3) | (32 if t == 3 else 0) | (64 if t == 11 else 0), (0 if t < 5 else 1 if t == 5 else 2) | ((t % 7) << 2) | (32 if t != 4 else 0),
                 31, 0, 9, 36 + t]
    tr = B.SX_HEAD + [B.SX_TRACCE, 5] + rows + [0xF7]
    check(r.fm1_sysex(tr) and r.tracce["gen"] == 5 and len(r.tracce["tracks"]) == 12, "TRACCE: taken, twelve tracks")
    t3 = r.tracce["tracks"][2]
    check(t3 == dict(pattern=2, state=2, silent=False, nopat=False, group=0, family=2, notes=True, rest=False, length=32, start=0, div=9, pen=38) and got == [("tracce", 5, t3)],
          "... decoded - the pattern, the journey's state, the group, the role, the loop, the track's note - and handed to the players (%s)" % t3)
    check(r.tracce["tracks"][3]["silent"] and r.tracce["tracks"][11]["nopat"] and not r.tracce["tracks"][4]["notes"] and r.tracce["tracks"][5]["group"] == 1,
          "... not heard, no patterns (a TAPE), no notes, the bass's group")
    check(B.parse_tracce(B.SX_HEAD + [B.SX_TRACCE, 5] + rows[:30] + [0xF7]) is None and r.fm1_sysex(B.SX_HEAD + [B.SX_TRACCE, 1, 0xF7]) and r.tracce["gen"] == 5,
          "a short TRACCE is swallowed, the last one stays")
    # LEGGI / PATTERN
    data = bytes((7 * i + 3) & 0xFF for i in range(64 * 22 + 8))

    def pieces(t, p, bad=None, cnt=None):
        out, parts = [], [data[i:i + 66] for i in range(0, len(data), 66)]
        for i, pc in enumerate(parts):
            body = B.pack7(pc)
            out.append(B.SX_HEAD + [B.SX_PATTERN, t, p, i, len(parts) if cnt is None else cnt, 22, 0, 32, 9] + body + [(sum(body) + (1 if bad == i else 0)) & 0x7F, 0xF7])
        return out
    res = []
    del sent[:]
    r.tick(10.0)
    r.leggi(2, 127, res.append)
    check(sent == [B.SX_HEAD + [B.SX_LEGGI, 2, 127, 0xF7]] and B.leggi_frame(2) == sent[0], "LEGGI T3, the pattern playing: asked (%s)" % sent)
    for f in pieces(2, 4):
        r.fm1_sysex(f, 10.1)
    check(len(res) == 1 and res[0] is not None and res[0]["data"] == data and (res[0]["t"], res[0]["p"], res[0]["start"], res[0]["length"], res[0]["div"], res[0]["sz"]) == (2, 4, 0, 32, 9, 22),
          "22 pieces in order: the pattern whole, which one it is (P5), the track's loop")
    del sent[:], res[:]
    r.leggi(2, 1, res.append)
    r.leggi(5, 0, res.append)                                           # (a second one waits its turn)
    check(sent == [B.leggi_frame(2, 1)], "two asked: one at a time (%d sent)" % len(sent))
    ps = pieces(2, 1)
    for f in ps[:5] + ps[6:]:                                           # the sixth piece lost
        r.fm1_sysex(f, 10.2)
    check(not res, "a piece lost: nothing handed over yet")
    r.tick(10.2 + 1.1)
    check(sent[-1] == B.leggi_frame(2, 1) and len(sent) == 2, "... the time runs out: asked again")
    for f in ps:
        r.fm1_sysex(f, 11.4)
    check(len(res) == 1 and res[0]["data"] == data and sent[-1] == B.leggi_frame(5, 0), "... whole this time; then the next one is asked")
    for f in pieces(5, 0, bad=3):                                       # a sum wrong
        r.fm1_sysex(f, 11.5)
    r.tick(12.6)
    for f in pieces(5, 0, bad=3):
        r.fm1_sysex(f, 12.7)
    r.tick(13.8)
    for f in pieces(5, 0, bad=3):
        r.fm1_sysex(f, 13.9)
    r.tick(15.0)
    check(len(res) == 2 and res[1] is None and sent.count(B.leggi_frame(5, 0)) == 3, "a piece damaged every time: asked three times in all, then given up (None)")
    del res[:]
    r.leggi(11, 0, res.append)
    r.fm1_sysex(B.SX_HEAD + [B.SX_PATTERN, 11, 0, 0, 0, 22, 0, 0, 0, 0, 0xF7], 15.1)
    check(res == [None], "CNT 0: it cannot be read (a TAPE track): None at once")
    check(not r.reader.busy(), "nothing left waiting")
    # the garden's pattern
    del sent[:], res[:]
    done = lambda code, p: res.append((code, p))
    r.semina(2, data, 0, 32, 22, done)
    fr = B.lp_frames(2, 126, data, 0, 32, 22)
    check(len(fr) == 6 and sent == [fr[0]], "a sowing: SysEx 33 with P 126 (never over a pattern that played), its first piece (%d pieces)" % len(fr))
    check(not r.fm1_sysex(B.SX_HEAD + [0x34, 0, 2, 3, 0, 0xF7], 15.2) and len(sent) == 1,
          "an answer whose P is a pattern (the editor's own sending): not the regista's, the sowing does not move")
    for i in range(6):
        check(r.fm1_sysex(B.SX_HEAD + [0x34, 0, 2, 64 | 3, i, 0xF7], 15.3), "the answer to piece %d (P 3 | 64): the regista's" % (i + 1)) if i == 0 else r.fm1_sysex(B.SX_HEAD + [0x34, 0, 2, 64 | 3, i, 0xF7], 15.3)
    check(sent == fr and res == [(0, 3)], "each piece answered, the next one sent; at the end: done, in P4 - the FM-1's choice (%s)" % res)
    del sent[:], res[:]
    r.semina(2, data, 0, 32, 22, done, recycle=True)
    check(sent[0][6] == 127, "recycle: P 127 (the FM-1 may take one of the garden's own)")
    # 0.46: ... and how many phrases of the trail stay whole - P 64..125, in twos
    check([B.garden_p(False), B.garden_p(False, 16), B.garden_p(True), B.garden_p(True, 0), B.garden_p(True, 1), B.garden_p(True, 32),
           B.garden_p(True, 64), B.garden_p(True, 122), B.garden_p(True, 500), B.garden_p(True, -3)] == [126, 126, 127, 64, 64, 80, 96, 125, 125, 64],
          "the sowing's P: 126 never over what played; 127 the FM-1's own memory; 64 + phrases / 2 for the journey's memory, 122 at most")
    keepsent = []
    g = B.GardenSender(keepsent.append)
    g.sow(3, data, 0, 32, 22, done, 20.0, recycle=True, keep=32)
    check(keepsent and keepsent[0][5] == 3 and keepsent[0][6] == 80, "a sowing that keeps 32 phrases whole: P 80 (%s)" % (keepsent[0][6] if keepsent else None))
    r.fm1_sysex(B.SX_HEAD + [0x34, 0, 2, 64 | 1, 0, 0xF7], 15.4)
    r.fm1_sysex(B.SX_HEAD + [0x34, 3, 2, 64 | 1, 1, 0xF7], 15.4)        # the second piece damaged: from the start
    check(len(sent) == 3 and sent[2][7] == 0, "a piece damaged (3): the sowing again from its first piece")
    r.fm1_sysex(B.SX_HEAD + [0x34, 6, 2, 127, 0, 0xF7], 15.5)
    check(res == [(6, None)], "no room (6): the sowing ends, said (%s)" % res)
    del sent[:], res[:]
    r.semina(4, data, 0, 32, 22, done)
    r.semina(5, data, 0, 32, 22, done)
    r.fm1_sysex(B.SX_HEAD + [0x34, 4, 4, 127, 0, 0xF7], 15.6)           # busy: the editor's sending is on its way
    check(res == [(4, None)] and sent[-1][5] == 5, "busy (4): ended, said; the next sowing starts (%s)" % res)
    for k in range(140):                                                # (the time as a loop's turns have it: 0.46.4, the
        r.tick(15.6 + 0.05 * (k + 1))                                   #  frames go out one at a time)
    check(res == [(4, None), (None, None)] and len([f for f in sent if f[5] == 5]) == 4 and not r.sower.busy() and not r.gate.busy(),
          "no answer at all: the piece three times more, then given up (None) (%s)" % res)
    # MOSSA / ESITO
    del sent[:], got[:], logged[:]
    r.mossa(B.MV_SEZIONE, 3)
    r.mossa(3, 0, 2)
    check(sent == [B.SX_HEAD + [B.SX_MOSSA, 0x40, 3, 0, 0xF7]], "MOSSA: KIND A B - 0.46.4: the first one out, the second in its turn (%s)" % sent)
    check(r.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, 0x40, 3, 0, 0xF7]) and got == [("esito", 0x40, 3, 0)] and not logged, "ESITO 0: handed to the players, nothing said")
    check(sent == [B.SX_HEAD + [B.SX_MOSSA, 0x40, 3, 0, 0xF7], B.SX_HEAD + [B.SX_MOSSA, 3, 0, 2, 0xF7]], "... and the second move goes when the first one's ESITO has come (%s)" % sent)
    r.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, 3, 0, 2, 0xF7])
    check(got[-1] == ("esito", 3, 0, 2) and logged and "empty" in logged[-1], "ESITO 2: handed on and said - that pattern is empty (%s)" % logged[-1:])

def t0461_regista_dimmi():
    """0.46.1: SAY IT AGAIN - a bridge that starts asks the FM-1 for its STATO and its TRACCE (MOSSA DIMMI), and asks again
    while no TRACCE has come: three times blind, then only an FM-1 that can answer (protocol 6); what an FM-1 before
    0.46.1 answers is said in words; the pilot's leftover says whether the energy is to be given back"""
    sent, logs = [], []
    r = B.Regista(sent.append, log=logs.append)
    r.join(object(), 1)
    ask = B.mossa_frame(B.MV_DIMMI, 0, 0)
    r.tick(10.0)
    check(sent == [], "nobody asked yet: tick() asks nothing (%s)" % sent)
    r.dimmi(10.0)
    check(sent == [ask] and ask == B.SX_HEAD + [B.SX_MOSSA, 0x47, 0, 0, 0xF7], "dimmi(): MOSSA 71 (%s)" % sent)
    r.tick(10.5)
    check(len(sent) == 1, "half a second later: not yet again")
    for k in range(8):
        r.tick(11.0 + k)
    check(sent == [ask] * 3, "no STATO, no TRACCE: asked three times in all, a second apart, then no more (%d)" % len(sent))
    # an FM-1 that speaks protocol 6 and has said its STATO but not its tracks: asked on
    stato6 = B.SX_HEAD + [B.SX_STATO, 3, 0, 0, 127, 0, 0, 64, 0, 0, 0, 4, 50, 0, 0, 0, 6] + [0, 30, 15, 50, 25, 40, 70] + [9, 0xF7]
    check(r.fm1_sysex(stato6, 20.0) and r.version == 6, "STATO of an FM-1 of 0.46.1: protocol 6 (%d)" % r.version)
    r.tick(20.1)
    check(len(sent) == 4, "an FM-1 that can answer and has not said its tracks: asked again (%d)" % len(sent))
    r.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, 0x47, 0, 0, 0xF7], 20.15)       # (it answers the move: the frame was taken - 0.46.4)
    rows = []
    for t in range(12):
        rows += [0 | (2 << 3), (0 if t < 5 else 1 if t == 5 else 2) | ((t % 7) << 2) | 32, 15, 0, 9, 36 + t]
    check(r.fm1_sysex(B.SX_HEAD + [B.SX_TRACCE, 1] + rows + [0xF7], 20.2) and r.tracce is not None, "the TRACCE comes")
    for k in range(5):
        r.tick(21.5 + k)
    check(len(sent) == 4, "... and nothing more is asked (%d)" % len(sent))
    # an FM-1 before 0.46.1: its STATO says 5 - not asked again; what it answers to the two new things, in words
    sent2, logs2 = [], []
    r2 = B.Regista(sent2.append, log=logs2.append)
    r2.join(object(), 1)
    r2.dimmi(0.0)
    stato5 = B.SX_HEAD + [B.SX_STATO, 3, 0, 0, 127, 0, 0, 64, 0, 0, 0, 4, 50, 0, 0, 0, 5] + [0, 30, 15, 50, 25, 40, 70] + [9, 0xF7]
    r2.fm1_sysex(stato5, 0.3)
    r2.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, 0x47, 0, 3, 0xF7], 0.35)      # (0.46.4: it takes the move, and answers what it makes of it)
    for k in range(6):
        r2.tick(1.5 + k)
    check(len(sent2) == 1, "an FM-1 of 0.46.0 (protocol 5): asked once at the start, not again (%d)" % len(sent2))
    r2.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, 0x47, 0, 3, 0xF7], 2.0)
    r2.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, 0x44, 127, 3, 0xF7], 2.0)
    check(any("before 0.46.1: it says its tracks again only when they change" in x for x in logs2)
          and any("before 0.46.1: it kept no energy to give back" in x for x in logs2), "what an older FM-1 answers is said in words (%s)" % logs2)
    check(B.esito_text(0x44, 3, 50) == B.ESITO_TEXT[3] and B.esito_text(0x47, 0) == B.ESITO_TEXT.get(0, "code 0"), "... the other answers as ever")
    # the pilot's leftover (the bridge starts without the pilot after it ran): the energy lent
    d = tempfile.mkdtemp()
    path = os.path.join(d, "p.json")
    check(B.pilot_leftover(path) == (False, False, False), "no file: the pilot did not run")
    for body, want in (('{"on": true, "section": "BREAK", "groups": 4, "lent": true}', (True, True, True)),
                       ('{"on": false, "section": null, "groups": 7, "lent": true}', (True, False, True)),
                       ('{"on": false, "section": null, "groups": 7}', (True, False, False)),
                       ('[1, 2]', (True, False, False))):
        with open(path, "w") as f:
            f.write(body)
        got = B.pilot_leftover(path)
        check(got == want and not os.path.exists(path), "the pilot's leftover %s -> (ran, tracks out, energy lent) %s, the file gone" % (body, got))


def t045_regista_vita():
    """0.45, the regista's protocol 4 on the Pi's side: STATO's ladder, TRACCE's rest, the frames of VIGORE (sent only to an
    FM-1 that knows it), what PROPONI answers"""
    sent, logged = [], []
    r = B.Regista(sent.append, log=logged.append)
    stato = B.SX_HEAD + [0x50] + B.put7(8, 2) + [0, 127, 9, 1, 64, 0, 0, 0, 16, 50, 3, 0, 1, 4] + [0, 30, 15, 50, 25, 40, 70] + [0xF7]
    check(r.fm1_sysex(stato) and r.stato["version"] == 4 and r.stato["ladder"] == [0, 30, 15, 50, 25, 40, 70],
          "STATO of an FM-1 of 0.45: protocol 4 and the ladder of the set's genre, a step a role (%s)" % r.stato.get("ladder"))
    old = B.SX_HEAD + [0x50] + B.put7(8, 2) + [0, 127, 9, 1, 64, 0, 0, 0, 16, 50, 3, 0, 1, 3, 0xF7]
    check(B.parse_stato(old)["ladder"] is None and B.parse_stato(old)["version"] == 3, "... of 0.44: no ladder")
    check(B.parse_stato(stato)["trail"] is None and B.parse_stato(old)["trail"] is None, "... neither says how long its trail is")
    new = B.SX_HEAD + [0x50] + B.put7(8, 2) + [0, 127, 9, 1, 64, 0, 0, 0, 16, 50, 3, 0, 1, 5] + [0, 30, 15, 50, 25, 40, 70] + [37, 0xF7]
    check(B.parse_stato(new)["version"] == 5 and B.parse_stato(new)["trail"] == 37 and B.parse_stato(new)["ladder"] == [0, 30, 15, 50, 25, 40, 70],
          "STATO of an FM-1 of 0.46: protocol 5, and the phrases its trail holds (%s)" % B.parse_stato(new).get("trail"))
    drops = [B.parse_stato(new[:-1] + [d, 0xF7]) for d in (0, 1, 2, 3)]
    check([d["drop"] for d in drops] == [0, 1, 2, 3] and all(d["trail"] == 37 for d in drops) and [B.parse_stato(m)["drop"] for m in (new, stato, old)] == [0, 0, 0],
          "0.47.1: ... and a DROP that waits, or has run (%s); an FM-1 before it: none" % [d["drop"] for d in drops])
    rows = []
    for t in range(12):
        rows += [(3 << 3) if t == 7 else (2 << 3), (2 if t >= 7 else 0) | (6 << 2 if t == 7 else 0) | 32 | (64 if t == 7 else 0), 31, 0, 9, 60]
    tr = B.parse_tracce(B.SX_HEAD + [B.SX_TRACCE, 1] + rows + [0xF7])
    check(tr["tracks"][7]["rest"] and tr["tracks"][7]["state"] == B.TS_OUT and tr["tracks"][7]["family"] == 6 and not tr["tracks"][6]["rest"],
          "TRACCE: a track that RESTS says so (%s)" % tr["tracks"][7])
    check([B.vig_byte(0), B.vig_byte(-40), B.vig_byte(-20), B.vig_byte(20), B.vig_byte(-5), B.vig_byte(-99), B.vig_byte(99)] == [0, 8, 12, 4, 15, 8, 4],
          "a byte of VIGORE: where the phrase takes the track, a signed nibble in fives, -40 .. +20")
    check([B.vig_byte(0, -40), B.vig_byte(-20, -40), B.vig_byte(0, -30), B.vig_byte(0, 0), B.vig_byte(-15, 10) >> 4, B.vig_byte(0, 20) >> 4] == [0x10, 0x1C, 0x20, 0x50, 6, 6]
          and all(B.vig_byte(tg, stt) < 112 for tg in range(-60, 41, 5) for stt in (None, -60, -40, -30, -20, -10, 0, 10, 20, 40)),
          "... and where it starts at the boundary, in tens, -40 .. +10 (None: from where it is); no order is ever one of the bytes "
          "that say something else (126 it rests on, 127 none: the top start code is theirs)")
    frame = B.vigore_frame([None, None, B.vig_byte(0, -40)])
    check(frame == B.SX_HEAD + [0x5B, 127, 127, 0x10] + [127] * 9 + [0xF7] and len(B.vigore_frame([0] * 20)) == len(B.SX_HEAD) + 14,
          "VIGORE: twelve bytes, one a track - 127 where nothing is ordered")
    check((B.VIG_REST, B.VIG_KEEP) == (126, 127) and B.vigore_frame([B.VIG_REST, None, 0x10])[len(B.SX_HEAD):] == [0x5B, 126, 127, 0x10] + [127] * 9 + [0xF7],
          "... and 126 where a track is told to rest on (a rest lasts as long as the regista keeps it)")
    sent.clear()
    r.vigore([None] * 2 + [0x10] + [None] * 9)
    check(sent == [frame], "... sent to an FM-1 that speaks protocol 4")
    r.fm1_sysex(old)
    sent.clear()
    r.vigore([0x10] * 12)
    check(sent == [], "... never to one of 0.44 (it would not know it)")
    got = []

    class Player:
        def on_esito(self, kind, a, code): got.append((kind, a, code))
    r.join(Player(), 1)
    logged.clear()
    r.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, B.MV_PROPONI, 2, 64 + 3, 0xF7])
    r.fm1_sysex(B.SX_HEAD + [B.SX_ESITO, B.MV_RIPOSO, 7, 1, 0xF7])
    check(got == [(B.MV_PROPONI, 2, 67), (B.MV_RIPOSO, 7, 1)] and "a proposal in P4" in logged[0] and "refused" in logged[1],
          "ESITO of PROPONI: 64 + the pattern the proposal went to; of a RIPOSO refused: said (%s)" % logged)
    check(B.mossa_frame(B.MV_RIPOSO, 7) == B.SX_HEAD + [0x59, 0x45, 7, 0, 0xF7] and B.mossa_frame(B.MV_PROPONI, 2) == B.SX_HEAD + [0x59, 0x46, 2, 0, 0xF7],
          "MOSSA 69 RIPOSO and 70 PROPONI, the track")



def t0464_one_at_a_time():
    """0.46.4 ONE FRAME AT A TIME: the FM-1 holds one SysEx frame for its main loop and does not take one that comes
    while it waits there (0.46.3 on the user's FM-1: the pilot's ENERGIA lost after a FILL and a SEZIONE, the garden's
    red pad, a VIGORE). The regista's frames go out one at a time: the next when the FM-1 answers the one before (a
    MOSSA its ESITO, a LEGGI its PATTERN, a piece its 34, a FRASE its RISPOSTA) or, for the ones it does not answer
    (REGIA LED, VIGORE), a moment later; a MOSSA nobody answers is sent again - to an FM-1 that knows the moves"""
    H = B.SX_HEAD
    stato = lambda v: H + [0x50] + B.put7(8, 2) + [0, 127, 9, 1, 64, 0, 0, 0, 16, 50, 3, 0, 1, v] + [0, 30, 15, 50, 25, 40, 70] + [0xF7]
    esito = lambda kind, a=0, code=0: H + [B.SX_ESITO, kind, a, code, 0xF7]
    kinds = lambda sent: [(f[4], f[5]) for f in sent]
    # the pilot's last bar of a DROP: FILL, SEZIONE, ENERGIA, and its lights
    sent, logs, got = [], [], []
    r = B.Regista(sent.append, log=logs.append)

    class Player:
        def on_esito(self, kind, a, code): got.append((kind, a, code))
    r.join(Player(), 0)
    r.fm1_sysex(stato(6), 1.0)
    r.tick(1.0)
    check(not r.gate.busy() and sent == [], "nothing asked: nothing out, nothing waits")
    r.mossa(B.MV_FILL)
    r.mossa(B.MV_SEZIONE, 4)
    r.mossa(B.MV_ENERGIA, 40)
    r.led([1] * 16)
    check(kinds(sent) == [(B.SX_MOSSA, B.MV_FILL)] and r.gate.busy(), "four frames asked in the same instant: the first one out, the others wait (%s)" % kinds(sent))
    r.tick(1.002)
    r.tick(1.010)
    check(len(sent) == 1, "... the time alone does not send the next: the FM-1 has not said it took the first")
    r.fm1_sysex(stato(6), 1.011)
    r.fm1_sysex(esito(B.MV_SEZIONE, 4), 1.011)
    r.fm1_sysex(esito(B.MV_FILL, 1), 1.011)
    check(len(sent) == 1, "... nor a STATO, nor the ESITO of another move, nor one of the same kind for another track or value")
    r.fm1_sysex(esito(B.MV_FILL), 1.012)
    check(kinds(sent) == [(B.SX_MOSSA, B.MV_FILL), (B.SX_MOSSA, B.MV_SEZIONE)], "its ESITO (the same KIND and A): the second move goes (%s)" % kinds(sent))
    r.fm1_sysex(esito(B.MV_SEZIONE, 4), 1.016)
    r.fm1_sysex(esito(B.MV_ENERGIA, 40), 1.020)
    check(kinds(sent) == [(B.SX_MOSSA, B.MV_FILL), (B.SX_MOSSA, B.MV_SEZIONE), (B.SX_MOSSA, B.MV_ENERGIA), (B.SX_REGIA_LED, 1)],
          "... the third after the second's, the lights after the third's: all four, in the order they were asked (%s)" % kinds(sent))
    check(got[-3:] == [(B.MV_FILL, 0, 0), (B.MV_SEZIONE, 4, 0), (B.MV_ENERGIA, 40, 0)] and (r.gate.sent, r.gate.again, r.gate.lost) == (4, 0, 0),
          "the players hear every ESITO as ever; four frames out, none sent again (%s)" % got)
    # a frame the FM-1 does not answer: the next one after ONE_GAP_S, counted from the first time said after it left
    r.mossa(B.MV_DROP)
    check(len(sent) == 4 and r.gate.busy(), "the lights are out and nobody answers them: a move asked now waits")
    r.tick(1.021)
    r.tick(1.021 + B.ONE_GAP_S - 0.002)
    check(len(sent) == 4, "... %d ms have not passed since the first tick after they left: still waiting" % int(B.ONE_GAP_S * 1000))
    r.tick(1.021 + B.ONE_GAP_S + 0.0005)
    check(kinds(sent)[-1] == (B.SX_MOSSA, B.MV_DROP), "... they have: the move goes")
    r.fm1_sysex(esito(B.MV_DROP), 1.06)
    check(not r.gate.busy(), "answered: nothing out, nothing waits")
    # the lights that wait: only the last rows are sent
    del sent[:]
    r.vigore([B.VIG_KEEP] * 12)
    r.led([1] + [0] * 15)
    r.mossa(B.MV_RISER)
    r.led([2] + [0] * 15)
    r.led([0, 2] + [0] * 14)
    r.tick(1.10)
    r.tick(1.10 + B.ONE_GAP_S + 0.0005)                                 # (the VIGORE's gap: the lights go)
    r.tick(1.10 + B.ONE_GAP_S + 0.001)
    r.tick(1.10 + 2 * B.ONE_GAP_S + 0.002)                              # (the lights' gap: the move goes)
    r.fm1_sysex(esito(B.MV_RISER), 1.2)
    check([f[4] for f in sent] == [B.SX_VIGORE, B.SX_REGIA_LED, B.SX_MOSSA] and sent[1][5:7] == [0, 2] and not r.gate.busy(),
          "a VIGORE, lights, a move, lights, lights: of the lights that wait only the last are sent, in the first ones' place (%s)"
          % [(f[4], f[5:7]) for f in sent])
    # a MOSSA nobody answers (another program's frame was in the FM-1's hand): sent again, ONE_TRIES times in all
    del sent[:], logs[:]
    t = 2.0
    r.mossa(B.MV_ENERGIA, 85)
    r.mossa(B.MV_ADESSO)
    r.tick(t)
    r.tick(t + B.ONE_WAIT_S - 0.01)
    check(len(sent) == 1, "a move out and no ESITO: before %d ms nothing is done" % int(B.ONE_WAIT_S * 1000))
    r.tick(t + B.ONE_WAIT_S + 0.0005)
    check(kinds(sent) == [(B.SX_MOSSA, B.MV_ENERGIA)] * 2 and r.gate.again == 1, "... then it was not taken: the same move again (%s)" % kinds(sent))
    r.tick(t + 0.4)
    r.fm1_sysex(esito(B.MV_ENERGIA, 85), t + 0.41)
    check(kinds(sent) == [(B.SX_MOSSA, B.MV_ENERGIA)] * 2 + [(B.SX_MOSSA, B.MV_ADESSO)], "... answered this time: the next one goes")
    for k in range(40):
        r.tick(t + 0.45 + 0.1 * k)
    check(kinds(sent) == [(B.SX_MOSSA, B.MV_ENERGIA)] * 2 + [(B.SX_MOSSA, B.MV_ADESSO)] * B.ONE_TRIES and r.gate.lost == 1 and not r.gate.busy()
          and any("did not answer move %d" % B.MV_ADESSO in x for x in logs),
          "a move never answered: %d times in all, then let go and said (%s)" % (B.ONE_TRIES, logs[-1:]))
    # an FM-1 before 0.44 answers no move (and one that has not spoken yet may be one): not sent again
    sent2, logs2 = [], []
    r2 = B.Regista(sent2.append, log=logs2.append)
    r2.dimmi(0.0)
    r2.led([1] * 16)
    for k in range(12):
        r2.tick(0.05 * (k + 1))
    check([f[4] for f in sent2] == [B.SX_MOSSA, B.SX_REGIA_LED] and r2.gate.again == 0 and r2.gate.lost == 0 and not logs2,
          "no STATO yet (which FM-1 it is, is not known): a move with no answer is not sent again, the next frame goes after the wait, nothing said (%s)"
          % [f[4] for f in sent2])
    r2.fm1_sysex(stato(2), 1.0)
    r2.mossa(B.MV_FILL)
    for k in range(12):
        r2.tick(1.0 + 0.05 * (k + 1))
    check(len(sent2) == 3 and r2.gate.again == 0 and not r2.gate.busy(), "an FM-1 of 0.43 (protocol 2): the same")
    # a LEGGI waits its first PATTERN, a piece of a pattern its 34, a FRASE its RISPOSTA; none of them is sent again by
    # the gate (their owners ask again)
    sent3 = []
    r3 = B.Regista(sent3.append, log=lambda x: None)
    r3.fm1_sysex(stato(6), 0.0)
    data = bytes((5 * i + 1) & 0xFF for i in range(64 * 22 + 8))
    r3.leggi(2, 127, lambda res: None)
    r3.semina(4, data, 0, 32, 22, lambda code, p: None)
    r3.frase(1, 1, [(0, 60, 100, 50)])
    r3.led([1] * 16)
    check([f[4] for f in sent3] == [B.SX_LEGGI], "a LEGGI, a sowing, a FRASE and lights asked together: the LEGGI out")
    r3.tick(0.01)
    r3.fm1_sysex(H + [B.SX_PATTERN, 3, 0, 0, 0, 22, 0, 0, 0, 0, 0xF7], 0.02)
    check(len(sent3) == 1, "a PATTERN of another track: not its answer")
    r3.fm1_sysex(H + [B.SX_PATTERN, 2, 0, 0, 0, 22, 0, 0, 0, 0, 0xF7], 0.03)
    check([f[4] for f in sent3] == [B.SX_LEGGI, B.SX_LP_PUT] and sent3[1][5] == 4 and sent3[1][7] == 0, "its PATTERN (here: it cannot be read): the first piece of the sowing goes")
    r3.fm1_sysex(H + [B.SX_LP_ANS, 0, 4, 64 | 2, 1, 0xF7], 0.04)
    check(len(sent3) == 2, "the answer to another piece: not this one's")
    r3.fm1_sysex(H + [B.SX_LP_ANS, 0, 4, 64 | 2, 0, 0xF7], 0.05)
    check([f[4] for f in sent3] == [B.SX_LEGGI, B.SX_LP_PUT, B.SX_FRASE], "the answer to the piece: the FRASE goes (the sowing's second piece is asked now: it waits its turn)")
    r3.fm1_sysex(H + [B.SX_RISPOSTA, 1, 0, 0xF7], 0.06)
    check([f[4] for f in sent3] == [B.SX_LEGGI, B.SX_LP_PUT, B.SX_FRASE, B.SX_REGIA_LED], "the RISPOSTA: the lights go")
    r3.tick(0.07)
    r3.tick(0.07 + B.ONE_GAP_S + 0.0005)
    check([f[4] for f in sent3][-1] == B.SX_LP_PUT and sent3[-1][7] == 1, "... and after them the sowing's second piece")
    n = len(sent3)
    for k in range(8):
        r3.tick(0.2 + 0.05 * k)
    check(len(sent3) == n and r3.gate.again == 0 and not r3.gate.busy(),
          "a piece nobody answers: the gate lets the next frame go after %d ms and sends nothing again (the sower does, at its own time)" % int(B.ONE_WAIT_S * 1000))
    check(B.frame_answer(B.mossa_frame(B.MV_ENERGIA, 40)) == (B.SX_ESITO, {0: B.MV_ENERGIA, 1: 40}) and B.frame_answer(B.regia_led_frame([0] * 16)) is None
          and B.frame_answer(B.vigore_frame([0] * 12)) is None and B.frame_answer(B.leggi_frame(7)) == (B.SX_PATTERN, {0: 7}),
          "frame_answer: what the FM-1 says when it has taken a frame - nothing for the lights and the vigour")
    # someone else's frame in the regista's turn (the banco's own frames while the regista plays): after the frame that
    # is out, before the regista's that wait; the gate knows no answer of it
    sent5 = []
    r5 = B.Regista(sent5.append, log=lambda x: None)
    r5.fm1_sysex(stato(6), 0.0)
    r5.mossa(B.MV_FILL)
    r5.mossa(B.MV_SEZIONE, 4)
    theirs = H[:4] + [0x70, 4, 1, 2, 0xF7]
    r5.gate.first(theirs)
    check(kinds(sent5) == [(B.SX_MOSSA, B.MV_FILL)], "first(): a move of the regista's is out - the other's frame waits (%s)" % kinds(sent5))
    r5.fm1_sysex(esito(B.MV_FILL), 0.010)
    check([f[4] for f in sent5] == [B.SX_MOSSA, 0x70], "... the move answered: THAT frame goes, before the regista's move that waited (%s)" % [f[4] for f in sent5])
    r5.tick(0.012)
    r5.tick(0.012 + B.ONE_GAP_S - 0.002)
    check(len(sent5) == 2, "... no answer of it is known: the regista's next waits the gap")
    r5.tick(0.012 + B.ONE_GAP_S + 0.0005)
    check([f[4] for f in sent5] == [B.SX_MOSSA, 0x70, B.SX_MOSSA] and sent5[2][5] == B.MV_SEZIONE, "... then it goes (%s)" % kinds(sent5))
    r5.fm1_sysex(esito(B.MV_SEZIONE, 4), 0.06)
    r5.gate.first(theirs)
    check(len(sent5) == 4 and sent5[3][4] == 0x70 and r5.gate.busy(), "nothing out: at once - and the turn is its own for the gap")
    # another program's regista in the bridge: a subclass whose tick never calls the class's (HUMUS REGISTA 1.0). The
    # bridge's loop ticks the frames' turn itself (regista_tick): the frame after its lights goes all the same
    class Theirs(B.Regista):
        def tick(self, now):
            pass
    sent6 = []
    r6 = Theirs(sent6.append, log=lambda x: None)
    r6.fm1_sysex(stato(6), 0.0)
    r6.led([1] * 16)
    r6.frase(1, 1, [(0, 60, 100, 50)])
    for k in range(4):
        r6.tick(0.02 * (k + 1))
    check([f[4] for f in sent6] == [B.SX_REGIA_LED], "a subclass with a tick of its own: by its tick alone the phrase after the lights would wait for ever (%s)" % [f[4] for f in sent6])
    for k in range(4):
        B.regista_tick(r6, 0.1 + 0.02 * (k + 1))
    check([f[4] for f in sent6] == [B.SX_REGIA_LED, B.SX_FRASE], "regista_tick (the bridge's loop): the turn is ticked from there too - the phrase goes (%s)" % [f[4] for f in sent6])
    r6.fm1_sysex(H + [B.SX_RISPOSTA, 1, 0, 0xF7], 0.3)
    check(not r6.gate.busy(), "... and its RISPOSTA, heard by the class's own fm1_sysex, ends the turn")
    n5 = len(sent5)
    r5.mossa(B.MV_DROP)                                                 # (the other's frame is still out: the move waits)
    B.regista_tick(r5, 9.0)
    B.regista_tick(r5, 9.0 + B.ONE_GAP_S + 0.001)
    B.regista_tick(r5, 9.0 + B.ONE_GAP_S + 0.001)
    check(len(sent5) == n5 + 1 and kinds(sent5)[-1] == (B.SX_MOSSA, B.MV_DROP),
          "the bridge's own regista, its turn ticked twice a pass of the loop: the move that waited goes once (%s)" % kinds(sent5)[n5:])
    # more frames than may wait (an FM-1 that takes nothing): the oldest lights go first, said once
    sent4, logs4 = [], []
    r4 = B.Regista(sent4.append, log=logs4.append)
    r4.fm1_sysex(stato(6), 0.0)
    r4.led([1] * 16)
    for k in range(B.ONE_QUEUE + 5):
        r4.vigore([k % 20] * 12)
    check(len(r4.gate.queue) == B.ONE_QUEUE and r4.gate.dropped == 5 and sum(1 for x in logs4 if "wait for the FM-1" in x) == 1,
          "%d frames wait at the most: the oldest are let go, said once (%d waiting, %d let go)" % (B.ONE_QUEUE, len(r4.gate.queue), r4.gate.dropped))


TESTS = [t_roles_match_firmware, t_start_stop, t_pads_in, t_buttons_in, t_leds_out, t_batching, t_pump, t_blink,
         t_swap_and_guard, t_mk2, t_mini, t_heal, t_ports, t_portwatch, t_main, t_quiet_wait, t_synth_ports, t_end_to_end,
         t_dump_codec, t_dump_receiver, t_dump_sender, t_dump_files, t_dump_cli, t_dump_firmware, t_bootwriter, t_library,
         t_library_firmware, t_fm1_port, t_patch_keeper, t_patch_firmware, t_regista, t_regista_firmware, t_patterns, t_progressions,
         t032_library_112, t0322_elsewhere, t033_grid, t036_pattern_sender, t036_patterns_firmware, t042_pilota, t044_regista_humus, t045_regista_vita,
         t0461_regista_dimmi, t0464_one_at_a_time]

if __name__ == "__main__":
    ONLY = os.environ.get("SAGGA_ONLY")                          # (0.32.2: a few of them by name, as the simulator's tests)
    for t in TESTS:
        if ONLY and not any(o and o in t.__name__ for o in ONLY.split(",")):
            continue
        print(t.__name__)
        try:
            t()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAILS.append("%s raised %r" % (t.__name__, e))
    print("sagga bridge: %d checks, %d failures" % (N[0], len(FAILS)))
    sys.exit(1 if FAILS else 0)
