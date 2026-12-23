# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.46.2: THE ROWS OF THE SHEET (le righe del foglio delle prove).

The explorer's sessions press keys at random and ask one thing: is the FM-1 the simulator? The sheet of the hand tests
asks another: does this gesture do what its row says? - and until 0.46.1 a person asked it, row by row. From 0.46.2 a
row can be a WRITTEN session (tests/sagga_foglio.py: its steps as the test's events, played on the FM-1 by the Pi) that
carries what must be seen afterwards as DATA in the plan:

    session["righe"] = [{"id": "0.37/44", "testo": "RISER in una frase da 4 ...", "controlli": [[name, {...}], ...]}]

This file looks. The Pi's banco calls it right after each session (its report says every row at once: no simulator, no
file to send), the comparison (tests/sagga_explore.py --banco) calls it again.

What it looks at is what the FM-1 itself said and sent, nothing the simulator worked out:
  * its PROBES - the whole state, the message on the screen - by the event that asked for them;
  * where it TOOK each event: its millisecond and its clock tick (24 to a quarter, 0 at PLAY);
  * its MIDI as the Pi heard it, laid on the FM-1's own clock: at PLAY it sends FA, then an F8 for every tick and after
    it that tick's notes - a note's tick is the F8s heard since the FA, less one. So "the snare in bars 3 and 4" is
    counted in ticks, whatever the Pi's own time did.
A control says what it saw; a row is "a posto" when every control of it is. A session that ended early (a hand on the
FM-1, an error) leaves its rows "non fatta": nothing is said of what was not seen.

