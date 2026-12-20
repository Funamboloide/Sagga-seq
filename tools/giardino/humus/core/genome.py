# SPDX-License-Identifier: GPL-3.0-only
"""Genomes: the DNA of an organism.

A genome is one or more lanes of steps. Drum genomes ("ritmo") have one lane
per drum kind (kick, clap, hat...). Melodic genomes have a single lane whose
steps carry a pitch selector:

* basso / melodia: ``deg`` = scale steps above the current chord root
  (chord tones are 0, 2, 4, 6), ``oct`` = octave offset.
* accordi / tappeto: ``deg`` = chord degree offset from the current chord
  (normally 0), voicing comes from ``params``.

Every step has a ``layer``: 0 is the core that appears first and leaves last,
higher layers are added as the organism grows (and in COLTIVATO mode they
enter and leave on phrase boundaries).
"""
from __future__ import annotations

import copy
import random
import uuid
from dataclasses import dataclass, field, asdict
from typing import Any

ROLES = ["ritmo", "basso", "accordi", "melodia", "tappeto"]
ROLE_LABEL = {"ritmo": "RITMO", "basso": "BASSO", "accordi": "ACCORDI", "melodia": "MELODIA", "tappeto": "TAPPETO"}

# drum lane kinds and how they behave in arrangement sections
DRUM_KINDS = ["kick", "snare", "clap", "rim", "hat", "openhat", "shaker", "perc", "tom", "crash", "ride", "fx"]
KICK_LIKE = {"kick"}
BACKBEAT = {"snare", "clap", "rim"}
CYMBALS = {"hat", "openhat", "shaker", "ride", "crash"}


@dataclass
class Step:
    on: bool = False
    p: float = 1.0        # probability 0..1
    vel: float = 0.8      # 0..1
    gate: float = 0.5     # fraction of the step (>1 sustains over next steps)
    deg: int = 0
    oct: int = 0
    rat: int = 1          # ratchet repeats inside the step
    off: float = 0.0      # micro timing, fraction of a step (-0.5..0.5)
    layer: int = 0
    slide: bool = False   # legato into the next note

    def to_list(self) -> list:
        return [int(self.on), round(self.p, 3), round(self.vel, 3), round(self.gate, 3), self.deg, self.oct,
                self.rat, round(self.off, 3), self.layer, int(self.slide)]

    @classmethod
    def from_list(cls, v: list) -> "Step":
        return cls(bool(v[0]), float(v[1]), float(v[2]), float(v[3]), int(v[4]), int(v[5]),
                   int(v[6]), float(v[7]), int(v[8]), bool(v[9]))


@dataclass
class Lane:
    kind: str = "note"
    steps: list[Step] = field(default_factory=list)
    div: int = 24

    @property
    def length(self) -> int:
        return len(self.steps)

    def hits(self) -> int:
        return sum(1 for s in self.steps if s.on)

    def to_dict(self) -> dict:
        return {"kind": self.kind, "div": self.div, "steps": [s.to_list() for s in self.steps]}

    @classmethod
    def from_dict(cls, d: dict) -> "Lane":
        return cls(d.get("kind", "note"), [Step.from_list(v) for v in d.get("steps", [])], int(d.get("div", 24)))


