# SPDX-License-Identifier: GPL-3.0-only
"""The HUMUS engine: the garden, its clock and every gesture.

One thread owns all musical state. Surfaces (grid, FM-1, tablet, plugins)
never touch it directly: they `post()` commands, which run on the engine
thread between ticks. Notes are generated slightly ahead of time and handed
to the outputs with their exact timestamps (ALSA queue on the Pi), so the
groove does not depend on Python's scheduling.
"""
from __future__ import annotations

import heapq
import json
import logging
import math
import queue
import random
import threading
import time
from collections import deque
from typing import Any, Callable

from . import species as species_lib
from . import names
from .arrangement import Arrangement, SECTIONS, SECTION_LABEL
from .genome import Genome, Lane, Step, ROLES, mutate, crossover, thin, DRUM_KINDS, KICK_LIKE
from .harmony import Harmony
from .humus import Humus
from .music import SCALES, SCALE_ORDER, pitch_class_name
from .organism import Organism, Life, Context, STAGE_LABEL, quantum_bars, GROW_END, DECLINE_START
from .timebase import BAR, PPQN, SIXTEENTH, MIDI_CLOCK_TICKS, DIVISIONS, seconds_per_tick
from .voice import Voice, default_voices, DRUM_MAPS

log = logging.getLogger("humus.engine")

LOOKAHEAD = 0.08          # seconds of music generated ahead of time
OFF_MARGIN = 0.0004       # retrigger: previous note ends this much earlier
CLOCK_TAG = 200
CLIMATE_KEYS = ("forma", "luce", "acqua", "vento")
STAGE_MUTATION = {"germoglio": 0.25, "fiore": 0.6, "frutto": 1.0, "declino": 0.35, "gelato": 0.0, "seme": 0.0,
                  "morto": 0.0}



def _kick_hits(org: Organism) -> int:
    return sum(1 for lane in org.genome.lanes if lane.kind in KICK_LIKE for st in lane.steps if st.on)


def _leave_rank(org: Organism, heart: Organism | None) -> int:
    """Order in which cultivated voices leave at the end of a piece: melodies,
    percussion, harmony, bass, the drum voice that carries the kick (the
    heart), and the pad breathes last."""
    role = org.genome.role
    if role == "melodia":
        return 0
    if role == "ritmo":
        return 4 if org is heart else 1
    if role == "accordi":
        return 2
    if role == "basso":
        return 3
    return 5

