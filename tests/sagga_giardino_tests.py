#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""0.44 THE GARDEN (tools/sagga_giardino.py, tools/giardino/): the humus of the set.

    python3 tests/sagga_giardino_tests.py          (SIM=0: without the simulator)

The seeds (a pattern as the FM-1 gives it, how one is born from others: nothing empty, nothing of the player's lost,
STEP LOCK kept); the mind against a pretend FM-1 (what ends is a seed, what is born comes in by the journey's queue);
the seat in the bridge with the real worker process and the humus kept on the card; the bridge starting it; and the
real firmware in the simulator, the Pi's side talking to it in its own time until both agree (a co-simulation).
0.45: the garden's manners (t_semi, t_mind), the life of a voice against a pretend FM-1 of 0.45 (t_vita) and with the
real firmware: voices that grow, rest and wake (t_vita_sim), a piece born from an empty project (t_da_zero_sim), the
pilot's sections over resting voices (t_vita_pilota_sim). GIARDINO_ONLY=<a test's name>: that one alone.
"""
from collections import Counter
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


def stato(bar, playing=1, P=4, version=3, energy=50, ladder=None, trail=0, drop=0):
    d = dict(bar=bar, scene=0, snap=None, root=9, scale=2, deg=0, col=0, harm=0, phrase_bar=bar % P,
             phrase_bars=P, energy=energy, set_genre=0, queue=0, playing=playing, version=version)
    if version >= 4:
        d["ladder"] = list(ladder or LADDER)                    # (0.45: STATO says the genre's ladder)
    if version >= 5:
        d["trail"] = min(127, trail)                            # (0.46: ... and how many phrases its trail holds)
    if version >= 7:
        d["drop"] = drop                                        # (0.47.1: ... and a DROP: 1 one waits, 2 one has run in this phrase)
    return d


LADDER = [0, 30, 15, 50, 25, 40, 70]                             # HOUSE's: KICK SNARE HAT PERC BASS CHORD ARP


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

    def __init__(self, core, P=4, version=3, energy=50):
        """version 4: the FM-1 of 0.45 - STATO's ladder, RIPOSO (an OUT that rests), PROPONI (a proposal for the track's
        role into an empty pattern), VIGORE (its orders kept as they came: self.vig - a 126 there is a 127: no order).
        A REST LASTS AS LONG AS IT IS KEPT (rg_rest_boundary): at a boundary a track that rests and was not told to rest
        on (VIGORE's 126; a RIPOSO keeps the boundary it runs at) comes back in - self.woke; not while a solo is on
        (self.solo); if its IN is refused (self.refuse: a section keeps its group out) it stays out, the section's.
        version 5: the FM-1 of 0.46 - THE JOURNEY'S MEMORY (rg_slot_for). self.trail: the phrases as they were heard (the
        pattern of every track, who was heard, and which writing of that pattern it was). A sowing on a full track
        takes the place of one of the garden's own that nothing holds, that no scene plays (self.scenes: {(t, p)}) and
        that none of the last `keep` phrases heard - the one heard longest ago - and the trail forgets the phrases up
        to the last that heard it (self.cuts: (bar, t, p, phrases ago it was last heard or None, the trail's length
        after)); STATO says the trail's length.
        version 7: the FM-1 of 0.47.1 - STATO says a DROP: 1 one waits in the queue, 2 one has run in the phrase that plays.
        hand_drop(): the player's own, any version: at the boundary every track that is out comes in, resting or not; with
        version 7 the garden's rests of that boundary do not run and every voice is whole (self.whole: the bars it was)"""
        self.version, self.energy = version, energy
        self.rest, self.rest_pend, self.prop, self.vig, self.refuse = set(), set(), {}, [], set()
        self.keep, self.kept, self.woke, self.solo = set(), [], [], False
        self.prop_here = False                               # PROPONI into the track's own (empty) pattern: not what the FM-1 does
        self.drop_q, self.drop_ran, self.whole = False, False, []   # 0.47.1 (version 7)
        self.trail, self.scenes, self.cuts, self.no_room = [], set(), [], []   # 0.46 (version 5)
        self.wrote = [dict() for _ in range(12)]             # track -> {pattern: how many times it was written}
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
            state = self.state[t]
            if state == M.TS_EMPTY and t in self.prop:
                state = M.TS_PROPOSED
            d = dict(pattern=self.pat[t], state=state, silent=self.silent[t] or state != M.TS_IN, nopat=False,
                     group=FAM_GROUP[STD_FAM[t]], family=STD_FAM[t], notes=bool(data and S.hits(S.loop_of(data, 0, 16))),
                     length=16, start=0, div=9, pen=36 + t)
            if self.version >= 4:
                d["rest"] = t in self.rest
            else:
                d["silent"] = self.silent[t] or self.state[t] == M.TS_OUT     # (as this pretend FM-1 said it for 0.44's tests)
            tr.append(d)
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
        elif k == "semina":                                  # (as rg_slot_for: its own that never played; an empty one; recycle: below)
            t, recycle = f[1], bool(f[6]) if len(f) > 6 else False
            keep = f[7] if len(f) > 7 and f[7] is not None else 32   # (P 127: the FM-1's own thirty-two phrases)
            self.asked_keep = f[7] if len(f) > 7 else None
            ring = [(self.pat[t] + i) % 8 for i in range(1, 8)]
            free = [q for q in ring if not any(m[1] == t and m[2] == q for m in self.queue)]
            p = next((q for q in free if q in self.made[t] and q in self.fresh[t]), None)
            if p is None:
                p = next((q for q in free if q not in self.slots[t]), None)
            cut, old = None, False
            if p is None and recycle and self.version < 5:   # until 0.45: the first of the round, and the trail is not told
                p = next((q for q in free if q in self.made[t]), None)
            elif p is None and recycle:                      # 0.46: the one heard longest ago, never one of the last `keep` phrases'
                best = None
                for q in free:
                    if q not in self.made[t] or (t, q) in self.scenes:
                        continue
                    back = self.last_heard(t, q)
                    if back is not None and back < keep:
                        continue
                    if best is None or (1000 if back is None else back) > best[0]:
                        best = (1000 if back is None else back, q, back)
                if best is not None:
                    p, cut, old = best[1], best[2], True
            if not self.room or p is None:
                self.no_room.append((self.bar, t))
                self.feed("seminato", dict(t=t, code=6, p=None))
                return
            if cut is not None:                              # the trail forgets the phrases up to the last one that heard it
                self.trail = self.trail[len(self.trail) - cut:] if cut else []
            if old:
                self.cuts.append((self.bar, t, p, cut, len(self.trail)))
            self.slots[t][p] = S.unb64(f[2])
            self.wrote[t][p] = self.wrote[t].get(p, 0) + 1
            self.made[t].add(p); self.fresh[t].add(p)
            self.sown.append((t, p, self.bar))
            self.recycled = recycle
            self.feed("seminato", dict(t=t, code=0, p=p))
        elif k == "vigore":
            fr = list(f[1])
            told = [t for t, b in enumerate(fr) if b == M.VIG_REST]
            self.keep |= set(told)
            if told:
                self.kept.append((self.bar, told))
            orders = [127 if b == M.VIG_REST else b for b in fr]
            if any(b != 127 for b in orders):
                self.vig.append((self.bar, orders))
        elif k == "mossa" and f[1] in (M.MV_RIPOSO, M.MV_PROPONI) and self.version >= 4:
            self.moves.append((self.bar,) + tuple(f[1:]))
            t = f[2]
            if (f[1], t) in self.refuse:
                self.feed("esito", dict(kind=f[1], a=t, code=1))
            elif f[1] == M.MV_RIPOSO:                        # an OUT in the queue; out: it rests
                if self.state[t] == M.TS_IN:
                    self.queue.append((M.MV_OUT, t, 0))
                    self.rest_pend.add(t)
                    self.keep.add(t)                         # (it rests through the boundary it runs at)
                    self.feed("esito", dict(kind=f[1], a=t, code=0))
                else:
                    self.feed("esito", dict(kind=f[1], a=t, code=1))
            else:                                            # PROPONI: the genre's part for the role, into an empty pattern
                p = next((q for q in [(self.pat[t] + i) % 8 for i in range(0 if self.prop_here else 1, 8)] if q not in self.slots[t]), None)
                if p is None:
                    self.feed("esito", dict(kind=f[1], a=t, code=1))
                else:
                    self.slots[t][p] = raw_pattern({0, 4, 8, 12} if STD_FAM[t] == S.KICK else {2, 6, 10, 14} if STD_FAM[t] == S.HAT
                                                   else {0, 3, 8, 11}, note=36 + t)
                    self.made[t].add(p); self.fresh[t].add(p)
                    self.prop[t] = p
                    self.feed("esito", dict(kind=f[1], a=t, code=64 + p))
        elif k == "mossa":
            self.moves.append((self.bar,) + tuple(f[1:]))
            if f[1] in (M.MV_IN, M.MV_SWAP) and (f[1], f[2]) in self.refuse:
                self.feed("esito", dict(kind=f[1], a=f[2], code=1))   # (the pilot's section keeps its group out)
                return
            if f[1] in (M.MV_IN, M.MV_SWAP) and f[3] not in self.slots[f[2]]:
                self.feed("esito", dict(kind=f[1], a=f[2], code=2))   # (an empty pattern)
                return
            if f[1] == M.MV_OUT and self.version >= 4 and f[2] in self.rest and self.state[f[2]] == M.TS_OUT:
                self.rest.discard(f[2]); self.keep.discard(f[2])      # (an OUT for a track that rests: out for good)
            elif f[1] in (M.MV_IN, M.MV_OUT, M.MV_SWAP):
                self.queue.append(f[1:])
            elif f[1] == M.MV_TIENI:
                self.made[f[2]].discard(f[3]); self.fresh[f[2]].discard(f[3])
            self.feed("esito", dict(kind=f[1], a=f[2], code=0))
        elif k == "log":
            self.log.append(f[1])

    def last_heard(self, t, p):
        """0.46: phrases ago pattern p of track t was last heard (0: the last phrase of the trail), None: in none of them"""
        for back, (pats, heard, _) in enumerate(reversed(self.trail)):
            if pats[t] == p and (heard >> t) & 1:
                return back
        return None

    def true_trail(self):
        """0.46: is every phrase of the trail still what was heard? (the patterns it has are the writings they were)"""
        return all(self.wrote[t].get(pats[t], 0) == ver[t] for pats, heard, ver in self.trail for t in range(12) if (heard >> t) & 1)

    def bar_line(self):
        self.bar += 1
        if self.bar % self.P == 0 and self.bar:               # the boundary: the phrase that ended goes into the trail, as it
            heard = sum(1 << t for t in range(12) if self.state[t] == M.TS_IN and self.pat[t] in self.slots[t])   # was heard ...
            self.trail = (self.trail + [(tuple(self.pat), heard, tuple(self.wrote[t].get(self.pat[t], 0) for t in range(12)))])[-128:]
            drop, self.drop_q, self.drop_ran = self.drop_q, False, self.drop_q
            if drop:                                          # 0.47.1: the player's DROP (asked for before the last bar or in it)
                if self.version >= 7:
                    self.queue = [m for m in self.queue if not (m[0] == M.MV_OUT and m[1] in self.rest_pend)]
                    self.rest_pend = set()
                    self.whole.append(self.bar)
            for kind, t, p in self.queue:                     # ... then the queue
                if kind == M.MV_OUT:
                    self.state[t] = M.TS_OUT
                    if t in self.rest_pend:
                        self.rest_pend.discard(t); self.rest.add(t)
                else:
                    self.pat[t], self.state[t] = p, M.TS_IN
                    self.fresh[t].discard(p)
                    self.rest.discard(t); self.prop.pop(t, None)
            if drop:                                          # (... wakes every one: what the queue took out just now too)
                for t in range(12):
                    if self.state[t] == M.TS_OUT:
                        self.state[t] = M.TS_IN
                        self.rest.discard(t)
            self.queue = []
            for t in sorted(self.rest - self.keep):           # 0.45: a rest nobody kept is over
                if self.solo and self.state[t] == M.TS_OUT:
                    continue                                  # (not while a solo is on)
                self.rest.discard(t)
                if self.state[t] == M.TS_OUT and (M.MV_IN, t) not in self.refuse:
                    self.state[t] = M.TS_IN
                    self.woke.append((self.bar, t))
            self.keep = set()
        if self.sent_tracce is None:                          # (the first one: at the hello)
            self.sent_tracce = self.tracce()
            self.feed("tracce", self.sent_tracce)
        self.feed("stato", stato(self.bar, P=self.P, version=self.version, energy=self.energy, trail=len(self.trail),
                                 drop=(1 if self.drop_q else 0) | (2 if self.drop_ran else 0)))
        tr = self.tracce()
        if tr != self.sent_tracce:                            # (TRACCE when it changed: some ms after the STATO of its bar)
            self.sent_tracce = tr
            self.feed("tracce", tr)

    def run(self, bars):
        for _ in range(bars):
            self.bar_line()

    def hand_drop(self):
        """0.47.1: the player's DROP goes into the queue (the MOVES, the grid, the tablet)"""
        self.drop_q = True

    def launch(self, t, p):
        """a pattern launched by hand: the garden's SWAP that waited for the track gives way (rg_hand_launch)"""
        self.queue = [m for m in self.queue if not (m[0] in (M.MV_IN, M.MV_SWAP) and m[1] == t and m[2] != p)]
        self.pat[t], self.state[t] = p, M.TS_IN
        self.rest.discard(t)
        self.fresh[t].discard(p)


def new_core(seed=11, clock=None, **cfg):
    return M.Giardino(cfg or None, clock=clock or (lambda: 1000.0), seed=seed)


def t_mind():
    """the mind against a pretend FM-1: what ends is a seed; a tap sows - a proposal, a SWAP in the phrase's last bar,
    born at the boundary; a life, then its child; the hands, OUTRO, FREEZE, no wind, no room, an FM-1 before 0.44"""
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
    # FREEZE: nothing is born; OUTRO: a track a phrase goes out
    fm.feed("key", M.R_GELA)
    sown = len(fm.sown)
    fm.run(4 * 9)
    check(len(fm.sown) == sown and core.leds()[M.R_GELA] == 1, "FREEZE: nine phrases, nothing sown")
    fm.feed("key", M.R_GELA)
    fm.feed("key", M.R_FINE)
    fm.run(8)
    check(fm.state[5] == M.TS_OUT and core.finita and core.leds()[M.R_FINE] == 1, "OUTRO: the garden's track goes out, the garden is over (%s)" % fm.state[5])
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
          "MUTATE off: the hat that ended comes back as it was - it is still in P1 of the track: nothing is written (%s %s)" % (fm2.sown, c2))
    while fm2.bar % 4 != 3:
        fm2.run(1)
    check(fm2.moves[-1][1:] == (M.MV_SWAP, 2, 0), "... a SWAP to P1 in the phrase's last bar (%s)" % fm2.moves[-1:])
    fm2.run(1)
    v2b = core2.orto[2]["voice"]
    check(fm2.pat[2] == 0 and v2b is not None and v2b["slot"] == 0 and v2b["how"] == "ritorno" and set(fm2.slots[2]) == {0, 1},
          "... and at the boundary it plays again; the track has its two patterns, no more (%s)" % v2b)
    # 0.45, A LINE OF ITS OWN: the perc's track has its line (what it plays) - the hat's seeds do another job: nothing of
    # theirs is written there (0.47.1: and what it plays is the garden's voice as it is - it waited for ever, until 0.47.0) ...
    fm2.write(3, 0, raw_pattern({0, 8}, note=39), play=True)
    fm2.run(5)
    fm2.feed("key", 3)
    v3 = core2.orto[3]["voice"]
    check(not [x for x in fm2.sown if x[0] == 3] and core2.orto[3]["child"] is None and v3 is not None and v3["slot"] == 0 and core2.orto[3]["wait"] is None,
          "0.45, no wind: the hat's seeds are not written on the perc's track - another family, another job; 0.47.1: what it plays is the garden's voice (%s, %s, %s)"
          % (fm2.sown, v3 and v3["slot"], core2.orto[3]["wait"]))
    # ... but on ANOTHER track of the hat's own family, one that does the same job, a hat's seed is grafted (innesto):
    # written once, on that track's own drum
    fm2.write(4, 0, raw_pattern({0, 4, 8, 12}, note=40), play=True)
    fm2.run(5)
    fm2.feed("key", 4)
    born4 = S.loop_of(fm2.slots[4][fm2.sown[-1][1]], 0, 16) if fm2.sown else []
    check(fm2.sown and fm2.sown[-1][0] == 4 and len(S.hits(born4)) == 4 and S.hits(born4) != [0, 4, 8, 12] and all(st.notes == [40] for st in born4 if st.on),
          "... on the other hat's track a seed of the first is grafted: its steps there, once, on the track's own note (%s)" % (S.hits(born4),))
    core2b = new_core(seed=3, innesto=0.0)
    fm2b = FakeFM1(core2b)
    core2b.handle("hello")
    fm2b.write(2, 0, hat, play=True)
    fm2b.run(5)
    fm2b.write(2, 1, raw_pattern({1, 5, 9, 13}, note=42), play=True)
    fm2b.run(5)
    fm2b.feed("key", M.R_VENTO)
    fm2b.write(4, 0, raw_pattern({0, 4, 8, 12}, note=40), play=True)
    fm2b.run(5)
    fm2b.feed("key", 4)
    v4 = core2b.orto[4]["voice"]
    check(not fm2b.sown and v4 is not None and v4["slot"] == 0, "\"innesto\" 0: never - every track its own line only (%s, %s)" % (fm2b.sown, v4))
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


