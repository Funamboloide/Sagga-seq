#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.46.2: IL FOGLIO DELLE PROVE FATTO DALLA MACCHINA.

Il foglio delle prove a mano («SAGGA SEQ - le prove») ha una riga per ogni cosa da provare sull'FM-1 vero. Qui le righe
che una macchina puo' fare sono SESSIONI SCRITTE: i passi della riga come eventi della prova del PC (tasti, manopole,
il grid e il tablet), le sonde dove serve guardare, e quello che la riga chiede di vedere detto come dati
(tools/hwtest/sagga_righe.py li legge, sul Pi subito dopo la sessione e di nuovo nel confronto).

  * le sessioni entrano nei due piani che il Pi gia' fa girare: l'FM-1 completo (--hw-piano) e il banco (--banco-piano);
  * la prova del PC parte da un progetto BIANCO (16 step, nessun ruolo: quello della 0.32) e NEW PROJECT non si puo'
    (gli slot sono chiusi). Una riga che comincia da «progetto nuovo» comincia quindi dal SET importato: l'immagine di
    un progetto nuovo, presa qui dal simulatore, che il Pi manda all'FM-1 prima del GO (un IMPORT, come «Manda
    all'FM-1» dell'editor). Con l'immagine dentro, l'FM-1 e' quello di un progetto nuovo sonda per sonda;
  * ogni riga ha il suo gesto: `prove(senza=riga)` rifa' la sessione senza quel gesto, e li' la riga NON deve essere a
    posto (tests/sagga_foglio_tests.py lo controlla per ognuna: un controllo che non vede niente non vale).

    python3 tests/sagga_foglio.py            le righe, e cosa dice di ognuna il simulatore al posto dell'FM-1
"""
import base64
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sagga_explore as E        # noqa: E402
import sagga_explore_hw as H     # noqa: E402

S, T = E.S, H.T
sys.path.insert(0, os.path.join(E.ROOT, "tools"))
import sagga_grid_bridge as B    # noqa: E402
import sagga_righe as R          # noqa: E402  (tools/hwtest: sagga_explore_hw put it on the path)

BAR = E.BAR_MS                    # a bar at 128 BPM, in ms
PROGETTI = {}                     # name -> the image (bytes)


# ------------------------------------------------------------------------------------------------------- the set
def progetto(nome="set"):
    """the image of a project the sessions begin from. "set": a new project as the FM-1 makes one (NEW PROJECT), taken
    from the simulator - its EXPORT, the bridge's own receiver"""
    if nome not in PROGETTI:
        if nome != "set":
            raise KeyError(nome)
        s = S.Script()
        s.raw(300, "sx " + _hex(B.export_request()))
        was, S.BIN = S.BIN, E.BIN                       # (the explorer's simulator: the one that is built here)
        try:
            log = S.run(s, 1800, std=True)
        finally:
            S.BIN = was
        rx, img = B.DumpReceiver(), None
        for _, body in log.sysex:
            r = rx.feed(body)
            if r:
                if r[0] != "image":
                    raise RuntimeError("the set's image: %s" % r[1])
                img = r[1]
        if not img or B.check_image(img):
            raise RuntimeError("the simulator gave no image of a new project")
        PROGETTI[nome] = H.PROGETTI[nome] = bytes(img)
    return PROGETTI[nome]


def progetti_b64(sessions):
    """the projects these sessions begin from, as a plan carries them: {name: base64}"""
    return {n: base64.b64encode(progetto(n)).decode("ascii") for n in sorted({s["progetto"] for s in sessions if s.get("progetto")})}


def _hex(frame):
    return " ".join("%02X" % b for b in list(frame)[1:-1])


# ------------------------------------------------------------------------------------------------------ a session
class Prova:
    """a written session: the hands' part on a Script, the probes by name, the rows of the sheet it does.
    senza: the id of a row whose own gesture is left out (fa(id) says no): the row must then be NOT a posto"""

    def __init__(self, nome, cosa, progetto="set", dove="fm1", senza=None):
        self.nome, self.cosa, self.progetto, self.dove, self.senza = nome, cosa, progetto, dove, senza
        self.porte = None          # 2: a row that needs the FM-1's two USB ports (the simulator in its place is given them)
        self.regia = None          # the banco: {"pilota": bool, "giardino": bool, "clima": {...}} - the bridge's regista with them
        self.passo = None          # ... and the live simulator held to the wall's clock (1.0: the garden's worker thinks in real time)
        self.s = S.Script()
        self.sonde = []            # (script time, name) in the order they are asked for
        self.righe = []
        self.grid = False
        # the FM-1 keeps its own settings in the test's boot: the rows are written for the FULL profile (SAVE + K4, all
        # the way down: FULL - in STAGE the panel does not edit). Nothing is saved: the player's profile is back after
        self.s.press(150, S.SAVE); self.s.enc(180, S.K4, -2); self.s.release(230, S.SAVE)

    def fa(self, *rids):
        """is the gesture of these rows done? (not when one of them is the row left out)"""
        return self.senza not in rids

    def sonda(self, t, nome):
        t = int(t)
        assert all(n != nome for _, n in self.sonde), nome
        assert all(x != t for x, _ in self.sonde), "two probes at the same moment (%s)" % nome
        self.s.raw(t, "probe")
        self.sonde.append((t, nome))
        return t + 30

    def riga(self, rid, testo, controlli, orecchio=None, fisso=False):
        """a row of the sheet: its id ("0.37/44": the version, the row's number in the sheet's list of that version),
        what it asks, the controls [[name, {parameters}]] - a probe by its name, a window's "da" too. orecchio: what
        of the row stays a person's; fisso: the row looks at a fact (a version), there is no gesture to leave out"""
        assert all(r["id"] != rid for r in self.righe), rid
        row = {"id": rid, "testo": testo, "controlli": controlli}
        if orecchio:
            row["orecchio"] = orecchio
        if fisso:
            row["fisso"] = True
        self.righe.append(row)


def _resolve(x, idx):
    """the probes' names in a control's parameters -> the indices of their events"""
    if isinstance(x, dict):
        out = {}
        for k, v in x.items():
            if k in ("sonda", "prima", "dopo", "da", "rispetto") and isinstance(v, str):
                out[k] = idx[v]
            elif k == "sonde" and isinstance(v, list):
                out[k] = [idx[x] if isinstance(x, str) else x for x in v]
            else:
                out[k] = _resolve(v, idx)
        return out
    if isinstance(x, list):
        return [_resolve(v, idx) for v in x]
    return x


def sessione(pr):
    """the Prova as a session of the FM-1's whole plan: every line an event of the test (the grid's pads and the
    tablet's commands as MIDI that comes in on the remote's port, the bridge's keep-alive while the grid is attached)"""
    lines = E._lines(pr.s)
    last = int(lines[-1].split()[0])
    if pr.grid:
        lines = sorted(lines + ["%d hb" % k for k in range(H.HB_MS, last + 600, H.HB_MS)], key=lambda x: int(x.split()[0]))
    ev = H.to_events(["0 probe"] + lines)
    if ev is None:
        raise ValueError("%s: a line the test cannot do" % pr.nome)
    ev = [(e[0] + H.OFF,) + tuple(e[1:]) for e in ev]
    assert all(a[0] <= b[0] for a, b in zip(ev, ev[1:])), "%s: the events in the order of time" % pr.nome
    ev.append((ev[-1][0] + 100, T.END, 0, 0))
    if len(ev) > 1000:
        raise ValueError("%s: %d events (the FM-1 keeps the places of 1024 a session)" % (pr.nome, len(ev)))
    probes = [i for i, e in enumerate(ev) if e[1] == T.PROBE]
    names = ["inizio"] + [n for _, n in sorted(pr.sonde)]
    assert len(probes) == len(names), (pr.nome, len(probes), len(names))
    idx = dict(zip(names, probes))
    out = {"nome": pr.nome, "situazione": pr.cosa, "gesti": [], "eventi": [list(e) for e in ev], "sonde": names,
           "foglio": True, "righe": [dict(r, controlli=_resolve(r["controlli"], idx)) for r in pr.righe]}
    if pr.progetto:
        out["progetto"] = pr.progetto
    if pr.porte:
        out["porte"] = pr.porte
    return out


# THE GARDEN'S DICE. The garden throws dice (which seed, how hard the wind blows, how long a voice lives): an evening's
# garden is never the same, and a written session whose rows say "the hat's new pattern is in P2 two bars later" would
# find one evening in ten a garden that had nothing audible to give yet. A session's garden begins from a number written
# here (the worker's --seed, 0.46.2): the same garden every time, on the Pi as in the tests. Chosen by playing each
# session (tests/sagga_foglio_tests.py plays them all; a change to the garden's mind may ask for another number here).
DADI = {"g44a": 2, "g44b": 2, "g44c": 1, "g44d": 1, "g45a": 1, "g45b": 2, "g45c": 1, "g45d": 1, "g45e": 1, "g45f": 1, "g45g": 1,
        "g45h": 1, "g46a": 1, "g46b": 1, "g47a": 1, "g47b": 1, "g47c": 1, "g47d": 1}
# ... and the PRINT of the garden each session finds with those dice (R.impronta: what the garden said, line after
# line). The plan carries it: on the Pi a garden that went another way is said beside its rows, so a row that is not a
# posto for the dice alone is not taken for a defect. `python3 tests/sagga_foglio_tests.py impronte` plays the sessions
# and prints this table. (0.47: all but one are new - the garden says OUTRO where it said FINE, "3 variazioni" where it
# said "3 mosse del vento"; with the old words put back every print is 0.46.4's: the same garden, other words)
ATTESI = {"g44a": "6c878c0274", "g44b": "ab4aeb9c58", "g44c": "2ad3a92848", "g44d": "11f3b3c4fe", "g45a": "7148eb62c3",
          "g45b": "5947902ecb", "g45c": "482b9c6ce2", "g45d": "24e891c3af", "g45e": "c6bf95a45c", "g45f": "ee40538808",
          "g45g": "deba74cf70", "g45h": "4e700afda9", "g46a": "1eb8582da4", "g46b": "a5dee29801", "g47a": "e95912b829",
          "g47b": "fd2dae02f4", "g47c": "fba5923963", "g47d": "895b457f16"}


def sessione_banco(pr):
    """the Prova as a session of the BANCO's plan: the panel and the probes through the FM-1's test, the grid's pads and
    buttons pressed on two Launchpads of the banco's through the real bridge, the pages' cells through the hub, and
    what a person does on the Pi's page (the "regia" lines: the pilot and the garden on and off, the garden's requests)"""
    lines = E._lines(pr.s)
    test, real = ["0 probe"], []
    for line in lines:
        p = line.split()
        tt, verb, a = int(p[0]) + H.OFF, p[1], p[2:]
        if verb == "pad":
            real.append(["grid", tt, [0x9F, int(a[1]) * 16 + int(a[0]), int(a[2]) if len(a) > 2 else 100]])
        elif verb == "ctl":
            real.append(["grid", tt, [0xBE, int(a[0]), int(a[1]) if len(a) > 1 else 127]])
        elif verb == "attach":
            real.append(["grid_start", tt])
        elif verb in ("hb", "detach"):
            continue                                   # (the bridge keeps the link by itself)
        elif verb == "page":
            import sagga_banco as BC
            v = a[2]
            val = True if v == "True" else (False if v == "False" else int(v))
            real.append(["pagina", tt, a[0], a[1], val, [list(m) for m in BC.page_messages(a[0], a[1], val)]])
        elif verb == "midi":
            real.append(["diretto", tt, [int(a[0], 0), int(a[1]), int(a[2])]])
        elif verb == "regia":
            import json
            rest = line.split(None, 3)
            arg = rest[3] if len(rest) > 3 else None
            real.append(["regia", tt, a[0]] + ([json.loads(arg) if arg.lstrip()[:1] in "{[" else arg] if arg is not None else []))
        else:
            test.append(line)
    ev = H.to_events(test)
    if ev is None:
        raise ValueError("%s: a line the test cannot do" % pr.nome)
    ev = [(e[0] + H.OFF,) + tuple(e[1:]) for e in ev]
    assert all(a[0] <= b[0] for a, b in zip(ev, ev[1:])), "%s: the events in the order of time" % pr.nome
    ev.append((max(ev[-1][0], max([r[1] for r in real] or [0])) + 100, T.END, 0, 0))
    if len(ev) > 1000:
        raise ValueError("%s: %d events (the FM-1 keeps the places of 1024 a session)" % (pr.nome, len(ev)))
    probes = [i for i, e in enumerate(ev) if e[1] == T.PROBE]
    names = ["inizio"] + [n for _, n in sorted(pr.sonde)]
    assert len(probes) == len(names), (pr.nome, len(probes), len(names))
    idx = dict(zip(names, probes))
    real.sort(key=lambda r: r[1])
    out = {"nome": pr.nome, "situazione": pr.cosa, "gesti": [], "eventi": [list(e) for e in ev], "sonde": names, "reali": real,
           "foglio": True, "righe": [dict(r, controlli=_resolve(r["controlli"], idx)) for r in pr.righe]}
    if pr.progetto:
        out["progetto"] = pr.progetto
    if pr.regia is not None:
        out["regia"] = dict(pr.regia)
        if out["regia"].get("giardino") and "dadi" not in out["regia"]:
            out["regia"]["dadi"] = DADI.get(pr.nome, 1)     # (the garden's dice: the same garden every time the session is played)
            if pr.senza is None and ATTESI.get(pr.nome):
                out["regia"]["atteso"] = ATTESI[pr.nome]    # (... and the print of the garden those dice give: R.impronta)
    if pr.passo:
        out["passo"] = pr.passo
    return out


def corri_vivo(sess, settings=(2, 0), passo=None, say=None):
    """the session as the Pi's banco plays it - its own run_session, its Regia - in front of the live simulator
    (tests/sagga_vivo.py) -> the record"""
    import sagga_vivo as V
    projects = {sess["progetto"]: progetto(sess["progetto"])} if sess.get("progetto") else {}
    return V.Banco(settings=settings, passo=passo if passo is not None else sess.get("passo"), say=say).sessione(sess, projects)


# ------------------------------------------------------------------------------------------- the simulator as the FM-1
def corri(sess, settings=None):
    """the session as the Pi plays it, the simulator in the FM-1's place: the project imported before GO, the events
    paced as the runner paces them -> the session with its record ("fm1": the music's ms counted from GO, as the Pi's)"""
    if sess.get("progetto"):
        progetto(sess["progetto"])
    if settings is None and sess.get("porte"):
        settings = (sess["porte"], 0)
    text, _ = H.sim_script(sess["eventi"], H.GO_SIM, lcdcost=True, extra=H.project_extra(sess, H.GO_SIM))
    rec = H.collect(H.run_sim(text, settings=settings))
    go = rec["go_ms"]
    rec["midi"] = [[m[0] - go] + list(m[1:]) for m in sorted(rec["midi"], key=lambda m: m[0]) if m[0] >= go]
    if settings:
        rec["hello_prima"] = dict(rec.get("hello_prima") or {}, usb_ports=settings[0], profile=settings[1])
    out = dict(sess)
    out["fm1"] = rec
    return out


# ------------------------------------------------------------------------------------------------------ the rows
PROVE = []                        # (name, what, where, project, the function that writes it)


def prova(nome, cosa, dove="fm1", progetto="set"):
    def deco(fn):
        assert all(p[0] != nome for p in PROVE), nome
        PROVE.append((nome, cosa, dove, progetto, fn))
        return fn
    return deco


def costruisci(nome, senza=None):
    nome_, cosa, dove, prog, fn = next(p for p in PROVE if p[0] == nome)
    pr = Prova(nome_, cosa, progetto=prog, dove=dove, senza=senza)
    fn(pr)
    return pr


def prove(dove="fm1", senza=None):
    """the written sessions of a plan ("fm1": the whole FM-1's; "banco": the banco's)"""
    return [(sessione_banco if dove == "banco" else sessione)(costruisci(p[0], senza)) for p in PROVE if p[2] == dove]


def righe(dove=None):
    """every row a written session does: [(id, text, the session's name, where)]"""
    out = []
    for nome, _, d, _, _ in PROVE:
        if dove is None or d == dove:
            out += [(r["id"], r["testo"], nome, d) for r in costruisci(nome).righe]
    return out


W = lambda da, i=0, n=1, u=1, dopo=False: dict({"da": da, "i": i, "n": n, "u": u}, **({"dopo": True} if dopo else {}))
MOSSA = {"FILL": 0, "BREAK": 1, "RISER": 2, "DROP": 3, "HALF": 4, "DOUBLE": 5, "THIN": 6, "SWELL": 7, "BACK": 8, "LOOP": 9,
         "ADESSO": 10}            # the MOVES page's black keys (0-based)


def _fine(pr, t, playing=True):
    """the end of a session: a last look, STOP if it plays, the machine still"""
    s = pr.s
    if playing:
        t = pr.sonda(t, "battuta")
        s.tap_btn(t + 20, S.PLAY)
        t += 80
    return pr.sonda(t + 500, "fermo")


def _band_mosse(pr, t, frase=None, gira=True):
    """BAND (the genre's whole band on the set's tracks), the MOVES, the phrase's bars (16: as it comes; 8, 4 - gira:
    no, the knob is not turned, the look is taken all the same)"""
    s = pr.s
    t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = E._mosse(s, t + 40)
    if frase in (8, 4):
        if gira:
            s.enc(t, S.K2, -1 if frase == 8 else -2)
        t += 80
        t = pr.sonda(t + 40, "frase")
    return t + 40


@prova("m37a", "0.37: RISER in una frase da 8")
def p_m37a(pr):
    s = pr.s
    t = _band_mosse(pr, 300, 8)
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    if pr.fa("0.37/5"):
        s.tap_key(t0 + 300, S.bk(MOSSA["RISER"]))
    t = pr.sonda(t0 + int(4 * BAR) + 300, "rullo")
    snare, kick, bass = 2, 1, 6
    pr.riga("0.37/5", "Frase da 8, RISER: nelle battute 5-8 il rullante rulla sempre piu' fitto e piu' forte; nell'ultima "
            "mezza battuta cassa e basso zitti; lo schermo: RISER: T2 ROLLS, ENERGY UP", [
        ["msg", {"sonda": "rullo", "ha": "RISER: T2 ROLLS, ENERGY UP", "dico": "la scritta del RISER"}],
        ["per_battuta", {"traccia": snare, "win": W("via", 4, 4, dopo=True), "conti": [["==", 4], ["==", 8], ["==", 16], ["==", 20]],
                         "dico": "il rullo: quarti, ottavi, sedicesimi, 32esimi"}],
        ["vel", {"traccia": snare, "win": W("via", 4, 4, dopo=True), "cresce": True, "di_piu": 20, "dico": "il rullo sempre piu' forte"}],
        ["passi", {"traccia": kick, "win": W("via", 7, 1, dopo=True), "passi": [0, 4], "dico": "la cassa zitta nell'ultima mezza battuta"}],
        ["passi", {"traccia": bass, "win": W("via", 7, 1, dopo=True), "passi": list(range(8, 16)), "come": "nessuno",
                   "dico": "il basso zitto nell'ultima mezza battuta"}],
        ["stesso", {"traccia": snare, "a": W("via", 8, 1, dopo=True), "b": W("via", 0, 1, dopo=True), "dico": "dopo il RISER il rullante torna il suo"}],
    ], orecchio="come suona il rullo")
    _fine(pr, t0 + int(9 * BAR) + 200)


@prova("m37b", "0.37 e 0.42: le frasi da 4, RISER, FILL")
def p_m37b(pr):
    s = pr.s
    t = _band_mosse(pr, 300, 4, gira=pr.fa("0.42/2"))
    pr.riga("0.42/2", "Progetto nuovo e BAND: TECHNO BAND #1: 10 TRACKS; la pagina MOVES, K2 due scatti giu': PHRASE: BARS 4", [
        ["msg", {"sonda": "band", "ha": "TECHNO BAND #1: 10 TRACKS", "dico": "la scritta della BAND"}],
        ["msg", {"sonda": "frase", "ha": "PHRASE: BARS 4", "dico": "la scritta della frase"}]])
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    snare, hat, perc, kick, bass = 2, 3, 4, 1, 6
    # the first phrase as written; the second with a FILL; the third with a RISER
    if pr.fa("0.37/8"):
        s.tap_key(t0 + int(4 * BAR) + 300, S.bk(MOSSA["FILL"]))
    if pr.fa("0.37/6"):
        s.tap_key(t0 + int(8 * BAR) + 300, S.bk(MOSSA["RISER"]))
    t = pr.sonda(t0 + int(10 * BAR) + 300, "rullo")
    pr.riga("0.37/8", "FILL sulla band: rullante, charleston e percussioni piu' fitti nell'ultima battuta della frase, cassa e "
            "basso uguali", [
        ["piu", {"traccia": snare, "a": W("via", 7, 1, dopo=True), "b": W("via", 3, 1, dopo=True), "dico": "il rullante piu' fitto"}],
        ["piu", {"traccia": hat, "a": W("via", 7, 1, dopo=True), "b": W("via", 3, 1, dopo=True), "dico": "il charleston piu' fitto"}],
        ["piu", {"traccia": perc, "a": W("via", 7, 1, dopo=True), "b": W("via", 3, 1, dopo=True), "dico": "le percussioni piu' fitte"}],
        ["stesso", {"traccia": kick, "a": W("via", 7, 1, dopo=True), "b": W("via", 3, 1, dopo=True), "dico": "la cassa uguale"}],
        ["stesso", {"traccia": bass, "a": W("via", 7, 1, dopo=True), "b": W("via", 3, 1, dopo=True), "dico": "il basso uguale"}]],
        orecchio="come suona il fill")
    pr.riga("0.37/6", "RISER in una frase da 4: rulla nelle battute 3 e 4", [
        ["msg", {"sonda": "rullo", "ha": "RISER: T2 ROLLS, ENERGY UP", "dico": "la scritta del RISER"}],
        ["per_battuta", {"traccia": snare, "win": W("via", 10, 2, dopo=True), "conti": [["==", 8], ["==", 20]], "dico": "il rullo nelle battute 3 e 4"}],
        ["passi", {"traccia": kick, "win": W("via", 11, 1, dopo=True), "passi": [0, 4], "dico": "la cassa zitta nell'ultima mezza battuta"}]])
    _fine(pr, t0 + int(12 * BAR) + 400)


def _remote(pr, t):
    """SAVE + K2 a click up: the REMOTE on 14 and the pages on 13 (the tablet's taps on the journey's tracks)"""
    s = pr.s
    s.press(t, S.SAVE); s.enc(t + 30, S.K2, 1); s.release(t + 100, S.SAVE)
    return t + 160


def _tap(pr, t, track):
    """the tablet's tap on a track of the journey (CC track on channel 13): on an empty track, the genre's proposal"""
    pr.s.raw(t, "midi 0xBC %d 127" % track)
    return t + 80


def _dentro(pr, t, tracks):
    """tracks of the empty set IN at once, stopped: each queued from the tablet (the genre's proposal is made), then the
    the MOVES page's ADESSO (black 11)"""
    for tr in tracks:
        pr.s.raw(t, "midi 0xBC 32 %d" % (8 * (tr - 1))); t += 60
        pr.s.tap_key(t, S.bk(MOSSA["ADESSO"])); t += 100
    return t


