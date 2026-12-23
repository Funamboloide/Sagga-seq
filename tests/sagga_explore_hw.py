#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ, l'esploratore sull'FM-1 vero.

1. Il piano (qui, in WSL):        python3 tests/sagga_explore.py --hw-piano build/hwtest/piano.json [--sessioni 20]
   le sessioni a caso dell'esploratore (una situazione, poi 60 gesti, una sonda dopo ognuno) come eventi a tempo:
   premi, lascia, gira, tasti, MASTER, sonda; 0.18: anche il MIDI che entra - il tablet (le pagine del hub: canali 12-14)
   e i pad del grid - come se arrivassero dalla porta del remoto (il PC al posto del Pi).
2. Sull'FM-1 (Windows):           tools/hwtest/run_hw_explore.ps1 piano.json
   per ogni sessione l'FM-1 si riavvia nel test, il PC preme i tasti ai tempi del piano, l'FM-1 dice dove ha preso
   ogni evento (il suo ms e il suo tick di clock) e manda le sonde; il PC tiene tutto in raccolta-<data>.json.
3. Il confronto (qui):            python3 tests/sagga_explore.py --hw raccolta-<data>.json
   ogni sessione rifatta nel simulatore con ogni evento dove l'FM-1 l'ha preso davvero: le due macchine devono essere
   uguali sonda per sonda. Piu' le regole sui dati dell'FM-1: FASE, NOTE APPESE, il clock, le note perse, il firmware
   che si pianta, il ciclo che si ferma. -> build/explore/RAPPORTO-HW.md

Senza FM-1, --hw-prova fa i passi 2 e 3 con il simulatore al posto dell'FM-1 (con il costo dello schermo acceso, come
il vero): deve dire che tutto e' uguale. E' nella suite dei test.
"""
import os
import random
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sagga_explore as E  # noqa: E402

S = E.S
sys.path.insert(0, os.path.join(E.ROOT, "tools", "hwtest"))
import sagga_testport as T  # noqa: E402
import sagga_righe as R     # noqa: E402  (0.46.2: the rows of the sheet a written session does)
import bisect  # noqa: E402

OFF = 400                         # the plan's first event, after GO (the PC has sent its first frames by then)
GO_SIM = 3000                     # the stand-in's GO: as an FM-1 a few seconds after its reboot
SX_RE = re.compile(r"^\s*(\d+) ms  SYSEX out ([0-9A-F ]+?)( port 2)?$")
MIDI_PORT_RE = re.compile(r"^\s*(\d+) ms  MIDI out ([0-9A-F]{2}) (\d+) (\d+)( port 2)?$")   # 0.20.4: the port too


def to_events(lines):
    """host script lines -> [(t, kind, a, b)], or None for a line the PC cannot do (a SysEx, a USB reconnect ...).
    0.18: MIDI that comes in (the tablet's pages, the grid's pads and buttons) as MIDI events on the remote's port"""
    out = []
    for line in lines:
        p = line.split()
        t, verb, a = int(p[0]), p[1], p[2:]
        if verb == "midi":
            st, d1, d2 = int(a[0], 0), int(a[1]), int(a[2])
            out.append((t, T.MIDI) + T.midi_ev(st, d1, d2, T.PORT2 if len(a) > 3 and a[3] == "2" else T.PORT_REMOTE))
        elif verb in ("pad", "ctl", "attach", "detach", "hb"):
            if verb == "pad":
                st, d1, d2 = 0x9F, int(a[1]) * 16 + int(a[0]), int(a[2]) if len(a) > 2 else 100
            elif verb == "ctl":
                st, d1, d2 = 0xBE, int(a[0]), int(a[1]) if len(a) > 1 else 127
            else:
                st, d1, d2 = 0xBF, 118, {"attach": 127, "detach": 0, "hb": 64}[verb]
            out.append((t, T.MIDI) + T.midi_ev(st, d1, d2))
        elif verb == "keys":
            m = int(a[0], 0)
            out.append((t, T.KEYS, m & 0x3FFF, m >> 14))
        elif verb == "press":
            out.append((t, T.PRESS, int(a[0]), 0))
        elif verb == "release":
            out.append((t, T.RELEASE, int(a[0]), 0))
        elif verb == "enc":
            out.append((t, T.ENC, int(a[0]), 8192 + int(a[1])))
        elif verb == "knob":
            out.append((t, T.KNOB, int(a[0]), 0))
        elif verb == "probe":
            out.append((t, T.PROBE, 0, 0))
        else:
            return None
    return out


def gesture_ok(g):
    s = S.Script()
    g.do(s, 1000)
    return to_events(E._lines(s)) is not None


def situation_ok(sit):
    s = S.Script()
    sit.setup(s)
    return to_events(E._lines(s)) is not None


HB_MS = 1500                      # 0.18: the grid's keep-alive, as the bridge sends it (the FM-1 lets go after 3.5 s of silence)


def session_plan(sit, gs, name):
    """the explorer's session (as session_check plays it) as the PC's events; the probes' roles beside"""
    s = S.Script()
    t0 = int(sit.setup(s)) + 600
    b = S.Script()
    t = t0 + 10
    roles = ["inizio", "pronto"]
    for k, g in enumerate(gs):
        t = int(g.do(b, max(t, t0 + 10 + k * 700)))
        b.raw(t0 + (k + 1) * 700 - 20, "probe")
        roles.append("gesto %d" % (k + 1))
    tend = t0 + (len(gs) + 1) * 700 + int(2 * E.BAR_MS)
    b.raw(tend, "probe")
    b.tap_btn(tend + 20, S.PLAY)
    b.raw(tend + 600, "probe")
    roles += ["battuta", "fermo"]
    lines = ["0 probe"] + E._lines(s) + ["%d probe" % t0] + E._lines(b)
    if sit.grid:                                        # (the bridge's keep-alive, the whole session long)
        lines = sorted(lines + ["%d hb" % k for k in range(HB_MS, tend + 600, HB_MS)], key=lambda x: int(x.split()[0]))
    ev = to_events(lines)
    ev = [(e[0] + OFF,) + tuple(e[1:]) for e in ev] + [(tend + 700 + OFF, T.END, 0, 0)]
    return {"nome": name, "situazione": sit.name, "gesti": [g.name for g in gs], "eventi": [list(e) for e in ev],
            "sonde": roles}


def situazioni_n():
    """how many situations the FM-1 can do by the PC (0.24: the plan's sessions when nobody says how many)"""
    return len([x for x in E.SITUAZIONI if x.hw and situation_ok(x)])


def piano(n, length, seed, tablet=0):
    """n sessions, a situation each in turn; 0.18: then `tablet` more in the tablet's situations (the tablet, the grid
    and the panel at once)"""
    sits = [x for x in E.SITUAZIONI if x.hw and situation_ok(x)]
    pool = [g for g in E.catalogo(grid=True, tablet=True) if g.name != "niente" and "andata" not in g.tags and not E.fondo(g) and gesture_ok(g)]
    rnd = random.Random(seed)
    out = []
    tab = [x for x in sits if x.tablet]
    for k in range(n + (tablet if tab else 0)):
        sit = sits[k % len(sits)] if k < n else tab[(k - n) % len(tab)]
        cand = [g for g in pool if E.fits(g, sit)]
        gs = [E.pick(rnd, cand, sit) for _ in range(length)]
        sp = session_plan(sit, gs, "s%03d" % (k + 1))
        while len(sp["eventi"]) > 1000 and len(gs) > 1:      # (the FM-1 keeps the places of 1024 events a session)
            gs = gs[:-1]
            sp = session_plan(sit, gs, "s%03d" % (k + 1))
        out.append(sp)
    return {"versione": 1, "firmware": "0.20", "seme": seed, "sessioni": out}


# ------------------------------------------------------------------------------------------------ the simulator as an FM-1

def _sx(t, b):
    return "%d sx %s" % (t, " ".join("%02X" % x for x in b[1:-1]))


# 0.46.2: a WRITTEN session (tests/sagga_foglio.py: a row of the sheet of the hand tests) may begin from a project - the
# set, a new project's image - that the Pi imports into the FM-1 before GO (the test's boot has the blank project of
# 0.32 and no NEW PROJECT). The stand-in and the replay import it too, before their GO: the same machine at the GO.
PROGETTI = {}                     # name -> the image (bytes): the plan's "progetti", the raccolta's


def progetti_di(data):
    """the projects a plan or a raccolta carries ("progetti": {name: base64}) are known from here on"""
    import base64
    for name, b64 in (data.get("progetti") or {}).items():
        PROGETTI[name] = base64.b64decode(b64)