Only the standard library (the Pi imports it beside sagga_testport)."""
import re

import sagga_testport as T

BAR = 96                          # ticks of the 24 PPQN clock in a bar of 4/4 (the rows are written in 4/4)
STEP = 6                          # ... in a 1/16 step
EARLY = 1                         # a note this many ticks before a line belongs to the bar that begins (a groove that pushes)
SLACK_MS = 40                     # the Pi hears the FM-1's FA this long after the event that made it, at most
A_POSTO, NON_A_POSTO, NON_FATTA = "a posto", "NON a posto", "non fatta"


def _num(x):
    try:
        return int(str(x), 0)
    except (TypeError, ValueError):
        try:
            return float(x)
        except (TypeError, ValueError):
            return None


def _cmp(a, op, b):
    """a op b: numbers when both are, else text; "in": a among b; "ha": b inside a; "re": b found in a"""
    if op == "in":
        return str(a) in [str(x) for x in b]
    if op == "ha":
        return str(b) in str(a)
    if op == "re":
        return re.search(b, str(a)) is not None
    x, y = _num(a), _num(b)
    if x is None or y is None:
        x, y = str(a), str(b)
    return {"==": x == y, "!=": x != y, ">=": x >= y, "<=": x <= y, ">": x > y, "<": x < y}[op]


class Vista:
    """what a session left behind, as the controls read it"""

    def __init__(self, sess, rec):
        self.sess, self.rec = sess or {}, rec or {}
        self.go = self.rec.get("go_ms") or 0
        self._probes, self._laid = {}, None

    # ---- the probes, the events
    def sonda(self, k):
        """the probe of event k: {"G": {...}, "T1": {...}, ...} or None (not taken, not arrived)"""
        if k not in self._probes:
            text = (self.rec.get("sonde") or {}).get(str(k))
            self._probes[k] = T.probe_dict(text) if text else None
        return self._probes[k]

    def preso(self, k):
        """where the FM-1 took event k: (ms after GO, its clock tick) or None"""
        p = (self.rec.get("presi") or {}).get(str(k))
        return (p[0] - self.go, p[1]) if p else None

    def canale(self, track, k=None):
        """the MIDI channel (0-15) of a track (1-12), as probe k says it - else the first probe that says one"""
        ks = [k] if k is not None else []
        ks += sorted(int(x) for x in (self.rec.get("sonde") or {}))
        for i in ks:
            p = self.sonda(i)
            ch = _num(((p or {}).get("T%d" % track) or {}).get("ch"))
            if ch is not None:
                return int(ch) - 1
        return None

    # ---- the music on the FM-1's clock
    def _lay(self):
        if self._laid is not None:
            return self._laid
        rows = self.rec.get("midi") or []
        two = any(len(m) > 4 and m[4] == 2 for m in rows)       # (two USB ports: port 2 is the remote's - the grid, the tablet)
        seg, tick = -1, -1
        starts, stops, notes, ccs, ticks = [], [], [], [], []
        for m in rows:
            if two and len(m) > 4 and m[4] == 2:
                continue
            t, st, d1, d2 = m[0], m[1], m[2], m[3]
            if st == 0xFA:
                seg, tick = seg + 1, -1
                starts.append(t)
                ticks.append([])
            elif st == 0xFC:
                stops.append(t)
            elif st == 0xF8:
                if seg >= 0:
                    tick += 1
                    ticks[seg].append(t)
            elif (st & 0xF0) == 0x90 and d2:
                notes.append((seg, tick, t, st & 15, d1, d2))
            elif (st & 0xF0) == 0xB0:
                ccs.append((seg, tick, t, st & 15, d1, d2))
        self._laid = {"starts": starts, "stops": stops, "note": notes, "cc": ccs, "ticks": ticks}
        return self._laid

    def finestra(self, w):
        """a window of the music: {"da": event, "u": bars a unit (1: bars; the phrase's bars: phrases), "i": the first
        unit, "n": how many} counted from the unit the event was taken in (i 0: that one, from its line); with
        "dopo": true the event came before a PLAY and the units are counted from that PLAY -> (segment, first tick,
        tick after the last) or None"""
        lay = self._lay()
        at = self.preso(w.get("da"))
        if at is None:
            return None
        unit = BAR * int(w.get("u", 1))
        if w.get("dopo"):
            seg = next((k for k, t in enumerate(lay["starts"]) if t >= at[0] - SLACK_MS), None)
            base = 0
        else:
            seg = max([k for k, t in enumerate(lay["starts"]) if t <= at[0] + SLACK_MS], default=None)
            base = (at[1] // unit) * unit
        if seg is None:
            return None
        lo = base + unit * int(w.get("i", 0))
        return seg, lo, lo + unit * int(w.get("n", 1))

    def note(self, w, ch=None, nota=None):
        """the notes of a window: [(tick from its first line, note, velocity, channel)]"""
        f = self.finestra(w)
        if f is None:
            return None
        seg, lo, hi = f
        return [(k - lo, n, v, c) for s, k, _, c, n, v in self._lay()["note"]
                if s == seg and lo - EARLY <= k < hi - EARLY and (ch is None or c == ch) and (nota is None or n == nota)]

    def cc(self, w, ch=None, cc=None):
        f = self.finestra(w)
        if f is None:
            return None
        seg, lo, hi = f
        return [(k - lo, n, v, c) for s, k, _, c, n, v in self._lay()["cc"]
                if s == seg and lo - EARLY <= k < hi - EARLY and (ch is None or c == ch) and (cc is None or n == cc)]

    # ---- the remote's port: the grid's lights, the values for the tablet
    def remoto(self):
        """what the FM-1 sent on the remote's port (port 2 with two USB ports, else the only one): [[ms, st, d1, d2]]"""
        rows = self.rec.get("midi") or []
        two = any(len(m) > 4 and m[4] == 2 for m in rows)
        return [m[:4] for m in rows if not two or (len(m) > 4 and m[4] == 2)]

    def luci(self, k, dopo=250):
        """the grid's lights as the FM-1 had sent them `dopo` ms after it took event k: {("pad", y * 16 + x): role,
        ("ctl", id): role} (a pad never lit is not there: dark) - or None"""
        at = self.preso(k)
        if at is None:
            return None
        out = {}
        for t, st, d1, d2 in self.remoto():
            if t > at[0] + dopo:
                break
            if st == 0x9F:
                out[("pad", d1)] = d2
            elif st == 0x8F:
                out[("pad", d1)] = 0
            elif st == 0xBE:
                out[("ctl", d1)] = d2
        return out

    # ---- the regia: the bridge's regista, the pilot, the garden (the banco, 0.46.2)
    def regia(self, k):
        """what the Pi's page showed a quarter of a second after event k: {"pilota": {...}, "giardino": {...}, "led":
        [row 1, row 2], "stato": the FM-1's last STATO} - or None (no regia in the session, the probe not reached)"""
        return ((self.rec.get("regia") or {}).get("stati") or {}).get(str(k))

    def detti(self, a=None, b=None, chi=None):
        """what the regista, the pilot, the garden and the page said between two events (None: from the start / to
        the end): [[ms, who, text]]"""
        lo = self.preso(a)[0] if a is not None and self.preso(a) else None
        hi = self.preso(b)[0] if b is not None and self.preso(b) else None
        return [d for d in (self.rec.get("regia") or {}).get("detti") or []
                if (lo is None or d[0] >= lo) and (hi is None or d[0] <= hi + 250) and (chi is None or d[1] == chi)]

    def suonata(self, w):
        """did the FM-1 play the whole window? (its last tick heard: a stop, the session's end before it, say no)"""
        f = self.finestra(w)
        if f is None:
            return False
        seg, _, hi = f
        return len(self._lay()["ticks"][seg]) >= hi


def passo(tick):
    """the 1/16 step a note belongs to, from its tick in a window (a swing's delay, a groove's push stay in their step)"""
    return (tick + EARLY) // STEP


class NonVisto(Exception):
    """what a control needs was not there: the row is not done (a session that ended early)"""


def _probe(v, k):
    p = v.sonda(k)
    if p is None:
        raise NonVisto("la sonda %s non c'e'" % k)
    return p


def _ch(v, p):
    if "ch" in p:
        return int(p["ch"])
    ch = v.canale(int(p["traccia"]), p.get("sonda"))
    if ch is None:
        raise NonVisto("nessuna sonda dice il canale della traccia %s" % p["traccia"])
    return ch


def _notes(v, w, ch=None, nota=None):
    n = v.note(w, ch, nota)
    if n is None or not v.suonata(w):
        raise NonVisto("la musica di quella finestra non e' stata suonata fino in fondo")
    return n


# ------------------------------------------------------------------------------------------------------ the controls
# each: (the view, the parameters) -> (True / False, what it saw - a few words a person reads in the report)

def c_msg(v, p):
    """the message on the screen at a probe: "ha" text in it / "re" a pattern / "non" text not in it"""
    msg = _probe(v, p["sonda"])["G"].get("msg", "")
    ok = True
    if "ha" in p:
        ok = ok and p["ha"] in msg
    if "re" in p:
        ok = ok and re.search(p["re"], msg) is not None
    if "non" in p:
        ok = ok and p["non"] not in msg
    return ok, "lo schermo dice '%s'" % msg


def _field(val, p):
    """a probe's value as a control wants it: "parte" k - the k-th of its parts (4/0/0: the first is 0); "bit": true -
    how many bits of a mask (hex) are set"""
    if "parte" in p:
        parts = str(val).split("/")
        val = parts[int(p["parte"])] if int(p["parte"]) < len(parts) else None
    if "maschera" in p and val is not None:              # (a mask of tracks, hex: those bits of the value alone, as hex)
        val = "%04X" % (int(str(val), 16) & int(str(p["maschera"]), 16))
    if p.get("bit") and val is not None:
        val = bin(int(str(val), 16)).count("1")
    return val


def c_campo(v, p):
    """a value of a probe: "chi" G or T<n>, "campo", "op", "v" ("parte", "bit": see _field)"""
    raw = _probe(v, p["sonda"]).get(p.get("chi", "G"), {}).get(p["campo"])
    val = _field(raw, p) if raw is not None else None
    if val is None:
        return False, "%s %s non c'e' nella sonda" % (p.get("chi", "G"), p["campo"])
    return _cmp(val, p.get("op", "=="), p["v"]), "%s %s = %s" % (p.get("chi", "G"), p["campo"], raw)


def c_cambia(v, p):
    """a value between two probes: "come" uguale / diverso ("chi": one, or a list - each of them)"""
    f = p["campo"]
    whos = p.get("chi", "G")
    seen, ok = [], True
    for who in (whos if isinstance(whos, list) else [whos]):
        a, b = _probe(v, p["prima"]).get(who, {}).get(f), _probe(v, p["dopo"]).get(who, {}).get(f)
        if a is None or b is None:
            return False, "%s %s non c'e' nella sonda" % (who, f)
        a, b = _field(a, p), _field(b, p)
        if "op" in p:                                    # (the value after against the one before: "<" - it went down)
            ok = ok and _cmp(b, p["op"], a)
        else:
            ok = ok and ((a == b) == (p.get("come", "diverso") == "uguale"))
        seen.append("%s %s: %s, poi %s" % (who, f, a, b))
    return ok, "; ".join(seen[:4])


def c_note(v, p):
    """how many notes a track (or a channel) plays in a window: "op", "n" (and "nota": that note alone)"""
    n = len(_notes(v, p["win"], _ch(v, p), p.get("nota")))
    return _cmp(n, p.get("op", ">="), p.get("n", 1)), "%d note" % n


def c_per_battuta(v, p):
    """the notes of a track bar by bar ("win" of n bars): "conti" [op, n] for each bar, or "cresce" (each bar more than
    the one before), or "uguali" (every bar the same count)"""
    ch = _ch(v, p)
    notes = _notes(v, p["win"], ch, p.get("nota"))
    n = int(p["win"].get("n", 1)) * int(p["win"].get("u", 1))
    per = [sum(1 for k, _, _, _ in notes if (k + EARLY) // BAR == b) for b in range(n)]
    ok = True
    if "conti" in p:
        ok = ok and len(p["conti"]) == len(per) and all(_cmp(x, op, y) for x, (op, y) in zip(per, p["conti"]))
    if p.get("cresce"):
        ok = ok and all(b > a for a, b in zip(per, per[1:]))
    if p.get("uguali"):
        ok = ok and len(set(per)) == 1
    return ok, "note per battuta: %s" % " ".join(str(x) for x in per)


def c_piu(v, p):
    """a track's notes in window "a" against window "b": "op" (>: more in a) - "di" at least that many more"""
    ch = _ch(v, p)
    a, b = len(_notes(v, p["a"], ch, p.get("nota"))), len(_notes(v, p["b"], ch, p.get("nota")))
    op = p.get("op", ">")
    ok = _cmp(a, op, b) and (op != ">" or a - b >= int(p.get("di", 1)))
    return ok, "%d note contro %d" % (a, b)


def _shape(notes, vel=False):
    return sorted((passo(k), n) + ((vl,) if vel else ()) for k, n, vl, _ in notes)


def c_stesso(v, p):
    """a track's notes in two windows of the same length, step by step: "come" uguale / diverso ("vel": the
    velocities too) / contiene (a has every note of b: a voice that came in thin plays its whole pattern later). With "tracce" [..]: uguale - every one of them the same; diverso - one of them at least differs"""
    if "tracce" in p:
        diff = []
        for tr in p["tracce"]:
            ch = _ch(v, dict(p, traccia=tr))
            if _shape(_notes(v, p["a"], ch), p.get("vel")) != _shape(_notes(v, p["b"], ch), p.get("vel")):
                diff.append(tr)
        seen = "tracce diverse: %s" % (" ".join(str(x) for x in diff) or "nessuna")
        return (not diff) if p.get("come", "uguale") == "uguale" else bool(diff), seen
    ch = _ch(v, p)
    a, b = _shape(_notes(v, p["a"], ch), p.get("vel")), _shape(_notes(v, p["b"], ch), p.get("vel"))
    if p.get("come") == "contiene":                      # (every note of b is in a too: the same pattern, a fuller voice)
        missing = sorted(set(b) - set(a))
        return bool(b) and not missing, "%d note, di cui le %d dell'altra%s" % (len(a), len(b), "" if not missing else " meno %d" % len(missing))
    same = a == b
    return same == (p.get("come", "uguale") == "uguale"), "%d note e %d note, %s" % (len(a), len(b), "uguali" if same else "diverse")


def c_altezze(v, p):
    """the pitches a track plays in window "a": the same set as in window "b"; "ha" [..] every one of these among
    them; "non_ha" [..] none of these"""
    ch = _ch(v, p)
    got = sorted({n for _, n, _, _ in _notes(v, p["a"], ch)})
    ok = True
    if "b" in p:
        ok = ok and got == sorted({n for _, n, _, _ in _notes(v, p["b"], ch)})
    if "ha" in p:
        ok = ok and set(p["ha"]) <= set(got)
    if "non_ha" in p:
        ok = ok and not (set(p["non_ha"]) & set(got))
    return ok, "note suonate: %s" % (" ".join(str(x) for x in got) or "nessuna")


def c_prima_nota(v, p):
    """the note each bar of window "a" begins with (the bar's first note of the track): the same as in window b"""
    ch = _ch(v, p)

    def firsts(w):
        out = {}
        for k, n, _, _ in sorted(_notes(v, w, ch)):
            out.setdefault((k + EARLY) // BAR, n)
        return [out[b] for b in sorted(out)]
    a, b = firsts(p["a"]), firsts(p["b"])
    return bool(a) and a == b, "prima nota di ogni battuta: %s e %s" % (" ".join(str(x) for x in a), " ".join(str(x) for x in b))


def c_passi(v, p):
    """the steps (0-15 of each bar; "frase": true - counted along the whole window) a track plays in a window:
    "come" esatti (those and no other) / almeno / nessuno (none of them)"""
    notes = _notes(v, p["win"], _ch(v, p), p.get("nota"))
    want = sorted(int(x) for x in p["passi"])
    how = p.get("come", "esatti")
    good = lambda got: got == want if how == "esatti" else (set(want) <= set(got) if how == "almeno" else not (set(want) & set(got)))
    if p.get("ogni_battuta"):                            # (each bar of the window by itself)
        n = int(p["win"].get("n", 1)) * int(p["win"].get("u", 1))
        per = [sorted({passo(k) % 16 for k, _, _, _ in notes if passo(k) // 16 == b}) for b in range(n)]
        bad = [b + 1 for b, got in enumerate(per) if not good(got)]
        return not bad, "battute che non li hanno: %s" % (" ".join(str(x) for x in bad) or "nessuna")
    got = sorted({passo(k) if p.get("frase") else passo(k) % 16 for k, _, _, _ in notes})
    return good(got), "passi suonati: %s" % (" ".join(str(x) for x in got) or "nessuno")


def c_suonano(v, p):
    """who plays in a window: every track of "tracce" has a note in it, none of "tacciono" has"""
    notes = _notes(v, p["win"])
    heard = {c for _, _, _, c in notes}
    chs = lambda ts: {t: v.canale(int(t), p.get("sonda")) for t in ts or []}
    yes, no = chs(p.get("tracce")), chs(p.get("tacciono"))
    if any(c is None for c in list(yes.values()) + list(no.values())):
        raise NonVisto("nessuna sonda dice i canali delle tracce")
    silent = [t for t, c in yes.items() if c not in heard]
    loud = [t for t, c in no.items() if c in heard]
    rev = {c: t for t, c in list(yes.items()) + list(no.items())}
    seen = "suonano le tracce %s" % (" ".join(str(rev[c]) for c in sorted(heard) if c in rev) or "nessuna (di quelle guardate)")
    return not silent and not loud, seen


def c_cc(v, p):
    """a controller in a window: at least "quanti" (1) messages of CC "cc" on the track's channel whose value is "op" "v\""""
    got = v.cc(p["win"], _ch(v, p), p.get("cc"))
    if got is None or not v.suonata(p["win"]):
        raise NonVisto("la musica di quella finestra non e' stata suonata fino in fondo")
    vals = [x[2] for x in got]
    good = [x for x in vals if "v" not in p or _cmp(x, p.get("op", "=="), p["v"])]
    return len(good) >= int(p.get("quanti", 1)), "CC %s: %s" % (p.get("cc"), " ".join(str(x) for x in vals[:12]) or "nessuno")


def c_vel(v, p):
    """the velocities of a track's notes in a window: "di" max / min / media, "op", "v"; or "cresce": the mean of the
    window's second half above the first's by "di_piu" (1) at least"""
    notes = _notes(v, p["win"], _ch(v, p), p.get("nota"))
    if not notes:
        return False, "nessuna nota"
    vs = [x[2] for x in notes]
    if p.get("cresce"):
        f = v.finestra(p["win"])
        mid = (f[2] - f[1]) // 2
        a, b = [x[2] for x in notes if x[0] < mid], [x[2] for x in notes if x[0] >= mid]
        if not a or not b:
            return False, "note in una meta' sola"
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        return mb - ma >= p.get("di_piu", 1), "velocity media %.0f, poi %.0f" % (ma, mb)
    val = {"max": max(vs), "min": min(vs), "media": sum(vs) / len(vs)}[p.get("di", "max")]
    return _cmp(val, p.get("op", ">="), p["v"]), "velocity %s %.0f (%d note)" % (p.get("di", "max"), val, len(vs))


def c_anticipo(v, p):
    """where a track's notes fall against the clock, in a window: every one "tick" (1) ticks before its step (a track
    with a negative DELAY plays ahead of the others); "tick": 0 - every one on its step"""
    notes = _notes(v, p["win"], _ch(v, p), p.get("nota"))
    if not notes:
        return False, "nessuna nota"
    want = (-int(p.get("tick", 1))) % STEP
    off = sorted({k % STEP for k, _, _, _ in notes})
    said = lambda x: "sul passo" if x == 0 else ("%d tick prima" % (STEP - x) if x > STEP // 2 else "%d tick dopo" % x)
    return off == [want], "le note cadono: %s" % ", ".join(said(x) for x in off)


RUOLI = ("spento", "appena acceso", "tenue", "verde", "verde chiaro", "rosso", "ambra", "blu", "rosso scuro", "in attesa",
         "magenta", "bianco", "azzurro", "viola", "arancio", "giallo", "verde scuro", "verde legato", "verde acqua")
# (the grid's lights by the role the FM-1 gives them: the bridge's ROLE_NAMES in its order, by the colour it shows)


def _ruolo(r):
    return RUOLI[r] if 0 <= r < len(RUOLI) else "ruolo %d" % r


def c_luci(v, p):
    """the grid's lights at a probe, as the FM-1 sent them: "pad" [x, y] (0-15, 0-7) or "ctl" id - its role "op" "v"
    ("v" a role or a list of them: one of those); or "conta": {"y": [rows], "ruoli": [..]} - how many pads of those
    rows have one of those roles, compared ("op") with "v" """
    lights = v.luci(p["sonda"])
    if lights is None:
        raise NonVisto("la sonda %s non c'e'" % p["sonda"])
    if "conta" in p:
        c = p["conta"]
        n = sum(1 for (kind, d1), r in lights.items() if kind == "pad" and (d1 >> 4) in c["y"] and r in c["ruoli"])
        return _cmp(n, p.get("op", ">="), p["v"]), "%d pad accesi nelle righe %s" % (n, " ".join(str(y + 1) for y in c["y"]))
    if "pad" in p:
        key, name = ("pad", int(p["pad"][1]) * 16 + int(p["pad"][0])), "il pad %d della riga %d" % (p["pad"][0] + 1, p["pad"][1] + 1)
    else:
        key, name = ("ctl", int(p["ctl"])), "il tasto %d" % p["ctl"]
    r = lights.get(key, 0)
    want = p["v"] if isinstance(p["v"], list) else [p["v"]]
    ok = (r in want) if p.get("op", "==") == "==" else (r not in want)
    return ok, "%s e' %s" % (name, _ruolo(r))


def c_manda(v, p):
    """a message the FM-1 sends on the remote's port between two probes ("prima", "dopo"): status "st", "d1", and "d2"
    ("op", "v") if given - "quanti" (1) at least; "nessuno": true - none; "due_porte": true - what it sends only
    with two USB ports (the values for the tablet's pages): with one the row is not done"""
    a, b = v.preso(p["prima"]), v.preso(p["dopo"])
    if a is None or b is None:
        raise NonVisto("le sonde %s e %s non ci sono" % (p["prima"], p["dopo"]))
    if p.get("due_porte") and (v.rec.get("hello_prima") or {}).get("usb_ports", 2) < 2:
        raise NonVisto("l'FM-1 ha una porta USB sola (USB PORTS 1): i valori per il tablet li manda solo con due")
    got = [m for m in v.remoto() if a[0] <= m[0] <= b[0] + 250 and m[1] == p["st"] and ("d1" not in p or m[2] == p["d1"])]
    good = [m for m in got if "v" not in p or _cmp(m[3], p.get("op", "=="), p["v"])]
    seen = "l'FM-1 manda: %s" % (" ".join(str(m[3]) for m in got[:8]) or "niente")
    if int(p.get("quanti", 1)) > 8:                     # (0.46.4: many of them - the grid lit again: how many)
        seen = "l'FM-1 manda %d messaggi" % len(good)
    if p.get("nessuno"):
        return not good, seen
    return len(good) >= int(p.get("quanti", 1)), seen


def c_conto(v, p):
    """0.46.4: a count the session keeps of itself. "dove": conti (the account, a runner of 0.23.1 on: what the FM-1 sent
    and what it TOOK - "usb.sx_missed": the SysEx frames sent to it that it did not take, it holds one at a time) or
    regia (the Pi's regista: "persi" - moves it gave up after sending them three times, "di_nuovo" - moves sent again);
    "campo" a path there, "op", "v". A session with no such count (an older runner, a session that ended early) is not seen"""
    where = p.get("dove", "conti")
    d = v.rec.get(where)
    val = _path(d, p["campo"]) if isinstance(d, dict) else None
    if val is None:
        raise NonVisto("la sessione non ha questo conto (%s: %s) - serve il programma del Pi della 0.46.4" % (where, p["campo"]))
    return _cmp(val, p.get("op", "=="), p["v"]), "%s = %s" % (p.get("nome") or p["campo"], val)


def _path(d, path):
    """a value inside the regia's state: "section", "memoria.frasi", "clima.acqua" (None: not there)"""
    for part in str(path).split("."):
        if isinstance(d, dict):
            d = d.get(part)
        elif isinstance(d, list) and part.isdigit() and int(part) < len(d):
            d = d[int(part)]
        else:
            return None
    return d


def c_tempo(v, p):
    """does the clock stumble? The FM-1's ticks in a window, as the computer heard them: every gap between two within
    "ms" (8) of the usual one (the median) - a main loop held up by a pattern that comes or goes would show here, and in
    the kick that follows the clock.
    0.46.4: WHOSE THE HOLE IS. The first run on the user's FM-1 called the clock stumbling where it was not the FM-1's:
      * the test's own PROBES. A probe is the FM-1 writing down all it holds - about 10 ms of its main loop (its own
        count: "lag", the longest pass since the probe before), and the written sessions put one on a phrase's first
        step: that tick left 12 ms late, the next one on time. In the simulator a probe costs nothing. A probe the
        FM-1 took 3 ms or more after its time is one that cost: the ticks it held (and the short gaps after them, the
        clock coming back to its grid) are not judged;
      * THE LISTENER standing still: the times are taken when a message reaches the program, and a program held up
        for a moment stamps nothing, then everything at once (0.12 to 0.37 s on the Pi: Python collecting its garbage;
        a hole of 124 ms "in the clock" at the same place in two runs). The banco of 0.46.4 writes those moments down
        ("fermate"): their ticks are not judged. And whoever kept the times, a hole followed by three or more ticks in
        the same instant is the listener's when the FM-1 itself says its loop never stood still that long (its
        longest pass under 25 ms: a tick the FM-1 sends late is a pass of its loop that long).
    What IS the FM-1's the FM-1 says: its longest pass in the window (the probes' "lag") must stay under "giro" (25
    ms; the simulator's: 1 or 2) - a loop that stood still longer fails the row whatever the ticks say - and so does
    its USB kept waiting by the computer for 20 ms or more (the account's tx_wait_max: then the notes ARE late)"""
    f = v.finestra(p["win"])
    if f is None or not v.suonata(p["win"]):
        raise NonVisto("la musica di quella finestra non e' stata suonata fino in fondo")
    seg, lo, hi = f
    ts = v._lay()["ticks"][seg][max(lo, 0):hi]
    if len(ts) < 25:
        raise NonVisto("troppo pochi tick in quella finestra")
    tol = float(p.get("ms", 8))
    gaps = [b - a for a, b in zip(ts, ts[1:])]
    usual = sorted(gaps)[len(gaps) // 2]
    skip = [None] * len(gaps)                             # why a gap is not judged
    # the test's own probes: the ones that cost
    events = v.sess.get("eventi") or []
    lags = []
    for i, e in enumerate(events):
        if len(e) < 2 or e[1] != T.PROBE:
            continue
        at = v.preso(i)
        if at is None:
            continue
        h = (v.sonda(i) or {}).get("H") or {}
        if ts[0] < at[0] <= ts[-1] + 4 * usual and _num(h.get("lag")) is not None:
            lags.append(_num(h.get("lag")))
        if at[0] - e[0] < 3:
            continue
        for k in range(len(gaps)):
            if ts[k + 1] >= e[0] - 3 and ts[k] <= at[0] + 3:
                skip[k] = "sonda"
    # the listener held up: written down (0.46.4), or read in the ticks themselves (a collection from before)
    for t0, dur in v.rec.get("fermate") or []:
        for k in range(len(gaps)):
            if ts[k + 1] >= t0 - 5 and ts[k] <= t0 + dur + 5:
                skip[k] = "fermata"
    giro = max(lags) if lags else None
    if giro is not None and giro < 25:
        for k in range(len(gaps)):
            if skip[k] is None and gaps[k] - usual > tol:
                burst = 0
                while k + 1 + burst < len(gaps) and gaps[k + 1 + burst] < 1.5:
                    burst += 1
                if burst >= 2:
                    skip[k] = "fermata"
    # ... and the short gaps after a hole: the clock coming back to its grid
    for k in range(len(gaps)):
        if skip[k] is not None:
            j = k + 1
            while j < len(gaps) and j <= k + 12 and skip[j] is None and gaps[j] < usual - tol / 2.0:
                skip[j] = skip[k] + "+"
                j += 1
    judged = [g for g, why in zip(gaps, skip) if why is None]
    if len(judged) < 24:
        raise NonVisto("troppo pochi tick in quella finestra")
    far = max(judged, key=lambda g: abs(g - usual))
    ok = abs(far - usual) <= tol
    said = "fra due tick del clock: di solito %.1f ms, il piu' lontano %.1f ms" % (usual, far)
    if giro is not None:
        said += "; il giro piu' lungo dell'FM-1: %d ms" % giro
        if giro >= float(p.get("giro", 25)):
            ok = False
    usb_wait = _num((((v.rec.get("conti") or {}).get("usb")) or {}).get("tx_wait_max"))   # (polls at 2 kHz)
    if usb_wait is not None and usb_wait / 2.0 >= 20:
        said += "; l'USB ha tenuto l'FM-1 in attesa fino a %d ms" % int(usb_wait / 2.0)
        ok = False
    n_probe = sum(1 for w in skip if w == "sonda")
    holes = [g for g, w in zip(gaps, skip) if w == "fermata"]
    if n_probe or holes:
        said += " (non contati: %s)" % ", ".join(x for x in (
            "%d tick tenuti da una sonda della prova" % n_probe if n_probe else "",
            "%d moment%s in cui il programma di prova si e' fermato, fino a %d ms" % (len(holes), "o" if len(holes) == 1 else "i", max(holes)) if holes else "") if x)
    return ok, said


def c_regia(v, p):
    """what the Pi's page shows at a probe: "chi" pilota / giardino / stato / led, "campo" (a path: section,
    memoria.frasi; of led: the row and the pad, "0.3"), "op", "v". With "traccia" n (1-12): that track of the garden's
    ("campo" phase, rests, slot ...; "c'e'": true / false - the garden has the track, or not). "rispetto": another
    probe - the value against what it was there, not against "v\" """
    st = v.regia(p["sonda"])
    if st is None:
        raise NonVisto("a quella sonda la regia non c'e'")
    who = p.get("chi", "giardino")
    d = st.get(who)
    name = who
    if "traccia" in p:
        tr = int(p["traccia"])
        rows = [x for x in ((st.get("giardino") or {}).get("tracks") or []) if x.get("t") == tr - 1]
        if "c'e'" in p:
            return bool(rows) == bool(p["c'e'"]), "la traccia %d %s del giardino" % (tr, "e'" if rows else "non e'")
        if not rows:
            return False, "la traccia %d non e' del giardino" % tr
        d, name = rows[0], "traccia %d" % tr
    if d is None:
        return p.get("op") == "manca", "%s non c'e'" % who
    val = _path(d, p["campo"])
    if p.get("op") == "manca":
        return val is None, "%s %s = %s" % (name, p["campo"], val)
    if val is None:
        return bool(p.get("o_manca")), "%s %s non c'e'" % (name, p["campo"])     # ("o_manca": true - not there is fine too)
    if "rispetto" in p:                                  # (against the same value at another probe: "op" - ==: as it was)
        other = v.regia(p["rispetto"])
        if other is None:
            raise NonVisto("a quella sonda la regia non c'e'")
        was = _path(other.get(who) or {}, p["campo"])
        return was is not None and _cmp(val, p.get("op", "=="), was), "%s %s: %s, prima %s" % (name, p["campo"], val, was)
    return _cmp(val, p.get("op", "=="), p["v"]), "%s %s = %s" % (name, p["campo"], val)


def c_detto(v, p):
    """a line the regista, the pilot or the garden said between two probes ("prima", "dopo": either may be left out):
    "ha" text in it / "re" a pattern; "chi" who; "nessuno": true - no such line"""
    lines = v.detti(p.get("prima"), p.get("dopo"), p.get("chi"))
    if v.rec.get("regia") is None:
        raise NonVisto("la sessione non ha la regia")
    good = [d for d in lines if ("ha" not in p or p["ha"] in d[2]) and ("re" not in p or re.search(p["re"], d[2]))]
    seen = ("dice '%s'" % good[0][2][:90]) if good else "nessuna riga cosi' (%d righe in tutto)" % len(lines)
    if "quanti" in p:                                    # (that many such lines at least)
        return len(good) >= int(p["quanti"]), "%d righe cosi'%s" % (len(good), (": '%s'" % good[0][2][:70]) if good else "")
    return (not good) if p.get("nessuno") else bool(good), seen


def c_versione(v, p):
    """the version the FM-1 says of itself (the test's HELLO: what its screen shows when it starts) is "v" ("o": other
    words that are fine too - a simulator built for the tests says "test")"""
    ver = (v.rec.get("hello_prima") or {}).get("version")
    if ver is None:
        raise NonVisto("l'FM-1 non ha detto la sua versione")
    return ver == p["v"] or ver in (p.get("o") or []), "l'FM-1 dice SAGGA SEQ %s" % ver


def c_altalena(v, p):
    """0.45.1, the seesaw: at the probes "sonde" (one a phrase, in order) no track of the garden's whose voice was
    withering ("appassisce") is found a phrase later growing or in flower again in the same place, without having
    rested or been replaced - and one voice at least was seen withering (else nothing was looked at)"""
    last, seen, bad = {}, 0, []
    for k in p["sonde"]:
        st = v.regia(k)
        if st is None or not st.get("giardino"):
            continue
        for row in st["giardino"].get("tracks") or []:
            t = row.get("t")
            was = last.get(t)
            now = (row.get("phase"), row.get("slot"), row.get("rests") is not None)
            if was is not None and was[0] == "appassisce":
                seen += 1
                if now[0] in ("cresce", "fiorisce") and now[1] == was[1] and not now[2] and not was[2]:
                    bad.append("la traccia %d torna com'era nel P%s" % (t + 1, (now[1] or 0) + 1))
            last[t] = now
    if not seen:
        raise NonVisto("nessuna voce e' stata vista appassire")
    return not bad, ("%d voci appassite, tutte uscite o cambiate" % seen) if not bad else "; ".join(bad[:3])


def c_uno_di(v, p):
    """one of the probes "sonde" at least passes the control "controllo" [name, {parameters}] (its "sonda" is each of
    them in turn): what the screen says for a moment, a state that comes a phrase sooner or later. "tutti": true - all"""
    name, par = p["controllo"]
    seen, oks = [], []
    for k in p["sonde"]:
        try:
            ok, s = CONTROLLI[name](v, dict(par, sonda=k))
        except NonVisto:
            continue
        oks.append(ok)
        if ok or not seen:
            seen = [s]
        if ok and not p.get("tutti"):
            return True, s
    if not oks:
        raise NonVisto("nessuna di quelle sonde c'e'")
    if p.get("tutti"):
        return all(oks), "%d sonde su %d" % (sum(oks), len(oks))
    return False, "%s (in nessuna di %d sonde)" % (seen[0] if seen else "", len(oks))


CONTROLLI = {"msg": c_msg, "campo": c_campo, "cambia": c_cambia, "note": c_note, "per_battuta": c_per_battuta,
             "stesso": c_stesso, "passi": c_passi, "suonano": c_suonano, "cc": c_cc, "vel": c_vel, "piu": c_piu,
             "altezze": c_altezze, "prima_nota": c_prima_nota, "anticipo": c_anticipo, "luci": c_luci, "manda": c_manda,
             "regia": c_regia, "detto": c_detto, "uno_di": c_uno_di, "tempo": c_tempo, "altalena": c_altalena,
             "versione": c_versione, "conto": c_conto}


# ---------------------------------------------------------------------------------------------------------- the rows
def valuta(sess, rec):
    """the rows of the sheet a session does, each looked at in what the FM-1 left:
    [{"id", "testo", "esito": a posto / NON a posto / non fatta, "visto": [what each control saw], "orecchio"}]"""
    out = []
    rows = (sess or {}).get("righe") or []
    if not rows:
        return out
    v = Vista(sess, rec)
    early = None
    if not rec or rec.get("go_ms") is None:
        early = "la sessione non e' partita"
    elif rec.get("errore"):
        early = "la sessione si e' fermata: %s" % rec["errore"]
    elif rec.get("abort") is not None:
        early = "fermata da una mano sull'FM-1"
    for row in rows:
        res = {"id": row.get("id", "?"), "testo": row.get("testo", ""), "esito": A_POSTO, "visto": []}
        if row.get("orecchio"):
            res["orecchio"] = row["orecchio"]
        for name, par in row.get("controlli") or []:
            fn = CONTROLLI.get(name)
            if fn is None:
                res["esito"] = NON_FATTA
                res["visto"].append("controllo '%s' che questo programma non conosce (aggiorna il Pi)" % name)
                break
            try:
                ok, seen = fn(v, par)
            except NonVisto as e:
                res["esito"] = NON_FATTA
                res["visto"].append(early or str(e))
                break
            except Exception as e:                       # (a plan and a program that do not agree: said, never a crash)
                res["esito"] = NON_FATTA
                res["visto"].append("controllo '%s' non riuscito (%s: %s)" % (name, type(e).__name__, e))
                break
            res["visto"].append(seen if ok else "%s - NO: %s" % (par.get("dico", name), seen))
            if not ok:
                res["esito"] = NON_A_POSTO
        if not row.get("controlli"):
            res["esito"] = NON_FATTA
            res["visto"].append("nessun controllo scritto")
        out.append(res)
    # THE GARDEN AS IT WAS EXPECTED. A session with the garden begins its dice from a number in the plan, and the plan
    # says the print of the garden that number gave when the session was written ("atteso"). Another print: the garden
    # threw its dice in another order here (a message a few milliseconds earlier or later is enough) - its rows may be
    # not a posto for that alone, and the report says so beside them
    want = ((sess or {}).get("regia") or {}).get("atteso")
    if want and out and not early and isinstance((rec or {}).get("regia"), dict):
        got = impronta(rec)
        if got != want:
            for res in out:
                res["giardino"] = GIARDINO_DIVERSO
    return out


GIARDINO_DIVERSO = "in questa sessione il giardino non ha fatto le stesse mosse di quando la prova e' stata scritta (i suoi dadi sono caduti in un altro ordine)"


def impronta(rec):
    """the print of a session's garden: what it said, line after line, as ten letters (the times are not in it). The
    same dice and the same evening: the same print. None: the session had no garden, or it said nothing"""
    import hashlib
    words = [str(d[2]) for d in (((rec or {}).get("regia") or {}).get("detti") or []) if d[1] == "giardino"]
    return hashlib.sha1("\n".join(words).encode("utf-8")).hexdigest()[:10] if words else None


def riassunto(results):
    """(a posto, NON a posto, non fatte) of a list of rows' results"""
    n = lambda e: sum(1 for r in results if r["esito"] == e)
    return n(A_POSTO), n(NON_A_POSTO), n(NON_FATTA)


def righe_md(by_session):
    """the report's table: [(session name, [results])] -> lines of Markdown (one row of the sheet a line)"""
    rows = [(name, r) for name, res in by_session for r in res]
    if not rows:
        return []
    ok, bad, undone = riassunto([r for _, r in rows])
    lines = ["## Le righe del foglio delle prove", "",
             "%d righe: **%d a posto**%s%s. Quelle a posto le puoi spuntare nel foglio; le altre guardale a mano." % (
                 len(rows), ok, ", **%d NON a posto**" % bad if bad else "", ", %d non fatte" % undone if undone else ""), "",
             "| riga | cosa chiede | esito | cosa ha visto la macchina | sessione |", "| --- | --- | --- | --- | --- |"]
    for name, r in rows:
        seen = "; ".join(r["visto"]) if r["esito"] != A_POSTO else "; ".join(r["visto"][:3])
        ear = " _Resta a te: %s._" % r["orecchio"] if r.get("orecchio") else ""
        if r.get("giardino") and r["esito"] != A_POSTO:  # (the garden went another way: the row may be not a posto for that alone)
            ear += " _Attenzione: %s. Prima di credere a questa riga rifai la prova._" % r["giardino"]
        lines.append("| %s | %s | %s | %s%s | %s |" % (r["id"], r["testo"].replace("|", "/"), "**%s**" % r["esito"] if r["esito"] != A_POSTO else r["esito"],
                                                    seen.replace("|", "/"), ear, name))
    return lines + [""]