@prova("m37c", "0.37: THIN, poi DROP, con una proposta che aspetta")
def p_m37c(pr):
    s = pr.s
    t = _remote(pr, 300)
    t = E._mosse(s, t)
    s.enc(t, S.K2, -2); t += 100                     # phrases of 4 bars
    t = _dentro(pr, t, (1, 2, 3, 6))                 # the kick, the snare, the hat, the bass
    t = _tap(pr, t, 7)                               # T7: a proposal, which waits
    t = pr.sonda(t + 40, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    s.tap_key(t0 + 300, S.bk(MOSSA["THIN"]))
    t = pr.sonda(t0 + int(4 * BAR) + 300, "thin")
    if pr.fa("0.37/7"):
        s.tap_key(t0 + int(4 * BAR) + 500, S.bk(MOSSA["DROP"]))
    t = pr.sonda(t0 + int(8 * BAR) + 300, "drop")
    pr.riga("0.37/7", "THIN, poi alla frase dopo DROP: stacco nell'ultima mezza battuta, poi rientrano le due tracce, DROP: 2 "
            "TRACKS BACK, ENERGY 85; una proposta che aspetta resta fuori", [
        ["msg", {"sonda": "via", "ha": "T7", "dico": "la proposta sulla traccia 7 e' pronta"}],
        ["campo", {"sonda": "thin", "campo": "mute", "bit": True, "op": "==", "v": 2, "dico": "dopo THIN due tracce fuori"}],
        ["msg", {"sonda": "drop", "ha": "DROP: 2 TRACKS BACK, ENERGY 85", "dico": "la scritta del DROP"}],
        ["campo", {"sonda": "drop", "campo": "en", "op": "==", "v": 85, "dico": "l'energia a 85"}],
        ["campo", {"sonda": "drop", "campo": "mute", "bit": True, "op": "==", "v": 0, "dico": "le due tracce rientrate"}],
        ["passi", {"traccia": 1, "win": W("via", 7, 1, dopo=True), "passi": [0, 4], "dico": "lo stacco: la cassa zitta nell'ultima mezza battuta"}],
        ["suonano", {"win": W("via", 8, 2, dopo=True), "tracce": [1, 2, 3, 6], "tacciono": [7], "sonda": "drop",
                     "dico": "dopo il DROP suonano le quattro tracce, la proposta no"}],
        ["campo", {"sonda": "drop", "chi": "T7", "campo": "pon", "parte": 1, "op": ">", "v": 0, "dico": "la proposta e' ancora li', nel suo pattern"}]])
    _fine(pr, t0 + int(10 * BAR) + 300)


# ---- 0.35 THEORY: four knobs that bend what plays (GLO 5; the set's TECHNO band: T1 kick, T2 clap, T3 hat, T4 percussion,
# T5 open hat, T6 bass, T7 rumble, T9 stab, T10 pad, T12 ride; its patterns are phrases of two bars)
KICK, CLAP, HAT, PERC, OHAT, BASS, RUMBLE, STAB, PAD, RIDE = 1, 2, 3, 4, 5, 6, 7, 9, 10, 12


def _band_play(pr, t):
    """BAND, a look, PLAY -> (the time of PLAY, the time after)"""
    s = pr.s
    t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = pr.sonda(t + 30, "via")
    s.tap_btn(t + 20, S.PLAY)
    return t + 20, t + 100


def _glo5(pr, t, encs, sel=False):
    """GLO held, its page 5 (THEORY), the knobs"""
    return S.pg(pr.s, int(t), S.GLO, 4, encs, sel=sel)


@prova("th35a", "0.35: THEORY, DENSITY giu', su e al centro su una band TECHNO che suona")
def p_th35a(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    if pr.fa("0.35/1"):
        _glo5(pr, t0 + 2 * BAR + 200, [(S.K1, -25)])
    pr.sonda(t0 + 2 * BAR + 700, "giu")
    if pr.fa("0.35/1"):
        _glo5(pr, t0 + 8 * BAR + 200, [(S.K1, 50)])
    pr.sonda(t0 + 8 * BAR + 700, "su")
    if pr.fa("0.35/1"):
        _glo5(pr, t0 + 14 * BAR + 200, [(S.K1, -25)])
    pr.sonda(t0 + 14 * BAR + 700, "centro")
    pr.riga("0.35/1", "Una band TECHNO che suona, GLO 5: K1 DENSITY a -50 e a +50: piu' vuoto, piu' pieno, uguale a ogni giro; "
            "a -50 il clap tiene i suoi due colpi; al centro: come scritto", [
        ["msg", {"sonda": "giu", "ha": "DENSITY -50", "dico": "la scritta di DENSITY -50"}],
        ["piu", {"traccia": HAT, "a": v(4), "b": v(0), "op": "<", "dico": "a -50 il charleston piu' vuoto"}],
        ["piu", {"traccia": RIDE, "a": v(4), "b": v(0), "op": "<", "dico": "a -50 il ride piu' vuoto"}],
        ["stesso", {"traccia": KICK, "a": v(4), "b": v(0), "dico": "a -50 la cassa come scritta"}],
        ["passi", {"traccia": CLAP, "win": v(4, 1), "passi": [4, 12], "dico": "a -50 il clap tiene i suoi due colpi"}],
        ["stesso", {"traccia": HAT, "a": v(4), "b": v(6), "dico": "a -50 uguale a ogni giro"}],
        ["msg", {"sonda": "su", "ha": "DENSITY +50", "dico": "la scritta di DENSITY +50"}],
        ["piu", {"traccia": HAT, "a": v(10), "b": v(0), "op": ">", "dico": "a +50 il charleston piu' pieno"}],
        ["stesso", {"traccia": HAT, "a": v(10), "b": v(12), "dico": "a +50 uguale a ogni giro"}],
        ["campo", {"sonda": "centro", "campo": "tld", "op": "==", "v": 50, "dico": "DENSITY al centro"}],
        ["stesso", {"traccia": HAT, "a": v(16), "b": v(0), "dico": "al centro il charleston come scritto"}],
        ["stesso", {"traccia": PERC, "a": v(16), "b": v(0), "dico": "al centro le percussioni come scritte"}]],
        orecchio="se piu' vuoto e piu' pieno suonano bene")
    _fine(pr, t0 + 18 * BAR + 300)


@prova("th35d", "0.35: THEORY solo sulla batteria")
def p_th35d(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    if pr.fa("0.35/5"):
        _glo5(pr, t0 + 2 * BAR + 100, [(S.E_ALG, 1)])
    pr.sonda(t0 + 2 * BAR + 500, "drums")
    _glo5(pr, t0 + 2 * BAR + 700, [(S.K1, -25)])
    pr.sonda(t0 + 2 * BAR + 1300, "giu")
    pr.riga("0.35/5", "GLO 5, ALG su DRUMS: le manopole lavorano solo sulla batteria (THEORY ACTS ON: DRUMS)", [
        ["msg", {"sonda": "drums", "ha": "THEORY ACTS ON: DRUMS", "dico": "la scritta"}],
        ["campo", {"sonda": "giu", "campo": "tld", "op": "==", "v": 0, "dico": "DENSITY a -50"}],
        ["piu", {"traccia": RIDE, "a": v(4), "b": v(0), "op": "<", "dico": "la batteria piu' vuota (il ride)"}],
        ["stesso", {"traccia": BASS, "a": v(4), "b": v(0), "dico": "il basso come scritto"}],
        ["stesso", {"traccia": RUMBLE, "a": v(4), "b": v(0), "dico": "il rumble come scritto"}],
        ["stesso", {"traccia": STAB, "a": v(4), "b": v(0), "dico": "lo stab come scritto"}]])
    _fine(pr, t0 + 6 * BAR + 300)


@prova("th35e", "0.35: THEORY, WRITE LIVE scrive quello che DENSITY suona")
def p_th35e(pr):
    s = pr.s
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    _glo5(pr, t0 + 2 * BAR + 100, [(S.K1, 15)])                    # DENSITY +30
    s.tap_key(int(t0 + 2 * BAR + 500), S.bk(2))                    # the hat's track
    pr.sonda(t0 + 4 * BAR + 100, "prima")
    if pr.fa("0.35/6"):
        S.tl_seqkey(s, int(t0 + 4 * BAR + 200), S.wk(6))       # WRITE LIVE (SEQ + white 7)
    pr.sonda(t0 + 4 * BAR + 600, "scritto")
    pr.riga("0.35/6", "DENSITY a +30, poi WRITE LIVE: LIVE WRITTEN TO ... DENSITY BACK TO 0, e il pattern resta pieno", [
        ["campo", {"sonda": "prima", "campo": "tld", "op": "==", "v": 80, "dico": "DENSITY a +30"}],
        ["msg", {"sonda": "scritto", "re": "^LIVE WRITTEN TO .*DENSITY BACK TO 0$", "dico": "la scritta di WRITE LIVE"}],
        ["campo", {"sonda": "scritto", "campo": "tld", "op": "==", "v": 50, "dico": "DENSITY tornata a 0"}],
        ["cambia", {"prima": "prima", "dopo": "scritto", "chi": "T3", "campo": "steps#", "come": "diverso", "dico": "il pattern del charleston e' stato scritto"}],
        ["piu", {"traccia": HAT, "a": v(6), "b": v(0), "op": ">", "dico": "con DENSITY a 0 il charleston resta pieno"}],
        ["stesso", {"traccia": HAT, "a": v(6), "b": v(8), "dico": "e uguale a ogni giro"}]])
    _fine(pr, t0 + 10 * BAR + 300)


@prova("th35b", "0.35: THEORY, LISTEN in una band DUB")
def p_th35b(pr):
    s = pr.s
    t = E._genre(s, 300, 11)                         # SEQ + PRESETS eleven clicks from TECHNO: DUB
    t0, t = _band_play(pr, t + 60)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    if pr.fa("0.35/2"):
        _glo5(pr, t0 + 2 * BAR + 200, [(S.K2, 50)])
    t = pr.sonda(t0 + 2 * BAR + 800, "listen")
    pr.riga("0.35/2", "K2 LISTEN a 100 in una band DUB: dove suona la cassa le altre parti le lasciano il posto e le rispondono "
            "dopo, piano", [
        ["msg", {"sonda": "band", "ha": "DUB BAND #1: 11 TRACKS", "dico": "la band DUB"}],
        ["msg", {"sonda": "listen", "ha": "LISTEN 100", "dico": "la scritta di LISTEN 100"}],
        ["passi", {"traccia": KICK, "win": v(4), "passi": [8, 24, 30], "frase": True, "dico": "la cassa del dub, com'e' scritta"}],
        ["passi", {"traccia": OHAT, "win": v(4), "passi": [10, 26], "come": "almeno", "frase": True,
                   "dico": "l'hat aperto risponde alla cassa un ottavo dopo"}],
        ["passi", {"traccia": OHAT, "win": v(4), "passi": [30], "come": "nessuno", "frase": True, "dico": "l'hat aperto lascia il posto alla cassa"}],
        ["passi", {"traccia": HAT, "win": v(4), "passi": [9, 25], "come": "almeno", "frase": True, "dico": "il charleston risponde subito dopo la cassa"}],
        ["vel", {"traccia": OHAT, "win": v(4), "di": "min", "op": "<=", "v": 80, "dico": "le risposte sono piano"}],
        ["vel", {"traccia": OHAT, "win": v(0), "di": "min", "op": ">=", "v": 95, "dico": "prima di LISTEN l'hat aperto era tutto forte"}],
        ["stesso", {"traccia": OHAT, "a": v(4), "b": v(6), "dico": "uguale a ogni giro"}]],
        orecchio="se le risposte stanno bene nel groove")
    _fine(pr, t0 + 8 * BAR + 300)


@prova("th35c", "0.35: THEORY, MUTATE su una band TECHNO")
def p_th35c(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    go = pr.fa("0.35/3")
    if go:
        _glo5(pr, t0 + 2 * BAR + 200, [(S.K3, 30)])
    pr.sonda(t0 + 2 * BAR + 800, "m60")
    pr.sonda(t0 + 9 * BAR + 600, "deriva")
    if go:
        _glo5(pr, t0 + 10 * BAR + 200, [(S.K3, -30)])
    pr.sonda(t0 + 10 * BAR + 800, "m0")
    pr.sonda(t0 + 11 * BAR + 600, "torna")
    if go:
        _glo5(pr, t0 + 14 * BAR + 200, [(S.K3, 30)])
    pr.sonda(t0 + 19 * BAR + 600, "deriva2")
    if go:
        _glo5(pr, t0 + 20 * BAR + 200, [(S.K3, 1)], sel=True)
    pr.sonda(t0 + 20 * BAR + 800, "subito")
    pr.riga("0.35/3", "K3 MUTATE a 60 per qualche battuta, poi a 0: le parti tornano a casa un cambio alla volta; SEL + K3: tornano "
            "subito (MUTATE: THE PARTS AS WRITTEN AGAIN); il clap sul battere, la cassa e l'accordo dello stab restano", [
        ["msg", {"sonda": "m60", "ha": "MUTATE 60", "dico": "la scritta di MUTATE 60"}],
        ["campo", {"sonda": "deriva", "campo": "tlmut", "op": ">=", "v": 3, "dico": "dopo sette battute le parti sono cambiate in piu' punti"}],
        ["passi", {"traccia": CLAP, "win": v(3, 7), "passi": [4, 12], "come": "almeno", "ogni_battuta": True, "dico": "il clap resta sul battere"}],
        ["passi", {"traccia": KICK, "win": v(3, 7), "passi": [0, 4, 8, 12], "come": "almeno", "ogni_battuta": True, "dico": "la cassa tiene i suoi quattro"}],
        ["altezze", {"traccia": STAB, "a": v(4, 6), "b": v(0, 2), "dico": "lo stab non cambia accordo"}],
        ["msg", {"sonda": "m0", "ha": "MUTATE 0", "dico": "la scritta di MUTATE 0"}],
        ["cambia", {"prima": "deriva", "dopo": "torna", "campo": "tlmut", "op": "<", "dico": "a 0 i cambi tornano indietro un po' alla volta"}],
        ["campo", {"sonda": "torna", "campo": "tlmut", "op": ">", "v": 0, "dico": "... non tutti insieme"}],
        ["campo", {"sonda": "deriva2", "campo": "tlmut", "op": ">=", "v": 2, "dico": "di nuovo a 60 le parti cambiano"}],
        ["msg", {"sonda": "subito", "ha": "MUTATE: THE PARTS AS WRITTEN AGAIN", "dico": "la scritta di SEL + K3"}],
        ["campo", {"sonda": "subito", "campo": "tlmut", "op": "==", "v": 0, "dico": "con SEL + K3 tornano subito"}]],
        orecchio="se la deriva suona da musicista")
    _fine(pr, t0 + 22 * BAR + 300)


@prova("th35f", "0.35: THEORY, TENSION su una band TECHNO")
def p_th35f(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    go = pr.fa("0.35/4")
    if go:
        _glo5(pr, t0 + 2 * BAR + 200, [(S.K4, 15)])
    pr.sonda(t0 + 2 * BAR + 800, "su")
    if go:
        _glo5(pr, t0 + 8 * BAR + 200, [(S.K4, -40)])
    pr.sonda(t0 + 8 * BAR + 800, "giu")
    pr.riga("0.35/4", "K4 TENSION a +30: lo stab prende la settima, il basso tiene la nota con cui comincia ogni battuta; a -50: "
            "piu' consonante", [
        ["msg", {"sonda": "su", "ha": "TENSION +30", "dico": "la scritta di TENSION +30"}],
        ["altezze", {"traccia": STAB, "a": v(4), "ha": [60, 63, 67, 70], "dico": "lo stab ha la settima"}],
        ["altezze", {"traccia": STAB, "a": v(0), "non_ha": [70], "dico": "prima non l'aveva"}],
        ["prima_nota", {"traccia": BASS, "a": v(4), "b": v(0), "dico": "il basso comincia ogni battuta con la sua nota"}],
        ["stesso", {"traccia": BASS, "a": v(4), "b": v(0), "come": "diverso", "dico": "il basso si muove verso la battuta dopo"}],
        ["msg", {"sonda": "giu", "ha": "TENSION -50", "dico": "la scritta di TENSION -50"}],
        ["altezze", {"traccia": PAD, "a": v(10), "non_ha": [70], "dico": "a -50 il pad perde la settima"}],
        ["altezze", {"traccia": PAD, "a": v(0), "ha": [70], "dico": "che prima aveva"}],
        ["altezze", {"traccia": STAB, "a": v(10), "non_ha": [70], "dico": "a -50 lo stab e' una triade"}]],
        orecchio="se la tensione suona bene")
    _fine(pr, t0 + 14 * BAR + 300)


# ---- 0.36: the pattern a track WRITES is not the one it plays (SEL + PRESETS). On the test's own blank project: one
# track of 16 steps, its P1 with four steps - the loop is a bar
STEP = S.STEP_MS


def _sel_pre(pr, t, d):
    """SEL + PRESETS: the pattern the selected track writes, d patterns on"""
    s = pr.s
    s.press(t, S.SEL); s.enc(t + 30, S.E_PRE, d); s.release(t + 80, S.SEL)
    return t + 120


def _seq_key(pr, t, key, hold=40):
    """SEQ + a key: a tool, a dice, BEAT (white 10)"""
    s = pr.s
    s.press(t, S.SEQ); s.tap_key(t + 30, key, hold=hold); s.release(t + 70 + hold, S.SEQ)
    return t + 190 + hold


def _home_black(pr, t, n):
    """HOME + a black key: pattern n of the selected track (while it plays: at the QUANTISE)"""
    s = pr.s
    s.press(t, S.HOME); s.tap_key(t + 30, S.bk(n - 1)); s.release(t + 100, S.HOME)
    return t + 150


@prova("w36a", "0.36: scrivere un pattern mentre un altro suona, lanciarlo, tornare a scrivere quello che suona", progetto=None)
def p_w36a(pr):
    s = pr.s
    t = s.steps(300, [0, 4, 8, 12])                  # P1: steps 1 5 9 13
    t = pr.sonda(t + 40, "via")
    t0 = t + 20
    s.tap_btn(t0, S.PLAY)
    v = lambda i, n=1: W("via", i, n, dopo=True)
    t = t0 + int(2.5 * STEP)
    if pr.fa("0.36/1"):
        _sel_pre(pr, t, 4)                           # P5 written, P1 plays
    t = pr.sonda(t + 140, "w5")
    t = s.steps(t + 20, [2, 6, 10])                  # three steps: into P5
    t = pr.sonda(t + 20, "scritti")
    pr.riga("0.36/1", "La traccia 1 suona il P1; SEL + PRESETS fino al P5 (T1 WRITES P5, P1 PLAYS); scrivi dei passi: non si sentono", [
        ["msg", {"sonda": "w5", "ha": "T1 WRITES P5, P1 PLAYS", "dico": "la scritta"}],
        ["campo", {"sonda": "w5", "chi": "T1", "campo": "wp", "op": "==", "v": 5, "dico": "la traccia scrive il P5"}],
        ["campo", {"sonda": "scritti", "chi": "T1", "campo": "pon", "parte": 4, "op": "==", "v": 3, "dico": "i tre passi sono nel P5"}],
        ["campo", {"sonda": "scritti", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 4, "dico": "il P1 e' com'era"}],
        ["passi", {"traccia": 1, "win": v(1, 3), "passi": [0, 4, 8, 12], "ogni_battuta": True, "dico": "i passi scritti nel P5 non si sentono"}]])
    if pr.fa("0.36/6"):
        _sel_pre(pr, t + 20, -4)                     # back to the one that plays
    t = pr.sonda(t + 170, "suona")
    pr.riga("0.36/6", "SEL + PRESETS di nuovo fino al pattern che suona: torni a scriverlo", [
        ["msg", {"sonda": "suona", "ha": "T1 WRITES WHAT PLAYS: P1", "dico": "la scritta"}],
        ["campo", {"sonda": "suona", "chi": "T1", "campo": "wp", "op": "==", "v": 0, "dico": "la traccia scrive quello che suona"}]])
    t = _sel_pre(pr, t + 20, 4)                      # P5 again
    tl = t0 + int((3 * 16 + 4.5) * STEP)             # the fourth loop: HOME + black 5 - P5 at the QUANTISE (the loop's end)
    if pr.fa("0.36/5"):
        _home_black(pr, tl, 5)
    t = pr.sonda(tl + 170, "aspetta")
    t = pr.sonda(t0 + int((4 * 16 + 8) * STEP), "entrato")
    s.tap_key(t + 20, S.wk(14))                      # step 15: into P5, which plays now
    t = pr.sonda(t + 120, "scrive")
    pr.riga("0.36/5", "HOME + nero 5: il P5 parte alla QUANTISE, e da li' scrivi quello che suona", [
        ["campo", {"sonda": "aspetta", "chi": "T1", "campo": "pat", "op": "==", "v": 1, "dico": "fino alla QUANTISE suona ancora il P1"}],
        ["campo", {"sonda": "entrato", "chi": "T1", "campo": "pat", "op": "==", "v": 5, "dico": "poi suona il P5"}],
        ["campo", {"sonda": "entrato", "chi": "T1", "campo": "wp", "op": "==", "v": 0, "dico": "e la traccia scrive quello che suona"}],
        ["campo", {"sonda": "scrive", "chi": "T1", "campo": "pon", "parte": 4, "op": "==", "v": 4, "dico": "un passo nuovo va nel P5"}],
        ["passi", {"traccia": 1, "win": v(5, 2), "passi": [2, 6, 10, 14], "ogni_battuta": True, "dico": "si sentono i passi del P5"}]])
    _fine(pr, t0 + int(7 * 16 * STEP) + 200)


@prova("w36b", "0.36: REC, BEAT, un dado e DOUBLE su un pattern che non suona", progetto=None)
def p_w36b(pr):
    s = pr.s
    t = s.steps(300, [0, 4, 8, 12])
    t = pr.sonda(t + 40, "via")
    t0 = t + 20
    s.tap_btn(t0, S.PLAY)
    v = lambda i, n=1: W("via", i, n, dopo=True)
    t = _sel_pre(pr, t0 + 200, 1)                    # P2 written
    if pr.fa("0.36/2"):
        s.tap_btn(t, S.REC)                          # REC on
        tk = t0 + int((16 + 6) * STEP)               # the second loop, step 7: E4 played
        s.tap_key(tk, S.KEY_E4, hold=60)
        s.tap_btn(tk + 200, S.REC)                   # REC off
    t = pr.sonda(t0 + int((16 + 6) * STEP) + 400, "rec")
    pr.riga("0.36/2", "REC nel P2 mentre suona il P1: senti le note mentre le suoni, poi non suonano", [
        ["campo", {"sonda": "rec", "chi": "T1", "campo": "pon", "parte": 1, "op": "==", "v": 1, "dico": "la nota suonata e' nel P2"}],
        ["campo", {"sonda": "rec", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 4, "dico": "il P1 e' com'era"}],
        ["note", {"traccia": 1, "win": v(1), "nota": 64, "op": "==", "n": 1, "dico": "la nota si sente mentre la suoni"}],
        ["note", {"traccia": 1, "win": v(2, 4), "nota": 64, "op": "==", "n": 0, "dico": "poi non suona piu'"}]])
    tt = t0 + int((3 * 16 + 2) * STEP)
    if pr.fa("0.36/4"):
        _seq_key(pr, tt, S.wk(13))                   # SEQ + white 14: DOUBLE, on the P2 that does not play
    t = pr.sonda(tt + 260, "double")
    pr.riga("0.36/4", "DOUBLE su un pattern che non suona: rifiutato, con il messaggio", [
        ["msg", {"sonda": "double", "ha": "DOUBLE: NOT ON A PATTERN THAT DOES NOT PLAY", "dico": "la scritta"}],
        ["campo", {"sonda": "double", "chi": "T1", "campo": "len", "op": "==", "v": 16, "dico": "la traccia non si allunga"}],
        ["campo", {"sonda": "double", "chi": "T1", "campo": "pon", "parte": 1, "op": "==", "v": 1, "dico": "il P2 e' com'era"}]])
    t = _sel_pre(pr, t + 20, 1)                      # P3 written
    t = pr.sonda(t + 20, "prima")
    if pr.fa("0.36/3"):
        t = _seq_key(pr, t + 20, S.wk(9))            # BEAT: into P3
    t = pr.sonda(t + 40, "beat")
    t = _sel_pre(pr, t + 20, 1)                      # P4 written
    if pr.fa("0.36/3"):
        t = _seq_key(pr, t + 20, S.bk(0))            # SEQ + black 1: a dice, into P4
        s.tap_btn(t, S.OCT_UP); t += 100             # kept
    t = pr.sonda(t + 60, "dado")
    pr.riga("0.36/3", "BEAT e un dado su un pattern che non suona: il P1 suona uguale, con lo stesso swing e lo stesso GROOVE", [
        ["campo", {"sonda": "beat", "chi": "T1", "campo": "pon", "parte": 2, "op": ">", "v": 0, "dico": "BEAT ha scritto il P3"}],
        ["campo", {"sonda": "dado", "chi": "T1", "campo": "pon", "parte": 3, "op": ">", "v": 0, "dico": "il dado ha scritto il P4"}],
        ["campo", {"sonda": "dado", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 4, "dico": "il P1 e' com'era"}],
        ["cambia", {"prima": "prima", "dopo": "dado", "chi": "T1", "campo": "sw", "come": "uguale", "dico": "lo swing della traccia non cambia"}],
        ["cambia", {"prima": "prima", "dopo": "dado", "chi": "T1", "campo": "gv", "come": "uguale", "dico": "il GROOVE della traccia non cambia"}],
        ["passi", {"traccia": 1, "win": v(4, 3), "passi": [0, 4, 8, 12], "ogni_battuta": True, "nota": 60, "dico": "il P1 suona uguale"}]])
    _fine(pr, t0 + int(7 * 16 * STEP) + 200)


# ---- 0.41: what is loaded where the track does not play is not heard until it plays (the set's TECHNO band, whose
# patterns are phrases of two bars: a loop is two bars)
def _genre(pr, t, n):
    """SEQ + PRESETS n clicks: the genre on the knob (nothing loaded)"""
    s = pr.s
    s.press(t, S.SEQ); t += 30
    for _ in range(abs(n)):
        s.enc(t, S.E_PRE, 1 if n > 0 else -1); t += 40
    s.release(t, S.SEQ)
    return t + 60


def _beat(pr, t):
    """BEAT: SEQ + white 10 - the knob's part of the knob's genre onto the selected track"""
    return _seq_key(pr, t, S.wk(9))


def _traccia(pr, t, d):
    """SELECT: the selected track, d tracks on"""
    pr.s.enc(t, S.E_SEL, d)
    return t + 60


@prova("w41a", "0.41: il charleston DUB e il basso UK GARAGE caricati dove la traccia non suona")
def p_w41a(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    t = int(t0 + 2 * BAR + 3 * STEP)
    t = _traccia(pr, t, 2)                           # track 3: the hat
    if pr.fa("0.41.0/3"):
        _sel_pre(pr, t, 4)                           # it writes P5, P1 plays
    t = pr.sonda(t + 140, "w5")
    t = _genre(pr, t + 20, 11)                       # DUB
    if pr.fa("0.41.0/1"):
        _beat(pr, t)
    t = pr.sonda(t + 260, "hat")
    t = _traccia(pr, t + 20, 3)                      # track 6: the bass
    if pr.fa("0.41.0/3"):
        _sel_pre(pr, t, 4)
    t = _genre(pr, t + 140, -7)                      # UK GARAGE
    if pr.fa("0.41.0/2"):
        _beat(pr, t)
    t = pr.sonda(t + 260, "basso")
    t = pr.sonda(int(t0 + 6 * BAR + 2 * STEP), "aspettano")
    t = _home_black(pr, int(t0 + 6 * BAR + 4 * STEP), 5)      # the bass's P5, at its loop's end
    t = _traccia(pr, t, -3)
    t = _home_black(pr, t, 5)                        # the hat's
    t = pr.sonda(int(t0 + 8 * BAR + 4 * STEP), "entrati")
    pr.riga("0.41.0/1", "Una BAND di TECHNO che suona; traccia 3: SEL + PRESETS quattro scatti (T3 WRITES P5, P1 PLAYS), DUB, SEQ + "
            "bianco 10 (DUB HAT #1 > P5): il charleston non cambia, nemmeno negli accenti; poi HOME + nero 5: alla fine del giro "
            "entra il charleston DUB, con il suo swing e il suo GROOVE", [
        ["msg", {"sonda": "w5", "ha": "T3 WRITES P5, P1 PLAYS", "dico": "la scritta di SEL + PRESETS"}],
        ["msg", {"sonda": "hat", "ha": "DUB HAT #1 > P5", "dico": "la scritta di BEAT"}],
        ["campo", {"sonda": "aspettano", "chi": "T3", "campo": "hw", "op": "==", "v": "10", "dico": "il P5 del charleston aspetta"}],
        ["stesso", {"traccia": HAT, "a": v(4), "b": v(0), "vel": True, "dico": "il charleston che senti non cambia, nemmeno negli accenti"}],
        ["campo", {"sonda": "entrati", "chi": "T3", "campo": "pat", "op": "==", "v": 5, "dico": "alla fine del giro suona il P5"}],
        ["campo", {"sonda": "entrati", "chi": "T3", "campo": "sw", "op": "==", "v": 54, "dico": "con lo swing del DUB"}],
        ["campo", {"sonda": "entrati", "chi": "T3", "campo": "gv", "op": "==", "v": "8/40", "dico": "e il suo GROOVE"}],
        ["campo", {"sonda": "entrati", "chi": "T3", "campo": "hw", "op": "==", "v": "00", "dico": "niente aspetta piu'"}],
        ["stesso", {"traccia": HAT, "a": v(8), "b": v(0), "come": "diverso", "dico": "e si sente il charleston DUB"}]],
        orecchio="come entra il charleston DUB")
    pr.riga("0.41.0/2", "Traccia 6 (il basso), lo stesso con UK GARAGE: finche' il P5 non entra il basso non swinga; quando entra, si'", [
        ["msg", {"sonda": "basso", "ha": "UK GARAGE BASS #1 > P5", "dico": "la scritta di BEAT"}],
        ["campo", {"sonda": "aspettano", "chi": "T6", "campo": "sw", "op": "==", "v": 50, "dico": "finche' aspetta, il basso non swinga"}],
        ["stesso", {"traccia": BASS, "a": v(4), "b": v(0), "vel": True, "dico": "e suona com'era"}],
        ["campo", {"sonda": "entrati", "chi": "T6", "campo": "pat", "op": "==", "v": 5, "dico": "alla fine del giro suona il P5"}],
        ["campo", {"sonda": "entrati", "chi": "T6", "campo": "sw", "op": "==", "v": 63, "dico": "e swinga"}]])
    pr.riga("0.41.0/3", "Prima di lanciare: lo swing e il GROOVE delle due tracce sono quelli di prima", [
        ["cambia", {"prima": "band", "dopo": "aspettano", "chi": ["T3", "T6"], "campo": "sw", "come": "uguale", "dico": "lo swing di prima"}],
        ["cambia", {"prima": "band", "dopo": "aspettano", "chi": ["T3", "T6"], "campo": "gv", "come": "uguale", "dico": "il GROOVE di prima"}],
        ["cambia", {"prima": "band", "dopo": "aspettano", "chi": ["T3", "T6"], "campo": "src", "come": "uguale", "dico": "la traccia e' ancora quella di TECHNO"}]])
    _fine(pr, t0 + 10 * BAR + 300)


@prova("w41b", "0.41: un KIT con due tracce che scrivono altrove")
def p_w41b(pr):
    s = pr.s
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    t = int(t0 + 2 * BAR + 3 * STEP)
    t = _traccia(pr, t, 2)                           # track 3: the hat
    t = _sel_pre(pr, t, 4)
    t = _traccia(pr, t, 1)                           # track 4: the percussion
    t = _sel_pre(pr, t, 4)
    t = _genre(pr, t + 20, 11)                       # DUB
    s.press(t, S.SEQ); s.enc(t + 30, S.E_SEL, 20); s.enc(t + 70, S.E_SEL, -3); s.release(t + 120, S.SEQ); t += 180   # SEQ + SELECT: KIT
    t = pr.sonda(t, "kit")
    if pr.fa("0.41.0/4"):
        _beat(pr, t + 20)
    t = pr.sonda(t + 280, "caricato")
    t = pr.sonda(int(t0 + 6 * BAR + 2 * STEP), "aspettano")
    t = _home_black(pr, int(t0 + 6 * BAR + 4 * STEP), 5)      # the percussion's P5
    t = _traccia(pr, t, -1)
    t = _home_black(pr, t, 5)                        # the hat's
    t = pr.sonda(int(t0 + 8 * BAR + 4 * STEP), "entrati")
    pr.riga("0.41.0/4", "KIT con due tracce che scrivono altrove (3 e 4 sul P5), DUB, SEQ + SELECT fino a KIT, SEQ + bianco 10: DUB "
            "KIT #1: 6 TRACKS, 2 WAIT; le altre batterie cambiano subito, il charleston e la perc che senti no, finche' non "
            "lanci i loro P5", [
        ["msg", {"sonda": "kit", "ha": "BEAT KIT", "dico": "SEQ + SELECT e' su KIT"}],
        ["msg", {"sonda": "caricato", "ha": "DUB KIT #1: 6 TRACKS, 2 WAIT", "dico": "la scritta del KIT"}],
        ["passi", {"traccia": KICK, "win": v(4), "passi": [8, 24, 30], "frase": True, "dico": "la cassa cambia subito: quella del DUB"}],
        ["stesso", {"traccia": HAT, "a": v(4), "b": v(0), "vel": True, "dico": "il charleston che senti non cambia"}],
        ["stesso", {"traccia": PERC, "a": v(4), "b": v(0), "vel": True, "dico": "la perc che senti non cambia"}],
        ["campo", {"sonda": "aspettano", "chi": "T3", "campo": "hw", "op": "==", "v": "10", "dico": "il P5 del charleston aspetta"}],
        ["campo", {"sonda": "aspettano", "chi": "T4", "campo": "hw", "op": "==", "v": "10", "dico": "il P5 della perc aspetta"}],
        ["campo", {"sonda": "entrati", "chi": "T3", "campo": "pat", "op": "==", "v": 5, "dico": "lanciato, il P5 del charleston suona"}],
        ["campo", {"sonda": "entrati", "chi": "T4", "campo": "pat", "op": "==", "v": 5, "dico": "e quello della perc"}],
        ["stesso", {"tracce": [HAT, PERC], "a": v(8), "b": v(0), "come": "diverso", "dico": "e adesso si sentono quelli del DUB"}]])
    _fine(pr, t0 + 10 * BAR + 300)


@prova("w41c", "0.41: un caricamento dove la traccia non suona, tolto con UNDO prima di lanciarlo")
def p_w41c(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    t = int(t0 + 2 * BAR + 3 * STEP)
    t = _traccia(pr, t, 5)                           # track 6: the bass
    t = _sel_pre(pr, t, 4)                           # it writes P5
    t = _genre(pr, t + 20, 4)                        # another genre (UK GARAGE: its bass swings)
    t = _beat(pr, t)
    t = pr.sonda(t + 40, "caricato")
    if pr.fa("0.41.0/5"):
        t = _seq_key(pr, t + 20, S.wk(7))            # UNDO (SEQ + white 8)
    t = pr.sonda(t + 60, "undo")
    t = _home_black(pr, int(t0 + 4 * BAR + 4 * STEP), 5)
    t = pr.sonda(int(t0 + 6 * BAR + 4 * STEP), "entrato")
    pr.riga("0.41.0/5", "SEL + PRESETS su P5 di un'altra traccia, BEAT, poi UNDO (SEQ + bianco 8) e HOME + nero 5: entra un pattern "
            "vuoto e la traccia resta com'era", [
        ["campo", {"sonda": "caricato", "chi": "T6", "campo": "hw", "op": "==", "v": "10", "dico": "il pattern caricato aspetta nel P5"}],
        ["campo", {"sonda": "undo", "chi": "T6", "campo": "hw", "op": "==", "v": "00", "dico": "dopo UNDO non aspetta piu' niente"}],
        ["campo", {"sonda": "undo", "chi": "T6", "campo": "pon", "parte": 4, "op": "==", "v": 0, "dico": "il P5 e' vuoto"}],
        ["campo", {"sonda": "entrato", "chi": "T6", "campo": "pat", "op": "==", "v": 5, "dico": "lanciato, il P5 suona"}],
        ["cambia", {"prima": "band", "dopo": "entrato", "chi": "T6", "campo": "sw", "come": "uguale", "dico": "lo swing della traccia e' com'era"}],
        ["cambia", {"prima": "band", "dopo": "entrato", "chi": "T6", "campo": "src", "come": "uguale", "dico": "e la traccia e' ancora quella di prima"}],
        ["note", {"traccia": BASS, "win": v(6), "op": "==", "n": 0, "dico": "il pattern vuoto: il basso tace"}]])
    _fine(pr, t0 + 8 * BAR + 300)


# ---- 0.40: PROG is gone; a pattern has its own genre; the harmony waits for what is heard
@prova("w40a", "0.40: PROG non c'e' piu'; gli accordi e il basso seguono la progressione")
def p_w40a(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = _traccia(pr, t + 20, 8)                      # track 9: the chords
    t = pr.sonda(t + 20, "prima")
    if pr.fa("0.40/1"):
        t = _seq_key(pr, t + 20, S.wk(10))           # SEQ + white 11: where PROG was
    t = pr.sonda(t + 40, "prog")
    pr.riga("0.40/1", "SEQ + bianco 11: PROG IS GONE: BEAT A CHORD, e non cambia niente", [
        ["msg", {"sonda": "prog", "ha": "PROG IS GONE: BEAT A CHORD", "dico": "la scritta"}],
        ["cambia", {"prima": "prima", "dopo": "prog", "chi": ["T9", "T6", "T10"], "campo": "pats#", "come": "uguale", "dico": "nessun pattern cambiato"}],
        ["cambia", {"prima": "prima", "dopo": "prog", "campo": "hgenre", "come": "uguale", "dico": "l'armonia com'era"}],
        ["cambia", {"prima": "prima", "dopo": "prog", "campo": "hprog", "come": "uguale", "dico": "la progressione com'era"}]])
    if pr.fa("0.40/2"):
        t = S.pg(s, t + 20, S.ARP, 2, [(S.K2, 1)])   # ARP 3 K2: the genre's next progression (TECHNO: i-VI)
    t = pr.sonda(t + 40, "progr")
    t = _beat(pr, t + 20)                            # BEAT on the chords' track: the genre's chord part
    t = pr.sonda(t + 40, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=2: W("via", i, n, dopo=True)
    pr.riga("0.40/2", "Al posto di PROG: ARP 3 (l'armonia accesa, K2 la progressione); traccia 9, SEQ + bianco 10: gli accordi "
            "seguono la progressione, e il basso con loro", [
        ["campo", {"sonda": "progr", "campo": "harm", "op": "==", "v": 1, "dico": "l'armonia e' accesa"}],
        ["msg", {"sonda": "progr", "ha": "HARMONY TECHNO i-VI", "dico": "la progressione scelta"}],
        ["msg", {"sonda": "via", "ha": "TECHNO STAB #1", "dico": "BEAT ha caricato gli accordi"}],
        ["altezze", {"traccia": STAB, "a": v(0), "ha": [60, 63, 67], "non_ha": [56], "dico": "due battute sul primo accordo"}],
        ["altezze", {"traccia": STAB, "a": v(2), "ha": [56, 60, 63], "non_ha": [67], "dico": "poi due sul secondo"}],
        ["altezze", {"traccia": STAB, "a": v(4), "b": v(0), "dico": "e di nuovo il primo"}],
        ["altezze", {"traccia": BASS, "a": v(0), "ha": [36], "non_ha": [32], "dico": "il basso sul primo accordo"}],
        ["altezze", {"traccia": BASS, "a": v(2), "ha": [32], "non_ha": [39], "dico": "il basso segue il secondo"}]],
        orecchio="come suona la progressione")
    _fine(pr, t0 + 6 * BAR + 300)


@prova("w40b", "0.40: con DENSITY alzata, il charleston DUB caricato dove la traccia non suona")
def p_w40b(pr):
    t0, t = _band_play(pr, 300)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    _glo5(pr, t0 + 200, [(S.K1, 6)])                 # DENSITY +12
    t = int(t0 + 4 * BAR + 3 * STEP)
    t = _traccia(pr, t, 2)                           # track 3: the hat
    t = _sel_pre(pr, t, 4)                           # it writes P5
    t = _genre(pr, t + 20, 11)                       # DUB
    if pr.fa("0.40/3"):
        _beat(pr, t)
    t = pr.sonda(t + 260, "caricato")
    t = pr.sonda(int(t0 + 8 * BAR + 2 * STEP), "aspetta")
    t = _home_black(pr, int(t0 + 8 * BAR + 4 * STEP), 5)
    t = pr.sonda(int(t0 + 10 * BAR + 4 * STEP), "entrato")
    pr.riga("0.40/3", "Una band TECHNO che suona, DENSITY a +12; traccia 3: SEL + PRESETS quattro scatti, DUB, SEQ + bianco 10: il "
            "charleston che senti tiene gli stessi colpi; HOME + nero 5: alla fine del giro entra il charleston DUB, piegato con "
            "le regole del DUB", [
        ["campo", {"sonda": "caricato", "campo": "tld", "op": "==", "v": 62, "dico": "DENSITY a +12"}],
        ["msg", {"sonda": "caricato", "ha": "DUB HAT #1 > P5", "dico": "la scritta di BEAT"}],
        ["campo", {"sonda": "aspetta", "chi": "T3", "campo": "pg", "op": "==", "v": 0, "dico": "il pattern che suona e' ancora di TECHNO"}],
        ["stesso", {"traccia": HAT, "a": v(6), "b": v(2), "vel": True, "dico": "il charleston che senti tiene gli stessi colpi"}],
        ["campo", {"sonda": "entrato", "chi": "T3", "campo": "pat", "op": "==", "v": 5, "dico": "alla fine del giro suona il P5"}],
        ["campo", {"sonda": "entrato", "chi": "T3", "campo": "pg", "op": "==", "v": 11, "dico": "che e' un pattern DUB: THEORY lo piega con le regole del DUB"}],
        ["stesso", {"traccia": HAT, "a": v(10), "b": v(2), "come": "diverso", "dico": "e si sente il charleston DUB"}]])
    _fine(pr, t0 + 12 * BAR + 300)


@prova("w40c", "0.40: gli accordi DUB caricati dove la traccia non suona: l'armonia aspetta")
def p_w40c(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = _traccia(pr, t + 20, 8)                      # track 9: the chords
    t = pr.sonda(t + 20, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    t = int(t0 + 2 * BAR + 3 * STEP)
    t = _sel_pre(pr, t, 4)                           # P5 written, P1 plays
    t = _genre(pr, t + 20, 11)                       # DUB
    t = _beat(pr, t)
    t = pr.sonda(t + 40, "caricato")
    tl = int(t0 + 4 * BAR + 5 * STEP)
    if pr.fa("0.40/4"):
        _home_black(pr, tl, 5)
    t = pr.sonda(tl + 170, "chiesto")
    t = pr.sonda(int(t0 + 6 * BAR + 4 * STEP), "entrato")
    pr.riga("0.40/4", "Traccia 9 (gli accordi): SEL + PRESETS su P5, DUB, BEAT: il genere dell'armonia e' ancora TECHNO; HOME + nero "
            "5: quando il P5 entra diventa DUB", [
        ["msg", {"sonda": "caricato", "re": "^DUB .* > P5$", "dico": "gli accordi DUB sono nel P5"}],
        ["campo", {"sonda": "caricato", "campo": "hgenre", "op": "==", "v": 0, "dico": "l'armonia e' ancora di TECHNO"}],
        ["campo", {"sonda": "chiesto", "campo": "hgenre", "op": "==", "v": 0, "dico": "anche dopo HOME + nero 5, fino alla fine del giro"}],
        ["campo", {"sonda": "entrato", "chi": "T9", "campo": "pat", "op": "==", "v": 5, "dico": "il P5 suona"}],
        ["campo", {"sonda": "entrato", "campo": "hgenre", "op": "==", "v": 11, "dico": "e l'armonia e' del DUB"}]])
    _fine(pr, t0 + 8 * BAR + 300)


@prova("w40d", "0.40: gli accordi DUB caricati e tolti con UNDO prima di lanciarli")
def p_w40d(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = _traccia(pr, t + 20, 8)                      # track 9
    t = _sel_pre(pr, t, 4)                           # it writes P5
    t = _genre(pr, t + 20, 11)
    t = _beat(pr, t)                                 # DUB's chords there
    t = pr.sonda(t + 40, "caricato")
    if pr.fa("0.40/5"):
        t = _seq_key(pr, t + 20, S.wk(7))            # UNDO (SEQ + white 8)
    t = pr.sonda(t + 40, "undo")
    t = _home_black(pr, t + 20, 5)                   # P5 (stopped: at once)
    t = pr.sonda(t + 120, "lanciato")
    pr.riga("0.40/5", "Lo stesso, ma prima di lanciare fai UNDO (SEQ + bianco 8): l'armonia resta TECHNO", [
        ["campo", {"sonda": "caricato", "chi": "T9", "campo": "hw", "op": "==", "v": "10", "dico": "gli accordi DUB aspettano nel P5"}],
        ["campo", {"sonda": "undo", "chi": "T9", "campo": "hw", "op": "==", "v": "00", "dico": "dopo UNDO non aspetta piu' niente"}],
        ["campo", {"sonda": "lanciato", "chi": "T9", "campo": "pat", "op": "==", "v": 5, "dico": "il P5 lanciato"}],
        ["campo", {"sonda": "lanciato", "campo": "hgenre", "op": "==", "v": 0, "dico": "l'armonia resta di TECHNO"}]])
    _fine(pr, t + 100, playing=False)


# ---- 0.39: the genre knob only browses; a track leads the harmony's genre, or not
TUTTE = [KICK, CLAP, HAT, PERC, OHAT, BASS, RUMBLE, STAB, PAD, RIDE]


@prova("w39a", "0.39: con DENSITY alzata, SEQ + PRESETS sfoglia e basta")
def p_w39a(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = _glo5(pr, t + 20, [(S.K1, 15)])              # DENSITY +30
    t = pr.sonda(t + 40, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=2: W("via", i, n, dopo=True)
    t = int(t0 + 4 * BAR + 3 * STEP)
    if pr.fa("0.39/1"):
        t = _genre(pr, t, 3)                         # TECHNO -> HOUSE, nothing loaded
    t = pr.sonda(t + 40, "avanti")
    if pr.fa("0.39/1"):
        t = _genre(pr, t + 20, -3)                   # and back
    t = pr.sonda(t + 40, "indietro")
    pr.riga("0.39/1", "Una band TECHNO che suona, DENSITY a +30 (GLO 5 K1). SEQ + PRESETS avanti e indietro: non cambia niente", [
        ["campo", {"sonda": "via", "campo": "tld", "op": "==", "v": 80, "dico": "DENSITY a +30"}],
        ["campo", {"sonda": "avanti", "campo": "genre", "op": "==", "v": 3, "dico": "la manopola dei generi e' andata avanti (HOUSE)"}],
        ["campo", {"sonda": "indietro", "campo": "genre", "op": "==", "v": 0, "dico": "ed e' tornata (TECHNO)"}],
        ["stesso", {"tracce": TUTTE, "a": v(6), "b": v(2), "vel": True, "dico": "quello che suona non cambia, nota per nota"}],
        ["cambia", {"prima": "via", "dopo": "indietro", "chi": ["T%d" % n for n in TUTTE], "campo": "pats#", "come": "uguale",
                    "dico": "nessun pattern toccato"}]])
    _fine(pr, t0 + 8 * BAR + 300)


@prova("w39b", "0.39: un basso di un altro genere non sposta l'armonia, se la traccia non la guida")
def p_w39b(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = _traccia(pr, t + 20, 5)                      # track 6: the bass
    t = _genre(pr, t + 20, 6)                        # DUBSTEP on the knob
    t = pr.sonda(t + 20, "dubstep")
    if pr.fa("0.39/2"):
        t = _beat(pr, t + 20)
    t = pr.sonda(t + 40, "basso")
    pr.riga("0.39/2", "Traccia 6 (il basso): SEQ + PRESETS su DUBSTEP, SEQ + bianco 10. Il basso cambia, la progressione no (il "
            "genere dell'armonia e' ancora TECHNO)", [
        ["campo", {"sonda": "dubstep", "campo": "genre", "op": "==", "v": 6, "dico": "la manopola dei generi su DUBSTEP"}],
        ["msg", {"sonda": "basso", "re": "^DUBSTEP BASS #", "dico": "la scritta di BEAT"}],
        ["cambia", {"prima": "dubstep", "dopo": "basso", "chi": "T6", "campo": "pats#", "come": "diverso", "dico": "il basso cambia"}],
        ["campo", {"sonda": "basso", "campo": "hgenre", "op": "==", "v": 0, "dico": "l'armonia e' ancora di TECHNO"}]])
    t = S.pg(s, t + 20, S.ARP, 2, ())                # ARP's page 3: HARMONY
    s.press(t, S.ARP); s.press(t + 20, S.SEL); t += 60
    if pr.fa("0.39/3"):
        s.enc(t, S.K4, 1)                            # SEL + K4: the track leads
    t = pr.sonda(t + 70, "guida")
    s.release(t, S.SEL); s.release(t + 20, S.ARP); t += 100
    t = _genre(pr, t, -3)                            # HOUSE
    t = _beat(pr, t)
    t = pr.sonda(t + 40, "house")
    s.press(t, S.ARP); s.press(t + 20, S.SEL); t += 60
    s.enc(t, S.K4, -1)                               # and it leads no more
    t = pr.sonda(t + 70, "lascia")
    s.release(t, S.SEL); s.release(t + 20, S.ARP); t += 100
    t = _genre(pr, t, 3)                             # DUBSTEP again
    t = _beat(pr, t)
    t = pr.sonda(t + 40, "dopo")
    pr.riga("0.39/3", "Sulla traccia 6, ARP 3, tieni SEL e gira K4: T6 LEADS THE HARMONY'S GENRE. Carica un basso di un altro "
            "genere: adesso la progressione cambia. Poi rimettila: T6 LEAVES THE HARMONY'S GENRE AS IT IS", [
        ["msg", {"sonda": "guida", "ha": "T6 LEADS THE HARMONY'S GENRE", "dico": "la scritta: la traccia guida"}],
        ["msg", {"sonda": "house", "re": "^HOUSE BASS #", "dico": "un basso HOUSE caricato"}],
        ["campo", {"sonda": "house", "campo": "hgenre", "op": "==", "v": 3, "dico": "adesso l'armonia e' di HOUSE"}],
        ["msg", {"sonda": "lascia", "ha": "T6 LEAVES THE HARMONY'S GENRE AS IT IS", "dico": "la scritta: la traccia non guida piu'"}],
        ["msg", {"sonda": "dopo", "re": "^DUBSTEP BASS #", "dico": "un basso DUBSTEP caricato"}],
        ["campo", {"sonda": "dopo", "campo": "hgenre", "op": "==", "v": 3, "dico": "e l'armonia resta com'era (HOUSE)"}]])
    _fine(pr, t + 100, playing=False)


# ---- 0.33: the knobs light nothing, the lane's lock on a step that is off, PERF after the MOVES, the windows, FX 2
@prova("w33a", "0.33: la velocity e un lock su un passo spento", progetto=None)
def p_w33a(pr):
    s = pr.s
    t = 400
    s.press(t, S.EDIT); s.tap_key(t + 40, S.wk(2)); s.release(t + 120, S.EDIT); t += 180     # the cursor on step 3
    if pr.fa("0.33/3"):
        s.enc(t, S.K2, -3)                           # its velocity: 97
    t = pr.sonda(t + 70, "girata")
    s.tap_key(t + 20, S.wk(2)); t += 140             # its key
    t = pr.sonda(t, "acceso")
    s.enc(t + 20, S.E_ALG, 4); t += 80               # the cursor four steps on: step 7, off
    if pr.fa("0.33/4"):
        s.press(t, S.ENV); s.enc(t + 30, S.K1, 37); s.release(t + 130, S.ENV)     # ENV + K1: a lock of the lane there
    t = pr.sonda(t + 200, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=1: W("via", i, n, dopo=True)
    pr.riga("0.33/3", "Su un passo spento gira la velocity: resta spento. Premi il suo tasto: suona con quella velocity", [
        ["campo", {"sonda": "girata", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 0, "dico": "girata la velocity, il passo resta spento"}],
        ["campo", {"sonda": "acceso", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 1, "dico": "il suo tasto lo accende"}],
        ["passi", {"traccia": 1, "win": v(0), "passi": [2], "dico": "suona il passo 3"}],
        ["vel", {"traccia": 1, "win": v(0), "di": "max", "op": "==", "v": 97, "dico": "con la velocity che avevi girato (97)"}]])
    pr.riga("0.33/4", "ENV + K1 su un passo spento di una traccia con una lane: il CC esce senza nota", [
        ["msg", {"sonda": "via", "ha": "LOCK ON AN OFF STEP", "dico": "la scritta del lock"}],
        ["campo", {"sonda": "via", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 1, "dico": "nessun passo acceso in piu'"}],
        ["cc", {"traccia": 1, "win": v(0), "cc": 74, "dico": "il CC della lane esce"}],
        ["passi", {"traccia": 1, "win": v(0), "passi": [2], "dico": "e nessuna nota con lui"}]])
    _fine(pr, t0 + 2 * BAR + 200)


@prova("w33b", "0.33: PERF dopo la pagina MOVES, HOME + SEL, la lunghezza con SEL + K1")
def p_w33b(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    s.tap_btn(t + 20, S.GLO); t += 200               # PERF
    s.tap_key(t, S.wk(0)); t += 110                  # track 1 muted
    s.press(t, S.SEL); s.tap_key(t + 30, S.bk(1)); s.release(t + 100, S.SEL); t += 170      # scene 2: track 1 muted
    s.tap_key(t, S.wk(0)); t += 110                  # track 1 plays again
    s.tap_btn(t, S.GLO); t += 200                    # the studio
    t = E._mosse(s, t)                               # the MOVES
    t = pr.sonda(t + 40, "mosse")
    if pr.fa("0.33/6"):
        s.tap_btn(t + 20, S.GLO); t += 200           # GLO alone: out of the MOVES
        s.tap_btn(t, S.GLO); t += 200                # GLO alone: PERF
    t = pr.sonda(t + 20, "perf")
    s.tap_key(t + 20, S.bk(1)); t += 170             # black 2
    t = pr.sonda(t, "scena")
    pr.riga("0.33/6", "Dopo la pagina MOVES premi GLO da solo: PERF e' sulle scene (i neri richiamano le scene, non le mosse)", [
        ["campo", {"sonda": "mosse", "campo": "vg", "op": "==", "v": 1, "dico": "la pagina MOVES aperta"}],
        ["campo", {"sonda": "perf", "campo": "perf", "op": "==", "v": 1, "dico": "GLO da solo: PERF"}],
        ["campo", {"sonda": "perf", "campo": "vg", "op": "==", "v": 0, "dico": "non piu' su MOVES"}],
        ["campo", {"sonda": "scena", "campo": "mute", "op": "==", "v": "0001", "dico": "il nero 2 richiama la scena 2 (traccia 1 muta)"}]])
    s.tap_btn(t + 20, S.GLO); t += 200               # the studio
    s.tap_btn(t, S.HOME); t += 220                   # the HOME window
    if pr.fa("0.33/10"):
        s.press(t, S.SEL)
    t = pr.sonda(t + 80, "quanti")
    s.release(t + 20, S.SEL); t += 100
    s.tap_btn(t, S.HOME); t += 200
    pr.riga("0.33/10", "Tieni HOME + SEL: lo schermo dice quanti tasti sono accesi", [
        ["msg", {"sonda": "quanti", "re": "[0-9]+ KEYS LIT", "dico": "la scritta con il numero dei tasti accesi"}]])
    s.press(t, S.SEQ); t += 60                       # SEQ held: its page 1
    s.enc(t, S.K1, 1); t += 80                       # the hits
    t = pr.sonda(t, "colpi")
    if pr.fa("0.33/11"):
        s.press(t, S.SEL); s.enc(t + 60, S.K1, -16); s.release(t + 160, S.SEL)     # SEL + K1: the steps, 32 -> 16
    t = pr.sonda(t + 240, "sedici")
    s.press(t, S.SEL); s.enc(t + 60, S.K1, 16); s.release(t + 160, S.SEL)          # ... and 32 again
    t = pr.sonda(t + 240, "trentadue")
    s.release(t, S.SEQ); t += 100
    pr.riga("0.33/11", "SEQ 1, SEL + K1: la lunghezza della traccia cambia", [
        ["campo", {"sonda": "colpi", "chi": "T1", "campo": "len", "op": "==", "v": 32, "dico": "la traccia e' lunga 32"}],
        ["msg", {"sonda": "sedici", "ha": "LENGTH 16", "dico": "la scritta della lunghezza"}],
        ["campo", {"sonda": "sedici", "chi": "T1", "campo": "len", "op": "==", "v": 16, "dico": "SEL + K1 indietro: lunga 16"}],
        ["campo", {"sonda": "trentadue", "chi": "T1", "campo": "len", "op": "==", "v": 32, "dico": "e avanti: di nuovo 32"}]])
    _fine(pr, t + 100, playing=False)


@prova("w33c", "0.33: FX pagina 2, HARM e ECHO con i tasti bianchi")
def p_w33c(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    s.tap_btn(t + 20, S.FX); t += 220                # the FX window
    if pr.fa("0.33/9"):
        s.tap_btn(t, S.OCT_UP)                       # its page 2: the MIDI FX
    t = pr.sonda(t + 170, "fx2")
    t = pr.sonda(t + 20, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=1: W("via", i, n, dopo=True)
    s.tap_key(int(t0 + 2 * BAR - 3 * STEP), S.wk(0))             # white 1: HARM
    t = pr.sonda(int(t0 + 2 * BAR + 2 * STEP), "harm")
    s.tap_key(int(t0 + 4 * BAR - 3 * STEP), S.wk(0))             # ... off
    t = pr.sonda(int(t0 + 4 * BAR + 2 * STEP), "harm_via")
    s.tap_key(int(t0 + 6 * BAR - 3 * STEP), S.wk(2))             # white 3: ECHO
    t = pr.sonda(int(t0 + 6 * BAR + 2 * STEP), "echo")
    s.tap_key(int(t0 + 8 * BAR - 3 * STEP), S.wk(2))             # ... off
    t = pr.sonda(int(t0 + 8 * BAR + 2 * STEP), "echo_via")
    pr.riga("0.33/9", "FX, OCT+: FX 2/2. Accendi e spegni HARM e ECHO con i bianchi: l'effetto suona finche' e' acceso", [
        ["msg", {"sonda": "fx2", "ha": "FX 2: MIDI FX", "dico": "la scritta della pagina 2"}],
        ["msg", {"sonda": "harm", "ha": "MIDI FX HARM STARTS", "dico": "il bianco 1 accende HARM"}],
        ["campo", {"sonda": "harm", "chi": "T1", "campo": "mfxon", "op": "==", "v": "02", "dico": "HARM acceso"}],
        ["altezze", {"traccia": KICK, "a": v(3), "ha": [60, 62], "dico": "con HARM ogni colpo ha la sua seconda nota"}],
        ["campo", {"sonda": "harm_via", "chi": "T1", "campo": "mfxon", "op": "==", "v": "00", "dico": "il bianco 1 di nuovo: spento"}],
        ["stesso", {"traccia": KICK, "a": v(5), "b": v(1), "dico": "spento, la cassa e' come scritta"}],
        ["campo", {"sonda": "echo", "chi": "T1", "campo": "mfxon", "op": "==", "v": "08", "dico": "il bianco 3 accende ECHO"}],
        ["piu", {"traccia": KICK, "a": v(7), "b": v(1), "dico": "con ECHO le ripetizioni"}],
        ["campo", {"sonda": "echo_via", "chi": "T1", "campo": "mfxon", "op": "==", "v": "00", "dico": "il bianco 3 di nuovo: spento"}],
        ["stesso", {"traccia": KICK, "a": v(9), "b": v(1), "dico": "spento, la cassa e' come scritta"}]],
        orecchio="il tasto acceso mentre l'effetto suona (si vede sull'FM-1)")
    _fine(pr, t0 + 10 * BAR + 300)


@prova("w33d", "0.33: BEAT sulla traccia scelta e su BAND; HOME + un tasto con una finestra aperta")
def p_w33d(pr):
    s = pr.s
    t = 400
    t = _traccia(pr, t, 2)                           # track 3: the hat
    if pr.fa("0.33/7"):
        t = _beat(pr, t + 20)
    t = pr.sonda(t + 40, "hat")
    s.press(t, S.SEQ); s.enc(t + 30, S.E_SEL, 20); s.release(t + 100, S.SEQ); t += 170      # SEQ + SELECT: all the way to BAND
    t = pr.sonda(t, "su_band")
    if pr.fa("0.33/7"):
        t = _beat(pr, t + 20)
    t = pr.sonda(t + 40, "band")
    pr.riga("0.33/7", "Seleziona la traccia dello hat e premi BEAT: arriva lo hat. SEQ + SELECT fino a BAND, poi BEAT: tutte le parti", [
        ["msg", {"sonda": "hat", "re": "^TECHNO HAT #", "dico": "BEAT sulla traccia 3: lo hat"}],
        ["campo", {"sonda": "hat", "chi": "T3", "campo": "pon", "parte": 0, "op": ">", "v": 0, "dico": "lo hat ha i suoi passi"}],
        ["campo", {"sonda": "hat", "chi": "T1", "campo": "pon", "parte": 0, "op": "==", "v": 0, "dico": "le altre tracce ancora vuote"}],
        ["msg", {"sonda": "su_band", "ha": "BEAT BAND", "dico": "SEQ + SELECT e' su BAND"}],
        ["msg", {"sonda": "band", "ha": "TECHNO BAND #1: 10 TRACKS", "dico": "BEAT: tutta la band"}],
        ["campo", {"sonda": "band", "chi": "T1", "campo": "pon", "parte": 0, "op": ">", "v": 0, "dico": "anche la cassa ha i suoi passi"}]])
    t = _traccia(pr, t + 20, -2)                     # track 1
    t = pr.sonda(t + 20, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    t = int(t0 + 2 * BAR + 3 * STEP)
    s.tap_btn(t, S.SEQ); t += 200                    # a window: SEQ
    t = pr.sonda(t, "finestra")
    if pr.fa("0.33/8"):
        s.press(t, S.HOME); s.tap_key(t + 40, S.wk(2)); s.tap_key(t + 130, S.bk(1)); s.release(t + 230, S.HOME)
    t = pr.sonda(t + 300, "chiesto")
    t = pr.sonda(int(t0 + 4 * BAR + 4 * STEP), "entrato")
    pr.riga("0.33/8", "Apri una finestra (tocca SEQ), tieni HOME + bianco 3: traccia 3. HOME + nero 2: pattern 2, alla QUANTISE", [
        ["campo", {"sonda": "finestra", "campo": "ui", "op": "==", "v": 4, "dico": "la finestra SEQ aperta"}],
        ["campo", {"sonda": "finestra", "campo": "sel", "op": "==", "v": 1, "dico": "la traccia scelta e' la 1"}],
        ["campo", {"sonda": "chiesto", "campo": "sel", "op": "==", "v": 3, "dico": "HOME + bianco 3: la traccia 3"}],
        ["campo", {"sonda": "chiesto", "campo": "ui", "op": "==", "v": 4, "dico": "la finestra resta aperta"}],
        ["msg", {"sonda": "chiesto", "ha": "T3 PATTERN 2 AT THE QUANTISE", "dico": "HOME + nero 2: il pattern 2, alla QUANTISE"}],
        ["campo", {"sonda": "chiesto", "chi": "T3", "campo": "pat", "op": "==", "v": 1, "dico": "fino alla QUANTISE suona ancora il P1"}],
        ["campo", {"sonda": "entrato", "chi": "T3", "campo": "pat", "op": "==", "v": 2, "dico": "poi il P2"}]])
    _fine(pr, t0 + 5 * BAR + 300)


# ---- 0.34: the set's order, the library in phrases of two bars
@prova("w34a", "0.34: la BAND di TECHNO sulle sue tracce e sui suoi canali, le frasi di due battute, BATIDA")
def p_w34a(pr):
    s = pr.s
    t = 300
    if pr.fa("0.34/2", "0.34/1", "0.34/3"):
        t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = pr.sonda(t + 30, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=1: W("via", i, n, dopo=True)
    pr.riga("0.34/1", "Progetto nuovo: ogni strumento suona sulla sua macchina (rullante sul canale 4, basso sul 2)", [
        ["campo", {"sonda": "band", "campo": "chs", "op": "==", "v": "0345612789AB", "dico": "l'ordine dei canali del set"}],
        ["campo", {"sonda": "band", "chi": "T2", "campo": "ch", "op": "==", "v": 4, "dico": "il rullante (traccia 2) sul canale 4"}],
        ["campo", {"sonda": "band", "chi": "T6", "campo": "ch", "op": "==", "v": 2, "dico": "il basso (traccia 6) sul canale 2"}],
        ["note", {"ch": 3, "win": v(0, 2), "op": ">", "n": 0, "dico": "sul canale 4 arrivano le note del rullante"}],
        ["note", {"ch": 1, "win": v(0, 2), "op": ">", "n": 0, "dico": "sul canale 2 quelle del basso"}]],
        orecchio="NEW PROJECT sull'FM-1 vero (qui il progetto nuovo e' caricato dal Pi) e l'ordine delle tracce sullo schermo")
    pr.riga("0.34/2", "BAND in TECHNO: TECHNO BAND #1: 10 TRACKS, il ride sulla 12. In BATIDA lo schermo dice cosa resta fuori", [
        ["msg", {"sonda": "band", "ha": "TECHNO BAND #1: 10 TRACKS", "dico": "la scritta della BAND"}],
        ["campo", {"sonda": "band", "chi": "T12", "campo": "role", "op": "==", "v": 10, "dico": "sulla traccia 12 il ride"}],
        ["campo", {"sonda": "band", "chi": "T12", "campo": "pon", "parte": 0, "op": ">", "v": 0, "dico": "con i suoi passi"}],
        ["msg", {"sonda": "batida", "re": "^BATIDA BAND #1: [0-9]+ TRACKS, NO ROOM: ", "dico": "in BATIDA la scritta dice cosa resta fuori"}]])
    pr.riga("0.34/3", "Una frase della libreria su 32 step: la seconda battuta e' diversa dalla prima (tranne la cassa in quattro)", [
        ["campo", {"sonda": "band", "chi": "T1", "campo": "len", "op": "==", "v": 32, "dico": "le tracce sono lunghe 32 step"}],
        ["stesso", {"tracce": [CLAP, HAT, PERC, BASS, STAB], "a": v(1), "b": v(0), "come": "diverso", "dico": "la seconda battuta diversa dalla prima"}],
        ["stesso", {"traccia": KICK, "a": v(1), "b": v(0), "dico": "la cassa in quattro uguale"}],
        ["stesso", {"tracce": TUTTE, "a": v(2, 2), "b": v(0, 2), "dico": "e la frase di due battute torna uguale"}]])
    t = pr.sonda(int(t0 + 4 * BAR + 300), "battuta")
    s.tap_btn(t + 20, S.PLAY); t += 300
    t = _genre(pr, t, 9)                             # BATIDA
    if pr.fa("0.34/2"):
        t = E._band(s, t)
    t = pr.sonda(t + 60, "batida")
    _fine(pr, t + 100, playing=False)


@prova("w34b", "0.34: BEAT su una traccia di 16 step, e dopo aver cambiato il ruolo")
def p_w34b(pr):
    s = pr.s
    t = 400
    s.press(t, S.SEQ); t += 60                       # SEQ 1, SEL + K1: the track 16 steps long
    s.press(t, S.SEL); s.enc(t + 60, S.K1, -16); s.release(t + 160, S.SEL); t += 240
    s.release(t, S.SEQ); t += 100
    t = pr.sonda(t, "sedici")
    t = _beat(pr, t + 20)
    t = pr.sonda(t + 30, "uno")
    if pr.fa("0.34/4"):
        t = _beat(pr, t + 20)
    t = pr.sonda(t + 30, "due")
    pr.riga("0.34/4", "Una traccia a 16 step: BEAT, poi BEAT di nuovo, salta a una variazione con un'altra battuta (#1, poi #8)", [
        ["campo", {"sonda": "sedici", "chi": "T1", "campo": "len", "op": "==", "v": 16, "dico": "la traccia e' lunga 16"}],
        ["msg", {"sonda": "uno", "ha": "TECHNO KICK #1", "dico": "il primo BEAT: la #1"}],
        ["msg", {"sonda": "due", "ha": "TECHNO KICK #8", "dico": "il secondo: salta alla #8"}],
        ["cambia", {"prima": "uno", "dopo": "due", "chi": "T1", "campo": "steps#", "come": "diverso", "dico": "con un'altra battuta"}]])
    if pr.fa("0.34/5"):
        t = S.pg(s, t + 20, S.HOME, 3, [(S.K2, 2)])  # HOME 4 K2: the role, two on (HAT)
    t = pr.sonda(t + 40, "ruolo")
    t = S.pg(s, t + 20, S.HOME, 0, [])
    t = _beat(pr, t + 20)
    t = pr.sonda(t + 30, "nuova")
    pr.riga("0.34/5", "Cambia il ruolo con HOME 4 K2 e premi BEAT: arriva subito la parte nuova", [
        ["campo", {"sonda": "ruolo", "chi": "T1", "campo": "role", "op": "==", "v": 3, "dico": "il ruolo della traccia 1 e' HAT"}],
        ["msg", {"sonda": "nuova", "re": "^TECHNO HAT #", "dico": "BEAT porta lo hat"}],
        ["cambia", {"prima": "ruolo", "dopo": "nuova", "chi": "T1", "campo": "steps#", "come": "diverso", "dico": "la parte nuova e' scritta"}]])
    _fine(pr, t + 100, playing=False)


# ---- 0.37: the modes, ROLL, a track ahead of the others
@prova("w37e", "0.37: i modi di una traccia sono tre")
def p_w37e(pr):
    s = pr.s
    t = 400
    t = S.pg(s, t, S.HOME, 3, [(S.K1, -5)])          # HOME 4 K1 all the way left: FREE
    t = pr.sonda(t + 30, "free")
    t = S.pg(s, t + 20, S.HOME, 3, [(S.K1, 1)])
    t = pr.sonda(t + 30, "inkey")
    t = S.pg(s, t + 20, S.HOME, 3, [(S.K1, 6)])      # all the way right
    t = pr.sonda(t + 30, "destra")
    t = S.pg(s, t + 20, S.HOME, 3, [(S.K1, -5)])     # FREE again
    if pr.fa("0.37/1"):
        t = S.pick(s, t + 20, S.HOME, S.wk(4))       # HOME + SEL + white 5: there is no fifth
    t = pr.sonda(t + 40, "cinque")
    pr.riga("0.37/1", "HOME 4 K1 tutto a destra: si ferma a DRUM. HOME + SEL + bianco 5 sul modo: MODE: 3 CHOICES", [
        ["campo", {"sonda": "free", "chi": "T1", "campo": "mode", "op": "==", "v": "F", "dico": "tutto a sinistra: FREE"}],
        ["campo", {"sonda": "inkey", "chi": "T1", "campo": "mode", "op": "==", "v": "K", "dico": "uno scatto: IN KEY"}],
        ["campo", {"sonda": "destra", "chi": "T1", "campo": "mode", "op": "==", "v": "D", "dico": "tutto a destra: si ferma a DRUM"}],
        ["msg", {"sonda": "cinque", "ha": "MODE: 3 CHOICES", "dico": "il bianco 5: la scritta dice che sono tre"}],
        ["campo", {"sonda": "cinque", "chi": "T1", "campo": "mode", "op": "==", "v": "F", "dico": "e il modo non cambia"}]])
    _fine(pr, t + 100, playing=False)


@prova("w37r", "0.37: ROLL dalla pagina 2 di FX", progetto=None)
def p_w37r(pr):
    s = pr.s
    t = s.steps(400, tuple(range(16)))               # track 1: sixteen steps, as a hat
    s.tap_btn(t + 20, S.FX); t += 220                # the FX window
    s.tap_btn(t, S.OCT_UP); t += 170                 # its page 2
    if pr.fa("0.37/9"):
        s.tap_key(t, S.wk(9))                        # white 10: ROLL
    t = pr.sonda(t + 170, "roll")
    t = pr.sonda(t + 20, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=1: W("via", i, n, dopo=True)
    s.enc(int(t0 + 2 * BAR - 3 * STEP), S.K4, -4)    # 5 %
    s.enc(int(t0 + 4 * BAR - 3 * STEP), S.K4, 19)    # 100 %
    pr.riga("0.37/9", "FX, OCT+, bianco 10 (ROLL): rulli prima di ogni battito, che crescono. K4 giu' di quattro scatti (5 %): "
            "solo alla fine della battuta. Tutto su (100 %): ogni nota", [
        ["msg", {"sonda": "roll", "ha": "MIDI FX ROLL STARTS", "dico": "il bianco 10 accende ROLL"}],
        ["per_battuta", {"traccia": 1, "win": v(0, 2), "conti": [["==", 20], ["==", 20]], "dico": "un rullo prima di ogni battito (4 note in piu' a battuta)"}],
        ["vel", {"traccia": 1, "win": v(0), "di": "min", "op": "<", "v": 100, "dico": "il rullo comincia piu' piano"}],
        ["vel", {"traccia": 1, "win": v(0), "di": "max", "op": "==", "v": 100, "dico": "e arriva alla nota scritta"}],
        ["per_battuta", {"traccia": 1, "win": v(2), "conti": [["==", 17]], "dico": "al 5 %: un rullo solo, alla fine della battuta"}],
        ["per_battuta", {"traccia": 1, "win": v(4, 2), "conti": [["==", 32], ["==", 32]], "dico": "al 100 %: ogni nota rulla"}]],
        orecchio="come suona il rullo")
    _fine(pr, t0 + 6 * BAR + 300)


@prova("w37d", "0.37: RISER e ROLL con le tracce in anticipo (DELAY negativo)")
def p_w37d(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = _traccia(pr, t + 20, 2)                      # track 3: the hat
    s.tap_btn(t, S.FX); t += 220
    s.tap_btn(t, S.OCT_UP); t += 170
    s.tap_key(t, S.wk(9)); t += 170                  # ROLL on the hat
    s.tap_btn(t, S.FX); t += 220
    t = E._mosse(s, t)
    s.enc(t, S.K2, -2); t += 100                     # phrases of 4 bars
    t = E._mosse(s, t)                               # the studio again
    t = pr.sonda(t + 40, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=1: W("via", i, n, dopo=True)
    t = int(t0 + 4 * BAR + 2 * STEP)                 # the second phrase: the three tracks 10 ms ahead
    if pr.fa("0.37/10"):
        t = S.pg(s, t, S.HOME, 6, [(S.K1, -10)])     # HOME 7 K1 on the hat
        t = _traccia(pr, t + 20, -1)                 # the snare
        t = S.pg(s, t, S.HOME, 6, [(S.K1, -10)])
        t = _traccia(pr, t + 20, -1)                 # the kick
        t = S.pg(s, t, S.HOME, 6, [(S.K1, -10)])
    t = pr.sonda(int(t0 + 6 * BAR), "anticipo")
    t = E._mosse(s, int(t0 + 8 * BAR + 200))
    s.tap_key(t, S.bk(MOSSA["RISER"])); t += 150     # the third phrase: a RISER
    t = pr.sonda(int(t0 + 10 * BAR + 300), "rullo")
    pr.riga("0.37/10", "Tracce con DELAY negativo (HOME 7 K1 a -10): RISER e ROLL cadono ancora nei posti giusti", [
        ["anticipo", {"traccia": KICK, "win": v(6, 2), "dico": "la cassa suona in anticipo (un tick del clock prima)"}],
        ["anticipo", {"traccia": KICK, "win": v(0, 2), "tick": 0, "dico": "prima del DELAY era sul passo"}],
        ["stesso", {"traccia": HAT, "a": v(6, 2), "b": v(0, 2), "vel": True, "dico": "i rulli del ROLL sugli stessi passi di prima"}],
        ["msg", {"sonda": "rullo", "ha": "RISER: T2 ROLLS, ENERGY UP", "dico": "la scritta del RISER"}],
        ["per_battuta", {"traccia": CLAP, "win": v(10, 2), "conti": [["==", 8], ["==", 20]], "dico": "il rullo del RISER nelle battute 3 e 4"}],
        ["passi", {"traccia": KICK, "win": v(11), "passi": [0, 4], "dico": "la cassa zitta nell'ultima mezza battuta"}]])
    _fine(pr, t0 + 12 * BAR + 300)


# ---- 0.38: DUB and HYPERPOP
@prova("w38a", "0.38: DUB e HYPERPOP sulla manopola dei generi e in MOVES")
def p_w38a(pr):
    s = pr.s
    t = 400
    if pr.fa("0.38/1"):
        t = _genre(pr, t, 11)
    t = pr.sonda(t + 30, "undici")
    if pr.fa("0.38/1"):
        t = _genre(pr, t + 20, 1)
    t = pr.sonda(t + 30, "dodici")
    t = _genre(pr, t + 20, -12)                      # TECHNO again
    t = _grid(pr, t, S.GC_VTRACK, alt=True)          # the grid's BEAT view
    s.pad(t, 11, 0)                                  # page 1, pad 12
    t = pr.sonda(t + 300, "g_dub") + LENTO
    s.pad(t, 12, 0); t += 250                        # PAGE
    s.pad(t, 0, 0)                                   # page 2, pad 1
    t = pr.sonda(t + 300, "g_hyper") + LENTO
    pr.riga("0.38/1", "SEQ + PRESETS da TECHNO: 11 scatti DUB, 12 HYPERPOP. Sul grid, vista BEAT: pagina 1 pad 12, pagina 2 pad 1", [
        ["msg", {"sonda": "undici", "ha": "GENRE DUB 70-95", "dico": "undici scatti: DUB"}],
        ["msg", {"sonda": "dodici", "ha": "GENRE HYPERPOP 140-180", "dico": "dodici: HYPERPOP"}],
        ["msg", {"sonda": "g_dub", "ha": "GENRE DUB 70-95", "dico": "il grid, pagina 1 pad 12: DUB"}],
        ["luci", {"sonda": "g_dub", "pad": [11, 0], "v": GL["WHITE"], "dico": "e il pad e' bianco (il genere scelto)"}],
        ["msg", {"sonda": "g_hyper", "ha": "GENRE HYPERPOP 140-180", "dico": "pagina 2 pad 1: HYPERPOP"}],
        ["luci", {"sonda": "g_hyper", "pad": [0, 0], "v": GL["WHITE"], "dico": "e il pad e' bianco"}]],
        orecchio="i colori sui Launchpad veri")
    t = _genre(pr, t + 20, -12)                      # TECHNO again
    t = E._mosse(s, t)
    if pr.fa("0.38/5"):
        s.enc(t, S.K3, 11)
    t = pr.sonda(t + 90, "k3dub")
    if pr.fa("0.38/5"):
        s.enc(t, S.K3, 1)
    t = pr.sonda(t + 90, "k3hyper")
    pr.riga("0.38/5", "La pagina MOVES: il genere da K3 arriva anche a DUB e HYPERPOP", [
        ["campo", {"sonda": "k3dub", "campo": "vg", "op": "==", "v": 1, "dico": "la pagina MOVES aperta"}],
        ["msg", {"sonda": "k3dub", "ha": "GENRE DUB", "dico": "K3 undici scatti: DUB"}],
        ["campo", {"sonda": "k3dub", "campo": "genre", "op": "==", "v": 11, "dico": "il genere e' DUB"}],
        ["msg", {"sonda": "k3hyper", "ha": "GENRE HYPERPOP", "dico": "uno scatto ancora: HYPERPOP"}],
        ["campo", {"sonda": "k3hyper", "campo": "genre", "op": "==", "v": 12, "dico": "il genere e' HYPERPOP"}]])
    _fine(pr, t + 100, playing=False)


def _tempo(pr, t, d):
    """SEL + ALG: the tempo, d BPM on"""
    pr.s.press(t, S.SEL); pr.s.enc(t + 30, S.E_ALG, d); pr.s.release(t + 100, S.SEL)
    return t + 160


@prova("w38b", "0.38: la BAND del DUB a 90 BPM")
def p_w38b(pr):
    s = pr.s
    t = _genre(pr, 400, 11)                          # DUB
    t = _tempo(pr, t, -38)                           # 90 BPM
    if pr.fa("0.38/2"):
        t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = pr.sonda(t + 30, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    bar90 = 60000.0 / 90 * 4
    v = lambda i, n=2: W("via", i, n, dopo=True)
    ruoli = {1: 1, 2: 14, 3: 3, 4: 4, 5: 9, 6: 5, 7: 18, 8: 23, 9: 6, 10: 21, 12: 11}
    pr.riga("0.38/2", "Progetto nuovo, DUB, SEL + ALG a 90, BAND: DUB BAND #1: 11 TRACKS. Ogni parte sulla sua traccia: cassa 1, rim "
            "2, hat 3, perc 4, open hat 5, basso 6, sub 7, lead 8, accordi 9, pad 10, shaker 12; la 11 resta libera", [
        ["campo", {"sonda": "band", "campo": "bpm", "op": "==", "v": 90, "dico": "il tempo a 90"}],
        ["msg", {"sonda": "band", "ha": "DUB BAND #1: 11 TRACKS", "dico": "la scritta della BAND"}]] + [
        ["campo", {"sonda": "band", "chi": "T%d" % tr, "campo": "role", "op": "==", "v": r, "dico": "la parte giusta sulla traccia %d" % tr}]
        for tr, r in sorted(ruoli.items())] + [
        ["campo", {"sonda": "band", "chi": "T11", "campo": "pon", "parte": 0, "op": "==", "v": 0, "dico": "la traccia 11 resta libera"}],
        ["suonano", {"win": v(0), "tracce": sorted(ruoli), "tacciono": [11], "dico": "suonano le undici tracce, la 11 no"}],
        ["passi", {"traccia": 1, "win": v(0), "passi": [8, 24, 30], "frase": True, "dico": "il one drop: la cassa sul 3"}]],
        orecchio="il one drop, lo skank in levare, il basso")
    _fine(pr, int(t0 + 2 * bar90 + 300))


@prova("w38c", "0.38: la BAND di HYPERPOP a 170 BPM")
def p_w38c(pr):
    s = pr.s
    t = _genre(pr, 400, 12)                          # HYPERPOP
    t = _tempo(pr, t, 42)                            # 170 BPM
    if pr.fa("0.38/4"):
        t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = pr.sonda(t + 30, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    bar170 = 60000.0 / 170 * 4
    piene = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 12]
    pr.riga("0.38/4", "HYPERPOP, SEL + ALG a 170, BAND: HYPERPOP BAND #1: 11 TRACKS (la 10 resta libera); l'808 sulla 7, le "
            "campane dell'arpeggio sulla 11", [
        ["campo", {"sonda": "band", "campo": "bpm", "op": "==", "v": 170, "dico": "il tempo a 170"}],
        ["msg", {"sonda": "band", "ha": "HYPERPOP BAND #1: 11 TRACKS", "dico": "la scritta della BAND"}],
        ["campo", {"sonda": "band", "chi": "T10", "campo": "pon", "parte": 0, "op": "==", "v": 0, "dico": "la traccia 10 resta libera"}],
        ["campo", {"sonda": "band", "chi": "T7", "campo": "role", "op": "==", "v": 18, "dico": "sulla 7 il sub (l'808)"}],
        ["campo", {"sonda": "band", "chi": "T11", "campo": "role", "op": "==", "v": 7, "dico": "sulla 11 l'arpeggio"}],
        ["campo", {"sonda": "band", "chi": "T11", "campo": "pon", "parte": 0, "op": ">=", "v": 16, "dico": "fitto (le campane)"}],
        ["suonano", {"win": W("via", 0, 2, dopo=True), "tracce": piene, "tacciono": [10], "dico": "suonano le undici tracce, la 10 no"}]],
        orecchio="la cassa spezzata, il rullante con il rullo, gli hat con i ratchet, le campane")
    _fine(pr, int(t0 + 2 * bar170 + 300))


@prova("w38d", "0.38: la cassa del DUB: il one drop e lo steppers")
def p_w38d(pr):
    s = pr.s
    t = _genre(pr, 400, 11)                          # DUB; track 1 is the kick's
    if pr.fa("0.38/3"):
        t = _beat(pr, t)
    t = pr.sonda(t + 40, "uno")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    t = pr.sonda(int(t0 + 2 * BAR + 200), "suonata")
    s.tap_btn(t + 20, S.PLAY); t += 300              # STOP
    for k in range(2, 10):                           # BEAT again: #2 ... #9
        if pr.fa("0.38/3"):
            t = _beat(pr, t)
        if k in (6, 9):
            t = pr.sonda(t + 40, "sei" if k == 6 else "nove")
    s.tap_btn(t + 20, S.PLAY); t1 = t + 20
    pr.riga("0.38/3", "La cassa del DUB, traccia 1, BEAT piu' volte: dalla #1 alla #6 il one drop, la cassa da sola sul 3; dalla "
            "#9 lo steppers, in quattro", [
        ["msg", {"sonda": "uno", "ha": "DUB KICK #1", "dico": "il primo BEAT: la #1"}],
        ["passi", {"traccia": 1, "win": W("uno", 0, 1, dopo=True), "passi": [8], "dico": "il one drop: nella prima battuta la cassa da sola sul 3"}],
        ["msg", {"sonda": "sei", "ha": "DUB KICK #6", "dico": "il sesto BEAT: la #6"}],
        ["campo", {"sonda": "sei", "chi": "T1", "campo": "pon", "parte": 0, "op": "<=", "v": 4, "dico": "ancora pochi colpi (il one drop)"}],
        ["msg", {"sonda": "nove", "ha": "DUB KICK #9", "dico": "il nono: la #9"}],
        ["passi", {"traccia": 1, "win": W("nove", 0, 1, dopo=True), "passi": [0, 4, 8, 12], "dico": "lo steppers: la cassa in quattro"}]],
        orecchio="come suonano le dodici casse")
    _fine(pr, int(t1 + 2 * BAR + 300))


@prova("w37f", "0.37: l'energia a 100 e a 0 su una band che suona")
def p_w37f(pr):
    s = pr.s
    t = E._band(s, 300)
    t = pr.sonda(t + 60, "band")
    t = E._mosse(s, t + 40)                          # the MOVES: K1 is the energy, K2 the phrase
    s.enc(t, S.K2, -2); t += 100                     # phrases of 4 bars: the energy gets where it goes by a phrase's end
    t = pr.sonda(t + 40, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    v = lambda i, n=2: W("via", i, n, dopo=True)
    if pr.fa("0.37/4"):
        s.enc(int(t0 + 4 * BAR + 2 * STEP), S.K1, 50)          # the second phrase: all the way up
    t = pr.sonda(int(t0 + 4 * BAR + 5 * STEP), "chiesta")
    t = pr.sonda(int(t0 + 8 * BAR + 4 * STEP), "su")
    if pr.fa("0.37/4"):
        s.enc(int(t0 + 10 * BAR + 2 * STEP), S.K1, -100)       # the third: all the way down
    t = pr.sonda(int(t0 + 12 * BAR + 4 * STEP), "giu")
    pr.riga("0.37/4", "Una band che suona. Energia (la pagina MOVES, K1) a 100: charleston e percussioni piu' fitti, cassa e basso "
            "uguali. A 0: piu' vuoto", [
        ["msg", {"sonda": "chiesta", "ha": "ENERGY 100", "dico": "la scritta dell'energia"}],
        ["campo", {"sonda": "su", "campo": "en", "op": "==", "v": 100, "dico": "alla frase dopo l'energia e' a 100"}],
        ["piu", {"traccia": HAT, "a": v(8), "b": v(0), "di": 4, "dico": "il charleston piu' fitto"}],
        ["piu", {"traccia": PERC, "a": v(8), "b": v(0), "di": 4, "dico": "le percussioni piu' fitte"}],
        ["stesso", {"traccia": KICK, "a": v(8), "b": v(0), "dico": "la cassa uguale"}],
        ["stesso", {"traccia": BASS, "a": v(8), "b": v(0), "dico": "il basso uguale"}],
        ["campo", {"sonda": "giu", "campo": "en", "op": "==", "v": 0, "dico": "poi l'energia a zero"}],
        ["piu", {"traccia": HAT, "a": v(12), "b": v(8), "op": "<", "dico": "a zero il charleston si svuota"}],
        ["piu", {"traccia": PERC, "a": v(12), "b": v(0), "op": "<", "dico": "e le percussioni sono meno che all'inizio"}],
        ["stesso", {"traccia": KICK, "a": v(12), "b": v(0), "dico": "la cassa sempre uguale"}]],
        orecchio="deve suonare carico, non confuso; il suono piu' aperto")
    _fine(pr, t0 + 14 * BAR + 300)


# ---- 0.44: the set the garden's rows begin from
@prova("w44a", "0.44: il set delle prove del giardino: DUB, BAND, frasi di 4")
def p_w44a(pr):
    s = pr.s
    t = 400
    if pr.fa("0.44/3"):
        t = _genre(pr, t, 11)                        # DUB
    t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = E._mosse(s, t + 40)
    s.enc(t, S.K2, -2); t += 100
    t = pr.sonda(t + 40, "frase")
    ruoli = {1: 1, 3: 3, 6: 5, 7: 18, 8: 23, 9: 6, 10: 21}
    pr.riga("0.44/3", "Prepara il set: progetto nuovo, SEQ + PRESETS undici scatti fino a DUB, BAND (DUB BAND #1: 11 TRACKS), frasi "
            "di 4 battute (MOVES, K2). Ci sono cassa, hat, bassi, lead, accordi e pad", [
        ["msg", {"sonda": "band", "ha": "DUB BAND #1: 11 TRACKS", "dico": "la scritta della BAND"}],
        ["msg", {"sonda": "frase", "ha": "PHRASE: BARS 4", "dico": "le frasi di 4 battute"}]] + [
        ["campo", {"sonda": "band", "chi": "T%d" % tr, "campo": "role", "op": "==", "v": r, "dico": "la parte giusta sulla traccia %d" % tr}]
        for tr, r in sorted(ruoli.items())] + [
        ["campo", {"sonda": "band", "chi": "T%d" % tr, "campo": "pon", "parte": 0, "op": ">", "v": 0, "dico": "la traccia %d ha la sua parte" % tr}]
        for tr in sorted(ruoli)])
    _fine(pr, t + 100, playing=False)


# ---- the grid (its pads and buttons as the bridge sends them, its lights as the FM-1 sends them back) and the tablet
# (its pages' messages on the remote's port)
GL = {n: k for k, n in enumerate(B.ROLE_NAMES)}     # the lights' roles by name
LENTO = 320                                          # after a look at the lights: they are read a quarter of a second after it


def _grid(pr, t, vista=None, alt=False):
    """the bridge attaches (two Launchpads), a view"""
    pr.grid = True
    pr.s.raw(t, "attach"); t += 150
    if vista is not None:
        t = S.view(pr.s, t, vista, alt=alt) + 60
    return t


@prova("g34a", "0.34: il grid, vista BEAT: con SHIFT la frase su due righe")
def p_g34a(pr):
    s = pr.s
    t = _grid(pr, 300, S.GC_VTRACK, alt=True)        # SHIFT + TRACK: the BEAT view
    t = pr.sonda(t + 200, "beat") + LENTO
    if pr.fa("0.34/6"):
        S.shift(s, t, 1)
    t = pr.sonda(t + 300, "shift") + LENTO
    S.shift(s, t, 0)
    t = pr.sonda(t + 300, "lasciato") + LENTO
    passi = {"y": [4, 5], "ruoli": [GL["FAINT"], GL["DIM"], GL["ON"], GL["ACCENT"]]}
    pr.riga("0.34/6", "Grid, vista BEAT, SHIFT tenuto: la frase in righe (le due battute sulle righe 5 e 6)", [
        ["campo", {"sonda": "beat", "campo": "gview", "op": "==", "v": 5, "dico": "il grid e' sulla vista BEAT"}],
        ["luci", {"sonda": "shift", "conta": passi, "op": "==", "v": 32, "dico": "con SHIFT le righe 5 e 6 sono i 32 passi della frase"}],
        ["luci", {"sonda": "shift", "conta": {"y": [4], "ruoli": [GL["ON"], GL["ACCENT"]]}, "op": ">=", "v": 2, "dico": "la prima battuta ha i suoi colpi accesi"}],
        ["luci", {"sonda": "shift", "conta": {"y": [5], "ruoli": [GL["ON"], GL["ACCENT"]]}, "op": ">=", "v": 2, "dico": "e la seconda i suoi"}],
        ["luci", {"sonda": "lasciato", "conta": passi, "op": "<", "v": 32, "dico": "lasciato SHIFT tornano i tasti della vista"}]],
        orecchio="i colori sui Launchpad veri")
    _fine(pr, t + 100, playing=False)


@prova("g35a", "0.35: il grid, il pad di THEORY nella vista BEAT")
def p_g35a(pr):
    s = pr.s
    t = E._band(s, 300)
    t = _grid(pr, t, S.GC_VTRACK, alt=True)
    s.pad(t, 12, 0); t += 200                        # PAGE: the genres' page 2
    t = pr.sonda(t + 200, "pagina2") + LENTO
    t = _glo5(pr, t, [(S.K1, 10), (S.K2, 10)])       # DENSITY +20, LISTEN 20
    t = pr.sonda(t + 300, "piega") + LENTO
    if pr.fa("0.35/8"):
        s.pad(t, 11, 0)                              # pad 12
    t = pr.sonda(t + 300, "centro") + LENTO
    pr.riga("0.35/8", "Grid, pad 12 della pagina 2 dei generi (azzurro mentre THEORY piega): tutto al centro", [
        ["msg", {"sonda": "pagina2", "ha": "GENRES PAGE 2", "dico": "la pagina 2 dei generi"}],
        ["luci", {"sonda": "pagina2", "pad": [11, 0], "op": "!=", "v": GL["CYAN"], "dico": "con THEORY al centro il pad 12 non e' azzurro"}],
        ["campo", {"sonda": "piega", "campo": "tld", "op": "==", "v": 70, "dico": "DENSITY a +20"}],
        ["luci", {"sonda": "piega", "pad": [11, 0], "v": GL["CYAN"], "dico": "mentre THEORY piega il pad 12 e' azzurro"}],
        ["msg", {"sonda": "centro", "ha": "THEORY: EVERY PART AS WRITTEN", "dico": "premuto: la scritta"}],
        ["campo", {"sonda": "centro", "campo": "tld", "op": "==", "v": 50, "dico": "DENSITY al centro"}],
        ["campo", {"sonda": "centro", "campo": "tll", "op": "==", "v": 0, "dico": "LISTEN a zero"}],
        ["luci", {"sonda": "centro", "pad": [11, 0], "op": "!=", "v": GL["CYAN"], "dico": "e il pad non e' piu' azzurro"}]])
    _fine(pr, t + 100, playing=False)


@prova("g36a", "0.36: il grid, vista PERF: SHIFT + un pad e SHIFT + un tasto dei pattern", progetto=None)
def p_g36a(pr):
    s = pr.s
    t = s.steps(400, [0, 4, 8, 12])
    t = _grid(pr, t, S.GC_VPERF)
    t = pr.sonda(t + 100, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    t = t0 + 300
    if pr.fa("0.36/7"):
        S.shift(s, t, 1); s.pad(t + 20, 2 + 4, 1, hold=30); S.shift(s, t + 80, 0)      # SHIFT + row 2 (track 2), pad 7: its P5
    t = pr.sonda(t + 300, "scrive") + LENTO
    s.pad(t, 12, 0, hold=30); t += 150                # row 1, pad 13: track 1
    if pr.fa("0.36/7"):
        S.shift(s, t, 1); s.ctl(t + 20, S.GC_PAT0 + 1, hold=20); S.shift(s, t + 70, 0)   # SHIFT + the pattern button 2
    t = pr.sonda(t + 300, "copiato") + LENTO
    t = s.steps(t, [1])                              # a step: into P2
    t = pr.sonda(t + 60, "passo")
    v = lambda i, n=1: W("via", i, n, dopo=True)
    pr.riga("0.36/7", "Grid, PERF: SHIFT + un pad dei pattern (viola), poi SHIFT + un tasto dei pattern (copia e scrive)", [
        ["campo", {"sonda": "scrive", "campo": "sel", "op": "==", "v": 2, "dico": "SHIFT + il pad: la traccia 2 scelta"}],
        ["campo", {"sonda": "scrive", "chi": "T2", "campo": "wp", "op": "==", "v": 5, "dico": "che scrive il P5"}],
        ["campo", {"sonda": "scrive", "chi": "T2", "campo": "pat", "op": "==", "v": 1, "dico": "mentre suona il P1"}],
        ["luci", {"sonda": "scrive", "pad": [6, 1], "v": GL["VIOLET"], "dico": "il suo pad e' viola"}],
        ["msg", {"sonda": "copiato", "ha": "P1 COPIED TO P2", "dico": "SHIFT + il tasto 2 dei pattern: la scritta"}],
        ["campo", {"sonda": "copiato", "chi": "T1", "campo": "wp", "op": "==", "v": 2, "dico": "la traccia 1 scrive il P2"}],
        ["campo", {"sonda": "copiato", "chi": "T1", "campo": "pon", "op": "ha", "v": "4/4/", "dico": "il P1 copiato nel P2"}],
        ["luci", {"sonda": "copiato", "ctl": S.GC_PAT0 + 1, "v": GL["VIOLET"], "dico": "il tasto 2 e' viola"}],
        ["campo", {"sonda": "passo", "chi": "T1", "campo": "pon", "op": "ha", "v": "4/5/", "dico": "un passo va nel P2"}],
        ["passi", {"traccia": 1, "win": v(1, 2), "passi": [0, 4, 8, 12], "dico": "e il P1 suona com'era"}]],
        orecchio="i colori sui Launchpad veri")
    _fine(pr, t0 + 4 * BAR + 300)


@prova("g371", "0.37.1: il grid, vista TRACK 3: la scritta di un pad della riga 7 resta com'e'", progetto=None)
def p_g371(pr):
    s = pr.s
    t = _grid(pr, 300)
    t = pr.sonda(t + 100, "via")
    s.tap_btn(t + 20, S.PLAY)                        # (playing: the screen draws its numbers again and again)
    t += 250
    for _ in range(3):                               # the TRACK view's third page
        t = S.view(s, t, S.GC_VTRACK)
    t = pr.sonda(t + 150, "track3") + LENTO
    if pr.fa("0.37.1/1"):
        S.shift(s, t + 20, 1); s.pad(t + 40, 14, 6); S.shift(s, t + 140, 0)      # SHIFT + pad 15 of row 7
    nomi = []
    for k, dt in enumerate((350, 800, 1250)):        # the message stays 1.6 s
        nomi.append("m%d" % k)
        pr.sonda(t + 40 + dt, nomi[-1])
    t = pr.sonda(t + 2600, "dopo")
    pr.riga("0.37.1/1", "Grid, vista TRACK 3: tieni SHIFT e premi un pad della riga 7 mentre la musica gira. Lo schermo dice N STEP "
            "finche' il messaggio non sparisce", [
        ["campo", {"sonda": "track3", "campo": "play", "op": "==", "v": 1, "dico": "la musica gira"}],
        ["uno_di", {"sonde": nomi, "tutti": True, "controllo": ["msg", {"re": "^31 STEP$"}],
                    "dico": "SHIFT + il pad 15: per tutto il suo tempo la scritta e' 31 STEP, sempre uguale"}],
        ["msg", {"sonda": "dopo", "non": "STEP", "dico": "poi sparisce"}]])
    _fine(pr, t + 100, playing=True)


@prova("g37a", "0.37: i tre modi dal grid e dal tablet")
def p_g37a(pr):
    s = pr.s
    t = _remote(pr, 300)                             # the tablet's pages on channel 13
    t = _grid(pr, t, S.GC_VTRACK)
    nomi = []
    for k in range(4):                               # TRACK view, row 4, pad 14: the mode, four times
        if pr.fa("0.37/2"):
            s.pad(t, 13, 3)
        nomi.append("g%d" % (k + 1))
        t = pr.sonda(t + 200, nomi[-1]) + 60
    for val, nome in ((2, "t_drum"), (0, "t_free"), (1, "t_inkey")):          # the tablet's MODE: CC 113 on channel 13
        if pr.fa("0.37/2"):
            s.raw(t, "midi 0xBC 113 %d" % val)
        t = pr.sonda(t + 100, nome) + 40
    modo = lambda sonda, m, dico: ["campo", {"sonda": sonda, "chi": "T1", "campo": "mode", "op": "==", "v": m, "dico": dico}]
    pr.riga("0.37/2", "Grid, vista TRACK, pad 14 della riga 4: FREE, IN KEY, DRUM e di nuovo FREE. Tablet, MODE: tre valori", [
        modo("g1", "F", "il pad: FREE"), modo("g2", "K", "di nuovo: IN KEY"), modo("g3", "D", "di nuovo: DRUM"),
        modo("g4", "F", "e di nuovo FREE (sono tre)"),
        modo("t_drum", "D", "il tablet: DRUM"), modo("t_free", "F", "FREE"), modo("t_inkey", "K", "IN KEY"),
        ["msg", {"sonda": "t_inkey", "ha": "TAB T1: IN KEY", "dico": "la scritta del tablet"}]],
        orecchio="la cella MODE sul tablet vero")
    _fine(pr, t + 100, playing=False)


@prova("t33a", "0.33: i SOLO dal tablet")
def p_t33a(pr):
    s = pr.s
    t = _remote(pr, 300)
    t0, t = _band_play(pr, t)
    v = lambda i, n=2: W("via", i, n, dopo=True)
    tap = lambda tt, cc: (s.raw(tt, "midi 0xBB %d 127" % cc), s.raw(tt + 20, "midi 0xBB %d 0" % cc))
    if pr.fa("0.33/12"):
        tap(int(t0 + 2 * BAR - 4 * STEP), 66)        # SAGGA Mutes, SOLO 3 (channel 12, CC 66)
    t = pr.sonda(int(t0 + 2 * BAR + 2 * STEP), "solo")
    tap(int(t0 + 4 * BAR - 4 * STEP), 79)            # NO SOLO
    t = pr.sonda(int(t0 + 4 * BAR + 2 * STEP), "nosolo")
    altre = [x for x in TUTTE if x != HAT]
    pr.riga("0.33/12", "Dal tablet, SAGGA Mutes: SOLO 3 suona solo la traccia 3, NO SOLO torna", [
        ["msg", {"sonda": "solo", "ha": "T3 SOLO", "dico": "la scritta del SOLO"}],
        ["campo", {"sonda": "solo", "campo": "solo", "op": "==", "v": "0004", "dico": "la traccia 3 in solo"}],
        ["suonano", {"win": v(2, 1), "tracce": [HAT], "tacciono": altre, "dico": "suona solo la traccia 3"}],
        ["campo", {"sonda": "nosolo", "campo": "solo", "op": "==", "v": "0000", "dico": "NO SOLO: nessun solo"}],
        ["suonano", {"win": v(4), "tracce": TUTTE, "dico": "e tornano tutte"}]],
        orecchio="le celle sul tablet vero")
    _fine(pr, t0 + 6 * BAR + 300)


@prova("t35a", "0.35: le quattro manopole di THEORY dal tablet, e i valori che l'FM-1 rimanda")
def p_t35a(pr):
    s = pr.s
    pr.porte = 2
    t = _remote(pr, 300)
    t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    if pr.fa("0.35/7"):
        for cc, val in ((56, 80), (57, 30), (58, 20), (59, 70)):     # SAGGA Live: DENSITY, LISTEN, MUTATE, TENSION
            s.raw(t, "midi 0xBB %d %d" % (cc, val)); t += 70
    t = pr.sonda(t + 100, "tablet") + 500
    t = _glo5(pr, t, [(S.K1, -5)])                   # the panel: DENSITY five clicks down
    t = pr.sonda(t + 100, "pannello")
    t = pr.sonda(t + 700, "dopo")
    val = lambda campo, x, dico: ["campo", {"sonda": "tablet", "campo": campo, "op": "==", "v": x, "dico": dico}]
    pr.riga("0.35/7", "Dal tablet, SAGGA Live: le quattro manopole THEORY, e l'FM-1 che rimanda i suoi valori", [
        val("tld", 80, "DENSITY come la manda il tablet"), val("tll", 30, "LISTEN"), val("tlm", 20, "MUTATE"), val("tlt", 70, "TENSION"),
        ["campo", {"sonda": "pannello", "campo": "tld", "op": "==", "v": 70, "dico": "il pannello riparte da li' (cinque scatti giu')"}],
        ["manda", {"prima": "tablet", "dopo": "dopo", "st": 0xBB, "d1": 56, "v": 70, "due_porte": True,
                   "dico": "l'FM-1 rimanda al tablet il valore nuovo di DENSITY"}]],
        orecchio="le manopole sul tablet vero che si spostano")
    _fine(pr, t + 100, playing=False)


# ============================================================================================ the banco: the regia
# From 0.42 on the rows are the pilot's and the garden's: the Pi answers the FM-1 phrase after phrase. These sessions
# are the banco's (dove="banco"): the panel through the test, the grid's pads on two Launchpads of the banco's through
# the real bridge, and the bridge's regista with the pilot and the garden inside the banco (tools/hub/sagga_banco.py:
# Regia), in a folder made for the round. Here they are played in front of the live simulator (tests/sagga_vivo.py).
FRASE = 4                                            # the phrases of these sessions: 4 bars (the MOVES, K2)
DRUMS_T, BASS_T, MEL_T = [KICK, CLAP, HAT, PERC, OHAT, RIDE], [BASS, RUMBLE], [STAB, PAD]      # TECHNO's band on the set, by group
ROSSO, VERDE = GL["PLAY"], GL["ON"]                  # the AUTO view's lights: passing (2), lit (1)


def _regia_view(pr, t):
    """the bridge attaches; the PERF view's button four times: PERF, SONG, MOVES, AUTO"""
    pr.grid = True
    pr.s.raw(t, "attach"); t += 200
    for _ in range(4):
        t = S.view(pr.s, t, S.GC_VPERF) + 120
    return t + 100


def _band4(pr, t):
    """the set's TECHNO band, phrases of 4 bars, the studio again"""
    s = pr.s
    t = E._band(s, t)
    t = pr.sonda(t + 60, "band")
    t = E._mosse(s, t + 40)
    s.enc(t, S.K2, -2); t += 100
    return E._mosse(s, t)


def F4(da, frase, n=1):
    """a window of whole phrases of 4 bars counted from the PLAY after probe `da`"""
    return W(da, frase, n, FRASE, dopo=True)


def _chi(win, suonano, tacciono, dico):
    return ["suonano", {"win": win, "tracce": suonano, "tacciono": tacciono, "dico": dico}]


@prova("p42a", "0.42: il pilota guida sette frasi, poi OUTRO; il set salvato e la canzone", dove="banco")
def p_p42a(pr):
    s = pr.s
    pr.regia = {"pilota": pr.fa("0.42/1")}           # (the page's switch: IL PILOTA, Acceso)
    if not pr.fa("0.46.4/1"):
        pr.regia["insieme"] = True                   # (0.46.4, the row's "without": the regista's frames back to back, as until 0.46.3)
    t = _band4(pr, 300)
    t = E._mosse(s, t)                               # the player's own energy: 70 (the MOVES, K1 twenty clicks up)
    if pr.fa("0.46.1/3"):
        s.enc(t, S.K1, 20)
    t = E._mosse(s, t + 100)
    t = pr.sonda(t + 60, "mia")
    t = _regia_view(pr, t)
    t = pr.sonda(t + 100, "regia") + LENTO
    if pr.fa("0.42/3"):
        s.pad(t, 1, 0)                               # row 1, pad 2: 5 minutes
    t = pr.sonda(t + 300, "cinque") + LENTO
    if pr.fa("0.42/3", "0.42/4", "0.42/5", "0.42/8", "0.42/9", "0.46.3/1"):
        s.pad(t, 0, 0)                               # pad 1: the pilot on
    t = pr.sonda(t + 300, "acceso") + LENTO
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    at = lambda bar, step=5: int(t0 + bar * BAR + step * STEP)
    pr.riga("0.42/1", "Il pilota acceso dalla pagina del Pi: c'e', e aspetta (pronto)", [
        ["regia", {"sonda": "regia", "chi": "pilota", "campo": "on", "op": "==", "v": False, "dico": "il pilota c'e' e non guida ancora"}],
        ["regia", {"sonda": "regia", "chi": "pilota", "campo": "minutes", "op": "==", "v": 20, "dico": "pronto, con i suoi 20 minuti"}]],
        orecchio="il grid che si spegne un paio di secondi e torna, quando premi Acceso sulla pagina vera")
    pr.riga("0.42/3", "Grid, tasto di PERF quattro volte: lo schermo dice AUTO. Prima riga: pad 2 (5 minuti), poi pad 1. A FM-1 "
            "fermo il pad 1 e' rosso e il 9 (GROOVE) si accende", [
        ["msg", {"sonda": "regia", "ha": "AUTO", "dico": "lo schermo dice AUTO"}],
        ["regia", {"sonda": "cinque", "chi": "pilota", "campo": "minutes", "op": "==", "v": 5, "dico": "il pad 2: 5 minuti"}],
        ["luci", {"sonda": "cinque", "pad": [1, 0], "v": VERDE, "dico": "il pad 2 acceso"}],
        ["regia", {"sonda": "acceso", "chi": "pilota", "campo": "on", "op": "==", "v": True, "dico": "il pad 1: il pilota e' acceso"}],
        ["luci", {"sonda": "acceso", "pad": [0, 0], "v": ROSSO, "dico": "a FM-1 fermo il pad 1 e' rosso"}],
        ["luci", {"sonda": "acceso", "pad": [8, 0], "v": VERDE, "dico": "e il 9 (GROOVE) e' acceso"}]],
        orecchio="i colori sui Launchpad veri")
    # seven phrases: GROOVE 2, DROP 2, BREAK, BUILD, DROP
    for ph in range(7):
        pr.sonda(at(4 * ph), "f%da" % ph)            # the phrase's first bar
        if ph == 5:
            pr.sonda(at(4 * ph + 2), "f5c")          # the BUILD's third bar: the RISER
        if ph == 6:
            pr.sonda(at(4 * ph + 2), "chiesto")      # (OUTRO asked in the seventh phrase's second bar: below)
        pr.sonda(at(4 * ph + 3), "f%dd" % ph)        # ... its last: what comes is in the queue
    tutti = DRUMS_T + BASS_T + MEL_T
    pr.riga("0.42/4", "PLAY, e sette frasi. Due con batteria e basso. Due con tutto: DROP: 2 TRACKS BACK, ENERGY 85. Una senza "
            "batteria e senza basso. Una senza basso, con il rullante che rulla: RISER: T2 ROLLS, ENERGY UP. Poi di nuovo "
            "tutto. I cambi cadono giusti sul primo battito", [
        _chi(F4("via", 0, 2), DRUMS_T + BASS_T, MEL_T, "le prime due frasi: batteria e basso, le melodiche no"),
        ["msg", {"sonda": "f2a", "ha": "DROP: 2 TRACKS BACK, ENERGY 85", "dico": "alla terza la scritta del DROP"}],
        _chi(F4("via", 2, 2), tutti, [], "la terza e la quarta: tutti"),
        _chi(F4("via", 4), MEL_T, DRUMS_T + BASS_T, "la quinta: senza batteria e senza basso"),
        _chi(F4("via", 5), DRUMS_T + MEL_T, BASS_T, "la sesta: senza basso"),
        ["msg", {"sonda": "f5c", "ha": "RISER: T2 ROLLS, ENERGY UP", "dico": "con la scritta del RISER"}],
        ["per_battuta", {"traccia": CLAP, "win": W("via", 22, 2, dopo=True), "conti": [[">=", 8], [">=", 16]], "dico": "e il rullante che rulla"}],
        ["msg", {"sonda": "f6a", "ha": "DROP: 2 TRACKS BACK, ENERGY 85", "dico": "alla settima di nuovo il DROP"}],
        _chi(F4("via", 6), tutti, [], "la settima: di nuovo tutti"),
        ["passi", {"traccia": STAB, "win": W("via", 7, 1, dopo=True), "passi": list(range(16)), "come": "nessuno",
                   "dico": "prima del cambio le melodiche non anticipano (l'ultima battuta della seconda frase)"}],
        ["note", {"traccia": STAB, "win": W("via", 8, 1, dopo=True), "op": ">", "n": 0, "dico": "ed entrano giuste dalla prima battuta della terza"}],
        ["note", {"traccia": KICK, "win": W("via", 16, 4, dopo=True), "op": "==", "n": 0, "dico": "la cassa esce giusta sul primo battito della quinta"}]],
        orecchio="come suonano i cambi")
    pr.riga("0.42/5", "Nell'ultima battuta di una frase lo schermo dice cosa arriva (QUEUED: MELODIC PLAYS). Sul grid la sezione che "
            "suona e' accesa e quella che arriva e' rossa. La pagina del Pi dice guida, la frase e la sezione", [
        ["msg", {"sonda": "f3d", "ha": "QUEUED: MELODIC PLAYS", "dico": "nell'ultima battuta della quarta frase: cosa arriva"}],
        ["msg", {"sonda": "f4d", "ha": "QUEUED: DRUMS + MELODIC PLAY", "dico": "e in quella della quinta"}],
        ["luci", {"sonda": "f3a", "pad": [9, 0], "v": VERDE, "dico": "sul grid la sezione che suona (DROP, pad 10) e' accesa"}],
        ["luci", {"sonda": "f3a", "pad": [10, 0], "v": ROSSO, "dico": "e quella che arriva (BREAK, pad 11) e' rossa"}],
        ["regia", {"sonda": "f3a", "chi": "pilota", "campo": "section", "op": "==", "v": "DROP", "dico": "la pagina: la sezione"}],
        ["regia", {"sonda": "f3a", "chi": "pilota", "campo": "coming", "op": "==", "v": "BREAK", "dico": "quella che arriva"}],
        ["regia", {"sonda": "f3a", "chi": "pilota", "campo": "phrase", "op": "==", "v": 4, "dico": "la frase (la quarta)"}],
        ["regia", {"sonda": "f3a", "chi": "pilota", "campo": "phrases", "op": "==", "v": 40, "dico": "di 40 (5 minuti a 128 BPM, frasi di 4)"}],
        ["regia", {"sonda": "f3a", "chi": "pilota", "campo": "on", "op": "==", "v": True, "dico": "e che guida"}]])
    # OUTRO asked in the seventh phrase: the eighth is the end
    if pr.fa("0.42/8", "0.42/9", "0.46.3/1"):
        s.pad(at(25, 0), 12, 0)                      # row 1, pad 13
    pr.sonda(at(28), "f7a")
    pr.sonda(at(31), "f7d")
    stop = t0 + 32 * BAR
    t = pr.sonda(int(stop + 700), "fermato") + LENTO
    pr.riga("0.42/8", "Prima riga, pad 13 (OUTRO). Alla frase dopo restano le melodiche e l'energia scende. A fine frase l'FM-1 si "
            "ferma da solo (STOP AT THE END OF THE BAR) e il pad 1 si spegne", [
        ["regia", {"sonda": "chiesto", "chi": "pilota", "campo": "coming", "op": "==", "v": "OUTRO", "dico": "il pad 13: arriva OUTRO"}],
        _chi(F4("via", 7), MEL_T, DRUMS_T + BASS_T, "alla frase dopo restano le melodiche"),
        ["cambia", {"prima": "f6d", "dopo": "f7d", "campo": "en", "op": "<", "dico": "l'energia scende"}],
        ["campo", {"sonda": "f7d", "campo": "en", "op": "<=", "v": 5, "dico": "fino a zero"}],
        ["msg", {"sonda": "f7d", "ha": "STOP AT THE END OF THE BAR", "dico": "la scritta dello stop"}],
        ["campo", {"sonda": "fermato", "campo": "play", "op": "==", "v": 0, "dico": "a fine frase l'FM-1 si ferma da solo"}],
        ["regia", {"sonda": "fermato", "chi": "pilota", "campo": "on", "op": "==", "v": False, "dico": "il pilota ha finito"}],
        ["luci", {"sonda": "fermato", "pad": [0, 0], "op": "!=", "v": [VERDE, ROSSO], "dico": "e il pad 1 e' spento"}]])
    # SAVE THE SET; the energy is the player's again four bars after the stop; the song
    if pr.fa("0.42/9", "0.46.3/1"):
        s.press(t, S.SAVE); s.tap_key(t + 40, S.wk(15)); s.release(t + 140, S.SAVE)
    t = pr.sonda(t + 300, "salvato")
    t = pr.sonda(int(stop + 4 * BAR + 1500), "energia")
    if pr.fa("0.42/9", "0.46.3/1"):
        s.press(t, S.HOME); s.tap_btn(t + 40, S.GLO); s.release(t + 140, S.HOME)       # HOME + GLO: the song
    t = pr.sonda(t + 300, "canzone")
    s.tap_btn(t + 20, S.PLAY); t1 = t + 20
    pr.sonda(int(t1 + 12 * BAR + 300), "battuta")
    t = pr.sonda(int(t1 + 32 * BAR + 300), "ultima")  # 0.46.3: the song to its end - its last section is OUTRO's phrase (bars 29-32)
    s.tap_btn(t + 20, S.PLAY); t += 300
    s.press(t, S.HOME); s.tap_btn(t + 40, S.GLO); s.release(t + 140, S.HOME); t += 300   # ... off again
    pr.riga("0.42/9", "SAVE + bianco 16: SET SAVED: n SCENES AND THE SONG. L'energia torna da sola quella che avevi, quattro "
            "battute dopo lo stop. Poi HOME + GLO e PLAY: la canzone rifa' le sezioni, chi suona e per quanto", [
        ["msg", {"sonda": "salvato", "re": "SET SAVED: [0-9]+ SCENES AND THE SONG", "dico": "la scritta del set salvato"}],
        ["campo", {"sonda": "fermato", "campo": "en", "op": "<=", "v": 5, "dico": "dopo lo stop l'energia e' ancora quella dell'OUTRO"}],
        ["cambia", {"prima": "mia", "dopo": "energia", "campo": "en", "come": "uguale", "dico": "quattro battute dopo e' tornata quella che avevi"}],
        ["detto", {"chi": "pilota", "ha": "the energy is the player's again", "dico": "il pilota la rida'"}],
        ["msg", {"sonda": "canzone", "re": "^SONG 1/[0-9]+ SCENE 1", "dico": "HOME + GLO: la canzone"}],
        _chi(F4("canzone", 0, 2), DRUMS_T + BASS_T, MEL_T, "la canzone: due frasi con batteria e basso"),
        _chi(F4("canzone", 2), tutti, [], "poi tutti"),
        ["stesso", {"tracce": [KICK, BASS, STAB], "a": F4("canzone", 2), "b": F4("via", 2), "dico": "come li avevi sentiti con il pilota"}]],
        orecchio="come suona la canzone salvata (i RISER, i DROP e l'energia non ci sono: e' cosi')")
    pr.riga("0.46.3/1", "L'OUTRO e' nella canzone. Dopo un brano del pilota finito con OUTRO, SAVE + bianco 16 conta una scena in "
            "piu' di prima (in questo brano SET SAVED: 6 SCENES AND THE SONG: fino alla 0.46.2 erano 5). HOME + GLO e PLAY, fino "
            "in fondo: l'ultima frase della canzone e' quella dell'OUTRO, solo le melodiche", [
        ["msg", {"sonda": "salvato", "ha": "SET SAVED: 6 SCENES AND THE SONG", "dico": "il set salvato: sei scene, con quella dell'OUTRO"}],
        ["msg", {"sonda": "canzone", "re": "^SONG 1/6 SCENE 1", "dico": "HOME + GLO: la canzone, di sei pezzi"}],
        _chi(F4("canzone", 6), tutti, [], "la settima frase della canzone: tutti (l'ultimo DROP)"),
        _chi(F4("canzone", 7), MEL_T, DRUMS_T + BASS_T, "e l'ottava, l'ultima, e' la frase dell'OUTRO: solo le melodiche")],
        orecchio="come suona la fine della canzone (nella canzone l'OUTRO ha l'energia che hai tu: non scende come con il pilota)")
    pr.riga("0.46.1/3", "L'energia. Segna l'energia che hai (MOVES, K1). Fai fare al pilota un brano fino all'OUTRO. Quattro battute "
            "dopo lo stop l'energia e' tornata quella", [
        ["campo", {"sonda": "mia", "campo": "en", "op": "==", "v": 70, "dico": "la tua energia: 70"}],
        ["campo", {"sonda": "f0d", "campo": "en", "op": "==", "v": 35, "dico": "il pilota la porta dove vuole la sezione (GROOVE: 35)"}],
        ["campo", {"sonda": "fermato", "campo": "en", "op": "<=", "v": 5, "dico": "l'OUTRO la lascia a zero"}],
        ["campo", {"sonda": "energia", "campo": "en", "op": "==", "v": 70, "dico": "quattro battute dopo lo stop e' tornata a 70"}]],
        orecchio="niente: spento a meta' brano l'energia torna subito, e lo guarda la riga 0.42/10")
    pr.riga("0.46.4/1", "I messaggi del pilota arrivano tutti. Fai fare al pilota un brano fino all'OUTRO: nel BREAK l'energia "
            "scende a 40 (MOVES, K1: fino alla 0.46.3 sull'FM-1 vero restava a 85), nel BUILD riparte da li' e sale, "
            "nell'OUTRO va a zero", [
        ["campo", {"sonda": "f4d", "campo": "en", "op": "==", "v": 40, "dico": "nel BREAK l'energia scende a 40"}],
        ["campo", {"sonda": "f5a", "campo": "en", "op": "<=", "v": 60, "dico": "nel BUILD riparte da li'"}],
        ["campo", {"sonda": "f5d", "campo": "en", "op": "==", "v": 100, "dico": "e sale fino a 100"}],
        ["campo", {"sonda": "f7d", "campo": "en", "op": "<=", "v": 5, "dico": "nell'OUTRO va a zero"}],
        ["conto", {"dove": "conti", "campo": "usb.sx_missed", "op": "==", "v": 0, "nome": "messaggi del Pi che l'FM-1 non ha preso",
                   "dico": "l'FM-1 ha preso ogni messaggio che il Pi gli ha mandato"}],
        ["conto", {"dove": "regia", "campo": "persi", "op": "==", "v": 0, "nome": "mosse lasciate perdere dal regista",
                   "dico": "e il regista non ha lasciato perdere nessuna mossa"}]],
        orecchio="il BREAK che si svuota davvero: piu' rado e piu' piano, non solo senza batteria e basso")
    pr.riga("0.46.1/1", "Lo schermo dell'FM-1 dice SAGGA SEQ " + S.FW_VERSION, [
        ["versione", {"v": S.FW_VERSION, "o": ["test"], "dico": "la versione che l'FM-1 dice di se'"}]],
        orecchio="la pagina del Pi, che in alto dice SAGGA HUB e il numero del Pi", fisso=True)
    _fine(pr, t + 100, playing=False)


@prova("v463", "0.46.3: lo stop a fine battuta a meta' frase e sul confine di una frase; il set salvato; BACK da fermo")
def p_v463(pr):
    """THE PHRASE THAT ENDED AT THE STOP IS IN THE JOURNEY (firmware 0.46.3: vg_stop_line), by hand - no Pi. Two stops
    with FX + black 10: one asked inside a phrase (as ever: that phrase is not the journey's), one asked in a phrase's
    last bar (the phrase is in the trail: SAVE + white 16 has it, the song ends with it)"""
    s = pr.s
    t = _band4(pr, 300)
    t = E._mosse(s, t + 40)                          # the MOVES: the white keys are the mutes
    t = pr.sonda(t + 60, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    at = lambda bar, step=5: int(t0 + bar * BAR + step * STEP)
    tutti = DRUMS_T + BASS_T + MEL_T
    senza_stab = [x for x in tutti if x != STAB]

    def stop_a_fine_battuta(tm):
        s.press(tm, S.FX); s.tap_key(tm + 40, S.bk(9)); s.release(tm + 140, S.FX)      # FX + black 10

    def salva(tm):
        s.press(tm, S.SAVE); s.tap_key(tm + 40, S.wk(15)); s.release(tm + 140, S.SAVE)  # SAVE + white 16

    # ---- the first phrase whole; the stop asked in the SECOND bar of the second: inside the phrase
    if pr.fa("0.46.3/2"):
        stop_a_fine_battuta(at(5))
    pr.sonda(at(5, 9), "chiesto1")
    t = pr.sonda(int(t0 + 6 * BAR + 700), "fermato1") + LENTO
    if pr.fa("0.46.3/2"):
        salva(t)
    t = pr.sonda(t + 300, "salvato1") + LENTO
    pr.riga("0.46.3/2", "Uno stop a meta' frase e' come prima. MOVES, frasi di 4. PLAY, lascia passare la prima frase; nella "
            "seconda battuta della seconda frase FX + nero 10. L'FM-1 si ferma a fine battuta. SAVE + bianco 16: SET SAVED: 1 "
            "SCENES AND THE SONG - la frase tagliata non c'e'", [
        ["msg", {"sonda": "chiesto1", "ha": "STOP AT THE END OF THE BAR", "dico": "la scritta dello stop"}],
        ["campo", {"sonda": "fermato1", "campo": "play", "op": "==", "v": 0, "dico": "a fine battuta l'FM-1 e' fermo"}],
        ["note", {"traccia": KICK, "win": W("via", 5, 1, dopo=True), "op": ">", "n": 0, "dico": "la battuta dello stop suona fino in fondo"}],
        ["msg", {"sonda": "salvato1", "ha": "SET SAVED: 1 SCENES AND THE SONG", "dico": "il set salvato ha una scena: la prima frase"}]])
    # ---- PLAY again: a phrase whole; in the next the STAB out (white 9); the stop asked in its LAST bar: on the line
    t = pr.sonda(t + 100, "riparte")
    s.tap_btn(t + 20, S.PLAY); t1 = t + 20
    at1 = lambda bar, step=5: int(t1 + bar * BAR + step * STEP)
    if pr.fa("0.46.3/3", "0.46.3/4"):
        s.tap_key(at1(4, 2), S.wk(STAB - 1))
    pr.sonda(at1(4, 9), "fuori")
    if pr.fa("0.46.3/3", "0.46.3/4"):
        stop_a_fine_battuta(at1(7))
    pr.sonda(at1(7, 9), "chiesto2")
    t = pr.sonda(int(t1 + 8 * BAR + 700), "fermato2") + LENTO
    if pr.fa("0.46.3/3"):
        salva(t)
    t = pr.sonda(t + 300, "salvato2") + LENTO
    # ---- stopped there: BACK (black 9) and NOW (black 11)
    if pr.fa("0.46.3/4"):
        s.tap_key(t, S.bk(MOSSA["BACK"])); t += 200
    t = pr.sonda(t + 100, "indietro") + LENTO
    if pr.fa("0.46.3/4"):
        s.tap_key(t, S.bk(MOSSA["ADESSO"])); t += 200
    t = pr.sonda(t + 100, "tornata") + LENTO
    # ---- the song: HOME + GLO, PLAY - twelve bars
    if pr.fa("0.46.3/3"):
        s.press(t, S.HOME); s.tap_btn(t + 40, S.GLO); s.release(t + 140, S.HOME)
    t = pr.sonda(t + 300, "canzone")
    s.tap_btn(t + 20, S.PLAY); t2 = t + 20
    t = pr.sonda(int(t2 + 12 * BAR + 300), "ultima")
    s.tap_btn(t + 20, S.PLAY); t += 300
    s.press(t, S.HOME); s.tap_btn(t + 40, S.GLO); s.release(t + 140, S.HOME); t += 300   # ... off again
    pr.riga("0.46.3/3", "Lo stop sul confine di una frase: la frase e' nel viaggio. PLAY di nuovo, lascia passare una frase; "
            "nella frase dopo togli lo STAB (MOVES, bianco 9), e nella sua ULTIMA battuta FX + nero 10. L'FM-1 si ferma a fine "
            "frase. SAVE + bianco 16: SET SAVED: 2 SCENES AND THE SONG (fino alla 0.46.2: 1). HOME + GLO e PLAY: la canzone fa "
            "due frasi con tutti e poi quella senza lo STAB", [
        ["campo", {"sonda": "fuori", "campo": "mute", "op": "==", "v": "%04X" % (1 << (STAB - 1)), "dico": "lo STAB (traccia 9) e' fuori"}],
        ["msg", {"sonda": "chiesto2", "ha": "STOP AT THE END OF THE BAR", "dico": "la scritta dello stop"}],
        ["campo", {"sonda": "fermato2", "campo": "play", "op": "==", "v": 0, "dico": "a fine frase l'FM-1 e' fermo"}],
        ["msg", {"sonda": "salvato2", "ha": "SET SAVED: 2 SCENES AND THE SONG", "dico": "il set salvato ha due scene: c'e' anche la frase finita con lo stop"}],
        ["msg", {"sonda": "canzone", "re": "^SONG 1/2 SCENE 1", "dico": "HOME + GLO: la canzone, di due pezzi"}],
        _chi(F4("canzone", 0, 2), tutti, [], "la canzone: due frasi con tutti"),
        _chi(F4("canzone", 2), senza_stab, [STAB], "e la terza e' la frase finita con lo stop: senza lo STAB")],
        orecchio="come suona la canzone salvata")
    pr.riga("0.46.3/4", "BACK da fermo, dopo quello stop, fa quello che faceva. MOVES, nero 9: QUEUED: BACK 1 PHRASE. Nero "
            "11: NOW: DONE, e torna la frase di prima - lo STAB c'e' di nuovo", [
        ["campo", {"sonda": "fermato2", "campo": "mute", "op": "==", "v": "%04X" % (1 << (STAB - 1)), "dico": "da fermo lo STAB e' ancora fuori"}],
        ["msg", {"sonda": "indietro", "ha": "QUEUED: BACK 1 PHRASE", "dico": "la scritta di BACK"}],
        ["msg", {"sonda": "tornata", "ha": "NOW: DONE", "dico": "la scritta di NOW"}],
        ["campo", {"sonda": "tornata", "campo": "mute", "op": "==", "v": "0000", "dico": "e' tornata la frase di prima: lo STAB c'e' di nuovo"}]])
    _fine(pr, t + 100, playing=False)


def _pilota_acceso(pr, t):
    """AUTO, row 1: 5 minutes, the pilot on; a look; PLAY -> (the time of PLAY, a function: the time of a bar's step)"""
    s = pr.s
    t = _regia_view(pr, t)
    s.pad(t, 1, 0); t += 250
    s.pad(t, 0, 0); t += 250
    t = pr.sonda(t + 100, "acceso") + LENTO
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY)
    t0 = t + 20
    return t0, (lambda bar, step=5: int(t0 + bar * BAR + step * STEP))


@prova("p42b", "0.42: il pilota e le mani: un muto tuo, spento e riacceso mentre suona, Spento dalla pagina", dove="banco")
def p_p42b(pr):
    s = pr.s
    pr.regia = {"pilota": True}
    t = _band4(pr, 300)
    t0, at = _pilota_acceso(pr, t)
    tutti = DRUMS_T + BASS_T + MEL_T
    # the third phrase (DROP, bars 9-12): the hat out by hand, from the MOVES (white 3)
    if pr.fa("0.42/6"):
        tm = E._mosse(s, at(9, 0))
        s.tap_key(tm, S.wk(2)); tm += 150
        E._mosse(s, tm)
    pr.sonda(at(9, 9), "hat_fuori")
    for ph in range(3, 9):
        pr.sonda(at(4 * ph), "f%da" % ph)
    pr.riga("0.42/6", "Durante un DROP togli tu l'hat (MOVES, bianco 3). Nel BUILD che viene resta fuori. Rientra con la "
            "mossa DROP della sezione DROP dopo", [
        ["regia", {"sonda": "hat_fuori", "chi": "pilota", "campo": "section", "op": "==", "v": "DROP", "dico": "siamo in un DROP"}],
        ["campo", {"sonda": "hat_fuori", "campo": "mute", "op": "==", "v": "0004", "dico": "l'hat (traccia 3) e' fuori"}],
        ["regia", {"sonda": "f5a", "chi": "pilota", "campo": "section", "op": "==", "v": "BUILD", "dico": "il BUILD che viene"}],
        _chi(F4("via", 5), [KICK, CLAP, PERC] + MEL_T, [HAT] + BASS_T, "nel BUILD suona la batteria, l'hat resta fuori"),
        ["msg", {"sonda": "f6a", "ha": "DROP: 3 TRACKS BACK, ENERGY 85", "dico": "la mossa DROP della sezione DROP dopo riporta tre tracce (basso, rumble, hat)"}],
        _chi(F4("via", 6), tutti, [], "e l'hat rientra con tutti")])
    # the tenth phrase (BREAK, bars 37-40): the pilot off; the eleventh: on again while it plays; the twelfth: it leads
    pr.sonda(at(36), "f9a")
    if pr.fa("0.42/10"):
        s.pad(at(37, 0), 0, 0)
    pr.sonda(at(37, 9), "spento")
    pr.sonda(at(38), "f9c")
    pr.sonda(at(40), "f10a")
    if pr.fa("0.42/10"):
        s.pad(at(41, 0), 0, 0)
    pr.sonda(at(41, 9), "riacceso")
    pr.sonda(at(43), "f10d")
    pr.sonda(at(44), "f11a")
    pr.riga("0.42/10", "Spegni il pilota a meta' (pad 1): alla battuta dopo rientrano tutti. Riaccendilo mentre suona: e' rosso "
            "fino alla frase dopo, poi parte", [
        ["campo", {"sonda": "f9a", "campo": "mute", "op": "==", "v": "087F", "dico": "nel BREAK batteria e basso sono fuori"}],
        ["regia", {"sonda": "spento", "chi": "pilota", "campo": "on", "op": "==", "v": False, "dico": "il pad 1: il pilota e' spento"}],
        ["campo", {"sonda": "f9c", "campo": "mute", "op": "==", "v": "0000", "dico": "alla battuta dopo rientrano tutti"}],
        ["note", {"traccia": KICK, "win": W("via", 38, 2, dopo=True), "op": ">=", "n": 8, "dico": "e la cassa suona"}],
        ["cambia", {"prima": "band", "dopo": "f10a", "campo": "en", "come": "uguale", "dico": "e l'energia torna quella che avevi, entro la frase"}],
        ["regia", {"sonda": "riacceso", "chi": "pilota", "campo": "armed", "op": "==", "v": True, "dico": "riacceso mentre suona: aspetta la frase dopo"}],
        ["luci", {"sonda": "riacceso", "pad": [0, 0], "v": ROSSO, "dico": "il pad 1 e' rosso"}],
        _chi(F4("via", 10), tutti, [], "fino alla frase dopo suonano tutti"),
        ["regia", {"sonda": "f11a", "chi": "pilota", "campo": "armed", "op": "==", "v": False, "dico": "alla frase dopo parte"}],
        ["regia", {"sonda": "f11a", "chi": "pilota", "campo": "section", "op": "==", "v": "GROOVE", "dico": "dal GROOVE"}],
        ["campo", {"sonda": "f11a", "campo": "mute", "op": "==", "v": "0300", "dico": "le melodiche fuori"}]])
    # the page: IL PILOTA, Spento - the bridge starts again without it
    if pr.fa("0.42/11"):
        s.raw(at(45, 0), "regia pilota spento")
    pr.sonda(at(45, 9), "pagina")
    pr.sonda(at(46), "f11c")
    pr.riga("0.42/11", "Pagina del Pi, IL PILOTA, Spento. Il grid riparte e la prima riga di AUTO resta spenta", [
        # (0.46.4: by its lights. Until 0.46.3 the row read the screen's last words, GRID ATTACHED - but the moves that bring
        #  the tracks back come a moment later and write over them: on the FM-1, which takes the Pi's frames a pass of its
        #  loop after they come, the screen said NOW: AT THE NEXT BAR, and so does the simulator now that it takes them so)
        ["manda", {"prima": "f11a", "dopo": "pagina", "st": 0x9F, "quanti": 100, "dico": "il grid riparte: l'FM-1 riaccende tutte le sue luci"}],
        ["regia", {"sonda": "pagina", "chi": "pilota", "campo": "on", "op": "manca", "dico": "il pilota non c'e' piu'"}],
        ["regia", {"sonda": "pagina", "chi": "led", "campo": "0", "op": "==", "v": "[0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]",
                   "dico": "la prima riga di AUTO e' spenta"}],
        ["campo", {"sonda": "f11c", "campo": "mute", "op": "==", "v": "0000", "dico": "e le tracce che la sua sezione teneva fuori rientrano"}],
        ["cambia", {"prima": "band", "dopo": "f11c", "campo": "en", "come": "uguale", "dico": "con l'energia che avevi"}]],
        orecchio="il grid vero che si spegne e torna")
    _fine(pr, at(48, 2), playing=True)


# ---- the garden (0.44-0.46.1). Its set: DUB's band, phrases of 4 bars (the sheet's "Prepara il set"). What the garden
# makes is its own every time (its worker draws lots): the rows ask what must hold whatever it draws
VELOCE = 5.0                                         # the live simulator against the wall's clock, with the garden's worker
D_KICK, D_HAT, D_BASS, D_LEAD, D_CHORD, D_PAD = 1, 3, 6, 8, 9, 10      # DUB's band on the set


def _giardino(pr, t, clima=None, pilota=False, genere=11):
    """the garden on (the page's switch), DUB's band, phrases of 4, the AUTO view; a look ("pronto"), PLAY ->
    (the time of PLAY, a function: the time of a bar's step)"""
    s = pr.s
    pr.regia = {"giardino": True, "pilota": bool(pilota)}
    if clima:
        pr.regia["clima"] = dict(clima)
    pr.passo = VELOCE
    if genere:
        t = _genre(pr, t, genere)
    t = _band4(pr, t)
    t = _regia_view(pr, t)
    t = pr.sonda(t + 600, "pronto") + LENTO
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY)
    t0 = t + 20
    return t0, (lambda bar, step=8: int(t0 + bar * BAR + step * STEP))


def _frasi(pr, at, da, a, quali="ad"):
    """a look in bars of every phrase from `da` to `a` (a: its first bar, b, c, d: its last) -> the names, by phrase"""
    out = {}
    for ph in range(da, a + 1):
        out[ph] = []
        for q in quali:
            n = "f%d%s" % (ph, q)
            pr.sonda(at(4 * ph + "abcd".index(q)), n)
            out[ph].append(n)
    return out


def _g(sonda, traccia, campo, op, v, dico):
    return ["regia", {"sonda": sonda, "traccia": traccia, "campo": campo, "op": op, "v": v, "dico": dico}]


@prova("g44a", "0.44: il giardino prende l'hat; BACK; lo stop", dove="banco")
def p_g44a(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0} if pr.fa("0.44/2") else None)
    if not pr.fa("0.44/2"):
        pr.regia["giardino"] = False
    pr.riga("0.44/2", "Pagina del Pi, IL GIARDINO, Acceso: il riquadro dice aspetta PLAY", [
        ["regia", {"sonda": "pronto", "chi": "giardino", "campo": "on", "op": "==", "v": True, "dico": "il giardino c'e'"}],
        ["regia", {"sonda": "pronto", "chi": "giardino", "campo": "playing", "op": "==", "v": False, "dico": "e aspetta PLAY"}],
        ["regia", {"sonda": "pronto", "chi": "led", "campo": "1.12", "op": "==", "v": 1, "dico": "sulla seconda riga AUTO (pad 13) e' acceso"}],
        ["regia", {"sonda": "pronto", "chi": "led", "campo": "1.13", "op": "==", "v": 1, "dico": "e il MUTATE (pad 14)"}]],
        orecchio="il grid vero che riparte quando premi Acceso sulla pagina")
    # two phrases as written; in the third the hat is given to the garden (row 2, pad 3)
    if pr.fa("0.44/4", "0.44/12"):
        s.pad(at(8, 2), 2, 1)
    _frasi(pr, at, 0, 2, "abd")
    pr.sonda(at(12), "f3a")
    # the fourth phrase: BACK (the MOVES, black 9)
    tm = E._mosse(s, at(13, 0))
    if pr.fa("0.44/5"):
        s.tap_key(tm, S.bk(MOSSA["BACK"]))
    pr.sonda(tm + 210, "indietro")
    E._mosse(s, tm + 400)
    pr.sonda(at(15), "f3d")
    dopo = _frasi(pr, at, 4, 9, "ad")
    poi = [n for ph in range(5, 10) for n in dopo[ph]]
    pr.riga("0.44/4", "PLAY, due frasi, poi AUTO, seconda riga, pad 3 (l'hat). Il pad diventa rosso e lo schermo dice GARDEN: T3 P2 "
            "WRITTEN. Nell'ultima battuta della frase lo SWAP e' in coda. Alla frase dopo l'hat cambia e il pad resta acceso", [
        ["uno_di", {"sonde": ["f2a", "f2b"], "controllo": ["msg", {"ha": "GARDEN: T3 P2 WRITTEN"}], "dico": "lo schermo dice che il pattern e' scritto nel P2"}],
        ["luci", {"sonda": "f2b", "pad": [2, 1], "v": ROSSO, "dico": "il pad 3 della seconda riga e' rosso"}],
        ["campo", {"sonda": "f2b", "chi": "T3", "campo": "pon", "parte": 1, "op": ">", "v": 0, "dico": "nel P2 c'e' il pattern nuovo"}],
        ["campo", {"sonda": "f2d", "chi": "T3", "campo": "pat", "op": "==", "v": 1, "dico": "fino a fine frase suona ancora il tuo P1"}],
        _g("f2d", 3, "next", "==", "in coda", "nell'ultima battuta lo SWAP e' in coda"),
        ["campo", {"sonda": "f3a", "chi": "T3", "campo": "pat", "op": "==", "v": 2, "dico": "alla frase dopo l'hat suona il P2"}],
        ["stesso", {"traccia": D_HAT, "a": F4("via", 3), "b": F4("via", 0), "come": "diverso", "dico": "e si sente cambiato"}],
        ["luci", {"sonda": "f3a", "pad": [2, 1], "v": VERDE, "dico": "il pad resta acceso"}],
        ["campo", {"sonda": "f3a", "chi": "T3", "campo": "pon", "parte": 0, "op": "==", "v": 17, "dico": "il tuo P1 e' rimasto com'era"}]],
        orecchio="come suona il pattern nuovo")
    pr.riga("0.44/5", "BACK subito dopo (MOVES, nero 9): QUEUED: BACK 1 PHRASE. Alla frase dopo torna il tuo pattern. Quello che "
            "hai rimandato indietro non torna piu'", [
        ["msg", {"sonda": "indietro", "ha": "QUEUED: BACK 1 PHRASE", "dico": "la scritta di BACK"}],
        ["campo", {"sonda": "f4a", "chi": "T3", "campo": "pat", "op": "==", "v": 1, "dico": "alla frase dopo torna il tuo P1"}],
        ["stesso", {"traccia": D_HAT, "a": F4("via", 4), "b": F4("via", 0), "dico": "e suona come all'inizio"}],
        ["detto", {"chi": "giardino", "ha": "sent back by the player", "dico": "il giardino sa che l'hai rimandato indietro"}],
        ["uno_di", {"sonde": poi, "tutti": True, "controllo": ["campo", {"chi": "T3", "campo": "pat", "op": "!=", "v": 2}],
                    "dico": "nelle frasi dopo il P2 non torna piu'"}],
        ["uno_di", {"sonde": poi, "controllo": ["campo", {"chi": "T3", "campo": "pon", "parte": 2, "op": ">", "v": 0}],
                    "dico": "e il giardino ne fa nascere un altro, in un altro posto (P3)"}]])
    pr.riga("0.44/12", "Il tempo: quando un pad della seconda riga e' rosso l'FM-1 e il Pi si passano un pattern intero: la cassa "
            "inciampa?", [
        ["luci", {"sonda": "f2b", "pad": [2, 1], "v": ROSSO, "dico": "il pad e' rosso: il pattern passa"}],
        ["tempo", {"win": W("via", 8, 8, dopo=True), "dico": "il clock non inciampa mentre il pattern passa"}],
        ["stesso", {"traccia": D_KICK, "a": F4("via", 2), "b": F4("via", 0), "dico": "la cassa suona gli stessi colpi"}],
        ["anticipo", {"traccia": D_KICK, "win": W("via", 8, 8, dopo=True), "tick": 0, "dico": "tutti sul loro passo"}]],
        orecchio="se lo senti inciampare con le tue orecchie, dimmelo: qui e' misurato sul clock")
    # the stop: the garden's box says "aspetta PLAY"
    t = pr.sonda(at(40, 2), "battuta")
    if pr.fa("0.46.1/6"):
        s.tap_btn(t + 20, S.PLAY)
    t = pr.sonda(t + 700, "fermo")
    pr.riga("0.46.1/6", "Lo stop. Ferma la musica: il riquadro del giardino dice aspetta PLAY", [
        ["regia", {"sonda": "f9d", "chi": "giardino", "campo": "playing", "op": "==", "v": True, "dico": "mentre suona il giardino lo sa"}],
        ["regia", {"sonda": "fermo", "chi": "giardino", "campo": "playing", "op": "==", "v": False, "dico": "fermata la musica dice subito aspetta PLAY"}]])
    if not pr.fa("0.46.1/6"):
        s.tap_btn(t + 600, S.PLAY)                   # (after the look at the page, which comes a quarter of a second after the probe)


@prova("g44b", "0.44: sul giardino vinci tu: un pattern lanciato a mano, un passo scritto, il solo", dove="banco")
def p_g44b(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0})
    s.pad(at(8, 2), 2, 1)                            # the third phrase: the hat to the garden
    _frasi(pr, at, 0, 2, "ad")
    pr.sonda(at(12), "f3a")
    tm = at(13, 0)                                   # the fourth: HOME + white 3 (track 3), HOME + black 1 (its pattern 1)
    if pr.fa("0.44/6"):
        s.press(tm, S.HOME); s.tap_key(tm + 40, S.wk(2)); s.tap_key(tm + 140, S.bk(0)); s.release(tm + 240, S.HOME)
    pr.sonda(tm + 500, "lanciato")
    pr.sonda(at(15), "f3d")
    _frasi(pr, at, 4, 5, "ad")
    pr.riga("0.44/6", "Lancia tu un pattern sulla traccia 3 mentre il giardino la tiene (HOME + bianco 3, poi HOME + un nero): "
            "parte il tuo, e per un po' il giardino non lo cambia", [
        ["campo", {"sonda": "f3a", "chi": "T3", "campo": "pat", "op": "==", "v": 2, "dico": "l'hat suona il pattern del giardino (P2)"}],
        ["msg", {"sonda": "lanciato", "ha": "T3 PATTERN 1 AT THE QUANTISE", "dico": "la scritta del tuo lancio"}],
        ["campo", {"sonda": "f3d", "chi": "T3", "campo": "pat", "op": "==", "v": 1, "dico": "alla QUANTISE parte il tuo P1"}],
        ["uno_di", {"sonde": ["f4a", "f4d"], "tutti": True, "controllo": ["campo", {"chi": "T3", "campo": "pat", "op": "==", "v": 1}],
                    "dico": "e per tutta la frase dopo il giardino non lo cambia"}],
        ["stesso", {"traccia": D_HAT, "a": F4("via", 4), "b": F4("via", 0), "dico": "suona il tuo, com'era"}],
        ["regia", {"sonda": "f4a", "traccia": 3, "c'e'": True, "dico": "la traccia resta del giardino"}]])
    # the seventh phrase: a step written on track 3
    pr.sonda(at(24), "f6a")
    tm = at(25, 0)
    if pr.fa("0.44/7"):
        s.tap_key(tm, S.wk(13))
    pr.sonda(tm + 500, "passo")
    pr.riga("0.44/7", "Scrivi un passo sulla traccia 3: il pad 3 si spegne e la traccia e' tua", [
        ["regia", {"sonda": "f6a", "traccia": 3, "c'e'": True, "dico": "prima la traccia e' del giardino"}],
        ["regia", {"sonda": "f6a", "chi": "led", "campo": "1.2", "op": ">=", "v": 1, "dico": "e il suo pad e' acceso"}],
        ["cambia", {"prima": "f6a", "dopo": "passo", "chi": "T3", "campo": "pon", "come": "diverso", "dico": "il passo e' scritto"}],
        ["regia", {"sonda": "passo", "chi": "led", "campo": "1.2", "op": "==", "v": 0, "dico": "il pad 3 si spegne"}],
        ["regia", {"sonda": "passo", "traccia": 3, "c'e'": False, "dico": "e la traccia non e' piu' del giardino"}],
        ["detto", {"chi": "giardino", "ha": "T3: the garden leaves it", "dico": "il giardino la lascia"}]])
    # the eighth: the hat to the garden again, and its solo (the MOVES, SEL + white 3); a new pattern comes: the solo stays
    tm = at(29, 0)
    s.pad(tm, 2, 1)
    tm = E._mosse(s, tm + 200)
    if pr.fa("0.44/8"):
        s.press(tm, S.SEL); s.tap_key(tm + 40, S.wk(2)); s.release(tm + 140, S.SEL)
    pr.sonda(tm + 350, "solo")
    E._mosse(s, tm + 600)
    poi = _frasi(pr, at, 8, 11, "ad")
    dopo = [n for ph in sorted(poi) for n in poi[ph]]
    pr.riga("0.44/8", "Ridai l'hat al giardino (pad 3) e mettilo in solo (MOVES, SEL + bianco 3). Quando il pattern nuovo entra, il "
            "solo resta", [
        ["campo", {"sonda": "solo", "campo": "solo", "op": "==", "v": "0004", "dico": "l'hat in solo"}],
        ["regia", {"sonda": "solo", "traccia": 3, "c'e'": True, "dico": "ed e' di nuovo del giardino"}],
        ["cambia", {"prima": "solo", "dopo": "f9a", "chi": "T3", "campo": "pat", "come": "diverso", "dico": "il pattern nuovo e' entrato"}],
        ["uno_di", {"sonde": dopo, "tutti": True, "controllo": ["campo", {"campo": "solo", "op": "==", "v": "0004"}], "dico": "e il solo resta, in ogni frase dopo"}],
        _chi(F4("via", 9, 2), [D_HAT], [D_KICK, D_BASS, D_CHORD], "si sente solo l'hat")])
    _fine(pr, at(48, 2), playing=True)


@prova("g44c", "0.44 e 0.46.1: raccogli, il MUTATE, Riavvia il grid, FREEZE", dove="banco")
def p_g44c(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0})
    s.pad(at(4, 2), 2, 1); s.pad(at(4, 5), 5, 1)     # the second phrase: the hat and the bass to the garden
    _frasi(pr, at, 0, 15, "a")
    if pr.fa("0.44/9"):
        s.raw(at(13, 0), 'regia chiedi {"cmd": "raccogli", "traccia": 3}')      # the page: "raccogli" beside track 3
    pr.sonda(at(13, 12), "raccolto")
    if pr.fa("0.46.1/4"):
        s.pad(at(17, 0), 13, 1)                      # row 2, pad 14: the wind off
    pr.sonda(at(17, 6), "senza_vento")
    pr.sonda(at(20, 12), "prima")
    if pr.fa("0.44/9", "0.46.1/4"):
        s.raw(at(21, 0), "regia riavvia")            # the page: "Riavvia il grid"
    pr.sonda(at(21, 12), "riavviato")
    pr.riga("0.44/9", "Pagina del Pi, raccogli accanto a una traccia: il suo seme e' conservato. Poi Riavvia il grid: i semi sono "
            "gli stessi, e i pad della seconda riga tornano accesi da soli", [
        ["detto", {"chi": "giardino", "ha": "T3: a seed (raccolto)", "dico": "raccogli: il pattern della traccia 3 e' un seme"}],
        ["regia", {"sonda": "raccolto", "chi": "giardino", "campo": "humus.kept", "op": ">=", "v": 1, "dico": "conservato"}],
        ["msg", {"sonda": "riavviato", "ha": "GRID ATTACHED", "dico": "Riavvia il grid: il grid riparte"}],
        ["regia", {"sonda": "riavviato", "chi": "giardino", "campo": "humus.count", "rispetto": "prima", "dico": "i semi sono gli stessi"}],
        ["regia", {"sonda": "riavviato", "chi": "giardino", "campo": "humus.kept", "rispetto": "prima", "dico": "e i conservati anche"}],
        ["detto", {"prima": "prima", "chi": "giardino", "ha": "taken up again after a restart: T3 T6", "dico": "il giardino ritrova le sue due tracce"}],
        ["regia", {"sonda": "riavviato", "chi": "led", "campo": "1.2", "op": ">=", "v": 1, "dico": "il pad 3 della seconda riga torna acceso da solo"}],
        ["regia", {"sonda": "riavviato", "chi": "led", "campo": "1.5", "op": ">=", "v": 1, "dico": "e il pad 6"}]],
        orecchio="il tasto raccogli e il tasto Riavvia il grid sulla pagina vera")
    if pr.fa("0.46.1/4"):
        s.pad(at(30, 0), 13, 1)                      # the wind on again
    pr.sonda(at(30, 6), "vento")
    if pr.fa("0.44/10"):
        s.pad(at(41, 0), 14, 1)                      # pad 15: FREEZE
    pr.sonda(at(41, 6), "gela")
    pr.sonda(at(52, 12), "gelato")
    if pr.fa("0.44/10"):
        s.pad(at(53, 0), 14, 1)                      # ... and off
    pr.sonda(at(53, 6), "sgela")
    pr.riga("0.44/10", "Pad 15 (FREEZE): non nasce e non cambia piu' niente. Ritoccalo: il giardino riprende", [
        ["regia", {"sonda": "gela", "chi": "led", "campo": "1.14", "op": "==", "v": 1, "dico": "il pad 15 acceso"}],
        ["detto", {"prima": "gela", "dopo": "gelato", "chi": "giardino", "re": "a new pattern is ready|born in|rests", "nessuno": True,
                   "dico": "per tre frasi non nasce niente"}],
        ["cambia", {"prima": "f11a", "dopo": "gelato", "chi": ["T3", "T6"], "campo": "pat", "come": "uguale", "dico": "e non cambia niente"}],
        ["cambia", {"prima": "f11a", "dopo": "gelato", "chi": ["T3", "T6"], "campo": "pats#", "come": "uguale", "dico": "nessun pattern scritto"}],
        ["regia", {"sonda": "sgela", "chi": "led", "campo": "1.14", "op": "==", "v": 0, "dico": "ritoccato: spento"}],
        ["detto", {"prima": "sgela", "chi": "giardino", "re": "a new pattern is ready", "dico": "e il giardino riprende"}]])
    t = pr.sonda(at(64, 2), "battuta")
    s.tap_btn(t + 20, S.PLAY)                        # stopped
    t = pr.sonda(t + 700, "fermo") + 600
    if pr.fa("0.46.1/4"):
        s.raw(t, "regia riavvia")                    # ... and "Riavvia il grid" again
    t = pr.sonda(t + 2000, "riavviato_fermo")
    pr.riga("0.46.1/4", "Il riavvio. Dai al giardino due tracce, spegni il MUTATE (pad 14) e premi Riavvia il grid. I due pad "
            "tornano accesi da soli e il 14 resta spento. Riaccendi il MUTATE: dopo qualche frase nasce un pattern nuovo. Anche "
            "da fermo", [
        ["regia", {"sonda": "senza_vento", "chi": "led", "campo": "1.13", "op": "==", "v": 0, "dico": "il MUTATE spento (pad 14)"}],
        ["regia", {"sonda": "riavviato", "chi": "led", "campo": "1.2", "op": ">=", "v": 1, "dico": "dopo Riavvia il grid il pad 3 e' acceso da solo"}],
        ["regia", {"sonda": "riavviato", "chi": "led", "campo": "1.5", "op": ">=", "v": 1, "dico": "e il pad 6"}],
        ["regia", {"sonda": "riavviato", "chi": "led", "campo": "1.13", "op": "==", "v": 0, "dico": "il 14 resta spento"}],
        ["detto", {"prima": "prima", "dopo": "vento", "chi": "giardino", "re": "variazion[ei]", "nessuno": True, "dico": "con MUTATE spento i pattern nascono com'erano"}],
        ["regia", {"sonda": "vento", "chi": "led", "campo": "1.13", "op": "==", "v": 1, "dico": "il MUTATE riacceso"}],
        ["detto", {"prima": "vento", "chi": "giardino", "re": "a new pattern is ready in P[0-9]+ \\(.*variazion[ei]", "dico": "dopo qualche frase nasce un pattern nuovo, con delle variazioni"}],
        ["detto", {"prima": "fermo", "chi": "giardino", "ha": "taken up again after a restart: T3 T6", "dico": "da fermo: il giardino ritrova le tracce"}],
        ["regia", {"sonda": "riavviato_fermo", "chi": "led", "campo": "1.2", "op": ">=", "v": 1, "dico": "e i pad tornano accesi anche da fermo"}],
        ["regia", {"sonda": "riavviato_fermo", "chi": "led", "campo": "1.5", "op": ">=", "v": 1, "dico": "tutti e due"}]])
    pr.sonda(t + 600, "fine")


def _dai(pr, at, bar, tracce, step=2):
    """the tracks given to the garden: their pads of the AUTO view's row 2, one after the other in a bar"""
    for k, tr in enumerate(tracce):
        pr.s.pad(at(bar, step + 2 * k), tr - 1, 1)


@prova("g44d", "0.44: l'OUTRO del giardino con sei tracce, a pilota spento", dove="banco")
def p_g44d(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 0.0})      # (nobody rests: the six are in when OUTRO is asked)
    sei = [D_KICK, D_HAT, D_BASS, D_LEAD, D_CHORD, D_PAD]
    _dai(pr, at, 4, sei)                             # the second phrase: six tracks to the garden
    _frasi(pr, at, 0, 11, "a")
    if pr.fa("0.44/11"):
        s.pad(at(13, 0), 15, 1)                      # the fourth: row 2, pad 16 (OUTRO)
    pr.sonda(at(13, 6), "fine")
    if pr.fa("0.44/11"):
        s.pad(at(37, 0), 15, 1)                      # the tenth: again
    pr.sonda(at(37, 6), "ancora")
    bit = lambda tracce: "%04X" % sum(1 << (x - 1) for x in tracce)
    fuori = lambda sonda, tracce, dico: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit(tracce), "op": "==", "v": bit(tracce), "dico": dico}]
    dentro = lambda sonda, tracce, dico: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit(tracce), "op": "==", "v": "0000", "dico": dico}]
    pr.riga("0.44/11", "Pad 16 (OUTRO), con il pilota spento e sei tracce date: escono in quattro frasi, lead e hat per primi, poi "
            "cassa e basso, accordi e pad per ultimi. Ritoccalo: alla frase dopo tornano tutte", [
        ["regia", {"sonda": "f3a", "chi": "giardino", "campo": "tracks.5.t", "op": "==", "v": D_PAD - 1, "dico": "il giardino ha le sei tracce"}],
        ["regia", {"sonda": "fine", "chi": "led", "campo": "1.15", "op": "==", "v": 2, "dico": "il pad 16 e' rosso: le tracce del giardino escono"}],
        dentro("f3a", sei, "prima suonano tutte e sei"),
        fuori("f4a", [D_LEAD, D_HAT], "alla prima frase escono il lead e l'hat"),
        dentro("f4a", [D_KICK, D_BASS, D_CHORD, D_PAD], "gli altri restano"),
        fuori("f5a", [D_KICK, D_BASS], "alla seconda la cassa e il basso"),
        dentro("f5a", [D_CHORD, D_PAD], "accordi e pad ancora dentro"),
        fuori("f6a", [D_CHORD], "alla terza gli accordi"),
        dentro("f6a", [D_PAD], "il pad per ultimo"),
        fuori("f7a", sei, "alla quarta sono uscite tutte"),
        _chi(F4("via", 8), [], sei, "e nessuna delle sei suona piu'"),
        ["regia", {"sonda": "f8a", "chi": "led", "campo": "1.15", "op": "==", "v": 1, "dico": "il pad 16 acceso: finito"}],
        ["regia", {"sonda": "ancora", "chi": "led", "campo": "1.15", "op": "==", "v": 0, "dico": "ritoccato: l'OUTRO e' tolto"}],
        dentro("f10a", sei, "alla frase dopo tornano tutte"),
        _chi(F4("via", 10), sei, [], "e suonano tutte e sei")])
    _fine(pr, at(48, 2), playing=True)


@prova("g45c", "0.45: da zero: su un progetto vuoto il giardino chiede a SAGGA le parti del genere", dove="banco")
def p_g45c(pr):
    s = pr.s
    pr.regia = {"giardino": True}
    pr.passo = VELOCE
    t = E._mosse(s, 300)
    s.enc(t, S.K2, -2); t += 100                     # a new project, phrases of 4 bars
    t = E._mosse(s, t)
    t = _regia_view(pr, t)
    t = pr.sonda(t + 600, "pronto") + LENTO
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20           # PLAY in the silence
    at = lambda bar, step=8: int(t0 + bar * BAR + step * STEP)
    quattro = [KICK, HAT, BASS, STAB]
    if pr.fa("0.45/11"):
        _dai(pr, at, 5, quattro)                     # the second phrase: row 2, pads 1, 3, 6 and 9
    visti = []
    for k in range(1, 6):
        visti.append("dati%d" % k)
        pr.sonda(at(5, 2) + 400 * k, visti[-1])
    _frasi(pr, at, 0, 4, "a")
    vuota = lambda tr: ["campo", {"sonda": "pronto", "chi": "T%d" % tr, "campo": "pon", "op": "==", "v": "0/0/0/0/0/0/0/0", "dico": "la traccia %d e' vuota" % tr}]
    pr.riga("0.45/11", "Da zero. Progetto nuovo, frasi di 4 battute, PLAY nel silenzio, poi seconda riga, pad 1, 3, 6 e 9. Lo "
            "schermo dice T6 BASS P2 READY, T9 STAB P2 READY. Alla frase dopo entrano cassa e hat, a quella dopo ancora basso e "
            "accordi", [vuota(tr) for tr in quattro] + [
        _chi(F4("via", 0), [], quattro, "PLAY nel silenzio"),
        ["uno_di", {"sonde": visti, "controllo": ["msg", {"ha": "T9 STAB P2 READY"}], "dico": "lo schermo dice la proposta di SAGGA per gli accordi"}],
        ["detto", {"chi": "giardino", "ha": "T6: SAGGA's proposal for its role is ready in P2", "dico": "e quella per il basso e' pronta"}],
        ["campo", {"sonda": "f2a", "chi": "T1", "campo": "pon", "parte": 1, "op": ">", "v": 0, "dico": "la cassa ha la sua parte nel P2"}],
        _chi(F4("via", 2), [KICK, HAT], [BASS, STAB], "alla frase dopo entrano cassa e hat"),
        _chi(F4("via", 3), quattro, [], "a quella dopo ancora basso e accordi")],
        orecchio="come suona il brano che nasce")
    _fine(pr, at(20, 2), playing=True)


@prova("g45d", "0.45 e 0.46.1: il pilota e il giardino insieme: il BREAK, un OUTRO solo", dove="banco")
def p_g45d(pr):
    s = pr.s
    pr.regia = {"giardino": True, "pilota": True, "clima": {"acqua": 0.0, "riposo": 0.0}}     # (nobody rests: who is out is out by the OUTRO)
    pr.passo = VELOCE
    t = _band4(pr, 300)                              # TECHNO's band
    t = _regia_view(pr, t)
    s.pad(t, 1, 0); t += 250                         # row 1: 5 minutes, the pilot on
    if pr.fa("0.45/8"):
        s.pad(t, 0, 0)
    t += 250
    t = pr.sonda(t + 600, "pronto") + LENTO
    t = pr.sonda(t, "via")
    s.tap_btn(t + 20, S.PLAY); t0 = t + 20
    at = lambda bar, step=8: int(t0 + bar * BAR + step * STEP)
    tre = [HAT, STAB, BASS]
    _dai(pr, at, 1, tre)                             # the hat, the stab and the bass to the garden
    _frasi(pr, at, 0, 7, "ad")
    pr.riga("0.45/8", "Con il pilota acceso insieme al giardino: nel BREAK la batteria non si sente, nemmeno se il giardino ha "
            "un pattern pronto per l'hat", [
        ["regia", {"sonda": "f3a", "traccia": HAT, "c'e'": True, "dico": "l'hat e' del giardino"}],
        ["regia", {"sonda": "f4a", "chi": "pilota", "campo": "section", "op": "==", "v": "BREAK", "dico": "il pilota e' nel BREAK"}],
        _chi(F4("via", 4), [PAD], DRUMS_T + BASS_T, "nel BREAK batteria e basso non si sentono"),
        ["regia", {"sonda": "f5a", "chi": "pilota", "campo": "section", "op": "==", "v": "BUILD", "dico": "poi il BUILD"}],
        _chi(F4("via", 5), [KICK, CLAP], BASS_T, "e la batteria rientra con lei")],
        orecchio="come suona il BREAK, e la batteria che rientra")
    # the seventh phrase (DROP): the garden's pad 16 - with the pilot leading it asks the pilot's OUTRO
    if pr.fa("0.46.1/9"):
        s.pad(at(25, 0), 15, 1)
    pr.sonda(at(25, 6), "fine")
    stop = t0 + 32 * BAR
    t = pr.sonda(int(stop + 900), "fermato") + 400
    s.tap_btn(t, S.PLAY); t1 = t                     # PLAY again: the pilot is off now
    if pr.fa("0.46.1/9"):
        s.pad(int(t1 + 5 * BAR), 15, 1)              # pad 16 again: the garden's own OUTRO
    for b in (1, 5, 9, 13, 17, 21):
        pr.sonda(int(t1 + b * BAR + 8 * STEP), "g%d" % b)
    bit = "%04X" % sum(1 << (x - 1) for x in tre)
    conta = lambda sonda, op, n, dico: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit, "bit": True, "op": op, "v": n, "dico": dico}]
    pr.riga("0.46.1/9", "Un OUTRO solo. Pilota acceso, tre tracce al giardino, PLAY. In un DROP premi il pad 16 della seconda "
            "riga: i pad 13 e 16 diventano rossi, alla frase dopo suonano solo le melodiche, e a fine frase la musica si ferma. "
            "Poi, a pilota spento, PLAY e di nuovo il pad 16: le tracce del giardino escono una alla volta e la musica continua", [
        ["regia", {"sonda": "f6a", "chi": "pilota", "campo": "section", "op": "==", "v": "DROP", "dico": "siamo in un DROP"}],
        ["detto", {"chi": "giardino", "ha": "the pilot's OUTRO is asked for", "dico": "il pad 16 del giardino chiede l'OUTRO del pilota"}],
        ["regia", {"sonda": "fine", "chi": "led", "campo": "0.12", "op": "==", "v": 2, "dico": "il pad 13 della prima riga e' rosso"}],
        ["regia", {"sonda": "fine", "chi": "led", "campo": "1.15", "op": "==", "v": 2, "dico": "e il pad 16 della seconda"}],
        _chi(F4("via", 7), [PAD], DRUMS_T + BASS_T, "alla frase dopo suonano solo le melodiche"),
        ["campo", {"sonda": "fermato", "campo": "play", "op": "==", "v": 0, "dico": "a fine frase la musica si ferma"}],
        ["regia", {"sonda": "fermato", "chi": "pilota", "campo": "on", "op": "==", "v": False, "dico": "il pilota e' spento"}],
        ["detto", {"prima": "fermato", "chi": "giardino", "ha": "OUTRO: the garden withers", "dico": "il pad 16 di nuovo: adesso e' l'OUTRO del giardino"}],
        conta("g5", "==", 0, "le tre tracce suonano ancora"),
        conta("g9", "==", 1, "alla frase dopo ne esce una"),
        conta("g13", "==", 2, "poi un'altra"),
        conta("g17", "==", 3, "poi la terza: una alla volta"),
        ["campo", {"sonda": "g21", "campo": "play", "op": "==", "v": 1, "dico": "e la musica continua"}],
        ["note", {"traccia": KICK, "win": W("fermato", 20, 2, dopo=True), "op": ">", "n": 0, "dico": "con la cassa che suona"}]])
    t = pr.sonda(int(t1 + 24 * BAR + 300), "battuta")
    s.tap_btn(t + 20, S.PLAY)
    pr.sonda(t + 700, "fermo")


@prova("g47a", "0.47.1: il pilota acceso mentre il giardino suona gia': al DROP rientrano tutte le voci in pausa", dove="banco")
def p_g47a(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 1.0}, pilota=True)      # (short lives, long rests: somebody is always out)
    quattro = [D_HAT, D_LEAD, D_CHORD, D_PAD]
    _dai(pr, at, 1, quattro)
    s.pad(at(13, 0), 1, 0)                           # the fourth phrase: row 1, 5 minutes ...
    if pr.fa("0.47.1/1"):
        s.pad(at(13, 4), 0, 0)                       # ... and the pilot on: it comes in with the fifth
    _frasi(pr, at, 0, 12, "ad")
    # the arc: GROOVE 4-5, DROP 6-7, BREAK 8, BUILD 9, DROP 10-12
    bit = lambda chi: "%04X" % sum(1 << (x - 1) for x in chi)
    fuori = lambda sonda, op, n, dico, chi=quattro: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit(chi), "bit": True, "op": op, "v": n, "dico": dico}]
    sezione = lambda sonda, v, dico: ["regia", {"sonda": sonda, "chi": "pilota", "campo": "section", "op": "==", "v": v, "dico": dico}]
    controlli = [fuori("f3d", ">=", 1, "prima del pilota almeno una delle melodiche del giardino e' in pausa", [D_LEAD, D_CHORD, D_PAD]),
                 sezione("f5d", "GROOVE", "il pilota e' nel GROOVE")]
    for drop, quale in ((6, "dopo il GROOVE"), (10, "dopo il BUILD")):
        controlli += [
            sezione("f%da" % drop, "DROP", "il DROP %s" % quale),
            fuori("f%da" % drop, "==", 0, "le quattro tracce del giardino sono tutte dentro"),
            _chi(F4("via", drop), quattro, [], "e si sentono"),
            fuori("f%dd" % drop, "==", 0, "fino all'ultima battuta della frase"),
            fuori("f%da" % (drop + 1), "==", 0, "e nessuna esce alla fine")]
        if drop == 6:
            controlli += [sezione("f9d", "BUILD", "poi il BUILD"), fuori("f9d", ">=", 1, "con almeno una voce del giardino in pausa")]
    pr.riga("0.47.1/1", "Quattro tracce al giardino con la Pausa al massimo; dopo qualche frase accendi il pilota. A ogni DROP "
            "rientrano tutte le voci in pausa, e nella sua prima frase non esce nessuno", controlli,
            orecchio="se il DROP pieno ti piace, e come suona quando arrivano tutte insieme")
    _fine(pr, at(52, 2), playing=True)


@prova("g47c", "0.47.1: il DROP fatto a mano con il giardino: presto, e nell'ultima battuta della frase", dove="banco")
def p_g47c(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 1.0})
    quattro = [D_HAT, D_LEAD, D_CHORD, D_PAD]
    _dai(pr, at, 1, quattro)
    tm = E._mosse(s, at(21, 0))                      # the sixth phrase, its second bar: the MOVES, black 4
    if pr.fa("0.47.1/3"):
        s.tap_key(tm, S.bk(MOSSA["DROP"]))
    pr.sonda(tm + 250, "presto")
    E._mosse(s, tm + 500)
    if pr.fa("0.47.1/3"):
        s.pad(at(43, 6), 3, 3)                       # the eleventh, its last bar: the grid's AUTO view, row 4, pad 4
    pr.sonda(at(43, 10), "tardi")
    _frasi(pr, at, 0, 13, "ad")
    bit = "%04X" % sum(1 << (x - 1) for x in quattro)
    fuori = lambda sonda, op, n, dico: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit, "bit": True, "op": op, "v": n, "dico": dico}]
    controlli = []
    for sonda, ph, quale in (("presto", 5, "chiesto presto"), ("tardi", 10, "chiesto nell'ultima battuta")):
        controlli += [
            fuori("f%da" % ph, ">=", 1, "prima del DROP %s almeno una voce del giardino e' in pausa" % quale),
            ["msg", {"sonda": sonda, "ha": "QUEUED: DROP", "dico": "il DROP e' in coda"}],
            fuori("f%da" % (ph + 1), "==", 0, "alla frase dopo le quattro tracce del giardino sono tutte dentro"),
            _chi(F4("via", ph + 1), quattro, [], "e si sentono"),
            fuori("f%dd" % (ph + 1), "==", 0, "fino all'ultima battuta della frase"),
            fuori("f%da" % (ph + 2), "==", 0, "e nessuna esce alla fine")]
    pr.riga("0.47.1/3", "Il giardino da solo, la Pausa al massimo, quattro tracce. Fai DROP tu (MOVES, nero 4), poi un altro nell'ultima "
            "battuta di una frase (grid, vista AUTO, quarta riga, pad 4): alla frase dopo ci sono tutte, e per quella frase non esce nessuno",
            controlli, orecchio="se il tuo DROP adesso arriva pieno")
    _fine(pr, at(56, 2), playing=True)


@prova("g47b", "0.47.1: un set nuovo con MUTATE spento: il giardino comincia con quello che suona", dove="banco")
def p_g47b(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 1.0})
    s.pad(at(1, 0), 13, 1)                           # row 2, pad 14: MUTATE off, the humus empty
    tre = [D_HAT, D_LEAD, D_PAD]
    if pr.fa("0.47.1/2"):
        _dai(pr, at, 2, tre)
    _frasi(pr, at, 0, 15, "a")
    chi = ["T%d" % x for x in tre]
    pr.riga("0.47.1/2", "Set nuovo, poi MUTATE spento (seconda riga, pad 14) e tre tracce al giardino: i loro pad si accendono e non restano "
            "rossi. Le tracce vanno in pausa e tornano con i loro pattern", [
        ["regia", {"sonda": "f1a", "chi": "led", "campo": "1.13", "op": "==", "v": 0, "dico": "MUTATE e' spento"}]] +
        [["regia", {"sonda": "f1a", "chi": "led", "campo": "1.%d" % (x - 1), "op": "==", "v": 1, "dico": "il pad %d e' acceso, non rosso" % x}] for x in tre] + [
        ["detto", {"chi": "giardino", "ha": "what plays is the garden's voice as it is", "dico": "quello che suona e' la voce del giardino"}],
        ["detto", {"chi": "giardino", "re": ": rests \\(", "quanti": 2, "dico": "le voci vanno in pausa"}],
        ["detto", {"chi": "giardino", "re": "a new pattern is ready", "nessuno": True, "dico": "e non nasce niente"}],
        ["cambia", {"prima": "f1a", "dopo": "f15a", "chi": chi, "campo": "pat", "come": "uguale", "dico": "ogni traccia ha ancora il suo pattern"}],
        ["cambia", {"prima": "f1a", "dopo": "f15a", "chi": chi, "campo": "steps#", "come": "uguale", "dico": "com'era"}]])
    _fine(pr, at(62, 2), playing=True)


@prova("g47d", "0.47.2: il pad di una sezione fa sempre quello che dice: DROP due volte; BREAK dopo un DROP tuo e dopo la batteria rimessa a mano", dove="banco")
def p_g47d(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 1.0}, pilota=True)      # (the pilot is there, and stays off)
    quattro = [D_HAT, D_LEAD, D_CHORD, D_PAD]
    _dai(pr, at, 1, quattro)
    s.pad(at(9, 0), 9, 0)                            # the third phrase: row 1, pad 10 (DROP)
    if pr.fa("0.47.2/1"):
        s.pad(at(25, 0), 9, 0)                       # the seventh: the same pad again
    pr.sonda(at(25, 6), "ancora")
    s.pad(at(33, 0), 10, 0)                          # the ninth: pad 11 (BREAK)
    s.pad(at(37, 0), 3, 3)                           # the tenth: a DROP of the player's (row 4, pad 4)
    if pr.fa("0.47.2/2"):
        s.pad(at(41, 0), 10, 0)                      # the eleventh: BREAK's pad again
    tm = E._mosse(s, at(45, 0))                      # the twelfth: the kick and the clap in by hand (the MOVES, white 1 and 2)
    s.tap_key(tm, S.wk(0)); s.tap_key(tm + 150, S.wk(1)); tm += 300
    E._mosse(s, tm)
    pr.sonda(at(46, 9), "a_mano")
    if pr.fa("0.47.2/2"):
        s.pad(at(49, 0), 10, 0)                      # the thirteenth: BREAK's pad once more
    _frasi(pr, at, 0, 13, "ad")
    bit = lambda chi: "%04X" % sum(1 << (x - 1) for x in chi)
    fuori = lambda sonda, op, n, dico, chi=quattro: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit(chi), "bit": True, "op": op, "v": n, "dico": dico}]
    partito = lambda sonda, dico: ["regia", {"sonda": sonda, "chi": "stato", "campo": "drop", "op": "==", "v": 2, "dico": dico}]     # (STATO's last byte)
    ritmo = [D_KICK, 2, D_BASS]
    pr.riga("0.47.2/1", "Quattro tracce al giardino con la Pausa al massimo, il pilota spento. Grid, vista AUTO, prima riga, pad 10 (DROP): alla "
            "frase dopo arriva un DROP. Qualche frase dopo premilo di nuovo, con qualche voce in pausa: il pad diventa rosso, e alla frase dopo "
            "arriva un altro DROP, con tutte le voci", [
        partito("f3a", "il pad 10: alla frase dopo l'FM-1 fa il DROP"),
        fuori("f3a", "==", 0, "con le quattro tracce del giardino dentro"),
        fuori("f6a", ">=", 1, "tre frasi dopo almeno una voce del giardino e' in pausa"),
        ["luci", {"sonda": "ancora", "pad": [9, 0], "v": ROSSO, "dico": "lo stesso pad un'altra volta: e' rosso"}],
        partito("f7a", "e alla frase dopo l'FM-1 fa un altro DROP"),
        fuori("f7a", "==", 0, "le quattro tracce del giardino sono tutte dentro"),
        _chi(F4("via", 7), quattro, [], "e si sentono")],
            orecchio="se il secondo DROP arriva pieno come il primo")
    pr.riga("0.47.2/2", "Il pad 11 (BREAK) fa sempre un BREAK. Premilo: batteria e basso escono. Fai un DROP tu (stessa vista, quarta riga, pad 4): "
            "rientrano. Premi di nuovo il pad 11: escono un'altra volta. Rimetti a mano la cassa e il rullante (MOVES, bianchi 1 e 2), "
            "poi ancora il pad 11: escono", [
        _chi(F4("via", 9), [], ritmo, "il pad 11: batteria e basso escono"),
        fuori("f10a", "==", 0, "il tuo DROP li riporta dentro", ritmo),
        _chi(F4("via", 10), ritmo, [], "e si sentono"),
        ["regia", {"sonda": "f10a", "chi": "pilota", "campo": "section", "op": "==", "v": "DROP", "dico": "il pilota sa che adesso e' un DROP"}],
        _chi(W("via", 44, 1, dopo=True), [], ritmo, "il pad 11 dopo il tuo DROP: escono un'altra volta"),
        fuori("a_mano", "==", 0, "la cassa e il rullante rientrano a mano", ritmo[:2]),
        _chi(F4("via", 13), [], ritmo, "e il pad 11 ancora: escono")])
    _fine(pr, at(56, 2), playing=True)


@prova("p47a", "0.47.2: il pilota guida e il DROP lo fai tu: in fondo a un DROP e nel BREAK", dove="banco")
def p_p47a(pr):
    s = pr.s
    pr.regia = {"pilota": True}
    t = _band4(pr, 300)
    t0, at = _pilota_acceso(pr, t)                   # GROOVE 0-1, DROP 2-3, BREAK 4, BUILD 5, DROP 6-8, BREAK 9, BUILD 10, DROP 11 ...
    if pr.fa("0.47.2/3"):
        s.pad(at(13, 0), 3, 3)                       # the DROP's second phrase: the AUTO view, row 4, pad 4
    pr.sonda(at(14), "aspetta")
    if pr.fa("0.47.2/3"):
        s.pad(at(37, 0), 3, 3)                       # the second BREAK: again
    for ph in range(3, 12):
        pr.sonda(at(4 * ph), "f%da" % ph)
        pr.sonda(at(4 * ph + 3), "f%dd" % ph)
    pr.sonda(at(42), "f10c")
    tutti = DRUMS_T + BASS_T + MEL_T
    sezione = lambda sonda, v, dico: ["regia", {"sonda": sonda, "chi": "pilota", "campo": "section", "op": "==", "v": v, "dico": dico}]
    pr.riga("0.47.2/3", "Pilota acceso. Nell'ultima frase di un DROP fai un DROP tu (grid, vista AUTO, quarta riga, pad 4): il pad 10 della prima "
            "riga diventa rosso, e alla frase dopo suonano tutti. Poi il pilota va avanti: BUILD, DROP. Nel BREAK fai un altro DROP: alla frase dopo "
            "suonano tutti, senza rullata e senza energia che sale", [
        sezione("f3a", "DROP", "siamo nella seconda frase di un DROP"),
        ["luci", {"sonda": "aspetta", "pad": [9, 0], "v": ROSSO, "dico": "il tuo DROP aspetta: il pad 10 e' rosso"}],
        ["regia", {"sonda": "aspetta", "chi": "pilota", "campo": "coming", "op": "==", "v": "DROP", "dico": "e per il pilota arriva un DROP, non il BREAK"}],
        sezione("f4a", "DROP", "alla frase dopo e' ancora un DROP"),
        ["msg", {"sonda": "f4a", "ha": "DROP: ", "dico": "con la scritta del DROP"}],
        _chi(F4("via", 4), tutti, [], "e suonano tutti"),
        sezione("f5a", "BUILD", "poi il pilota va avanti: il BUILD"),
        _chi(F4("via", 5), DRUMS_T + MEL_T, BASS_T, "senza basso"),
        _chi(F4("via", 6), tutti, [], "e il DROP"),
        sezione("f9a", "BREAK", "il BREAK dopo"),
        _chi(F4("via", 9), MEL_T, DRUMS_T + BASS_T, "senza batteria e senza basso"),
        sezione("f10a", "DROP", "il tuo DROP nel BREAK: alla frase dopo e' un DROP anche per il pilota"),
        _chi(F4("via", 10), tutti, [], "suonano tutti"),
        ["msg", {"sonda": "f10c", "non": "RISER", "dico": "nessun RISER"}],
        ["per_battuta", {"traccia": CLAP, "win": F4("via", 10), "conti": [["<", 8]] * 4, "dico": "il rullante non rulla"}],
        ["campo", {"sonda": "f10d", "campo": "en", "op": "==", "v": 85, "dico": "e l'energia resta quella del DROP"}],
        sezione("f11a", "DROP", "poi il pilota va avanti da dov'era")],
            orecchio="come suona un DROP tuo in mezzo al brano del pilota")
    _fine(pr, at(48, 2), playing=True)


@prova("p47b", "0.47.3: il pilota e i ripensamenti: un DROP tolto dalla coda, un DROP e subito un altro pad, un BUILD verso la fine", dove="banco")
def p_p47b(pr):
    s = pr.s
    pr.regia = {"pilota": True}
    t = _band4(pr, 300)
    t0, at = _pilota_acceso(pr, t)                   # GROOVE 0-1, DROP 2-3, BREAK 4, BUILD 5, DROP 6-8 ...
    s.pad(at(13, 0), 3, 3)                           # the DROP's second phrase: a DROP of the player's (the AUTO view, row 4, pad 4) ...
    if pr.fa("0.47.3/2"):
        s.pad(at(15, 6), 15, 3)                      # ... taken back in the last bar (row 4, pad 16): the plan's BREAK
    pr.sonda(at(15, 10), "tolto")
    s.pad(at(25, 0), 3, 3)                           # the next DROP's first phrase: another ...
    if pr.fa("0.47.3/1"):
        s.pad(at(25, 6), 11, 0)                      # ... and in the same bar pad 12 (BUILD): BUILD 7, DROP 8
    pr.sonda(at(25, 10), "cambio")
    s.pad(at(29, 0), 12, 0)                          # a short end: pad 13 (OUTRO), then pad 10 (DROP) - DROP 8, GROOVE 9, OUTRO 10
    s.pad(at(29, 8), 9, 0)
    if pr.fa("0.47.3/3"):
        s.pad(at(33, 0), 11, 0)                      # in that DROP pad 12 (BUILD): BUILD 9, DROP 10, GROOVE 11, OUTRO 12
    s.pad(at(49, 0), 3, 3)                           # the OUTRO: a DROP of the player's ...
    if pr.fa("0.47.3/2"):
        s.pad(at(51, 6), 15, 3)                      # ... taken back in the last bar: the end
    for ph in range(3, 13):
        pr.sonda(at(4 * ph), "f%da" % ph)
        pr.sonda(at(4 * ph + 3), "f%dd" % ph)
    pr.sonda(at(54), "fermato")
    tutti = DRUMS_T + BASS_T + MEL_T
    sezione = lambda sonda, v, dico: ["regia", {"sonda": sonda, "chi": "pilota", "campo": "section", "op": "==", "v": v, "dico": dico}]
    pr.riga("0.47.3/1", "Pilota acceso, in un DROP. Fai un DROP tu (grid, vista AUTO, quarta riga, pad 4) e cambi idea subito, nella stessa battuta: "
            "prima riga, pad 12 (BUILD). Il pad 12 diventa rosso, e alla frase dopo arriva il BUILD, non il DROP", [
        sezione("f6a", "DROP", "siamo in un DROP"),
        ["luci", {"sonda": "cambio", "pad": [11, 0], "v": ROSSO, "dico": "un DROP tuo e subito il pad 12: il pad 12 e' rosso"}],
        ["luci", {"sonda": "cambio", "pad": [9, 0], "v": VERDE, "dico": "il pad 10 (DROP) e' acceso, non rosso"}],
        sezione("f7a", "BUILD", "alla frase dopo e' il BUILD"),
        _chi(F4("via", 7), DRUMS_T + MEL_T, BASS_T, "senza basso"),
        sezione("f8a", "DROP", "poi il DROP"),
        _chi(F4("via", 8), tutti, [], "con tutti")])
    pr.riga("0.47.3/2", "Un DROP tuo tolto dalla coda all'ultimo (grid, vista AUTO, quarta riga, pad 16, nell'ultima battuta della frase): e' come se non "
            "l'avessi chiesto. In fondo a un DROP arriva il BREAK, una battuta dopo. Nell'OUTRO il brano finisce lo stesso, una battuta dopo", [
        ["msg", {"sonda": "tolto", "ha": "CANCELLED DROP", "dico": "il DROP e' tolto dalla coda"}],
        sezione("f4a", "BREAK", "alla frase dopo e' il BREAK del pilota"),
        _chi(W("via", 17, 3, dopo=True), MEL_T, DRUMS_T + BASS_T, "dalla seconda battuta suonano solo le melodiche"),
        sezione("f5a", "BUILD", "poi il pilota va avanti: il BUILD"),
        sezione("f12a", "OUTRO", "piu' avanti l'OUTRO, con un altro DROP chiesto e tolto"),
        ["campo", {"sonda": "fermato", "campo": "play", "op": "==", "v": 0, "dico": "la musica si ferma"}],
        ["regia", {"sonda": "fermato", "chi": "pilota", "campo": "on", "op": "==", "v": False, "dico": "e il pilota e' spento"}]])
    pr.riga("0.47.3/3", "Verso la fine: premi il pad 12 (BUILD) nel DROP prima del GROOVE finale. Vengono il BUILD, il suo DROP, e poi ancora il GROOVE e "
            "l'OUTRO: il brano ha sempre la sua fine", [
        sezione("f8a", "DROP", "siamo nell'ultimo DROP"),
        sezione("f9a", "BUILD", "il BUILD"),
        sezione("f10a", "DROP", "il suo DROP"),
        sezione("f11a", "GROOVE", "il GROOVE finale"),
        sezione("f12a", "OUTRO", "e l'OUTRO"),
        _chi(F4("via", 12), MEL_T, DRUMS_T + BASS_T, "dove suonano solo le melodiche")])
    _fine(pr, at(56, 2), playing=False)


@prova("g45a", "0.45 e 0.45.1: sette tracce al giardino con la Durata a zero: la vita delle voci, l'altalena, il tempo", dove="banco")
def p_g45a(pr):
    s = pr.s
    t0, at = _giardino(pr, 300)
    if not pr.fa("0.46.4/2"):
        pr.regia["insieme"] = True                   # (0.46.4, the row's "without": the regista's frames back to back, as until 0.46.3)
    sette = [D_KICK, D_HAT, 4, D_BASS, D_LEAD, D_CHORD, D_PAD]
    if pr.fa("0.45/2"):
        s.raw(at(1, 0), 'regia chiedi {"cmd": "clima", "acqua": 0}')        # the page: the Durata slider (its key is still acqua) all the way down
    if pr.fa("0.45/2", "0.45.1/1", "0.45/12"):
        _dai(pr, at, 2, sette, step=0)               # row 2: pads 1, 3, 4, 6, 8, 9 and 10
    N = 14
    f = _frasi(pr, at, 0, N - 1, "a")
    frasi = [f[ph][0] for ph in range(1, N)]
    t_g = lambda tr, campo, op, val: ["regia", {"traccia": tr, "campo": campo, "op": op, "v": val, "o_manca": True}]
    pr.riga("0.45/2", "Porta Durata a zero: le voci vivono due frasi. L'hat ogni tanto esce per una frase e torna con un pattern "
            "nuovo. Il lead sta fuori da una a quattro frasi. La pagina del Pi dice fade in, fade out, in pausa", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "clima.acqua", "op": "==", "v": 0, "dico": "il cursore Durata e' a zero"}],
        ["uno_di", {"sonde": frasi, "controllo": ["regia", {"traccia": D_HAT, "campo": "phase", "op": "==", "v": "cresce"}], "dico": "la pagina dice che l'hat e' in fade in"}],
        ["uno_di", {"sonde": frasi, "controllo": ["regia", {"traccia": D_HAT, "campo": "phase", "op": "==", "v": "appassisce"}], "dico": "poi in fade out"}],
        ["uno_di", {"sonde": frasi, "controllo": ["regia", {"traccia": D_LEAD, "campo": "rests", "op": ">=", "v": 1}], "dico": "e che il lead e' in pausa"}],
        ["uno_di", {"sonde": frasi, "tutti": True, "controllo": t_g(D_HAT, "rests", "<=", 1), "dico": "l'hat non riposa mai piu' di una frase"}],
        ["uno_di", {"sonde": frasi, "tutti": True, "controllo": t_g(D_LEAD, "rests", "<=", 4), "dico": "il lead mai piu' di quattro"}],
        ["uno_di", {"sonde": frasi, "tutti": True, "controllo": t_g(D_KICK, "rests", "==", 0), "dico": "la cassa non riposa mai"}],
        ["uno_di", {"sonde": frasi, "tutti": True, "controllo": t_g(D_BASS, "rests", "==", 0), "dico": "il basso nemmeno"}],
        ["campo", {"sonda": "f13a", "chi": "T3", "campo": "pon", "parte": 3, "op": ">", "v": 0, "dico": "l'hat ha avuto almeno tre pattern nuovi (P2, P3, P4)"}]],
        orecchio="come entra e come esce una voce")
    pr.riga("0.45.1/1", "Sette tracce al giardino (pad 1, 3, 4, 6, 8, 9 e 10), Durata a zero, una decina di frasi: dopo il fade out "
            "una traccia va in pausa, oppure ha un pattern nuovo; non torna uguale a prima con lo stesso P", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "tracks.6.t", "op": "==", "v": D_PAD - 1, "dico": "il giardino ha le sette tracce"}],
        ["altalena", {"sonde": frasi, "dico": "nessuna traccia in fade out torna su com'era"}]])
    pr.riga("0.46.4/2", "I messaggi del giardino arrivano tutti. Sette tracce al giardino per qualche minuto, con pattern che "
            "passano di continuo fra il Pi e l'FM-1: l'FM-1 non ne lascia cadere nessuno", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "tracks.6.t", "op": "==", "v": D_PAD - 1, "dico": "il giardino ha sette tracce"}],
        ["detto", {"prima": "f1a", "chi": "giardino", "re": "born in P", "quanti": 12, "dico": "e in questi minuti fa nascere tanti pattern"}],
        ["conto", {"dove": "conti", "campo": "usb.sx_missed", "op": "==", "v": 0, "nome": "messaggi del Pi che l'FM-1 non ha preso",
                   "dico": "l'FM-1 ha preso ogni messaggio che il Pi gli ha mandato"}],
        ["conto", {"dove": "regia", "campo": "persi", "op": "==", "v": 0, "nome": "mosse lasciate perdere dal regista",
                   "dico": "e il regista non ha lasciato perdere nessuna mossa"}]],
        orecchio="le tracce che si affievoliscono prima di uscire (fade out): fino alla 0.46.3 ogni tanto una restava forte per una frase")
    pr.riga("0.45/12", "Tante tracce al giardino per qualche minuto: la cassa resta a tempo?", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "tracks.6.t", "op": "==", "v": D_PAD - 1, "dico": "il giardino ha sette tracce"}],
        ["detto", {"prima": "f1a", "chi": "giardino", "re": "born in P", "quanti": 12, "dico": "e in questi minuti fa nascere tanti pattern"}],
        ["tempo", {"win": W("via", 8, 4 * N - 12, dopo=True), "dico": "con sette tracce che cambiano il clock non inciampa"}],
        ["note", {"traccia": D_KICK, "win": W("via", 4 * N - 4, 4, dopo=True), "op": ">", "n": 0, "dico": "e la cassa suona fino alla fine"}]],
        orecchio="se lo senti inciampare (le note perse le conta la prova: CONTI, nella riga della sessione)")
    _fine(pr, at(4 * N, 2), playing=True)


