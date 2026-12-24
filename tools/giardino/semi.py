# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.44: THE SEEDS (i semi) - what the garden is made of. (0.45: its manners - the backbone the wind keeps,
a line of its own for every track, a birth the ear can tell: the lines marked 0.45p came as a proposal from HUMUS's
author over 0.44's file, the ones marked 0.45 were added here.)

A seed is a pattern of the FM-1's exactly as the Pi reads it while it plays (SysEx 58: the 64 steps of the core, raw,
and the engines' record of them) with where it lived: its track, the track's loop, its role. Nothing here is made up:
every seed is a pattern that sounded in the set and ended - and a new pattern is BORN from one or two of them
(nasci): the steps of a parent fitted to the loop of the track it is for, maybe crossed with another's, then moved
a little by the wind (vento). A step keeps everything the player gave it - its notes and chord, velocity, length,
chance, ratchet, condition, nudge, ramp, TIE and SLIDE travel with the hit when it moves; its CC locks stay where
they are in time; a step with STEP LOCK is never touched (as EVOLVE and the dice leave it).

Pure functions and small classes, no I/O: the mind (giardino.py) and the tests use them."""
from __future__ import annotations

import base64
import hashlib
import math

STEPS = 64
STEP_SIZE = 22                    # sizeof (sq_step_t), firmware/src/sagga_seq_core.h: the layout below
TH_SIZE = 8                       # sizeof (sq_thpat_t): the engines' record (zeros: not the engines')
ON, SET, LOCK, XOFF, TIE, SLIDE, GHOST = 0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40
NOTE_NONE = 255
LANE_NONE = 255
POLY = 6
DRUMS, BASS, MELODIC = 0, 1, 2    # the groups (TRACCE)
KICK, SNARE, HAT, PERC, FBASS, CHORD, ARP = range(7)   # the role's family (TRACCE)
FAMILY_NAMES = ("cassa", "rullante", "hat", "percussioni", "basso", "accordi", "arpeggio")
# the steps of a beat by the track's division (SQ_DIV_*): where the strong steps are
BEAT_STEPS = {0: 1, 1: 1, 2: 1, 3: 1, 4: 2, 5: 3, 6: 2, 7: 4, 8: 3, 9: 4, 10: 6, 11: 8, 12: 12, 13: 5, 14: 5, 15: 5, 16: 7, 17: 7, 18: 7}
FULL_VEL = 86                     # a hit played this hard is a full one for THEORY on the FM-1 (sagga_theory.c tl_vclass: 2 or more)


class Step:
    """a step of the core (sq_step_t)"""
    __slots__ = ("notes", "vel", "length", "chance", "ratchet", "cond", "flags", "lanes", "nudge", "ramp")

    def __init__(self, raw=None):
        if raw is None:
            self.notes, self.vel, self.length, self.chance, self.ratchet, self.cond = [60], 100, 80, 100, 1, 0
            self.flags, self.lanes, self.nudge, self.ramp = 0, bytes([LANE_NONE] * 8), 0, 0
            return
        self.notes = [n for n in raw[0:POLY] if n != NOTE_NONE] or [60]
        self.vel, self.length, self.chance, self.ratchet, self.cond, self.flags = raw[6], raw[7], raw[8], raw[9], raw[10], raw[11]
        self.lanes = bytes(raw[12:20])
        self.nudge = raw[20] - 256 if raw[20] > 127 else raw[20]
        self.ramp = raw[21] - 256 if raw[21] > 127 else raw[21]

    @property
    def on(self):
        return bool(self.flags & ON)

    @property
    def locked(self):
        return bool(self.flags & LOCK)

    def copy(self):
        s = Step()
        s.notes, s.vel, s.length, s.chance, s.ratchet, s.cond = list(self.notes), self.vel, self.length, self.chance, self.ratchet, self.cond
        s.flags, s.lanes, s.nudge, s.ramp = self.flags, self.lanes, self.nudge, self.ramp
        return s

    def raw(self):
        notes = (list(self.notes)[:POLY] + [NOTE_NONE] * POLY)[:POLY]
        return bytes(notes + [self.vel & 127 or 1, self.length, self.chance, self.ratchet, self.cond, self.flags & 0x7F]) + self.lanes \
            + bytes([self.nudge & 0xFF, self.ramp & 0xFF])

    # what travels with a hit when it moves (the CC locks and STEP LOCK stay where they are)
    HIT_FLAGS = ON | SET | XOFF | TIE | SLIDE

    def take_hit(self, other):
        """this step plays what `other` played"""
        self.notes, self.vel, self.length, self.chance, self.ratchet, self.cond = list(other.notes), other.vel, other.length, other.chance, other.ratchet, other.cond
        self.nudge, self.ramp = other.nudge, other.ramp
        self.flags = (self.flags & ~Step.HIT_FLAGS) | (other.flags & Step.HIT_FLAGS)

    def clear_hit(self):
        d = Step()
        self.notes, self.vel, self.length, self.chance, self.ratchet, self.cond, self.nudge, self.ramp = d.notes, d.vel, d.length, d.chance, d.ratchet, d.cond, 0, 0
        self.flags &= ~Step.HIT_FLAGS

    def spans(self):
        """the steps the note lasts (a gate, a step and a half: 1)"""
        return self.length - 100 if self.length >= 102 else 1


def parse(data, sz=STEP_SIZE):
    """the 64 steps of a pattern as the FM-1 sent it"""
    if sz != STEP_SIZE or len(data) < STEPS * sz:
        raise ValueError("not a pattern of this core (%d bytes, steps of %d)" % (len(data), sz))
    return [Step(data[i * sz:(i + 1) * sz]) for i in range(STEPS)]


def loop_of(data, start, length, sz=STEP_SIZE):
    """the steps of the track's loop (copies: the flag off - they are the loop as it sounds)"""
    steps = parse(data, sz)
    start = max(0, min(STEPS - 1, start))
    length = max(1, min(STEPS - start, length))
    out = [s.copy() for s in steps[start:start + length]]
    for s in out:
        s.flags &= ~GHOST
    return out


