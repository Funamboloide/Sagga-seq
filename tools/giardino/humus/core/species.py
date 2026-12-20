# SPDX-License-Identifier: GPL-3.0-only
"""The species library: genres as genetic material.

Each species describes how its organisms look in each role (ritmo, basso,
accordi, melodia, tappeto): drum lanes with layers, bass and chord rhythms,
lead behaviour, typical tempo, swing, phrase length, scale, chord
progressions and fills. Seeds are generated from these templates with small
variations, so two seeds of the same species are siblings, not clones.

Pattern strings: one character per step (see genome.py for the alphabet).
Layer numbers say in which order things enter: 0 first, higher later.
"""
from __future__ import annotations

import random
from typing import Any

from .genome import Genome, Lane, Step, drum_lane, melodic_lane, chord_lane
from . import names

# (degree, bars, chord size). Degrees are 0-based in the species scale.
P = list

SPECIES: dict[str, dict[str, Any]] = {}


def species(sid: str, **kw: Any) -> None:
    kw.setdefault("famiglia", "club")
    kw.setdefault("swing", 0.5)
    kw.setdefault("frase", 16)
    kw.setdefault("scala", "minore")
    kw.setdefault("fill", ["vuoto", "crash"])
    kw.setdefault("forma", 0.85)
    kw["id"] = sid
    SPECIES[sid] = kw