@prova("g45b", "0.45: Pausa a zero: nessuno esce piu', i pattern si danno il cambio", dove="banco")
def p_g45b(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0})
    tre = [D_HAT, D_LEAD, D_CHORD]
    if pr.fa("0.45/9"):
        s.raw(at(1, 0), 'regia chiedi {"cmd": "clima", "riposo": 0}')       # the page: Pausa (its key is still riposo) all the way down
    _dai(pr, at, 2, tre, step=0)
    N = 12
    f = _frasi(pr, at, 0, N - 1, "a")
    frasi = [f[ph][0] for ph in range(2, N)]
    bit = "%04X" % sum(1 << (x - 1) for x in tre)
    s.raw(at(4 * N - 3, 0), 'regia chiedi {"cmd": "clima", "riposo": 0.5}')  # ... and back to 50 %
    pr.sonda(at(4 * N - 2), "rimesso")
    pr.riga("0.45/9", "Pausa a zero: nessuno esce piu', i pattern si danno il cambio. Poi rimettilo a 50 %", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "clima.riposo", "op": "==", "v": 0, "dico": "il cursore Pausa e' a zero"}],
        ["detto", {"prima": "f1a", "chi": "giardino", "re": ": rests \\(", "nessuno": True, "dico": "nessuna voce va a riposare"}],
        ["uno_di", {"sonde": frasi, "tutti": True, "controllo": ["campo", {"campo": "mute", "maschera": bit, "op": "==", "v": "0000"}],
                    "dico": "hat, lead e accordi non escono mai"}],
        ["detto", {"prima": "f1a", "chi": "giardino", "re": "born in P", "quanti": 6, "dico": "e i pattern si danno il cambio"}],
        ["regia", {"sonda": "rimesso", "chi": "giardino", "campo": "clima.riposo", "op": "==", "v": 0.5, "dico": "rimesso a 50 %"}]])
    _fine(pr, at(4 * N, 2), playing=True)


