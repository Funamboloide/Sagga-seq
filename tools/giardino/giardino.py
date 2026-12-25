# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.44: THE GARDEN'S MIND - the humus of the set. (0.45: its manners, and the life of a voice - a voice comes
in small and grows, withers, goes out and rests, and the next one wakes: below, "THE LIFE OF A VOICE". 0.46: the
journey's memory - the garden goes on inventing on a full track: below, "THE JOURNEY'S MEMORY". 0.46.1: on a full track
the old patterns are left to grow old, so that the memory does give their places up - "THE OLD ONES ARE LEFT TO AGE" -,
and the garden keeps its tracks and its rules across a restart of the bridge: "KEPT ACROSS A RESTART".)

What the garden grows is the set's own. Every pattern that sounded for a few bars and then ENDED - another took its
place (a SWAP, a launch, a scene, the song), its track went silent for a whole phrase (an OUT, a mute), a hand wrote
over it, the project was changed - goes into the HUMUS as a seed, exactly as it was (semi.py). On the tracks the
player gives it (the AUTO view's row 2, pads 1-12) the garden lets a NEW pattern be born from those seeds and from
what the track plays: a parent's steps fitted to the track, maybe crossed with another's, moved a little by the wind.
It is born the SAGGA way - a PROPOSAL in a free pattern of the track (the FM-1 chooses it: never over what the player
wrote), brought in by a SWAP or an IN in the journey's queue at the phrase's boundary - so the queue shows it, the
trail remembers it, BACK takes it back and SAVE THE SET makes scenes and a song of the evening. The pattern it
replaces is not lost: it stays in its place on the FM-1, and it is a seed.

THE SONG STAYS TRUE. A project holds eight patterns a track: that is all a song can be made of, by hand or by the
garden. The garden writes first where nothing of the evening is - an empty pattern, or one of its own that never
played. Until 0.45 that was all: a track with no such place left got nothing new, and a pattern it had CAME BACK (a
SWAP to it, nothing written) - the garden stopped inventing at its seventh birth. 0.46, THE JOURNEY'S MEMORY (below):
a full track goes on being written - the new pattern takes the place of the garden's own that was heard longest ago
(never the player's, never one a scene plays, never one of the last "memoria" phrases'), and the FM-1's trail forgets
the phrases that had it, so what BACK brings back and what SAVE THE SET saves is always what was heard. With
"memoria" at 1 nothing that played is ever written over, and what the track has comes back, as it did. And a child
that would be the same as a pattern the track holds is that pattern coming back.

A voice of the garden lives some phrases (acqua), then its child takes its place. With an empty humus the first
children are born from what the track plays; as the set goes on - the player's own swaps, the tracks taken out, the
generations of the garden - they are born from further back: what ended comes back, changed.

Pure: handle(kind, payload) -> the outputs [(kind, ...)]. The worker (sagga_giardino.py) feeds it what the FM-1 says
(STATO, TRACCE, TOCCATA, the taps, the patterns read, what a sowing and a move came to) and carries out what it asks:
("leggi", t, p)  ("semina", t, data, start, length, sz)  ("mossa", kind, a, b)  ("led", [16])  ("status", dict)
("log", text); 0.45: ("vigore", [12]) - every track's own share of the energy for the phrase to come."""
from __future__ import annotations

import random
import time
from collections import Counter

import semi as S

VERSION = "0.46.1"
# the journey's moves (firmware/src/sagga_seq_core.h SQ_MV_*) and the regista's own (sagga_viaggio.c)
MV_IN, MV_OUT, MV_SWAP, MV_TIENI = 1, 2, 3, 0x42
MV_RIPOSO, MV_PROPONI = 0x45, 0x46                          # 0.45 (the FM-1's protocol 4)
TS_EMPTY, TS_PROPOSED, TS_IN, TS_OUT = 0, 1, 2, 3
R_AUTOSEMINA, R_VENTO, R_GELA, R_FINE = 12, 13, 14, 15      # the pads of the row (0-11: the tracks): AUTO, MUTATE, FREEZE,
                                                            # OUTRO (0.47: the names the player sees - AUTOSEMINA, VENTO, GELA,
                                                            # FINE until 0.46; in here and in the files they keep theirs)
MIN_PROTOCOL = 3                                            # the FM-1 of 0.44 (STATO's version)
V_VITA = 4                                                  # ... of 0.45: RIPOSO, PROPONI, VIGORE - the life of a voice
V_MEMORIA = 5                                               # ... of 0.46: the journey's memory - a full track goes on being written

# 0.45, THE GARDEN'S MANNERS (the lines marked 0.45p came as a proposal from HUMUS's author, over 0.44's files): the wind
# keeps the backbone and each track its own line (semi.py); what the player sends back with BACK is no seed; not
# everything changes at one boundary; a voice lives by its role; OUTRO leaves by role, within a number of phrases; the
# climate can be played from the hub's page (cmd "clima"). And a birth is heard (semi.udibile).
ROLE_LIFE = {S.KICK: 2.5, S.SNARE: 1.6, S.HAT: 1.0, S.PERC: 0.8, S.FBASS: 2.0, S.CHORD: 1.6, S.ARP: 1.0}   # 0.45p: times the water's phrases
FINE_ORDER = {S.ARP: 0, S.PERC: 1, S.HAT: 2, S.SNARE: 3, S.FBASS: 4, S.KICK: 5, S.CHORD: 6}                # 0.45p: who leaves first
FOUNDATION = (S.KICK, S.FBASS)                                                                             # 0.45p: one of these a boundary
TRIES = 6                 # 0.45: A BIRTH IS HEARD (semi.udibile) - a child the ear takes for a pattern the track holds is not
                          # written: this many tries, the wind harder at each

# 0.45, THE LIFE OF A VOICE (with an FM-1 of 0.45: RIPOSO, PROPONI, VIGORE). Until 0.44 a voice of the garden's never
# left silence behind it: its child took its place at the same boundary, whole. Now a voice has a life with a shape -
# it comes in SMALL (its backbone, soft, dark: the FM-1 gives the track less of the energy, VIGORE) and GROWS for a
# phrase or two, BLOOMS, WITHERS in its last phrase, goes out and RESTS for some phrases (RIPOSO: an OUT that the
# pilot's sections and DROP do not undo), and then the next one comes in. How, by what the track is in the band - its
# HABIT: the phrases of rest (least, most) and of growth.
#   terra  the kick, the basses - the ground: no rest, always whole (the child takes the place at once, as ever)
#   ossa   the snare, the clap - the bones: as the ground
#   erba   hats, percussion - grass: may rest a phrase
#   fiori  leads, arpeggios, voices, stabs - flowers: the ones that are born and die
#   aria   pads (a chord part of long notes) - air: slow to come, may rest two phrases
# 0.45.1, THE END THAT IS HEARD COMING HAPPENS (the see-saw: found and measured on 0.45.0 by HUMUS's author, whose
# correction "0.45c" this is, with what the pilot's sections and "respiro" 0 asked for on top). An end is BOOKED a phrase
# ahead ("fine"), and only if its boundary has room after what is promised to it already (who can wake then, the
# ground's children that are due); the voice withers along that phrase; at the boundary the booked ends go FIRST, and
# only then, if "insieme" leaves room, what nobody heard coming (who wakes, the ground's children, what sprouts: they
# wait a phrase and nobody knows). In 0.45.0 the ones that came in were counted first: with eleven tracks 37 voices in
# 100 went down along a phrase and stayed, and went down again.
HABITS = {"terra": ((0, 0), 0), "ossa": ((0, 0), 0), "erba": ((0, 1), 1), "fiori": ((1, 4), 1), "aria": ((0, 2), 2)}
HABIT_OF = {S.KICK: "terra", S.FBASS: "terra", S.SNARE: "ossa", S.HAT: "erba", S.PERC: "erba", S.ARP: "fiori", S.CHORD: "fiori"}
LONG_NOTES = 2.0          # ... a chord part whose notes last this many steps on the average is a pad (semi.durata)
DEPTH = 40                # how far under the journey's energy a voice is born and withers at "respiro" 1 (the FM-1's least: -40)
RINVII_MAX = 3            # 0.45.1: a voice whose end was put off this many times (the boundary had no room) is booked all the same
VIG_REST = 126            # VIGORE's byte for a track that rests on. The FM-1 keeps a rest only as long as it is told to, a
                          # phrase at a time: a garden switched off, a bridge started again leave nobody out
STEP_EDGE, STEP_WAIT = 20, 15   # THE CANOPY: a voice whose role comes in more than 20 higher on the genre's ladder than the energy
                          # is waits a phrase for every 15 it lacks beyond that - at low energy the high voices sleep longer,
                          # never for ever; at the journey's usual 50 only the very top of the ladder waits at all

CLIMATE = ("acqua", "vento", "incrocio", "innesto", "riposo", "respiro", "memoria")   # what the page's sliders play (cmd "clima"), each 0..1

# 0.46, THE JOURNEY'S MEMORY (with an FM-1 of 0.46: protocol 5). A project holds eight patterns a track. Until 0.45 the
# garden wrote only where nothing of the evening was, and a full track got nothing new: after its seven births (twenty
# minutes of an evening, five with phrases of four bars) the garden only brought back what the track had. Now a full
# track goes on being written: the FM-1 gives the new pattern the place of one OF THE GARDEN'S OWN - never one the
# player wrote, changed or kept (TIENI), never one that plays or waits in the queue, never one a scene of the project
# holds - that none of the last "keep" phrases of the trail heard, and of those the one heard longest ago; and THE
# TRAIL FORGETS the phrases up to the last one that heard it, so BACK and SAVE THE SET go on meaning what was
# heard. What is replaced is a seed in the humus (it ended), so it is not lost to the garden. "memoria" is how much of
# the journey stays whole: 0..1 -> the last 0..64 phrases (0.5, as it comes: thirty-two); 1: all of it - nothing that
# played is ever written over, a full track gets back what it has (as until 0.45). The page's slider; the FM-1's STATO
# says how many phrases its trail holds.
MEMORIA_FRASI = 64        # "memoria" just under 1: this many phrases stay whole

# 0.46.1, THE OLD ONES ARE LEFT TO AGE. A place is given up only by a pattern that none of the last "keep" phrases heard.
# 0.46.0, when the FM-1 had no place to give (code 6), brought back one of the two patterns of the track heard LONGEST
# AGO - the very ones that were about to be old enough: with voices that live a few phrases (the water low, or the
# memory long) the track's seven went round for ever, none ever grew old, and nothing new was written (a hat with the
# water at 0 and the memory at 32 phrases: a new pattern every quarter of an hour, where one a minute was meant). Now,
# while the memory can give places up, what comes back is one of the track's patterns that cannot give its place
# anyway - the player's own, the ones a scene holds - or one of the garden's that sounded most recently (RITORNI in
# all, and never the last one that could grow old): the others are left alone until the FM-1 writes over them. Which
# patterns are the garden's own the mind knows only for the ones it sowed itself since the project came ("miei"); one of
# those that has not sounded for longer than the memory and still was not given up is held by something the mind cannot
# see (a scene of the project, a hand that changed it): it is "fisso", and comes back as the player's do.
RITORNI = 2               # how many patterns go round as returns while the older ones age
SICURO = 2                # a pattern of the garden's not given up this many phrases after the memory would have: it is held

DEFAULTS = {
    "acqua": 0.5,             # how long a voice lives, 0..1: two phrases .. eight (0.45p: times its role's ROLE_LIFE)
    "innesto": 0.25,          # 0.45p: how much a seed of another track that does the same job weighs against the track's own, 0..1
    "insieme": 2,             # 0.45p: how many of the garden's patterns may come in at one boundary (those asked for with a tap always do)
    "fine_frasi": 4,          # 0.45p: OUTRO is over in this many phrases
    "riposo": 0.5,            # 0.45: how long the voices rest between a life and the next, 0..1 (0: never - the child takes the place
                              # at once, as until 0.44; 0.5: their habit's phrases; 1: twice)
    "respiro": 0.75,          # 0.45: how small a voice is born and how far it withers before it goes, 0..1 (0: whole; 1: 40 under
                              # the journey's energy)
    "vento": 0.3,             # how much a child is moved from its parents, 0..1
    "incrocio": 0.35,         # how often a child has two parents, 0..1
    "minimo_battute": 4,      # a pattern that sounded less than this is not of the set: no seed
    "semi": 256,              # the seeds the humus holds
    "memoria": 0.5,           # 0.46: how much of the journey stays whole when a full track is written again, 0..1: the last
                              # 0..64 phrases (0.5: thirty-two - as many as a song of SAVE THE SET has scenes); 1: all of it -
                              # nothing that played is written over (THE JOURNEY'S MEMORY, above)
    "ricicla": 0,             # until 0.45, and still with an FM-1 before 0.46: 1 - a track with no free pattern: the garden writes
                              # over the oldest of its own, and the trail's older phrases find the newer pattern there (0: never)
}


def load_config(texts):
    """the settings: the defaults, then what the files say (each a dict; a key not known, a value not a number: left)"""
    cfg = dict(DEFAULTS)
    said = set()
    for d in texts or []:
        if not isinstance(d, dict):
            continue
        for k, v in d.items():
            if k in DEFAULTS and isinstance(v, (int, float)) and not isinstance(v, bool):
                cfg[k] = v
                said.add(k)
    if "ricicla" in said and "memoria" not in said and not cfg["ricicla"]:
        cfg["memoria"] = 1.0                               # (0.46: settings of 0.44-0.45 that said "never over what played": still so)
    cfg["acqua"] = min(1.0, max(0.0, float(cfg["acqua"])))
    cfg["vento"] = min(1.0, max(0.0, float(cfg["vento"])))
    cfg["incrocio"] = min(1.0, max(0.0, float(cfg["incrocio"])))
    cfg["innesto"] = min(1.0, max(0.0, float(cfg["innesto"])))
    cfg["riposo"] = min(1.0, max(0.0, float(cfg["riposo"])))
    cfg["respiro"] = min(1.0, max(0.0, float(cfg["respiro"])))
    cfg["memoria"] = min(1.0, max(0.0, float(cfg["memoria"])))
    cfg["insieme"] = int(min(12, max(1, cfg["insieme"])))
    cfg["fine_frasi"] = int(min(16, max(1, cfg["fine_frasi"])))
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
        self.clock_back = 0.0             # 0.46.1: (load) the Pi's clock had gone back by so many seconds: the seeds' times moved with it
        self.orto = {}                    # the garden's tracks: t -> a plot (_plot): its voice, its child, why it waits ...
        self.v4 = False                   # 0.45: the FM-1 speaks protocol 4 (RIPOSO, PROPONI, VIGORE)
        self.v5 = False                   # 0.46: ... protocol 5 (the journey's memory: a sowing says how many phrases stay whole)
        self.riciclati = 0                # 0.46: the patterns of its own the garden's new ones took the place of, this set
        self.miei = set()                 # 0.46.1: (gen, t, p) the garden sowed itself - the ones that can give their place up
        self.fissi = set()                # ... and of those, the ones that did not when they could have: held (a scene, a hand)
        self.detto_posto = set()          # ... the tracks told "no place yet" (said once, until something changes there)
        self._ripresa = None              # 0.46.1: the tracks to take up again when the FM-1 has said what its tracks are
        self.rules = {R_AUTOSEMINA: True, R_VENTO: True, R_GELA: False, R_FINE: False}
        self.finita = False               # OUTRO has withered everything
        self.fine_left = 0                # 0.45p: the phrases OUTRO has left
        self.guida = False                # 0.46.1: the pilot leads (ONE OUTRO WHEN THE PILOT LEADS, below)
        self.chiusura = 0                 # ... the pilot's OUTRO: 0 no, 1 it comes with the next phrase, 2 it plays - the garden holds still
        self.drop = 0                     # 0.47.1: ... in how many phrases a DROP of its lands: 1 at the boundary to come, 2 at the one after, 0 no
        self.rifiutati = set()            # 0.45p: the firma of the children the player sent back (BACK): never again
        self.non_tornano = set()          # 0.45: ... and of the patterns of the track's own it sent back when the garden returned them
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

    @staticmethod
    def _plot(asked=True):
        """a track of the garden's: voice (what plays, the garden's), child (what comes next), wait (why nothing does),
        asked (the player asked with a tap); 0.45: riposo (it rests: dict(frasi gone by, per: how many it rests)), esce
        (a RIPOSO was asked for the boundary), attesa (phrases a sprout has waited for the canopy); 0.45.1: no (the
        phrase in which the FM-1 last refused to bring the track in: a section of the pilot's keeps its group out)"""
        return {"voice": None, "child": None, "wait": None, "asked": asked, "riposo": None, "esce": False, "attesa": 0, "no": None}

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
        if self.guida:                                     # 0.46.1: the pilot leads - pad 16 is its OUTRO (red: it comes; lit: it plays),
            v[R_FINE] = (0, 2, 1)[self.chiusura]           # as pad 13 of the pilot's own row
        else:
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
            if tr and self.v4:
                d["habit"] = self._habit(t)                # 0.45: what it is in the band, and where its voice is in its life
            if v is not None:
                d.update(slot=v["slot"], age=v["age"], life=v["vita"], gen=v["gen"], how=v["how"], parents=[self._parent_label(p) for p in v["parents"]])
                d["phase"] = ("cresce" if v.get("piccola") and v["age"] < v.get("cresce", 0) else
                              "appassisce" if v.get("fine") is not None and self.phrase_no >= v["fine"] else "fiorisce")
                if v.get("riposa"):
                    d["rest_after"] = v["riposa"]
            if g["riposo"] is not None:
                d["rests"] = max(0, g["riposo"]["per"] - g["riposo"]["frasi"])
                if self._drop_waits() or self.drop:        # (0.47.1: a DROP ends it sooner)
                    d["rests"] = min(d["rests"], 0 if self._drop_waits() else self.drop - 1)
            if c is not None:
                d["next"] = {"semino": "nasce", "pronto": "pronta", "coda": "in coda", "propongo": "chiesta a SAGGA"}.get(c["fase"], c["fase"])
                if c.get("ritorno"):
                    d["back"] = c["slot"]
            if g["wait"] and (c is None or g["wait"] in ("energia", "solo", "sezione")):
                d["wait"] = g["wait"]
            tracks.append(d)
        semi = self.humus.to_list()
        origins = Counter(s["origin"] for s in semi)
        newest = [dict(id=s["id"], name=self._label(s), origin=s["origin"], kept=s["kept"], deaths=s["deaths"], gen=s["gen"], old=s["old"],
                       hits=len(S.hits(self.humus.loop(s["id"]))), length=s["length"]) for s in semi[::-1][:24]]
        return {"bar": self.st["bar"] if self.st else None, "playing": self.playing, "phrase_bars": self.st["phrase_bars"] if self.st else None,
                "rules": sorted(r for r, on in self.rules.items() if on), "finita": self.finita, "old_fm1": self.old_fm1,
                "guida": bool(self.guida), "chiusura": int(self.chiusura),          # 0.46.1: the pilot leads; its OUTRO comes (1), plays (2)
                "ricicla": bool(self.cfg["ricicla"]),
                # 0.46: the journey's memory - can the FM-1 do it, how many phrases stay whole (None: all, nothing that played
                # is written over), how many its trail holds now (STATO), how many of its own the garden replaced this set
                "memoria": {"fm1": bool(self.v5), "frasi": self._keep(), "scia": self.st.get("trail") if self.st else None,
                            "riciclati": self.riciclati},
                "clima": {k: round(float(self.cfg[k]), 2) for k in CLIMATE},        # 0.45: what the page's sliders show
                "vita": bool(self.v4),                                               # ... the FM-1 does the life of a voice (0.45)
                "tracks": tracks, "set": {"since": self.set["inizio"]},
                "humus": {"count": len(semi), "kept": sum(1 for s in semi if s["kept"]), "old": sum(1 for s in semi if s["old"]),
                          "origins": dict(origins), "newest": newest}}

    def _parent_label(self, sid):
        s = self.humus.semi.get(sid)
        return self._label(s) if s else "quello che suonava"

    # ---------------------------------------------------------------------------------------------- the humus kept
    def dump(self):
        return {"versione": 2, "set": dict(self.set), "semi": self.humus.to_list()}

    # 0.46.1, THE SET LASTS UNTIL THE PLAYER ENDS IT. Until 0.46.0 a humus not touched for six hours was another set
    # the next time the program started (only what was kept stayed), and so was one whose last touch was after "now":
    # a clock that went back. But a Pi has no clock of its own, and the one this runs on (RaspiMIDIHub: the system
    # mounted read-only, no network) seems to start again from the same time at every power-on (the files of the
    # bench runs of a month all carry one date) - there every power-on was a new set, between a sound check and the
    # concert too, and on a Pi that keeps its clock at a clean shutdown the humus stayed for days: the six hours
    # could not be measured. The player chose the plain rule: the humus stays - a bridge started again, the Pi turned
    # off for an hour or a week - until "Set nuovo" on the hub's page says the set is over (cmd "set_nuovo"). It does
    # not grow for ever: it holds "semi" seeds (256), the oldest that were not kept give their places up, and a seed
    # weighs less as it grows old (semi.py: candidates).
    # THE CLOCK THAT STARTS AGAIN. A seed's time (born) is the Pi's clock when the pattern ended, and the humus reads
    # it twice: the oldest seed is the one that goes when the humus is full, and the fresh ones weigh more. With a
    # clock that starts again from an earlier time the seeds on the card are of a time to come: every seed of this
    # evening would be older than they are - the first to go from a full humus, at once, and never as fresh. So when
    # the humus is taken up and anything in it is after "now" - its newest seed, the last time the set was touched -
    # all its times move back by as much: the time the Pi was off counts for nothing (nobody knows how long it was),
    # the seeds keep their order and the ages they had when the set was last touched, and what ends from now on is
    # newer than all of them. A clock that went on (the bridge started again, a Pi that knows the time) is believed:
    # the seeds are as old as it says.
    def load(self, d):
        """the humus as the card kept it: the set goes on (0.46.1 - only the player ends it), its seeds never of a
        time to come. Returns how many seeds it has"""
        self.clock_back = 0.0                              # (the seconds its times were moved back by: the worker's log says it)
        if not isinstance(d, dict) or d.get("versione") != 2:
            return 0
        self.humus.load(d.get("semi"))
        st = d.get("set") if isinstance(d.get("set"), dict) else {}
        now = self.clock()
        known = [x for x in (S._time(st.get("ultimo")), self.humus.newest()) if x is not None]
        inizio = S._time(st.get("inizio")) or now
        last = max(known) if known else now
        if last > now:
            self.clock_back = last - now
            self.humus.shift(-self.clock_back)
            inizio -= self.clock_back
        self.set = {"inizio": min(inizio, now), "ultimo": now}
        return len(self.humus)

    # ---------------------------------------------------------------------------------------------- 0.46.1: kept across a restart
    # KEPT ACROSS A RESTART. The bridge is started again under the garden - the page's "Riavvia il grid", a Launchpad's
    # cable, the pilot turned on or off - and the mind with it. Until 0.46.0 it came back with no tracks (they had to be
    # given again, pad by pad) and its rules as they come. Now the worker keeps what the garden is doing (vivo) in a
    # file that does not outlive the Pi's power, and a mind that starts within a quarter of an hour takes it up again
    # (riprendi): the rules at once; each track when the FM-1 has said what its tracks are, if it is still what it was
    # (its group, its role, with notes or without) - a track that is not what it was, on an FM-1 that came back empty
    # or with another project, is not given to the garden behind the player's back. A track taken up again is as one
    # the garden finds playing: what plays there is its voice for a life (a voice that rested is woken by the FM-1
    # itself: nobody told it to rest on).
    def vivo(self):
        """what a restart should find again: the garden's tracks (each with what it is: [group, family, has notes]),
        its rules, OUTRO as it stands, what the player sent back"""
        tr = self.tracce["tracks"] if self.tracce else None
        tracks = dict(self._ripresa or {})                 # (taken up again, the FM-1 has not said its tracks yet: still due)
        for t in self.orto:
            x = tr[t] if tr else None
            tracks[t] = [x["group"], x["family"], 1 if x["notes"] else 0] if x else tracks.get(t)
        return {"tracce": {str(t): w for t, w in sorted(tracks.items())},
                "regole": sorted(r for r, on in self.rules.items() if on), "finita": bool(self.finita), "fine_left": int(self.fine_left),
                "rifiutati": sorted(self.rifiutati), "non_tornano": sorted(self.non_tornano), "riciclati": int(self.riciclati)}

    def riprendi(self, d):
        """what the garden was doing before the bridge was started again (vivo): the rules now, the tracks at the first
        TRACCE -> how many tracks wait to be taken up again"""
        if not isinstance(d, dict):
            return 0
        rules = d.get("regole")
        if isinstance(rules, list):
            for r in (R_AUTOSEMINA, R_VENTO, R_GELA, R_FINE):
                self.rules[r] = r in rules
            self.finita = bool(d.get("finita")) and self.rules[R_FINE]
            left = d.get("fine_left")
            self.fine_left = left if isinstance(left, int) and not isinstance(left, bool) and 0 <= left <= 16 else 0
        for k in ("rifiutati", "non_tornano"):
            v = d.get(k)
            if isinstance(v, list):
                getattr(self, k).update(x for x in v if isinstance(x, str))
        n = d.get("riciclati")
        if isinstance(n, int) and not isinstance(n, bool) and n >= 0:
            self.riciclati = n
        tracks = {}
        src = d.get("tracce")
        for k, w in (src.items() if isinstance(src, dict) else ()):
            try:
                t = int(k)
            except (TypeError, ValueError):
                continue
            if 0 <= t < 12 and (w is None or (isinstance(w, list) and len(w) == 3 and all(isinstance(x, int) for x in w))):
                tracks[t] = w
        self._ripresa = tracks or None
        return len(tracks)

    def _take_up(self, tr):
        """the first TRACCE after a restart: the tracks the garden had are its own again, each if it is what it was"""
        was, self._ripresa = self._ripresa, None
        back = []
        for t, w in sorted((was or {}).items()):
            x = tr["tracks"][t]
            if t in self.orto or x["nopat"]:
                continue
            if w is not None and [x["group"], x["family"], 1 if x["notes"] else 0] != w:
                continue                                   # (not the track it was: another project, an FM-1 started again)
            self.orto[t] = self._plot(asked=False)
            back.append(t)
        if was:
            self.say("taken up again after a restart: %s" % (" ".join("T%d" % (t + 1) for t in back) if back else "no track (they are not what they were)"))

    # ---------------------------------------------------------------------------------------------- what the FM-1 says
    def on_hello(self, _):
        self.leds_sent = None
        self.status_sent = None

    # 0.46.1, ONE OUTRO WHEN THE PILOT LEADS. The AUTO view has two pads called OUTRO. The pilot's (row 1, pad 13) closes
    # the piece: a phrase of the melodic tracks alone, the energy at 0, and the transport stops; then every track is
    # back. The garden's (row 2, pad 16) takes the garden's tracks out one by one in "fine_frasi" phrases, and the
    # music goes on. Each works alone; together they did not: with the pilot leading, the tracks the garden's OUTRO had
    # taken out came back with the pilot's next sections - one that left at the same boundary as a section's group is
    # that section's to bring back, and the DROP section's DROP (the move) brings every track in - while the pad said "all out" and the
    # garden did nothing more. So while the pilot leads there is one OUTRO, its own: the seat (sagga_giardino.py) does
    # not hand the garden a tap on pad 16 - it asks the pilot for its OUTRO - and tells the mind what the pilot is at
    # ("pilota": guida, fine). The mind: pad 16 shows the pilot's OUTRO; an OUTRO of the garden's own that is on when the
    # pilot begins to lead is over (a new garden: the piece that begins has its voices); and when the pilot's OUTRO
    # comes with the next phrase, or plays - asked from either pad, from a pad of row 1 with the pilot off, or the
    # plan's own last phrase - THE GARDEN HOLDS STILL, as with FREEZE: nothing is born, nothing comes in or goes to rest
    # in the phrase that ends the piece, and the voices do not grow older. When the piece is over it goes on.
    def on_pilota(self, x):
        if not isinstance(x, dict):
            return
        guida = bool(x.get("guida"))
        fine = x.get("fine") if x.get("fine") in (1, 2) else 0
        if guida and not self.guida and self.rules[R_FINE]:
            self._new_garden("the pilot leads: the garden's own OUTRO is over - a new garden (OUTRO is the pilot's while it leads)")
        if bool(fine) != bool(self.chiusura):
            self.say("the pilot's OUTRO %s: the garden holds still until the piece is over" % ("comes" if fine == 1 else "plays") if fine
                     else "the pilot's OUTRO is over: the garden goes on")
        self.guida, self.chiusura = guida, fine
        self.drop = x.get("drop") if x.get("drop") in (1, 2) else 0            # 0.47.1: THE DROP CALLS EVERYBODY (_last_bar)

    def _new_garden(self, why):
        """OUTRO off: every track of the garden's begins again (the pad's second tap; 0.46.1: the pilot begins to lead)"""
        self.rules[R_FINE], self.finita = False, False
        for g in self.orto.values():
            g.update(self._plot())
        self.say(why)
        if self.tracce is not None:
            for t in list(self.orto):
                self._prepare(t)

    def on_stato(self, st):
        if not isinstance(st, dict):
            return
        self.st = st
        self.old_fm1 = int(st.get("version", 1)) < MIN_PROTOCOL
        self.v4 = int(st.get("version", 1)) >= V_VITA
        self.v5 = int(st.get("version", 1)) >= V_MEMORIA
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
            self.rifiutati, self.non_tornano = set(), set()   # (0.45: what was sent back was of that project)
            self.miei, self.fissi, self.detto_posto = set(), set(), set()   # (0.46.1: ... and what was sown, in that project)
            for g in self.orto.values():
                g.update(self._plot())
            self.say("another project: its patterns that sounded are seeds; the garden starts again on its tracks")
        self.gen = gen
        first = self.tracce is None
        before = self.tracce["tracks"] if self.tracce is not None else None
        self.tracce = tr
        if self._ripresa is not None:
            self._take_up(tr)                              # 0.46.1: (the bridge was started again: the garden's tracks)
        for t in range(12):
            new, tv = tr["tracks"][t], self.tv[t]
            g = self.orto.get(t)
            changed = tv["p"] is not None and new["pattern"] != tv["p"]
            if changed:
                mine = g is not None and g["voice"] is not None and g["voice"]["slot"] == tv["p"]
                c0 = g["child"] if g is not None else None
                by_garden = c0 is not None and c0["fase"] in ("pronto", "coda") and new["pattern"] == c0["slot"]
                # 0.46.2: A RETURN ONLY THOUGHT OF IS NOT THE GARDEN'S DOING. The STATO of a phrase's line comes before
                # its TRACCE, and at that line the mind prepares a voice's next one. A young voice the player sends back
                # at that very line (BACK), or a bar or two later (a launch of the pattern before), while the next
                # one the mind has thought of is the RETURN of the pattern that voice had replaced (a track with two
                # patterns: the likely one - about one time in seven with a hat): until 0.46.1 the mind took the
                # pattern's coming back for its own return - what was sent back became a seed of the garden's, and the
                # mind did not remember that the player had refused it. A return is the garden's doing once it is in the
                # journey's queue ("coda", the phrase's last bar); before that, the pattern a young voice replaced back
                # in its place is the player's doing, and the return that was only thought of is let go.
                if by_garden and mine and c0["fase"] == "pronto" and c0.get("ritorno") and g["voice"].get("firma") \
                        and g["voice"].get("prima") == new["pattern"] and g["voice"]["age"] <= 2:
                    by_garden = False
                    g["child"] = None
                # 0.45p: a voice of the garden's taken away in its first two phrases, the pattern it replaced back in its
                # place and not by the garden's doing: the player sent it back (BACK, a launch) - it is no seed
                sent_back = mine and not by_garden and g["voice"].get("firma") and g["voice"].get("prima") == new["pattern"] \
                    and g["voice"]["age"] <= 2
                if sent_back and g["voice"]["how"] == "ritorno":
                    # 0.45: one the track already had, that the garden returned: the garden does not return it again
                    # in this set - it stays the seed it was (not now is not never: it was played and kept once)
                    self.non_tornano.add(g["voice"]["firma"])
                    self.say("T%d: P%d was sent back by the player: the garden will not bring it back again" % (t + 1, tv["p"] + 1))
                elif sent_back:
                    self.rifiutati.add(g["voice"]["firma"])
                    self.say("T%d: P%d was sent back by the player: it is no seed, and it will not come again" % (t + 1, tv["p"] + 1))
                elif tv["sounded"] >= self.cfg["minimo_battute"]:
                    self._death(t, tv["p"], "giardino" if mine else "finito")
                tv["sounded"], tv["silent"] = 0, 0
            was = tv["p"] if changed else None             # 0.45p: the pattern that played until now
            tv["p"] = new["pattern"]
            if g is None:
                continue
            c = g["child"]
            plays = new["state"] == TS_IN and not new["silent"]
            if g["esce"] and new["state"] == TS_OUT and new.get("rest"):
                # 0.45: the RIPOSO ran - the voice is out and rests (its pattern ended: a seed once the phrase has gone
                # by in silence); the next one is prepared meanwhile
                v = g["voice"]
                g["riposo"] = {"frasi": 0, "per": max(1, v["riposa"]) if v is not None else 1}
                g["voice"], g["esce"] = None, False
                self.say("T%d: rests (%d phrase%s)" % (t + 1, g["riposo"]["per"], "" if g["riposo"]["per"] == 1 else "s"))
                if c is None:
                    self._prepare(t)                       # (its next one: ready even for a rest of one phrase)
                    c = g["child"]
            # (0.45c: a proposal asked of SAGGA may sit in the very pattern TRACCE gives for the empty track: it is born
            # when it PLAYS, as the voice that wakes as it was - not at the first TRACCE after its ESITO)
            if c is not None and c["fase"] in ("pronto", "coda") and new["pattern"] == c["slot"] \
                    and (plays or not (g["riposo"] is not None or c.get("stessa") or c.get("proposta"))):
                self._born(t, was)
            elif g["riposo"] is not None and plays:
                # ... a track that rested plays again and not by the garden's doing (a hand, the hands' DROP - or the
                # FM-1 itself, if a VIGORE that kept the rest never got there): its rest is
                # over, what plays is the garden's voice for a life - at full voice (the FM-1 sees to that)
                g["riposo"], g["no"] = None, None
                if g["wait"] in ("solo", "sezione"):
                    g["wait"] = None
                g["voice"] = self._adopt(t, new["pattern"])
                self.say("T%d: woken by hand" % (t + 1))
            elif changed or (g["voice"] is not None and new["pattern"] != g["voice"]["slot"]):
                # the hands brought another pattern (a launch, a scene, BACK): that voice is no more, and a child
                # that waited to take its place is let go - the last word is the player's (one asked for with a tap stays)
                g["voice"] = None
                if c is not None and not g["asked"]:
                    g["child"] = None
                    self.say("T%d: another pattern was brought in by hand: the garden's next one is let go" % (t + 1))
            if g["voice"] is None and g["child"] is None and not g["asked"] and new["notes"] and g["riposo"] is None:
                g["voice"] = self._adopt(t, new["pattern"])              # ... what plays there now is the garden's voice, for a life
            v = g["voice"]
            if v is not None and v.get("fine") is not None and plays and before is not None \
                    and not (before[t]["state"] == TS_IN and not before[t]["silent"]) \
                    and (self.phrase_no > v["fine"] or (self.phrase_no == v["fine"] and before[t]["state"] != TS_IN)):
                # 0.45.1: its end was booked and went by while it was not heard (the hands took the track out, a solo
                # silenced it, a section of the pilot's kept its group out) and now it is back: whoever brought it back
                # wants it there - it blooms again, its end is looked at anew (it is not sent to rest at the next boundary).
                # In its last phrase still: only if a hand brought it back in (the FM-1 plays it at full voice then); a
                # solo, a BREAK that kept it silent for a while do not take its end back - it went on withering, it goes
                self._live_on(v)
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
        if self.tv[t]["p"] is not None:
            self.miei.discard((self.gen, t, self.tv[t]["p"]))   # (0.46.1: what a hand changed is the player's on the FM-1 too)
        if self.tv[t]["p"] is not None and (self.gen, t, self.tv[t]["p"]) in self.mirror:
            self.touched[t] = 2                           # (read again in two bars: was it written over?)

    def on_key(self, r):
        if not isinstance(r, int) or not 0 <= r < 16:
            return
        if r < 12:
            if r in self.orto:
                if self.orto[r]["riposo"] is not None and self.tracce is not None:   # 0.45: (it rests: given back as it was, playing)
                    self.out.append(("mossa", MV_IN, r, self.tracce["tracks"][r]["pattern"]))
                self._leave(r, "left by the player")
                return
            if self.old_fm1:
                self.say("the FM-1 is before 0.44: the garden needs it (update the FM-1)")
                return
            if self.tracce is not None and self.tracce["tracks"][r]["nopat"]:
                self.say("T%d is a TAPE or BREAK track: no patterns to grow" % (r + 1))
                return
            self.orto[r] = self._plot()
            self.say("T%d is the garden's" % (r + 1))
            if self.tracce is not None:
                self._prepare(r)
            return
        if r == R_FINE:
            if self.guida:                                # 0.46.1: (the seat asks the pilot for its OUTRO and never sends this)
                self.say("OUTRO is the pilot's while it leads")
            elif self.rules[R_FINE]:                      # again: a new garden
                self._new_garden("a new garden")
            else:
                self.rules[R_FINE] = True
                self.fine_left = self.cfg["fine_frasi"]
                self.say("OUTRO: the garden withers in %d phrases - leads, percussion, hats, snare, bass, kick, the chords last" % self.fine_left)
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
        for g in self.orto.values():                       # 0.45: (a PROPONI whose answer never came: asked again at the next phrase)
            c = g["child"]
            if c is not None and c["fase"] == "propongo":
                c["bars"] += 1
                if c["bars"] > 2:
                    g["child"] = None
        if pbar == 0 and not started:
            self._phrase()
        if pbar == min(1, bars - 1):
            self._came_in()                               # (the TRACCE of the boundary comes after its STATO: looked at a bar later)
        if (self.st.get("drop") or 0) & 2:
            self._dropped()                               # 0.47.1: (a DROP has run in this phrase, at its line or inside it)
        if pbar == bars - 1:
            self._last_bar()

    def _heard(self, t):
        x = self.tracce["tracks"][t]
        return x["state"] == TS_IN and x["notes"] and not x["silent"]

    def _phrase(self):
        """a new phrase began"""
        self.phrase_no += 1
        frozen = self.rules[R_GELA] or bool(self.chiusura)   # (0.46.1: the pilot's OUTRO comes or plays: as FREEZE)
        for t in sorted(self.orto, key=lambda q: (self._step(q) or 0, q)):   # (0.45: the low steps of the ladder first)
            g = self.orto[t]
            v = g["voice"]
            if frozen or self.rules[R_FINE]:
                continue
            if v is not None and self._heard(t):
                v["age"] += 1
            if g["riposo"] is not None:
                g["riposo"]["frasi"] += 1                  # (0.45: a phrase of its rest has gone by)
            if g["child"] is not None:
                continue
            if v is None:
                self._prepare(t)                           # (nothing of the garden's there yet, or the voice rests: the next one)
            elif self.rules[R_AUTOSEMINA] and not v["riposa"] and v["age"] >= v["vita"] - (2 if self._curve(t, v) else 1):
                # a voice near its end that does not rest: its child, to take its place (0.45: one that withers first has
                # it ready a phrase earlier - it withers only when what comes after it is sure). One that will rest has
                # its next one made while it sleeps, from the humus of then
                self._prepare(t)

    def _came_in(self):
        """the second bar of a phrase: a child that was queued and is not playing did not come in (cancelled, another
        move in its place): it waits for the next boundary - three times, then it is let go. 0.45: a voice that was to
        go out and rest and is still there (the hands took the move back) lives on"""
        tr = self.tracce["tracks"]
        for t in sorted(self.orto):
            g = self.orto[t]
            c = g["child"]
            if c is not None and c["fase"] == "coda":
                c["tries"] += 1
                c["fase"] = "pronto"
                if c["tries"] >= 3:
                    g["child"] = None
                    self.say("T%d: P%d did not come in three times: let go (it stays where it is on the track)" % (t + 1, c["slot"] + 1))
            if g["esce"]:
                g["esce"] = False
                if g["voice"] is not None and tr[t]["state"] != TS_OUT:
                    self._live_on(g["voice"])

    @staticmethod
    def _live_on(v):
        """0.45: a voice whose end did not come (its child was not there, its rest was refused or taken back): it blooms
        again - the FM-1 brings a track nobody orders back to its full voice - and its end is looked at anew"""
        v["fine"] = None
        v["vita"] = v["age"] + 4                           # (0.45c: +4 - a phrase to come up again, one whole, then its end; it was +3)

    # ---------------------------------------------------------------------------------------------- 0.45: the life of a voice
    def _habit(self, t, loop=None):
        """what track t is in the band: terra, ossa, erba, fiori, aria (HABITS). A chord part of long notes is a pad"""
        x = self.tracce["tracks"][t]
        h = HABIT_OF.get(x["family"], "fiori")
        if x["family"] == S.CHORD:
            if loop is None:
                m = self.mirror.get((self.gen, t, x["pattern"]))
                loop = S.loop_of(m["data"], m["start"], m["length"], m["sz"]) if m else None
            if loop is not None and S.durata(loop) >= LONG_NOTES:
                h = "aria"
        return h

    def _shape(self, t, loop=None, small=False):
        """the shape of a life for a voice on track t: (the phrases it grows for - 0: it comes in whole -, the phrases it
        rests at its end). With an FM-1 before 0.45, or the climate saying so: none, as until 0.44"""
        if not self.v4:
            return 0, 0
        (lo, hi), grow = HABITS[self._habit(t, loop)]
        rest = int(round(self.rng.uniform(lo, hi) * 2.0 * self.cfg["riposo"])) if hi else 0
        return (grow if small and self._depth() else 0), rest

    def _depth(self):
        """how far under the energy a voice is born and withers: 0 .. DEPTH, in fives (the FM-1's vigour)"""
        return int(round(DEPTH * self.cfg["respiro"] / 5.0)) * 5 if self.v4 else 0

    def _curve(self, t, v):
        """does this voice wither before it goes? (the ground and the bones never do)"""
        return bool(self._depth()) and HABITS[self._habit(t)][1] > 0

    def _books(self, t, v):
        """0.45.1: is this voice's end booked a phrase ahead? One that withers before it goes (its end is heard coming),
        and one that goes out to rest even if it does not wither ("respiro" 0): what leaves the band is seen to first at
        its boundary, and only if the boundary has room - else a voice that rests could wait for ever behind the ones
        that come in (with "respiro" at 0 and eleven tracks one played 42 phrases on)"""
        return self._curve(t, v) or bool(v["riposa"])

    def _step(self, t):
        """THE CANOPY: the energy at which track t's role comes in, on the ladder of the set's genre (None: not known)"""
        lad = self.st.get("ladder") if self.st else None
        fam = self.tracce["tracks"][t]["family"]
        return lad[fam] if isinstance(lad, list) and fam < len(lad) else None

    def _canopy(self, t, waited):
        """may a voice sprout on track t now? Its role's step against the energy (STEP_EDGE over it is near enough); a
        phrase waited is worth STEP_WAIT"""
        step = self._step(t)
        return step is None or int(self.st.get("energy", 50)) + STEP_EDGE + STEP_WAIT * max(0, waited) >= step

    def _vig(self, target, start=None):
        """a byte of the FM-1's VIGORE (sagga_viaggio.c): where the phrase to come takes the track (-40 .. +20, in fives),
        where it starts it (None: from where it is; else in tens)"""
        tg = int(round(min(20, max(-40, target)) / 5.0))
        st = 0 if start is None else int(round(min(10, max(-40, start)) / 10.0)) + 5
        return (st << 4) | (tg & 15)

    def _held(self, t):
        """0.45.1: the FM-1 refused to bring track t in at the last boundary (a section of the pilot's keeps its group out,
        most likely): it is asked again every phrase - the section ends without telling -, but as one that takes nobody's
        place at the boundary and that nobody waits for: a move that is refused is no move"""
        no = self.orto[t]["no"]
        return no is not None and no >= self.phrase_no - 1

    def _hushed(self):
        """0.45: some track that is in is kept silent - another's solo, a BREAK, a KILL: the player's doing. Nothing comes
        in by itself meanwhile (on the FM-1 a track that comes in ends a solo): who rests rests on, what sprouts waits"""
        return any(x["state"] == TS_IN and x["notes"] and x["silent"] and not x["nopat"] for x in self.tracce["tracks"])

    # 0.47.1, THE DROP CALLS EVERYBODY (HUMUS's author found it, measured it and wrote it; measured again here in front of
    # the real firmware, 72 pieces of the pilot's with 5, 7 and 11 tracks of the garden's). The pilot's section DROP means
    # "everything plays"; to the garden its boundary was one like the others, and a voice may rest, go out or come in
    # small at any boundary. So of 100 DROPs that landed after another section 15 had every voice, whole: 61 had somebody
    # at rest (49 a lead or an arpeggio), and at 46 a voice went out right there. The player's own DROP was no better: it
    # wakes who rests (the FM-1 does it; the pilot's does not - the rests are the garden's to end), but the garden did not
    # know that it was in the queue: at 51 of 100 a voice went out right there, 16 landed whole.
    # So the garden is told that a DROP lands at the boundary to come - by the pilot (sagga_pilota.py: drop_in), and by the
    # FM-1 of the player's own (STATO: a DROP waits in the queue; the FM-1 of 0.47.1, protocol 7) -, and then
    #   * who rests comes in, whatever is left of its rest: its next pattern, or as it was - all of them, "insieme" apart;
    #   * who was to go out stays; nobody comes in small, and who had withered or was still growing is whole at once;
    #   * nobody's end is booked for that boundary (told a phrase before: 2) nor for the one after it: the DROP's first
    #     phrase is whole from its first bar to its last. From the next one on the garden's life goes on as it is.
    # A DROP asked for in the phrase's last bar, when the garden's moves have gone already: the FM-1 does its part by itself
    # (the garden's rests do not run into the player's DROP, everybody is whole), and the garden hears of it with the next
    # bar line (_dropped). With a solo on nothing comes in by itself, as ever; FREEZE holds everything, the pilot's DROP
    # too; a track the player took out is not the garden's to bring in (the FM-1's own DROP does). With an FM-1 before
    # 0.47.1: the pilot's DROPs alone - and at one that ends a GROOVE who rested since before it is still refused.
    def _drop_waits(self):
        """a DROP lands at the boundary to come: the pilot said so, or one waits in the FM-1's queue (the player's)"""
        return self.drop == 1 or bool(((self.st or {}).get("drop") or 0) & 1)

    def _dropped(self):
        """a DROP has run in the phrase that plays (STATO says it) - one the garden did not know of in time, maybe: the
        player asked for it in the phrase's last bar, or MOVES AT is on the bar. The FM-1 has everybody in, whole: the voices
        whose end was booked for this phrase's end live on, and who was growing has grown"""
        for t in sorted(self.orto):
            v = self.orto[t]["voice"]
            if v is None:
                continue
            v["piccola"] = False
            if v.get("fine") is not None and v["fine"] <= self.phrase_no:
                self._live_on(v)

    def _last_bar(self):
        """the phrase's last bar: what is ready goes into the journey's queue (it runs at the boundary, with MOVES AT
        the phrase or the bar) - who comes in, who goes out to rest (0.45), and how much of the energy each voice of the
        garden's has in the phrase to come: small when it is born, less before it goes (0.45: VIGORE)"""
        # 0.45: who rests is told to rest on, phrase by phrase, whatever else happens (VIG_REST)
        rest = set(t for t, g in self.orto.items() if g["riposo"] is not None)
        if self.rules[R_GELA] or self.chiusura:            # (0.46.1: ... or the pilot's OUTRO comes or plays: nothing new for the ending)
            self._breath({}, rest)
            return
        tr = self.tracce["tracks"]
        depth = self._depth()
        vig = {}                                           # the orders of VIGORE: track -> its byte
        if self.rules[R_FINE]:
            for t in sorted(rest):                         # 0.45: a voice that rests when the garden ends is out for good -
                self.out.append(("mossa", MV_OUT, t, 0))   # an OUT for a track that rests: nobody wakes it (not the FM-1 either)
                self.orto[t]["riposo"] = None
            if not self.finita:
                alive = [t for t in sorted(self.orto) if tr[t]["state"] == TS_IN and tr[t]["notes"]]
                if alive:
                    # 0.45p: by role (the longest notes of the chords last of all), as many a phrase as the phrases left ask
                    left = max(1, self.fine_left)
                    k = -(-len(alive) // left)
                    alive.sort(key=lambda q: (FINE_ORDER.get(tr[q]["family"], 3), self._long(q), q))
                    for t in alive[:k]:
                        self.out.append(("mossa", MV_OUT, t, 0))
                        self.say("OUTRO: T%d goes out" % (t + 1))
                    if depth and left > 1:                 # 0.45: the ones that go next wither in the phrase to come
                        for t in alive[k:k + -(-(len(alive) - k) // (left - 1))]:
                            if HABITS[self._habit(t)][1]:
                                vig[t] = self._vig(-depth)
                    self.fine_left -= 1
                    if len(alive) <= k:
                        self.finita = True
                else:
                    self.finita = True
            self._breath(vig)
            return
        nxt = self.phrase_no + 1                           # the phrase to come
        auto = self.rules[R_AUTOSEMINA]
        hushed = self._hushed()
        lands = self._drop_waits() and not hushed          # 0.47.1: a DROP lands at this boundary: the pilot's, or the player's own
        # ---- who comes in: (its turn, the track, the move)
        ready, leaving = [], []
        for t in sorted(self.orto):
            g = self.orto[t]
            c, v, rp = g["child"], g["voice"], g["riposo"]
            x = tr[t]
            if rp is not None:
                # 0.45: a voice that rests - its rest over, the canopy lets it sprout: its next one comes in (none could be
                # made, or AUTO is off: it wakes as it was). The pilot's section may still say no (ESITO 1): it waits
                waited = rp["frasi"] + 1 - rp["per"]
                if x["state"] != TS_OUT or (not lands and (waited < 0 or not self._canopy(t, waited))):
                    continue
                if hushed:                                 # (a solo, a BREAK: it sleeps on until the player is done)
                    g["wait"] = "solo"
                    continue
                if g["wait"] == "solo":
                    g["wait"] = None
                if c is None or (not auto and not c.get("stessa")):
                    c = self._wake_same(t)
                if c is not None and c["fase"] == "pronto":
                    # (0.47.1: the DROP calls it - always, as one asked for with a tap; a section that kept its group out ends with it)
                    ready.append(((0, 1) if lands else (5, 0) if self._held(t) else (2, -waited), t, MV_IN))
                    if self._held(t) and not lands:
                        g["wait"] = "sezione"              # (0.45.1: what the page says of it meanwhile)
                    elif g["wait"] == "sezione":
                        g["wait"] = None
                continue
            if c is None or c["fase"] != "pronto":
                continue
            sprout = not x["notes"] and x["state"] in (TS_EMPTY, TS_PROPOSED)
            if sprout:
                # 0.45: a track with nothing yet - what grows there first comes in by the canopy, the low steps of the
                # ladder first (a tap asked for it: it still waits its turn - a band comes in a voice or two at a time)
                if not self._canopy(t, g["attesa"]):
                    g["attesa"] += 1
                    g["wait"] = "energia"
                    continue
                if hushed:
                    g["wait"] = "solo"
                    continue
                g["wait"] = "sezione" if self._held(t) else None
                step = self._step(t)
                ready.append(((5, 1) if self._held(t) else (4, 0 if step is None else step), t, MV_IN))
                continue
            if g["asked"]:
                ready.append(((0, 0), t, MV_SWAP if x["state"] in (TS_IN, TS_OUT) else MV_IN))   # asked for with a tap: always
                continue
            if not self._heard(t):
                continue                                  # (nothing is born by itself where it is not heard)
            if not auto and v is not None:
                continue                                  # (AUTO off: a voice stays until the player asks)
            if v is not None and v["riposa"]:
                continue                                  # (it goes out to rest first: below)
            if v is not None and v["age"] < v["vita"] - 1:
                continue                                  # (the voice has phrases to live yet)
            late = (v["age"] - (v["vita"] - 1)) if v is not None else 0
            booked = v is not None and v.get("fine") is not None and self.phrase_no >= v["fine"]
            ready.append(((1 if booked else 3, -late), t, MV_SWAP if x["state"] in (TS_IN, TS_OUT) else MV_IN))
        # 0.45p: the ones asked for with a tap, then the voices most overdue - "insieme" at a boundary, and of the kick and
        # the basses one: the ground does not move twice at once. The others wait for the next boundary. (0.45: first of
        # all the voices that withered for this boundary, then the ones that wake, then the rest, then what sprouts)
        # 0.45c (a correction from HUMUS's author, measured on 0.45.0): THE END THAT WAS HEARD COMING HAPPENS. A voice that
        # withered along this phrase goes at this boundary before anything that nobody heard coming - a voice that wakes,
        # a kick's or a bass's child, a sprout: those wait a phrase and nobody knows. (In 0.45.0 the ones that came in
        # were counted first, and with many tracks the boundary was full when the withered voice's turn came: it went
        # down along a phrase, up again along the next, down again ...)
        came, went, ground, entering = 0, 0, False, set()
        heard = Counter(tr[q]["group"] for q in range(12) if self._heard(q))

        def enter(t, move, sure=True):
            nonlocal ground
            x = tr[t]
            ground = ground or x["family"] in FOUNDATION
            c = self.orto[t]["child"]
            self.out.append(("mossa", move, t, c["slot"]))
            c["fase"] = "coda"
            entering.add(t)
            if sure and not self._heard(t):
                heard[x["group"]] += 1                     # (one that wakes, a sprout: its group has one voice more)
            if depth:                                      # 0.45: it comes in small, and grows (one that wakes as it was, too)
                grow = HABITS[self._habit(t, self._child_loop(t, c))][1]
                if lands:                                  # 0.47.1: into a DROP whole
                    vig[t] = self._vig(0, start=0)
                elif grow:
                    c["piccola"] = True
                    vig[t] = self._vig(-depth * (grow - 1) / float(grow), start=-depth)

        def rest_out():
            """who goes out to rest: the voices whose end was booked for this boundary (they withered along this phrase,
            if they wither)"""
            nonlocal went
            for t in sorted(self.orto):
                g = self.orto[t]
                v = g["voice"]
                if v is None or not v["riposa"] or g["riposo"] is not None or g["asked"] or not auto or not self._heard(t) or t in entering \
                        or t in leaving:
                    continue
                if not (v.get("fine") is not None and self.phrase_no >= v["fine"]):
                    continue
                if lands:                                  # 0.47.1: not into a DROP (told of it after the end was booked)
                    self._live_on(v)
                    vig[t] = self._vig(0, start=0)
                    continue
                # (0.45.1: "insieme" does not turn a booked end away - it was booked with room, and if an end of the
                # boundary before is still here, refused by the FM-1, three move rather than one die and not go. Only
                # the last voice of its group stays: the others left by hand meanwhile)
                if heard[tr[t]["group"]] <= 1:
                    self._live_on(v)                       # (not now: it blooms a little longer)
                    continue
                went += 1
                heard[tr[t]["group"]] -= 1
                leaving.append(t)
                g["esce"] = True
                self.out.append(("mossa", MV_RIPOSO, t, 0))

        order = sorted(ready)
        for turn, t, move in order:                        # asked for with a tap: always; then the children of the voices
            if turn[0] > 1:                                # that withered for this boundary (their end was heard coming)
                continue
            if turn[0]:
                came += 1                                  # (0.45.1: a booked end counts at the boundary, and is not turned away)
            enter(t, move)
        rest_out()                                         # ... the voices that withered and go out to rest
        for turn, t, move in order:                        # ... and then, if the boundary has room: who wakes, the children of
            if turn[0] <= 1:                               # the ground and the bones, what sprouts
                continue
            if turn[0] == 5:
                # 0.45.1: one the FM-1 refused at the last boundary (_held): asked again, last of all, and it takes no
                # place - if the section is still there nothing moves, if it is over the track comes in with its group
                if not (tr[t]["family"] in FOUNDATION and ground):
                    enter(t, move, sure=False)
                continue
            if came + went >= self.cfg["insieme"] or (tr[t]["family"] in FOUNDATION and ground):
                continue
            came += 1
            enter(t, move)
        # ---- 0.45: the vigour of the phrase to come. A voice that grows: a step nearer its full voice. A voice that
        # withers before it goes: only when its end is BOOKED for the boundary the phrase to come ends at ("fine") - it
        # will rest, or its child is ready - and a booked end goes first of all at its boundary (above), so what is heard
        # going down does go. (0.45.0 said "only when its end is sure" here and did not make it so: the see-saw.) What
        # nobody orders the FM-1 brings back to its full voice by itself
        booked = Counter(v["fine"] for v in (g["voice"] for g in self.orto.values()) if v is not None and v.get("fine") is not None)
        # 0.45c: ... and only if the boundary it ends at has room for it after what is promised to that boundary already:
        # the voices whose rest is over by then (and the ones that could not wake now), the children of the ground and
        # the bones that are due, what waits to sprout. Else the voice lives a phrase more - nobody hears a life that is
        # a phrase longer; everybody hears a voice that dies and does not go
        # 0.45.1: ... counted only if it CAN come then, as far as can be told now - not one a section of the pilot's keeps
        # out (_held), not while a solo is on, not a sprout the canopy holds back, of the ground one (it moves once a
        # boundary). (0.45c counted every voice whose rest was over and every child that waited: under a section that
        # kept two resting voices out nobody's end was booked any more - the hats stood still until the section ended)
        promised, ground_due = 0, False
        for t in sorted(self.orto):
            g = self.orto[t]
            v, rp, c = g["voice"], g["riposo"], g["child"]
            x = tr[t]
            if t in entering:
                continue
            if t in leaving:
                due = max(1, v["riposa"]) <= 1             # (out now for one phrase: back at the next boundary)
            elif rp is not None:
                waited = rp["frasi"] + 2 - rp["per"]
                due = waited >= 0 and not hushed and not self._held(t) and self._canopy(t, waited)
            elif v is None:
                if not x["notes"] and x["state"] in (TS_EMPTY, TS_PROPOSED):   # (a sprout that waits its turn)
                    due = c is not None and not hushed and not self._held(t) and self._canopy(t, g["attesa"] + 1)
                else:                                      # (a child for a track that plays and has no voice of the garden's)
                    due = c is not None and c["fase"] == "pronto" and auto and self._heard(t)
            else:                                          # (a kick's, a bass's, a snare's child is due - not one that was due
                # already and has no child at all: nothing could be born of what plays, nothing is coming from there)
                due = auto and not g["asked"] and self._heard(t) and not v["riposa"] and not self._curve(t, v) \
                    and v["age"] + 1 >= v["vita"] - 1 and not (c is None and v["age"] >= v["vita"] - 1)
            if due and x["family"] in FOUNDATION:
                if ground_due:
                    continue
                ground_due = True
            promised += 1 if due else 0
        room = max(0, self.cfg["insieme"] - promised)
        asking = []                                        # the voices whose end could be booked now
        for t in sorted(self.orto):
            g = self.orto[t]
            v = g["voice"]
            if v is None or t in entering or t in leaving or not self._heard(t):
                continue
            age = v["age"] + 1                             # (its age in the phrase to come)
            if lands and v.get("piccola"):                 # 0.47.1: a voice still growing is whole at the DROP
                v["piccola"] = False
                vig.setdefault(t, self._vig(0, start=0))
            if depth and v.get("piccola") and v["cresce"] and age < v["cresce"]:
                vig[t] = self._vig(-depth * (v["cresce"] - 1 - age) / float(v["cresce"]))
            if not auto or g["asked"] or not self._books(t, v) or v.get("fine") is not None or v["age"] < v["vita"] - 2:
                continue
            if lands or self.drop == 2:                    # 0.47.1: no end at a DROP's boundary, none at the end of its first phrase
                v["vita"] += 1
                continue
            asking.append(t)
        # (0.45c: the one that has waited longest for its end first - not always the same tracks)
        for t in sorted(asking, key=lambda q: (-self.orto[q]["voice"].get("rinvii", 0), q)):
            g = self.orto[t]
            v, c = g["voice"], g["child"]
            last = bool(v["riposa"]) and heard[tr[t]["group"]] - sum(1 for q in self.orto if q != t and tr[q]["group"] == tr[t]["group"]
                                                                       and self.orto[q]["voice"] is not None and self.orto[q]["voice"].get("fine") == nxt
                                                                       and self.orto[q]["voice"]["riposa"]) <= 1   # (0.45c: the last of its group would not be let out)
            # (0.45.1: ... and one that has been put off RINVII_MAX times is booked whatever is promised - at the boundary
            # its end goes first and what was promised waits a phrase: nothing can keep a voice from ending for ever)
            place = booked[nxt] < room or (v.get("rinvii", 0) >= RINVII_MAX and booked[nxt] < self.cfg["insieme"])
            if (v["riposa"] or (c is not None and c["fase"] == "pronto")) and place and not last:
                v["fine"] = nxt                            # its last phrase: it withers in it
                booked[nxt] += 1
            else:
                v["vita"] += 1                             # (not yet: nothing to take its place, or too many go together)
                v["rinvii"] = v.get("rinvii", 0) + 1
        for t in sorted(self.orto):
            v = self.orto[t]["voice"]
            if v is not None and v.get("fine") == nxt and t not in entering and t not in leaving and depth and self._heard(t):
                vig[t] = self._vig(-depth)
        self._breath(vig, rest)

    def _breath(self, vig, rest=()):
        """0.45: the orders of VIGORE for the phrase to come, if there are any (an FM-1 before 0.45 has no such thing).
        rest: the tracks that rest - each told to rest on (VIG_REST), a phrase at a time: the FM-1 keeps a rest only as
        long as it is told to, so a garden that goes away, a track the garden leaves, leave nobody out. One that may wake
        at this boundary is told both - to rest on if its IN is not taken (a section of the pilot's keeps its group
        out), and how small it comes in if it is: two frames, the rest first"""
        if not self.v4:
            return
        both = [t for t in rest if t in vig]
        if both:
            self.out.append(("vigore", [VIG_REST if t in both else 127 for t in range(12)]))
        if vig or rest:
            self.out.append(("vigore", [vig.get(t, VIG_REST if t in rest else 127) for t in range(12)]))

    def _child_loop(self, t, c):
        m = self.mirror.get((self.gen, t, c["slot"])) if c.get("slot") is not None else None
        return S.loop_of(m["data"], m["start"], m["length"], m["sz"]) if m else None

    def _wake_same(self, t):
        """0.45: the voice that rests on track t wakes as it was: its own pattern comes in again (no child could be made)"""
        g = self.orto[t]
        p = self.tracce["tracks"][t]["pattern"]
        m = self.mirror.get((self.gen, t, p))
        g["child"] = {"fase": "pronto", "slot": p, "firma": m["firma"] if m else None, "parents": list(m["parents"]) if m else [],
                      "gen": m["gen"] if m else 0, "how": "ritorno", "tries": 0, "ritorno": True, "stessa": True}
        g["wait"] = None
        return g["child"]

    # ---------------------------------------------------------------------------------------------- what ends
    def _read(self, t, p, why):
        if any(r[0] == t and r[1] == p and r[2][0] == why[0] for r in self.reads):
            return
        self.reads.append((t, p, why))
        self.out.append(("leggi", t, p))

    def _entry(self, t, data, start, length, div, sz, parents=(), gen=0, h0=None):
        x = self.tracce["tracks"][t]
        loop = S.loop_of(data, start, length, sz)
        return {"data": bytes(data), "start": start, "length": length, "div": div, "sz": sz, "group": x["group"], "family": x["family"],
                "firma": S.firma(loop), "parents": list(parents), "gen": gen, "h0": int(h0 or len(S.hits(loop)))}

    def _long(self, t):
        """0.45p: how long the notes of what track t plays are (OUTRO: the pad leaves after the stabs)"""
        m = self.mirror.get((self.gen, t, self.tracce["tracks"][t]["pattern"]))
        return S.durata(S.loop_of(m["data"], m["start"], m["length"], m["sz"])) if m else 0.0

    def _compost(self, t, m, why, kept=False):
        sid = self.humus.add(m["data"], m["start"], m["length"], m["div"], m["sz"], t, m["group"], m["family"], why, self.clock(),
                             parents=m["parents"], gen=m["gen"], kept=kept, h0=m.get("h0"))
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
            m["parents"], m["gen"], m["h0"] = known["parents"], known["gen"], known.get("h0", m["h0"])   # (the garden's own, read back: its lineage stays)
        self.mirror[key] = m
        if why[0] == "compost":
            self._compost(t, m, why[1])
        elif why[0] == "raccogli":
            self._compost(t, m, "raccolto", kept=True)
        elif why[0] == "adotta" and t in self.orto:
            self._prepare(t)

    # ---------------------------------------------------------------------------------------------- what is born
    def _life(self, family=None):
        """the phrases a voice lives: two .. eight by the water, a little more or less each - 0.45p: times its role's
        (a kick and a bass are the ground: they live long; hats and percussion are grass)"""
        return max(2, int(round((2.0 + 6.0 * self.cfg["acqua"]) * ROLE_LIFE.get(family, 1.0) * self.rng.uniform(0.7, 1.3))))

    def _adopt(self, t, slot):
        """what plays on track t is the garden's voice for a life (0.45: it plays already - it does not grow; at its end
        it withers and rests as its habit is)"""
        vita = self._life(self.tracce["tracks"][t]["family"])
        _, rest = self._shape(t)
        return {"slot": slot, "firma": None, "age": 0, "vita": vita, "parents": [], "gen": 0, "how": "quello che suonava",
                "prima": None, "cresce": 0, "riposa": rest, "fine": None, "piccola": False}

    def _leave(self, t, why):
        self.detto_posto.discard(t)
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
        # 0.45p: the line the track has (what it plays, or its own last seed): seeds of other tracks only if they do its job
        ref = S.loop_of(living["data"], living["start"], living["length"], living["sz"]) if living is not None else None
        if ref is None:
            own = [sd for sd in self.humus.to_list() if sd["track"] == t and sd["group"] == x["group"]]
            ref = self.humus.loop(own[-1]["id"]) if own else None
        pool = [(w, ("s", s)) for w, s in self.humus.candidates(target, now, t, ref=ref, innesto=self.cfg["innesto"])
                if (living is None or s["id"] != living["firma"]) and s["id"] not in self.rifiutati]
        if living is not None and vento > 0:
            pool.append((4.0, ("l", living)))              # (its own line goes on - with the wind: a copy of itself is no birth)
        if not pool:
            if self.v4 and living is None and not x["notes"] and x["state"] in (TS_EMPTY, TS_PROPOSED):
                # 0.45: nothing on the track and nothing in the humus for it - the journey's own proposal for its role is
                # asked for (PROPONI): the genre's part, as a tap on the track in the MOVES makes one. By the canopy -
                # the low steps of the ladder first -, two asked at a time (the FM-1 answers a few moves a bar)
                if not self._canopy(t, g["attesa"]):
                    g["attesa"] += 1
                    g["wait"] = "energia"
                    return
                if sum(1 for q in self.orto.values() if q["child"] is not None and q["child"]["fase"] == "propongo") >= 2:
                    g["wait"] = "turno"
                    return
                g["child"] = {"fase": "propongo", "slot": None, "firma": None, "parents": [], "gen": 0, "how": "proposta di SAGGA",
                              "tries": 0, "proposta": True, "bars": 0}
                g["wait"] = None
                self.out.append(("mossa", MV_PROPONI, t, 0))
                return
            if living is not None and g["voice"] is None and g["riposo"] is None:
                # 0.47.1, THE GARDEN BEGINS WITHOUT THE WIND (HUMUS's author found it). With the wind at 0 (Mutazione, or MUTATE
                # off) and a humus with nothing for the track - every new set - a track given to the garden waited for
                # ever: without the wind nothing is born of what plays (a copy of itself is no birth), nothing ends while
                # nothing is born, and the humus never got its first seed (an hour of eleven tracks: ten pads red, not a
                # pattern, not a rest). As when nothing the ear would tell can be born (below): what plays is the garden's
                # voice as it is - it lives, withers, rests and comes back as its habit is; what rests for a phrase is a
                # seed, and from then on the humus has something to give
                g["voice"] = self._adopt(t, x["pattern"])
                g["asked"], g["wait"] = False, None
                self.say("T%d: nothing to be born from yet: what plays is the garden's voice as it is" % (t + 1))
                return
            g["wait"] = "humus"                            # nothing to be born from yet: it waits for something to end
            v = g["voice"]
            if v is not None and self.v4 and not v["riposa"]:
                v["riposa"] = self._shape(t)[1]            # (0.47.1: ... and a voice with no child to come may rest instead, as below)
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
        # 0.45: A BIRTH IS HEARD. What the track holds, as the garden knows it: a child the ear would take for one of
        # those is not written - the wind blows harder at each try, and if nothing far enough is born the nearest of the
        # track's own comes back in its place (the one playing, one sent back: no). A track's eight are not spent on copies.
        held = [(k[2], S.loop_of(m["data"], m["start"], m["length"], m["sz"]), m["firma"]) for k, m in sorted(self.mirror.items())
                if k[0] == self.gen and k[1] == t]
        child = how = first = second = back = None
        for k in range(TRIES):
            first = S.pick(self.rng, pool)
            rest = [q for q in pool if q[1] is not first]
            second = S.pick(self.rng, rest) if (vento > 0 and rest and self.rng.random() < self.cfg["incrocio"]) else None
            m0 = first[1]                                  # 0.45p: the hits of the pattern the line began from, at this track's length
            target["h0"] = max(1, int(round(m0.get("h0", 0) * x["length"] / float(max(1, m0["length"]))))) if m0.get("h0") else None
            child, how = S.nasci(self.rng, target, loop_of(first), loop_of(second) if second else None,
                                 vento=min(1.0, vento * (1.0 + 0.5 * k)))
            if S.firma(child) in self.rifiutati:
                child = None
                continue
            near = sorted((S.scarto(child, lp), p, fm) for p, lp, fm in held if not S.udibile(child, lp))
            if not near:
                break
            child = None
            for d, p, fm in near:
                if p != x["pattern"] and fm not in self.rifiutati and fm not in self.non_tornano and (back is None or (d, p) < back):
                    back = (d, p)
            if back is not None and back[0] == 0:          # the track holds that very pattern: it comes back, nothing is written
                break
        if child is None:
            if back is not None:
                self._come_back(t, back[1])
            elif living is not None and g["voice"] is None and g["riposo"] is None:
                # 0.45: nothing the ear would tell from what plays can be born of it (a pad of two long chords: every hit
                # is its backbone, no room for another) - what plays is the garden's voice, and its life is the shape of
                # one: it withers, rests and comes back as its habit is
                g["voice"] = self._adopt(t, x["pattern"])
                g["asked"], g["wait"] = False, None
                self.say("T%d: nothing new can be born of what plays yet: it is the garden's voice as it is" % (t + 1))
            else:
                g["wait"] = "humus"
                v = g["voice"]
                if v is not None and self.v4 and not v["riposa"]:
                    v["riposa"] = self._shape(t)[1]        # (... and a voice with no child to come: it may rest instead)
            return
        parents = [q[1]["id"] if q[0] == "s" else q[1]["firma"] for q in (first, second) if q]
        gen_n = 1 + max(q[1]["gen"] for q in (first, second) if q)
        fm = S.firma(child)
        data = S.build(child, x["start"])
        g["child"] = {"fase": "semino", "data": data, "start": x["start"], "length": x["length"], "div": x["div"], "firma": fm,
                      "parents": parents, "gen": gen_n, "how": how, "tries": 0, "slot": None, "h0": target.get("h0")}
        g["wait"] = None
        rec, keep = self._where()
        self.out.append(("semina", t, S.b64(data), x["start"], x["length"], S.STEP_SIZE, rec, keep))

    def _keep(self):
        """0.46: the phrases of the journey that stay whole ("memoria"): 0..64, even; None: all of them"""
        return None if self.cfg["memoria"] >= 1.0 else 2 * int(round(self.cfg["memoria"] * MEMORIA_FRASI / 2.0))

    def _where(self):
        """where a new pattern may go on a track with no free place: (rec, keep) of the sowing. An FM-1 of 0.46: keep -
        the phrases that stay whole (THE JOURNEY'S MEMORY) -, or nothing over what played ("memoria" 1). An older one:
        "ricicla" as it was - 1: the oldest of the garden's own, and the trail is not told"""
        if self.v5:
            keep = self._keep()
            return (0, None) if keep is None else (1, keep)
        return (1 if self.cfg["ricicla"] else 0), None

    def _come_back(self, t, p):
        """pattern p of the track, which it already has, is the garden's next voice: a SWAP to it at the boundary"""
        g = self.orto[t]
        m = self.mirror[(self.gen, t, p)]
        g["child"] = {"fase": "pronto", "slot": p, "firma": m["firma"], "parents": list(m["parents"]), "gen": m["gen"], "how": "ritorno",
                      "tries": 0, "ritorno": True}
        g["wait"] = None
        self.say("T%d: P%d comes back" % (t + 1, p + 1))

    def _return(self, t):
        """no pattern of the track is free: one it has comes back - of those that sounded longest ago. 0.46.1: while
        the journey's memory can give places up, only of the ones that may (THE OLD ONES ARE LEFT TO AGE, above); none
        of those: the voice that plays lives on until a place is given up"""
        g = self.orto[t]
        cur = self.tracce["tracks"][t]["pattern"]
        cands = sorted((self.heard_at.get(k, -1), k[2]) for k, m in self.mirror.items()
                       if k[0] == self.gen and k[1] == t and k[2] != cur
                       and m["firma"] not in self.rifiutati and m["firma"] not in self.non_tornano)   # (0.45p: not what was sent back)
        known = bool(cands)
        keep = self._keep() if self.v5 else None
        if keep is not None:
            cands = self._may_return(t, cands, keep)
        if not cands:
            g["wait"] = "posto"
            if t not in self.detto_posto:
                self.detto_posto.add(t)
                self.say(("T%d: no pattern of the track is free yet: what it has is left to grow old - it waits for a place" if known else
                          "T%d: no pattern of the track is free, and it has no other the garden knows: it waits") % (t + 1))
            return
        p = cands[0][1] if len(cands) < 3 else self.rng.choice(cands[:2])[1]   # (of three or more: one of the two longest ago)
        self._come_back(t, p)

    def _may_return(self, t, cands, keep):
        """0.46.1, THE OLD ONES ARE LEFT TO AGE: of the patterns that could come back on track t - [(the phrase it last
        sounded in, the pattern)] - the ones that may while the memory keeps `keep` phrases whole: every one that
        cannot give its place up anyway, and of the garden's own the RITORNI most recently heard, less those - never
        the last one that could grow old"""
        mine = [(h, p) for h, p in cands if (self.gen, t, p) in self.miei]
        for h, p in mine:
            # (the FM-1 has just said there is no place: one of the garden's that has been silent for longer than the
            # memory, and was not given up, is held by something the mind cannot see)
            if self.phrase_no - h > keep + SICURO:
                self.fissi.add((self.gen, t, p))
        old = sorted(((h, p) for h, p in mine if (self.gen, t, p) not in self.fissi), reverse=True)   # the most recently heard first
        fixed = [c for c in cands if c not in old]
        return sorted(fixed + old[:max(0, min(RITORNI - len(fixed), len(old) - 1))])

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
            key = (self.gen, t, p)
            was = self.heard_at.pop(key, None) if key in self.mirror else None   # (0.46: what was there had sounded)
            self.miei.add(key)                             # 0.46.1: (the garden's own: a place the memory can give up)
            self.fissi.discard(key)
            c["fase"], c["slot"] = "pronto", p
            self.mirror[key] = self._entry(t, c["data"], c["start"], c["length"], c["div"], S.STEP_SIZE, c["parents"], c["gen"],
                                           h0=c.get("h0"))
            if was is None:
                self.say("T%d: a new pattern is ready in P%d (%s)" % (t + 1, p + 1, c["how"]))
            else:
                # 0.46: the track was full - the FM-1 gave it the place of one of the garden's own, the one heard longest
                # ago (it ended: it is a seed in the humus), and its trail forgot the phrases up to that one
                self.riciclati += 1
                self.say("T%d: a new pattern is ready in P%d (%s) - in the place of one of the garden's own, last heard %d phrase%s ago"
                         % (t + 1, p + 1, c["how"], self.phrase_no - was, "" if self.phrase_no - was == 1 else "s"))
            return
        g["child"] = None
        g["wait"] = "fm1"
        if code == 6:                                      # no place for a new pattern: one the track has comes back
            self._return(t)

    def _born(self, t, prima=None):
        """prima (0.45p): the pattern it took the place of - back there in its first phrases, by the player's hand: sent back"""
        g = self.orto[t]
        c = g["child"]
        fam = self.tracce["tracks"][t]["family"]
        vita = self._life(fam)
        grow, rest = self._shape(t, self._child_loop(t, c), small=bool(c.get("piccola")))   # 0.45: the shape of its life
        g["voice"] = {"slot": c["slot"], "firma": c["firma"], "age": 0, "vita": vita, "parents": c["parents"], "gen": c["gen"],
                      "how": c["how"], "prima": prima if prima != c["slot"] else None,
                      "cresce": grow, "riposa": rest, "fine": None, "piccola": grow > 0}
        g["child"], g["wait"], g["asked"], g["riposo"], g["esce"], g["attesa"], g["no"] = None, None, False, None, False, 0, None
        self.detto_posto.discard(t)
        if c.get("proposta"):
            self.say("T%d: SAGGA's proposal for its role is in, P%d (it lives %d phrases)" % (t + 1, c["slot"] + 1, vita))
        elif c.get("ritorno"):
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
        if x.get("kind") == MV_PROPONI:                    # 0.45: the proposal asked for - 64 + the pattern it went to, else none made
            c = g["child"] if g is not None else None
            if c is None or c["fase"] != "propongo":
                return
            code = x.get("code")
            if isinstance(code, int) and 64 <= code < 72:
                c["fase"], c["slot"] = "pronto", code & 7
                self.miei.add((self.gen, t, c["slot"]))    # 0.46.1: (the regista's own place on the FM-1: as one it sowed)
                self.say("T%d: SAGGA's proposal for its role is ready in P%d" % (t + 1, c["slot"] + 1))
            else:
                g["child"], g["wait"] = None, "proposta"   # (no part of the genre for that role, no empty pattern)
            return
        if x.get("kind") == MV_RIPOSO:                     # 0.45: the rest refused (the queue is full): it lives on
            if g is not None and g["esce"]:
                g["esce"] = False
                if g["voice"] is not None:
                    self._live_on(g["voice"])
            return
        if x.get("kind") in (MV_SWAP, MV_IN) and g is not None and g["child"] is not None and g["child"]["fase"] == "coda":
            if x.get("code") == 2:
                self.mirror.pop((self.gen, t, g["child"]["slot"]), None)
                g["child"] = None
            else:
                g["child"]["fase"] = "pronto"
                g["no"] = self.phrase_no                   # 0.45.1: (refused: _held)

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
                self.miei.discard((self.gen, t, p))
        elif cmd == "proteggi":
            s = self.humus.semi.get(str(x.get("seme")))
            if s is not None:
                s["kept"] = bool(x.get("on", True))
        elif cmd == "elimina":
            self.humus.semi.pop(str(x.get("seme")), None)
        elif cmd == "clima":                               # 0.45p: the climate played from the page: {"acqua": 0..1, "vento": .., ...} (CLIMATE)
            for k in CLIMATE:
                v = x.get(k)
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    self.cfg[k] = min(1.0, max(0.0, float(v)))
            self.say("climate: " + " ".join("%s %.2f" % (k, self.cfg[k]) for k in CLIMATE))
        elif cmd == "ricicla":                             # the choice of 0.44's page (kept in giardino.json too). 0.46: "memoria"
            self.cfg["ricicla"] = 1 if x.get("on") else 0  # is the page's slider; this still says it for an FM-1 before 0.46
            if not self.cfg["ricicla"]:
                self.cfg["memoria"] = 1.0
            elif self.cfg["memoria"] >= 1.0:
                self.cfg["memoria"] = DEFAULTS["memoria"]
            self.say("ricicla: on - a full track: the garden writes over one of its own" if self.cfg["ricicla"]
                     else "ricicla: off - a full track: what it has comes back, nothing is written over what played")
        elif cmd == "set_nuovo":                           # another set: only what was kept stays
            self.humus.new_set()
            now = self.clock()
            self.set = {"inizio": now, "ultimo": now}
            self.rifiutati, self.non_tornano = set(), set()
            self.riciclati = 0
            self.say("a new set: the humus keeps %d seeds" % len(self.humus))
