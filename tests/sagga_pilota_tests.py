#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.42, THE PILOT (tools/sagga_pilota.py): the arc's plan, what it sends at which moment against a stream of
STATO frames as the FM-1 sends them (a bar at a time), its pads, a stop, a restart of the bridge - and then the real
firmware in the simulator (tests/sagga_sim_tests.py): the FM-1's STATO fed to the pilot, the pilot's commands fed
back to the FM-1 at their milliseconds, and what the FM-1 plays phrase after phrase.

    python3 tests/sagga_pilota_tests.py            (SIM=0: without the simulator)
"""
import json
import os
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
        self.p = P.Pilota(self.send, self.leds.append, log=self.logs.append, minutes=minutes, state_path=state,
                          clock=lambda: self.t, wall=lambda: 1000.0 + self.t)

    def send(self, m):
        self.sent.append((round(self.t, 4), m))

    def stato(self, playing=True, bar=None, pbar=None):
        b = self.bar if bar is None else bar
        st = dict(bar=b, scene=0, snap=None, root=0, scale=0, deg=0, col=0, harm=0,
                  phrase_bar=(b % self.bars) if pbar is None else pbar, phrase_bars=self.bars, energy=50, set_genre=0, queue=0,
                  playing=1 if playing else 0)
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
    out = []
    for _, m in msgs:
        st, cc, v = m[0], m[1], m[2]
        if st == P.CH12:
            out.append("NOSOLO" if cc == P.NO_SOLO_CC else "SOLO-" + {76: "D", 77: "B", 78: "M"}[cc])
        elif st == P.CH13:
            out.append({17: "FILL", 19: "RISER", 20: "DROP"}.get(cc, "ch13-%d" % cc))
        elif st == P.CH14 and cc == P.ENERGY_CC:
            out.append("E%d" % ((v * 100 + 63) // 127))
        elif st == P.CH14 and cc == P.STOP_CC:
            out.append("STOP")
        else:
            out.append(str(m))
    return out


def t_plan():
    check(P.plan(6) == ["ESSENZIALE", "ESSENZIALE", "PIENO", "PIENO", "ESSENZIALE", "FINE"], "six phrases: the intro and the end (%s)" % P.plan(6))
    check(P.plan(1) == P.plan(6), "less than six: six")
    check(all(len(P.plan(n)) == max(6, n) for n in range(1, 300)), "every arc is as long as asked for")
    p = P.plan(20)
    check(P.summary(p) == "ESSENZIALE 2, PIENO 2, RESPIRO 1, TENSIONE 1, PIENO 3, RESPIRO 1, TENSIONE 1, PIENO 3, RESPIRO 1, "
          "TENSIONE 1, PIENO 2, ESSENZIALE 1, FINE 1", "twenty: two rounds of the body and what is left as a third, shorter (%s)" % P.summary(p))
    check(all(p2 == "PIENO" for n in range(1, 120) for p1, p2 in zip(P.plan(n), P.plan(n)[1:]) if p1 == "TENSIONE"),
          "a TENSIONE is always followed by PIENO")
    check(P.phrases_for(20, 1.875, 16) == 40 and P.phrases_for(5, 60.0 * 4 / 174, 16) == 14 and P.phrases_for(4, 1.875, 4) == 32,
          "minutes into phrases (20 at 128 BPM, 16 bars: 40; 5 at 174: 14; 4 in phrases of 4: 32)")
    check(all((P.energy_value(e) * 100 + 63) // 127 == e for e in range(101)), "the energy's value is read back by the FM-1 as it was meant")
    t = P.tail(7, after="TENSIONE")
    check(t[0] == "PIENO" and len(t) == 7 and t[-2:] == ["ESSENZIALE", "FINE"], "a tail after a build: PIENO first, the end last (%s)" % t)
    check(P.tail(1) == ["FINE"] and P.tail(2) == ["ESSENZIALE", "FINE"], "one phrase left: FINE; two: ESSENZIALE, FINE")


def t_run():
    """started while stopped, five minutes at 128 BPM with phrases of 16: ten phrases"""
    r = Rig(minutes=5)
    r.stato(playing=False)
    r.p.on_key(0, r.t)
    first = names(r.sent)
    check(r.p.on and r.p.section == "ESSENZIALE" and first == ["E35", "NOSOLO", "SOLO-D", "SOLO-B"],
          "on while stopped: ESSENZIALE at once - energy 35, the drums and the bass (%s)" % first)
    check(P.summary(r.p.plan) == "ESSENZIALE 2, PIENO 2, RESPIRO 1, TENSIONE 1, PIENO 2, ESSENZIALE 1, FINE 1", "the plan (%s)" % P.summary(r.p.plan))
    check(r.leds[-1][0] == 2 and r.leds[-1][1] == 1 and r.leds[-1][8] == 1 and r.leds[-1][13] == 1,
          "LEDs: pad 1 passing (waiting for PLAY), 5 minutes, ESSENZIALE, the intro (%s)" % r.leds[-1])
    t_play = r.t
    del r.sent[:]
    got, last = r.cross()                                 # phrase 1 (ESSENZIALE) into phrase 2 (ESSENZIALE)
    check(names(got) == [] and r.p.pos == 1, "ESSENZIALE into ESSENZIALE: nothing sent (%s)" % names(got))
    check(r.leds[-1][0] == 1, "playing: pad 1 lit (%s)" % r.leds[-1])
    got, last = r.cross()
    check(names(got) == ["DROP", "NOSOLO"], "into PIENO: a DROP at the last bar's start, no solo just before the boundary (%s)" % names(got))
    t_b = last + r.bar_s
    check(got[0][0] == last and abs(got[1][0] - (t_b - P.LEAD_S)) < 0.003,
          "... the DROP at once, the solos %.0f ms before the boundary" % ((t_b - got[1][0]) * 1000))
    check(r.p.section == "PIENO" and r.p.pos == 2, "phrase 3: PIENO (%s %d)" % (r.p.section, r.p.pos))
    got, _ = r.cross()
    check(names(got) == ["FILL"], "PIENO into PIENO: a FILL (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["FILL", "E40", "NOSOLO", "SOLO-M"], "PIENO into RESPIRO: a FILL, energy 40, only the melodic ones (%s)" % names(got))
    check(r.leds[-1][10] == 1 and r.leds[-1][11] == 2 and r.leds[-1][14] == 1, "LEDs: RESPIRO lit, TENSIONE coming, the body (%s)" % r.leds[-1])
    got, _ = r.cross()
    check(names(got) == ["E60", "NOSOLO", "SOLO-D", "SOLO-M", "RISER"],
          "RESPIRO into TENSIONE: energy 60, the drums and the melodic ones, the RISER at its first bar (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["DROP", "NOSOLO"], "TENSIONE into PIENO: the DROP (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["FILL"], "PIENO into PIENO (%s)" % names(got))
    got, _ = r.cross()
    check(names(got) == ["FILL", "E35", "NOSOLO", "SOLO-D", "SOLO-B"], "PIENO into the end's ESSENZIALE (%s)" % names(got))
    check(r.leds[-1][15] == 1, "LEDs: the end (%s)" % r.leds[-1])
    got, _ = r.cross()
    check(names(got) == ["E0", "NOSOLO", "SOLO-M"], "ESSENZIALE into FINE: energy down to 0, the melodic ones (%s)" % names(got))
    while r.bar % 16 != 15:
        r.play_bars(1)
    last = r.t
    r.stato()                                             # FINE's last bar
    check(names(r.since(last)) == ["STOP"], "FINE's last bar: STOP at the end of the bar (%s)" % names(r.since(last)))
    r.run_to(r.t + r.bar_s + 0.5)                         # (the FM-1 stops: no STATO comes)
    check(names(r.since(last)) == ["STOP", "NOSOLO"] and not r.p.on and r.p.section is None,
          "... and the piece is over: no solo left, the pilot off (%s)" % names(r.since(last)))
    check(abs((r.t - t_play) - 10 * 16 * r.bar_s - 0.5) < 0.01, "ten phrases of 16 bars: five minutes (%.1f s)" % (r.t - t_play))
    check(r.leds[-1] == [0, 1] + [0] * 14, "the LEDs at the end: only the minutes (%s)" % r.leds[-1])


def t_start_playing():
    r = Rig(minutes=10, bars=8)
    r.play_bars(3)                                        # bars 0-2 of a phrase of 8
    r.p.on_key(0, r.t)
    check(r.p.armed and names(r.sent) == [] and r.leds[-1][0] == 2, "on while it plays: armed, nothing sent yet, pad 1 passing")
    check(r.leds[-1][8] == 2, "... ESSENZIALE passing (coming)")
    r.play_bars(4)                                        # bars 3-6
    last = r.t
    r.play_bars(1)                                        # bar 7: the last
    check(names(r.since(last)) == ["E35", "NOSOLO", "SOLO-D", "SOLO-B"], "the phrase's last bar: what ESSENZIALE needs (%s)" % names(r.since(last)))
    r.stato()
    check(not r.p.armed and r.p.pos == 0 and r.p.section == "ESSENZIALE", "the next phrase: the plan's first")
    # in the last bar already, with time left: that boundary
    r2 = Rig(minutes=10, bars=8)
    r2.play_bars(7)                                       # bars 0-6
    r2.stato()                                            # bar 7 begins
    r2.run_to(r2.t + 0.5)
    r2.p.on_key(0, r2.t)
    r2.run_to(r2.t + r2.bar_s - 0.5)
    check(names(r2.sent) == ["E35", "NOSOLO", "SOLO-D", "SOLO-B"] and r2.sent[1][0] < r2.t, "on in the last bar with time left: at its boundary (%s)" % names(r2.sent))


def t_pads():
    r = Rig(minutes=20)
    r.play_bars(1)
    r.p.on_key(0, r.t)
    r.cross()                                             # the plan's first phrase begins
    r.cross()                                             # ... its second (ESSENZIALE)
    r.play_bars(4)                                        # (in the middle of the phrase)
    check(r.p.pos == 1, "phrase %d of the plan" % (r.p.pos + 1))
    n0 = len(r.p.plan)
    r.p.on_key(1, r.t)                                    # 5 minutes from now
    left = len(r.p.plan) - (r.p.pos + 1)
    check(r.p.minutes == 5 and left == P.phrases_for(5, r.bar_s, 16) and r.p.plan[:2] == ["ESSENZIALE", "ESSENZIALE"],
          "5 minutes from now: %d phrases left (it was %d in all)" % (left, n0))
    check(r.leds[-1][1] == 1 and r.leds[-1][4] == 0, "the LEDs: 5 lit, 20 off")
    r.p.on_key(10, r.t)                                   # RESPIRO at the next phrase
    check(r.p.plan[r.p.pos + 1] == "RESPIRO" and r.leds[-1][10] == 2, "RESPIRO tapped: the next phrase (%s)" % r.p.plan[r.p.pos:r.p.pos + 3])
    r.p.on_key(11, r.t)                                   # TENSIONE instead
    check(r.p.plan[r.p.pos + 1:r.p.pos + 3] == ["TENSIONE", "PIENO"], "TENSIONE tapped: the next, and PIENO after it (%s)" % r.p.plan[r.p.pos:r.p.pos + 4])
    while r.bar % 16 != 15:
        r.play_bars(1)
    r.stato()                                             # the last bar: prepared
    r.p.on_key(12, r.t)                                   # FINE now: the boundary is prepared, so at the phrase after
    check(r.p.plan[r.p.pos + 1:] == ["TENSIONE", "FINE"], "FINE tapped in the last bar: after the TENSIONE (%s)" % r.p.plan[r.p.pos + 1:])
    r.run_to(r.t + r.bar_s)
    r.bar += 1
    r.stato()
    check(r.p.section == "TENSIONE", "TENSIONE (%s)" % r.p.section)
    r.cross()
    check(r.p.section == "FINE", "then FINE (%s)" % r.p.section)
    r.p.on_key(0, r.t)                                    # off
    check(not r.p.on and names(r.sent[-1:]) == ["NOSOLO"] and r.leds[-1][0] == 0, "off: no solo left at once (%s)" % names(r.sent[-2:]))


def t_pads_off():
    """the pilot off: a section stays until another is tapped; TENSIONE goes into PIENO; FINE stops"""
    r = Rig(bars=4)
    r.play_bars(1)
    r.p.on_key(10, r.t)                                   # RESPIRO
    check(not r.p.on and r.p.request == "RESPIRO" and r.leds[-1][10] == 2, "off: RESPIRO for the next phrase")
    r.play_bars(3)
    r.stato()
    check(r.p.section == "RESPIRO" and r.p.request is None and names(r.sent) == ["E40", "NOSOLO", "SOLO-M"], "RESPIRO (%s)" % names(r.sent))
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(8)
    check(r.p.section == "RESPIRO" and len(r.sent) == 3, "... and it stays (%s)" % names(r.sent))
    r.p.on_key(11, r.t)
    while r.bar % 4 != 0:
        r.play_bars(1)
    r.stato()
    check(r.p.section == "TENSIONE" and names(r.sent)[-2:] == ["SOLO-M", "RISER"], "TENSIONE (%s)" % names(r.sent))
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(3)
    r.stato()
    check(r.p.section == "PIENO" and names(r.sent)[-2:] == ["DROP", "NOSOLO"], "... then PIENO by itself (%s)" % names(r.sent)[-3:])
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.p.on_key(12, r.t)                                   # FINE
    r.play_bars(3)
    r.stato()
    check(r.p.section == "FINE", "FINE (%s)" % r.p.section)
    r.run_to(r.t + r.bar_s); r.bar += 1
    r.play_bars(2)
    last = r.t
    r.stato()                                             # FINE's last bar
    r.run_to(r.t + r.bar_s + 0.5)
    check(names(r.since(last)) == ["STOP", "NOSOLO"] and r.p.section is None, "FINE's end: STOP, then no solo (%s)" % names(r.since(last)))
    # stopped: a section at once
    r2 = Rig()
    r2.stato(playing=False)
    r2.p.on_key(9, r2.t)
    check(r2.p.section == "PIENO" and names(r2.sent) == ["NOSOLO"], "stopped, PIENO: at once (%s)" % names(r2.sent))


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
    want = ["NOSOLO"] + ["SOLO-" + g[0] for g in P.SOLOS[sec]]
    check(names(r2.sent)[-len(want):] == want, "... and the solos of %s said again, whatever the last bridge had sent (%s)" % (sec, names(r2.sent)))
    # the bridge starts again while the FM-1 is stopped in the middle of a piece: at PLAY the solos are said again
    r4 = Rig(minutes=10, state=path, bars=8)
    r4.t = r2.t + 5.0
    r4.p = P.Pilota(r4.send, r4.leds.append, log=r4.logs.append, state_path=path, clock=lambda: r4.t, wall=lambda: 1000.0 + r4.t)
    r4.stato(playing=False)
    check(r4.p.on and names(r4.sent) == [], "a new bridge, the FM-1 stopped: nothing sent yet (%s)" % names(r4.sent))
    r4.bar = 0
    r4.play_bars(1)
    sec = r4.p.section
    want = ["NOSOLO"] + ["SOLO-" + g[0] for g in P.SOLOS[sec]]
    check(names(r4.sent) == want, "PLAY: the solos of %s, the phrase again (%s)" % (sec, names(r4.sent)))
    # the bridge starts again once FINE's stop was asked: the piece ends all the same
    with open(path) as f:
        d = json.load(f)
    d.update(section="FINE", solos=["MELODIC"], stop_sent=True, plan=d["plan"][:d["pos"]] + ["FINE"])
    with open(path, "w") as f:
        json.dump(d, f)
    r5 = Rig(minutes=10, state=path, bars=8)
    r5.t = r4.t + 1.0
    r5.p = P.Pilota(r5.send, r5.leds.append, log=r5.logs.append, state_path=path, clock=lambda: r5.t, wall=lambda: 1000.0 + r5.t)
    r5.run_to(r5.t + 2.5 * r5.p.bar_s)
    check(not r5.p.on and names(r5.sent) == ["NOSOLO"], "FINE's stop asked before the restart: the piece over, no solo left (%s)" % names(r5.sent))
    # a lost STATO at the last bar: the section comes late, at the boundary
    r3 = Rig(minutes=10, bars=4)
    r3.stato(playing=False)
    r3.p.on_key(0, r3.t)
    del r3.sent[:]
    r3.play_bars(4 + 3)                                   # phrase 1, then bars 0-2 of phrase 2
    r3.run_to(r3.t + r3.bar_s); r3.bar += 1               # (bar 3's STATO lost)
    r3.stato()                                            # phrase 3 (PIENO) begins
    check(r3.p.section == "PIENO" and names(r3.sent) == ["E85", "NOSOLO"], "a lost last bar: PIENO late - its energy and no solo at the boundary (%s)" % names(r3.sent))


def t_simulator():
    """the real firmware: STATO from the FM-1 in the simulator, the pilot's commands back to it at their milliseconds"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    BAR = S.BAR_MS
    try:
        def setup():
            s = S.Script()
            t = S.vg_on(s, 100)                           # the MOSSE, the remote on 13 + 14
            for i in range(7):                            # T1 KICK, T2 HAT, T3 BASS, T4 PERC, T5 SNARE, T6 CHORD, T7 ARP
                t = S.vg_track_in_now(s, t, i)
            t = S.vg_bars4(s, t)                          # a phrase of 4 bars
            s.at(t, "sx", "7D 53 47 54 " + " ".join(["00"] * 16))     # the regista speaks (the pilot's LEDs)
            return s, t + 100
        # pass 1: the FM-1's STATO with no pilot
        s, t0 = setup()
        s.tap_btn(t0, S.PLAY)
        end = t0 + 7 * 4 * BAR + 300
        log = S.run(s, end)
        stato = [(tm, m) for tm, m in log.sysex if m[4] == 0x50]
        check(len(stato) >= 20, "the FM-1 sends STATO at every bar (%d)" % len(stato))
        # the pilot on that stream (a plan of six: ESS, PIENO, RESPIRO, TENSIONE, PIENO, FINE), its sends at their ms
        sent = []
        clock = [0.0]
        pil = P.Pilota(lambda m: sent.append((clock[0], m)), lambda v: None, log=lambda x: None, minutes=5,
                       clock=lambda: clock[0])

        def parse(m):
            b = m[5:-1]
            return dict(bar=b[0] | b[1] << 7, scene=b[2], snap=b[3], root=b[4], scale=b[5], deg=b[6] - 64, col=b[7], harm=b[8],
                        phrase_bar=b[9], phrase_bars=b[10], energy=b[11], set_genre=b[12], queue=b[13], playing=b[14])
        events = [(tm / 1000.0, "stato", parse(m)) for tm, m in stato]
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
                pil.plan = ["ESSENZIALE", "PIENO", "RESPIRO", "TENSIONE", "PIENO", "FINE"]
            else:
                pil.on_stato(st, clock[0])
            pil.tick(clock[0])
        while pil.wait(clock[0]) is not None:
            clock[0] += pil.wait(clock[0])
            pil.tick(clock[0])
        check(len(sent) >= 15, "the pilot sent %d commands" % len(sent))
        # pass 2: the same run with the pilot's commands into the FM-1's port 2
        s, t0b = setup()
        s.tap_btn(t0b, S.PLAY)
        for tsec, m in sent:
            s.raw(int(round(tsec * 1000)), "midi 0x%02X %d %d 2" % (m[0], m[1], m[2]))
        for ph in range(7):
            s.at(t0b + ph * 4 * BAR + 2 * BAR, "dump", 0)
            s.at(t0b + ph * 4 * BAR + 300, "dump", 0)                 # (what the screen says after the boundary)
        s.at(t0b + 3 * 4 * BAR + 2 * BAR + 300, "dump", 0)            # (... and when TENSIONE's RISER starts)
        log2 = S.run(s, end)
        stato2 = [tm for tm, m in log2.sysex if m[4] == 0x50]
        check(stato2[:len(stato)] == [tm for tm, _ in stato][:len(stato2)], "the bar lines are the same with the pilot's commands")

        def chans(ph, half=0):
            a = t0b + ph * 4 * BAR + 10 + half * 2 * BAR
            b = a + 2 * BAR - 20
            return sorted(set((st & 15) + 1 for tm, st, d1, d2 in log2.msgs if (st & 0xF0) == 0x90 and d2 and a <= tm < b))
        drums, bass, melo = [1, 2, 4, 5], [3], [6, 7]
        got = [chans(ph) for ph in range(6)]
        check(got[0] == sorted(drums + bass), "phrase 1, ESSENZIALE: the drums and the bass (%s)" % got[0])
        check(got[1] == sorted(drums + bass + melo), "phrase 2, PIENO: everything (%s)" % got[1])
        check(got[2] == melo, "phrase 3, RESPIRO: only the melodic tracks (%s)" % got[2])
        check(got[3] == sorted(drums + melo), "phrase 4, TENSIONE: the drums and the melodic ones, no bass (%s)" % got[3])
        check(got[4] == sorted(drums + bass + melo), "phrase 5, PIENO again: everything (%s)" % got[4])
        check(got[5] and set(got[5]) <= set(melo), "phrase 6, FINE: the melodic ones (%s)" % got[5])
        v = [x for x in log2.viaggio if abs((x["t"] - t0b) % (4 * BAR) - 2 * BAR) < 50]   # (the dumps in the middle of each phrase)
        en = [x["target"] for x in v]
        check(en[:6] == [35, 85, 40, 60, 85, 0], "the energy each phrase aims at: 35, 85 (DROP), 40, 60, 85, 0 (%s)" % en)
        after = [tm for tm, st, d1, d2 in log2.msgs if (st & 0xF0) == 0x90 and d2 and tm > t0b + 6 * 4 * BAR + 50]
        check(not after, "the transport stopped at the end of FINE: no note after it (%s)" % after[:3])
        snare = sorted(tm for tm, st, d1, d2 in log2.msgs if st == 0x94 and d2 and t0b + 3 * 4 * BAR + 2 * BAR - 5 <= tm < t0b + 4 * 4 * BAR - 5)
        check(len(snare) >= 20, "TENSIONE's last two bars: the RISER's roll on the snare (%d hits)" % len(snare))
        said = [x["rawmsg"] for x in log2.states]
        check(any(m.startswith("DROP:") for m in said) and any(m.startswith("RISER:") for m in said),
              "the FM-1's screen said the DROP and the RISER (%s)" % sorted(set(said)))
    finally:
        os.remove(S.BIN)


def main():
    t_plan()
    t_run()
    t_start_playing()
    t_pads()
    t_pads_off()
    t_stop_and_restart()
    if os.environ.get("SIM", "1") != "0":
        t_simulator()
    print("pilota: %d checks, %s" % (N[0], "all pass" if not FAILS else "%d FAIL" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
