# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.44: THE GARDEN'S MIND - the humus of the set.

What the garden grows is the set's own. Every pattern that sounded for a few bars and then ENDED - another took its
place (a SWAP, a launch, a scene, the song), its track went silent for a whole phrase (an OUT, a mute), a hand wrote
over it, the project was changed - goes into the HUMUS as a seed, exactly as it was (semi.py). On the tracks the
player gives it (the REGIA view's row 2, pads 1-12) the garden lets a NEW pattern be born from those seeds and from
what the track plays: a parent's steps fitted to the track, maybe crossed with another's, moved a little by the wind.
It is born the SAGGA way - a PROPOSAL in a free pattern of the track (the FM-1 chooses it: never over what the player
wrote), brought in by a SWAP or an IN in the journey's queue at the phrase's boundary - so the queue shows it, the
trail remembers it, INDIETRO takes it back and SALVA VIAGGIO makes scenes and a song of the evening. The pattern it
replaces is not lost: it stays in its place on the FM-1, and it is a seed.

THE SONG STAYS WHOLE. A project holds eight patterns a track: that is all a song can be made of, by hand or by the
garden. So the garden writes only where nothing of the evening is - an empty pattern, or one of its own that never
played. When a track has no such place left, nothing new is written there: a pattern the track already has COMES BACK
(a SWAP to it, nothing written) - what ended returns as it was. And a child that would be the same as a pattern the
track holds is that pattern coming back. The player who would rather have the garden invent for ever sets "ricicla":
then it writes over the oldest of its own, and the trail's older phrases find the newer pattern there.

A voice of the garden lives some phrases (acqua), then its child takes its place. With an empty humus the first
children are born from what the track plays; as the set goes on - the player's own swaps, the tracks taken out, the
generations of the garden - they are born from further back: what ended comes back, changed.

Pure: handle(kind, payload) -> the outputs [(kind, ...)]. The worker (sagga_giardino.py) feeds it what the FM-1 says
(STATO, TRACCE, TOCCATA, the taps, the patterns read, what a sowing and a move came to) and carries out what it asks:
("leggi", t, p)  ("semina", t, data, start, length, sz)  ("mossa", kind, a, b)  ("led", [16])  ("status", dict)
("log", text)."""
from __future__ import annotations

import random
import time
from collections import Counter

import semi as S

VERSION = "0.44.0"
# the journey's moves (firmware/src/sagga_seq_core.h SQ_MV_*) and the regista's own (sagga_viaggio.c)
MV_IN, MV_OUT, MV_SWAP, MV_TIENI = 1, 2, 3, 0x42
TS_EMPTY, TS_PROPOSED, TS_IN, TS_OUT = 0, 1, 2, 3
R_AUTOSEMINA, R_VENTO, R_GELA, R_FINE = 12, 13, 14, 15      # the pads of the row (0-11: the tracks)
MIN_PROTOCOL = 3                                            # the FM-1 of 0.44 (STATO's version)
NEW_SET_AFTER_S = 6 * 3600.0                                # a humus not touched for this long: another set begins

DEFAULTS = {
    "acqua": 0.5,             # how long a voice lives, 0..1: two phrases .. eight
    "vento": 0.3,             # how much a child is moved from its parents, 0..1
    "incrocio": 0.35,         # how often a child has two parents, 0..1
    "minimo_battute": 4,      # a pattern that sounded less than this is not of the set: no seed
    "semi": 256,              # the seeds the humus holds
    "ricicla": 0,             # 1: a track with no free pattern - the garden writes over the oldest of its own (0: what the track has comes back)
}


def load_config(texts):
    """the settings: the defaults, then what the files say (each a dict; a key not known, a value not a number: left)"""
    cfg = dict(DEFAULTS)
    for d in texts or []:
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            if k in DEFAULTS and isinstance(v, (int, float)) and not isinstance(v, bool):
                cfg[k] = v
    cfg["acqua"] = min(1.0, max(0.0, float(cfg["acqua"])))
    cfg["vento"] = min(1.0, max(0.0, float(cfg["vento"])))
    cfg["incrocio"] = min(1.0, max(0.0, float(cfg["incrocio"])))
    cfg["minimo_battute"] = int(min(64, max(1, cfg["minimo_battute"])))
    cfg["semi"] = int(min(2000, max(16, cfg["semi"])))
    cfg["ricicla"] = 1 if cfg["ricicla"] else 0
    return cfg


class Giardino:
    def __init__(self, cfg=None, log=None, clock=time.time, seed=None):
        self.cfg = load_config([cfg] if cfg else [])
        self.clock = clock
        self.rng = random.Random(seed)
        self.log_fn = log
        self.humus = S.Humus(self.cfg["semi"])
        now = clock()
        self.set = {"inizio": now, "ultimo": now}
        self.orto = {}                    # the garden's tracks: t -> dict(voice, child, wait, asked)
        self.rules = {R_AUTOSEMINA: True, R_VENTO: True, R_GELA: False, R_FINE: False}
        self.finita = False               # FINE has withered everything
        self.tracce = None                # the last TRACCE
        self.gen = None                   # ... its GEN (the project)
        self.tv = [self._tv() for _ in range(12)]
        self.mirror = {}                  # (gen, t, p) -> what that pattern is (as read, or as sown)
        self.heard_at = {}                # (gen, t, p) -> the phrase it last sounded in (what comes back: the one longest ago)
        self.reads = []                   # the reads asked, in the order their answers come: (t, p, why)
        self.touched = {}                 # t -> bars until the pattern a hand changed is read again
        self.st = None
        self.playing = False
        self.bar_prev = None
        self.phrase_no = 0
        self.old_fm1 = False
        self.out = []
        self.leds_sent = None
        self.status_sent = None

    @staticmethod
    def _tv():
        return {"p": None, "sounded": 0, "silent": 0}

    # ---------------------------------------------------------------------------------------------- in and out
    def handle(self, kind, x=None):
        self.out = []
        fn = getattr(self, "on_" + kind, None)
        if fn is not None:
            fn(x)
        self._show()
        out, self.out = self.out, []
        return out

    def say(self, text):
        self.out.append(("log", "garden: " + text))

    def _show(self):
        v = self.leds()
        if v != self.leds_sent:
            self.leds_sent = v
            self.out.append(("led", v))
        st = self.status()
        key = {k: x for k, x in st.items() if k != "bar"}
        if key != self.status_sent:
            self.status_sent = key
            self.out.append(("status", st))

    def leds(self):
        v = [0] * 16
        for t, g in self.orto.items():
            v[t] = 2 if (g["child"] is not None or g["voice"] is None) else 1
        v[R_AUTOSEMINA] = 1 if self.rules[R_AUTOSEMINA] else 0
        v[R_VENTO] = 1 if self.rules[R_VENTO] else 0
        v[R_GELA] = 1 if self.rules[R_GELA] else 0
        v[R_FINE] = (1 if self.finita else 2) if self.rules[R_FINE] else 0
        return v

    def _label(self, s):
        fam = S.FAMILY_NAMES[s["family"]] if 0 <= s["family"] < len(S.FAMILY_NAMES) else "?"
        return "T%d %s" % (s["track"] + 1, fam)

    def status(self):
        """what the hub's page shows"""
        tracks = []
        tr = self.tracce["tracks"] if self.tracce else None
        for t in sorted(self.orto):
            g = self.orto[t]
            v, c = g["voice"], g["child"]
            fam = S.FAMILY_NAMES[tr[t]["family"]] if tr and tr[t]["family"] < len(S.FAMILY_NAMES) else ""
            d = {"t": t, "role": fam}
            if v is not None:
                d.update(slot=v["slot"], age=v["age"], life=v["vita"], gen=v["gen"], how=v["how"], parents=[self._parent_label(p) for p in v["parents"]])
            if c is not None:
                d["next"] = {"semino": "nasce", "pronto": "pronta", "coda": "in coda"}.get(c["fase"], c["fase"])
                if c.get("ritorno"):
                    d["back"] = c["slot"]
            elif g["wait"]:
                d["wait"] = g["wait"]
            tracks.append(d)
        semi = self.humus.to_list()
        origins = Counter(s["origin"] for s in semi)
        newest = [dict(id=s["id"], name=self._label(s), origin=s["origin"], kept=s["kept"], deaths=s["deaths"], gen=s["gen"], old=s["old"],
                       hits=len(S.hits(self.humus.loop(s["id"]))), length=s["length"]) for s in semi[::-1][:24]]
        return {"bar": self.st["bar"] if self.st else None, "playing": self.playing, "phrase_bars": self.st["phrase_bars"] if self.st else None,
                "rules": sorted(r for r, on in self.rules.items() if on), "finita": self.finita, "old_fm1": self.old_fm1,
                "ricicla": bool(self.cfg["ricicla"]),
                "tracks": tracks, "set": {"since": self.set["inizio"]},
                "humus": {"count": len(semi), "kept": sum(1 for s in semi if s["kept"]), "old": sum(1 for s in semi if s["old"]),
                          "origins": dict(origins), "newest": newest}}

    def _parent_label(self, sid):
        s = self.humus.semi.get(sid)
        return self._label(s) if s else "quello che suonava"

    # ---------------------------------------------------------------------------------------------- the humus kept
    def dump(self):
        return {"versione": 2, "set": dict(self.set), "semi": self.humus.to_list()}

    def load(self, d):
        """the humus as the card kept it: of this set if it was touched not long ago, else only what was kept"""
        if not isinstance(d, dict) or d.get("versione") != 2:
            return 0
        self.humus.load(d.get("semi"))
        st = d.get("set") if isinstance(d.get("set"), dict) else {}
        now = self.clock()
        last = float(st.get("ultimo", 0.0) or 0.0)
        if now - last > NEW_SET_AFTER_S or now < last - 60.0:
            self.humus.new_set()
            self.set = {"inizio": now, "ultimo": now}
        else:
            self.set = {"inizio": float(st.get("inizio", now) or now), "ultimo": now}
        return len(self.humus)

    # ---------------------------------------------------------------------------------------------- what the FM-1 says
    def on_hello(self, _):
        self.leds_sent = None
        self.status_sent = None

    def on_stato(self, st):
        if not isinstance(st, dict):
            return
        self.st = st
        self.old_fm1 = int(st.get("version", 1)) < MIN_PROTOCOL
        if not st.get("playing"):
            self.playing = False
            self.bar_prev = None
            return
        bar, pbar, bars = int(st["bar"]), int(st["phrase_bar"]), max(1, int(st["phrase_bars"]))
        started = not self.playing or (self.bar_prev is not None and bar < self.bar_prev)
        line = started or bar != self.bar_prev          # (a STATO for a scene, a snapshot, a chord is no bar line)
        self.playing = True
        self.bar_prev = bar
        if not line or self.old_fm1 or self.tracce is None:
            return
        self.set["ultimo"] = self.clock()
        self._bar(pbar, bars, started)

    def on_tracce(self, tr):
        if not isinstance(tr, dict) or len(tr.get("tracks") or []) != 12:
            return
        gen = tr.get("gen")
        if self.gen is not None and gen != self.gen:      # another project: what sounded has ended, the garden's voices with it
            for t in range(12):
                tv = self.tv[t]
                if tv["p"] is not None and tv["sounded"] >= self.cfg["minimo_battute"]:
                    self._death(t, tv["p"], "finito", self.gen)
            self.tv = [self._tv() for _ in range(12)]
            self.mirror = {}
            self.heard_at = {}
            self.reads = []                                # (their answers, if any come, are of the other project: nobody waits for them)
            self.touched = {}
            for g in self.orto.values():
                g.update(voice=None, child=None, wait=None, asked=True)
            self.say("another project: its patterns that sounded are seeds; the garden starts again on its tracks")
        self.gen = gen
        first = self.tracce is None
        self.tracce = tr
        for t in range(12):
            new, tv = tr["tracks"][t], self.tv[t]
            g = self.orto.get(t)
            changed = tv["p"] is not None and new["pattern"] != tv["p"]
            if changed:
                if tv["sounded"] >= self.cfg["minimo_battute"]:
                    mine = g is not None and g["voice"] is not None and g["voice"]["slot"] == tv["p"]
                    self._death(t, tv["p"], "giardino" if mine else "finito")
                tv["sounded"], tv["silent"] = 0, 0
            tv["p"] = new["pattern"]
            if g is None:
                continue
            c = g["child"]
            if c is not None and c["fase"] in ("pronto", "coda") and new["pattern"] == c["slot"]:
                self._born(t)
            elif changed or (g["voice"] is not None and new["pattern"] != g["voice"]["slot"]):
                # the hands brought another pattern (a launch, a scene, INDIETRO): that voice is no more, and a child
                # that waited to take its place is let go - the last word is the player's (one asked for with a tap stays)
                g["voice"] = None
                if c is not None and not g["asked"]:
                    g["child"] = None
                    self.say("T%d: another pattern was brought in by hand: the garden's next one is let go" % (t + 1))
            if g["voice"] is None and g["child"] is None and not g["asked"] and new["notes"]:
                g["voice"] = self._adopt(new["pattern"])  # ... what plays there now is the garden's voice, for a life
            if new["nopat"]:
                self._leave(t, "a TAPE or BREAK track now")
        if first:
            for t in list(self.orto):
                if self.orto[t]["voice"] is None and self.orto[t]["child"] is None:
                    self._prepare(t)

    def on_toccata(self, t):
        if not isinstance(t, int) or not 0 <= t < 12:
            return
        if t in self.orto:
            self._leave(t, "a hand changed it: it is the player's")
        if self.tv[t]["p"] is not None and (self.gen, t, self.tv[t]["p"]) in self.mirror:
            self.touched[t] = 2                           # (read again in two bars: was it written over?)

    def on_key(self, r):
        if not isinstance(r, int) or not 0 <= r < 16:
            return
        if r < 12:
            if r in self.orto:
                self._leave(r, "left by the player")
                return
            if self.old_fm1:
                self.say("the FM-1 is before 0.44: the garden needs it (update the FM-1)")
                return
            if self.tracce is not None and self.tracce["tracks"][r]["nopat"]:
                self.say("T%d is a TAPE or BREAK track: no patterns to grow" % (r + 1))
                return
            self.orto[r] = {"voice": None, "child": None, "wait": None, "asked": True}
            self.say("T%d is the garden's" % (r + 1))
            if self.tracce is not None:
                self._prepare(r)
            return
        if r == R_FINE:
            if self.rules[R_FINE]:                        # again: a new garden
                self.rules[R_FINE], self.finita = False, False
                for g in self.orto.values():
                    g.update(voice=None, child=None, wait=None, asked=True)
                self.say("a new garden")
                if self.tracce is not None:
                    for t in list(self.orto):
                        self._prepare(t)
            else:
                self.rules[R_FINE] = True
                self.say("FINE: the garden withers, a track a phrase")
            return
        self.rules[r] = not self.rules[r]

    # ---------------------------------------------------------------------------------------------- a bar line
    def _bar(self, pbar, bars, started):
        tr = self.tracce["tracks"]
        need = self.cfg["minimo_battute"]
        for t in range(12):
            x, tv = tr[t], self.tv[t]
            if tv["p"] is None:
                tv["p"] = x["pattern"]
            heard = x["state"] == TS_IN and x["notes"] and not x["silent"] and not x["nopat"]
            if heard:
                tv["sounded"] += 1
                tv["silent"] = 0
                self.heard_at[(self.gen, t, tv["p"])] = self.phrase_no
                if tv["sounded"] == need and (self.gen, t, tv["p"]) not in self.mirror:
                    self._read(t, tv["p"], ("specchio",))   # (it is of the set now: known before it ends)
            else:
                tv["silent"] += 1
                if tv["silent"] == bars and tv["sounded"] >= need:
                    self._death(t, tv["p"], "uscito")      # silent a whole phrase: it ended
                    tv["sounded"] = 0
        for t in list(self.touched):
            self.touched[t] -= 1
            if self.touched[t] <= 0:
                del self.touched[t]
                old = self.mirror.get((self.gen, t, self.tv[t]["p"]))
                if old is not None:
                    self._read(t, self.tv[t]["p"], ("riscritto", old))
        if pbar == 0 and not started:
            self._phrase()
        if pbar == min(1, bars - 1):
            self._came_in()                               # (the TRACCE of the boundary comes after its STATO: looked at a bar later)
        if pbar == bars - 1:
            self._last_bar()

    def _heard(self, t):
        x = self.tracce["tracks"][t]
        return x["state"] == TS_IN and x["notes"] and not x["silent"]

    def _phrase(self):
        """a new phrase began"""
        self.phrase_no += 1
        frozen = self.rules[R_GELA]
        for t in sorted(self.orto):
            g = self.orto[t]
            v = g["voice"]
            if frozen or self.rules[R_FINE]:
                continue
            if v is not None and self._heard(t):
                v["age"] += 1
            if g["child"] is None and (v is None or (self.rules[R_AUTOSEMINA] and v["age"] >= v["vita"] - 1)):
                self._prepare(t)

    def _came_in(self):
        """the second bar of a phrase: a child that was queued and is not playing did not come in (cancelled, another
        move in its place): it waits for the next boundary - three times, then it is let go"""
        for t in sorted(self.orto):
            g = self.orto[t]
            c = g["child"]
            if c is not None and c["fase"] == "coda":
                c["tries"] += 1
                c["fase"] = "pronto"
                if c["tries"] >= 3:
                    g["child"] = None
                    self.say("T%d: P%d did not come in three times: let go (it stays where it is on the track)" % (t + 1, c["slot"] + 1))

    def _last_bar(self):
        """the phrase's last bar: what is ready goes into the journey's queue (it runs at the boundary, with MOVES AT
        the phrase or the bar)"""
        if self.rules[R_GELA]:
            return
        tr = self.tracce["tracks"]
        if self.rules[R_FINE]:
            if not self.finita:
                alive = [t for t in sorted(self.orto) if tr[t]["state"] == TS_IN and tr[t]["notes"]]
                if alive:
                    t = max(alive, key=lambda k: (self.orto[k]["voice"] or {}).get("age", 0))
                    self.out.append(("mossa", MV_OUT, t, 0))
                    self.say("FINE: T%d goes out" % (t + 1))
                    if len(alive) == 1:
                        self.finita = True
                else:
                    self.finita = True
            return
        for t in sorted(self.orto):
            g = self.orto[t]
            c = g["child"]
            if c is None or c["fase"] != "pronto":
                continue
            if not g["asked"]:
                v = g["voice"]
                if not self._heard(t):
                    continue                              # (nothing is born by itself where it is not heard)
                if not self.rules[R_AUTOSEMINA] and v is not None:
                    continue                              # (AUTOSEMINA off: a voice stays until the player asks)
                if v is not None and v["age"] < v["vita"] - 1:
                    continue                              # (the voice has phrases to live yet)
            x = tr[t]
            self.out.append(("mossa", MV_SWAP if x["state"] in (TS_IN, TS_OUT) else MV_IN, t, c["slot"]))
            c["fase"] = "coda"

    # ---------------------------------------------------------------------------------------------- what ends
    def _read(self, t, p, why):
        if any(r[0] == t and r[1] == p and r[2][0] == why[0] for r in self.reads):
            return
        self.reads.append((t, p, why))
        self.out.append(("leggi", t, p))

    def _entry(self, t, data, start, length, div, sz, parents=(), gen=0):
        x = self.tracce["tracks"][t]
        loop = S.loop_of(data, start, length, sz)
        return {"data": bytes(data), "start": start, "length": length, "div": div, "sz": sz, "group": x["group"], "family": x["family"],
                "firma": S.firma(loop), "parents": list(parents), "gen": gen}

    def _compost(self, t, m, why, kept=False):
        sid = self.humus.add(m["data"], m["start"], m["length"], m["div"], m["sz"], t, m["group"], m["family"], why, self.clock(),
                             parents=m["parents"], gen=m["gen"], kept=kept)
        if sid is not None:
            self.say("T%d: a seed (%s) - the humus has %d" % (t + 1, why, len(self.humus)))
        return sid

    def _death(self, t, p, why, gen=None):
        gen = self.gen if gen is None else gen
        m = self.mirror.get((gen, t, p))
        if m is not None:
            self._compost(t, m, why)
        elif gen == self.gen and self.tracce is not None and not self.tracce["tracks"][t]["nopat"]:
            self._read(t, p, ("compost", why))             # (it is still in its place on the FM-1: read now)

    def on_pattern(self, x):
        """a pattern read (or not: ok False)"""
        if not isinstance(x, dict):
            return
        t, p = x.get("t"), x.get("asked")
        k = next((i for i, r in enumerate(self.reads) if r[0] == t and r[1] == p), None)
        if k is None:
            return                                         # (an answer nobody waits for: another project came)
        _, _, why = self.reads.pop(k)
        if not x.get("ok") or self.tracce is None:
            if why[0] == "adotta" and t in self.orto:
                self.orto[t]["wait"] = "fm1"
            return
        try:
            m = self._entry(t, S.unb64(x["data"]), int(x["start"]), int(x["length"]), int(x["div"]), int(x["sz"]))
        except (ValueError, KeyError, TypeError):
            return
        key = (self.gen, t, int(x["p"]))
        if why[0] == "riscritto":
            old = why[1]
            if old["firma"] != m["firma"] and S.distance(S.loop_of(old["data"], old["start"], old["length"], old["sz"]),
                                                         S.loop_of(m["data"], m["start"], m["length"], m["sz"])) > 0.5:
                self._compost(t, old, "riscritto")          # written over: what it was is a seed
            self.mirror[key] = m
            return
        known = self.mirror.get(key)
        if known is not None and known["firma"] == m["firma"]:
            m["parents"], m["gen"] = known["parents"], known["gen"]   # (the garden's own, read back: its lineage stays)
        self.mirror[key] = m
        if why[0] == "compost":
            self._compost(t, m, why[1])
        elif why[0] == "raccogli":
            self._compost(t, m, "raccolto", kept=True)
        elif why[0] == "adotta" and t in self.orto:
            self._prepare(t)

    # ---------------------------------------------------------------------------------------------- what is born
    def _life(self):
        """the phrases a voice lives: two .. eight by the water, a little more or less each"""
        return max(2, int(round((2.0 + 6.0 * self.cfg["acqua"]) * self.rng.uniform(0.7, 1.3))))

    def _adopt(self, slot):
        return {"slot": slot, "firma": None, "age": 0, "vita": self._life(), "parents": [], "gen": 0, "how": "quello che suonava"}

    def _leave(self, t, why):
        if self.orto.pop(t, None) is not None:
            self.say("T%d: the garden leaves it (%s)" % (t + 1, why))

    def _prepare(self, t):
        """a child for the garden's track t: bred and sent to the FM-1 as a proposal"""
        g = self.orto.get(t)
        if g is None or g["child"] is not None or self.tracce is None or self.old_fm1:
            return
        x = self.tracce["tracks"][t]
        if x["nopat"]:
            return
        living = None
        if x["state"] in (TS_IN, TS_OUT) and x["notes"]:
            living = self.mirror.get((self.gen, t, x["pattern"]))
            if living is None:
                g["wait"] = "leggo"
                self._read(t, x["pattern"], ("adotta",))
                return
        target = {"length": x["length"], "div": x["div"], "group": x["group"], "family": x["family"]}
        vento = self.cfg["vento"] if self.rules[R_VENTO] else 0.0
        now = self.clock()
        pool = [(w, ("s", s)) for w, s in self.humus.candidates(target, now, t) if living is None or s["id"] != living["firma"]]
        if living is not None and vento > 0:
            pool.append((4.0, ("l", living)))              # (its own line goes on - with the wind: a copy of itself is no birth)
        if not pool:
            g["wait"] = "humus"                            # nothing to be born from yet: it waits for something to end
            return
        # where the track plays: what a parent from another track is moved to (a drum: the track's own note)
        median = None
        if x["group"] != S.DRUMS:
            median = S.median_pitch(S.loop_of(living["data"], living["start"], living["length"], living["sz"])) if living else None
            if median is None:
                mine = [s for _, (k, s) in pool if k == "s" and s["track"] == t]
                median = S.median_pitch(self.humus.loop(mine[-1]["id"])) if mine else x["pen"]

        def loop_of(q):
            kind, m = q
            if kind == "l":
                return S.loop_of(m["data"], m["start"], m["length"], m["sz"])
            lp = self.humus.loop(m["id"])
            return lp if m["track"] == t else S.localize(lp, x["group"], pen=x["pen"], median=median)
        child = how = first = second = None
        for _ in range(4):
            first = S.pick(self.rng, pool)
            rest = [q for q in pool if q[1] is not first]
            second = S.pick(self.rng, rest) if (vento > 0 and rest and self.rng.random() < self.cfg["incrocio"]) else None
            child, how = S.nasci(self.rng, target, loop_of(first), loop_of(second) if second else None, vento=vento)
            if living is None or S.firma(child) != living["firma"]:
                break
            child = None
        if child is None:
            g["wait"] = "humus"
            return
        parents = [q[1]["id"] if q[0] == "s" else q[1]["firma"] for q in (first, second) if q]
        gen_n = 1 + max(q[1]["gen"] for q in (first, second) if q)
        fm = S.firma(child)
        has = self._track_has(t, fm)
        if has is not None:                                # the track holds that very pattern: it comes back, nothing is written
            self._come_back(t, has)
            return
        data = S.build(child, x["start"])
        g["child"] = {"fase": "semino", "data": data, "start": x["start"], "length": x["length"], "div": x["div"], "firma": fm,
                      "parents": parents, "gen": gen_n, "how": how, "tries": 0, "slot": None}
        g["wait"] = None
        self.out.append(("semina", t, S.b64(data), x["start"], x["length"], S.STEP_SIZE, self.cfg["ricicla"]))

    def _track_has(self, t, fm):
        """the pattern of track t (not the one playing) that is `fm`, as far as the garden knows; None"""
        cur = self.tracce["tracks"][t]["pattern"]
        for (gn, tt, p), m in sorted(self.mirror.items(), key=lambda kv: kv[0][2]):
            if gn == self.gen and tt == t and p != cur and m["firma"] == fm:
                return p
        return None

    def _come_back(self, t, p):
        """pattern p of the track, which it already has, is the garden's next voice: a SWAP to it at the boundary"""
        g = self.orto[t]
        m = self.mirror[(self.gen, t, p)]
        g["child"] = {"fase": "pronto", "slot": p, "firma": m["firma"], "parents": list(m["parents"]), "gen": m["gen"], "how": "ritorno",
                      "tries": 0, "ritorno": True}
        g["wait"] = None
        self.say("T%d: P%d comes back" % (t + 1, p + 1))

    def _return(self, t):
        """no pattern of the track is free: one it has comes back - of those that sounded longest ago"""
        g = self.orto[t]
        cur = self.tracce["tracks"][t]["pattern"]
        cands = sorted((self.heard_at.get(k, -1), k[2]) for k in self.mirror if k[0] == self.gen and k[1] == t and k[2] != cur)
        if not cands:
            g["wait"] = "posto"
            self.say("T%d: no pattern of the track is free, and it has no other the garden knows: it waits" % (t + 1))
            return
        p = cands[0][1] if len(cands) < 3 else self.rng.choice(cands[:2])[1]   # (of three or more: one of the two longest ago)
        self._come_back(t, p)

    def on_seminato(self, x):
        """what a sowing came to: code 0 and the pattern the FM-1 chose, 6 no room, another: not now"""
        if not isinstance(x, dict):
            return
        t, code, p = x.get("t"), x.get("code"), x.get("p")
        g = self.orto.get(t)
        if g is None or g["child"] is None or g["child"]["fase"] != "semino":
            return
        c = g["child"]
        if code == 0 and isinstance(p, int) and 0 <= p < 8:
            c["fase"], c["slot"] = "pronto", p
            self.mirror[(self.gen, t, p)] = self._entry(t, c["data"], c["start"], c["length"], c["div"], S.STEP_SIZE, c["parents"], c["gen"])
            self.say("T%d: a new pattern is ready in P%d (%s)" % (t + 1, p + 1, c["how"]))
            return
        g["child"] = None
        g["wait"] = "fm1"
        if code == 6:                                      # no place for a new pattern: one the track has comes back
            self._return(t)

    def _born(self, t):
        g = self.orto[t]
        c = g["child"]
        g["voice"] = {"slot": c["slot"], "firma": c["firma"], "age": 0, "vita": self._life(), "parents": c["parents"], "gen": c["gen"], "how": c["how"]}
        g["child"], g["wait"], g["asked"] = None, None, False
        if c.get("ritorno"):
            self.say("T%d: P%d is back (it lives %d phrases)" % (t + 1, c["slot"] + 1, g["voice"]["vita"]))
        else:
            self.say("T%d: born in P%d (generation %d; it lives %d phrases)" % (t + 1, c["slot"] + 1, c["gen"], g["voice"]["vita"]))

    def on_esito(self, x):
        """what a MOSSA came to: a SWAP or an IN refused (the queue is full, a pattern launched by hand waits there) waits
        for the next phrase; to a pattern that is empty now (code 2: the player cleared it): it is forgotten"""
        if not isinstance(x, dict) or x.get("code") in (0, None):
            return
        t = x.get("a")
        g = self.orto.get(t)
        if x.get("kind") in (MV_SWAP, MV_IN) and g is not None and g["child"] is not None and g["child"]["fase"] == "coda":
            if x.get("code") == 2:
                self.mirror.pop((self.gen, t, g["child"]["slot"]), None)
                g["child"] = None
            else:
                g["child"]["fase"] = "pronto"

    # ---------------------------------------------------------------------------------------------- the hub's page
    def on_cmd(self, x):
        if not isinstance(x, dict):
            return
        cmd = x.get("cmd")
        if cmd == "raccogli":                              # the pattern track N plays: a seed, kept; a voice of the garden: the player's
            t = x.get("traccia")
            if not isinstance(t, int) or not 1 <= t <= 12 or self.tracce is None:
                return
            t -= 1
            p = self.tracce["tracks"][t]["pattern"]
            m = self.mirror.get((self.gen, t, p))
            if m is not None:
                self._compost(t, m, "raccolto", kept=True)
            else:
                self._read(t, p, ("raccogli",))
            g = self.orto.get(t)
            if g is not None and g["voice"] is not None and g["voice"]["slot"] == p:
                self.out.append(("mossa", MV_TIENI, t, p))  # (its place on the FM-1 is never the garden's again)
        elif cmd == "proteggi":
            s = self.humus.semi.get(str(x.get("seme")))
            if s is not None:
                s["kept"] = bool(x.get("on", True))
        elif cmd == "elimina":
            self.humus.semi.pop(str(x.get("seme")), None)
        elif cmd == "ricicla":                             # the page's choice (it keeps it in giardino.json too)
            self.cfg["ricicla"] = 1 if x.get("on") else 0
            self.say("ricicla: on - a full track: the garden writes over the oldest of its own" if self.cfg["ricicla"]
                     else "ricicla: off - a full track: what it has comes back, nothing is written over what played")
        elif cmd == "set_nuovo":                           # another set: only what was kept stays
            self.humus.new_set()
            now = self.clock()
            self.set = {"inizio": now, "ultimo": now}
            self.say("a new set: the humus keeps %d seeds" % len(self.humus))
