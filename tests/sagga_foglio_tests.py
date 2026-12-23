#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.46.2: the rows of the sheet of the hand tests, done by the machine (tests/sagga_foglio.py: the written
sessions; tools/hwtest/sagga_righe.py: what looks at them; tools/hub/sagga_banco.py: the Pi's banco, with the bridge's
regista, pilot and garden inside it; tests/sagga_vivo.py: the simulator played live in the FM-1's place).

  * the evaluator on records made by hand: every control sees what is there and says no to what is not; a session that
    ended early leaves its rows "non fatta"; a plan newer than the program is said, never a crash;
  * every written session of the whole FM-1's plan, the simulator in the FM-1's place: each row is "a posto" - and
    WITHOUT ITS OWN GESTURE it is not (a control that would say yes to anything proves nothing);
  * the same sessions played by the Pi's own run_session in front of the live simulator (the project imported by its
    own load_project): the same rows; and the comparison does them again in the simulator and finds nothing;
  * the banco's sessions - the pilot, the garden - played live with the banco's own Regia: each row "a posto", and
    without its gesture not (the pilot's: always; the garden's take minutes: with SAGGA_FOGLIO_LUNGO=1);
  * a plan with these sessions is a file the Pi's programs read: JSON, the projects in it, under 1000 events a session.

    python3 tests/sagga_foglio_tests.py [--no-build] [solo NOME ...]
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sagga_foglio as F          # noqa: E402
import sagga_vivo as V            # noqa: E402
import sagga_banco as BC          # noqa: E402

E, H, S, T, R = F.E, F.H, F.S, F.T, F.R
CHECKS, FAILS = [0], []
A_POSTO = R.A_POSTO