@dataclass
class Genome:
    role: str
    species: str
    lanes: list[Lane]
    params: dict[str, Any] = field(default_factory=dict)
    name: str = ""
    gen: int = 0
    parents: list[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    origin: str = "generato"

    # -- helpers -------------------------------------------------------
    @property
    def max_layer(self) -> int:
        top = 0
        for lane in self.lanes:
            for s in lane.steps:
                if s.on and s.layer > top:
                    top = s.layer
        return top

    def total_hits(self) -> int:
        return sum(l.hits() for l in self.lanes)

    def clone(self, keep_id: bool = False) -> "Genome":
        g = copy.deepcopy(self)
        if not keep_id:
            g.id = uuid.uuid4().hex[:10]
        return g

    def to_dict(self) -> dict:
        return {"id": self.id, "role": self.role, "species": self.species, "name": self.name, "gen": self.gen,
                "parents": list(self.parents), "origin": self.origin, "params": dict(self.params),
                "lanes": [l.to_dict() for l in self.lanes]}

    @classmethod
    def from_dict(cls, d: dict) -> "Genome":
        return cls(role=d["role"], species=d.get("species", "selvatico"),
                   lanes=[Lane.from_dict(l) for l in d.get("lanes", [])], params=dict(d.get("params", {})),
                   name=d.get("name", ""), gen=int(d.get("gen", 0)), parents=list(d.get("parents", [])),
                   id=d.get("id") or uuid.uuid4().hex[:10], origin=d.get("origin", "generato"))

    def summary(self) -> dict:
        return {"id": self.id, "name": self.name, "role": self.role, "species": self.species, "gen": self.gen,
                "origin": self.origin, "length": max((l.length for l in self.lanes), default=0),
                "lanes": len(self.lanes), "hits": self.total_hits()}


# ---------------------------------------------------------------------------
# Pattern DSL used by the species library
# ---------------------------------------------------------------------------
# drums:  X accent, x normal, o soft, g ghost (p .5), ? maybe (p .5), r roll (ratchet 2), . rest
# bass:   R root accent, r root, O octave, o octave soft, 3 5 7 chord tones, 2 4 6 scale steps,
#         b approach below, a approach above, _ sustain previous, ~ slide into next, . rest
# chords: X accent, x hit, o soft, _ sustain, . rest
VEL = {"X": 1.0, "x": 0.82, "o": 0.62, "g": 0.38, "?": 0.75, "r": 0.8}


def drum_lane(kind: str, pattern: str, layer: int, div: int = 24, p: float = 1.0,
              ghost_layer: int | None = None) -> Lane:
    steps = []
    for ch in pattern:
        if ch in ".-":
            steps.append(Step(on=False))
            continue
        st = Step(on=True, vel=VEL.get(ch, 0.8), p=p, gate=0.3, layer=layer)
        if ch == "g":
            st.p = 0.55 * p
            st.layer = layer + 1 if ghost_layer is None else ghost_layer
        elif ch == "?":
            st.p = 0.5 * p
            st.layer = layer + 1 if ghost_layer is None else ghost_layer
        elif ch == "r":
            st.rat = 2
        steps.append(st)
    return Lane(kind, steps, div)


BASS_TONES = {"R": (0, 0, 1.0), "r": (0, 0, 0.78), "O": (0, 1, 0.95), "o": (0, 1, 0.7),
              "3": (2, 0, 0.8), "5": (4, 0, 0.82), "7": (6, 0, 0.78), "2": (1, 0, 0.75),
              "4": (3, 0, 0.75), "6": (5, 0, 0.75), "b": (-1, 0, 0.7), "a": (1, 0, 0.7),
              "L": (0, -1, 0.95)}


def melodic_lane(pattern: str, div: int = 24, gate: float = 0.55, layer_of=None) -> Lane:
    """Bass/lead DSL -> lane. `layer_of(i, ch)` may assign layers per step."""
    steps: list[Step] = []
    for i, ch in enumerate(pattern):
        if ch == "_" and steps:
            # extend the last sounding note
            for prev in reversed(steps):
                if prev.on:
                    prev.gate += 1.0
                    break
            steps.append(Step(on=False))
            continue
        if ch == "~" and steps:
            for prev in reversed(steps):
                if prev.on:
                    prev.slide = True
                    break
            steps.append(Step(on=False))
            continue
        if ch not in BASS_TONES:
            steps.append(Step(on=False))
            continue
        deg, octv, vel = BASS_TONES[ch]
        layer = layer_of(i, ch) if layer_of else 0
        steps.append(Step(on=True, deg=deg, oct=octv, vel=vel, gate=gate, layer=layer))
    return Lane("note", steps, div)


def chord_lane(pattern: str, div: int = 24, gate: float = 0.4, layer_of=None) -> Lane:
    steps: list[Step] = []
    for i, ch in enumerate(pattern):
        if ch == "_" and steps:
            for prev in reversed(steps):
                if prev.on:
                    prev.gate += 1.0
                    break
            steps.append(Step(on=False))
            continue
        if ch in "Xxo":
            layer = layer_of(i, ch) if layer_of else 0
            steps.append(Step(on=True, vel=VEL[ch], gate=gate, layer=layer))
        else:
            steps.append(Step(on=False))
    return Lane("chord", steps, div)


# ---------------------------------------------------------------------------
# Mutation and crossover
# ---------------------------------------------------------------------------

TARGET_DENSITY = {"ritmo": 0.35, "basso": 0.3, "accordi": 0.18, "melodia": 0.4, "tappeto": 0.08}


def _add_probability(lane: Lane, target: float) -> float:
    """Probability that a density mutation adds rather than removes."""
    if not lane.steps:
        return 0.5
    density = lane.hits() / lane.length
    x = (target - density) * 8.0
    return max(0.1, min(0.9, 0.5 + x / 2))


def _pick(rng: random.Random, items):
    return items[rng.randrange(len(items))] if items else None


def mutate(g: Genome, rng: random.Random, amount: float, forma: float) -> list[str]:
    """Mutate in place. `amount` 0..1 is how much; `forma` 0 wild .. 1 cultivated.

    In cultivated mode the core (layer 0) is protected and only ornaments
    change; in wild mode everything can drift, including lengths.
    Returns a list of human-readable mutation names (for the display log).
    """
    done: list[str] = []
    n_ops = 1 + int(amount * 3 + rng.random() * amount * 2)
    protect_core = forma >= 0.5
    for _ in range(n_ops):
        lane = _pick(rng, g.lanes)
        if lane is None or not lane.steps:
            break
        idxs = list(range(lane.length))
        cand = [i for i in idxs if not (protect_core and lane.steps[i].on and lane.steps[i].layer == 0)]
        if not cand:
            continue
        op = rng.random()
        i = _pick(rng, cand)
        st = lane.steps[i]
        if g.role == "ritmo":
            if op < 0.35:
                # flip an ornament on/off, keeping the density near its target
                if rng.random() < _add_probability(lane, TARGET_DENSITY["ritmo"]):
                    offs = [k for k in idxs if not lane.steps[k].on]
                    if offs:
                        k = _pick(rng, offs)
                        lane.steps[k] = Step(on=True, vel=rng.choice([0.38, 0.55, 0.7]), p=rng.choice([0.5, 0.75, 1.0]),
                                             gate=0.3, layer=max(1, g.max_layer if protect_core else rng.randrange(3)))
                        done.append("nuovo colpo")
                else:
                    ons = [k for k in cand if lane.steps[k].on and (lane.steps[k].layer > 0 or not protect_core)]
                    if ons and lane.hits() > 1:
                        lane.steps[_pick(rng, ons)].on = False
                        done.append("toglie un colpo")
            elif op < 0.55:
                st.vel = max(0.2, min(1.0, st.vel + rng.uniform(-0.25, 0.25)))
                done.append("dinamica")
            elif op < 0.7 and st.on and lane.kind in CYMBALS | {"perc", "rim", "tom", "snare", "clap"}:
                st.rat = 1 if st.rat > 1 else rng.choice([2, 2, 3, 4])
                done.append("rullata")
            elif op < 0.82 and st.on:
                j = (i + rng.choice([-1, 1])) % lane.length
                if not lane.steps[j].on and not (protect_core and st.layer == 0):
                    lane.steps[i], lane.steps[j] = lane.steps[j], lane.steps[i]
                    done.append("sposta")
            elif op < 0.92:
                st.p = max(0.2, min(1.0, st.p + rng.choice([-0.25, 0.25])))
                done.append("probabilità")
            elif not protect_core and amount > 0.5:
                # polymetric drift: grow or shrink the lane
                if rng.random() < 0.5 and lane.length > 3:
                    lane.steps.pop()
                    done.append("accorcia")
                elif lane.length < 64:
                    lane.steps.append(Step(on=rng.random() < 0.4, vel=0.6, layer=1))
                    done.append("allunga")
        else:
            if op < 0.4 and st.on:
                # melodic movement within the scale, chord tones preferred
                step = rng.choice([-2, -1, 1, 2]) if not protect_core else rng.choice([-2, 2])
                st.deg = max(-7, min(9, st.deg + step))
                done.append("cambia nota")
            elif op < 0.55:
                if g.role != "tappeto" and rng.random() < _add_probability(lane, TARGET_DENSITY.get(g.role, 0.3)):
                    offs = [k for k in idxs if not lane.steps[k].on]
                    if offs:
                        k = _pick(rng, offs)
                        lane.steps[k] = Step(on=True, deg=rng.choice([0, 2, 4, 7 if g.role == "melodia" else 0]),
                                             vel=0.7, gate=0.5, layer=max(1, g.max_layer))
                        done.append("nuova nota")
                else:
                    ons = [k for k in cand if lane.steps[k].on and (lane.steps[k].layer > 0 or not protect_core)]
                    if ons and lane.hits() > 1:
                        lane.steps[_pick(rng, ons)].on = False
                        done.append("silenzio")
            elif op < 0.68 and st.on:
                st.oct = max(-1, min(1, st.oct + rng.choice([-1, 1])))
                done.append("ottava")
            elif op < 0.78 and st.on:
                st.gate = max(0.15, min(4.0, st.gate * rng.choice([0.5, 1.5, 2.0])))
                done.append("durata")
            elif op < 0.86 and st.on and g.role in ("basso", "melodia"):
                st.slide = not st.slide
                done.append("glissato")
            elif op < 0.93 and g.role == "accordi":
                g.params["inversion"] = (int(g.params.get("inversion", 0)) + 1) % 3
                done.append("rivolto")
            elif not protect_core and amount > 0.5 and lane.length > 4:
                k = rng.randrange(1, lane.length)
                lane.steps[:] = lane.steps[k:] + lane.steps[:k]
                done.append("ruota")
    if done:
        g.gen += 1
    return done


def crossover(a: Genome, b: Genome, rng: random.Random) -> Genome:
    """Graft b onto a: lanes or halves are exchanged, identity of a mostly kept."""
    child = a.clone()
    child.parents = [a.id, b.id]
    child.gen = max(a.gen, b.gen) + 1
    child.origin = "innesto"
    if a.role == "ritmo" and b.role == "ritmo":
        kinds_b = {l.kind: l for l in b.lanes}
        for i, lane in enumerate(child.lanes):
            if lane.kind in kinds_b and lane.kind != "kick" and rng.random() < 0.5:
                child.lanes[i] = copy.deepcopy(kinds_b[lane.kind])
        extra = [l for l in b.lanes if l.kind not in {x.kind for x in child.lanes}]
        if extra and len(child.lanes) < 8:
            child.lanes.append(copy.deepcopy(_pick(rng, extra)))
    else:
        la, lb = child.lanes[0], b.lanes[0]
        if la.length and lb.length:
            cut = rng.randrange(1, max(2, la.length))
            for i in range(cut, la.length):
                src = lb.steps[i % lb.length]
                if a.role == b.role or not src.on:
                    la.steps[i] = copy.deepcopy(src)
                else:
                    la.steps[i] = copy.deepcopy(src)
                    la.steps[i].deg = max(-7, min(9, la.steps[i].deg))
    return child


def thin(g: Genome) -> int:
    """POTA: remove the highest ornament layer for good. Returns removed hits."""
    top = g.max_layer
    if top == 0:
        # prune the weakest step instead
        weakest = None
        for lane in g.lanes:
            for s in lane.steps:
                if s.on and (weakest is None or s.p * s.vel < weakest.p * weakest.vel):
                    weakest = s
        if weakest is not None and g.total_hits() > 1:
            weakest.on = False
            return 1
        return 0
    removed = 0
    for lane in g.lanes:
        for s in lane.steps:
            if s.on and s.layer == top:
                s.on = False
                removed += 1
    return removed


def to_jsonable(obj: Any) -> Any:
    if hasattr(obj, "to_dict"):
        return obj.to_dict()
    if hasattr(obj, "__dataclass_fields__"):
        return asdict(obj)
    return obj
