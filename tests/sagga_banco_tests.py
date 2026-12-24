#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA HUB 0.20.3: the banco's explorer on the Pi (tools/hub/sagga_banco.py) against a fake FM-1 that speaks the
test's SysEx and hears its ports (as 0.20.3 does when GO asks), a fake RaspiMIDIHub (its API: the matrix, the pages,
PATCH = a page pressed: its messages reach the FM-1 as the matrix would carry them) and a fake systemctl: the matrix
checked, the synths' cells away during the prova and back at the end (after an interruption too), the pages pressed
through the hub (the user's own binding of a cell followed; a page missing: straight to the FM-1), the bridge with two
Launchpads of ours (every pad and button translated, the lights drawn), what the FM-1 heard matched with what the Pi
sent, the bridge's service stopped and started again, the project back in memory."""
import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import sagga_hw_explore_tests as HX     # noqa: E402  (the fake FM-1 of the Windows runner's tests)
import sagga_banco as BT                # noqa: E402  (the plan and the comparison)

T = HX.T
R = BT.runner()                         # tools/hub/sagga_banco.py
B = BT.B

CHECKS, FAILS = [0], []


def check(cond, what):
    CHECKS[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


def group(name):
    print(name)


# ---------------------------------------------------------------------------------------------------- the fakes
class BancoFM1(HX.FakeFM1):
    """the fake FM-1, 0.20.3: GO with listen = every message from its ports said back (74), where it came; the grid
    attached = a few lights"""
    def __init__(self, deaf=0, **kw):
        super().__init__(two_ports=True, version="0.20.3", **kw)
        self.listen, self.seq, self.got = False, 0, []
        self.deaf = deaf                     # the first `deaf` questions get no key (20 s pass: 4, no answer)
        self.bridge_up_at_yes = None
        self.sysm = None
        self.reboots, self.hellos = 0, 0
        self.deaf_after, self.deaf_now = None, False
        self.control, self.told_at_export = None, []      # 0.32.2: the bridge's control folder when the project was asked for

    def out2(self, data):
        link = self.links.get(1)
        if link and link.on_message and self.connected():
            link.on_message(bytes(data), time.perf_counter())

    def _yes(self):
        if self.sysm is not None:
            self.bridge_up_at_yes = not any(c[:2] == ["systemctl", "stop"] for c in self.sysm.calls)
        if self.deaf > 0:
            self.deaf -= 1
            self.state = 4
            self.ans(T.OPEN, [4])
            return
        super()._yes()

    def rx(self, data):
        m = list(data)
        if m[:5] == T.HEAD + [0x01] and self.control:       # EXPORT: was the bridge told first?
            self.told_at_export.append(sorted(os.listdir(self.control)))
        if m and m[0] != 0xF0:
            self.got.append(m)
            if self.go_t is not None and self.listen:
                now = self.ms()
                self.out(T.HEAD + [T.SX_TST_HEARD] + T.put7(self.seq, 2) + [1] + T.put7(now, 4) + T.put7(now // 20, 4) +
                         [m[0] & 127, m[1], m[2], 1, 0xF7])
                self.seq += 1
                if m[:3] == [0xBF, 118, 127]:            # (the lights on port 2, as the FM-1 with two ports; on
                    for x in range(4):                   #  port 1 a track 16 note, which is no light)
                        self.out2(bytes([0x9F, 16 * x + x, 3 + x]))
                    self.out2(bytes([0xBE, 7, 5]))
                    self.out2(bytes([0xBE, 27, 6]))
                    self.out(bytes([0x9F, 0x22, 100]))
            return
        if self.deaf_now:
            return                                   # (0.20.9: after a reboot, deaf: the 0.20.8 banco's 4th)
        if m[:4] == T.HEAD and len(m) > 6 and m[4] == T.SX_TST and m[5] == T.HELLO:
            self.hellos += 1
        if m[:4] == T.HEAD and len(m) > 6 and m[4] == T.SX_TST and m[5] == T.DIAG and self.version >= "0.20.9":
            v = dict.fromkeys(T.DIAG_FIELDS, 0)
            v.update(hellos=self.hellos, frames=self.hellos + 1, first_ms=40, resets=1, configs=1, cfg_ms=350, ms=self.ms())
            self.ans(T.DIAG, sum((T.put7(v[k], 4) for k in T.DIAG_FIELDS), []))
            return
        if m[:4] == T.HEAD and len(m) > 6 and m[4] == T.SX_TST and m[5] == T.GO:
            self.listen = len(m) > 7 and bool(m[6] & 1)
            self.seq = 0
        super().rx(data)

    def reboot(self, test):
        self.reboots += 1
        self.hellos = 0
        if self.deaf_after is not None and self.reboots == self.deaf_after:
            self.deaf_now = True
        super().reboot(test)


class CountFM1(HX.CountMixin, BancoFM1):
    """the fake FM-1, 0.23.1: it counts what it sends by port and kind and says it (DIAG); QUIET stops it for good"""
    def __init__(self, eat=None, **kw):
        super().__init__(**kw)
        self.count_init(eat)


FM1, SYNTH, LP = 24, 28, 32
PAGE_CLIENT = {"sagga_remote": 130, "sagga_mutes": 131, "sagga_motori": 132, "sagga_mod": 134, "sagga_live": 135}


def schema_of(name):
    cls, cells = BT.pages()[name]
    out = []
    for c in cells:
        p = c.param
        kind = p.__class__.__name__.lower()
        out.append({"param": {"name": p.name, "type": kind, "trigger": bool(getattr(p, "trigger", False))}, "channel": c.channel, "cc": c.cc})
    return [{"type": "layoutgrid", "name": "controller", "bindings_param": "cell_bindings", "cells": out}]


class FakeAPI:
    """RaspiMIDIHub's API as sagga_banco.py uses it: the devices, the cells, the pages (a PATCH presses a cell: the
    page's own code makes the messages, the matrix carries them to the FM-1 when the cell page -> FM-1 port 2 is there)"""
    def __init__(self, dev, pages=("sagga_remote", "sagga_mutes", "sagga_motori", "sagga_mod"), own=None,
                 routing="none", extra_conns=(), launchpad=False):
        self.dev, self.pages, self.own, self.routing = dev, list(pages), own or {}, routing
        self.patches, self.posts, self.deletes, self.synth_during = [], [], [], 0
        self.conns = set()
        for p in self.pages:
            self.conns.add((PAGE_CLIENT[p], 0, FM1, 1))
            self.conns.add((FM1, 1, PAGE_CLIENT[p], 0))
        self.conns |= {(FM1, 0, SYNTH, 0), (SYNTH, 0, FM1, 0)}
        self.conns |= set(extra_conns)
        self.launchpad = launchpad
        self.values = {}
        self.fm1_online = True

    def devices(self):
        ports = [{"port_id": 0, "is_output": True, "is_input": True}, {"port_id": 1, "is_output": True, "is_input": True}]
        out = [{"client_id": FM1, "name": "Felucca", "online": self.fm1_online, "ports": ports, "stable_id": "usb-felucca"},
               {"client_id": SYNTH, "name": "MicroFreak", "online": True, "ports": ports[:1], "stable_id": "usb-microfreak"}]
        if self.launchpad:
            out.append({"client_id": LP, "name": "Launchpad Mini MK3", "online": True, "ports": ports, "stable_id": "usb-lp"})
        for p in self.pages:
            out.append({"client_id": PAGE_CLIENT[p], "name": R.PAGE_NAMES[p], "online": True, "ports": ports[:1],
                        "plugin_type": p, "stable_id": "plugin-%s" % p})
        return out

    def get(self, path):
        if path == "/api/system":
            return {"version": "9.9.9", "default_routing": self.routing}
        if path == "/api/devices":
            return self.devices()
        if path == "/api/connections":
            return [{"id": "%d:%d-%d:%d" % c, "src_client": c[0], "src_port": c[1], "dst_client": c[2], "dst_port": c[3],
                     "filtered": c == (FM1, 0, SYNTH, 0)} for c in sorted(self.conns)]
        if path == "/api/plugins/instances":
            return [{"id": "i-%s" % p, "type": p, "status": "running"} for p in self.pages]
        if path.startswith("/api/plugins/instances/"):
            p = path.rsplit("/i-", 1)[1]
            params = dict(self.values.get(p, {}))
            if p in self.own:
                params["cell_bindings"] = self.own[p]
            return {"id": "i-%s" % p, "type": p, "params": params, "params_schema": schema_of(p)}
        raise IOError("404 %s" % path)

    def patch(self, path, body):
        p = path.rsplit("/i-", 1)[1]
        if p not in self.pages:
            raise IOError("404")
        if any((FM1 in (c[0], c[2])) and SYNTH in (c[0], c[2]) for c in self.conns):
            self.synth_during += 1
        for cell, value in body["params"].items():
            self.patches.append((p, cell, value))
            self.values.setdefault(p, {})[cell] = value
            msgs = BT.page_messages(p, cell, value)
            ov = self.own.get(p, {}).get(cell)
            if ov:
                cls, cells = BT.pages()[p]
                c0 = [c for c in cells if c.param.name == cell][0]
                msgs = [(0xB0 | ov["channel"], ov["cc"], m[2]) if (m[0] & 0xF0) == 0xB0 and m[1] == c0.cc else m for m in msgs]
            if (PAGE_CLIENT[p], 0, FM1, 1) in self.conns:
                for m in msgs:
                    self.dev.rx(bytes(m))
        return {"status": "ok"}

    def delete(self, path):
        cid = path.rsplit("/", 1)[1]
        a, b = cid.split("-")
        c = tuple(int(x) for x in a.split(":")) + tuple(int(x) for x in b.split(":"))
        self.deletes.append(c)
        self.conns.discard(c)
        return {"status": "deleted"}

    def post(self, path, body):
        c = (body["src_client"], body["src_port"], body["dst_client"], body["dst_port"])
        self.posts.append(c)
        self.conns.add(c)
        return {"status": "created"}


class FakeSystem:
    """systemctl and journalctl. 0.32.2: the bridge's service as systemd keeps it - `bridge` its state now; stop: "ends"
    (inactive), "hangs" (systemctl does not come back: deactivating, as on the Pi with 0.32.1), "deaf" (it stays
    active); kill: "kills" (failed) or "deaf"; start: "starts" (active), "fails" (systemctl's error), "deaf"; enabled"""
    def __init__(self, bridge="active", kernel="", journal="", stop="ends", kill="kills", start="starts", enabled="enabled"):
        self.calls, self.bridge, self.kernel, self.journal = [], bridge, kernel, journal
        self.stop, self.kill, self.start, self.enabled = stop, kill, start, enabled

    def __call__(self, cmd):
        self.calls.append(cmd)
        mine = "sagga-grid-bridge" in cmd
        if cmd[0] == "journalctl":                           # (0.23.2: -k the kernel's, -u sagga-grid-bridge the bridge's own)
            out = self.kernel if "-k" in cmd else self.journal
        elif mine and cmd[:2] == ["systemctl", "is-enabled"]:
            out = self.enabled + "\n"
        elif mine and cmd[:2] == ["systemctl", "stop"]:
            if self.stop == "hangs":
                self.bridge = "deactivating"
                raise subprocess.TimeoutExpired(cmd, 20)
            self.bridge = "inactive" if self.stop == "ends" else self.bridge
            out = ""
        elif mine and cmd[:2] == ["systemctl", "kill"]:
            self.bridge = "failed" if self.kill == "kills" else self.bridge
            out = ""
        elif mine and cmd[:2] == ["systemctl", "start"]:
            if self.start == "fails":
                raise subprocess.TimeoutExpired(cmd, 20)
            self.bridge = "active" if self.start == "starts" else self.bridge
            out = ""
        else:
            out = (self.bridge if mine else "active") + "\n"

        class R_:
            stdout = out
            returncode = 0
        return R_()


class LosingAPI(FakeAPI):
    """0.20.9: RaspiMIDIHub as 6.0.0 is: its autosave in the second the FM-1 is away, and the FM-1's cells are gone"""
    def __init__(self, dev, **kw):
        super().__init__(dev, **kw)
        self.lost = 0
        orig = dev.reboot

        def reboot(test):
            orig(test)
            gone = {c for c in self.conns if FM1 in (c[0], c[2])}
            self.lost += len(gone)
            self.conns -= gone
        dev.reboot = reboot


def mini_plan(n=2):
    ses = []
    for k in range(n):
        ev = [[400, T.PROBE, 0, 0], [500, T.PRESS, 3, 0], [520, T.RELEASE, 3, 0], [1500, T.PROBE, 0, 0], [2200, T.PROBE, 0, 0],
              [2300, T.END, 0, 0]]
        reali = [["grid_start", 450],
                 ["pagina", 600, "sagga_mutes", "m0", True, [[0xBD, 48, 127], [0xBD, 48, 0]]],
                 ["grid", 700, [0x9F, 0x23, 100]], ["grid", 760, [0x9F, 0x23, 0]],
                 ["grid", 800, [0xBE, 7, 127]], ["grid", 840, [0xBE, 7, 0]],
                 ["grid", 860, [0xBE, 27, 127]], ["grid", 880, [0xBE, 27, 0]],
                 ["grid", 890, [0x9F, 0x7C, 100]], ["grid", 895, [0x9F, 0x7C, 0]],
                 ["pagina", 900, "sagga_remote", "fill", True, [[0xBD, 23, 127]]],
                 ["pagina", 1000, "sagga_live", "mute", True, [[0xBA, 1, 127]]],
                 ["diretto", 1100, [0xBD, 20, 127]]]
        ses.append({"nome": "b%03d" % (k + 1), "situazione": "prova", "gesti": ["tocca", "pagina", "grid"], "eventi": ev,
                    "sonde": ["inizio", "gesto 1", "fermo"], "reali": reali})
    return {"versione": 1, "firmware": "0.20.3", "seme": 1, "banco": True, "sessioni": ses}


def run_main(dev, api, system, args=(), plan=None, sysfs=None, library=None, control=None, wait=None):
    """control: a list that gets the bridge's control folder as it was left (the names in it)"""
    with tempfile.TemporaryDirectory() as d:
        pp = os.path.join(d, "piano.json")
        T.save(pp, plan or mini_plan())
        cells = os.path.join(d, "sd", "banco", "celle-staccate.json")
        ctl = os.path.join(d, "control")                     # (0.32.2: where the bridge is told things - never /run/sagga)
        os.makedirs(ctl)
        if dev is not None:
            dev.control = ctl
        rc = R.main([*args, "--piano", pp, "--out", d, "--celle", cells], backend=HX.FakeBackend(dev), api=api, system=system,
                    wait=wait or (lambda s: time.sleep(min(s, 1.2))), sysfs=sysfs or os.path.join(d, "no-sysfs"), control=ctl)
        if control is not None:
            control.extend(sorted(os.listdir(ctl)))
        if library is not None:
            lib = os.path.join(d, "sd")
            library.extend((n, open(os.path.join(lib, n), "rb").read()) for n in os.listdir(lib) if n.endswith(".sgq"))
        rac = [f for f in os.listdir(d) if f.startswith("raccolta-banco-")]
        data = T.load(os.path.join(d, rac[0])) if rac else None
        rep = [f for f in os.listdir(d) if f.startswith("RAPPORTO-BANCO-")]
        report = open(os.path.join(d, rep[0])).read() if rep else ""
        log = open(os.path.join(d, [f for f in os.listdir(d) if f.startswith("banco-") and f.endswith(".log")][0])).read()
        status = T.load(os.path.join(d, "banco.json"))
        left = os.path.exists(cells)
    return rc, data, report, log, status, left


# ---------------------------------------------------------------------------------------------------- the tests
def t_units():
    group("the pieces: a page's cells and the user's bindings, the Launchpad's message of each grid press, the values back")
    data = {"params": {"cell_bindings": {"fill": {"channel": 12, "cc": 99, "on": 100}}}, "params_schema": schema_of("sagga_remote")}
    b = R.page_bindings(data)
    check(b["fill"] == (12, 99, "button", 100, 0) and b["play"][2] == "trigger" and b["morph"][2] == "fader" and len(b) == 71,   # (0.32.1: + SCENES, SNAPS)
          "page_bindings: the schema's cells, the user's binding over one (%s %s)" % (b.get("fill"), len(b)))
    bad = []
    for st, d1, d2 in [(0x9F, y * 16 + x, v) for y in range(8) for x in range(16) for v in (100, 0)] + \
                      [(0xBE, i, v) for i in range(32) for v in (127, 0)]:
        got = []
        br = B.Bridge(lambda i, m: None, lambda m: got.append(list(m)), model="mk3")
        side, lp = R.lp_message((st, d1, d2))
        br.lp_in(side, lp)
        if got != [[st, d1, d2]]:
            bad.append(((st, d1, d2), side, lp, got))
    check(not bad, "every pad (128) and button (32) of the grid: the Launchpad's message the bridge turns back into it (%s)" % bad[:3])

    class VAPI:
        def get(self, path):
            p = path.rsplit("/", 1)[1]
            if p == "mod":
                return {"params": {"lfo_sw3": True, "lfo_sw4": False, "rate": 40}, "params_schema": schema_of("sagga_mod")}
            return {"params": {"fill": True, "temp": False, "swing": 70, "play": False}, "params_schema": schema_of("sagga_remote")}
    fb = {("cc", 13, 23): 127, ("cc", 13, 37): 127, ("cc", 13, 9): 70, ("cc", 13, 20): 127, ("note", 12, 103): 127,
          ("note", 12, 104): 127, ("cc", 12, 94): 41}
    wrong, n, later = R.values_back(VAPI(), {"sagga_remote": "rem", "sagga_mod": "mod"}, fb)
    check(n == 6 and sorted(w[1] for w in wrong) == ["lfo_sw4", "rate", "temp"] and not later,
          "values_back: a switch, a knob, an LFO switch that did not follow; a trigger not asked (%d %s)" % (n, wrong))
    # 0.32.1: who spoke last. The FM-1 said every value at 1000 ms; the Pi pressed RATE at 5000 (after: the page's 40 is
    # the Pi's own, not compared), TEMP at 500 (before: the FM-1's word is the last, still wrong), LFO 4 at 2000 (after)
    when = {k: 1000.0 for k in fb}
    done = [[250.0, "pagina", [0xBC, 94, 7], "sagga_mod", "rate", 7, 100.0],          # (RATE pressed twice: the last press counts)
            [450.0, "pagina", [0xBD, 37, 0], "sagga_remote", "temp", False, 100.0], [4950.0, "pagina", [0xBC, 94, 40], "sagga_mod", "rate", 40, 100.0],
            [1950.0, "pagina", [0x8C, 104, 0], "sagga_mod", "lfo_sw4", False, 100.0], [100.0, "grid", [0x9F, 1, 100]]]
    pr = R.pressed_last(done)
    check(pr == {("sagga_mod", "rate"): 5000.0, ("sagga_remote", "temp"): 500.0, ("sagga_mod", "lfo_sw4"): 2000.0},
          "pressed_last: the end of the Pi's last press of each cell (%s)" % pr)
    wrong, n, later = R.values_back(VAPI(), {"sagga_remote": "rem", "sagga_mod": "mod"}, fb, when, pr)
    check(n == 4 and [w[1] for w in wrong] == ["temp"] and sorted(w[1] for w in later) == ["lfo_sw4", "rate"],
          "0.32.1 values_back: a cell the Pi pressed after the FM-1's last word is not compared, one pressed before is (%d %s %s)" % (n, wrong, later))
    when[("cc", 12, 94)] = 5400.0                       # (the FM-1 says RATE again after the press: compared again)
    wrong, n, later = R.values_back(VAPI(), {"sagga_remote": "rem", "sagga_mod": "mod"}, fb, when, pr)
    check(n == 5 and sorted(w[1] for w in wrong) == ["rate", "temp"] and [w[1] for w in later] == ["lfo_sw4"],
          "0.32.1 values_back: the FM-1 speaks again after the press: its word is the last (%d %s %s)" % (n, wrong, later))


def t_audit():
    group("the matrix: what must be there, what must not")
    dev = None
    a = FakeAPI(dev)
    f, facts = R.audit(a, services={"raspimidihub": ("active", "active")})
    lv = [x[0] for x in f]
    check("ERRORE" not in lv and facts["porte_fm1"] == 2 and facts["fm1"] == "Felucca",
          "the matrix as it should be: no error (%s)" % f)
    check(any("SAGGA Live" in x[1] for x in f) and any("MicroFreak manda MIDI all'FM-1" in x[1] for x in f),
          "a page not added (seen), a synth that sends to the FM-1 (to look at) (%s)" % f)
    a = FakeAPI(dev, routing="all", extra_conns=[(FM1, 1, SYNTH, 0), (LP, 0, FM1, 1)], launchpad=True)
    a.conns.discard((PAGE_CLIENT["sagga_mutes"], 0, FM1, 1))
    a.conns.discard((FM1, 1, PAGE_CLIENT["sagga_mod"], 0))
    f, _ = R.audit(a, services={"sagga-grid-bridge": ("failed", "active")})
    txt = " | ".join("%s: %s" % x for x in f)
    for what, cond in (("Connect all", "Default routing" in txt), ("the cell Mutes -> FM-1 port 2", "manca la cella SAGGA Mutes -> FM-1 porta 2" in txt),
                       ("the cell FM-1 -> Mod", "manca la cella FM-1 porta 2 -> SAGGA Mod" in txt and "DA GUARDARE: manca la cella FM-1" in txt),
                       ("the Launchpad's cell", "ERRORE: il Launchpad ha una cella" in txt),
                       ("FM-1 port 2 to a synth", "ERRORE: la porta 2 dell'FM-1 va a MicroFreak" in txt),
                       ("the bridge's service", "sagga-grid-bridge e' failed" in txt)):
        check(cond, "audit: %s (%s)" % (what, txt[:300]))

    class Dead:
        def get(self, path):
            raise IOError("connection refused")
    f, _ = R.audit(Dead())
    check(f and f[0][0] == "ERRORE" and "non risponde" in f[0][1], "RaspiMIDIHub down: said (%s)" % f)

    # 0.23.2: Controlla la matrice says the bridge's last lines too (one press, and the file tells how the bridge is)
    def boom(cmd):
        raise OSError("no journalctl here")
    check(R.bridge_lines(boom) == [] and R.bridge_lines(FakeSystem(journal="\n-- No entries --\n")) == [], "the bridge's lines: none where there is no journal")
    many = FakeSystem(journal="".join("[ %d.0] python3[9]: line %d\n" % (k, k) for k in range(60)))
    got = R.bridge_lines(many)
    check(len(got) == 25 and got[-1].endswith("line 59") and got[0].endswith("line 35"), "the bridge's lines: the last 25 (%s)" % got[-1:])
    sysm = FakeSystem(journal="[  7.0] python3[5]: no FM-1 (no port matches --fm1 'fm-1|felucca'): the bridge waits for it\n")
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), sysm, args=("--solo-matrice",))
    check("IL BRIDGE DEL GRID (le sue ultime righe)" in log and "the bridge waits for it" in log and "ripartito" not in log,
          "Controlla la matrice: the bridge's last lines in its log (%s)" % log[-300:])
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), FakeSystem(), args=("--solo-matrice",))
    check("IL BRIDGE DEL GRID" not in log, "no journal: no heading")


