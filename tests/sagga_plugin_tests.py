#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""The RaspiMIDIHub plugins of SAGGA SEQ (tools/raspimidihub): loaded by the hub's own plugin host, driven through the
hub's own test harness. Needs a checkout of RaspiMIDIHub (github.com/wamdam/raspimidihub):

    RMH=/path/to/raspimidihub python3 tests/sagga_plugin_tests.py      (skipped without RMH)
"""
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RMH = os.environ.get("RMH")
N, FAILS = [0], []


def check(cond, what):
    N[0] += 1
    if not cond:
        FAILS.append(what)
        print("  FAIL:", what)


# the FM-1's remote map (docs/SAGGA-SEQ.md): what a plugin may send. Channel 14 (SAGGA REMOTE), channel 13 (VIAGGIO's
# CC 1-32, and 0.12's CC 33 and up: firmware/src/sagga_remote2.c)
CH14_CCS = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11} | set(range(12, 20)) | set(range(20, 48)) | set(range(48, 64)) | set(range(64, 80)) | \
           set(range(80, 85)) | {85, 86, 87, 88, 89} | set(range(90, 106)) | set(range(106, 114)) | set(range(114, 120))
CH13_CCS = set(range(1, 33)) | set(range(33, 49)) | set(range(49, 65)) | set(range(65, 76)) | set(range(76, 92)) | set(range(92, 98)) | \
           set(range(101, 107)) | set(range(107, 119))
CH12_CCS = set(range(1, 33)) | set(range(40, 62))                      # 0.18: the LIVE page (sagga_tablet.c); 0.23: 56-59, the THEORY engines; 0.25: 60, 61 SHORTER / LONGER
MOD_CH12 = {62, 63}                                                     # 0.28.1: SAGGA Mod's lanes 7 and 8 (sagga_tablet.c), on the tablet's channel
MUTES_CH12 = set(range(64, 80))                                         # 0.33: SAGGA Mutes' solos - the tracks', the groups', none (sagga_tablet.c)
REMOTE_CH12 = {37, 39}                                                  # 0.32.1: SAGGA Remote's banks of scenes and snapshots (sagga_tablet.c)
PLUGINS = ("sagga_remote", "sagga_mutes", "sagga_motori", "sagga_break", "sagga_mod", "sagga_live")


def stub_hub():
    """a stand-in for the hub's plugin API, enough to load the plugins and press their cells (no RMH checkout)"""
    import types
    from dataclasses import dataclass, field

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
    class LayoutCell:
        param: object
        col: int = 1
        row: int = 1
        span_cols: int = 1
        span_rows: int = 1
        channel: int = None
        cc: int = None

    @dataclass
    class LayoutGrid(Param):
        cols: int = 8
        rows: int = 4
        cells: list = field(default_factory=list)
        labels_param: str = None
        bindings_param: str = None

    class ControllerBase:
        BG_OPTIONS = ["Default", "Navy", "Forest", "Wine", "Plum", "Teal", "Sienna", "Slate"]

        def __init__(self):
            self.ccs = []
            self._values = {}
            self._cells = {c.param.name: c for p in self.params if isinstance(p, LayoutGrid) for c in p.cells}

        def send_cc(self, ch, cc, v): self.ccs.append((ch, cc, v))
        def send_note_on(self, ch, note, vel): self.ccs.append(("on", ch, note, vel))
        def send_note_off(self, ch, note): self.ccs.append(("off", ch, note))
        def set_param(self, name, value, persist=True): self._values[name] = value
        def get_param(self, name): return self._values.get(name, getattr(self._cells[name].param, "default", False))

        def _effective_binding(self, name):
            c = self._cells.get(name)
            if c is None or c.cc is None:
                return None
            return {"channel": c.channel, "cc": c.cc, "on": 127, "off": 0}

        def on_cc(self, channel, cc, value):        # the hub: a CC on a cell's channel and number is its value
            for name in self._cells:
                b = self._effective_binding(name)
                if b is None or b["channel"] != channel or b["cc"] != cc:
                    continue
                p = self._cells[name].param
                self._values[name] = (abs(value - b["on"]) < abs(value - b["off"])) if isinstance(p, Button) else value
                return

        def on_param_change(self, name, value):     # the hub: the cell's value as a CC byte
            b = self._effective_binding(name)
            if b is None:
                return
            self._values[name] = value
            p = self._cells[name].param
            if isinstance(p, Button):
                self.send_cc(b["channel"], b["cc"], b["on"] if value else b["off"])
            else:
                self.send_cc(b["channel"], b["cc"], max(0, min(127, int(value))))

    @dataclass
    class Display(Param):
        display_name: str = ""

        def to_dict(self):
            return {"type": "display", "name": self.name, "display_name": self.display_name}

    class PluginBase:                                  # 0.20: a plain plugin (SAGGA BeatStep)
        params = []

        def __init__(self):
            self.ccs, self.displays = [], {}
            self._param_values = {p.name: p.default for p in self.params if hasattr(p, "default")}

        def get_param(self, name): return self._param_values.get(name)
        def set_param(self, name, value, persist=True): self._param_values[name] = value
        def set_display(self, name, value): self.displays[name] = value
        def send_cc(self, ch, cc, v): self.ccs.append((ch, cc, v))

    api = types.ModuleType("raspimidihub.plugin_api")
    for k in ("Button", "Knob", "Fader", "Radio", "LayoutCell", "LayoutGrid", "Param", "Display", "PluginBase"):
        setattr(api, k, locals()[k])
    base = types.ModuleType("raspimidihub.controller_base")
    base.ControllerBase = ControllerBase
    pkg = types.ModuleType("raspimidihub")
    pkg.plugin_api, pkg.controller_base = api, base
    sys.modules["raspimidihub"], sys.modules["raspimidihub.plugin_api"], sys.modules["raspimidihub.controller_base"] = pkg, api, base


def load_plugin(name, pages="wide"):
    """-> (the module, its class). pages (0.34.2): the SAGGA pages drawn "wide" or "tall" - said as the Pi says it, a
    file with the word (larghe / strette), SAGGA_PAGINE its path; any other word is written as it is; None: no file"""
    import importlib.util
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", "raspimidihub", name, "__init__.py"))
    m = importlib.util.module_from_spec(spec)
    d = tempfile.mkdtemp()
    before = os.environ.get("SAGGA_PAGINE")
    os.environ["SAGGA_PAGINE"] = os.path.join(d, "pagine.txt")
    if pages is not None:
        with open(os.environ["SAGGA_PAGINE"], "w") as f:
            f.write({"wide": "larghe\n", "tall": "strette\n"}.get(pages, pages))
    try:
        spec.loader.exec_module(m)
    finally:
        if before is None:
            del os.environ["SAGGA_PAGINE"]
        else:
            os.environ["SAGGA_PAGINE"] = before
        shutil.rmtree(d, ignore_errors=True)
    cls = [v for v in vars(m).values() if isinstance(v, type) and v.__name__.startswith("Sagga")][0]
    return m, cls


def plain(label):
    """a label with plain spaces (0.34.2: on a wide page the spaces of a label do not break)"""
    return label.replace("\u00a0", " ")