@prova("g46a", "0.46 e 0.46.1: la Memoria; BACK di tre frasi con il giardino che lavora", dove="banco")
def p_g46a(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 0.0, "memoria": 0.25})
    if pr.fa("0.46/1"):
        s.raw(at(1, 0), 'regia chiedi {"cmd": "clima", "memoria": 0.5}')    # the page: the Memoria slider at 50 % (as it comes)
    s.pad(at(4, 2), 2, 1)                            # the hat to the garden: a new pattern every two phrases
    _frasi(pr, at, 0, 11, "a")
    pr.riga("0.46/1", "Riquadro IL GIARDINO: il cursore Memoria. A 50 %, con le frasi di 4, dice 32 frasi (128 battute)", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "clima.memoria", "op": "==", "v": 0.5, "dico": "la Memoria e' a 50 %"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "memoria.frasi", "op": "==", "v": 32, "dico": "sono 32 frasi"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "phrase_bars", "op": "==", "v": 4, "dico": "di 4 battute (128 battute)"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "memoria.fm1", "op": "==", "v": True, "dico": "e l'FM-1 la sa fare"}]],
        orecchio="il cursore sulla pagina vera, e il tasto Ricicla che non c'e' piu'")
    pr.sonda(at(32, 12), "prima")
    if pr.fa("0.46/5", "0.46.1/2"):
        s.pad(at(33, 0), 12, 7)                      # the ninth phrase: AUTO, row 8, pad 13 - back three phrases
    pr.sonda(at(33, 6), "indietro")
    righe8 = {"y": [7], "ruoli": [GL["DIM"], GL["ON"], GL["PLAY"], GL["PEND"]]}
    indietro = [
        ["luci", {"sonda": "prima", "conta": righe8, "op": ">=", "v": 4, "dico": "sulla riga 8 i pad accesi: le frasi che puoi richiamare"}],
        ["msg", {"sonda": "indietro", "ha": "QUEUED: BACK 3", "dico": "la scritta di BACK"}],
        ["cambia", {"prima": "f5a", "dopo": "f8a", "chi": "T3", "campo": "pat", "come": "diverso", "dico": "tre frasi prima l'hat suonava un altro pattern"}],
        ["cambia", {"prima": "f5a", "dopo": "f9a", "chi": "T3", "campo": "pat", "come": "uguale", "dico": "alla frase dopo suona quello di tre frasi prima"}],
        ["stesso", {"traccia": D_HAT, "a": F4("via", 9), "b": F4("via", 5), "come": "contiene", "dico": "e lo risenti (a voce piena: l'entrata piano non torna)"}],
        ["stesso", {"traccia": D_HAT, "a": F4("via", 9), "b": F4("via", 8), "come": "diverso", "dico": "non e' piu' quello della frase prima"}],
        ["regia", {"sonda": "indietro", "chi": "led", "campo": "1.14", "op": "==", "v": 0, "dico": "senza FREEZE"}],
        ["detto", {"prima": "indietro", "chi": "giardino", "ha": "was sent back by the player", "dico": "il giardino lascia andare la sua mossa"}]]
    pr.riga("0.46/5", "BACK di tre frasi: AUTO, riga 8, pad 13 (QUEUED: BACK 3). Risenti l'hat di tre frasi prima. I pad accesi "
            "della riga 8 sono le frasi che puoi ancora richiamare", indietro)
    pr.riga("0.46.1/2", "BACK con il giardino, senza FREEZE: l'hat al giardino con la Durata a zero, poi BACK di tre frasi "
            "(QUEUED: BACK 3). Risenti l'hat di tre frasi prima", indietro[1:])
    _fine(pr, at(48, 2), playing=True)


