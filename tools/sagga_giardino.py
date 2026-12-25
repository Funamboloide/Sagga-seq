#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.44: THE GARDEN (il giardino) - the humus of the set. (0.45: its manners and the life of a voice.)

What ends in the set feeds what is born in it. Every pattern that sounded and then ended - another took its place, its
track went silent, a hand wrote over it - is a SEED of the humus, exactly as it was. On the tracks you give it the
garden lets a new pattern be born from those seeds and from what the track plays, the SAGGA way: a PROPOSAL in a free
pattern of the track (never over what you wrote), brought in by the journey's own queue at the phrase's boundary - in
the trail, under BACK, in SAVE THE SET. Nothing comes from outside: everything the garden grows is yours.
(0.43's garden grew HUMUS's own species and wrote them over the pattern that played: see the notes of 0.44.)

The mind is giardino/giardino.py, the seeds and how one is born giardino/semi.py: see there. This file is the rest:

  * the WORKER: the garden runs in a process of its own (python3 sagga_giardino.py --worker --folder F), on another
    core of the Pi 4 and nice 5, so that the bridge's timing never waits for it. It reads what the FM-1 says as JSON
    lines on stdin and writes what it wants done as JSON lines on stdout; it keeps the humus in F/humus.json.gz (when
    the music stops, every ten minutes while it plays, at the end; 0.46.1: and within two seconds of a change while
    nothing plays). 0.46.1: and what the garden is doing - its tracks,
    its rules - in a small file that lives as long as the Pi is on (--state, /run/sagga-giardino.json): a worker that
    starts within a quarter of an hour of the last one takes it up again, so a restart of the bridge (the page's
    "Riavvia il grid", a Launchpad's cable) does not take the tracks away from the garden.
  * the SEAT: the bridge's side (sagga_grid_bridge.py). It joins the regista on row 2 of the AUTO view (the pilot
    has row 1), hands the worker every STATO, TRACCE, TOCCATA, tap and answer, and does what the worker asks with the
    regista's protocol 3 (the FM-1 of 0.44): LEGGI a pattern, sow one (SysEx 33 with P 126 / 127), a MOSSA into the
    journey's queue, its LEDs; 0.45, protocol 4: RIPOSO and PROPONI (two MOVES more), VIGORE (SysEx 5B); 0.46, protocol
    5: a sowing says how many phrases of the trail stay whole (P 64..125). A worker that ends or hangs never stops the
    bridge: the garden is off, the page says so.
    The hub's page asks for things through CONTROL_DIR/giardino-cmd.json.

