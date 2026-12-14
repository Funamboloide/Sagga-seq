#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ on a Zynthian (tools/zynthian, docs/SAGGA-ZYNTHIAN.md): the FM-1's app built for Linux, run on this computer
and driven through its web panel as the tablet would. Without ALSA: the MIDI out goes to a log (--midi-log), the MIDI in
comes through the panel (--test-midi). What only a Zynthian can show - the ALSA ports, a2jmidid, the Launchpads held
before JACK - is not tested here; its build is, when this computer has the ALSA headers.

    python3 tests/sagga_zyn_tests.py
"""
import json
import os
import re
import shutil
import signal
import socket
import statistics
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N, FAILS = [0], []
FW_VERSION = re.search(r'#define SQ_VERSION "([0-9.]+)"', open(os.path.join(ROOT, "firmware", "src", "dinghy.c")).read()).group(1)

OCT_DOWN, OCT_UP, FX, SEL, ENV, LFO, EDIT, GLO, HOME, SAVE, ARP, SEQ, PLAY, REC = range(14)
E_SEL, E_ALG, K1, K2, K3, K4, E_PRE = range(7)
KEY0 = 53
WHITE = [k for k in range(27) if not (0x54A >> ((KEY0 + k) % 12)) & 1][:16]
BLACK = [k for k in range(27) if (0x54A >> ((KEY0 + k) % 12)) & 1][:11]


def check(cond, what):
    N[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


def build(out):
    """the Linux program as tools/zynthian/build.sh makes it, without ALSA (ZIO_NOALSA): any computer with a C compiler"""
    o_app, o_io = out + "-app.o", out + "-io.o"
    cc = os.environ.get("CC", "cc")
    subprocess.run([cc, "-O2", "-Wall", "-Werror", "-Wno-unused-function", "-DDINGHY_HOST", "-DSAGGA_ZYN", "-Ifirmware/src",
                    "-Ifirmware/gen", "-c", "firmware/src/dinghy.c", "-o", o_app], cwd=ROOT, check=True)
    subprocess.run([cc, "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter", "-DZIO_NOALSA", "-c",
                    "tools/zynthian/zyn_io.c", "-o", o_io], cwd=ROOT, check=True)
    subprocess.run([cc, "-o", out, o_app, o_io, "-lpthread"], cwd=ROOT, check=True)
    alsa = None
    if os.path.exists("/usr/include/alsa/asoundlib.h"):       # (the Zynthian's build itself, ALSA included: compiled only)
        alsa = subprocess.run([cc, "-O2", "-Wall", "-Wextra", "-Werror", "-Wno-unused-parameter", "-c", "tools/zynthian/zyn_io.c",
                               "-o", out + "-alsa.o"], cwd=ROOT).returncode == 0
    return alsa


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


class Zyn:
    """the program running, its panel on a free port, its state in `state`, its MIDI in a log"""
    def __init__(self, exe, state, log, env=None):
        self.port = free_port()
        self.base = "http://127.0.0.1:%d" % self.port
        self.log = log
        self.err = open(log + ".err", "w")
        self.p = subprocess.Popen([exe, "--no-alsa", "--test-midi", "--rt", "0", "--web", str(self.port), "--dir", state,
                                   "--www", os.path.join(ROOT, "tools", "zynthian"), "--held-flag", os.path.join(state, "held"),
                                   "--midi-log", log], stdout=subprocess.DEVNULL, stderr=self.err, env=env)
        for _ in range(100):
            try:
                self.info = json.loads(self.get("/info"))
                break
            except (urllib.error.URLError, ConnectionError, OSError):
                time.sleep(0.05)
        else:
            raise RuntimeError("the panel did not answer")

    def get(self, path, timeout=3):
        return urllib.request.urlopen(self.base + path, timeout=timeout).read()

    def post(self, *lines):
        req = urllib.request.Request(self.base + "/in", data=("\n".join(lines) + "\n").encode(), method="POST")
        return urllib.request.urlopen(req, timeout=3).status

    def tap(self, kind, idx, hold=0.04):
        self.post("%s %d 1" % (kind, idx))
        time.sleep(hold)
        self.post("%s %d 0" % (kind, idx))
        time.sleep(0.03)

    def frame(self, s=0, l=0):
        d = self.get("/f?s=%d&l=%d" % (s, l))
        if d[:4] != b"SGQ1":
            return None
        fs, ls, has, nl = struct.unpack("<IIBB", d[4:14])
        leds, rl = d[14:14 + nl], d[14 + nl:]
        px = None
        if has:
            px = []
            for i in range(0, len(rl) - 2, 3):
                px.extend([rl[i + 1] | rl[i + 2] << 8] * rl[i])
        return {"s": fs, "l": ls, "leds": leds, "px": px, "rle": len(rl)}

    def midi(self):
        """the log: (ms, port 1|2, bytes as hex strings)"""
        out = []
        for line in open(self.log):
            f = line.split()
            out.append((float(f[0]), int(f[1]), f[2:]))
        return out

    def stop(self):
        self.p.send_signal(signal.SIGTERM)
        try:
            rc = self.p.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self.p.kill()
            rc = None
        self.err.close()
        return rc


def clocks(ev, after=0.0):
    t = [e[0] for e in ev if e[2] == ["F8"] and e[0] >= after]
    return t, [b - a for a, b in zip(t, t[1:])]


def main():
    d = tempfile.mkdtemp(prefix="sagga_zyn_")
    exe = os.path.join(d, "sagga-zyn")
    try:
        alsa = build(exe)
        check(True, "built")
        if alsa is not None:
            check(alsa, "the Zynthian's own build (with ALSA) compiles on this computer too")
        state = os.path.join(d, "state")

        # ---- the first start, as systemd starts it (Type=notify): READY once the devices are held, then the panel
        ns = os.path.join(d, "notify.sock")
        sk = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        sk.bind(ns)
        sk.settimeout(5)
        z = Zyn(exe, state, os.path.join(d, "midi1.log"), env=dict(os.environ, NOTIFY_SOCKET=ns))
        try:
            ready = sk.recv(64)
        except socket.timeout:
            ready = b""
        sk.close()
        check(ready == b"READY=1", "systemd is told READY=1 (the service holds JACK back until then) (%r)" % ready)
        check(z.info.get("version") == FW_VERSION and z.info.get("alsa") == 0 and z.info.get("client") == "SAGGA SEQ",
              "/info: the firmware's version, no ALSA here, the client's name (%s)" % z.info)
        check(os.path.exists(os.path.join(state, "held")), "the flag the service waits for (the devices held: none here) is made")
        page = z.get("/").decode()
        check("SAGGA SEQ" in page and "/f?s=" in page and "/in" in page, "GET / is the panel (pannello.html)")
        try:
            z.get("/nothing")
            check(False, "an unknown path: 404")
        except urllib.error.HTTPError as e:
            check(e.code == 404, "an unknown path: 404 (%s)" % e.code)
        time.sleep(0.4)
        f = z.frame()
        check(f is not None and len(f["leds"]) == 41, "/f: SGQ1, the 41 lights (14 buttons, 27 keys)")
        check(f and f["px"] is not None and len(f["px"]) == 240 * 240 and len(set(f["px"])) > 1,
              "/f: the screen in runs of one colour, 240 x 240, not blank (%s px, %s colours)" % (f and f["px"] and len(f["px"]), f and f["px"] and len(set(f["px"]))))
        check(f and f["rle"] < 60000, "a screen of the FM-1 is a few KB in runs (%s bytes)" % (f and f["rle"]))
        t = time.time()
        g = z.frame(f["s"], f["l"])
        took = time.time() - t
        check(g and (g["px"] is None or g["s"] != f["s"]), "/f with the numbers it gave: the screen again only if it changed")
        check(took < 0.5, "... and the answer comes within 150 ms or so (%.0f ms)" % (took * 1000))

        # ---- two ports from the first start: the grid's traffic on SAGGA SEQ 2, none of it on 1
        z.post("M 2 BF 76 7F")                                        # the bridge says it is there (CC 118 127, channel 16, port 2)
        time.sleep(1.0)
        ev = z.midi()
        grid2 = [e for e in ev if e[1] == 2 and e[2][0] == "9F"]
        grid1 = [e for e in ev if e[1] == 1 and e[2][0] in ("9F", "BF", "BE")]
        check(len(grid2) > 20 and not grid1, "the bridge's hello on port 2: the grid's lights come back on port 2, nothing of the grid on "
              "port 1 (%d on 2, %d on 1)" % (len(grid2), len(grid1)))

        # ---- PLAY: the transport and the clock, in time
        t_play = z.midi()[-1][0] if z.midi() else 0.0
        z.post("b %d 1" % PLAY, "b %d 0" % PLAY)                    # (a tap shorter than one pass: still seen)
        time.sleep(3.0)
        ev = z.midi()
        starts = [e for e in ev if e[2] == ["FA"] and e[1] == 1]
        check(len(starts) == 1, "PLAY (down and up in one request): one START on port 1 (%d)" % len(starts))
        tc, dt = clocks(ev, starts[0][0] if starts else 0.0)
        bpm = 60000.0 / (statistics.mean(dt) * 24) if dt else 0
        check(len(dt) > 100 and abs(bpm - 128.0) < 0.5, "the clock: 24 a beat at the new project's 128 BPM (%.2f BPM over %d)" % (bpm, len(dt)))
        late = max(abs(x - 60000.0 / 128 / 24) for x in dt) if dt else 99
        check(late < 15.0, "each clock within a few ms of its time, on an ordinary thread (worst %.2f ms)" % late)
        drift = (tc[-1] - tc[0]) - (len(tc) - 1) * 60000.0 / 128 / 24 if tc else 99
        check(abs(drift) < 3.0, "... and the clocks do not drift: the last one where the first says (%.2f ms)" % drift)

        # ---- SEL + ALG: the tempo (an encoder from the panel)
        z.post("b %d 1" % SEL)
        time.sleep(0.05)
        z.post("e %d 1" % E_ALG)
        time.sleep(0.05)
        z.post("b %d 0" % SEL)
        t_change = time.time()
        time.sleep(2.5)
        ev = z.midi()
        last = ev[-1][0]
        tc, dt = clocks(ev, last - 1500)
        bpm = 60000.0 / (statistics.mean(dt) * 24) if dt else 0
        check(abs(bpm - 129.0) < 0.5, "SEL + ALG one detent: 129 BPM (%.2f)" % bpm)

        # ---- BEAT on track 3 (black 3, then SEQ + white 10): the hat on its channel (5, the set's)
        z.tap("k", BLACK[2])
        z.post("b %d 1" % SEQ)
        time.sleep(0.04)
        z.tap("k", WHITE[9])
        z.post("b %d 0" % SEQ)
        time.sleep(4.5)
        ev = z.midi()
        hat = [e for e in ev if e[1] == 1 and e[2][0] == "94" and int(e[2][2], 16) > 0]
        check(len(hat) >= 4, "track 3, SEQ + white 10 (BEAT): the hat plays on channel 5 (%d notes)" % len(hat))

        # ---- SAGGA's pages (sagga_pagine.py): their CCs on port 2 move SAGGA SEQ, and it sends the values back there
        n0 = len(z.midi())
        z.post("M 2 BD 14 7F")                                        # REMOTE PLAY/STOP: channel 14 CC 20, a tap
        time.sleep(0.05)
        z.post("M 2 BD 14 00")
        time.sleep(1.2)
        ev = z.midi()
        check(any(e[2] == ["FC"] and e[1] == 1 for e in ev[n0:]), "the pages' PLAY/STOP (channel 14 CC 20, port 2): SAGGA SEQ stops")
        back = [e for e in ev if e[1] == 2 and e[2][0] in ("BB", "BC", "BD")]          # (since port 2 first heard something)
        check(len(back) >= 3, "... and sends the pages' values back on port 2, channels 12-14 (%d)" % len(back))

        # ---- SAVE twice: the project in slots.bin
        z.tap("b", SAVE)
        time.sleep(0.3)
        z.tap("b", SAVE)
        slots = os.path.join(state, "slots.bin")
        for _ in range(60):
            if os.path.exists(slots):
                break
            time.sleep(0.1)
        check(os.path.exists(slots) and os.path.getsize(slots) == 0xDF000 - 0x97000,
              "SAVE, SAVE: the nine slots in slots.bin, a second after the flash was written (%s)"
              % (os.path.exists(slots) and os.path.getsize(slots)))

        # ---- the end: SIGTERM leaves nothing hanging in Zynthian
        rc = z.stop()
        check(rc == 0, "SIGTERM: it stops, exit 0 (%s)" % rc)
        tail = z.midi()[-17:]
        offs = {e[2][0] for e in tail if len(e[2]) == 3 and e[2][1] == "7B"}
        check(offs == {"B%X" % c for c in range(16)} and tail[-1][2] == ["FC"],
              "... after ALL NOTES OFF on the 16 channels and a STOP (%s)" % [" ".join(e[2]) for e in tail[-3:]])
        err = open(z.log + ".err").read()
        check("stopped" in err, "... and says so")

        # ---- the next start: the project is there
        z = Zyn(exe, state, os.path.join(d, "midi2.log"))
        z.post("b %d 1" % PLAY, "b %d 0" % PLAY)
        time.sleep(3.0)
        ev = z.midi()
        hat = [e for e in ev if e[1] == 1 and e[2][0] == "94" and int(e[2][2], 16) > 0]
        check(len(hat) >= 4, "started again on the same state: PLAY plays the saved hat (%d notes)" % len(hat))
        tc, dt = clocks(ev)
        bpm = 60000.0 / (statistics.mean(dt) * 24) if dt else 0
        check(abs(bpm - 129.0) < 0.5, "... at the tempo it was saved with (%.2f BPM)" % bpm)
        err = open(z.log + ".err").read()
        check("the projects found" in err, "... and says it found the projects (%s)" % err.strip().splitlines()[-1:])
        check(z.stop() == 0, "stopped again")
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("zynthian: %d checks, %s" % (N[0], "all pass" if not FAILS else "%d FAIL" % len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
