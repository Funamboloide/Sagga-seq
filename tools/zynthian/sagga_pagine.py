#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA's tablet pages on a Zynthian (docs/SAGGA-ZYNTHIAN.md): the RaspiMIDIHub plugins of SAGGA SEQ - Remote, Live,
Engines, Mod, Mutes, BeatStep (tools/raspimidihub) - run as they are, without RaspiMIDIHub. (0.47: Engines was Motori -
its folder still is sagga_motori -, and the Break page is gone.)

This file stands in for the part of the hub's plugin API that they use (raspimidihub.plugin_api and
raspimidihub.controller_base: the cells, their CCs both ways, set_param, the displays), draws their pages in a web page
of its own (pagine.html, port 8092) and wires them to SAGGA SEQ's port 2: a cell's CC goes out to "SAGGA SEQ 2", and
what SAGGA SEQ sends back there moves the cells, as on the hub. A BeatStep Pro plugged into the Zynthian plays SAGGA
BeatStep (sagga-zyn holds it before JACK, as it holds the Launchpads). The hub's matrix, labels and rebinding of cells
are not here: each cell sends what its plugin says.

    python3 sagga_pagine.py [--plugins DIR] [--dir STATE] [--web 8092] [--port REGEX] [--beatstep REGEX]
    python3 sagga_pagine.py --test-midi LOG ...   (tests: no ports; what goes out to LOG, POST /api/midi brings MIDI in)
