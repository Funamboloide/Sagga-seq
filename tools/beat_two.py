# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.34: the library thinks in TWO BARS. Used by tools/beat_parts.py.

Until 0.33 a pattern of the library was a bar of sixteen 16ths; a track of 32 steps (the set's, from 0.33) repeated it
with the next variation's bar and a fill as its second - a mirror with a turn. But a line is not a bar said twice: a
dub techno chord in a loop of one bar is frantic, a tom every bar is a machine gun, a vocal chop every bar a hiccup.
From 0.34 every pattern is written on 32 steps: a phrase and its answer, a riff and its turnaround, a stab and the
bar its echo needs. (The kicks of four bars of 0.10 are two phrases now, the second with its fill; a track of four bars
is made of two of the library's as ever: the phrase, its first bar again, the next variation's second with a fill.)

TWO: the phrases written by hand, by genre and part, the first the genre's most typical (it is variation #1: what BAND
and KIT load). The bars are written apart ("bar one|bar two"); the text is the library's (tools/beat_parts.py):
. rest, x hit, X accent, o soft, g ghost, 2-4 a roll, - the note before goes on; the notes: a hex semitone above the
root for a line, the kind of chord (m M n N 7 s 5) for chords.

The parts that are not here (most drums) are composed from the genre's one-bar patterns - tools/beat_parts.py,
phrases(): a pattern and its nearest sibling as the answer, a tom fill only in the second bar, a pad stretched to
twice its length ..."""


def P(r, n=None):
    r = r.replace('|', '')
    if n is None:
        return r
    n = n.replace('|', '')
    if len(n) < len(r):                                   # ("...|" : the rest of the notes row is rests)
        n = n + '.' * (len(r) - len(n))
    return (r, n)


def K(r, kind):
    """a chord part all of one kind: the kind under every hit"""
    r = r.replace('|', '')
    return (r, ''.join(kind if c not in '.-' else '.' for c in r))


HELD = "x---------------|----------------"                 # one chord for the two bars

TWO = {
    # ---- TECHNO: the rumble breathes before the one, the bass turns at the end of the second bar, the stab leaves
    # the second bar to its echo
    ('TECHNO', 'RUMBLE'): [P(".xxx.xxx.xxx.xxx|.xxx.xxx.xxx.xx.", ".000.000.000.000|.000.000.000.00."),
                           P(".oxo.oxo.oxo.oxo|.oxo.oxo.oxx.xxx", ".000.000.000.000|.000.000.000.000"),
                           P("..xx..xx..xx..xx|..xx..xx..xx.xxx", "..00..00..00..00|..00..00..00.000")],
    ('TECHNO', 'BASS'): [P("..x...x...x...x.|..x...x...x..x.x", "..0...0...0...0.|..0...0...0..0.3"),
                         P("xxx.xxx.xxx.xxx.|xxx.xxx.xxx.x.x.", "000.000.000.000.|000.000.000.3.0."),
                         P("..xx..xx..xx..xx|..xx..xx..xx..xx", "..0c..0c..07..05|..0c..0c..03..05")],
    ('TECHNO', 'STAB'): [K("...x.......x....|...x............", 'm'),
                         K("...x............|...........x....", 'm'),
                         K("x.....x.....x...|......x.....x...", 'n')],
    ('TECHNO', 'PAD'): [K(HELD, 'n'),
                        P("x---------------|--------x-------", "n...............|........s.......")],
    ('TECHNO', 'ARP'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxxxxxxxxx", "0370c7030370c703|0370c7a30a70c7a3"),
                        P("x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.", "0.7.c.3.0.7.c.a.|0.7.c.3.7.a.c.f.")],
    # ---- HARD TECHNO
    ('HARDTECHNO', 'RUMBLE'): [P("..xx..xx..xx..xx|..xx..xx..xx.xxx", "..00..00..00..00|..00..00..00.000"),
                               P(".xxx.xxx.xxx.xxx|.xxx.xxx.xxx.xx.", ".000.000.000.000|.000.000.000.01."),
                               P("..x...x...x...x.|..x...x...x..xxx", "..0...0...1...0.|..0...0...1..100")],
    ('HARDTECHNO', 'STAB'): [K("x...............|........x.......", 'm'),
                             P("x.......x.......|x.....x.....x...", "m.......m.......|5.....5.....5..."),
                             K("..x.....x.....x.|..x.....x.......", '5')],
    ('HARDTECHNO', 'LEAD'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxxxxxxxxx", "0c0c0c0c0c0c0c0c|0c0c0c0c1d1d1d1d"),
                             P("x.xx.xx.x.xx.xx.|x.xx.xx.x.x.x.x.", "0.17.c7.0.17.c7.|0.17.c7.1.0.c.7."),
                             P("x-------x-------|x---x---x-x-x-x-", "0.......1.......|0...3...1.0.c.7.")],
    # ---- DUB TECHNO: the chord and the bar its echo needs
    ('DUBTECHNO', 'BASS'): [P("x.....x.x.......|x.....x...x.....", "0.....0.0.......|0.....0...3....."),
                            P("x---------x-----|x-------x-x-----", "0.........0.....|0.......7.5....."),
                            P("..x...x...x...x.|..x...x.....x.x.", "..0...0...0...0.|..0...0.....3.0.")],
    ('DUBTECHNO', 'CHORD'): [K("...x.......x....|...x............", 'n'),
                             K("...x............|...........x....", 'n'),
                             K("..x..x..........|..........x..x..", 'n'),
                             K("......x.........|......x..x......", 'n')],
    ('DUBTECHNO', 'PAD'): [K(HELD, 'n'),
                           K("x---------------|--------........", 'n'),
                           P("x---------------|x-------........", "n...............|s...............")],
    ('DUBTECHNO', 'ARP'): [P("x...x...x...x...|x...x...x...x...", "0...3...7...a...|c...a...7...3..."),
                           P("..x...x...x...x.|..x...x...x...x.", "..7...c...a...7.|..3...7...a...c.")],
    # ---- HOUSE: the piano's riff of two bars, the vocal chop and the bar that answers it with nothing
    ('HOUSE', 'BASS'): [P("..x...x...x...x.|..x...x...x..x.x", "..0...0...0...7.|..0...0...0..5.7"),
                        P("x..x..x.x..x..x.|x..x..x.x.x.x...", "0..c..0.0..c..7.|0..c..0.3.5.7..."),
                        P("..x.x...x...x.x.|..x.x...x..x....", "..0.c...0...3.5.|..0.c...0..a....")],
    ('HOUSE', 'PIANO'): [P("x..x..x...x..x..|x..x..x...x.x...", "n..n..n...n..n..|n..n..n...N.N..."),
                         P("..x...x...x...x.|..x...x...x..x.x", "..n...n...n...n.|..n...n...n..N.N"),
                         P("x-.x-.x.x-.x-.x.|x-.x-.x.x---....", "n..n..n.n..n..n.|n..n..n.N.......")],
    ('HOUSE', 'PAD'): [K(HELD, 'n'),
                       P("x---------------|x---------------", "n...............|N..............."),
                       P("x---------------|--------x-------", "n...............|........s.......")],
    ('HOUSE', 'VOX'): [P("......x.......x.|................", "......0.......7.|"),
                       P("..x.......x.x...|..........x.....", "..7.......5.3...|..........0....."),
                       P("................|x.......x.x.....", "................|7.......5.3.....")],
    ('HOUSE', 'ARP'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxxxxxxxxx", "037a037a037a037a|037a037ac7a3c7a3"),
                       P("x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.", "0.3.7.c.7.3.0.5.|0.3.7.c.a.7.5.3.")],
    # ---- UK GARAGE: the 2-step's bass answers itself, the organ's chords come and go
    ('UKGARAGE', 'BASS'): [P("x..x......x..x..|x..x......x.x...", "0..c......0..7..|0..c......5.3..."),
                           P("x.....x...x.....|....x.x...x.....", "0.....0...5.....|....0.3...5....."),
                           P("x..x..x...x.x...|x.....x...x-----", "0..0..3...5.7...|0.....3...0.....")],
    ('UKGARAGE', 'SUB'): [P("x-------x-------|x-------x---x---", "0.......0.......|0.......0...3..."),
                          P("x---------------|x---------x-----", "0...............|0.........5....."),
                          P("x---x---x---x---|x---x---x---x-x-", "0...0...0...0...|0...0...0...0.c.")],
    ('UKGARAGE', 'CHORD'): [K("..x....x..x.....|....x....x..x...", 'n'),
                            P("x...x.....x...x.|......x...x.....", "N...N.....n...n.|......N...n....."),
                            K("..x....x........|......x....x..x.", 'n')],
    ('UKGARAGE', 'STAB'): [K("..x...x...x...x.|..x...x...x.x.x.", 'm'),
                           K("x..x..x...x.....|....x..x..x.....", 'm')],
    ('UKGARAGE', 'VOX'): [P("...x......x.....|................", "...0......7.....|"),
                          P("..x.x.......x...|..........x.x...", "..c.a.......7...|..........a.7..."),
                          P("................|x.......x.x.....", "................|7.......5.3.....")],
    # ---- UK FUNKY
    ('UKFUNKY', 'BASS'): [P("x..x..x...x..x..|x..x..x...x.x.x.", "0..0..7...5..3..|0..0..7...5.3.0."),
                          P("x.....x.x.....x.|x.....x.x..x..x.", "0.....0.c.....7.|0.....0.c..a..7."),
                          P("..x..x....x..x..|..x..x....x.x...", "..0..3....5..7..|..0..3....7.5...")],
    ('UKFUNKY', 'CHORD'): [K("..x..x....x.....|..x..x..........", 'n'),
                           K("x..x....x..x....|x..x......x.....", 'n'),
                           K("..x..x..........|..........x..x..", 'n')],
    ('UKFUNKY', 'LEAD'): [P("x.xx.xx.x.xx.xx.|x.xx.xx.x---....", "0.37.a7.0.37.a7.|0.37.a7.c......."),
                          P("x.x.x.x.x.x.x.x.|x.x.x.x.x-..x-..", "0.7.3.a.0.7.3.c.|0.7.3.a.7...3...")],
    # ---- DUBSTEP (half-time): the sub's long notes, the bass that wobbles in the second bar, three stabs and air
    ('DUBSTEP', 'SUB'): [P("x---------------|x---------x-----", "0...............|0.........0....."),
                         P("x-------x-------|x-------x---x---", "0.......0.......|0.......3...1..."),
                         P("x---------------|x-----------x---", "0...............|1...........0...")],
    ('DUBSTEP', 'BASS'): [P("x.......x.......|x..2....x...4...", "0.......0.......|0..0....0...0..."),
                          P("x.....x.x...x...|x.......x-------", "0.....3.5...7...|0.......0......."),
                          P("x..2....x.......|x.....x.x...4...", "0..0....0.......|0.....3.5...5...")],
    ('DUBSTEP', 'PAD'): [K(HELD, 'm'),
                         P("x---------------|x---------------", "m...............|n..............."),
                         P("x---------------|--------x-------", "m...............|........s.......")],
    ('DUBSTEP', 'STAB'): [K("x..x..x.........|................", 'm'),
                          K("x..x..x.........|x.....x.........", 'm'),
                          K("x.....x.....x...|........x.....x.", '5')],
    ('DUBSTEP', 'LEAD'): [P("x..x..x..x..x..x|x..x..x..x..x---", "0..3..7..c..7..3|0..3..7..c..a..."),
                          P("x.x.x.x.x.x.x.x.|x-------........", "0.3.0.7.0.3.0.a.|c...............")],
    # ---- JUNGLE
    ('JUNGLE', 'SUB'): [P("x-------..x-----|x-----x---------", "0.........0.....|0.....5........."),
                        P("x---------------|x-------x---x---", "0...............|0.......3...5..."),
                        P("x-------..x-----|x-------..x-x---", "0.........0.....|0.........7.5...")],
    ('JUNGLE', 'BASS'): [P("x-------x-------|x-----x---x-----", "0.......0.......|0.....0...3....."),
                         P("x-------------..|x-------x-x-----", "0...............|0.......5.3....."),
                         P("x..x....x.x.....|x-------........", "0..0....5.3.....|0...............")],
    ('JUNGLE', 'PAD'): [K(HELD, 'n'),
                        P("x---------------|x---------------", "m...............|n..............."),
                        P("x---------------|--------x-------", "n...............|........s......."),
                        K("x---------------|........x-------", 'n')],
    ('JUNGLE', 'VOX'): [P("...x......x.....|................", "...0......7.....|"),
                        P("................|x.x.......x.....", "................|c.a.......7....."),
                        P("x.......x.x.....|................", "7.......5.3.....|")],
    # ---- REGGAETON (with the amapiano's log drum, a phrase of two bars from the start)
    ('REGGAETON', 'BASS'): [P("x..x..x.x..x..x.|x..x..x.x..x.x.x", "0..0..0.0..0..0.|0..0..0.0..0.3.5"),
                            P("x..x....x..x....|x..x....x..x..x.", "0..0....5..5....|0..0....7..7..5."),
                            P("x.....x.x.....x.|x.....x.x..x..x.", "0.....3.5.....7.|0.....3.5..3..0.")],
    ('REGGAETON', 'LOGDRUM'): [P("x.....x...x.....|x.....x..x......", "0.....0...7.....|0.....5..3......"),
                               P("x..x......x..x..|x..x......x.x.x.", "0..0......7..5..|0..0......7.5.3."),
                               P("x-....x...x-.x..|..x...x.....x-..", "0.....0...7..5..|..0...3.....0...")],
    ('REGGAETON', 'CHORD'): [K("x..x..x.........|x..x..x.x.......", 'm'),
                             K("x.......x.......|x.......x..x..x.", 'm'),
                             K("x.....x...x.....|......x...x.....", 'n')],
    ('REGGAETON', 'LEAD'): [P("x..x..x.x..x..x.|x..x..x.x---....", "0..3..7.0..3..a.|0..3..7.5......."),
                            P("x.x.x.x.........|x.x.x.x.x-------", "0.3.7.3.........|0.3.7.c.a.......")],
    # ---- BATIDA
    ('BATIDA', 'BASS'): [P("x..x..x...x..x..|x..x..x...x.x.x.", "0..0..7...5..3..|0..0..7...3.5.7."),
                         P("x.x...x.x.x...x.|x.x...x.x..x..x.", "0.0...7.5.3...0.|0.0...7.5..7..0."),
                         P("x..x..x.x..x..x.|x..x..x.x.......", "0..c..0.7..5..3.|0..c..0.7.......")],
    ('BATIDA', 'CHORD'): [P("x..x..x.........|x..x..x...x.....", "M..M..m.........|M..M..m...M....."),
                          P("x..x..x.........|............x.x.", "M..M..m.........|............M.M."),
                          K("..x..x..x..x..x.|..x..x..x.......", 'm')],
    ('BATIDA', 'LEAD'): [P("x.xx.xx.x.xx.xx.|x.xx.xx.x-..x-..", "0.47.c7.0.47.c7.|0.47.c7.c...7..."),
                         P("x.x.x.x.x.x.x.x.|x.x.x.x.x---....", "0.4.7.c.7.4.0.4.|7.4.7.c.c.......")],
    # ---- GQOM
    ('GQOM', 'BASS'): [P("x.....x.....x...|x.....x..x......", "0.....0.....0...|0.....0..1......"),
                       P("x.....x.....x...|x..x..x.....x...", "0.....0.....0...|0..0..3.....1..."),
                       P("x-----x-----x---|x-----x-----x-x-", "0.....0.....0...|0.....0.....1.0.")],
    ('GQOM', 'PAD'): [K(HELD, 'm'),
                      K("x---------------|------x---------", 'm'),
                      P("x-----------x---|----------------", "m...........s...|")],
    ('GQOM', 'VOX'): [P("......x.........|................", "......0.........|"),
                      P("......x.........|......x..x......", "......0.........|......0..0......"),
                      P("...x......x.....|................", "...7......5.....|")],
    # ---- DUB (0.38, in EXPERIMENT's place): the one drop - the kick and the rim together on the 3 - first, then the
    # one drop answered by rockers, rockers, steppers, the latin tresillo; the bass is the melody and leaves space for the echo (the one, the climb,
    # the 3 left empty, rockers, the sub that falls, the tumbao, the tresillo); the skank on the offbeats, on 2 and 4,
    # the bubble, the room for the echo, the sus, the long chord; the latin percussion (the cascara 3-2 and 2-3, slow,
    # ghosted, with the tresillo, falling apart); the melodica
    ('DUB', 'KICK'): [P("........X.......|........X.....o."),
                      P("........X.......|X.......X......."),
                      P("X.......X.......|X.......X.....x."),
                      P("X...X...X...X...|X...X...X...X..."),
                      P("........X.......|........X.x....."),
                      P("X..x..x.........|X..x..x...x.....")],
    ('DUB', 'RIM'): [P("........x.......|........x.....g."),
                     P("........x.......|....x.......x..."),
                     P("....x.......x...|....x.......x.g."),
                     P("....x..g....x.g.|....x..g....x.gx")],
    ('DUB', 'BASS'): [P("X-----..x-..x...|X-----..x.x.x---", "0.......7...5...|0.......3.5.7..."),
                      P("X--...x-......x.|X--...x-....x.x.", "0.....7.......5.|0.....3.....5.7."),
                      P("X.x.x...X.x.x...|X.x.x...X.x.x.x.", "0.0.3...7.7.5...|0.0.3...a.8.7.5."),
                      P("X-----------x---|x-------x---x---", "0...........a...|8.......7...3..."),
                      P("......x-----x---|--....x-----x.x.", "......7.....0...|......7.....3.5."),
                      P("X--x--x---......|X--x--x---..x.x.", "0..0..7.........|0..0..3.....5.7.")],
    ('DUB', 'CHORD'): [K("..x...x...x...x.|..x...x...x...xo", 'm'),
                       K("....x.......x...|....x.......x..o", 'n'),
                       K(".ox..ox..ox..ox.|.ox..ox..ox..oxo", 'm'),
                       K("..x...x.........|..x.............", 'n'),
                       P("..x...x...x...x.|..x...x...x...x.", "..s...m...s...m.|..s...m...s...n."),
                       P("X---------......|..x...x...x...x.", "n...............|..m...m...m...m.")],
    ('DUB', 'PERC'): [P("X.xx.x.xX.x.xx.x|x.xx.x.xX.x.xx.x"),
                      P("X.x.xx.xX.xx.x.x|x.x.xx.xX.xx.x.x"),
                      P("X...x.x...x...x.|X...x...x.x...x."),
                      P("X.xxgx.xX.xgxx.x|X.xxgx.xX.xgxxgx"),
                      P("x.xx.x.xx.x.xx.x|X..x..x.X..x..x."),
                      P("x.xx.x.xx.x.xx.x|x.xx.x.x........")],
    ('DUB', 'LEAD'): [P("x---x-x-x-------|x---x-x-x---x---", "7...5.3.0.......|7...5.3.0...3..."),
                      P("..x-..x-x---....|..x-..x-x-x-x---", "..c...a.7.......|..c...a.7.5.3..."),
                      P("x-.x-.x.x---....|....x-.x-.x.x---", "7..5..3.0.......|....3..5..7.5...")],
    # ---- HYPERPOP (0.38, in ELECTRO's place): FM bells that arpeggiate (the ladder, the octave leaps, a stutter, the
    # bells, the climb to the drop, three against four); hooks to sing (the voice in Caramello sings the LEAD's notes);
    # the 808 of footwork's figures; the supersaw's chords
    ('HYPERPOP', 'ARP'): [P("XxxxXxxxXxxxXxxx|XxxxXxxxXxxxXxxx", "037c037f037c037f|037c3a7f037c7ac0"),
                          P("x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.", "0.c.3.f.7.c.0.c.|0.c.3.f.a.f.7.c."),
                          P("xxx.xxx.xx.xxx..|xxx.xxx.x2x2x2x2", "ccc.777.33.aaa..|ccc.777.3c3c3c3c"),
                          P("x..x..x.x..x..x.|x..x..x.x.......", "c..f..a.7..a..c.|c..f..a.c......."),
                          P("XxxxXxxxXxxxXxxx|XxxxXxxxXxxxXxxx", "0370370337a37a37|57c57c57ac7fac7f"),
                          P("XxxXxxXxxXxxXxxX|xxXxxXxxXxxXxxXx", "07c07c07c07c07c0|7c07c07c07c07c07")],
    ('HYPERPOP', 'LEAD'): [P("x---x---x-------|x---x---x---x---", "c...a...7.......|c...a...f...c..."),
                           P("x-x-x-x-x-------|x-x-x-x-x---x---", "0.3.5.7.a.......|7.a.c.f.c...a..."),
                           P("..x-..x-..x-x---|..x-..x-..x-....", "..c...a...7.5...|..c...f...c.....")],
    ('HYPERPOP', 'SUB'): [P("X--x--x-X--x--x-|X--x--x-X--x----", "0..0..7.0..0..a.|0..0..7.0..3...."),
                          P("X-----x-----x---|X-----x---x---x-", "0.....0.....3...|0.....7...5...3."),
                          P("X---------x-x---|................", "0.........a.c...|")],
    ('HYPERPOP', 'CHORD'): [P("x-----x-----x---|x-----x---x-----", "N.....N.....n...|N.....N...M....."),
                            P("x..x..x...x..x..|x..x..x...x.x.x.", "M..M..M...s..s..|M..M..M...s.M.N."),
                            K("x---------------|x-------x-------", 'N')],
    # ---- DRUM + BASS
    ('DNB', 'SUB'): [P("x---------x-----|x-------..x---x-", "0.........0.....|0.........7...5."),
                     P("x---------------|x---------x-----", "0...............|0.........3....."),
                     P("x---------x-----|x-----x---x-----", "0.........0.....|0.....5...3.....")],
    ('DNB', 'BASS'): [P("x-------x-------|x-----x-------x-", "0.......0.......|0.....0.......3."),
                      P("x..x....x.x.....|x-------........", "0..0....5.3.....|0..............."),
                      P("x-----------....|x..x....x.x.x...", "0...............|0..0....5.3.0...")],
    ('DNB', 'PAD'): [K(HELD, 'n'),
                     P("x---------------|x---------------", "n...............|m..............."),
                     P("x---------------|--------x-------", "n...............|........s......."),
                     K("x---------------|........x-------", 'n')],
    ('DNB', 'LEAD'): [P("x..x..x..x..x..x|x-------........", "0..7..c..7..3..5|0..............."),
                      P("x.x.x.x.x.x.x.x.|x---x---x-------", "0.3.7.a.c.a.7.3.|0...3...7.......")],
    # ---- BALANI: the balafon's ostinato turns in its second bar
    ('BALANI', 'BASS'): [P("x.......x.......|x..x..x...x..x..", "0.......0.......|0..0..7...5..0.."),
                         P("x..x..x...x..x..|x..x..x...x.x.x.", "0..0..7...5..0..|0..0..7...5.7.c."),
                         P("x...x...x...x.x.|x...x...x.x.x...", "0...7...0...5.7.|0...7...c.7.5...")],
    ('BALANI', 'BALAFON'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxxxxxxxxx", "c7c9c7c4c7c9c742|c7c9c7c4c9c7c247"),
                            P("x.xxx.xxx.xxx.xx|x.xxx.xxx.x.x.x.", "0.479.c97.424.79|0.479.c97.4.2.0."),
                            P("x.x.xxx.x.x.xxx.|x.x.xxx.xxxxxxxx", "c.9.c97.c.9.794.|c.9.c97.c9c7c247")],
    ('BALANI', 'VOX'): [P("x...............|................", "0...............|"),
                        P("....x.......x...|................", "....7.......c...|"),
                        P("x...............|x...x...........", "0...............|0...7...........")],
    # ---- FOOTWORK: the chopped voice stutters, then leaves the bar to the drums
    ('FOOTWORK', 'SUB'): [P("x..x..x...x..x..|x..x..x...x.....", "0..0..0...3..5..|0..0..0...3....."),
                          P("x.....x..x..x...|x.....x..x..x.x.", "0.....0..7..5...|0.....0..7..5.3."),
                          P("x..x......x..x..|x-------........", "0..c......5..3..|0...............")],
    ('FOOTWORK', 'CHORD'): [K("x.........x.....|x...............", 'n'),
                            K("x..x..x.........|................", 'm'),
                            P("x.........x.....|x..x..x.........", "n.........n.....|n..n..n.........")],
    ('FOOTWORK', 'VOX'): [P("x..x..x..x..x..x|x..x..x.........", "0..3..7..c..7..3|0..3..7........."),
                          P("x..x..x..x..x..x|................", "0..0..0..0..0..0|"),
                          P("x.x..x.x..x.x..x|........x.x..x..", "0.3..7.a..c.a..7|........0.3..7..")],
    # ---- TRANCE
    ('TRANCE', 'BASS'): [P(".xxx.xxx.xxx.xxx|.xxx.xxx.xxx.xxx", ".000.000.000.000|.000.000.000.0c0"),
                         P("..x...x...x...x.|..x...x...x..x.x", "..0...0...0...0.|..0...0...0..0.c"),
                         P(".xx..xx..xx..xx.|.xx..xx..xx..xxx", ".0c..0c..07..05.|.0c..0c..07..057")],
    ('TRANCE', 'PAD'): [K(HELD, 'm'),
                        P("x---------------|x---------------", "m...............|s..............."),
                        P("x---------------|--------x-------", "m...............|........s.......")],
    ('TRANCE', 'ARP'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxxxxxxxxx", "037c037c037c037c|037c037c37cf37cf"),
                        P("x.xxx.xxx.xxx.xx|x.xxx.xxx.xxx.xx", "0.37c.73c.7c3.7c|0.37c.73c.7cf.c7"),
                        P("x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x.x.", "0.3.7.c.3.7.c.f.|c.7.3.c.7.3.0.7.")],
    ('TRANCE', 'LEAD'): [P("x--x--x-x--x--x-|x--x--x-x-------", "c..a..7.5..7..a.|c..a..7.5......."),
                         P("x-------x---x---|x-------x-x-x---", "7.......5...3...|7.......8.7.5..."),
                         P("x.xx.xx.x.xx.x.x|x-------........", "0.37.a7.c.a7.5.3|7...............")],
    # ---- UK DRILL: the 808 follows the kick's two bars
    ('UKDRILL', 'SUB'): [P("X.........x.....|X......x..x.....", "0.........0.....|0......0..1....."),
                         P("X......x..x.....|X.........x..x..", "0......0..1.....|0.........3..1.."),
                         P("X-------..x-----|X......x..x....x", "0.........0.....|0......8..3....1")],
    ('UKDRILL', 'PAD'): [K(HELD, 'm'),
                         P("x---------------|x-----------x---", "m...............|n...........m..."),
                         P("x---------------|x---------------", "m...............|n...............")],
    ('UKDRILL', 'LEAD'): [P("x.x.x.x.x.x.x.x.|x.x.x.x.x---....", "0.3.7.8.7.3.0.1.|0.3.7.8.7......."),
                          P("x..x..x.x..x..x.|x..x..x.x-------", "0..3..8.7..3..1.|0..3..8.7.......")],
    ('UKDRILL', 'VOX'): [P("..........x.....|................", "..........0.....|"),
                         P("..........x.....|..........x.x...", "..........0.....|..........5.3..."),
                         P("...x......x.x...|................", "...7......5.3...|")],
    # ---- HARDCORE: the stabs run in threes across the bar line
    ('HARDCORE', 'STAB'): [K("x.....x.....x...|x.....x.........", '5'),
                           P("x.......x.....x.|x.......x.......", "m.......5.....m.|m.......5......."),
                           K("x.....x.....x...|..x.....x.....x.", 'm')],
    ('HARDCORE', 'LEAD'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxxxxxxxxx", "0c0c1d1d0c0c3f3f|0c0c1d1d3f3f1d1d"),
                           P("x.x.x.x.x.x.x.x.|x.x.x.x.x-------", "0.7.c.7.1.8.c.8.|0.7.c.7.1......."),
                           P("x---x---x---x---|x-x-x-x-x-x-x-x-", "0...1...3...1...|0.c.1.d.3.f.1.d.")],
    ('HARDCORE', 'PAD'): [K(HELD, 'm'),
                          P("x---------------|x---------------", "m...............|5...............")],
    # ---- PHONK
    ('PHONK', 'SUB'): [P("X.........X.X...|X.....x...X.....", "0.........0.0...|0.....1...0....."),
                       P("X.........X.X...|X.......x.X..x..", "0.........0.0...|0.......a.0..7.."),
                       P("X-------..X.X...|X-----x---X-----", "0.........0.0...|0.....1...0.....")],
    ('PHONK', 'LEAD'): [P("x.x.x.x.x.x.x.x.|x.x.x.x.x.x.x...", "0.1.0.7.0.1.0.3.|0.1.0.7.8.7.3..."),
                        P("x..x..x.x..x..x.|x..x..x.x.x.x.x.", "0..3..1.0..7..1.|0..3..1.0.1.3.1."),
                        P("x.x.x.x.........|x.x.x.x.x.x.....", "0.1.0.7.........|0.1.0.3.1.0.....")],
    ('PHONK', 'PAD'): [K(HELD, 'm'),
                       P("x---------------|x---------------", "m...............|n...............")],
    ('PHONK', 'VOX'): [P("x...........x...|................", "0...........7...|"),
                       P("....x.......x...|........x.......", "....0.......0...|........0......."),
                       P("................|x...........x...", "................|0...........7...")],
    # ---- BAILE FUNK: the MC's line, then the tamborzao alone
    ('BAILEFUNK', 'SUB'): [P("x..x..x.x..x..x.|x..x..x...x..x..", "0..0..0.0..0..0.|0..0..3...0..5.."),
                           P("x..x..x.x..x..x.|x.....x.x.....x.", "0..0..0.0..0..0.|0.....0.a.....7."),
                           P("x-----x.x-----x.|x..x..x.x.x.x...", "0.....0.0.....0.|0..0..3.5.3.0...")],
    ('BAILEFUNK', 'VOX'): [P("x..x..x.x..x..x.|................", "0..0..3.5..3..0.|"),
                           P("x.x.x.x.x.x.x.x.|x-..x-..........", "0.3.5.3.0.3.7.3.|5...3..........."),
                           P("x..x..x.........|x..x..x.x.......", "0..0..3.........|0..0..3.5.......")],
    ('BAILEFUNK', 'STAB'): [K("x...............|........x.......", 'm'),
                            K("x..x............|........x..x....", 'm'),
                            K("x.......x.......|x..x..x.........", 'm')],
    # ---- MERENGUE: the coro calls and answers, the bass walks back to the one
    ('MERENGUE', 'BASS'): [P("x.....x.x.....x.|x.....x.x...x.x.", "0.....7.0.....7.|0.....7.0...4.7."),
                           P("x...x...x...x...|x...x...x.x.x.x.", "0...7...0...7...|0...7...0.4.7.c."),
                           P("x..x..x.x..x..x.|x..x..x.x.......", "0..0..7.0..c..7.|0..0..7.c.......")],
    ('MERENGUE', 'PIANO'): [K("..x...x...x...x.|..x...x...x..x.x", 'M'),
                            K("x..x..x.x..x..x.|x..x..x.x.x.x...", 'M'),
                            K("..x..x.x..x..x.x|..x..x.x..x.....", 'M')],
    ('MERENGUE', 'LEAD'): [P("xxxxxxxxxxxxxxxx|xxxxxxxxx-------", "047cc740047cc740|047cc7407......."),
                           P("x.x.x.xxx.x.x.xx|x.x.x.xxx---....", "0.4.7.97c.9.7.42|0.4.7.97c......."),
                           P("x-..x-..x.x.x.x.|xxxxxxxxx-------", "7...4...0.4.7.9.|c97479740.......")],
    ('MERENGUE', 'VOX'): [P("x...x.......x...|....x...x...x...", "0...4.......7...|....7...4...0..."),
                          P("x...x.......x...|................", "0...4.......7...|"),
                          P("................|x...x.......x...", "................|0...4.......7...")],
}

# the cymbal and the toms think in two bars by their nature: a crash opens a phrase, a tom closes it
TWO_COMMON = {
    'CRASH': [P("x...............|................"), P("x...............|..............x."), P("x...............|........x......."),
              P("................|............x...")],
    'TOM': [P("................|..........x..x.."), P("................|............x.xx"), P("......x.........|......x.......xx"),
            P("x.....x.....x...|..........x.xxxx")],
}

for _k, _v in list(TWO.items()) + [((None, k), v) for k, v in TWO_COMMON.items()]:
    for _e in _v:
        _r, _n = (_e, None) if isinstance(_e, str) else _e
        assert len(_r) == 32, ('a phrase is 32 steps', _k, _r, len(_r))
        assert _n is None or len(_n) == 32, ('its notes too', _k, _n, len(_n))
        assert all(c in '.xXog234-' for c in _r), ('a pattern character', _k, _r)
        if _n is not None:
            for _i, (_c, _q) in enumerate(zip(_r, _n)):
                assert (_c in '.-') == (_q == '.'), ('a note under every hit and only there', _k, _r, _n, _i)
