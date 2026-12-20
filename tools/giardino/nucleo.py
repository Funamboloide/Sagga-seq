# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.43 THE GARDEN (il giardino): the mind of HUMUS REGISTA 1.0 (its regista_core.py), in SAGGA.

What 0.43 changes from HUMUS REGISTA's (the rest is as it wrote it, below):
  * the notes keep their length: up to 64 steps (FRASE's LEN 101-164, an FM-1 of 0.43; HUMUS REGISTA had two steps at
    the most), and a chord stays a chord (it sent them already: an FM-1 before 0.43 kept the last note);
  * track 12 is nobody's by default ("niente": SAGGA keeps it for the player - no KIT, no BAND writes there);
  * the humus is kept between evenings (sagga_giardino.py writes it on the SD card): what dies today feeds the garden
    of next week; seeds can be harvested, kept, thrown away from the hub's page (handle "cmd");
  * status() says the humus too.

HUMUS as SAGGA SEQ's regista: the garden writes phrases on SAGGA's tracks.

SAGGA SEQ (0.9 and later) tells a program on the Pi where the set is - STATO, at every bar line: the bar, its place in
the phrase, the key, the chord, the energy, the genre - and takes phrases from it: FRASE, up to four bars of sixteen
steps on one track, that the FM-1 writes at the next bar. It says when a hand changes a track (TOCCATA) and when one
of the sixteen rules of the grid's REGIA view is tapped (REGIA TASTO); the Pi lights those rules (REGIA LED).

This module is the regista's mind and has no MIDI in it. RegistaCore.handle(kind, arg) takes what the FM-1 said and
returns what to send: ("frase", track, bars, steps) and ("led", sixteen values). It runs on one thread.

The garden is HUMUS's own engine (humus/core), run a few bars ahead of SAGGA with its tempo out of the way: it is
asked for bars, not for time. Its organisms are born, grow, mutate, decline and die as in HUMUS; what they play in a
bar becomes steps on SAGGA's tracks:

    T1 kick  T2 snare, clap, rim  T3 hat  T4 percussion  T5 open hat, ride, crash      (the CASSA and PERCUSS voices)
    T6 BASSO  T7 RADICE  T8 MELODIA  T9 ACCORDI  T10 TAPPETO  T11 CANTO  T12 toms and the odd percussion

