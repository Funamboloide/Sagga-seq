#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.43: THE GARDEN (il giardino) - HUMUS's garden grows on SAGGA's own tracks.

A great EVOLVE: on the tracks you give it, voices are born at the start of a phrase, grow a layer a phrase, flower,
mutate, wither and die, and another takes their place - with the rules of the genre SAGGA plays (HUMUS's species),
in SAGGA's key, through SAGGA's sounds, mutes, MOSSE and effects. What dies goes into the HUMUS, a bank of seeds the
new voices grow from; 0.43 keeps it on the SD card, so the garden of next week grows from what died tonight.

The mind is HUMUS REGISTA 1.0's (giardino/nucleo.py, from its regista_core.py) with HUMUS's own engine
(giardino/humus): see there. This file is the rest:

  * the WORKER: the garden runs in a process of its own (python3 sagga_giardino.py --worker --folder F), on another
    core of the Pi 4 and nice 5, so that the bridge's timing never waits for it. It reads what the FM-1 says as JSON
    lines on stdin and writes the phrases and the lights as JSON lines on stdout; it keeps the humus in
    F/humus.json.gz (when the music stops, every ten minutes while it plays, at the end).
  * the SEAT: the bridge's side (sagga_grid_bridge.py). It joins the regista on row 2 of the REGIA view (0.43: the
    pilot has row 1), hands the worker every STATO, RISPOSTA, TOCCATA and tap, sends the FM-1 the phrases it answers
    (FRASE, not put on UNDO) and its LEDs. A worker that ends or hangs never stops the bridge: the garden is off, the
    page says so. The hub's page asks for things through CONTROL_DIR/giardino-cmd.json.