def t_prova():
    group("a prova: the pages through the hub, the bridge, the synths away and back, what the FM-1 heard")
    dev = BancoFM1(deaf=1)
    api = FakeAPI(dev, own={"sagga_remote": {"fill": {"channel": 13, "cc": 99}}})
    sysm = FakeSystem(journal="-- Journal begins at Mon 2026-10-26 --\n[  41.2] python3[612]: FM-1: Felucca MIDI 2\n[  41.9] python3[612]: no Launchpads: the bridge runs without the grid\n")
    dev.sysm = sysm
    before = set(api.conns)
    rc, data, report, log, status, left = run_main(dev, api, sysm)
    # 0.23.2: the bridge's own lines in the log - its last ones with the matrix, those of its start at the very end
    jc = [c for c in sysm.calls if c[0] == "journalctl" and "sagga-grid-bridge" in c]
    a_, b_ = log.find("IL BRIDGE DEL GRID (le sue ultime righe)"), log.find("IL BRIDGE DEL GRID (ripartito)")
    check(0 <= log.find("LA MATRICE") < a_ < log.find("il bridge del grid riparte") < log.find("Raccolta:") < b_,
          "0.23.2 the bridge's lines: with the matrix, and after its start, last (%s %s)" % (a_, b_))
    check(log.count("no Launchpads: the bridge runs without the grid") == 2 and "Journal begins" not in log,
          "... its lines as the journal has them, without the journal's own (%s)" % log.count("no Launchpads"))
    check(len(jc) == 2 and jc[0][-2:] == ["-n", "25"] and jc[1][-2] == "-S" and jc[1][-1].startswith("@") and "-k" not in jc[0],
          "... asked of the bridge's unit: the last 25, then since it was started (%s)" % jc)
    check(rc == 0 and data and len(data["sessioni"]) == 2, "two sessions, rc 0 (%s)\n%s" % (rc, log[-1500:]))
    check(status.get("rc") == 0 and status.get("pid") == os.getpid(), "banco.json: the pid, then rc (%s)" % status)
    check(api.synth_during == 0 and (FM1, 0, SYNTH, 0) in api.deletes and (SYNTH, 0, FM1, 0) in api.deletes,
          "the synths' cells away before the first page was pressed (%s %s)" % (api.synth_during, api.deletes))
    check(api.conns == before and not left, "... and back at the end, the file of the cells gone (%s)" % sorted(api.conns ^ before))
    check("aveva un filtro" in log, "a cell with a filter: said to look at it")
    stops = [c for c in sysm.calls if c[:2] in (["systemctl", "stop"], ["systemctl", "start"])]
    check(stops == [["systemctl", "stop", "sagga-grid-bridge"], ["systemctl", "start", "sagga-grid-bridge"]],
          "the bridge's service stopped for the prova, started at the end (%s)" % stops)
    check(dev.bridge_up_at_yes is True and dev.opens == 2 and "(di nuovo)" in log and "nessun tasto premuto" in log,
          "the question asked while the grid is still attached (no GRID LOST over it), and again when nobody "
          "answered (%s %s)" % (dev.bridge_up_at_yes, dev.opens))
    check(dev.imported and dev.boots == 2 and dev.closes == 1, "the project back in memory; a reboot a session, CLOSE (%s %s)" % (dev.boots, dev.closes))
    if not data:
        return
    for s in data["sessioni"]:
        hw = s["fm1"]
        via = {}
        for r in hw["reali_fatti"]:
            via[r[1]] = via.get(r[1], 0) + 1
        check(via.get("pagina") == 3 and via.get("diretto") == 2 and via.get("grid", 0) >= 10,
              "%s: 3 messages through the hub's pages, 2 straight (the page not added, the plan's own), the bridge's %s" % (s["nome"], via))
        fill = [r for r in hw["reali_fatti"] if r[1] == "pagina" and r[4] == "fill"]
        check(fill and fill[0][2] == [0xBD, 99, 127] and any(m[:3] == [0xBD, 99, 127] for m in dev.got),
              "%s: the cell FILL bound by the user to CC 99: that is what the page sends and the Pi notes (%s)" % (s["nome"], fill[:1]))
        check(hw["ponte"] == [] and [0xBF, 118, 127] in [r[2] for r in hw["reali_fatti"] if r[1] == "grid"],
              "%s: the bridge attached and translated every press (%s)" % (s["nome"], hw["ponte"]))
        lost, other = BT.roads(s)
        check(hw["sentiti"] and not lost and not other, "%s: every message the Pi sent was heard by the FM-1, nothing else (%s %s)" % (s["nome"], lost, other))
        bridge, _ = BT.lights(s, None)
        snaps = hw["luci"]
        check(len(snaps) == 3 and any(x["ruoli"] for x in snaps.values()) and not bridge,
              "%s: the grid's lights at each probe, as the FM-1 sent them (%s %s)" % (s["nome"], [len(x["ruoli"]) for x in snaps.values()], bridge))
        check(any("FILL" in w.upper() or "fill" in w for w in hw["proprie"]), "%s: the user's binding said (%s)" % (s["nome"], hw["proprie"]))
    check("LA MATRICE" in log and "SAGGA Live" in log and "| b001 |" in report, "the log and the report (%s)" % report[:200])


