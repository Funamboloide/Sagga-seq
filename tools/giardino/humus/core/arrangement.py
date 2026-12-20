# SPDX-License-Identifier: GPL-3.0-only
"""Arrangement gestures and the ARCO pilot.

Sections (always quantized to the phrase, except TENSIONE that starts at the
next bar and resolves into PIENO at the next phrase):

* PIENO       everything at full growth (the drop)
* ESSENZIALE  kick, hats and core bass only (the intro)
* RESPIRO     the break: no kick, no backbeat, no bass; chords and pads open
* TENSIONE    the build: kick until the last bar, accelerating snare roll,
              bass out, vitality CCs rising, then PIENO
* LIBERO      no override: every organism follows only its own life

The ARCO pilot plays a whole life of the piece over a chosen duration: for
cultivated music a club structure, for wild music the seasons, and at the end
the garden dies into silence.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .timebase import BAR

SECTIONS = ["libero", "essenziale", "pieno", "respiro", "tensione"]
SECTION_LABEL = {"libero": "LIBERO", "essenziale": "ESSENZIALE", "pieno": "PIENO", "respiro": "RESPIRO",
                 "tensione": "TENSIONE"}

# club plan in phrases; the middle block repeats to fill the duration
CLUB_INTRO = [("essenziale", 2), ("pieno", 2)]
CLUB_BODY = [("respiro", 1), ("tensione", 1), ("pieno", 3)]
CLUB_OUTRO = [("fine", 2)]          # after the last drop the garden withers


@dataclass
class Arrangement:
    section: str = "libero"
    pending: str | None = None
    phrase_bars: int = 16
    auto_drop: bool = True
    build_start: int = -1
    build_end: int = -1
    fill_request: str | None = None
    fill_now: str | None = None
    crash_next: bool = False
    # pilot
    pilot: bool = False
    pilot_minutes: float = 20.0
    pilot_start_tick: int = 0
    pilot_plan: list[tuple[str, int]] = field(default_factory=list)
    pilot_index: int = 0
    pilot_left: int = 0

    def request(self, section: str, tick: int) -> None:
        if section not in SECTIONS:
            return
        if section == "tensione":
            start = ((tick // BAR) + 1) * BAR
            end = self.next_phrase(start)
            if (end - start) < 2 * BAR:
                end += self.phrase_bars * BAR
            self.build_start, self.build_end = start, end
            self.pending = "tensione"
        else:
            self.pending = section

    def next_phrase(self, tick: int) -> int:
        span = self.phrase_bars * BAR
        return ((tick // span) + 1) * span

    def bar_in_phrase(self, tick: int) -> int:
        return (tick // BAR) % max(1, self.phrase_bars)

    def build_progress(self, tick: int) -> float:
        if self.section != "tensione" or self.build_end <= self.build_start:
            return 0.0
        return max(0.0, min(1.0, (tick - self.build_start) / (self.build_end - self.build_start)))

    def on_bar(self, tick: int) -> list[str]:
        """Apply pending changes at bar starts. Returns event names for the log."""
        events: list[str] = []
        phrase_start = tick % (self.phrase_bars * BAR) == 0
        if self.pending == "tensione" and tick >= self.build_start:
            self.section = "tensione"
            self.pending = None
            events.append("tensione")
        elif self.section == "tensione" and tick >= self.build_end:
            if self.auto_drop:
                self.section = "pieno"
                self.crash_next = True
                events.append("pieno")
            else:
                self.section = "libero"
        elif self.pending and phrase_start:
            if self.pending == "pieno" and self.section in ("respiro", "tensione", "essenziale"):
                self.crash_next = True
            self.section = self.pending
            self.pending = None
            events.append(self.section)
        # fills: last bar of the phrase
        self.fill_now = None
        if self.bar_in_phrase(tick) == self.phrase_bars - 1 and self.section != "tensione":
            if self.fill_request:
                self.fill_now = self.fill_request
                self.fill_request = None
        return events

    # -- pilot ------------------------------------------------------------
    def start_pilot(self, tick: int, bpm: float, forma: float, minutes: float | None = None) -> None:
        if minutes:
            self.pilot_minutes = minutes
        bars_total = max(self.phrase_bars * 6, int(self.pilot_minutes * bpm / 4.0))
        phrases = max(6, bars_total // self.phrase_bars)
        plan = list(CLUB_INTRO)
        used = sum(n for _, n in CLUB_INTRO) + sum(n for _, n in CLUB_OUTRO)
        while used + sum(n for _, n in CLUB_BODY) <= phrases:
            plan += CLUB_BODY
            used += sum(n for _, n in CLUB_BODY)
        rest = phrases - used          # fill the time asked for, not less
        if rest >= 3:
            plan += [("respiro", 1), ("tensione", 1), ("pieno", rest - 2)]
        elif rest > 0:
            plan += [("pieno", rest)]
        plan += CLUB_OUTRO
        self.pilot_plan = plan
        self.pilot_index = 0
        self.pilot_left = plan[0][1]
        self.pilot_start_tick = self.next_phrase(tick) if tick % (self.phrase_bars * BAR) else tick
        self.pilot = True
        self.request(plan[0][0], tick)

    def pilot_step(self, tick: int) -> str | None:
        """At phrase starts: move the plan on. Returns 'fine' when the piece ends."""
        if not self.pilot or tick < self.pilot_start_tick or tick % (self.phrase_bars * BAR):
            return None
        self.pilot_left -= 1
        if self.pilot_left > 0:
            return None
        self.pilot_index += 1
        if self.pilot_index >= len(self.pilot_plan):
            self.pilot = False
            return "fine"
        name, n = self.pilot_plan[self.pilot_index]
        self.pilot_left = n
        if name == "fine":
            return "fine"
        if name == "tensione":
            self.request("tensione", tick - 1 if tick > 0 else 0)
        else:
            self.pending = name
            # applied right now since we are on a phrase boundary
            self.section = name
            self.pending = None
        return name

    def pilot_progress(self, tick: int) -> float:
        if not self.pilot_plan:
            return 0.0
        total = sum(n for _, n in self.pilot_plan) * self.phrase_bars * BAR
        return max(0.0, min(1.0, (tick - self.pilot_start_tick) / max(1, total)))

    def to_dict(self, tick: int) -> dict:
        return {"section": self.section, "pending": self.pending, "phrase_bars": self.phrase_bars,
                "auto_drop": self.auto_drop, "build": round(self.build_progress(tick), 3),
                "bar_in_phrase": self.bar_in_phrase(tick), "fill": self.fill_now, "fill_request": self.fill_request,
                "pilot": self.pilot, "pilot_minutes": self.pilot_minutes,
                "pilot_progress": round(self.pilot_progress(tick), 3) if self.pilot else 0.0,
                "pilot_plan": [list(p) for p in self.pilot_plan], "pilot_index": self.pilot_index}