def _cook(pr, t):
    """COOK: SEQ + white 9 - the selected track a few steps towards the next variation"""
    return _seq_key(pr, t, S.wk(8))


def _alg(pr, t, n):
    """SEQ + ALG n clicks: the variation on the knob (nothing loaded)"""
    s = pr.s
    s.press(t, S.SEQ); s.enc(t + 30, S.E_ALG, n); s.release(t + 100, S.SEQ)
    return t + 250


PI_KICK = 12          # the Pi's stock has twelve TECHNO KICKs after the FM-1's twelve (tools/hub/patterns/TECHNO.txt)


@prova("b37a", "0.37 e 0.41.1: BEAT va avanti nei pattern del Pi, e torna al primo dell'FM-1", dove="banco")
def p_b37a(pr):
    pr.regia = {"pattern": True}                     # (the bridge's library of patterns, the stock one)
    t = _alg(pr, 300, 10)                            # the kick: SEQ + ALG ten clicks, the variation #11
    t = pr.sonda(t, "alg") + LENTO
    nomi = []
    for k in range(3 + PI_KICK):                     # BEAT: #11, #12, the Pi's twelve, #1
        if k < 2 or pr.fa("0.37/11"):
            t = _beat(pr, t)
        nomi.append("b%d" % k)
        t = pr.sonda(t + 300, nomi[-1]) + LENTO
    pi = nomi[2:2 + PI_KICK]
    suo = lambda k: ["msg", {"sonda": pi[k], "re": "^TECHNO KICK #%d \\(PI\\)$" % (13 + k), "dico": "poi la #%d del Pi" % (13 + k)}]
    pr.riga("0.37/11", "BEAT di nuovo fino all'ultima variazione dell'FM-1: la volta dopo TECHNO KICK #13 (PI), poi le altre del Pi, "
            "poi #1", [
        ["msg", {"sonda": "b1", "re": "^TECHNO KICK #12$", "dico": "l'ultima variazione dell'FM-1"}],
        ["msg", {"sonda": pi[0], "re": "^TECHNO KICK #13 \\(PI\\)$", "dico": "la volta dopo la prima del Pi"}],
        ["cambia", {"prima": "b1", "dopo": pi[0], "chi": "T1", "campo": "steps#", "come": "diverso", "dico": "ed e' un altro pattern"}],
        ["detto", {"chi": "pattern", "ha": "TECHNO KICK #1 -> the FM-1", "dico": "il Pi l'ha mandata"}]] +
        [suo(k) for k in range(1, PI_KICK)] + [
        ["detto", {"chi": "pattern", "re": "TECHNO KICK #\\d+ -> the FM-1", "quanti": PI_KICK, "dico": "tutte e dodici mandate dal Pi"}],
        ["msg", {"sonda": nomi[-1], "re": "^TECHNO KICK #1$", "dico": "dopo l'ultima del Pi torna la #1 dell'FM-1"}]],
        orecchio="come suonano; con i tuoi pattern salvati nel Pi i numeri vanno piu' avanti (la prova usa solo quelli di fabbrica: dodici casse TECHNO)")
    # 0.41.1: beyond the last variation with the knob, then BEAT several times in a row
    t = _traccia(pr, t, 2)                           # the hat's track (3)
    oltre = pr.fa("0.41.1/3")
    t = _alg(pr, t, 11 if oltre else 3)              # SEQ + ALG up to the FM-1's last variation, #12: the Pi is asked how many it has
    t = pr.sonda(t, "ultima") + LENTO
    if oltre:
        t = _alg(pr, t, 1)                           # one more click: #13 of 12, the Pi's first
    t = pr.sonda(t + 200, "oltre") + LENTO
    fila = []
    for k in range(4):
        if oltre:
            t = _beat(pr, t)
        fila.append("h%d" % k)
        t = pr.sonda(t + 300, fila[-1]) + LENTO
    pr.riga("0.41.1/3", "BEAT oltre l'ultima variante (#13/12+PI), piu' volte di fila: i pattern del Pi arrivano come prima", [
        ["msg", {"sonda": "ultima", "ha": "THE LAST IN THE FM-1 (THE PI'S: ASKED)", "dico": "SEQ + ALG fino all'ultima: l'FM-1 chiede al Pi quanti ne ha"}],
        ["campo", {"sonda": "oltre", "campo": "bvar", "op": "==", "v": 12, "dico": "uno scatto ancora: la manopola e' sulla #13 di 12, la prima del Pi"}],
        ["uno_di", {"sonde": fila, "tutti": True, "controllo": ["msg", {"re": "^TECHNO HAT #1[3-6] \\(PI\\)$"}],
                    "dico": "BEAT quattro volte di fila: quattro pattern del Pi, uno dopo l'altro"}],
        ["msg", {"sonda": fila[0], "ha": "#13 (PI)", "dico": "il primo e' la #13"}],
        ["msg", {"sonda": fila[-1], "ha": "#16 (PI)", "dico": "il quarto la #16"}],
        ["detto", {"prima": "oltre", "chi": "pattern", "re": "TECHNO HAT #\\d+ -> the FM-1", "quanti": 4, "dico": "il Pi li ha mandati tutti e quattro"}],
        ["cambia", {"prima": fila[0], "dopo": fila[1], "chi": "T3", "campo": "steps#", "come": "diverso", "dico": "e sulla traccia arrivano davvero"}]],
        orecchio="la scritta #13/12+PI sulla riga della manopola (la prova legge il numero, non la riga)")
    _fine(pr, t + 100, playing=False)