def structural():
    """every plugin, with the stub: its cells fit its grid, every CC is one the FM-1 answers on that channel, a trigger
    presses and lets go, a held button stays, PANIC lets the held ones go, the 0.12 pages' names and channels"""
    stub_hub()
    for name in PLUGINS:
        m, cls = load_plugin(name)
        grid = [p for p in cls.params if p.__class__.__name__ == "LayoutGrid"][0]
        cells = grid.cells
        names = [c.param.name for c in cells]
        check(len(names) == len(set(names)), "%s: every cell its own name" % name)
        for way, g in (("tall", m.TALL), ("wide", m.WIDE)):          # 0.34.2: the page drawn two ways
            pos = [(c.col + dx, c.row + dy) for c in g.cells for dx in range(c.span_cols) for dy in range(c.span_rows)]
            check(len(pos) == len(set(pos)) and all(1 <= x <= g.cols and 1 <= y <= g.rows for x, y in pos),
                  "%s, %s: the cells fit the grid, none on another" % (name, way))
        bad = [(c.param.name, c.channel, c.cc) for c in cells if not ((c.channel == 13 and c.cc in CH14_CCS) or (c.channel == 12 and c.cc in CH13_CCS)
                                                                        or (c.channel == 11 and c.cc in CH12_CCS and name == "sagga_live")
                                                                        or (c.channel == 11 and c.cc in MOD_CH12 and name == "sagga_mod")
                                                                        or (c.channel == 11 and c.cc in REMOTE_CH12 and name == "sagga_remote")
                                                                        or (c.channel == 11 and c.cc in MUTES_CH12 and name == "sagga_mutes")
                                                                        or (c.channel == 12 and c.cc == 0 and c.param.name.startswith("lfo_sw")))]   # (the LFO switches send notes)
        check(not bad, "%s: every cell a CC the FM-1 answers on channel 13 or 14 (%s)" % (name, bad[:4]))
        want = "0.35.0" if name == "sagga_live" else "0.34.2"
        check(cls.VERSION == want and cls.NAME.startswith("SAGGA ") and len(cls.HELP) > 100 and "WIDE (0.34.2)" in cls.HELP,
              "%s: name, version (0.34.2: the six pages wide; 0.35.0: SAGGA Live's THEORY), help - which says the page is wide and how to have "
              "it tall (%s)" % (name, cls.VERSION))
        p = cls()
        trig = [c for c in cells if c.param.__class__.__name__ == "Button" and c.param.trigger]
        if trig:
            c = trig[0]
            p.on_param_change(c.param.name, True)
            check(p.ccs == [(c.channel, c.cc, 127), (c.channel, c.cc, 0)] and p.get_param(c.param.name) is False, "%s: a trigger presses and lets go (%s)" % (name, p.ccs))
        held = [c for c in cells if c.param.__class__.__name__ == "Button" and not c.param.trigger]
        if held and name in ("sagga_live", "sagga_mod"):   # 0.18 (Mod: 0.20.9): its switches are the FM-1's states: PANIC leaves them
            c = held[0]
            p.ccs = []
            p.on_param_change(c.param.name, True)
            p.panic()
            check(p.ccs == [(c.channel, c.cc, 127)], "%s: PANIC leaves the switches (%s)" % (name, p.ccs))
        elif held:
            c = held[0]
            p.ccs = []
            p.on_param_change(c.param.name, True)
            p.panic()
            check(p.ccs == [(c.channel, c.cc, 127), (c.channel, c.cc, 0)] and p.get_param(c.param.name) is False, "%s: a held button stays until PANIC lets it go (%s)" % (name, p.ccs))
    # 0.12: the pages speak on channel 13 (0-based 12) where the firmware's new commands are
    for name, ccs in (("sagga_motori", {33, 44, 49, 60, 112, 113, 69}), ("sagga_break", set(range(76, 92)) | {65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 107}),
                      ("sagga_mod", {92, 93, 94, 95, 96, 97, 101, 106, 108, 111, 114, 115, 116, 117, 118})):
        m, cls = load_plugin(name)
        got = {c.cc for p in cls.params if p.__class__.__name__ == "LayoutGrid" for c in p.cells if c.channel == 12}
        check(ccs <= got, "%s: the channel 13 commands it needs (%s missing)" % (name, sorted(ccs - got)))
    m, cls = load_plugin("sagga_break")
    p = cls()
    p.on_param_change("s4", True)
    check(p.ccs == [(12, 80, 127), (12, 80, 0)], "SAGGA Break: pad 5 = CC 80 on channel 13, pressed then let go (%s)" % p.ccs)
    m, cls = load_plugin("sagga_mod")
    p = cls()
    p.on_param_change("th_int", 100)
    check(p.ccs == [(12, 108, 100)] and p.get_param("th_int") == 64, "SAGGA Mod: a throw sends its value and the fader goes back to the middle (%s)" % p.ccs)
    p.ccs = []
    p.on_param_change("lfo_sw0", True); p.on_param_change("lfo_sw15", True); p.on_param_change("lfo_sw0", False)
    check(p.ccs == [("on", 12, 100, 127), ("on", 12, 115, 127), ("off", 12, 100)], "SAGGA Mod: L1 and L16 on, L1 off = notes 100 / 115 on channel 13 (%s)" % p.ccs)
    sw = [c for c in m.TALL.cells if c.param.name.startswith("lfo_sw")]
    check(len(sw) == 16 and all(c.row >= 10 for c in sw), "SAGGA Mod: sixteen switches on rows 10-13 of the tall page (0.28.1: under the eight lanes)")
    src = open(os.path.join(ROOT, "firmware", "src", "dinghy.c")).read()
    i = src.index("static const char *lfo_rate_name")
    fw = re.findall(r'"([^"]+)"', src[i:src.index("};", i)])
    check(m.RATE_LABELS == fw and len(fw) == 20, "SAGGA Mod: RATE has the FM-1's twenty rates, the triplets last (%s)" % m.RATE_LABELS[-4:])
    rk = [c for p2 in cls.params if p2.__class__.__name__ == "LayoutGrid" for c in p2.cells if c.param.name == "rate"]
    check(rk and rk[0].param.max == 19, "SAGGA Mod: the RATE knob goes to 19 (%s)" % (rk[0].param.max if rk else rk))
    # 0.28.1: SHAPE and DEST as the FM-1's (ENV and MOD ONLY since 0.20), the eight lanes, every cell's value back
    mc = {c.param.name: c for p2 in cls.params if p2.__class__.__name__ == "LayoutGrid" for c in p2.cells}
    for fn, labels, cell in (("lfo_shape_name", m.SHAPE_LABELS, "shape"), ("lfo_dest_name", m.DEST_LABELS, "dest")):
        i = src.index("static const char *%s" % fn)
        fwl = re.findall(r'"([^"]+)"', src[i:src.index("};", i)])
        check(labels == fwl and mc[cell].param.max == len(fwl) - 1, "SAGGA Mod: %s has the FM-1's %d names, the knob up to the last (%s, %s)" % (cell.upper(), len(fwl), labels[-2:], mc[cell].param.max))
    r2 = open(os.path.join(ROOT, "firmware", "src", "sagga_remote2.c")).read()
    check(re.search(r"case 96u:.*?l->dest = \(uint8_t\)\(v < SQ_LD_ALL \? v : \(uint32_t\)v \* SQ_LD_ALL / 128u\)", r2, re.S) is not None
          and re.search(r"case 93u: project\.lfo\[lfo_sel\]\.shape = \(uint8_t\)\(v < SQ_LFO_SHAPES", r2) is not None,
          "SAGGA Mod: the FM-1 takes every SHAPE (ENV) and every DEST (MOD ONLY) on CC 93 / 96")
    lanes = [(mc["lane%d" % i].channel, mc["lane%d" % i].cc) for i in range(8)]
    tall_mod = {c.param.name: c for c in m.TALL.cells}
    check(lanes == [(12, 101 + i) for i in range(6)] + [(11, 62), (11, 63)] and all(tall_mod["lane%d" % i].row == 3 + i // 2 for i in range(8)),
          "SAGGA Mod: LANE 1-6 on channel 13 CC 101-106, LANE 7 and 8 on channel 12 CC 62 / 63, rows 3-6 of the tall page (%s)" % lanes)
    tb = open(os.path.join(ROOT, "firmware", "src", "sagga_tablet.c")).read()
    check(re.search(r"case 62u: case 63u: tab_lane_base\(t, cc - 56u, v\);", tb) is not None and re.search(r"if \(cc >= 101u && cc < 107u\) \{ tab_lane_base\(t, cc - 101u, v\);", r2) is not None,
          "SAGGA Mod: the FM-1 takes channel 12 CC 62 / 63 as lanes 7 / 8, channel 13 CC 101-106 as lanes 1-6")
    p = cls()
    p.on_param_change("lane6", 30); p.on_param_change("lane7", 100)
    p.on_cc(11, 62, 11); p.on_cc(11, 63, 12)
    check(p.ccs == [(11, 62, 30), (11, 63, 100)] and p.get_param("lane6") == 11 and p.get_param("lane7") == 12,
          "SAGGA Mod: LANE 7 / 8 send channel 12 CC 62 / 63 and take the FM-1's values there (%s %s)" % (p.ccs, [p.get_param("lane6"), p.get_param("lane7")]))
    echo_own = {"FB_E_SWING": (11, 6), "FB_E_QUANT": (13, 6), "FB_E_PAT6": (12, 38), "FB_E_LANE1": (12, 101)}
    fbm = set(echo_own[b] if b in echo_own else (int(a.replace("TB_CH", "11")), int(b))
              for a, b in re.findall(r"\{(TB_CH|\d+), (\d+|FB_E_\w+), (?:0|FBF_SCALED)\}", tb))
    held = {(c.channel, c.cc) for c in mc.values() if c.param.__class__.__name__ in ("Knob", "Fader") or (c.param.__class__.__name__ == "Button" and c.cc)}
    check(held - fbm == {(12, cc) for cc in range(108, 112)}, "SAGGA Mod: every knob, lane and switch gets the FM-1's value back, the THROWS spring back on their own (%s)" % sorted(held - fbm))
    # 0.32.1: SAGGA Remote reaches the 32 scenes and the 16 snapshots
    m, cls = load_plugin("sagga_remote")
    rc = {c.param.name: c for c in [q for q in cls.params if q.__class__.__name__ == "LayoutGrid"][0].cells}
    lv = open(os.path.join(ROOT, "firmware", "src", "sagga_live.c")).read()
    hdr2 = open(os.path.join(ROOT, "firmware", "src", "sagga_seq_core.h")).read()
    scenes, snaps = int(re.search(r"#define SQ_SCENES\s+(\d+)u", hdr2).group(1)), int(re.search(r"#define SQ_SNAPS\s+(\d+)u", hdr2).group(1))
    check(rc["morph_to"].param.max == scenes - 1 and len(m.SCENE_LABELS) == scenes and m.SCENE_LABELS[-1] == "SC%d" % scenes,
          "SAGGA Remote: MORPH TO holds the FM-1's %d scenes (%s, %s)" % (scenes, rc["morph_to"].param.max, m.SCENE_LABELS[-1]))
    check((rc["scene_bank"].channel, rc["scene_bank"].cc, rc["scene_bank"].param.max) == (11, 37, scenes // 8 - 1) and len(m.SCENE_BANKS) == scenes // 8
          and (rc["snap_bank"].channel, rc["snap_bank"].cc, rc["snap_bank"].param.max) == (11, 39, snaps // 8 - 1) and len(m.SNAP_BANKS) == snaps // 8,
          "SAGGA Remote: SCENES on channel 12 CC 37 (a bank of eight for each of the %d scenes), SNAPS on CC 39 (of the %d snapshots)" % (scenes, snaps))
    check(re.search(r"case 37u:.*?tab_scene_bank = ", tb, re.S) is not None and re.search(r"case 39u:.*?tab_snap_bank = ", tb, re.S) is not None
          and "scene_recall((uint8_t)(tab_scene_bank * 8u + cc - 40u))" in lv and "snap_recall((uint8_t)(tab_snap_bank + cc - 106u))" in lv
          and "snap_store((uint8_t)(tab_snap_bank + cc - 12u))" in lv,
          "SAGGA Remote: the FM-1 takes the banks on channel 12 CC 37 / 39, and SCENE, SNAP and STORE 1-8 are the bank's")
    check({(11, 37), (11, 39), (13, 2)} <= fbm and "project.live.morph_b < SQ_SCENES ? project.live.morph_b : 255u" in tb,
          "SAGGA Remote: the banks and MORPH TO (every scene) come back from the FM-1")
    p = cls()
    p.on_param_change("scene_bank", 2); p.on_param_change("snap_bank", 1); p.on_param_change("morph_to", 31)
    p.on_cc(11, 37, 1); p.on_cc(11, 39, 0); p.on_cc(13, 2, 20)
    check(p.ccs == [(11, 37, 2), (11, 39, 1), (13, 2, 31)] and (p.get_param("scene_bank"), p.get_param("snap_bank"), p.get_param("morph_to")) == (1, 0, 20),
          "SAGGA Remote: SCENES, SNAPS and MORPH TO send their value and take the FM-1's (%s %s)" % (p.ccs, (p.get_param("scene_bank"), p.get_param("snap_bank"), p.get_param("morph_to"))))
    m, cls = load_plugin("sagga_motori")
    p = cls()
    p.on_param_change("p3", 5)
    p.on_param_change("l0", 32)
    p.on_param_change("m1", True)
    check(p.ccs == [(12, 36, 5), (12, 49, 32), (13, 49, 127), (13, 49, 0)], "SAGGA Motori: track 4 pattern 6 (ch 13 CC 36), track 1 length 32, MUTE 2 on ch 14 (%s)" % p.ccs)
    # 0.28: twelve tracks - Motori's rows, Live's TRACK and mutes, the Mutes page: tracks 1-12, nothing for 13-16
    # (0.31: on the Mutes page the CCs of 13-16 are the four GROUPS, below)
    for name, want in (("sagga_motori", 12), ("sagga_live", 12), ("sagga_mutes", 12)):
        m2, cls2 = load_plugin(name)
        cells2 = [c for p2 in cls2.params if p2.__class__.__name__ == "LayoutGrid" for c in p2.cells]
        mutes = [c for c in cells2 if re.match(r"^MUTE \d+$", plain(c.param.label))]
        tk = [c for c in cells2 if c.param.label == "TRACK"]
        far = [(c.channel, c.cc) for c in cells2 if ((c.channel == 13 and (60 <= c.cc <= 63 or 76 <= c.cc <= 79 or 102 <= c.cc <= 105))
               or (c.channel == 12 and (45 <= c.cc <= 48 or 61 <= c.cc <= 64)) or (c.channel == 11 and 52 <= c.cc <= 55))
               and not (name == "sagga_mutes" and c.param.name[:2] in ("mg", "kg", "rg"))]
        check(len(mutes) == want and all(t.param.max == 11 and len(t.param.labels) == 12 for t in tk) and not far,
              "0.28 %s: twelve MUTES, TRACK 1-12, nothing for tracks 13-16 (%d %s %s)" % (name, len(mutes), [(t.param.max, len(t.param.labels)) for t in tk], far))
    # 0.31: the Mutes page's GROUPS - MUTE, KILL, RETRIG of the drums, the bass, the melodic ones, all: the CCs of tracks 13-16
    m2, cls2 = load_plugin("sagga_mutes")
    cg = {c.param.name: c for c in m2.TALL.cells}                     # (the rows and the labels of the tall page; the wide one: pages_tests)
    want = {}
    for g in range(4):
        want["mg%d" % g] = (13, 60 + g, True)
        want["kg%d" % g] = (13, 76 + g, False)
        want["rg%d" % g] = (13, 102 + g, True)
    got = {k: (cg[k].channel, cg[k].cc, cg[k].param.trigger) for k in want if k in cg}
    labels = [cg[k].param.label for k in ("mg0", "mg1", "mg2", "mg3", "kg0", "kg3", "rg1")] if all(k in cg for k in want) else None
    check(got == want and labels == ["MUTE DRUMS", "MUTE BASS", "MUTE MELODIC", "ALL ON", "KILL DRUMS", "KILL ALL BUT T", "RETRIG BASS"]
          and [cg["mg%d" % g].row for g in range(4)] == [4] * 4 and [cg["kg%d" % g].row for g in range(4)] == [12] * 4 and [cg["rg%d" % g].row for g in range(4)] == [16] * 4,
          "0.31 SAGGA Mutes: under each twelve, a row of the four GROUPS - MUTE (CC 60-63, the fourth ALL ON), KILL held (76-79, the fourth "
          "all but the tablet's track), RETRIG (102-105) (%s %s)" % (sorted(set(want.items()) ^ set(got.items()))[:4], labels))
    # 0.33: the SOLOS, under the mutes - taps on the tablet's channel (12: channel 14 has no number left): the twelve tracks'
    # CC 64-75, the groups' 76-78, NO SOLO 79
    wants = {"s%d" % i: (11, 64 + i, True) for i in range(12)}
    wants.update({"sg%d" % g: (11, 76 + g, True) for g in range(4)})
    gots = {k: (cg[k].channel, cg[k].cc, cg[k].param.trigger) for k in wants if k in cg}
    check(gots == wants and [cg["s%d" % i].row for i in (0, 4, 8)] == [5, 6, 7] and [cg["sg%d" % g].row for g in range(4)] == [8] * 4
          and [cg["sg%d" % g].param.label for g in range(4)] == ["SOLO DRUMS", "SOLO BASS", "SOLO MELODIC", "NO SOLO"] and cg["s11"].param.label == "SOLO 12",
          "0.33 SAGGA Mutes: SOLO 1-12 under the mutes (rows 5-7) and a row of the groups' solos with NO SOLO - on channel 12, CC 64-79 (%s)"
          % sorted(set(wants.items()) ^ set(gots.items()))[:4])
    p = cls2()
    p.on_param_change("mg0", True)
    p.on_param_change("kg1", True)
    p.on_param_change("rg2", True)
    p.panic()
    check(p.ccs == [(13, 60, 127), (13, 60, 0), (13, 77, 127), (13, 104, 127), (13, 104, 0), (13, 77, 0)],
          "0.31 SAGGA Mutes: MUTE DRUMS tapped, KILL BASS held, RETRIG MELODIC tapped, PANIC lets the KILL go (%s)" % p.ccs)
    m, cls = load_plugin("sagga_live")
    p = cls()
    p.on_param_change("track", 4); p.on_param_change("pattern", 2); p.on_param_change("m3", True); p.on_param_change("cook", True)
    p.on_param_change("arp_rate", 0); p.on_param_change("keep", True)
    check(p.ccs == [(12, 112, 4), (11, 3, 2), (11, 43, 127), (11, 26, 127), (11, 26, 0), (11, 22, 0), (13, 85, 127), (13, 85, 0)],
          "SAGGA Live: TRACK 5 (ch 13), PATTERN 3, MUTE 4, COOK, RATE 1/4 on ch 12, KEEP on ch 14 (%s)" % p.ccs)
    cells = [c for p2 in cls.params if p2.__class__.__name__ == "LayoutGrid" for c in p2.cells]
    keys = [(c.channel, c.cc) for c in cells]
    check(len(keys) == len(set(keys)), "SAGGA Live: every cell its own channel and CC (the FM-1's values come back to one)")
    fwsrc = open(os.path.join(ROOT, "firmware", "src", "sagga_tablet.c")).read()
    echo_own = {"FB_E_SWING": (11, 6), "FB_E_QUANT": (13, 6), "FB_E_PAT6": (12, 38), "FB_E_LANE1": (12, 101)}   # (0.20.6: sent back on ch 12 CC 33-36)
    fb = set(echo_own[b] if b in echo_own else (int(a.replace("TB_CH", "11")), int(b))
             for a, b in re.findall(r"\{(TB_CH|\d+), (\d+|FB_E_\w+), (?:0|FBF_SCALED)\}", fwsrc))
    knobs = {(c.channel, c.cc) for c in cells if c.param.__class__.__name__ == "Knob" or (c.param.__class__.__name__ == "Button" and not c.param.trigger)}
    check(knobs - fb <= {(11, cc) for cc in range(40, 56)}, "SAGGA Live: every knob and switch gets the FM-1's value back (%s missing)" % sorted(knobs - fb - {(11, cc) for cc in range(40, 56)}))
    d = {c.param.name: c.param for c in cells}
    src = open(os.path.join(ROOT, "firmware", "src", "dinghy.c")).read()
    i = src.index("static const char *chord_name")
    check(m.ARP_LABELS == re.findall(r'"([^"]+)"', src[i:src.index("};", i)]), "SAGGA Live: ARP names as the FM-1's")
    core = open(os.path.join(ROOT, "firmware", "src", "sagga_seq_core.c")).read()
    i = core.index("const char *sq_chord_shape_name")
    check(m.CHORD_LABELS == re.findall(r'"([^"]+)"', core[i:core.index("};", i)]) and d["chord"].max == 35, "SAGGA Live: the 36 CHORD shapes as the FM-1's (0.29: four more)")
    gsrc = core[core.index("GROOVE_NAME[SQ_GROOVES] = {"):]
    check(m.GROOVE_LABELS == re.findall(r'"([^"]+)"', gsrc[:gsrc.index("};")]) and d["groove"].max == 12, "SAGGA Live: the 13 GROOVEs as the FM-1's (0.29: MALI, DEMBOW, BROKEN)")
    dsrc = open(os.path.join(ROOT, "firmware", "src", "dinghy.c")).read()
    msrc = dsrc[dsrc.index("MFX_NAME[SQ_MFXS] = {"):]
    check(m.MFX_LABELS == re.findall(r'"([^"]+)"', msrc[:msrc.index("};")]) and d["mfx"].max == 11, "SAGGA Live: the 11 MIDI FX as the FM-1's (0.29: ROLL, ACCENT)")
    i = core.index("GROOVE_NAME[SQ_GROOVES]")
    check(m.GROOVE_LABELS == re.findall(r'"([^"]+)"', core[i:core.index("};", i)]), "SAGGA Live: GROOVE names as the FM-1's")
    check(m.RATE_LABELS == ["1/4", "1/2", "ROLL", "1", "2", "3", "4"] and d["arp_rate"].max == 6, "SAGGA Live: RATE in the FM-1's knob order")
    # 0.35: THEORY's four knobs (0.23-0.34: the engines' SOURCE, the next seed, the track's seed and variation), as
    # sagga_tablet.c takes them - the value itself, 0..100 - and gives them back
    th = {n: (c.channel, c.cc, c.param.min, c.param.max, c.param.default) for c in cells for n in [c.param.name] if n in ("density", "listen", "mutate", "tension")}
    tab = fwsrc[fwsrc.index("case 56u: case 57u: case 58u: case 59u:"):]
    check(th == {"density": (11, 56, 0, 100, 50), "listen": (11, 57, 0, 100, 0), "mutate": (11, 58, 0, 100, 0), "tension": (11, 59, 0, 100, 50)}
          and "tl_set((uint8_t)(cc - 56u), v);" in tab[:tab.index("return;\n    case 62u")]
          and all(re.search(r"case %d: return th_legacy \? .* : project\.tl\.%s;" % (cc, k), fwsrc) for cc, k in ((56, "density"), (57, "listen"), (58, "mutate"), (59, "tension"))),
          "SAGGA Live: DENSITY, LISTEN, MUTATE, TENSION on channel 12 CC 56-59 (0-100; 50, 0, 0, 50: as written), which the FM-1 takes and gives back (%s)" % th)
    ln = {n: (c.channel, c.cc, c.param.trigger) for c in cells for n in [c.param.name] if n in ("shorter", "longer")}
    check(ln == {"shorter": (11, 60, True), "longer": (11, 61, True)} and re.search(r"case 60u: lengths_ask\(-1\);", fwsrc) and re.search(r"case 61u: lengths_ask\(1\);", fwsrc),
          "SAGGA Live (0.25): SHORTER and LONGER, two taps on channel 12 CC 60 / 61, which the FM-1 takes (%s)" % ln)
    check(d["density"].labels == d["tension"].labels == m.SIGNED_LABELS and m.SIGNED_LABELS[0] == "-50" and m.SIGNED_LABELS[50] == "0"
          and m.SIGNED_LABELS[100] == "+50" and not d["listen"].labels and not d["mutate"].labels,
          "SAGGA Live: DENSITY and TENSION shown -50 .. +50 as the FM-1 says them (0: as written), LISTEN and MUTATE 0-100")
    m, cls = load_plugin("sagga_mod")
    g = [c for p2 in cls.params if p2.__class__.__name__ == "LayoutGrid" for c in p2.cells if c.param.name == "genre"][0]
    check(g.param.max == 21 and m.GENRE_LABELS[21] == "MERENGUE" and m.GENRE_LABELS[14] == "BALANI" and m.GENRE_LABELS[11:13] == ["DUB", "HYPERPOP"],
          "SAGGA Mod: GENRE reaches MERENGUE (0.29: 22 genres; 0.38: DUB and HYPERPOP in EXPERIMENT's and ELECTRO's places)")
    beats = open(os.path.join(ROOT, "firmware", "src", "sagga_beats_data.h")).read()
    names = re.search(r'GENRE_NAME\[SQ_GENRES\] = \{([^}]*)\}', beats).group(1)
    check([x.strip().strip('"') for x in names.split(",")] == m.GENRE_LABELS, "SAGGA Mod: the genres with the FM-1's names, in its order")
    pr = [c for p2 in cls.params if p2.__class__.__name__ == "LayoutGrid" for c in p2.cells if c.param.name == "prog"][0]
    hdr = open(os.path.join(ROOT, "firmware", "src", "sagga_seq_core.h")).read()
    lib = int(re.search(r"#define SQ_LIB_PROGS (\d+)u", hdr).group(1))
    check(pr.param.max == 12 and pr.cc == 117 and m.PROG_LABELS[lib - 1] == "PROG 8" and m.PROG_LABELS[lib] == "USER 1" and m.PROG_LABELS[12] == "DICE/PI"
          and len(m.PROG_LABELS) == lib + 4 + 1, "SAGGA Mod: PROGRESSION, the genre's eight (0.29), the player's four, DICE/PI: the FM-1's 0..12 (%d)" % pr.param.max)
    for k in [k for k in list(sys.modules) if k.startswith("raspimidihub")]:
        del sys.modules[k]


def bsp_learn(p):
    """LEARN: the 16 encoders (CC 10-25 on channel 1, each sent twice: the second is not a new one), then the 16 pads
    (notes 36-51 on channel 10)"""
    p.on_param_change("learn", True)
    for i in range(16):
        p.on_cc(0, 10 + i, 60); p.on_cc(0, 10 + i, 61)
    for i in range(16):
        p.on_note_on(9, 36 + i, 100); p.on_note_off(9, 36 + i)


def bsp_tests():
    """0.20 SAGGA BeatStep: its encoders are SAGGA Live's knobs, its actions commands the FM-1 answers; LEARN, then the
    encoders (ABSOLUTE, RELATIVE) and the pads (MUTE 1-12, ACTIONS)"""
    stub_hub()
    m, cls = load_plugin("sagga_bsp")
    ml, lcls = load_plugin("sagga_live")
    knobs = {c.param.label: (c.channel, c.cc, c.param.min, c.param.max) for c in ml.TALL.cells if c.param.__class__.__name__ == "Knob"}   # (the labels of the tall page: the wide one shortens two)
    check(len(m.ENCODERS) == 16 and all(knobs.get(lab) == (ch, cc, lo, hi) for lab, ch, cc, lo, hi in m.ENCODERS),
          "SAGGA BeatStep: the 16 encoders are SAGGA Live's knobs (%s)" % [e for e in m.ENCODERS if knobs.get(e[0]) != e[1:]])
    bad = [a for a in m.ACTIONS if not ((a[1] == 11 and a[2] in CH12_CCS) or (a[1] == 13 and a[2] in CH14_CCS) or (a[1] == 12 and a[2] in CH13_CCS))]
    check(len(m.ACTIONS) == 16 and not bad, "SAGGA BeatStep: every action a command the FM-1 answers (%s)" % bad)
    check(cls.VERSION == "0.29" and cls.NAME == "SAGGA BeatStep" and len(cls.HELP) > 100, "SAGGA BeatStep: name, version, help")
    p = cls()
    p.on_start()
    bsp_learn(p)
    mp = p.get_param("bsp_map")
    check(mp["enc"][0] == [0, 10] and mp["enc"][15] == [0, 25] and mp["pad"][0] == ["n", 9, 36] and mp["pad"][15] == ["n", 9, 51] and p.displays.get("learned") == 32,
          "SAGGA BeatStep: LEARN finds the 16 encoders, then the 16 pads (%s %s)" % (mp, p.displays))
    p.ccs = []
    p.on_cc(0, 10, 127); p.on_cc(0, 11, 0); p.on_cc(0, 11, 1); p.on_cc(0, 18, 64)
    p.on_note_on(9, 40, 100); p.on_note_off(9, 40)
    p.on_note_on(9, 47, 100); p.on_note_off(9, 47); p.on_note_on(9, 48, 100); p.on_note_off(9, 48)
    check(p.ccs == [(12, 112, 11), (11, 3, 0), (11, 9, 6), (13, 52, 127), (13, 52, 0), (13, 59, 127), (13, 59, 0)],   # (0.29: eleven effects)
          "SAGGA BeatStep: TRACK 12 (0.28: the last), PATTERN 1 (once), MIDI FX halfway, pad 5 = MUTE 5, pad 12 = MUTE 12, pad 13 nothing (%s)" % p.ccs)
    p.set_param("pads", "ACTIONS"); p.set_param("encoders", "RELATIVE")
    p.ccs = []
    p.on_note_on(9, 37, 100); p.on_note_off(9, 37)                     # FILL held
    p.on_note_on(9, 49, 100); p.on_note_on(9, 49, 100)                 # MUTE (the tablet's track) on, off
    p.on_note_on(9, 38, 100)                                           # FX GO
    p.on_cc(0, 12, 66); p.on_cc(0, 12, 63)                             # LENGTH: from 32, +2, -1
    check(p.ccs == [(13, 23, 127), (13, 23, 0), (11, 1, 127), (11, 1, 0), (11, 11, 127), (11, 11, 0), (11, 4, 34), (11, 4, 33)],
          "SAGGA BeatStep: ACTIONS FILL held, MUTE twice, FX GO; RELATIVE LENGTH +2 -1 (%s)" % p.ccs)
    for k in [k for k in list(sys.modules) if k.startswith("raspimidihub")]:
        del sys.modules[k]


def echo_tests():
    """0.20.6: four cells whose own CC a MIDI 2.0 page never gets back from the FM-1 (CC 6 / 38: Data Entry, 101: RPN):
    the FM-1 sends them on channel 12 CC 33-36 (firmware/src/sagga_tablet.c FB_E_*) and the page takes them there"""
    import re
    src = open(os.path.join(ROOT, "firmware", "src", "sagga_tablet.c")).read()
    fw = dict(re.findall(r"FB_E_(\w+) = (\d+)", src))
    want = [("sagga_live", "swing", fw.get("SWING"), (11, 6), 61), ("sagga_remote", "quant", fw.get("QUANT"), (13, 6), 4),
            ("sagga_motori", "p5", fw.get("PAT6"), (12, 38), 3), ("sagga_mod", "lane0", fw.get("LANE1"), (12, 101), 77)]
    stub_hub()
    for name, cell, echo, own, v in want:
        m, cls = load_plugin(name)
        p = cls()
        c = [x for x in p._cells.values() if x.param.name == cell][0]
        check(echo is not None and (c.channel, c.cc) == own, "%s %s: its own CC is channel %d CC %d, the FM-1's echo CC %s" % (name, cell, own[0] + 1, own[1], echo))
        p.on_cc(11, int(echo), v)
        check(p.get_param(cell) == v, "%s: channel 12 CC %s from the FM-1 is the cell %s (%s)" % (name, echo, cell, p.get_param(cell)))
        p.on_cc(own[0], own[1], v + 1)
        check(p.get_param(cell) == v + 1, "%s: its own CC still works too" % name)
        p.ccs = []
        p.on_param_change(cell, v)
        check(p.ccs and p.ccs[0][:2] == own, "%s: the page still sends %s on its own CC (%s)" % (name, cell, p.ccs[:1]))
    check(len(set(fw.values())) == 4 and all(33 <= int(x) <= 39 for x in fw.values()),
          "the echoes on channel 12 CC 33-39, free there (the LIVE page's CCs: 1-32, 40-55) (%s)" % fw)


def wide_tests():
    """0.33: SAGGA Mutes Wide - the Mutes page for a tablet held sideways: the same cells and numbers in four rows of
    sixteen; and every button of every page has a light the hub's page can draw"""
    stub_hub()
    m, tall = load_plugin("sagga_mutes")
    mw, wide = load_plugin("sagga_mutes_wide")
    gt = [p for p in tall.params if p.__class__.__name__ == "LayoutGrid"][0]
    gw = [p for p in wide.params if p.__class__.__name__ == "LayoutGrid"][0]
    ct = {c.param.name: c for c in gt.cells}
    cw = {c.param.name: c for c in gw.cells}
    check(set(ct) == set(cw) and all((ct[k].channel, ct[k].cc, ct[k].param.trigger) == (cw[k].channel, cw[k].cc, cw[k].param.trigger) for k in ct),
          "SAGGA Mutes Wide: the cells of SAGGA Mutes, each with its channel, its CC, a tap or held as there (%s)"
          % sorted(k for k in set(ct) | set(cw) if k not in ct or k not in cw or (ct[k].channel, ct[k].cc) != (cw[k].channel, cw[k].cc))[:6])
    pos = [(c.col, c.row) for c in gw.cells]
    check((gw.cols, gw.rows) == (16, 4) and len(pos) == 64 == len(set(pos)) and all(1 <= x <= 16 and 1 <= y <= 4 for x, y in pos),
          "... four rows of sixteen, every cell its place (%d x %d, %d cells)" % (gw.cols, gw.rows, len(pos)))
    rows = {"m": 1, "s": 2, "k": 3, "r": 4}
    check(all(cw["%s%d" % (p, i)].row == r and cw["%s%d" % (p, i)].col == i + 1 for p, r in rows.items() for i in range(12))
          and all(cw["%sg%d" % (p, g)].row == r and cw["%sg%d" % (p, g)].col == 13 + g for p, r in rows.items() for g in range(4)),
          "... a row of MUTES, of SOLOS, of KILLS, of RETRIGS: the twelve tracks, then the four groups")
    check(wide.NAME == "SAGGA Mutes Wide" and wide.VERSION == "0.33" and len(wide.HELP) > 100 and max(len(c.param.label) for c in gw.cells) <= 10,
          "... its name, its help, labels short enough for sixteen in a row (%s)" % sorted((c.param.label for c in gw.cells), key=len)[-2:])
    p = wide()
    p.on_param_change("s3", True)
    p.on_param_change("k1", True)
    p.on_param_change("rg3", True)
    p.panic()
    check(p.ccs == [(11, 67, 127), (11, 67, 0), (13, 65, 127), (13, 105, 127), (13, 105, 0), (13, 65, 0)],
          "... SOLO 4 a tap on channel 12, KILL 2 held until PANIC, RTRG ALL a tap (%s)" % p.ccs)
    drawn = ("green", "yellow", "red", "blue")              # (RaspiMIDIHub's style.css: .rubber-btn.active .btn-led.<colour>)
    bad = []
    for name in PLUGINS + ("sagga_mutes_wide",):
        mm, cls = load_plugin(name)
        for g in [x for x in cls.params if x.__class__.__name__ == "LayoutGrid"]:
            bad += [(name, c.param.name, c.param.color) for c in g.cells if c.param.__class__.__name__ == "Button" and c.param.color not in drawn]
    check(not bad, "every button's light is one of the four the hub's page draws - green, yellow, red, blue (the first 0.33 had the "
                   "solos orange: a button whose light never came on) (%s)" % bad[:4])


# 0.34.2: the pages' TALL grids as 0.34.1 had them - (columns, rows, cells, a digest of every cell's name, place, span,
# label, channel, CC and kind): a page that is put back to tall is the page it was. 0.35: SAGGA Live's row 10 is THEORY's
# four knobs (0.34.1: the engines' SOURCE, seeds and variation) - the rest of it as it was
TALL_0341 = {"sagga_remote": (4, 19, 71, "9e5f8ae883943362"), "sagga_mutes": (4, 16, 64, "70d10520437e4d1a"), "sagga_motori": (5, 13, 65, "8431818682e84bd7"),
             "sagga_break": (4, 7, 28, "a3c5b08980c4784e"), "sagga_mod": (4, 13, 39, "6e62eb16ddf1ea4b"), "sagga_live": (4, 14, 54, "5a72b9cfe244244f")}
MUTES_WIDE_033 = (16, 4, 64, "e6363ee4e9bef4e2")                         # SAGGA Mutes Wide as 0.33 drew it (its labels with plain spaces)
WIDE_GRID = {"sagga_remote": (12, 7), "sagga_mutes": (16, 4), "sagga_motori": (12, 6), "sagga_break": (12, 4), "sagga_mod": (12, 5), "sagga_live": (12, 5)}
# How wide a label is, in points: a letter's width at the 12 points the hub writes a label with, measured in Chrome
# with the hub's own style sheet and the system's font Inter (about an iPad's; Android's Roboto is some 6% narrower).
# The sum is a little more than the real width (no kerning: at most 3 points more on the labels of 0.34.2)
LETTER = {"A": 8.447, "B": 7.852, "C": 8.766, "D": 8.66, "E": 7.213, "F": 7.084, "G": 8.953, "H": 8.918, "I": 3.223, "J": 6.85, "K": 8.063, "L": 6.785,
          "M": 10.84, "N": 9.041, "O": 9.176, "P": 7.664, "Q": 9.176, "R": 7.723, "S": 7.699, "T": 7.746, "U": 8.93, "V": 8.447, "W": 12.103, "X": 8.186,
          "Y": 8.145, "Z": 7.547, "0": 7.57, "1": 4.881, "2": 7.319, "3": 7.412, "4": 7.752, "5": 7.295, "6": 7.441, "7": 7.014, "8": 7.424, "9": 7.441,
          " ": 3.375, "/": 4.324, "@": 11.59, "+": 7.94, "-": 5.52, ".": 3.457, "&": 7.729, "#": 7.6}
PAGE_WIDE, PAGE_PAD, CELL_GAP = 900.0, 12.0, 6.0                          # the hub's style.css: .main max-width, .controller-page padding, the grid's gap


def label_wide(label):
    return sum(LETTER.get(ch, 9.0) for ch in plain(label).upper())


def digest(g, spaces=False):
    import hashlib
    import json
    rows = sorted((c.param.name, c.col, c.row, c.span_cols, c.span_rows, plain(c.param.label) if spaces else c.param.label, c.channel, c.cc,
                   c.param.__class__.__name__) for c in g.cells)
    return (g.cols, g.rows, len(rows), hashlib.sha1(json.dumps(rows).encode()).hexdigest()[:16])


def pages_tests():
    """0.34.2: the six pages WIDE - for a tablet held sideways, where RaspiMIDIHub draws a page as wide as its cells ask
    and 900 points at the most: twelve cells a row fill it (a page of four columns is a strip in the middle of the
    screen, fourteen to nineteen rows long). The cells are the same, only their places change; the tall pages are
    still there, as they were, and a word in the Pi's sagga folder chooses"""
    stub_hub()
    mods = {}
    for name in PLUGINS:
        m, cls = load_plugin(name)
        mods[name] = m
        used = [p for p in cls.params if p.__class__.__name__ == "LayoutGrid"]
        check(len(used) == 1 and used[0] is m.WIDE and m.PAGES == "wide", "%s: the page is the wide one (one grid: the hub wants exactly one)" % name)
        mt, ct = load_plugin(name, "tall")
        usedt = [p for p in ct.params if p.__class__.__name__ == "LayoutGrid"]
        check(len(usedt) == 1 and usedt[0] is mt.TALL and mt.PAGES == "tall", "%s: with 'strette' in the Pi's sagga folder the page is the tall one" % name)
        check(digest(mt.TALL) == TALL_0341[name] == digest(m.TALL), "%s: the tall page is 0.34.1's, cell by cell (0.35: SAGGA Live's THEORY row apart) (%s)" % (name, digest(mt.TALL)))
        for word, want in ((None, "wide"), ("LARGHE\n", "wide"), (" Strette \n", "tall"), ("tall", "tall"), ("wide", "wide"), ("boh\n", "wide"), ("", "wide")):
            mw, cw = load_plugin(name, word)
            check(mw.PAGES == want, "%s: %r in pagine.txt (None: no file) -> the %s page (%s)" % (name, word, want, mw.PAGES))
        # the same cells either way: their names, their numbers, their kind and range; a label may be shorter on the wide page
        t = {c.param.name: c for c in m.TALL.cells}
        w = {c.param.name: c for c in m.WIDE.cells}

        def same(a, b):
            pa, pb = a.param, b.param
            return ((a.channel, a.cc, pa.__class__) == (b.channel, b.cc, pb.__class__)
                    and all(getattr(pa, k, None) == getattr(pb, k, None) for k in ("min", "max", "default", "labels", "trigger", "color", "vertical")))
        diff = sorted(k for k in set(t) | set(w) if k not in t or k not in w or not same(t[k], w[k]))
        check(not diff and len(w) == len(m.WIDE.cells) == len(m.TALL.cells), "%s: the wide page has the tall page's cells - name, channel, CC, kind, range, value names (%s)" % (name, diff[:6]))
        relabel = sorted(k for k in w if plain(w[k].param.label) != t[k].param.label)
        check(set(relabel) == set(getattr(m, "WIDE_LABELS", {})) and all(w[k].param.label == m.WIDE_LABELS[k].replace(" ", " ") or k in getattr(m, "WIDE_WRAP", ())
                                                                          for k in relabel),
              "%s: the labels of the wide page are the tall page's but those the page lists as shorter (%s)" % (name, relabel[:8]))
        check((m.WIDE.cols, m.WIDE.rows) == WIDE_GRID[name] and m.WIDE.rows == max(c.row for c in m.WIDE.cells),
              "%s: the wide page is %d cells a row, %d rows - none of them empty (%d x %d)" % ((name,) + WIDE_GRID[name] + (m.WIDE.cols, m.WIDE.rows)))
        # a label in one line, and no longer than its place: one in two lines pushes its knob or button down under its
        # neighbours', a longer one lies over the next label
        cell = (PAGE_WIDE - 2 * PAGE_PAD - (m.WIDE.cols - 1) * CELL_GAP) / m.WIDE.cols
        wrap = getattr(m, "WIDE_WRAP", ())
        breaks = sorted(c.param.label for c in m.WIDE.cells if " " in c.param.label and c.param.name not in wrap)
        long = sorted((c.param.label, round(label_wide(c.param.label), 1)) for c in m.WIDE.cells if c.param.name not in wrap
                      and label_wide(c.param.label) > c.span_cols * cell + (c.span_cols - 1) * CELL_GAP + (1.0 if m.WIDE.cols == 12 else 2.0))
        check(not breaks and not long, "%s: on the wide page a label stays in one line and in its cell, %.1f points (in two lines: %s; too long: %s)" % (name, cell, breaks[:4], long[:6]))
        check(m.WIDE.cols != 12 or any(c.param.__class__.__name__ == "Knob" and c.span_cols == 1 for c in m.WIDE.cells),
              "%s: a page of twelve has a knob in a single place (a knob asks 72 points: twelve of them are more than the hub's 900, so the page is drawn 900 wide "
              "whatever its labels are)" % name)
        # value names: the hub names a knob's values from its lowest (labels[value - min])
        odd = [(c.param.name, c.param.min, c.param.max, len(c.param.labels)) for c in m.TALL.cells if c.param.__class__.__name__ == "Knob" and c.param.labels
               and len(c.param.labels) != c.param.max - c.param.min + 1]
        check(not odd, "%s: a knob with value names has one for each value (%s)" % (name, odd))
    lv = {c.param.name: c for c in mods["sagga_live"].TALL.cells}
    check(lv["arp_oct"].param.labels == ["X1", "X2", "X3"] and (lv["arp_oct"].param.min, lv["arp_oct"].param.max) == (1, 3),
          "SAGGA Live: OCTAVES 1-3 are named X1 X2 X3 (until 0.34.1 the list began with an empty name: the hub names values from the lowest, so 1 was blank and 2 read X1)")
    # the lines that choose and place are the same text in the six pages
    texts = {}
    for name in PLUGINS:
        src = open(os.path.join(ROOT, "tools", "raspimidihub", name, "__init__.py")).read()
        a, b = src.find("# ---- TALL or WIDE (0.34.2)"), src.find("# ---- (the end of the lines that are the same in every SAGGA page)")
        texts[name] = src[a:b] if 0 <= a < b else None
    check(all(texts.values()) and len(set(texts.values())) == 1 and "def _pages():" in texts["sagga_live"] and "def _wide(" in texts["sagga_live"],
          "the lines that read the word and place the cells are the same in the six pages (a hub's plugin cannot share a file with another)")
    # a page whose wide drawing is wrong stays tall (never, with these tests: the hub must not lose a page for it)
    m = mods["sagga_live"]
    for rows, why in ((("track mode",), "cells with no place"), (m.WIDE_ROWS + ("track",), "a cell twice"), (("nope",) + m.WIDE_ROWS, "a name that is no cell"),
                      ((" ".join(c.param.name for c in m.TALL.cells),), "a row past the last column")):
        try:
            m._wide(m.CELLS, rows, 12)
            check(False, "_wide refuses %s" % why)
        except ValueError:
            check(True, "_wide refuses %s" % why)

    # SAGGA Live: the tall page's rows of four, three to a line, in their order; the twelve MUTES in a line
    w = {c.param.name: c for c in mods["sagga_live"].WIDE.cells}
    tall_rows = {}
    for c in mods["sagga_live"].TALL.cells:
        tall_rows.setdefault(c.row, []).append(c)
    blocks = [[c.param.name for c in sorted(tall_rows[r], key=lambda c: c.col)] for r in range(1, 12)]
    ok = all([(w[n].row, w[n].col) for n in blk] == [(1 + i // 3, 1 + 4 * (i % 3) + j) for j in range(len(blk))] for i, blk in enumerate(blocks))
    check(ok and [(w["m%d" % t].row, w["m%d" % t].col) for t in range(12)] == [(5, t + 1) for t in range(12)],
          "SAGGA Live wide: the tall page's eleven rows of four are groups of four, three to a line, in the same order; MUTE 1-12 one line, track 1 on the left")
    # SAGGA Remote: the scenes in one line, MORPH long, each STORE under its SNAP, the banks at the left of their row
    w = {c.param.name: c for c in mods["sagga_remote"].WIDE.cells}
    row = lambda names: [(w[n].row, w[n].col) for n in names]
    check(row(["play", "cont", "stopbar", "restart", "fill", "reload", "temp", "panic", "exit", "undo", "dice_keep", "muteq"]) == [(1, i + 1) for i in range(12)]
          and row(["loop4", "loop8", "loop16", "loop32", "rep4", "rep8", "rep16", "rep32", "bpm_dn", "bpm_up", "taptempo", "revert"]) == [(2, i + 1) for i in range(12)]
          and w["rep4"].col == w["loop4"].col + 4,
          "SAGGA Remote wide: the transport, FILL .. PANIC and EXIT LOOP .. MUTE QUEUE in the first line; the loops, the repeats, the tempo in the second")
    check(row(["scdn", "scup", "evolve", "freeze"] + ["sc%d" % i for i in range(8)]) == [(3, i + 1) for i in range(12)]
          and (w["scene_bank"].row, w["scene_bank"].col) == (4, 1) and (w["morph"].row, w["morph"].col, w["morph"].span_cols) == (4, 2, 6)
          and (w["morph_to"].row, w["morph_to"].col) == (4, 8) and row(["intensity", "gate", "swing", "filter"]) == [(4, 9 + i) for i in range(4)]
          and row(["transpose", "quant", "evo_amt", "heat"]) == [(5, 9 + i) for i in range(4)],
          "SAGGA Remote wide: SCENE - / + .. FREEZE and the eight scenes in one line; under them SCENES (which eight), MORPH six places wide, MORPH TO, the macros - and "
          "TRANSPOSE .. HEAT under the macros")
    check((w["snap_bank"].row, w["snap_bank"].col) == (5, 1) and row(["snap%d" % i for i in range(8)]) == [(6, i + 1) for i in range(8)]
          and row(["store%d" % i for i in range(8)]) == [(7, i + 1) for i in range(8)] and row(["harmony", "echo", "write", "take"]) == [(6, 9 + i) for i in range(4)]
          and row(["capture", "snd", "patches"]) == [(7, 9 + i) for i in range(3)],
          "SAGGA Remote wide: SNAPS (which eight) over SNAP 1; SNAP 1-8 in a line and each STORE under its SNAP; HARMONY, ECHO, WRITE LIVE, TAKE beside the snapshots, "
          "what is set up before (CC CAPTURE, SEND SOUND, PATCHES) in the last line")
    # SAGGA Motori: a column a track
    w = {c.param.name: c for c in mods["sagga_motori"].WIDE.cells}
    check(all((w["%s%d" % (x, t)].row, w["%s%d" % (x, t)].col) == (r + 1, t + 1) for r, x in enumerate("mplrk") for t in range(12))
          and [(w[n].row, w[n].col) for n in ("sel", "mode", "dice", "undo", "keep")] == [(6, i + 1) for i in range(5)]
          and w["p11"].param.label == "PAT 12" and w["l0"].param.label == "LEN 1" and w["p11"].param.labels == ["P%d" % (i + 1) for i in range(8)],
          "SAGGA Motori wide: a column a track, track 1 on the left - a row of MUTES, of PATTERNS (PAT), of LENGTHS (LEN), of RETRIGS, of KILLS; the tablet's track under them")
    # SAGGA Mod: the knobs in a line, the LFO switches in two lines of eight with the throws beside them, the lanes in two lines of four
    w = {c.param.name: c for c in mods["sagga_mod"].WIDE.cells}
    check([(w[n].row, w[n].col) for n in ("lfo", "lfo_on", "shape", "rate", "depth", "dest", "energy", "genre", "key", "prog", "harm")] == [(1, c) for c in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12)]
          and all((w["lfo_sw%d" % i].row, w["lfo_sw%d" % i].col) == (2 + i // 8, 1 + i % 8) for i in range(16))
          and [(w[n].row, w[n].col, w[n].span_cols) for n in ("th_int", "th_gate", "th_swing", "th_filt")] == [(2, 9, 2), (2, 11, 2), (3, 9, 2), (3, 11, 2)]
          and all((w["lane%d" % i].row, w["lane%d" % i].col, w["lane%d" % i].span_cols) == (4 + i // 4, 1 + 3 * (i % 4), 3) for i in range(8)),
          "SAGGA Mod wide: the LFO's six knobs and the MOSSE's five in a line; L1-L8 and L9-L16 under the LFO's, the four THROWS beside them; the eight lanes in two "
          "lines of four, three places each")
    # SAGGA Break: the pads where they were, twice as wide
    w = {c.param.name: c for c in mods["sagga_break"].WIDE.cells}
    t = {c.param.name: c for c in mods["sagga_break"].TALL.cells}
    check(all((w["s%d" % i].row, w["s%d" % i].col, w["s%d" % i].span_cols) == (t["s%d" % i].row, 2 * t["s%d" % i].col - 1, 2) for i in range(16))
          and (w["s0"].row, w["s0"].col) == (4, 1) and all(w[n].col >= 9 for n in w if not re.match(r"^s\d+$", n))
          and [(w[n].row, w[n].col) for n in ("chop", "rolls", "swap", "slices")] == [(4, 9 + i) for i in range(4)] and w["back"].span_cols == 2,
          "SAGGA Break wide: the sixteen pads four by four, slice 1 bottom left, as on the tall page - each two places wide; the moves beside them, the knobs in the last line")
    # SAGGA Mutes: SAGGA Mutes Wide's page, and SAGGA Mutes Wide the one 0.33 drew
    mw, wide = load_plugin("sagga_mutes_wide")
    gw = [p for p in wide.params if p.__class__.__name__ == "LayoutGrid"][0]
    a = sorted((c.param.name, c.col, c.row, c.span_cols, c.param.label, c.channel, c.cc, c.param.trigger, c.param.color) for c in mods["sagga_mutes"].WIDE.cells)
    b = sorted((c.param.name, c.col, c.row, c.span_cols, c.param.label, c.channel, c.cc, c.param.trigger, c.param.color) for c in gw.cells)
    check(a == b, "SAGGA Mutes wide is SAGGA Mutes Wide: every cell's place, label, numbers, light (%s)" % [x for x in a if x not in b][:3])
    check(digest(gw, spaces=True) == MUTES_WIDE_033 and all((" " in c.param.label) == (re.match(r"^[mskr]\d+$", c.param.name) is not None) for c in gw.cells),
          "SAGGA Mutes Wide is the page 0.33 drew; 0.34.2: the space in a track's label does not break (MUTE 10 is a point wider than its cell: in two lines its "
          "button sat lower than MUTE 11's), a group's still does (%s)" % (digest(gw, spaces=True),))
    for k in [k for k in list(sys.modules) if k.startswith("raspimidihub")]:
        del sys.modules[k]


def main():
    structural()
    bsp_tests()
    echo_tests()
    wide_tests()
    pages_tests()
    if not RMH or not os.path.isdir(os.path.join(RMH, "src", "raspimidihub")):
        print("sagga plugins: %d checks, %d failures (the hub's own host: skipped, RMH= a RaspiMIDIHub checkout)" % (N[0], len(FAILS)))
        return 1 if FAILS else 0
    for k in [k for k in sys.modules if k == "raspimidihub" or k.startswith("raspimidihub.")]:
        del sys.modules[k]                             # (the stand-in of the tests above: the hub's own from here on)
    sys.path.insert(0, os.path.join(RMH, "src"))
    sys.path.insert(0, os.path.join(RMH, "tests"))
    from raspimidihub.plugin_host.host import PluginHost
    import helpers

    d = tempfile.mkdtemp()
    for name in PLUGINS + ("sagga_bsp", "sagga_mutes_wide"):       # (0.33: the wide Mutes page with them)
        shutil.copytree(os.path.join(ROOT, "tools", "raspimidihub", name), os.path.join(d, name))
    host = PluginHost(plugins_dir=d)
    types = host.discover_plugins()
    check(set(types) == set(PLUGINS) | {"sagga_bsp", "sagga_mutes_wide"} and all(types[n]["kind"] == "controller" for n in PLUGINS + ("sagga_mutes_wide",))
          and types["sagga_bsp"]["kind"] != "controller",
          "the hub's plugin host finds the seven controllers and SAGGA BeatStep (%s)" % types)
    p, h = helpers.make_plugin(host._plugin_types["sagga_bsp"])     # 0.20: LEARN and the pads in the hub's own host
    p.on_start()
    bsp_learn(p)
    h.clear()
    p.on_cc(0, 13, 127)
    p.on_note_on(9, 36, 100)
    check(h.ccs == [(11, 5, 6), (13, 48, 127), (13, 48, 0)] and "bsp_map" in p._param_values and "bsp_map" not in p.tidy_param_values(),
          "SAGGA BeatStep in the hub: OCTAVE +3, pad 1 = MUTE 1; the hub keeps what LEARN found (%s)" % h.ccs)
    remote_cls, mutes_cls = host._plugin_types["sagga_remote"], host._plugin_types["sagga_mutes"]

    p, h = helpers.make_plugin(remote_cls)
    p.on_param_change("play", True)
    check(h.ccs == [(13, 20, 127), (13, 20, 0)] and p.get_param("play") is False, "PLAY: CC 20 on channel 14, pressed then let go (%s)" % h.ccs)
    h.clear()
    p.on_param_change("fill", True)
    p.on_param_change("fill", False)
    check(h.ccs == [(13, 23, 127), (13, 23, 0)], "FILL: on until pressed again (%s)" % h.ccs)
    h.clear()
    p.on_param_change("morph", 64)
    p.on_param_change("quant", 3)
    p.on_param_change("morph_to", 5)
    p.on_param_change("sc2", True)
    check(h.ccs == [(13, 1, 64), (13, 6, 3), (13, 2, 5), (13, 42, 127), (13, 42, 0)], "MORPH 64, QUANTISE BAR, MORPH TO 6, SCENE 3 (%s)" % h.ccs)
    h.clear()
    p.on_param_change("rep16", True)
    p._param_values["rep16"] = True
    p._param_values["morph"] = 64
    p.panic()
    check(h.ccs == [(13, 26, 127), (13, 26, 0)], "the hub's PANIC lets REPEAT go and leaves MORPH alone (%s)" % h.ccs)
    cells = remote_cls.params[1].cells
    ccs = sorted(c.cc for c in cells if c.channel == 13)        # (TAKE: CC 107 on channel 13, beside SNAP 2's on 14)
    pairs = {24, 25, 26, 27}                                    # LOOP (tap) and REP (held) share their CC
    check(all(ccs.count(c) == (2 if c in pairs else 1) for c in set(ccs)) and set(ccs) <= {1, 2, 4, 5, 6, 7, 8, 9, 10, 11} | set(range(20, 48)) | {85, 87, 88, 89} | set(range(12, 20)) | set(range(106, 120)) | {107},
          "every cell its own CC of the FM-1's map, LOOP and REP the same (%s)" % ccs)
    grid = remote_cls.params[1]
    pos = [(c.col + dx, c.row) for c in cells for dx in range(c.span_cols)]
    check(len(pos) == len(set(pos)) and all(1 <= x <= grid.cols and 1 <= y <= grid.rows for x, y in pos), "the cells fit the grid, none on another")
    h.clear()
    p.on_param_change("loop8", True)                           # LOOP 1/8: a tap (127, 0 at once)
    p.on_param_change("rep16", True)                           # REP 1/16: held until switched off
    p.on_param_change("rep16", False)
    p.on_param_change("exit", True)
    check(h.ccs == [(13, 25, 127), (13, 25, 0), (13, 26, 127), (13, 26, 0), (13, 89, 127), (13, 89, 0)], "LOOP 1/8 tapped, REP 1/16 held, EXIT (%s)" % h.ccs)
    h.clear()
    p.on_param_change("intensity", 84)
    p.on_param_change("transpose", 14)
    p.on_param_change("stopbar", True)
    p.on_param_change("restart", True)
    check(h.ccs == [(13, 7, 84), (13, 11, 14), (13, 87, 127), (13, 87, 0), (13, 88, 127), (13, 88, 0)], "INTENSITY, TRANSPOSE +2, STOP @BAR, RESTART (%s)" % h.ccs)
    d = {c.param.name: c.param for c in cells}
    check(d["transpose"].default == 12 and d["transpose"].labels[12] == "0" and d["transpose"].labels[0] == "-12" and all(d[k].default == 64 for k in ("intensity", "gate", "swing", "filter")),
          "the macros start at 64 and TRANSPOSE at 12: 0 on the FM-1")

    p, h = helpers.make_plugin(mutes_cls)
    p.on_param_change("m4", True)
    p.on_param_change("k11", True)
    check(h.ccs == [(13, 52, 127), (13, 52, 0), (13, 75, 127)], "MUTE 5: CC 52 pressed; KILL 12: CC 75 held (%s)" % h.ccs)
    h.clear()
    p.on_param_change("r2", True)
    check(h.ccs == [(13, 92, 127), (13, 92, 0)] and p.get_param("r2") is False, "RETRIG 3: CC 92 pressed (%s)" % h.ccs)
    # 0.18: what the FM-1 sends back moves the cells and sends nothing
    live_cls, mod_cls = host._plugin_types["sagga_live"], host._plugin_types["sagga_mod"]
    p, h = helpers.make_plugin(live_cls)
    p.on_cc(11, 20, 2)
    p.on_cc(11, 1, 127)
    p.on_cc(12, 112, 6)
    check(p.get_param("arp") == 2 and p.get_param("mute") is True and p.get_param("track") == 6 and not h.ccs,
          "SAGGA Live: the FM-1's ARP DOWN, MUTE, TRACK 7 move the cells, nothing goes out (%s %s %s %s)" % (p.get_param("arp"), p.get_param("mute"), p.get_param("track"), h.ccs))
    p, h = helpers.make_plugin(mod_cls)
    p.on_note_on(12, 104, 127)
    p.on_cc(12, 94, 10)
    check(p.get_param("lfo_sw4") is True and p.get_param("rate") == 10 and not h.ccs, "SAGGA Mod: the FM-1's LFO 5 on and its RATE come back (%s)" % h.ccs)
    p.on_note_off(12, 104)
    check(p.get_param("lfo_sw4") is False and not h.ccs, "SAGGA Mod: LFO 5 off comes back")
    # 0.20.6: the four echoes (channel 12 CC 33-36) in the hub's own host too
    for name, cell, echo, v in (("sagga_live", "swing", 33, 61), ("sagga_remote", "quant", 34, 4), ("sagga_motori", "p5", 35, 3), ("sagga_mod", "lane0", 36, 77)):
        p, h = helpers.make_plugin(host._plugin_types[name])
        p.on_cc(11, echo, v)
        check(p.get_param(cell) == v and not h.ccs, "%s in the hub's host: channel 12 CC %d from the FM-1 is the cell %s (%s)" % (name, echo, cell, p.get_param(cell)))
    print("sagga plugins: %d checks, %d failures" % (N[0], len(FAILS)))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