def t_interrupted():
    group("a prova that ended without putting the cells back: the next run (or Rimetti) does it; the matrix alone")
    dev = BancoFM1()
    api = FakeAPI(dev)
    with tempfile.TemporaryDirectory() as d:
        cells = os.path.join(d, "celle.json")
        saved, _ = R.fm1_cells(api)
        R.detach(api, [], lambda x: None, cells)
        check(os.path.exists(cells) and not any(SYNTH in (c[0], c[2]) for c in api.conns), "detach: the cells away, the file written")
        api.fm1_online = False
        said = []
        left = R.put_back(api, cells, said.append)
        check(left == 2 and os.path.exists(cells) and any("non e' nella matrice" in x for x in said),
              "the FM-1 not there: the cells stay to put back, the file kept (%s %s)" % (left, said))
        api.fm1_online = True
        rc = R.main(["--rimetti", "--out", d, "--celle", cells], api=api, system=FakeSystem())
        check(rc == 0 and not os.path.exists(cells) and (FM1, 0, SYNTH, 0) in api.conns and (SYNTH, 0, FM1, 0) in api.conns,
              "--rimetti: back, the file gone (%s)" % rc)
        check(T.load(os.path.join(d, "banco.json")).get("modo") == "rimetti", "banco.json says what ran")
        api.conns.discard((PAGE_CLIENT["sagga_mod"], 0, FM1, 1))
        rc = R.main(["--solo-matrice", "--out", d, "--celle", cells], api=api, system=FakeSystem())
        rep = open(os.path.join(d, [f for f in os.listdir(d) if f.startswith("RAPPORTO-BANCO-")][0])).read()
        check(rc == 1 and "manca la cella SAGGA Mod -> FM-1 porta 2" in rep and not api.deletes[2:],
              "--solo-matrice: the missing cell in the report, rc 1, nothing taken away (%s)" % rc)


