#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.46.2: IL SIMULATORE DAL VIVO - the Pi's banco in front of the simulator, as in front of the FM-1.

Until 0.46.1 the simulator played a script written beforehand: what the Pi would send was worked out first, and the
banco's own program (tools/hub/sagga_banco.py) ran only against a puppet that answers a few frames. That is enough
when the Pi only presses and listens. From 0.46.2 the banco carries the bridge's REGISTA with the PILOT and the GARDEN
(the rows of the sheet from 0.42 on): they answer what the FM-1 says, phrase after phrase - nobody can write that
script beforehand.

So here the simulator is played LIVE (tests/host.c, HOST_LIVE): it goes on a few milliseconds when told, says what came
out, and waits. In front of it runs the banco's own `run_session`, unchanged, with:

  * the FM-1's ports as the hardware test's own Port objects over the simulator's two cables;
  * a CLOCK that is the simulator's (Orologio, in place of `time` in the Pi's modules): a second passes when the
    machine has done a thousand milliseconds - a session of two minutes takes a few seconds, and always the same ones.
    With the garden in the session (its worker is a process of its own, which thinks in real time) the clock is held
    to the wall's: the machine never runs ahead of it;
  * the hub's pages as their messages (the page's own bindings), sent straight to the simulator.

    python3 tests/sagga_vivo.py NOME ...      written sessions of the banco (tests/sagga_foglio.py), played live
"""
import os
import re
import subprocess
import sys
import tempfile
import time as _time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sagga_explore as E        # noqa: E402
import sagga_explore_hw as H     # noqa: E402
import sagga_banco as BC         # noqa: E402

S, T = E.S, H.T
AT_RE = re.compile(r"^AT (\d+)$")


class Vivo:
    """the simulator, live: a machine that goes on only when told"""

    def __init__(self, settings=None, testboot=True, std=False, lcdcost=True, slot=True, probe_ms=11):
        env = dict(os.environ, HOST_LIVE="1", HOST_NOWAV="1")
        if slot:                            # 0.46.4: a frame at a time, as the FM-1 takes them (tests/host.c: sxslot)
            env["HOST_SXSLOT"] = "1"
            if probe_ms:                    # ... and a probe of the test's is a pass of the main loop of 11 ms, as on the
                env.setdefault("HOST_PROBE_MS", str(probe_ms))   # user's FM-1 (its "lag": 10-12): nothing is taken meanwhile
        if testboot:
            env["HOST_TESTBOOT"] = "1"
        if std:
            env["HOST_STD"] = "1"
        if settings:
            env["HOST_SETTINGS"] = "%d,%d" % tuple(settings)
        self.dir = tempfile.TemporaryDirectory()
        self.p = subprocess.Popen([E.BIN, os.path.join(self.dir.name, "o")], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  text=True, bufsize=1, cwd=E.ROOT, env=env)
        self.ms = 0
        self.fili = {1: None, 2: None}      # the cables: what comes out of port 1 / 2 goes to their on_message
        self.righe = []                     # the output's other lines (the simulator's own words)
        self.fuori = 0                      # messages that came out
        self.morto = None
        self._leggi()
        if lcdcost:
            self.dentro("lcdcost")

    def _leggi(self):
        """the output up to the next AT"""
        while True:
            line = self.p.stdout.readline()
            if not line:
                self.morto = "the simulator ended (%s)" % self.p.poll()
                raise RuntimeError(self.morto)
            line = line.rstrip("\n")
            m = AT_RE.match(line)
            if m:
                self.ms = int(m.group(1))
                return
            t = self.ms / 1000.0
            m = H.SX_RE.match(line)
            if m:
                self._esce(2 if m.group(3) else 1, bytes(int(x, 16) for x in m.group(2).split()), int(m.group(1)) / 1000.0)
                continue
            m = H.MIDI_PORT_RE.match(line)
            if m:
                self._esce(2 if m.group(5) else 1, bytes([int(m.group(2), 16), int(m.group(3)), int(m.group(4))]), int(m.group(1)) / 1000.0)
                continue
            self.righe.append((t, line))

    def _esce(self, port, data, t):
        self.fuori += 1
        filo = self.fili.get(port) or self.fili.get(1)
        if filo is not None and filo.on_message is not None:
            filo.on_message(data, t)

    def avanti(self, ms):
        """the machine goes on ms milliseconds; what it sent has reached the cables when this returns"""
        ms = int(ms)
        if ms <= 0:
            return
        self.p.stdin.write("run %d\n" % ms)
        self.p.stdin.flush()
        self._leggi()

    def dentro(self, line):
        """a script's line, now (the time is not read)"""
        self.p.stdin.write("0 %s\n" % line)

    def chiudi(self):
        try:
            self.p.stdin.write("0 end\n")
            self.p.stdin.flush()
            self.p.wait(timeout=3)
        except Exception:
            try:
                self.p.kill()
            except Exception:
                pass
        self.dir.cleanup()


class Filo:
    """a cable of the simulator's as the hardware test's Port wants a link: send(bytes), on_message(bytes, t)"""

    def __init__(self, vivo, port):
        self.vivo, self.port, self.on_message = vivo, port, None
        vivo.fili[port] = self

    def send(self, data):
        data = bytes(data)
        if data[:1] == b"\xF0":
            self.vivo.dentro("sx " + " ".join("%02X" % b for b in data[1:-1]))
        elif len(data) == 3:
            self.vivo.dentro("midi 0x%02X %d %d %d" % (data[0], data[1], data[2], self.port))

    def close(self):
        self.on_message = None