def check(cond, what):
    CHECKS[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


def group(name):
    print(name)


# ------------------------------------------------------------------------------------------- records made by hand
def fake(probes, music=None, go=1000, regia=None, two=False):
    """a session and its record: probes [(ms after GO, clock tick, the probe's text)], music [(ms after GO, st, d1,
    d2[, port])] (FA, F8 and the notes as the Pi hears them)"""
    sess = {"nome": "x", "eventi": [[t, T.PROBE, 0, 0] for t, _, _ in probes], "sonde": ["s%d" % k for k in range(len(probes))]}
    rec = {"go_ms": go, "presi": {str(k): [go + t, gc] for k, (t, gc, _) in enumerate(probes)},
           "sonde": {str(k): text for k, (_, _, text) in enumerate(probes)}, "midi": [list(m) + ([1] if len(m) == 4 else []) for m in music or []],
           "done": {"applied": len(probes)}, "abort": None, "errore": None}
    if two:
        rec["hello_prima"] = {"usb_ports": 2, "version": "0.46.2"}
    if regia is not None:
        rec["regia"] = regia
    return sess, rec


def clocked(bars, notes, t0=100, tick_ms=20.0, ch=0):
    """FA at t0, a tick every tick_ms, the notes [(tick, note, velocity[, channel])] right after their tick"""
    out = [(t0, 0xFA, 0, 0)]
    by = {}
    for n in notes:
        by.setdefault(n[0], []).append(n)
    for k in range(bars * R.BAR):
        t = t0 + 1 + k * tick_ms
        out.append((t, 0xF8, 0, 0))
        for n in by.get(k, []):
            out.append((t + 0.3, 0x90 | (n[3] if len(n) > 3 else ch), n[1], n[2]))
    return out


def row(controls, **kw):
    return dict({"id": "t/1", "testo": "una riga", "controlli": controls}, **kw)


def verdict(sess, rec, controls):
    s = dict(sess, righe=[row(controls)])
    return R.valuta(s, rec)[0]


def t_valutatore():
    group("the evaluator on records made by hand: each control, yes and no")
    P = lambda play, msg, extra="": "PROBE G play=%d en=50 mute=0004 solo=0000 sel=3 %s msg=%s\nPROBE T1 ch=1 pat=1 pon=4/0/0 sw=50 len=32\nPROBE T2 ch=4 pat=2 pon=2/7/0 sw=54 len=16\nPROBE H ms=1 gc=0\n" % (play, extra, msg)
    kick = [(b * 96 + s * 6, 60, 100) for b in range(4) for s in (0, 4, 8, 12)]
    snare = [(b * 96 + s * 6, 38, 90 + 5 * b, 3) for b in range(4) for s in (4, 12)]
    roll = [(3 * 96 + 72 + 3 * k, 40, 60 + 5 * k, 3) for k in range(8)]      # (another drum of the same track: note 40)
    music = clocked(4, kick + snare + roll)
    sess, rec = fake([(50, 0, P(0, "TECHNO BAND #1: 10 TRACKS")), (2100, 100, P(1, "RISER: T2 ROLLS, ENERGY UP")), (7900, 390, P(1, ""))], music)
    w = lambda i, n=1: {"da": 0, "i": i, "n": n, "dopo": True}

    def yes(controls, what):
        r = verdict(sess, rec, controls)
        check(r["esito"] == A_POSTO, "%s: a posto (%s %s)" % (what, r["esito"], r["visto"]))

    def no(controls, what, esito=R.NON_A_POSTO):
        r = verdict(sess, rec, controls)
        check(r["esito"] == esito, "%s: %s (%s %s)" % (what, esito, r["esito"], r["visto"]))
    yes([["msg", {"sonda": 0, "ha": "TECHNO BAND #1"}]], "msg ha")
    no([["msg", {"sonda": 0, "ha": "DUB BAND"}]], "msg ha, another text")
    yes([["msg", {"sonda": 1, "re": "^RISER: T[0-9]+ ROLLS"}], ["msg", {"sonda": 2, "non": "RISER"}]], "msg re / non")
    yes([["campo", {"sonda": 1, "campo": "play", "op": "==", "v": 1}], ["campo", {"sonda": 0, "chi": "T2", "campo": "pon", "parte": 1, "op": ">", "v": 5}],
         ["campo", {"sonda": 0, "campo": "mute", "bit": True, "op": "==", "v": 1}],
         ["campo", {"sonda": 0, "campo": "mute", "maschera": "000C", "op": "==", "v": "0004"}],
         ["campo", {"sonda": 0, "campo": "mute", "maschera": "000C", "bit": True, "op": "==", "v": 1}]], "campo: a number, a part, the bits of a mask")
    no([["campo", {"sonda": 0, "campo": "play", "op": "==", "v": 1}]], "campo: another value")
    no([["campo", {"sonda": 0, "campo": "nonesiste", "op": "==", "v": 1}]], "campo: a field the probe has not")
    no([["campo", {"sonda": 9, "campo": "play", "op": "==", "v": 1}]], "campo: a probe that never came", R.NON_FATTA)
    yes([["cambia", {"prima": 0, "dopo": 1, "campo": "play", "come": "diverso"}], ["cambia", {"prima": 1, "dopo": 2, "chi": ["T1", "T2"], "campo": "pat", "come": "uguale"}],
         ["cambia", {"prima": 0, "dopo": 1, "campo": "play", "op": ">"}]], "cambia")
    no([["cambia", {"prima": 0, "dopo": 1, "campo": "en", "come": "diverso"}]], "cambia: it did not")
    yes([["note", {"traccia": 1, "win": w(0, 4), "op": "==", "n": 16}], ["per_battuta", {"traccia": 1, "win": w(0, 4), "uguali": True}],
         ["per_battuta", {"traccia": 2, "win": w(2, 2), "conti": [["==", 2], ["==", 10]]}], ["passi", {"traccia": 1, "win": w(1), "passi": [0, 4, 8, 12]}],
         ["passi", {"traccia": 1, "win": w(0, 4), "passi": [0, 4, 8, 12], "ogni_battuta": True}],
         ["passi", {"traccia": 1, "win": w(1), "passi": [1, 2, 3], "come": "nessuno"}]], "note, per_battuta, passi")
    no([["passi", {"traccia": 1, "win": w(1), "passi": [0, 4, 8]}]], "passi: one more is played")
    no([["note", {"traccia": 1, "win": w(3, 2), "op": ">", "n": 0}]], "a window the music did not reach", R.NON_FATTA)
    yes([["stesso", {"traccia": 1, "a": w(2), "b": w(0)}], ["stesso", {"traccia": 2, "a": w(3), "b": w(0), "come": "diverso"}],
         ["stesso", {"traccia": 2, "a": w(3), "b": w(0), "come": "contiene"}], ["stesso", {"tracce": [1, 2], "a": w(1), "b": w(0)}],
         ["stesso", {"tracce": [1, 2], "a": w(3), "b": w(0), "come": "diverso"}], ["piu", {"traccia": 2, "a": w(3), "b": w(2), "di": 4}],
         ["piu", {"traccia": 2, "a": w(2), "b": w(3), "op": "<"}]], "stesso, piu")
    no([["stesso", {"traccia": 2, "a": w(3), "b": w(0)}]], "stesso: the roll makes it another bar")
    no([["stesso", {"traccia": 2, "a": w(0), "b": w(3), "come": "contiene"}]], "contiene: the thin one has not the full one's notes")
    yes([["vel", {"traccia": 2, "win": w(0, 4), "nota": 38, "cresce": True, "di_piu": 5}], ["vel", {"traccia": 2, "win": w(3), "nota": 40, "di": "min", "op": "==", "v": 60}], ["vel", {"traccia": 1, "win": w(0), "di": "max", "op": "==", "v": 100}],
         ["altezze", {"traccia": 1, "a": w(0), "ha": [60], "non_ha": [38]}], ["altezze", {"traccia": 1, "a": w(1), "b": w(0)}],
         ["prima_nota", {"traccia": 1, "a": w(1), "b": w(0)}], ["suonano", {"win": w(0), "tracce": [1, 2], "tacciono": []}],
         ["anticipo", {"traccia": 1, "win": w(0, 2), "tick": 0}], ["tempo", {"win": w(0, 3)}]], "vel, altezze, prima_nota, suonano, anticipo, tempo")
    no([["suonano", {"win": w(0), "tracce": [1], "tacciono": [2]}]], "suonano: a track that should be silent plays")
    no([["anticipo", {"traccia": 1, "win": w(0, 2), "tick": 1}]], "anticipo: the notes are on their step")
    # a clock that stumbles: a tick 30 ms late in bar 2
    late = [(t + (30 if (m[1] == 0xF8 and 2200 < t < 2230) else 0),) + tuple(m[1:]) for m in music for t in [m[0]]]
    s2, r2 = fake([(50, 0, P(0, ""))], sorted(late))
    r = verdict(s2, r2, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == R.NON_A_POSTO, "tempo: a tick that comes 30 ms late is seen (%s)" % r["visto"])
    # 0.46.4: WHOSE THE HOLE IS. (a) a probe of the test that cost: due at 2210, taken 10 ms later - the tick it held 12 ms
    # late, the next on time: not the clock stumbling
    PH = lambda lag: P(1, "") .replace("PROBE H ms=1 gc=0", "PROBE H ms=1 gc=0 lag=%d late=0 lost=0 q=1" % lag)
    held = sorted([(t + (12 if (m[1] == 0xF8 and 2205 < t < 2225) else 0),) + tuple(m[1:]) for m in music for t in [m[0]]])
    s5, r5 = fake([(50, 0, P(0, "")), (2210, 105, PH(11)), (5000, 245, PH(2))], held)
    r5["presi"]["1"][0] += 10
    r = verdict(s5, r5, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == A_POSTO and "sonda della prova" in r["visto"][0] and "giro piu' lungo dell'FM-1: 11 ms" in r["visto"][0],
          "tempo, 0.46.4: the tick a probe of the test held (it took 10 ms of the FM-1's loop) is not the clock stumbling, and is said (%s)" % r["visto"])
    s5b, r5b = fake([(50, 0, P(0, "")), (2210, 105, PH(11)), (5000, 245, PH(2))], held)
    r = verdict(s5b, r5b, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == R.NON_A_POSTO, "... the same late tick beside a probe that cost nothing (taken at its time): the clock's own (%s)" % r["visto"])
    # (b) the FM-1's own longest pass: a loop that stood still 40 ms fails the row whatever the ticks say
    s6, r6 = fake([(50, 0, P(0, "")), (2210, 105, PH(40)), (5000, 245, PH(2))], music)
    r = verdict(s6, r6, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == R.NON_A_POSTO and "giro piu' lungo dell'FM-1: 40 ms" in r["visto"][0], "tempo: the FM-1 says its loop stood still 40 ms: not a posto (%s)" % r["visto"])
    # (c) the listener held up: nothing stamped for 120 ms, then everything at once
    def hole(t):
        return 2401.0 if 2280 < t <= 2401 else t
    froze = sorted([(hole(m[0]),) + tuple(m[1:]) for m in music])
    s7, r7 = fake([(50, 0, P(0, "")), (5000, 245, PH(11))], froze)
    r7["fermate"] = [[2283.0, 118.0]]
    r = verdict(s7, r7, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == A_POSTO and "il programma di prova si e' fermato" in r["visto"][0],
          "tempo: a hole of 120 ms where the banco wrote that it stood still itself (fermate): not the FM-1's clock, and said (%s)" % r["visto"])
    s7b, r7b = fake([(50, 0, P(0, "")), (5000, 245, PH(11))], froze)
    r = verdict(s7b, r7b, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == A_POSTO, "... a collection from before 0.46.4 (no fermate): the hole and then six ticks in the same instant, the FM-1's "
          "own longest pass 11 ms - the listener's too (%s)" % r["visto"])
    s7c, r7c = fake([(50, 0, P(0, "")), (5000, 245, PH(60))], froze)
    r = verdict(s7c, r7c, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == R.NON_A_POSTO, "... the same hole when the FM-1 says its loop stood still 60 ms: the FM-1's (%s)" % r["visto"])
    slow = sorted([(t + (120 if (m[1] == 0xF8 and t > 2280) else 0),) + tuple(m[1:]) for m in music for t in [m[0]]])
    s7d, r7d = fake([(50, 0, P(0, "")), (5000, 245, PH(11))], slow)
    r = verdict(s7d, r7d, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == R.NON_A_POSTO, "... a hole with no ticks in the same instant after it (the clock really late from there): seen (%s)" % r["visto"])
    s7e, r7e = fake([(50, 0, P(0, "")), (5000, 245, PH(11))], music)
    r7e["conti"] = {"usb": {"tx_wait_max": 90}}
    r = verdict(s7e, r7e, [["tempo", {"win": w(0, 3)}]])
    check(r["esito"] == R.NON_A_POSTO and "USB" in r["visto"][0], "tempo: the FM-1's USB kept waiting 45 ms by the computer: not a posto (%s)" % r["visto"])
    # 0.46.4 conto: the session's own counts
    s8, r8 = fake([(50, 0, P(0, ""))], music, regia={"persi": 0, "di_nuovo": 2})
    r8["conti"] = {"usb": {"sx_missed": 0, "tx_wait_max": 0}}
    r = verdict(s8, r8, [["conto", {"dove": "conti", "campo": "usb.sx_missed", "op": "==", "v": 0}], ["conto", {"dove": "regia", "campo": "persi", "op": "==", "v": 0}],
                         ["conto", {"dove": "regia", "campo": "di_nuovo", "op": ">=", "v": 1, "nome": "mosse rimandate"}]])
    check(r["esito"] == A_POSTO and r["visto"][-1] == "mosse rimandate = 2", "conto: the account's and the regista's counts (%s)" % r["visto"])
    r8["conti"]["usb"]["sx_missed"] = 3
    r = verdict(s8, r8, [["conto", {"dove": "conti", "campo": "usb.sx_missed", "op": "==", "v": 0}]])
    check(r["esito"] == R.NON_A_POSTO, "conto: three frames the FM-1 did not take: not a posto")
    del r8["conti"]
    r = verdict(s8, r8, [["conto", {"dove": "conti", "campo": "usb.sx_missed", "op": "==", "v": 0}]])
    check(r["esito"] == R.NON_FATTA and "0.46.4" in r["visto"][0], "conto: a session with no account (an older runner): not done, and why (%s)" % r["visto"])
    # the remote's port: the grid's lights, the values for the tablet
    lights = [(60, 0x9F, 2 * 16 + 5, 13, 2), (61, 0x9F, 0, 3, 2), (62, 0xBE, 17, 5, 2), (900, 0x9F, 2 * 16 + 5, 0, 2), (950, 0xBB, 56, 70, 2), (10, 0x90, 60, 100, 1)]
    s3, r3 = fake([(50, 0, P(0, "")), (1000, 0, P(0, ""))], lights, two=True)
    for controls, want, what in (
            ([["luci", {"sonda": 0, "pad": [5, 2], "v": 13}], ["luci", {"sonda": 0, "ctl": 17, "v": 5}], ["luci", {"sonda": 1, "pad": [5, 2], "op": "!=", "v": [13, 3]}],
              ["luci", {"sonda": 0, "conta": {"y": [0, 2], "ruoli": [3, 13]}, "op": "==", "v": 2}]], A_POSTO, "luci: a pad, a button, a count"),
            ([["luci", {"sonda": 1, "pad": [5, 2], "v": 13}]], R.NON_A_POSTO, "luci: the pad went dark"),
            ([["manda", {"prima": 0, "dopo": 1, "st": 0xBB, "d1": 56, "v": 70, "due_porte": True}]], A_POSTO, "manda: the value for the tablet"),
            ([["manda", {"prima": 0, "dopo": 1, "st": 0xBB, "d1": 57}]], R.NON_A_POSTO, "manda: another controller")):
        r = verdict(s3, r3, controls)
        check(r["esito"] == want, "%s: %s (%s %s)" % (what, want, r["esito"], r["visto"]))
    r3["hello_prima"]["usb_ports"] = 1
    r = verdict(s3, r3, [["manda", {"prima": 0, "dopo": 1, "st": 0xBB, "d1": 56, "due_porte": True}]])
    check(r["esito"] == R.NON_FATTA and "USB" in r["visto"][0], "manda with one USB port: not done, and why (%s)" % r["visto"])
    r = verdict(s3, r3, [["versione", {"v": "0.46.2"}]])
    check(r["esito"] == A_POSTO, "versione (%s)" % r["visto"])
    r = verdict(s3, r3, [["versione", {"v": "0.47.0", "o": ["test"]}]])
    check(r["esito"] == R.NON_A_POSTO, "versione: another")
    # the regia
    st = lambda phase, slot, rests=None, led2=1: {"t": 0, "pilota": {"on": True, "section": "PIENO", "coming": None},
                                                 "giardino": {"on": True, "playing": True, "clima": {"acqua": 0.0}, "humus": {"count": 3},
                                                              "tracks": [dict({"t": 2, "phase": phase, "slot": slot}, **({"rests": rests} if rests is not None else {}))]},
                                                 "led": [[2] + [0] * 15, [0, 0, led2] + [0] * 13], "stato": {"queue": 0}}
    regia = {"stati": {"0": st("cresce", 1), "1": st("appassisce", 1), "2": st(None, 1, rests=1)}, "parte": True, "mandati": 5, "sentiti": 9, "errore": None,
             "detti": [[100, "giardino", "garden: T3 is the garden's"], [2500, "giardino", "garden: T3: rests (1 phrase)"], [2600, "pagina", "riavvia "]]}
    s4, r4 = fake([(50, 0, P(1, "")), (2100, 100, P(1, "")), (7900, 390, P(1, ""))], music, regia=regia)
    for controls, want, what in (
            ([["regia", {"sonda": 0, "chi": "pilota", "campo": "section", "op": "==", "v": "PIENO"}], ["regia", {"sonda": 0, "chi": "giardino", "campo": "clima.acqua", "op": "==", "v": 0}],
              ["regia", {"sonda": 0, "chi": "led", "campo": "1.2", "op": "==", "v": 1}], ["regia", {"sonda": 1, "traccia": 3, "campo": "phase", "op": "==", "v": "appassisce"}],
              ["regia", {"sonda": 0, "traccia": 3, "c'e'": True}], ["regia", {"sonda": 0, "traccia": 5, "c'e'": False}],
              ["regia", {"sonda": 0, "traccia": 3, "campo": "rests", "op": "<=", "v": 1, "o_manca": True}],
              ["regia", {"sonda": 2, "chi": "giardino", "campo": "humus.count", "rispetto": 0}], ["regia", {"sonda": 0, "chi": "pilota", "campo": "coming", "op": "manca"}]],
             A_POSTO, "regia: the pilot, the garden, a track, the lights' row, against another probe, not there"),
            ([["regia", {"sonda": 0, "chi": "pilota", "campo": "section", "op": "==", "v": "FINE"}]], R.NON_A_POSTO, "regia: another section"),
            ([["regia", {"sonda": 0, "traccia": 5, "campo": "phase", "op": "==", "v": "cresce"}]], R.NON_A_POSTO, "regia: a track the garden has not"),
            ([["detto", {"chi": "giardino", "ha": "T3 is the garden's"}], ["detto", {"prima": 1, "chi": "giardino", "re": "rests \\("}],
              ["detto", {"prima": 1, "chi": "giardino", "ha": "is the garden's", "nessuno": True}], ["detto", {"chi": "giardino", "re": "garden:", "quanti": 2}]],
             A_POSTO, "detto: a line, after a probe, none, how many"),
            ([["detto", {"chi": "pilota", "ha": "anything"}]], R.NON_A_POSTO, "detto: nobody said it"),
            ([["uno_di", {"sonde": [0, 1, 2], "controllo": ["regia", {"traccia": 3, "campo": "phase", "op": "==", "v": "appassisce"}]}],
              ["uno_di", {"sonde": [0, 1], "tutti": True, "controllo": ["campo", {"campo": "play", "op": "==", "v": 1}]}]], A_POSTO, "uno_di: one of them, all of them"),
            ([["uno_di", {"sonde": [0, 2], "controllo": ["regia", {"traccia": 3, "campo": "phase", "op": "==", "v": "appassisce"}]}]], R.NON_A_POSTO, "uno_di: none"),
            ([["altalena", {"sonde": [0, 1, 2]}]], A_POSTO, "altalena: the voice withered and rests")):
        r = verdict(s4, r4, controls)
        check(r["esito"] == want, "%s: %s (%s %s)" % (what, want, r["esito"], r["visto"]))
    # the garden's print: the same words, the same print; the plan expects another: said beside the rows, and in the report
    fp = R.impronta(r4)
    check(fp and len(fp) == 10 and fp == R.impronta(dict(r4, regia=dict(regia, detti=[[9, d[1], d[2]] for d in regia["detti"]])))
          and fp != R.impronta(dict(r4, regia=dict(regia, detti=regia["detti"][:1]))) and R.impronta(rec) is None,
          "the garden's print: its words, not their times; no garden: none (%s)" % fp)
    rows = [{"id": "9/1", "testo": "a", "controlli": [["detto", {"chi": "giardino", "ha": "T3 is the garden's"}]]},
            {"id": "9/2", "testo": "b", "controlli": [["detto", {"chi": "pilota", "ha": "nothing"}]]}]
    same = R.valuta(dict(s4, righe=rows, regia={"giardino": True, "atteso": fp}), r4)
    other = R.valuta(dict(s4, righe=rows, regia={"giardino": True, "atteso": "0000000000"}), r4)
    none = R.valuta(dict(s4, righe=rows, regia={"giardino": True}), r4)
    md = "\n".join(R.righe_md([("x", other)]))
    check(not any(r.get("giardino") for r in same + none) and all(r.get("giardino") for r in other)
          and [r["esito"] for r in other] == [r["esito"] for r in same] == [A_POSTO, R.NON_A_POSTO],
          "the garden the plan expects: nothing said; another: every row of the session carries the word, its verdict as it was")
    check(md.count("rifai la prova") == 1 and "Attenzione" in md.split("9/2")[1] and "Attenzione" not in md.split("9/2")[0],
          "the report: the word beside the row that is not a posto, not beside the one that is")
    regia["stati"]["2"] = st("fiorisce", 1)
    r = verdict(s4, r4, [["altalena", {"sonde": [0, 1, 2]}]])
    check(r["esito"] == R.NON_A_POSTO and "torna" in r["visto"][0], "altalena: withered, then in flower again in the same place: seen (%s)" % r["visto"])
    r = verdict(s4, r4, [["altalena", {"sonde": [0]}]])
    check(r["esito"] == R.NON_FATTA, "altalena: no voice seen withering: not done")
    r = verdict(sess, rec, [["regia", {"sonda": 0, "chi": "pilota", "campo": "on", "op": "==", "v": True}]])
    check(r["esito"] == R.NON_FATTA, "regia in a session without one: not done")
    # a session that ended early; a control this program does not know; no controls; junk
    for why, change in (("errore", {"errore": "l'FM-1 non manda niente da 6 s"}), ("abort", {"abort": 3}), ("go", {"go_ms": None})):
        r = verdict(sess, dict(rec, **change), [["note", {"traccia": 1, "win": w(8, 1), "op": ">", "n": 0}]])
        check(r["esito"] == R.NON_FATTA, "a session that ended early (%s): not done (%s)" % (why, r))
    r = verdict(sess, rec, [["controllo_del_futuro", {}]])
    check(r["esito"] == R.NON_FATTA and "aggiorna" in r["visto"][0], "a control of a newer plan: said (%s)" % r["visto"])
    check(verdict(sess, rec, [])["esito"] == R.NON_FATTA, "a row with no control: not done")
    r = verdict(sess, rec, [["campo", {"sonda": "x"}], ["passi", {}]])
    check(r["esito"] == R.NON_FATTA, "a control with broken parameters: not done, no crash (%s)" % r["visto"])
    check(R.valuta({}, {}) == [] and R.valuta(None, None) == [], "nothing to do: nothing")
    res = R.valuta(dict(sess, righe=[row([["msg", {"sonda": 0, "ha": "TECHNO"}]], orecchio="come suona"), dict(row([["msg", {"sonda": 0, "ha": "DUB"}]]), id="t/2")]), rec)
    md = "\n".join(R.righe_md([("x", res)]))
    check(R.riassunto(res) == (1, 1, 0) and "**1 a posto**" in md and "**NON a posto**" in md and "Resta a te: come suona" in md and "| t/2 |" in md,
          "the report's table: the counts, the ear's part (%s)" % md[:200])


# ------------------------------------------------------------------------------------------ the written sessions
def t_piano():
    group("the written sessions as a plan: the names, the rows' ids, the size, the projects, JSON")
    fm1, banco = F.prove("fm1"), F.prove("banco")
    names = [s["nome"] for s in fm1 + banco]
    ids = [r["id"] for s in fm1 + banco for r in s["righe"]]
    check(len(names) == len(set(names)) and len(ids) == len(set(ids)), "every session and every row once (%s)" % sorted(x for x in ids if ids.count(x) > 1))
    check(len(fm1) >= 35 and sum(len(s["righe"]) for s in fm1) >= 55 and len(banco) >= 10 and sum(len(s["righe"]) for s in banco) >= 30,
          "the FM-1's plan: %d sessions, %d rows; the banco's: %d, %d" % (len(fm1), sum(len(s["righe"]) for s in fm1), len(banco), sum(len(s["righe"]) for s in banco)))
    check(all(len(s["eventi"]) <= 1000 and s["eventi"][-1][1] == T.END for s in fm1 + banco), "under 1000 events each, END last")
    check(all("reali" not in s for s in fm1) and all("reali" in s for s in banco), "the FM-1's have no real roads, the banco's do")
    check(all(isinstance(c, list) and len(c) == 2 and c[0] in R.CONTROLLI for s in fm1 + banco for r in s["righe"] for c in r["controlli"]),
          "every control is one the Pi's program knows")
    pj = F.progetti_b64(fm1 + banco)
    check(set(pj) == {"set"} and F.B.check_image(F.progetto("set")) is None, "the projects of the plan: the set, an image the FM-1 takes")
    text = json.dumps({"sessioni": fm1 + banco, "progetti": pj})
    back = json.loads(text)
    check(back["sessioni"][0]["righe"] == fm1[0]["righe"] and len(text) < 3000000, "JSON and back (%d KB)" % (len(text) // 1024))
    regie = [s for s in banco if s.get("regia") is not None]
    check(len(regie) >= 10 and all(set(s["regia"]) <= {"pilota", "giardino", "clima", "dadi", "atteso", "pattern"} for s in regie) and
          all(isinstance(s["regia"].get("dadi"), int) and s["regia"].get("atteso") == F.ATTESI.get(s["nome"]) and F.ATTESI.get(s["nome"])
              for s in regie if s["regia"].get("giardino")) and
          all(r[0] in ("grid", "grid_start", "pagina", "diretto", "regia") for s in banco for r in s["reali"]), "the banco's sessions with the regia; the real roads' kinds")
    minutes = sum(s["eventi"][-1][0] for s in fm1) / 60000.0, sum(s["eventi"][-1][0] for s in banco) / 60000.0
    check(minutes[0] < 20 and minutes[1] < 40, "how long on the FM-1: %.0f minutes of music for the FM-1's rows, %.0f for the banco's" % minutes)
    return minutes


def t_fm1(only=None):
    group("the FM-1's plan: every row a posto with the simulator in the FM-1's place, and NOT without its gesture")
    rows = 0
    for nome, _, dove, _, _ in F.PROVE:
        if dove != "fm1" or (only and nome not in only):
            continue
        sess = F.sessione(F.costruisci(nome))
        fissi = {r["id"] for r in sess["righe"] if r.get("fisso")}      # (a row that looks at a fact: no gesture to leave out)
        out = F.corri(sess)
        res = R.valuta(sess, out["fm1"])
        bad = [(r["id"], r["esito"], r["visto"]) for r in res if r["esito"] != A_POSTO]
        check(res and not bad, "%s: %d rows a posto (%s)" % (nome, len(res), bad[:2]))
        rows += len(res)
        for r in res:
            if r["id"] in fissi:
                continue
            s2 = F.sessione(F.costruisci(nome, senza=r["id"]))
            r2 = [x for x in R.valuta(s2, F.corri(s2)["fm1"]) if x["id"] == r["id"]]
            check(r2 and r2[0]["esito"] != A_POSTO, "%s: the row %s without its gesture is not a posto (%s)" % (nome, r["id"], r2 and r2[0]["esito"]))
    print("  %d rows" % rows)
    # the FM-1's own settings: the rows are written for any of them (the profile is put to FULL by the session itself)
    for nome, settings in (("m37b", (2, 1)), ("w36a", (1, 2)), ("t33a", (2, 0))):
        if only and nome not in only:
            continue
        sess = F.sessione(F.costruisci(nome))
        res = R.valuta(sess, F.corri(sess, settings=settings)["fm1"])
        check(res and all(r["esito"] == A_POSTO for r in res), "%s with USB PORTS %d and profile %d: a posto (%s)" % (nome, settings[0], settings[1], [(r["id"], r["esito"]) for r in res]))


def t_runner(only=None):
    group("the same sessions played by the Pi's own run_session in front of the live simulator; the comparison")
    names = [p[0] for p in F.PROVE if p[2] == "fm1" and (not only or p[0] in only)]
    pick = names if os.environ.get("SAGGA_FOGLIO_LUNGO") else names[::3]         # (every third: each kind of session)
    for nome in pick:
        sess = F.sessione(F.costruisci(nome))
        rec = F.corri_vivo(sess)
        res = R.valuta(sess, rec)
        check(rec.get("done") and not rec.get("errore") and res and all(r["esito"] == A_POSTO for r in res),
              "%s through run_session, its project through load_project: a posto (%s %s)" % (nome, rec.get("errore"), [(r["id"], r["esito"]) for r in res if r["esito"] != A_POSTO]))
    for nome in [n for n in ("m37b", "w41a", "g36a") if n in names]:
        sess = F.sessione(F.costruisci(nome))
        out = F.corri(sess, settings=(2, 0))
        found, _ = H.compare(out)
        check(not [x for x in found if x[1] == "ERRORE"], "%s: the comparison does it again (its project imported) and finds nothing (%s)" % (nome, found[:2]))
    # a project the plan does not carry: the session does not begin, its rows are not done
    sess = F.sessione(F.costruisci("m37a"))
    rec = V.Banco().sessione(sess, projects={})
    res = R.valuta(sess, rec)
    check(rec.get("errore") and "progetto" in rec["errore"] and all(r["esito"] == R.NON_FATTA for r in res), "a plan without the session's project: not done, and why (%s)" % rec.get("errore"))


def gioca(nome, senza=None, passo=None):
    sess = F.sessione_banco(F.costruisci(nome, senza=senza))
    rec = F.corri_vivo(sess, passo=passo)
    return sess, rec, R.valuta(sess, rec)


def t_banco(only=None):
    group("the banco's sessions with the bridge's regista, the pilot and the garden inside the banco (Regia), played live")
    import glob
    import tempfile
    lungo = bool(os.environ.get("SAGGA_FOGLIO_LUNGO"))
    before = set(glob.glob(os.path.join(tempfile.gettempdir(), "sagga-regia-*")))
    for nome, _, dove, _, _ in F.PROVE:
        if dove != "banco" or (only and nome not in only):
            continue
        t0 = time.time()
        sess, rec, res = gioca(nome)
        garden = bool((sess.get("regia") or {}).get("giardino"))
        bad = [(r["id"], r["esito"], r["visto"]) for r in res if r["esito"] != A_POSTO]
        if bad and garden:                               # (the garden's worker thinks in real time, the live simulator runs
            print("  (%s: %s - again, at the wall's pace)" % (nome, [b[0] for b in bad]))     # five times faster: once more, slower)
            sess, rec, res = gioca(nome, passo=1.0)
            bad = [(r["id"], r["esito"], r["visto"]) for r in res if r["esito"] != A_POSTO]
        rg = rec.get("regia") or {}
        check(res and not bad and rg.get("parte") and not rg.get("errore"), "%s: %d rows a posto, the regia started (%s) in %.0f s" % (nome, len(res), bad[:2], time.time() - t0))
        if garden:                                       # the garden the session's dice give is the one the plan says
            fp, want = R.impronta(rec), F.ATTESI.get(nome)
            if fp != want and want:                      # (the live simulator runs five times faster than the worker thinks: once more, slower)
                print("  (%s: the garden's print is %s, not %s - again, at the wall's pace)" % (nome, fp, want))
                sess, rec, res = gioca(nome, passo=1.0)
                fp = R.impronta(rec)
            check(want and fp == want and sess["regia"].get("atteso") == want and not any(r.get("giardino") for r in res),
                  "%s: the garden of its dice (%s) is the one written in the plan (%s) - if the garden's mind was changed: "
                  "python3 tests/sagga_foglio_tests.py impronte" % (nome, fp, want))
        found, sim = BC.compare(dict(sess, fm1=rec))
        check(sim is None and [x for x in found if x[0] == "REGIA" and x[1] == "VISTO"] and not [x for x in found if x[1] == "ERRORE"],
              "%s: the comparison does not play it again, and says so (%s)" % (nome, [x for x in found if x[1] == "ERRORE"][:2]))
        if garden and not lungo:
            continue
        for r in res:
            if any(x["id"] == r["id"] and x.get("fisso") for x in sess["righe"]):
                continue
            _, _, r2 = gioca(nome, senza=r["id"])
            r2 = [x for x in r2 if x["id"] == r["id"]]
            check(r2 and r2[0]["esito"] != A_POSTO, "%s: the row %s without its gesture is not a posto (%s)" % (nome, r["id"], r2 and r2[0]["esito"]))
    # no folder of a regia is left behind
    left = set(glob.glob(os.path.join(tempfile.gettempdir(), "sagga-regia-*"))) - before
    check(not left, "no folder of a regia left in the temporary folder (%s)" % sorted(left)[:2])


def impronte():
    """the print of every garden session's garden, played twice: the table for tests/sagga_foglio.py (ATTESI)"""
    out = {}
    for nome, _, dove, _, _ in F.PROVE:
        if dove != "banco" or not (F.sessione_banco(F.costruisci(nome)).get("regia") or {}).get("giardino"):
            continue
        a = R.impronta(gioca(nome)[1])
        b = R.impronta(gioca(nome)[1])
        print("  %s: %s%s" % (nome, a, "" if a == b else "   (the second time %s: NOT the same garden twice - another number in DADI)" % b), flush=True)
        if a == b:
            out[nome] = a
    keys = sorted(out)
    print("ATTESI = {" + ",\n          ".join(", ".join('"%s": "%s"' % (k, out[k]) for k in keys[i:i + 5]) for i in range(0, len(keys), 5)) + "}")


def main(argv):
    if "impronte" in argv:
        E.BIN = "/tmp/sagga_sim_esp" if "--no-build" in argv else E.BIN
        if "--no-build" not in argv:
            E.build()
        S.BIN = E.BIN
        impronte()
        return 0
    only = None
    if "solo" in argv:
        only = set(argv[argv.index("solo") + 1:])
        argv = argv[:argv.index("solo")]
    if "--no-build" in argv:
        E.BIN = "/tmp/sagga_sim_esp"
    else:
        E.build()
    S.BIN = E.BIN
    t0 = time.time()
    t_valutatore()
    if not only:
        t_piano()
    t_fm1(only)
    t_runner(only)
    t_banco(only)
    print("sagga foglio: %d checks, %d failed (%.0f s)" % (CHECKS[0], len(FAILS), time.time() - t0))
    for f in FAILS[:30]:
        print("  FAIL:", f[:400])
    if "--no-build" not in argv:
        try:
            os.unlink(E.BIN)
        except OSError:
            pass
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