def t_fm1_plan():
    group("the whole FM-1's plan (the PC explorer's sessions, no real roads) run by the Pi")
    dev = BancoFM1()
    api = FakeAPI(dev)
    plan = HX.plan(2, midi=True)
    plan["firmware"] = "0.20.3"
    rc, data, report, log, status, left = run_main(dev, api, FakeSystem(), plan=plan)
    check(rc == 0 and data and len(data["sessioni"]) == 2 and data["fatti"].get("piano") == "fm1",
          "two sessions, rc 0, the raccolta says which plan (%s %s)" % (rc, data and data.get("fatti")))
    check(data and all(not s["fm1"]["reali_fatti"] and s["fm1"]["sonde"] for s in data["sessioni"]),
          "nothing through the hub nor the bridge, every probe there")
    check("l'FM-1 completo" in log and "FM-1 completo" in report and not left, "the log and the report say it (%s)" % report[:80])


def t_old_firmware():
    group("an FM-1 older than the plan: nothing done, the cells untouched")
    dev = BancoFM1()
    dev.version = "0.20"
    api = FakeAPI(dev)
    before = set(api.conns)
    rc, data, report, log, status, left = run_main(dev, api, FakeSystem())
    check(rc == 3 and "aggiorna l'FM-1" in log and api.conns == before and not api.deletes and status.get("rc") == 3,
          "0.20: refused, rc 3, the matrix as it was (%s)" % rc)


def t_no_yes():
    group("nobody says yes: asked three times, then nothing done (the bridge never stopped, the cells untouched)")
    dev = BancoFM1(deaf=3)
    api = FakeAPI(dev)
    sysm = FakeSystem()
    before = set(api.conns)
    rc, data, report, log, status, left = run_main(dev, api, sysm)
    check(rc == 1 and dev.opens == 3 and "Niente prova" in log and api.conns == before and
          not [c for c in sysm.calls if c[:2] in (["systemctl", "stop"], ["systemctl", "start"])],
          "three questions, rc 1, the bridge and the matrix left alone (%s %s %s)" % (rc, dev.opens, sysm.calls))


def t_lost_cells():
    group("0.20.9: RaspiMIDIHub loses the FM-1's cells at each reboot (its autosave): the Pi puts them back, the pages work")
    dev = BancoFM1()
    api = LosingAPI(dev)
    before = set(api.conns)
    two = 2 * len(api.pages)                         # (a page has two cells: to the FM-1 and back)
    rc, data, report, log, status, left = run_main(dev, api, FakeSystem())
    check(rc == 0 and data and len(data["sessioni"]) == 2 and api.lost >= 2 * two, "two sessions, the cells lost at each reboot (%s %s)" % (rc, api.lost))
    check(api.conns == before and not left, "at the end the matrix as it was (%s)" % sorted(api.conns ^ before))
    for s_ in (data or {}).get("sessioni", []):
        hw = s_["fm1"]
        check(hw["celle_fm1"]["rimesse"] == two and not hw["celle_fm1"]["non_tornano"],
              "%s: the %d cells of the pages put back before the session (%s)" % (s_["nome"], two, hw["celle_fm1"]))
        via = [r for r in hw["reali_fatti"] if r[1] == "pagina"]
        check(len(via) == 3 and not hw["valori"]["sbagliati"], "%s: the pages through the hub, their values back (%s)" % (s_["nome"], hw["valori"]))
    check("RaspiMIDIHub aveva perso %d celle dell'FM-1 nel riavvio" % two in log and "VALORI" not in log and "il Pi le ha rimesse" in report,
          "said in the log and the report (%s)" % report[-300:])
    check(data and data["fatti"].get("celle_rimesse") == 3 * two, "the count in the raccolta: 2 sessions and the CLOSE (%s)" % (data or {}).get("fatti"))