class Orologio:
    """the simulator's time in place of the `time` module: perf_counter and monotonic are the machine's milliseconds, a
    sleep makes the machine go on. passo: the fastest the machine may go against the wall's clock (1.0: never ahead of
    it - a session with the garden's worker, which thinks in real time; None: as fast as it goes)"""

    def __init__(self, vivo, passo=None):
        self.vivo, self.passo = vivo, passo
        self.wall0, self.real0, self.ms0 = _time.time(), _time.perf_counter(), vivo.ms

    def perf_counter(self):
        return self.vivo.ms / 1000.0

    monotonic = perf_counter

    def time(self):
        return self.wall0 + (self.vivo.ms - self.ms0) / 1000.0

    def sleep(self, s):
        self.vivo.avanti(max(1, int(round(float(s) * 1000.0))))
        if self.passo:
            ahead = (self.vivo.ms - self.ms0) / 1000.0 / self.passo - (_time.perf_counter() - self.real0)
            if ahead > 0:
                _time.sleep(ahead)

    def __getattr__(self, name):
        return getattr(_time, name)


class Pagine:
    """the hub's pages without the hub: a cell pressed is its messages, sent to the FM-1 at once (what the banco's Pages
    does when the hub has no such page), and noted"""

    def __init__(self, clock, direct):
        import threading
        self.clock, self.direct = clock, direct
        self.done, self.lock, self.errors = [], threading.Lock(), []

    def press(self, plugin, cell, value, msgs):
        t = self.clock()
        for m in msgs:
            self.direct(bytes(m))
            self.done.append([round(t, 1), "pagina", list(m), plugin, cell, value, 0])

    def idle(self, timeout=3.0):
        pass

    def take(self):
        d, self.done = self.done, []
        return d

    def stop(self):
        pass


def moduli():
    """the Pi's modules that read the clock (the banco, the hardware test's, the bridge)"""
    bn = BC.runner()
    return bn, [bn, bn.X, bn.HT, bn.B]


class Banco:
    """the banco's run_session in front of the live simulator: a session of a plan -> its record, as the Pi keeps it"""

    def __init__(self, settings=(2, 0), passo=None, say=None, conti=True):
        self.settings, self.passo, self.conti = settings, passo, conti
        self.say = say or (lambda text: None)
        self.detto = []

    def sessione(self, sess, projects=None):
        """a session of the banco's plan (with its "regia", if it has one: the banco's own Regia, in a folder made for it)"""
        bn, mods = moduli()
        vivo = Vivo(settings=self.settings)
        orologio = Orologio(vivo, self.passo)
        was = [(m, m.time) for m in mods]
        for m in mods:
            m.time = orologio
        hub = None
        try:
            ports = [bn.HT.Port(Filo(vivo, k), "porta %d" % k) for k in ((1, 2) if self.settings and self.settings[0] == 2 else (1,))]
            for p in ports:
                p.tally = T.Tally()                            # 0.46.4: the session's account, as the Pi keeps it (conti)
            hub = bn.X.Hub(ports)
            hub.ctl = ports[-1]
            vivo.avanti(300)                                   # (the boot)
            hub.take()
            hub.send(T.hello())
            hello = hub.wait("hello", 1.0)
            if hello is None:
                raise RuntimeError("the simulator did not answer HELLO")
            clock_box = [orologio.perf_counter()]
            clock = lambda: (orologio.perf_counter() - clock_box[0]) * 1000.0
            pages = Pagine(clock, lambda m: hub.send(m))
            grid = bn.Grid(lambda m: hub.send(m), clock)
            why = bn.load_project(hub, sess, projects or {}, self.say)
            if why is not None:
                rec = bn.no_session(why)
            else:
                regia, folder = None, None
                if sess.get("regia") is not None:
                    folder = tempfile.mkdtemp(prefix="sagga-regia-")
                    regia = bn.Regia(lambda m: hub.ctl.send(m), sess["regia"], folder, clock_ms=clock, restart_grid=grid.again)
                try:
                    # 0.46.4: with the account (conti): what the FM-1 sent against what was heard - and the frames it did
                    # not take of the ones it was sent (the simulator holds one at a time, as the FM-1: sxslot)
                    rec = bn.run_session(hub, sess, pages, grid, self.say, clock_box, conti={"alsa": None} if self.conti else None, regia=regia)
                finally:
                    if regia is not None:
                        regia.stop()
                    if folder:
                        import shutil
                        shutil.rmtree(folder, ignore_errors=True)
            rec["hello_prima"] = hello
            grid.stop()
            self.righe = vivo.righe
            return rec
        finally:
            for m, t in was:
                m.time = t
            vivo.chiudi()


def main(argv):
    import sagga_foglio as F
    if "--no-build" in argv:
        argv = [a for a in argv if a != "--no-build"]
        E.BIN = "/tmp/sagga_sim_esp"
    else:
        E.build()
    R = F.R
    for nome in argv:
        sess = F.sessione_banco(F.costruisci(nome))
        t0 = _time.time()
        rec = F.corri_vivo(sess)
        print("%s: %d eventi, %d reali, %.0f s della macchina in %.1f s" % (nome, len(sess["eventi"]), len(sess.get("reali") or []),
                                                                            sess["eventi"][-1][0] / 1000.0, _time.time() - t0))
        for r in R.valuta(sess, rec):
            print("   %-9s %-12s %s" % (r["id"], r["esito"], r["testo"][:74]))
            for x in r["visto"]:
                print("             . " + x[:150])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