"""
import argparse
import dataclasses
import importlib.util
import json
import os
import re
import sys
import tempfile
import threading
import time
import types
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
# the pages, in the order of the tabs: (the plugin's folder, the tab's name)
PAGES = (("sagga_remote", "REMOTE"), ("sagga_live", "LIVE"), ("sagga_motori", "ENGINES"), ("sagga_mod", "MOD"),
         ("sagga_mutes", "MUTES"), ("sagga_bsp", "BEATSTEP"))


# ---- the hub's plugin API, the part the SAGGA plugins use (RaspiMIDIHub 6.0: plugin_api.py, controller_base.py) -----
@dataclass
class Param:
    name: str
    label: str = ""


@dataclass
class Button(Param):
    default: bool = False
    color: str = "green"
    trigger: bool = False
    mini: bool = False


@dataclass
class Knob(Param):
    min: int = 0
    max: int = 127
    default: int = 0
    labels: list = field(default_factory=list)


@dataclass
class Fader(Param):
    min: int = 0
    max: int = 127
    default: int = 0
    vertical: bool = False


@dataclass
class Radio(Param):
    options: list = field(default_factory=list)
    default: str = ""
    config_only: bool = False


@dataclass
class Display(Param):
    display_name: str = ""

    def to_dict(self):
        return {"type": "display", "name": self.name, "display_name": self.display_name}


@dataclass
class LayoutCell:
    param: object
    col: int = 1
    row: int = 1
    span_cols: int = 1
    span_rows: int = 1
    channel: int = None
    cc: int = None
    cc_y: int = None
    channel_y: int = None


@dataclass
class LayoutGrid(Param):
    cols: int = 8
    rows: int = 4
    cells: list = field(default_factory=list)
    labels_param: str = None
    bindings_param: str = None


class PluginBase:
    """a plugin: its params' values, its sends (the host's), its handlers (none by default)"""
    NAME = DESCRIPTION = HELP = VERSION = AUTHOR = ""
    params = []
    inputs = outputs = []

    def __init__(self):
        self._param_values = {}
        self._display_values = {}
        self._notify_param_change = None
        self._notify_display = None
        self._send = None
        for p in self.params:
            if isinstance(p, LayoutGrid):
                for c in p.cells:
                    if hasattr(c.param, "default"):
                        self._param_values[c.param.name] = c.param.default
            elif hasattr(p, "default"):
                self._param_values[p.name] = p.default

    def get_param(self, name):
        return self._param_values.get(name)

    def set_param(self, name, value, persist=True):
        self._param_values[name] = value
        if self._notify_param_change:
            self._notify_param_change(name, value, persist)

    def set_display(self, name, value):
        self._display_values[name] = value
        if self._notify_display:
            self._notify_display(name, value)

    def send_cc(self, channel, cc, value):
        self._send("cc", channel, cc, value)

    def send_note_on(self, channel, note, velocity):
        self._send("on", channel, note, velocity)

    def send_note_off(self, channel, note):
        self._send("off", channel, note, 0)

    def on_start(self): pass
    def on_stop(self): pass
    def on_param_change(self, name, value): pass
    def on_cc(self, channel, cc, value): pass
    def on_note_on(self, channel, note, velocity): pass
    def on_note_off(self, channel, note): pass
    def on_pitchbend(self, channel, value): pass
    def on_aftertouch(self, channel, value): pass
    def on_program_change(self, channel, program): pass
    def panic(self): pass


class ControllerBase(PluginBase):
    """the hub's controller pages: each cell sends its CC when it moves; a CC that comes back on a cell's channel and
    number becomes its value, silently (no CC out again). A button sends 127 / 0, a knob or a fader its value"""
    SURFACE_KIND = "controller"
    BG_OPTIONS = ["Default", "Navy", "Forest", "Wine", "Plum", "Teal", "Sienna", "Slate"]

    def on_start(self):
        self._defaults, self._cell_types = {}, {}
        for p in self.__class__.params:
            if isinstance(p, LayoutGrid):
                for c in p.cells:
                    if c.channel is not None and c.cc is not None:
                        self._defaults[c.param.name] = (c.channel, c.cc)
                    self._cell_types[c.param.name] = type(c.param).__name__.lower()
        self._param_values.setdefault("cell_labels", {})
        self._param_values.setdefault("cell_bindings", {})

    def _effective_binding(self, name):
        d = self._defaults.get(name)
        if d is None:
            return None
        b = {"channel": d[0], "cc": d[1]}
        if self._cell_types.get(name) == "button":
            b["on"], b["off"] = 127, 0
        return b

    def on_param_change(self, name, value):
        b = self._effective_binding(name)
        if b is None:
            return
        if self._cell_types.get(name) == "button":
            v = b["on"] if value else b["off"]
        elif isinstance(value, bool):
            v = 127 if value else 0
        elif isinstance(value, int):
            v = max(0, min(127, value))
        else:
            return
        self.send_cc(b["channel"], b["cc"], v)

    def on_cc(self, channel, cc, value):
        for name in self._defaults:                   # (the first cell on that channel and CC, as the hub)
            b = self._effective_binding(name)
            if b["channel"] != channel or b["cc"] != cc:
                continue
            new = abs(value - b["on"]) < abs(value - b["off"]) if self._cell_types.get(name) == "button" else value
            if self._param_values.get(name) == new:
                return
            self._param_values[name] = new
            if self._notify_param_change:
                self._notify_param_change(name, new, False)
            return


def install_api():
    """the stand-in as the modules the plugins import"""
    api = types.ModuleType("raspimidihub.plugin_api")
    for k in ("Param", "Button", "Knob", "Fader", "Radio", "Display", "LayoutCell", "LayoutGrid", "PluginBase"):
        setattr(api, k, globals()[k])
    base = types.ModuleType("raspimidihub.controller_base")
    base.ControllerBase = ControllerBase
    pkg = types.ModuleType("raspimidihub")
    pkg.plugin_api, pkg.controller_base = api, base
    sys.modules.update({"raspimidihub": pkg, "raspimidihub.plugin_api": api, "raspimidihub.controller_base": base})


def load_module(folder, how):
    """a plugin's module, its pages drawn "larghe" (wide: twelve cells a row) or "strette" (tall). The plugins read the
    word from a file when they are loaded (SAGGA_PAGINE): each is loaded both ways, and the tablet picks"""
    d = tempfile.mkdtemp()
    path = os.path.join(d, "pagine.txt")
    with open(path, "w") as f:
        f.write(how + "\n")
    before = os.environ.get("SAGGA_PAGINE")
    os.environ["SAGGA_PAGINE"] = path
    try:
        spec = importlib.util.spec_from_file_location("sagga_pagina_%s_%s" % (os.path.basename(folder), how),
                                                      os.path.join(folder, "__init__.py"))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
    finally:
        if before is None:
            os.environ.pop("SAGGA_PAGINE", None)
        else:
            os.environ["SAGGA_PAGINE"] = before
        os.unlink(path)
        os.rmdir(d)
    cls = [v for v in vars(m).values() if isinstance(v, type) and issubclass(v, PluginBase) and v not in (PluginBase, ControllerBase)
           and v.__module__ == m.__name__]
    return m, cls[0]


def grid_of(cls):
    return next((p for p in cls.params if isinstance(p, LayoutGrid)), None)


def cell_json(c):
    p = c.param
    d = {"name": p.name, "label": p.label, "type": type(p).__name__.lower(), "col": c.col, "row": c.row,
         "span_cols": c.span_cols, "span_rows": c.span_rows}
    if isinstance(p, Button):
        d.update(color=p.color, trigger=p.trigger)
    if isinstance(p, (Knob, Fader)):
        d.update(min=p.min, max=p.max, default=p.default)
    if isinstance(p, Knob):
        d["labels"] = list(p.labels)
    if isinstance(p, Fader):
        d["vertical"] = p.vertical
    return d


def param_json(p):
    d = {"name": p.name, "label": p.label, "type": type(p).__name__.lower()}
    if isinstance(p, Radio):
        d.update(options=list(p.options), default=p.default, config_only=p.config_only)
    if isinstance(p, Button):
        d.update(color=p.color, trigger=p.trigger)
    if isinstance(p, Display):
        d["type"] = "display"
    return d


class Page:
    def __init__(self, key, tab, cls, tall_cls):
        self.key, self.tab = key, tab
        self.plugin = cls()
        self.wide, self.tall = grid_of(cls), grid_of(tall_cls) if tall_cls else None
        self.cells = {c.param.name for c in self.wide.cells} if self.wide else set()
        self.radios = {p.name for p in cls.params if isinstance(p, Radio)}
        self.buttons = {p.name for p in cls.params if isinstance(p, Button)} | \
            {c.param.name for c in self.wide.cells if isinstance(c.param, Button)} if self.wide else {p.name for p in cls.params if isinstance(p, Button)}
        self.keep = set(self.radios)                  # what is saved: the settings, and what the plugin asks to keep

    def to_json(self):
        cls = type(self.plugin)
        out = {"key": self.key, "tab": self.tab, "name": cls.NAME, "version": cls.VERSION,
               "params": [param_json(p) for p in cls.params if not isinstance(p, LayoutGrid)]}
        for word, g in (("wide", self.wide), ("tall", self.tall)):
            if g is not None:
                out[word] = {"cols": g.cols, "rows": g.rows, "cells": [cell_json(c) for c in g.cells]}
        return out


# ---- MIDI: SAGGA SEQ's port 2 both ways, the BeatStep Pro in ----------------------------------------------------------
STATUS = {"cc": 0xB0, "on": 0x90, "off": 0x80}


class MidoMidi:
    """the ports, through mido (python3-mido and python3-rtmidi, the bridge's too). Looked for again every few seconds:
    sagga-zyn may start again (a new ALSA client), a BeatStep may be plugged in"""
    def __init__(self, port_rx, bsp_rx, deliver, log, watch=True):
        import mido
        self.mido, self.port_rx, self.bsp_rx, self.deliver, self.log = mido, re.compile(port_rx), re.compile(bsp_rx, re.I), deliver, log
        self.out = self.inp = self.bsp = None
        self.names = {"sagga": None, "beatstep": None}
        self.lock = threading.Lock()
        if watch:                                     # (the tests call look() themselves)
            threading.Thread(target=self.watch, daemon=True).start()

    def send(self, data):
        with self.lock:
            if self.out is not None:
                try:
                    self.out.send(self.mido.Message.from_bytes(data))
                except Exception as e:                # (gone: the watch opens it again)
                    self.log("SAGGA SEQ 2: %s" % e)

    def watch(self):
        while True:
            try:
                self.look()
            except Exception as e:
                self.log("MIDI: %s" % e)
            time.sleep(3)

    def look(self):
        outs, ins = self.mido.get_output_names(), self.mido.get_input_names()
        o = next((n for n in outs if self.port_rx.search(n)), None)
        i = next((n for n in ins if self.port_rx.search(n)), None)
        b = next((n for n in ins if self.bsp_rx.search(n)), None) if self.bsp_rx.pattern else None
        if o != self.names.get("sagga_out") or i != self.names.get("sagga_in"):
            with self.lock:
                for p in (self.out, self.inp):
                    if p is not None:
                        try:
                            p.close()
                        except Exception:
                            pass
                self.out = self.inp = None
                if o and i:
                    self.out = self.mido.open_output(o)
                    self.inp = self.mido.open_input(i, callback=lambda m: self.deliver("sagga", m.bytes()))
                    self.log("SAGGA SEQ 2: %s" % o)
                self.names.update(sagga_out=o if self.out else None, sagga_in=i if self.inp else None,
                                  sagga=o if self.out else None)
        if b != self.names.get("beatstep"):
            if self.bsp is not None:
                try:
                    self.bsp.close()
                except Exception:
                    pass
                self.bsp = None
            if b:
                try:
                    self.bsp = self.mido.open_input(b, callback=lambda m: self.deliver("beatstep", m.bytes()))
                    self.log("BeatStep: %s" % b)
                except Exception as e:
                    self.log("BeatStep %s: %s (sagga-zyn holds it before JACK: docs/SAGGA-ZYNTHIAN.md)" % (b, e))
            self.names["beatstep"] = b if self.bsp else None

    def status(self):
        return {"sagga": self.names.get("sagga"), "beatstep": self.names.get("beatstep")}


class TestMidi:
    """the tests: what goes out, one line a message (the time, the bytes in hex), to a file"""
    def __init__(self, path):
        self.f = open(path, "w", buffering=1)
        self.t0 = time.monotonic()
        self.lock = threading.Lock()

    def send(self, data):
        with self.lock:
            self.f.write("%.3f %s\n" % ((time.monotonic() - self.t0) * 1000, " ".join("%02X" % b for b in data)))

    def status(self):
        return {"sagga": "test", "beatstep": None}


# ---- the host -----------------------------------------------------------------------------------------------------
class Host:
    def __init__(self, plugins_dir, state_dir, log=print):
        install_api()
        self.log = log
        self.lock = threading.RLock()
        self.cond = threading.Condition(self.lock)
        self.ver = 0
        self.changed = {}                             # (page, name) -> the version that changed it
        self.midi = None
        self.state_path = os.path.join(state_dir, "pagine.json") if state_dir else None
        saved = {}
        if self.state_path and os.path.exists(self.state_path):
            try:
                with open(self.state_path) as f:
                    saved = json.load(f)
            except (OSError, ValueError):
                saved = {}
        self.pages = []
        for folder, tab in PAGES:
            path = os.path.join(plugins_dir, folder)
            if not os.path.isfile(os.path.join(path, "__init__.py")):
                continue
            try:
                _, cls = load_module(path, "larghe")
                tall_cls = load_module(path, "strette")[1] if grid_of(cls) else None
            except Exception as e:                    # (a page that cannot load: the others still come)
                self.log("the page %s did not load: %s" % (folder, e))
                continue
            pg = Page(folder, tab, cls, tall_cls)
            for k, v in (saved.get(folder) or {}).items():
                pg.plugin._param_values[k] = v
                pg.keep.add(k)
            self.wire(pg)
            self.pages.append(pg)
        with self.lock:
            for pg in self.pages:
                try:
                    pg.plugin.on_start()
                except Exception as e:
                    self.log("%s on_start: %s" % (pg.key, e))
        self.by_key = {pg.key: pg for pg in self.pages}

    def wire(self, pg):
        def notify(name, value, persist=True):
            self.mark(pg, name)
            if persist and name not in pg.cells and name not in pg.buttons:
                pg.keep.add(name)
                self.save()
        pg.plugin._notify_param_change = notify
        pg.plugin._notify_display = lambda name, value: self.mark(pg, "display:" + name)
        pg.plugin._send = lambda kind, ch, a, b: self.send(STATUS[kind] | (ch & 15), a, b)

    def send(self, st, a, b):
        if self.midi is not None:
            self.midi.send([st, a & 127, b & 127])

    def mark(self, pg, name):                         # (under the lock: every plugin call is)
        self.ver += 1
        self.changed[(pg.key, name)] = self.ver
        self.cond.notify_all()

    def save(self):
        if not self.state_path:
            return
        data = {pg.key: {k: pg.plugin._param_values.get(k) for k in sorted(pg.keep) if k in pg.plugin._param_values}
                for pg in self.pages}
        tmp = self.state_path + ".new"
        try:
            with open(tmp, "w") as f:
                json.dump(data, f)
            os.replace(tmp, self.state_path)
        except OSError as e:
            self.log("cannot write %s: %s" % (self.state_path, e))

    # what the tablet does: as the hub's host - the value kept, shown, then the plugin told (it sends the CC)
    def set(self, key, name, value):
        pg = self.by_key.get(key)
        if pg is None:
            return False
        with self.lock:
            pg.plugin._param_values[name] = value
            self.mark(pg, name)
            if name in pg.radios:
                pg.keep.add(name)
                self.save()
            try:
                pg.plugin.on_param_change(name, value)
            except Exception as e:
                self.log("%s %s: %s" % (key, name, e))
        return True

    def panic(self):
        with self.lock:
            for pg in self.pages:
                try:
                    pg.plugin.panic()
                except Exception as e:
                    self.log("%s panic: %s" % (pg.key, e))

    # what comes in: from SAGGA SEQ 2 to every page (the values back), from the BeatStep to SAGGA BeatStep only
    def deliver(self, source, data):
        if not data:
            return
        st, kind, ch = data[0], data[0] & 0xF0, data[0] & 15
        if st >= 0xF0 or len(data) < 3:
            return
        pages = self.pages if source == "sagga" else [p for p in self.pages if p.key == "sagga_bsp"]
        with self.lock:
            for pg in pages:
                if source == "sagga" and pg.key == "sagga_bsp":
                    continue                          # (SAGGA BeatStep listens to the BeatStep only)
                try:
                    if kind == 0xB0:
                        pg.plugin.on_cc(ch, data[1], data[2])
                    elif kind == 0x90 and data[2] > 0:
                        pg.plugin.on_note_on(ch, data[1], data[2])
                    elif kind in (0x80, 0x90):
                        pg.plugin.on_note_off(ch, data[1])
                except Exception as e:
                    self.log("%s: %s" % (pg.key, e))

    def state(self, since, wait=20.0):
        """what changed after `since` (all of it from 0), waiting up to `wait` seconds for something to change"""
        with self.lock:
            end = time.monotonic() + wait
            while self.ver <= since:
                left = end - time.monotonic()
                if left <= 0:
                    break
                self.cond.wait(left)
            values, displays = {}, {}
            for pg in self.pages:
                pl = pg.plugin
                names = pg.cells | pg.radios | pg.buttons
                for name in names:
                    if since and self.changed.get((pg.key, name), 0) <= since:
                        continue
                    v = pl._param_values.get(name)
                    if isinstance(v, (bool, int, float, str)) or v is None:
                        values.setdefault(pg.key, {})[name] = v
                for name, v in pl._display_values.items():
                    if since and self.changed.get((pg.key, "display:" + name), 0) <= since:
                        continue
                    displays.setdefault(pg.key, {})[name] = v
            return {"v": self.ver, "values": values, "displays": displays,
                    "midi": self.midi.status() if self.midi else {}}


# ---- the web: the page, the layouts, the values (a long poll), the hands -------------------------------------------
def make_handler(host, www, test_midi):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):
            pass

        def reply(self, code, body=b"", ctype="application/json"):
            self.send_response(code)
            if code != 204:                                       # (a 204 has no body, and says no length)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if body:
                self.wfile.write(body)

        def body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n > 65536:
                raise ValueError("too long")
            return json.loads(self.rfile.read(n) or b"{}")

        def do_GET(self):
            u = urlparse(self.path)
            if u.path in ("/", "/pagine.html"):
                try:
                    with open(os.path.join(www, "pagine.html"), "rb") as f:
                        self.reply(200, f.read(), "text/html; charset=utf-8")
                except OSError:
                    self.reply(404, "pagine.html non trovato\n".encode(), "text/plain; charset=utf-8")
            elif u.path == "/api/pages":
                self.reply(200, json.dumps({"pages": [pg.to_json() for pg in host.pages]}).encode())
            elif u.path == "/api/state":
                q = parse_qs(u.query)
                since = int((q.get("v") or ["0"])[0] or 0)
                wait = min(25.0, float((q.get("wait") or ["20"])[0]))
                self.reply(200, json.dumps(host.state(since, wait)).encode())
            else:
                self.reply(404)

        def do_POST(self):
            try:
                d = self.body()
            except (ValueError, json.JSONDecodeError):
                return self.reply(400)
            if self.path == "/api/set":
                ok = host.set(str(d.get("page")), str(d.get("name")), d.get("value"))
                self.reply(204 if ok else 404)
            elif self.path == "/api/panic":
                host.panic()
                self.reply(204)
            elif self.path == "/api/midi" and test_midi:          # (the tests: MIDI as if a port brought it)
                host.deliver(d.get("source", "sagga"), bytes(d.get("bytes") or []))
                self.reply(204)
            else:
                self.reply(404)

    return H


def main(argv=None):
    ap = argparse.ArgumentParser(description="SAGGA's tablet pages on a Zynthian (docs/SAGGA-ZYNTHIAN.md)")
    ap.add_argument("--plugins", default=os.path.join(HERE, "pagine"), help="the folder of the plugins (sagga_remote ...)")
    ap.add_argument("--www", default=HERE, help="the folder of pagine.html")
    ap.add_argument("--dir", default="/zynthian/sagga/state", help="where the pages' settings are kept (pagine.json)")
    ap.add_argument("--web", type=int, default=8092, help="the pages' port")
    ap.add_argument("--port", default=r"SAGGA SEQ 2", help="regex of SAGGA SEQ's port 2 (the remote, the values back)")
    ap.add_argument("--beatstep", default=r"BeatStep", help="regex of the BeatStep Pro's port (\"\": none)")
    ap.add_argument("--test-midi", metavar="LOG", help="tests: no ports; what goes out to this file")
    a = ap.parse_args(argv)

    def log(s):
        print("sagga-pagine: " + s, file=sys.stderr, flush=True)

    os.makedirs(a.dir, exist_ok=True)
    host = Host(a.plugins, a.dir, log)
    if not host.pages:
        log("no pages in %s" % a.plugins)
    if a.test_midi:
        host.midi = TestMidi(a.test_midi)
    else:
        try:
            host.midi = MidoMidi(a.port, a.beatstep, host.deliver, log)
        except ImportError:
            log("no mido: apt install python3-mido python3-rtmidi (the pages run, nothing goes out)")
    srv = ThreadingHTTPServer(("", a.web), make_handler(host, a.www, bool(a.test_midi)))
    srv.daemon_threads = True
    log("%d pages (%s): http://<this machine>:%d/" % (len(host.pages), ", ".join(p.tab for p in host.pages), a.web))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