def t_deaf_reboot():
    group("0.20.9: the FM-1 deaf after a reboot (the 0.20.8 banco's 4th): the USB found again, the run goes on; DIAG and the kernel in the log")
    dev = BancoFM1()
    dev.version = "0.20.9"
    dev.deaf_after = 2                               # (the second BOOT)
    api = FakeAPI(dev)
    asked = []
    orig = R.K.usb_reenumerate

    def reenum(path, sysfs, wait=None):
        asked.append(path)
        dev.deaf_now = False                         # (found again: it hears)
        return orig(path, sysfs, wait=lambda s: None, devfs=os.path.join(sysfs, "no-dev"))
    R.K.usb_reenumerate, R.FIRST_WAIT, R.MORE_WAIT = reenum, 3.0, 8.0
    kern = ("[ 812.1] usb 1-1.2: USB disconnect, device number 7\n[ 812.9] usb 1-1.2: new full-speed USB device number 8 using xhci_hcd\n"
            "[ 813.0] systemd[1]: something else\n")
    try:
        with tempfile.TemporaryDirectory() as sy:
            os.makedirs(os.path.join(sy, "1-1.2"))
            for n, v in (("product", "Felucca\n"), ("authorized", "1\n")):
                with open(os.path.join(sy, "1-1.2", n), "w") as f:
                    f.write(v)
            rc, data, report, log, status, left = run_main(dev, api, FakeSystem(kernel=kern), sysfs=sy)
    finally:
        R.K.usb_reenumerate, R.FIRST_WAIT, R.MORE_WAIT = orig, 12.0, 30.0
    check(rc == 0 and data and len(data["sessioni"]) == 2 and asked == ["1-1.2"], "the USB found again once, two sessions (%s %s)\n%s" % (rc, asked, log[-800:]))
    check("il Pi lo fa ritrovare all'USB" in log and "l'FM-1 ha risposto dopo" in log, "said in the log")
    r2 = data and data["sessioni"][1]["fm1"]["riavvio"]
    check(r2 and r2.get("usb_di_nuovo") == ["1-1.2", "authorized"] and r2.get("diag", {}).get("hellos") == 1 and
          r2.get("diag", {}).get("cfg_ms") == 350 and r2.get("kernel_prima"),
          "the second session's reboot: the USB found again, the FM-1's counters (%s)" % (r2,))
    check("kernel: [ 812.1] usb 1-1.2: USB disconnect" in log and "something else" not in log, "the kernel's USB lines in the log, only those")


def t_lost_boot():
    group("0.41.1: a BOOT (and the CLOSE) the FM-1 never took: sent again, said, no session on a machine that did not restart")
    dev = BancoFM1(lost_boots=(2,), lost_closes=(1,))
    dev.version = "0.20.9"
    api = FakeAPI(dev)
    rc, data, report, log, status, left = run_main(dev, api, FakeSystem(), plan=mini_plan(3))
    ss = (data or {}).get("sessioni", [])
    hp = [s["fm1"]["hello_prima"]["boots"] for s in ss]
    check(rc == 0 and hp == [1, 2, 3] and dev.boot_frames == 4 and dev.boots == 3,
          "three sessions, each from its own restart: the BOOT not taken went out again (%s, %d BOOTs sent, rc %s)\n%s" % (hp, dev.boot_frames, rc, log[-600:]))
    check([s["fm1"]["riavvio"].get("rimandato") for s in ss] == [None, 1, None] and "non ha preso il BOOT. Lo rimando, 1 di 3" in log,
          "said in the log and in the session's record (%s)" % [s["fm1"]["riavvio"].get("rimandato") for s in ss])
    check(dev.close_frames == 2 and dev.closes == 1 and not dev.booted and dev.imported and "non ha preso il CLOSE" in log and "ancora nel test" not in log,
          "the CLOSE not taken: again, the FM-1 out of the test and the project back in memory (%d CLOSEs)" % dev.close_frames)
    check(not left and all(len(s["fm1"]["sonde"]) == 3 for s in ss), "the cells back, every probe of every session")
    # one that never takes it: the prova stops there (it was: the next session ran on the machine as the one before left it)
    dev = BancoFM1(lost_boots=range(2, 12))
    dev.version = "0.20.9"
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), FakeSystem(), plan=mini_plan(3))
    check(rc == 1 and data and len(data["sessioni"]) == 1 and dev.boot_frames == 2 + R.X.AGAIN and "L'FM-1 non riparte (non prende il BOOT, mandato 4 volte): fermo qui." in log,
          "an FM-1 that never restarts: %d more BOOTs, then the prova ends and says why (rc %s, %d BOOTs, %s sessions)" % (
              R.X.AGAIN, rc, dev.boot_frames, len((data or {}).get("sessioni", []))))
    check(dev.closes == 1 and not dev.booted and dev.imported and not left, "... the FM-1 put back, the cells too")


def t_conti():
    group("0.23.1: the session's account - what the FM-1 says it sent against what the Pi heard: equal, nothing said; two note-offs lost on the way: said, and where")
    dev = CountFM1()
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), FakeSystem(kernel="[ 55.0] usb 1-1.2: reset full-speed USB device number 9\n[ 55.1] systemd[1]: x\n"))
    c = [x["fm1"].get("conti") for x in (data or {}).get("sessioni", [])]
    check(rc == 0 and len(c) == 2 and all(c) and dev.quiets == 2, "two sessions, each with its account, QUIET asked twice (%s %s)\n%s" % (rc, dev.quiets, log[-600:]))
    if len(c) == 2 and all(c):
        check(all(x["fermo"] == [True, True] and x["quiet"] == 1 for x in c), "the ports stood still at both ends (%s)" % [x["fermo"] for x in c])
        check(all(x["fm1"] == x["pi"] and x["fm1"]["p1"]["on"] > 0 and x["fm1"]["p1"]["off"] > 0 and x["fm1"]["p2"]["bytes"] > 1000 for x in c),
              "sent and heard are the same numbers, port by port and kind by kind: the notes, the lights, the bytes of the SysEx (%s)" % [(x["fm1"], x["pi"]) for x in c if x["fm1"] != x["pi"]][:1])
        check(all(x["usb"]["tx_ev"] == sum(x["fm1"][p][k] for p in ("p1", "p2") for k in T.OUT_KINDS[:5]) for x in c) and all(x["alsa"] is None for x in c),
              "the ring's account goes with them; no driver counts on this computer (%s)" % (c[0]["usb"],))
        check("CONTI" not in log and all(R.X.counts_verdict(x) == [] for x in c), "nothing to say in the log")
    k = [x["fm1"].get("kernel") for x in (data or {}).get("sessioni", [])]
    check(k and k[0] == ["[ 55.0] usb 1-1.2: reset full-speed USB device number 9"], "the kernel's USB lines of each session kept with it (%s)" % k[:1])
    # two note-offs of port 1 counted by the FM-1 and never arrived
    dev = CountFM1(eat={(0, "off"): 2})
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), FakeSystem())
    c = [x["fm1"].get("conti") for x in (data or {}).get("sessioni", [])]
    lost = [x["fm1"]["p1"]["off"] - x["pi"]["p1"]["off"] for x in c if x]
    check(rc == 0 and sum(lost) == 2 and lost[0] in (1, 2), "the account shows them: %s note-offs of port 1 sent and not heard" % lost)
    v = R.X.counts_verdict(c[0]) if c and c[0] else []
    check(v and "porta 1: l'FM-1 ha mandato %d note-off che il programma non ha sentito" % lost[0] in v[0] and "persi dopo l'FM-1" in v[-1],
          "the verdict: which, how many, and that the FM-1 had put them in its USB packets (%s)" % v)
    check("CONTI: porta 1: l'FM-1 ha mandato" in log and "b001" in log, "said in the log, on the session's line (%s)" % [ln for ln in log.splitlines() if "CONTI" in ln][:1])
    # an FM-1 before 0.23.1: no account, no QUIET sent, everything else as before
    dev = BancoFM1()
    dev.version = "0.23"
    seen = []
    orig = dev.rx
    dev.rx = lambda data: (seen.append(list(data)[5]) if list(data)[:5] == T.HEAD + [T.SX_TST] else None, orig(data))[1]
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), FakeSystem())
    check(rc == 0 and data and all("conti" not in x["fm1"] for x in data["sessioni"]) and T.QUIET not in seen and "CONTI" not in log,
          "an FM-1 0.23: no account asked (%s)" % sorted(set(seen)))


def t_lost_fm1():
    group("0.20.9: the FM-1 does not come back: the project of before the prova into the hub's library, what to do said")
    dev = BancoFM1()
    dev.deaf_after = 2
    api = FakeAPI(dev)
    R.FIRST_WAIT, R.MORE_WAIT = 2.0, 2.0
    lib = []
    try:
        rc, data, report, log, status, left = run_main(dev, api, FakeSystem(kernel="[ 9.0] usb 1-1.2: device descriptor read/64, error -71\n"), library=lib)
    finally:
        R.FIRST_WAIT, R.MORE_WAIT = 12.0, 30.0
    check(rc == 1 and "non torna nel test" in log and "kernel: [ 9.0] usb 1-1.2: device descriptor" in log,
          "stopped, the kernel's lines said (%s)" % rc)
    check(len(lib) == 1 and lib[0][0].startswith("prima-del-banco-") and lib[0][1] == dev.project,
          "the project of before the prova in the library (%s)" % [n for n, _ in lib])
    check("nella libreria del hub: prima-del-banco-" in log and "Manda all'FM-1" in log and not dev.imported, "said how to put it back")
    check(api.conns >= {(PAGE_CLIENT["sagga_remote"], 0, FM1, 1)} and not left, "the synths' cells back all the same (%s)" % left)


