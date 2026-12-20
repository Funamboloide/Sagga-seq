#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""0.43 THE GARDEN (tools/sagga_giardino.py, tools/giardino/): HUMUS's garden on SAGGA's tracks.

    python3 tests/sagga_giardino_tests.py          (SIM=0: without the simulator)

The garden's mind against a pretend FM-1 that holds a phrase per track (as 0.43 does): what it writes, where, how
long its notes are, its chords; the hub's commands; the humus kept between two evenings (what died the first one is
what the second grows from); the seat in the bridge with the real worker process; the bridge starting it; and the real
firmware in the simulator, the garden's phrases into it at their milliseconds.
"""
import collections
import gzip
import io
import json
import os
import queue
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(ROOT, "tools", "giardino"))
import sagga_giardino as G          # noqa: E402
import nucleo as N                  # noqa: E402
import sagga_grid_bridge as B       # noqa: E402

N_CHECKS = [0]
FAILS = []


def check(ok, what):
    N_CHECKS[0] += 1
    if not ok:
        FAILS.append(what)
        print("  FAIL: " + what)


def stato(bar, playing=1, P=16, genre=0, root=9, scale=2, version=2):
    return dict(bar=bar, scene=0, snap=None, root=root, scale=scale, deg=0, col=0, harm=0, phrase_bar=bar % P,
                phrase_bars=P, energy=50, set_genre=genre, queue=0, playing=playing, version=version)


def run_core(core, bars, keys=(), start=0, genre=0):
    """a pretend FM-1 of 0.43: every phrase is written at the next bar line -> [(bar, track, bars, steps)]"""
    core.handle("hello", None)
    for k in keys:
        core.handle("key", k)
    out = []
    for bar in range(start, start + bars):
        for f in core.handle("stato", stato(bar, genre=genre)):
            if f[0] == "frase":
                out.append((bar, f[1], f[2], f[3]))
                core.handle("risposta", (f[1], 0))
    return out


def t_core():
    """what the garden writes on a pretend FM-1 of 0.43"""
    check([N.frase_len(x) for x in (0.5, 1.0, 1.5, 2.0, 7.9, 64, 90)] == [50, 100, 101, 102, 108, 164, 164],
          "a note's length as a FRASE says it: a gate, a step and a half, 2..64 steps")
    check(N.LAYOUTS["nuovo"][11] == "niente", "track 12 is the player's (SAGGA keeps it so): nobody's in the garden")
    core = N.RegistaCore(seed=11, log=lambda x: None)
    check(core.status()["tracks"][11] is None and core.status()["tracks"][8] == "accordi", "the status says what each track is")
    frases = run_core(core, 64, keys=(0, 5, 8, 9))
    tracks = sorted({t for _, t, _, _ in frases})
    check(tracks == [0, 5, 8, 9], "phrases only on the tracks lit (%s)" % tracks)
    first = {}
    for bar, t, _, _ in frases:
        first.setdefault(t, bar)
    check(len(set(first.values())) == 1 and list(first.values())[0] % 16 == 15,
          "the voices enter together, at the phrase's last bar line (for its first bar) (%s)" % first)
    ok = all(B.frase_frame(t, L, list(steps), flags=B.FRASE_NOUNDO, version=2) is not None for _, t, L, steps in frases)
    check(ok, "every phrase fits a FRASE of an FM-1 of 0.43, not put on UNDO")
    longs = [(t, ln) for _, t, _, steps in frases for _, _, _, ln in steps if ln > 102]
    check(any(t == 9 for t, _ in longs), "the pad holds notes longer than two steps (%s)" % sorted(set(longs))[:6])
    chords = [(t, st) for _, t, _, steps in frases for st, n in collections.Counter(s[0] for s in steps).items() if n > 1]
    check(any(t == 8 for t, _ in chords), "the chords' track gets chords: more notes on a step (%s)" % chords[:4])
    n_before = len([f for f in frases if f[1] == 5])
    core.handle("toccata", 5)
    more = run_core(core, 32, start=64)
    check(not [f for f in more if f[1] == 5] and n_before, "a hand on T6: the garden leaves it (no phrase there after)")
    # the hub's page: harvest, keep, throw away, a new garden
    st0 = core.status()["humus"]
    core.handle("cmd", {"cmd": "raccogli", "traccia": 9})
    st1 = core.status()["humus"]
    got = [s for s in st1["newest"] if s["origin"] == "raccolto"]
    check(st1["count"] == st0["count"] + 1 and got and got[0]["kept"], "RACCOGLI T9: its voice is a seed, kept (%s)" % got[:1])
    sid = got[0]["id"] if got else ""
    core.handle("cmd", {"cmd": "proteggi", "seme": sid, "on": False})
    check(not [s for s in core.status()["humus"]["newest"] if s["id"] == sid][0]["kept"], "PROTEGGI off: left to time")
    core.handle("cmd", {"cmd": "elimina", "seme": sid})
    check(not [s for s in core.status()["humus"]["newest"] if s["id"] == sid], "ELIMINA: gone from the humus")
    alive = sum(1 for o in core.eng.organisms if o is not None)
    n0 = core.status()["humus"]["count"]
    core.handle("cmd", {"cmd": "terra_nuova"})
    check(alive and core.status()["humus"]["count"] >= min(N.MAX_SEEDS if hasattr(N, "MAX_SEEDS") else 128, n0 + alive) - 1,
          "TERRA NUOVA: every voice back into the humus (%d voices, %d -> %d seeds)" % (alive, n0, core.status()["humus"]["count"]))


class Pipe:
    """a pair of line streams between a test and the worker (in this process)"""

    def __init__(self):
        self.q = queue.Queue()

    def put(self, obj):
        self.q.put(json.dumps(obj) + "\n")

    def close(self):
        self.q.put(None)

    def __iter__(self):
        while True:
            x = self.q.get()
            if x is None:
                return
            yield x


class Lines(io.StringIO):
    def __init__(self):
        super().__init__()
        self.lock = threading.Lock()

    def write(self, s):
        with self.lock:
            return super().write(s)

    def objs(self):
        with self.lock:
            return [json.loads(x) for x in self.getvalue().splitlines() if x.strip()]


def evening(folder, bars, keys, climate=None, seed=5):
    """the worker in this process for an evening: `bars` bars of TECHNO, then STOP and the end -> what it wrote"""
    settings = dict(seme=seed, acqua=0.05, vento=0.6, **(climate or {}))
    with open(os.path.join(folder, G.SETTINGS_FILE), "w") as f:
        json.dump(settings, f)
    rd, wr, written = Pipe(), Lines(), []

    def write(data):
        written.append(data)
        with open(os.path.join(folder, G.HUMUS_FILE), "wb") as f:
            f.write(data)
    th = threading.Thread(target=G.worker, args=(folder,), kwargs=dict(rd=rd, wr=wr, write=write, nice=False), daemon=True)
    th.start()
    rd.put({"k": "hello"})
    for k in keys:
        rd.put({"k": "key", "r": k})
    for bar in range(bars):
        rd.put({"k": "stato", "st": stato(bar)})
    rd.put({"k": "stato", "st": stato(bars, playing=0)})
    rd.put({"k": "quit"})
    th.join(timeout=60)
    return wr.objs(), written


def t_memory():
    """the humus between two evenings: what died the first one is kept on the card, the second grows from it"""
    d = tempfile.mkdtemp()
    out1, written1 = evening(d, 160, keys=(0, 5, 8, 9))
    logs1 = [o["text"] for o in out1 if o["k"] == "log"]
    check(any("i primi di HUMUS" in x for x in logs1), "the first evening: a bare card, HUMUS's first seeds (%s)" % logs1[:1])
    check(written1 and os.path.exists(os.path.join(d, G.HUMUS_FILE)), "the humus written on the card when the music stops")
    kept = G.read_humus(os.path.join(d, G.HUMUS_FILE))
    origins = collections.Counter(s["genome"].get("origin") for s in kept)
    check(origins.get("compost", 0) > 0, "what died went into it: compost (%s)" % dict(origins))
    ids = {s["genome"]["id"] for s in kept}
    core = N.RegistaCore(N.load_config([os.path.join(d, G.SETTINGS_FILE)]), log=lambda x: None)
    check(core.humus_load(kept) == len(kept), "the second evening takes it up (%d seeds)" % len(kept))
    out2, written2 = evening(d, 160, keys=(0, 5, 8, 9), seed=6)
    logs2 = [o["text"] for o in out2 if o["k"] == "log"]
    check(any("dalla scheda" in x for x in logs2), "... from the card (%s)" % [x for x in logs2 if "semi" in x][:1])
    kept2 = G.read_humus(os.path.join(d, G.HUMUS_FILE))
    children = [s for s in kept2 if set(s["genome"].get("parents") or []) & ids]
    check(children, "the second evening's voices grew from the first's dead: %d seeds have a parent of the first evening" % len(children))
    raw = open(os.path.join(d, G.HUMUS_FILE), "rb").read()
    check(raw[:2] == b"\x1f\x8b" and len(raw) < 64000, "the file is small, gzip (%d bytes for %d seeds)" % (len(raw), len(kept2)))


class FakeFM1Regista(B.Regista):
    pass


def t_seat():
    """the seat in the bridge with the real worker process: phrases not put on UNDO, row 2's LEDs, the hub's command,
    a worker that dies"""
    d = tempfile.mkdtemp()
    ctl = tempfile.mkdtemp()
    with open(os.path.join(d, G.SETTINGS_FILE), "w") as f:
        json.dump(dict(seme=3), f)
    sent, logs = [], []
    r = B.Regista(sent.append, log=lambda x: None)
    seat = G.GardenSeat(r, d, ctl, log=logs.append)

    def pump(until, s=8.0):
        t0 = time.monotonic()
        while time.monotonic() - t0 < s:
            seat.tick(time.monotonic())
            if until():
                return True
            time.sleep(0.01)
        return False
    seat.on_stato(stato(0, playing=0, version=1))
    seat.on_stato(stato(0, playing=0, version=1))
    check(seat.status().get("old_fm1") is True and len([x for x in logs if "before 0.43" in x]) == 1,
          "an FM-1 before 0.43: said once in the log, and to the page (%s)" % logs)
    seat.on_stato(stato(0, playing=0, version=2))
    check("old_fm1" not in seat.status(), "... and no more once it is 0.43")
    seat.hello()
    leds = lambda: [m for m in sent if m[4] == 0x54]
    check(pump(lambda: leds()), "the worker answers the hello: LEDs (%s)" % logs[-3:])
    check(leds() and len(leds()[-1]) == 5 + 32 + 1, "32 LEDs: row 2 is the garden's (%s)" % (len(leds()[-1]) if leds() else None))
    sx = lambda m: r.fm1_sysex(m)
    sx(B.SX_HEAD + [0x55, 16 + 5, 0xF7])                         # row 2, pad 6: T6
    sx(B.SX_HEAD + [0x55, 16 + 8, 0xF7])                         # T9
    for bar in range(18):
        st = stato(bar)
        frame = B.SX_HEAD + [0x50] + B.put7(st["bar"], 2) + [0, 127, st["root"], st["scale"], 64, 0, 0, st["phrase_bar"], 16, 50, 0, 0, 1, 2, 0xF7]
        sx(frame)
        pump(lambda: False, s=0.05)
    frases = lambda: [m for m in sent if m[4] == 0x51]
    check(pump(lambda: len(frases()) >= 2), "the phrases come back and go to the FM-1 (%d)" % len(frases()))
    check(frases() and all(m[6] & 0x10 for m in frases()) and {m[5] for m in frases()} == {5, 8},
          "on T6 and T9, not put on UNDO (%s)" % [(m[5], m[6]) for m in frases()])
    check(pump(lambda: (seat.status().get("rules") or []) == [6, 9, 13, 14]),
          "the status: T6, T9, AUTOSEMINA and VENTO lit (%s)" % seat.status().get("rules"))
    n = seat.status()["humus"]["count"]
    with open(os.path.join(ctl, G.CMD_FILE), "w") as f:
        json.dump({"cmd": "raccogli", "traccia": 9}, f)
    check(pump(lambda: seat.status()["humus"]["count"] == n + 1), "the hub's RACCOGLI reaches the garden (%d -> %d)" % (n, seat.status()["humus"]["count"]))
    check(not os.path.exists(os.path.join(ctl, G.CMD_FILE)), "... and its file is taken away")
    seat.proc.kill()
    check(pump(lambda: seat.error is not None) and seat.status()["on"] is False and "ended" in seat.status()["error"],
          "a worker that dies: the garden off, said (%s)" % seat.status().get("error"))
    seat.on_stato(stato(19))                                    # (nothing breaks after it)
    seat.stop(wait_s=1.0)


def t_bridge():
    """the bridge starts the garden with giardino.txt acceso (or --giardino), hellos it, ticks it, tells the page, stops
    it at the end; another program's regista in the bridge keeps it off"""
    import contextlib
    import types
    import time as real_time
    lp = ["Launchpad Mini:Launchpad Mini MIDI 1 20:0", "Launchpad Mini:Launchpad Mini MIDI 1 24:0"]
    fm = "Felucca 2:Felucca 2 MIDI 1 36:0"
    names = lp + [fm]

    class Msg:
        def __init__(self, b): self.b = list(b)
        def bytes(self): return self.b
        @classmethod
        def from_bytes(cls, b): return cls(b)

    made = []

    class FakeSeat:
        def __init__(self, regista, folder, control, log=print):
            self.regista, self.calls = regista, []
            self.led = regista.join(self, 1)
            made.append(self)
        def hello(self): self.calls.append("hello"); self.led([1] * 16)
        def tick(self, now): self.calls.append("tick")
        def status(self): return {"on": True, "rules": [6]}
        def stop(self): self.calls.append("stop")
        def on_stato(self, st): self.calls.append("stato")

    def run(dump, args=(), foreign=False):
        log, states = [], []

        class Port:
            def __init__(self, name): self.name = name
            def send(self, m): log.append((self.name, m.bytes()))
            def close(self): pass
        fake = types.SimpleNamespace(get_input_names=lambda: list(names), get_output_names=lambda: list(names),
                                     open_input=lambda name, callback=None, virtual=False: Port(name),
                                     open_output=lambda name, virtual=False: Port(name), Message=Msg)
        clock, gone = [0.0], []

        def monotonic():
            clock[0] += 0.05
            if clock[0] >= 4.0 and not gone:
                gone.append(1)
                raise KeyboardInterrupt()
            return clock[0]
        sys.modules["mido"] = fake
        real, rc_, rs, rg, rr = real_time.monotonic, B.alsa_clients, B.write_state, B._giardino_module, B.Regista
        real_time.monotonic = monotonic
        B.alsa_clients = lambda *a, **k: None
        B.write_state = lambda st, path=None: states.append(json.loads(json.dumps(st)))
        B._giardino_module = lambda: types.SimpleNamespace(GardenSeat=FakeSeat)
        if foreign:
            B.Regista = FakeFM1Regista
        os.environ["SAGGA_PILOTA_STATE"] = os.path.join(dump, "p.json")
        out, err = io.StringIO(), io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = B.main(["--model", "mini", "--dump-dir", dump] + list(args))
        finally:
            real_time.monotonic, B.alsa_clients, B.write_state, B._giardino_module, B.Regista = real, rc_, rs, rg, rr
            del sys.modules["mido"]
            del os.environ["SAGGA_PILOTA_STATE"]
        return rc, [m for p, m in log if p == fm], states, out.getvalue(), err.getvalue()

    d = tempfile.mkdtemp()
    rc, fm1, states, out, err = run(d)
    check(rc == 0 and not made and "giardino" not in states[-1], "no giardino.txt: no garden")
    with open(os.path.join(d, B.GARDEN_FILE), "w") as f:
        f.write("acceso\n")
    check(B.garden_wanted(d), "giardino.txt acceso: wanted")
    rc, fm1, states, out, err = run(d)
    seat = made[-1] if made else None
    check(rc == 0 and seat is not None and seat.calls[:1] == ["hello"] and "tick" in seat.calls and seat.calls[-1] == "stop",
          "the garden made, hellod, ticked, stopped at the end (%s)" % (seat.calls[:3] + seat.calls[-2:] if seat else None))
    leds = [m for m in fm1 if m[:5] == B.SX_HEAD + [0x54]]
    check(leds and len(leds[-1]) == 5 + 32 + 1 and leds[-1][5:21] == [0] * 16 and leds[-1][21:37] == [1] * 16,
          "its LEDs on row 2, row 1 dark (no pilot) (%s)" % (leds[-1] if leds else None))
    check((states[-1].get("giardino") or {}).get("rules") == [6], "the page sees what it does (%s)" % states[-1].get("giardino"))
    made.clear()
    rc, fm1, states, out, err = run(d, foreign=True)
    check(rc == 0 and not made and "another regista" in err, "another program's regista in the bridge: the garden stays off (%r)" % err[-120:])
    check(states and states[-1].get("giardino") == {"on": False, "refused": "regista"},
          "... and the page is told why (%s)" % (states[-1].get("giardino") if states else None))