The garden is off unless giardino.txt with the projects says "acceso" (the hub's page: IL GIARDINO). Its settings, if
any, are giardino.json there (the keys of HUMUS REGISTA's humus-regista.json: "ordine", "nota_batterie", "battute",
"forma", "acqua", "vento", "generi" ...).
"""
from __future__ import annotations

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
HUMUS_FILE = "humus.json.gz"                     # the humus kept between evenings
CMD_FILE = "giardino-cmd.json"                   # the hub's page asks (in CONTROL_DIR)
SAVE_EVERY_S = 600.0                             # the humus written while the music plays, at most this often
ROW = 1                                          # the REGIA view's row 2
NOUNDO = 0x10                                    # FRASE: not put on UNDO (sagga_grid_bridge.FRASE_NOUNDO)
OUTBOX_MAX = 400                                 # lines for the worker that may wait (a worker that does not read)


# --------------------------------------------------------------------------------------------- the worker
def read_humus(path):
    """the seeds kept on the card ([] if none, or a file that cannot be read)"""
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            d = json.load(f)
        return d.get("semi", []) if isinstance(d, dict) else []
    except (OSError, ValueError, EOFError):
        return []


def humus_bytes(items):
    return gzip.compress(json.dumps({"versione": 1, "semi": items}, separators=(",", ":")).encode("utf-8"), 6)


def _boot_writer(folder):
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import sagga_grid_bridge as B
    return B.BootWriter(folder)


def worker(folder, rd=None, wr=None, clock=time.monotonic, write=None, nice=True):
    """the garden's process: JSON lines in (stdin), JSON lines out (stdout), until "quit" or the end of stdin"""
    rd = rd or sys.stdin
    wr = wr or sys.stdout
    if nice:
        try:
            os.nice(5)
        except (OSError, AttributeError):
            pass
    sys.path.insert(0, os.path.join(HERE, "giardino"))
    import nucleo

    def emit(obj):
        wr.write(json.dumps(obj, separators=(",", ":")) + "\n")
        wr.flush()

    def say(text):
        emit({"k": "log", "text": text})

    cfg = nucleo.load_config([os.path.join(folder, SETTINGS_FILE)])
    core = nucleo.RegistaCore(cfg, log=say)
    if cfg.get("_error"):
        say("humus: impostazioni non lette (%s): uso quelle di serie" % cfg["_error"])
    hpath = os.path.join(folder, HUMUS_FILE)
    items = read_humus(hpath)
    n = core.humus_load(items)
    say("humus: %d semi %s" % (n, "dalla scheda" if items else "(i primi di HUMUS: la scheda non ne aveva)"))
    saved = [core.eng.humus.revision if items else -1, clock()]     # (a humus never written goes at the first chance)
    write = write or (lambda data: _boot_writer(folder).write(hpath, data))

    def save(why):
        rev = core.eng.humus.revision
        if rev == saved[0]:
            return
        try:
            write(humus_bytes(core.humus_items()))
            saved[0], saved[1] = rev, clock()
            say("humus: %d semi scritti sulla scheda (%s)" % (len(core.eng.humus.seeds), why))
        except Exception as e:                   # (a card that cannot be written: the garden goes on, it says so)
            saved[1] = clock()
            say("humus: non riesco a scriverlo (%s: %s)" % (type(e).__name__, e))

    last = [None]

    def status():
        st = core.status()
        key = json.dumps(dict(st, bar=None), sort_keys=True)
        if key != last[0]:
            last[0] = key
            emit({"k": "status", "st": st})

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
            k = msg.get("k")
            if k == "quit":
                break
            arg = {"stato": msg.get("st"), "key": msg.get("r"), "risposta": (msg.get("t"), msg.get("code")),
                   "toccata": msg.get("t"), "hello": None, "cmd": msg.get("cmd")}.get(k, None)
            for f in core.handle(k, arg):
                if f[0] == "frase":
                    emit({"k": "frase", "t": f[1], "bars": f[2], "steps": [list(x) for x in f[3]]})
                elif f[0] == "led":
                    emit({"k": "led", "leds": list(f[1])})
            status()
        if was_playing and not core.playing:
            save("la musica si e' fermata")
        elif core.playing and clock() - saved[1] >= SAVE_EVERY_S:
            save("mentre suona")
        was_playing = core.playing
    save("fine")


# --------------------------------------------------------------------------------------------- the bridge's seat
class GardenSeat:
    """the garden in the bridge: a player of its Regista on row 2 of the REGIA view, the worker behind it"""

    def __init__(self, regista, folder, control_dir, log=print, popen=None, clock=time.monotonic):
        self.regista, self.folder, self.control, self.log, self.clock = regista, folder, control_dir, log, clock
        self.led = regista.join(self, ROW)
        self.error = None
        self.state = None
        self.version_said = False
        self.old_fm1 = False                     # (the FM-1's STATO says a protocol before 0.43's: the page says so)
        self.lines = queue.Queue()
        self.outbox = queue.Queue(maxsize=OUTBOX_MAX)
        self.cmd_at = 0.0
        popen = popen or subprocess.Popen
        self.proc = popen([sys.executable, "-u", os.path.abspath(__file__), "--worker", "--folder", folder],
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

    # what the regista hands its players
    def on_stato(self, st):
        self.old_fm1 = st.get("version", 1) < 2
        if self.old_fm1 and not self.version_said:
            self.version_said = True
            self.log("garden: the FM-1 is before 0.43 - one phrase at a time, notes two steps long at the most: update it")
        self._send({"k": "stato", "st": st})

    def on_key(self, r):
        self._send({"k": "key", "r": r})

    def on_risposta(self, t, code):
        self._send({"k": "risposta", "t": t, "code": code})

    def on_toccata(self, t):
        self._send({"k": "toccata", "t": t})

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
            k = msg.get("k")
            if k == "frase":
                try:
                    self.regista.frase(int(msg["t"]), int(msg["bars"]), [tuple(x) for x in msg["steps"]], flags=NOUNDO)
                except (ValueError, KeyError, TypeError) as e:
                    self.log("garden: a phrase not sent (%s)" % e)
            elif k == "led":
                self.led(msg.get("leds") or [])
            elif k == "status":
                self.state = msg.get("st")
            elif k == "log":
                self.log("garden: %s" % msg.get("text", ""))
        if self.control and now - self.cmd_at >= 0.5:
            self.cmd_at = now
            self._hub_cmd()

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
        if self.old_fm1:
            st["old_fm1"] = True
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
    a = ap.parse_args(argv)
    if not a.worker:
        ap.error("this runs inside the grid's bridge (giardino.txt says acceso): --worker")
    worker(a.folder)
    return 0


if __name__ == "__main__":
    sys.exit(main())
