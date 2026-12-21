#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""0.44 THE GARDEN (tools/sagga_giardino.py, tools/giardino/): the humus of the set.

    python3 tests/sagga_giardino_tests.py          (SIM=0: without the simulator)

The seeds (a pattern as the FM-1 gives it, how one is born from others: nothing empty, nothing of the player's lost,
STEP LOCK kept); the mind against a pretend FM-1 (what ends is a seed, what is born comes in by the journey's queue);
the seat in the bridge with the real worker process and the humus kept on the card; the bridge starting it; and the
real firmware in the simulator, the Pi's side talking to it in its own time until both agree (a co-simulation).
"""
import io
import json
import os
import random
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "giardino"))
import sagga_giardino as G          # noqa: E402
import giardino as M                # noqa: E402
import semi as S                    # noqa: E402
import sagga_grid_bridge as B       # noqa: E402

N_CHECKS = [0]
FAILS = []


def check(ok, what):
    N_CHECKS[0] += 1
    if not ok:
        FAILS.append(what)
        print("  FAIL: " + what)


def stato(bar, playing=1, P=4, version=3):
    return dict(bar=bar, scene=0, snap=None, root=9, scale=2, deg=0, col=0, harm=0, phrase_bar=bar % P,
                phrase_bars=P, energy=50, set_genre=0, queue=0, playing=playing, version=version)


def raw_pattern(on, note=60, vel=100, length=80, lock=(), lanes=None, chords=None, long=None):
    """a pattern as the FM-1 sends it: the steps of `on` play `note` (chords: {step: [notes]}, long: {step: length})"""
    row = []
    for i in range(64):
        st = S.Step()
        if i in on:
            st.notes = list((chords or {}).get(i, [note]))
            st.vel, st.length = vel, (long or {}).get(i, length)
            st.flags = S.ON | S.SET
        if i in lock:
            st.flags |= S.LOCK
        if lanes and i in lanes:
            st.lanes = bytes([lanes[i]] + [255] * 7)
        row.append(st)
    return b"".join(x.raw() for x in row) + bytes(8)


FAM_GROUP = {S.KICK: S.DRUMS, S.SNARE: S.DRUMS, S.HAT: S.DRUMS, S.PERC: S.DRUMS, S.FBASS: S.BASS, S.CHORD: S.MELODIC, S.ARP: S.MELODIC}
STD_FAM = [S.KICK, S.SNARE, S.HAT, S.PERC, S.HAT, S.FBASS, S.FBASS, S.ARP, S.CHORD, S.CHORD, S.ARP, S.ARP]


def t_semi():
    """the seeds: a pattern read and built again is the same; a child is never empty, keeps STEP LOCK and the CC locks
    where they are, a drum's hits play the track's drum, a melodic part only the parents' notes (an octave apart at the
    most); the humus keeps one seed for the same loop, the kept ones first"""
    data = raw_pattern({0, 4, 8, 12, 14}, note=36, chords={8: [36, 43, 48]}, long={12: 104}, lock={0}, lanes={4: 99})
    loop = S.loop_of(data, 0, 16)
    check(S.build(loop, 0) == data, "a pattern read and built again is the same bytes")
    check(S.hits(loop) == [0, 4, 8, 12, 14] and loop[8].notes == [36, 43, 48] and loop[12].spans() == 4 and loop[0].locked,
          "its hits, a chord, a note four steps long, STEP LOCK (%s)" % S.hits(loop))
    check(S.firma(loop) == S.firma(S.loop_of(data, 0, 16)) and S.firma(loop) != S.firma(S.loop_of(raw_pattern({0, 4}), 0, 16)), "two loops that sound the same have one name")
    rng = random.Random(7)
    check(len(S.fit(loop, 32, rng)) == 32 and S.hits(S.fit(loop, 32, rng)) == [0, 4, 8, 12, 14, 16, 20, 24, 28, 30], "a shorter loop goes round again in a longer track")
    check(len(S.fit(S.loop_of(raw_pattern({1, 17, 33}), 0, 48), 16, rng)) == 16, "a longer one gives a window")
    # drums: a thousand children of a hat
    hat = S.loop_of(raw_pattern({0, 2, 4, 6, 8, 10, 12, 14}, note=42, lock={0}, lanes={6: 77}), 0, 16)
    tgt = dict(length=16, div=9, group=S.DRUMS, family=S.HAT)
    empty = moved_lock = wrong_note = lane_lost = same = 0
    counts = []
    for k in range(1000):
        r = random.Random(k)
        ch, how = S.nasci(r, tgt, S.localize([x.copy() for x in hat], S.DRUMS, pen=46), None, vento=0.5)   # (a hat from another track: this track's drum)
        h = S.hits(ch)
        counts.append(len(h))
        empty += not h
        moved_lock += not (ch[0].on and ch[0].locked and ch[0].notes == [42])     # the locked step: exactly as written
        wrong_note += any(ch[i].notes != [46] for i in h if not ch[i].locked)
        lane_lost += ch[6].lanes[0] != 77
        same += S.firma(ch) == S.firma(hat)
    check(not empty and not moved_lock and not wrong_note and not lane_lost,
          "a thousand children of a hat: none empty (%d), the step with STEP LOCK as written (%d), the others the track's own drum (%d), the CC lock where it was (%d)"
          % (empty, moved_lock, wrong_note, lane_lost))
    check(4 <= min(counts) and max(counts) <= 13, "... between half and one and a half the parent's hits (%d..%d)" % (min(counts), max(counts)))
    # a kick keeps its beats
    kick = S.loop_of(raw_pattern({0, 4, 8, 12}, note=36), 0, 16)
    lost = sum(1 for k in range(500) if not all(c.on for c in [S.nasci(random.Random(k), dict(length=16, div=9, group=S.DRUMS, family=S.KICK), kick, None, vento=0.8)[0][i] for i in (0, 4, 8, 12)]))
    check(lost == 0, "a kick's children keep the four beats, whatever the wind (%d lost one)" % lost)
    # melodic: only the parents' notes, an octave apart at the most
    bass = S.loop_of(raw_pattern({0, 3, 6, 10, 12}, chords={0: [33], 3: [33], 6: [36], 10: [40], 12: [45]}), 0, 16)
    lead = S.loop_of(raw_pattern({0, 2, 8, 11}, chords={0: [69], 2: [72], 8: [76], 11: [64]}), 0, 16)
    pcs = {n % 12 for n in S.pitches(bass)} | {n % 12 for n in S.pitches(lead)}
    foreign = far = 0
    for k in range(600):
        ch, how = S.nasci(random.Random(k), dict(length=16, div=9, group=S.BASS, family=S.FBASS), bass, lead if k % 2 else None, vento=0.6)
        notes = [n for st in ch if st.on for n in st.notes]
        foreign += any(n % 12 not in pcs for n in notes)
        far += any(n < 33 - 24 or n > 45 + 24 for n in notes)
    check(not foreign and not far, "six hundred children of a bass (half with a lead as second parent): no note the parents do not play (%d), all in the bass's register (%d)" % (foreign, far))
    back = S.nasci(random.Random(1), dict(length=16, div=9, group=S.BASS, family=S.FBASS), bass, None, vento=0.0)[0]
    check(S.firma(back) == S.firma(bass), "no wind: the parent comes back as it was")
    # the humus
    h = S.Humus(cap=4)
    a = h.add(raw_pattern({0, 4}), 0, 16, 9, 22, 0, S.DRUMS, S.KICK, "finito", 100.0)
    a2 = h.add(raw_pattern({0, 4}), 0, 16, 9, 22, 0, S.DRUMS, S.KICK, "uscito", 200.0)
    check(a == a2 and len(h) == 1 and h.semi[a]["deaths"] == 2 and h.semi[a]["born"] == 200.0, "the same loop ended twice: one seed, fresh again")
    check(h.add(raw_pattern(set()), 0, 16, 9, 22, 0, S.DRUMS, S.KICK, "finito", 1.0) is None, "an empty pattern is no seed")
    h.semi[a]["kept"] = True
    for k in range(6):
        h.add(raw_pattern({k, k + 1}), 0, 16, 9, 22, 2, S.DRUMS, S.HAT, "finito", 300.0 + k)
    check(len(h) == 4 and a in h.semi, "a full humus loses the oldest that is not kept (%d seeds)" % len(h))
    c_kick = h.candidates(dict(group=S.DRUMS, family=S.KICK), 400.0, 0)
    c_hat = h.candidates(dict(group=S.DRUMS, family=S.PERC), 400.0, 3)
    c_bass = h.candidates(dict(group=S.BASS, family=S.FBASS), 400.0, 5)
    check([s["id"] for w, s in c_kick] == [a] and len(c_hat) == 3 and not c_bass,
          "a kick is born only of kicks, a percussion of hats too, a bass of no drum (%d %d %d)" % (len(c_kick), len(c_hat), len(c_bass)))
    back = S.Humus()
    back.load(json.loads(json.dumps(h.to_list())))
    check(sorted(back.semi) == sorted(h.semi) and S.firma(back.loop(a)) == a, "the humus written and read again is the same")
    h.new_set()
    check(list(h.semi) == [a] and h.semi[a]["old"], "another set: only what was kept stays, as of a set before")


class FakeFM1:
    """a pretend FM-1 of 0.44 for the mind: its tracks and patterns, the journey's queue at the phrase's boundary, what
    it answers to LEGGI, to a sowing, to a MOSSA"""

    def __init__(self, core, P=4):
        self.core, self.P, self.bar, self.gen = core, P, -1, 1
        self.pat = [0] * 12                                  # the pattern each track plays
        self.state = [M.TS_EMPTY] * 12
        self.silent = [False] * 12
        self.slots = [dict() for _ in range(12)]             # track -> {pattern: raw}
        self.made = [set() for _ in range(12)]               # the patterns the garden made ...
        self.fresh = [set() for _ in range(12)]              # ... and of those, the ones that never played
        self.queue, self.log, self.moves, self.sown = [], [], [], []
        self.room = True
        self.sent_tracce = None

    def write(self, t, p, data, play=False):
        self.slots[t][p] = data
        self.made[t].discard(p); self.fresh[t].discard(p)     # (a hand's: the player's)
        if play:
            self.pat[t], self.state[t] = p, M.TS_IN

    def tracce(self):
        tr = []
        for t in range(12):
            data = self.slots[t].get(self.pat[t])
            tr.append(dict(pattern=self.pat[t], state=self.state[t], silent=self.silent[t] or self.state[t] == M.TS_OUT, nopat=False,
                           group=FAM_GROUP[STD_FAM[t]], family=STD_FAM[t], notes=bool(data and S.hits(S.loop_of(data, 0, 16))),
                           length=16, start=0, div=9, pen=36 + t))
        return dict(gen=self.gen, tracks=tr)

    def feed(self, kind, x=None):
        for f in self.core.handle(kind, x):
            self.do(f)

    def do(self, f):
        k = f[0]
        if k == "leggi":
            t, p = f[1], f[2]
            data = self.slots[t].get(p)
            if data is None:
                self.feed("pattern", dict(t=t, asked=p, ok=False))
            else:
                self.feed("pattern", dict(t=t, asked=p, ok=True, p=p, data=S.b64(data), start=0, length=16, div=9, sz=22))
        elif k == "semina":                                  # (as rg_slot_for: its own that never played; an empty one; recycle: its oldest)
            t, recycle = f[1], bool(f[6]) if len(f) > 6 else False
            ring = [(self.pat[t] + i) % 8 for i in range(1, 8)]
            free = [q for q in ring if not any(m[1] == t and m[2] == q for m in self.queue)]
            p = next((q for q in free if q in self.made[t] and q in self.fresh[t]), None)
            if p is None:
                p = next((q for q in free if q not in self.slots[t]), None)
            if p is None and recycle:
                p = next((q for q in free if q in self.made[t]), None)
            if not self.room or p is None:
                self.feed("seminato", dict(t=t, code=6, p=None))
                return
            self.slots[t][p] = S.unb64(f[2])
            self.made[t].add(p); self.fresh[t].add(p)
            self.sown.append((t, p, self.bar))
            self.recycled = recycle
            self.feed("seminato", dict(t=t, code=0, p=p))
        elif k == "mossa":
            self.moves.append((self.bar,) + tuple(f[1:]))
            if f[1] in (M.MV_IN, M.MV_SWAP) and f[3] not in self.slots[f[2]]:
                self.feed("esito", dict(kind=f[1], a=f[2], code=2))   # (an empty pattern)
                return
            if f[1] in (M.MV_IN, M.MV_OUT, M.MV_SWAP):
                self.queue.append(f[1:])
            elif f[1] == M.MV_TIENI:
                self.made[f[2]].discard(f[3]); self.fresh[f[2]].discard(f[3])
            self.feed("esito", dict(kind=f[1], a=f[2], code=0))
        elif k == "log":
            self.log.append(f[1])

    def bar_line(self):
        self.bar += 1
        if self.bar % self.P == 0 and self.bar:               # the boundary: the queue
            for kind, t, p in self.queue:
                if kind == M.MV_OUT:
                    self.state[t] = M.TS_OUT
                else:
                    self.pat[t], self.state[t] = p, M.TS_IN
                    self.fresh[t].discard(p)
            self.queue = []
        if self.sent_tracce is None:                          # (the first one: at the hello)
            self.sent_tracce = self.tracce()
            self.feed("tracce", self.sent_tracce)
        self.feed("stato", stato(self.bar, P=self.P))
        tr = self.tracce()
        if tr != self.sent_tracce:                            # (TRACCE when it changed: some ms after the STATO of its bar)
            self.sent_tracce = tr
            self.feed("tracce", tr)

    def run(self, bars):
        for _ in range(bars):
            self.bar_line()

    def launch(self, t, p):
        """a pattern launched by hand: the garden's SWAP that waited for the track gives way (rg_hand_launch)"""
        self.queue = [m for m in self.queue if not (m[0] in (M.MV_IN, M.MV_SWAP) and m[1] == t and m[2] != p)]
        self.pat[t], self.state[t] = p, M.TS_IN
        self.fresh[t].discard(p)