@prova("b37b", "0.37: COOK cammina verso i pattern del Pi; senza il Pi lo dice e va avanti con quelli dell'FM-1", dove="banco")
def p_b37b(pr):
    s = pr.s
    pr.regia = {"pattern": True}
    t = _alg(pr, 300, 11)                            # the kick: #12
    t = _beat(pr, t)
    t = pr.sonda(t + 300, "dodici") + LENTO
    passi = []
    for k in range(16):                              # COOK: a few steps a press towards the Pi's #13
        if pr.fa("0.37/12"):
            t = _cook(pr, t)
        passi.append("c%d" % k)
        t = pr.sonda(t + 300, passi[-1]) + LENTO
    if pr.fa("0.37/12"):
        s.raw(t, "regia pattern spento")             # the bridge is not there for the patterns any more
    t += 700
    if pr.fa("0.37/12"):
        t = _cook(pr, t)
    t = pr.sonda(t + 1800, "zitto") + LENTO          # (a second and a half without an answer)
    if pr.fa("0.37/12"):
        t = _cook(pr, t)
    t = pr.sonda(t + 300, "avanti") + LENTO
    pr.riga("0.37/12", "Su #12, COOK piu' volte: COOK KICK #13 (PI) ..., qualche passo a ogni tocco, poi REACHED. Con il bridge "
            "fermo: PI: NO ANSWER - COOK GOES ON WITH THE FM-1'S", [
        ["msg", {"sonda": "dodici", "re": "^TECHNO KICK #12$", "dico": "si parte dalla #12"}],
        ["msg", {"sonda": passi[0], "re": "^COOK KICK #13 \\(PI\\)(: \\d+ TO GO| REACHED)$", "dico": "COOK: verso la #13 del Pi, e dice quanti passi mancano"}],
        ["cambia", {"prima": "dodici", "dopo": passi[0], "chi": "T1", "campo": "steps#", "come": "diverso", "dico": "qualche passo cambia a ogni tocco"}],
        ["uno_di", {"sonde": passi, "controllo": ["msg", {"re": "^COOK KICK #13 \\(PI\\) REACHED$"}], "dico": "poi REACHED"}],
        ["msg", {"sonda": "zitto", "ha": "PI: NO ANSWER - COOK GOES ON WITH THE FM-1'S", "dico": "senza il Pi: lo dice"}],
        ["msg", {"sonda": "avanti", "re": "^COOK KICK #1\\b", "dico": "e COOK va avanti verso la #1 dell'FM-1"}]],
        orecchio="il bridge spento davvero sul Pi (nella prova e' la sua libreria dei pattern che smette di rispondere)")
    _fine(pr, t + 100, playing=False)