def import_lines(image, end_ms):
    """the host script's lines of an IMPORT that is over 200 ms before end_ms: [(ms, "sx ...")] - a frame every 25 ms,
    closer if the time before end_ms is short (the simulator takes a frame at once; no answer is waited for)"""
    import zlib
    image = bytes(image)
    chunk = 256
    cnt = (len(image) + chunk - 1) // chunk
    frames = []
    for i in range(cnt):
        piece, data, acc, bits = image[i * chunk:(i + 1) * chunk], [], 0, 0
        for b in piece:                                # (8 bits into 7: the bridge's pack7, sagga_grid_bridge.py)
            acc |= b << bits
            bits += 8
            while bits >= 7:
                data.append(acc & 0x7F)
                acc >>= 7
                bits -= 7
        if bits:
            data.append(acc & 0x7F)
        frames.append(T.HEAD + [0x02] + T.put7(i, 2) + T.put7(cnt, 2) + data + [sum(data) & 0x7F, 0xF7])
    frames.append(T.HEAD + [0x03] + T.put7(len(image), 3) + T.put7(zlib.crc32(image), 5) + [0xF7])
    room = int(end_ms) - 260
    step = max(1, min(25, room // len(frames)))
    t0 = int(end_ms) - 200 - step * len(frames)
    if t0 < 20:
        raise ValueError("no room for the project's import before %d ms" % end_ms)
    return [(t0 + step * k, "sx " + " ".join("%02X" % x for x in f[1:-1])) for k, f in enumerate(frames)]


def project_extra(session, go_ms):
    """the import of the session's project, over before its HELLO (None: it begins from the test's blank project)"""
    name = session.get("progetto")
    if not name:
        return None
    if name not in PROGETTI:
        raise KeyError("the session %s begins from the project '%s', which this plan (or raccolta) does not carry" % (session.get("nome"), name))
    return import_lines(PROGETTI[name], go_ms - 40)


def merge_lines(text, extra):
    """a host script with more lines in it, every line in its time's place (the simulator keeps its events in the
    file's order); at the same ms the script's own first"""
    rows = []
    for k, line in enumerate(text.splitlines()):
        if line.strip():
            rows.append((int(line.split()[0]), 0, k, line))
    for k, line in enumerate(extra or []):
        rows.append((int(line.split()[0]), 1, k, line))
    rows.sort()
    return "\n".join(r[3] for r in rows) + "\n"


def sim_script(events, go_ms, lcdcost=False, replay=None, extra=None, listen=False):
    """the host script that does what the runner does: GO, then the frames paced as it paces them. replay: {idx: (ms, gc)}
    = every event where the FM-1 took it (its t from that ms, its tick as gc). 0.20.3, the banco's stand-in: listen =
    GO asks the FM-1 to hear its ports, extra = [(ms, "midi ...")] what comes in on them (the pages, the bridge)"""
    evs = []
    for i, e in enumerate(events):
        e = list(e)
        if replay is not None:
            if i not in replay:
                break                                  # (the FM-1 did not get that far: an abort, a crash)
            ms, gc = replay[i]
            e = [ms - go_ms] + e[1:4] + [gc]
        evs.append(tuple(e))
    lines = []
    if lcdcost:
        lines.append("0 lcdcost")
    lines += [_sx(go_ms - 30, T.hello()), _sx(go_ms, T.go(listen))]
    pacer = T.Pacer(evs)
    last = evs[-1][0] if evs else 0
    now = 5
    while pacer.sent < len(evs) and now < last + 1000:
        f = pacer.next_frame(now, pacer.free_estimate(now))
        if f:
            lines.append(_sx(go_ms + now, f[0]))
            pacer.sent += f[2]
            now += 3
        else:
            now += 50
    lines.append("%d end" % (go_ms + last + 1500))
    text = "\n".join(lines) + "\n"
    if extra:
        text = merge_lines(text, ["%d %s" % (int(round(x[0])), x[1]) for x in extra if x[0] < go_ms + last + 1500])
    return text, len(evs)


def run_sim(text, testboot=True, settings=None):
    """settings: (USB ports, profile), the FM-1's own settings (HELLO says them), else the simulator's (1, the first)"""
    env = dict(os.environ, HOST_NOWAV="1")
    if testboot:
        env["HOST_TESTBOOT"] = "1"
    if settings:
        env["HOST_SETTINGS"] = "%d,%d" % tuple(settings)
    with tempfile.TemporaryDirectory() as d:
        sp = os.path.join(d, "s.txt")
        with open(sp, "w") as f:
            f.write(text)
        p = subprocess.run([E.BIN, os.path.join(d, "o"), sp], capture_output=True, text=True, cwd=E.ROOT, env=env, timeout=900)
    return p.stdout


def collect(out):
    """the simulator's output -> a session record as the runner keeps one (go, presi, sonde, midi, done)"""
    rec = {"go_ms": None, "presi": {}, "sonde": {}, "midi": [], "done": None, "abort": None, "answers": []}
    pr = T.Probes()
    heard = T.Heard()
    for line in out.splitlines():
        m = SX_RE.match(line)
        if m:
            a = T.parse(bytes(int(x, 16) for x in m.group(2).split()))
            if not a:
                continue
            if a[0] == "probe":
                pr.add(*a[1])
            elif a[0] == "log":
                for idx, ms, gc in a[1]:
                    rec["presi"][str(idx)] = [ms, gc]
            elif a[0] == "go":
                rec["go_ms"] = a[1]
            elif a[0] == "hello":
                rec["hello_prima"] = a[1]
            elif a[0] == "done":
                rec["done"] = a[1]
            elif a[0] == "abort":
                rec["abort"] = a[1]
            elif a[0] == "heard":
                heard.add(*a[1])
            continue
        m = MIDI_PORT_RE.match(line)
        if m:
            rec["midi"].append([int(m.group(1)), int(m.group(2), 16), int(m.group(3)), int(m.group(4)), 2 if m.group(5) else 1])
    rec["sonde"] = {str(k): v for k, v in pr.done.items()}
    if heard.by_seq:
        rec["sentiti"] = heard.rows()
    return rec


def run_like_fm1(plan_session, lcdcost=True, settings=None):
    text, _ = sim_script(plan_session["eventi"], GO_SIM, lcdcost=lcdcost)
    rec = collect(run_sim(text, settings=settings))
    out = dict(plan_session)
    out["fm1"] = rec
    return out


# ---------------------------------------------------------------------------------------------------------- the comparison

def pdiff(a, b):
    """every field that differs between two probes, the track's step and the message too ([] = the same machine)"""
    out = []
    for who in ["G"] + ["T%d" % t for t in range(1, 17)]:
        x, y = a.get(who, {}), b.get(who, {})
        for k in sorted(set(x) | set(y)):
            if x.get(k) != y.get(k):
                out.append(("%s.%s" % (who, k), x.get(k), y.get(k)))
    return out


def msg_expiry(x):
    """the message line: one machine still shows it, the other has let it go (it lasts 1.6 s from when the key was
    read, and the boot one 3 s from the boot: the FM-1 reads its keys a few ms later and boots longer) = timing"""
    f, a, b = x
    return f == "G.msg" and (not a or not b)


BUNCH_LATE_MS = 100                                    # an event taken this much after its moment came late (a frame sent again)


def bunched_late(session, probes, i):
    """0.37.1: the events of the two gestures before probe i (and their probes) that the FM-1 took more than BUNCH_LATE_MS
    after their moment -> (how many, the worst ms) when two or more did, else None. Their moment: the plan's ms plus the
    session's own offset (the median of taken - planned: GO and the first frame)"""
    taken, evs = session["fm1"].get("presi") or {}, session["eventi"]
    offs = sorted(int(v[0]) - evs[int(k)][0] for k, v in taken.items() if int(k) < len(evs))
    if not offs:
        return None
    off = offs[len(offs) // 2]
    before = [j for j, _ in probes if j < i][-2:]
    lo = before[0] if before else 0
    late = [int(taken[str(j)][0]) - evs[j][0] - off for j in range(lo, i + 1) if str(j) in taken and j < len(evs)]
    late = [x for x in late if x > BUNCH_LATE_MS]
    return (len(late), max(late)) if len(late) >= 2 else None


def steps_only(d):
    """the steps moved, or a track's "ok" could not be asked on one side ("-": a realign due at the next tick, a length
    waiting for the bar): where the probe fell, not what the machine does"""
    return bool(d) and all(f.endswith(".step") or (f.endswith(".ok") and "-" in (a, b)) for f, a, b in d)


def edge_fields(d):
    """the steps moved, and with them only what a step's edge carries: the pattern a queue switched at the loop's end
    (pat, steps#): equal again later, this is the edge seen from its two sides"""
    return any(f.endswith(".step") for f, a, b in d) and all(f.split(".")[-1] in ("step", "pat", "steps#") for f, a, b in d)


def tuplet_steps(d, sp):
    """0.27's banco: every difference is the step of a polyrhythm's track (5 or 7 in the time of four: its step begins between
    two clock ticks), one step apart: the FM-1 plays that step on its own pass of the loop, a few ms after its time (the
    simulator's pass is a ms) - a probe in those ms reads it one step behind (the banco's b024: a 7:4 track inside a DJ
    loop of a 16th, for five probes in a row)"""
    if not d or not sp or not all(f.endswith(".step") for f, a, b in d):
        return False
    for f, a, b in d:
        t = sp.get(f.split(".")[0], {})
        try:
            div, ln, sa, sb = int(t.get("div", -1)), int(t.get("len", 64)) or 64, int(a), int(b)
        except (TypeError, ValueError):
            return False
        if not POLY_DIV[0] <= div < POLY_DIV[1] or (sb - sa) % ln not in (1, ln - 1):
            return False
    return True


POLY_DIV = (13, 19)                                    # (sagga_seq_core.h: SQ_DIV_PLAIN .. SQ_DIV_COUNT, the polyrhythms)


def at_step_edge(d, sp):
    """every difference is a track's step, the FM-1 one step behind or ahead of the simulator on all of them, the
    same way: the probe was read on the tick a step starts (the order of the two inside that tick)"""
    if not all(f.endswith(".step") for f, a, b in d):
        return False
    dirs = set()
    for f, a, b in d:
        try:
            sa, sb = int(a), int(b)
            ln = int(sp.get(f.split(".")[0], {}).get("len", 64)) or 64
        except (TypeError, ValueError):
            return False
        dd = (sb - sa) % ln
        if dd == 1:
            dirs.add(1)
        elif dd == ln - 1:
            dirs.add(-1)
        else:
            return False
    return len(dirs) == 1


def probe_events(session):
    """the indices of the probe events, in order, with their roles"""
    idx = [i for i, e in enumerate(session["eventi"]) if e[1] == T.PROBE]
    return list(zip(idx, session.get("sonde") or ["?"] * len(idx)))


def with_heard(events, replay, heard, go_ms):
    """0.20.3: the replay's events with what the FM-1 heard from its ports (the banco: the hub's pages, the bridge) as
    MIDI events where it heard each (its ms, its clock tick) -> (events, the plan's index of each or None). In one pass
    of the FM-1's loop the ports come before the test's events; only what came before the session's last event"""
    rows = []
    for i, e in enumerate(events):
        if i not in replay:
            break                                      # (the FM-1 did not get that far)
        ms, gc = replay[i][:2]
        rows.append((ms, 1, i, [ms - go_ms] + list(e[1:4]) + [gc], i))
    last = rows[-1][0] if rows else go_ms
    for k, h in enumerate(heard or []):
        ms, gc, st, d1, d2, cab = h[:6]
        if ms > last:
            continue
        a, b = T.midi_ev(st, d1, d2, T.PORT2 if cab else T.PORT1)
        rows.append((ms, 0, k, [ms - go_ms, T.MIDI, a, b, gc], None))
    rows.sort(key=lambda r: r[:3])
    return [r[3] for r in rows], [r[4] for r in rows]


def remap(rec, orig):
    """a replay's record, its events numbered as the plan's (the heard ones left out)"""
    for key in ("sonde", "presi"):
        rec[key] = {str(orig[int(k)]): v for k, v in rec[key].items() if int(k) < len(orig) and orig[int(k)] is not None}
    return rec


def _unpaired(st_, ht, end):
    """two lists of the times of one kind of message - the simulator's (already on the computer's clock) and the heard
    ones - walked together: each of the simulator's takes the next heard one if it is nearer to it than to its
    neighbours, and the two clocks are kept together as they go (they drift a few ms a minute). -> (the simulator's
    with no partner, the heard ones with none). A message that came late and the one that catches up after it (the
    FM-1's main loop stood still for a screen) cancel each other; nothing is said of the last quarter of a second"""
    miss, extra, j, off = [], [], 0, 0.0
    for i, t in enumerate(st_):
        if t + off > end - 250:
            break
        gaps = [g for g in ((st_[i + 1] - t) if i + 1 < len(st_) else 0, (t - st_[i - 1]) if i else 0) if g > 0]
        tol = max(0.6 * (min(gaps) if gaps else 200.0), 5.0)
        while j < len(ht) and ht[j] - (t + off) < -tol:
            extra.append(ht[j])
            j += 1
        if j >= len(ht) or ht[j] - (t + off) > tol:
            miss.append(t + off)
            continue
        off += 0.3 * (ht[j] - (t + off))
        j += 1
    extra += [x for x in ht[j:] if x <= end - 250]
    lost = []
    for m in miss:
        k = next((k for k, e in enumerate(extra) if abs(e - m) <= 150), None)
        if k is None:
            lost.append(m)
        else:
            extra.pop(k)
    return lost, extra


def lost_messages(hw_midi, sim_midi, music):
    """0.23.1: what the simulator sends and the computer did not hear from the FM-1 - clock ticks, note-ons, note-offs,
    each kind (and each note) by itself: -> (lost, extra), each [(what, n, [when, ms on the computer's clock])]. The
    two clocks are set against each other by the first messages of the two; nothing is said of a session too short"""
    ports = bool(hw_midi) and len(hw_midi[0]) > 4

    def kind(m):
        st, port = m[1], (m[4] if ports and len(m) > 4 else 1)
        if st == 0xF8:
            return ("tick", port)
        hi = st & 0xF0
        if hi in (0x80, 0x90) and music(m):
            return ("on" if hi == 0x90 and m[3] else "off", port, st & 15, m[2])
        return None
    hw = [(m[0], kind(m)) for m in hw_midi if kind(m)]
    sm = [(m[0], kind(m)) for m in sim_midi if kind(m)]
    n = min(50, len(hw), len(sm))
    if n < 20 or hw[-1][0] - hw[0][0] < 3000:
        return [], []
    off = sorted(hw[k][0] - sm[k][0] for k in range(n))[n // 2]
    end = hw[-1][0]
    lost, extra = [], []
    for key in sorted(set(k for _, k in hw) | set(k for _, k in sm)):
        ht = [t for t, k in hw if k == key]
        st_ = [t + off for t, k in sm if k == key]
        what = "tick di clock" if key[0] == "tick" else "%s canale %d nota %d" % ("note" if key[0] == "on" else "note-off", key[2] + 1, key[3])
        if ports and key[1] == 2:
            what += " (porta 2)"
        miss, more = _unpaired(st_, ht, end)
        if miss:
            lost.append((what, len(miss), [int(t) for t in miss]))
        if more:
            extra.append((what, len(more), [int(t) for t in more]))
    return lost, extra


def tick_apart_edge(gc_sim, gc_hw, d):
    """0.32.1: a probe the two read a clock tick apart (their gc), showing only what a step's edge carries (d: its
    differences) - the probe AFTER one read a tick apart with more than that in it (a scene landing on the bar line):
    that one is timing when this one is"""
    return gc_sim is not None and gc_hw is not None and abs(gc_sim - gc_hw) == 1 and (steps_only(d) or edge_fields(d))


def lost_in_both(lost, lost0, extra0):
    """0.32.1: what the computer did not hear of what BOTH replays send - the one moved a few ms to make a probe the
    FM-1's (lost) and the one with every event at the ms the FM-1 said (lost0, extra0: what that one lacks / has more of
    against the FM-1). -> ([(what, how many, when)] lost in both, how many only the moved replay sends). A replay that
    has MORE than the FM-1 says nothing against a message: it counts as not sending it"""
    n0 = {} if extra0 else {what: n_ for what, n_, _ in lost0}
    both = [(what, min(n_, n0[what]), when) for what, n_, when in lost if n0.get(what)]
    return both, sum(n_ for _, n_, _ in lost) - sum(n_ for _, n_, _ in both)


REREAD_MS = 14                                         # a probe read again by the simulator at most this much earlier ...
REREAD_OVER = 4                                        # ... and no more than the FM-1's own lag (its H.lag) and these ms


def reread_span(lag):
    """0.32.2: how many ms earlier the simulator may read a probe again to be where the FM-1 was. The FM-1 does a
    pass's work up to its lag after the ms (the probe says it, H.lag: 8-9 ms with the screen); the simulator, a ms a
    pass, has done it already. lag: the FM-1's, None when the probe does not say it"""
    lag = 9 if lag is None else max(0, int(lag))
    return min(REREAD_MS, lag + REREAD_OVER)


QUIET_AFTER = 400                 # ms after a session's last event: where the replay puts the runner's QUIET


def not_restarted(prev, session):
    """0.41.1: this session began on an FM-1 that had NOT restarted: the BOOT sent after the session before never got to
    its test (the runners before 0.41.1 did not look; from 0.41.1 they send it again). It answers the HELLO as the same
    boot - its count of the test's boots stands - and on its own clock that HELLO comes after the last event of the
    session before. The user's FM-1: s036 of the FM-1 completo of 0.41.0; b006, b009 and s026 of 0.38.0's"""
    hw = (prev or {}).get("fm1") or {}
    a, b = hw.get("hello_prima") or {}, (session.get("fm1") or {}).get("hello_prima") or {}
    if not (a.get("booted") and b.get("booted") and "boots" in a and a["boots"] == b.get("boots")):
        return False
    last = max([v[0] for v in (hw.get("presi") or {}).values()] or [hw.get("go_ms") or 0])
    return b.get("ms", 0) > last


def split_at(out, what, k):
    """the simulator's output in two, at its k-th (from 0) answer of that kind ("go", "hello") -> (before, from it on)"""
    lines = out.splitlines()
    seen = 0
    for i, line in enumerate(lines):
        m = SX_RE.match(line)
        if m:
            a = T.parse(bytes(int(x, 16) for x in m.group(2).split()))
            if a and a[0] == what:
                if seen == k:
                    return "\n".join(lines[:i]), "\n".join(lines[i:])
                seen += 1
    return out, ""


def before_lines(session):
    """0.41.1: the host script that brings the simulator where the FM-1 was when this session began without a restart
    (session["_prima"]: the session before) -> (its lines, how many GOs are in them): that session with every event where
    the FM-1 took it - the replay its own comparison settled on, if it was compared ("_rp", "_hd") - then the QUIET the
    runner ends a session with. One clock: the FM-1's ms are its ms since that boot, the simulator's the same"""
    prev = session["_prima"]
    hw = prev["fm1"]
    lines, n = before_lines(prev) if prev.get("_prima") else ([], 0)
    rp = prev.get("_rp") or {int(k): tuple(v) for k, v in hw["presi"].items()}
    heard = prev["_hd"] if "_hd" in prev else hw.get("sentiti")
    px = project_extra(prev, hw["go_ms"])              # (0.46.2)
    if heard:
        evs, _ = with_heard(prev["eventi"], rp, heard, hw["go_ms"])
        text, _ = sim_script(evs, hw["go_ms"], extra=px)
    else:
        text, _ = sim_script(prev["eventi"], hw["go_ms"], replay=rp, extra=px)
    mine = [ln for ln in text.splitlines() if ln.strip() and ln.split()[1] != "end"]
    last = max([v[0] for v in rp.values()] or [hw["go_ms"]])
    quiet = min(last + QUIET_AFTER, session["fm1"]["go_ms"] - 60)      # (before this session's HELLO, whatever the gap)
    return lines + mine + [_sx(quiet, T.quiet())], n + 1


def session_replay(session, rp, heard=None):
    """the simulator with the session's events where rp says ({index: (ms, gc)}) and what the FM-1 heard from its ports
    (heard) -> (its record, how many events it got). 0.41.1: a session that began without a restart ("_prima") after
    the session before in the same simulator, as the FM-1 did it - its record from its own GO on"""
    hw = session["fm1"]
    hp = hw.get("hello_prima") or {}
    settings = (hp.get("usb_ports", 1), hp.get("profile", 0)) if "usb_ports" in hp else None
    pre, skip = [], 0
    if session.get("_prima"):
        if "_pre" not in session:
            session["_pre"] = before_lines(session)
        pre, skip = session["_pre"]

    def run(text):
        if not skip:
            return run_sim(text, settings=settings)
        return split_at(run_sim("\n".join(pre) + "\n" + text, settings=settings), "go", skip)[1]
    px = project_extra(session, hw["go_ms"])           # 0.46.2: the project the session begins from, imported before its GO
    if heard:
        evs, orig = with_heard(session["eventi"], rp, heard, hw["go_ms"])
        text, _ = sim_script(evs, hw["go_ms"], extra=px)
        return remap(collect(run(text)), orig), sum(1 for o in orig if o is not None)
    text, n = sim_script(session["eventi"], hw["go_ms"], replay=rp, extra=px)
    return collect(run(text)), n


def compare(session, heard=None):
    """-> (findings [(rule, level, what)], the replay's record). 0.20.3 heard: [[ms, gc, st, d1, d2, cable]], what the FM-1
    heard from its ports (the banco), replayed where it heard it"""
    hw = session["fm1"]
    found = []
    if hw.get("errore"):
        found.append(("MORTO", "ERRORE", hw["errore"]))
    hello = hw.get("hello_dopo") or {}
    if hello.get("fault_pc"):
        found.append(("MORTO", "ERRORE", "il firmware si e' piantato (vettore %X, PC %08X)" % (hello.get("fault_vec", 0), hello["fault_pc"])))
    if hw.get("abort") is not None:
        found.append(("FERMATO", "DA GUARDARE", "fermato da una mano sull'FM-1"))
    if hw.get("go_ms") is None:
        found.append(("MORTO", "ERRORE", "l'FM-1 non ha risposto a GO"))
        return found, None
    if session.get("regia") is not None:               # 0.46.2: the Pi's regista, its pilot, its garden answered the FM-1 in
        rg = hw.get("regia") or {}                     # this session, phrase after phrase: no script written beforehand
        if rg.get("errore") or rg.get("parte") is False:   # does it again - the rows of the sheet it did are what it says
            found.append(("REGIA", "ERRORE", "la regia del Pi %s (%s)" % ("non e' partita" if rg.get("parte") is False else "si e' fermata",
                                                                          rg.get("errore") or "nessun motivo detto")))
        else:
            who = [n for k, n in (("pilota", "pilota"), ("giardino", "giardino"), ("pattern", "i pattern del Pi")) if session["regia"].get(k)]
            note = ""
            if rg.get("impronta"):                     # (the garden's print was not the plan's: the runner wrote the one it found)
                note = "; il giardino ha fatto altre mosse da quelle previste (impronta %s, attesa %s)" % (rg["impronta"], session["regia"].get("atteso"))
            found.append(("REGIA", "VISTO", "una sessione con la regia del Pi (%s): il simulatore non la rifa', valgono le righe del "
                          "foglio che ha fatto (%d messaggi mandati all'FM-1, %d sentiti%s)" % (
                              ", ".join(who) or "il regista da solo", rg.get("mandati", 0), rg.get("sentiti", 0), note)))
        return found, None
    if session.get("_prima"):                          # 0.41.1 (confronta: not_restarted)
        hq = hw.get("hello_prima") or {}
        found.append(("RIAVVIO", "VISTO", "l'FM-1 non era ripartito prima di questa sessione: non aveva preso il BOOT (lo stesso "
                      "avvio della %s: il contatore dei riavvii fermo a %s, acceso da %d s). Rifatta nel simulatore da dove quella "
                      "era finita, come l'ha fatta l'FM-1" % (session["_prima"]["nome"], hq.get("boots"), hq.get("ms", 0) // 1000)))
    replay = {int(k): tuple(v) for k, v in hw["presi"].items()}
    hp = hw.get("hello_prima") or {}
    settings = (hp.get("usb_ports", 1), hp.get("profile", 0)) if "usb_ports" in hp else None

    budget = [260]                                     # (0.23.1: the replays the two new searches may spend on a session)

    def replay_sim(rp, hd=None):
        return session_replay(session, rp, heard if hd is None else hd)

    sim, n = replay_sim(replay)
    sim0 = sim                                         # (0.32.1: the replay with every event at the ms the FM-1 said)
    probes = probe_events(session)
    hw_p = {int(k): T.probe_dict(v) for k, v in hw["sonde"].items()}
    sim_p = {int(k): T.probe_dict(v) for k, v in sim["sonde"].items()}
    common = [(i, r) for i, r in probes if i in hw_p and i in sim_p]
    missing = [r for i, r in probes if i < n and i not in hw_p]
    if missing:
        found.append(("SONDE", "DA GUARDARE", "%d sonde non arrivate dall'FM-1 (%s)" % (len(missing), ", ".join(missing[:4]))))
    # fields that differ at the very first probe are how the two are built, not what they do (a struct laid out
    # otherwise by the FM-1's compiler: its hash): left out, and said
    systematic = set()
    if common:
        i0 = common[0][0]
        systematic = {x[0] for x in pdiff(sim_p[i0], hw_p[i0]) if not msg_expiry(x)}   # (0.13: a message one shows and the
                                                       #  other has let go - the FM-1's PC TEST boot line - is timing)
        if systematic:
            found.append(("COSTRUZIONE", "DA GUARDARE", "diversi gia' alla prima sonda, lasciati fuori: %s" % ", ".join(sorted(systematic)[:8])))

    def diffs_of(sp):
        return [(i, role, [x for x in pdiff(sp[i], hw_p[i]) if x[0] not in systematic and not msg_expiry(x)])
                for i, role in common if i in sp]

    def gc_of(p, i):
        try:
            return int(p[i]["H"]["gc"])
        except (KeyError, TypeError, ValueError):
            return None

    def tick_off(i, n_):
        """the probe read one clock tick apart by the two, and the ticks the same again at a later probe (not a tick
        lost for good: that one stays)"""
        a, b = gc_of(sim_p, i), gc_of(hw_p, i)
        if a is None or b is None or abs(a - b) != 1:
            return False
        return any(gc_of(sim_p, j) is not None and gc_of(sim_p, j) == gc_of(hw_p, j) for j, _, _ in diffs[n_ + 1:])

    def tick_edge_next(m_):
        j, _, dj = diffs[m_]
        return tick_apart_edge(gc_of(sim_p, j), gc_of(hw_p, j), dj)

    first = None
    timing = 0
    shifted = []                                       # (the gesture, ms): the FM-1 read its keys that much later
    reread = []                                        # 0.32.2 (the probe, ms): read that much earlier, the simulator is the FM-1
    diffs = diffs_of(sim_p)
    n_ = 0
    while n_ < len(diffs):
        i, role, d = diffs[n_]
        # 0.20.9: or the probe itself read on another clock tick by the two (its gc): the probes come every 700 ms, six
        # steps at 120, and once one falls on a step's edge the next ones do too - a later difference of something
        # else would make them look like the first one
        # (0.27's banco: a polyrhythm's step one apart may stay so for probes in a row - equal again later while it
        #  plays, not only at the STOP: tuplet_steps)
        if d and (steps_only(d) or edge_fields(d)) and \
                (role == "fermo" or (steps_only(d) and tick_off(i, n_)) or
                 any(not e for _, _, e in diffs[n_ + 1:n_ + 4]) or   # (equal again within three probes)
                 (tuplet_steps(d, sim_p.get(i)) and any(not e for _, r, e in diffs[n_ + 1:] if r != "fermo"))):
            timing += 1                                # (the steps only, and equal again later: the probe fell on a step's
            n_ += 1                                    #  edge, or a loop / the STOP took the step on the other side of it)
            continue
        if d and tick_off(i, n_) and n_ + 1 < len(diffs) and (not diffs[n_ + 1][2] or tick_edge_next(n_ + 1)):
            # 0.27's banco: the probe read a clock tick apart by the two (its gc), whatever it shows, and equal again at
            # the very next probe: that tick's own work seen from its two sides - a pattern switched on the bar line
            # (the FM-1 completo's s021), a THROW's glide a step on (the banco's b020: FILTER -10 and -9)
            # 0.32.1 (the FM-1 completo of 0.32, s024): or the next probe is a tick apart too and shows the steps alone -
            # at 128 BPM the probes come 36 ticks apart nearly to the ms, and stay on a tick's edge for six in a row;
            # a scene queued landed on the bar line between the two readings of one of them (the mutes with it)
            timing += 1
            n_ += 1
            continue
        if not d:
            n_ += 1
            continue
        # 0.32.2 (0.32.1 on the real FM-1): the probe alone, read by the simulator some ms EARLIER. The FM-1 does a
        # pass's work up to its lag after the ms (H.lag: 9 with the screen) - a clock tick that is due, a THROW's glide
        # a step on, are not done yet when it reads the probe; the simulator, a ms a pass, has done them. Read that
        # much earlier the simulator is where the FM-1 was, or it is not: nothing is let through unseen.
        # (the FM-1 completo's s024: a bar of three 16ths, a chord a bar, the probes 36 ticks apart - two in a row
        #  with the next chord a tick early, equal 6 and 3 ms earlier; the banco's b014: FILTER thrown and gliding
        #  back, 27 and 26 on the same tick, equal 5 ms earlier)
        if len(reread) < 24:
            try:
                lag = int(hw_p[i]["H"]["lag"])
            except (KeyError, TypeError, ValueError):
                lag = None
            floor = max([replay[j][0] for j in replay if j < i] or [hw["go_ms"]])
            again = None
            for ms in range(1, reread_span(lag) + 1):
                if replay[i][0] - ms <= floor:         # (never before the event before it: events are taken in order)
                    break
                rp = dict(replay)
                rp[i] = (rp[i][0] - ms,) + tuple(rp[i][1:])
                sim2, _ = replay_sim(rp)
                sp2 = {int(k): T.probe_dict(v) for k, v in sim2["sonde"].items()}
                if i in sp2 and not [x for x in pdiff(sp2[i], hw_p[i]) if x[0] not in systematic and not msg_expiry(x)]:
                    again = (ms, rp, sim2, sp2)
                    break
            if again:
                ms, replay, sim, sim_p = again
                reread.append((role, ms))
                diffs = diffs_of(sim_p)
                continue
        # a difference: the gesture before this probe, its events a few ms later or earlier (the FM-1 reads the keys
        # on its scan, REC and TAKE write at the ms): one that makes this probe the FM-1's is timing, and stays
        prev = max([j for j, _ in probes if j < i] or [-1])
        evs = [j for j in range(prev + 1, i) if j in replay]
        hit = None
        if evs and len(shifted) < 8:
            for ms in (1, 2, 3, -1, -2, -3, 4, 5, 6, 8, -4, -6, -8, 10, 12, 15):
                rp = dict(replay)
                for j in evs:
                    rp[j] = (rp[j][0] + ms,) + tuple(rp[j][1:])
                sim2, _ = replay_sim(rp)
                sp2 = {int(k): T.probe_dict(v) for k, v in sim2["sonde"].items()}
                if i in sp2 and not [x for x in pdiff(sp2[i], hw_p[i]) if x[0] not in systematic and not msg_expiry(x)]:
                    hit = (ms, rp, sim2, sp2)
                    break
        if not hit and len(shifted) < 8:
            # 0.20.4: an earlier gesture a ms off can show only now (the dice draws from the same random numbers the
            # music draws from at its own ms): every event up to this probe a ms or two later or earlier, or at its ms
            # without its clock tick
            upto = [j for j in replay if j <= i]
            for ms in (1, -1, 2, -2, 3, -3, None):
                rp = dict(replay)
                for j in upto:
                    rp[j] = (rp[j][0], T.NOGC) if ms is None else (rp[j][0] + ms,) + tuple(rp[j][1:])
                sim2, _ = replay_sim(rp)
                sp2 = {int(k): T.probe_dict(v) for k, v in sim2["sonde"].items()}
                if i in sp2 and not [x for x in pdiff(sp2[i], hw_p[i]) if x[0] not in systematic and not msg_expiry(x)]:
                    hit = (ms if ms is not None else 0, rp, sim2, sp2)
                    role = "%s (tutto fin qui%s)" % (role, " senza i tick" if ms is None else "")
                    break
        def left_at(sp2):
            """what still differs at this probe after a try - None when the try made a probe BEFORE it different (the
            steps alone do not count)"""
            for j, _ in common:
                if j > i:
                    break
                if j not in sp2:
                    return None
                dj = [x for x in pdiff(sp2[j], hw_p[j]) if x[0] not in systematic and not msg_expiry(x)]
                if j == i:
                    return dj
                if dj and not (steps_only(dj) or edge_fields(dj)):
                    return None
            return None

        def clean_upto(sp2):
            r = left_at(sp2)                           # (0.27's banco: at the probe itself a step's edge may stay - the probe
            return r is not None and (not r or steps_only(r) or edge_fields(r))   # read a tick apart: the timing's)
        if not hit and heard and len(shifted) < 8:
            # 0.23.1: what the FM-1 heard from its ports before this probe (a pad of the grid, a page's command) taken a
            # ms or two later or earlier: the FM-1 says the ms it took each, and the same ms can be before or after the
            # sequencer's own work in that pass (the banco's b004: DICE ALL from the grid, a ms later = the same dice)
            t_prev, t_this = (replay[prev][0] if prev in replay else hw["go_ms"]), replay[i][0]
            mine = [k for k, h in enumerate(heard) if t_prev < h[0] <= t_this]
            # 0.27's banco: and up to 9 ms later - the FM-1 stamps a message when it takes it from the USB, and works it in its
            # pass of the loop, up to its lag (8-9 ms with the screen) later: the banco's b027, a dice of the engines'
            # page 5 ms after the ms it said, is the FM-1's dice
            # 0.32.3 (the banco of 0.32.2, b031): and at a ms without its clock tick. The replay puts a message between
            # the same two ticks the FM-1 took it between - a ms early, when the next tick is due, so that it does not
            # land after it - and a message the FM-1 took just before a tick may be WORKED after it: the pass ran past
            # the tick (SAGGA Break's DICE, taken a ms before tick 579 on tick 578, rolled after the tick with the
            # numbers of the next ms - moved with its tick it lands back before it; only without it can the replay put
            # it there). Tried after the ticks kept
            tries = [(ms, False) for ms in (1, -1, 2, -2, 3, -3, 4, 5, 6, 7, 8, 9, -4, -5)]
            tries += [(ms, True) for ms in (0, 1, -1, 2, -2, 3, -3, 4, 5, 6, 7, 8, 9)]
            for ms, notick in (tries if mine else ()):
                hd = [list(h) for h in heard]
                for k in mine:
                    hd[k][0] += ms
                    if notick:
                        hd[k][1] = T.NOGC
                budget[0] -= 1
                sim2, _ = replay_sim(replay, hd)
                sp2 = {int(k): T.probe_dict(v) for k, v in sim2["sonde"].items()}
                if clean_upto(sp2):
                    hit = (ms, replay, sim2, sp2)
                    heard = hd
                    role = "%s (i messaggi sentiti dalle porte%s)" % (role, ", senza il loro tick" if notick else "")
                    break
        if not hit and len(shifted) < 8:
            # 0.23.1: ONE event of an earlier gesture read later or earlier: what it started shows only now (a loop's
            # key held across a clock tick at 300 BPM, a THROW's glide that ends a bar later - the FM-1 completo's s010
            # and s018). The five gestures before this probe, the nearest first, each event up to 20 ms later
            before = [j for j, _ in probes if j < i][-6:]
            spans = [(a, b) for a, b in zip([-1] + before, before + [i])][-5:]
            for ms in (1, 3, 6, 9, 12, 16, 20, -1, -3, -6):
                for a, b in reversed(spans):
                    for j in range(a + 1, b):
                        if j not in replay or budget[0] <= 0:
                            continue
                        nxt = replay.get(j + 1, (1 << 60,))[0]
                        if ms > 0 and replay[j][0] + ms >= nxt:
                            continue                   # (it would pass the event after it: events are taken in order)
                        rp = dict(replay)
                        rp[j] = (rp[j][0] + ms,) + tuple(rp[j][1:])
                        budget[0] -= 1
                        sim2, _ = replay_sim(rp)
                        sp2 = {int(k): T.probe_dict(v) for k, v in sim2["sonde"].items()}
                        rest = left_at(sp2)
                        # equal, or some of the differences gone and none new: the rest is another matter, looked
                        # for from the top with this one kept (s010: a loop's key 6 ms later puts the track's step
                        # right, the pattern still differs - by the last gesture's own ms)
                        if rest is not None and {x[0] for x in rest} < {x[0] for x in d}:
                            hit = (ms, rp, sim2, sp2)
                            g = next((r for q, r in probes if q >= j), "?")
                            role = "%s (un evento del %s)" % (role, g)
                            break
                    if hit:
                        break
                if hit:
                    break
        if hit:
            ms, replay, sim, sim_p = hit
            shifted.append((role, ms))
            diffs = diffs_of(sim_p)
            continue
        first = (i, role, d)
        break
    if shifted or timing or reread:
        found.append(("TEMPO", "VISTO", "%s%s%s" % (
            ("%d sonde sul confine di uno step (gli step soli, poi di nuovo uguali); " % timing) if timing else "",
            ("tasti letti dall'FM-1 qualche ms dopo (o prima), e con quello uguali: " + ", ".join("%s %+d ms" % x for x in shifted)
             + ("; " if reread else "")) if shifted else "",
            ("%s dall'FM-1 prima di finire il suo giro (un tick, un passo di un THROW: li fa fino a 9 ms dopo il loro "
             "momento) - %s quei ms prima anche dal simulatore, %s: %s" % (
                 (("1 sonda letta", "letta", "uguale") if len(reread) == 1 else ("%d sonde lette" % len(reread), "lette", "uguali"))
                 + (", ".join("%s -%d ms" % x for x in reread),))) if reread else "")))
    if first:
        i, role, d = first
        k = role.split()[-1] if role.startswith("gesto") else None
        upto = session["gesti"][:int(k)] if k else session["gesti"]
        what = "; ".join("%s FM-1 %s, simulatore %s" % (f, b, a) for f, a, b in d[:6]) + (" (e altri %d)" % (len(d) - 6) if len(d) > 6 else "")
        level, why = "ERRORE", ""
        bunch = bunched_late(session, probes, i)
        if bunch and hw.get("rimandati"):
            # 0.37.1 (the FM-1 completo of 0.37.0, s035): a frame of the test lost on the road and sent again a second
            # later - its events came late, all at once, and the FM-1 took a gesture's keys and the knob of the gesture
            # before in one pass (SEQ let go, PRESETS +1, FX and SEL down: SEL + PRESETS wrote a pattern). No hand does
            # that; the two machines read such a heap each its own way - from there the comparison says nothing
            level = "DA GUARDARE"
            why = (" - ma i suoi eventi sono arrivati in ritardo, tutti insieme (il Pi ha rimandato %s del test: %d "
                   "eventi presi fino a %d ms dopo il loro momento): tasti e manopole letti nello stesso giro, in un ordine che "
                   "una mano non fa, e da li' FM-1 e simulatore li leggono ognuno a modo suo" % (
                       "un pacchetto" if hw["rimandati"] == 1 else "%d pacchetti" % hw["rimandati"], bunch[0], bunch[1]))
        found.append(("SIMULATORE", level, "dalla sonda '%s' l'FM-1 e' diverso dal simulatore: %s (gli ultimi gesti: %s)%s" %
                      (role, what, " -> ".join(upto[-6:]), why)))
    # the rules on the FM-1's own data
    roles = dict((r, i) for i, r in probes)
    pb = hw_p.get(roles.get("battuta"))
    if pb and pb.get("G", {}).get("play") == "1":
        late = ["T%d" % t for t in range(1, 17) if pb.get("T%d" % t, {}).get("ok") == "0"]
        if late:
            found.append(("FASE", "ERRORE", "fuori fase alla fine: " + ", ".join(late)))
    for role in ("battuta", "fermo"):                                      # 0.24 COPIE: the same rule, on the FM-1's own data
        pc = hw_p.get(roles.get(role))
        bad = ["T%d" % t for t in range(1, 17) if (pc or {}).get("T%d" % t, {}).get("gh") == "0"]
        if bad:
            found.append(("COPIE", "ERRORE", "copie fuori posto (%s): %s" % (role, ", ".join(bad))))
            break
    pf = hw_p.get(roles.get("fermo"))
    if hw.get("done") and pf and pf.get("G", {}).get("play") == "0":      # (the last PLAY may have started it again)
        seen = lambda k: any(p.get("G", {}).get(k) == "1" for p in hw_p.values())   # (0.18: the grid's lights, the tablet's LFO switches)
        hung = E.hung_notes([tuple(m[:4]) for m in hw["midi"] if not (len(m) > 4 and m[4] == 2)], grid=seen("grid"),
                            tablet=seen("tabseen"))
        if hung:
            found.append(("NOTE APPESE", "ERRORE", ", ".join(hung[:6])))
    seen = lambda k: any(p.get("G", {}).get(k) == "1" for p in hw_p.values())
    grid_on, tab_on = seen("grid"), seen("tabseen")
    music = lambda m: not (grid_on and (m[1] & 15) == 15) and not (tab_on and (m[1] & 15) == 12 and 100 <= m[2] < 116)
    notes = lambda midi: sum(1 for m in midi if (m[1] & 0xF0) == 0x90 and m[3] and music(m))   # (0.18: not the grid's lights, nor the tablet's LFO switches)
    clocks = lambda midi: sum(1 for m in midi if m[1] == 0xF8)
    if hw.get("done") and len(sim["sonde"]) and len(hw["sonde"]) == len(sim["sonde"]) and hw["midi"]:
        # the PC hears the FM-1 until it closes the ports for the next session, on its own clock (its 0 is the FM-1's
        # GO): the simulator's MIDI only up to there counts (it plays on 1.5 s after the last event)
        upto = hw["midi"][-1][0] + hw["go_ms"] + 30
        smidi = [m for m in sim["midi"] if m[0] <= upto]
        # 0.23.1: first what is MISSING, said message by message: the 0.23 banco had a session three ticks short (said
        # as a number) and one with a tick and two note-offs gone that no rule saw (the notes were counted by their
        # note-ons, the ticks with two to spare)
        lost, extra = lost_messages(hw["midi"], sim["midi"], music) if not first else ([], [])
        if lost and not extra and sim is not sim0:
            # 0.32.1 (the banco of 0.32, b012): the replay was moved a few ms to make a probe the FM-1's (TEMPO), and
            # moved, it plays a note the FM-1 did not - a step 4 ms before a KILL from the pages. With every event at
            # the ms the FM-1 said, the simulator does not play it either: the moved replay's note, not one lost on
            # the road. Lost is what BOTH replays send and the computer did not hear
            lost0, extra0 = lost_messages(hw["midi"], sim0["midi"], music)
            both, ghost = lost_in_both(lost, lost0, extra0)
            if ghost:
                found.append(("TEMPO", "VISTO", "%d messaggi che il simulatore manda solo con i tasti spostati di qualche "
                              "ms (con i ms dell'FM-1 non li manda: una nota sul confine di un gesto)" % ghost))
            lost = both
        if lost and not extra:
            found.append(("PERSI", "ERRORE", "il computer non ha sentito dall'FM-1 %s che il simulatore manda" % "; ".join(
                "%d %s%s" % (n_, what, " (verso %s ms)" % ", ".join(str(t) for t in when[:6]) if when else "") for what, n_, when in lost[:8])))
        gone = lambda word: sum(n_ for what, n_, _ in lost if what.startswith(word)) if lost and not extra else 0
        nh, ns = notes(hw["midi"]), notes(smidi)
        if abs(nh - ns) > 1 and not gone("note canale"):   # (one note on the edge of the window)
            # 0.27's banco: the notes of the window's last 40 ms are its edge - the banco's b007, a step of two notes 23 and 30
            # ms after the last message the Pi heard (it had closed the ports): counted without them
            edge = upto - 40
            nh2 = notes([m for m in hw["midi"] if m[0] + hw["go_ms"] <= edge])
            ns2 = notes([m for m in smidi if m[0] <= edge])
            if abs(nh2 - ns2) > 1:
                found.append(("NOTE", "ERRORE", "%d note dall'FM-1, %d dal simulatore" % (nh, ns)))
        ch, cs = clocks(hw["midi"]), clocks(smidi)
        if abs(ch - cs) > 2 and not gone("tick"):
            found.append(("CLOCK", "ERRORE", "%d tick di clock dall'FM-1, %d dal simulatore" % (ch, cs)))
    if hw.get("conti"):                                # 0.23.1: what the FM-1 says it sent against what was heard
        import sagga_hw_explore as XR
        cv = XR.counts_verdict(hw["conti"])
        if cv:                                         # (more heard than sent alone: to look at, nothing is missing)
            found.append(("CONTI", "ERRORE" if XR.counts_missing(hw["conti"]) else "DA GUARDARE", "; ".join(cv)))
        tv = XR.counts_taken_verdict(hw["conti"])      # 0.46.4: what the FM-1 took of what it was sent (one frame at a time)
        if tv:
            rg = hw.get("regia") or {}
            found.append(("PRESI", "DA GUARDARE", tv[0] + (" (il regista ha rimandato %d mosse)" % rg["di_nuovo"] if rg.get("di_nuovo") else "")))
    if (hw.get("regia") or {}).get("persi"):
        found.append(("PRESI", "ERRORE", "%d mosse del regista mai prese dall'FM-1, mandate tre volte l'una" % hw["regia"]["persi"]))
    lags = [int(p.get("H", {}).get("lag", 0)) for p in hw_p.values()]
    if lags and max(lags) > 60:
        found.append(("CICLO", "DA GUARDARE", "il ciclo principale si e' fermato fino a %d ms" % max(lags)))
    lost = (hw.get("done") or {}).get("lost", 0)
    if lost:
        found.append(("SONDE", "DA GUARDARE", "%d sonde perse dall'FM-1" % lost))
    session["_rp"], session["_hd"] = replay, heard     # (0.41.1: the replay settled on - for a session after this one that
                                                       #  began without a restart: before_lines)
    if session.get("_prima") and first:
        # 0.41.1: different all the same - but what the FM-1 heard and did BETWEEN the two sessions is not in the
        # collection (the pages and the bridge after the runner had stopped listening): to look at, not the FM-1's
        why = " (partita senza riavvio: quello che l'FM-1 ha sentito fra le due sessioni non e' nella raccolta)"
        found = [(r, "DA GUARDARE", w + why) if lv == "ERRORE" and r in ("SIMULATORE", "NOTE", "CLOCK", "PERSI") else (r, lv, w)
                 for r, lv, w in found]
    return found, sim


REGOLE_HW = {
    "MORTO": "il firmware non si pianta, non si riavvia da solo, risponde",
    "SIMULATORE": "l'FM-1 fa quello che fa il simulatore con gli stessi eventi negli stessi punti: una differenza e' "
                  "il compilatore, l'hardware o una cosa che dipende dal tempo (da capire: mandami la raccolta)",
    "FASE": "due battute dopo i gesti ogni traccia e' dove la battuta dice",
    "COPIE": "0.24: le copie di ogni pattern sono a posto (i giri del pattern sono i suoi step; dopo il loop solo il segno di dove finisce)",
    "NOTE APPESE": "dopo lo STOP ogni nota accesa e' spenta",
    "NOTE": "le note che escono dall'USB sono quelle del simulatore (nessuna persa per strada)",
    "CLOCK": "i tick di clock sono quelli del simulatore",
    "PERSI": "0.23.1: ogni tick, ogni nota e ogni note-off che il simulatore manda il computer lo sente dall'FM-1 (uno "
             "che manca fino alla fine e' perso per strada: dentro l'FM-1, sull'USB o nel computer)",
    "CONTI": "0.23.1: quello che l'FM-1 dice di aver mandato (lo conta lui, per porta e per tipo) e' quello che il computer "
             "ha sentito; se no, i conti dicono dove si e' perso",
    "PRESI": "0.46.4: l'FM-1 prende ogni messaggio che il computer gli manda. Ne tiene uno alla volta per il suo ciclo: uno "
             "che arriva mentre quello di prima aspetta non lo prende, e lo conta soltanto (da guardare: chi l'aveva mandato "
             "l'ha rimandato; errore: una mossa del regista mai presa)",
    "CICLO": "il ciclo principale non si ferma piu' di 60 ms (lo schermo, il salvataggio ...)",
    "SONDE": "ogni sonda arriva",
    "COSTRUZIONE": "le due macchine partono uguali",
    "RIAVVIO": "0.41.1: ogni sessione parte da un FM-1 appena riavviato nel test (visto: una partita senza riavvio, il BOOT "
               "che l'FM-1 non aveva preso - i programmi prima della 0.41.1 non guardavano - si rifa' da dove era finita quella prima)",
    "FERMATO": "nessuna mano sull'FM-1 durante il test",
    "REGIA": "0.46.2: le sessioni con il regista del Pi, il pilota e il giardino (visto: non si rifanno nel simulatore, valgono "
             "le righe del foglio; errore: la regia non e' partita)",
    "TEMPO": "visto, non un errore: una sonda sul confine di uno step, o un gesto che l'FM-1 ha letto pochi ms dopo "
             "(i tasti si leggono a ogni giro di scansione, REC e TAKE scrivono al millisecondo): con quei ms il simulatore "
             "fa la stessa cosa",
}


# versions that play the same in the simulator: what changed between them is outside the code it runs (0.41.1: the
# FM-1's own main loop, firmware/src/frame_poll.h, and the test's programs) - a collection of one is compared with the
# other as it is
SAME_PLAY = (("0.41.0", "0.41.1"),)


def versions(fm1_version):
    """0.23.1: the line a report opens with when the collection and the simulator are not of the same version (the
    differences can then be the version's: SAGGA_EXPLORE_ROOT= a checkout of the FM-1's version) - "" when they are,
    or when the two play the same (SAME_PLAY)"""
    fw = os.environ.get("SAGGA_EXPLORE_ROOT", E.ROOT)
    try:
        with open(os.path.join(fw, "firmware", "src", "dinghy.c")) as f:
            m = re.search(r'#define SQ_VERSION "([0-9.]+)"', f.read())
    except OSError:
        m = None
    mine = m.group(1) if m else "?"
    if not fm1_version or fm1_version in (mine, "simulatore") or any(fm1_version in g and mine in g for g in SAME_PLAY):
        return ""
    return ("**ATTENZIONE: la raccolta e' di SAGGA SEQ %s, il simulatore e' la %s.** Quello che la %s ha cambiato esce qui "
            "come differenza: per un confronto giusto, SAGGA_EXPLORE_ROOT=<un checkout della %s>." % (fm1_version, mine, mine, fm1_version))


def mark_unrestarted(sessions):
    """0.41.1: every session that began on an FM-1 that had not restarted gets the one before it ("_prima") -> how many"""
    prev, n = None, 0
    for s in sessions:
        if "fm1" not in s:
            continue
        if prev is not None and not_restarted(prev, s):
            s["_prima"] = prev
            n += 1
        prev = s
    return n


def righe_di(sessions):
    """0.46.2: the rows of the sheet these sessions did, looked at in what the FM-1 left: [(session name, [results])]"""
    return [(s["nome"], R.valuta(s, s["fm1"])) for s in sessions if s.get("righe") and "fm1" in s]


def righe_dette(righe):
    """... said on the terminal: one line, then every row that is not in order -> how many are not"""
    flat = [(n, r) for n, res in righe for r in res]
    if not flat:
        return 0
    ok, bad, undone = R.riassunto([r for _, r in flat])
    print("sagga foglio: %d righe del foglio, %d a posto, %d NON a posto, %d non fatte" % (len(flat), ok, bad, undone))
    for n, r in flat:
        if r["esito"] != R.A_POSTO:
            print("  %s | %s | %s: %s" % (r["esito"], n, r["id"], "; ".join(r["visto"])[:240]))
    return bad + undone


def confronta(path, out_md, only=None, show=False):
    data = T.load(path)
    progetti_di(data)                                  # 0.46.2
    sessions = data["sessioni"]
    mark_unrestarted(sessions)
    if only:
        sessions = [s for s in sessions if s["nome"] == only]
    t0 = time.time()
    rows, allf = [], []
    for s in sessions:
        if "fm1" not in s:
            continue
        f, sim = compare(s)
        rows.append((s, f))
        allf += [(s, x) for x in f]
        if show and sim is not None:
            hw_p = {int(k): T.probe_dict(v) for k, v in s["fm1"]["sonde"].items()}
            sim_p = {int(k): T.probe_dict(v) for k, v in sim["sonde"].items()}
            for i, role in probe_events(s):
                if i in hw_p and i in sim_p:
                    d = pdiff(sim_p[i], hw_p[i])
                    print("%-10s %s" % (role, "uguali" if not d else "; ".join("%s FM-1 %s, simulatore %s" % (f_, b, a) for f_, a, b in d[:12])))
    errs = [x for x in allf if x[1][1] == "ERRORE"]
    seen = [x for x in allf if x[1][1] == "VISTO"]
    lines = ["# SAGGA SEQ sull'FM-1 vero: cosa ha trovato", "",
             "%s. %s: %d sessioni confrontate con il simulatore in %.0f s." % (time.strftime("%Y-%m-%d %H:%M"), os.path.basename(path),
                                                                           len(rows), time.time() - t0), ""]
    hello = data.get("fm1") or {}
    if hello:
        lines += ["FM-1: SAGGA SEQ %s, %s." % (hello.get("version", "?"), data.get("quando", "")), ""]
    if versions(hello.get("version")):
        lines += [versions(hello.get("version")), ""]
        print(versions(hello.get("version")).replace("**", ""))
    righe = righe_di(sessions)                         # 0.46.2
    lines += R.righe_md(righe)
    lines += ["| regola | casi |", "| --- | --- |"]
    for r in REGOLE_HW:
        lines.append("| %s | %d |" % (r, sum(1 for _, x in allf if x[0] == r)))
    lines.append("")
    for r, what in REGOLE_HW.items():
        fs = [(s, x) for s, x in allf if x[0] == r]
        if not fs:
            continue
        lines += ["## %s: %d" % (r, len(fs)), "", "_%s_" % what, ""]
        for s, x in fs[:40]:
            lines.append("* **%s** (%s, %s): %s" % (s["nome"], s["situazione"], x[1], x[2]))
            lines.append("  da vicino: `python3 tests/sagga_explore.py --hw %s --sessione %s --vedi`" % (os.path.basename(path), s["nome"]))
        lines.append("")
    with open(out_md, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("sagga explore hw: %d sessioni, %d errori, %d da guardare, %d di tempo (%s)" % (len(rows), len(errs), len(allf) - len(errs) - len(seen),
                                                                                       len(seen), os.path.relpath(out_md, E.ROOT)))
    for s, x in errs[:20]:
        print("  %s | %s | %s: %s" % (x[0], s["nome"], s["situazione"], x[2][:200]))
    return 1 if errs or righe_dette(righe) else 0


def run_unrestarted(a, b, lcdcost=True, settings=None, gap=9000):
    """0.41.1: two sessions of a plan as an FM-1 that did not restart between them does them (the BOOT it never took):
    one simulator - a, the runner's QUIET, and `gap` ms after a's last event b, on what a left -> their two records,
    the HELLOs of one boot"""
    ta, _ = sim_script(a["eventi"], GO_SIM, lcdcost=lcdcost)
    go_b = GO_SIM + a["eventi"][-1][0] + gap
    tb, _ = sim_script(b["eventi"], go_b)
    la = [ln for ln in ta.splitlines() if ln.strip() and ln.split()[1] != "end"]
    quiet = GO_SIM + a["eventi"][-1][0] + 600              # (the runner's, some time after the last event; the comparison
    out = run_sim("\n".join(la + [_sx(quiet, T.quiet())]) + "\n" + tb, settings=settings)   # puts its own at QUIET_AFTER)
    first, second = split_at(out, "hello", 1)
    recs = []
    for s, part in ((a, first), (b, second)):
        o = dict(s)
        o["fm1"] = collect(part)
        recs.append(o)
    return recs


def prova_riavvio(length, seed):
    """0.41.1: a session that began on an FM-1 that had not restarted (the user's: 1 in 73 with 0.41.0, 3 in 71 with
    0.38.0), with the simulator as the FM-1 -> [(what, ok)]. The comparison must know it (the same boot, up since before
    the session before), do it again from where that one ended and find it equal; the old way - from a fresh machine -
    must find it different (or this proves nothing); and a difference put in it by hand must still be seen"""
    import copy
    plan = piano(3, length, seed, tablet=0)["sessioni"]
    a = next(s for s in plan if "band" in s["situazione"])     # (one that leaves music and settings behind it)
    b = next(s for s in plan if s is not a and "in play" in s["situazione"])   # (and one that plays what it finds)
    ra, rb = run_unrestarted(a, b)
    errs = lambda f: [x for x in f if x[1] == "ERRORE"]
    out = []
    ha, hb = ra["fm1"].get("hello_prima") or {}, rb["fm1"].get("hello_prima") or {}
    out.append(("the stand-in: two sessions of one boot, every probe of both (%s %s; %d %d)" % (
        ha.get("boots"), hb.get("boots"), len(ra["fm1"]["sonde"]), len(rb["fm1"]["sonde"])),
        bool(ha) and ha.get("boots") == hb.get("boots") and hb.get("ms", 0) > ha.get("ms", 0) and ra["fm1"].get("done") and rb["fm1"].get("done")
        and len(rb["fm1"]["sonde"]) == len(probe_events(b))))
    fresh = [run_like_fm1(s) for s in (a, b)]
    out.append(("two sessions each from its own restart: not taken for that", mark_unrestarted(fresh) == 0 and "_prima" not in fresh[1]))
    old = copy.deepcopy(rb)
    f_old, _ = compare(old)                                  # (as before 0.41.1: from a fresh machine)
    out.append(("from a fresh machine the session is another one: SIMULATORE (%s)" % [x[2][:70] for x in errs(f_old)][:1],
                any(x[0] == "SIMULATORE" for x in errs(f_old))))
    pair = [copy.deepcopy(ra), copy.deepcopy(rb)]
    n = mark_unrestarted(pair)
    f_a, _ = compare(pair[0])
    f_b, sim_b = compare(pair[1])
    out.append(("known for what it is (%d), done again from where the one before ended: equal, RIAVVIO seen (%s)" % (n, [x[:2] for x in f_b if x[1] != "VISTO"]),
                n == 1 and pair[1].get("_prima") is pair[0] and not errs(f_a) and not [x for x in f_b if x[1] != "VISTO"]
                and any(x[0] == "RIAVVIO" and x[1] == "VISTO" for x in f_b)))
    # ... and the replay's record is that session's alone, from its own GO: its probes and no other, its notes (the
    # session before, left in, would add its own - and with more probes than the FM-1's the notes are not even counted)
    ons = lambda rec: sum(1 for m in rec["midi"] if (m[1] & 0xF0) == 0x90 and m[3])
    hw_b = pair[1]["fm1"]
    out.append(("the replay's record is the second session's alone: its GO, its probes, its notes (%s %s; %d %d probes; %d %d notes)" % (
        sim_b and sim_b.get("go_ms"), hw_b["go_ms"], len((sim_b or {}).get("sonde", {})), len(hw_b["sonde"]), ons(sim_b) if sim_b else -1, ons(hw_b)),
        bool(sim_b) and sim_b.get("go_ms") == hw_b["go_ms"] and sorted(sim_b["sonde"], key=int) == sorted(hw_b["sonde"], key=int)
        and ons(hw_b) > 0 and abs(ons(sim_b) - ons(hw_b)) <= 2))
    bad = [copy.deepcopy(ra), copy.deepcopy(rb)]             # a difference of its own: the FM-1's last probes say another tempo
    keys = sorted(bad[1]["fm1"]["sonde"], key=int)
    for k in keys[len(keys) // 2:]:
        bad[1]["fm1"]["sonde"][k] = bad[1]["fm1"]["sonde"][k].replace(" bpm=", " bpm=9", 1)
    mark_unrestarted(bad)
    compare(bad[0])
    f_bad, _ = compare(bad[1])
    out.append(("a difference put into it: still said, to look at (what came between the two sessions is not in the collection) (%s)" % [x[:2] for x in f_bad if x[0] == "SIMULATORE"],
                any(x[0] == "SIMULATORE" and x[1] == "DA GUARDARE" and "partita senza riavvio" in x[2] for x in f_bad) and not errs(f_bad)))
    return out


def prova(n, length, seed, out_md, lcdcost=True):
    """steps 2 and 3 with the simulator in the FM-1's place: everything must come out equal"""
    plan = piano(n, length, seed, tablet=2)          # (0.18: two with the tablet and the grid, MIDI events)
    # (every other one with the FM-1's settings the other way: two USB ports, another profile)
    plan["sessioni"] = [run_like_fm1(s, lcdcost=lcdcost, settings=(2, k % 3) if k % 2 else None) for k, s in enumerate(plan["sessioni"])]
    plan["fm1"] = {"version": "simulatore"}
    path = os.path.join(os.path.dirname(out_md), "raccolta-prova.json")
    T.save(path, plan)
    return confronta(path, out_md)