The garden is off unless giardino.txt with the projects says "acceso" (the hub's page: IL GIARDINO). Its settings, if
any, are giardino.json there: the climate - "acqua" (how long a voice lives), "vento" (how much a child is moved),
"incrocio" (how often it has two parents), 0.45: "innesto" (seeds of another track that does the same job), "riposo"
(how long the voices rest), "respiro" (how small they are born), 0.46: "memoria" (how much of the journey stays whole
when a full track is written again: the last 0-64 phrases; 1: all of it - nothing that played is ever written over):
the hub's page plays these while the garden runs -, "insieme", "fine_frasi", "minimo_battute", "semi", and "ricicla"
(for an FM-1 before 0.46, which has no memory to keep: 1 - on a track with no free pattern left the garden writes over
the oldest of its own, and the trail's older phrases find the newer pattern there; 0, the usual: never).
"""
from __future__ import annotations

import base64
import gzip
import json
import os
import queue
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GARDEN_FILE = "giardino.txt"                     # on / off, with the projects (the hub's page writes it)
SETTINGS_FILE = "giardino.json"                  # the garden's settings (optional)
HUMUS_FILE = "humus.json.gz"                     # the humus of the set (and, of the sets before, what was kept)
CMD_FILE = "giardino-cmd.json"                   # the hub's page asks (in CONTROL_DIR)
SAVE_EVERY_S = 600.0                             # the humus written while the music plays, at most this often
STOPPED_SAVE_S = 2.0                             # 0.46.1: ... and while nothing plays: what changed is written when two seconds
                                                 # go by with nothing said, or this long after the last writing
ROW = 1                                          # the AUTO view's row 2
FINE_PAD = 15                                    # ... its pad 16: OUTRO (giardino.R_FINE)
OUTBOX_MAX = 400                                 # lines for the worker that may wait (a worker that does not read)
MIN_PROTOCOL = 3                                 # the regista's protocol the garden needs (the FM-1 of 0.44: STATO's version)
STATE_FILE = "/run/sagga-giardino.json"          # 0.46.1: what the garden is doing, for a restart of the bridge (the bridge names it)
STATE_FRESH_S = 900.0                            # ... a state older than this is not taken up again (as the pilot's)
STATE_EVERY_S = 30.0                             # ... written when it changes, and this often while nothing does (it says "alive")


# --------------------------------------------------------------------------------------------- the worker
def read_humus(path):
    """the humus the card keeps (None if there is none, or a file that cannot be read)"""
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else None
    except (OSError, ValueError, EOFError):
        return None


def humus_bytes(d):
    return gzip.compress(json.dumps(d, separators=(",", ":")).encode("utf-8"), 6)


def read_settings(path):
    """giardino.json: (a dict or None, what is wrong with it or None)"""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except FileNotFoundError:
        return None, None
    except (OSError, ValueError) as e:
        return None, "%s: %s" % (type(e).__name__, e)
    return (d, None) if isinstance(d, dict) else (None, "it is not a list of settings")


def read_state(path, wall):
    """0.46.1: what the last worker left of the garden's doing (Giardino.vivo), if it is fresh: a dict, or None"""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        return None
    try:
        if not isinstance(d, dict) or not (0.0 <= wall - float(d.get("t", 0.0)) < STATE_FRESH_S):
            return None
    except (TypeError, ValueError):
        return None
    return d.get("vivo") if isinstance(d.get("vivo"), dict) else None


def write_state(path, vivo, wall):
    """... written whole, then put in its place (a reader never finds half a file)"""
    try:
        with open(path + ".part", "w", encoding="utf-8") as f:
            f.write(json.dumps({"t": wall, "vivo": vivo}, separators=(",", ":")))
        os.replace(path + ".part", path)
        return True
    except OSError:
        return False


def forget_state(path):
    """0.46.1: the garden is turned off (the bridge starts without it): what it was doing is not kept for the next one"""
    try:
        os.remove(path)
    except OSError:
        pass


def _boot_writer(folder):
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import sagga_grid_bridge as B
    return B.BootWriter(folder)


def _mind():
    d = os.path.join(HERE, "giardino")
    if d not in sys.path:
        sys.path.insert(0, d)
    import giardino
    return giardino


def to_line(f):
    """what the mind asks, as a line for the seat"""
    k = f[0]
    if k == "leggi":
        return {"k": "leggi", "t": f[1], "p": f[2]}
    if k == "semina":
        d = {"k": "semina", "t": f[1], "data": f[2], "s": f[3], "l": f[4], "sz": f[5], "rec": 1 if (len(f) > 6 and f[6]) else 0}
        if len(f) > 7 and f[7] is not None:
            d["keep"] = int(f[7])                             # 0.46: the phrases of the journey that stay whole (protocol 5)
        return d
    if k == "mossa":
        return {"k": "mossa", "kind": f[1], "a": f[2], "b": f[3]}
    if k == "vigore":                            # 0.45: every track's vigour for the phrase to come
        return {"k": "vigore", "v": list(f[1])}
    if k == "led":
        return {"k": "led", "leds": list(f[1])}
    if k == "status":
        return {"k": "status", "st": f[1]}
    if k == "log":
        return {"k": "log", "text": f[1]}
    return None


LINE_ARG = {"stato": "st", "tracce": "tr", "key": "r", "toccata": "t", "cmd": "cmd"}   # a line's argument (else: the line itself)
LINE_KINDS = ("hello", "stato", "tracce", "key", "toccata", "cmd", "pattern", "seminato", "esito", "pilota")   # (0.46.1: pilota)


def answer(core, msg):
    """a line of the seat's given to the mind: the lines it answers with"""
    k = msg.get("k") if isinstance(msg, dict) else None
    if k not in LINE_KINDS:
        return []
    out = [to_line(f) for f in core.handle(k, msg.get(LINE_ARG[k]) if k in LINE_ARG else msg)]
    return [ln for ln in out if ln is not None]


def worker(folder, rd=None, wr=None, clock=time.monotonic, write=None, nice=True, wall=time.time, seed=None, state_path=None):
    """the garden's process: JSON lines in (stdin), JSON lines out (stdout), until "quit" or the end of stdin.
    state_path (0.46.1): where what the garden is doing is kept for a restart of the bridge (None: it is not)"""
    rd = rd or sys.stdin
    wr = wr or sys.stdout
    if nice:
        try:
            os.nice(5)
        except (OSError, AttributeError):
            pass
    G = _mind()

    def emit(obj):
        wr.write(json.dumps(obj, separators=(",", ":")) + "\n")
        wr.flush()

    def say(text):
        emit({"k": "log", "text": text})

    cfg, bad = read_settings(os.path.join(folder, SETTINGS_FILE))
    if bad:
        say("garden: giardino.json not read (%s): the settings are the usual ones" % bad)
    core = G.Giardino(cfg, clock=wall, seed=seed)
    hpath = os.path.join(folder, HUMUS_FILE)
    kept = read_humus(hpath)
    n = core.load(kept) if kept else 0
    if kept and kept.get("versione") != 2:
        say("garden: the humus on the card is 0.43's (HUMUS's own seeds): left behind - this humus is made of your set")
    else:
        say("garden: the humus has %d seed%s" % (n, "" if n == 1 else "s"))
    if kept and core.clock_back >= 60.0:         # 0.46.1: (a Pi with no clock of its own: it starts again from an earlier time)
        say("garden: the Pi's clock is %d minutes behind the humus on the card: the set goes on, the seeds keep the ages they had"
            % int(core.clock_back / 60.0))
    alive = [None, clock()]                      # 0.46.1: what was written of the garden's doing, and when
    if state_path:
        was = read_state(state_path, wall())
        if was is not None:
            k = core.riprendi(was)
            say("garden: taken up again where the bridge left it (%d track%s to come back, when the FM-1 says what its tracks are)"
                % (k, "" if k == 1 else "s"))

    def keep_alive(force=False):
        if not state_path:
            return
        v = json.dumps(core.vivo(), sort_keys=True, separators=(",", ":"))
        if force or v != alive[0] or clock() - alive[1] >= STATE_EVERY_S:
            if write_state(state_path, json.loads(v), wall()):
                alive[0] = v
            alive[1] = clock()

    def mark():
        return json.dumps(core.dump()["semi"], sort_keys=True, separators=(",", ":"))
    saved = [mark(), clock()]
    write = write or (lambda data: _boot_writer(folder).write(hpath, data))

    def save(why):
        m = mark()
        if m == saved[0]:
            return
        try:
            write(humus_bytes(core.dump()))
            saved[0], saved[1] = m, clock()
            say("garden: the humus written on the card (%d seeds; %s)" % (len(core.humus), why))
        except Exception as e:                   # (a card that cannot be written: the garden goes on, it says so)
            saved[1] = clock()
            say("garden: the humus cannot be written (%s: %s)" % (type(e).__name__, e))

    inbox = queue.Queue()

    def reader():                                # (a thread: a line that waits in a buffer is never left waiting)
        try:
            for ln in rd:
                inbox.put(ln)
        except (OSError, ValueError):
            pass
        inbox.put(None)
    threading.Thread(target=reader, name="giardino-stdin", daemon=True).start()
    was_playing = False
    due = False                                  # 0.46.1: something was said while nothing plays: the humus may have changed
    while True:
        try:
            line = inbox.get(timeout=2.0)
        except queue.Empty:
            line = ""                            # (two seconds of nothing: only the humus to look after)
        if line is None:
            break                                # the bridge is gone
        if line:
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            k = msg.get("k") if isinstance(msg, dict) else None
            if k == "quit":
                break
            for ln in answer(core, msg):
                emit(ln)
            if not core.playing:
                due = True
        # 0.46.1: while nothing plays what changes the humus - the page's Set nuovo, a seed kept or thrown away, the seeds
        # of a project that was changed - is on the card within a couple of seconds, not at the next stop: the set lasts
        # until the player ends it, and a Pi on a battery is turned off by its cable ("the end" below is never reached)
        if was_playing and not core.playing:
            save("the music stopped")
            due = False
        elif core.playing:
            due = False
            if clock() - saved[1] >= SAVE_EVERY_S:
                save("while it plays")
        elif due and (not line or clock() - saved[1] >= STOPPED_SAVE_S):
            save("while it is stopped")
            due = False
        was_playing = core.playing
        keep_alive()
    keep_alive(force=True)
    save("the end")


# --------------------------------------------------------------------------------------------- the bridge's seat
class GardenSeat:
    """the garden in the bridge: a player of its Regista on row 2 of the AUTO view, the worker behind it"""

    def __init__(self, regista, folder, control_dir, log=print, popen=None, clock=time.monotonic, state_path=None, seed=None):
        self.regista, self.folder, self.control, self.log, self.clock = regista, folder, control_dir, log, clock
        self.led = regista.join(self, ROW)
        self.error = None
        self.state = None
        self.version_said = False
        self.old_fm1 = False                     # (the FM-1's STATO says a protocol before 0.44's: the page says so)
        self.lines = queue.Queue()
        self.outbox = queue.Queue(maxsize=OUTBOX_MAX)
        self.cmd_at = 0.0
        self.pilot = None                        # 0.46.1: the pilot is in the bridge too (link_pilot): (what it is at, ask its OUTRO)
        self.pilot_said = None                   # ... what the worker was told of it last: (it leads, its OUTRO, a DROP to come)
        popen = popen or subprocess.Popen
        self.proc = popen([sys.executable, "-u", os.path.abspath(__file__), "--worker", "--folder", folder]
                          + (["--state", state_path] if state_path else [])    # 0.46.1: (what it is doing, kept for a restart)
                          + (["--seed", str(int(seed))] if seed is not None else []),   # 0.46.2: (the banco's rounds: the same dice)
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
        threading.Thread(target=self._reader, name="giardino-in", daemon=True).start()
        threading.Thread(target=self._writer, name="giardino-out", daemon=True).start()

    # the worker's two pipes, each on a thread of its own: the bridge's loop never waits for them
    def _reader(self):
        try:
            for line in self.proc.stdout:
                self.lines.put(line)
        except (OSError, ValueError):
            pass
        self.lines.put(None)

    def _writer(self):
        while True:
            obj = self.outbox.get()
            if obj is None:
                break
            try:
                self.proc.stdin.write(json.dumps(obj, separators=(",", ":")) + "\n")
                self.proc.stdin.flush()
            except (OSError, ValueError):
                break

    def _send(self, obj):
        if self.error is not None:
            return
        try:
            self.outbox.put_nowait(obj)
        except queue.Full:
            self._dead("the garden does not answer (a worker that hangs)")

    # 0.46.1, ONE OUTRO WHEN THE PILOT LEADS (giardino.py: on_pilota has the why). The bridge links the two when both
    # are there: state() -> (the pilot leads, its OUTRO: 0 no, 1 it comes with the next phrase, 2 it plays; 0.47.1: in how
    # many phrases a DROP of its lands, 0 no - THE DROP CALLS EVERYBODY), fine() asks
    # the pilot for its OUTRO as its own pad does. The worker is told what the pilot is at whenever it changes - before
    # the STATO that may be the phrase's last bar, so that the mind holds still for the boundary it is about to fill
    def link_pilot(self, state, fine):
        self.pilot = (state, fine)
        self._pilot_sync()

    def _pilot_sync(self):
        """the worker told what the pilot is at, if it changed -> (it leads, its OUTRO, 0.47.1: in how many phrases a DROP
        of its lands - giardino.py, THE DROP CALLS EVERYBODY)"""
        if self.pilot is None:
            return (False, 0, 0)
        try:
            leads, fine, drop = (tuple(self.pilot[0]()) + (0,))[:3]
            cur = (bool(leads), fine if fine in (1, 2) else 0, drop if drop in (1, 2) else 0)
        except OSError:
            raise
        except Exception:                        # (a mistake there is the pilot's guard's to say: the garden's own OUTRO again)
            cur = (False, 0, 0)
        if cur != self.pilot_said:
            self.pilot_said = cur
            self._send({"k": "pilota", "guida": 1 if cur[0] else 0, "fine": cur[1], "drop": cur[2]})
        return cur

    # what the regista hands its players
    def on_stato(self, st):
        self.old_fm1 = st.get("version", 1) < MIN_PROTOCOL
        if self.old_fm1 and not self.version_said:
            self.version_said = True
            self.log("garden: the FM-1 is before 0.44 - it cannot say what its tracks play nor take a proposal: update it")
        self._pilot_sync()                       # (0.46.1: the pilot heard this STATO first - row 1 - and may have moved on)
        self._send({"k": "stato", "st": st})

    def on_tracce(self, tr):
        self._send({"k": "tracce", "tr": tr})

    def on_key(self, r):
        if r == FINE_PAD and self._pilot_sync()[0]:   # 0.46.1: the pilot leads - one OUTRO, its own: the pad asks for it
            self.log("garden: OUTRO with the pilot leading: the pilot's OUTRO is asked for")
            self.pilot[1]()
            self._pilot_sync()
            return
        self._send({"k": "key", "r": r})

    def on_toccata(self, t):
        self._send({"k": "toccata", "t": t})

    def on_esito(self, kind, a, code):
        self._send({"k": "esito", "kind": kind, "a": a, "code": code})

    # what the worker asks of the FM-1 (the regista's protocol 3); each answer goes back to it
    def _leggi(self, t, p):
        def done(res):
            if res is None:
                self._send({"k": "pattern", "t": t, "asked": p, "ok": False})
            else:
                self._send({"k": "pattern", "t": t, "asked": p, "ok": True, "p": res["p"], "data": base64.b64encode(res["data"]).decode("ascii"),
                            "start": res["start"], "length": res["length"], "div": res["div"], "sz": res["sz"]})
        self.regista.leggi(t, p, done)

    def _semina(self, t, data, start, length, sz, recycle=False, keep=None):
        self.regista.semina(t, data, start, length, sz, lambda code, p: self._send({"k": "seminato", "t": t, "code": code, "p": p}),
                            recycle=recycle, keep=keep)

    def hello(self):
        self._send({"k": "hello"})

    def command(self, cmd):
        self._send({"k": "cmd", "cmd": cmd})

    def tick(self, now):
        """the bridge's loop: what the worker said goes out to the FM-1 here (one thread writes the FM-1's port)"""
        while True:
            try:
                line = self.lines.get_nowait()
            except queue.Empty:
                break
            if line is None:
                self._dead("the garden's process ended")
                break
            try:
                msg = json.loads(line)
            except ValueError:
                continue
            self._do(msg)
        self._pilot_sync()                       # 0.46.1: (the pilot turned on or off, its OUTRO asked from its own row)
        if self.control and now - self.cmd_at >= 0.5:
            self.cmd_at = now
            self._hub_cmd()

    def _do(self, msg):
        """a line of the worker's: what it asks of the FM-1, its lights, what the page shows"""
        k = msg.get("k") if isinstance(msg, dict) else None
        try:
            if k == "leggi":
                self._leggi(int(msg["t"]), int(msg["p"]))
            elif k == "semina":
                self._semina(int(msg["t"]), base64.b64decode(msg["data"]), int(msg["s"]), int(msg["l"]), int(msg["sz"]),
                             recycle=bool(msg.get("rec")), keep=int(msg["keep"]) if isinstance(msg.get("keep"), int) else None)
            elif k == "mossa":
                self.regista.mossa(int(msg["kind"]), int(msg["a"]), int(msg["b"]))
            elif k == "vigore":
                self.regista.vigore([int(b) for b in msg["v"]][:12])
            elif k == "led":
                self.led(msg.get("leds") or [])
            elif k == "status":
                self.state = msg.get("st")
            elif k == "log":
                self.log(str(msg.get("text", "")))
        except (ValueError, KeyError, TypeError) as e:
            self.log("garden: a line of the worker's not understood (%s: %s)" % (k, e))

    def _hub_cmd(self):
        p = os.path.join(self.control, CMD_FILE)
        try:
            with open(p, encoding="utf-8") as f:
                cmd = json.load(f)
            os.unlink(p)
        except (OSError, ValueError):
            return
        if isinstance(cmd, dict) and cmd.get("cmd"):
            self.command(cmd)

    def _dead(self, why):
        if self.error is not None:
            return
        self.error = why
        self.log("garden: %s - the garden is off until the bridge starts again" % why)
        try:
            self.led([0] * 16)
        except Exception:
            pass

    def status(self):
        st = dict(self.state or {})
        st.pop("bar", None)
        st["on"] = self.error is None
        if self.error:
            st["error"] = self.error
        st["old_fm1"] = bool(self.old_fm1)
        return st

    def stop(self, wait_s=3.0):
        """the worker told to end (it writes the humus), then made to"""
        try:
            self.outbox.put_nowait({"k": "quit"})
        except queue.Full:
            pass
        try:
            self.proc.wait(timeout=wait_s)
        except Exception:
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1.0)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="the garden's worker (the grid's bridge starts it)")
    ap.add_argument("--worker", action="store_true")
    ap.add_argument("--folder", default="/boot/firmware/sagga")
    ap.add_argument("--state", default=None, help="0.46.1: the file that keeps what the garden is doing for a restart of the bridge")
    ap.add_argument("--seed", type=int, default=None, help="0.46.2: the garden's dice begin from this number (the banco's rounds, "
                    "that must be the same every time; the bridge never gives one: an evening's garden is its own)")
    a = ap.parse_args(argv)
    if not a.worker:
        ap.error("this runs inside the grid's bridge (giardino.txt says acceso): --worker")
    worker(a.folder, state_path=a.state, seed=a.seed)
    return 0


if __name__ == "__main__":
    sys.exit(main())