@prova("g45e", "0.45: mentre il lead riposa lo fai entrare tu; poi lo togli al giardino con il suo pad", dove="banco")
def p_g45e(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 1.0})      # (short lives, long rests)
    s.pad(at(4, 2), D_LEAD - 1, 1)                   # the second phrase: the lead to the garden (row 2, pad 8)
    # the fifth phrase: the lead rests since the phrase before. Brought in by hand: AUTO, row 3, pad 8
    if pr.fa("0.45/4"):
        s.pad(at(21, 0), D_LEAD - 1, 2)
    pr.sonda(at(21, 4), "chiesto")
    # the tenth phrase: it rests again. Its pad on row 2: the garden leaves it, and gives it back playing
    if pr.fa("0.45/5"):
        s.pad(at(37, 0), D_LEAD - 1, 1)
    pr.sonda(at(37, 4), "lasciato")
    if pr.fa("0.45/5"):
        s.pad(at(45, 0), D_LEAD - 1, 1)              # ... and given to the garden again
    pr.sonda(at(45, 4), "ridato")
    _frasi(pr, at, 0, 13, "a")
    bit = "%04X" % (1 << (D_LEAD - 1))
    suona = lambda sonda, si, dico: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit, "op": "==", "v": "0000" if si else bit, "dico": dico}]
    pr.riga("0.45/4", "Mentre il lead riposa fallo entrare tu: AUTO, riga 3, pad 8 (QUEUED: T8 IN). Alla frase dopo suona, subito a "
            "voce piena", [
        _g("f5a", D_LEAD, "rests", ">=", 1, "la pagina dice che il lead riposa"),
        suona("f5a", False, "e sull'FM-1 e' fuori"),
        ["note", {"traccia": D_LEAD, "win": F4("via", 5), "op": "==", "n": 0, "dico": "non si sente"}],
        ["msg", {"sonda": "chiesto", "ha": "QUEUED: T8 IN", "dico": "il pad 8 della terza riga: la scritta"}],
        suona("f6a", True, "alla frase dopo e' dentro"),
        ["note", {"traccia": D_LEAD, "win": F4("via", 6), "op": ">", "n": 0, "dico": "e suona"}],
        _g("f6a", D_LEAD, "phase", "==", "fiorisce", "subito a voce piena: la pagina non dice fade in")],
        orecchio="quanto forte entra")
    pr.riga("0.45/5", "Quando riposa di nuovo tocca il suo pad sulla seconda riga: alla frase dopo suona e il giardino lo lascia. "
            "Poi ridaglielo", [
        _g("f9a", D_LEAD, "rests", ">=", 1, "il lead riposa di nuovo"),
        ["regia", {"sonda": "lasciato", "traccia": D_LEAD, "c'e'": False, "dico": "toccato il suo pad: il giardino lo lascia"}],
        ["regia", {"sonda": "lasciato", "chi": "led", "campo": "1.%d" % (D_LEAD - 1), "op": "==", "v": 0, "dico": "e il pad 8 della seconda riga si spegne"}],
        ["detto", {"chi": "giardino", "ha": "T8: the garden leaves it (left by the player)", "dico": "il giardino lo dice"}],
        suona("f10a", True, "alla frase dopo il lead e' dentro"),
        ["note", {"traccia": D_LEAD, "win": F4("via", 10), "op": ">", "n": 0, "dico": "e suona"}],
        ["regia", {"sonda": "f11a", "traccia": D_LEAD, "c'e'": False, "dico": "e resta tuo"}],
        ["regia", {"sonda": "ridato", "traccia": D_LEAD, "c'e'": True, "dico": "ridato al giardino: e' di nuovo suo"}],
        ["cambia", {"prima": "f11a", "dopo": "f12a", "chi": "T%d" % D_LEAD, "campo": "pat", "come": "diverso", "dico": "e alla frase dopo ha un pattern nuovo"}]])
    _fine(pr, at(56, 2), playing=True)