def bridge_calls(sysm):
    return [c[1:] for c in sysm.calls if c[0] == "systemctl" and c[1] in ("stop", "kill", "start")]


def t_bridge_stop():
    group("0.32.2: a bridge that does not end when the banco stops it (the Pi, 0.32.1: a Python error, the grid dark until a restart)")
    BR = "sagga-grid-bridge"
    dev = BancoFM1()
    api = FakeAPI(dev)
    before = set(api.conns)
    sysm = FakeSystem(stop="hangs")
    rc, data, report, log, status, left = run_main(dev, api, sysm)
    check(rc == 0 and data and len(data["sessioni"]) == 2 and "ERRORE del programma" not in log and "Traceback" not in log,
          "systemctl stop does not come back: no error of the program's, the prova is made (rc %s)\n%s" % (rc, log[-600:] if rc else ""))
    check(bridge_calls(sysm) == [["stop", BR], ["kill", "-s", "KILL", BR], ["start", BR]] and sysm.bridge == "active"
          and "non si ferma da solo (TimeoutExpired): lo chiudo io" in log and "il bridge del grid riparte" in log,
          "... the bridge ended by the kernel, said, and started again at the end (%s, now %s)" % (bridge_calls(sysm), sysm.bridge))
    check(api.conns == before and not left and status.get("rc") == 0, "... the cells back, banco.json with its rc (%s)" % status.get("rc"))
    said = []
    quick = FakeSystem(stop="deaf")                            # the stop comes back, the bridge is still there
    check(R.bridge_stop(quick, said.append, wait=lambda s: None) is True and bridge_calls(quick) == [["stop", BR], ["kill", "-s", "KILL", BR]],
          "a stop that comes back with the bridge still there: ended by the kernel too (%s)" % bridge_calls(quick))
    never = FakeSystem(stop="deaf", kill="deaf")
    check(R.bridge_stop(never, said.append, wait=lambda s: None) is False and bridge_calls(never).count(["kill", "-s", "KILL", BR]) == 2,
          "one that nothing ends: said so (False), after trying twice (%s)" % bridge_calls(never))

    def no_systemctl(cmd):
        raise OSError("no systemctl here")
    check(R.bridge_stop(no_systemctl, said.append, wait=lambda s: None) is True and R.service_is(no_systemctl) == "?",
          "systemctl cannot be asked at all: as before 0.32.2, the prova goes on")
    dev = BancoFM1()
    api = FakeAPI(dev)
    before = set(api.conns)
    sysm = FakeSystem(stop="deaf", kill="deaf")
    rc, data, report, log, status, left = run_main(dev, api, sysm, wait=lambda s: time.sleep(min(s, 0.02)))
    check(rc == 1 and "Il bridge del grid non si ferma (active): niente prova" in log and not (data or {}).get("sessioni") and dev.boots == 0
          and api.conns == before and bridge_calls(sysm)[-1] == ["start", BR] and "ERRORE del programma" not in log,
          "... in a prova: nothing done to the FM-1 or the matrix, rc 1, the start asked all the same (%s %s)" % (rc, bridge_calls(sysm)))
    dev = BancoFM1()
    sysm = FakeSystem(start="fails")
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), sysm)
    check(rc == 0 and status.get("rc") == 0 and "il bridge del grid NON riparte (TimeoutExpired" in log and "ERRORE del programma" not in log
          and "ATTENZIONE: il bridge del grid non e' ripartito (inactive)" in log and "Controlla la matrice" in log,
          "the start at the end fails: said, with what to press; the prova's result and banco.json are whole (rc %s %s)" % (rc, status.get("rc")))
    group("0.32.2: a bridge that should be running and is not is started again (the page only said it was failed)")
    sysm = FakeSystem(bridge="failed")
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), sysm, args=("--solo-matrice",))
    check(bridge_calls(sysm) == [["start", BR]] and sysm.bridge == "active" and "Il bridge del grid era fermo (failed): l'ho fatto ripartire" in log
          and "e' failed" not in log and "era fermo (failed)" in report,
          "Controlla la matrice with the bridge failed: started, said in the log and in the report, no warning left (%s)" % bridge_calls(sysm))
    sysm = FakeSystem(bridge="inactive")
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), sysm, args=("--solo-matrice",))
    check(bridge_calls(sysm) == [["start", BR]] and "era fermo (inactive): l'ho fatto ripartire" in log,
          "... stopped while its service is enabled (a prova cut before its end): started (%s)" % bridge_calls(sysm))
    sysm = FakeSystem(bridge="inactive", enabled="disabled")
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), sysm, args=("--solo-matrice",))
    check(not bridge_calls(sysm) and "DA GUARDARE: il servizio sagga-grid-bridge e' inactive" in log and "era fermo" not in log,
          "... stopped and not enabled (somebody does not want it): left alone, said as before (%s)" % bridge_calls(sysm))
    sysm = FakeSystem(bridge="failed", start="deaf")
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), sysm, args=("--solo-matrice",))
    check("era fermo (failed) e non riparte (ora e' failed): riavvia il Pi" in log and "il servizio sagga-grid-bridge e' failed" in log,
          "... one that does not start: said, with what is left to do")
    sysm = FakeSystem()
    rc, data, report, log, status, left = run_main(None, FakeAPI(None), sysm, args=("--solo-matrice",))
    check(not bridge_calls(sysm) and "era fermo" not in log, "a bridge that runs: nothing done")
    dev = BancoFM1()
    sysm = FakeSystem(bridge="failed")
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), sysm)
    check(rc == 0 and bridge_calls(sysm) == [["start", BR], ["stop", BR], ["start", BR]] and sysm.bridge == "active",
          "a prova that finds it failed: started, then stopped for the prova and started at the end as always (%s)" % bridge_calls(sysm))
    with tempfile.TemporaryDirectory() as d:                   # --rimetti touches nothing of the bridge's
        cells = os.path.join(d, "celle.json")
        sysm = FakeSystem(bridge="failed")
        R.main(["--rimetti", "--out", d, "--celle", cells], api=FakeAPI(None), system=sysm)
        check(not bridge_calls(sysm), "--rimetti: the cells only (%s)" % bridge_calls(sysm))


def t_backup_not_library():
    group("0.32.2: the copy of the project the banco takes is its own - the bridge is told before the FM-1 is asked")
    dev = BancoFM1()
    left_there = []
    rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), FakeSystem(), control=left_there)
    check(rc == 0 and dev.told_at_export == [[B.ELSEWHERE]],
          "when the FM-1 is asked for its project the word is already in the bridge's folder (%s)" % dev.told_at_export)
    check(B.ELSEWHERE not in left_there, "... and it is not left there after the prova (a bridge that did not hear the project): %s" % left_there)
    # the bridge's side of it, with the banco's own word: the same project heard by a bridge that runs
    with tempfile.TemporaryDirectory() as d:
        ctl, lib_dir = os.path.join(d, "control"), os.path.join(d, "lib")
        os.makedirs(lib_dir)
        to_fm1, said = [], []
        lib = B.Library(lib_dir, to_fm1.append, log=said.append)
        lib.elsewhere = B.Control(lib, folder=ctl, log=said.append).export_elsewhere
        frames = B.dump_frames(B.PROJECT_MAGIC + bytes(range(200)) * 30)        # (a project in several pieces)
        B.export_elsewhere_mark(ctl)                           # (what the banco does, a line before its EXPORT)
        for f in frames:
            lib.fm1_sysex(f, 1.0)
        check(not os.listdir(lib_dir) and not to_fm1 and any("another program" in x for x in said),
              "the bridge hears that project: no file in the library, and no SAVED ON THE PI to cover the question (%s %s)" % (os.listdir(lib_dir), to_fm1))
        for f in frames:
            lib.fm1_sysex(f, 2.0)
        check(len(os.listdir(lib_dir)) == 1 and to_fm1 and to_fm1[-1][:6] == B.SX_HEAD + [B.SX_LIB_ANSWER, 0],
              "... once: the next project the FM-1 gives by itself (EXPORT on its keys) is the library's, as always (%s)" % os.listdir(lib_dir))