The melodic parts are written on the tonic, in SAGGA's key: a track that FOLLOWs the harmony moves them with the
chord that plays, which is how SAGGA's own parts are written. Within a phrase every loop plays what the first one
played; the last loop of a phrase may vary (and carries HUMUS's fill); lives change at the phrase, as in SAGGA.

The garden writes only on the tracks whose rule is lit, and only once its organism there is born. A hand on a track
(TOCCATA) turns its rule off: the garden steps aside and the track keeps the last phrase it wrote.

Rules: 1-12 the tracks; 13 AUTOSEMINA (a voice that dies is sown again at a next phrase); 14 VENTO (the organisms
mutate); 15 GELA (lives stop and nothing more is written: what plays stays); 16 FINE (the garden withers, a voice at
a time; tapped again once it is over: a new garden).
"""
from __future__ import annotations

import json
import os
import random
import time
from dataclasses import dataclass, field

from humus.core import music
from humus.core import species as species_lib
from humus.core.engine import Engine, _leave_rank, _kick_hits
from humus.core.timebase import BAR, SIXTEENTH, seconds_per_tick

__version__ = "1.0.0+sagga-0.43"

TRACKS = 12
RULES = 16
R_AUTOSEMINA, R_VENTO, R_GELA, R_FINE = 12, 13, 14, 15
STEPS_PER_BAR = 16
MAX_ENTRIES = 64                 # a FRASE frame holds 64 notes (sagga_grid_bridge.frase_frame)
MAX_POLY = 6                     # the notes a step of SAGGA holds (SQ_POLY)
LED_OFF, LED_ON, LED_PASSING = 0, 1, 2

# HUMUS's eight voices (humus.core.voice.default_voices)
V_CASSA, V_BASSO, V_ACCORDI, V_MELODIA, V_TAPPETO, V_PERCUSS, V_CANTO, V_RADICE = range(8)
DRUM_VOICES = (V_CASSA, V_PERCUSS)

# what a track of SAGGA is for the garden: a part of HUMUS's kits (the drum kinds it takes) or one of its voices
ROLES = {
    "cassa": (V_CASSA, ("kick",)),
    "rullante": (V_CASSA, ("snare", "clap", "rim")),
    "hat": (V_CASSA, ("hat",)),
    "percussioni": (V_PERCUSS, ("perc", "shaker", "tom", "fx")),
    "piatti": (V_CASSA, ("openhat", "ride", "crash")),
    "campioni": (V_PERCUSS, ("tom", "fx")),          # lit: the toms and the odd percussion leave PERCUSSIONI for it
    "basso": (V_BASSO, None), "basso2": (V_RADICE, None), "lead": (V_MELODIA, None),
    "accordi": (V_ACCORDI, None), "pad": (V_TAPPETO, None), "arpeggio": (V_CANTO, None),
}
DRUM_ORDER = ("cassa", "rullante", "hat", "percussioni", "piatti")
# SAGGA's tracks: a project made new by 0.34 or later ("nuovo": drums 1-5, the basses 6 and 7, then lead, chords, pad,
# arp, the samples), and the IL SET template of the manual, where a track is its channel
LAYOUTS = {
    "nuovo": ["cassa", "rullante", "hat", "percussioni", "piatti", "basso", "basso2", "lead", "accordi", "pad",
              "arpeggio", "niente"],                    # (SAGGA 0.43: track 12 is the player's; "campioni" in HUMUS REGISTA)
    "il_set": ["cassa", "basso", "basso2", "rullante", "hat", "percussioni", "piatti", "lead", "accordi", "pad",
               "arpeggio", "campioni"],
}
# HUMUS plays its drums with General MIDI notes here: each note says its kind
GM_KIND = {35: "kick", 36: "kick", 37: "rim", 38: "snare", 40: "snare", 39: "clap", 42: "hat", 44: "hat",
           46: "openhat", 70: "shaker", 62: "perc", 63: "perc", 64: "perc", 45: "tom", 47: "tom", 50: "tom",
           49: "crash", 51: "ride", 56: "fx"}
GM_NOTE = {"kick": 36, "snare": 38, "clap": 39, "rim": 37, "hat": 42, "openhat": 46, "shaker": 70, "perc": 63,
           "tom": 45, "crash": 49, "ride": 51, "fx": 56}

# SAGGA SEQ's genres, in its order (sagga_beats.h, SQ_GENRE_*), and the HUMUS species each one grows
SAGGA_GENRES = ["TECHNO", "HARDTECHNO", "DUB TECHNO", "HOUSE", "UK GARAGE", "UK FUNKY", "DUBSTEP", "JUNGLE",
                "REGGAETON", "BATIDA", "GQOM", "DUB", "HYPERPOP", "DRUM+BASS", "BALANI", "FOOTWORK", "TRANCE",
                "UK DRILL", "HARDCORE", "PHONK", "BAILE FUNK", "MERENGUE"]
GENRE_SPECIES = {"TECHNO": "techno", "HARDTECHNO": "hard_techno", "DUB TECHNO": "minimal", "HOUSE": "house",
                 "UK GARAGE": "uk_garage", "UK FUNKY": "afro_house", "DUBSTEP": "dubstep", "JUNGLE": "jungle",
                 "REGGAETON": "reggaeton", "BATIDA": "afro_house", "GQOM": "gqom", "DUB": "dancehall",
                 "HYPERPOP": "trap", "DRUM+BASS": "drum_and_bass", "BALANI": "afrobeats", "FOOTWORK": "footwork",
                 "TRANCE": "trance", "UK DRILL": "trap", "HARDCORE": "hardcore", "PHONK": "phonk",
                 "BAILE FUNK": "baile_funk", "MERENGUE": "afro_house"}

# SAGGA's 21 scales (sagga_seq_core.c SCALE_MASK) and the seven-note scale its harmony counts in (sq_harm_scale)
SAGGA_SCALE_NOTES = [
    list(range(12)), [0, 2, 4, 5, 7, 9, 11], [0, 2, 3, 5, 7, 8, 10], [0, 2, 3, 5, 7, 9, 10], [0, 1, 3, 5, 7, 8, 10],
    [0, 2, 4, 6, 7, 9, 11], [0, 2, 4, 5, 7, 9, 10], [0, 1, 3, 5, 6, 8, 10], [0, 2, 3, 5, 7, 8, 11],
    [0, 2, 3, 5, 7, 9, 11], [0, 2, 4, 7, 9], [0, 3, 5, 7, 10], [0, 3, 5, 6, 7, 10], [0, 2, 4, 6, 8, 10],
    [0, 1, 4, 5, 7, 8, 10], [0, 2, 3, 7, 8], [0, 2, 3, 6, 7, 8, 11], [0, 1, 4, 5, 7, 8, 11], [0, 2, 4, 6, 7, 9, 10],
    [0, 2, 3, 4, 7, 9], [0, 1, 5, 7, 10]]
SAGGA_SCALE_NAMES = ["CHROMATIC", "MAJOR", "MINOR", "DORIAN", "PHRYGIAN", "LYDIAN", "MIXOLYDIAN", "LOCRIAN",
                     "HARMONIC MINOR", "MELODIC MINOR", "PENTATONIC MAJOR", "PENTATONIC MINOR", "BLUES", "WHOLE TONE",
                     "PHRYGIAN DOMINANT", "HIRAJOSHI", "HUNGARIAN MINOR", "DOUBLE HARMONIC", "LYDIAN DOMINANT",
                     "MAJOR BLUES", "IN SEN"]
_MAJOR, _MINOR, _PHRYGIAN, _LYDIAN = 1, 2, 4, 5
_PARENT = {10: _MAJOR, 19: _MAJOR, 13: _LYDIAN, 20: _PHRYGIAN}
NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def frase_len(steps_long: float) -> int:
    """SAGGA 0.43: a note's length as a FRASE says it - 1..100 the gate of a step, 101 a step and a half, 102..164 two
    to 64 steps (the bridge makes it two steps for an FM-1 before 0.43)"""
    if steps_long < 1.25:
        return max(1, min(100, int(round(steps_long * 100))))
    if steps_long < 1.75:
        return 101
    return min(164, 100 + int(round(steps_long)))


def harmony_scale(scale: int) -> int:
    """sq_harm_scale: a seven-note scale is its own; the others count in their parent (no key: minor)"""
    if 0 <= scale < len(SAGGA_SCALE_NOTES) and len(SAGGA_SCALE_NOTES[scale]) == 7:
        return scale
    return _PARENT.get(scale, _MINOR)


def humus_scale_name(scale: int) -> str:
    """the name of SAGGA's scale in HUMUS's table of scales (added there the first time)"""
    hs = harmony_scale(scale)
    name = "sagga-%d" % hs
    if name not in music.SCALES:
        music.SCALES[name] = list(SAGGA_SCALE_NOTES[hs])
    return name


DEFAULTS = {
    "acceso": True,           # false: the bridge runs without the regista
    "ordine": "nuovo",        # SAGGA's tracks: "nuovo" (a project of 0.34 or later), "il_set", or twelve roles
    "tracce_accese": [],      # tracks (1-12) the garden plays from the start; usually none: you light them
    "battute": 2,             # the bars of a phrase written on a track (1, 2 or 4): the loop of your patterns
    "battute_traccia": {},    # ... for one track: {"9": 4}
    "nota_batterie": 60,      # the note of the drum tracks (their PEN): C4, SAGGA's own; on IL SET your M8 note N
    "note_traccia": {},       # ... for one track: {"1": 60, "4": 62}
    "batterie_gm": False,     # true: every drum its General MIDI note (one drum machine on one channel)
    "forma": 0.85,            # HUMUS's FORMA: cultivated, layers in and out at the phrase
    "acqua": 0.7,             # how long the voices live
    "vento": 0.3,             # how much they mutate (rule 14 turns it off and on)
    "luce": 0.5,              # density as the genome writes it
    "rinnovo": 0.8,           # the chance a voice that died is sown again at each new phrase
    "generi": {},             # SAGGA genre -> HUMUS species: {"DUB": "minimal"}
    "seme": None,             # the garden's seed (None: a new garden every time)
}


def load_config(paths=None) -> dict:
    """the defaults with the first file found on top (JSON); a broken file is said and left out"""
    cfg = json.loads(json.dumps(DEFAULTS))
    for p in paths or []:
        if p and os.path.isfile(p):
            try:
                with open(p, encoding="utf-8") as f:
                    mine = json.load(f)
                cfg.update({k: v for k, v in mine.items() if not str(k).startswith("_")})
                cfg["_file"] = p
            except (OSError, ValueError) as e:
                cfg["_error"] = "%s: %s" % (p, e)
            break
    return cfg


# --------------------------------------------------------------------------------------------- the garden's engine
class RegistaEngine(Engine):
    """HUMUS's engine asked for bars: no ports, no time of its own; what it plays is kept with its tick."""

    def __init__(self, seed=None, climate=None):
        super().__init__(store=None, seed=seed)
        self.clock = lambda: 0.0
        self.bpm = self._base_bpm = 120.0
        self.spt = seconds_per_tick(self.bpm)
        self.ports = {}
        self.port_clock = {}
        for v in self.voices:
            v.output = "REGISTA"
            if v.role == "ritmo":
                v.drum_map = "GM"
        self.climate.update(climate or {})
        self.captured: list[tuple] = []        # (voice, note, vel, tick, length in ticks)
        self.needed: set[int] = set()          # the voices whose tracks are lit
        self.fine = False                      # FINE: the garden withers and nothing is sown again
        self.trapianto = False                 # a new genre: the old voices leave one by one, new ones are sown
        self.rinnovo = 0.8
        self.replant = True                    # AUTOSEMINA
        self.loop_bars = 2
        self._cur_tick = 0

    # SAGGA keeps the tempo: HUMUS's never moves
    def cmd_bpm(self, value=None, delta=None):
        return None

    def _emit(self, v, note, vel, t_on, dur_s, ch=None):
        tick = self._cur_tick + (t_on - self.tick_time(self._cur_tick)) / self.spt
        self.captured.append((v.index, int(note), int(vel), tick, max(1.0, dur_s / self.spt)))

    def _process_tick(self, t):
        self._cur_tick = t
        super()._process_tick(t)

    def _on_bar(self, t):
        self._reseed(t)
        super()._on_bar(t)
        self._replant(t)
        if self.trapianto and not self._end_queue and not any(o is not None and o.life.cutting for o in self.organisms):
            self.trapianto = False
            self.ending = self.fine

    def _reseed(self, t):
        """every loop of a phrase plays what its first loop played (the dice of the steps are the same); the last
        loop of the phrase has dice of its own"""
        bar = t // BAR
        P = max(1, self.arr.phrase_bars)
        L = max(1, min(self.loop_bars, P))
        if bar % L:
            return
        phrase = bar // P
        last = (bar % P) >= P - L
        for org in self.organisms:
            if org is None:
                continue
            base = getattr(org, "_regista_seed", None)
            if base is None:
                base = org._regista_seed = random.getrandbits(30)
            org.rng.seed(base * 7919 + phrase * 2 + (1 if last else 0))

    def _autosemina(self, t):
        """HUMUS's own replanting is replaced by the regista's (in _on_bar)"""
        return None

    def _replant(self, t):
        """a lit voice that died is sown again at once (it is born at the next phrase, as every cultivated seed)"""
        if self.fine or not self.replant:
            return
        for i in sorted(self.needed):
            if self.organisms[i] is None and not self.voices[i].mute and self.rng.random() < self.rinnovo:
                self._sow(i, None, quiet=True)

    def leave_one_by_one(self, t, gap=3):
        """the living voices leave one at a time (HUMUS's own order: melodies, percussion, harmony, bass, the kick,
        the pad last), each withering over eight bars heard bar by bar"""
        for i, o in enumerate(self.organisms):
            if o is not None and not o.life.emerged:
                self.organisms[i] = None         # (a seed not yet born does not sprout any more)
        alive = [i for i, o in enumerate(self.organisms) if o is not None]
        drums = [self.organisms[i] for i in alive if self.organisms[i].genome.role == "ritmo"]
        heart = max(drums, key=_kick_hits) if drums else None
        if heart is not None and _kick_hits(heart) == 0:
            heart = None
        order = sorted(alive, key=lambda i: (_leave_rank(self.organisms[i], heart), i))
        self._end_queue = [(t + k * gap * BAR, i) for k, i in enumerate(order)]
        self.ending = True
        return order


# --------------------------------------------------------------------------------------------- what SAGGA is told
@dataclass
class Sent:
    steps: tuple = ()
    bar: int = -1                # the bar (ours) it was sent at
    answered: bool = True


@dataclass
class RegistaCore:
    cfg: dict = field(default_factory=lambda: json.loads(json.dumps(DEFAULTS)))
    log: object = print
    seed: int | None = None

    def __post_init__(self):
        seed = self.seed if self.seed is not None else self.cfg.get("seme")
        self.rng = random.Random(seed)
        self.eng = RegistaEngine(seed=self.rng.getrandbits(30), climate={
            "forma": float(self.cfg["forma"]), "acqua": float(self.cfg["acqua"]),
            "vento": float(self.cfg["vento"]), "luce": float(self.cfg["luce"])})
        self.eng.rinnovo = float(self.cfg["rinnovo"])
        self.eng.loop_bars = self._bars_global()
        self.vento_on = float(self.cfg["vento"])
        self._layout()
        self.rules = [False] * RULES
        self.rules[R_AUTOSEMINA] = True
        self.rules[R_VENTO] = self.vento_on > 0
        for t in self.cfg.get("tracce_accese") or []:
            if 1 <= int(t) <= TRACKS and (int(t) - 1) in self.voice_of:
                self.rules[int(t) - 1] = True
        self.frozen = False
        self.taken: set[int] = set()           # tracks the garden has written on since their rule was lit
        self.sent: dict[int, Sent] = {}
        self.parts: dict[int, dict[int, list]] = {}    # our bar -> track -> [(step, note, vel, len), ...]
        self.next_bar = None                   # the next bar the engine makes (ours)
        self.bar = None                        # the bar SAGGA plays (ours)
        self.raw_bar = None
        self.phrase_bars = 16
        self.playing = False
        self.genre = None
        self.key = (9, 2)                      # LA minore until SAGGA says
        self.harm = 0
        self.led_last = None
        self._mono = -1                        # our bars never go back (a restart goes on from the last)
        self._update_needed()
        self._set_key(*self.key)
        self._set_species("techno")

    # ------------------------------------------------------------------ helpers
    def _layout(self):
        """track -> role, from "ordine" (a name of LAYOUTS or a list of twelve roles; an unknown role: nothing)"""
        lay = self.cfg.get("ordine") or "nuovo"
        roles = list(LAYOUTS.get(lay, LAYOUTS["nuovo"])) if isinstance(lay, str) else [str(r) for r in lay]
        roles = (roles + ["niente"] * TRACKS)[:TRACKS]
        self.role = [r if r in ROLES else "niente" for r in roles]
        self.voice_of = {t: ROLES[r][0] for t, r in enumerate(self.role) if r in ROLES}
        self.track_of_voice = {}
        for t, r in enumerate(self.role):
            if r in ROLES and ROLES[r][1] is None:
                self.track_of_voice.setdefault(ROLES[r][0], t)
        self.kind_track = {}
        for name in DRUM_ORDER:
            for t, r in enumerate(self.role):
                if r == name:
                    for kind in ROLES[name][1]:
                        self.kind_track.setdefault(kind, t)
                    break
        self.extra_track = next((t for t, r in enumerate(self.role) if r == "campioni"), None)

    def _bars_global(self) -> int:
        b = int(self.cfg.get("battute") or 2)
        return b if b in (1, 2, 4) else 2

    def bars_of(self, t: int) -> int:
        b = (self.cfg.get("battute_traccia") or {}).get(str(t + 1))
        b = int(b) if b else self._bars_global()
        b = b if b in (1, 2, 4) else 2
        return min(b, self.phrase_bars)

    def drum_note(self, t: int, kind: str) -> int:
        if self.cfg.get("batterie_gm"):
            return GM_NOTE.get(kind, 63)
        n = (self.cfg.get("note_traccia") or {}).get(str(t + 1))
        return int(n if n is not None else self.cfg.get("nota_batterie", 60)) & 0x7F

    def species_for(self, genre: int) -> str:
        name = SAGGA_GENRES[genre] if 0 <= genre < len(SAGGA_GENRES) else "TECHNO"
        sp = (self.cfg.get("generi") or {}).get(name) or GENRE_SPECIES.get(name, "techno")
        return sp if sp in species_lib.SPECIES else "techno"

    def _update_needed(self):
        self.eng.needed = {self.voice_of[t] for t in range(TRACKS) if self.rules[t] and t in self.voice_of}

    def _set_key(self, root: int, scale: int):
        e = self.eng
        e.harmony.root = int(root) % 12
        e.harmony.scale = humus_scale_name(int(scale))
        e.harmony.pending_key = None

    def _set_species(self, sp: str):
        e = self.eng
        for v in e.voices:
            v.species = sp
        prog = species_lib.get(sp).get("progressioni") or []
        size = 3
        try:
            size = int(prog[0][0][2])
        except (IndexError, TypeError, ValueError, KeyError):
            pass
        # on the tonic: SAGGA's harmony moves what FOLLOWs it
        e.harmony.progression = [(0, 4, size)]
        e.harmony.pending_progression = None
        e.harmony.drift = 0.0
        e.harmony.index = 0
        e.harmony.chord_degree, e.harmony.chord_size = 0, size

    def _sow_needed_now(self):
        e = self.eng
        for i in sorted(e.needed):
            if e.organisms[i] is None:
                e._sow(i, None, quiet=True)

    def _say(self, text: str):
        try:
            self.log("humus: " + text)
        except Exception:
            pass

    # ------------------------------------------------------------------ the engine, bar by bar
    def _start(self, bar: int):
        """the garden's clock starts so that its next bar is `bar` (ours); a withering under way goes on"""
        e = self.eng
        old_tick = e.tick
        ending, queue = e.ending, list(e._end_queue)
        if e.playing:
            e.playing = False
        e._start_transport(at=0.0, external=True)
        e.ending = ending
        e._end_queue = [(t - old_tick + bar * BAR, i) for t, i in queue]
        e.tick = e.tick0 = bar * BAR
        e.t0 = 0.0
        e.harmony.reset(bar * BAR)
        for org in e.organisms:
            if org is not None:
                org.origin_tick = bar * BAR
        e.captured.clear()
        self.parts.clear()
        self.next_bar = bar

    def _make_bar(self):
        """one bar more out of the engine; the bar before it is complete then (a note a little early belongs to the
        next one)"""
        e = self.eng
        b = self.next_bar
        for t in range(b * BAR, (b + 1) * BAR):
            e._process_tick(t)
            e.tick = t + 1
            if not t & 63:
                time.sleep(0)                       # (the bridge's own thread gets its turn: the grid stays quick)
        self.next_bar = b + 1
        done = b - 1
        keep, mine = [], []
        for ev in e.captured:
            idx = int(ev[3] / SIXTEENTH + 0.5)
            (mine if idx // STEPS_PER_BAR <= done else keep).append(ev)
        e.captured = keep
        self.parts[done] = self._parts_of(done, mine)
        for old in [k for k in self.parts if k < done - 8]:
            del self.parts[old]

    def _parts_of(self, bar: int, events) -> dict[int, list]:
        """the bar's notes on SAGGA's tracks: [(step, note, vel, len)], len 1-100 the gate, 0 two steps"""
        drums: dict[int, dict[int, tuple]] = {}
        mel: dict[int, dict[tuple, tuple]] = {}
        extra = self.extra_track if (self.extra_track is not None and self.rules[self.extra_track]) else None
        for v, note, vel, tick, length in events:
            idx = int(tick / SIXTEENTH + 0.5)
            if idx // STEPS_PER_BAR != bar:
                continue
            step = idx % STEPS_PER_BAR
            steps_long = length / SIXTEENTH
            gate = frase_len(steps_long)
            if v in DRUM_VOICES:
                kind = GM_KIND.get(note, "perc")
                if extra is not None and kind in ROLES["campioni"][1]:
                    t = extra
                else:
                    t = self.kind_track.get(kind, self.kind_track.get("perc"))
                if t is None:
                    continue
                cur = drums.setdefault(t, {}).get(step)
                if cur is None or vel > cur[2]:
                    drums[t][step] = (step, self.drum_note(t, kind), vel, gate)
            else:
                t = self.track_of_voice.get(v)
                if t is None:
                    continue
                cell = mel.setdefault(t, {})
                cur = cell.get((step, note))
                if cur is None or vel > cur[2]:
                    cell[(step, note)] = (step, note & 0x7F, max(1, min(127, vel)), gate)
        out: dict[int, list] = {}
        for t, by_step in drums.items():
            out[t] = sorted(by_step.values())
        for t, cell in mel.items():
            per: dict[int, list] = {}
            for e in sorted(cell.values(), key=lambda e: (e[0], -e[2], e[1])):
                if len(per.setdefault(e[0], [])) < MAX_POLY:
                    per[e[0]].append(e)
            out[t] = sorted(x for lst in per.values() for x in lst)
        return out

    def phrase(self, t: int, first: int, bars: int) -> tuple:
        """track t's steps from our bar `first`, `bars` long: 16 a bar, at most 64 notes (the softest go)"""
        steps = []
        for k in range(bars):
            for s, note, vel, gate in self.parts.get(first + k, {}).get(t, []):
                steps.append((s + STEPS_PER_BAR * k, note, vel, gate))
        if len(steps) > MAX_ENTRIES:
            keep = sorted(steps, key=lambda e: -e[2])[:MAX_ENTRIES]
            steps = sorted(keep)
        return tuple(steps)

    def voice_born(self, t: int) -> bool:
        v = self.voice_of.get(t)
        org = None if v is None else self.eng.organisms[v]
        return org is not None and org.life.emerged

    # ------------------------------------------------------------------ what the FM-1 says
    def handle(self, kind: str, arg):
        try:
            if kind == "stato":
                return self.on_stato(arg)
            if kind == "risposta":
                return self.on_risposta(*arg)
            if kind == "toccata":
                return self.on_toccata(arg)
            if kind == "key":
                return self.on_key(arg)
            if kind == "hello":
                return [("led", self.leds())]
            if kind == "cmd":                       # (SAGGA 0.43: from the hub's page)
                return self.on_cmd(arg or {})
        except Exception as e:                      # (the regista never stops the bridge)
            self._say("errore %s: %s" % (type(e).__name__, e))
        return []

    def on_stato(self, st: dict):
        out = []
        P = int(st.get("phrase_bars") or 16)
        P = P if P in (4, 8, 16) else 16
        if P != self.phrase_bars:
            self.phrase_bars = P
            self.eng.arr.phrase_bars = P
            self.eng.loop_bars = min(self._bars_global(), P)
        key = (int(st.get("root", 9)) % 12, int(st.get("scale", 2)))
        if key != self.key:
            self.key = key
            self._set_key(*key)
            self._say("tonalita' %s %s" % (NOTE_NAMES[key[0]], SAGGA_SCALE_NAMES[key[1]]
                                            if 0 <= key[1] < len(SAGGA_SCALE_NAMES) else key[1]))
        self.harm = int(st.get("harm", 0))
        genre = int(st.get("set_genre", 0))
        if genre != self.genre:
            first = self.genre is None
            self.genre = genre
            sp = self.species_for(genre)
            self._set_species(sp)
            alive = any(o is not None for o in self.eng.organisms)
            if not first and alive and not self.eng.fine:
                order = self.eng.leave_one_by_one(self.eng.tick)
                self.eng.trapianto = True
                self._say("genere %s: le voci di prima lasciano il posto a %s (%d)" % (
                    SAGGA_GENRES[genre] if 0 <= genre < len(SAGGA_GENRES) else genre, sp, len(order)))
            else:
                self._say("genere %s: il giardino cresce %s" % (
                    SAGGA_GENRES[genre] if 0 <= genre < len(SAGGA_GENRES) else genre, sp))
        playing = bool(st.get("playing"))
        if not playing:
            if self.playing:
                self.playing = False
                self.eng.playing = False
                self._say("fermo")
            self.bar = None
            self.raw_bar = None
            out += self._led_if_changed()
            return out
        raw = int(st.get("bar", 0))
        p = int(st.get("phrase_bar", 0)) % P
        if self.playing and raw == self.raw_bar:
            out += self._led_if_changed()          # (a STATO in the bar: a chord, a scene, a snapshot)
            return out
        gap = raw - self.raw_bar if (self.playing and self.bar is not None and self.raw_bar is not None) else 0
        if 1 <= gap <= 8 and (self.bar + gap) % P == p:
            self.bar += gap                         # (a STATO lost on the way: the garden goes on in step)
        else:
            # (re)start: our bar keeps SAGGA's place in the phrase and never goes back
            base = self._mono + 1
            bar = base - (base % P) + p
            if bar < base:
                bar += P
            self.bar = bar
            self._start(bar + 1)
            for s in self.sent.values():
                s.answered = True                   # (what was waiting before is not waited for)
            if not self.playing:
                self._say("via (frase %d/%d)" % (p + 1, P))
            self.playing = True
        self._mono = self.bar
        self.raw_bar = raw
        out += self._new_bar()
        out += self._led_if_changed()
        return out

    def _new_bar(self):
        """at a bar line: phrases for the tracks whose loop begins at the next bar"""
        out = []
        b = self.bar
        need_to = b + 1 + max([self.bars_of(t) for t in range(TRACKS)] + [1])
        while self.next_bar is not None and self.next_bar <= need_to:
            self._make_bar()
        if self.frozen:
            return out
        P = self.phrase_bars
        nxt = (b + 1) % P
        for t in range(TRACKS):
            if not self.rules[t]:
                continue
            L = self.bars_of(t)
            if nxt % L:
                continue
            steps = self.phrase(t, b + 1, L)
            last = self.sent.get(t)
            if last is not None and not last.answered and b - last.bar < 2 * L:
                continue                            # (its phrase has not been answered yet)
            if t not in self.taken:
                if not steps:
                    continue                        # the garden takes a track when its voice plays there
                self.taken.add(t)
                self._say("T%d: il giardino entra" % (t + 1))
            elif last is not None and last.steps == steps:
                continue
            self.sent[t] = Sent(steps=steps, bar=b, answered=False)
            out.append(("frase", t, L, list(steps)))
        return out

    def on_risposta(self, t: int, code: int):
        s = self.sent.get(t)
        if code == 0:
            if s is not None:
                s.answered = True
        elif code == 1:                              # busy: a phrase is waiting - again at the next loop
            if s is not None:
                s.answered = True
                s.steps = ("?",)
        elif code == 2:                              # the track is locked: the garden leaves it
            if self.rules[t]:
                self.rules[t] = False
                self.taken.discard(t)
                self._update_needed()
                self._say("T%d e' bloccata: il giardino la lascia" % (t + 1))
        else:
            if s is not None:
                s.answered = True
                s.steps = ("?",)                     # (sent again at the next loop)
        return self._led_if_changed()

    def on_toccata(self, t: int):
        if 0 <= t < TRACKS and self.rules[t]:
            self.rules[t] = False
            self.taken.discard(t)
            self.sent.pop(t, None)
            self._update_needed()
            self._say("T%d: una mano - il giardino si fa da parte" % (t + 1))
        return self._led_if_changed()

    def on_key(self, k: int):
        e = self.eng
        if 0 <= k < TRACKS:
            if k not in self.voice_of:
                self._say("T%d: nell'ordine delle tracce non e' di nessuna voce" % (k + 1))
                return [("led", self.leds())]
            self.rules[k] = not self.rules[k]
            if self.rules[k]:
                self.sent.pop(k, None)
                self.taken.discard(k)
                self._update_needed()
                v = self.voice_of[k]
                if e.organisms[v] is None and not e.fine:
                    e._sow(v, None, quiet=True)
                self._say("T%d (%s): il giardino ci semina" % (k + 1, self.role[k]))
            else:
                self.taken.discard(k)
                self._update_needed()
                self._say("T%d: il giardino la lascia" % (k + 1))
        elif k == R_AUTOSEMINA:
            self.rules[k] = not self.rules[k]
            e.replant = self.rules[k]
            self._say("autosemina " + ("accesa" if e.replant else "spenta"))
        elif k == R_VENTO:
            self.rules[k] = not self.rules[k]
            e.climate["vento"] = (self.vento_on or 0.3) if self.rules[k] else 0.0
            self._say("vento " + ("acceso" if self.rules[k] else "fermo: le voci non mutano"))
        elif k == R_GELA:
            self.frozen = not self.frozen
            self.rules[k] = self.frozen
            for org in e.organisms:
                if org is not None:
                    org.life.frozen = self.frozen
            self._say("gelo: quello che suona resta" if self.frozen else "disgelo")
        elif k == R_FINE:
            if not e.fine:
                e.fine = True
                order = e.leave_one_by_one(e.tick)
                self._say("fine: il giardino appassisce, una voce alla volta (%d)" % len(order))
            elif not any(o is not None for o in e.organisms):
                e.fine = False
                e.ending = False
                e.trapianto = False
                e._end_queue = []
                self._sow_needed_now()
                self._say("un giardino nuovo")
            else:
                self._say("fine: sta ancora appassendo")
        return [("led", self.leds())]

    # ------------------------------------------------------------------ the sixteen lights
    def leds(self) -> list[int]:
        e = self.eng
        out = []
        for t in range(TRACKS):
            if not self.rules[t]:
                out.append(LED_OFF)
                continue
            v = self.voice_of.get(t)
            org = None if v is None else e.organisms[v]
            dying = org is not None and org.life.emerged and (org.life.cutting or org.stage == "declino")
            out.append(LED_PASSING if dying else LED_ON)
        out.append(LED_ON if self.rules[R_AUTOSEMINA] else LED_OFF)
        out.append(LED_ON if self.rules[R_VENTO] else LED_OFF)
        out.append(LED_ON if self.frozen else LED_OFF)
        if e.fine:
            out.append(LED_PASSING if any(o is not None for o in e.organisms) else LED_ON)
        else:
            out.append(LED_OFF)
        return out

    def _led_if_changed(self):
        now = self.leds()
        if now != self.led_last:
            self.led_last = now
            return [("led", now)]
        return []

    # ------------------------------------------------------------------ SAGGA 0.43: the hub's page
    def on_cmd(self, c: dict):
        """{"cmd": "raccogli", "traccia": 1-12} the organism growing there becomes a kept seed; "proteggi" / "elimina"
        {"seme": id}; "terra_nuova": every organism back to the humus, the garden starts again from it"""
        e = self.eng
        cmd = str(c.get("cmd", ""))
        if cmd == "raccogli":
            t = int(c.get("traccia", 0)) - 1
            v = self.voice_of.get(t)
            org = None if v is None else e.organisms[v]
            if org is None:
                self._say("raccogli T%d: non ci cresce niente" % (t + 1))
            else:
                e.humus.add(org.genome, "raccolto", protected=True)
                self._say("raccolto %s da T%d: e' un seme conservato" % (org.genome.name, t + 1))
        elif cmd == "proteggi":
            on = e.humus.protect(str(c.get("seme", "")), c.get("on"))
            self._say("seme %s: %s" % (c.get("seme"), "conservato" if on else "lasciato al tempo"))
        elif cmd == "elimina":
            if e.humus.remove(str(c.get("seme", ""))):
                self._say("seme %s tolto dall'humus" % c.get("seme"))
        elif cmd == "terra_nuova":
            n = 0
            for i, o in enumerate(e.organisms):
                if o is not None:
                    e.humus.add(o.genome, "compost", freshness=0.8)
                    e.organisms[i] = None
                    n += 1
            e.fine = e.ending = e.trapianto = False
            e._end_queue = []
            self.sent.clear()
            self._sow_needed_now()
            self._say("terra nuova: %d voci tornano nell'humus, il giardino riparte da li'" % n)
        else:
            self._say("comando sconosciuto: %r" % cmd)
        return self._led_if_changed()

    def humus_items(self) -> list:
        return self.eng.humus.to_list()

    def humus_load(self, items) -> int:
        """the humus kept from another evening, in place of the first handful HUMUS sows into a bare soil"""
        if items:
            self.eng.humus.load(items)
        return len(self.eng.humus.seeds)

    # ------------------------------------------------------------------ for a look from outside (tests, the log)
    def status(self) -> dict:
        e = self.eng
        seeds = e.humus.seeds
        origins = {}
        for sd in seeds:
            k = getattr(sd.genome, "origin", "") or "?"
            origins[k] = origins.get(k, 0) + 1
        newest = sorted(seeds, key=lambda sd: -sd.created)[:24]
        return {"bar": self.bar, "playing": self.playing, "genre": self.genre,
                "species": e.voices[0].species, "key": self.key, "phrase_bars": self.phrase_bars,
                "rules": [i + 1 for i, r in enumerate(self.rules) if r], "taken": sorted(t + 1 for t in self.taken),
                "voices": [None if o is None else (o.genome.name, o.stage) for o in e.organisms],
                "tracks": [None if self.role[t] == "niente" else self.role[t] for t in range(TRACKS)],
                "track_voice": [self.voice_of.get(t) for t in range(TRACKS)],
                "fine": e.fine, "frozen": self.frozen,
                "humus": {"count": len(seeds), "kept": sum(1 for sd in seeds if sd.protected), "origins": origins,
                          "newest": [dict(id=sd.genome.id, name=sd.genome.name, species=sd.genome.species,
                                          role=sd.genome.role, origin=getattr(sd.genome, "origin", ""),
                                          fresh=round(sd.freshness, 2), kept=sd.protected) for sd in newest]}}