def t_vita():
    """0.45, THE LIFE OF A VOICE - the mind against a pretend FM-1 of 0.45: a voice comes in small and grows (VIGORE),
    withers in its last phrase when its end is sure, goes out and rests (RIPOSO), and the next one wakes in its place;
    the ground never rests nor withers; the canopy; from nothing, the journey's own proposals by the ladder (PROPONI);
    the hands; an FM-1 of 0.44: none of it"""
    P = 4
    KEEP = 127
    low = lambda d: (d % 16)                                             # a vigour's nibble

    def band(seed, version=4, energy=50, only=None, **cfg):
        core = new_core(seed=seed, **cfg)
        fm = FakeFM1(core, P=P, version=version, energy=energy)
        core.handle("hello")
        parts = {0: raw_pattern({0, 4, 8, 12}, note=36), 2: raw_pattern({2, 6, 10, 14, 3, 11}, note=42, vel=90),
                 5: raw_pattern({0, 3, 8, 11}, note=33), 7: raw_pattern({0, 2, 5, 8, 10, 13}, chords={0: [69], 2: [72], 5: [76], 8: [69], 10: [74], 13: [72]}),
                 9: raw_pattern({0, 8}, chords={0: [57, 60, 64], 8: [55, 59, 62]}, long={0: 108, 8: 108})}
        for t, data in parts.items():
            if only is None or t in only:
                fm.write(t, 0, data, play=True)
        fm.run(6)
        return core, fm

    def phrases_out(fm, t, bars):
        """the phrases of a run in which track t was out: [first bar]"""
        return [b for b in bars if b % P == 0 and fm_state[b][t] == M.TS_OUT]

    # ---- a band of five: the hat, the lead, the pad and the kick are the garden's; the bass plays on, the player's
    core, fm = band(7, acqua=0.0, riposo=1.0, respiro=1.0)
    for t in (2, 7, 9, 0):
        fm.feed("key", t)
    fm_state = {}
    for _ in range(P * 70):
        fm.bar_line()
        fm_state[fm.bar] = list(fm.state)
    rip = [(b, a) for b, kind, a, _ in fm.moves if kind == M.MV_RIPOSO]
    ins = [(b, kind, a) for b, kind, a, _ in fm.moves if kind in (M.MV_IN, M.MV_SWAP)]
    vig = {b: v for b, v in fm.vig}
    check(rip and {a for _, a in rip} <= {2, 7, 9} and len({a for _, a in rip}) == 3 and all(b % P == P - 1 for b, _ in rip),
          "the hat, the lead and the pad go out to rest, in a phrase's last bar - the kick, the ground, never (%d rests: %s)"
          % (len(rip), sorted({a for _, a in rip})))
    check(all(v[0] == KEEP and v[5] == KEEP for v in vig.values()) and vig, "... nor is the kick's vigour ever ordered, nor a track's that is not the garden's (%d orders)" % len(vig))
    withered = [(b, a) for b, a in rip if low(vig.get(b - P, [KEEP] * 12)[a]) == 8 and vig.get(b - P, [KEEP] * 12)[a] != KEEP]
    check(len(withered) == len(rip), "every voice that goes out to rest WITHERED in its last phrase: the order of the phrase before took it to -40 (%d of %d)" % (len(withered), len(rip)))
    small = [(b, a) for b, kind, a in ins if a in (2, 7, 9) and vig.get(b, [KEEP] * 12)[a] != KEEP and vig[b][a] >> 4 == 1]
    born = [(b, a) for b, kind, a in ins if a in (2, 7, 9)]
    check(born and len(small) == len(born), "every voice that comes in on them comes in SMALL: its order starts it at -40 (%d of %d)" % (len(small), len(born)))
    grow = {a: sorted({low(vig[b][a]) for b, x in small if x == a}) for a in (2, 7, 9)}
    check(grow[2] == [0] and grow[7] == [0] and grow[9] == [12],
          "... the hat and the lead are whole by the end of that phrase, the pad - air - half-way: it takes two (%s)" % grow)
    gaps = []
    for b, a in rip:
        back = [bb for bb, kind, x in ins if x == a and bb > b]
        out = [q for q in range(b + 1, (back[0] + 1) if back else b + 1) if q % P == 0 and fm_state[q][a] == M.TS_OUT]
        if back:
            gaps.append((a, len(out), (back[0] - b) // P))
    check(gaps and all(n >= 1 and n == g for a, n, g in gaps) and max(n for a, n, g in gaps) >= 2 and all(n <= 12 for a, n, g in gaps),
          "a rest is one phrase or more of silence, until the garden's IN (the phrases each rest lasted: %s)" % sorted({(a, n) for a, n, g in gaps}))
    per_b = Counter(b for b, _ in rip)
    per_in = Counter(b for b, kind, a in ins)
    asked_at = min(per_in)                                               # (the first boundary: the ones asked for with a tap, all of them)
    check(per_in[asked_at] == 3 and max(per_b.values()) <= 2 and max(n for b, n in per_in.items() if b != asked_at) <= 2,
          "the three asked for with a tap come in at once; after that never more than \"insieme\" go out, nor come in, at one boundary (%d, %d)"
          % (max(per_b.values()), max(n for b, n in per_in.items() if b != asked_at)))
    heard_min = min(sum(1 for t in range(12) if st[t] == M.TS_IN) for st in fm_state.values())
    check(heard_min >= 2, "the kick and the bass play on under all of it (at least %d tracks in at any time)" % heard_min)
    told = Counter(b for b, _ in fm.kept)
    check(not fm.woke and fm.kept and all(b % P == P - 1 for b in told) and max(told.values()) <= 2,
          "a rest lasts as long as the mind keeps it: every phrase of every rest it told the FM-1 so, in the last bar - the FM-1 never "
          "had to end one by itself (%d times told; woken by the FM-1: %s)" % (len(fm.kept), fm.woke))
    st = core.status()
    check(st["vita"] is True and set(st["clima"]) == set(M.CLIMATE) and st["clima"]["riposo"] == 1.0 and
          {d["t"]: d.get("habit") for d in st["tracks"]} == {0: "terra", 2: "erba", 7: "fiori", 9: "aria"},
          "the page is told: the FM-1 does the life of a voice, the climate, what each track is in the band (%s)" % {d["t"]: d.get("habit") for d in st["tracks"]})
    check(all(d.get("phase") in ("cresce", "fiorisce", "appassisce") or "rests" in d or d.get("next") for d in st["tracks"]),
          "... and where each voice is in its life (%s)" % [(d["t"], d.get("phase"), d.get("rests")) for d in st["tracks"]])

    check(all(core._vig(tg, stt) == B.vig_byte(tg, stt) for tg in range(-45, 26, 5) for stt in (None, -45, -40, -30, -20, -10, 0, 10, 20))
          and M.VIG_REST == B.VIG_REST == 126,
          "the mind's byte of VIGORE is the bridge's own, for every vigour and every start - and so is the byte that keeps a rest")

    # ---- the last track that is heard does not go to rest
    core, fm = band(7, only={7}, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.feed("key", 7)
    fm.run(P * 30)
    check(not [m for m in fm.moves if m[1] == M.MV_RIPOSO] and any(m[1] == M.MV_SWAP for m in fm.moves),
          "a lead that plays alone never rests - nobody else would be heard: its children take its place at once")
    core, fm = band(7, only={0, 5, 7}, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.feed("key", 7)
    fm.run(P * 30)
    check(not [m for m in fm.moves if m[1] == M.MV_RIPOSO] and any(m[1] == M.MV_SWAP for m in fm.moves),
          "... nor over a kick and a bass, the only melodic part: the last of its group stays (a section of the pilot's finds somebody)")

    # ---- the canopy: at low energy a voice high on the ladder sleeps longer; never for ever
    def first_rest(energy):
        core, fm = band(4, energy=energy, acqua=0.0, riposo=0.5, respiro=0.5)
        fm.feed("key", 7)
        fm.run(P * 40)
        r = [b for b, kind, a, _ in fm.moves if kind == M.MV_RIPOSO and a == 7]
        back = [b for b, kind, a, _ in fm.moves if kind == M.MV_IN and a == 7 and r and b > r[0]]
        return (r[0], (back[0] - r[0]) // P) if r and back else None
    hi, lo = first_rest(100), first_rest(10)
    mid = first_rest(50)
    check(hi and lo and mid and hi[0] == lo[0] == mid[0] and lo[1] == hi[1] + 3 and mid[1] == hi[1],
          "the lead comes in at 70 on the ladder: at energy 10 it sleeps three phrases more than at 100 - at 50, near enough, no more (%s, %s, %s)" % (hi, mid, lo))

    # ---- from nothing: the journey's own proposals, by the ladder, a voice or two at a time
    core = new_core(seed=2, acqua=0.5)
    fm = FakeFM1(core, P=P, version=4, energy=30)
    core.handle("hello")
    fm.run(2)
    for t in (7, 3, 8, 1, 5, 2, 0):                                      # (in any order: the lead, the perc, the chords, the snare, the bass, the hat, the kick)
        fm.feed("key", t)
    asked = [a for b, kind, a, _ in fm.moves if kind == M.MV_PROPONI]
    check(sorted(asked) == [0, 1, 2, 3, 5, 8] and core.orto[7]["wait"] == "energia",
          "seven empty tracks given to the garden, an empty humus: a proposal asked for each whose step the energy has reached - the lead (70) waits (%s)" % asked)
    fm_in = {}
    for _ in range(P * 8):
        fm.bar_line()
        for t in range(12):
            if fm.state[t] == M.TS_IN and t not in fm_in:
                fm_in[t] = fm.bar // P
    order = [sorted(t for t, ph in fm_in.items() if ph == k) for k in sorted(set(fm_in.values()))]
    check(order == [[0, 2], [1, 5], [3, 8], [7]],
          "they come in two a boundary, the low steps first, the kick and the bass never together: kick + hat, bass + snare, chords + perc, then the lead (%s)" % order)
    props = [(b, a) for b, kind, a, _ in fm.moves if kind == M.MV_PROPONI]
    check(len(props) == 7 and props[-1][1] == 7 and props[-1][0] > props[0][0], "... the lead's proposal asked two phrases later, the energy still under its step (%s)" % props[-1:])
    v0 = {b: v for b, v in fm.vig}
    first = {t: next(b for b, kind, a, _ in fm.moves if kind == M.MV_IN and a == t) for t in fm_in}
    check(all(v0.get(first[t], [KEEP] * 12)[t] == KEEP for t in (0, 5, 1)) and all(v0[first[t]][t] >> 4 == 2 for t in (2, 3, 8, 7)),
          "the kick, the bass and the snare come in whole; the hat, the perc, the chords and the lead small (-30: \"respiro\" 0.75)")

    # ---- the hands: a track that rests, woken by hand, is the garden's voice again; left with a tap, it is given back playing
    core, fm = band(7, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.feed("key", 7)
    while 7 not in fm.rest:
        fm.bar_line()
    fm.run(1)
    check(core.orto[7]["riposo"] is not None and core.orto[7]["voice"] is None and core.leds()[7] == 2, "the lead rests: the mind knows, its pad blinks")
    fm.launch(7, 0)
    fm.run(1)
    v = core.orto[7]["voice"]
    check(core.orto[7]["riposo"] is None and v is not None and v["slot"] == 0 and not v["piccola"] and any("woken by hand" in ln for ln in fm.log),
          "launched by hand: its rest is over, what plays is the garden's voice for a life (%s)" % (v,))
    while 7 not in fm.rest:
        fm.bar_line()
    fm.run(1)
    n = len(fm.moves)
    fm.feed("key", 7)
    check(7 not in core.orto and fm.moves[n:] and fm.moves[-1][1:3] == (M.MV_IN, 7), "its pad tapped while it rests: the garden leaves it - and gives it back playing (an IN) (%s)" % fm.moves[n:])

    # ---- 0.45: a rest is the garden's to keep. The garden leaves the track (a hand wrote on it): nobody keeps the rest, the
    # FM-1 brings the track back at the next boundary. FREEZE: who rests rests on. A solo: nothing comes in by itself. A
    # section of the pilot's refuses the IN: the rest is kept, asked again. OUTRO: who rests is out for good
    def resting(**cfg):
        core, fm = band(7, acqua=0.0, riposo=1.0, respiro=1.0, **cfg)
        fm.feed("key", 7)
        while 7 not in fm.rest:
            fm.bar_line()
        fm.run(1)
        return core, fm
    core, fm = resting()
    fm.feed("toccata", 7)
    fm.run(P * 2)
    check(7 not in core.orto and fm.woke and fm.woke[0][1] == 7 and fm.state[7] == M.TS_IN and 7 not in fm.rest,
          "a hand writes on a track that rests: the garden leaves it, nobody keeps its rest - the FM-1 brings it back at the next boundary (%s)" % fm.woke)
    core, fm = resting()
    fm.feed("key", M.R_GELA)
    n = len(fm.moves)
    fm.run(P * 8)
    check(7 in fm.rest and not fm.woke and not fm.moves[n:] and len([1 for b, tl in fm.kept if 7 in tl]) >= 8,
          "FREEZE while the lead rests: nothing moves, and it rests on - still told so every phrase")
    fm.feed("key", M.R_GELA)
    for _ in range(P * 12):
        fm.bar_line()
        if fm.state[7] == M.TS_IN:
            break
    check(fm.state[7] == M.TS_IN and not fm.woke and any(m[1:3] == (M.MV_IN, 7) for m in fm.moves[n:]),
          "FREEZE off: its rest goes on from where it stood, then the garden wakes it (bar %d)" % fm.bar)
    core, fm = resting()
    fm.solo = True
    fm.silent[5] = True                                                  # the hands: the kick in solo - the bass (in) is not heard
    n = len(fm.moves)
    fm.run(P * 8)
    st7 = [d for d in core.status()["tracks"] if d["t"] == 7][0]
    check(7 in fm.rest and not fm.woke and not [m for m in fm.moves[n:] if m[1] == M.MV_IN] and st7.get("wait") == "solo",
          "a solo of the player's while the lead rests: the garden brings nothing in - the rest is kept, the page says why (%s)" % st7.get("wait"))
    fm.solo = False
    fm.silent[5] = False
    b0 = fm.bar
    for _ in range(P * 3):
        fm.bar_line()
        if fm.state[7] == M.TS_IN:
            break
    check(fm.state[7] == M.TS_IN and fm.bar - b0 <= P + 1 and not fm.woke and [m for m in fm.moves[n:] if m[1:3] == (M.MV_IN, 7)],
          "the solo off: it wakes at the next boundary, by the garden's IN (%d bars later)" % (fm.bar - b0))
    core, fm = resting()
    fm.refuse.add((M.MV_IN, 7))                                          # the pilot's section keeps the melodic out
    n = len(fm.moves)
    fm.run(P * 8)
    tried = [m for m in fm.moves[n:] if m[1:3] == (M.MV_IN, 7)]
    check(len(tried) >= 3 and 7 in fm.rest and not fm.woke and core.orto[7]["riposo"] is not None,
          "a section of the pilot's refuses its IN: asked again every phrase, and the rest is kept meanwhile (%d times asked)" % len(tried))
    fm.refuse.clear()
    fm.run(P * 2)
    check(fm.state[7] == M.TS_IN and not fm.woke and core.orto[7]["voice"] is not None, "... the section over: it comes in, the garden's own IN")
    core, fm = resting(fine_frasi=3)
    fm.feed("key", M.R_FINE)
    n = len(fm.moves)
    fm.run(P * 6)
    outs = [m for m in fm.moves[n:] if m[1:3] == (M.MV_OUT, 7)]
    check(len(outs) == 1 and outs[0][0] % P == P - 1 and 7 not in fm.rest and fm.state[7] == M.TS_OUT and not fm.woke and core.orto[7]["riposo"] is None,
          "OUTRO while the lead rests: an OUT for it - out for good, the FM-1 does not bring it back when nobody keeps its rest (%s)" % outs)

    # ---- a rest the FM-1 refuses: the voice lives on; AUTO off: nobody ends, who rests wakes as it was
    core, fm = band(7, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.refuse.add((M.MV_RIPOSO, 7))
    fm.feed("key", 7)
    fm.run(P * 12)
    asked_rest = [b for b, kind, a, _ in fm.moves if kind == M.MV_RIPOSO]
    check(len(asked_rest) >= 2 and 7 not in fm.rest and fm.state[7] == M.TS_IN and core.orto[7]["voice"] is not None and
          min(b2 - b1 for b1, b2 in zip(asked_rest, asked_rest[1:])) >= 2 * P,
          "a RIPOSO refused: the voice lives on and blooms again - asked again some phrases later, not at every boundary (%s)" % asked_rest[:4])
    core, fm = band(7, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.feed("key", 7)
    while 7 not in fm.rest:
        fm.bar_line()
    fm.feed("key", M.R_AUTOSEMINA)
    pat = fm.pat[7]
    n = len(fm.moves)
    fm.run(P * 14)
    check(fm.state[7] == M.TS_IN and fm.pat[7] == pat and [m[1:] for m in fm.moves[n:]] == [(M.MV_IN, 7, pat)] and core.orto[7]["voice"]["how"] == "ritorno",
          "AUTO off while the lead rests: it wakes as it was, and stays (%s)" % [m[1:] for m in fm.moves[n:]])

    # ---- the climate: no rests, no growth; an FM-1 of 0.44: none of it at all
    core, fm = band(7, acqua=0.0, riposo=0.0, respiro=1.0)
    for t in (2, 7, 9):
        fm.feed("key", t)
    fm.run(P * 30)
    check(not [m for m in fm.moves if m[1] == M.MV_RIPOSO] and fm.vig and all(low(v[t]) == 8 or v[t] >> 4 == 1 for b, v in fm.vig for t in (2, 7, 9) if v[t] != KEEP),
          "\"riposo\" 0: nobody rests - a child takes the place at once; it still withers and is born small (%d orders)" % len(fm.vig))
    core, fm = band(7, acqua=0.0, riposo=1.0, respiro=0.0)
    for t in (2, 7, 9):
        fm.feed("key", t)
    fm.run(P * 30)
    check([m for m in fm.moves if m[1] == M.MV_RIPOSO] and not fm.vig, "\"respiro\" 0: they rest, and come in and go whole - no VIGORE at all")
    core.handle("cmd", {"cmd": "clima", "riposo": 0.2, "respiro": 0.6, "acqua": 2, "vento": "x"})
    check(core.cfg["riposo"] == 0.2 and core.cfg["respiro"] == 0.6 and core.cfg["acqua"] == 1.0 and core.cfg["vento"] == 0.3,
          "the climate played from the page: taken at once, each within 0..1, what is no number left (%s)" % {k: core.cfg[k] for k in M.CLIMATE})
    core, fm = band(7, version=3, acqua=0.0, riposo=1.0, respiro=1.0)
    for t in (2, 7, 9):
        fm.feed("key", t)
    fm.run(P * 30)
    check(not fm.vig and not [m for m in fm.moves if m[1] in (M.MV_RIPOSO, M.MV_PROPONI)] and any(m[1] == M.MV_SWAP for m in fm.moves) and core.status()["vita"] is False,
          "an FM-1 of 0.44: no RIPOSO, no VIGORE - the garden as 0.44's, with its manners")
    core = new_core(seed=2)
    fm = FakeFM1(core, P=P, version=3)
    core.handle("hello")
    fm.run(2)
    fm.feed("key", 2)
    fm.run(P * 3)
    check(not fm.moves and core.orto[2]["wait"] == "humus", "... and on an empty track with an empty humus it waits: no PROPONI there")

    # ---- OUTRO: the ones that go next wither first
    core, fm = band(7, acqua=1.0, riposo=0.0, respiro=1.0, fine_frasi=3)
    for t in (2, 7, 9, 0):
        fm.feed("key", t)
    fm.run(P * 2)
    fm.vig = []
    fm.feed("key", M.R_FINE)
    b0 = fm.bar
    fm.run(P * 5)
    outs = [(b, a) for b, kind, a, _ in fm.moves if kind == M.MV_OUT and b > b0]
    wv = {b: v for b, v in fm.vig}
    check([a for _, a in outs] == [7, 2, 0, 9] and all(low(wv[b - P][a]) == 8 and wv[b - P][a] != KEEP for b, a in outs[2:] if a != 0),
          "OUTRO in three phrases: the lead and the hat, the kick, the pad last - the pad withers in the phrase before it goes (%s)" % outs)


def t_fine_sentita():
    """0.45.1 - a correction from HUMUS's author, measured on 0.45.0 with all eleven tracks in the garden, and what it
    needed to live with the pilot: THE END THAT WAS HEARD COMING HAPPENS. In 0.45.0 the ones that came in were counted
    first at a boundary: a voice that had withered along its last phrase found the boundary full, did not go, came up
    to its full voice along the next phrase and withered again (37 % of the withered voices with eleven tracks). Now a
    voice that withers goes at the boundary after, always; an end is booked only if that boundary has room after what
    is promised to it; what the FM-1 refuses to bring in (a section of the pilot's) is promised to nobody and takes
    nobody's place; and nothing can put a voice's end off for ever"""
    P = 4
    CURVED = (2, 3, 4, 7, 8, 9, 10)                                      # the hats, the perc, the lead, the chords, the pad, the arp
    RESTING = (7, 8, 10)                                                 # the flowers: the lead, the chords, the arp - they always rest

    def band(seed, only=None, **cfg):
        core = new_core(seed=seed, **cfg)
        fm = FakeFM1(core, P=P, version=4, energy=50)
        core.handle("hello")
        parts = {0: raw_pattern({0, 4, 8, 12}, note=36), 1: raw_pattern({4, 12}, note=38), 2: raw_pattern({2, 6, 10, 14, 3, 11}, note=42, vel=90),
                 3: raw_pattern({1, 5, 7, 11, 13}, note=45, vel=80), 4: raw_pattern({2, 10, 15}, note=46, vel=95),
                 5: raw_pattern({0, 3, 8, 11}, chords={0: [33], 3: [33], 8: [36], 11: [40]}), 6: raw_pattern({0, 6, 10}, chords={0: [28], 6: [28], 10: [31]}),
                 7: raw_pattern({0, 2, 5, 8, 10, 13}, chords={0: [69], 2: [72], 5: [76], 8: [69], 10: [74], 13: [72]}),
                 8: raw_pattern({0, 6, 12}, chords={0: [57, 60, 64], 6: [55, 59, 62], 12: [53, 57, 60]}),
                 9: raw_pattern({0, 8}, chords={0: [57, 60, 64], 8: [55, 59, 62]}, long={0: 108, 8: 108}),
                 10: raw_pattern({0, 3, 6, 9, 12, 15}, chords={0: [81], 3: [84], 6: [88], 9: [81], 12: [86], 15: [84]})}
        for t, data in parts.items():
            fm.write(t, 0, data, play=True)
        fm.run(6)
        for t in (only or parts):
            fm.feed("key", t)
        return core, fm

    def watch(core, fm, phrases, each=None):
        """run, and look: the bars of each track's wither orders, the ones that withered in vain (the boundary after,
        the track still plays the same pattern), the garden's moves at each boundary, each track's ends"""
        low = core._vig(-core._depth())
        snap, start = {}, fm.bar
        for _ in range(phrases * P):
            fm.bar_line()
            if each:
                each(fm)
            snap[fm.bar] = (list(fm.pat), list(fm.state))
        withers, vain = [], []
        for b, orders in fm.vig:
            if b <= start or b % P != P - 1 or b + P + 1 not in snap:
                continue
            for t in range(12):
                if orders[t] == low and snap[b][1][t] == M.TS_IN:
                    withers.append((b, t))
                    if snap[b + P + 1][1][t] == M.TS_IN and snap[b + P + 1][0][t] == snap[b][0][t]:
                        vain.append((b, t))
        moves = Counter(b for b, kind, a, _ in fm.moves if b > start and kind in (M.MV_IN, M.MV_SWAP, M.MV_RIPOSO))
        ends = Counter()
        for b in sorted(snap):
            if b - 1 in snap and b % P == 0:
                for t in range(12):
                    if snap[b - 1][1][t] == M.TS_IN and (snap[b][1][t] != M.TS_IN or snap[b][0][t] != snap[b - 1][0][t]):
                        ends[t] += 1
        return withers, vain, moves, ends

    # ---- eleven tracks, a hundred phrases, three evenings: every voice that withers goes
    tot_w, tot_v, most, least, longest = 0, [], 0, 99, 0
    for seed in (1, 2, 3):
        core, fm = band(seed)
        fm.run(P * 3)                                                    # (the taps' own boundary: everybody's first child, asked for)
        last_end = {t: fm.bar for t in CURVED}
        gap = [0]

        def each(fm, last_end=last_end, gap=gap, before={}):
            if fm.bar % P == 0:
                for t in CURVED:
                    was = before.get(t)
                    if was is not None and was[1] == M.TS_IN and (fm.state[t] != M.TS_IN or fm.pat[t] != was[0]):
                        last_end[t] = fm.bar
                    if fm.state[t] == M.TS_IN:
                        gap[0] = max(gap[0], (fm.bar - last_end[t]) // P)
                    else:
                        last_end[t] = fm.bar                             # (it rests: its next life starts when it wakes)
            for t in CURVED:
                before[t] = (fm.pat[t], fm.state[t])
        withers, vain, moves, ends = watch(core, fm, 100, each)
        tot_w += len(withers)
        tot_v += vain
        most = max(most, max(moves.values()))
        least = min(least, min(ends[t] for t in CURVED))
        longest = max(longest, gap[0])
        check(not fm.woke and not any("did not come in three times" in ln for ln in fm.log), "(seed %d: no rest ended by the FM-1 itself, no child let go)" % seed)
    check(tot_w >= 150 and not tot_v,
          "eleven tracks in the garden, three evenings of a hundred phrases: %d times a voice withered along its last phrase, and every "
          "time it went at the boundary after - a rest, or its child in its place (in vain: %s)" % (tot_w, tot_v[:4]))
    check(most <= 2, "... and never more than two of the garden's moves at a boundary (%d)" % most)
    check(least >= 4 and longest <= 16, "nobody is forgotten: every voice that withers ended at least %d times in a hundred phrases, and none played more than "
          "%d phrases without its end" % (least, longest))

    # ---- "respiro" 0: nothing is heard going down, and the voices that go out to rest are booked all the same - else they
    # wait behind the ones that come in (0.45.0, an hour of eleven tracks: a lead played 42 phrases on; 0.45c as it came: 64)
    worst, fewest = 0, 99
    for seed in (1, 2):
        core, fm = band(seed, respiro=0.0)
        fm.run(P * 3)
        since = {t: fm.bar for t in RESTING}
        gap, was, n_end = [0], {}, Counter()

        def each0(fm, since=since, gap=gap, was=was, n_end=n_end):
            if fm.bar % P == 0:
                for t in RESTING:
                    w = was.get(t)
                    if w is not None and w[1] == M.TS_IN and (fm.state[t] != M.TS_IN or fm.pat[t] != w[0]):
                        since[t] = fm.bar
                        n_end[t] += 1
                    if fm.state[t] == M.TS_IN:
                        gap[0] = max(gap[0], (fm.bar - since[t]) // P)
                    else:
                        since[t] = fm.bar
            for t in RESTING:
                was[t] = (fm.pat[t], fm.state[t])
        withers, vain, moves, ends = watch(core, fm, 100, each0)
        worst = max(worst, gap[0])
        fewest = min(fewest, min(n_end[t] for t in RESTING))
        check(not withers and max(moves.values()) <= 2 and not fm.woke,
              "(seed %d, \"respiro\" 0: no voice is ordered down, never more than two moves at a boundary, no rest ended by the FM-1)" % seed)
    check(worst <= 16 and fewest >= 4,
          "\"respiro\" 0, eleven tracks: the voices that rest still get their end - none played more than %d phrases without it, each "
          "ended at least %d times in a hundred phrases" % (worst, fewest))

    # ---- a section of the pilot's keeps the melodic parts out while two of them rest: the FM-1 refuses their IN. They are
    # asked again every phrase, take nobody's place, are promised to nobody: the drums' voices go on ending, the kick's
    # and the bass's children go on coming
    MEL = (7, 8, 9, 10)

    def section(seed, **cfg):
        core, fm = band(seed, **cfg)
        fm.run(P * 3)
        while len([t for t in MEL if t in fm.rest and core.orto[t]["riposo"] is not None]) < 2 or fm.bar % P != 1:
            fm.bar_line()
            if fm.bar > P * 80:
                break
        for t in MEL:                                                    # the section: the melodic parts out, the garden's INs refused
            if fm.state[t] == M.TS_IN:
                fm.state[t] = M.TS_OUT
            fm.refuse |= {(M.MV_IN, t), (M.MV_SWAP, t)}
        return core, fm
    core, fm = section(2, acqua=0.0)
    resting = sorted(t for t in MEL if t in fm.rest)
    n = len(fm.moves)
    withers, vain, moves, ends = watch(core, fm, 16)
    asked = Counter(a for b, kind, a, _ in fm.moves[n:] if kind == M.MV_IN and a in resting)
    drums, ground = sum(ends[t] for t in (2, 3, 4)), sum(ends[t] for t in (0, 1, 5, 6))
    counted = Counter(b for b, kind, a, _ in fm.moves[n:] if kind in (M.MV_IN, M.MV_SWAP, M.MV_RIPOSO) and a not in MEL)
    waits = {d["t"]: d.get("wait") for d in core.status()["tracks"]}
    check(all(waits.get(t) == "sezione" for t in resting), "... and the page says why they do not wake: the FM-1 does not let them in (%s)" % [waits.get(t) for t in resting])
    check(len(resting) >= 2 and all(asked[t] >= 12 for t in resting) and set(resting) <= fm.rest and not fm.woke,
          "a section keeps the melodic parts out, %d of them at rest: the garden asks for each every phrase, the FM-1 says no, their rest is kept "
          "(asked %s times)" % (len(resting), sorted(asked.values())))
    check(drums >= 8 and not vain and ground >= 3,
          "... and meanwhile the drums' voices go on ending (%d ends in sixteen phrases, none in vain) and the kick's, the snare's, the basses' "
          "children go on coming (%d): what is refused takes nobody's place and nobody waits for it" % (drums, ground))
    check(max(counted.values()) <= 2, "... two moves a boundary, as ever (%d)" % max(counted.values()))
    for t in MEL:
        fm.refuse -= {(M.MV_IN, t), (M.MV_SWAP, t)}
        if t not in fm.rest:
            fm.state[t] = M.TS_IN                                        # the section over: the pilot brings the group back
    fm.run(P * 2)
    check(all(fm.state[t] == M.TS_IN or core.orto[t]["riposo"]["frasi"] < core.orto[t]["riposo"]["per"] for t in resting) and not fm.woke,
          "the section over: the ones whose rest had ended come in at the next boundary, by the garden's own IN")

    # ---- nothing puts a voice's end off for ever: a mind that did not know what the FM-1 refuses would go on promising
    # the boundary to the two that cannot come (as the correction did when it came) - a voice put off RINVII_MAX times is
    # booked all the same
    def blind(limit):
        keep = M.RINVII_MAX
        M.RINVII_MAX = limit
        try:
            core, fm = section(2, acqua=0.0)
            core._held = lambda t: False
            withers, vain, moves, ends = watch(core, fm, 16)
        finally:
            M.RINVII_MAX = keep
        return sum(ends[t] for t in (2, 3, 4)), vain
    stuck, _ = blind(99)
    freed, vain = blind(M.RINVII_MAX)
    check(stuck <= 1 and freed >= 4 and not vain,
          "a mind blind to the refusals, and no limit: the drums' voices stand still under the section (%d ends in sixteen phrases); with the "
          "limit they end all the same (%d), and none in vain" % (stuck, freed))

    # ---- a rest the FM-1 refuses: the voice comes up again along a phrase, plays one whole, and only then withers again
    core, fm = band(4, only=(7,), acqua=0.0, riposo=1.0, respiro=1.0)     # (the lead alone: its boundary always has room)
    fm.refuse.add((M.MV_RIPOSO, 7))
    while not any(m[1:3] == (M.MV_RIPOSO, 7) for m in fm.moves):
        fm.bar_line()
    b0 = [m[0] for m in fm.moves if m[1:3] == (M.MV_RIPOSO, 7)][0]
    fm.refuse.discard((M.MV_RIPOSO, 7))
    low = core._vig(-core._depth())
    fm.run(P * 6)
    again = [b for b, o in fm.vig if b > b0 and o[7] == low]
    check(bool(again) and again[0] - b0 == 2 * P,
          "the lead's rest refused by the FM-1: a phrase to come up again, a whole one, and only then it withers again (the order %s bars "
          "later; in 0.45.0: %d)" % ((again[0] - b0) if again else None, P))

    # ---- a booked end is not turned away. The FM-1 refuses a voice's child once (its queue was full, a launch waited on
    # the track): at the next boundary that child and the two ends booked for that boundary all go - three moves, for
    # once, rather than a voice that withers and stays
    core, fm = band(1, acqua=0.0)
    fm.run(P * 3)
    late_one = None
    while late_one is None and fm.bar < P * 60:
        fm.bar_line()
        if fm.bar % P == P - 1:                                          # (the last bar is dealt with: whose child is booked for the boundary?)
            late_one = next((t for t in sorted(core.orto) if core.orto[t]["voice"] is not None and core.orto[t]["child"] is not None
                             and core.orto[t]["voice"].get("fine") == core.phrase_no + 1 and not core.orto[t]["voice"]["riposa"]
                             and fm.state[t] == M.TS_IN), None)
    b0, n = fm.bar, len(fm.moves)
    fm.refuse.add((M.MV_SWAP, late_one))

    def once(fm, b0=b0, t=late_one):
        if fm.bar == b0 + P + 1:
            fm.refuse.discard((M.MV_SWAP, t))                            # (refused at one boundary only)
    withers, vain, moves, ends = watch(core, fm, 4, once)
    at = Counter(b for b, kind, a, _ in fm.moves[n:] if kind in (M.MV_IN, M.MV_SWAP, M.MV_RIPOSO))
    swaps = [b for b, kind, a, _ in fm.moves[n:] if kind == M.MV_SWAP and a == late_one]
    check(late_one is not None and swaps[:2] == [b0 + P, b0 + 2 * P] and at[b0 + 2 * P] == 3 and not vain,
          "the FM-1 refuses a booked child once: asked again at the next boundary, with the two ends booked for that one - three moves "
          "(%d), and nobody withers in vain (%s)" % (at[b0 + 2 * P], vain))

    # ---- an end that went by while the hands kept the track out: back in, the voice blooms again - it is not sent to rest
    core, fm = band(5, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.run(P * 3)
    low = core._vig(-core._depth())
    while not (fm.vig and fm.vig[-1][0] == fm.bar and fm.vig[-1][1][7] == low and fm.state[7] == M.TS_IN):
        fm.bar_line()
    fm.bar_line(); fm.bar_line()                                         # its last phrase: the hands take the lead out ...
    fm.state[7] = M.TS_OUT
    fm.run(P * 3)
    n = len(fm.moves)
    fm.state[7] = M.TS_IN                                                # ... and bring it back three phrases later
    b1 = fm.bar
    fm.run(P * 2)
    sent = [m for m in fm.moves[n:] if m[1:3] == (M.MV_RIPOSO, 7)]
    check(not sent and fm.state[7] == M.TS_IN and core.orto[7]["voice"] is not None,
          "the lead withers, the hands take it out in that phrase and bring it back three phrases later: it is not sent to rest at the next "
          "boundary - its end went by, it blooms again (%s)" % sent)
    fm.run(P * 4)
    later = [m[0] for m in fm.moves[n:] if m[1:3] == (M.MV_RIPOSO, 7)]
    check(later and later[0] - b1 >= 3 * P - 1, "... and ends in its own time, a few phrases later (%s bars after)" % ((later[0] - b1) if later else None))

    # ---- ... but an end that is still to come is not taken back: another track's solo silences the lead for a bar of its
    # last phrase (it goes on withering, unheard) - at the boundary it goes, as it was heard to
    core, fm = band(5, acqua=0.0, riposo=1.0, respiro=1.0)
    fm.run(P * 3)
    low = core._vig(-core._depth())
    while not (fm.vig and fm.vig[-1][0] == fm.bar and fm.vig[-1][1][7] == low and fm.state[7] == M.TS_IN):
        fm.bar_line()
    b1, n = fm.bar, len(fm.moves)
    fm.bar_line()
    fm.silent[7] = True
    fm.bar_line()
    fm.silent[7] = False
    fm.run(P)
    sent = [m[0] for m in fm.moves[n:] if m[1:3] == (M.MV_RIPOSO, 7)]
    check(sent == [b1 + P] and fm.state[7] == M.TS_OUT,
          "the lead withers and a solo silences it for a bar of that phrase: its end still comes at the boundary (RIPOSO asked in bar "
          "%s, the wither order was in bar %d)" % (sent, b1))

    # ---- a ground voice from which nothing can be born (the kick, an empty humus) is promised to no boundary: the others'
    # ends are booked two a boundary as ever (the limit off: only the room counts here)
    def stuck_kick(seed):
        keep = M.RINVII_MAX
        M.RINVII_MAX = 99
        try:
            core, fm = band(seed, acqua=0.0)
            fm.run(P * 3)                                                # (everybody's first child is born: the kick has a voice, and a life)
            make = core._prepare

            def no_child(t):
                if t == 0:
                    core.orto[0]["wait"] = "humus"                       # (what _prepare leaves when nothing can be born)
                    return
                make(t)
            core._prepare = no_child
            core.orto[0]["child"] = None
            over = [0]

            def each(fm, core=core, over=over):
                v = core.orto[0]["voice"]
                if fm.bar % P == P - 1 and v is not None and v["age"] >= v["vita"] - 1:
                    over[0] += 1                                         # (a phrase at whose end the kick was overdue, with no child)
            withers, vain, moves, ends = watch(core, fm, 40, each)
        finally:
            M.RINVII_MAX = keep
        two = sum(1 for b in {b for b, _ in withers} if sum(1 for bb, _ in withers if bb == b) == 2)
        return two, len(withers), vain, core.orto[0]["child"], over[0]
    two, n_w, vain, kid, over = stuck_kick(1)
    check(kid is None and over >= 30 and two >= 4 and n_w >= 24 and not vain,
          "the kick has no child to come and is overdue for %d phrases: it is promised to no boundary - two voices wither together for %d "
          "of them, %d withers in all (counted as promised: never two, 19 in all), none in vain" % (over, two, n_w))

    # ---- from nothing, on an FM-1 that put the proposal in the empty track's own pattern (the real one never does): the
    # voice is born when it plays - not at the first TRACCE after the answer, which left the track waiting for ever
    core = new_core(seed=2, acqua=0.5)
    fm = FakeFM1(core, P=P, version=4, energy=100)
    fm.prop_here = True
    core.handle("hello")
    fm.run(2)
    for t in (0, 2, 5, 8):
        fm.feed("key", t)
    fm.run(P * 6)
    check(all(fm.state[t] == M.TS_IN and core.orto[t]["voice"] is not None for t in (0, 2, 5, 8)) and not fm.prop,
          "four empty tracks, the journey's proposals written in their own patterns: all four come in and play (%s)" % [fm.state[t] for t in (0, 2, 5, 8)])


def band11(seed, P=4, version=5, only=None, mine=None, **cfg):
    """eleven tracks that play, all given to the garden (only: those), on a pretend FM-1. mine: {track: [patterns]} that
    the player wrote besides the one playing (never the garden's)"""
    core = new_core(seed=seed, **cfg)
    fm = FakeFM1(core, P=P, version=version, energy=50)
    core.handle("hello")
    parts = {0: raw_pattern({0, 4, 8, 12}, note=36), 1: raw_pattern({4, 12}, note=38), 2: raw_pattern({2, 6, 10, 14, 3, 11}, note=42, vel=90),
             3: raw_pattern({1, 5, 7, 11, 13}, note=45, vel=80), 4: raw_pattern({2, 10, 15}, note=46, vel=95),
             5: raw_pattern({0, 3, 8, 11}, chords={0: [33], 3: [33], 8: [36], 11: [40]}), 6: raw_pattern({0, 6, 10}, chords={0: [28], 6: [28], 10: [31]}),
             7: raw_pattern({0, 2, 5, 8, 10, 13}, chords={0: [69], 2: [72], 5: [76], 8: [69], 10: [74], 13: [72]}),
             8: raw_pattern({0, 6, 12}, chords={0: [57, 60, 64], 6: [55, 59, 62], 12: [53, 57, 60]}),
             9: raw_pattern({0, 8}, chords={0: [57, 60, 64], 8: [55, 59, 62]}, long={0: 108, 8: 108}),
             10: raw_pattern({0, 3, 6, 9, 12, 15}, chords={0: [81], 3: [84], 6: [88], 9: [81], 12: [86], 15: [84]})}
    for t, data in parts.items():
        fm.write(t, 0, data, play=True)
    for t, pats in (mine or {}).items():
        for k, p in enumerate(pats):
            fm.write(t, p, raw_pattern({(3 * k + p) % 16, (5 * k + 7) % 16}, note=40 + t))
    fm.run(6)
    for t in (only or parts):
        fm.feed("key", t)
    return core, fm


def t_memoria():
    """0.46, THE JOURNEY'S MEMORY (an FM-1 of 0.46: protocol 5). A project holds eight patterns a track: until 0.45 a
    track that was full got nothing new - the garden stopped inventing at its seventh birth. Now a sowing says how many
    phrases of the journey stay whole ("memoria"), the FM-1 gives the new pattern the place of the garden's own heard
    longest ago - never one of those phrases', never the player's, never one a scene plays - and its trail forgets the
    phrases up to the last that heard it: the garden goes on, and every phrase the trail has is still what was heard"""
    P = 4
    # ---- the settings
    c = M.load_config([])
    check(c["memoria"] == 0.5 and c["ricicla"] == 0 and "memoria" in M.CLIMATE, "the journey's memory: a setting of the climate, 0.5 as it comes (%s)" % c["memoria"])
    check(M.load_config([{"ricicla": 0}])["memoria"] == 1.0 and M.load_config([{"ricicla": 1}])["memoria"] == 0.5
          and M.load_config([{"ricicla": 0, "memoria": 0.3}])["memoria"] == 0.3 and M.load_config([{"memoria": 7}])["memoria"] == 1.0,
          "settings of 0.44-0.45 that said \"never over what played\" (ricicla 0) still say so: memoria 1; those that say memoria: that")
    core = new_core(seed=1)
    keeps = []
    for m in (0.0, 0.01, 0.25, 0.5, 0.75, 0.99, 1.0):
        core.cfg["memoria"] = m
        keeps.append(core._keep())
    check(keeps == [0, 0, 16, 32, 48, 64, None], "memoria 0 .. 1: the last 0 .. 64 phrases stay whole, in twos; 1: all of them (%s)" % keeps)
    core.v5 = False
    core.cfg["memoria"], core.cfg["ricicla"] = 0.5, 0
    old0 = core._where()
    core.cfg["ricicla"] = 1
    old1 = core._where()
    core.v5 = True
    new5 = core._where()
    core.cfg["memoria"] = 1.0
    check((old0, old1, new5, core._where()) == ((0, None), (1, None), (1, 32), (0, None)),
          "what a sowing asks: an FM-1 before 0.46 - \"ricicla\" as it was, nothing said of the trail; of 0.46 - the phrases that stay "
          "whole, or (memoria 1) nothing over what played (%s)" % ((old0, old1, new5, core._where()),))

    # ---- eleven tracks, a hundred and fifty phrases: the garden goes on inventing to the end, and the trail stays true
    core, fm = band11(3)
    seen = []
    for ph in range(150):
        fm.run(P)
        seen.append(fm.true_trail())
    per = Counter(t for t, p, b in fm.sown)
    last = {t: max(b for tt, p, b in fm.sown if tt == t) // P for t in per}
    fast = [t for t in (2, 3, 4, 7, 10)]
    check(all(per[t] >= 12 for t in fast) and all(last[t] >= 130 for t in fast),
          "an FM-1 of 0.46, memoria 0.5: the hats, the percussion, the lead and the arpeggio get more new patterns than a track holds "
          "(%s), the last ones at the end of the evening (phrase %s of 150)" % ([per[t] for t in fast], [last[t] for t in fast]))
    check(fm.asked_keep == 32 and len(fm.cuts) >= 30 and all(back is None or back >= 32 for b, t, p, back, left in fm.cuts),
          "every sowing asks for 32 phrases; %d times a pattern of the garden's own gave its place - never one heard in the last 32 "
          "phrases (the nearest: %s)" % (len(fm.cuts), min([back for b, t, p, back, left in fm.cuts if back is not None] or [None])))
    check(all(seen) and len(fm.trail) >= 32,
          "... and at every boundary every phrase of the trail was still what had been heard: no phrase with a newer pattern in it "
          "(the trail at the end: %d phrases)" % len(fm.trail))
    st = core.status()
    check(st["memoria"] == {"fm1": True, "frasi": 32, "scia": min(127, len(fm.trail)), "riciclati": len(fm.cuts)} and st["clima"]["memoria"] == 0.5,
          "the page is told: the FM-1 does it, 32 phrases stay whole, how many its trail holds, how many of its own the garden "
          "replaced (%s)" % st["memoria"])
    said = [ln for ln in fm.log if "in the place of one of the garden's own" in ln]
    check(len(said) == len(fm.cuts) and "last heard" in said[0], "... and the log says each one (%s)" % said[:1])
    mine = [t for t, p, b in fm.sown if p == 0]
    check(not mine and not any("woken by hand" in ln for ln in fm.log), "the players' own patterns (P1 of every track) were never written over")
    core.handle("cmd", {"cmd": "set_nuovo"})
    check(core.status()["memoria"]["riciclati"] == 0, "a new set: the count starts again")

    # ---- memoria 1: nothing that played is written over - a full track gets back what it has, as until 0.45
    core, fm = band11(3, memoria=1.0)
    fm.run(P * 150)
    per = Counter(t for t, p, b in fm.sown)
    check(max(per.values()) <= 7 and not fm.cuts and fm.asked_keep is None and len(fm.trail) == 128 and fm.true_trail()
          and any("comes back" in ln for ln in fm.log),
          "memoria 1: seven new patterns a track at most (%d), none over one that played; then what the track has comes back, and "
          "the trail is whole (%d phrases)" % (max(per.values()), len(fm.trail)))
    check(core.status()["memoria"]["frasi"] is None, "... the page: all of the journey stays whole")

    # ---- memoria 0: nothing need stay - the one heard longest ago all the same, and the trail forgets up to it
    core, fm = band11(3, only=(2,), memoria=0.0, acqua=0.0, riposo=0.0)
    ok = []
    for ph in range(80):
        fm.run(P)
        ok.append(fm.true_trail())
    backs = [back for b, t, p, back, left in fm.cuts if back is not None]
    check(len(fm.cuts) >= 10 and all(ok) and min(backs) >= 5,
          "memoria 0, the hat alone with the shortest life: %d patterns replaced, each the one heard longest ago (never nearer than "
          "%d phrases: the others were nearer), and the trail true all along" % (len(fm.cuts), min(backs)))

    # ---- the memory holds: a track with three places of the garden's and 64 phrases to keep - no room, what it has comes back
    core, fm = band11(3, only=(2,), mine={2: [1, 2, 3, 4]}, memoria=0.99, acqua=0.0, riposo=0.0)
    fm.run(P * 80)
    slots = sorted({p for t, p, b in fm.sown})
    check(slots == [5, 6, 7] and fm.asked_keep == 64 and fm.no_room and any("comes back" in ln for ln in fm.log)
          and all(back is None or back >= 64 for b, t, p, back, left in fm.cuts) and fm.true_trail(),
          "the player wrote five of the hat's eight: the garden has three places (%s). 64 phrases to keep: a sowing finds no room "
          "(%d times) and what the track has comes back - never the player's five, never one of the last 64 phrases'"
          % ([q + 1 for q in slots], len(fm.no_room)))

    # ---- a scene holds a pattern: it is never the one that gives its place
    core, fm = band11(5, only=(2,), memoria=0.0, acqua=0.0, riposo=0.0)
    fm.run(P * 30)
    held = sorted(fm.made[2] - {fm.pat[2]})[:2]
    for p in held:
        fm.scenes.add((2, p))
    n0 = len(fm.cuts)
    fm.run(P * 60)
    gone = {p for b, t, p, back, left in fm.cuts[n0:]}
    check(len(fm.cuts) - n0 >= 6 and not (gone & set(held)),
          "two of the hat's patterns are in a scene of the project: in sixty phrases %d others gave their place, never those two (%s)"
          % (len(fm.cuts) - n0, [p + 1 for p in held]))

    # ---- an FM-1 of 0.45 (protocol 4): no memory to keep - nothing over what played, unless "ricicla" says so (as it was)
    core, fm = band11(3, version=4)
    fm.run(P * 100)
    per = Counter(t for t, p, b in fm.sown)
    check(max(per.values()) <= 7 and fm.asked_keep is None and core.status()["memoria"]["fm1"] is False,
          "an FM-1 of 0.45: memoria is not for it - seven patterns a track at most (%d), and the page says the FM-1 cannot (%s)"
          % (max(per.values()), core.status()["memoria"]))
    core, fm = band11(3, version=4, ricicla=1)
    fm.run(P * 100)
    check(max(Counter(t for t, p, b in fm.sown).values()) > 7 and fm.asked_keep is None,
          "... with \"ricicla\" 1 in giardino.json it writes over the oldest of its own, as 0.44 did (its trail is not told)")

    # ---- the page's slider, and the choice of 0.44's page
    core, fm = band11(3)
    core.handle("cmd", {"cmd": "clima", "memoria": 0.25})
    a = (core.cfg["memoria"], core._keep())
    core.handle("cmd", {"cmd": "ricicla", "on": False})
    b = (core.cfg["memoria"], core._keep(), core.cfg["ricicla"])
    core.handle("cmd", {"cmd": "ricicla", "on": True})
    c2 = (core.cfg["memoria"], core._keep(), core.cfg["ricicla"])
    check(a == (0.25, 16) and b == (1.0, None, 0) and c2 == (0.5, 32, 1),
          "the slider: memoria 0.25 - 16 phrases; 0.44's \"non riciclare\": all of it; \"ricicla\": the usual 32 (%s %s %s)" % (a, b, c2))


def t_invecchiano():
    """0.46.1, THE OLD ONES ARE LEFT TO AGE. The memory gives a place up only for a pattern that none of its last phrases
    heard. 0.46.0, when the FM-1 had no place to give, brought back one of the two patterns heard longest ago - the very
    ones that were about to be old enough: a track whose voices live a few phrases (the water low, or the memory long)
    went round its seven for ever and got next to nothing new. Now what comes back is one that cannot give its place
    anyway (the player's own, one a scene holds) or one of the garden's two heard most recently; the older ones age,
    and the garden goes on inventing"""
    P = 4

    def evening(acqua, memoria, seed, phrases=200, old=False, scenes_at=None):
        """a hat alone in the garden for so many phrases -> what happened on it"""
        real = M.Giardino._may_return
        if old:
            M.Giardino._may_return = lambda self, t, cands, keep: cands   # (0.46.0: whatever the track has, longest ago first)
        try:
            core, fm = band11(seed, P=P, only=[2], acqua=acqua, memoria=memoria)
            full, heard, true = None, [], True
            for ph in range(phrases):
                fm.run(P)
                true = true and fm.true_trail()
                heard.append(fm.pat[2] if fm.state[2] == M.TS_IN else None)
                if full is None and len(fm.slots[2]) == 8:
                    full = ph
                if scenes_at is not None and ph == scenes_at:
                    fm.scenes |= {(2, q) for q in fm.made[2]}   # (SAVE THE SET: the scenes hold what the garden made)
            sown = [b // P for t, q, b in fm.sown if t == 2]
            return dict(core=core, fm=fm, full=full, heard=heard, true=true, sown=sown,
                        after=[x for x in sown if full is not None and x > full])
        finally:
            M.Giardino._may_return = real
    was = [evening(0.0, 0.5, seed, old=True) for seed in (1, 2)]
    now = [evening(0.0, 0.5, seed) for seed in (1, 2, 3)]
    check(all(len(e["after"]) <= 6 for e in was),
          "0.46.0, the water at 0 and the memory at 32 phrases: a hat that is full gets next to nothing new in 200 phrases (%s)" % [len(e["after"]) for e in was])
    check(all(len(e["after"]) >= 18 for e in now),
          "0.46.1: it goes on being written - a new pattern every eight phrases or so (%s in 200 phrases)" % [len(e["after"]) for e in now])
    check(all(e["true"] for e in now) and all(max(e["sown"]) >= 180 for e in now),
          "... to the end of the evening (the last one at phrase %s), and every phrase of the trail is still what was heard" % [max(e["sown"]) for e in now])
    check(all(e["fm"].wrote[2].get(0, 0) == 0 and 0 in e["heard"][e["full"]:] for e in now),
          "the player's own pattern is never written over, and it is one of those that come back (%s)" % [e["heard"][e["full"]:].count(0) for e in now])
    check(all(len(set(e["heard"][-40:]) - {None}) >= 6 for e in now),
          "... and the hat does not go round two patterns: six or more in its last forty phrases (%s)" % [len(set(e["heard"][-40:]) - {None}) for e in now])
    long_was = evening(0.0, 0.75, 1, old=True)
    long_now = [evening(0.0, 0.75, seed) for seed in (1, 2)]
    check(len(long_was["after"]) <= 2 and all(len(e["after"]) >= 10 for e in long_now) and all(e["true"] for e in long_now),
          "the memory at 48 phrases: 0.46.0 %d new patterns in 200 phrases, 0.46.1 %s - and the trail true" % (len(long_was["after"]), [len(e["after"]) for e in long_now]))
    same_was, same_now = evening(0.5, 0.5, 2, old=True), evening(0.5, 0.5, 2)
    check(len(same_now["after"]) >= 18 and len(same_was["after"]) >= 18,
          "the water as it comes: it worked, and it does (%d, %d)" % (len(same_was["after"]), len(same_now["after"])))
    all_now = evening(0.0, 1.0, 1)
    check(len(all_now["after"]) <= 1 and len(set(all_now["heard"][-40:]) - {None}) == 8,
          "the memory at \"all\": nothing is written over, and what the track has comes back in turn, all eight (%d; %d)"
          % (len(all_now["after"]), len(set(all_now["heard"][-40:]) - {None})))
    # the scenes of a saved set hold the garden's patterns: no place is ever given up - the mind sees it (a pattern long
    # silent and still not given up is held) and lets them all come back again
    held = evening(0.0, 0.5, 2, scenes_at=60)
    check(not [x for x in held["sown"] if x > 62] and len(held["core"].fissi) == 7,
          "a set saved at phrase 60 (its scenes hold what the garden made): nothing new is written after it, and the mind knows the "
          "seven are held (%s)" % len(held["core"].fissi))
    check(len(set(held["heard"][-40:]) - {None}) >= 7 and held["true"],
          "... so all of them come back in turn again (%d in the last forty phrases)" % len(set(held["heard"][-40:]) - {None}))
    # ---- the choice itself
    core = new_core(seed=4, memoria=0.5)
    core.gen, core.phrase_no = 1, 100
    key = lambda q: (1, 2, q)
    core.miei = {key(q) for q in (1, 2, 3, 4, 5, 6)}
    cands = [(70, 1), (75, 2), (80, 3), (85, 4), (90, 0), (95, 5), (99, 6)]          # (P1, index 0, is the player's)
    check(core._may_return(2, cands, 32) == [(90, 0), (99, 6)] and not core.fissi,
          "the player's own and the garden's most recent may come back; the older five are left to age (%s)" % core._may_return(2, cands, 32))
    check(core._may_return(2, [c for c in cands if c[1]], 32) == [(95, 5), (99, 6)], "none of the player's: the garden's two most recent")
    check(core._may_return(2, [(95, 5)], 32) == [] and core._may_return(2, [(90, 0), (95, 5)], 32) == [(90, 0)],
          "the last one that could grow old never comes back: alone, nothing does (the voice lives on); with one of the player's, that one")
    got = core._may_return(2, [(60, 1), (90, 0), (95, 5), (99, 6)], 32)
    check(key(1) in core.fissi and got == [(60, 1), (90, 0)],
          "one of the garden's silent for 40 phrases with a memory of 32, and the FM-1 gave no place: it is held - it comes back as the player's do (%s)" % got)
    core.fissi.clear()
    check(core._may_return(2, [(66, 1), (90, 0), (95, 5), (99, 6)], 32) == [(90, 0), (99, 6)] and not core.fissi,
          "... silent for 34: not yet (the FM-1 counts the trail's phrases, the mind its own - two of margin)")
    core2, fm2 = band11(7, only=[2], acqua=0.0, memoria=0.5)
    fm2.run(P * 60)
    said = [x for x in fm2.log if "T3:" in x and "waits for a place" in x]
    turns = [x for x in fm2.log if "T3:" in x and ("born in" in x or "is back" in x)]
    check(len(said) <= len(turns) + 1, "a voice that waits for a place says so once, not at every phrase (%d times, %d voices)" % (len(said), len(turns)))
    # what a hand changes, what the player keeps (TIENI) is the player's on the FM-1: not the garden's own any more
    core3, fm3 = band11(8, only=[2], acqua=0.0, memoria=0.5)
    fm3.run(P * 12)
    mine = sorted(q for g_, t, q in core3.miei if t == 2)
    check(mine and all(q in fm3.made[2] for q in mine), "the mind knows which patterns of the track it sowed (%s; the FM-1: %s)" % (mine, sorted(fm3.made[2])))
    for _ in range(40):                                         # (on to a phrase in which a voice the garden sowed plays)
        g3 = core3.orto[2]
        if g3["voice"] is not None and g3["voice"]["slot"] == fm3.pat[2] and (core3.gen, 2, fm3.pat[2]) in core3.miei and fm3.state[2] == M.TS_IN:
            break
        fm3.run(P)
    cur = fm3.pat[2]
    was_mine = (core3.gen, 2, cur) in core3.miei
    fm3.feed("cmd", dict(cmd="raccogli", traccia=3))
    check(was_mine and (core3.gen, 2, cur) not in core3.miei and cur not in fm3.made[2],
          "RACCOGLI on a voice of the garden's: its place is the player's from now, for the mind as for the FM-1 (P%d)" % (cur + 1))
    core3.miei.add((core3.gen, 2, fm3.pat[2]))
    fm3.feed("toccata", 2)
    check((core3.gen, 2, fm3.pat[2]) not in core3.miei, "a hand changed what plays: that pattern is the player's too")
    fm3.gen = 2
    fm3.sent_tracce = None
    fm3.run(1)
    check(not core3.miei and not core3.fissi, "another project: nothing the mind sowed is there any more")


def t_ritorno_pensato():
    """0.46.2, A RETURN ONLY THOUGHT OF IS NOT THE GARDEN'S DOING - the mind against a pretend FM-1 of 0.46. The hat given
    to the garden with the water at 0: its child is born; a phrase later the player sends it back (BACK: the pattern
    before is back at the phrase's line - the STATO first, where the mind prepares the voice's next one, then the TRACCE).
    Whatever the mind had just thought of - a new pattern, or the return of that very pattern - the voice was sent back
    by the player: it is no seed and does not come again, and what plays is the garden's voice for a life. Until 0.46.1
    the second case was the garden's own return: the pattern sent back became a seed, and was not remembered as refused"""
    kinds = {"ritorno": 0, "nuovo": 0, "niente": 0}
    bad = []
    for seed in range(1, 81):
        core = new_core(seed=seed, acqua=0.0)
        fm = FakeFM1(core, P=4, version=5)
        core.handle("hello")
        fm.write(0, 0, raw_pattern({0, 4, 8, 12}, note=36), play=True)
        fm.write(2, 0, raw_pattern({2, 6, 10, 14}, note=42), play=True)
        fm.run(9)                                           # two phrases as written; bar 8: the third begins
        fm.feed("key", 2)
        if not fm.sown:                                     # (nothing the ear would tell from the hat can be born: it is the voice as it is)
            kinds["niente"] += 1
            continue
        p_new = fm.sown[-1][1]
        while fm.bar % 4 != 3:
            fm.run(1)
        fm.run(1)                                           # the boundary: the child plays
        v = core.orto[2]["voice"]
        if v is None or v["slot"] != p_new or fm.pat[2] != p_new:
            bad.append((seed, "not born"))
            continue
        firma = v["firma"]
        fm.run(3)                                           # its first phrase
        n_log = len(fm.log)
        n_seeds = len([x for x in core.humus.to_list() if x["track"] == 2 and x["origin"] == "giardino"])
        fm.launch(2, 0)                                     # BACK: at the line the hat's own pattern is back
        fm.bar_line()
        said = fm.log[n_log:]
        kind = "ritorno" if any("P1 comes back" in ln for ln in said) else "nuovo"
        kinds[kind] += 1
        v2 = core.orto[2]["voice"]
        seeds = len([x for x in core.humus.to_list() if x["track"] == 2 and x["origin"] == "giardino"])
        if not (any("P%d was sent back by the player: it is no seed" % (p_new + 1) in ln for ln in said) and firma in core.rifiutati
                and seeds == n_seeds and not any("is back" in ln for ln in said) and core.orto[2]["child"] is None
                and v2 is not None and v2["slot"] == 0):
            bad.append((seed, kind, said[-3:]))
            continue
        fm.run(4 * 6)                                       # six more phrases: what was sent back is never sown again
        again = [x for x in fm.sown if x[0] == 2 and S.firma(S.loop_of(fm.slots[2][x[1]], 0, 16)) == firma and x[2] > 16]
        if again:
            bad.append((seed, kind, "sown again", again[:1]))
    check(kinds["ritorno"] >= 3 and kinds["nuovo"] >= 20, "eighty gardens: in some the next one the mind thinks of at that line is the return of the "
          "hat's own pattern, in most a new one (%s)" % kinds)
    check(not bad, "in every one the voice was sent back by the player: said, remembered, no seed of the garden's, the return let go, "
          "what plays adopted for a life, never sown again (%s)" % bad[:3])


def t_ripresa():
    """0.46.1, KEPT ACROSS A RESTART. The bridge is started again under the garden (the page's "Riavvia il grid", a
    Launchpad's cable): until 0.46.0 the garden came back with no tracks and its rules as they come. Now the worker keeps
    what it is doing in a file that lives as long as the Pi is on, and a worker that starts within a quarter of an hour
    takes it up again: the rules at once, each track when the FM-1 says what its tracks are, if it is what it was"""
    P = 4
    core, fm = band11(5, only=[2, 7, 8])
    fm.feed("key", M.R_VENTO)                                   # the wind off
    fm.run(P * 6)
    core.rifiutati.add("abcdef0123")
    v = json.loads(json.dumps(core.vivo()))                     # (as the worker writes it)
    check(sorted(v["tracce"]) == ["2", "7", "8"] and v["tracce"]["2"] == [0, S.HAT, 1] and v["regole"] == [M.R_AUTOSEMINA] and not v["finita"],
          "what a restart should find: the garden's tracks, each with what it is, and its rules (%s, %s)" % (v["tracce"], v["regole"]))
    born = len(fm.sown)
    # the bridge starts again: another mind, the same FM-1 - which says its tracks again when asked (DIMMI)
    core2 = new_core(seed=6)
    core2.load(json.loads(json.dumps(core.dump())))             # (the humus, as the worker reads it from the card)
    n = core2.riprendi(v)
    check(n == 3 and core2.rules[M.R_VENTO] is False and core2.rules[M.R_AUTOSEMINA] is True and not core2.orto and "abcdef0123" in core2.rifiutati,
          "taken up again: the rules at once (the wind still off), what was sent back still known; the tracks wait for the FM-1's TRACCE")
    check(sorted(core2.vivo()["tracce"]) == ["2", "7", "8"], "... and they are still due if the bridge is started once more before it comes")
    fm.core, fm.sent_tracce, fm.log = core2, None, []
    core2.handle("hello")
    fm.run(1)
    check(sorted(core2.orto) == [2, 7, 8] and all(not core2.orto[t]["asked"] for t in core2.orto) and any("taken up again after a restart: T3 T8 T9" in x for x in fm.log),
          "the FM-1 says its tracks: the garden's three are its own again, with no tap (%s)" % sorted(core2.orto))
    check(all(core2.orto[t]["voice"] is not None and core2.orto[t]["voice"]["how"] == "quello che suonava" for t in (2, 7, 8) if fm.state[t] == M.TS_IN),
          "... what plays there is its voice for a life (nothing changes at the restart)")
    leds = core2.leds()
    check(all(leds[t] in (1, 2) for t in (2, 7, 8)) and leds[M.R_VENTO] == 0 and sum(1 for x in leds[:12] if x) == 3, "its pads are lit again (%s)" % leds)
    fm.run(P * 14)
    check(len(fm.sown) > born and fm.true_trail(), "and the garden goes on: new patterns are born on them (%d more)" % (len(fm.sown) - born))
    # a track that is not what it was is not given to the garden behind the player's back
    core3 = new_core(seed=7)
    core3.riprendi(v)
    fm3 = FakeFM1(core3, P=P, version=5)
    fm3.write(2, 0, raw_pattern({2, 6, 10, 14}, note=42), play=True)   # the hat is there; T8 and T9 are empty now (another project)
    core3.handle("hello")
    fm3.run(1)
    check(sorted(core3.orto) == [2] and core3._ripresa is None, "an FM-1 whose other two tracks are empty now: only the one that is what it was (%s)" % sorted(core3.orto))
    core4 = new_core(seed=8)
    core4.riprendi(dict(v, tracce={"2": [0, S.HAT, 1], "5": None, "x": [0, 0, 1], "40": [0, 0, 1], "3": "boh", "4": [1, 2]}))
    check(sorted(core4._ripresa) == [2, 5], "tracks that are no tracks are left out; one whose shape was not known yet is taken as it is (%s)" % sorted(core4._ripresa or {}))
    check(new_core(seed=9).riprendi(None) == 0 and new_core(seed=9).riprendi({"tracce": "no"}) == 0, "nothing to take up: nothing")
    core5 = new_core(seed=9)
    core5.rules[M.R_VENTO] = False
    core5.riprendi({"tracce": {}})
    check(core5.rules[M.R_VENTO] is False and core5.rules[M.R_AUTOSEMINA] is True, "a state that says nothing of the rules leaves them")
    # OUTRO and FREEZE come back as they stood
    core6, fm6 = band11(9, only=[2, 7])
    fm6.feed("key", M.R_FINE)
    fm6.run(P * 6)
    v6 = json.loads(json.dumps(core6.vivo()))
    core7 = new_core(seed=10)
    core7.riprendi(v6)
    check(core6.finita and v6["finita"] and M.R_FINE in v6["regole"] and core7.rules[M.R_FINE] and core7.finita and core7.leds()[M.R_FINE] == 1,
          "a garden whose OUTRO is over: started again it is still over (its pad lit, nothing moves)")
    core8 = new_core(seed=11)
    core8.riprendi(dict(v6, regole=[M.R_AUTOSEMINA, M.R_VENTO, M.R_GELA], finita=True))
    check(core8.rules[M.R_GELA] and not core8.rules[M.R_FINE] and not core8.finita, "FREEZE comes back; \"over\" means nothing without OUTRO")
    # ---- the worker's file
    d = tempfile.mkdtemp()
    sp = os.path.join(d, "stato.json")
    check(G.read_state(sp, 1000.0) is None, "no file: nothing to take up")
    check(G.write_state(sp, v, 1000.0) and G.read_state(sp, 1000.0 + 60) == v and not os.path.exists(sp + ".part"), "written whole, read back a minute later")
    check(G.read_state(sp, 1000.0 + G.STATE_FRESH_S + 1) is None and G.read_state(sp, 990.0) is None,
          "older than a quarter of an hour, or from the future (the clock was set): not taken up")
    with open(sp, "w") as f:
        f.write("{not json")
    check(G.read_state(sp, 1000.0) is None, "a damaged file: nothing")
    with open(sp, "w") as f:
        f.write('{"t": "ieri", "vivo": {}}')
    check(G.read_state(sp, 1000.0) is None, "a file with no time: nothing")
    G.forget_state(sp)
    G.forget_state(sp)
    check(not os.path.exists(sp), "the garden turned off: its state is forgotten (and forgetting twice is nothing)")
    check(not G.write_state(os.path.join(d, "no", "such", "folder.json"), v, 1.0), "a file that cannot be written: said, the garden goes on")
    # ---- the real worker, twice, with the bridge's seat: the second finds the first one's tracks
    ctl = tempfile.mkdtemp()
    r, logs = FakeRegista(), []
    r.patterns[(0, 0)] = raw_pattern({0, 4, 8, 12}, note=36)
    r.patterns[(2, 0)] = raw_pattern({2, 6, 10, 14}, note=42)

    def tracce(notes):
        tr = []
        for t in range(12):
            tr.append(dict(pattern=0, state=M.TS_IN if t in notes else M.TS_EMPTY, silent=False, nopat=False,
                           group=FAM_GROUP[STD_FAM[t]], family=STD_FAM[t], notes=t in notes, length=16, start=0, div=9, pen=36))
        return dict(gen=1, tracks=tr)

    def pump(seat, until, s=8.0):
        t0 = time.monotonic()
        while time.monotonic() - t0 < s:
            seat.tick(time.monotonic())
            if until():
                return True
            time.sleep(0.01)
        return False
    seat = G.GardenSeat(r, d, ctl, log=logs.append, state_path=sp)
    seat.hello()
    seat.on_stato(stato(0, playing=0, version=6))
    seat.on_tracce(tracce({0, 2}))
    seat.on_key(2)                                              # the hat is the garden's
    seat.on_key(M.R_VENTO)                                      # the wind off
    check(pump(seat, lambda: [x.get("t") for x in (seat.status().get("tracks") or [])] == [2] and M.R_VENTO not in (seat.status().get("rules") or [M.R_VENTO])),
          "the garden has the hat, the wind off (%s)" % seat.status().get("rules"))
    check(pump(seat, lambda: os.path.exists(sp) and "2" in (json.load(open(sp)).get("vivo") or {}).get("tracce", {})),
          "the worker keeps what it is doing in its file (%s)" % (open(sp).read()[:120] if os.path.exists(sp) else None))
    seat.stop(wait_s=3.0)
    r2, logs2 = FakeRegista(), []
    seat2 = G.GardenSeat(r2, d, ctl, log=logs2.append, state_path=sp)
    seat2.hello()
    check(pump(seat2, lambda: r2.leds) and pump(seat2, lambda: any("taken up again where the bridge left it (1 track" in x for x in logs2)),
          "the bridge started again: the worker takes it up (%s)" % [x for x in logs2 if "taken up" in x])
    check(pump(seat2, lambda: r2.leds and r2.leds[-1][M.R_VENTO] == 0) and r2.leds[-1][:12] == [0] * 12, "the wind is off at once; the tracks wait for the FM-1 (%s)" % (r2.leds[-1] if r2.leds else None))
    seat2.on_stato(stato(0, playing=0, version=6))
    seat2.on_tracce(tracce({0, 2}))
    check(pump(seat2, lambda: [x.get("t") for x in (seat2.status().get("tracks") or [])] == [2]) and pump(seat2, lambda: r2.leds[-1][2] in (1, 2)),
          "the FM-1 says its tracks: the hat is the garden's again, its pad lit, and nobody tapped (%s)" % seat2.status().get("tracks"))
    seat2.stop(wait_s=3.0)
    with open(sp) as f:
        left = json.load(f)
    left["t"] -= G.STATE_FRESH_S + 5                            # ... half an hour later
    with open(sp, "w") as f:
        json.dump(left, f)
    r3, logs3 = FakeRegista(), []
    seat3 = G.GardenSeat(r3, d, ctl, log=logs3.append, state_path=sp)
    seat3.hello()
    seat3.on_stato(stato(0, playing=0, version=6))
    seat3.on_tracce(tracce({0, 2}))
    check(pump(seat3, lambda: r3.leds) and not pump(seat3, lambda: bool(seat3.status().get("tracks")), s=1.0) and not any("taken up" in x for x in logs3),
          "a quarter of an hour and more later: a garden with no tracks, as one that is turned on (%s)" % seat3.status().get("tracks"))
    seat3.stop(wait_s=3.0)
    r4, logs4 = FakeRegista(), []
    seat4 = G.GardenSeat(r4, d, ctl, log=logs4.append)              # (no state path: the tests' seats, 0.46.0's way)
    seat4.hello()
    check(pump(seat4, lambda: r4.leds), "a seat that names no file keeps nothing and takes nothing up")
    seat4.stop(wait_s=3.0)


def t_set():
    """0.46.1: the humus is the set's, and the set lasts until the player ends it - half an hour later, the day after, with
    a clock that went back: the same seeds; Set nuovo: only what was kept. A clock that starts again from an earlier
    time (a Pi has none of its own) leaves no seed in a time to come: what ends now is the newest, and it is not the one
    a full humus lets go"""
    now = [10000.0]
    core = new_core(clock=lambda: now[0])
    fm = FakeFM1(core)
    core.handle("hello")
    now[0] += 600.0                                             # ten minutes into the set
    fm.write(2, 0, raw_pattern({2, 6, 10, 14}, note=42), play=True)
    fm.write(0, 0, raw_pattern({0, 4, 8, 12}, note=36), play=True)
    fm.run(5)
    fm.write(2, 1, raw_pattern({1, 5}, note=42), play=True)
    now[0] += 60.0                                              # (the kick ends a minute after the hat)
    fm.run(1)
    fm.write(0, 1, raw_pattern({0, 8}, note=36), play=True)
    fm.run(2)
    check(len(core.humus) == 2, "two patterns ended: two seeds")
    kick = [s for s in core.humus.to_list() if s["track"] == 0][0]["id"]
    hat = [s for s in core.humus.to_list() if s["track"] == 2][0]["id"]
    core.handle("cmd", {"cmd": "proteggi", "seme": kick})
    saved = json.loads(json.dumps(core.dump()))
    born0 = {x["id"]: x["born"] for x in saved["semi"]}
    t_saved = now[0]
    now[0] = t_saved + 1800.0                                   # half an hour later: the bridge started again
    again = new_core(clock=lambda: now[0])
    check(again.load(saved) == 2 and not any(s["old"] for s in again.humus.to_list()) and again.clock_back == 0.0,
          "half an hour later: the same set, its two seeds")
    check({k: x["born"] for k, x in again.humus.semi.items()} == born0, "... as old as the clock says: their times are not touched")
    now[0] = t_saved + 30 * 3600.0                              # the day after, on a Pi that knows the time
    later = new_core(clock=lambda: now[0])
    n = later.load(saved)
    check(n == 2 and not any(s["old"] for s in later.humus.to_list()) and later.clock_back == 0.0,
          "the day after: still the same set, its two seeds - it lasts until the player ends it (%d)" % n)
    check({k: x["born"] for k, x in later.humus.semi.items()} == born0, "... a day older, as the clock says")
    cands = later.humus.candidates({"group": later.humus.semi[hat]["group"], "family": later.humus.semi[hat]["family"]}, now[0], 2)
    w_old = [w for w, x in cands if x["id"] == hat]
    check(w_old and abs(w_old[0] - 4.0 * 0.4) < 0.01, "... and it weighs as a seed of the set's past does (%s)" % w_old)
    # the Pi turned off and on: its clock starts again from a time before the humus was written
    now[0] = 4000.0
    back = new_core(clock=lambda: now[0])
    n = back.load(json.loads(json.dumps(saved)))
    gap = t_saved - 4000.0
    check(n == 2 and not any(s["old"] for s in back.humus.to_list()), "a clock that went back: the same set, its two seeds (%d)" % n)
    check(abs(back.clock_back - gap) < 1.0 and all(abs(x["born"] - (born0[k] - gap)) < 1.0 for k, x in back.humus.semi.items()),
          "... their times moved back with the clock: none is of a time to come (%.0f s; %s)" % (back.clock_back, sorted(x["born"] for x in back.humus.semi.values())))
    check(back.humus.newest() <= now[0] and back.set["ultimo"] == now[0] and abs(back.set["inizio"] - (saved["set"]["inizio"] - gap)) < 1.0,
          "... the newest is not after now, and the set began as long before its seeds as it did (%.0f)" % back.set["inizio"])
    order0 = [x["id"] for x in sorted(saved["semi"], key=lambda x: x["born"])]
    check([x["id"] for x in back.humus.to_list()] == order0, "... in the order they had")
    fmb = FakeFM1(back)
    back.handle("hello")
    fmb.write(2, 0, raw_pattern({3, 7, 11}, note=42), play=True)
    fmb.run(5)
    fmb.write(2, 1, raw_pattern({1, 9}, note=42), play=True)   # the hat of this evening ends: a seed
    fmb.run(2)
    new_ids = [x["id"] for x in back.humus.to_list() if x["id"] not in born0]
    check(len(new_ids) == 1 and back.humus.to_list()[-1]["id"] == new_ids[0], "a pattern that ends now is the humus's newest seed (%s)" % [x["id"][:6] for x in back.humus.to_list()])
    back.humus.cap = 2                                          # a full humus: one more seed, and the oldest that were not kept go
    fmb.run(4)                                                  # (the second hat of this evening sounds its bars ...)
    fmb.write(2, 2, raw_pattern({0, 6, 12}, note=42), play=True)   # (... and ends: one more seed)
    fmb.run(2)
    ids = set(back.humus.semi)
    check(len(ids) == 2 and kick in ids and hat not in ids and not (ids - {kick}) & set(new_ids),
          "a full humus: the newest seed stays, the kept one stays; the older ones give their places up, yesterday's first (%s)" % sorted(i[:6] for i in ids))
    # without the times moved back (as the card has them) the evening's own seed is the first to go
    raw = new_core(clock=lambda: now[0])
    raw.humus.load(json.loads(json.dumps(saved))["semi"])
    raw.humus.cap = 2
    sid = raw.humus.add(raw_pattern({3, 7, 11}, note=42), 0, 16, 9, 22, 2, raw.humus.semi[hat]["group"], raw.humus.semi[hat]["family"], "finito", now[0])
    check(sid not in raw.humus.semi, "(the times as the card has them: the seed of this evening is the one that goes - what the move back is for)")
    # the saved clock of a clean shutdown a little behind, garbage in the file
    odd = json.loads(json.dumps(saved))
    odd["set"] = {"inizio": "x", "ultimo": None}
    odd["semi"][0]["born"] = "soon"
    now[0] = t_saved + 5.0
    o = new_core(clock=lambda: now[0])
    check(o.load(odd) == 2 and o.clock_back == 0.0 and o.set["inizio"] == now[0] and min(x["born"] for x in o.humus.semi.values()) == 0.0,
          "times that are no numbers in the file: the set begins now, that seed is of long ago, nothing breaks")
    # only the player ends the set
    later.handle("cmd", {"cmd": "set_nuovo"})
    check(list(later.humus.semi) == [kick] and later.humus.semi[kick]["old"], "Set nuovo: another set - only the seed that was kept, of a set before")
    check(new_core().load({"versione": 1, "semi": [{"genoma": 1}]}) == 0, "0.43's humus (HUMUS's own seeds) is not this one: left behind")


def t_un_fine():
    """0.46.1, ONE OUTRO WHEN THE PILOT LEADS. The mind: told that the pilot's OUTRO comes or plays it holds still as with
    FREEZE - no move, no sowing, no voice older - and goes on when the piece is over; while the pilot leads pad 16 shows
    the pilot's OUTRO and a tap that reaches the mind does not begin the garden's own; an OUTRO of the garden's own that is
    on when the pilot begins to lead is over (a new garden); with the pilot off pad 16 is the garden's own OUTRO, as
    ever. The seat: with the pilot leading a tap on pad 16 asks the pilot for its OUTRO and is not handed to the garden"""
    P = 4
    GM = (M.MV_IN, M.MV_SWAP, M.MV_OUT, M.MV_RIPOSO, M.MV_PROPONI)

    def run(tell):
        core, fm = band11(5, only=[2, 7, 8], acqua=0.0)
        fm.run(P)                                               # (the three voices are in their first phrase)
        if tell:
            fm.feed("pilota", tell)
        n0, s0 = len(fm.moves), len(fm.sown)
        ages = {t: g["voice"]["age"] for t, g in core.orto.items() if g["voice"] is not None}
        fm.run(P * 4)
        return core, fm, [m for m in fm.moves[n0:] if m[1] in GM], fm.sown[s0:], ages
    core, fm, mv, sown, _ = run(None)
    check(len(mv) >= 2, "left alone, with voices that live two phrases, the garden moves at the boundaries (%s)" % mv)
    core, fm, mv, sown, ages = run({"guida": 1, "fine": 1})
    check(not mv and not sown, "told that the pilot's OUTRO comes it holds still: no move and no sowing in four phrases (%s, %s)" % (mv, sown))
    now = {t: g["voice"]["age"] for t, g in core.orto.items() if g["voice"] is not None}
    check(ages and now == ages, "... and no voice grows older meanwhile, as with FREEZE (%s -> %s)" % (ages, now))
    st = core.status()
    check(core.leds()[M.R_FINE] == 2 and st["guida"] is True and st["chiusura"] == 1 and any("holds still" in x for x in fm.log),
          "pad 16 is red - the pilot's OUTRO comes - and the page is told (%s)" % core.leds()[12:])
    fm.feed("pilota", {"guida": 1, "fine": 2})
    check(core.leds()[M.R_FINE] == 1 and core.status()["chiusura"] == 2, "... lit while it plays (%s)" % core.leds()[12:])
    fm.feed("key", M.R_FINE)
    check(not core.rules[M.R_FINE] and any("OUTRO is the pilot's" in x for x in fm.log), "a tap on pad 16 that reaches the mind while the pilot leads: the garden's own OUTRO does not begin")
    fm.feed("pilota", {"guida": 0, "fine": 0})
    n0 = len(fm.moves)
    fm.run(P * 4)
    check(any(m[1] in GM for m in fm.moves[n0:]) and core.leds()[M.R_FINE] == 0 and core.status()["chiusura"] == 0 and any("goes on" in x for x in fm.log),
          "the piece is over: the garden goes on (%s)" % [m for m in fm.moves[n0:] if m[1] in GM][:3])
    fm.feed("pilota", {"guida": "x", "fine": 9})              # (what is no such thing)
    fm.feed("pilota", None)
    check(core.guida is True and core.chiusura == 0, "an OUTRO that is neither coming nor playing is none; a line that is not one changes nothing")
    fm.feed("pilota", {"guida": 0, "fine": 0})
    # the pilot off: pad 16 is the garden's own OUTRO, as ever
    fm.feed("key", M.R_FINE)
    check(core.rules[M.R_FINE] and core.leds()[M.R_FINE] == 2, "with the pilot off pad 16 is the garden's own OUTRO: its tracks go out (%s)" % core.leds()[12:])
    fm.run(P * 6)
    check(core.finita and core.leds()[M.R_FINE] == 1 and all(fm.state[t] == M.TS_OUT for t in (2, 7, 8)), "... all out in its phrases (%s)" % [fm.state[t] for t in (2, 7, 8)])
    # an OUTRO of row 1 with the pilot off (a section tapped by hand): the garden holds still too; its pad is its own
    fm.feed("pilota", {"guida": 0, "fine": 1})
    check(core.chiusura == 1 and core.leds()[M.R_FINE] == 1, "row 1's OUTRO with the pilot off: the garden holds still, pad 16 shows its own OUTRO (%s)" % core.leds()[12:])
    fm.feed("pilota", {"guida": 0, "fine": 0})
    # the pilot begins to lead: the garden's own OUTRO is over - a new garden
    fm.log = []
    fm.feed("pilota", {"guida": 1, "fine": 0})
    check(not core.rules[M.R_FINE] and not core.finita and core.leds()[M.R_FINE] == 0 and any("a new garden" in x for x in fm.log),
          "the pilot begins to lead: the garden's own OUTRO is over, a new garden (%s)" % fm.log[:1])
    fm.run(P)
    check(all(fm.state[t] == M.TS_IN for t in (2, 7, 8)), "... its tracks play again at the next phrase (%s)" % [fm.state[t] for t in (2, 7, 8)])
    # the bridge's word for what the pilot is at
    check(B.pilot_ending({"on": True, "section": "DROP", "coming": "OUTRO"}) == (True, 1, 0) and B.pilot_ending({"on": True, "section": "OUTRO", "coming": None}) == (True, 2, 0)
          and B.pilot_ending({"on": False, "section": None, "coming": "OUTRO"}) == (False, 1, 0) and B.pilot_ending({"on": True, "section": "BREAK", "coming": "BUILD", "drop": 2}) == (True, 0, 2)
          and B.pilot_ending({"on": True, "section": "BUILD", "coming": "DROP", "drop": 1}) == (True, 0, 1) and B.pilot_ending({"on": True, "drop": 7}) == (True, 0, 0)
          and B.pilot_ending({"on": False, "error": "x"}) == (False, 0, 0) and B.pilot_ending(None) == (False, 0, 0),
          "the bridge says of the pilot: it leads or not; its OUTRO comes, plays, or neither; in how many phrases a DROP lands; a pilot that failed leads nothing")
    # the seat: the tap goes to the pilot
    core2, fm2 = band11(6, only=[2, 7])
    seat = G.GardenSeat.__new__(G.GardenSeat)
    r = FakeRegista()
    logs = []
    seat.regista, seat.log, seat.error, seat.state, seat.version_said, seat.old_fm1 = r, logs.append, None, None, False, False
    seat.pilot, seat.pilot_said = None, None
    seat.led = r.join(seat, G.ROW)
    seat._send = lambda obj: [seat._do(ln) for ln in G.answer(core2, obj)]
    pst, asked = {"on": False, "section": None, "coming": None}, []

    def ask():
        asked.append(1)
        pst["coming"] = "OUTRO"
    seat.link_pilot(lambda: B.pilot_ending(pst), ask)
    seat.on_key(M.R_FINE)
    check(core2.rules[M.R_FINE] and not asked, "the seat, the pilot off: a tap on pad 16 is the garden's (its own OUTRO begins)")
    seat.on_key(M.R_FINE)
    check(not core2.rules[M.R_FINE], "... and again: a new garden")
    pst["on"] = True
    seat.on_stato(stato(3))
    check(core2.guida is True, "the pilot turned on: the mind is told before the STATO")
    seat.on_key(M.R_FINE)
    check(asked == [1] and not core2.rules[M.R_FINE] and core2.chiusura == 1 and r.leds and r.leds[-1][M.R_FINE] == 2
          and any("the pilot's OUTRO is asked for" in x for x in logs),
          "the seat, the pilot leading: a tap on pad 16 asks the pilot for its OUTRO; the garden's own does not begin; the pad is red (%s)" % (r.leds[-1][12:] if r.leds else None))
    pst.update(on=False, coming=None)
    seat.tick(0.0) if hasattr(seat, "lines") else seat._pilot_sync()
    check(core2.guida is False and core2.chiusura == 0, "the piece over, the pilot off: the mind is told")

    def broken():
        raise ValueError("no")
    seat.link_pilot(broken, ask)
    seat.on_key(M.R_FINE)
    check(core2.rules[M.R_FINE] and asked == [1], "a pilot that cannot say what it is at leads nothing: the tap is the garden's")
    # 0.47.1: the third word, in how many phrases a DROP lands - and a pilot of before it, that says two
    seat.link_pilot(lambda: (True, 0, 2), ask)
    was = core2.drop
    seat.link_pilot(lambda: (True, 0, 1), ask)
    now = core2.drop
    seat.link_pilot(lambda: (True, 0), ask)
    check((was, now, core2.drop) == (2, 1, 0) and core2.guida is True, "the mind is told in how many phrases a DROP lands (%s); a pilot that does not say it: none" % ((was, now, core2.drop),))


def t_drop():
    """0.47.1, THE DROP CALLS EVERYBODY (HUMUS's author's): the mind against the pretend FM-1. A DROP of the pilot's lands
    every fifth phrase, and the mind is told as the seat tells it (2 in the phrase before the last, 1 in the last): at
    that boundary who rests comes in, nobody goes out, nobody is small, and the phrase it lands with is whole to its last
    bar; between a DROP and the next the voices rest as ever. Not with a solo on, not with FREEZE; a track the player took
    out is not the garden's to bring in. Not told, the garden's rests and its ends are where they were"""
    P = 4
    GIVEN = [1, 2, 3, 4, 7, 8, 9, 10]

    def run(seed, tell, phrases=60, hands=None, **cfg):
        core, fm = band11(seed, only=GIVEN, **cfg)
        fm.run((P - fm.bar % P) % P + P)                    # (a phrase of its own first: the voices are in theirs)
        seen, cur = [], {t: 0 for t in range(12)}
        for k in range(phrases):
            left = 4 - k % 5                                 # (the phrase before a DROP is the fifth of the round)
            said = {0: 1, 1: 2}.get(left, 0)
            if tell:
                fm.feed("pilota", {"guida": 1, "fine": 0, "drop": said})
            if hands:
                hands(k, core, fm)
            nv = len(fm.vig)
            fm.run(P)
            # the boundary the phrase k ends at has gone by with the first bar of the next: what is heard in it
            order = [127] * 12
            for b, o in fm.vig[nv:]:
                order = [x if y == 127 else y for x, y in zip(order, o)]
            start = {t: (cur[t] if order[t] == 127 or order[t] >> 4 == 0 else ((order[t] >> 4) - 5) * 10) for t in range(12)}
            cur = {t: 0 if order[t] == 127 else ((order[t] & 15) - 16 if (order[t] & 15) > 7 else order[t] & 15) * 5 for t in range(12)}
            seen.append(dict(k=k, lands=left == 0, state=list(fm.state), rest=set(fm.rest), start=start, end=dict(cur)))
        return core, fm, seen

    def account(seen):
        land = [x for x in seen if x["lands"]]
        after = [y for x, y in zip(seen, seen[1:]) if x["lands"]]
        out = lambda x: [t for t in GIVEN if x["state"][t] != M.TS_IN]
        return dict(n=len(land), away=sum(1 for x in land if out(x)), small=sum(1 for x in land if any(x["start"][t] < 0 for t in GIVEN if x["state"][t] == M.TS_IN)),
                    withers=sum(1 for x in land if any(x["end"][t] < 0 for t in GIVEN)), gone=sum(1 for x in after if out(x)),
                    rests=sum(1 for x in seen if not x["lands"] and x["rest"]))
    # (fm.run(P) from a phrase's first bar ends at the next phrase's first bar minus one: the boundary is the next bar line)
    def aligned(seed, tell, **k):
        core, fm, seen = run(seed, tell, **k)
        return core, fm, account(seen)
    told, left_alone = Counter(), Counter()
    for seed in (3, 5, 8):
        told.update(aligned(seed, True, acqua=0.0)[2])
        left_alone.update(aligned(seed, False, acqua=0.0)[2])
    check(left_alone["n"] == 36 and left_alone["away"] >= 18, "not told of the DROPs, more than half of them land with somebody away (%s)" % dict(left_alone))
    check(told["n"] == 36 and not told["away"] and not told["small"], "told, every DROP lands with everybody there and whole (%s)" % dict(told))
    check(not told["withers"] and not told["gone"], "... and its first phrase is whole to its end: nobody withers in it, nobody goes out after it (%s)" % dict(told))
    check(told["rests"] >= left_alone["rests"] * 0.6 and told["rests"] >= 60, "... and between one DROP and the next the voices rest as ever (%d phrases with somebody at rest, %d not told)" % (told["rests"], left_alone["rests"]))
    # a solo on: nothing comes in by itself, the DROP neither
    core, fm = band11(5, only=GIVEN, acqua=0.0, riposo=1.0)
    fm.run((P - fm.bar % P) % P + P)
    for _ in range(200):
        fm.bar_line()
        if fm.bar % P == 1 and any(fm.state[t] == M.TS_OUT and t in fm.rest for t in GIVEN):
            break
    asleep = [t for t in GIVEN if fm.state[t] == M.TS_OUT and t in fm.rest]
    fm.feed("pilota", {"guida": 1, "fine": 0, "drop": 1})
    st = core.status()
    said = [x["rests"] for x in st["tracks"] if x["t"] in asleep]
    check(asleep and all(x == 0 for x in said), "the page says of who rests that the DROP ends it: no phrase of rest left (%s: %s)" % (asleep, said))
    fm.solo, fm.silent = True, [t != 0 for t in range(12)]
    fm.sent_tracce = fm.tracce(); fm.feed("tracce", fm.sent_tracce)
    n0 = len(fm.moves)
    fm.run(P - fm.bar % P)
    check(not [m for m in fm.moves[n0:] if m[1] in (M.MV_IN, M.MV_SWAP)] and all(fm.state[t] == M.TS_OUT for t in asleep),
          "with a solo on the DROP brings nobody in: who rests rests on (%s)" % fm.moves[n0:][:3])
    # FREEZE: nothing comes in, nothing goes out
    fm.solo, fm.silent = False, [False] * 12
    fm.sent_tracce = fm.tracce(); fm.feed("tracce", fm.sent_tracce)
    fm.feed("key", M.R_GELA)
    n0 = len(fm.moves)
    fm.run(P)
    check(not [m for m in fm.moves[n0:] if m[1] in (M.MV_IN, M.MV_SWAP, M.MV_RIPOSO)] and all(fm.state[t] == M.TS_OUT for t in asleep),
          "with FREEZE on neither (%s)" % fm.moves[n0:][:3])
    fm.feed("key", M.R_GELA)
    fm.run(P)
    check(all(fm.state[t] == M.TS_IN for t in asleep), "both off, the DROP calls them (%s)" % [fm.state[t] for t in asleep])
    # what the player took out does not rest: the DROP of the pilot's is the FM-1's to answer for it, not the garden's
    fm.feed("pilota", {"guida": 1, "fine": 0, "drop": 0})
    fm.run(1)
    t = next(x for x in GIVEN if fm.state[x] == M.TS_IN and core.orto.get(x) and core.orto[x]["voice"] is not None)
    fm.state[t] = M.TS_OUT                                   # (a mute of the player's)
    fm.sent_tracce = fm.tracce(); fm.feed("tracce", fm.sent_tracce)
    fm.feed("pilota", {"guida": 1, "fine": 0, "drop": 1})
    n0 = len(fm.moves)
    fm.run(P)
    check(not [m for m in fm.moves[n0:] if m[1] in (M.MV_IN, M.MV_SWAP) and m[2] == t], "a track the player took out: the garden does not bring it in at the DROP")
    # the pilot over: the word goes with it
    fm.feed("pilota", {"guida": 0, "fine": 0})
    check(core.drop == 0, "the piece over: no DROP to come")


def t_drop_mano():
    """0.47.1, THE PLAYER'S OWN DROP: the mind against the pretend FM-1. The FM-1 wakes who rests, as ever; since 0.47.1
    STATO says that a DROP waits in the queue (protocol 7), and the garden does for it what it does for the pilot's: nobody
    goes out at its boundary, nobody is small, its first phrase is whole to its end. Asked for in the phrase's last bar, the
    garden's moves gone already: the FM-1 leaves its rests out, everybody is whole, and the garden, told a bar later, takes
    back the ends it had booked. An FM-1 before it says nothing: as it was"""
    P = 4
    GIVEN = [1, 2, 3, 4, 7, 8, 9, 10]

    def run(seed, late, version=7, phrases=60, **cfg):
        core, fm = band11(seed, only=GIVEN, version=version, **cfg)
        fm.run((P - fm.bar % P) % P + P)                    # (up to a phrase's first bar)
        assert fm.bar % P == 0
        cur, acc = {t: 0 for t in range(12)}, Counter()
        nv = len(fm.vig)
        for k in range(phrases):
            drop = k % 5 == 4
            for b in range(1, P):                            # the bars of the phrase k after its first
                if drop and not late and b == 2:
                    fm.hand_drop()
                fm.bar_line()
            grew = sum(1 for x in core.status()["tracks"] if x.get("phase") == "cresce")   # (as the page says it, in the phrase's last bar)
            if drop and late:
                fm.hand_drop()                               # (the last bar has begun: the garden has sent its moves)
            order = [127] * 12
            for _, o in fm.vig[nv:]:
                order = [x if y == 127 else y for x, y in zip(order, o)]
            nv = len(fm.vig)
            fm.bar_line()                                    # the boundary
            whole = bool(fm.whole) and fm.whole[-1] == fm.bar   # (the FM-1 has cleared the orders with the rest)
            start = {t: 0 if whole else (cur[t] if order[t] == 127 or order[t] >> 4 == 0 else ((order[t] >> 4) - 5) * 10) for t in range(12)}
            cur = {t: 0 if whole or order[t] == 127 else ((order[t] & 15) - 16 if (order[t] & 15) > 7 else order[t] & 15) * 5 for t in range(12)}
            out = [t for t in GIVEN if fm.state[t] != M.TS_IN]
            ins = [t for t in GIVEN if fm.state[t] == M.TS_IN]
            if drop:
                acc["n"] += 1
                acc["away"] += bool(out)
                acc["small"] += any(start[t] < 0 for t in ins)
                acc["withers"] += any(cur[t] < 0 for t in ins)
            elif k % 5 == 0 and k:                           # the boundary the DROP's first phrase ends at
                acc["gone"] += bool(out)
                acc["growing"] += grew
            else:
                acc["rests"] += bool(fm.rest)
        return core, fm, acc

    early, late, old = Counter(), Counter(), Counter()
    for seed in (3, 5, 8):
        early.update(run(seed, False, acqua=0.0)[2])
        late.update(run(seed, True, acqua=0.0)[2])
        old.update(run(seed, False, version=6, acqua=0.0)[2])
    check(old["n"] == 36 and old["withers"] >= 12 and old["gone"] + old["small"] >= 18,
          "an FM-1 before 0.47.1 does not say that a DROP waits: voices small, withering into it, gone after it (%s)" % dict(old))
    check(early["n"] == 36 and not early["away"] and not early["small"] and not early["withers"] and not early["gone"],
          "0.47.1: the player's DROP, asked for before the last bar: everybody there and whole, the first phrase to its end (%s)" % dict(early))
    check(late["n"] == 36 and not late["away"] and not late["small"] and not late["withers"] and not late["gone"],
          "... and asked for in the last bar, the garden's moves gone already: the same (%s)" % dict(late))
    check(old["growing"] and not early["growing"] and not late["growing"],
          "... and who was growing has grown: in the DROP's first phrase the page shows no fade in (%s, %s; before 0.47.1 %s)" % (early["growing"], late["growing"], old["growing"]))
    check(early["rests"] >= 60 and late["rests"] >= 60, "... between a DROP and the next the voices rest as ever (%d and %d phrases with somebody at rest)" % (early["rests"], late["rests"]))
    # what the page says of who rests while the player's DROP waits; and before the FM-1 has said anything
    core, fm = band11(5, only=GIVEN, version=7, acqua=0.0, riposo=1.0)
    for _ in range(200):
        fm.bar_line()
        if fm.bar % P == 1 and fm.rest:
            break
    asleep = sorted(fm.rest)
    fm.hand_drop(); fm.bar_line()
    said = [x["rests"] for x in core.status()["tracks"] if x["t"] in asleep]
    check(asleep and said and not any(said), "the page: who rests has no phrase of rest left, a DROP waits (%s %s)" % (asleep, said))
    blank = new_core()
    check(blank._drop_waits() is False and blank.status()["playing"] is False, "nothing heard of the FM-1 yet: no DROP waits")


def t_vento_zero():
    """0.47.1, THE GARDEN BEGINS WITHOUT THE WIND (HUMUS's author's). A new set - an empty humus - and Mutazione at 0, or MUTATE
    off: the tracks are the garden's voices as they are, with a life, rests and returns; every pattern that sounds is one
    the player had written, nothing is written. Until 0.47.0 every pad stayed red for ever"""
    P = 4
    for name, cfg, key in (("Mutazione at 0", {"vento": 0.0}, None), ("MUTATE off", {}, M.R_VENTO)):
        core = new_core(seed=4, acqua=0.0, **cfg)
        fm = FakeFM1(core, P=P, version=5, energy=50)
        core.handle("hello")
        parts = {0: raw_pattern({0, 4, 8, 12}, note=36), 2: raw_pattern({2, 6, 10, 14, 3, 11}, note=42, vel=90),
                 7: raw_pattern({0, 2, 5, 8, 10, 13}, chords={0: [69], 2: [72], 5: [76], 8: [69], 10: [74], 13: [72]}),
                 9: raw_pattern({0, 8}, chords={0: [57, 60, 64], 8: [55, 59, 62]}, long={0: 108, 8: 108})}
        for t, data in parts.items():
            fm.write(t, 0, data, play=True)
        fm.run(6)
        if key is not None:
            fm.feed("key", key)
        for t in parts:
            fm.feed("key", t)
        fm.run(P)
        red = [t for t in parts if core.leds()[t] == 2]
        check(not red and all(core.orto[t]["voice"] is not None for t in parts), "%s, a new set: what plays is the garden's voice as it is - no pad stays red (%s)" % (name, core.leds()[:12]))
        out = Counter()
        for _ in range(P * 60):
            fm.bar_line()
            if fm.bar % P == 1:
                out.update(t for t in parts if fm.state[t] == M.TS_OUT)
        check(not fm.sown, "... nothing is written (%s)" % fm.sown[:3])
        check(out[2] and out[7] and out[9] and not out[0], "... the hat, the lead and the pad rest and come back, the kick never rests (%s phrases at rest in sixty)" % dict(out))
        check(all(S.unb64(S.b64(fm.slots[t][fm.pat[t]])) == parts[t] for t in parts), "... and what plays at the end is what the player wrote")
        if key is not None:
            fm.feed("key", key)
            fm.run(P * 12)
            check(fm.sown, "MUTATE on again: new patterns are born (%d in twelve phrases)" % len(fm.sown))


def t_orologio():
    """0.46.1: the worker itself on a Pi whose clock started again from an earlier time - the humus on the card is of
    a time to come: it is taken up whole, the log says so, and what the page asks while nothing plays (a seed kept) is
    on the card within a couple of seconds, its seeds none after now"""
    import queue as Q
    import threading
    now = [10000.0]
    core = new_core(clock=lambda: now[0])
    fm = FakeFM1(core)
    core.handle("hello")
    now[0] += 6600.0                                            # the evening before: almost two hours of it
    fm.write(2, 0, raw_pattern({2, 6, 10, 14}, note=42), play=True)
    fm.write(0, 0, raw_pattern({0, 4, 8, 12}, note=36), play=True)
    fm.run(5)
    fm.write(2, 1, raw_pattern({1, 5}, note=42), play=True)
    fm.write(0, 1, raw_pattern({0, 8}, note=36), play=True)
    fm.run(2)
    hat = [x for x in core.humus.to_list() if x["track"] == 2][0]["id"]
    d = tempfile.mkdtemp()
    hp = os.path.join(d, G.HUMUS_FILE)
    with open(hp, "wb") as f:
        f.write(G.humus_bytes(core.dump()))
    t_card = now[0]

    class Lines:                                                 # the worker's stdin: lines as they are put, until None
        def __init__(self): self.q = Q.Queue()
        def __iter__(self):
            while True:
                ln = self.q.get()
                if ln is None:
                    return
                yield ln

    class Out:
        def __init__(self): self.lines = []
        def write(self, text): self.lines.append(text)
        def flush(self): pass
    rd, wr = Lines(), Out()
    t0 = time.monotonic()
    wall = lambda: 10040.0 + (time.monotonic() - t0)            # the Pi turned on again: its clock is where it was at the last power-on
    th = threading.Thread(target=G.worker, args=(d,), kwargs=dict(rd=rd, wr=wr, nice=False, wall=wall), daemon=True)
    th.start()

    def logs():
        out = []
        for ln in list(wr.lines):
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if isinstance(m, dict) and m.get("k") == "log":
                out.append(m.get("text", ""))
        return out

    def wait(until, s=8.0):
        t1 = time.monotonic()
        while time.monotonic() - t1 < s:
            if until():
                return True
            time.sleep(0.05)
        return False
    check(wait(lambda: any("the humus has 2 seeds" in x for x in logs())), "a Pi whose clock went back: the humus on the card is taken up whole (%s)" % logs()[:3])
    behind = [x for x in logs() if "minutes behind the humus on the card" in x]
    check(len(behind) == 1 and "109 minutes" in behind[0], "... and the log says how far behind the clock is (%s)" % behind)
    rd.q.put(json.dumps({"k": "cmd", "cmd": {"cmd": "proteggi", "seme": hat}}) + "\n")

    def on_card():
        k = G.read_humus(hp)
        return bool(k) and any(x["id"] == hat and x["kept"] for x in k["semi"])
    check(wait(on_card, s=7.0), "a seed kept from the page while nothing plays: on the card within a couple of seconds (%s)" % [x for x in logs() if "written" in x][-1:])
    k = G.read_humus(hp) or {"semi": [], "set": {}}
    check(len(k["semi"]) == 2 and all(x["born"] <= wall() for x in k["semi"]) and k["set"].get("ultimo", 1e18) <= wall()
          and max(x["born"] for x in k["semi"]) > 10040.0 - 600.0,
          "... the set's two seeds, none of a time to come, as old as they were (%s)" % sorted(round(x["born"]) for x in k["semi"]))
    check(max(x["born"] for x in k["semi"]) < t_card, "(on the card they were %d seconds ahead of this clock)" % (t_card - 10040))
    rd.q.put(json.dumps({"k": "quit"}) + "\n")
    th.join(5.0)
    check(not th.is_alive(), "the worker ends when it is told to")
    rd.q.put(None)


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

    def semina(self, t, data, start, length, sz, done, recycle=False, keep=None):
        self.sown.append((t, bytes(data), start, length, sz))
        self.recycle, self.keep = recycle, keep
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
    check(r.leds[-1][M.R_AUTOSEMINA] == 1 and r.leds[-1][M.R_VENTO] == 1 and r.leds[-1][:12] == [0] * 12, "AUTO and MUTATE lit, no track yet (%s)" % r.leds[-1])
    seat.on_tracce(tracce({}))
    for bar in range(6):
        seat.on_stato(stato(bar))
        pump(lambda: False, s=0.03)
    check(pump(lambda: (0, 0) in r.read and (2, 0) in r.read), "what sounds four bars is read: LEGGI T1 and T3 (%s)" % r.read)
    seat.on_key(0)                                              # row 2, pad 1: T1 is the garden's
    check(pump(lambda: r.sown), "a tap: a child of the kick sown on T1 (%s)" % [x[0] for x in r.sown])
    ch = S.loop_of(r.sown[-1][1], 0, 16)
    check(r.sown[-1][0] == 0 and all(ch[i].on for i in (0, 4, 8, 12)) and (r.sown[-1][2], r.sown[-1][3], r.sown[-1][4]) == (0, 16, 22), "... with its four beats, for the track's loop")
    check(r.recycle is False and r.keep is None, "an FM-1 of 0.44: never over what played, and nothing said of the trail (%s, %s)" % (r.recycle, r.keep))
    # 0.46: what the worker's line says of a sowing reaches the regista - recycle, and the phrases that stay whole
    check(G.to_line(("semina", 3, "AA==", 0, 16, 22, 1, 32)) == {"k": "semina", "t": 3, "data": "AA==", "s": 0, "l": 16, "sz": 22, "rec": 1, "keep": 32}
          and "keep" not in G.to_line(("semina", 3, "AA==", 0, 16, 22, 1, None)) and "keep" not in G.to_line(("semina", 3, "AA==", 0, 16, 22, 0))
          and G.to_line(("semina", 3, "AA==", 0, 16, 22, 0))["rec"] == 0,
          "the worker's line for a sowing: rec, and keep when the mind says it (protocol 5)")
    n0 = len(r.sown)
    seat._do({"k": "semina", "t": 4, "data": "AAAA", "s": 0, "l": 16, "sz": 22, "rec": 1, "keep": 24})
    check(len(r.sown) == n0 + 1 and r.recycle is True and r.keep == 24, "... and the seat hands them to the regista (%s, %s)" % (r.recycle, r.keep))
    r.sown.pop()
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
    # 0.46.1: the set lasts until the player ends it - and what the page asks while nothing plays is on the card within a
    # couple of seconds (a Pi on a battery is turned off by its cable: there is no "end" to write it at)
    seat2.on_stato(stato(0, playing=0))
    with open(os.path.join(ctl, G.CMD_FILE), "w") as f:
        json.dump({"cmd": "set_nuovo"}, f)
    check(pump2(lambda: (seat2.status().get("humus") or {}).get("count") == 1), "the hub's Set nuovo reaches the garden: only the kept seed (%s)" % seat2.status().get("humus"))

    def on_card():
        k = G.read_humus(hp)
        return bool(k) and len(k["semi"]) == 1 and k["semi"][0]["kept"] and k["semi"][0]["old"]
    check(pump2(on_card, s=6.0), "... and it is on the card while nothing plays: one seed, kept, of a set before (%s)" % [x for x in logs2 if "humus" in x][-1:])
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
        def __init__(self, regista, folder, control, log=print, state_path=None):
            self.regista, self.calls, self.state_path = regista, [], state_path
            self.led = regista.join(self, 1)
            made.append(self)
        def hello(self): self.calls.append("hello"); self.led([1] * 16)
        def link_pilot(self, state, fine): self.linked, self.seen = (state, fine), []   # 0.46.1
        def tick(self, now):
            self.calls.append("tick")
            if getattr(self, "linked", None) is not None and len(self.seen) < 2:      # (what the pilot is at; then its OUTRO asked)
                if self.seen:
                    self.linked[1]()
                self.seen.append(self.linked[0]())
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
        os.environ["SAGGA_GIARDINO_STATE"] = os.path.join(dump, "g.json")
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--model", "mini", "--dump-dir", dump] + list(args))
        finally:
            real_time.monotonic, B.alsa_clients, B.write_state, B._giardino_module, B.Regista = real, rc_, rs, rg, rr
            del sys.modules["mido"]
            del os.environ["SAGGA_PILOTA_STATE"]
            del os.environ["SAGGA_GIARDINO_STATE"]
        return rc, [m for p, m in log if p == fm], states, out.getvalue(), err.getvalue()

    d = tempfile.mkdtemp()
    with open(os.path.join(d, "g.json"), "w") as f:      # (0.46.1: what a garden left of its doing, a moment ago)
        f.write("{}")
    rc, fm1, states, out, err = run(d)
    check(rc == 0 and not made and "giardino" not in states[-1], "no giardino.txt: no garden")
    check(not os.path.exists(os.path.join(d, "g.json")), "0.46.1: the bridge starts without the garden: what the garden was doing is not kept for the next one")
    with open(os.path.join(d, B.GARDEN_FILE), "w") as f:
        f.write("acceso\n")
    check(B.garden_wanted(d), "giardino.txt acceso: wanted")
    rc, fm1, states, out, err = run(d)
    seat = made[-1] if made else None
    check(rc == 0 and seat is not None and seat.calls[:1] == ["hello"] and "tick" in seat.calls and seat.calls[-1] == "stop",
          "the garden made, hellod, ticked, stopped at the end (%s)" % (seat.calls[:3] + seat.calls[-2:] if seat else None))
    check(seat is not None and seat.state_path == os.path.join(d, "g.json"),
          "0.46.1: the garden is told where to keep what it is doing for a restart of the bridge (%s)" % (seat.state_path if seat else None))
    leds = [m for m in fm1 if m[:5] == B.SX_HEAD + [0x54]]
    check(leds and len(leds[-1]) == 5 + 32 + 1 and leds[-1][5:21] == [0] * 16 and leds[-1][21:37] == [1] * 16,
          "its LEDs on row 2, row 1 dark (no pilot) (%s)" % (leds[-1] if leds else None))
    check((states[-1].get("giardino") or {}).get("rules") == [6], "the page sees what it does (%s)" % states[-1].get("giardino"))
    check(seat is not None and getattr(seat, "linked", None) is None, "0.46.1: no pilot in the bridge: the garden is linked to none (pad 16 is its own OUTRO)")
    made.clear()
    rc, fm1, states, out, err = run(d, args=("--pilota",))      # 0.46.1: ONE OUTRO WHEN THE PILOT LEADS - both in the bridge
    seat = made[-1] if made else None
    seen = getattr(seat, "seen", None)
    sez = [m for m in fm1 if m[:5] == B.SX_HEAD + [0x59] and m[5] == 0x40]
    check(rc == 0 and seen == [(False, 0, 0), (False, 2, 0)] and sez and sez[-1][6] == 4,
          "0.46.1: the pilot and the garden both in the bridge: linked - the garden hears what the pilot is at, and its OUTRO asked "
          "through the link is the pilot's own (the melodic tracks alone: SEZIONE %s; %s)" % (sez[-1][6] if sez else None, seen))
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


def cosim(X, setup, bars, taps, cfg=None, seed=21, max_runs=900, pilot=None, restarts=(), pilot_at=-50):
    """THE REAL FIRMWARE AND THE PI'S SIDE TOGETHER, in the simulator (a co-simulation): the bridge's own Regista, the
    garden's seat and the mind talk to the FM-1 in its own time. The simulator runs a script to its end, so the run is
    made again with what the Pi's side answered - what is sure, and the first new message - until both agree.
    setup(s) writes the hands' part and returns the time of PLAY; taps: [(ms after PLAY, pad of the AUTO view 16-31)];
    pilot: a plan of sections - the pilot too, on row 1, started just before PLAY (as the bridge seats the two), or
    pilot_at ms after it (0.47.1: in the middle of an evening - it comes in at the next phrase);
    restarts (0.46.1): [ms after PLAY] - the bridge is started again there: another regista (it asks the FM-1 to say
    its STATO and TRACCE again, as the bridge does when it starts), another mind with the humus and the state the
    worker keeps -> (log, pi, frames, runs, t_play)"""
    hexs = lambda frame: " ".join("%02X" % b for b in frame)

    class Pi:
        """the Pi's side: its clock is the simulator's; the worker's lines without its pipes"""
        def __init__(self, was=None, ms=0):
            self.out, self.now_ms, self.logs = [], ms, []
            if was is not None:
                self.out, self.logs = was.out, was.logs
            self.regista = B.Regista(self.send, log=self.logs.append)
            self.core = M.Giardino(cfg if was is None else {k: was.core.cfg[k] for k in M.DEFAULTS}, clock=lambda: 5000.0 + self.now_ms / 1000.0,
                                   seed=seed + (0 if was is None else 1))
            if was is not None:                              # (the worker's two files, as it reads them when it starts)
                self.core.load(json.loads(json.dumps(was.core.dump())))
                self.core.riprendi(json.loads(json.dumps(was.core.vivo())))
            seat = G.GardenSeat.__new__(G.GardenSeat)
            seat.regista, seat.log, seat.error, seat.state, seat.version_said, seat.old_fm1 = self.regista, self.logs.append, None, None, False, False
            seat.pilot, seat.pilot_said = None, None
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
                # 0.46.1: ONE OUTRO WHEN THE PILOT LEADS - linked as the bridge's main links the two
                seat.link_pilot(lambda: B.pilot_ending(self.pil.status()), lambda: self.pil.on_key(B.PILOT_FINE_KEY, self.now_ms / 1000.0))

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
        # (a tap on the AUTO view is the FM-1's own message to the Pi: fed here at its time)
        ev = sorted([(tm, 1, m) for tm, m in log.sysex] + [(int(t_play + dt), 0, B.SX_HEAD + [0x55, r, 0xF7]) for dt, r in taps]
                    + ([(int(t_play + pilot_at), 0, None)] if pilot is not None else [])
                    + [(int(t_play + dt), 0, "restart") for dt in restarts], key=lambda e: (e[0], e[1]))
        prev = 0
        for tm, _, m in ev:
            for tk in range(prev + 10, tm, 10):
                pi.at(tk)
            if m is None:
                pi.start_pilot(tm)
            elif isinstance(m, str):                         # 0.46.1: the bridge started again
                pi = Pi(was=pi, ms=tm)
                pi.regista.dimmi(tm / 1000.0)
                pi.seat.hello()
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
    # bar 10: AUTO row 2, pad 1 - T1 is the garden's; pad 6: T6
    log, pi, frames, runs, t0 = cosim(X, setup, 30, [(9 * BAR + 300, 16), (9 * BAR + 400, 21)])
    kinds = [f[1].split()[3] for f in frames]
    check(kinds.count("57") >= 3, "LEGGI: the patterns that sounded four bars are read (%d reads)" % kinds.count("57"))
    seeds = pi.core.humus.to_list()
    hat0 = [x for x in seeds if x["track"] == 2 and x["origin"] == "finito"]
    check(hat0 and S.hits(pi.core.humus.loop(hat0[0]["id"])) == list(range(2, 32, 4)),
          "the hat the hands replaced at bar 6 is a seed, as it was written (%s)" % [(x["track"], x["origin"]) for x in seeds])
    sown = [f for f in frames if f[1].startswith("7D 53 47 33")]
    check(len(sown) >= 12 and all(f[1].split()[5] == "50" for f in sown),
          "the garden sows its patterns with P 80 (0.46: the FM-1 chooses where, and on a full track the last 32 phrases of the journey "
          "stay whole; until 0.45: P 126, never over a pattern that played) (%d pieces)" % len(sown))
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
    a pattern that still holds exactly the steps that were heard in that phrase; SAVE THE SET makes scenes and a song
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
        s.press(te, X.SAVE); s.tap_key(te + 30, X.wk(15)); s.release(te + 100, X.SAVE)   # SAVE THE SET
        s.at(te + 200, "dump", 0)
        for pp in range(8):                                                      # every pattern of the hat's track, read
            s.at(te + 300 + 400 * pp, "sx", "7D 53 47 57 02 %02X" % pp)
        return t_play
    # (0.45: "riposo" and "respiro" 0 - the voices neither rest nor come in small: what is heard in a phrase is the whole
    # pattern, as this test wants it. The life of a voice has its own evening: t_vita)
    log, pi, frames, runs, t0 = cosim(X, setup, BARS, [(5 * BAR + 300, 18)], cfg={"acqua": 0.0, "riposo": 0, "respiro": 0}, seed=5)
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
          "SAVE THE SET: the evening is scenes and a song - the hat's patterns and their bars as they were played (%s)"
          % [(x["patterns"][2], x["bars"]) for x in song])
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, n, v in log.notes(ch=0, after=t0 - 5)]
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the kick keeps its time all along (%s)" % sorted(set(late))[:6])


def t_memoria_sim():
    """0.46, THE JOURNEY'S MEMORY with the real firmware, a hundred bars. The hat's track has three places for the garden
    (four patterns are the player's, never played) and its voices live two phrases: the track is full at the third
    birth, and the garden goes on - each new pattern takes the place of the one heard longest ago, and the FM-1's trail
    forgets the phrases that had it. At the end: every phrase the trail still has names, for the hat, a pattern that
    holds exactly the steps that were heard in that phrase; SAVE THE SET makes its scenes of those; the player's
    patterns are as they were written; STATO and the page say how many phrases the trail holds"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS
    BARS = 106
    mine = {pp: {pp, pp + 8, pp + 20} for pp in range(4, 8)}                      # the player's P5-P8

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
        s.at(te - 100, "dump", 0)                                                # [0] the trail as the evening left it
        s.press(te, X.SAVE); s.tap_key(te + 30, X.wk(15)); s.release(te + 100, X.SAVE)   # SAVE THE SET
        s.at(te + 200, "dump", 0)                                                # [1]
        for pp in range(8):                                                      # every pattern of the hat's track, read
            s.at(te + 300 + 400 * pp, "sx", "7D 53 47 57 02 %02X" % pp)
        return t_play
    # ("memoria" 2 phrases: with three places and lives of two phrases the one heard longest ago is three phrases old;
    # "riposo" and "respiro" 0: what is heard in a phrase is the whole pattern)
    log, pi, frames, runs, t0 = cosim(X, setup, BARS, [(5 * BAR + 300, 18)], cfg={"acqua": 0.0, "riposo": 0, "respiro": 0, "memoria": 2 / 64.0},
                                     seed=5, max_runs=1500)
    te = int(t0 + (BARS - 3) * BAR + 200)
    first = [f for f in frames if f[1].startswith("7D 53 47 33") and f[1].split()[6] == "00"]
    done = [(tm, m[7] & 7) for tm, m in log.sysex if m[4] == 0x34 and m[7] >= 64 and m[5] == 0 and m[8] == 5]
    full = [m for tm, m in log.sysex if m[4] == 0x34 and m[7] >= 64 and m[5] == 6]
    check(first and all(f[1].split()[5] == "41" for f in first), "every sowing says: two phrases of the journey stay whole (P 65) (%d sowings)" % len(first))
    check(len(done) >= 7 and sorted({p for _, p in done}) == [1, 2, 3] and [p for _, p in done[:3]] == [1, 2, 3],
          "the garden has three places on the hat's track - P2 P3 P4 - and goes on after they are full: %d patterns written, in %s "
          "(no room: %d times)" % (len(done), "".join(str(p + 1) for _, p in done), len(full)))
    order = [p for _, p in done]
    check(all(order[i] not in order[i - 2:i] for i in range(3, len(order))),
          "... each new one in the place of the one heard longest ago: never one of the two written last (%s)" % "".join(str(p + 1) for p in order))
    read = {x["p"]: sorted(X.t044_on_steps(x["data"])) for x in X.t044_read(log, after=te) if x["t"] == 2 and x.get("ok")}
    check(len(read) == 8 and all(read[pp] == sorted(mine[pp]) for pp in mine) and read[0] == list(range(2, 32, 4)),
          "at the end the player's patterns are as they were written: P1 and P5-P8 (%s)" % {k + 1: v for k, v in sorted(read.items()) if k in (0, 4)})
    v = log.viaggio
    trail = [x for x in log.vtrail if x["t"] == v[-1]["t"]]
    N = (BARS - 3) // 4                                                         # the phrases that ended before the dump
    n = len(trail)
    heard, wrong = [], []
    for i, ph in enumerate(trail):
        k = N - n + i                                                           # the phrase of the evening it is
        a, b = t0 + 4 * k * BAR, t0 + 4 * (k + 1) * BAR
        steps = sorted({int((tm - t0) / STEP + 0.25) % 32 for tm, nn, vv in log.notes(ch=4, after=int(a - 5), before=int(b - 5))})
        heard.append((ph["patterns"][2], steps))
        if steps != [st for st in read.get(ph["patterns"][2] - 1, []) if st < 32]:
            wrong.append((k, ph["patterns"][2], steps))
    check(2 <= n < N - 6 and v[0]["trail"] == n and not wrong and len({pt for pt, _ in heard}) >= 2,
          "THE TRAIL IS TRUE: of the evening's %d phrases it has the last %d, and in each the hat's pattern (%s) still holds exactly the "
          "steps that were heard - the phrases whose pattern gave its place are forgotten (not so: %s)"
          % (N, n, "".join(str(pt) for pt, _ in heard), wrong[:3]))
    song = [x for x in log.vsong if x["t"] == v[-1]["t"]]
    runs_of = []
    for pt, _ in heard:
        if not runs_of or runs_of[-1][0] != pt:
            runs_of.append([pt, 0])
        runs_of[-1][1] += 4
    check(song and [x["patterns"][2] for x in song] == [r[0] for r in runs_of] and [x["bars"] for x in song] == [r[1] for r in runs_of],
          "SAVE THE SET: scenes and a song of what the trail has - the hat's patterns and their bars as they were heard (%s)"
          % [(x["patterns"][2], x["bars"]) for x in song])
    st = [m for tm, m in log.sysex if m[4] == 0x50 and tm < te - 100]
    mem = pi.core.status()["memoria"]
    said = [ln for ln in pi.logs if "in the place of one of the garden's own" in ln]
    check(st[-1][28] == n and mem["fm1"] and mem["frasi"] == 2 and mem["riciclati"] == len(done) - 3 == len(said) and mem["scia"] is not None,
          "STATO says the trail's %d phrases; the page: the FM-1 keeps the memory, two phrases stay whole, %d patterns of the garden's "
          "gave their place (%s)" % (n, mem["riciclati"], mem))
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, nn, vv in log.notes(ch=0, after=t0 - 5)]
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the kick keeps its time all along (%s)" % sorted(set(late))[:6])


def t_ripresa_sim():
    """0.46.1, with the real firmware: the bridge is started again while the music plays and nothing changes on the FM-1.
    It asks (DIMMI), the FM-1 says its STATO and its TRACCE again at once, the garden has its track back with no tap,
    and goes on: its next pattern is born. (Until 0.46.0 the FM-1 said nothing to a second bridge until a track
    changed, and the garden had no tracks.)"""
    X = _sim()
    BAR = X.BAR_MS

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick
        s.at(t, "sx", X.t044_frase(5, (0, 6, 12, 16, 22, 28), note=36)); t += 40  # T6 the bass
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat
        t = X.vg_bars4(s, t + 100)
        t_play = t + 200
        s.tap_btn(t_play, X.PLAY)
        return t_play
    again = 13 * BAR + 700                                   # the fourteenth bar, in its middle: the bridge starts again
    log, pi, frames, runs, t0 = cosim(X, setup, 52, [(4 * BAR + 300, 18)], cfg={"acqua": 0.25}, restarts=[again])
    t_again = int(t0 + again)
    asks = [tm for tm, hx in frames if hx.startswith("7D 53 47 59 47")]
    tr = [(tm, m) for tm, m in log.sysex if m[4] == 0x56]
    st = [tm for tm, m in log.sysex if m[4] == 0x50]
    before = [m for tm, m in tr if tm < t_again]
    after = [(tm, m) for tm, m in tr if tm >= t_again]
    check(len(asks) == 1 and abs(asks[0] - t_again) <= 5, "the bridge that starts again asks the FM-1 once (%s)" % [a - t_again for a in asks])
    check(after and after[0][0] - t_again < 150 and before and after[0][1] == before[-1] and any(t_again <= x < t_again + 150 for x in st),
          "the FM-1 says its TRACCE again at once - the same as the last: nothing had changed - and a STATO, in the middle of a bar (%s ms after)"
          % (after[0][0] - t_again if after else None))
    check(any("taken up again after a restart: T3" in x for x in pi.logs) and sorted(pi.core.orto) == [2],
          "the garden has the hat back, and nobody tapped (%s)" % [x for x in pi.logs if "taken up" in x])
    moves = [(tm, [int(x, 16) for x in hx.split()[4:7]]) for tm, hx in frames if hx.startswith("7D 53 47 59")]
    born_before = [tm for tm, m in moves if m[0] in (1, 3) and m[1] == 2 and tm < t_again]
    born_after = [tm for tm, m in moves if m[0] in (1, 3) and m[1] == 2 and tm > t_again]
    check(born_before and born_after, "... and it goes on: a pattern of the garden's came in before the restart, and one after it (bars %s and %s)"
          % ([int((tm - t0) // BAR) + 1 for tm in born_before], [int((tm - t0) // BAR) + 1 for tm in born_after]))
    es = [m[5:8] for tm, m in log.sysex if m[4] == 0x5A]
    check(es and all(e[2] == 0 for e in es) and [0x47, 0, 0] in es, "every move taken, the asking too (%s)" % es[:6])
    kick = [tm for tm, n, v in log.notes(ch=0, after=t0 - 5)]
    check(len(kick) >= 4 * 50 and max(abs((b - a) - 4 * X.STEP_MS) for a, b in zip(kick, kick[1:])) <= 2,
          "the kick keeps its time through the restart (%d hits)" % len(kick))


def t_indietro_sim():
    """0.46.1, with the real firmware: THE WAY BACK IS THE PLAYER'S. The garden has the hat and the water is low (a move
    of its own at nearly every boundary); the hands ask for the phrase two back in a phrase at whose end the garden
    brings its next pattern in. The phrase called back plays whole - the hat as it was then -, the garden sees its
    pattern did not come in, and goes on from there. (0.46.0: the garden's pattern played instead of the one called
    back.)"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS

    def setup_with(back_bar):
        def setup(s):
            t = 100
            s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick
            s.at(t, "sx", X.t044_frase(5, (0, 6, 12, 16, 22, 28), note=36)); t += 40  # T6 the bass
            s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat
            t = X.vg_bars4(s, t + 100)
            t = X.vg_on(s, t + 100)                                                # the MOVES: black 9 is BACK
            t_play = t + 200
            s.tap_btn(t_play, X.PLAY)
            if back_bar is not None:
                s.tap_key(int(t_play + back_bar * BAR + 300), X.bk(8))               # BACK ...
                s.tap_key(int(t_play + back_bar * BAR + 500), X.bk(8))               # ... two phrases
            for b in range(0, 60):
                s.at(int(t_play + b * BAR + 200), "dump", 0)
            return t_play
        return setup
    cfg = {"acqua": 0.0, "riposo": 0.0}
    taps = [(4 * BAR + 300, 18)]
    log, pi, frames, runs, t0 = cosim(X, setup_with(None), 56, taps, cfg=cfg)
    moves = [(tm, [int(x, 16) for x in hx.split()[4:7]]) for tm, hx in frames if hx.startswith("7D 53 47 59")]
    swaps = [int((tm - t0) // BAR) for tm, m in moves if m[0] == 3 and m[1] == 2]
    pat = lambda lg, ph: lg.viaggio[4 * ph + 1]["patterns"][2] if 4 * ph + 1 < len(lg.viaggio) else None
    # a boundary at which the garden's SWAP brings a pattern the hat did not play two phrases before
    pick = next((b for b in swaps if b >= 27 and pat(log, b // 4 + 1) != pat(log, b // 4 - 2)), None)
    check(pick is not None and pick % 4 == 3, "the garden moves the hat at many boundaries (the water at 0): its SWAPs queued at bars %s" % [b + 1 for b in swaps])
    if pick is None:
        return
    ph = pick // 4                                           # the phrase in whose last bar the garden's move is queued
    hat = lambda lg, k: sorted({int((tm - (t0 + 4 * k * BAR)) / STEP + 0.25) % 32 for tm, n, v in lg.notes(ch=4, after=int(t0 + 4 * k * BAR - 5), before=int(t0 + 4 * (k + 1) * BAR - 5))})
    log2, pi2, frames2, runs2, t0b = cosim(X, setup_with(4 * ph + 1), 56, taps, cfg=cfg)
    check(t0b == t0 and [f for f in frames2 if f[0] < t0 + (4 * ph + 3) * BAR] == [f for f in frames if f[0] < t0 + (4 * ph + 3) * BAR],
          "the same evening with an BACK of two phrases asked in phrase %d: the same up to its last bar" % (ph + 1))
    q = log2.viaggio[4 * ph + 3]["queue"]
    check(q[:1] == ["BACK/2/0"] and any(x.startswith("SWAP/2/") for x in q[1:]), "in its last bar the queue has the way back, and after it the garden's SWAP (%s)" % q)
    check(pat(log2, ph + 1) == pat(log2, ph - 2) and hat(log2, ph + 1) == hat(log2, ph - 2) and pat(log, ph + 1) != pat(log, ph - 2),
          "at the boundary the phrase called back plays whole: the hat's pattern and its hits are those of two phrases before (P%s, %d hits) - "
          "not the garden's new one (without the BACK: P%s)" % (pat(log2, ph + 1), len(hat(log2, ph + 1)), pat(log, ph + 1)))
    later = [tm for tm, hx in frames2 if hx.startswith("7D 53 47 59 03 02") and tm > t0 + (4 * ph + 4) * BAR]
    check(later and len({pat(log2, k) for k in range(ph + 2, 13)}) >= 2 and all(e[2] == 0 for e in [m[5:8] for tm, m in log2.sysex if m[4] == 0x5A]),
          "... and the garden goes on from there: its patterns come in again at the boundaries after (%d more moves)" % len(later))
    tv = [x for x in log2.vtrail if x["t"] == log2.viaggio[-1]["t"]]
    check(log2.viaggio[4 * ph + 5]["trail"] < log.viaggio[4 * ph + 5]["trail"] and len(tv) == log2.viaggio[-1]["trail"],
          "the trail forgot the phrases after the one called back (%d phrases, %d without the BACK)" % (log2.viaggio[4 * ph + 5]["trail"], log.viaggio[4 * ph + 5]["trail"]))


def t_together():
    """THE PILOT AND THE GARDEN TOGETHER, with the real firmware: both in the journey's queue. The pilot leads GROOVE,
    DROP, BREAK, BUILD, DROP, OUTRO; the garden is given the hat (drums) and the chords (melodic) during DROP.
    The sections sound as the pilot means them - the garden never brings back a track a section rests: its SWAP for the
    hat, asked just as BREAK takes the drums out, is refused and comes in when the drums are back; the chords' child
    comes in at once. 0.46.1: when the pilot's OUTRO comes the garden holds still - it asks for nothing in the last bar
    before it"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS
    PLAN = ["GROOVE", "DROP", "BREAK", "BUILD", "DROP", "OUTRO"]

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
    # bar 6 (DROP): AUTO row 2, pads 3 and 9 - the hat and the chords are the garden's
    log, pi, frames, runs, t0 = cosim(X, setup, 25, [(5 * BAR + 300, 18), (5 * BAR + 400, 24)],
                                     cfg={"acqua": 0.0, "riposo": 0, "respiro": 0}, seed=9, pilot=PLAN)   # (0.45: no rests here: t_vita_pilota)

    def chans(ph):
        a, b = t0 + ph * 4 * BAR + 10, t0 + (ph + 1) * 4 * BAR - 20
        return sorted({(st & 15) + 1 for tm, st, d1, d2 in log.msgs if (st & 0xF0) == 0x90 and d2 and a <= tm < b})
    heard = [chans(ph) for ph in range(6)]
    check(heard[:5] == [[1, 2, 5], [1, 2, 5, 9], [9], [1, 5, 9], [1, 2, 5, 9]] and heard[5] in ([9], []),
          "the pilot's sections sound as it means them, the garden growing under them: GROOVE the drums and the bass, DROP all, "
          "BREAK the chords alone, BUILD the drums and the chords, DROP all, OUTRO (the channels heard a phrase: %s)" % heard)
    es = [(tm, m[5:8]) for tm, m in log.sysex if m[4] == 0x5A]
    refused = [(round((tm - t0) / BAR, 1), e) for tm, e in es if e[2]]
    check([e for _, e in refused] == [[3, 2, 1]] and [int(b) for b, _ in refused] == [7],
          "one MOSSA refused in all, the garden's SWAP for the hat while an OUT waited for it: in bar 8 (BREAK takes the drums out). "
          "0.46.1: none in bar 20 - the pilot's OUTRO comes and the garden holds still (until 0.46.0 it asked there too, and was "
          "refused: OUTRO takes the drums out) - %s" % refused)
    swaps = [(int((tm - t0) // BAR), [int(x, 16) for x in hx.split()[4:7]]) for tm, hx in frames if hx.startswith("7D 53 47 59 03")]
    check([b for b, m in swaps if m[1] == 8][:1] == [7] and [b for b, m in swaps if m[1] == 2][:2] == [7, 11],
          "the chords' child is queued in bar 8 and comes in with BREAK; the hat's is asked again in bar 12, when BUILD brings the drums back (%s)" % swaps)
    v = log.viaggio
    check(v[2]["patterns"][8] == "2" and v[2]["patterns"][2] == "1" and v[3]["patterns"][2] == "2",
          "BREAK: the chords play their new pattern, the hat (out) keeps its own; BUILD: the hat plays its new one (T3 %s -> %s, T9 %s)"
          % (v[2]["patterns"][2], v[3]["patterns"][2], v[2]["patterns"][8]))
    trail = [x for x in log.vtrail if x["t"] == v[5]["t"]]
    check(len(trail) == 5 and [x["mute"] & 0x125 for x in trail] == [0x100, 0, 0x25, 0x20, 0],
          "the trail has the pilot's evening - who was out in each phrase: the chords; nobody; the kick, the hat and the bass; the bass; "
          "nobody (%s)" % ["%03X" % (x["mute"] & 0x125) for x in trail])
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, n, vv in log.notes(ch=0, after=t0 - 5)]
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the kick keeps its time (%s)" % sorted(set(late))[:6])


def t_vita_sim():
    """0.45, THE LIFE OF A VOICE with the real firmware, sixteen phrases. The hat (grass) and the chords (flowers: short
    notes) are the garden's, under a kick and a bass that are the player's. Their voices come in small and grow, wither
    and go out to rest, and the next ones wake: the FM-1 takes RIPOSO and VIGORE, the trail has every rest (a mute) and
    every vigour, what is heard is softer where a voice is small - and nothing is ever heard of a voice that rests"""
    X = _sim()
    BAR, STEP = X.BAR_MS, X.STEP_MS
    BARS = 66

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick
        s.at(t, "sx", X.t044_frase(2, range(0, 32, 2), note=60)); t += 60        # T3 the hat: eighths
        s.at(t, "sx", X.t044_frase(5, (0, 6, 16, 22), note=36)); t += 40         # T6 the bass
        s.at(t, "sx", X.t044_frase(8, (0, 3, 8, 11, 16, 19, 24, 27), note=72)); t += 60   # T9 the chords: stabs
        s.at(t, "sx", X.t044_frase(9, (4, 20), note=76)); t += 40                # T10 a pad, the player's (the chords are not the last
                                                                                 # melodic part: they may rest)
        t = X.vg_bars4(s, t + 100)
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        s.at(int(t_play + (BARS - 2) * BAR + 300), "dump", 0)
        return t_play
    log, pi, frames, runs, t0 = cosim(X, setup, BARS, [(5 * BAR + 300, 18), (5 * BAR + 400, 24)],
                                     cfg={"acqua": 0.0, "riposo": 1.0, "respiro": 1.0}, seed=3)
    es = [(int((tm - t0) // BAR), tuple(m[5:8])) for tm, m in log.sysex if m[4] == 0x5A]
    rip = [(b, e[1]) for b, e in es if e[0] == M.MV_RIPOSO]
    check(rip and all(e[2] == 0 for b, e in es if e[0] == M.MV_RIPOSO) and {t for _, t in rip} == {2, 8} and all(b % 4 == 3 for b, _ in rip),
          "the FM-1 takes the garden's RIPOSO, for the hat and for the chords, in a phrase's last bar (%s)" % rip)
    vig = [(int((tm - t0) // BAR), hx.split()[4:16]) for tm, hx in frames if hx.startswith("7D 53 47 5B")]
    check(vig and all(v[0] == "7F" and v[5] == "7F" for _, v in vig), "VIGORE goes out for the garden's two tracks only (%d frames)" % len(vig))
    trail = [x for x in log.vtrail]
    tv = {x["i"]: x["vig"] for x in log.vtvig}
    n = len(trail)
    check(n == (BARS - 2) // 4 and len(tv) == n, "the trail has the %d phrases that were played, each with its vigours" % n)
    rest_ph = {t: [x["i"] for x in trail if x["mute"] & (1 << t)] for t in (2, 8)}
    check(rest_ph[2] and rest_ph[8] and not any(x["mute"] & 0x021 for x in trail),
          "... and its rests: the hat is out in %d of them, the chords in %d - the kick and the bass in none" % (len(rest_ph[2]), len(rest_ph[8])))
    withered = {t: [i for i in range(n) if tv[i][t] <= -35] for t in (2, 8)}
    check(all(i + 1 in rest_ph[t] or i + 1 >= n for t in (2, 8) for i in withered[t] if i not in rest_ph[t]) and withered[2] and withered[8],
          "every phrase that took a voice down to -40 is its last before a rest (the hat: %s, its rests: %s)" % (withered[2], rest_ph[2]))
    quiet = {ch: {i for i in range(n) if not log.notes(ch=ch, after=int(t0 + 4 * i * BAR - 5), before=int(t0 + 4 * (i + 1) * BAR - 5))} for ch in (4, 8)}
    check(quiet[4] == set(rest_ph[2]) and quiet[8] == set(rest_ph[8]), "a voice that rests is not heard, and one that does not is (%s %s)" % (sorted(quiet[4]), sorted(quiet[8])))
    # a rest lasts as long as the garden keeps it: a rest that goes on over a boundary was told so (VIGORE's 126) in the bar before
    kept = {(b // 4, t) for b, v in vig for t in (2, 8) if v[t] == "7E" and b % 4 == 3}
    need = {(i, t) for t in (2, 8) for i in rest_ph[t] if i + 1 in rest_ph[t]}
    check(need and need <= kept and not any("woken by hand" in ln for ln in pi.logs),
          "every rest that goes on over a boundary was kept by the garden in the bar before it (%d of them) - the FM-1 never ended one by itself"
          % len(need))

    def vel(ch, i, bar):
        v = [vv for tm, nn, vv in log.notes(ch=ch, after=int(t0 + (4 * i + bar) * BAR - 5), before=int(t0 + (4 * i + bar + 1) * BAR - 5))]
        return max(v) if v else None                     # (its loudest hit: the ghosts of a child are soft as written)
    fades = [(t, i) for t, ch in ((2, 4), (8, 8)) for i in withered[t] if i not in rest_ph[t] and vel(ch, i, 0) and vel(ch, i, 3)]
    check(fades and all(vel(ch, i, 3) < vel(ch, i, 0) - 4 for t, i in fades for ch in ((4,) if t == 2 else (8,))),
          "a voice that withers is softer in its last bar than in the first of that phrase (%s)"
          % [(t, i, round(vel(4 if t == 2 else 8, i, 0)), round(vel(4 if t == 2 else 8, i, 3))) for t, i in fades[:4]])
    wakes = [(t, i + 1) for t in (2, 8) for i in rest_ph[t] if i + 1 < n and i + 1 not in rest_ph[t]]
    grows = [(t, i) for t, i in wakes if vel(4 if t == 2 else 8, i, 0) and vel(4 if t == 2 else 8, i, 3)]
    check(grows and all(vel(4 if t == 2 else 8, i, 0) < vel(4 if t == 2 else 8, i, 3) - 4 for t, i in grows),
          "a voice that wakes comes in small: softer in its first bar than in the last of that phrase (%s)"
          % [(t, i, round(vel(4 if t == 2 else 8, i, 0)), round(vel(4 if t == 2 else 8, i, 3))) for t, i in grows[:4]])
    kick = [vv for tm, nn, vv in log.notes(ch=0, after=int(t0 + 8 * BAR))]
    check(len(set(kick)) == 1, "the kick, the player's, is as loud as written all along (%s)" % sorted(set(kick)))
    pats = {t: sorted({x["patterns"][t] for x in trail}) for t in (2, 8)}
    check(len(pats[2]) >= 2 and len(pats[8]) >= 2, "new patterns were born on both between the rests (the hat's: %s, the chords': %s)" % (pats[2], pats[8]))
    late = [round(tm - (t0 + round((tm - t0) / STEP) * STEP), 1) for tm, nn, vv in log.notes(ch=0, after=t0 - 5)]
    check(late and max(abs(x - late[0]) for x in late) <= 2, "the kick keeps its time all along (%s)" % sorted(set(late))[:6])


def t_fine_sentita_sim():
    """0.45.1, THE END THAT IS HEARD COMING HAPPENS, with the real firmware. Seven tracks are the garden's - the kick, the
    hat, the percussion, the bass, the lead, the chords, the arpeggio - with the shortest lives and the deepest breath,
    for twenty phrases of four bars: every boundary is full. Read on the FM-1's own trail: every phrase that took a
    voice down is its last - in the next one the track is out (it rests) or plays another pattern (its child) -, and
    no more than two tracks change at a boundary once the band is in. (With 0.45.0's mind, this same evening: 23
    phrases took a voice down and 10 of them in vain - the percussion went down every other phrase and stayed)"""
    X = _sim()
    BAR = X.BAR_MS
    BARS = 82
    GARDEN = (0, 2, 3, 5, 7, 8, 10)

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick
        s.at(t, "sx", X.t044_frase(2, range(0, 32, 2), note=60)); t += 60        # T3 the hat: eighths
        s.at(t, "sx", X.t044_frase(3, (3, 6, 11, 14, 19, 22, 27, 30), note=60)); t += 60   # T4 percussion
        s.at(t, "sx", X.t044_frase(5, (0, 6, 16, 22), note=36)); t += 40         # T6 the bass
        s.at(t, "sx", X.t044_frase(7, (0, 5, 10, 16, 21, 26), note=74)); t += 60   # T8 a lead
        s.at(t, "sx", X.t044_frase(8, (0, 3, 8, 11, 16, 19, 24, 27), note=72)); t += 60   # T9 the chords: stabs
        s.at(t, "sx", X.t044_frase(9, (4, 20), note=76)); t += 40                # T10 a pad, the player's
        s.at(t, "sx", X.t044_frase(10, range(1, 32, 4), note=79)); t += 60       # T11 an arpeggio
        t = X.vg_bars4(s, t + 100)
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        s.at(int(t_play + (BARS - 2) * BAR + 300), "dump", 0)
        return t_play
    taps = [(5 * BAR + 200 + 60 * k, 16 + t) for k, t in enumerate(GARDEN)]
    log, pi, frames, runs, t0 = cosim(X, setup, BARS, taps, cfg={"acqua": 0.0, "respiro": 1.0}, seed=5, max_runs=1500)
    trail = sorted(log.vtrail, key=lambda x: x["i"])
    tv = {x["i"]: x["vig"] for x in log.vtvig}
    n = len(trail)
    check(n == (BARS - 2) // 4 and len(tv) == n, "the trail has the %d phrases that were played, each with its vigours" % n)
    out = lambda i, t: bool(trail[i]["mute"] & (1 << t))
    down = [(t, i) for t in GARDEN for i in range(n - 1) if tv[i][t] <= -35 and not out(i, t)]
    vain = [(t + 1, i) for t, i in down if not out(i + 1, t) and trail[i + 1]["patterns"][t] == trail[i]["patterns"][t]]
    check(len(down) >= 12 and not vain,
          "on the FM-1's trail every phrase that took a voice down to -40 is its last: in the next one the track rests or plays its "
          "child (%d such phrases on %d tracks; in vain: %s)" % (len(down), len({t for t, _ in down}), vain))
    moved = [sum(1 for t in GARDEN if out(i, t) != out(i + 1, t) or trail[i]["patterns"][t] != trail[i + 1]["patterns"][t]) for i in range(n - 1)]
    check(max(moved[3:]) <= 2 and sum(1 for m in moved[3:] if m == 2) >= 12,
          "... and the boundaries are full: two of the garden's tracks change at nearly every one, never more (%s)" % moved)
    rests = {t: sum(1 for i in range(n) if out(i, t)) for t in GARDEN}
    check(not rests[0] and not rests[5] and all(rests[t] for t in (2, 3, 7, 8, 10)),
          "the kick and the bass never rest; the hat, the percussion, the lead, the chords and the arpeggio all do (%s)" % rests)
    es = [(int((tm - t0) // BAR), tuple(m[5:8])) for tm, m in log.sysex if m[4] == 0x5A]
    check(not [e for _, e in es if e[0] == M.MV_RIPOSO and e[2]] and not any("woken by hand" in ln or "let go" in ln for ln in pi.logs),
          "no rest was refused by the FM-1, none ended by itself, no child was let go")


def t_da_zero_sim():
    """0.45, FROM NOTHING, with the real firmware: an empty project, the transport running in silence; the garden is
    given the kick, the hat, the bass and the chords. With no humus it asks the journey for its own proposal for each
    role (PROPONI) and brings them in by the genre's ladder, two at a boundary, the kick and the bass never together"""
    X = _sim()
    BAR = X.BAR_MS
    BARS = 26
    TR = {0: 0, 2: 4, 5: 1, 8: 8}                                            # the track -> its MIDI channel (the set)

    def setup(s):
        t = X.t043_hello(s, 100)                                             # (the bridge's hello: the FM-1 talks to its regista)
        t = X.vg_bars4(s, t + 100)
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        s.at(int(t_play + (BARS - 2) * BAR + 200), "dump", 0)
        for k, t_ in enumerate(sorted(TR)):
            s.at(int(t_play + (BARS - 2) * BAR + 300 + 300 * k), "sx", "7D 53 47 57 %02X 7F" % t_)
        return t_play
    taps = [(1 * BAR + 300 + 80 * k, 16 + t) for k, t in enumerate((8, 5, 2, 0))]
    log, pi, frames, runs, t0 = cosim(X, setup, BARS, taps, cfg={"acqua": 1.0, "respiro": 1.0}, seed=6)
    st = [m for tm, m in log.sysex if m[4] == 0x50]
    lad = st[0][21:28]
    step = {0: lad[0], 2: lad[2], 5: lad[4], 8: lad[5]}
    es = [(int((tm - t0) // BAR), tuple(m[5:8])) for tm, m in log.sysex if m[4] == 0x5A]
    prop = {e[1]: (b, e[2]) for b, e in es if e[0] == M.MV_PROPONI}
    check(sorted(prop) == sorted(TR) and all(64 <= c < 72 for _, c in prop.values()),
          "a proposal asked of the journey for each of the four, and made: PROPONI answers with the pattern (%s)" % {t + 1: (b, c & 7) for t, (b, c) in sorted(prop.items())})
    first = {}
    for t, ch in TR.items():
        nt = log.notes(ch=ch, after=t0 - 5)
        first[t] = int((nt[0][0] - t0 + 5) // (4 * BAR)) if nt else None
    check(all(v is not None for v in first.values()) and min(first.values()) >= 1,
          "all four play in the end, none before a boundary (the phrase each came in at: %s)" % {t + 1: v for t, v in sorted(first.items())})
    order = sorted(TR, key=lambda t: (first[t], step[t]))
    check(all(first[a] <= first[b] for a, b in zip(sorted(TR, key=lambda t: step[t]), sorted(TR, key=lambda t: step[t])[1:])),
          "by the ladder of the set's genre: a role lower on it never after a higher one (the steps: %s; in at: %s)"
          % ({t + 1: step[t] for t in order}, {t + 1: first[t] for t in order}))
    per = Counter(first.values())
    check(max(per.values()) <= 2 and first[0] != first[5], "two at a boundary at the most, the kick and the bass never together (%s)" % dict(per))
    rd = {x["t"]: x for x in X.t044_read(log, after=int(t0 + (BARS - 2) * BAR)) if x.get("ok")}
    check(sorted(rd) == sorted(TR) and all(len(X.t044_on_steps(rd[t]["data"])) >= 2 for t in rd),
          "what each plays is a part with its notes, in a pattern of its own (%s)" % {t + 1: (rd[t]["p"] + 1, len(X.t044_on_steps(rd[t]["data"]))) for t in sorted(rd)})

    def loud(ch, ph, bar):
        v = [vv for tm, nn, vv in log.notes(ch=ch, after=int(t0 + (4 * ph + bar) * BAR - 5), before=int(t0 + (4 * ph + bar + 1) * BAR - 5))]
        return max(v) if v else None
    hat = (loud(4, first[2], 0), loud(4, first[2] + 1, 3))
    kick = (loud(0, first[0], 0), loud(0, first[0] + 1, 3))
    check(hat[0] and hat[1] and hat[0] < hat[1] - 4 and kick[0] == kick[1],
          "the hat comes in small and grows (its loudest hit %s, then %s); the kick whole from its first bar (%s)" % (hat[0], hat[1], kick[0]))
    check(any("SAGGA's proposal for its role is in" in ln for ln in pi.logs), "the garden says so: SAGGA's own proposals, nothing from outside")


def t_vita_pilota_sim():
    """0.45, THE PILOT AND THE LIFE OF THE VOICES, with the real firmware: the pilot leads its sections over a kick, a
    bass, a hat, chords and a pad; the hat and the chords are the garden's and live short lives with rests (the pad, the
    player's, keeps the melodic parts from being all the garden's: the last of a group never rests). Whatever the garden
    does, each phrase sounds as the pilot's section means it - nothing of a group the section rests is ever heard - and
    0.47.1: at the pilot's DROP the garden's voices are all there (until 0.47.0 one that rested slept on)"""
    X = _sim()
    BAR = X.BAR_MS
    PLAN = ["GROOVE", "DROP", "DROP", "BREAK", "BUILD", "DROP", "DROP", "BREAK", "DROP", "OUTRO"]
    ALLOW = {"GROOVE": {1, 2, 5}, "DROP": {1, 2, 5, 9, 10}, "BREAK": {9, 10}, "BUILD": {1, 5, 9, 10}, "OUTRO": {1, 2, 5, 9, 10}}
    MUST = {"GROOVE": {1, 2}, "DROP": {1, 2, 10}, "BREAK": {10}, "BUILD": {1, 10}, "OUTRO": set()}

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick (channel 1)
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat (channel 5)
        s.at(t, "sx", X.t044_frase(5, (0, 6, 16, 22), note=36)); t += 40         # T6 the bass (channel 2)
        s.at(t, "sx", X.t044_frase(8, (0, 3, 8, 11, 16, 19, 24, 27), note=72)); t += 60   # T9 the chords (channel 9)
        s.at(t, "sx", X.t044_frase(9, (4, 20), note=76)); t += 40                # T10 a pad, the player's (channel 10)
        t = X.vg_bars4(s, t + 100)
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        s.at(int(t_play + (4 * len(PLAN) - 2) * BAR + 300), "dump", 0)
        return t_play
    log, pi, frames, runs, t0 = cosim(X, setup, 4 * len(PLAN) + 1, [(5 * BAR + 300, 18), (5 * BAR + 400, 24)],
                                     cfg={"acqua": 0.0, "riposo": 1.0, "respiro": 1.0}, seed=9, pilot=PLAN)

    def chans(ph):
        a, b = t0 + ph * 4 * BAR + 10, t0 + (ph + 1) * 4 * BAR - 20
        return {(st & 15) + 1 for tm, st, d1, d2 in log.msgs if (st & 0xF0) == 0x90 and d2 and a <= tm < b}
    heard = [chans(ph) for ph in range(len(PLAN))]
    wrong = [(ph, PLAN[ph], sorted(heard[ph])) for ph in range(len(PLAN) - 1) if not (MUST[PLAN[ph]] <= heard[ph] <= ALLOW[PLAN[ph]])]
    check(not wrong, "every phrase sounds as the pilot's section means it: what must play does, nothing of a group it rests is heard (%s; not so: %s)"
          % ([sorted(h) for h in heard], wrong))
    es = [(round((tm - t0) / BAR, 1), tuple(m[5:8])) for tm, m in log.sysex if m[4] == 0x5A]
    rip = [(b, e[1]) for b, e in es if e[0] == M.MV_RIPOSO and e[2] == 0]
    check(len(rip) >= 1, "the garden's voices went to rest under the pilot (%s)" % rip)
    # 0.45.1: the hat's end was booked for the boundary the BREAK took the drums out at, and went by while the BREAK
    # and the BUILD kept it out. The DROP brings it back: it is not sent to rest a phrase later - it blooms again
    check(5 in heard[5] and 5 in heard[6] and not [1 for b, t in rip if t == 2 and b < 28],
          "the hat comes back with the DROP and plays both its phrases: an end that went by under a section is looked at anew (%s)" % [sorted(h) for h in heard[5:7]])
    trail = log.vtrail
    # 0.47.1, THE DROP CALLS EVERYBODY: the phrase a DROP lands with has every voice, and the one after it too
    lands = [ph for ph in range(1, len(PLAN)) if PLAN[ph] == "DROP" and PLAN[ph - 1] != "DROP"]
    missing = [(ph, sorted(ALLOW["DROP"] - heard[ph])) for ph in range(len(PLAN)) if PLAN[ph] == "DROP" and heard[ph] != ALLOW["DROP"]]
    check(len(lands) == 3 and not missing, "every DROP lands with everybody there, and nobody leaves at the end of its first phrase (%d land; missing: %s)" % (len(lands), missing))
    asleep = [(x["i"], PLAN[x["i"]]) for x in trail if x["i"] < len(PLAN) and PLAN[x["i"]] == "DROP" and (x["mute"] & 0x104)]
    check(not asleep, "... as the FM-1's own trail has it (%s)" % asleep[:3])
    refused = [(b, e) for b, e in es if e[0] in (M.MV_IN, M.MV_SWAP) and e[2] == 1]
    quiet_ok = all(not ({5} & heard[ph]) for ph in range(len(PLAN)) if PLAN[ph] == "BREAK")
    check(quiet_ok, "no hat in a BREAK, whatever its life said (the garden's IN refused there: %s)" % refused[:3])
    check(not any("woken by hand" in ln for ln in pi.logs),
          "the garden kept every rest through the pilot's sections: the FM-1 never ended one by itself, and nobody's hand did")


def band5(X, bars, hands=None):
    """0.47.1: a setup for cosim - the kick (T1), a hat (T3), a bass (T6), chords (T9), a lead (T8) and a pad (T10, the
    player's: so the melodic parts are not all the garden's), phrases of four bars, a dump in the first bar of every phrase
    and in its last; hands(s, at): what the hands do -> setup"""
    BAR = X.BAR_MS

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick (channel 1)
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat (channel 5)
        s.at(t, "sx", X.t044_frase(5, (0, 6, 16, 22), note=36)); t += 40         # T6 the bass (channel 2)
        s.at(t, "sx", X.t044_frase(7, (0, 3, 6, 10, 16, 19, 22, 26), note=84)); t += 60   # T8 the lead (channel 8)
        s.at(t, "sx", X.t044_frase(8, (0, 3, 8, 11, 16, 19, 24, 27), note=72)); t += 60   # T9 the chords (channel 9)
        s.at(t, "sx", X.t044_frase(9, (4, 20), note=76)); t += 40                # T10 a pad, the player's (channel 10)
        t = X.vg_bars4(s, t + 100)
        t = X.vg_on(s, t + 100)                                                  # the MOVES: black 4 is DROP
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        for ph in range(bars // 4):
            for b in (0, 3):
                s.at(int(t_play + (4 * ph + b) * BAR + 1200), "dump", 0)
        if hands:
            hands(s, lambda ph, b, ms=300: int(t_play + (4 * ph + b) * BAR + ms))
        return t_play
    return setup


def t_drop_mano_sim():
    """0.47.1, THE PLAYER'S OWN DROP WITH THE GARDEN, with the real firmware: a hat, a lead and the chords are the garden's
    and live short lives with long rests. The hands' DROP asked for early in a phrase, and one asked for in a phrase's last
    bar, when the garden has sent its moves already: at both boundaries everybody is there and at full voice, and the
    DROP's first phrase is whole - nobody withers in it, nobody goes out at its end"""
    X = _sim()
    BAR = X.BAR_MS
    GIVEN = {2: 5, 7: 8, 8: 9}                                   # track -> channel
    EARLY, LATE, PH = 5, 11, 15

    def hands(s, at):
        s.tap_key(at(EARLY, 1), X.bk(3))                         # the DROP, in the phrase's second bar
        s.tap_key(at(LATE, 3, 700), X.bk(3))                     # ... and in a phrase's last bar, late
    log, pi, frames, runs, t0 = cosim(X, band5(X, 4 * PH, hands), 4 * PH, [(1 * BAR + 300 + 80 * k, 16 + t) for k, t in enumerate(GIVEN)],
                                      cfg={"acqua": 0.0, "riposo": 1.0, "respiro": 1.0}, seed=4)
    v, g = log.viaggio, log.vvig
    state = lambda ph, last=0: {t: v[2 * ph + last]["states"][t] for t in GIVEN}
    cur = lambda ph, last=0: {t: g[2 * ph + last]["cur"][t] for t in GIVEN if v[2 * ph + last]["states"][t] == "I"}

    def heard(ph):
        a, b = t0 + ph * 4 * BAR + 10, t0 + (ph + 1) * 4 * BAR - 20
        return {(st & 15) + 1 for tm, st, d1, d2 in log.msgs if (st & 0xF0) == 0x90 and d2 and a <= tm < b}
    es = [(int((tm - t0) // BAR), tuple(m[5:8])) for tm, m in log.sysex if m[4] == 0x5A]
    before = {ph: [t + 1 for t in GIVEN if state(ph, 1)[t] != "I" or g[2 * ph + 1]["cur"][t] < 0] for ph in (EARLY, LATE)}
    check(all(before.values()), "before each DROP some voice of the garden's was out or going down (%s)" % before)
    asked = [t + 1 for b, (k, t, c) in es if b == 4 * LATE + 3 and k == M.MV_RIPOSO and c == 0]
    check(asked and not [1 for b, (k, t, c) in es if b == 4 * EARLY + 3 and k == M.MV_RIPOSO],
          "told in time, the garden asks for no rest at the DROP's boundary; the late one finds one in the queue (T%s)" % asked)
    for name, ph in (("asked for early", EARLY), ("asked for in the last bar", LATE)):
        for b in (0, 1):
            check(all(x == "I" for x in state(ph + 1, b).values()) and not any(cur(ph + 1, b).values()),
                  "a DROP %s, its phrase's %s bar: everybody in, at full voice (%s %s)" % (name, ("first", "last")[b], state(ph + 1, b), cur(ph + 1, b)))
        check(all(x == "I" for x in state(ph + 2).values()) and set(GIVEN.values()) <= heard(ph + 1) and set(GIVEN.values()) <= heard(ph + 2),
              "... nobody goes out at its end, and all of them are heard (%s, %s)" % (sorted(heard(ph + 1)), sorted(heard(ph + 2))))
    rests = [ph for ph in range(2, PH) if any(x != "I" for x in state(ph).values())]
    check(len(rests) >= 4, "... between a DROP and the other the voices rest as ever (phrases %s)" % rests)


def t_pilota_dopo_sim():
    """0.47.1, THE PILOT STARTED IN THE MIDDLE OF AN EVENING, with the real firmware: the garden has played alone for some
    phrases and some of its melodic voices rest when the pilot begins with GROOVE, the drums and the bass alone. Its first
    DROP brings in the player's tracks - and the garden's that rested since before the GROOVE too (the FM-1 refused them
    until 0.47.0: the section held their group until the DROP had run)"""
    X = _sim()
    BAR = X.BAR_MS
    GIVEN = {2: 5, 7: 8, 8: 9}
    START, PH = 5, 13                                            # the pilot's pad in phrase 5: GROOVE is phrase 6, the DROP phrase 8 ...
    taps = [(1 * BAR + 300 + 80 * k, 16 + t) for k, t in enumerate(GIVEN)] + [((4 * (START + 5) + 1) * BAR, 9)]   # ... BREAK 10: there its DROP pad
    log, pi, frames, runs, t0 = cosim(X, band5(X, 4 * PH), 4 * PH, taps, cfg={"acqua": 0.0, "riposo": 1.0, "respiro": 1.0}, seed=2,
                                      pilot=["GROOVE"], pilot_at=4 * START * BAR + BAR)   # (its own arc: the plan is made again as it comes in)
    v, g = log.viaggio, log.vvig
    state = lambda ph, last=0: {t: v[2 * ph + last]["states"][t] for t in GIVEN}
    asleep = [t + 1 for t in GIVEN if (g[2 * START + 1]["rest"] | g[2 * (START + 1)]["rest"]) >> t & 1]
    check([t for t in asleep if t in (8, 9)], "a lead or the chords of the garden's rest when the pilot begins (T%s)" % asleep)
    held = [t + 1 for t in GIVEN if g[2 * (START + 2)]["rest"] >> t & 1]
    check([t for t in held if t in (8, 9)] and pi.pil is not None, "... and in its GROOVE (T%s)" % held)
    D1, D2 = START + 3, START + 6                                 # after GROOVE; after BREAK (the drums held out, no BUILD between)
    drums = g[2 * (D2 - 1) + 1]["rest"] >> 2 & 1
    check(v[2 * (D2 - 1)]["states"][0] == "O" and drums, "a BREAK, the drums out by the section, the hat of the garden's resting (%s, %03X)" % (v[2 * (D2 - 1)]["states"], g[2 * (D2 - 1) + 1]["rest"]))
    for name, ph in (("after the GROOVE", D1), ("after a BREAK", D2)):
        check(all(x == "I" for x in state(ph).values()) and not any(g[2 * ph]["cur"][t] for t in GIVEN) and not g[2 * ph]["rest"],
              "the DROP %s: everybody in, at full voice, nobody rests (%s, %s)" % (name, state(ph), [g[2 * ph]["cur"][t] for t in GIVEN]))
    late = [round((tm - t0) / BAR, 1) for tm, m in log.sysex if m[4] == 0x5A and tuple(m[5:8])[0] in (M.MV_IN, M.MV_SWAP) and m[7] == 1 and int((tm - t0) // BAR) in (4 * D1 - 1, 4 * D2 - 1)]
    check(not late, "... no move of the garden's was refused at those boundaries (%s)" % late)


def t_un_fine_sim():
    """0.46.1, ONE OUTRO WHEN THE PILOT LEADS, with the real firmware, the real pilot and the garden: the pilot leads, the
    hat and the chords are the garden's and live short lives; a tap on the garden's pad 16 in a DROP - the pilot's
    OUTRO is asked: the next phrase is the melodic tracks alone and the transport stops at its end (until 0.46.0 the
    garden's own OUTRO began, and the pilot's next sections and its DROP brought back what it took out). From the tap on
    the garden sends no move of its own; both OUTRO pads are red, then lit, then dark; the tracks the pilot took out
    are back, the energy is the player's again"""
    X = _sim()
    BAR = X.BAR_MS
    PLAN = ["GROOVE", "DROP", "DROP", "BREAK", "BUILD", "DROP", "DROP", "DROP", "BREAK", "DROP", "OUTRO"]
    TAP, STOP = 21, 28                                          # the tap in phrase 6 (a DROP); OUTRO is phrase 7: bars 25-28

    def setup(s):
        t = 100
        s.at(t, "sx", X.t044_frase(0, range(0, 32, 4), note=60)); t += 40        # T1 the kick (channel 1)
        s.at(t, "sx", X.t044_frase(2, range(2, 32, 4), note=60)); t += 40        # T3 the hat (channel 5)
        s.at(t, "sx", X.t044_frase(5, (0, 6, 16, 22), note=36)); t += 40         # T6 the bass (channel 2)
        s.at(t, "sx", X.t044_frase(8, (0, 3, 8, 11, 16, 19, 24, 27), note=72)); t += 60   # T9 the chords (channel 9)
        s.at(t, "sx", X.t044_frase(9, (4, 20), note=76)); t += 40                # T10 a pad, the player's (channel 10)
        t = X.vg_bars4(s, t + 100)
        t_play = t + 400
        s.tap_btn(t_play, X.PLAY)
        s.at(int(t_play + (STOP + 1) * BAR + 300), "dump", 0)                    # [0] a bar after the stop
        s.at(int(t_play + (STOP + 5) * BAR + 300), "dump", 0)                    # [1] five bars after it
        return t_play
    log, pi, frames, runs, t0 = cosim(X, setup, STOP + 6, [(5 * BAR + 300, 18), (5 * BAR + 400, 24), (TAP * BAR + 300, 31)],
                                     cfg={"acqua": 0.0}, seed=9, pilot=PLAN)
    at = lambda bar, ms=0: t0 + bar * BAR + ms
    said = lambda text: [x for x in pi.logs if text in x]
    check(said("garden: OUTRO with the pilot leading: the pilot's OUTRO is asked for") and said("pilot: OUTRO asked for")
          and not pi.core.rules[M.R_FINE] and not said("the garden withers"),
          "the garden's pad 16 with the pilot leading: the pilot's OUTRO is asked for, the garden's own does not begin (%s)" % said("OUTRO asked for")[:1])

    def chans(a, b):
        return {(st & 15) + 1 for tm, st, d1, d2 in log.msgs if (st & 0xF0) == 0x90 and d2 and at(a, 10) <= tm < at(b, -20)}
    fine, after = chans(STOP - 4, STOP), {(st & 15) + 1 for tm, st, d1, d2 in log.msgs if (st & 0xF0) == 0x90 and d2 and tm >= at(STOP, 30)}
    check(10 in fine and not ({1, 2, 5} & fine) and {1, 2} <= chans(STOP - 8, STOP - 4),
          "the phrase after it is the pilot's OUTRO: the melodic tracks alone - no kick, no bass, no hat (%s after %s)" % (sorted(fine), sorted(chans(STOP - 8, STOP - 4))))
    check(not after and said("pilot: the piece is over"), "... and the transport stops at its end: nothing plays after it (%s)" % sorted(after))
    GM = (M.MV_IN, M.MV_SWAP, M.MV_OUT, M.MV_RIPOSO, M.MV_PROPONI)
    own = [(round((tm - t0) / BAR, 2), int(hx.split()[4], 16)) for tm, hx in frames if hx.startswith("7D 53 47 59") and int(hx.split()[4], 16) in GM]
    sown = [round((tm - t0) / BAR, 2) for tm, hx in frames if hx.startswith("7D 53 47 33")]
    check(len([1 for b, k in own if b < TAP]) >= 2 and not [1 for b, k in own if b >= TAP] and not [1 for b in sown if b >= TAP],
          "the garden was at work (%d moves of its own before the tap) and holds still from the tap to the end: none, and no sowing (%s)"
          % (len([1 for b, k in own if b < TAP]), [x for x in own if x[0] >= TAP]))
    check(said("holds still until the piece is over") and said("the garden goes on"), "... and says so; when the piece is over it goes on (%s)" % said("goes on")[:1])
    leds = [(tm, [int(x, 16) for x in hx.split()[4:36]]) for tm, hx in pi.out if hx.startswith("7D 53 47 54") and len(hx.split()) >= 36]
    def pads(bar, ms):                                          # (the pilot's pad 13, the garden's pad 16) as the grid has them then
        v = [x for tm, x in leds if tm <= at(bar, ms)]
        return (v[-1][12], v[-1][31]) if v else None
    check(pads(TAP, 250) == (0, 0) and pads(TAP + 1, 0) == (2, 2) and pads(STOP - 2, 0) == (1, 1) and pads(STOP + 2, 0) == (0, 0),
          "both OUTRO pads: dark before the tap, red while the OUTRO comes, lit while it plays, dark when the piece is over (%s %s %s %s)"
          % (pads(TAP, 250), pads(TAP + 1, 0), pads(STOP - 2, 0), pads(STOP + 2, 0)))
    v = log.viaggio
    ok = len(v) == 2
    check(ok and all(v[0]["states"][t] == "I" for t in (0, 5, 9)), "a bar after the stop the tracks the pilot's OUTRO took out are back (%s)" % (v[0]["states"] if ok else len(v)))
    check(ok and v[0]["target"] == 0 and v[1]["target"] == 50, "... and four bars after it the energy is the player's again (%s)" % ([x["target"] for x in v]))


def main():
    tests = [t_semi, t_mind, t_vita, t_fine_sentita, t_memoria, t_invecchiano, t_ritorno_pensato, t_ripresa, t_set, t_orologio, t_un_fine, t_drop, t_drop_mano, t_vento_zero, t_seat, t_bridge]
    only = os.environ.get("GIARDINO_ONLY")                    # GIARDINO_ONLY=t_vita_sim: that test alone
    if os.environ.get("SIM", "1") != "0":
        tests += [t_simulator, t_song, t_memoria_sim, t_ripresa_sim, t_indietro_sim, t_together, t_vita_sim, t_fine_sentita_sim, t_da_zero_sim,
                  t_vita_pilota_sim, t_drop_mano_sim, t_pilota_dopo_sim, t_un_fine_sim]
    for t in tests:
        if only and t.__name__ != only:
            continue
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