def t_foglio():
    group("0.46.2: the rows of the sheet in a round - a session's project imported before GO, its rows judged at once (the log, "
          "the report, the collection), a project the plan lacks, the regista with the pilot and the garden inside the banco")
    import base64
    import glob
    img = bytes(range(256)) * 9                              # (a "project": the fake keeps what is imported)
    plan = mini_plan(5)
    plan["progetti"] = {"set": base64.b64encode(img).decode()}
    s1, s2, s3, s4, s5 = plan["sessioni"]
    play = ["campo", {"sonda": 0, "campo": "play", "v": 1}]
    s1["progetto"] = "set"
    s1["righe"] = [{"id": "9.1/1", "testo": "a row the fake FM-1 does", "controlli": [play, ["campo", {"sonda": 3, "chi": "T1", "campo": "step", "v": 3}]]},
                   {"id": "9.1/2", "testo": "a row it does not", "controlli": [["msg", {"sonda": 3, "ha": "SAVED"}]], "orecchio": "it is heard"}]
    s2["progetto"] = "altro"                                 # (not in the plan: the session is not played)
    s2["righe"] = [{"id": "9.1/3", "testo": "a row never played", "controlli": [play]}]
    s3["regia"] = {"pilota": True, "giardino": True, "clima": {"acqua": 0}}
    s3["reali"] = s3["reali"] + [["regia", 1150, "chiedi", {"cmd": "clima", "vento": 0.5}], ["regia", 1700, "riavvia", None]]
    s3["righe"] = [{"id": "9.1/4", "testo": "the pilot on the page, off; the garden there", "controlli": [
                        ["regia", {"sonda": 0, "chi": "pilota", "campo": "on", "v": False}],
                        ["regia", {"sonda": 4, "chi": "giardino", "campo": "clima.vento", "v": 0.5}],
                        ["detto", {"chi": "pagina", "ha": "riavvia"}]]},
                   {"id": "9.1/5", "testo": "a row that wants the regia said wrong", "controlli": [["regia", {"sonda": 0, "chi": "pilota", "campo": "on", "v": True}]]}]
    s4["righe"] = [{"id": "9.1/6", "testo": "a row about a regia the session has not", "controlli": [["detto", {"ha": "x"}]]}]
    # a mistake of the regia's own (the page asks for a climate that is no number): that session's regia stands still,
    # the session and the round go on
    s5["regia"] = {"pilota": True}
    s5["reali"] = s5["reali"] + [["regia", 1150, "chiedi", {"cmd": "clima", "acqua": "non un numero"}], ["regia", 1300, "riavvia", None]]
    s5["righe"] = [{"id": "9.1/7", "testo": "seen before the regia stopped", "controlli": [["regia", {"sonda": 0, "chi": "pilota", "campo": "on", "v": False}]]}]
    dev = BancoFM1()
    api, sysm = FakeAPI(dev), FakeSystem()
    dev.sysm = sysm
    tmp = tempfile.gettempdir()
    before = set(glob.glob(os.path.join(tmp, "sagga-regia-*")))
    workers = lambda: subprocess.run(["pgrep", "-f", "sagga_giardino.py --worker"], capture_output=True, text=True).stdout.split()   # noqa: E731
    w0 = set(workers())
    rc, data, report, log, status, left = run_main(dev, api, sysm, plan=plan)
    check(data is not None and len(data["sessioni"]) == 5, "five sessions in the collection (%s)\n%s" % (rc, log[-1800:]))
    if not data:
        return
    by = {s["nome"]: s["fm1"] for s in data["sessioni"]}
    r1, r2, r3, r4 = (by["b%03d" % k] for k in (1, 2, 3, 4))
    check(b"".join(dev.imported).startswith(img) and data.get("progetti") == plan["progetti"],
          "the session's project went into the FM-1 before its GO; the plan's projects in the collection (%d bytes)" % len(b"".join(dev.imported)))
    e1 = {r["id"]: r["esito"] for r in r1.get("righe", [])}
    check(e1 == {"9.1/1": "a posto", "9.1/2": "NON a posto"}, "the first session's rows: one a posto, one not (%s)" % e1)
    check(r2.get("errore") and "altro" in r2["errore"] and not r2["sonde"] and [r["esito"] for r in r2.get("righe", [])] == ["non fatta"],
          "a project the plan has not: the session is not played, its row is 'non fatta' and the reason is said (%s)" % (r2.get("errore"),))
    check(len(r3["sonde"]) == 3 and r4.get("done") and len(r4["sonde"]) == 3, "... and the round goes on: the next sessions whole")
    rg = r3.get("regia") or {}
    st = rg.get("stati") or {}
    check(rg.get("parte") and not rg.get("errore") and sorted(st) == ["0", "3", "4"] and rg.get("mandati", 0) > 0,
          "the regia started with the session, its state at each probe, its frames sent to the FM-1 (%s %s %s)" % (rg.get("errore"), sorted(st), rg.get("mandati")))
    check(all(isinstance(x.get("pilota"), dict) and isinstance(x.get("giardino"), dict) and x.get("led") for x in st.values()),
          "... the pilot's and the garden's own status in it, the row's lights")
    e3 = {r["id"]: r["esito"] for r in r3.get("righe", [])}
    check(e3 == {"9.1/4": "a posto", "9.1/5": "NON a posto"}, "the rows that read the regia: what the page was asked is there, a wrong one is said (%s %s)" % (
        e3, [r["visto"] for r in r3.get("righe", [])]))
    said = [d[2] for d in rg.get("detti", []) if d[1] == "pagina"]
    check(len(said) == 2 and "chiedi" in said[0] and "riavvia" in said[1], "what the page was asked, in the regia's words (%s)" % said)
    check("regia" not in r1 and "regia" not in r4 and [r["esito"] for r in r4.get("righe", [])] == ["non fatta"],
          "a session without the regia has none; a row that asks for it there: 'non fatta' (%s)" % [r.get("visto") for r in r4.get("righe", [])])
    now = set(glob.glob(os.path.join(tmp, "sagga-regia-*"))) - before
    time.sleep(0.5)
    check(not now and not (set(workers()) - w0), "the regia's folder thrown away, the garden's worker ended (%s %s)" % (sorted(now)[:1], sorted(set(workers()) - w0)))
    r5 = by["b005"]
    g5 = r5.get("regia") or {}
    said5 = [d[2] for d in g5.get("detti", [])]
    check("ValueError" in (g5.get("errore") or "") and "pagina: chiedi" in g5["errore"] and len(r5["sonde"]) == 3 and r5.get("done")
          and [r["esito"] for r in r5.get("righe", [])] == ["a posto"] and any("ERRORE, la regia si ferma" in x for x in said5)
          and sum(1 for x in said5 if x.startswith("riavvia")) == 1 and g5.get("parte") is True,
          "a mistake of the regia's own: said, the regia stands still (what the page asks after it is noted, not done), the session "
          "ends whole and its row is judged (%s %s)" % (g5.get("errore"), said5[-3:]))
    check("LE RIGHE DEL FOGLIO: 3 a posto, 2 NON a posto, 2 non fatte" in log and "riga 9.1/2" in log and "it is heard" not in log,
          "the log: every row as its session ends, the count at the end (%s)" % [ln for ln in log.splitlines() if "RIGHE" in ln or "riga 9" in ln][:8])
    check("9.1/1" in report and "9.1/5" in report and "NON a posto" in report and "non fatta" in report and "it is heard" in report,
          "the report: the rows one by one, with what stays to the ear")
    check(any("RIGHE:" in ln and "b001" in ln for ln in log.splitlines()) and rc == 0, "a row not a posto is said on its session's line; the round itself ends well (%s)" % rc)