def new_core(seed=11, clock=None, **cfg):
    return M.Giardino(cfg or None, clock=clock or (lambda: 1000.0), seed=seed)


def t_mind():
    """the mind against a pretend FM-1: what ends is a seed; a tap sows - a proposal, a SWAP in the phrase's last bar,
    born at the boundary; a life, then its child; the hands, FINE, GELA, no wind, no room, an FM-1 before 0.44"""
    core = new_core()
    fm = FakeFM1(core)
    core.handle("hello")
    kick, bass, hat = raw_pattern({0, 4, 8, 12}, note=36), raw_pattern({0, 3, 6, 10}, chords={0: [33], 3: [33], 6: [36], 10: [40]}), raw_pattern({2, 6, 10, 14}, note=42)
    fm.write(0, 0, kick, play=True); fm.write(5, 0, bass, play=True); fm.write(2, 0, hat, play=True)
    fm.run(6)
    check(len(core.humus) == 0 and all((core.gen, t, 0) in core.mirror for t in (0, 2, 5)),
          "six bars: nothing ended, no seed; what sounded four bars is known (read once) - %d seeds" % len(core.humus))
    fm.write(2, 1, raw_pattern({1, 5, 9, 13}, note=42), play=True)       # the hat: another pattern by the hands
    fm.run(1)
    hats = [s for s in core.humus.to_list() if s["track"] == 2]
    check(len(hats) == 1 and hats[0]["origin"] == "finito" and S.hits(core.humus.loop(hats[0]["id"])) == [2, 6, 10, 14],
          "the hat's pattern gave way to another: it is a seed, as it was (%s)" % [(s["track"], s["origin"]) for s in core.humus.to_list()])
    fm.run(1)                                                          # (bar 7: the phrase's last - nothing of the garden yet)
    fm.state[5] = M.TS_OUT                                             # the bass taken out at the boundary
    fm.run(5)
    basses = [s for s in core.humus.to_list() if s["track"] == 5]
    check(len(basses) == 1 and basses[0]["origin"] == "uscito", "the bass silent a whole phrase: a seed (%s)" % [(s["track"], s["origin"]) for s in core.humus.to_list()])
    # the garden takes the kick's track
    fm.feed("key", 0)
    check(core.orto.get(0) is not None and fm.sown and fm.sown[-1][:2] == (0, 1) and not fm.moves,
          "a tap on pad 1: a child of the kick's own pattern sown as a proposal in P2, no move yet (%s %s)" % (fm.sown, fm.moves))
    child = S.loop_of(fm.slots[0][1], 0, 16)
    check(all(child[i].on and child[i].notes == [36] for i in (0, 4, 8, 12)) and S.firma(child) != S.firma(S.loop_of(kick, 0, 16)),
          "... the kick with its beats, moved by the wind (%s)" % S.hits(child))
    while fm.bar % 4 != 3:
        fm.run(1)
    check(fm.moves == [(fm.bar, M.MV_SWAP, 0, 1)], "in the phrase's last bar: MOSSA SWAP T1 P2 (%s)" % fm.moves)
    fm.run(1)
    v = core.orto[0]["voice"]
    check(fm.pat[0] == 1 and v is not None and v["slot"] == 1 and v["gen"] == 1 and core.leds()[0] == 1,
          "at the boundary it plays: the garden's voice, generation 1 (%s)" % v)
    kicks = [s for s in core.humus.to_list() if s["track"] == 0]
    check(len(kicks) == 1 and kicks[0]["origin"] == "finito" and S.hits(core.humus.loop(kicks[0]["id"])) == [0, 4, 8, 12] and 0 in fm.slots[0],
          "the pattern it replaced is a seed - and still in its place on the FM-1 (%s)" % [(s["origin"], s["gen"]) for s in kicks])
    life = v["vita"]
    fm.run(4 * life + 1)
    v2 = core.orto[0]["voice"]
    check(v2 is not None and v2["slot"] != 1 and v2["gen"] >= 1 and fm.pat[0] == v2["slot"],
          "after its %d phrases its child took its place (P%d, generation %d, born of %s)" % (life, v2["slot"] + 1, v2["gen"], v2["parents"]))
    check(any(s["origin"] == "giardino" and s["track"] == 0 for s in core.humus.to_list()), "... and the voice that ended is a seed of the garden's")
    # an empty track: born of the humus (the bass's seed), with an IN
    fm.state[5], fm.pat[5] = M.TS_EMPTY, 3
    fm.run(1)
    n_moves = len(fm.moves)
    fm.feed("key", 5)
    while fm.bar % 4 != 3:
        fm.run(1)
    fm.run(1)
    ins = [m for m in fm.moves[n_moves:] if m[2] == 5]
    check(ins and ins[0][1] == M.MV_IN and fm.state[5] == M.TS_IN and core.orto[5]["voice"] is not None,
          "an empty bass track given to the garden: born of the bass that ended, brought in by an IN (%s)" % ins)
    born = S.loop_of(fm.slots[5][fm.pat[5]], 0, 16)
    check({n % 12 for st in born if st.on for n in st.notes} <= {33 % 12, 36 % 12, 40 % 12}, "... with the notes of that bass (%s)" % S.pitches(born))
    # a hand on a track of the garden: it leaves; the pattern written over is a seed
    fm.feed("toccata", 0)
    check(0 not in core.orto and core.leds()[0] == 0, "a hand on T1: the garden leaves it")
    # GELA: nothing is born; FINE: a track a phrase goes out
    fm.feed("key", M.R_GELA)
    sown = len(fm.sown)
    fm.run(4 * 9)
    check(len(fm.sown) == sown and core.leds()[M.R_GELA] == 1, "GELA: nine phrases, nothing sown")
    fm.feed("key", M.R_GELA)
    fm.feed("key", M.R_FINE)
    fm.run(8)
    check(fm.state[5] == M.TS_OUT and core.finita and core.leds()[M.R_FINE] == 1, "FINE: the garden's track goes out, the garden is over (%s)" % fm.state[5])
    fm.feed("key", M.R_FINE)
    check(not core.finita and not core.rules[M.R_FINE], "a tap again: a new garden")
    # no wind: a return of what ended, as it was
    core2 = new_core(seed=3)
    fm2 = FakeFM1(core2)
    core2.handle("hello")
    fm2.write(2, 0, hat, play=True)
    fm2.run(5)
    fm2.write(2, 1, raw_pattern({1, 5, 9, 13}, note=42), play=True)
    fm2.run(5)
    fm2.feed("key", M.R_VENTO)
    fm2.feed("key", 2)
    c2 = core2.orto[2]["child"]
    check(not fm2.sown and c2 is not None and c2.get("ritorno") and c2["slot"] == 0 and c2["fase"] == "pronto",
          "VENTO off: the hat that ended comes back as it was - it is still in P1 of the track: nothing is written (%s %s)" % (fm2.sown, c2))
    while fm2.bar % 4 != 3:
        fm2.run(1)
    check(fm2.moves[-1][1:] == (M.MV_SWAP, 2, 0), "... a SWAP to P1 in the phrase's last bar (%s)" % fm2.moves[-1:])
    fm2.run(1)
    v2b = core2.orto[2]["voice"]
    check(fm2.pat[2] == 0 and v2b is not None and v2b["slot"] == 0 and v2b["how"] == "ritorno" and set(fm2.slots[2]) == {0, 1},
          "... and at the boundary it plays again; the track has its two patterns, no more (%s)" % v2b)
    # ... the same seed on ANOTHER track is not there yet: written once (the hat's steps on the perc's own note)
    fm2.write(3, 0, raw_pattern({0, 8}, note=39), play=True)
    fm2.run(5)
    fm2.feed("key", 3)
    born3 = S.loop_of(fm2.slots[3][fm2.sown[-1][1]], 0, 16) if fm2.sown else []
    check(fm2.sown and fm2.sown[-1][0] == 3 and S.hits(born3) and all(st.notes == [39] for st in born3 if st.on),
          "the same no-wind garden on the perc's track: a seed of another track is written there once, on the track's own note (%s)" % (S.hits(born3),))
    # no room
    core3 = new_core(seed=4)
    fm3 = FakeFM1(core3)
    core3.handle("hello")
    fm3.write(0, 0, kick, play=True)
    fm3.run(5)
    fm3.room = False
    fm3.feed("key", 0)
    check(core3.orto[0]["wait"] == "posto" and core3.orto[0]["child"] is None and not fm3.moves, "no free pattern on the track: the garden waits, and says so (%s)" % core3.orto[0]["wait"])
    fm3.room = True
    fm3.run(4)
    check(core3.orto[0]["child"] is not None or core3.orto[0]["voice"] is not None, "... room again: at the next phrase it sows")
    # THE SONG STAYS WHOLE: a track with no free pattern - what it has comes back, nothing is written over what played
    core7 = new_core(seed=21, acqua=0.0)
    fm7 = FakeFM1(core7)
    core7.handle("hello")
    fm7.write(2, 0, hat, play=True)
    for pp in range(3, 8):                                              # P4-P8: the player's, never played in this set
        fm7.write(2, pp, raw_pattern({pp}, note=42))
    fm7.run(5)
    fm7.feed("key", 2)                                                  # the garden: P2 and P3 are free
    fm7.run(4 * 14)
    used = sorted({p for t, p, _ in fm7.sown if t == 2})
    written = len([1 for t, p, _ in fm7.sown if t == 2])
    backs = [x for x in fm7.log if "comes back" in x or "is back" in x]
    check(used == [1, 2] and written == 2 and not getattr(fm7, "recycled", False),
          "fourteen phrases on a track with two free patterns: two children written, in P2 and P3, and never again (%s, %d written)" % (used, written))
    check(len(backs) >= 4 and all(fm7.slots[2][pp] == raw_pattern({pp}, note=42) for pp in range(3, 8)) and S.firma(S.loop_of(fm7.slots[2][0], 0, 16)) == S.firma(S.loop_of(hat, 0, 16)),
          "... then what the track has comes back (%d times): the player's patterns are as they were" % (len(backs) // 2))
    played = {m[3] for m in fm7.moves if m[1] == M.MV_SWAP and m[2] == 2}
    check(played == {0, 1, 2}, "... the three patterns that sounded take turns - P1, P2, P3 - the ones never played are left alone (%s)" % sorted(played))
    # "ricicla": the garden goes on inventing - it asks the FM-1 for the oldest of its own
    core8 = new_core(seed=22, acqua=0.0, ricicla=1)
    fm8 = FakeFM1(core8)
    core8.handle("hello")
    fm8.write(2, 0, hat, play=True)
    for pp in range(3, 8):
        fm8.write(2, pp, raw_pattern({pp}, note=42))
    fm8.run(5)
    fm8.feed("key", 2)
    fm8.run(4 * 14)
    written8 = [p for t, p, _ in fm8.sown if t == 2]
    check(len(written8) >= 5 and set(written8) == {1, 2} and fm8.recycled and core8.status()["ricicla"],
          "ricicla: fourteen phrases, %d children written - over the garden's own P2 and P3 in turn, never the player's (%s)" % (len(written8), written8))
    check(all(fm8.slots[2][pp] == raw_pattern({pp}, note=42) for pp in range(3, 8)), "... the player's patterns are as they were")
    # the last word is the player's: a pattern launched by hand while the garden's child waits - the child is let go, what
    # the hands brought is the voice for a life
    core9 = new_core(seed=23, acqua=0.0)
    fm9 = FakeFM1(core9)
    core9.handle("hello")
    fm9.write(2, 0, hat, play=True)
    fm9.write(2, 5, raw_pattern({0, 3, 9}, note=42))
    fm9.run(5)
    fm9.feed("key", 2)
    while fm9.bar % 4 != 3:
        fm9.run(1)
    fm9.run(1)                                                          # the first child is born (asked with the tap)
    first9 = core9.orto[2]["voice"]["slot"]
    while not (core9.orto[2]["child"] is not None and core9.orto[2]["child"]["fase"] == "coda"):
        fm9.run(1)                                                      # ... its own child waits in the queue
    fm9.launch(2, 5)                                                    # the player launches P6
    fm9.run(1)                                                          # the boundary
    g9 = core9.orto[2]
    v9 = g9["voice"] or {}
    check(fm9.pat[2] == 5 and g9["child"] is None and v9.get("slot") == 5 and v9.get("how") == "quello che suonava",
          "a pattern launched by hand while the garden's next one waited: P6 plays, it is the garden's voice for a life, the child is let go (%s)"
          % {k: v9.get(k) for k in ("slot", "how", "vita")})
    life9 = v9.get("vita", 2)
    fm9.run(4 * life9 - 1)
    check(fm9.pat[2] == 5, "... for its %d phrases nothing takes its place" % life9)
    fm9.run(1)
    check(fm9.pat[2] != 5 and first9 != 5, "... then the garden's next comes (P%d)" % (fm9.pat[2] + 1))
    # a pattern the player cleared: a SWAP to it is refused (2) - forgotten
    core10 = new_core(seed=24, acqua=0.0)
    fm10 = FakeFM1(core10)
    core10.handle("hello")
    fm10.write(2, 0, hat, play=True)
    fm10.run(5)
    fm10.write(2, 1, raw_pattern({1, 5, 9, 13}, note=42), play=True)
    fm10.run(5)
    fm10.feed("key", M.R_VENTO)                                          # no wind: P1 would come back ...
    del fm10.slots[2][0]                                                 # ... but the player cleared it
    fm10.feed("key", 2)
    while fm10.bar % 4 != 3:
        fm10.run(1)
    check((core10.gen, 2, 0) not in core10.mirror and core10.orto[2]["child"] is None and fm10.pat[2] == 1,
          "a SWAP to a pattern the player cleared: the FM-1 says it is empty, the garden forgets it (%s)" % fm10.moves[-1:])
    # a nothing-to-be-born-from track waits for the humus
    core4 = new_core(seed=5)
    fm4 = FakeFM1(core4)
    core4.handle("hello")
    fm4.run(2)
    fm4.feed("key", 7)
    check(core4.orto[7]["wait"] == "humus" and not fm4.sown and core4.leds()[7] == 2, "an empty track, an empty humus: the garden waits for something to end")
    # another project: what sounded is a seed
    fm.gen = 2
    fm.slots = [dict() for _ in range(12)]
    n = len(core.humus)
    fm.run(1)
    check(len(core.humus) >= n and core.gen == 2 and not core.mirror, "another project: the garden starts again; what it knew of the patterns that sounded is in the humus")
    # an FM-1 before 0.44
    core5 = new_core()
    core5.handle("stato", stato(0, version=2))
    core5.handle("key", 3)
    check(core5.old_fm1 and 3 not in core5.orto, "an FM-1 before 0.44: the garden takes no track")
    # the page: RACCOGLI on a voice of the garden's - a kept seed, and the place is the player's
    core6 = new_core(seed=8)
    fm6 = FakeFM1(core6)
    core6.handle("hello")
    fm6.write(0, 0, kick, play=True)
    fm6.run(5)
    fm6.feed("key", 0)
    fm6.run(8)
    slot = core6.orto[0]["voice"]["slot"]
    fm6.feed("cmd", {"cmd": "raccogli", "traccia": 1})
    kept = [s for s in core6.humus.to_list() if s["kept"]]
    check(len(kept) == 1 and kept[0]["origin"] == "raccolto" and (fm6.bar, M.MV_TIENI, 0, slot) in fm6.moves and slot not in fm6.made[0],
          "RACCOGLI on T1: its voice is a kept seed, its pattern the player's (TIENI) - %s" % [m for m in fm6.moves if m[1] == M.MV_TIENI])
    sid = kept[0]["id"]
    fm6.feed("cmd", {"cmd": "proteggi", "seme": sid, "on": False})
    check(not core6.humus.semi[sid]["kept"], "LASCIA: not kept any more")
    fm6.feed("cmd", {"cmd": "elimina", "seme": sid})
    check(sid not in core6.humus.semi, "TOGLI: gone")
    st = core6.status()
    check(st["tracks"] and st["tracks"][0]["t"] == 0 and "humus" in st and st["humus"]["count"] == len(core6.humus) and not st["old_fm1"],
          "the status for the page: the garden's tracks, the humus (%s)" % {k: st[k] for k in ("rules", "tracks")})


def t_set():
    """the humus is the set's: kept on the card it is taken up again the same evening; a day after, only what the
    player kept is left"""
    now = [10000.0]
    core = new_core(clock=lambda: now[0])
    fm = FakeFM1(core)
    core.handle("hello")
    fm.write(2, 0, raw_pattern({2, 6, 10, 14}, note=42), play=True)
    fm.write(0, 0, raw_pattern({0, 4, 8, 12}, note=36), play=True)
    fm.run(5)
    fm.write(2, 1, raw_pattern({1, 5}, note=42), play=True)
    fm.write(0, 1, raw_pattern({0, 8}, note=36), play=True)
    fm.run(2)
    check(len(core.humus) == 2, "two patterns ended: two seeds")
    kick = [s for s in core.humus.to_list() if s["track"] == 0][0]["id"]
    core.handle("cmd", {"cmd": "proteggi", "seme": kick})
    saved = json.loads(json.dumps(core.dump()))
    now[0] += 1800.0                                            # half an hour later: the bridge started again
    again = new_core(clock=lambda: now[0])
    check(again.load(saved) == 2 and not any(s["old"] for s in again.humus.to_list()), "half an hour later: the same set, its two seeds")
    now[0] += 30 * 3600.0                                       # the day after
    later = new_core(clock=lambda: now[0])
    n = later.load(saved)
    check(n == 1 and list(later.humus.semi) == [kick] and later.humus.semi[kick]["old"], "the day after: another set - only the seed that was kept (%d)" % n)
    check(new_core().load({"versione": 1, "semi": [{"genoma": 1}]}) == 0, "0.43's humus (HUMUS's own seeds) is not this one: left behind")


class FakeRegista:
    """the bridge's Regista as the seat uses it, the FM-1 a pretend one behind it"""

    def __init__(self):
        self.players, self.leds, self.read, self.sown, self.moves = {}, [], [], [], []
        self.patterns = {}                                      # (t, p) -> raw

    def join(self, player, row):
        self.players[row] = player
        return lambda leds: self.leds.append(list(leds))

    def leggi(self, t, p, done):
        self.read.append((t, p))
        data = self.patterns.get((t, p))
        done(None if data is None else dict(t=t, p=p, data=data, start=0, length=16, div=9, sz=22))

    def semina(self, t, data, start, length, sz, done, recycle=False):
        self.sown.append((t, bytes(data), start, length, sz))
        self.recycle = recycle
        done(0, 1)

    def mossa(self, kind, a=0, b=0):
        self.moves.append((kind, a, b))


def t_seat():
    """the seat in the bridge with the real worker process: what the FM-1 says goes in, what the garden asks comes out -
    LEGGI, a sowing, a MOSSA, its LEDs; the hub's command; the humus written on the card when the music stops and taken up
    by the next worker; a worker that dies"""
    d = tempfile.mkdtemp()
    ctl = tempfile.mkdtemp()
    logs = []
    r = FakeRegista()
    kick = raw_pattern({0, 4, 8, 12}, note=36)
    r.patterns[(0, 0)] = kick
    r.patterns[(2, 0)] = raw_pattern({2, 6, 10, 14}, note=42)
    seat = G.GardenSeat(r, d, ctl, log=logs.append)

    def pump(until, s=8.0):
        t0 = time.monotonic()
        while time.monotonic() - t0 < s:
            seat.tick(time.monotonic())
            if until():
                return True
            time.sleep(0.01)
        return False

    def tracce(pats, states=None):
        tr = []
        for t in range(12):
            has = (t, pats.get(t, 0)) in r.patterns
            tr.append(dict(pattern=pats.get(t, 0), state=(states or {}).get(t, M.TS_IN if has else M.TS_EMPTY), silent=False, nopat=False,
                           group=FAM_GROUP[STD_FAM[t]], family=STD_FAM[t], notes=has, length=16, start=0, div=9, pen=36))
        return dict(gen=1, tracks=tr)
    seat.on_stato(stato(0, playing=0, version=2))
    seat.on_stato(stato(0, playing=0, version=2))
    check(seat.status().get("old_fm1") is True and len([x for x in logs if "before 0.44" in x]) == 1,
          "an FM-1 before 0.44: said once in the log, and to the page (%s)" % logs)
    seat.on_stato(stato(0, playing=0))
    check(seat.status().get("old_fm1") is False, "... and no more once it is 0.44")
    seat.hello()
    check(pump(lambda: r.leds), "the worker answers the hello: its LEDs (%s)" % logs[-3:])
    check(r.leds[-1][M.R_AUTOSEMINA] == 1 and r.leds[-1][M.R_VENTO] == 1 and r.leds[-1][:12] == [0] * 12, "AUTOSEMINA and VENTO lit, no track yet (%s)" % r.leds[-1])
    seat.on_tracce(tracce({}))
    for bar in range(6):
        seat.on_stato(stato(bar))
        pump(lambda: False, s=0.03)
    check(pump(lambda: (0, 0) in r.read and (2, 0) in r.read), "what sounds four bars is read: LEGGI T1 and T3 (%s)" % r.read)
    seat.on_key(0)                                              # row 2, pad 1: T1 is the garden's
    check(pump(lambda: r.sown), "a tap: a child of the kick sown on T1 (%s)" % [x[0] for x in r.sown])
    ch = S.loop_of(r.sown[-1][1], 0, 16)
    check(r.sown[-1][0] == 0 and all(ch[i].on for i in (0, 4, 8, 12)) and (r.sown[-1][2], r.sown[-1][3], r.sown[-1][4]) == (0, 16, 22), "... with its four beats, for the track's loop")
    seat.on_stato(stato(6)); seat.on_stato(stato(7))
    check(pump(lambda: r.moves), "the phrase's last bar: a MOSSA (%s)" % r.moves)
    check(r.moves[-1] == (M.MV_SWAP, 0, 1), "... SWAP T1 P2 (%s)" % (r.moves[-1],))
    r.patterns[(0, 1)] = r.sown[-1][1]
    seat.on_tracce(tracce({0: 1}))
    seat.on_stato(stato(8))
    check(pump(lambda: any(x.get("t") == 0 and x.get("slot") == 1 for x in (seat.status().get("tracks") or []))),
          "born: the page sees the garden's voice on T1 (%s)" % seat.status().get("tracks"))
    check(pump(lambda: seat.status()["humus"]["count"] == 1), "the kick it replaced is the humus's first seed (%s)" % seat.status()["humus"]["count"])
    with open(os.path.join(ctl, G.CMD_FILE), "w") as f:
        json.dump({"cmd": "raccogli", "traccia": 3}, f)
    check(pump(lambda: seat.status()["humus"]["kept"] == 1), "the hub's RACCOGLI T3 reaches the garden: a kept seed (%s)" % seat.status()["humus"])
    check(not os.path.exists(os.path.join(ctl, G.CMD_FILE)), "... and its file is taken away")
    seat.on_stato(stato(9, playing=0))                           # the music stops: the humus on the card
    hp = os.path.join(d, G.HUMUS_FILE)
    check(pump(lambda: os.path.exists(hp)), "the music stopped: the humus is written (%s)" % [x for x in logs if "humus" in x][-1:])
    kept = G.read_humus(hp)
    check(kept and kept["versione"] == 2 and len(kept["semi"]) == 2 and sum(1 for s in kept["semi"] if s["kept"]) == 1, "... two seeds, one kept")
    seat.stop(wait_s=3.0)
    r2, logs2 = FakeRegista(), []
    seat2 = G.GardenSeat(r2, d, ctl, log=logs2.append)
    seat2.hello()

    def pump2(until, s=8.0):
        t0 = time.monotonic()
        while time.monotonic() - t0 < s:
            seat2.tick(time.monotonic())
            if until():
                return True
            time.sleep(0.01)
        return False
    check(pump2(lambda: (seat2.status().get("humus") or {}).get("count") == 2), "the bridge started again: the garden has its humus back (%s)" % logs2[:2])
    seat2.proc.kill()
    check(pump2(lambda: seat2.error is not None) and seat2.status()["on"] is False and "ended" in seat2.status()["error"],
          "a worker that dies: the garden off, said (%s)" % seat2.status().get("error"))
    seat2.on_stato(stato(19))                                    # (nothing breaks after it)
    seat2.stop(wait_s=1.0)


class FakeFM1Regista(B.Regista):
    pass


def t_bridge():
    """the bridge starts the garden with giardino.txt acceso (or --giardino), hellos it, ticks it, tells the page, stops
    it at the end; another program's regista in the bridge keeps it off"""
    import contextlib
    import types
    import time as real_time
    lp = ["Launchpad Mini:Launchpad Mini MIDI 1 20:0", "Launchpad Mini:Launchpad Mini MIDI 1 24:0"]
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"
    names = lp + [fm]

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    made = []

    class FakeSeat:
        def __init__(self, regista, folder, control, log=print):
            self.regista, self.calls = regista, []
            self.led = regista.join(self, 1)
            made.append(self)
        def hello(self): self.calls.append("hello"); self.led([1] * 16)
        def tick(self, now): self.calls.append("tick")
        def status(self): return {"on": True, "rules": [6]}
        def stop(self): self.calls.append("stop")
        def on_stato(self, st): self.calls.append("stato")

    def run(dump, args=(), foreign=False):
        log, states = [], []

        class Port:
            def __init__(self, name): self.name = name
            def send(self, m): log.append((self.name, m.bytes()))
            def close(self): pass
        fake = types.SimpleNamespace(get_input_names=lambda: list(names), get_output_names=lambda: list(names),
                                     open_input=lambda name, callback=None, virtual=False: Port(name),
                                     open_output=lambda name, virtual=False: Port(name), Message=Msg)
        clock, gone = [0.0], []

        def monotonic():
            clock[0] += 0.05
            if clock[0] >= 4.0 and not gone:
                gone.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        sys.modules["mido"] = fake
        real, rc_, rs, rg, rr = real_time.monotonic, B.alsa_clients, B.write_state, B._giardino_module, B.Regista
        real_time.monotonic = monotonic
        B.alsa_clients = lambda *a, **k: None
        B.write_state = lambda st, path=None: states.append(json.loads(json.dumps(st)))
        B._giardino_module = lambda: types.SimpleNamespace(GardenSeat=FakeSeat)
        if foreign:
            B.Regista = FakeFM1Regista
        os.environ["SAGGA_PILOTA_STATE"] = os.path.join(dump, "p.json")
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--model", "mini", "--dump-dir", dump] + list(args))
        finally:
            real_time.monotonic, B.alsa_clients, B.write_state, B._giardino_module, B.Regista = real, rc_, rs, rg, rr
            del sys.modules["mido"]
            del os.environ["SAGGA_PILOTA_STATE"]
        return rc, [m for p, m in log if p == fm], states, out.getvalue(), err.getvalue()

    d = tempfile.mkdtemp()
    rc, fm1, states, out, err = run(d)
    check(rc == 0 and not made and "giardino" not in states[-1], "no giardino.txt: no garden")
    with open(os.path.join(d, B.GARDEN_FILE), "w") as f:
        f.write("acceso\n")
    check(B.garden_wanted(d), "giardino.txt acceso: wanted")
    rc, fm1, states, out, err = run(d)
    seat = made[-1] if made else None
    check(rc == 0 and seat is not None and seat.calls[:1] == ["hello"] and "tick" in seat.calls and seat.calls[-1] == "stop",
          "the garden made, hellod, ticked, stopped at the end (%s)" % (seat.calls[:3] + seat.calls[-2:] if seat else None))
    leds = [m for m in fm1 if m[:5] == B.SX_HEAD + [0x54]]
    check(leds and len(leds[-1]) == 5 + 32 + 1 and leds[-1][5:21] == [0] * 16 and leds[-1][21:37] == [1] * 16,
          "its LEDs on row 2, row 1 dark (no pilot) (%s)" % (leds[-1] if leds else None))
    check((states[-1].get("giardino") or {}).get("rules") == [6], "the page sees what it does (%s)" % states[-1].get("giardino"))
    made.clear()
    rc, fm1, states, out, err = run(d, foreign=True)
    check(rc == 0 and not made and "another regista" in err, "another program's regista in the bridge: the garden stays off (%r)" % err[-120:])
    check(states and states[-1].get("giardino") == {"on": False, "refused": "regista"},
          "... and the page is told why (%s)" % (states[-1].get("giardino") if states else None))


def _sim():
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    os.environ.setdefault("SAGGA_ONLY", "none")
    import sagga_sim_tests as X
    X.build()
    return X


def cosim(X, setup, bars, taps, cfg=None, seed=21, max_runs=900, pilot=None):
    """THE REAL FIRMWARE AND THE PI'S SIDE TOGETHER, in the simulator (a co-simulation): the bridge's own Regista, the
    garden's seat and the mind talk to the FM-1 in its own time. The simulator runs a script to its end, so the run is
    made again with what the Pi's side answered - what is sure, and the first new message - until both agree.
    setup(s) writes the hands' part and returns the time of PLAY; taps: [(ms after PLAY, pad of the REGIA view 16-31)];
    pilot: a plan of sections - the pilot too, on row 1, started just before PLAY (as the bridge seats the two)
    -> (log, pi, frames, runs, t_play)"""
    hexs = lambda frame: " ".join("%02X" % b for b in frame)

    class Pi:
        """the Pi's side: its clock is the simulator's; the worker's lines without its pipes"""
        def __init__(self):
            self.out, self.now_ms, self.logs = [], 0, []
            self.regista = B.Regista(self.send, log=self.logs.append)
            self.core = M.Giardino(cfg, clock=lambda: 5000.0 + self.now_ms / 1000.0, seed=seed)
            seat = G.GardenSeat.__new__(G.GardenSeat)
            seat.regista, seat.log, seat.error, seat.state, seat.version_said, seat.old_fm1 = self.regista, self.logs.append, None, None, False, False
            seat.led = self.regista.join(seat, G.ROW)
            seat._send = lambda obj: [seat._do(ln) for ln in G.answer(self.core, obj)]
            self.seat = seat
            self.pil = None
            if pilot is not None:
                import sagga_pilota as PL
                pi_ = self

                class PilotPlayer:                           # (the bridge's _PilotSeat, the simulator's clock)
                    def on_stato(self, st): pi_.pil.on_stato(st, pi_.now_ms / 1000.0)
                    def on_key(self, r): pi_.pil.on_key(r, pi_.now_ms / 1000.0)
                self.pil = PL.Pilota(self.regista.mossa, self.regista.join(PilotPlayer(), 0), log=self.logs.append, minutes=5,
                                     clock=lambda: self.now_ms / 1000.0)

        def send(self, msg):
            self.out.append((self.now_ms + 3, hexs(list(msg)[1:-1])))

        def at(self, ms):
            self.now_ms = ms
            self.regista.tick(ms / 1000.0)
            if self.pil is not None:
                self.pil.tick(ms / 1000.0)

        def start_pilot(self, ms):
            self.now_ms = ms
            self.pil.start(ms / 1000.0)
            self.pil.plan = list(pilot)

        def feed(self, ms, msg):
            self.now_ms = ms
            self.regista.fm1_sysex(msg, ms / 1000.0)

    def one(frames):
        s = X.Script()
        t_play = setup(s)
        for tm, hx in frames:
            s.at(tm, "sx", hx)
        end = int(t_play + bars * X.BAR_MS)
        log = X.run(s, end, std=True)
        pi = Pi()
        pi.seat.hello()
        # (a tap on the REGIA view is the FM-1's own message to the Pi: fed here at its time)
        ev = sorted([(tm, 1, m) for tm, m in log.sysex] + [(int(t_play + dt), 0, B.SX_HEAD + [0x55, r, 0xF7]) for dt, r in taps]
                    + ([(int(t_play - 50), 0, None)] if pilot is not None else []), key=lambda e: (e[0], e[1]))
        prev = 0
        for tm, _, m in ev:
            for tk in range(prev + 10, tm, 10):
                pi.at(tk)
            if m is None:
                pi.start_pilot(tm)
            else:
                pi.feed(tm, m)
            prev = tm
        for tk in range(prev + 10, end, 10):
            pi.at(tk)
        return log, pi, t_play

    frames, out, rnd = [], None, 0
    for rnd in range(max_runs):
        log, pi, t_play = one(frames)
        out = [f for f in pi.out if not f[1].startswith("7D 53 47 54")]   # (its LEDs: the FM-1 answers nothing to them)
        if out == frames:
            break
        k = next((i for i, (a_, b_) in enumerate(zip(out, frames)) if a_ != b_), min(len(out), len(frames)))
        frames = out[:k + 1] if k < len(out) else out[:k]                # (what is sure, and the first new one: the rest is a guess)
    check(out == frames, "the Pi's side and the FM-1 agree after %d runs (%d messages from the Pi)" % (rnd + 1, len(frames)))
    if os.environ.get("GIARDINO_SAY"):
        print("  runs %d, frames %d" % (rnd + 1, len(frames)))
        for ln in pi.logs:
            print("   ", ln)
    return log, pi, frames, rnd + 1, t_play


def t_simulator():
    """the real firmware and the Pi's side together. The hands write a kick, a bass and a hat and swap the hat; the garden
    is given the kick and the bass: what ends is read and is a seed, a child is sown as a proposal, a SWAP is queued in
    the phrase's last bar, it plays at the boundary - and the patterns the player wrote are all still there"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick
        s.at(t, "sx", X.t044_frase(5, (0, 6, 12, 16, 22, 28), note=36)); t += 40  # T6 the bass
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat
        for k, f in enumerate(X.t036_frames(2, 1, X.t036_pattern({1, 3, 9, 11, 17, 19, 25, 27}), l0=32)):   # T3 P2: another hat (the Pi's editor)
            s.at(t + 12 * k, "sx", f)
        t += 120
        t = X.vg_bars4(s, t + 100)
        t_play = t + 200
        s.tap_btn(t_play, X.PLAY)
        s.at(int(t_play + 5 * BAR + 300), "sx", "7D 53 47 35 01 04 00")          # bar 6: the hat's P2 launched by the hands
        for b in (12, 16, 20, 24, 28):
            s.at(int(t_play + b * BAR + 250), "probe")
        return t_play
    # bar 10: REGIA row 2, pad 1 - T1 is the garden's; pad 6: T6
    log, pi, frames, runs, t0 = cosim(X, setup, 30, [(9 * BAR + 300, 16), (9 * BAR + 400, 21)])
    kinds = [f[1].split()[3] for f in frames]
    check(kinds.count("57") >= 3, "LEGGI: the patterns that sounded four bars are read (%d reads)" % kinds.count("57"))
    seeds = pi.core.humus.to_list()
    hat0 = [x for x in seeds if x["track"] == 2 and x["origin"] == "finito"]
    check(hat0 and S.hits(pi.core.humus.loop(hat0[0]["id"])) == list(range(2, 32, 4)),
          "the hat the hands replaced at bar 6 is a seed, as it was written (%s)" % [(x["track"], x["origin"]) for x in seeds])
    sown = [f for f in frames if f[1].startswith("7D 53 47 33")]
    check(len(sown) >= 12 and all(f[1].split()[5] == "7E" for f in sown),
          "the garden sows its patterns with P 126: the FM-1 chooses where, never over a pattern that played (%d pieces)" % len(sown))
    ans = [m for tm, m in log.sysex if m[4] == 0x34 and m[7] >= 64]
    check(ans and all(m[5] == 0 for m in ans), "... every piece taken (%d answers, codes %s)" % (len(ans), sorted({m[5] for m in ans})))
    moves = [(tm, [int(x, 16) for x in hx.split()[4:7]]) for tm, hx in frames if hx.startswith("7D 53 47 59")]
    swaps = [(tm, m) for tm, m in moves if m[0] == 3]
    in_last_bar = all(int((tm - t0) // BAR) % 4 == 3 for tm, m in swaps)
    check(len(swaps) >= 2 and in_last_bar and {m[1] for tm, m in swaps} == {0, 5},
          "MOSSA SWAP for T1 and T6, each in a phrase's last bar (%s)" % [(round((tm - t0) / BAR, 2), m) for tm, m in swaps])
    es = [m[5:8] for tm, m in log.sysex if m[4] == 0x5A]
    check(es and all(e[2] == 0 for e in es), "... each queued (ESITO %s)" % es[:4])
    pr = X.probes(log)
    check(pr[0]["T1"]["pat"] == "2" and pr[0]["T6"]["pat"] == "2", "at bar 12, the boundary after the tap, T1 and T6 play their new patterns (P%s P%s)" % (pr[0]["T1"]["pat"], pr[0]["T6"]["pat"]))
    check(pr[-1]["T1"]["pon"].split("/")[0] == "8" and pr[-1]["T6"]["pon"].split("/")[0] == "6" and pr[-1]["T3"]["pon"].split("/")[:2] == ["8", "8"],
          "the patterns the player wrote are all still there (T1 %s, T6 %s, T3 %s)" % (pr[-1]["T1"]["pon"], pr[-1]["T6"]["pon"], pr[-1]["T3"]["pon"]))
    gens = [(t, pi.core.orto[t]["voice"]["gen"], pi.core.orto[t]["voice"]["slot"]) for t in sorted(pi.core.orto) if pi.core.orto[t]["voice"]]
    check(len(gens) == 2 and all(g >= 1 for _, g, _ in gens), "the garden's two voices live (track, generation, pattern: %s)" % gens)
    born = [x for x in seeds if x["origin"] == "giardino"]
    later = [(t, g) for t, g, _ in gens if g >= 2]
    check(born or not later, "a voice of the garden that ended is a seed too, and its child is of the next generation (%d seeds of the garden's, %s)" % (len(born), later))
    kick_after = sorted({round((tm - (t0 + 12 * BAR)) / STEP) % 32 for tm, n, v in log.notes(ch=0, after=int(t0 + 12 * BAR - 5), before=int(t0 + 14 * BAR - 5))})
    check(all(st in kick_after for st in range(0, 32, 4)), "the kick the garden grew keeps its beats (%s)" % kick_after)
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, n, v in log.notes(ch=4, after=t0 - 5)]   # (T3, the hat: channel 5)
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the hat keeps its time all along, while patterns are read and sown (%s)" % sorted(set(late))[:6])


def t_song():
    """THE EVENING IS THE SONG - the real firmware and the Pi's side, seventy bars. The hat's track has two free patterns
    (five are the player's, never played); the garden is given it and its voices live two or three phrases. Two children
    are written, then what the track has comes back. At the end: every phrase of the journey's trail names, for the hat,
    a pattern that still holds exactly the steps that were heard in that phrase; SALVA VIAGGIO makes scenes and a song
    of them; and the player's patterns are as they were written"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS
    BARS = 72
    mine = {pp: {pp, pp + 8, pp + 20} for pp in range(3, 8)}                      # the player's P4-P8

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat
        for pp in sorted(mine):
            for k, f in enumerate(X.t036_frames(2, pp, X.t036_pattern(mine[pp]), l0=32)):
                s.at(t + 12 * k, "sx", f)
            t += 100
        t = X.vg_bars4(s, t + 100)
        t_play = t + 1200
        s.tap_btn(t_play, X.PLAY)
        te = int(t_play + (BARS - 3) * BAR + 200)
        s.press(te, X.SAVE); s.tap_key(te + 30, X.wk(15)); s.release(te + 100, X.SAVE)   # SALVA VIAGGIO
        s.at(te + 200, "dump", 0)
        for pp in range(8):                                                      # every pattern of the hat's track, read
            s.at(te + 300 + 400 * pp, "sx", "7D 53 47 57 02 %02X" % pp)
        return t_play
    log, pi, frames, runs, t0 = cosim(X, setup, BARS, [(5 * BAR + 300, 18)], cfg={"acqua": 0.0}, seed=5)
    te = int(t0 + (BARS - 3) * BAR + 200)
    sown = [f for f in frames if f[1].startswith("7D 53 47 33") and f[1].split()[6] == "00"]
    kept = [m for tm, m in log.sysex if m[4] == 0x34 and m[7] >= 64 and m[5] == 0 and m[8] == 5]
    full = [m for tm, m in log.sysex if m[4] == 0x34 and m[7] >= 64 and m[5] == 6]
    check(sorted({m[7] & 7 for m in kept}) == [1, 2] and len(kept) == 2 and full,
          "two children are written, in the track's two free patterns P2 and P3; after that the FM-1 says no room (%d sowings begun, %d refused)" % (len(sown), len(full)))
    swaps = [[int(x, 16) for x in hx.split()[4:7]] for tm, hx in frames if hx.startswith("7D 53 47 59")]
    back = [m[2] for m in swaps if m[0] == 3 and m[1] == 2]
    check(len(back) >= 5 and set(back) <= {0, 1, 2} and len(set(back[2:])) >= 2,
          "... and what the track has comes back by a SWAP, nothing written (the patterns brought in: %s)" % [b + 1 for b in back])
    read = {x["p"]: sorted(X.t044_on_steps(x["data"])) for x in X.t044_read(log, after=te) if x["t"] == 2 and x.get("ok")}
    check(len(read) == 8 and all(read[pp] == sorted(mine[pp]) for pp in mine) and read[0] == list(range(2, 32, 4)),
          "at the end the player's patterns are as they were written: P1 and P4-P8 (%s)" % {k + 1: v for k, v in sorted(read.items()) if k in (0, 3)})
    trail = [x for x in log.vtrail if x["t"] >= te]
    heard, wrong = [], []
    for i, ph in enumerate(trail):
        a, b = t0 + 4 * i * BAR, t0 + 4 * (i + 1) * BAR
        steps = sorted({int((tm - t0) / STEP + 0.25) % 32 for tm, n, v in log.notes(ch=4, after=int(a - 5), before=int(b - 5))})   # (a ratchet's hits: their step)
        heard.append((ph["patterns"][2], steps))
        if steps != [st for st in read.get(ph["patterns"][2] - 1, []) if st < 32]:
            wrong.append((i, ph["patterns"][2], steps))
    check(len(trail) >= 16 and not wrong and len({pt for pt, _ in heard}) == 3,
          "THE TRAIL IS TRUE: %d phrases, and in each the hat's pattern (%s) still holds exactly the steps that were heard (not so: %s)"
          % (len(trail), "".join(str(pt) for pt, _ in heard), wrong[:3]))
    song = [x for x in log.vsong if x["t"] >= te]
    runs_of = []
    for pt, _ in heard:
        if not runs_of or runs_of[-1][0] != pt:
            runs_of.append([pt, 0])
        runs_of[-1][1] += 4
    check(song and [x["patterns"][2] for x in song] == [r[0] for r in runs_of] and [x["bars"] for x in song] == [r[1] for r in runs_of],
          "SALVA VIAGGIO: the evening is scenes and a song - the hat's patterns and their bars as they were played (%s)"
          % [(x["patterns"][2], x["bars"]) for x in song])
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, n, v in log.notes(ch=0, after=t0 - 5)]
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the kick keeps its time all along (%s)" % sorted(set(late))[:6])


def t_together():
    """THE PILOT AND THE GARDEN TOGETHER, with the real firmware: both in the journey's queue. The pilot leads ESSENZIALE,
    PIENO, RESPIRO, TENSIONE, PIENO, FINE; the garden is given the hat (drums) and the chords (melodic) during PIENO.
    The sections sound as the pilot means them - the garden never brings back a track a section rests: its SWAP for the
    hat, asked just as RESPIRO takes the drums out, is refused and comes in when the drums are back; the chords' child
    comes in at once"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS
    PLAN = ["ESSENZIALE", "PIENO", "RESPIRO", "TENSIONE", "PIENO", "FINE"]

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick (channel 1)
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat (channel 5)
        s.at(t, "sx", X.t044_frase(5, (0, 6, 16, 22), note=36)); t += 40         # T6 the bass (channel 2)
        s.at(t, "sx", X.t044_frase(8, (0, 8, 16, 24), note=72)); t += 40         # T9 the chords (channel 9)
        t = X.vg_bars4(s, t + 100)
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        for ph in range(6):
            s.at(int(t_play + ph * 4 * BAR + 300), "dump", 0)
        return t_play
    # bar 6 (PIENO): REGIA row 2, pads 3 and 9 - the hat and the chords are the garden's
    log, pi, frames, runs, t0 = cosim(X, setup, 25, [(5 * BAR + 300, 18), (5 * BAR + 400, 24)], cfg={"acqua": 0.0}, seed=9, pilot=PLAN)

    def chans(ph):
        a, b = t0 + ph * 4 * BAR + 10, t0 + (ph + 1) * 4 * BAR - 20
        return sorted({(st & 15) + 1 for tm, st, d1, d2 in log.msgs if (st & 0xF0) == 0x90 and d2 and a <= tm < b})
    heard = [chans(ph) for ph in range(6)]
    check(heard[:5] == [[1, 2, 5], [1, 2, 5, 9], [9], [1, 5, 9], [1, 2, 5, 9]] and heard[5] in ([9], []),
          "the pilot's sections sound as it means them, the garden growing under them: ESSENZIALE the drums and the bass, PIENO all, "
          "RESPIRO the chords alone, TENSIONE the drums and the chords, PIENO all, FINE (the channels heard a phrase: %s)" % heard)
    es = [(tm, m[5:8]) for tm, m in log.sysex if m[4] == 0x5A]
    refused = [(round((tm - t0) / BAR, 1), e) for tm, e in es if e[2]]
    check([e for _, e in refused] == [[3, 2, 1], [3, 2, 1]] and [int(b) for b, _ in refused] == [7, 19],
          "two MOSSE refused in all, both the garden's SWAP for the hat while an OUT waited for it: in bar 8 (RESPIRO takes the drums "
          "out) and in bar 20 (FINE does) - %s" % refused)
    swaps = [(int((tm - t0) // BAR), [int(x, 16) for x in hx.split()[4:7]]) for tm, hx in frames if hx.startswith("7D 53 47 59 03")]
    check([b for b, m in swaps if m[1] == 8][:1] == [7] and [b for b, m in swaps if m[1] == 2][:2] == [7, 11],
          "the chords' child is queued in bar 8 and comes in with RESPIRO; the hat's is asked again in bar 12, when TENSIONE brings the drums back (%s)" % swaps)
    v = log.viaggio
    check(v[2]["patterns"][8] == "2" and v[2]["patterns"][2] == "1" and v[3]["patterns"][2] == "2",
          "RESPIRO: the chords play their new pattern, the hat (out) keeps its own; TENSIONE: the hat plays its new one (T3 %s -> %s, T9 %s)"
          % (v[2]["patterns"][2], v[3]["patterns"][2], v[2]["patterns"][8]))
    trail = [x for x in log.vtrail if x["t"] == v[5]["t"]]
    check(len(trail) == 5 and [x["mute"] & 0x125 for x in trail] == [0x100, 0, 0x25, 0x20, 0],
          "the trail has the pilot's evening - who was out in each phrase: the chords; nobody; the kick, the hat and the bass; the bass; "
          "nobody (%s)" % ["%03X" % (x["mute"] & 0x125) for x in trail])
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, n, vv in log.notes(ch=0, after=t0 - 5)]
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the kick keeps its time (%s)" % sorted(set(late))[:6])


def main():
    tests = [t_semi, t_mind, t_set, t_seat, t_bridge]
    if os.environ.get("SIM", "1") != "0":
        tests += [t_simulator, t_song, t_together]
    for t in tests:
        print(t.__name__)
        try:
            t()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAILS.append("%s raised %r" % (t.__name__, e))
    print("giardino: %d checks, %s" % (N_CHECKS[0], "all pass" if not FAILS else "%d FAIL" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
