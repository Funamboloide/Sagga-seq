#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.42, THE PILOT (tools/sagga_pilota.py): the arc's plan, the moves it queues at which moment against a
stream of STATO frames as the FM-1 sends them (a bar at a time; 0.44: the journey's own moves, MOSSA), its pads, a
stop, a restart of the bridge - and then the real firmware in the simulator (tests/sagga_sim_tests.py): the FM-1's
STATO fed to the pilot, the pilot's moves fed back to the FM-1 at their milliseconds, and what the FM-1 plays phrase
after phrase - and what its trail keeps of it.

    python3 tests/sagga_pilota_tests.py            (SIM=0: without the simulator)
"""
import json
import os
import random
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import sagga_pilota as P                                                    # noqa: E402

N, FAILS = [0], []


def check(cond, what):
    N[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


class Rig:
    """a pilot and a clock; stato() is the FM-1's frame at a bar line"""

    def __init__(self, minutes=5, state=None, bars=16, bar_s=1.875):
        self.t = 100.0
        self.sent, self.leds, self.logs = [], [], []
        self.bars, self.bar_s = bars, bar_s
        self.bar = 0
        self.version = 3                                  # the FM-1 of 0.44
        self.p = P.Pilota(self.send, self.leds.append, log=self.logs.append, minutes=minutes, state_path=state,
                          clock=lambda: self.t, wall=lambda: 1000.0 + self.t)

    def send(self, kind, a=0, b=0):
        self.sent.append((round(self.t, 4), [kind, a, b]))

    def stato(self, playing=True, bar=None, pbar=None):
        b = self.bar if bar is None else bar
        st = dict(bar=b, scene=0, snap=None, root=0, scale=0, deg=0, col=0, harm=0,
                  phrase_bar=(b % self.bars) if pbar is None else pbar, phrase_bars=self.bars, energy=50, set_genre=0, queue=0,
                  playing=1 if playing else 0, version=self.version)
        self.p.on_stato(st, self.t)

    def run_to(self, t, step=0.001):
        """the bridge's loop: tick() until t, at the moments the pilot asks for"""
        while self.t < t:
            w = self.p.wait(self.t)
            nxt = t if w is None else min(t, self.t + max(step, w))
            self.t = nxt
            self.p.tick(self.t)

    def play_bars(self, n):
        """n bar lines from here (the first one at once)"""
        for _ in range(n):
            self.stato()
            self.run_to(self.t + self.bar_s)
            self.bar += 1

    def since(self, t0):
        return [(t, m) for t, m in self.sent if t >= t0]

    def cross(self):
        """on to the phrase's last bar line, that bar, and the next phrase's first bar line -> what went out from the
        start of the last bar, and when that bar began"""
        while self.bar % self.bars != self.bars - 1:
            self.play_bars(1)
        last = self.t
        self.play_bars(1)
        self.stato()                                      # the boundary (play_bars sends it again: the same bar, ignored)
        return self.since(last), last


def names(msgs):
    """the moves as words: G-DB (SEZIONE: the drums and the bass play), NOW (ADESSO), E35 (ENERGIA), FILL RISER DROP STOP"""
    out = []
    for _, m in msgs:
        kind, a, b = m
        if kind == P.MV_SEZIONE:
            out.append("G-ALL" if a == P.ALL else "G-" + "".join(c for c, bit in (("D", P.DRUMS), ("B", P.BASS), ("M", P.MELODIC)) if a & bit))
        elif kind == P.MV_ADESSO:
            out.append("NOW")
        elif kind == P.MV_ENERGIA:
            out.append("E-BACK" if a == P.ENERGY_BACK else "E%d" % a)
        elif kind == P.MV_STOP:
            out.append("STOP")
        else:
            out.append({P.MV_FILL: "FILL", P.MV_RISER: "RISER", P.MV_DROP: "DROP"}.get(kind, str(m)))
    return out


def t_plan():
    check(P.plan(6) == ["GROOVE", "GROOVE", "DROP", "DROP", "GROOVE", "OUTRO"], "six phrases: the intro and the end (%s)" % P.plan(6))
    check(P.plan(1) == P.plan(6), "less than six: six")
    check(all(len(P.plan(n)) == max(6, n) for n in range(1, 300)), "every arc is as long as asked for")
    p = P.plan(20)
    check(P.summary(p) == "GROOVE 2, DROP 2, BREAK 1, BUILD 1, DROP 3, BREAK 1, BUILD 1, DROP 3, BREAK 1, "
          "BUILD 1, DROP 2, GROOVE 1, OUTRO 1", "twenty: two rounds of the body and what is left as a third, shorter (%s)" % P.summary(p))
    check(all(p2 == "DROP" for n in range(1, 120) for p1, p2 in zip(P.plan(n), P.plan(n)[1:]) if p1 == "BUILD"),
          "a BUILD is always followed by DROP")
    check(P.phrases_for(20, 1.875, 16) == 40 and P.phrases_for(5, 60.0 * 4 / 174, 16) == 14 and P.phrases_for(4, 1.875, 4) == 32,
          "minutes into phrases (20 at 128 BPM, 16 bars: 40; 5 at 174: 14; 4 in phrases of 4: 32)")
    t = P.tail(7, after="BUILD")
    check(t[0] == "DROP" and len(t) == 7 and t[-2:] == ["GROOVE", "OUTRO"], "a tail after a build: DROP first, the end last (%s)" % t)
    check(P.tail(1) == ["OUTRO"] and P.tail(2) == ["GROOVE", "OUTRO"], "one phrase left: OUTRO; two: GROOVE, OUTRO")


def t_run():
    """started while stopped, five minutes at 128 BPM with phrases of 16: ten phrases"""
    r = Rig(minutes=5)
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    first = names(r.sent)
    check(r.p.on and r.p.section == "GROOVE" and first == ["E35", "G-DB", "NOW"],
          "on while stopped: GROOVE at once - energy 35, the drums and the bass play, the queue now (%s)" % first)
    check(P.summary(r.p.plan) == "GROOVE 2, DROP 2, BREAK 1, BUILD 1, DROP 2, GROOVE 1, OUTRO 1", "the plan (%s)" % P.summary(r.p.plan))
    check(r.leds[-1][0] == 2 and r.leds[-1][1] == 1 and r.leds[-1][8] == 1 and r.leds[-1][13] == 1,
          "LEDs: pad 1 passing (waiting for PLAY), 5 minutes, GROOVE, the intro (%s)" % r.leds[-1])
    t_play = r.t
    del r.sent[:]
    got, last = r.cross()                                 # phrase 1 (GROOVE) into phrase 2 (GROOVE)
    check(names(got) == [] and r.p.pos == 1, "GROOVE into GROOVE: nothing sent (%s)" % names(got))
    check(r.leds[-1][0] == 1, "playing: pad 1 lit (%s)" % r.leds[-1])
    got, last = r.cross()
    check(names(got) == ["DROP"], "into DROP: a DROP at the last bar's start - it brings back what is out (%s)" % names(got))
    check(got[0][0] == last, "... queued at the last bar's first moment: the FM-1 runs it at the boundary (%.3f s after)" % (got[0][0] - last))
    check(r.p.section == "DROP" and r.p.pos == 2, "phrase 3: DROP (%s %d)" % (r.p.section, r.p.pos))
    got, _ = r.cross()
    check(names(got) == ["FILL"], "DROP into DROP: a FILL (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["FILL", "G-M", "E40"] and all(t == got[0][0] for t, _ in got),
          "DROP into BREAK: a FILL, only the melodic ones, energy 40 - all at the last bar's start (%s)" % names(got))
    check(r.leds[-1][10] == 1 and r.leds[-1][11] == 2 and r.leds[-1][14] == 1, "LEDs: BREAK lit, BUILD coming, the body (%s)" % r.leds[-1])
    got, _ = r.cross()
    check(names(got) == ["G-DM", "E60", "RISER"],
          "BREAK into BUILD: the drums and the melodic ones, energy 60, the RISER at its first bar (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["DROP"], "BUILD into DROP: the DROP (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["FILL"], "DROP into DROP (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["FILL", "G-DB", "E35"], "DROP into the end's GROOVE (%s)" % names(got))
    check(r.leds[-1][15] == 1, "LEDs: the end (%s)" % r.leds[-1])
    got, _ = r.cross()
    check(names(got) == ["G-M", "E0"], "GROOVE into OUTRO: the melodic ones, energy down to 0 (%s)" % names(got))
    while r.bar % 16 != 15:
        r.play_bars(1)
    last = r.t
    r.stato()                                             # OUTRO's last bar
    check(names(r.since(last)) == ["STOP"], "OUTRO's last bar: STOP at the end of the bar (%s)" % names(r.since(last)))
    r.run_to(r.t + r.bar_s + 0.5)                         # (the FM-1 stops: no STATO comes)
    check(names(r.since(last)) == ["STOP", "G-ALL", "NOW"] and not r.p.on and r.p.section is None,
          "... and the piece is over: every track back, the pilot off (%s)" % names(r.since(last)))
    check(abs((r.t - t_play) - 10 * 16 * r.bar_s - 0.5) < 0.01, "ten phrases of 16 bars: five minutes (%.1f s)" % (r.t - t_play))
    check(r.leds[-1] == [0, 1] + [0] * 14, "the LEDs at the end: only the minutes (%s)" % r.leds[-1])


def t_start_playing():
    r = Rig(minutes=10, bars=8)
    r.play_bars(3)                                        # bars 0-2 of a phrase of 8
    r.p.on_key(0, r.t)
    check(r.p.armed and names(r.sent) == [] and r.leds[-1][0] == 2, "on while it plays: armed, nothing sent yet, pad 1 passing")
    check(r.leds[-1][8] == 2, "... GROOVE passing (coming)")
    r.play_bars(4)                                        # bars 3-6
    last = r.t
    r.play_bars(1)                                        # bar 7: the last
    check(names(r.since(last)) == ["G-DB", "E35"], "the phrase's last bar: what GROOVE needs (%s)" % names(r.since(last)))
    r.stato()
    check(not r.p.armed and r.p.pos == 0 and r.p.section == "GROOVE", "the next phrase: the plan's first")
    # in the last bar already, with time left: that boundary
    r2 = Rig(minutes=10, bars=8)
    r2.play_bars(7)                                       # bars 0-6
    r2.stato()                                            # bar 7 begins
    r2.run_to(r2.t + 0.5)
    r2.p.on_key(0, r2.t)
    r2.run_to(r2.t + r2.bar_s - 0.5)
    check(names(r2.sent) == ["G-DB", "E35"] and r2.sent[1][0] < r2.t, "on in the last bar with time left: at its boundary (%s)" % names(r2.sent))


def t_pads():
    r = Rig(minutes=20)
    r.play_bars(1)
    r.p.on_key(0, r.t)
    r.cross()                                             # the plan's first phrase begins
    r.cross()                                             # ... its second (GROOVE)
    r.play_bars(4)                                        # (in the middle of the phrase)
    check(r.p.pos == 1, "phrase %d of the plan" % (r.p.pos + 1))
    n0 = len(r.p.plan)
    r.p.on_key(1, r.t)                                    # 5 minutes from now
    left = len(r.p.plan) - (r.p.pos + 1)
    check(r.p.minutes == 5 and left == P.phrases_for(5, r.bar_s, 16) and r.p.plan[:2] == ["GROOVE", "GROOVE"],
          "5 minutes from now: %d phrases left (it was %d in all)" % (left, n0))
    check(r.leds[-1][1] == 1 and r.leds[-1][4] == 0, "the LEDs: 5 lit, 20 off")
    r.p.on_key(10, r.t)                                   # BREAK at the next phrase
    check(r.p.plan[r.p.pos + 1] == "BREAK" and r.leds[-1][10] == 2, "BREAK tapped: the next phrase (%s)" % r.p.plan[r.p.pos:r.p.pos + 3])
    r.p.on_key(11, r.t)                                   # BUILD instead
    check(r.p.plan[r.p.pos + 1:r.p.pos + 3] == ["BUILD", "DROP"], "BUILD tapped: the next, and DROP after it (%s)" % r.p.plan[r.p.pos:r.p.pos + 4])
    while r.bar % 16 != 15:
        r.play_bars(1)
    r.stato()                                             # the last bar: prepared
    r.p.on_key(12, r.t)                                   # OUTRO now: the boundary is prepared, so at the phrase after
    check(r.p.plan[r.p.pos + 1:] == ["BUILD", "OUTRO"], "OUTRO tapped in the last bar: after the BUILD (%s)" % r.p.plan[r.p.pos + 1:])
    r.run_to(r.t + r.bar_s)
    r.bar += 1
    r.stato()
    check(r.p.section == "BUILD", "BUILD (%s)" % r.p.section)
    r.cross()
    check(r.p.section == "OUTRO", "then OUTRO (%s)" % r.p.section)
    r.p.on_key(0, r.t)                                    # off
    check(not r.p.on and names(r.sent[-2:]) == ["G-ALL", "NOW"] and r.leds[-1][0] == 0, "off: every track back at the next bar (%s)" % names(r.sent[-2:]))


def t_pads_off():
    """the pilot off: a section stays until another is tapped; BUILD goes into DROP; OUTRO stops"""
    r = Rig(bars=4)
    r.play_bars(1)
    r.p.on_key(10, r.t)                                   # BREAK
    check(not r.p.on and r.p.request == "BREAK" and r.leds[-1][10] == 2, "off: BREAK for the next phrase")
    r.play_bars(3)
    r.stato()
    check(r.p.section == "BREAK" and r.p.request is None and names(r.sent) == ["G-M", "E40"], "BREAK (%s)" % names(r.sent))
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(8)
    check(r.p.section == "BREAK" and len(r.sent) == 2, "... and it stays (%s)" % names(r.sent))
    r.p.on_key(11, r.t)
    while r.bar % 4 != 0:
        r.play_bars(1)
    r.stato()
    check(r.p.section == "BUILD" and names(r.sent)[-3:] == ["G-DM", "E60", "RISER"], "BUILD (%s)" % names(r.sent))
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(3)
    r.stato()
    check(r.p.section == "DROP" and names(r.sent)[-1:] == ["DROP"], "... then DROP by itself (%s)" % names(r.sent)[-3:])
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.p.on_key(12, r.t)                                   # OUTRO
    r.play_bars(3)
    r.stato()
    check(r.p.section == "OUTRO", "OUTRO (%s)" % r.p.section)
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(2)
    last = r.t
    r.stato()                                             # OUTRO's last bar
    r.run_to(r.t + r.bar_s + 0.5)
    check(names(r.since(last)) == ["STOP", "G-ALL", "NOW"] and r.p.section is None, "OUTRO's end: STOP, then every track back (%s)" % names(r.since(last)))
    # stopped: a section at once
    r2 = Rig()
    r2.stato(playing=False)
    r2.p.on_key(9, r2.t)
    check(r2.p.section == "DROP" and names(r2.sent) == ["G-ALL", "NOW"], "stopped, DROP: at once (%s)" % names(r2.sent))


def t_stop_and_restart():
    d = tempfile.mkdtemp()
    path = os.path.join(d, "pilota.json")
    r = Rig(minutes=10, state=path, bars=8)
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    r.play_bars(8 + 5)                                    # into the plan's phrase 2, bar 6 of 8
    pos = r.p.pos
    r.run_to(r.t + 3 * r.bar_s)                           # STOP: no STATO for three bars
    check(not r.p.playing and r.leds[-1][0] == 2, "the transport stopped (no bar line for 2.5 bars): pad 1 passing")
    r.bar = 0
    r.play_bars(1)                                        # PLAY: the phrase again
    check(r.p.pos == pos and r.p.playing, "PLAY again: the same phrase of the plan (%d)" % r.p.pos)
    # the bridge goes away for a phrase and a half and comes back
    r.play_bars(4)
    saved_pos = r.p.pos
    r2 = Rig(minutes=10, state=path, bars=8)
    r2.t, r2.bar = r.t + 12 * r.bar_s, r.bar + 12
    r2.p = P.Pilota(r2.send, r2.leds.append, log=r2.logs.append, state_path=path, clock=lambda: r2.t, wall=lambda: 1000.0 + r2.t)
    check(r2.p.on and r2.p.pos == saved_pos, "a new bridge: the pilot taken up again (%s)" % r2.logs)
    r2.play_bars(1)
    check(r2.p.pos == saved_pos + 2 and any("went by" in x for x in r2.logs), "two phrases went by: the plan moved on (%d -> %d)" % (saved_pos, r2.p.pos))
    sec = r2.p.plan[r2.p.pos]
    want = [[P.MV_SEZIONE, P.GROUPS[sec], 0], [P.MV_ADESSO, 0, 0]]
    check([m for _, m in r2.sent][-2:] == want or (sec == "BUILD" and [m for _, m in r2.sent][-3:-1] == want),
          "... and the groups of %s said again, whatever the last bridge had sent (%s)" % (sec, names(r2.sent)))
    # the bridge starts again while the FM-1 is stopped in the middle of a piece: at PLAY the groups are said again
    r4 = Rig(minutes=10, state=path, bars=8)
    r4.t = r2.t + 5.0
    r4.p = P.Pilota(r4.send, r4.leds.append, log=r4.logs.append, state_path=path, clock=lambda: r4.t, wall=lambda: 1000.0 + r4.t)
    r4.stato(playing=False)
    check(r4.p.on and names(r4.sent) == [], "a new bridge, the FM-1 stopped: nothing sent yet (%s)" % names(r4.sent))
    r4.bar = 0
    r4.play_bars(1)
    sec = r4.p.section
    check([m for _, m in r4.sent] == [[P.MV_SEZIONE, P.GROUPS[sec], 0], [P.MV_ADESSO, 0, 0]], "PLAY: the groups of %s, the phrase again (%s)" % (sec, names(r4.sent)))
    # the bridge starts again once OUTRO's stop was asked: the piece ends all the same
    with open(path) as f:
        d = json.load(f)
    d.update(section="OUTRO", groups=P.MELODIC, stop_sent=True, plan=d["plan"][:d["pos"]] + ["OUTRO"])
    with open(path, "w") as f:
        json.dump(d, f)
    r5 = Rig(minutes=10, state=path, bars=8)
    r5.t = r4.t + 1.0
    r5.p = P.Pilota(r5.send, r5.leds.append, log=r5.logs.append, state_path=path, clock=lambda: r5.t, wall=lambda: 1000.0 + r5.t)
    r5.run_to(r5.t + 2.5 * r5.p.bar_s)
    check(not r5.p.on and names(r5.sent) == ["G-ALL", "NOW"], "OUTRO's stop asked before the restart: the piece over, every track back (%s)" % names(r5.sent))
    # 0.47: a state 0.46 kept, with the sections under their old names (the bridge restarts with the update): taken up
    # again under the new ones - the plan whole, the section, a section asked for
    r6 = Rig(minutes=10, state=path, bars=8)
    r6.stato(playing=False)
    r6.p.on_key(0, r6.t)
    r6.play_bars(8 + 2)
    with open(path) as f:
        d = json.load(f)
    new_plan, back = list(d["plan"]), {v: k for k, v in P.OLD_NAMES.items()}
    d.update(plan=[back[x] for x in d["plan"]], section=back[d["section"]], request="TENSIONE")
    with open(path, "w") as f:
        json.dump(d, f)
    r7 = Rig(minutes=10, state=path, bars=8)
    r7.t = r6.t + 1.0
    r7.p = P.Pilota(r7.send, r7.leds.append, log=r7.logs.append, state_path=path, clock=lambda: r7.t, wall=lambda: 1000.0 + r7.t)
    check(sorted(P.OLD_NAMES) == ["ESSENZIALE", "FINE", "PIENO", "RESPIRO", "TENSIONE"] and r7.p.on and r7.p.plan == new_plan
          and r7.p.section == new_plan[d["pos"]] and r7.p.request == "BUILD",
          "0.47: a state kept with the old names (ESSENZIALE, PIENO, RESPIRO, TENSIONE, FINE) is taken up again with the new ones (%s %s %s)"
          % (r7.p.on, r7.p.section, r7.p.plan[:5]))
    # a lost STATO at the last bar: the section comes late, at the boundary
    r3 = Rig(minutes=10, bars=4)
    r3.stato(playing=False)
    r3.p.on_key(0, r3.t)
    del r3.sent[:]
    r3.play_bars(4 + 3)                                   # phrase 1, then bars 0-2 of phrase 2
    r3.run_to(r3.t + r3.bar_s); r3.bar += 1               # (bar 3's STATO lost)
    r3.stato()                                            # phrase 3 (DROP) begins
    check(r3.p.section == "DROP" and names(r3.sent) == ["E85", "G-ALL", "NOW"], "a lost last bar: DROP late - its energy, every track back at the next bar (%s)" % names(r3.sent))
    # an FM-1 before 0.44 takes no MOSSA: the pilot does nothing, and says so
    r6 = Rig(minutes=5)
    r6.version = 2
    r6.stato(playing=False)
    r6.p.on_key(0, r6.t)
    r6.play_bars(20)
    check(not r6.sent and not r6.p.on and r6.p.status()["old_fm1"] and any("before 0.44" in x for x in r6.logs),
          "an FM-1 before 0.44: nothing sent, the pilot off, said (%s)" % r6.logs[-1:])


def t_energy_back():
    """0.46.1: THE ENERGY IS GIVEN BACK - the pilot asks the FM-1 of 0.46.1 (protocol 6) for the energy the player had
    before it: a couple of bars after the end of OUTRO, at once when it is turned off; an older FM-1 is not asked"""
    r = Rig(minutes=5)
    r.version = 6
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    check(r.p.lent and names(r.sent) == ["E35", "G-DB", "NOW"], "on while stopped: the first section sets the energy - it is lent (%s)" % names(r.sent))
    for _ in range(9):
        r.cross()
    while r.bar % 16 != 15:
        r.play_bars(1)
    last = r.t
    r.stato()                                             # OUTRO's last bar
    r.run_to(r.t + r.bar_s + 0.5)                         # the FM-1 stops; the piece is over
    check(names(r.since(last)) == ["STOP", "G-ALL", "NOW"] and r.p.lent,
          "the piece is over: the tracks back at once - the energy not yet, what rings would open up (%s)" % names(r.since(last)))
    r.run_to(r.t + P.ENERGY_BACK_BARS * r.bar_s - 0.6)
    check("E-BACK" not in names(r.since(last)), "... three bars and a half later: not yet (%s)" % names(r.since(last)))
    r.run_to(r.t + 0.7)
    got = r.since(last)
    check(P.ENERGY_BACK_BARS == 4.0 and names(got)[-1] == "E-BACK" and names(got).count("E-BACK") == 1 and not r.p.lent
          and abs(got[-1][0] - (last + r.bar_s + 0.3 + 4 * r.bar_s)) < 0.02,
          "four bars after the end: the energy the player had is asked back, once (%s, %.2f s after the last bar began)" % (names(got), got[-1][0] - last))
    check(any("the energy is the player's again" in ln for ln in r.logs), "... and the log says so")
    # the pilot on again before the energy came back: nothing is given back in the middle of the new piece
    r = Rig(minutes=5)
    r.version = 6
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    r.p.on_key(12, r.t)                                   # OUTRO asked for: the next phrase
    r.cross()
    while r.bar % 16 != 15:
        r.play_bars(1)
    r.stato()
    r.run_to(r.t + 2.7 * r.bar_s)                         # over, and the silence was heard; the energy is due four bars from the end
    check(not r.p.on and not r.p.playing and r.p.lent and any(d[1] == "energy" for d in r.p.due),
          "OUTRO asked for, the piece over: the energy is due (%s)" % r.p.due)
    t0 = r.t
    r.p.on_key(0, r.t)                                    # ... and the pilot is turned on again before it came
    r.run_to(r.t + 6 * r.bar_s)
    check("E-BACK" not in names(r.since(t0)) and r.p.lent and names(r.since(t0))[:1] == ["E35"],
          "the pilot on again before that: its section's energy, and nothing given back meanwhile (%s)" % names(r.since(t0)))
    # PLAY before the energy came back after an OUTRO (the pilot off): it comes back with the first bar
    r5 = Rig(minutes=5)
    r5.version = 6
    r5.stato(playing=False)
    r5.p.on_key(0, r5.t)
    r5.p.on_key(12, r5.t)                                 # OUTRO
    r5.cross()
    while r5.bar % 16 != 15:
        r5.play_bars(1)
    r5.stato()
    r5.run_to(r5.t + r5.bar_s + 0.2)
    r5.stato(playing=False)                               # (the FM-1 of 0.46.1 says the stop)
    check(not r5.p.on and r5.p.lent and "E-BACK" not in names(r5.sent), "OUTRO, the stop said: the energy waits its four bars (%s)" % names(r5.sent)[-4:])
    r5.t += 1.0
    t0 = r5.t
    r5.bar = 0
    r5.stato()                                            # PLAY, a second later
    check(names(r5.since(t0)) == ["E-BACK"] and not r5.p.lent and not any(d[1] == "energy" for d in r5.p.due),
          "PLAY before that: the energy is asked back at once, with the first bar (%s)" % names(r5.since(t0)))
    # turned off while it leads: at once, with the tracks
    t0 = r.t
    r.p.on_key(0, r.t)
    check(names(r.since(t0)) == ["G-ALL", "NOW", "E-BACK"] and not r.p.lent, "turned off: the tracks back at the next bar, the energy from now (%s)" % names(r.since(t0)))
    r.t += 0.5
    t0 = r.t
    r.p.on_key(0, r.t); r.p.on_key(0, r.t)
    check(names(r.since(t0)).count("E-BACK") == 1, "on and off again: asked back once more (%s)" % names(r.since(t0)))
    # a section tapped with the pilot off sets the energy too; DROP comes with the DROP's
    r = Rig(minutes=5)
    r.version = 6
    r.stato(playing=False)
    r.p.on_key(9, r.t)                                    # DROP, the pilot off, stopped
    check(not r.p.lent or names(r.sent) != [], "a pad's DROP while stopped (%s)" % names(r.sent))
    r.p.on_key(10, r.t)                                   # BREAK: energy 40
    check(r.p.lent and "E40" in names(r.sent), "a pad's section with the pilot off sets the energy: lent (%s)" % names(r.sent))
    # an FM-1 before 0.46.1 keeps nothing: not asked, said once
    r = Rig(minutes=5)                                    # (version 3)
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    r.t += 0.5
    t0 = r.t
    r.p.on_key(0, r.t)
    check(names(r.since(t0)) == ["G-ALL", "NOW"] and not r.p.lent and any("before 0.46.1" in ln for ln in r.logs),
          "an FM-1 before 0.46.1: nothing asked back, and the log says why (%s)" % names(r.since(t0)))
    # across a restart of the bridge: lent is kept; a piece that was over gives it back once the FM-1 has spoken
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "pilota.json")
        r = Rig(minutes=5, state=path)
        r.version = 6
        r.stato(playing=False)
        r.p.on_key(0, r.t)
        r.play_bars(3)
        r2 = Rig(minutes=5)
        r2.t = r.t + 1.0
        r2.p = P.Pilota(r2.send, r2.leds.append, log=r2.logs.append, state_path=path, clock=lambda: r2.t, wall=lambda: 1000.0 + r2.t)
        check(r2.p.on and r2.p.lent, "the bridge started again while the pilot leads: the energy is still lent")
        r.p.on_key(12, r.t)                               # OUTRO
        r.cross()
        while r.bar % 16 != 15:
            r.play_bars(1)
        r.stato()
        r.run_to(r.t + r.bar_s + 0.5)                     # over: the energy due in two bars - and the bridge goes now
        check(json.load(open(path)).get("lent") is True and not json.load(open(path)).get("on"), "the piece over, the energy not given back yet: the file says so")
        r3 = Rig(minutes=5)
        r3.t = r.t + 0.2
        r3.version = 6
        r3.p = P.Pilota(r3.send, r3.leds.append, log=r3.logs.append, state_path=path, clock=lambda: r3.t, wall=lambda: 1000.0 + r3.t)
        r3.p.tick(r3.t)
        check(r3.p.lent and names(r3.sent) == [], "started again: nothing is asked before the FM-1 has said which it is (%s)" % names(r3.sent))
        r3.stato(playing=False)
        r3.run_to(r3.t + 1.5)
        check(names(r3.sent) == ["E-BACK"] and not r3.p.lent, "... then the energy is asked back (%s)" % names(r3.sent))


def t_mid_bar():
    """0.46.1: a bridge that starts again asks the FM-1 for its STATO (DIMMI): the first one the pilot hears comes in the
    middle of a bar - the bar's length is not measured from it (it was: one short bar, and a tempo off by half)"""
    r = Rig(minutes=5)
    r.bar = 37
    r.t = 500.0
    r.stato()                                             # the answer to DIMMI: bar 37, somewhere in it
    r.t += 0.4
    r.bar = 38
    r.stato()                                             # the line of bar 38, 0.4 s later
    check(r.p.bar_s is None, "a STATO in the middle of a bar, then the next line: no bar is measured from that (%s)" % r.p.bar_s)
    r.t += 1.875
    r.bar = 39
    r.stato()
    check(r.p.bar_s is not None and abs(r.p.bar_s - 1.875) < 1e-6, "from a line to the next: the bar as it is (%s)" % r.p.bar_s)
    r2 = Rig(minutes=5)
    r2.stato(playing=False)
    r2.bar = 0
    r2.stato()                                            # PLAY: its STATO is at the start
    r2.t += 1.875
    r2.bar = 1
    r2.stato()
    check(r2.p.bar_s is not None and abs(r2.p.bar_s - 1.875) < 1e-6, "PLAY's own STATO is at the bar's line: the first bar is measured (%s)" % r2.p.bar_s)


def t_drop_in():
    """0.47.1: in how many phrases a DROP lands, as the garden asks it at every bar (status: drop) - 2 in the phrase before
    the last, 1 in the last, 0 while it is on and when it goes on; the pads; the pilot off"""
    r = Rig(minutes=5, bars=4)
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    said, plan = {}, []
    for _ in range(4 * 60):
        if not r.p.on:
            break
        r.stato()
        if r.p.pos >= 0 and r.p.on:
            plan = list(r.p.plan)
            said.setdefault(r.p.pos, set()).add(r.p.status()["drop"])
        r.run_to(r.t + r.bar_s)
        r.bar += 1
    lands = [i for i in range(1, len(plan)) if plan[i] == "DROP" and plan[i - 1] != "DROP"]
    want = {i: {1 if i + 1 in lands else 2 if i + 2 in lands else 0} for i in said}
    check(len(lands) >= 4 and len(said) == len(plan) and said == want,
          "a piece of %d phrases, %d DROPs land in it: said at every bar of the two phrases before each, and at no other (%s)" % (len(plan), len(lands), said if said != want else "all"))
    # the pads, the pilot on
    r = Rig(minutes=20)
    r.play_bars(1)
    r.p.on_key(0, r.t)
    check(r.p.drop_in() == 0, "armed, GROOVE twice first: no DROP in the next two phrases (%s)" % r.p.plan[:3])
    r.cross(); r.cross()
    check(r.p.pos == 1 and r.p.drop_in() == 1, "GROOVE's second phrase: a DROP at the boundary to come")
    r.p.on_key(10, r.t)
    check(r.p.drop_in() == 2, "BREAK tapped instead, then the plan's DROP: at the one after (%s)" % r.p.plan[1:5])
    r.p.on_key(8, r.t)
    r.p.on_key(11, r.t)
    check(r.p.drop_in() == 2, "BUILD tapped: DROP after it")
    r.p.on_key(9, r.t)
    check(r.p.drop_in() == 1, "DROP tapped: at the boundary to come")
    r.cross()
    check(r.p.section == "DROP" and r.p.drop_in() == 0, "DROP on, and DROP again: none lands (%s)" % r.p.plan[r.p.pos:r.p.pos + 3])
    # the pilot off: a section stays, a BUILD goes into DROP, one tapped in the last bar comes at the boundary after
    r = Rig(bars=4)
    r.play_bars(1)
    check(r.p.drop_in() == 0, "the pilot off, nothing asked for: none")
    r.p.on_key(11, r.t)
    check(r.p.drop_in() == 2, "BUILD tapped with the pilot off: a DROP at the boundary after")
    r.play_bars(3)
    r.stato()
    check(r.p.section == "BUILD" and r.p.drop_in() == 1, "in BUILD: at the boundary to come")
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.p.on_key(10, r.t)
    r.play_bars(3)
    r.stato()
    check(r.p.section == "BREAK" and r.p.drop_in() == 0, "BREAK tapped instead: it stays, no DROP")
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(2)
    r.stato()                                             # the phrase's last bar: prepared, nothing changes
    r.p.on_key(9, r.t)
    check(r.p.prepared and r.p.drop_in() == 2, "DROP tapped in the phrase's last bar: at the boundary after")
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.stato()
    check(r.p.section == "BREAK" and r.p.drop_in() == 1, "... then at the one to come")
    r.p.on_key(9, r.t)
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(3)
    r.stato()
    check(r.p.section == "DROP" and r.p.drop_in() == 0, "it landed: none")


class RigDrop(Rig):
    """the FM-1 of 0.47.1: its STATO says a DROP that waits in the queue (1) and one that has run in the phrase that plays (2)
    - whoever asked for it; the queue runs at the phrase's line, a DROP sets the energy to 85"""

    def __init__(self, minutes=5, bars=4, bar_s=1.875):
        self.waits = self.ran = False
        self.energy, self.lined = 50, None
        self.told = 0                                     # 0.47.3: how many times it was asked for its STATO (DIMMI)
        super().__init__(minutes=minutes, bars=bars, bar_s=bar_s)
        self.version = 7

    def pad(self, k):
        """a pad of the row, and the FM-1's answer if the pilot asks it something (0.47.3: DIMMI - a STATO in mid-bar)"""
        n = self.told
        self.p.on_key(k, self.t)
        if self.told > n:
            self.run_to(self.t + 0.01)
            self.stato()

    def send(self, kind, a=0, b=0):
        if kind == P.MV_DIMMI:                            # (no move: it changes nothing in the journey)
            self.told += 1
            return
        super().send(kind, a, b)
        self.waits = self.waits or kind == P.MV_DROP
        if kind == P.MV_ENERGIA and a <= 100:
            self.energy = a

    def stato(self, playing=True, bar=None, pbar=None):
        if self.bar != self.lined and playing:
            self.lined = self.bar
            if self.bar % self.bars == 0:                 # the phrase's line: the queue runs, then the STATO goes out
                self.ran, self.waits = self.waits, False
                self.energy = max(self.energy, 85) if self.ran else self.energy
        st = dict(bar=self.bar, scene=0, snap=None, root=0, scale=0, deg=0, col=0, harm=0, phrase_bar=self.bar % self.bars,
                  phrase_bars=self.bars, energy=self.energy, set_genre=0, queue=0, playing=1 if playing else 0, version=self.version)
        if self.version >= 7:
            st["drop"] = (1 if self.waits else 0) | (2 if self.ran else 0)
        self.p.on_stato(st, self.t)

    def yours(self):
        """the player's DROP: into the queue"""
        self.waits = True

    def to_bar(self, k):
        """on into bar k of the phrase (its STATO said, the bar not over)"""
        while self.bar % self.bars != k:
            self.play_bars(1)
        self.stato()

    def boundary(self):
        """from the bar that plays to the next phrase's first STATO -> what went out meanwhile, as words"""
        n0 = len(self.sent)
        self.run_to(self.t + self.bar_s); self.bar += 1
        while self.bar % self.bars:
            self.play_bars(1)
        self.stato()
        return names(self.sent[n0:])


def t_asked():
    """0.47.2: WHAT IS ASKED FOR IS DONE - the pad of the section that is on already, as the pilot thinks; AND THE PLAYER'S
    DROP IS THE PILOT'S - one that waits when the phrase's last bar begins, one that has run without the pilot knowing"""
    # ---- the pads, the pilot off
    r = RigDrop()
    r.play_bars(1); r.to_bar(1)
    r.p.on_key(9, r.t)
    got = r.boundary()
    check(got == ["DROP"] and r.p.section == "DROP", "the pilot off, DROP from its pad: a DROP (%s)" % got)
    r.to_bar(1)
    check(r.p.drop_in() == 0 and r.leds[-1][9] == 1, "DROP is on: none lands, its pad lit")
    r.p.on_key(9, r.t)
    check(r.p.drop_in() == 1 and r.leds[-1][9] == 2, "the same pad again: the garden is told of a DROP, the pad passes (%d, %s)" % (r.p.drop_in(), r.leds[-1][9]))
    got = r.boundary()
    check(got == ["DROP"] and r.ran and r.leds[-1][9] == 1, "... and a DROP it is, not a FILL alone (%s, %s)" % (got, r.leds[-1]))
    got = r.boundary()
    check(got == [], "nothing asked for: nothing sent (%s)" % got)
    r.to_bar(3)
    r.p.on_key(9, r.t)                                    # in the phrase's last bar: at the boundary after
    check(r.p.drop_in() == 2, "tapped in the phrase's last bar: a DROP at the boundary after (%d)" % r.p.drop_in())
    got = r.boundary()
    check(got == [] and r.p.drop_in() == 1, "... not at this one (%s, %d)" % (got, r.p.drop_in()))
    got = r.boundary()
    check(got == ["DROP"], "... at that one (%s)" % got)
    r.p.on_key(10, r.t)
    got = r.boundary()
    check(got == ["FILL", "G-M", "E40"], "BREAK (%s)" % got)
    r.p.on_key(10, r.t)                                   # (the drums brought back in by hand meanwhile: the pilot does not know)
    got = r.boundary()
    check(got == ["G-M", "E40"], "BREAK's pad again: said whole - the groups, the energy (%s)" % got)
    # ---- BREAK, the player's DROP, BREAK again
    r.to_bar(1); r.yours()
    r.play_bars(1); r.stato()
    check(r.leds[-1][9] == 2 and r.p.status()["coming"] == "DROP", "the player's DROP waits in the queue: DROP's pad passes, the page says it comes (%s)" % r.leds[-1])
    got = r.boundary()
    check(got == [] and r.ran and r.p.section == "DROP" and r.leds[-1][9] == 1 and r.leds[-1][10] == 0,
          "... it lands, the section is DROP, and the pilot sent no second one (%s, %s)" % (got, r.p.section))
    r.p.on_key(10, r.t)
    got = r.boundary()
    check(got == ["FILL", "G-M", "E40"] and r.p.section == "BREAK", "BREAK's pad after it: BREAK (%s)" % got)
    # a DROP of the player's while DROP is on: the pad passes, whoever asked for it
    r.p.on_key(9, r.t); r.boundary()
    r.to_bar(1); r.yours(); r.play_bars(1); r.stato()
    check(r.p.section == "DROP" and r.leds[-1][9] == 2, "a DROP of the player's waits while DROP is on: its pad passes (%s)" % r.leds[-1])
    got = r.boundary()
    check(got == [] and r.ran and r.leds[-1][9] == 1, "... and is lit once it plays (%s, %s)" % (got, r.leds[-1]))
    r.p.on_key(10, r.t); r.boundary()
    # ---- the last word: a section's pad tapped after the player's DROP
    r.to_bar(1); r.yours(); r.play_bars(1); r.stato()
    r.p.on_key(8, r.t)
    got = r.boundary()
    check(r.ran and r.p.section == "GROOVE" and got == ["G-DB", "E35", "E35", "G-DB", "NOW"],
          "the player's DROP, then GROOVE's pad: GROOVE - and said once more after the DROP that ran under it (%s, %s)" % (r.p.section, got))
    got = r.boundary()
    check(r.p.section == "GROOVE" and got == [], "... and GROOVE stays (%s)" % got)
    # a pad first, then the player's DROP: the DROP
    r.p.on_key(10, r.t); r.play_bars(1); r.yours()
    got = r.boundary()
    check(got == [] and r.p.section == "DROP", "a pad, then the player's DROP: the DROP (%s, %s)" % (got, r.p.section))
    # no section on, and the player's DROP: nothing of the pilot's
    r = RigDrop()
    r.play_bars(1); r.yours()
    got = r.boundary() + r.boundary()
    check(got == [] and r.p.section is None, "the pilot off and no section on: a DROP of the player's is only the player's (%s)" % got)
    r.p.on_key(10, r.t); r.play_bars(1); r.yours()
    got = r.boundary()
    check(got == [] and r.p.section == "DROP", "... but after a pad of a first section it is the last word (%s, %s)" % (got, r.p.section))
    # ---- the pilot on: the plan goes on after the player's DROP
    r = RigDrop(minutes=20)
    r.stato(playing=False); r.p.on_key(0, r.t)
    for _ in range(4):
        got = r.boundary()
    check(r.p.section == "BREAK", "the pilot on: BREAK (%s)" % r.p.plan[:9])
    r.to_bar(1); r.yours()
    n = len(r.p.plan)
    got = r.boundary()
    check(got == [] and r.p.section == "DROP" and r.p.plan[4:7] == ["BREAK", "DROP", "DROP"] and len(r.p.plan) == n,
          "the player's DROP in the BREAK: the section DROP comes in the place of the BUILD, no RISER under it (%s, %s)" % (got, r.p.plan[4:9]))
    r.boundary(); r.boundary(); r.boundary()
    check(r.p.section == "DROP" and r.p.next_section() == "BREAK", "the plan goes on: DROP's last phrase (%s)" % r.p.plan[4:10])
    r.to_bar(3)                                           # its last bar: the BREAK is on its way
    check(r.p.coming == "BREAK", "... the BREAK prepared")
    r.yours()
    got = r.boundary()
    check(got == ["G-ALL", "NOW"] and r.p.section == "DROP" and r.p.plan[r.p.pos] == "DROP",
          "a DROP of the player's asked for then: the section is DROP, its groups said once more (%s, %s)" % (got, r.p.section))
    # with NOW, or MOVES AT the bar: in the middle of a phrase
    r.p.on_key(10, r.t); r.boundary()
    check(r.p.section == "BREAK", "BREAK")
    r.play_bars(1); r.ran, r.energy = True, 85
    r.stato()
    check(r.p.section == "DROP" and r.p.plan[r.p.pos] == "DROP" and r.leds[-1][9] == 1, "a DROP run in the middle of the BREAK: DROP from there (%s)" % r.p.section)
    # ---- armed: the player's DROP before the first section
    r = RigDrop(minutes=20)
    r.play_bars(1); r.p.on_key(0, r.t); r.play_bars(1); r.yours()
    got = r.boundary()
    check(got == [] and r.p.section == "DROP" and r.p.plan[:3] == ["DROP", "GROOVE", "DROP"],
          "the pilot turned on, then the player's DROP: the piece begins with it (%s, %s)" % (got, r.p.plan[:4]))
    # ---- stopped: a DROP made with NOW, then PLAY - the piece begins with it; the pilot turned on after it: GROOVE
    r = RigDrop(minutes=20)
    r.stato(playing=False); r.p.on_key(0, r.t)
    r.waits, r.energy = True, 85                          # (it runs at once: the first STATO of PLAY says it has run)
    r.stato()
    check(r.p.section == "DROP" and r.p.plan[:3] == ["DROP", "GROOVE", "DROP"] and r.leds[-1][9] == 1,
          "stopped, the pilot on, a DROP with NOW, PLAY: the section is DROP (%s, %s)" % (r.p.section, r.p.plan[:4]))
    r = RigDrop(minutes=20)
    r.waits = True
    r.stato(playing=False); r.p.on_key(0, r.t)
    r.lined, r.waits, r.ran = 0, False, True              # (... the DROP first, then the pilot's GROOVE: its 35)
    r.stato()
    check(r.energy == 35 and r.p.section == "GROOVE", "... a DROP with NOW, then the pilot on: GROOVE (%s, %d)" % (r.p.section, r.energy))
    r.play_bars(1); r.stato()
    check(r.p.section == "GROOVE" and r.p.plan[0] == "GROOVE", "... and GROOVE stays (%s)" % r.p.section)
    # ---- the last bar's STATO lost (the FM-1's USB had no room): the player's DROP is the section all the same
    for on in (True, False):
        r = RigDrop(minutes=20)
        if on:
            r.stato(playing=False); r.p.on_key(0, r.t)
            for _ in range(3):
                r.boundary()
        else:
            r.play_bars(1); r.p.on_key(9, r.t); r.boundary()
        r.to_bar(1)
        if not on:
            r.pad(10)                                     # (BREAK's pad, then the DROP)
        r.yours()
        r.play_bars(1)                                    # (its bar 3 heard)
        r.stato()
        r.t += 2 * r.bar_s; r.bar += 2                    # (its bar 4 not)
        n0 = len(r.sent)
        r.stato()
        got = names(r.sent[n0:])
        check(r.p.section == "DROP" and "G-M" not in got, "the last bar's STATO lost, the player's DROP lands: DROP, not BREAK (%s, %s)" % (r.p.section, got))
    # ---- the end: a DROP in OUTRO's phrase, and one asked for once the stop is
    for late in (False, True):
        r = RigDrop(minutes=5)
        r.stato(playing=False); r.p.on_key(0, r.t)
        r.play_bars(1); r.p.on_key(12, r.t)
        r.boundary()
        check(r.p.section == "OUTRO" and r.p.next_section() is None, "OUTRO")
        r.to_bar(3 if late else 1); r.yours()
        if late:
            r.run_to(r.t + r.bar_s + 0.5)                 # (the transport stops at the line: no STATO comes)
            check("STOP" in names(r.sent) and not r.p.on, "a DROP asked for once the stop is: the piece ends (%s)" % names(r.sent)[-6:])
        else:
            got = r.boundary()
            check("STOP" not in got and r.p.on and r.p.section == "DROP" and r.p.plan[r.p.pos + 1:] == ["GROOVE", "OUTRO"],
                  "a DROP in OUTRO's phrase: the piece goes on, then GROOVE and OUTRO (%s, %s)" % (got, r.p.plan[r.p.pos:]))


def t_not_come():
    """0.47.2: a DROP that does not come - taken back out of the queue in the last bar, or refused: the boundary was not
    prepared, and what the phrase needs is said at its first bar"""
    # the player's, in the BREAK, taken back: the plan's BUILD
    r = RigDrop(minutes=20)
    r.stato(playing=False); r.p.on_key(0, r.t)
    for _ in range(4):
        r.boundary()
    plan = list(r.p.plan)
    r.to_bar(1); r.yours(); r.to_bar(3)
    check(r.p.coming == "DROP" and r.p.plan[5] == "DROP", "the player's DROP is the section to come")
    r.waits = False                                       # (MOVES, black 10: the last move cancelled)
    got = r.boundary()
    check(r.p.section == "BUILD" and r.p.plan == plan and got == ["E60", "G-DM", "NOW", "RISER"],
          "taken back in the last bar: the plan is what it was, the BUILD from the next bar (%s, %s)" % (r.p.section, got))
    got = r.boundary()
    check(got == ["DROP"] and r.p.section == "DROP", "... then the plan's DROP (%s)" % got)
    # ... and before the OUTRO: the piece ends where it was to end
    e = RigDrop(minutes=5)
    e.stato(playing=False); e.p.on_key(0, e.t); e.play_bars(1); e.p.on_key(12, e.t)
    e.play_bars(1); e.yours(); e.to_bar(3)
    check(e.p.coming == "DROP" and e.p.plan[1:] == ["DROP", "GROOVE", "OUTRO"], "OUTRO asked for, then the player's DROP (%s)" % e.p.plan)
    e.waits = False
    got = e.boundary()
    check(e.p.section == "OUTRO" and e.p.next_section() is None and e.p.plan[-1] == "OUTRO" and got == ["E0", "G-M", "NOW"],
          "taken back: OUTRO, the last phrase (%s, %s)" % (got, e.p.plan))
    # the pilot's own, refused or taken back: the section comes in without it
    r.p.on_key(10, r.t); r.boundary(); r.p.on_key(9, r.t); r.to_bar(3)
    r.waits = False
    got = r.boundary()
    check(r.p.section == "DROP" and got == ["E85", "G-ALL", "NOW"], "the pilot's DROP did not come: everybody in at the next bar, energy 85 (%s)" % got)
    # the pilot off: the section stays
    r = RigDrop()
    r.play_bars(1); r.p.on_key(10, r.t); r.boundary()
    r.play_bars(1); r.yours(); r.to_bar(3); r.waits = False
    got = r.boundary()
    check(r.p.section == "BREAK" and got == [], "the pilot off, the player's DROP taken back: BREAK stays (%s, %s)" % (r.p.section, got))
    # MOVES AT the beat: a DROP of the pilot's runs before the line, and its bit is gone at it - the energy tells
    r.p.on_key(9, r.t); r.to_bar(3)
    r.waits, r.energy = False, 85
    got = r.boundary()
    check(r.p.section == "DROP" and got == [], "a DROP that ran a beat after it was asked for has come (%s)" % got)
    # an FM-1 before 0.47.1 says nothing of a DROP: nothing is concluded, and the player's own is only the player's
    r = RigDrop(minutes=20)
    r.version = 6
    r.stato(playing=False); r.p.on_key(0, r.t)
    seen = [r.boundary() for _ in range(6)]
    check(seen[1] == ["DROP"] and seen[5] == ["DROP"] and r.p.section == "DROP", "an FM-1 before 0.47.1: as it was (%s)" % seen)
    r.p.on_key(9, r.t)
    got = r.boundary()
    check(got == ["DROP"], "... and the pads are heard there too (%s)" % got)


def t_one_bar():
    """0.47.3: THE LAST WORD WITHIN ONE BAR - the player's DROP and a section's pad right after it, before any bar line has
    said that a DROP waits: the pilot asks the FM-1, and the pad's section comes"""
    r = RigDrop()
    r.play_bars(1); r.p.on_key(8, r.t); r.boundary()
    r.to_bar(1); n = r.told
    r.yours(); r.pad(10)
    check(r.told == n + 1 and r.p.last_word and r.leds[-1][10] == 2 and r.leds[-1][9] == 0,
          "a DROP and BREAK's pad in one bar: the FM-1 is asked, BREAK's pad passes, not DROP's (%d, %s)" % (r.told - n, r.leds[-1]))
    got = r.boundary()
    check(r.ran and r.p.section == "BREAK" and got == ["G-M", "E40", "E40", "G-M", "NOW"], "... BREAK comes, said once more after the DROP under it (%s, %s)" % (r.p.section, got))
    # the other way round
    r.to_bar(1); r.pad(8); r.yours()
    check(not r.p.last_word, "a pad: no DROP waits")
    got = r.boundary()
    check(r.p.section == "DROP" and got == [], "a pad, then the DROP in the same bar: the DROP (%s, %s)" % (r.p.section, got))
    # the phrase's last bar but one, the line coming before the answer
    r.to_bar(2); r.yours(); r.p.on_key(10, r.t)
    got = r.boundary()
    check(r.p.section == "BREAK", "... in the bar before the last, the line's STATO first: BREAK (%s, %s)" % (r.p.section, got))
    # in the last bar the boundary is prepared: the pad is for the phrase after, and nothing is asked
    r.to_bar(3); n = r.told
    r.yours(); r.pad(8)
    got = r.boundary()
    check(r.told == n and r.p.section == "DROP", "in the last bar: the DROP now (%s, %d)" % (r.p.section, r.told - n))
    r.boundary()
    check(r.p.section == "GROOVE", "... the pad's section at the phrase after (%s)" % r.p.section)
    # a DROP the bar line has said, no transport, an older FM-1: nothing to ask
    r.to_bar(1); r.yours(); r.play_bars(1); r.stato(); n = r.told
    r.pad(10)
    check(r.told == n and r.p.last_word, "a DROP known already: the FM-1 is not asked")
    r = RigDrop(); r.version = 6
    r.play_bars(1); r.pad(10)
    r2 = RigDrop(); r2.stato(playing=False); r2.pad(10)
    check(r.told == 0 and r2.told == 0, "an FM-1 before 0.47.1, a transport that is stopped: not asked (%d, %d)" % (r.told, r2.told))
    # the pilot on: the plan
    r = RigDrop(minutes=20)
    r.stato(playing=False); r.pad(0)
    r.boundary(); r.boundary()
    check(r.p.section == "DROP", "the pilot on: DROP")
    r.to_bar(1); r.yours(); r.pad(11)
    r.boundary()
    check(r.p.section == "BUILD" and r.p.next_section() == "DROP", "a DROP and BUILD's pad in one bar: BUILD, then DROP (%s, %s)" % (r.p.section, r.p.next_section()))
    # the light of a DROP that waits, with the pilot off and no section on
    r = RigDrop()
    r.play_bars(1); r.yours(); r.play_bars(1); r.stato()
    check(r.leds[-1][9] == 2, "the pilot off, no section on, a DROP of the player's waits: DROP's pad passes (%s)" % r.leds[-1])
    got = r.boundary()
    check(got == [] and r.leds[-1][8:13] == [0] * 5, "... and is dark once it plays: no section (%s, %s)" % (got, r.leds[-1]))


def t_taken_back():
    """0.47.3: a DROP of the player's taken back out of the queue in the phrase's last bar, where the energy does not tell
    (the section is DROP), and where the piece was to end; and a piece always has its OUTRO"""
    # DROP's last phrase, the plan's BREAK
    r = RigDrop(minutes=20)
    r.stato(playing=False); r.pad(0)
    for _ in range(3):
        r.boundary()
    plan = list(r.p.plan)
    check(r.p.section == "DROP" and r.p.next_section() == "BREAK", "DROP, then the plan's BREAK")
    r.to_bar(1); r.yours(); r.to_bar(3); r.waits = False
    got = r.boundary()
    check(r.p.section == "BREAK" and r.p.plan == plan and got == ["E40", "G-M", "NOW"],
          "in DROP's last phrase, taken back in the last bar: the plan's BREAK, from the next bar (%s, %s)" % (r.p.section, got))
    # the same with the pilot off: a pad's section
    r = RigDrop()
    r.play_bars(1); r.pad(9); r.boundary()
    r.to_bar(1); r.pad(10); r.play_bars(1); r.yours(); r.to_bar(3); r.waits = False
    got = r.boundary()
    check(r.p.section == "BREAK" and got == ["E40", "G-M", "NOW"], "the pilot off, DROP on, BREAK's pad, a DROP taken back: BREAK (%s, %s)" % (r.p.section, got))
    # DROP's own pad while DROP is on, MOVES AT the beat: it ran in the last bar, nothing more is sent
    r.pad(9); r.boundary(); r.to_bar(1); r.pad(9); r.to_bar(3); r.waits = False
    got = r.boundary()
    check(r.p.section == "DROP" and got == [], "DROP's pad while DROP is on, run at the beat: DROP goes on (%s, %s)" % (r.p.section, got))
    # a DROP, then BUILD's pad, and the DROP taken back in the last bar: the queue is taken back from its end, what BUILD had put
    # after the DROP with it - BUILD is said again
    r = RigDrop()
    r.play_bars(1); r.pad(8); r.boundary()
    r.to_bar(1); r.yours(); r.play_bars(1); r.stato(); r.pad(11); r.to_bar(3)
    check(r.p.coming == "BUILD", "a DROP, then BUILD's pad: BUILD is prepared (%s)" % r.p.coming)
    r.waits = False
    got = r.boundary()
    check(r.p.section == "BUILD" and got == ["RISER", "E60", "G-DM", "NOW"], "... the DROP taken back in the last bar: BUILD, said again (%s, %s)" % (r.p.section, got))
    # OUTRO: the end
    for on in (True, False):
        what = "the pilot %s: " % ("on" if on else "off")
        for pad in (None, 8):
            r = RigDrop(minutes=5)
            if on:
                r.stato(playing=False); r.pad(0); r.play_bars(1)
            else:
                r.play_bars(1)
            r.pad(12); r.boundary()
            check(r.p.section == "OUTRO", what + "OUTRO")
            r.to_bar(1); r.yours(); r.to_bar(3); r.waits = False
            if pad is not None:
                r.pad(pad)
            got = r.boundary()
            if pad is None:
                check(got == ["STOP"] and r.p.section == "OUTRO" and r.p.stop_sent and r.p.next_section() is None and r.p.on == on,
                      what + "a DROP in OUTRO, taken back in the last bar: the stop, at the end of the bar that plays (%s, %s)" % (got, r.p.section))
                r.run_to(r.t + r.bar_s); r.stato(playing=False)
                check(not r.p.on and r.p.section is None and not r.p.stop_sent, what + "... and the piece is over")
                r.run_to(r.t + 5 * r.bar_s)
                check(names(r.sent)[-1] == "E-BACK", what + "... the energy given back (%s)" % names(r.sent)[-3:])
            else:
                check(got == ["E35", "G-DB", "NOW"] and r.p.section == "GROOVE" and not r.p.stop_sent and r.p.on == on,
                      what + "... and GROOVE's pad in that bar: GROOVE, no stop (%s, %s)" % (got, r.p.section))
                check(r.p.plan[r.p.pos:] == (["GROOVE", "OUTRO"] if on else []) and r.p.asked == 0, what + "... then the end (%s)" % r.p.plan)
    # BUILD's pad, and the end near: BUILD, DROP - and then the piece still ends
    for back in range(1, 7):
        r = RigDrop(minutes=20)
        r.stato(playing=False); r.pad(0)
        for _ in range(4):
            r.boundary()
        r.p.replan = False
        r.p.plan = r.p.plan[:r.p.pos + 1] + (["BUILD", "DROP", "DROP", "DROP", "GROOVE", "OUTRO"])[6 - back:]
        r.to_bar(1); r.pad(11)
        check(r.p.plan[r.p.pos + 1:r.p.pos + 3] == ["BUILD", "DROP"] and r.p.plan[-1] == "OUTRO",
              "BUILD's pad with %d phrases to go: BUILD, DROP, and OUTRO at the end (%s)" % (back, r.p.plan[r.p.pos:]))
        sent = []
        for _ in range(12):
            if r.p.section == "OUTRO":
                break
            sent += r.boundary()
        r.to_bar(3)
        check(r.p.section == "OUTRO" and names(r.sent)[-1] == "STOP", "... it is reached, and it stops (%s)" % names(r.sent)[-3:])


def t_last_word(seeds=60, phrases=60):
    """0.47.3: WHATEVER THE HANDS DO, THE LAST THING ASKED FOR IS WHAT COMES. Random gestures - sections' pads, the player's DROP,
    the DROP taken back - at any moment of the phrase, the pilot on and off, against the rule written here on its own. Not asked
    of it: what no FM-1 of today tells the Pi - a DROP made again while one waits already, or taken back and made again within a bar"""
    wrong, n, kinds = [], 0, {}
    for seed in range(seeds):
        R = random.Random(seed)
        on = seed % 2 == 0
        r = RigDrop(minutes=20 if seed % 4 else 5, bars=8)

        def begin():
            if on:
                r.stato(playing=False); r.pad(0)
            r.play_bars(1)
            if not on:
                r.pad(8 + R.randrange(4))
            r.boundary()
        begin()
        for k in range(phrases):
            sec, base = r.p.section, r.p.next_section()  # (what the plan, or a BUILD, brings by itself)
            ev, last, under, word = [], None, False, None  # word: the last pad's section; under: the DROP waits, and that pad came after it
            taken = stop = False                          # taken: the DROP taken back in the last bar; stop: OUTRO's stop is asked for
            for bar in range(1, 8):
                r.to_bar(bar)
                stop = stop or (bar == 7 and sec == "OUTRO" and (word or base) is None and not r.waits)
                for g in R.sample(("pad", "drop"), R.choice((0, 0, 0, 1, 1, 2))):
                    if g == "drop" and r.waits:
                        g = "take" if R.random() < 0.6 else "again"
                    if g == "pad":
                        s = R.randrange(5) if R.random() < 0.9 else 4
                        r.pad(8 + s)
                        if bar < 7:
                            word, under = P.SECTIONS[s], r.waits and s != 1     # (DROP's own pad: the DROP that waits is its)
                        else:
                            last = P.SECTIONS[s]
                    elif g == "drop":
                        r.yours(); under = False
                    elif g == "take":
                        r.waits = False; taken = bar == 7 and not under; under = False   # (under a pad's section: that one is prepared)
                    ev.append("%s@%d" % (g if g != "pad" else P.SECTIONS[s], bar))
                    if g != "pad":
                        break                             # (one gesture on the DROP a bar)
            want = word or base
            if r.waits and not under:
                want = "DROP"
            elif taken and last is not None and (want is None or not on):
                want, last = last, None                   # (nothing else was to come, or the pilot is off - one section asked for: that one)
            if want is None and sec == "OUTRO":
                stop = True
            r.boundary() if not (stop and r.p.stop_sent) else (r.run_to(r.t + r.bar_s), r.stato(playing=False))
            n += 1
            got = r.p.section
            if stop:
                good = r.p.stop_sent or got is None
            else:
                good = got == (want or sec) and (last is None or r.p.next_section() == last)     # (a pad of the last bar: at the phrase after)
            if r.p.on and r.p.plan[-1] != "OUTRO":
                good = False
            if not good:
                key = "%s %s" % ("on" if on else "off", "stop" if stop else want)
                kinds[key] = kinds.get(key, 0) + 1
                wrong.append((seed, k, sec, base, ev, "wanted", "stop" if stop else want or sec, "got", got, "then", last, r.p.next_section()))
            if stop or not (r.p.on or not on) or r.p.section is None:
                r.stato(playing=False)
                r = RigDrop(minutes=20 if seed % 4 else 5, bars=8)
                begin()
    check(not wrong, "the last thing asked for comes: %d phrases of %d are wrong - %s - %s" % (len(wrong), n, kinds, wrong[:4]))
    return len(wrong), n


def t_simulator():
    """the real firmware: STATO from the FM-1 in the simulator, the pilot's commands back to it at their milliseconds"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    BAR = S.BAR_MS
    try:
        def setup():
            s = S.Script()
            t = S.vg_on(s, 100)                           # the MOVES, the remote on 13 + 14
            for i in range(7):                            # T1 KICK, T2 HAT, T3 BASS, T4 PERC, T5 SNARE, T6 CHORD, T7 ARP
                t = S.vg_track_in_now(s, t, i)
            t = S.vg_bars4(s, t)                          # a phrase of 4 bars
            s.at(t, "sx", "7D 53 47 54 " + " ".join(["00"] * 16))     # the regista speaks (the pilot's LEDs)
            return s, t + 100
        # pass 1: the FM-1's STATO with no pilot
        s, t0 = setup()
        s.tap_btn(t0, S.PLAY)
        end = t0 + 7 * 4 * BAR + 2 * BAR + 300                # (0.46.1: two bars more - the energy comes back four bars after the end)
        log = S.run(s, end)
        stato = [(tm, m) for tm, m in log.sysex if m[4] == 0x50]
        check(len(stato) >= 20, "the FM-1 sends STATO at every bar (%d)" % len(stato))
        # the pilot on that stream (a plan of six: GROOVE, DROP, BREAK, BUILD, DROP, OUTRO), its sends at their ms
        def parse(m):
            b = m[5:-1]
            return dict(bar=b[0] | b[1] << 7, scene=b[2], snap=b[3], root=b[4], scale=b[5], deg=b[6] - 64, col=b[7], harm=b[8],
                        phrase_bar=b[9], phrase_bars=b[10], energy=b[11], set_genre=b[12], queue=b[13], playing=b[14],
                        version=b[15] if len(b) > 15 else 1, drop=b[24] if len(b) > 24 else 0)

        def lead(stream):
            """the pilot in front of these STATO [(ms, the STATO's values)], started 50 ms before PLAY -> [(seconds, [KIND, A, B])]"""
            sent, clock = [], [0.0]
            pil = P.Pilota(lambda kind, a=0, b=0: sent.append((clock[0], [kind, a, b])), lambda v: None, log=lambda x: None, minutes=5,
                           clock=lambda: clock[0])
            events = [(tm / 1000.0, "stato", st) for tm, st in stream]
            events.append((t0 / 1000.0 - 0.05, "key0", None))
            events.sort(key=lambda e: e[0])
            for tsec, kind, st in events:
                # the bridge's loop: ticks until this moment
                while True:
                    w = pil.wait(clock[0])
                    if w is None or clock[0] + w > tsec:
                        break
                    clock[0] += w
                    pil.tick(clock[0])
                clock[0] = tsec
                if kind == "key0":
                    pil.start(clock[0])
                    pil.plan = ["GROOVE", "DROP", "BREAK", "BUILD", "DROP", "OUTRO"]
                else:
                    pil.on_stato(st, clock[0])
                pil.tick(clock[0])
            while pil.wait(clock[0]) is not None:
                clock[0] += pil.wait(clock[0])
                pil.tick(clock[0])
            return sent
        # (0.47.2: this FM-1 hears no pilot - the STATO of a run without one - and one of 0.47.1 would say, rightly, that the
        # pilot's DROP did not come: it is taken as an FM-1 of before; what the real one says of it is asked below)
        sent = lead([(tm, dict(parse(m), version=6)) for tm, m in stato])
        check(len(sent) >= 15, "the pilot sent %d commands" % len(sent))
        # pass 2: the same run with the pilot's commands into the FM-1's port 2
        s, t0b = setup()
        s.tap_btn(t0b, S.PLAY)
        for k, (tsec, m) in enumerate(sent):               # (the regista's MOSSA, SysEx 59; two of one moment a ms apart, in order)
            s.at(int(round(tsec * 1000)) + 2 + (k % 4), "sx", "7D 53 47 59 %02X %02X %02X" % (m[0], m[1], m[2]))
        for ph in range(7):
            s.at(t0b + ph * 4 * BAR + 2 * BAR, "dump", 0)
            s.at(t0b + ph * 4 * BAR + 300, "dump", 0)                 # (what the screen says after the boundary)
        s.at(t0b + 3 * 4 * BAR + 2 * BAR + 300, "dump", 0)            # (... and when BUILD's RISER starts)
        s.at(t0b + 6 * 4 * BAR + 3 * BAR, "dump", 0)                  # (0.46.1: three bars after the end, and five bars after it)
        s.at(t0b + 6 * 4 * BAR + 5 * BAR, "dump", 0)
        log2 = S.run(s, end)
        stato2 = [tm for tm, m in log2.sysex if m[4] == 0x50]
        said2 = [(tm, parse(m)) for tm, m in log2.sysex if m[4] == 0x50]
        again = lead(said2)                                # (0.47.2: in front of what this FM-1 said while it did the pilot's moves)
        check([m for _, m in again] == [m for _, m in sent] and all(abs(x[0] - y[0]) < 0.005 for x, y in zip(again, sent)),
              "... and on the STATO of the FM-1 that did them - its DROPs said, the energy moved - the pilot sends the same (%s)"
              % names(again))
        check([st["bar"] for _, st in said2 if st["drop"] & 2 and st["phrase_bar"] == 0] == [4, 16],
              "the FM-1 says the pilot's two DROPs, at their phrases' first bar (%s)" % [st["bar"] for _, st in said2 if st["drop"] & 2])
        drift = [abs(a - b) for a, (b, _) in zip(stato2, stato)]
        check(len(stato2) >= 20 and max(drift) <= 3,       # (the pilot stops the piece at OUTRO's end: fewer bars than without it)
              "the bar lines are the same with the pilot's moves (a STATO comes after the TRACCE of its bar: %d ms at the most)" % max(drift))
        es = [tuple(m[5:8]) for tm, m in log2.sysex if m[4] == 0x5A]
        check(len(es) == len(sent) and all(e[2] == 0 for e in es), "every MOSSA of the pilot's is done (%d of %d; refused: %s)" % (len(es), len(sent), [e for e in es if e[2]]))

        def chans(ph, half=0):
            a = t0b + ph * 4 * BAR + 10 + half * 2 * BAR
            b = a + 2 * BAR - 20
            return sorted(set((st & 15) + 1 for tm, st, d1, d2 in log2.msgs if (st & 0xF0) == 0x90 and d2 and a <= tm < b))
        drums, bass, melo = [1, 2, 4, 5], [3], [6, 7]
        got = [chans(ph) for ph in range(6)]
        check(got[0] == sorted(drums + bass), "phrase 1, GROOVE: the drums and the bass (%s)" % got[0])
        check(got[1] == sorted(drums + bass + melo), "phrase 2, DROP: everything (%s)" % got[1])
        check(got[2] == melo, "phrase 3, BREAK: only the melodic tracks (%s)" % got[2])
        check(got[3] == sorted(drums + melo), "phrase 4, BUILD: the drums and the melodic ones, no bass (%s)" % got[3])
        check(got[4] == sorted(drums + bass + melo), "phrase 5, DROP again: everything (%s)" % got[4])
        check(got[5] and set(got[5]) <= set(melo), "phrase 6, OUTRO: the melodic ones (%s)" % got[5])
        v = [x for x in log2.viaggio if abs((x["t"] - t0b) % (4 * BAR) - 2 * BAR) < 50]   # (the dumps in the middle of each phrase)
        en = [x["target"] for x in v]
        check(en[:6] == [35, 85, 40, 60, 85, 0], "the energy each phrase aims at: 35, 85 (DROP), 40, 60, 85, 0 (%s)" % en)
        after = [tm for tm, st, d1, d2 in log2.msgs if (st & 0xF0) == 0x90 and d2 and tm > t0b + 6 * 4 * BAR + 50]
        check(not after, "the transport stopped at the end of OUTRO: no note after it (%s)" % after[:3])
        # 0.46.1: THE ENERGY IS GIVEN BACK - three bars after the end it is still OUTRO's 0 (what rings is left alone), four
        # bars after the end the FM-1 has given back the one the player had before the pilot
        mine = parse(stato[0][1])["energy"]
        e1 = [x["target"] for x in log2.viaggio if abs(x["t"] - (t0b + 6 * 4 * BAR + 3 * BAR)) < 20]
        e3 = [x for x in log2.viaggio if abs(x["t"] - (t0b + 6 * 4 * BAR + 5 * BAR)) < 20]
        check(mine not in (0, 85) and e1 == [0] and e3 and e3[0]["target"] == mine and e3[0]["energy"] == mine,
              "the piece over: three bars later the energy is still OUTRO's 0, five bars later it is the player's own again (%s, %s; it was %d)"
              % (e1, [(x["energy"], x["target"]) for x in e3], mine))
        snare = sorted(tm for tm, st, d1, d2 in log2.msgs if st == 0x94 and d2 and t0b + 3 * 4 * BAR + 2 * BAR - 5 <= tm < t0b + 4 * 4 * BAR - 5)
        check(len(snare) >= 20, "BUILD's last two bars: the RISER's roll on the snare (%d hits)" % len(snare))
        said = [x["rawmsg"] for x in log2.states]
        check(any(m.startswith("DROP:") for m in said) and any(m.startswith("RISER:") for m in said),
              "the FM-1's screen said the DROP and the RISER (%s)" % sorted(set(said)))
        # 0.44: the trail keeps the piloted piece - the tracks each phrase had out (until 0.43 a solo was not in the trail)
        v2 = [x for x in log2.viaggio if abs((x["t"] - t0b) % (4 * BAR) - 2 * BAR) < 50]
        outs = ["".join(c for c in x["states"][:7]) for x in v2[:6]]
        check(outs[0] == "IIIIIOO" and outs[1] == "IIIIIII" and outs[2] == "OOOOOII" and outs[3] == "IIOIIII",
              "the journey's own states say each section - what is out is OUT, in the queue's way, for the trail (%s)" % outs)
        check(v2[5]["trail"] >= 5, "the trail has the phrases of the piece (%d)" % v2[5]["trail"])
    finally:
        os.remove(S.BIN)


def main():
    t_plan()
    t_run()
    t_start_playing()
    t_pads()
    t_pads_off()
    t_stop_and_restart()
    t_energy_back()
    t_mid_bar()
    t_drop_in()
    t_asked()
    t_not_come()
    t_one_bar()
    t_taken_back()
    t_last_word()
    if os.environ.get("SIM", "1") != "0":
        t_simulator()
    print("pilota: %d checks, %s" % (N[0], "all pass" if not FAILS else "%d FAIL" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
