# SPDX-License-Identifier: GPL-3.0-only
"""The harmonic field: key, scale and a living chord progression.

COLTIVATO: the progression loops exactly, one chord per its bars.
SELVATICO: at each chord change a Markov walk may choose another degree.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

from .music import SCALES, chord_tones, chord_symbol, pitch_class_name
from .timebase import BAR

# Markov preferences between scale degrees (0-based), functional-ish.
MARKOV = {
    0: [(3, 3), (4, 3), (5, 3), (6, 2), (2, 1), (1, 1)],
    1: [(4, 4), (6, 2), (0, 1)],
    2: [(5, 3), (3, 2), (0, 1)],
    3: [(0, 3), (4, 3), (6, 2), (1, 1)],
    4: [(0, 5), (5, 2), (3, 1)],
    5: [(3, 3), (1, 2), (6, 2), (0, 2)],
    6: [(0, 4), (2, 2), (5, 1)],
}


@dataclass
class Harmony:
    root: int = 9                    # pitch class of the key (9 = LA)
    scale: str = "minore"
    progression: list[tuple[int, int, int]] = field(default_factory=lambda: [(0, 4, 3)])
    tension: float = 0.0             # 0..1 adds chord extensions
    drift: float = 0.0               # 0..1 wild re-harmonisation probability
    index: int = 0                   # position in the progression
    chord_degree: int = 0
    chord_size: int = 3
    next_change_tick: int = 0
    pending_key: tuple[int, str] | None = None
    pending_progression: list[tuple[int, int, int]] | None = None

    def scale_steps(self) -> list[int]:
        return SCALES.get(self.scale, SCALES["minore"])

    def reset(self, tick: int = 0) -> None:
        self.index = 0
        self._enter(tick)

    def _enter(self, tick: int) -> None:
        deg, bars, size = self.progression[self.index % len(self.progression)]
        self.chord_degree, self.chord_size = int(deg), int(size)
        self.next_change_tick = tick + max(1, int(bars)) * BAR

    def advance(self, tick: int, forma: float, rng: random.Random) -> bool:
        """Call at every bar start. Returns True when the chord changed."""
        changed = False
        if tick % BAR == 0 and (self.pending_key or self.pending_progression):
            if self.pending_key:
                self.root, self.scale = self.pending_key
                self.pending_key = None
            if self.pending_progression:
                self.progression = self.pending_progression
                self.pending_progression = None
                self.index = -1
            self.index = (self.index + 1) % len(self.progression)
            self._enter(tick)
            return True
        if tick >= self.next_change_tick:
            self.index = (self.index + 1) % len(self.progression)
            self._enter(tick)
            changed = True
            wild = (1.0 - forma) * self.drift
            if wild > 0 and rng.random() < wild:
                choices = MARKOV.get(self.chord_degree, [(0, 1)])
                total = sum(w for _, w in choices)
                r = rng.uniform(0, total)
                for deg, w in choices:
                    r -= w
                    if r <= 0:
                        self.chord_degree = deg
                        break
        return changed

    def current_tones(self) -> list[int]:
        """Chord tones as semitones from the key root (stacked thirds)."""
        size = self.chord_size + (1 if self.tension > 0.66 and self.chord_size < 5 else 0)
        if self.tension > 0.33 and size < 4 and self.chord_size >= 3:
            size = 4
        return chord_tones(self.scale_steps(), self.chord_degree, size)

    def chord_root_semitone(self) -> int:
        return chord_tones(self.scale_steps(), self.chord_degree, 1)[0]

    def note_for(self, deg: int, register: int) -> int:
        """Scale steps above the current chord root -> MIDI note.

        The chord root is placed nearest to `register`; the line keeps its
        contour above/below it (deg 7 is an octave up, -1 the step below).
        """
        steps = self.scale_steps()
        n = len(steps)
        cd = self.chord_degree
        root_pc = (self.root + steps[cd % n]) % 12
        ref = register - ((register - root_pc) % 12)
        if register - ref > 6:
            ref += 12
        a = cd + deg
        dist = (steps[a % n] + 12 * (a // n)) - (steps[cd % n] + 12 * (cd // n))
        return ref + dist

    def symbol(self) -> str:
        return chord_symbol(self.root, self.scale_steps(), self.chord_degree, self.chord_size)

    def key_name(self) -> str:
        return f"{pitch_class_name(self.root)} {self.scale}"

    def to_dict(self) -> dict:
        return {"root": self.root, "scale": self.scale, "progression": [list(p) for p in self.progression],
                "tension": self.tension, "drift": self.drift, "chord": self.symbol(), "key": self.key_name(),
                "index": self.index, "degree": self.chord_degree}
