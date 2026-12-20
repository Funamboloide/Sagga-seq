# SPDX-License-Identifier: GPL-3.0-only
"""The humus: a bank of seeds that feeds the garden.

Seeds arrive from the performer (RACCOGLI, gestures), from fruiting
organisms (spores) and from the dead (compost). Unprotected seeds slowly
decompose; protected ones (conservati) keep forever.
"""
from __future__ import annotations

import random
import time
from dataclasses import dataclass, field

from .genome import Genome
from . import species as species_lib

MAX_SEEDS = 128


@dataclass
class Seed:
    genome: Genome
    freshness: float = 1.0
    protected: bool = False
    created: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return {"genome": self.genome.to_dict(), "freshness": round(self.freshness, 3),
                "protected": self.protected, "created": self.created}

    @classmethod
    def from_dict(cls, d: dict) -> "Seed":
        return cls(Genome.from_dict(d["genome"]), float(d.get("freshness", 1.0)),
                   bool(d.get("protected", False)), float(d.get("created", time.time())))


class Humus:
    def __init__(self) -> None:
        self.seeds: list[Seed] = []
        self.revision = 0

    def add(self, genome: Genome, origin: str, protected: bool = False, freshness: float = 1.0) -> Seed:
        g = genome.clone()
        g.origin = origin
        seed = Seed(g, freshness, protected)
        self.seeds.append(seed)
        self._evict()
        self.revision += 1
        return seed

    def _evict(self) -> None:
        while len(self.seeds) > MAX_SEEDS:
            victims = [s for s in self.seeds if not s.protected]
            if not victims:
                self.seeds.pop(0)
                continue
            victim = min(victims, key=lambda s: (s.freshness, s.created))
            self.seeds.remove(victim)

    def decompose(self, amount: float = 0.02) -> None:
        changed = False
        for s in list(self.seeds):
            if s.protected:
                continue
            s.freshness -= amount
            if s.freshness <= 0:
                self.seeds.remove(s)
            changed = True
        if changed:
            self.revision += 1

    def get(self, seed_id: str) -> Seed | None:
        for s in self.seeds:
            if s.genome.id == seed_id:
                return s
        return None

    def remove(self, seed_id: str) -> bool:
        s = self.get(seed_id)
        if s:
            self.seeds.remove(s)
            self.revision += 1
            return True
        return False

    def protect(self, seed_id: str, value: bool | None = None) -> bool:
        s = self.get(seed_id)
        if not s:
            return False
        s.protected = (not s.protected) if value is None else value
        self.revision += 1
        return s.protected

    def pick(self, role: str, rng: random.Random, species: str | None = None) -> Seed | None:
        pool = [s for s in self.seeds if s.genome.role == role]
        if species:
            same = [s for s in pool if s.genome.species == species]
            if same:
                pool = same
        if not pool:
            return None
        weights = [0.2 + s.freshness + (0.5 if s.protected else 0) for s in pool]
        r = rng.uniform(0, sum(weights))
        for s, w in zip(pool, weights):
            r -= w
            if r <= 0:
                return s
        return pool[-1]

    def seed_defaults(self, rng: random.Random) -> None:
        """A first handful of seeds so a bare soil is never sterile."""
        for sid in ["deep_house", "techno", "gqom", "reggaeton", "drum_and_bass", "selvatico", "amapiano", "hardcore"]:
            for role in ["ritmo", "basso", "accordi", "melodia", "tappeto"]:
                if rng.random() < 0.6 or role == "ritmo":
                    g = species_lib.make_seed(sid, role, rng)
                    self.add(g, "generato", protected=False, freshness=0.8)

    def to_list(self) -> list[dict]:
        return [s.to_dict() for s in self.seeds]

    def load(self, items: list[dict]) -> None:
        self.seeds = []
        for d in items or []:
            try:
                self.seeds.append(Seed.from_dict(d))
            except (KeyError, ValueError, TypeError):
                continue
        self.revision += 1

    def summary(self) -> list[dict]:
        out = []
        for s in self.seeds:
            d = s.genome.summary()
            d["freshness"] = round(s.freshness, 2)
            d["protected"] = s.protected
            out.append(d)
        return out