def build(loop, start, sz=STEP_SIZE):
    """a pattern for the FM-1 (SysEx 33): the loop's steps where the track's loop is, nothing elsewhere, not the engines'"""
    if sz != STEP_SIZE:
        raise ValueError("steps of %d" % sz)
    row = [Step() for _ in range(STEPS)]
    for i, s in enumerate(loop):
        if 0 <= start + i < STEPS:
            row[start + i] = s
    return b"".join(s.raw() for s in row) + bytes(TH_SIZE)


def firma(loop):
    """what a loop is, in ten characters: two loops that sound the same have the same one"""
    h = hashlib.sha1()
    for s in loop:
        h.update(s.raw() if s.on else b"-")
    return h.hexdigest()[:10]


def hits(loop):
    return [i for i, s in enumerate(loop) if s.on]


def distance(a, b):
    """how far two loops are, 0 (the same hits and notes) to 1"""
    n = max(len(a), len(b), 1)
    d = 0.0
    for i in range(n):
        x, y = a[i % len(a)] if a else None, b[i % len(b)] if b else None
        xo, yo = bool(x and x.on), bool(y and y.on)
        if xo != yo:
            d += 1.0
        elif xo and sorted(x.notes) != sorted(y.notes):
            d += 0.5
    tot = max(1, len(set(hits(a)) | set(hits(b))))
    return min(1.0, d / tot)


def vclass(v):
    """how a hit is played, as the FM-1's THEORY hears it (sagga_theory.c tl_vclass): 0 a ghost, 1 soft, 2 full, 3 an accent"""
    return 0 if v < 56 else 1 if v < FULL_VEL else 2 if v < 112 else 3


