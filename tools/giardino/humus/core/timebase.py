# SPDX-License-Identifier: GPL-3.0-only
"""Ticks, divisions and swing.

Everything inside HUMUS counts in ticks of 1/96 of a quarter note. A 4/4 bar
is 384 ticks; a sixteenth is 24 ticks.
"""
from __future__ import annotations

PPQN = 96
BAR = 4 * PPQN
SIXTEENTH = PPQN // 4
MIDI_CLOCK_TICKS = PPQN // 24  # one MIDI clock every 4 ticks

DIVISIONS = {
    "1/32": 12,
    "1/16T": 16,
    "1/16": 24,
    "1/8T": 32,
    "1/8": 48,
    "1/4T": 64,
    "1/4": 96,
    "1/2": 192,
    "1/1": 384,
}
DIVISION_NAMES = {v: k for k, v in DIVISIONS.items()}


def seconds_per_tick(bpm: float) -> float:
    return 60.0 / (max(20.0, min(400.0, bpm)) * PPQN)


def swing_offset_ticks(step_index: int, div: int, swing: float) -> float:
    """Delay of a step caused by swing.

    Swing (0.5 = straight, 0.66 = triplet feel, max 0.75) acts on pairs of
    sixteenths or eighths: the second step of each pair is pushed late.
    Other divisions (triplets, quarters) are not swung.
    """
    if div not in (SIXTEENTH, 2 * SIXTEENTH) or step_index % 2 == 0:
        return 0.0
    swing = max(0.5, min(0.75, swing))
    return (swing - 0.5) * 2 * div


def humanize_window(div: int) -> float:
    """Largest micro-timing offset (in ticks) allowed for a step."""
    return 0.25 * div
