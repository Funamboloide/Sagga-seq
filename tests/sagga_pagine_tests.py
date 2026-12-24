#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA's tablet pages on a Zynthian (tools/zynthian/sagga_pagine.py): the RaspiMIDIHub plugins of SAGGA SEQ run
without the hub, through the program's own stand-in of its API, and are driven through its web API as the tablet
would. Without ports (--test-midi): what goes out to a log, the MIDI that comes back through /api/midi. (That the CCs
move SAGGA SEQ and that it sends the values back: tests/sagga_zyn_tests.py, on the Zynthian's build.)

    python3 tests/sagga_pagine_tests.py
"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import types
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, FAILS = [0], []
TABS = ["REMOTE", "LIVE", "ENGINES", "MOD", "MUTES", "BEATSTEP"]      # (0.47: ENGINES was MOTORI; BREAK is gone)


def check(cond, what):
    N[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Pages:
    def __init__(self, state, log):
        self.port = free_port()
        self.base = "http://127.0.0.1:%d" % self.port
        self.log = log
        self.err = open(log + ".err", "w")
        self.p = subprocess.Popen([sys.executable, "-I", os.path.join(ROOT, "tools", "zynthian", "sagga_pagine.py"),
                                   "--plugins", os.path.join(ROOT, "tools", "raspimidihub"), "--www", os.path.join(ROOT, "tools", "zynthian"),
                                   "--dir", state, "--web", str(self.port), "--test-midi", log], stderr=self.err, stdout=subprocess.DEVNULL)
        for _ in range(200):
            try:
                self.pages = json.loads(self.get("/api/pages"))["pages"]
                break
            except (urllib.error.URLError, ConnectionError, OSError):
                time.sleep(0.05)
        else:
            raise RuntimeError("the pages did not answer")
        self.ver = 0

    def get(self, path, timeout=10):
        return urllib.request.urlopen(self.base + path, timeout=timeout).read()

    def post(self, path, obj):
        req = urllib.request.Request(self.base + path, data=json.dumps(obj).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        return urllib.request.urlopen(req, timeout=5).status

    def set(self, page, name, value):
        return self.post("/api/set", {"page": page, "name": name, "value": value})

    def midi_in(self, data, source="sagga"):
        return self.post("/api/midi", {"source": source, "bytes": list(data)})

    def state(self, since=0, wait=0):
        return json.loads(self.get("/api/state?v=%d&wait=%s" % (since, wait)))

    def out(self):
        """what went out so far: [(ms, [bytes])]"""
        res = []
        for line in open(self.log):
            f = line.split()
            res.append((float(f[0]), [int(x, 16) for x in f[1:]]))
        return res

    def stop(self):
        self.p.terminate()
        try:
            self.p.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.p.kill()
        self.err.close()


def ports_tests(sp):
    """the real ports (MidoMidi) with a stand-in of mido: SAGGA SEQ 2 found and opened both ways, opened again when
    sagga-zyn starts again (a new ALSA client), the BeatStep found and lost; what goes out, as bytes"""
    class Port:
        def __init__(self, name, cb=None):
            self.name, self.cb, self.sent, self.closed = name, cb, [], False
        def send(self, m): self.sent.append(m)
        def close(self): self.closed = True

    class Msg:
        @staticmethod
        def from_bytes(b): return ("msg", list(b))

    fake = types.ModuleType("mido")
    fake.outs, fake.ins, fake.opened = [], [], []
    fake.Message = Msg
    fake.get_output_names = lambda: list(fake.outs)
    fake.get_input_names = lambda: list(fake.ins)
    def open_output(n):
        p = Port(n); fake.opened.append(p); return p
    def open_input(n, callback=None):
        p = Port(n, callback); fake.opened.append(p); return p
    fake.open_output, fake.open_input = open_output, open_input
    saved = sys.modules.get("mido")
    sys.modules["mido"] = fake
    got, logs = [], []
    try:
        m = sp.MidoMidi(r"SAGGA SEQ 2", r"BeatStep", lambda src, b: got.append((src, list(b))), logs.append, watch=False)
        m.look()
        check(m.status() == {"sagga": None, "beatstep": None} and not fake.opened, "no SAGGA SEQ yet: nothing opened")
        m.send([0xBD, 20, 127])
        check(True, "... and a cell moved meanwhile goes nowhere, quietly")
        fake.outs = ["SAGGA SEQ:SAGGA SEQ 1 128:0", "SAGGA SEQ:SAGGA SEQ 2 128:1", "Midi Through:Midi Through Port-0 14:0"]
        fake.ins = list(fake.outs)
        m.look()
        out = [p for p in fake.opened if p.cb is None]
        inp = [p for p in fake.opened if p.cb is not None]
        check(len(out) == 1 and out[0].name.endswith("128:1") and len(inp) == 1 and inp[0].name.endswith("128:1"),
              "sagga-zyn there: its port 2 opened both ways (%s)" % [p.name for p in fake.opened])
        m.send([0xBD, 20, 127])
        check(out[0].sent == [("msg", [0xBD, 20, 127])], "a cell's CC goes out to SAGGA SEQ 2 as its three bytes")
        inp[0].cb(types.SimpleNamespace(bytes=lambda: [0xBB, 6, 55]))
        check(got == [("sagga", [0xBB, 6, 55])], "what SAGGA SEQ 2 sends back is delivered as from 'sagga'")
        m.look()
        check(len(fake.opened) == 2, "looked at again with nothing changed: nothing opened again")
        fake.outs = [n.replace("128:", "129:") for n in fake.outs]
        fake.ins = list(fake.outs)
        m.look()
        check(out[0].closed and inp[0].closed and len(fake.opened) == 4 and fake.opened[-1].name.endswith("129:1"),
              "sagga-zyn started again (client 129): the old ports closed, the new ones opened")
        fake.ins.append("Arturia BeatStep Pro:Arturia BeatStep Pro MIDI 1 24:0")
        m.look()
        b = fake.opened[-1]
        check(b.name.startswith("Arturia BeatStep Pro") and m.status()["beatstep"], "a BeatStep Pro plugged in: opened (%s)" % m.status())
        b.cb(types.SimpleNamespace(bytes=lambda: [0x99, 36, 100]))
        check(got[-1] == ("beatstep", [0x99, 36, 100]), "... what it plays is delivered as from 'beatstep'")
        fake.ins.pop()
        m.look()
        check(b.closed and m.status()["beatstep"] is None, "unplugged: closed")
        fake.outs, fake.ins = [], []
        m.look()
        check(m.status()["sagga"] is None, "sagga-zyn stopped: SAGGA SEQ 2 shown as not found")
    finally:
        if saved is None:
            sys.modules.pop("mido", None)
        else:
            sys.modules["mido"] = saved


def main():
    d = tempfile.mkdtemp(prefix="sagga_pagine_")
    try:
        state = os.path.join(d, "state")
        z = Pages(state, os.path.join(d, "out1.log"))
        check([p["tab"] for p in z.pages] == TABS, "the six pages, in the tabs' order (%s)" % [p["tab"] for p in z.pages])
        page = z.get("/").decode()
        check("/api/state" in page and "/api/set" in page and "PANIC" in page, "GET / is the pages' page (pagine.html)")

        # ---- the layouts: each page wide (a tablet) and tall (a phone), the same cells both ways, as the plugins draw them
        sys.path.insert(0, os.path.join(ROOT, "tools", "zynthian"))
        import sagga_pagine as sp
        sp.install_api()
        total = 0
        for p in z.pages:
            if p["key"] == "sagga_bsp":
                names = [q["name"] for q in p["params"]]
                check("wide" not in p and names == ["pads", "encoders", "learn", "learned"],
                      "SAGGA BeatStep: no grid, its settings, LEARN and the meter (%s)" % names)
                continue
            w, t = p.get("wide"), p.get("tall")
            check(w and t and w["cols"] in (12, 16) and t["cols"] in (4, 5), "%s: wide (%s) and tall (%s)" % (p["tab"], w and w["cols"], t and t["cols"]))
            wn, tn = sorted(c["name"] for c in w["cells"]), sorted(c["name"] for c in t["cells"])
            _, cls = sp.load_module(os.path.join(ROOT, "tools", "raspimidihub", p["key"]), "larghe")
            own = sorted(c.param.name for c in sp.grid_of(cls).cells)
            check(wn == tn == own, "%s: the same %d cells wide and tall, the plugin's own" % (p["tab"], len(own)))
            inside = all(1 <= c["col"] and c["col"] + c["span_cols"] - 1 <= w["cols"] and 1 <= c["row"] <= w["rows"] for c in w["cells"])
            check(inside, "%s: every wide cell inside its %d x %d" % (p["tab"], w["cols"], w["rows"]))
            total += len(own)
        check(total == 293, "the five grids: %d cells (0.47: 321 with the Break page's 28)" % total)

        # ---- every cell of every page: what it sends is SAGGA SEQ's (channels 12-14, CCs and notes), nothing else
        bad, quiet = [], []
        for p in z.pages:
            for c in (p.get("wide") or {}).get("cells", []):
                before = len(z.out())
                if c["type"] == "button":
                    z.set(p["key"], c["name"], True)
                    if not c.get("trigger"):
                        z.set(p["key"], c["name"], False)
                else:
                    z.set(p["key"], c["name"], c["max"])
                    z.set(p["key"], c["name"], c["default"])
                new = z.out()[before:]
                if not new:
                    quiet.append("%s.%s" % (p["tab"], c["name"]))
                for _, b in new:
                    if len(b) != 3 or (b[0] & 0xF0) not in (0xB0, 0x90, 0x80) or (b[0] & 15) not in (11, 12, 13):
                        bad.append("%s.%s %s" % (p["tab"], c["name"], b))
        check(not quiet, "every cell sends something when it moves (%s)" % quiet[:5])
        check(not bad, "... and only SAGGA SEQ's: CCs and notes on channels 12, 13 and 14 (%s)" % bad[:5])

        # ---- a few by their numbers (docs/SAGGA-SEQ.md, "SAGGA REMOTE"): a tap, a switch, a knob, an LFO's note
        def sent(fn):
            before = len(z.out())
            fn()
            return [b for _, b in z.out()[before:]]
        check(sent(lambda: z.set("sagga_remote", "play", True)) == [[0xBD, 20, 127], [0xBD, 20, 0]],
              "REMOTE PLAY: channel 14 CC 20, 127 then 0 (a tap)")
        check(sent(lambda: z.set("sagga_remote", "fill", True)) == [[0xBD, 23, 127]], "REMOTE FILL on: CC 23 127 (held)")
        check(sent(lambda: z.set("sagga_live", "swing", 60)) == [[0xBB, 6, 60]], "LIVE SWING 60: channel 12 CC 6")
        check(sent(lambda: z.set("sagga_mod", "lfo_sw0", True)) == [[0x9C, 100, 127]], "MOD L1 on: channel 13, note 100")

        # ---- PANIC: what is held is let go (FILL), and the page shows it
        got = sent(lambda: z.post("/api/panic", {}))
        st = z.state()
        check([0xBD, 23, 0] in got and st["values"]["sagga_remote"]["fill"] is False, "PANIC lets FILL go: CC 23 0, the button off (%s)" % got)

        # ---- what SAGGA SEQ sends back moves the cells, silently (nothing goes out again)
        v0 = z.state()["v"]
        quiet_back = sent(lambda: (z.midi_in([0xBB, 6, 55]), z.midi_in([0xBB, 34, 3]), z.midi_in([0x9C, 100, 127]), z.midi_in([0x8C, 101, 0]),
                                   z.midi_in([0x9F, 0x12, 0x30]), z.midi_in([0xBD, 7, 90])))
        st = z.state(v0)
        vals = st["values"]
        check(vals.get("sagga_live", {}).get("swing") == 55, "back: channel 12 CC 6 55 -> LIVE SWING 55")
        check(vals.get("sagga_remote", {}).get("quant") == 3, "back: channel 12 CC 34 -> REMOTE QUANTISE (the plugin's own way round)")
        check(vals.get("sagga_mod", {}).get("lfo_sw0") is True, "back: channel 13 note 100 -> MOD L1 on")
        check(vals.get("sagga_remote", {}).get("intensity") == 90, "back: channel 14 CC 7 -> REMOTE INTENSITY 90")
        check(not quiet_back, "... and nothing goes out again for them, the grid's notes (channel 16) included (%s)" % quiet_back)
        check("sagga_break" not in vals and "sagga_mutes" not in vals, "... only what changed comes in the answer (%s)" % sorted(vals))

        # ---- the long poll: nothing new, it waits; something new, it answers at once
        v = z.state()["v"]
        t = time.time()
        r = z.state(v, 1)
        check(r["v"] == v and not r["values"] and 0.8 < time.time() - t < 3, "nothing changed: the answer waits (%.1f s)" % (time.time() - t))
        threading.Timer(0.3, lambda: z.midi_in([0xBB, 6, 61])).start()
        t = time.time()
        r = z.state(v, 10)
        took = time.time() - t
        check(r["v"] > v and r["values"].get("sagga_live", {}).get("swing") == 61 and took < 2, "a change: the answer comes at once (%.2f s)" % took)

        # ---- SAGGA BeatStep: LEARN, the encoders and pads from the BeatStep only, kept for the next start
        z.set("sagga_bsp", "learn", True)
        for i in range(16):
            z.midi_in([0xB0, 10 + i, 64], "beatstep")
        for i in range(16):
            z.midi_in([0x99, 36 + i, 100], "beatstep")
            z.midi_in([0x89, 36 + i, 0], "beatstep")
        st = z.state()
        check(st["displays"].get("sagga_bsp", {}).get("learned") == 32, "LEARN: 16 encoders and 16 pads, the meter at 32 (%s)" % st["displays"])
        saved = json.load(open(os.path.join(state, "pagine.json")))
        check(len([e for e in saved.get("sagga_bsp", {}).get("bsp_map", {}).get("enc", []) if e]) == 16, "... kept in pagine.json")
        got = sent(lambda: z.midi_in([0xB0, 10, 127], "beatstep"))
        check(got == [[0xBC, 112, 11]], "the first encoder all the way: SAGGA Live's TRACK, T12 (%s)" % got)
        got = sent(lambda: z.midi_in([0x99, 36, 100], "beatstep"))
        check(got == [[0xBD, 48, 127], [0xBD, 48, 0]], "the first pad: MUTE 1, channel 14 CC 48 (%s)" % got)
        got = sent(lambda: z.midi_in([0xB0, 10, 0], "sagga"))
        check(got == [], "SAGGA SEQ's own CCs never reach SAGGA BeatStep (%s)" % got)
        z.set("sagga_bsp", "pads", "ACTIONS")
        z.stop()

        z = Pages(state, os.path.join(d, "out2.log"))
        st = z.state()
        check(st["values"].get("sagga_bsp", {}).get("pads") == "ACTIONS", "the next start: PADS = ACTIONS kept")
        got = sent(lambda: z.midi_in([0x99, 36, 100], "beatstep"))
        check(got == [[0xBD, 20, 127], [0xBD, 20, 0]], "... and the map: the first pad is PLAY now, without LEARN again (%s)" % got)
        check(st["displays"].get("sagga_bsp", {}).get("learned") == 32, "... the meter says 32")
        z.stop()
        err = open(os.path.join(d, "out1.log.err")).read() + open(os.path.join(d, "out2.log.err")).read()
        check("Traceback" not in err and "did not load" not in err, "no errors in the log (%s)" % err.strip().splitlines()[-2:])
        ports_tests(sp)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("pagine: %d checks, %s" % (N[0], "all pass" if not FAILS else "%d FAIL" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