def scarto(a, b):
    """0.45: how much of one loop the EAR finds changed in the other, counted in hits: a hit that is there or is not
    counts one; a hit with other notes, another ratchet, another length or played another way (ghost, soft, full,
    accent) counts half. A loop against itself twice over: nothing."""
    if not a or not b:
        return float(len(hits(a)) + len(hits(b)))
    d = 0.0
    for i in range(max(len(a), len(b))):
        x, y = a[i % len(a)], b[i % len(b)]
        if x.on != y.on:
            d += 1.0
        elif x.on and (sorted(x.notes) != sorted(y.notes) or x.ratchet != y.ratchet or x.spans() != y.spans() or vclass(x.vel) != vclass(y.vel)):
            d += 0.5
    return d


def udibile(a, b):
    """0.45: does the ear take them for two patterns? One whole hit's worth of difference at least, and an eighth of
    their hits: a ghost more is a variation of a kick of four, not of a hat of sixteen"""
    return scarto(a, b) >= max(1.0, max(len(hits(a)), len(hits(b))) / 8.0)


def pitches(loop):
    """the pitches a loop uses, low to high"""
    return sorted({n for s in loop if s.on for n in s.notes})


def median_pitch(loop):
    p = sorted(n for s in loop if s.on for n in s.notes)
    return p[len(p) // 2] if p else None


def covered(loop, i):
    """step i sounds under a long note that began before it"""
    n = len(loop)
    for k in range(1, n):
        j = (i - k) % n
        if loop[j].on:
            return loop[j].spans() > k
    return False


def fit(loop, length, rng):
    """a loop for a track `length` steps long: one that is longer gives a window of it (on a bar of sixteen when it can),
    a shorter one goes round again"""
    n = len(loop)
    if n == length:
        return [s.copy() for s in loop]
    if n > length:
        if length % 16 == 0 and n % 16 == 0:
            k = rng.randrange(n // 16 - length // 16 + 1) * 16
        else:
            k = rng.randrange(n - length + 1)
        return [s.copy() for s in loop[k:k + length]]
    return [loop[i % n].copy() for i in range(length)]


# ------------------------------------------------------------------------------------------------ the backbone (proposal for 0.45)
FULL_SHARE = 0.8                  # a hit this loud against the loop's loudest is a full one


def ossatura(loop, beat, fam=None):
    """THE BACKBONE: the hits the wind never moves, drops or makes softer - THEORY's own rule (0.39, MUTATE: a full hit
    on the beat or on the off-beat is not touched). A full hit (0.8 of the loop's loudest, or more) on the beat or
    half-way to the next one; every hit of a kick on the beat; a step with STEP LOCK."""
    on = hits(loop)
    if not on:
        return set()
    full = min(FULL_VEL, FULL_SHARE * max(loop[i].vel for i in on))   # (0.45: what MUTATE calls full on the FM-1 is full here too)
    half = max(1, beat // 2)
    return {i for i in on if loop[i].locked or (i % half == 0 and loop[i].vel >= full) or (fam == KICK and i % beat == 0)}


def profilo(loop):
    """what kind of part a loop is: (hits a step, the share of its hits that are long notes)"""
    on = hits(loop)
    if not on:
        return 0.0, 0.0
    return len(on) / float(len(loop)), sum(1 for i in on if loop[i].spans() >= 2) / float(len(on))


def durata(loop):
    """how long its notes are, in steps, on the average (a pad: many; a stab, a drum: one)"""
    on = hits(loop)
    return sum(loop[i].spans() for i in on) / float(len(on)) if on else 0.0


def simile(a, b):
    """two loops do the same job - about as busy (within 1.7 times), about as long in their notes: a pad is not a stab,
    an open hat is not the sixteenths of the closed one, whatever family the FM-1 files them under"""
    da, la = profilo(a)
    db, lb = profilo(b)
    if da <= 0 or db <= 0:
        return False
    return max(da, db) / min(da, db) <= 1.7 and abs(la - lb) <= 0.34


# ------------------------------------------------------------------------------------------------ the wind's small moves
def _weak_first(loop, idx, beat):
    """the hits of idx, those off the beat and the soft ones more often (a list to draw from)"""
    out = []
    for i in idx:
        w = 1 + (2 if i % beat else 0) + (1 if loop[i].vel < 80 else 0)
        out += [i] * w
    return out


def op_move(loop, rng, beat, keep_beats=False, keep=()):
    """a hit a step earlier or later, to a place that is free (never one of the backbone `keep`)"""
    idx = [i for i in hits(loop) if not loop[i].locked and not (keep_beats and i % beat == 0) and i not in keep]
    rng.shuffle(idx)
    n = len(loop)
    for i in _weak_first(loop, idx, beat)[:12] if idx else []:
        for d in rng.sample((-1, 1, -2, 2), 4):
            j = (i + d) % n
            if loop[j].on or loop[j].locked or covered(loop, j):
                continue
            loop[j].take_hit(loop[i])
            loop[i].clear_hit()
            return True
    return False


def op_drop(loop, rng, beat, least, keep_beats=False, keep=()):
    """a hit less - never the last ones, a beat's own last, one of the backbone `keep`"""
    idx = [i for i in hits(loop) if not loop[i].locked and not (keep_beats and i % beat == 0) and i not in keep]
    if len(hits(loop)) <= least or not idx:
        return False
    i = rng.choice(_weak_first(loop, idx, beat))
    if i == min(hits(loop)) and i % beat == 0 and rng.random() < 0.8:     # (the first beat stays, most times)
        return False
    loop[i].clear_hit()
    return True


def op_add(loop, rng, beat, most, pool=None, ghost=False):
    """a hit more: softer (ghost: a ghost, as THEORY's new hits are), next to one that is there, with its notes (a
    melodic one: or a note of the pool near it)"""
    idx = hits(loop)
    if not idx or len(idx) >= most:
        return False
    n = len(loop)
    free = [j for j in range(n) if not loop[j].on and not loop[j].locked and not covered(loop, j)]
    near = [j for j in free if loop[(j - 1) % n].on or loop[(j + 1) % n].on] or free
    if not near:
        return False
    j = rng.choice(near)
    src = next((loop[(j - k) % n] for k in range(1, n + 1) if loop[(j - k) % n].on and not loop[(j - k) % n].locked), None) \
        or next((loop[(j - k) % n] for k in range(1, n + 1) if loop[(j - k) % n].on), None)
    if src is None:
        return False
    loop[j].take_hit(src)
    loop[j].vel = max(1, min(127, int(src.vel * (rng.uniform(0.4, 0.6) if ghost else rng.uniform(0.55, 0.8)))))
    if loop[j].length > 100:
        loop[j].length = 80
    loop[j].flags &= ~(TIE | SLIDE)
    loop[j].ratchet = 1
    if pool and len(loop[j].notes) == 1 and rng.random() < 0.5:
        loop[j].notes = [_near(pool, loop[j].notes[0], rng)]
    return True


def _same_hit(a, b):
    return a.on and b.on and a.vel == b.vel and a.ratchet == b.ratchet and a.length == b.length and sorted(a.notes) == sorted(b.notes)


def op_rotate(loop, rng, beat, keep=None):
    """the whole loop turned by half a beat or a beat (the steps with STEP LOCK stay). keep: only a turn that leaves the
    backbone as it is - every hit of it gets the same hit again (a plain pulse of eighths turned by a beat)"""
    free = [i for i in range(len(loop)) if not loop[i].locked]
    if len(free) != len(loop) or len(hits(loop)) < 2:
        return False
    d = rng.choice([max(1, beat // 2), beat, -max(1, beat // 2), -beat])
    if keep is not None and not all(_same_hit(loop[(i - d) % len(loop)], loop[i]) for i in keep):
        return False                                       # (what would land on a hit of the backbone is not that very hit)
    old = [s.copy() for s in loop]
    n = len(loop)
    for i in range(n):
        src = old[(i - d) % n]
        if src.on:
            loop[i].take_hit(src)
        else:
            loop[i].clear_hit()
    return True


def op_halves(loop, rng, beat, keep=None):
    """the two halves change places (keep: only when the backbone of the two halves is the same, hit for hit)"""
    n = len(loop)
    if n < 8 or n % 2 or any(s.locked for s in loop):
        return False
    h = n // 2
    if keep is not None and not all(_same_hit(loop[(i + h) % n], loop[i]) for i in keep):
        return False
    a, b = [s.copy() for s in loop[:h]], [s.copy() for s in loop[h:]]
    if firma(a) == firma(b):
        return False
    for i in range(h):
        for dst, src in ((loop[i], b[i]), (loop[h + i], a[i])):
            if src.on:
                dst.take_hit(src)
            else:
                dst.clear_hit()
    return True


def op_accents(loop, rng, beat, keep=()):
    """some hits louder or softer (not the backbone's: a full hit made softer is no backbone at the next birth)"""
    idx = [i for i in hits(loop) if not loop[i].locked and i not in keep]
    if not idx:
        return False
    for i in rng.sample(idx, min(len(idx), rng.randint(1, 3))):
        loop[i].vel = max(1, min(127, loop[i].vel + rng.choice((-1, 1)) * rng.randint(8, 20)))
    return True


def op_ratchet(loop, rng, beat, keep=()):
    """a hit of two (or one that was, plain again)"""
    idx = [i for i in hits(loop) if not loop[i].locked and loop[i].length <= 100 and i not in keep]
    if not idx:
        return False
    i = rng.choice(_weak_first(loop, idx, beat))
    loop[i].ratchet = 1 if loop[i].ratchet > 1 else 2
    return True


def _near(pool, note, rng):
    """a neighbour of `note` among the pitches of the pool"""
    if not pool:
        return note
    k = min(range(len(pool)), key=lambda i: abs(pool[i] - note))
    k2 = max(0, min(len(pool) - 1, k + rng.choice((-1, 1, -2, 2))))
    return pool[k2] if pool[k2] != note or len(pool) == 1 else pool[max(0, min(len(pool) - 1, k + (1 if k2 <= k else -1)))]


def op_pitch(loop, rng, beat, pool, keep=()):
    """a note to its neighbour among the notes the parents play"""
    idx = [i for i in hits(loop) if not loop[i].locked and len(loop[i].notes) == 1 and i not in keep]
    if not idx or len(pool) < 2:
        return False
    i = rng.choice(idx)
    new = _near(pool, loop[i].notes[0], rng)
    if new == loop[i].notes[0]:
        return False
    loop[i].notes = [new]
    return True


def op_octave(loop, rng, beat, pool, keep=()):
    """a hit an octave up or down, inside the range the parents play (an octave more at the most)"""
    idx = [i for i in hits(loop) if not loop[i].locked and i not in keep]
    if not idx or not pool:
        return False
    i = rng.choice(idx)
    d = rng.choice((-12, 12))
    new = [n + d for n in loop[i].notes]
    if min(new) < max(0, pool[0] - 12) or max(new) > min(127, pool[-1] + 12):
        return False
    loop[i].notes = new
    return True


def op_swap_notes(loop, rng, beat, pool, keep=()):
    """two hits change their notes"""
    idx = [i for i in hits(loop) if not loop[i].locked and i not in keep]
    if len(idx) < 2:
        return False
    i, j = rng.sample(idx, 2)
    if sorted(loop[i].notes) == sorted(loop[j].notes):
        return False
    loop[i].notes, loop[j].notes = loop[j].notes, loop[i].notes
    return True


# ------------------------------------------------------------------------------------------------ two parents
def cross_melodic(a, b, rng):
    """the rhythm of a - where it plays, how long, how loud - with the notes of b, in b's order, in a's register"""
    seq = [list(s.notes) for s in b if s.on]
    if not seq:
        return False
    ma, mb = median_pitch(a), median_pitch(b)
    shift = 12 * round((ma - mb) / 12.0) if ma is not None and mb is not None else 0
    k = rng.randrange(len(seq))
    changed = False
    for s in a:
        if s.on and not s.locked:
            notes = [max(0, min(127, n + shift)) for n in seq[k % len(seq)]]
            k += 1
            if sorted(notes) != sorted(s.notes):
                changed = True
            s.notes = notes[:POLY]
    return changed


def cross_halves(a, b, rng):
    """the first half of a, the second of b"""
    n = len(a)
    if n < 4 or len(b) != n or any(s.locked for s in a[n // 2:]):
        return False
    changed = False
    for i in range(n // 2, n):
        if b[i].on != a[i].on or (b[i].on and sorted(b[i].notes) != sorted(a[i].notes)):
            changed = True
        if b[i].on:
            a[i].take_hit(b[i])
        else:
            a[i].clear_hit()
    return changed


def to_drum(loop, note):
    """every hit plays the track's own drum"""
    for s in loop:
        if s.on and not s.locked:
            s.notes = [note]


def to_register(loop, median):
    """the loop moved by octaves to where the track plays"""
    m = median_pitch(loop)
    if m is None or median is None:
        return
    shift = 12 * round((median - m) / 12.0)
    if not shift:
        return
    for s in loop:
        if s.on and not s.locked:
            new = [n + shift for n in s.notes]
            if min(new) >= 0 and max(new) <= 127:
                s.notes = new


def localize(loop, group, pen=None, median=None):
    """a parent that lived on another track made this track's own: a drum's hits play the track's drum (its PEN); a
    melodic part moves by octaves to where the track plays"""
    if group == DRUMS:
        if pen is not None:
            to_drum(loop, pen)
    else:
        to_register(loop, median)
    return loop


def nasci(rng, target, parent, other=None, vento=0.3):
    """A new loop for the track `target` (dict: length, div, group, family; h0: the hits of the pattern its line began
    from) from the loop `parent` (and `other`, a second parent, or None) - both the track's own already (localize).
    vento 0: the parent as it was, fitted to the track (a RETURN); more: more of the wind's moves. Returns (loop, how) -
    how says in a few words what was done.
    0.45 (0.45p): the wind keeps THE BACKBONE (ossatura): it moves, drops and adds light hits only; a bass keeps
    the notes of its backbone, chords keep their notes; the hits stay within 0.6 .. 1.5 of the line's first pattern,
    however many generations go by."""
    n = max(1, min(STEPS, int(target["length"])))
    beat = BEAT_STEPS.get(target.get("div", 9), 4)
    drum = target.get("group") == DRUMS
    fam = target.get("family", PERC if drum else ARP)
    child = fit(parent, n, rng)
    how = []
    o = fit(other, n, rng) if other is not None else None
    if o is not None and not drum:
        to_register(o, median_pitch(child))               # (the second parent where the first one plays)
    if o is not None:
        if drum or fam in (FBASS, CHORD):                 # (a bass keeps the notes under its rhythm, chords their notes)
            if cross_halves(child, o, rng):
                how.append("due metà")
        elif rng.random() < 0.6:
            if cross_melodic(child, o, rng):
                how.append("ritmo e note")
        elif cross_halves(child, o, rng):
            how.append("due metà")
    if vento > 0:
        base = len(hits(child))
        h0 = int(target.get("h0") or base)                # the hits of the pattern this line began from
        least, most = max(1, min(base, -(-h0 * 6 // 10))), max(base, h0 + 1, h0 * 3 // 2)
        pool = sorted(set(pitches(child)) | set(pitches(o) if o is not None else []))
        keep = ossatura(child, beat, fam)                 # what the wind leaves alone
        firm = keep if fam != ARP else set()              # (a lead, an arpeggio: the wind may change the note of any hit)
        if drum:
            ops = [(3, lambda: op_move(child, rng, beat, keep=keep)),
                   (2, lambda: op_add(child, rng, beat, most, ghost=True)),
                   (2, lambda: op_drop(child, rng, beat, least, keep=keep)),
                   (2, lambda: op_accents(child, rng, beat, keep=keep))]
            if fam in (HAT, PERC):
                ops += [(1, lambda: op_rotate(child, rng, beat, keep=keep)), (1, lambda: op_ratchet(child, rng, beat, keep=keep)),
                        (1, lambda: op_halves(child, rng, beat, keep=keep))]
        elif fam == CHORD:                                # chords keep their notes: the rhythm's light hits move
            ops = [(3, lambda: op_move(child, rng, beat, keep=keep)),
                   (2, lambda: op_add(child, rng, beat, most, None, ghost=True)),
                   (2, lambda: op_drop(child, rng, beat, least, keep=keep)),
                   (2, lambda: op_accents(child, rng, beat, keep=keep))]
        else:
            ops = [(3, lambda: op_pitch(child, rng, beat, pool, keep=firm)),
                   (2, lambda: op_swap_notes(child, rng, beat, pool, keep=firm)),
                   (2, lambda: op_move(child, rng, beat, keep=keep)),
                   (1, lambda: op_octave(child, rng, beat, pool, keep=firm)),
                   (1, lambda: op_add(child, rng, beat, most, pool, ghost=True)),
                   (1, lambda: op_drop(child, rng, beat, least, keep=keep)),
                   (1, lambda: op_accents(child, rng, beat, keep=keep)),
                   (1, lambda: op_halves(child, rng, beat, keep=keep))]
        want = max(1, int(round(vento * 4.0 * max(1.0, n / 16.0) * rng.uniform(0.6, 1.4))))
        bag = [f for w, f in ops for _ in range(w)]
        done = 0
        for _ in range(want * 6):
            if done >= want:
                break
            if rng.choice(bag)():
                done += 1
        if done:
            how.append("%d variazion%s" % (done, "e" if done == 1 else "i"))      # (0.47: "3 mosse del vento" until 0.46)
    if not hits(child):                                   # (never an empty one: the parent as it was)
        child = fit(parent, n, rng)
        how = ["com'era"]
    return child, ", ".join(how) or "com'era"


# ------------------------------------------------------------------------------------------------ the humus
def b64(data):
    return base64.b64encode(bytes(data)).decode("ascii")


def unb64(text):
    return base64.b64decode(text.encode("ascii"))


class Humus:
    """The seeds of the set: the patterns that sounded and ended. A seed (a dict): id (firma of its loop), data (the raw
    pattern, base64), start, length, div, sz, track, group, family, origin ("finito": another pattern took its place;
    "uscito": its track went silent; "riscritto": a hand wrote over it; "giardino": a voice of the garden died;
    "raccolto": the player kept it), born (the clock when it came), deaths (how many times it ended), kept, parents
    (the ids it was born from, a garden's voice), gen (its generation in the garden: 0 the player's own), old (of a
    set before this one)."""

    def __init__(self, cap=256):
        self.cap = cap
        self.semi = {}

    def __len__(self):
        return len(self.semi)

    def add(self, data, start, length, div, sz, track, group, family, origin, now, parents=(), gen=0, kept=False, h0=None):
        loop = loop_of(data, start, length, sz)
        if not hits(loop):
            return None
        sid = firma(loop)
        s = self.semi.get(sid)
        if s is not None:                                  # it ended once more: the same seed, fresh again
            s["deaths"] += 1
            s["born"] = now
            s["old"] = False
            s["kept"] = s["kept"] or kept
            if origin == "raccolto":
                s["origin"] = origin
            return sid
        self.semi[sid] = dict(id=sid, data=b64(data), start=start, length=length, div=div, sz=sz, track=track, group=group, family=family,
                              origin=origin, born=now, deaths=1, kept=bool(kept), parents=list(parents)[:2], gen=int(gen), old=False,
                              h0=int(h0 or len(hits(loop))))
        self._trim()
        return sid

    def _trim(self):
        while len(self.semi) > self.cap:
            loose = [s for s in self.semi.values() if not s["kept"]]
            if not loose:
                break
            del self.semi[min(loose, key=lambda s: s["born"])["id"]]

    def loop(self, sid):
        s = self.semi[sid]
        return loop_of(unb64(s["data"]), s["start"], s["length"], s["sz"])

    def newest(self):
        """the time of the newest seed (None: there is none)"""
        return max((s["born"] for s in self.semi.values()), default=None)

    def shift(self, seconds):
        """every seed's time moved by as many seconds: the clock they were stamped with has started again from another
        time (Giardino.load). Their order and the ages they have among themselves stay"""
        for s in self.semi.values():
            s["born"] += seconds

    def new_set(self):
        """another set begins: what was not kept goes; what was kept is of a set before"""
        self.semi = {k: s for k, s in self.semi.items() if s["kept"]}
        for s in self.semi.values():
            s["old"] = True

    def candidates(self, target, now, track, ref=None, innesto=0.25):
        """the seeds a voice for `target` (group, family) on `track` may be born from: [(weight, seed)]. The fresh ones
        more, the kept ones twice; a kick and a snare only from their own kind.
        0.45 (0.45p), A LINE OF ITS OWN: `ref` is the loop the track plays (or played last). With one, the track's
        own seeds first (4), and a seed of ANOTHER track only if it is of the same family and does the same job (simile:
        as busy, notes as long), at 4 x innesto (0: never - the player grafts by hand). Without one (an empty track,
        asked for with a tap) as 0.44: its family's (3), then its group's (1)."""
        out = []
        g, f = target.get("group"), target.get("family")
        for s in self.semi.values():
            if s["group"] != g:
                continue
            if s["track"] == track:
                w = 4.0
            elif ref is not None:
                if s["family"] != f or innesto <= 0 or not simile(ref, loop_of(unb64(s["data"]), s["start"], s["length"], s["sz"])):
                    continue
                w = 4.0 * innesto
            elif s["family"] == f:
                w = 3.0
            elif g == DRUMS and (f in (KICK, SNARE) or s["family"] in (KICK, SNARE)):
                continue
            else:
                w = 1.0
            age_min = max(0.0, (now - s["born"]) / 60.0)
            w *= 0.4 + 0.6 * (0.5 ** (age_min / 20.0))    # (half as fresh every twenty minutes; never under 0.4: the set's past comes back)
            if s["kept"]:
                w *= 2.0
            if s["old"]:
                w *= 0.5
            out.append((w, s))
        return out

    def to_list(self):
        return sorted(self.semi.values(), key=lambda s: s["born"])

    def load(self, items):
        self.semi = {}
        for s in items or []:
            try:
                if not isinstance(s, dict) or not hits(loop_of(unb64(s["data"]), int(s["start"]), int(s["length"]), int(s["sz"]))):
                    continue
                d = dict(id=str(s["id"]), data=str(s["data"]), start=int(s["start"]), length=int(s["length"]), div=int(s["div"]), sz=int(s["sz"]),
                         track=int(s["track"]), group=int(s["group"]), family=int(s["family"]), origin=str(s.get("origin", "finito")),
                         born=_time(s.get("born")), deaths=int(s.get("deaths", 1)), kept=bool(s.get("kept")),
                         parents=[str(x) for x in (s.get("parents") or [])][:2], gen=int(s.get("gen", 0)), old=bool(s.get("old")),
                         h0=int(s.get("h0") or len(hits(loop_of(unb64(s["data"]), int(s["start"]), int(s["length"]), int(s["sz"]))))))
            except (KeyError, ValueError, TypeError):
                continue
            self.semi[d["id"]] = d
        self._trim()


def _time(x):
    """a seed's time as the card kept it: a number, or 0 (long ago) for anything else - a time that is no number would
    put the seed before or after every other for ever"""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return 0.0
    return x if math.isfinite(x) else 0.0


def pick(rng, weighted):
    """one of [(weight, thing)] by its weight (None if there is none)"""
    tot = sum(w for w, _ in weighted)
    if tot <= 0:
        return None
    x = rng.uniform(0, tot)
    for w, th in weighted:
        x -= w
        if x <= 0:
            return th
    return weighted[-1][1]