def t_simulator():
    """the real firmware: STATO from the FM-1 in the simulator; the garden on four tracks (the kick, the bass, the
    chords, the pad); its phrases back into the FM-1 at their milliseconds - all of them written, the chords, the long
    notes"""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    import sagga_sim_tests as S
    S.build()
    BAR = S.BAR_MS
    try:
        def setup():
            s = S.Script()
            s.at(100, "sx", "7D 53 47 54 " + " ".join(["00"] * 32))   # the regista: two rows of rules
            return s, 300
        s, t0 = setup()
        s.tap_btn(t0, S.PLAY)
        end = t0 + 24 * BAR
        log = S.run(s, end, std=True)
        stats = [(tm, m) for tm, m in log.sysex if m[4] == 0x50]
        check(len(stats) >= 20 and all(len(m) == 22 for _, m in stats), "the FM-1 sends STATO, 16 bytes, at every bar (%d)" % len(stats))
        core = N.RegistaCore(seed=21, log=lambda x: None)
        core.handle("hello", None)
        for k in (0, 5, 8, 9):
            core.handle("key", k)
        sends = []
        for tm, m in stats:
            st = B.parse_stato(m)
            for f in core.handle("stato", st):
                if f[0] == "frase":
                    sends.append((tm + 10, B.frase_frame(f[1], f[2], list(f[3]), flags=B.FRASE_NOUNDO, version=st["version"])))
                    core.handle("risposta", (f[1], 0))
        check(len(sends) >= 4 and all(x is not None for _, x in sends), "the garden answers with %d phrases" % len(sends))
        s2, t0b = setup()
        s2.tap_btn(t0b, S.PLAY)
        for tm, frame in sends:
            s2.at(tm, "sx", " ".join("%02X" % b for b in frame[1:-1]))
        log2 = S.run(s2, end, std=True)
        risp = [(tm, m[5], m[6]) for tm, m in log2.sysex if m[4] == 0x52]
        check(risp and all(c == 0 for _, _, c in risp) and len(risp) == len(sends),
              "every phrase written, none busy (%d of %d: %s)" % (len(risp), len(sends), sorted({c for _, _, c in risp})))
        first = min(tm for tm, _ in sends)
        bar_line = t0b + ((first - t0b) // BAR + 1) * BAR
        after = lambda ch: [(tm, n) for tm, n, v in log2.notes(ch=ch, after=bar_line - 20) if tm < bar_line + 2 * BAR]
        check(after(0) and after(1) and after(8) and after(9),
              "from the next bar line the kick, the bass, the chords and the pad play the garden's notes (%s)"
              % [len(after(c)) for c in (0, 1, 8, 9)])
        by_step = collections.Counter(tm for tm, n in after(8))
        check(any(k > 1 for k in by_step.values()), "the chords' track plays chords (%s)" % dict(list(by_step.items())[:4]))
        offs = log2.offs(ch=9)
        on9 = after(9)
        lens = []
        for tm, n in on9:
            o = [x for x, nn in offs if nn == n and x > tm]
            if o:
                lens.append(o[0] - tm)
        check(lens and max(lens) > 2.2 * S.STEP_MS, "the pad's notes last longer than two steps (%s ms)" % [int(x) for x in lens[:6]])
    finally:
        if os.path.exists(S.BIN):
            os.remove(S.BIN)


def main():
    tests = [t_core, t_memory, t_seat, t_bridge]
    if os.environ.get("SIM", "1") != "0":
        tests.append(t_simulator)
    for t in tests:
        print(t.__name__)
        try:
            t()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAILS.append("%s raised %r" % (t.__name__, e))
    print("giardino: %d checks, %s" % (N_CHECKS[0], "all pass" if not FAILS else "%d FAIL" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