# ---------------------------------------------------------------- HOUSE ----
species("deep_house", nome="Deep House", famiglia="house", bpm=(118, 125, 122), swing=0.56, scala="dorico",
        progressioni=[P([(0, 2, 5), (3, 2, 5)]), P([(0, 2, 5), (5, 2, 4)]), P([(0, 1, 4), (6, 1, 4), (5, 1, 4), (4, 1, 4)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("clap", "....x.......x...", 1), ("openhat", "..o...o...o...o.", 1),
             ("hat", "o.g.o.g.o.g.o.g.", 2), ("shaker", "gogogogogogogogo", 3), ("perc", "...o..o....o.o..", 3)],
            [("kick", "X...X...X...X...", 0), ("clap", "....x.......x..g", 1), ("openhat", "..x...x...x...x.", 1),
             ("shaker", "oooooooooooooooo", 2), ("rim", "..g....g..g...g.", 3), ("perc", "......o...o.....", 3)],
        ],
        basso=[("R.....r...R..r..", 24, 0.6), ("R..R....R..5..r.", 24, 0.5), (".R..R...r.R...O.", 24, 0.45)],
        accordi=[("..x.....x.....x.", 0.32, 5, 62), ("x__.....x__.....", 0.9, 5, 62), ("x_______________", 0.95, 4, 60)],
        melodia=[("x...x..x......x.", "hook", 74), ("..x.x.....x.x...", "hook", 72)],
        tappeto=[("x_______________", 4, 58)],
        fill=["vuoto", "rullo_clap", "crash"])

species("house", nome="House", famiglia="house", bpm=(120, 128, 125), swing=0.54, scala="maggiore",
        progressioni=[P([(0, 2, 4), (5, 2, 4)]), P([(5, 1, 4), (3, 1, 4), (0, 1, 4), (4, 1, 4)]), P([(1, 2, 4), (4, 2, 4)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("clap", "....X.......X...", 1), ("openhat", "..x...x...x...x.", 1),
             ("hat", "x.o.x.o.x.o.x.o.", 2), ("shaker", "gogogogogogogogo", 3), ("tom", "..............o.", 3)],
            [("kick", "X...X...X...X...", 0), ("snare", "....x.......x...", 1), ("clap", "....x.......x...", 2),
             ("openhat", "..x...x...x...x.", 1), ("hat", "xxxxxxxxxxxxxxxx", 2), ("ride", "o.o.o.o.o.o.o.o.", 3)],
        ],
        basso=[("R.O.R.O.R.O.R.O.", 24, 0.35), ("R..R..R...R..O..", 24, 0.5), ("..R...R...R...R.", 24, 0.4)],
        accordi=[("x..x..x...x..x..", 0.35, 4, 64), ("..x...x...x...x.", 0.3, 4, 64), ("x_______x_______", 0.9, 4, 60)],
        melodia=[("x.x...x.x...x...", "hook", 76), ("xxxxxxxxxxxxxxxx", "arp", 76)],
        tappeto=[("x_______________", 4, 60)],
        fill=["rullo_snare", "vuoto", "crash"])

species("tech_house", nome="Tech House", famiglia="house", bpm=(124, 128, 126), swing=0.55, scala="minore",
        progressioni=[P([(0, 4, 3)]), P([(0, 2, 3), (6, 2, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("openhat", "..x...x...x...x.", 1), ("clap", "....x.......x...", 1),
             ("hat", "g.x.g.x.g.x.g.x.", 2), ("shaker", "gggggggggggggggg", 3), ("perc", "...o..o.......o.", 2),
             ("rim", ".g....g...g..g..", 3)],
        ],
        basso=[(".RR.RR.R.RR.RR.R", 24, 0.3), ("..R...RR..R...R5", 24, 0.35), ("R..RR..R.R..RR.r", 24, 0.3)],
        accordi=[("x...............", 0.25, 3, 60), ("..........x.....", 0.25, 3, 62)],
        melodia=[("x..x..x.........", "riff", 72)],
        tappeto=[("x_______________", 3, 58)],
        fill=["vuoto", "rullo_perc", "crash"])

species("afro_house", nome="Afro House", famiglia="africa", bpm=(118, 124, 122), swing=0.55, scala="dorico",
        progressioni=[P([(0, 2, 4), (6, 2, 4)]), P([(0, 2, 5), (3, 2, 4)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("shaker", "oxoxoxoxoxoxoxox", 1), ("perc", "..o..o...o..o.o.", 1),
             ("tom", "o.....o.o.....o.", 2), ("clap", "....x.......x...", 2), ("openhat", "..o...o...o...o.", 2),
             ("rim", "x..x..x...x..x..", 3)],
        ],
        basso=[("R...R.....R.R...", 24, 0.5), ("R..r...R..5...r.", 24, 0.45)],
        accordi=[("x_______........", 0.95, 4, 62), ("...x..x....x..x.", 0.3, 4, 64)],
        melodia=[("x.x..x..x.x..x..", "riff", 74), ("x...x...x..x....", "hook", 72)],
        tappeto=[("x_______________", 4, 58)],
        fill=["tom", "vuoto", "crash"])

species("amapiano", nome="Amapiano", famiglia="africa", bpm=(108, 115, 112), swing=0.57, scala="dorico",
        progressioni=[P([(1, 1, 5), (4, 1, 4), (0, 2, 5)]), P([(0, 2, 5), (3, 2, 5)])],
        ritmo=[
            # soft four, constant shaker, rim on 3/6/10/14
            [("kick", "o...o...o...o...", 0), ("shaker", "xoxoxoxoxoxoxoxo", 0), ("rim", "...x..x...x...x.", 1),
             ("openhat", "..o...o...o...o.", 2), ("perc", ".....o.....o..o.", 3), ("clap", "....g.......g...", 3)],
        ],
        # the log drum: syncopated, sliding bass on 0 3 7 10 13
        basso=[("R..R~..R~.R..R..", 24, 0.5), ("R..5..R...R..O..", 24, 0.45)],
        accordi=[("x..x...x..x...x.", 0.4, 5, 64), ("x_______..x_____", 0.9, 5, 62)],
        melodia=[("x...x.x.....x...", "hook", 79)],
        tappeto=[("x_______________", 5, 60)],
        fill=["tom", "vuoto"])

species("gqom", nome="Gqom", famiglia="africa", bpm=(120, 130, 126), swing=0.52, scala="frigio",
        progressioni=[P([(0, 4, 2)]), P([(0, 2, 3), (1, 2, 3)])],
        ritmo=[
            # broken, no steady four; toms carry the cycle
            [("kick", "X.....X...X..X..", 0), ("tom", "..o..o...o....o.", 1), ("clap", "........x.......", 2),
             ("hat", "....o.......o...", 2), ("perc", "...g......g...g.", 3)],
            # three-step: three kicks and a hole
            [("kick", "X...X...X.......", 0), ("tom", "..o.o..o..o.o.o.", 1), ("rim", "....x.......x..x", 2),
             ("shaker", "g.g.g.g.g.g.g.g.", 3), ("fx", "..............x.", 3)],
            # tresillo cycle 3-3-4-3-3
            [("kick", "X..X..X...X..X..", 0), ("tom", ".o...o..o...o..o", 1), ("clap", "....x.......x...", 2),
             ("perc", "..g.......g.....", 3)],
        ],
        basso=[("R.....R...R.....", 24, 0.7), ("R_______........", 24, 0.5)],
        accordi=[("x...............", 0.6, 2, 58), ("x_______........", 0.9, 3, 56)],
        melodia=[("x_______........", "sirena", 70), ("x..x..x.........", "riff", 68)],
        tappeto=[("x_______________", 2, 52)],
        fill=["tom", "vuoto", "silenzio"])

# --------------------------------------------------------------- TECHNO ----
species("techno", nome="Techno", famiglia="techno", bpm=(126, 135, 130), swing=0.51, scala="frigio",
        progressioni=[P([(0, 8, 3)]), P([(0, 4, 3), (6, 4, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("openhat", "..x...x...x...x.", 1), ("hat", "g.o.g.o.g.o.g.o.", 2),
             ("clap", "....o.......o...", 2), ("tom", "..g..g..g..g..g.", 3), ("ride", "..o...o...o...o.", 3)],
            [("kick", "X...X...X...X...", 0), ("hat", "oxoxoxoxoxoxoxox", 1), ("rim", "...x..x....x..x.", 2),
             ("perc", ".g...g...g...g..", 3), ("clap", "....x.......x...", 2)],
        ],
        basso=[("..R...R...R...R.", 24, 0.35), (".RRR.RRR.RRR.RRR", 24, 0.25), ("..R..RR...R..R.R", 24, 0.3)],
        accordi=[("x...............", 0.3, 3, 60), ("..x.......x.....", 0.25, 3, 62)],
        melodia=[("x.xx.x.xx.x.x.xx", "acido", 60), ("x...x...x...x...", "riff", 66)],
        tappeto=[("x_______________", 3, 56)],
        fill=["vuoto", "rullo_snare", "crash"])

species("hard_techno", nome="Hard Techno", famiglia="techno", bpm=(145, 160, 150), swing=0.5, scala="frigio",
        progressioni=[P([(0, 8, 2)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("perc", "..x...x...x...x.", 1), ("clap", "....x.......x...", 1),
             ("hat", "xxxxxxxxxxxxxxxx", 2), ("tom", ".g.g.g.g.g.g.g.g", 3), ("crash", "x...............", 3)],
        ],
        basso=[("..R...R...R...R.", 24, 0.3), (".R.R.R.R.R.R.R.R", 24, 0.2)],
        accordi=[("x...............", 0.2, 2, 58)],
        melodia=[("x.x.xx.x.x.x.xx.", "acido", 62)],
        tappeto=[("x_______________", 2, 52)],
        fill=["rullo_kick", "vuoto", "crash"])

species("trance", nome="Trance", famiglia="techno", bpm=(134, 142, 138), swing=0.5, scala="minore",
        progressioni=[P([(0, 2, 3), (5, 2, 3), (2, 2, 3), (6, 2, 3)]), P([(0, 2, 3), (3, 2, 3), (5, 2, 3), (6, 2, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("openhat", "..x...x...x...x.", 1), ("clap", "....x.......x...", 1),
             ("hat", "oxoooxoooxoooxoo", 2), ("ride", "x.x.x.x.x.x.x.x.", 3), ("crash", "x...............", 3)],
        ],
        basso=[(".RRR.RRR.RRR.RRR", 24, 0.25), ("..R...R...R...R.", 24, 0.35)],
        accordi=[("x.xx.xx.x.xx.xx.", 0.22, 3, 64), ("x_______x_______", 0.95, 3, 62)],
        melodia=[("xxxxxxxxxxxxxxxx", "arp", 76), ("x..x..x.x..x..x.", "hook", 79)],
        tappeto=[("x_______________", 4, 60)],
        fill=["rullo_snare", "vuoto", "crash"])

# ---------------------------------------------------------- BREAKS & UK ----
species("uk_garage", nome="UK Garage", famiglia="uk", bpm=(128, 136, 132), swing=0.6, scala="dorico",
        progressioni=[P([(0, 2, 5), (3, 2, 5)]), P([(0, 1, 5), (3, 1, 5), (6, 1, 4), (2, 1, 4)])],
        ritmo=[
            [("kick", "X.........X.....", 0), ("snare", "....X.......X...", 0), ("hat", "oxo.oxo.oxo.oxo.", 1),
             ("rim", "...g..g....g..g.", 2), ("openhat", "......o.......o.", 2), ("perc", ".......o.....o..", 3)],
            [("kick", "X......x..X.....", 0), ("clap", "....X.......X...", 0), ("shaker", "xoxoxoxoxoxoxoxo", 1),
             ("rim", ".g...g.g...g..g.", 2), ("openhat", "..o.......o.....", 3)],
        ],
        basso=[("R..R....R..R.5..", 24, 0.4), ("R~..O..R...R..r.", 24, 0.45)],
        accordi=[("...x.....x..x...", 0.3, 5, 64), ("x.....x.......x.", 0.35, 5, 62)],
        melodia=[("x.x..x...x.x....", "hook", 76)],
        tappeto=[("x_______________", 4, 60)],
        fill=["vuoto", "rullo_rim", "crash"])

species("drum_and_bass", nome="Drum & Bass", famiglia="uk", bpm=(170, 176, 174), swing=0.52, scala="minore",
        progressioni=[P([(0, 4, 4), (5, 4, 4)]), P([(0, 2, 3), (5, 2, 3), (3, 2, 3), (4, 2, 3)])],
        ritmo=[
            [("kick", "X.........X.....", 0), ("snare", "....X.......X...", 0), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("snare", "..g....g.g....g.", 2), ("ride", "o.o.o.o.o.o.o.o.", 3), ("shaker", "gogogogogogogogo", 3)],
            [("kick", "X.X.......X.....", 0), ("snare", "....X.......X...", 0), ("hat", "xoxoxoxoxoxoxoxo", 1),
             ("snare", ".g.....g..g..g..", 2), ("openhat", "......o.......o.", 3)],
        ],
        basso=[("R_______O_______", 24, 0.5), ("R______.R___r___", 24, 0.5), ("R..R..R...R..R..", 24, 0.5)],
        accordi=[("x_______________", 0.95, 4, 60), ("x.......x.......", 0.4, 4, 62)],
        melodia=[("x_______..x.....", "hook", 76)],
        tappeto=[("x_______________", 4, 58)],
        fill=["rullo_snare", "vuoto", "crash"])

species("jungle", nome="Jungle", famiglia="uk", bpm=(160, 172, 168), swing=0.53, scala="minore",
        progressioni=[P([(0, 4, 3), (6, 4, 3)])],
        ritmo=[
            # amen-style: kick 1 3 11 12, snare 5 8 10 13 16
            [("kick", "X.x.......Xx....", 0), ("snare", "....X..x.x..X..x", 0), ("ride", "x.x.x.x.x.x.x.x.", 1),
             ("snare", "......g.....g...", 2), ("hat", "..g...g...g...g.", 3), ("crash", "x...............", 3)],
        ],
        basso=[("R_______.......r", 24, 0.6), ("R___..R.____..O.", 24, 0.5)],
        accordi=[("x_______________", 0.95, 4, 60)],
        melodia=[("x_______x___....", "hook", 72)],
        tappeto=[("x_______________", 4, 58)],
        fill=["rullo_snare", "vuoto", "crash"])

species("dubstep", nome="Dubstep", famiglia="bass", bpm=(138, 142, 140), swing=0.5, scala="frigio",
        progressioni=[P([(0, 4, 2), (1, 4, 2)]), P([(0, 8, 2)])],
        ritmo=[
            # half time: kick on 1, snare on 3
            [("kick", "X.........x.....", 0), ("snare", "........X.......", 0), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("openhat", "......o.........", 2), ("perc", "...g......g...g.", 3), ("crash", "x...............", 3)],
        ],
        basso=[("R_______R___O___", 24, 0.5, "wobble"), ("R...R...R_R_O___", 24, 0.5, "wobble"), ("R__.R__.R_..O___", 24, 0.5, "wobble")],
        accordi=[("x_______________", 0.95, 2, 56)],
        melodia=[("x...........x...", "riff", 70)],
        tappeto=[("x_______________", 3, 54)],
        fill=["vuoto", "rullo_snare", "crash"])

species("trap", nome="Trap", famiglia="bass", bpm=(130, 150, 140), swing=0.5, scala="minore armonica",
        progressioni=[P([(0, 2, 3), (5, 2, 3)]), P([(0, 4, 3)])],
        ritmo=[
            [("kick", "X......X..X.....", 0), ("snare", "........X.......", 0), ("hat", "xxxxxxxrxxxxxxxx", 1),
             ("openhat", "..............o.", 2), ("perc", "......g.......g.", 3), ("clap", "........x.......", 2)],
        ],
        basso=[("R______~5_R.....", 24, 0.5), ("R_____..R_..O___", 24, 0.5)],
        accordi=[("x_______________", 0.95, 3, 60), ("x.......x.......", 0.6, 3, 62)],
        melodia=[("x.x...x.x...x.x.", "riff", 76), ("x__x__x_x__x____", "hook", 74)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_hat", "vuoto"])

species("footwork", nome="Footwork / Juke", famiglia="bass", bpm=(156, 162, 160), swing=0.5, scala="minore",
        progressioni=[P([(0, 2, 4), (5, 2, 4)])],
        ritmo=[
            [("kick", "X..X..X..X..X...", 0), ("clap", "....x.......x...", 1), ("hat", "x.xx.xx.xx.xx.x.", 2),
             ("tom", "..........o..o..", 3), ("perc", ".g...g...g...g..", 3)],
        ],
        basso=[("R..R..R.........", 24, 0.5)],
        accordi=[("x..x..x.........", 0.3, 4, 64)],
        melodia=[("x.x.x...x.x.x...", "riff", 74)],
        tappeto=[("x_______________", 4, 60)],
        fill=["rullo_hat", "vuoto"])

species("jersey_club", nome="Jersey Club", famiglia="bass", bpm=(130, 145, 140), swing=0.5, scala="minore",
        progressioni=[P([(0, 2, 3), (5, 2, 3)])],
        ritmo=[
            # five-kick skeleton 1 5 9 12 15; snares 9 12 / 9 11 12 over two bars
            [("kick", "X...X...X..X..X.", 0), ("snare", "........x..x............x.xx....", 1),
             ("perc", "..o...o...o...o.", 2), ("hat", "x.x.x.x.x.x.x.x.", 2), ("clap", "....g.......g...", 3)],
        ],
        basso=[("..R...R.........", 24, 0.5), ("..RR..R.........", 24, 0.45)],
        accordi=[("x.......x.......", 0.3, 3, 64)],
        melodia=[("xx..x.xx..x.x...", "chop", 76)],
        tappeto=[("x_______________", 3, 60)],
        fill=["rullo_kick", "vuoto"])

species("breakbeat", nome="Breakbeat / Big Beat", famiglia="uk", bpm=(125, 135, 130), swing=0.53, scala="misolidio",
        progressioni=[P([(0, 2, 3), (6, 2, 3)])],
        ritmo=[
            [("kick", "X.....X.X.......", 0), ("snare", "....X.......X...", 0), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("snare", "......g......g..", 2), ("openhat", "..............o.", 3), ("perc", "...o.......o....", 3)],
        ],
        basso=[("R.....R.R..5..r.", 24, 0.45), ("R..R....R..R.O..", 24, 0.4)],
        accordi=[("x...............", 0.4, 3, 62)],
        melodia=[("x..x..x...x.....", "riff", 72)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_snare", "vuoto", "crash"])

species("electro", nome="Electro", famiglia="uk", bpm=(120, 135, 128), swing=0.5, scala="minore",
        progressioni=[P([(0, 4, 3)]), P([(0, 2, 3), (5, 2, 3)])],
        ritmo=[
            [("kick", "X.....X...X.....", 0), ("snare", "....X.......X...", 0), ("hat", "xxxxxxxxxxxxxxxx", 1),
             ("clap", "....x.......x...", 2), ("perc", "...o.....o....o.", 3), ("tom", "..........o..o..", 3)],
        ],
        basso=[("R..R..R.R..R.O..", 24, 0.4), ("R.R...R.R...R.O.", 24, 0.35)],
        accordi=[("x.......x.......", 0.3, 3, 62)],
        melodia=[("x.x.x.x.x.x.x.x.", "arp", 72)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_snare", "vuoto"])

# ------------------------------------------------------------ HARDCORE ----
species("hardcore", nome="Hardcore / Gabber", famiglia="hardcore", bpm=(160, 200, 180), swing=0.5, scala="frigio",
        progressioni=[P([(0, 4, 3), (1, 4, 3)]), P([(0, 2, 3), (5, 2, 3), (6, 2, 3), (0, 2, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("openhat", "..x...x...x...x.", 1), ("clap", "....x.......x...", 2),
             ("hat", "o.o.o.o.o.o.o.o.", 2), ("crash", "x...............", 3)],
        ],
        basso=[("..R...R...R...R.", 24, 0.3)],
        accordi=[("x.......x.......", 0.45, 3, 60), ("x.x.x...x.x.x...", 0.3, 3, 62)],
        melodia=[("x.x.xx.x.x.x.xx.", "riff", 72), ("x...x...x..x..x.", "hook", 74)],
        tappeto=[("x_______________", 3, 56)],
        fill=["rullo_kick", "vuoto", "crash"])

species("happy_hardcore", nome="Happy Hardcore", famiglia="hardcore", bpm=(168, 180, 174), swing=0.5, scala="maggiore",
        progressioni=[P([(0, 2, 3), (4, 2, 3), (5, 2, 3), (3, 2, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("openhat", "..x...x...x...x.", 1), ("clap", "....x.......x...", 1),
             ("hat", "xoxoxoxoxoxoxoxo", 2), ("crash", "x...............", 3)],
        ],
        basso=[("..O...O...O...O.", 24, 0.3)],
        accordi=[("x..x..x.x..x..x.", 0.3, 3, 66)],
        melodia=[("x.xx.x.xx.x.x.x.", "hook", 79), ("xxxxxxxxxxxxxxxx", "arp", 81)],
        tappeto=[("x_______________", 3, 62)],
        fill=["rullo_snare", "crash"])

species("hardstyle", nome="Hardstyle", famiglia="hardcore", bpm=(148, 155, 150), swing=0.5, scala="minore armonica",
        progressioni=[P([(0, 2, 3), (5, 2, 3), (6, 2, 3), (4, 2, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("clap", "....x.......x...", 1), ("openhat", "..x...x...x...x.", 1),
             ("hat", "o.o.o.o.o.o.o.o.", 2), ("crash", "x...............", 3)],
        ],
        basso=[("..RR..RR..RR..RR", 24, 0.25)],
        accordi=[("x_______x_______", 0.95, 3, 62)],
        melodia=[("x..x..x.x..x..x.", "hook", 76)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_kick", "vuoto", "crash"])

# -------------------------------------------------- LATIN & CARIBBEAN ----
species("reggaeton", nome="Reggaeton / Dembow", famiglia="latina", bpm=(88, 100, 95), swing=0.52, scala="minore",
        progressioni=[P([(0, 1, 3), (5, 1, 3), (2, 1, 3), (6, 1, 3)]), P([(0, 1, 3), (3, 1, 3), (6, 1, 3), (2, 1, 3)])],
        ritmo=[
            # dembow: kick on the four, snare 4 7 12 15
            [("kick", "X...X...X...X...", 0), ("snare", "...x..x....x..x.", 0), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("perc", "......o.......o.", 2), ("openhat", "..............o.", 3), ("tom", ".............o.o", 3)],
        ],
        basso=[("R..R..R...R..R..", 24, 0.5), ("R.....R...R.....", 24, 0.6)],
        accordi=[("x..x..x.x..x..x.", 0.35, 3, 62), ("x_______x_______", 0.9, 3, 60)],
        melodia=[("x..x..x...x.x...", "hook", 74)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_perc", "vuoto"])

species("moombahton", nome="Moombahton", famiglia="latina", bpm=(106, 112, 110), swing=0.53, scala="minore",
        progressioni=[P([(0, 2, 3), (5, 2, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("snare", "...x..x....x..x.", 0), ("openhat", "..x...x...x...x.", 1),
             ("shaker", "gogogogogogogogo", 2), ("perc", ".o....o..o....o.", 3)],
        ],
        basso=[("R..R..R...R..R..", 24, 0.5)],
        accordi=[("x..x..x.........", 0.3, 3, 62)],
        melodia=[("x.x..x.x..x.....", "riff", 74)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_perc", "vuoto"])

species("dancehall", nome="Dancehall / One Drop", famiglia="latina", bpm=(90, 105, 98), swing=0.55, scala="minore",
        progressioni=[P([(0, 2, 3), (3, 2, 3)])],
        ritmo=[
            # one drop: nothing on one, kick and rim on three
            [("kick", "........X.......", 0), ("rim", "........x.......", 0), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("perc", "...o......o.....", 2), ("openhat", "......o.......o.", 3)],
            [("kick", "X..X..X...X.....", 0), ("snare", "....x.......x...", 1), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("perc", "..o.......o.....", 3)],
        ],
        basso=[("R...R.....R.r...", 24, 0.5), ("R_.R..R.R_......", 24, 0.5)],
        accordi=[("..x...x...x...x.", 0.25, 3, 64)],
        melodia=[("x...x.x.....x...", "hook", 72)],
        tappeto=[("x_______________", 3, 58)],
        fill=["vuoto", "rullo_perc"])

species("baile_funk", nome="Baile Funk", famiglia="latina", bpm=(128, 135, 130), swing=0.52, scala="minore",
        progressioni=[P([(0, 4, 3)]), P([(0, 2, 3), (5, 2, 3)])],
        ritmo=[
            # tamborzão-like cycle on a sixteenth grid
            [("kick", "X..X...X..X..X..", 0), ("perc", "..o..o.o.oo..o.o", 1), ("clap", "....x.......x...", 1),
             ("hat", "x.x.x.x.x.x.x.x.", 2), ("snare", "..........g.....", 3)],
        ],
        basso=[("R..R...R..R..R..", 24, 0.4)],
        accordi=[("x.......x.......", 0.3, 3, 62)],
        melodia=[("x.x.x.......x.x.", "chop", 74)],
        tappeto=[("x_______________", 3, 58)],
        fill=["rullo_perc", "vuoto"])

species("afrobeats", nome="Afrobeats", famiglia="africa", bpm=(98, 112, 105), swing=0.56, scala="maggiore",
        progressioni=[P([(0, 1, 4), (5, 1, 4), (3, 1, 4), (4, 1, 4)])],
        ritmo=[
            [("kick", "X...X..X.X...X..", 0), ("rim", "..x..x...x..x...", 1), ("shaker", "xoxoxoxoxoxoxoxo", 1),
             ("perc", "...o..o.....o.o.", 2), ("snare", "....x.......x...", 2), ("openhat", "..o.......o.....", 3)],
        ],
        basso=[("R..R..R...R.5...", 24, 0.45), ("R...R..r..R..5..", 24, 0.4)],
        accordi=[("..x..x..x..x..x.", 0.3, 4, 64)],
        melodia=[("x.x..x..x.x.....", "hook", 76)],
        tappeto=[("x_______________", 4, 60)],
        fill=["tom", "vuoto"])

# ---------------------------------------------------------------- HIP HOP ----
species("hip_hop", nome="Hip Hop / Boom Bap", famiglia="hiphop", bpm=(84, 96, 90), swing=0.6, scala="dorico",
        progressioni=[P([(0, 2, 4), (3, 2, 4)]), P([(1, 1, 4), (4, 1, 4), (0, 2, 4)])],
        ritmo=[
            [("kick", "X......X..X.....", 0), ("snare", "....X.......X...", 0), ("hat", "x.x.x.x.x.x.x.x.", 1),
             ("kick", "...............g", 2), ("snare", "...........g....", 3), ("openhat", "..............o.", 3)],
        ],
        basso=[("R......r..R.....", 24, 0.6), ("R___...R..5.....", 24, 0.6)],
        accordi=[("x_______x_______", 0.9, 4, 62), ("x.....x.........", 0.6, 4, 64)],
        melodia=[("x...x.....x.....", "hook", 74)],
        tappeto=[("x_______________", 4, 60)],
        fill=["vuoto", "rullo_snare"])

species("phonk", nome="Phonk", famiglia="hiphop", bpm=(130, 145, 140), swing=0.5, scala="frigio",
        progressioni=[P([(0, 4, 3)])],
        ritmo=[
            [("kick", "X.....X...X..X..", 0), ("snare", "....X.......X...", 0), ("hat", "xxxxxxxxxxxxxxxx", 1),
             ("perc", "x..x..x...x..x..", 2), ("openhat", "......o.......o.", 3)],
        ],
        basso=[("R_____..R_..O___", 24, 0.5)],
        accordi=[("x_______________", 0.9, 3, 58)],
        melodia=[("x..x..x...x..x..", "riff", 76)],
        tappeto=[("x_______________", 3, 56)],
        fill=["rullo_hat", "vuoto"])

# ---------------------------------------------------------- EXPERIMENTAL ----
species("selvatico", nome="Selvatico (sperimentale)", famiglia="sperimentale", bpm=(60, 160, 110), swing=0.5,
        scala="dorico", forma=0.1, frase=8,
        progressioni=[P([(0, 4, 4), (2, 4, 4), (5, 4, 4)])],
        ritmo=None, basso=None, accordi=None, melodia=None, tappeto=None, fill=["silenzio"])

species("ambient", nome="Ambient / Drone", famiglia="sperimentale", bpm=(60, 100, 76), swing=0.5, scala="lidio",
        forma=0.15, frase=8,
        progressioni=[P([(0, 8, 4), (4, 8, 4)]), P([(0, 8, 5), (3, 8, 5)])],
        ritmo=[[("perc", "x...............", 0), ("shaker", "....g.......g...", 1), ("rim", "..........g.....", 2)]],
        basso=[("R_______________", 24, 1.0)],
        accordi=[("x_______________", 1.0, 4, 60)],
        melodia=[("x_______....x___", "hook", 72)],
        tappeto=[("x_______________", 5, 60)],
        fill=["silenzio"])

species("glitch", nome="Glitch / IDM", famiglia="sperimentale", bpm=(90, 160, 120), swing=0.5, scala="minore melodica",
        forma=0.3, frase=8,
        progressioni=[P([(0, 2, 4), (1, 2, 4), (4, 2, 4)])],
        ritmo=[[("kick", "X..x....x.X.....", 0), ("snare", "....x..r....x.rr", 1), ("hat", "rxrxxrx.rxxrxr.x", 2),
                ("perc", ".g.g..g...g.g..g", 3), ("fx", ".......x.......x", 3)]],
        basso=[("R.R..R_.r..O.R..", 24, 0.3)],
        accordi=[("x.....x....x....", 0.2, 4, 64)],
        melodia=[("xx.x..xxx.x.x..x", "acido", 72)],
        tappeto=[("x_______________", 4, 58)],
        fill=["silenzio", "rullo_hat"])

species("minimal", nome="Minimal / Microhouse", famiglia="techno", bpm=(120, 128, 124), swing=0.56, scala="dorico",
        progressioni=[P([(0, 8, 3)])],
        ritmo=[
            [("kick", "X...X...X...X...", 0), ("rim", "...g..g...g...g.", 1), ("hat", "..o...o...o...o.", 1),
             ("perc", ".g.....g.....g..", 2), ("clap", "....o.......o...", 3), ("shaker", "g.g.g.g.g.g.g.g.", 3)],
        ],
        basso=[("..R.....R..r....", 24, 0.35)],
        accordi=[("..x.............", 0.2, 4, 62)],
        melodia=[("x.....x....x....", "riff", 70)],
        tappeto=[("x_______________", 4, 58)],
        fill=["vuoto"])

FAMILY_ORDER = ["house", "africa", "techno", "uk", "bass", "hardcore", "latina", "hiphop", "sperimentale"]
FAMILY_LABEL = {"house": "House", "africa": "Africa", "techno": "Techno & Trance", "uk": "Breaks & UK",
                "bass": "Bass music", "hardcore": "Hardcore", "latina": "Latina & Caraibi", "hiphop": "Hip hop",
                "sperimentale": "Sperimentale"}


def species_list() -> list[dict]:
    out = []
    for sid, s in SPECIES.items():
        out.append({"id": sid, "nome": s["nome"], "famiglia": s["famiglia"], "bpm": s["bpm"][2],
                    "bpm_range": [s["bpm"][0], s["bpm"][1]], "swing": s["swing"], "scala": s["scala"],
                    "frase": s["frase"], "forma": s["forma"]})
    out.sort(key=lambda d: (FAMILY_ORDER.index(d["famiglia"]) if d["famiglia"] in FAMILY_ORDER else 99, d["nome"]))
    return out


def get(sid: str) -> dict:
    return SPECIES.get(sid) or SPECIES["selvatico"]


# ---------------------------------------------------------------------------
# Layer assignment for melodic lanes: strongest metric positions first.
# ---------------------------------------------------------------------------

def _metric_weight(i: int, n: int) -> float:
    if i % 16 == 0:
        return 1.0
    if i % 8 == 0:
        return 0.9
    if i % 4 == 0:
        return 0.75
    if i % 2 == 0:
        return 0.55
    return 0.4


def assign_layers(lane: Lane, splits=(0.45, 0.75)) -> None:
    hits = [(i, s) for i, s in enumerate(lane.steps) if s.on]
    if not hits:
        return
    ranked = sorted(hits, key=lambda t: -(_metric_weight(t[0], lane.length) + 0.3 * t[1].vel))
    n = len(ranked)
    for k, (i, s) in enumerate(ranked):
        frac = (k + 1) / n
        s.layer = 0 if frac <= splits[0] or k == 0 else 1 if frac <= splits[1] else 2


# ---------------------------------------------------------------------------
# Seed generators
# ---------------------------------------------------------------------------

def _vary_drums(lanes: list[Lane], rng: random.Random, amount: float) -> None:
    for lane in lanes:
        for i, s in enumerate(lane.steps):
            if s.on and s.layer >= 2 and rng.random() < 0.12 * amount:
                s.on = False
            elif not s.on and lane.kind in ("hat", "shaker", "perc", "rim") and rng.random() < 0.05 * amount:
                lane.steps[i] = Step(on=True, vel=0.4, p=0.6, gate=0.3, layer=3)
            if s.on:
                s.vel = max(0.25, min(1.0, s.vel + rng.uniform(-0.06, 0.06) * (1 + amount)))


def make_ritmo(sid: str, rng: random.Random, amount: float = 0.3, variant: int | None = None) -> Genome:
    sp = get(sid)
    variants = sp.get("ritmo")
    if not variants:
        return wild_ritmo(rng, sid)
    v = variants[variant % len(variants)] if variant is not None else rng.choice(variants)
    lanes = []
    for kind, pat, layer in v:
        lanes.append(drum_lane(kind, pat, layer))
    _vary_drums(lanes, rng, amount)
    g = Genome(role="ritmo", species=sid, lanes=lanes, params={"swing": sp["swing"]})
    g.name = names.make(sid, "ritmo", rng)
    return g


def make_basso(sid: str, rng: random.Random, amount: float = 0.3) -> Genome:
    sp = get(sid)
    variants = sp.get("basso")
    if not variants:
        return wild_melodic("basso", rng, sid)
    v = rng.choice(variants)
    pat, div, gate = v[0], v[1], v[2]
    lane = melodic_lane(pat, div, gate)
    assign_layers(lane)
    params = {"register": 36, "range": [28, 52]}
    if len(v) > 3 and v[3] == "wobble":
        params["wobble"] = rng.choice(["1/8", "1/4T", "1/16", "1/8T"])
    if rng.random() < 0.25 * amount:
        for s in lane.steps:
            if s.on and s.layer == 2 and rng.random() < 0.5:
                s.deg = rng.choice([4, 7, 0])
    g = Genome(role="basso", species=sid, lanes=[lane], params=params)
    g.name = names.make(sid, "basso", rng)
    return g


def make_accordi(sid: str, rng: random.Random, amount: float = 0.3) -> Genome:
    sp = get(sid)
    variants = sp.get("accordi")
    if not variants:
        return wild_chords(rng, sid)
    pat, gate, size, register = rng.choice(variants)
    lane = chord_lane(pat, 24, gate)
    assign_layers(lane)
    g = Genome(role="accordi", species=sid, lanes=[lane],
               params={"size": size, "register": register, "spread": rng.choice([0, 0, 1]),
                       "inversion": rng.randrange(3)})
    g.name = names.make(sid, "accordi", rng)
    return g


CONTOURS = ["hook", "arp", "riff", "acido", "sirena", "chop"]


def _contour(kind: str, n_notes: int, rng: random.Random) -> list[tuple[int, int, bool]]:
    """Return (deg, oct, slide) for each note of a lead line."""
    out: list[tuple[int, int, bool]] = []
    if kind == "arp":
        shape = rng.choice([[0, 2, 4, 7], [0, 4, 2, 7], [0, 2, 4, 2], [7, 4, 2, 0], [0, 4, 7, 9]])
        for k in range(n_notes):
            d = shape[k % len(shape)]
            out.append((d % 7, d // 7, False))
        return out
    if kind == "sirena":
        return [(rng.choice([0, 4]), 0, True) for _ in range(n_notes)]
    if kind == "acido":
        deg = 0
        for _ in range(n_notes):
            deg = rng.choice([0, 0, 2, -2, 3, 4, 7, -3]) if rng.random() < 0.7 else deg
            out.append((deg % 7, (deg // 7) + (1 if rng.random() < 0.2 else 0), rng.random() < 0.3))
        return out
    if kind == "riff":
        motif = [rng.choice([0, 2, 4, 6, 7]) for _ in range(3)]
        for k in range(n_notes):
            d = motif[k % 3] + (2 if k >= 6 and rng.random() < 0.4 else 0)
            out.append((d % 7, d // 7, False))
        return out
    if kind == "chop":
        d = rng.choice([0, 4, 7])
        for _ in range(n_notes):
            if rng.random() < 0.3:
                d = rng.choice([0, 2, 4, 7, 9])
            out.append((d % 7, d // 7, False))
        return out
    # hook: stepwise walk around chord tones with a leap at the start
    deg = rng.choice([0, 2, 4, 7])
    for k in range(n_notes):
        out.append((deg % 7, deg // 7, False))
        move = rng.choice([-2, -1, 1, 2, -1, 1, 0, 3])
        deg = max(-2, min(9, deg + move))
    return out


def make_melodia(sid: str, rng: random.Random, amount: float = 0.3) -> Genome:
    sp = get(sid)
    variants = sp.get("melodia")
    if not variants:
        return wild_melodic("melodia", rng, sid)
    pat, kind, register = rng.choice(variants)
    lane = chord_lane(pat, 24, 0.5)
    notes = [s for s in lane.steps if s.on]
    contour = _contour(kind, len(notes), rng)
    for s, (d, o, sl) in zip(notes, contour):
        s.deg, s.oct, s.slide = d, o, sl
        s.gate = s.gate if s.gate > 0.9 else (0.35 if kind in ("acido", "chop") else 0.6)
    lane.kind = "note"
    assign_layers(lane)
    g = Genome(role="melodia", species=sid, lanes=[lane],
               params={"register": register, "range": [register - 14, register + 17], "contour": kind})
    g.name = names.make(sid, "melodia", rng)
    return g


def make_tappeto(sid: str, rng: random.Random, amount: float = 0.3) -> Genome:
    sp = get(sid)
    variants = sp.get("tappeto")
    if not variants:
        return wild_chords(rng, sid, pad=True)
    pat, size, register = rng.choice(variants)
    lane = chord_lane(pat, 24, 1.0)
    for s in lane.steps:
        if s.on:
            s.vel = 0.6
    g = Genome(role="tappeto", species=sid, lanes=[lane],
               params={"size": size, "register": register, "spread": 1, "inversion": 0, "swell": True})
    g.name = names.make(sid, "tappeto", rng)
    return g


# -- wild generators (no template: odd lengths, probabilities, polymeters) --

def wild_ritmo(rng: random.Random, sid: str = "selvatico") -> Genome:
    kinds = rng.sample(["kick", "perc", "rim", "hat", "tom", "shaker", "fx", "snare"], rng.randrange(3, 6))
    lanes = []
    for li, kind in enumerate(kinds):
        length = rng.choice([5, 7, 9, 11, 12, 13, 16])
        div = rng.choice([24, 24, 16, 32, 12])
        density = rng.uniform(0.15, 0.5)
        steps = []
        for i in range(length):
            if rng.random() < density or (i == 0 and li == 0):
                steps.append(Step(on=True, p=rng.choice([0.4, 0.6, 0.8, 1.0]), vel=rng.uniform(0.35, 0.95),
                                  gate=0.3, layer=min(3, li), rat=rng.choice([1, 1, 1, 2, 3]),
                                  off=rng.uniform(-0.1, 0.1)))
            else:
                steps.append(Step(on=False))
        lanes.append(Lane(kind, steps, div))
    g = Genome(role="ritmo", species=sid, lanes=lanes, params={"swing": 0.5})
    g.name = names.make(sid, "ritmo", rng)
    return g


def wild_melodic(role: str, rng: random.Random, sid: str = "selvatico") -> Genome:
    length = rng.choice([5, 7, 9, 10, 11, 13, 14, 16])
    div = rng.choice([24, 24, 48, 16, 32]) if role == "melodia" else rng.choice([24, 48, 96])
    deg = 0
    steps = []
    for i in range(length):
        if rng.random() < (0.45 if role == "melodia" else 0.35) or i == 0:
            deg = max(-3, min(9, deg + rng.choice([-2, -1, 1, 2, 3, -3])))
            steps.append(Step(on=True, p=rng.choice([0.5, 0.7, 0.9, 1.0]), vel=rng.uniform(0.4, 0.9),
                              gate=rng.choice([0.3, 0.6, 1.0, 2.0]), deg=deg if role == "melodia" else rng.choice([0, 0, 4, 7]),
                              oct=0, layer=0, slide=rng.random() < 0.2))
        else:
            steps.append(Step(on=False))
    lane = Lane("note", steps, div)
    assign_layers(lane)
    reg = 72 if role == "melodia" else 36
    g = Genome(role=role, species=sid, lanes=[lane],
               params={"register": reg, "range": [reg - 14, reg + 17] if role == "melodia" else [28, 52]})
    g.name = names.make(sid, role, rng)
    return g


def wild_chords(rng: random.Random, sid: str = "selvatico", pad: bool = False) -> Genome:
    length = rng.choice([8, 12, 16, 24, 32]) if pad else rng.choice([7, 9, 11, 16])
    steps = [Step(on=False) for _ in range(length)]
    steps[0] = Step(on=True, vel=0.6, gate=length if pad else rng.choice([0.5, 1.0, 3.0]), layer=0)
    if not pad:
        for i in range(1, length):
            if rng.random() < 0.18:
                steps[i] = Step(on=True, vel=0.5, gate=rng.choice([0.4, 1.0, 2.0]), p=0.7, layer=1,
                                deg=rng.choice([0, 0, 2, 4, -1]))
    lane = Lane("chord", steps, 24 if not pad else 48)
    role = "tappeto" if pad else "accordi"
    g = Genome(role=role, species=sid, lanes=[lane],
               params={"size": rng.choice([3, 4, 5]), "register": 60, "spread": rng.choice([0, 1, 2]),
                       "inversion": rng.randrange(3), "swell": pad})
    g.name = names.make(sid, role, rng)
    return g


MAKERS = {"ritmo": make_ritmo, "basso": make_basso, "accordi": make_accordi, "melodia": make_melodia,
          "tappeto": make_tappeto}


def make_seed(sid: str, role: str, rng: random.Random, amount: float = 0.3) -> Genome:
    """A fresh seed of species `sid` for `role`."""
    if sid == "selvatico":
        if role == "ritmo":
            return wild_ritmo(rng)
        if role in ("basso", "melodia"):
            return wild_melodic(role, rng)
        return wild_chords(rng, pad=(role == "tappeto"))
    return MAKERS[role](sid, rng, amount)


def progression(sid: str, rng: random.Random, index: int | None = None) -> list[tuple[int, int, int]]:
    progs = get(sid)["progressioni"]
    p = progs[index % len(progs)] if index is not None else rng.choice(progs)
    return [tuple(x) for x in p]