def t0464_presi():
    group("0.46.4: what the FM-1 TOOK of what the Pi sent it (it holds one SysEx frame at a time) is in the session's account and "
          "said; the banco's own frames leave apart; Python collects no garbage while a session runs, and a guard writes down "
          "the moments the program itself stands still; a cell the plan's own tablet set is not one that does not follow")
    import gc
    import types
    # the account: an FM-1 that did not take two frames in each session
    dev = CountFM1()
    orig = dev.rx

    def rx(data):
        m = list(data)
        if m[:5] == T.HEAD + [T.SX_TST] and len(m) > 5 and m[5] == T.GO:
            dev.missed = getattr(dev, "missed", 0) + 2
        return orig(data)
    dev.rx = rx
    seen, real = [], R._run_session
    R._run_session = lambda *a, **k: (seen.append(gc.isenabled()), real(*a, **k))[1]
    try:
        rc, data, report, log, status, left = run_main(dev, FakeAPI(dev), FakeSystem())
    finally:
        R._run_session = real
    c = [x["fm1"].get("conti") for x in (data or {}).get("sessioni", [])]
    check(rc == 0 and len(c) == 2 and all(x and x["usb"].get("sx_missed") == 2 for x in c),
          "two frames not taken in each session: the account says so, session by session (%s)" % [x and x["usb"].get("sx_missed") for x in c])
    check(sum(1 for ln in log.splitlines() if "PRESI: l'FM-1 non ha preso 2 messaggi del Pi" in ln) == 2 and "non ha preso 2 messaggi SysEx" in log
          and "PRESI" in report, "... said on the session's line, in the log's notes and in the report (%s)" % [ln for ln in log.splitlines() if "PRESI" in ln][:1])
    check(all(x["fm1"].get("fermate") == [] or isinstance(x["fm1"].get("fermate"), list) for x in data["sessioni"]),
          "every session keeps the moments this program stood still (here: a list, none or a few)")
    check(seen == [False, False] and gc.isenabled(), "while a session runs Python collects no garbage (%s); after it, it does again" % seen)
    made = not os.path.exists(BT.E.BIN)                  # (the comparison plays the session again in the simulator)
    if made:
        BT.E.build()
    try:
        found = BT.compare(dict(data["sessioni"][0]))[0] if data else []
        check(any(r == "PRESI" and lv == "DA GUARDARE" and "non ha preso 2 messaggi" in w for r, lv, w in found), "the comparison: PRESI, to look at (%s)" % [x for x in found if x[0] == "PRESI"])
        one = dict(data["sessioni"][0], fm1=dict(data["sessioni"][0]["fm1"], fermate=[[1200.0, 124.0], [5000.5, 31.0]], regia={"persi": 1, "di_nuovo": 3}))
        found = BT.compare(one)[0]
        check(any(r == "PROVA" and lv == "VISTO" and "2 volte" in w and "124 ms" in w for r, lv, w in found), "... the program's own stops: PROVA, seen (%s)" % [x for x in found if x[0] == "PROVA"])
    finally:
        if made and os.path.exists(BT.E.BIN):
            os.remove(BT.E.BIN)
    check("PRESI" in BT.REGOLE and "PROVA" in BT.REGOLE, "the two families are in the report's list")
    # the banco's own frames, apart
    class Port:
        def __init__(self): self.out = []
        def send(self, data): self.out.append((time.perf_counter(), bytes(data)))
    pt = Port()
    R.frames_apart(pt, gap=0.02)
    R.frames_apart(pt, gap=0.02)                        # (asked twice: done once)
    t0 = time.perf_counter()
    pt.send(b"\xF0\x7D\x01\xF7"); pt.send(bytes([0xB0, 1, 2])); pt.send(b"\xF0\x7D\x02\xF7"); pt.send(b"\xF0\x7D\x03\xF7")
    ts = [t for t, d in pt.out]
    check([d[:1] for t, d in pt.out] == [b"\xF0", b"\xB0", b"\xF0", b"\xF0"] and ts[1] - ts[0] < 0.01 and ts[2] - ts[0] >= 0.0195 and ts[3] - ts[2] >= 0.0195
          and ts[3] - t0 < 0.2, "two SysEx frames to the FM-1 leave 20 ms apart here (3 on the Pi); a CC between them is not held (%s)"
          % [round((t - t0) * 1000) for t in ts])
    # the guard: this program held up (a call that keeps the interpreter), written down with its moment
    g = R.Guardia()
    t0 = time.perf_counter()
    g.start(t0)
    time.sleep(0.05)
    n = 2000000
    while True:
        t = time.perf_counter()
        sum(range(n))                                   # (one call in C: nothing else of this program runs meanwhile)
        if time.perf_counter() - t >= 0.12 or n > 1 << 33:
            break
        n *= 2
        time.sleep(0.03)
    time.sleep(0.05)
    f = g.stop()
    check(f and max(d for _, d in f) >= 100 and all(len(x) == 2 and x[0] >= 0 for x in f), "the guard: a stop of 120 ms or more is written down, with where it began (%s)" % f[-2:])
    was = R.time
    R.time = types.SimpleNamespace(perf_counter=lambda: 0.0, sleep=lambda s: None)
    try:
        g2 = R.Guardia()
        g2.start(0.0)
        check(g2.th is None and g2.stop() == [], "in front of the simulator (the time is the machine's, not the wall's) the guard does not run")
    finally:
        R.time = was
    # the test's own frames while a regista plays: in its turn (one frame out at a time, whoever's it is)
    with tempfile.TemporaryDirectory() as d:
        got = []
        rg = R.Regia(lambda m: got.append(bytes(m)), {}, d)
        ev = bytes(T.again(3))
        check(rg.proprio(ev) is False and not got, "Regia.proprio: no regista yet - not taken, the caller sends it")
        rg.start()
        n0 = len(got)
        rg.regista.mossa(B.MV_FILL)
        rg.regista.mossa(B.MV_SEZIONE, 4)
        check(rg.proprio(ev) is True and len(got) == n0 + 1 and rg.propri == [ev], "a move of the regista's is out: the test's frame is taken and waits its turn (%d)" % (len(got) - n0))
        rg.sysex(B.SX_HEAD + [B.SX_ESITO, B.MV_FILL, 0, 0, 0xF7])
        check(got[n0 + 1:] == [ev] and rg.propri == [] and rg.mandati == 1, "... the move answered: the test's frame goes before the regista's next; "
              "it is not counted among the regia's frames (%s %s)" % ([x[4] for x in got[n0:]], rg.mandati))
        rg.tick()
        time.sleep(B.ONE_GAP_S + 0.01)
        rg.tick()
        check([x[4] for x in got[n0:]] == [B.SX_MOSSA, T.SX_TST, B.SX_MOSSA] and rg.mandati == 2, "... and the regista's next move a moment after it (%s)" % [x[4] for x in got[n0:]])
        # the bridge started again while a frame of the test's waited: it goes out all the same
        check(rg.proprio(ev) is True and rg.propri == [ev] and len(got) == n0 + 3, "(the second move is out: the test's frame waits)")
        rg.fai("riavvia")
        rg.tick()
        check(got.count(ev) == 2 and rg.propri == [], "the bridge started again (a new regista, a new turn): the frame that waited in the old one goes out at the next tick")
        # a regia that stands still gives no turn
        rg._rotta("test", ValueError("x"))
        check(rg.proprio(ev) is False, "a regia that stands still: the caller sends the frame itself")
        rg.stop()
        rg2 = R.Regia(lambda m: got.append(bytes(m)), {"insieme": True}, d)
        rg2.start()
        check(rg2.proprio(ev) is False, "\"insieme\" (a row's without: the frames as until 0.46.3): no turn")
        rg2.stop()
    # a cell the PLAN'S OWN tablet set (an event of the test, inside the FM-1) after the FM-1's last word on it
    class VAPI:
        def get(self, path):
            return {"params": {"rate": 40}, "params_schema": schema_of("sagga_mod")}
    sess = {"eventi": [[100, T.PROBE, 0, 0], [5000] + [T.MIDI] + list(T.midi_ev(0xBC, 94, 40)), [5100] + [T.MIDI] + list(T.midi_ev(0x9C, 100, 127)),
                       [5200] + [T.MIDI] + list(T.midi_ev(0xBC, 95, 1, T.PORT1))]}
    rec = {"go_ms": 2000, "presi": {"0": [2100, 0], "1": [7003, 0], "2": [7100, 0], "3": [7200, 0]}}
    plan = R.plan_set_last(sess, rec)
    check(plan == {("cc", 12, 94): 5003, ("note", 12, 100): 5100}, "plan_set_last: the plan's own messages on the control port, when the FM-1 took them (%s)" % plan)
    fb, when = {("cc", 12, 94): 7}, {("cc", 12, 94): 1866.0}
    wrong, n, later = R.values_back(VAPI(), {"sagga_mod": "mod"}, fb, when, {}, plan)
    check(not wrong and [w[1] for w in later] == ["rate"], "values_back: the FM-1 said 7 at its hello, the plan's tablet then set 40 and the page has 40: not compared (%s %s)" % (wrong, later))
    wrong, n, later = R.values_back(VAPI(), {"sagga_mod": "mod"}, fb, {("cc", 12, 94): 6000.0}, {}, plan)
    check([w[1] for w in wrong] == ["rate"] and not later, "... the FM-1 spoke again after it (7, and the page has 40): compared, and wrong (%s)" % wrong)
    wrong, n, later = R.values_back(VAPI(), {"sagga_mod": "mod"}, fb, when, {})
    check([w[1] for w in wrong] == ["rate"], "... and without the plan's events, as before 0.46.4: called wrong")


def main():
    only = os.environ.get("SAGGA_ONLY")                      # (0.32.2: a few of them by name, as the simulator's tests)
    for t in (t_units, t_audit, t_prova, t_interrupted, t_fm1_plan, t_old_firmware, t_no_yes, t_lost_cells, t_deaf_reboot, t_lost_boot, t_conti, t_lost_fm1,
              t_bridge_stop, t_backup_not_library, t_foglio, t0464_presi):
        if only and not any(o and o in t.__name__ for o in only.split(",")):
            continue
        try:
            t()
        except Exception as e:
            import traceback
            traceback.print_exc()
            FAILS.append("%s raised %r" % (t.__name__, e))
    print("sagga banco: %d checks, %d failures" % (CHECKS[0], len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    rc = main()
    sys.stdout.flush()
    os._exit(rc)