def _lead_riposa(pr):
    """the lead alone given to the garden with short lives and long rests (the dice of the session: born in the third
    phrase, it rests from the fifth for seven) -> (at, the control "the lead plays / is out at a probe")"""
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0, "riposo": 1.0})
    pr.s.pad(at(4, 2), D_LEAD - 1, 1)                # the second phrase: row 2, pad 8
    bit = "%04X" % (1 << (D_LEAD - 1))
    suona = lambda sonda, si, dico: ["campo", {"sonda": sonda, "campo": "mute", "maschera": bit, "op": "==", "v": "0000" if si else bit, "dico": dico}]
    return at, suona


@prova("g45f", "0.45: mentre una voce riposa fai DROP: alla frase dopo rientrano tutti", dove="banco")
def p_g45f(pr):
    s = pr.s
    at, suona = _lead_riposa(pr)
    tm = E._mosse(s, at(21, 0))                      # the sixth phrase: the MOVES, black 4
    if pr.fa("0.45/6"):
        s.tap_key(tm, S.bk(MOSSA["DROP"]))
    pr.sonda(tm + 250, "drop")
    E._mosse(s, tm + 500)
    _frasi(pr, at, 0, 8, "a")
    pr.riga("0.45/6", "Mentre una voce riposa fai DROP (MOVES, nero 4): alla frase dopo rientrano tutti", [
        _g("f5a", D_LEAD, "rests", ">=", 1, "la pagina dice che il lead riposa"),
        suona("f5a", False, "e sull'FM-1 e' fuori"),
        ["msg", {"sonda": "drop", "ha": "QUEUED: DROP", "dico": "il DROP e' in coda"}],
        ["msg", {"sonda": "f6a", "re": "^DROP: 1 TRACK BACK", "dico": "alla frase dopo lo schermo dice che una traccia e' rientrata"}],
        suona("f6a", True, "il lead e' dentro"),
        ["note", {"traccia": D_LEAD, "win": F4("via", 5), "op": "==", "n": 0, "dico": "prima non si sentiva"}],
        ["note", {"traccia": D_LEAD, "win": F4("via", 6), "op": ">", "n": 0, "dico": "adesso suona"}]],
        orecchio="il fill del DROP")
    _fine(pr, at(36, 2), playing=True)


@prova("g45g", "0.45: mentre una voce riposa metti in solo la cassa: non entra niente e il solo resta", dove="banco")
def p_g45g(pr):
    s = pr.s
    at, suona = _lead_riposa(pr)
    tm = E._mosse(s, at(37, 0))                      # the tenth phrase: the MOVES, SEL + white 1 - the kick's solo
    if pr.fa("0.45/7"):
        s.press(tm, S.SEL); s.tap_key(tm + 40, S.wk(0)); s.release(tm + 140, S.SEL)
    pr.sonda(tm + 350, "solo")
    tm = at(53, 0)                                   # the fourteenth: the solo taken away
    if pr.fa("0.45/7"):
        s.press(tm, S.SEL); s.tap_key(tm + 40, S.wk(0)); s.release(tm + 140, S.SEL)
    pr.sonda(tm + 350, "tolto")
    E._mosse(s, tm + 600)
    _frasi(pr, at, 0, 15, "a")
    durante = ["f10a", "f11a", "f12a", "f13a"]
    pr.riga("0.45/7", "Mentre una voce riposa metti in solo la cassa (MOVES, SEL + bianco 1) e aspetta tre o quattro frasi: non "
            "entra niente e il solo resta. Toglilo: a fine frase chi riposava torna", [
        _g("f9a", D_LEAD, "rests", ">=", 1, "il lead riposa"),
        ["campo", {"sonda": "solo", "campo": "solo", "op": "==", "v": "0001", "dico": "la cassa in solo"}],
        ["uno_di", {"sonde": durante, "tutti": True, "controllo": ["campo", {"campo": "solo", "op": "==", "v": "0001"}], "dico": "per quattro frasi il solo resta"}],
        _g("f11a", D_LEAD, "rests", "==", 0, "intanto il riposo del lead e' finito"),
        ["uno_di", {"sonde": durante, "tutti": True, "controllo": ["campo", {"campo": "mute", "maschera": "0080", "op": "==", "v": "0080"}],
                    "dico": "ma non entra: resta fuori"}],
        _chi(F4("via", 11, 2), [D_KICK], [D_HAT, D_BASS, D_LEAD], "e si sente solo la cassa"),
        ["campo", {"sonda": "tolto", "campo": "solo", "op": "==", "v": "0000", "dico": "tolto il solo"}],
        suona("f14a", True, "a fine frase il lead torna"),
        ["note", {"traccia": D_LEAD, "win": F4("via", 14), "op": ">", "n": 0, "dico": "e suona"}]])
    _fine(pr, at(64, 2), playing=True)


@prova("g45h", "0.45: mentre una voce riposa riavvii il grid: a fine frase rientra da sola", dove="banco")
def p_g45h(pr):
    s = pr.s
    at, suona = _lead_riposa(pr)
    pr.sonda(at(21, 0), "prima")
    if pr.fa("0.45/10"):
        s.raw(at(21, 4), "regia riavvia")            # the sixth phrase: the page's "Riavvia il grid"
    pr.sonda(at(22, 0), "riavviato")
    pr.sonda(at(24, 1), "confine")
    _frasi(pr, at, 0, 9, "a")
    pr.riga("0.45/10", "Mentre una voce riposa premi Riavvia il grid sulla pagina del Pi. A fine frase rientra da sola: T8 BACK: ITS "
            "REST IS OVER. I cursori sono dove li avevi lasciati, e il giardino ritrova da solo le sue tracce", [
        _g("prima", D_LEAD, "rests", ">=", 1, "il lead riposa"),
        suona("prima", False, "ed e' fuori"),
        ["detto", {"prima": "prima", "chi": "giardino", "ha": "taken up again after a restart: T8", "dico": "riavviato il grid, il giardino ritrova da solo la sua traccia"}],
        ["regia", {"sonda": "riavviato", "traccia": D_LEAD, "c'e'": True, "dico": "la pagina la mostra di nuovo sua"}],
        ["msg", {"sonda": "confine", "ha": "T8 BACK: ITS REST IS OVER", "dico": "a fine frase la scritta"}],
        suona("f6a", True, "e il lead rientra da solo"),
        ["note", {"traccia": D_LEAD, "win": F4("via", 6), "op": ">", "n": 0, "dico": "e suona"}],
        ["regia", {"sonda": "f6a", "chi": "led", "campo": "1.%d" % (D_LEAD - 1), "op": "==", "v": 1, "dico": "il suo pad sulla seconda riga e' acceso"}],
        ["regia", {"sonda": "f6a", "chi": "giardino", "campo": "clima.acqua", "op": "==", "v": 0, "dico": "il cursore Durata e' dove l'avevi lasciato"}],
        ["regia", {"sonda": "f6a", "chi": "giardino", "campo": "clima.riposo", "op": "==", "v": 1, "dico": "e la Pausa anche"}]],
        orecchio="i Launchpad veri che si spengono e ripartono")
    _fine(pr, at(40, 2), playing=True)


@prova("g46b", "0.46 e 0.46.1: la traccia piena: usati gli otto posti l'hat riceve ancora pattern nuovi", dove="banco")
def p_g46b(pr):
    s = pr.s
    t0, at = _giardino(pr, 300, clima={"acqua": 0.0})                     # (the Memoria as it comes: 50 %)
    if pr.fa("0.46/2", "0.46/3", "0.46/4", "0.46.1/5"):
        s.pad(at(4, 2), D_HAT - 1, 1)                # the second phrase: the hat alone to the garden (row 2, pad 3)
    tm = at(5, 0)
    if pr.fa("0.46/2"):                              # out of the AUTO's keys: the track 3 chosen (HOME + white 3)
        s.press(tm, S.HOME); s.tap_key(tm + 40, S.wk(2)); s.release(tm + 140, S.HOME)
    pr.sonda(tm + 400, "scelta")
    N = 54                                           # fifty-four phrases of four bars: under seven minutes
    f = _frasi(pr, at, 0, N - 1, "a")
    tutte = [f[ph][0] for ph in range(N)]
    piene = [f[ph][0] for ph in range(22, N)]
    pr.riga("0.46/2", "Prepara la traccia piena: progetto nuovo, DUB, BAND, frasi di 4 battute. Memoria a 50 % e Durata a zero. PLAY, e "
            "dai al giardino solo l'hat (pad 3). Scegli la traccia 3 (HOME + bianco 3)", [
        ["campo", {"sonda": "f2a", "campo": "genre", "op": "==", "v": 11, "dico": "il genere e' DUB"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "phrase_bars", "op": "==", "v": 4, "dico": "le frasi sono di 4 battute"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "clima.memoria", "op": "==", "v": 0.5, "dico": "la Memoria e' a 50 %"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "memoria.frasi", "op": "==", "v": 32, "dico": "cioe' 32 frasi"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "clima.acqua", "op": "==", "v": 0, "dico": "la Durata e' a zero"}],
        ["regia", {"sonda": "f2a", "traccia": D_HAT, "c'e'": True, "dico": "l'hat e' del giardino"}],
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "tracks.1", "op": "manca", "dico": "solo lui"}],
        ["campo", {"sonda": "scelta", "campo": "sel", "op": "==", "v": D_HAT, "dico": "la traccia 3 e' scelta"}]],
        orecchio="la riga in alto dello schermo, che dice quale pattern suona (T3 CH5 P4)")
    pr.riga("0.46/3", "In tre o quattro minuti l'hat usa tutti e otto i posti. Da li' devono continuare ad arrivare pattern nuovi, e lo "
            "schermo dice GARDEN: T3 P2 WRITTEN, HISTORY KEEPS 20 (i numeri cambiano). Il primo arriva due o tre minuti dopo che la "
            "traccia si e' riempita, poi circa uno al minuto", [
        ["campo", {"sonda": "f28a", "chi": "T3", "campo": "pon", "parte": 7, "op": ">", "v": 0, "dico": "in tre minuti e mezzo l'hat ha usato tutti e otto i posti"}],
        ["uno_di", {"sonde": piene, "controllo": ["msg", {"re": "^GARDEN: T3 P\\d WRITTEN, HISTORY KEEPS \\d+$"}],
                    "dico": "poi lo schermo dice che un pattern nuovo e' stato scritto e quante frasi tiene la cronologia"}],
        ["regia", {"sonda": "f47a", "chi": "giardino", "campo": "memoria.riciclati", "op": ">=", "v": 1, "dico": "il primo arriva entro tre minuti da quando la traccia si e' riempita"}],
        ["detto", {"chi": "giardino", "re": "T3: a new pattern is ready in P\\d .* in the place of one of the garden's own", "quanti": 3,
                   "dico": "e ne arrivano altri: almeno tre in questi minuti"}],
        ["regia", {"sonda": tutte[-1], "chi": "giardino", "campo": "memoria.riciclati", "op": ">=", "v": 3, "dico": "la pagina li conta"}]],
        orecchio="se i pattern nuovi ti piacciono")
    pr.riga("0.46/4", "Ogni tanto torna il P1, che e' il tuo: e' rimasto com'era all'inizio?", [
        ["campo", {"sonda": "f28a", "chi": "T3", "campo": "pon", "parte": 7, "op": ">", "v": 0, "dico": "la traccia e' piena: otto pattern"}],
        ["uno_di", {"sonde": piene, "controllo": ["campo", {"chi": "T3", "campo": "pat", "op": "==", "v": 1}], "dico": "a traccia piena il P1 torna"}],
        ["uno_di", {"sonde": tutte, "tutti": True, "controllo": ["campo", {"chi": "T3", "campo": "pon", "parte": 0, "op": "==", "v": 17}],
                    "dico": "e in ogni frase ha i suoi 17 passi: nessuno ci ha scritto sopra"}]])
    pr.riga("0.46.1/5", "La traccia piena. Frasi di 4 battute, Durata a zero, Memoria com'e' (32 frasi), solo l'hat. In una decina di "
            "minuti devono arrivare parecchi pattern nuovi, e lo schermo dice GARDEN: T3 P4 WRITTEN, HISTORY KEEPS ...", [
        ["regia", {"sonda": "f2a", "chi": "giardino", "campo": "memoria.frasi", "op": "==", "v": 32, "dico": "la Memoria com'e': 32 frasi"}],
        ["campo", {"sonda": "f28a", "chi": "T3", "campo": "pon", "parte": 7, "op": ">", "v": 0, "dico": "la traccia e' piena"}],
        ["detto", {"chi": "giardino", "re": "in the place of one of the garden's own", "quanti": 3, "dico": "e in meno di sette minuti arrivano tre pattern nuovi"}],
        ["uno_di", {"sonde": piene, "controllo": ["msg", {"ha": "WRITTEN, HISTORY KEEPS"}], "dico": "con la scritta sullo schermo"}]],
        orecchio="i dieci minuti interi (la macchina ne aspetta sette, e vuole tre pattern nuovi)")
    _fine(pr, at(4 * N, 2), playing=True)


def stampa(nomi=None, senza=None, vedi=False):
    """the rows, as the simulator in the FM-1's place leaves them"""
    n_ok = n = 0
    for p in PROVE:
        if nomi and p[0] not in nomi:
            continue
        sess = sessione(costruisci(p[0], senza))
        out = corri(sess)
        rec = out["fm1"]
        res = R.valuta(sess, rec)
        dur = sess["eventi"][-1][0] / 1000.0
        print("%s  %s  (%d eventi, %.0f s, %d sonde di %d)" % (p[0], p[1], len(sess["eventi"]), dur, len(rec["sonde"]), len(sess["sonde"])))
        for r in res:
            n += 1
            n_ok += r["esito"] == R.A_POSTO
            print("   %-9s %-12s %s" % (r["id"], r["esito"], r["testo"][:100]))
            if vedi or r["esito"] != R.A_POSTO:
                for x in r["visto"]:
                    print("             . " + x)
    print("%d righe, %d a posto" % (n, n_ok))
    return n - n_ok


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="le righe del foglio delle prove, fatte dal simulatore al posto dell'FM-1")
    ap.add_argument("nomi", nargs="*", help="solo queste sessioni")
    ap.add_argument("--senza", help="senza il gesto di questa riga (deve risultare NON a posto)")
    ap.add_argument("--vedi", action="store_true", help="cosa ha visto ogni controllo")
    ap.add_argument("--no-build", action="store_true")
    a = ap.parse_args()
    if not a.no_build:
        E.build()
    else:
        E.BIN = os.environ.get("SAGGA_SIM_BIN", "/tmp/sagga_sim_esp")
    try:
        rc = stampa(a.nomi, a.senza, a.vedi)
    finally:
        if not a.no_build:
            try:
                os.unlink(E.BIN)
            except OSError:
                pass
    sys.exit(1 if rc else 0)
