# SPDX-License-Identifier: GPL-3.0-only
"""Organisms: a genome with a life, expressed step by step.

Life phase 0..1:  seme -> germoglio (0..0.15) -> fiore (..0.5) -> frutto (..0.75)
-> declino (..1) -> morto. Each stage advances at its own speed in bars:
growth and decline are musical (8-32 bars), maturity is the "life" and can
be endless (perenne).

Expression mixes two ways of growing, set by FORMA (0 selvatico, 1 coltivato):
* wild: layers unlock continuously with probability, velocities and gates
  breathe with the energy, timing loosens, pitches sag when dying;
* cultivated: layers are switched on and off whole, only on phrase (or bar)
  boundaries, the grid stays tight and fills happen at phrase ends.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from .genome import Genome, Step, KICK_LIKE, BACKBEAT, CYMBALS
from .music import voice_chord, fold_into_range, nearest_in
from .timebase import BAR, swing_offset_ticks

GROW_END = 0.15
FRUIT_START = 0.5
DECLINE_START = 0.75
STAGES = ["seme", "germoglio", "fiore", "frutto", "declino", "morto"]
STAGE_LABEL = {"seme": "SEME", "germoglio": "GERMOGLIO", "fiore": "FIORE", "frutto": "FRUTTO",
               "declino": "DECLINO", "morto": "MORTO", "gelato": "GELATO"}


def quantum_bars(forma: float, phrase_bars: int) -> int:
    """How often the heard life may change: every bar (wild) .. every phrase (cultivated)."""
    if forma < 0.25:
        return 1
    if forma < 0.5:
        return 2
    if forma < 0.75:
        return 4
    return max(1, int(phrase_bars))


def smoothstep(x: float) -> float:
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


@dataclass
class Life:
    phase: float = 0.0
    shown: float = 0.0             # phase as heard (quantized in COLTIVATO)
    emerged: bool = False          # has it entered yet (first quantum boundary)
    grow_bars: float = 16.0
    life_bars: float | None = 64.0  # None = perenne
    decline_bars: float = 16.0
    frozen: bool = False
    cutting: bool = False
    age_bars: int = 0

    def stage(self, phase: float | None = None) -> str:
        p = self.shown if phase is None else phase
        if not self.emerged:
            return "seme"
        if p >= 1.0:
            return "morto"
        if p < GROW_END:
            return "germoglio"
        if p < FRUIT_START:
            return "fiore"
        if p < DECLINE_START:
            return "frutto"
        return "declino"

    def energy(self, phase: float | None = None) -> float:
        p = self.shown if phase is None else phase
        if not self.emerged or p >= 1.0:
            return 0.0
        if p < GROW_END:
            return 0.12 + 0.88 * smoothstep(p / GROW_END)
        if p < DECLINE_START:
            return 1.0
        return 1.0 - smoothstep((p - DECLINE_START) / (1.0 - DECLINE_START))

    def vigour(self) -> float:
        """1 until the decline starts, then falls to 0 (used for gates, sag)."""
        p = self.shown
        if p < DECLINE_START:
            return 1.0
        return max(0.0, 1.0 - (p - DECLINE_START) / (1.0 - DECLINE_START))

    def advance_bar(self) -> None:
        self.age_bars += 1
        if self.frozen or not self.emerged:
            return
        p = self.phase
        if self.cutting and p < DECLINE_START:
            p = DECLINE_START
        if p < GROW_END:
            p += GROW_END / max(1.0, self.grow_bars)
        elif p < DECLINE_START:
            if self.life_bars is not None:
                p += (DECLINE_START - GROW_END) / max(1.0, self.life_bars)
        else:
            p += (1.0 - DECLINE_START) / max(1.0, self.decline_bars)
        self.phase = min(1.0, p)

    def water(self) -> None:
        """ANNAFFIA: rescue from decline, renew maturity, speed up growth."""
        self.cutting = False
        if self.phase >= DECLINE_START:
            self.phase = DECLINE_START - 0.12
        elif self.phase >= GROW_END:
            self.phase = max(GROW_END, self.phase - 0.2)
        else:
            self.phase = min(GROW_END, self.phase + GROW_END / 3)

    def cut(self, instant: bool = False) -> None:
        self.cutting = True
        self.frozen = False
        if instant:
            self.phase = 1.0
            self.shown = 1.0
        elif self.phase < DECLINE_START:
            self.phase = DECLINE_START

    def to_dict(self) -> dict:
        return {"phase": round(self.phase, 4), "shown": round(self.shown, 4), "emerged": self.emerged,
                "grow_bars": self.grow_bars, "life_bars": self.life_bars, "decline_bars": self.decline_bars,
                "frozen": self.frozen, "cutting": self.cutting, "age": self.age_bars}

    @classmethod
    def from_dict(cls, d: dict) -> "Life":
        lf = cls()
        for k, v in d.items():
            if k == "age":
                lf.age_bars = int(v)
            elif hasattr(lf, k):
                setattr(lf, k, v)
        return lf


@dataclass
class NoteEvent:
    at: float          # ticks from the step tick (swing, micro timing, ratchets)
    note: int
    vel: int
    dur: float         # ticks
    lane: int = 0


@dataclass
class Context:
    """What the organism needs from the world at a step."""
    tick: int
    forma: float
    luce: float               # global density 0..1 (0.5 neutral)
    vento: float              # 0..1 variation / looseness
    harmony: object
    voice: object             # the Voice (drum map, range, luce)
    rng: random.Random
    section: str = "libero"
    build: float = 0.0        # 0..1 progress of a TENSIONE build
    fill: str | None = None   # fill active in this bar
    bar_in_phrase: int = 0
    phrase_bars: int = 16
    global_swing: float | None = None


ROLE_CAPS = {
    # section -> role -> (energy multiplier, max layers or None)
    "essenziale": {"ritmo": (1.0, 2), "basso": (1.0, 1), "accordi": (0.0, 0), "melodia": (0.0, 0), "tappeto": (0.8, None)},
    "respiro": {"ritmo": (0.6, 2), "basso": (0.0, 0), "accordi": (1.0, None), "melodia": (1.0, None), "tappeto": (1.0, None)},
    "tensione": {"ritmo": (1.0, None), "basso": (0.0, 0), "accordi": (0.8, None), "melodia": (1.0, None), "tappeto": (1.0, None)},
}


@dataclass
class Organism:
    genome: Genome
    life: Life = field(default_factory=Life)
    origin_tick: int = 0
    seed: int = 0
    log: list[str] = field(default_factory=list)
    last_chord: list[int] = field(default_factory=list)
    _layers_cult: int = 1

    def __post_init__(self) -> None:
        self.rng = random.Random(self.seed or random.randrange(1 << 30))

    # -- life bookkeeping -------------------------------------------------
    @property
    def stage(self) -> str:
        if self.life.frozen and self.life.emerged and self.life.shown < 1.0:
            return "gelato"
        return self.life.stage()

    @property
    def dead(self) -> bool:
        return self.life.emerged and self.life.shown >= 1.0

    def quantum_boundary(self, tick: int, forma: float, phrase_bars: int) -> bool:
        """Is this bar start a boundary where the heard phase may change?"""
        if tick % BAR:
            return False
        return (tick // BAR) % quantum_bars(forma, phrase_bars) == 0

    def update_shown(self) -> None:
        self.life.shown = self.life.phase
        top = self.genome.max_layer
        e = self.life.energy()
        self._layers_cult = 0 if e <= 0 else 1 + int(math.floor(e * top + 1e-6))

    def layers_heard(self, forma: float) -> float:
        top = self.genome.max_layer
        e = self.life.energy()
        wild = e * (top + 1)
        return (1 - forma) * wild + forma * self._layers_cult

    # -- expression ---------------------------------------------------------
    def lane_step(self, lane_index: int, tick: int) -> int | None:
        lane = self.genome.lanes[lane_index]
        rel = tick - self.origin_tick
        if rel < 0 or rel % lane.div or not lane.steps:
            return None
        return (rel // lane.div) % lane.length

    def _unlock(self, layer: int, energy: float, top: int, forma: float, cap_layers: int | None) -> float:
        wild = max(0.0, min(1.0, energy * (top + 1) - layer))
        cult_layers = self._layers_cult
        if cap_layers is not None:
            cult_layers = min(cult_layers, cap_layers)
            if layer >= cap_layers:
                wild = 0.0
        cult = 1.0 if layer < cult_layers and energy > 0 else 0.0
        if forma >= 0.75:
            return cult          # cultivated: a layer is either in or out
        return (1 - forma) * wild + forma * cult

    def events_at(self, ctx: Context) -> list[NoteEvent]:
        g = self.genome
        if not self.life.emerged or self.dead:
            return []
        lf = self.life
        energy = lf.energy()
        voice = ctx.voice
        mult, cap_layers = ROLE_CAPS.get(ctx.section, {}).get(g.role, (1.0, None))
        density = max(0.0, min(1.0, 2.0 * ctx.luce)) * float(getattr(voice, "luce", 1.0))
        eff = max(0.0, min(1.0, energy * density * mult))
        if mult <= 0:
            return []
        top = g.max_layer
        vigour = lf.vigour()
        forma = ctx.forma
        out: list[NoteEvent] = []
        for li, lane in enumerate(g.lanes):
            idx = self.lane_step(li, ctx.tick)
            if idx is None:
                continue
            st = lane.steps[idx]
            fill_hit = self._fill(ctx, lane, idx)
            if fill_hit is None:
                continue  # muted by the fill/section
            if fill_hit is not False:
                st = fill_hit
            elif not st.on:
                continue
            if g.role == "ritmo" and not self._section_allows(ctx, lane.kind, st):
                continue
            unlock = self._unlock(st.layer, eff, top, forma, cap_layers)
            if fill_hit is not False:
                unlock = 1.0
            prob = st.p * unlock
            # cultivated grooves: core hits are certain once unlocked
            if forma >= 0.75 and st.layer == 0 and unlock >= 1.0 and st.p >= 0.9:
                prob = 1.0
            if prob <= 0 or (prob < 1.0 and self.rng.random() >= prob):
                continue
            out.extend(self._render(ctx, li, lane, idx, st, energy, vigour))
        return out

    def _section_allows(self, ctx: Context, kind: str, st: Step) -> bool:
        sec = ctx.section
        if sec == "respiro":
            return kind not in KICK_LIKE and kind not in BACKBEAT and kind != "tom"
        if sec == "tensione":
            # the kick drops out in the last bar before the drop
            if kind in KICK_LIKE and ctx.build >= 0.85:
                return False
        if sec == "essenziale":
            return kind in KICK_LIKE or kind in ("hat", "openhat", "shaker", "perc", "rim")
        return True

    def _fill(self, ctx: Context, lane, idx: int):
        """Return a replacement Step for fills/builds, None to mute, False for no change."""
        g = self.genome
        if g.role != "ritmo":
            if ctx.fill == "vuoto" and g.role == "basso":
                pos = (ctx.tick % BAR) / BAR
                return None if pos >= 0.75 else False
            if ctx.fill == "silenzio":
                pos = (ctx.tick % BAR) / BAR
                return None if pos >= 0.875 else False
            return False
        pos = (ctx.tick % BAR) / BAR           # position in the bar 0..1
        kind = lane.kind
        if ctx.section == "tensione" and kind in BACKBEAT:
            # accelerating roll over the build: quarters, eighths, sixteenths, 32nds
            b = ctx.build
            spacing = 96 if b < 0.25 else 48 if b < 0.5 else 24 if b < 0.85 else 12
            if (ctx.tick % BAR) % spacing == 0 or (spacing == 12 and lane.div == 24):
                rat = 2 if spacing == 12 else 1
                return Step(on=True, vel=0.45 + 0.55 * b, gate=0.3, rat=rat, layer=0)
            return None
        f = ctx.fill
        if not f:
            return False
        if f == "vuoto" and kind in KICK_LIKE and pos >= 0.75:
            return None
        if f == "silenzio" and pos >= 0.875:
            return None
        if f.startswith("rullo_"):
            target = f[6:]
            has_target = any(l.kind == target for l in g.lanes)
            match = kind == target or (not has_target and target in BACKBEAT and kind in BACKBEAT)
            if match and pos >= 0.5:
                crescendo = 0.45 + 0.55 * (pos - 0.5) * 2
                rat = 2 if pos >= 0.75 else 1
                if target == "hat":
                    rat = 3 if pos >= 0.75 else 2
                return Step(on=True, vel=min(1.0, crescendo), gate=0.25, rat=rat, layer=0)
        if f == "tom" and kind == "tom" and pos >= 0.75:
            order = [2, 2, 1, 0]
            k = int((pos - 0.75) * 16) % 4
            return Step(on=True, vel=0.85, gate=0.3, deg=order[k], layer=0)
        return False

    def _swing(self, ctx: Context, lane, idx: int) -> float:
        sw = ctx.global_swing if ctx.global_swing is not None else float(self.genome.params.get("swing", 0.5))
        return swing_offset_ticks(idx, lane.div, sw)

    def _render(self, ctx: Context, li: int, lane, idx: int, st: Step, energy: float, vigour: float) -> list[NoteEvent]:
        g = self.genome
        forma = ctx.forma
        voice = ctx.voice
        div = lane.div
        base_at = self._swing(ctx, lane, idx) + st.off * div
        # wild looseness: wind and dying drag
        loose = (1 - forma) * (ctx.vento * 0.12 + (1 - vigour) * 0.08)
        if loose > 0:
            base_at += self.rng.uniform(-loose, loose * 1.5) * div
        vel_f = st.vel * ((0.55 + 0.45 * energy) * (1 - forma) + (0.85 + 0.15 * energy) * forma)
        if forma >= 0.5:
            vel_f *= 0.5 + 0.5 * vigour      # a cultivated voice in decline gets softer
        gate = st.gate * ((0.5 + 0.5 * vigour) * (1 - forma) + forma)
        events: list[NoteEvent] = []
        rat = max(1, st.rat)
        sub = div / rat
        if g.role == "ritmo":
            note = voice.drum_note(lane.kind, st.deg)
            if note is None:
                return []
            for r in range(rat):
                v = vel_f * (1.0 if r == 0 else 0.7 + 0.25 * r / rat)
                events.append(NoteEvent(base_at + r * sub, note, _vel(v, voice), max(2.0, min(0.9, gate) * sub), li))
            return events
        h = ctx.harmony
        if g.role in ("basso", "melodia"):
            reg = int(g.params.get("register", 36 if g.role == "basso" else 72)) + 12 * st.oct
            deg = st.deg
            if g.role == "melodia" and forma >= 0.5 and idx % 4 == 0 and deg % 2:
                deg = deg + (1 if self.rng.random() < 0.5 else -1)   # snap to chord tones on beats
            note = h.note_for(deg, reg) + int(getattr(voice, "transpose", 0))
            if (1 - forma) * (1 - vigour) > 0.3 and self.rng.random() < 0.25:
                note -= 12   # wilting
            lo, hi = voice.range_for(g)
            note = fold_into_range(note, lo, hi)
            dur = gate * div
            if st.slide:
                nxt = _next_on(lane, idx)
                if nxt:
                    dur = nxt * div + 0.3 * div   # overlap: legato/glide
            for r in range(rat):
                events.append(NoteEvent(base_at + r * sub, note, _vel(vel_f, voice), max(2.0, dur / rat if rat > 1 else dur), li))
            return events
        # chords and pads
        tones = list(h.current_tones())
        if st.deg:
            shift = h.note_for(st.deg, 60) - h.note_for(0, 60)
            tones = [t + shift for t in tones]
        size = int(g.params.get("size", 3))
        if size >= 5 and len(tones) < 5:
            from .music import chord_tones
            tones = chord_tones(h.scale_steps(), h.chord_degree, 5)
        center = int(g.params.get("register", 60)) + int(getattr(voice, "transpose", 0))
        spread = int(g.params.get("spread", 0))
        absolute = [t + h.root for t in tones]
        candidates = [voice_chord(absolute, center, spread, inv) for inv in range(max(1, len(tones)))]
        if self.last_chord:
            last = self.last_chord
            notes = min(candidates, key=lambda c: sum(min(abs(n - p) for p in last) for n in c))
        else:
            notes = candidates[int(g.params.get("inversion", 0)) % len(candidates)]
        lo, hi = voice.range_for(g)
        notes = sorted({fold_into_range(n, lo, hi) for n in notes})
        if (1 - forma) * (1 - vigour) > 0.4 and len(notes) > 2:
            notes = notes[: max(2, int(len(notes) * vigour) + 1)]   # thinning voicing when dying
        self.last_chord = notes
        dur = gate * div
        for r in range(rat):
            for n in notes:
                events.append(NoteEvent(base_at + r * sub, n, _vel(vel_f * 0.9, voice), max(2.0, dur / rat), li))
        return events

    def to_dict(self) -> dict:
        return {"genome": self.genome.to_dict(), "life": self.life.to_dict(), "origin": self.origin_tick,
                "seed": self.seed}


def _next_on(lane, idx: int) -> int:
    n = lane.length
    for k in range(1, n + 1):
        if lane.steps[(idx + k) % n].on:
            return k
    return 0


def _vel(v: float, voice) -> int:
    scale = float(getattr(voice, "vel_scale", 1.0))
    return max(1, min(127, int(round(v * 127 * scale))))