class Engine:
    def __init__(self, store=None, seed: int | None = None, start_thread: bool = False) -> None:
        self.store = store
        self.rng = random.Random(seed)
        self.voices: list[Voice] = default_voices()
        self.organisms: list[Organism | None] = [None] * 8
        self.humus = Humus()
        self.harmony = Harmony()
        self.arr = Arrangement()
        self.climate: dict[str, float] = {"forma": 0.7, "luce": 0.5, "acqua": 0.7, "vento": 0.3}
        self.autosemina = True
        self.bpm = 124.0
        self._base_bpm = 124.0
        self.clock = time.monotonic          # injectable for the simulator
        self.swing: float | None = None          # None = each species' own swing
        self.respiro = 0.0                        # organic tempo drift 0..1
        self.clock_mode = "interno"
        self.playing = False
        self.tick = 0
        self.tick0 = 0
        self.t0 = 0.0
        self.spt = seconds_per_tick(self.bpm)
        self.ports: dict[str, Any] = {}
        self.port_clock: dict[str, bool] = {"A": True, "FM-1": True}
        self.focus = 0
        self.surfaces: list[Any] = []
        self.listeners: list[Callable[[str], None]] = []
        self.cronaca: deque = deque(maxlen=40)
        self.undo_stack: list[tuple] = []
        self.gesture: dict | None = None
        self.live_held: dict[tuple, tuple] = {}
        self.cc_last: dict[tuple, int] = {}
        self._offs: list[tuple] = []
        self._seq = 0
        self._sounding: dict[tuple, float] = {}
        self._queued: dict[tuple, tuple] = {}   # (port, ch, note) -> (scheduled release, tag)
        self._cmds: queue.SimpleQueue = queue.SimpleQueue()
        self._clock_in: deque = deque()
        self._ext_period = 60.0 / (124 * 24)
        self._ext_last = 0.0
        self._ext_tick = 0
        self._snapshot = "{}"
        self._snapshot_rev = 0
        self._last_publish = 0.0
        self._dirty_settings = False
        self._dirty_humus_rev = -1
        self._last_save = 0.0
        self._prev_fill: str | None = None
        self.ending = False
        self._end_queue: list[tuple[int, int]] = []
        self.running = False
        self.thread: threading.Thread | None = None
        self._load()
        if start_thread:
            self.start()

    # ------------------------------------------------------------------ io --
    def add_port(self, name: str, port) -> None:
        self.post("_port_add", name=name, port=port)

    def remove_port(self, name: str) -> None:
        self.post("_port_remove", name=name)

    def post(self, cmd: str, **kw) -> None:
        self._cmds.put((cmd, kw))

    def clock_in(self, kind: str, t: float | None = None) -> None:
        """External MIDI clock from the Cuore input (thread-safe)."""
        self._clock_in.append((kind, t if t is not None else self.clock()))

    def subscribe(self, fn: Callable[[str], None]) -> None:
        self.listeners.append(fn)

    def snapshot_json(self) -> str:
        return self._snapshot

    # ------------------------------------------------------------- thread --
    def start(self) -> None:
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self.run, name="humus-engine", daemon=True)
        self.thread.start()

    def shutdown(self) -> None:
        if self.playing:
            self.post("stop")
            time.sleep(0.05)
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        self._save(force=True)
        if self.store:
            self.store.flush()

    def run(self) -> None:
        try:  # on the appliance, keep off the core reserved to RaspiMIDIHub's loop
            from raspimidihub import cpu_affinity  # type: ignore
            cpu_affinity.move_to_plugin_cores()
        except Exception:
            pass
        while self.running:
            self.step_once(self.clock())
            time.sleep(0.003)

    def step_once(self, now: float) -> None:
        """One engine iteration (also used directly by the simulator)."""
        self._drain()
        if self.playing:
            if self.clock_mode == "interno":
                horizon = now + LOOKAHEAD
                n = 0
                while self.tick_time(self.tick) <= horizon and n < 4000:
                    self._process_tick(self.tick)
                    self.tick += 1
                    n += 1
            else:
                self._external_clock()
        self._flush_offs(now + LOOKAHEAD)
        for s in self.surfaces:
            try:
                s.update(now)
            except Exception:
                log.exception("surface update failed")
        if now - self._last_publish >= 0.1:
            self._publish(now)
        if now - self._last_save >= 5.0:
            self._save()

    # -------------------------------------------------------------- timing --
    def tick_time(self, t: int) -> float:
        return self.t0 + (t - self.tick0) * self.spt

    def _rebase(self, bpm: float) -> None:
        now_tick = self.tick
        self.t0 = self.tick_time(now_tick)
        self.tick0 = now_tick
        self.bpm = max(20.0, min(300.0, bpm))
        self.spt = seconds_per_tick(self.bpm)

    def current_tick(self, now: float | None = None) -> float:
        """The tick being heard now (for displays and gesture recording)."""
        if not self.playing:
            return float(self.tick)
        now = self.clock() if now is None else now
        return max(0.0, self.tick0 + (now - self.t0) / self.spt)

    # -------------------------------------------------------------- output --
    def _port(self, name: str):
        return self.ports.get(name)

    def _emit(self, v: Voice, note: int, vel: int, t_on: float, dur_s: float, ch: int | None = None) -> None:
        port = self._port(v.output)
        if port is None:
            return
        ch = v.channel - 1 if ch is None else ch
        tag = v.index + 1
        key = (v.output, ch, note)
        queued = self._queued.get(key)
        if queued is not None and queued[0] > t_on - OFF_MARGIN:
            # the previous release is already in the queue and would cut this
            # note: start right after it (early micro-timing can overtake it)
            t_on = queued[0] + OFF_MARGIN
        prev = self._sounding.get(key)
        if prev is not None:
            # the same note is still held (or its release is still queued here):
            # release it first, never let two note-ons share one note-off
            port.note_off(min(prev, t_on - OFF_MARGIN), ch, note, tag)
        port.note_on(t_on, ch, note, vel, tag)
        t_off = t_on + max(0.004, dur_s)
        self._sounding[key] = t_off
        self._seq += 1
        heapq.heappush(self._offs, (t_off, self._seq, key, tag))

    def _flush_offs(self, horizon: float) -> None:
        if self._queued:
            now = self.clock()
            for k in [k for k, (t, _) in self._queued.items() if t <= now]:
                del self._queued[k]
        while self._offs and self._offs[0][0] <= horizon:
            t_off, _, key, tag = heapq.heappop(self._offs)
            if self._sounding.get(key) != t_off:
                continue
            del self._sounding[key]
            port = self._port(key[0])
            if port is not None:
                port.note_off(t_off, key[1], key[2], tag)
                # remembered until it plays: a cancel would take it away,
                # and a note starting earlier on the same key must wait for it
                self._queued[key] = (t_off, tag)

    def _silence_voice(self, v: Voice) -> None:
        port = self._port(v.output)
        if port is not None:
            try:
                port.cancel(v.index + 1)
            except Exception:
                pass
        chans = {v.channel - 1}
        if v.drum_map.startswith("Elektron"):
            chans |= {v.drum_channel(k) for k in DRUM_KINDS}
        for key in [k for k in self._sounding if k[0] == v.output and k[1] in chans]:
            del self._sounding[key]
            if port is not None:
                port.note_off(None, key[1], key[2])
        # releases already handed to the queue were cancelled with the tag:
        # the notes they would have closed are released now
        tag = v.index + 1
        for key in [k for k, (_, qt) in self._queued.items() if qt == tag]:
            del self._queued[key]
            if port is not None and key[0] == v.output:
                port.note_off(None, key[1], key[2])

    def _all_notes_off(self) -> None:
        for v in self.voices:
            self._silence_voice(v)
        for name, port in self.ports.items():
            try:
                for ch in range(16):
                    port.cc(None, ch, 123, 0)
            except Exception:
                pass
        self._offs.clear()
        self._sounding.clear()
        self._queued.clear()

    # ------------------------------------------------------------ the tick --
    def _ctx(self, v: Voice, t: int) -> Context:
        return Context(tick=t, forma=self.climate["forma"], luce=self.climate["luce"], vento=self.climate["vento"],
                       harmony=self.harmony, voice=v, rng=self.rng, section=self.arr.section,
                       build=self.arr.build_progress(t), fill=self.arr.fill_now,
                       bar_in_phrase=self.arr.bar_in_phrase(t), phrase_bars=self.arr.phrase_bars,
                       global_swing=self.swing)

    def _soloing(self) -> bool:
        return any(v.solo for v in self.voices)

    def _process_tick(self, t: int) -> None:
        if t % BAR == 0:
            self._on_bar(t)
        if t % MIDI_CLOCK_TICKS == 0:
            when = self.tick_time(t)
            for name, on in self.port_clock.items():
                if on and name in self.ports:
                    self.ports[name].clock(when)
        solo = self._soloing()
        base = self.tick_time(t)
        for v in self.voices:
            org = self.organisms[v.index]
            if org is None or v.mute or (solo and not v.solo):
                continue
            evs = org.events_at(self._ctx(v, t))
            for e in evs:
                ch = v.drum_channel(org.genome.lanes[e.lane].kind) if org.genome.role == "ritmo" else None
                self._emit(v, e.note, e.vel, base + e.at * self.spt, e.dur * self.spt, ch)
        if t % 12 == 0:
            self._cc_lanes(t)
        if self.respiro > 0 and t % PPQN == 0 and self.clock_mode == "interno":
            drift = math.sin(t / (PPQN * 32.0) * 2 * math.pi) * 0.03 * self.respiro
            self._rebase(self.base_bpm() * (1 + drift))

    def base_bpm(self) -> float:
        return getattr(self, "_base_bpm", self.bpm)

    def _cc_lanes(self, t: int) -> None:
        when = self.tick_time(t)
        for v in self.voices:
            org = self.organisms[v.index]
            port = self._port(v.output)
            if port is None or org is None or v.mute:
                continue
            ch = v.channel - 1
            if v.cc_vita is not None:
                f = org.life.energy() * (2.0 * self.climate["luce"])
                sec = self.arr.section
                if sec == "tensione":
                    f = 0.3 + 0.7 * self.arr.build_progress(t)
                elif sec == "respiro":
                    f *= 0.6
                f = max(0.0, min(1.0, f))
                val = int(round(v.cc_vita_min + (v.cc_vita_max - v.cc_vita_min) * f))
                key = (v.index, v.cc_vita)
                if self.cc_last.get(key) != val:
                    self.cc_last[key] = val
                    port.cc(when, ch, v.cc_vita, max(0, min(127, val)), v.index + 1)
            wob = org.genome.params.get("wobble")
            if v.cc_wobble is not None and wob and org.genome.role == "basso":
                period = DIVISIONS.get(wob, 48)
                phase = (t % (period * 2)) / (period * 2)
                val = int(64 + 62 * math.sin(2 * math.pi * phase))
                key = (v.index, v.cc_wobble)
                if self.cc_last.get(key) != val:
                    self.cc_last[key] = val
                    port.cc(when, ch, v.cc_wobble, val, v.index + 1)

    def _on_bar(self, t: int) -> None:
        forma = self.climate["forma"]
        phrase = self.arr.phrase_bars
        phrase_start = (t // BAR) % phrase == 0
        # crash on the downbeat after a build / requested crash fill
        if (self.arr.crash_next and phrase_start) or (self._prev_fill == "crash" and phrase_start):
            self._crash(t)
            self.arr.crash_next = False
        # automatic fills in the last bar of a phrase (cultivated)
        if self.arr.bar_in_phrase(t) == phrase - 1 and not self.arr.fill_request:
            p = forma * (0.25 + 0.55 * self.climate["vento"])
            if self.rng.random() < p:
                self.arr.fill_request = self._pick_fill()
        # the end: the voices that were scheduled to leave start withering now
        while self._end_queue and self._end_queue[0][0] <= t:
            _, i = self._end_queue.pop(0)
            if self.organisms[i] is not None:
                self.organisms[i].life.cut()
        for name in self.arr.on_bar(t):
            self.say(f"{SECTION_LABEL.get(name, name).capitalize()}")
        self._prev_fill = self.arr.fill_now
        if phrase_start:
            step = self.arr.pilot_step(t)
            if step == "fine":
                self._the_end(t)
            elif step:
                self.say(f"Arco: {SECTION_LABEL.get(step, step).capitalize()}")
        if self.harmony.advance(t, forma, self.rng):
            pass
        # life of every organism
        for i, org in enumerate(self.organisms):
            if org is None:
                continue
            self._apply_climate(org)
            # at the end, a voice waiting for its turn to leave stays as it is
            if not (self.ending and not org.life.cutting and any(j == i for _, j in self._end_queue)):
                org.life.advance_bar()
            if org.quantum_boundary(t, forma, phrase):
                org.update_shown()
                self._boundary_events(i, org, t)
            elif self.ending and org.life.cutting:
                org.update_shown()      # the withering is heard bar by bar
            if org.dead:
                self._death(i, org)
        # births waiting for their boundary
        for i, org in enumerate(self.organisms):
            if org is not None and not org.life.emerged:
                if (t // BAR) % quantum_bars(forma, phrase) == 0:
                    org.life.emerged = True
                    org.origin_tick = t
                    org.update_shown()
                    self.say(f"Nasce {org.genome.name} in {self.voices[i].name}")
        if phrase_start or (forma < 0.5 and (t // BAR) % 4 == 0):
            self._autosemina(t)
            self.humus.decompose(0.01 if forma > 0.5 else 0.02)

    def _pick_fill(self) -> str:
        for v in self.voices:
            org = self.organisms[v.index]
            if org is not None and org.genome.role == "ritmo":
                fills = species_lib.get(org.genome.species).get("fill") or ["vuoto"]
                return self.rng.choice(fills)
        return "vuoto"

    def _crash(self, t: int) -> None:
        for v in self.voices:
            org = self.organisms[v.index]
            if org is None or v.mute or org.genome.role != "ritmo":
                continue
            note = v.drum_note("crash")
            if note is not None:
                self._emit(v, note, 110, self.tick_time(t), 0.25, v.drum_channel("crash"))
                break

    def _apply_climate(self, org: Organism) -> None:
        forma = self.climate["forma"]
        acqua = self.climate["acqua"]
        top = max(1, org.genome.max_layer)
        phrase = self.arr.phrase_bars
        wild_grow = 4 + 8 * (1 - acqua)
        cult_grow = phrase * top * 0.75
        org.life.grow_bars = (1 - forma) * wild_grow + forma * cult_grow
        if acqua >= 0.95:
            org.life.life_bars = None
        else:
            org.life.life_bars = 8 + (acqua ** 2) * 320
        wild_dec = 6 + 10 * acqua
        cult_dec = phrase * max(1, top) * 0.5
        org.life.decline_bars = (1 - forma) * wild_dec + forma * cult_dec
        if org.life.cutting:
            org.life.decline_bars = max(2.0, org.life.decline_bars * 0.5)
            if self.ending and forma >= 0.5:
                org.life.decline_bars = 8.0    # every voice takes the same time to leave

    def _boundary_events(self, i: int, org: Organism, t: int) -> None:
        forma = self.climate["forma"]
        vento = self.climate["vento"]
        stage = org.stage
        if org.life.frozen:
            return
        rate = vento * STAGE_MUTATION.get(stage, 0.3) * (1 - 0.7 * forma)
        if self.rng.random() < rate:
            done = mutate(org.genome, self.rng, amount=vento, forma=forma)
            if done:
                org.log.append(done[0])
        if stage == "frutto" and self.rng.random() < 0.12 + 0.2 * self.climate["acqua"]:
            child = org.genome.clone()
            mutate(child, self.rng, amount=0.4, forma=forma)
            child.name = names.offspring(org.genome.name, self.rng)
            child.parents = [org.genome.id]
            self.humus.add(child, "spora", freshness=1.0)

    def _death(self, i: int, org: Organism) -> None:
        v = self.voices[i]
        self.say(f"Muore {org.genome.name} ({v.name})")
        self.humus.add(org.genome, "compost", freshness=0.9)
        self.organisms[i] = None
        self._silence_voice(v)

    def _autosemina(self, t: int) -> None:
        """Empty beds sow themselves. Wild: often, every few bars. Cultivated:
        the gardener replants on a phrase start, so a genre keeps its voices
        (a dead voice leaves at least one phrase of rest)."""
        if not self.autosemina or self.ending:
            return
        forma = self.climate["forma"]
        phrase_start = (t // BAR) % self.arr.phrase_bars == 0
        p = self.climate["acqua"] * (0.45 * (1 - forma) ** 1.5 + (0.5 * forma if phrase_start else 0.0))
        for v in self.voices:
            if self.organisms[v.index] is not None or v.mute:
                continue
            if self.rng.random() < p:
                self._sow(v.index, None, quiet=True)

    def _the_end(self, t: int) -> None:
        """The garden withers into silence. Wild music lets every voice decline
        together; cultivated music lets them leave one at a time: melodies,
        then percussion, harmony, bass, the kick, and the pad breathes last.
        Each decline is heard bar by bar, getting thinner and softer."""
        if self.ending:
            return
        self.ending = True
        self.autosemina = False
        if self.arr.section == "tensione":
            self.arr.section = "pieno"
        alive = [i for i, o in enumerate(self.organisms) if o is not None]
        forma = self.climate["forma"]
        if forma < 0.5:
            for i in alive:
                self.organisms[i].life.cut()
            self._end_queue = []
        else:
            gap = 3 if forma >= 0.75 else 2
            drums = [self.organisms[i] for i in alive if self.organisms[i].genome.role == "ritmo"]
            heart = max(drums, key=_kick_hits) if drums else None
            if heart is not None and _kick_hits(heart) == 0:
                heart = None
            order = sorted(alive, key=lambda i: (_leave_rank(self.organisms[i], heart), i))
            self._end_queue = [(t + k * gap * BAR, i) for k, i in enumerate(order)]
        self.say("Fine del brano: il giardino appassisce")

    def _external_clock(self) -> None:
        while self._clock_in:
            kind, t = self._clock_in.popleft()
            if kind == "start":
                self._start_transport(t, external=True)
            elif kind == "stop":
                self.cmd_stop()
            elif kind == "clock" and self.playing:
                if self._ext_last:
                    dt = t - self._ext_last
                    if 0.002 < dt < 0.2:
                        self._ext_period = 0.85 * self._ext_period + 0.15 * dt
                        self.bpm = 60.0 / (self._ext_period * 24)
                        self.spt = self._ext_period / MIDI_CLOCK_TICKS
                self._ext_last = t
                self.t0 = t
                self.tick0 = self.tick
                for _ in range(MIDI_CLOCK_TICKS):
                    self._process_tick(self.tick)
                    self.tick += 1

    # ------------------------------------------------------------ the log --
    def say(self, text: str) -> None:
        self.cronaca.append((time.time(), text))

    # --------------------------------------------------------- commands ----
    def _drain(self) -> None:
        if self.clock_mode == "interno":
            self._clock_in.clear()
        elif not self.playing:
            while self._clock_in:
                kind, t = self._clock_in.popleft()
                if kind == "start":
                    self._start_transport(t, external=True)
                    break
        n = 0
        while n < 200:
            try:
                cmd, kw = self._cmds.get_nowait()
            except queue.Empty:
                break
            n += 1
            fn = getattr(self, ("_c" + cmd) if cmd.startswith("_") else ("cmd_" + cmd), None)
            if fn is None:
                log.warning("unknown command %s", cmd)
                continue
            try:
                fn(**kw)
            except Exception:
                log.exception("command %s failed", cmd)

    def _c_salva(self) -> None:
        """Save everything now (from the engine thread; disk work elsewhere)."""
        self._save(force=True)
        if self.store:
            threading.Thread(target=self.store.flush, name="humus-salva", daemon=True).start()

    def _c_port_add(self, name: str, port) -> None:
        self.ports[name] = port
        self.port_clock.setdefault(name, name == "A")
        self.say(f"Uscita {name} collegata")

    def _c_port_remove(self, name: str) -> None:
        if name in self.ports:
            del self.ports[name]
            self.say(f"Uscita {name} scollegata")

    def _c_call(self, fn) -> None:
        fn(self)

    def call(self, fn: Callable[["Engine"], None]) -> None:
        """Run a function on the engine thread (used by surfaces)."""
        self.post("_call", fn=fn)

    # transport
    def _start_transport(self, at: float | None = None, external: bool = False) -> None:
        if self.playing:
            return
        self.tick = 0
        self.tick0 = 0
        self.t0 = (at if at is not None else self.clock()) + (0.0 if external else 0.06)
        self._ext_last = 0.0
        self.harmony.reset(0)
        self.arr.fill_now = None
        for org in self.organisms:
            if org is not None:
                org.origin_tick = 0
        for name, on in self.port_clock.items():
            if on and name in self.ports:
                self.ports[name].start()
        self.playing = True
        self.ending = False
        self._end_queue: list[tuple[int, int]] = []
        self.say("Via")

    def cmd_play(self) -> None:
        if self.clock_mode == "interno":
            self._start_transport()

    def cmd_stop(self) -> None:
        if not self.playing:
            self._all_notes_off()
            return
        self.playing = False
        self._all_notes_off()
        for name, on in self.port_clock.items():
            if on and name in self.ports:
                self.ports[name].stop()
                self.ports[name].cancel(CLOCK_TAG)
        self.say("Fermo")

    def cmd_toggle(self) -> None:
        if self.playing:
            self.cmd_stop()
        else:
            self.cmd_play()

    def cmd_panic(self) -> None:
        self._all_notes_off()
        self.say("Panico: tutte le note spente")

    def cmd_bpm(self, value: float | None = None, delta: float | None = None) -> None:
        bpm = self.base_bpm() if value is None else float(value)
        if delta:
            bpm += float(delta)
        bpm = round(max(30.0, min(300.0, bpm)), 1)
        self._base_bpm = bpm
        if self.clock_mode == "interno":
            self._rebase(bpm)
        self._dirty_settings = True

    def cmd_swing(self, value: float | None = None) -> None:
        self.swing = None if value is None or value < 0.5 else max(0.5, min(0.75, float(value)))
        self._dirty_settings = True

    def cmd_respiro(self, value: float) -> None:
        self.respiro = max(0.0, min(1.0, float(value)))
        if self.respiro == 0:
            self._rebase(self.base_bpm())

    def cmd_clock(self, mode: str) -> None:
        if mode in ("interno", "esterno"):
            if self.playing:
                self.cmd_stop()
            self.clock_mode = mode
            self._dirty_settings = True

    def cmd_clock_out(self, port: str, on: bool) -> None:
        self.port_clock[port] = bool(on)
        self._dirty_settings = True

    # climate
    def cmd_clima(self, name: str, value: float | None = None, delta: float | None = None) -> None:
        if name not in CLIMATE_KEYS:
            return
        val = self.climate[name] if value is None else float(value)
        if delta:
            val += float(delta)
        self.climate[name] = round(max(0.0, min(1.0, val)), 3)
        self._dirty_settings = True

    def cmd_autosemina(self, on: bool | None = None) -> None:
        self.autosemina = (not self.autosemina) if on is None else bool(on)
        self._dirty_settings = True

    # harmony
    def cmd_key(self, root: int | None = None, scale: str | None = None, now: bool = False) -> None:
        r = self.harmony.root if root is None else int(root) % 12
        s = self.harmony.scale if scale is None or scale not in SCALES else scale
        if now or not self.playing:
            self.harmony.root, self.harmony.scale = r, s
        else:
            self.harmony.pending_key = (r, s)
        self.say(f"Tonalità {pitch_class_name(r).capitalize()} {s}")
        self._dirty_settings = True

    def cmd_key_step(self, root_delta: int = 0, scale_delta: int = 0) -> None:
        cur_root, cur_scale = self.harmony.pending_key or (self.harmony.root, self.harmony.scale)
        root = (cur_root + int(root_delta)) % 12
        idx = (SCALE_ORDER.index(cur_scale) + int(scale_delta)) % len(SCALE_ORDER) if cur_scale in SCALE_ORDER else 0
        self.cmd_key(root, SCALE_ORDER[idx])

    def cmd_progression(self, species: str | None = None, index: int | None = None,
                        chords: list | None = None) -> None:
        if chords:
            prog = [tuple(int(x) for x in c) for c in chords]
        else:
            sid = species or self.voices[self.focus].species
            prog = species_lib.progression(sid, self.rng, index)
        if self.playing:
            self.harmony.pending_progression = prog
        else:
            self.harmony.progression = prog
            self.harmony.reset(0)
        self._dirty_settings = True

    def cmd_tension(self, value: float) -> None:
        self.harmony.tension = max(0.0, min(1.0, float(value)))

    def cmd_drift(self, value: float) -> None:
        self.harmony.drift = max(0.0, min(1.0, float(value)))

    # arrangement
    def cmd_section(self, name: str) -> None:
        if name in SECTIONS:
            self.arr.request(name, self.tick)
            self.say(f"Prossima frase: {SECTION_LABEL[name].capitalize()}")

    def cmd_fill(self, name: str | None = None) -> None:
        self.arr.fill_request = name or self._pick_fill()

    def cmd_auto_drop(self, on: bool) -> None:
        self.arr.auto_drop = bool(on)
        self._dirty_settings = True

    def cmd_phrase(self, bars: int) -> None:
        if int(bars) in (4, 8, 16, 32):
            self.arr.phrase_bars = int(bars)
            self._dirty_settings = True

    def cmd_pilot(self, on: bool | None = None, minutes: float | None = None) -> None:
        turn_on = (not self.arr.pilot) if on is None else bool(on)
        if turn_on:
            self.arr.start_pilot(self.tick, self.base_bpm(), self.climate["forma"], minutes)
            self.ending = False
            self._end_queue: list[tuple[int, int]] = []
            self.say(f"Arco: pilota per {int(self.arr.pilot_minutes)} minuti")
        else:
            self.arr.pilot = False
            self.say("Arco: pilota spento")

    def cmd_species_tempo(self, voice: int | None = None) -> None:
        v = self.voices[self.focus if voice is None else int(voice)]
        sp = species_lib.get(v.species)
        self.cmd_bpm(value=sp["bpm"][2])
        self.arr.phrase_bars = sp["frase"]

    def cmd_adopt_species(self, species: str) -> None:
        """Take tempo, phrase, scale and progression of a species for the whole garden."""
        sp = species_lib.get(species)
        self.cmd_bpm(value=sp["bpm"][2])
        self.arr.phrase_bars = sp["frase"]
        self.cmd_key(scale=sp["scala"], now=not self.playing)
        self.cmd_progression(species=species)
        self.climate["forma"] = sp["forma"]
        self.say(f"Clima di {sp['nome']}")

    def cmd_genere(self, species: str) -> None:
        """The whole garden in one genre: every voice takes the species (new
        seeds will be of it; living organisms finish their life) and the
        climate takes its tempo, phrase, scale, progression and form."""
        species_lib.get(species)  # unknown ids fall back like everywhere else
        for v in self.voices:
            v.species = species
        self._dirty_settings = True
        self.cmd_adopt_species(species)

    # voices
    def cmd_focus(self, voice: int | None = None, delta: int = 0) -> None:
        idx = self.focus if voice is None else int(voice)
        self.focus = (idx + int(delta)) % len(self.voices)

    def cmd_mute(self, voice: int, on: bool | None = None) -> None:
        v = self.voices[int(voice)]
        v.mute = (not v.mute) if on is None else bool(on)
        if v.mute:
            self._silence_voice(v)

    def cmd_solo(self, voice: int, on: bool | None = None) -> None:
        v = self.voices[int(voice)]
        v.solo = (not v.solo) if on is None else bool(on)
        if self._soloing():
            for o in self.voices:
                if not o.solo:
                    self._silence_voice(o)

    def cmd_voice_luce(self, voice: int, value: float) -> None:
        self.voices[int(voice)].luce = max(0.0, min(1.0, float(value)))

    def cmd_voice_set(self, voice: int, field: str, value: Any) -> None:
        v = self.voices[int(voice)]
        if field not in Voice.__dataclass_fields__ or field == "index":
            return
        if field in ("channel",):
            value = max(1, min(16, int(value)))
        elif field in ("low", "high", "cc_vita", "cc_wobble", "program"):
            value = None if value in (None, "", "none") else max(0, min(127, int(value)))
        elif field in ("transpose",):
            value = max(-24, min(24, int(value)))
        elif field in ("vel_scale", "luce"):
            value = max(0.0, min(2.0, float(value)))
        elif field in ("cc_vita_min", "cc_vita_max"):
            value = max(0, min(127, int(value)))
        elif field == "role":
            if value not in ROLES:
                return
            if self.organisms[v.index] is not None and self.organisms[v.index].genome.role != value:
                self._remove(v.index, "trapianto")
        elif field == "drum_map" and value not in DRUM_MAPS:
            return
        elif field == "species" and value not in species_lib.SPECIES:
            return
        elif field == "name":
            value = str(value)[:10].upper()
        if field in ("output", "channel", "drum_map"):
            self._silence_voice(v)
        setattr(v, field, value)
        if field == "program" and value is not None:
            port = self._port(v.output)
            if port is not None:
                port.program(None, v.channel - 1, int(value))
        self._dirty_settings = True

    # life gestures -----------------------------------------------------
    def _push_undo(self, i: int, label: str) -> None:
        org = self.organisms[i]
        self.undo_stack.append((i, None if org is None else (org.genome.clone(keep_id=True), Life.from_dict(org.life.to_dict())), label))
        if len(self.undo_stack) > 32:
            self.undo_stack.pop(0)

    def cmd_annulla(self) -> None:
        if not self.undo_stack:
            self.say("Niente da annullare")
            return
        i, data, label = self.undo_stack.pop()
        v = self.voices[i]
        self._silence_voice(v)
        if data is None:
            self.organisms[i] = None
        else:
            g, lf = data
            cur = self.organisms[i]
            org = Organism(g, lf, origin_tick=cur.origin_tick if cur else self.tick - self.tick % BAR,
                           seed=self.rng.randrange(1 << 30))
            org.update_shown()
            self.organisms[i] = org
        self.say(f"Annullato: {label}")

    def _new_organism(self, g: Genome) -> Organism:
        org = Organism(g, Life(), origin_tick=self.tick, seed=self.rng.randrange(1 << 30))
        self._apply_climate(org)
        return org

    def _sow(self, i: int, genome: Genome | None, quiet: bool = False, origin: str = "semina") -> None:
        v = self.voices[i]
        if genome is None:
            seed = self.humus.pick(v.role, self.rng, v.species)
            if seed is not None and v.species != "selvatico" and seed.genome.species != v.species:
                seed = None   # a cultivated voice sows its own species
            if seed is not None and self.rng.random() < 0.6:
                genome = seed.genome.clone()
                mutate(genome, self.rng, amount=0.3, forma=self.climate["forma"])
                genome.name = names.offspring(seed.genome.name, self.rng)
                genome.parents = [seed.genome.id]
            else:
                genome = species_lib.make_seed(v.species, v.role, self.rng)
        else:
            genome = genome.clone()
        if genome.role != v.role:
            genome = species_lib.make_seed(genome.species, v.role, self.rng)
        genome.origin = origin
        old = self.organisms[i]
        if old is not None and old.life.emerged and not old.dead:
            self.humus.add(old.genome, "compost", freshness=0.8)
            self._silence_voice(v)
        self.organisms[i] = self._new_organism(genome)
        if not quiet:
            self.say(f"Semina {genome.name} in {v.name}")

    def cmd_semina(self, voice: int | None = None, seed: str | None = None, species: str | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        self._push_undo(i, "semina")
        v = self.voices[i]
        genome = None
        if seed:
            s = self.humus.get(seed)
            if s is not None:
                genome = s.genome
        elif species:
            genome = species_lib.make_seed(species, v.role, self.rng)
        self._sow(i, genome)

    def cmd_annaffia(self, voice: int | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        org.life.water()
        if self.climate["forma"] < 0.5:
            org.update_shown()
        self.say(f"Annaffia {org.genome.name}")

    def cmd_pota(self, voice: int | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        self._push_undo(i, "pota")
        n = thin(org.genome)
        org.update_shown() if self.climate["forma"] < 0.5 else None
        self.say(f"Pota {org.genome.name} (-{n})")

    def cmd_muta(self, voice: int | None = None, amount: float | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        self._push_undo(i, "muta")
        amt = self.climate["vento"] if amount is None else float(amount)
        done = mutate(org.genome, self.rng, amount=max(0.3, amt), forma=self.climate["forma"])
        self.say(f"Muta {org.genome.name}: {', '.join(done[:2]) or 'nulla'}")

    def cmd_gela(self, voice: int | None = None, on: bool | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        org.life.frozen = (not org.life.frozen) if on is None else bool(on)
        self.say(("Gela " if org.life.frozen else "Sgela ") + org.genome.name)

    def cmd_recidi(self, voice: int | None = None, instant: bool = False) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        self._push_undo(i, "recidi")
        if not org.life.emerged:
            self.organisms[i] = None
            return
        org.life.cut(instant=instant)
        if instant:
            self._death(i, org)
        else:
            self._apply_climate(org)
            self.say(f"Recidi {org.genome.name}")

    def _remove(self, i: int, why: str) -> None:
        if self.organisms[i] is not None:
            self.humus.add(self.organisms[i].genome, "compost", freshness=0.7)
        self.organisms[i] = None
        self._silence_voice(self.voices[i])

    def cmd_raccogli(self, voice: int | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        self.humus.add(org.genome, "raccolto", protected=True)
        self.say(f"Raccolto {org.genome.name}")

    def cmd_innesta(self, voice: int | None = None, other: int | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        org = self.organisms[i]
        if org is None:
            return
        donor = None
        if other is not None and self.organisms[int(other)] is not None:
            donor = self.organisms[int(other)].genome
        else:
            seed = self.humus.pick(org.genome.role, self.rng)
            donor = seed.genome if seed else None
        if donor is None:
            return
        self._push_undo(i, "innesto")
        child = crossover(org.genome, donor, self.rng)
        child.name = names.offspring(org.genome.name, self.rng)
        org.genome = child
        self.say(f"Innesto: {child.name}")

    def cmd_trapianta(self, voice: int, to: int) -> None:
        a, b = int(voice), int(to)
        if a == b or self.organisms[a] is None:
            return
        self._silence_voice(self.voices[a])
        self._silence_voice(self.voices[b])
        moving = self.organisms[a]
        if moving.genome.role != self.voices[b].role:
            return
        self.organisms[a], self.organisms[b] = self.organisms[b], moving

    # direct body edits (grid) ---------------------------------------------
    def cmd_step(self, voice: int, lane: int, step: int, on: bool | None = None, p: float | None = None,
                 deg: int | None = None, vel: float | None = None) -> None:
        org = self.organisms[int(voice)]
        if org is None:
            return
        g = org.genome
        if not (0 <= int(lane) < len(g.lanes)):
            return
        ln = g.lanes[int(lane)]
        if not (0 <= int(step) < ln.length):
            return
        st = ln.steps[int(step)]
        self._push_undo(int(voice), "passo")
        if on is not None:
            if on and not st.on:
                prev = next((s for s in reversed(ln.steps[:int(step)]) if s.on), None)
                ln.steps[int(step)] = Step(on=True, vel=prev.vel if prev else 0.8, gate=prev.gate if prev else 0.5,
                                           deg=prev.deg if prev and deg is None else (deg or 0),
                                           layer=0 if self.climate["forma"] < 0.5 else max(0, min(1, g.max_layer)),
                                           p=1.0)
                st = ln.steps[int(step)]
            else:
                st.on = bool(on)
        if p is not None:
            st.p = max(0.05, min(1.0, float(p)))
        if deg is not None:
            st.deg = int(deg)
            st.on = True
        if vel is not None:
            st.vel = max(0.1, min(1.0, float(vel)))

    # live playing and gestures ---------------------------------------------
    def _live_target(self, voice: int, key: int) -> tuple[Voice, int, int] | None:
        v = self.voices[voice]
        if v.role == "ritmo":
            org = self.organisms[voice]
            kinds = [l.kind for l in org.genome.lanes] if org else ["kick", "snare", "hat", "openhat", "clap", "perc", "tom", "rim"]
            kind = kinds[key % len(kinds)] if kinds else "kick"
            note = v.drum_note(kind)
            return (v, v.drum_channel(kind), note) if note is not None else None
        return v, v.channel - 1, max(0, min(127, int(key)))

    def cmd_live(self, voice: int | None = None, note: int = 60, vel: int = 100, on: bool = True,
                 lane_key: int | None = None) -> None:
        i = self.focus if voice is None else int(voice)
        v = self.voices[i]
        port = self._port(v.output)
        target = self._live_target(i, lane_key if lane_key is not None else note)
        if target is None or port is None:
            return
        _, ch, n = target
        key = (i, lane_key if lane_key is not None else note)
        if on:
            port.note_on(None, ch, n, max(1, min(127, int(vel))))
            self.live_held[key] = (ch, n)
            if self.gesture is not None and self.gesture["voice"] == i:
                self.gesture["notes"].append([self.current_tick(), n if v.role != "ritmo" else (lane_key or 0),
                                              int(vel), None])
        else:
            ch_n = self.live_held.pop(key, (ch, n))
            port.note_off(None, ch_n[0], ch_n[1])
            if self.gesture is not None and self.gesture["voice"] == i:
                for rec in reversed(self.gesture["notes"]):
                    if rec[3] is None and (rec[1] == (n if v.role != "ritmo" else (lane_key or 0))):
                        rec[3] = self.current_tick()
                        break

    def cmd_gesto(self, voice: int | None = None, on: bool = True) -> None:
        i = self.focus if voice is None else int(voice)
        if on:
            self.gesture = {"voice": i, "start": self.current_tick(), "notes": [], "t": self.clock()}
            self.say(f"Gesto in {self.voices[i].name}: suona")
            return
        if self.gesture is None:
            return
        gs = self.gesture
        self.gesture = None
        if not gs["notes"]:
            self.say("Gesto vuoto")
            return
        genome = self._gesture_genome(gs)
        if genome is None:
            return
        self._push_undo(gs["voice"], "gesto")
        self.humus.add(genome, "gesto", protected=False)
        self._sow(gs["voice"], genome, origin="gesto")

    def _gesture_genome(self, gs: dict) -> Genome | None:
        """Turn played notes into a seed. While playing, notes keep their place
        in the bar (quantized to sixteenths); when stopped they become a line
        of eighths."""
        i = gs["voice"]
        v = self.voices[i]
        notes = gs["notes"]
        if self.playing:
            bar0 = int(gs["start"] // BAR) * (BAR // SIXTEENTH)
            positions = [int(round(n[0] / SIXTEENTH)) - bar0 for n in notes]
            span = max(positions) + 1
            length = 16 if span <= 16 else 32 if span <= 32 else 64
        else:
            positions = [2 * k for k in range(len(notes))]
            length = 16 if len(notes) <= 8 else 32 if len(notes) <= 16 else 64
        if v.role == "ritmo":
            org = self.organisms[i]
            kinds = [l.kind for l in org.genome.lanes] if org else ["kick", "snare", "hat", "openhat", "clap", "perc", "tom", "rim"]
            lanes: dict[str, Lane] = {}
            for n, pos in zip(notes, positions):
                kind = kinds[int(n[1]) % len(kinds)]
                lane = lanes.setdefault(kind, Lane(kind, [Step() for _ in range(length)], SIXTEENTH))
                lane.steps[pos % length] = Step(on=True, vel=n[2] / 127.0, gate=0.3, layer=0)
            g = Genome(role="ritmo", species=v.species, lanes=list(lanes.values()),
                       params={"swing": species_lib.get(v.species)["swing"]})
        else:
            steps = [Step() for _ in range(length)]
            reg = 36 if v.role == "basso" else 72 if v.role == "melodia" else 60
            for n, pos in zip(notes, positions):
                note = int(n[1])
                deg = 0
                if v.role in ("basso", "melodia"):
                    deg = min(range(-14, 22), key=lambda a: abs(self.harmony.note_for(a, reg) - note))
                dur = 0.5
                if n[3] is not None and self.playing:
                    dur = max(0.3, min(8.0, (n[3] - n[0]) / SIXTEENTH))
                steps[pos % length] = Step(on=True, vel=n[2] / 127.0, gate=dur, deg=deg, layer=0)
            lane = Lane("note" if v.role in ("basso", "melodia") else "chord", steps, SIXTEENTH)
            species_lib.assign_layers(lane)
            g = Genome(role=v.role, species=v.species, lanes=[lane],
                       params={"register": reg, "size": 4, "spread": 0, "inversion": 0})
        g.name = names.make(v.species, v.role, self.rng)
        g.origin = "gesto"
        return g

    # humus ----------------------------------------------------------------
    def cmd_seme_proteggi(self, seed: str, on: bool | None = None) -> None:
        self.humus.protect(seed, on)

    def cmd_seme_elimina(self, seed: str) -> None:
        self.humus.remove(seed)

    def cmd_seme_rinomina(self, seed: str, name: str) -> None:
        s = self.humus.get(seed)
        if s:
            s.genome.name = str(name)[:32]
            self.humus.revision += 1

    def cmd_seme_genera(self, species: str, role: str) -> None:
        if species in species_lib.SPECIES and role in ROLES:
            g = species_lib.make_seed(species, role, self.rng)
            self.humus.add(g, "generato", protected=True)

    def cmd_giardino_nuovo(self) -> None:
        """Bare soil: every organism returns to the humus."""
        for i in range(len(self.organisms)):
            if self.organisms[i] is not None:
                self._remove(i, "nuovo")
        self.arr.section = "libero"
        self.arr.pilot = False
        self.ending = False
        self._end_queue: list[tuple[int, int]] = []
        self.say("Terra nuda")

    # ------------------------------------------------------------ snapshot --
    def organism_view(self, i: int, with_steps: bool = False) -> dict | None:
        org = self.organisms[i]
        if org is None:
            return None
        g = org.genome
        d = {"name": g.name, "species": g.species, "species_name": species_lib.get(g.species)["nome"],
             "role": g.role, "stage": org.stage, "stage_label": STAGE_LABEL.get(org.stage, org.stage.upper()),
             "phase": round(org.life.shown, 3), "phase_raw": round(org.life.phase, 3),
             "energy": round(org.life.energy(), 3), "top": g.max_layer,
             "layers": round(org.layers_heard(self.climate["forma"]), 2), "frozen": org.life.frozen,
             "cutting": org.life.cutting, "gen": g.gen, "emerged": org.life.emerged, "age": org.life.age_bars,
             "perenne": org.life.life_bars is None, "hits": g.total_hits(),
             "length": max((l.length for l in g.lanes), default=0), "id": g.id, "origin": g.origin,
             "log": org.log[-3:], "pat": self._pattern_strings(org)}
        if with_steps:
            t = int(self.current_tick())
            lanes = []
            for li, lane in enumerate(g.lanes):
                rel = t - org.origin_tick
                pos = (rel // lane.div) % lane.length if rel >= 0 and lane.length else -1
                lanes.append({"kind": lane.kind, "div": lane.div, "pos": pos,
                              "steps": [[int(s.on), round(s.p, 2), s.layer, round(s.vel, 2), s.deg, s.oct, s.rat]
                                        for s in lane.steps]})
            d["lanes"] = lanes
        return d

    def _pattern_strings(self, org: Organism) -> list:
        """Compact lanes for drawings: [kind, div, origin, chars].
        '.' rest, 'A'..'J' heard step (velocity*probability level), 'a'..'j' latent gene."""
        heard = org.layers_heard(self.climate["forma"])
        out = []
        for lane in org.genome.lanes[:8]:
            chars = []
            for st in lane.steps[:64]:
                if not st.on:
                    chars.append(".")
                    continue
                lvl = max(0, min(9, int(st.vel * st.p * 9.99)))
                ch = chr(ord("A") + lvl)
                chars.append(ch if st.layer < heard else ch.lower())
            out.append([lane.kind, lane.div, org.origin_tick, "".join(chars)])
        return out

    def snapshot(self) -> dict:
        t = self.current_tick()
        bar = int(t // BAR) + 1 if self.playing else 0
        beat = int((t % BAR) // PPQN) + 1 if self.playing else 0
        voices = []
        for v in self.voices:
            d = v.to_dict()
            d["org"] = self.organism_view(v.index, with_steps=(v.index == self.focus))
            d["port_ok"] = v.output in self.ports
            voices.append(d)
        return {
            "transport": {"playing": self.playing, "bpm": round(self.bpm, 1), "base_bpm": self.base_bpm(),
                          "tick": round(t, 1),
                          "bar": bar, "beat": beat, "clock": self.clock_mode, "swing": self.swing,
                          "respiro": self.respiro},
            "clima": dict(self.climate), "autosemina": self.autosemina, "ending": self.ending,
            "armonia": self.harmony.to_dict(), "arr": self.arr.to_dict(int(t)), "focus": self.focus,
            "voci": voices, "humus": {"count": len(self.humus.seeds), "rev": self.humus.revision},
            "cronaca": [{"t": ts, "testo": txt} for ts, txt in list(self.cronaca)[-12:]],
            "uscite": [{"name": n, "clock": self.port_clock.get(n, False), "online": True} for n in sorted(self.ports)],
            "gesto": self.gesture["voice"] if self.gesture else None,
            "superfici": {getattr(s, "name", "?"): s.status() for s in self.surfaces if hasattr(s, "status")},
        }

    def _publish(self, now: float) -> None:
        self._last_publish = now
        try:
            text = json.dumps(self.snapshot(), ensure_ascii=False, separators=(",", ":"))
        except Exception:
            log.exception("snapshot failed")
            return
        if text != self._snapshot:
            self._snapshot = text
            self._snapshot_rev += 1
            for fn in list(self.listeners):
                try:
                    fn(text)
                except Exception:
                    pass

    # --------------------------------------------------------- persistence --
    def settings_dict(self) -> dict:
        return {"version": 1, "voci": [v.to_dict() for v in self.voices], "clima": self.climate,
                "autosemina": self.autosemina, "bpm": self.base_bpm(), "swing": self.swing,
                "clock": self.clock_mode, "port_clock": self.port_clock,
                "armonia": {"root": self.harmony.root, "scale": self.harmony.scale,
                            "progression": [list(p) for p in self.harmony.progression],
                            "tension": self.harmony.tension, "drift": self.harmony.drift},
                "frase": self.arr.phrase_bars, "auto_drop": self.arr.auto_drop,
                "pilot_minutes": self.arr.pilot_minutes}

    def _load(self) -> None:
        if not self.store:
            self.humus.seed_defaults(self.rng)
            return
        s = self.store.load("impostazioni") or {}
        try:
            if s.get("voci"):
                self.voices = [Voice.from_dict(d) for d in s["voci"]][:8]
                while len(self.voices) < 8:
                    self.voices.append(default_voices()[len(self.voices)])
                for i, v in enumerate(self.voices):
                    v.index = i
                    v.mute = v.solo = False
            self.climate.update({k: float(v) for k, v in (s.get("clima") or {}).items() if k in CLIMATE_KEYS})
            self.autosemina = bool(s.get("autosemina", True))
            self._base_bpm = float(s.get("bpm", 124.0))
            self.bpm = self._base_bpm
            self.spt = seconds_per_tick(self.bpm)
            self.swing = s.get("swing")
            self.clock_mode = s.get("clock", "interno")
            self.port_clock.update(s.get("port_clock") or {})
            a = s.get("armonia") or {}
            self.harmony.root = int(a.get("root", 9))
            self.harmony.scale = a.get("scale", "minore") if a.get("scale", "minore") in SCALES else "minore"
            if a.get("progression"):
                self.harmony.progression = [tuple(int(x) for x in p) for p in a["progression"]]
            self.harmony.tension = float(a.get("tension", 0.0))
            self.harmony.drift = float(a.get("drift", 0.0))
            self.arr.phrase_bars = int(s.get("frase", 16))
            self.arr.auto_drop = bool(s.get("auto_drop", True))
            self.arr.pilot_minutes = float(s.get("pilot_minutes", 20.0))
        except Exception:
            log.exception("settings invalid, using defaults")
        seeds = self.store.load("humus")
        if seeds:
            self.humus.load(seeds)
        else:
            self.humus.seed_defaults(self.rng)
        self._dirty_humus_rev = self.humus.revision
        self.harmony.reset(0)

    def _save(self, force: bool = False) -> None:
        self._last_save = self.clock()
        if not self.store:
            return
        if self._dirty_settings or force:
            self._dirty_settings = False
            self.store.save_later("impostazioni", self.settings_dict())
        if self.humus.revision != self._dirty_humus_rev or force:
            self._dirty_humus_rev = self.humus.revision
            self.store.save_later("humus", self.humus.to_list(), delay=20.0)
