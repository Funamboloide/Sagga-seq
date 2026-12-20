# SPDX-License-Identifier: GPL-3.0-only
"""Voices: the eight habitats of the garden, each tied to a machine.

A voice says where its organism sounds (output port + MIDI channel), which
role it hosts, which species it sows by default, how drum kinds map to notes
and which CCs follow the life of the organism.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any

from .genome import Genome

# drum kind -> note (or list indexed by step.deg for pitched toms/percs)
DRUM_MAPS: dict[str, dict[str, Any]] = {
    "GM": {"kick": 36, "snare": 38, "clap": 39, "rim": 37, "hat": 42, "openhat": 46, "shaker": 70,
           "perc": [63, 64, 62], "tom": [45, 47, 50], "crash": 49, "ride": 51, "fx": 56},
    "FM-1 808": {"kick": 36, "snare": 38, "clap": 39, "rim": 37, "hat": 42, "openhat": 46, "shaker": 42,
                 "perc": [56, 37, 48], "tom": [41, 45, 48], "crash": 49, "ride": 49, "fx": 56},
    "Roland TR": {"kick": 36, "snare": 38, "clap": 39, "rim": 37, "hat": 42, "openhat": 46, "shaker": 42,
                  "perc": [56, 37, 50], "tom": [43, 47, 50], "crash": 49, "ride": 51, "fx": 56},
    "Volca Beats": {"kick": 36, "snare": 38, "clap": 39, "rim": 75, "hat": 42, "openhat": 46, "shaker": 42,
                    "perc": [75, 67, 49], "tom": [43, 50, 50], "crash": 49, "ride": 49, "fx": 49},
    # one track per channel (Digitakt, Model:Cycles...): kind -> [channel, note]
    "Elektron (canali 1-8)": {"kick": [1, 60], "snare": [2, 60], "clap": [2, 60], "rim": [3, 60],
                              "hat": [4, 60], "openhat": [5, 60], "shaker": [6, 60], "perc": [7, 60],
                              "tom": [8, 60], "crash": [5, 60], "ride": [5, 60], "fx": [7, 60]},
}

ROLE_RANGE = {"ritmo": (0, 127), "basso": (24, 55), "accordi": (45, 84), "melodia": (52, 96), "tappeto": (40, 84)}


@dataclass
class Voice:
    index: int
    name: str
    role: str
    output: str = "A"
    channel: int = 1               # 1..16
    species: str = "techno"
    drum_map: str = "GM"
    low: int | None = None
    high: int | None = None
    transpose: int = 0
    vel_scale: float = 1.0
    luce: float = 1.0              # per-voice density 0..1 (grid CLIMA page)
    mute: bool = False
    solo: bool = False
    cc_vita: int | None = None     # CC that follows life & builds (e.g. 74 cutoff)
    cc_vita_min: int = 30
    cc_vita_max: int = 110
    cc_wobble: int | None = None   # CC for wobbles of bass-music basses
    program: int | None = None

    # -- mapping ------------------------------------------------------------
    def drum_note(self, kind: str, deg: int = 0) -> int | None:
        m = DRUM_MAPS.get(self.drum_map, DRUM_MAPS["GM"])
        v = m.get(kind)
        if v is None:
            v = m.get("perc")
        if isinstance(v, list):
            if self.drum_map.startswith("Elektron"):
                return v[1]
            return int(v[max(0, min(len(v) - 1, deg))])
        return int(v) if v is not None else None

    def drum_channel(self, kind: str) -> int:
        """0-based channel for a drum kind (multi-channel maps), else the voice channel."""
        m = DRUM_MAPS.get(self.drum_map, DRUM_MAPS["GM"])
        v = m.get(kind)
        if self.drum_map.startswith("Elektron") and isinstance(v, list):
            return max(0, min(15, int(v[0]) - 1))
        return self.channel - 1

    def range_for(self, g: Genome | None = None) -> tuple[int, int]:
        lo, hi = ROLE_RANGE.get(self.role, (0, 127))
        if g is not None and g.params.get("range"):
            rlo, rhi = int(g.params["range"][0]), int(g.params["range"][1])
            if rhi - rlo >= 12:
                lo, hi = max(lo, rlo), min(hi, rhi)
        if self.low is not None:
            lo = self.low
        if self.high is not None:
            hi = self.high
        if hi - lo < 12:
            hi = lo + 12
        return lo, hi

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Voice":
        fields = cls.__dataclass_fields__
        return cls(**{k: v for k, v in d.items() if k in fields})


def default_voices() -> list[Voice]:
    """Eight voices on the FM-1's eight tracks, matched to its new project:
    FM-1 input channels 1-7 reach tracks 1-7 and channel 10 reaches track 8
    (1 DX7 piano, 2 303, 3 PSG, 4 pluck, 5 sampler, 6 DX7, 7 303, 8 808 kit;
    tracks 6 and 7 start muted on the FM-1)."""
    plan = [
        ("CASSA", "ritmo", 10, "techno", "FM-1 808"),     # track 8, 808 kit
        ("BASSO", "basso", 2, "techno", "GM"),            # track 2, 303
        ("ACCORDI", "accordi", 1, "deep_house", "GM"),    # track 1, DX7
        ("MELODIA", "melodia", 3, "trance", "GM"),        # track 3, PSG
        ("TAPPETO", "tappeto", 4, "ambient", "GM"),       # track 4, pluck
        ("PERCUSS", "ritmo", 5, "afro_house", "FM-1 808"),  # track 5, sampler (GM-like pads)
        ("CANTO", "melodia", 6, "selvatico", "GM"),       # track 6, DX7
        ("RADICE", "basso", 7, "selvatico", "GM"),        # track 7, 303
    ]
    out = []
    for i, (name, role, ch, sp, dm) in enumerate(plan):
        out.append(Voice(index=i, name=name, role=role, output="FM-1", channel=ch, species=sp, drum_map=dm))
    return out
