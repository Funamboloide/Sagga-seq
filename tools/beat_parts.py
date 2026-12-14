# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.11: the bands of the genres and the variations of their parts. Used by tools/gen_beats.py.

0.34: THE LIBRARY THINKS IN TWO BARS. Every pattern is 32 steps: the phrases written by hand
(tools/beat_two.py) first, then the one-bar patterns below - they stay the genre's vocabulary - made into phrases of
two bars by phrases(): a pattern and its nearest sibling as the answer, a riff and its turnaround, a chord figure and
the bar its echo needs, a pad at half speed, a tom fill only at the end of the second bar. The small changes then work
on the 32 steps, so the two bars drift apart. No pattern is a bar said twice, but a four-on-the-floor kick.

Every genre has a BAND: the parts BAND (SEQ + SEL + black 7) puts on the tracks, 8 to 11 of them, in that order, and
EXTRAS: parts of the 0.10 library that are not in the band but stay to be browsed and loaded (TECHNO keeps its ARP).
A part marked * is a main part: 12 variations in the FM-1's flash; the others get 6. The Pi keeps more (VAR 13 on).

The variations come from SEEDS: the 0.10 library's own patterns (written by hand, by genre) where the part was there
(a TECHNO CLAP is 0.10's TECHNO SNARE, a STAB its CHORD), and for the new parts the patterns below, written for each
genre where the genre has its own (an amapiano log drum, a gqom tom, a phonk cowbell ...) and else the part's common
ones (0.29: and MOVED, the best of the genres that left, after the genre's own). From the seeds, small musical changes (a ghost on a 16th, a hit moved a step, an accent, a roll into the bar, a
held note, another note of the chord ...) make the candidates. The variations are then ORDERED by likeness: the first
is the genre's most typical (the first seed), each next the closest to the one before, the density rising, the odd
ones last - so that COOK, which walks a track towards the next variation, takes small steps.

Pattern text: one character per 16th: '.' rest, 'x' hit, 'X' accent, 'o' soft, 'g' ghost, '2'-'4' a hit repeated,
'-' the note before goes on through this step (a held note). Notes (melodic parts): one character per step: a
semitone above the root (hex 0-f) for single notes, the kind of chord for chord parts (m M n N 7 s 5), '.' where
nothing starts.

Sources for the new parts' common patterns: the genres' usual programming (four-on-the-floor kicks, off-beat open
hats, an 8th-note ride with every second hit quieter (Attack Magazine, "Dark techno rumble"), a 16th shaker with
alternating velocity and missing hits, an amapiano log drum phrase of two bars - a root near the start, a gap, one or
two syncopated notes later, the second bar's last note earlier (beatstorapon.com, "How to make an amapiano beat"),
afro house congas in call and answer, swing 80-85 (Attack Magazine, "Deep afro house")).
"""
import random
import zlib

from beat_two import TWO, TWO_COMMON          # 0.34: the phrases of two bars written by hand

# the parts, in SQ_FUNC_* order: 0..6 as 0.10, 7 PROG and 8 KIT (no patterns of their own; 0.40: PROG is only a number
# that projects of 0.39 or before may hold - the FM-1 has no PROG any more), then 0.11's
PARTS = ['KICK', 'SNARE', 'HAT', 'PERC', 'BASS', 'CHORD', 'ARP', 'PROG', 'KIT',
         'CLAP', 'OHAT', 'RIDE', 'SHAKER', 'CONGA', 'TOM', 'RIM', 'CRASH', 'COWBELL',
         'RUMBLE', 'SUB', 'LOGDRUM', 'STAB', 'PAD', 'PIANO', 'LEAD', 'VOX', 'BALAFON']   # (0.29: the balafon)
SHOWN = dict(OHAT='OPEN HAT', LOGDRUM='LOG DRUM')
DRUM = {'KICK', 'SNARE', 'HAT', 'PERC', 'CLAP', 'OHAT', 'RIDE', 'SHAKER', 'CONGA', 'TOM', 'RIM', 'CRASH', 'COWBELL'}
MONO = {'BASS', 'ARP', 'RUMBLE', 'SUB', 'LOGDRUM', 'LEAD', 'VOX', 'BALAFON'}
CHORDS = {'CHORD', 'STAB', 'PAD', 'PIANO'}
FAMILY = dict(KICK='KICK', SNARE='SNARE', HAT='HAT', PERC='PERC', BASS='BASS', CHORD='CHORD', ARP='ARP',
              CLAP='SNARE', OHAT='HAT', RIDE='HAT', SHAKER='HAT', CONGA='PERC', TOM='PERC', RIM='SNARE', CRASH='PERC',
              COWBELL='PERC', RUMBLE='BASS', SUB='BASS', LOGDRUM='BASS', STAB='CHORD', PAD='CHORD', PIANO='CHORD',
              LEAD='ARP', VOX='ARP', BALAFON='ARP')
# the note a drum part plays (General MIDI) unless the genre's KIT says (KICK SNARE HAT PERC), the register of the others
NOTE = dict(CLAP=39, OHAT=46, RIDE=51, SHAKER=70, CONGA=63, TOM=45, RIM=37, CRASH=49, COWBELL=56,
            BASS=36, RUMBLE=36, SUB=36, LOGDRUM=43, CHORD=55, STAB=60, PAD=60, PIANO=60, ARP=67, LEAD=72, VOX=72, BALAFON=72)

# BAND: the parts in order ('*': a main part, 12 variations); MAP: where a part's seeds come from in the 0.10 library;
# EXTRA: 0.10 parts kept to browse
BANDS = {
    'TECHNO':       ('KICK* CLAP* HAT* OHAT RIDE PERC* RUMBLE* BASS* STAB PAD', dict(CLAP='SNARE', STAB='CHORD'), 'ARP'),
    'HARDTECHNO':   ('KICK* RUMBLE* CLAP* HAT* OHAT RIDE PERC* STAB LEAD', dict(RUMBLE='BASS', CLAP='SNARE', STAB='CHORD', LEAD='ARP'), ''),
    'DUBTECHNO':    ('KICK* RIM* HAT* SHAKER PERC BASS* CHORD* PAD', dict(RIM='SNARE'), 'ARP'),
    'HOUSE':        ('KICK* CLAP* HAT* OHAT* SHAKER PERC BASS* PIANO* PAD VOX', dict(CLAP='SNARE', PIANO='CHORD'), 'ARP'),
    'UKGARAGE':     ('KICK* SNARE* HAT* OHAT SHAKER PERC* BASS* SUB CHORD* STAB VOX', {}, 'ARP'),   # (0.29: + the bassline's SUB, STAB)
    'UKFUNKY':      ('KICK* SNARE* HAT* RIM CONGA* PERC* TOM BASS* CHORD* LEAD', dict(LEAD='ARP'), ''),
    'DUBSTEP':      ('KICK* SNARE* HAT* PERC* CRASH SUB* BASS* PAD STAB LEAD', dict(PAD='CHORD', LEAD='ARP'), ''),   # (0.29: + the grime's STAB)
    'JUNGLE':       ('KICK* SNARE* HAT* RIDE PERC* CRASH SUB* BASS* PAD* VOX', dict(PAD='CHORD'), 'ARP'),
    'REGGAETON':    ('KICK* SNARE* HAT* SHAKER RIM CONGA* PERC BASS* LOGDRUM* CHORD* LEAD', dict(LEAD='ARP'), ''),   # (0.29: + the amapiano's SHAKER, LOG DRUM)
    'BATIDA':       ('KICK* SNARE* HAT* SHAKER CONGA* PERC* RIM TOM BASS* CHORD* LEAD', dict(LEAD='ARP'), ''),   # (0.29: + the afro house's RIM)
    'GQOM':         ('KICK* SNARE* HAT* SHAKER PERC* CONGA TOM* BASS* PAD VOX', dict(PAD='CHORD'), 'ARP'),   # (0.29: + the afro house's SHAKER, CONGA)
    # 0.38: DUB (in EXPERIMENT's place): the rim is the snare (0.10's SNARE its seeds), the melodica the LEAD (the ARP's)
    'DUB':          ('KICK* RIM* HAT* PERC* SHAKER OHAT BASS* SUB CHORD* LEAD* PAD', dict(RIM='SNARE', LEAD='ARP'), ''),
    # 0.38: HYPERPOP (in ELECTRO's place): the 808 is the SUB (the BASS's seeds), the BASS its own (one that bites)
    'HYPERPOP':     ('KICK* SNARE* CLAP HAT* PERC CRASH BASS SUB* CHORD* LEAD* ARP*', dict(SUB='BASS', BASS=None), ''),
    'DNB':          ('KICK* SNARE* HAT* RIDE SHAKER PERC* SUB* BASS* PAD* LEAD', dict(PAD='CHORD', LEAD='ARP'), ''),
    # 0.29: the djembe as the low CONGA and the PERC, the BALAFON its own part (its ostinatos are the genre's ARP)
    'BALANI':       ('KICK* CLAP* HAT* SHAKER PERC* CONGA TOM BASS* BALAFON* VOX', dict(CLAP='SNARE', BALAFON='ARP'), 'CHORD'),
    'FOOTWORK':     ('KICK* SNARE* CLAP HAT* PERC* TOM SUB* CHORD* VOX*', dict(SUB='BASS', VOX='ARP'), ''),
    'TRANCE':       ('KICK* CLAP* HAT* OHAT* RIDE CRASH PERC BASS* PAD* ARP* LEAD*', dict(CLAP='SNARE', PAD='CHORD'), ''),
    'UKDRILL':      ('KICK* SNARE* HAT* PERC RIM SUB* PAD* LEAD VOX', dict(SUB='BASS', PAD='CHORD', LEAD='ARP'), ''),
    'HARDCORE':     ('KICK* CLAP* HAT* OHAT CRASH PERC STAB* LEAD* PAD', dict(CLAP='SNARE', STAB='CHORD', LEAD='ARP'), 'BASS'),
    'PHONK':        ('KICK* SNARE* HAT* COWBELL PERC SUB* LEAD* PAD VOX', dict(SUB='BASS', LEAD='ARP', PAD='CHORD'), ''),
    'BAILEFUNK':    ('KICK* SNARE* HAT* PERC* CONGA TOM SUB* VOX* STAB', dict(SUB='BASS', VOX='ARP', STAB='CHORD'), ''),
    # 0.16: the HAT is the guira, the PERC the tambora, the SNARE its rim; the piano's montuno, the sax / accordion riff
    'MERENGUE':     ('KICK* SNARE* HAT* PERC* CONGA* BASS* PIANO* LEAD* VOX', dict(PIANO='CHORD', LEAD='ARP'), ''),
}

# the new parts' common patterns (a drum: text; a melodic part: (text, notes))
COMMON = {
    'CLAP':    ["....X.......X...", "....X.......X..x", "....X..x....X...", "....X.......X.X."],
    'OHAT':    ["..x...x...x...x.", "..X...x...X...x.", "..x...x...x...xx", "......x.......x."],
    'RIDE':    ["x.o.x.o.x.o.x.o.", "..x...x...x...x.", "x.x.x.x.x.x.x.x.", "x.oxx.oxx.oxx.ox"],
    'SHAKER':  ["xoxoxoxoxoxoxoxo", "..o...o...o...o.", "xoxo.oxoxoxo.oxo", "oxoxoxoxoxoxoxox"],
    'CONGA':   ["x..x..x.o.x.x..o", "..o.x..x..o.x.x.", "x.ox..x.x.ox..x.", "...x..x....x.xx."],
    'TOM':     ["..........x..x..", "x.....x.....x...", "............x.xx", "......x.......x.x.....x.......xx"],
    'RIM':     ["...x..x.......x.", "..x..x....x..x..", "......x.....x...", "...x...x...x..x."],
    'CRASH':   ["x...............", "x...............................", "x...............................................................", "x.......x......."],
    'COWBELL': ["..x...x...x...x.", "x..x..x...x..x..", "..x.x...x...x.x.", "x.x..x.x..x..x.x"],
    'RUMBLE':  [(".xxx.xxx.xxx.xxx", ".000.000.000.000"), ("..xx..xx..xx..xx", "..00..00..00..00"),
                (".x.x.x.x.x.x.x.x", ".0.0.0.0.0.0.0.0"), (".oxo.oxo.oxo.oxo", ".000.000.000.000")],
    'SUB':     [("x-------x-------", "0.......0......."), ("x-----x---x-----", "0.....0...3....."),
                ("x---------------", "0..............."), ("x--.....x-..x---", "0.......0..5....")],
    'LOGDRUM': [("x.....x...x.....x.....x..x......", "0.....0...7.....0.....5..3......"), ("x..x......x..x..", "0..0......7..5.."),
                ("..x...x.x.....x.", "..0...0.c.....7."), ("x-..x.....x.x...", "0...0.....7.5...")],
    'BASS':    [("x--.x--.x--.x--.", "0...0...0...0..."), ("x.....x.x.....x.", "0.....0.7.....5."), ("x-..x...x-..x.x.", "0...0...3...5.7.")],
    'STAB':    [("...x.......x....", "...m.......m...."), ("x.....x.....x...", "m.....m.....m..."), ("..x..x....x.....", "..n..n....n.....")],
    'PAD':     [("x---------------", "n..............."), ("x-------x-------", "n.......n......."),
                ("x---------------x---------------", "n...............N..............."), ("x-----x---------", "n.....s.........")],
    'PIANO':   [("x..x..x...x..x..", "n..n..n...n..n.."), ("..x..x.x..x..x.x", "..n..n.n..n..n.n"), ("x-.x-.x.x-.x-.x.", "n..n..n.n..n..n.")],
    'ARP':     [("x.x.x.x.x.x.x.x.", "0.3.7.c.7.3.0.5.")],
    'LEAD':    [("x-.x-.x.x---....", "0..3..7.5......."), ("x.xx.x.xx.x.x.x.", "0.37.5.c7.5.3.0."), ("x---x-x-x-------", "7...5.3.0.......")],
    'VOX':     [("...x......x.....", "...0......7....."), ("..x.x.......x...", "..c.a.......7..."), ("x.......x.x.....", "7.......5.3.....")],
}
# a genre's own patterns for a new part (before the common ones)
OWN = {
    ('TECHNO', 'PAD'): [("x---------------x---------------", "n...............n...............")],
    ('HOUSE', 'OHAT'): ["..x...x...x...x.", "..x...x...x..xx."],
    ('HOUSE', 'SHAKER'): ["xoxoxoxoxoxoxoxo", "oxoxoxoxoxoxoxox"],
    ('HOUSE', 'VOX'): [("......x.......x.", "......0.......7."), ("..x.......x.x...", "..7.......5.3...")],
    ('DUBTECHNO', 'PAD'): [("x---------------x---------------", "n...............n..............."), ("x-------........", "n...............")],
    ('UKFUNKY', 'CONGA'): ["x..x..x...x.x..x", "..x.x..x..x...x.", "x.xx..x.x.xx..x."],
    ('UKFUNKY', 'TOM'): ["..........x..x..", "......x.......xx"],
    ('DUBSTEP', 'SUB'): [("x-------x-------", "0.......0......."), ("x---------------", "0..............."), ("x-------x---x---", "0.......0...3...")],
    ('JUNGLE', 'SUB'): [("x-------..x-----", "0.........0....."), ("x-----x---------", "0.....5.........")],
    ('REGGAETON', 'RIM'): ["...x..x....x..x.", "...x..x.x..x..x."],
    ('REGGAETON', 'CONGA'): ["x..x..x.x..x..x.", "..x..x.x..x..x.x"],
    ('BATIDA', 'CONGA'): ["x..x..x...x..x..", "x.xx..x.x.xx..x.", "..x..x....x..x.."],
    ('BATIDA', 'TOM'): ["......x.......x.", "......x..x....xx"],
    ('GQOM', 'TOM'): ["x..x..x...x..x..", "x..x..x.x..x..x.", "..x..x....x..x..", "x.....x.....x...x...x.....x.x..."],
    ('GQOM', 'VOX'): [("......x.........", "......0........."), ("...x......x.....", "...7......5.....")],
    # 0.38 dub: the shaker of a rockers groove, the open hat on the offbeat, the sub that drops, the organ held, the
    # melodica's lines
    ('DUB', 'SHAKER'): ["xoxoxoxoxoxoxoxo", "..o...o...o...o.", "x.ox..ox..ox..ox"],
    ('DUB', 'OHAT'): ["......x.......x.", "..x.......x.....", "......x.....x.x."],
    ('DUB', 'SUB'): [("x---------------", "0..............."), ("x-------x---x---", "0.......7...5..."), ("x-----..........", "0...............")],
    ('DUB', 'PAD'): [("x---------------x---------------", "n...............s..............."), ("x-------........", "n...............")],
    ('DUB', 'LEAD'): [("x-.x-.x.x---....", "7..5..3.0......."), ("..x...x.x-x-....", "..0...3.5.7.....")],
    # 0.38 hyperpop: the clap of a pop drop, the bass that bites over the 808 (an octave bounce, a riff), the hooks to sing
    ('HYPERPOP', 'CLAP'): ["........x.......", "....x.......x...", "........x.....x."],
    ('HYPERPOP', 'BASS'): [("x.x.x.x.x.x.x.x.", "0.0.c.0.0.0.a.c."), ("x-x-..x-x-..x...", "0.0...7.5...3..."), ("x..x..x...x..x..", "0..0..c...0..7..")],
    ('HYPERPOP', 'LEAD'): [("x---x---x-------", "c...a...7......."), ("x-x-x-x-x-------", "0.3.5.7.a......."), ("..x-..x-..x-x---", "..c...a...7.5...")],
    ('DNB', 'SUB'): [("x---------x-----", "0.........0....."), ("x-------..x---x-", "0.........7...5.")],
    ('DNB', 'RIDE'): ["..x...x...x...x.", "x.x.x.x.x.x.x.x."],
    ('FOOTWORK', 'TOM'): ["..x..x..x..x..x.", "x..x..x..x..x..x"],
    ('FOOTWORK', 'CLAP'): ["....x.......x...", "...x..x....x..x."],
    ('TRANCE', 'OHAT'): ["..x...x...x...x.", "..X...X...X...X.", "..x...x...x...xx"],
    ('TRANCE', 'LEAD'): [("x.xx.xx.x.xx.x.x", "0.37.a7.c.a7.5.3"), ("x--x--x-x--x--x-", "c..a..7.5..7..a."), ("x-------x---x---", "7.......5...3...")],
    ('TRANCE', 'RIDE'): ["..x...x...x...x.", "x.x.x.x.x.x.x.x."],
    ('UKDRILL', 'RIM'): ["...x......x.....", "......x.......x."],
    ('UKDRILL', 'VOX'): [("..........x.....", "..........0....."), ("...x......x.x...", "...7......5.3...")],
    ('HARDCORE', 'PAD'): [("x---------------", "m...............")],
    ('PHONK', 'COWBELL'): ["x..x..x.x..x..x.", "x..x..x...x.x...", "..x..x....x..x.."],
    ('PHONK', 'VOX'): [("x...........x...", "0...........7..."), ("....x.......x...", "....0.......0...")],
    ('BAILEFUNK', 'CONGA'): ["x..x..x...x..x..", "..x..x.x..x..x.x"],
    ('BAILEFUNK', 'TOM'): ["x..x..x...x..x..", "x..x..x.x..x..x.", "......x..x....x."],
    ('MERENGUE', 'CONGA'): ["x.ox..x.x.ox..x.", "..x..xx...x..xx.", "x..x.xx.x..x.xx."],
    ('MERENGUE', 'VOX'): [("x...x.......x...", "0...4.......7..."), ("....x...x...x...", "....7...4...0...")],
    # 0.29 balani: a shaker of 16ths, the djembe's 3-3-2 figures on the low conga, the toms' rolls, the MC's shouts, and
    # the balafon's ostinatos - the high note struck again between the others, the hands in turn - first
    ('BALANI', 'SHAKER'): ["xxxxxxxxxxxxxxxx", "xoxoxoxoxoxoxoxo", "x.xxx.xxx.xxx.xx"],
    ('BALANI', 'CONGA'): ["x..x..x...x..x..", "..x..x.x..x..x.x", "x.xx..x.x.xx..x."],
    ('BALANI', 'TOM'): ["......x.......x.", "x..x..x...x...x.", "............xxxx"],
    ('BALANI', 'VOX'): [("x...............", "0..............."), ("....x.......x...", "....7.......c...")],
    ('BALANI', 'BALAFON'): [("xxxxxxxxxxxxxxxx", "c7c9c7c4c7c9c742"), ("x.xxx.xxx.xxx.xx", "0.479.c97.424.79"),
                         ("xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", "479c479c9742974247979c9c7c947420")],
}

# 0.38: the genres whose KICK may leave the one - DUB's one drop: the kick (and the rim) on the 3 of the bar, nothing
# before it. variations() says which genre it works on, ok() asks
DROP_ONE = {'DUB'}
_GENRE = [None]

# 0.29: parts that take none of the common seeds (their own are many and of another kind: the balafon is not a lead)
PURE = {('BALANI', 'BALAFON')}

# 0.29: four genres left the library (the user's choice): AMAPIANO went into REGGAETON, BASSLINE into UK GARAGE (speed
# garage with the bass in front), GRIME into DUBSTEP, AFRO HOUSE into GQOM and BATIDA. Their best patterns - the ones
# written by hand, the core of each - are seeds of the genre they joined, after its own (its first variation is still its
# most typical; COOK walks from there into them)
MOVED = {
    # AMAPIANO -> REGGAETON: the log drum (its own phrases, then its 0.10 bass lines), the 16th shakers, the rims, the
    # piano's chords of sevenths, the kick with the shuffle, the claps off the beat, the hats in threes, the arpeggios
    ('REGGAETON', 'LOGDRUM'): [("x.....x...x.....x.....x..x......", "0.....0...7.....0.....5..3......"),
                               ("x..x......x..x..", "0..0......7..5.."), ("x-....x...x-.x..", "0.....0...7..5.."),
                               ("...x..x...x.x...", "...0..7...5.3..."), ("x..x....x.x...x.", "0..c....7.5...3."),
                               ("..x..x.x..x..x..", "..0..0.7..3..5..")],
    ('REGGAETON', 'SHAKER'): ["xoxoxoxoxoxoxoxo", "xoxo.oxoxoxo.oxo", "xoxoxoxoxoxoxoxoxoxo.oxoxoxoxo.o"],
    ('REGGAETON', 'RIM'): ["...x......x.....", "......x..x....x."],
    ('REGGAETON', 'CHORD'): [("x.....x...x.....", "n.....n...n....."), ("..x...x...x...x.", "..N...N...n...n.")],
    ('REGGAETON', 'KICK'): ["X..x....X..x....X.......X..x..x."],
    ('REGGAETON', 'SNARE'): ["......x.......x.", "...x...x...x..x."],
    ('REGGAETON', 'HAT'): ["oxxooxxooxxooxxo"],
    ('REGGAETON', 'PERC'): ["..x..x....x..x..", "...x...x...x..xx...x...x..x.x.xx"],
    ('REGGAETON', 'LEAD'): [("x..x..x..x..x...", "0..3..7..a..c..."), ("..x.x...x.x...x.", "..7.3...0.3...5.")],
    # BASSLINE -> UK GARAGE: the four-to-the-floor kicks of speed garage, the bass riffs that jump the octave, the
    # organ's stabs, the sub on the beats, the hats and the perc of a 4x4, the octave arpeggio
    ('UKGARAGE', 'KICK'): ["X...X...X...X...", "X...X...X...X..x", "X......xX...X...", "X...X..x..X.X...X...X...X..xX.x."],
    ('UKGARAGE', 'HAT'): ["..x.x.xx..x.x.xx", ".xx..xx..xx..xx..xx..xx..xx.xxxx"],
    ('UKGARAGE', 'PERC'): ["x.g.x.g.x.g.x.g."],
    ('UKGARAGE', 'BASS'): [("x.x.x.x.x.x.x.x.", "0.c.0.c.0.c.0.c."), ("x..x..x...x..x..", "0..c..0...7..5.."),
                           ("xx..x.x.xx..x.x.", "0c..0.7.0c..3.5.")],
    ('UKGARAGE', 'SUB'): [("x---x---x---x---", "0...0...0...0...")],
    ('UKGARAGE', 'STAB'): [("..x...x...x...x.", "..m...m...m...m."), ("x..x..x...x.....", "m..m..m...m.....")],
    ('UKGARAGE', 'ARP'): [("xxxxxxxxxxxxxxxx", "0c0c3c3c5c5c7c7c")],
    # GRIME -> DUBSTEP: the eskibeat leads of square waves, the string stabs, the broken kicks, the snare on 2 and 4 of
    # its double time, the hats that skip, the bass hits on the flat second, its subs
    ('DUBSTEP', 'KICK'): ["X.....x...X.....", "X..x......x..x.."],
    ('DUBSTEP', 'SNARE'): ["....X.......X...", "........X..x...."],
    ('DUBSTEP', 'HAT'): ["x.x.xxx.x.x.xxx."],
    ('DUBSTEP', 'PERC'): [".......x.......x.......x.....x.x"],
    ('DUBSTEP', 'BASS'): [("x.....x...x.....", "0.....0...1....."), ("X.......X..x....", "0.......0..c...."),
                          ("x..x..x.........", "0..3..5.........")],
    ('DUBSTEP', 'SUB'): [("x---------x-----", "0.........0....."), ("x-------x-x-----", "0.......0.1.....")],
    ('DUBSTEP', 'STAB'): [("x..x..x.........", "m..m..m........."), ("x.....x.....x...", "5.....5.....5...")],
    ('DUBSTEP', 'LEAD'): [("x.x.x.x.x.x.x.x.", "0.3.0.7.0.3.0.a."), ("xxxxxxxxxxxxxxxx", "0c3c7c3c0c3c7c5c")],
    # AFRO HOUSE -> GQOM and BATIDA: the congas in call and answer, the shakers, the toms, the rims, the percussions
    ('GQOM', 'CONGA'): ["x..x..x.o.x.x..o", "..o.x..x..o.x.x.", "x..x..x...x.x..xx..x..x.o.x.x.oo"],
    ('GQOM', 'SHAKER'): ["xoxoxoxoxoxoxoxo", "xo.oxoxoxo.oxoxo"],
    ('GQOM', 'PERC'): ["..x.x..x..x.x..x", "x.x..x..x.x..x..x.x..x..x.x.xx.x"],
    ('GQOM', 'TOM'): ["............x.x.", "..........x..x.."],
    ('BATIDA', 'CONGA'): ["x.ox..x.x.ox..x.", "..o.x..x..o.x.x."],
    ('BATIDA', 'SHAKER'): ["xo.oxoxoxo.oxoxo", "..o...o...o...o."],
    ('BATIDA', 'RIM'): ["...x..x.......x.", "...x..x....x...x"],
    ('BATIDA', 'HAT'): ["..xx..x...xx..x."],
    # 0.38: ELECTRO left the library (the user's choice: HYPERPOP took its place). Its best notes go on, after the genre's
    # own: its bass lines - Miami bass's octave bounce and its climb - as the 808 of baile funk and of phonk (Miami bass's
    # heirs); its arpeggios - electro's octave arpeggio and its triad - to techno, which grew out of electro
    ('BAILEFUNK', 'SUB'): [("x.....x...x.....x.....x.x.....x.", "0.....0...c.....0.....0.c.....7."),
                           ("x.x...x.x.x...x.x.x...x.x-------", "0.c...0.3.5...7.0.c...0.3.......")],
    ('PHONK', 'SUB'): [("x.....x...x.....x.....x.x.....x.", "0.....0...c.....0.....0.c.....7."),
                       ("x.x...x.x.x...x.x.x...x.x-------", "0.c...0.3.5...7.0.c...0.3.......")],
    ('TECHNO', 'ARP'): [("xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", "0c370c370c370c370c370c375c7a5c7a"),
                        ("x.xx.x.xx.x.x.x.x.xx.x.xx-------", "0.37.c.73.0.3.7.0.37.c.7a.......")],
}

KINDS = dict(m=0, M=1, n=2, N=3, s=5)                 # (7 and 5 stay as written)
STRENGTH = {'.': 0.0, '-': 0.0, 'g': 0.3, 'o': 0.5, 'x': 1.0, 'X': 1.25, '2': 1.35, '3': 1.4, '4': 1.45}


def kind(part):
    return 'drum' if part in DRUM else 'mono' if part in MONO else 'chord'


def split(e):
    return (e, None) if isinstance(e, str) else e


def tile(s, n):
    return (s * (n // len(s) + 1))[:n]


def holds(r):
    """1 where a note sounds on (a hit or its '-'), per step"""
    out, on = [], 0
    for c in r:
        on = 1 if c not in '.-' else (on if c == '-' else 0)
        out.append(on)
    return out


def dist(a, b):
    """how unalike two patterns are, in hits per bar (a rest against an accent counts 1.25)"""
    ra, na = split(a)
    rb, nb = split(b)
    n = 64
    ra, rb = tile(ra, n), tile(rb, n)
    na = tile(na, n) if na else None
    nb = tile(nb, n) if nb else None
    ha, hb = holds(ra), holds(rb)
    d = 0.0
    for i in range(n):
        d += abs(STRENGTH[ra[i]] - STRENGTH[rb[i]])
        if na and nb and ra[i] not in '.-' and rb[i] not in '.-' and na[i] != nb[i]:
            d += 0.4
        d += 0.25 * abs(ha[i] - hb[i])
    return d * 16.0 / n


def density(e):
    r, _ = split(e)
    return sum(1 for c in r if c not in '.-') * 16.0 / len(r)


def ok(part, e):
    r, nt = split(e)
    if len(r) not in (16, 32, 64) or (nt is not None and len(nt) != len(r)):
        return False
    if all(c in '.-' for c in r) or r[0] == '-':
        return False
    if part == 'KICK' and r[0] not in 'Xx' and not (_GENRE[0] in DROP_ONE and r.find('X') == 8 and set(r[:8]) == {'.'}):
        return False                                    # (0.38: a one drop, the first hit an accent on the 3)
    dens = density(e)
    caps = dict(KICK=9, CRASH=2, PAD=4, SUB=6, TOM=8, COWBELL=10, CLAP=6, SNARE=8, RIM=7, STAB=6, VOX=6)
    if dens > caps.get(part, 16):
        return False
    if part not in ('CRASH', 'PAD', 'SUB', 'VOX', 'TOM') and dens < 1.0:
        return False
    if nt is not None:
        for c, k in zip(r, nt):
            if c in '.-' and k not in '.-':
                return False
            if c not in '.-' and k in '.-':
                return False
    return True


def mirror(e):
    """a bar said twice (the second half the first again)"""
    r, n = split(e)
    h = len(r) // 2
    return len(r) >= 32 and r[:h] == r[h:] and (n is None or n[:h] == n[h:])


def swap(e):
    """the phrase begun at its second bar: in a loop it is the same phrase"""
    r, n = split(e)
    h = len(r) // 2
    return (r[h:] + r[:h], n[h:] + n[:h]) if n is not None else r[h:] + r[:h]


def four_floor(r):
    return all(r[i] in 'Xx' for i in (0, 4, 8, 12))


def ok2(part, e):
    """0.34: a pattern of the library: two bars (32 steps: the library's measure), and not one bar twice - but a kick
    on every beat, which is"""
    r, _ = split(e)
    if len(r) != 32 or not ok(part, e):
        return False
    if mirror(e) and not (part == 'KICK' and four_floor(r)):
        return False
    return True


# ---- 0.34: the phrases of two bars from the patterns of one
REST = '.' * 16


def cat(a, b):
    ra, na = split(a)
    rb, nb = split(b)
    return (ra + rb, na + nb) if na is not None else ra + rb


def rest_bar(a):
    return (REST, REST) if split(a)[1] is not None else REST


def only(a, keep):
    """the pattern with only the hits at `keep` (their held steps with them)"""
    r, n = split(a)
    out, notes, on = [], [], False
    for i, c in enumerate(r):
        if c not in '.-':
            on = i in keep
        elif c == '.':
            on = False
        out.append(c if on else '.')
        notes.append(n[i] if (n and on) else '.')
    return (''.join(out), ''.join(notes)) if n is not None else ''.join(out)


def stretch(a):
    """at half speed: every step two (a pad, a held sub: the same notes, each twice as long)"""
    r, n = split(a)
    out, notes = [], []
    for i, c in enumerate(r):
        out.append(c * 2 if c in '.-' else c + '-')
        notes.append((n[i] if n else '.') + '.')
    return (''.join(out), ''.join(notes)) if n is not None else ''.join(out)


def _hits(r):
    return [i for i, c in enumerate(r) if c not in '.-']


def turn(part, a, triplets):
    """bar two of a drum that has no sibling near: the same bar with its turn - a kick's pick-up, a snare's ghost, a
    hat's 16th into the one (a full one: its last hit rolls), a percussion's extra hit or its breath"""
    r = list(split(a)[0])
    roll = '3' if triplets else '2'
    if part == 'KICK':
        for i in (15, 14, 11, 7):
            if r[i] == '.':
                r[i] = 'x'
                break
    elif part in ('SNARE', 'CLAP', 'RIM'):
        for i in (15, 7, 14, 13):
            if r[i] == '.':
                r[i] = 'g'
                break
    elif part in ('HAT', 'OHAT', 'RIDE', 'SHAKER'):
        if r[15] == '.':
            r[15] = 'x' if part != 'SHAKER' else 'o'
        elif part in ('HAT', 'SHAKER') and r[14] != '.':
            r[13] = '.'                                  # (full: a breath, then the accent into the one)
            r[14] = 'X'
        else:
            r[15] = roll if part == 'HAT' else 'X'
    elif part == 'CRASH':
        return REST
    else:                                                # PERC, CONGA, TOM, COWBELL
        for i in (14, 15, 13):
            if r[i] == '.':
                r[i] = 'x'
                break
        else:
            r[13] = '.'
    return ''.join(r)


PAIR = dict(KICK=3.3, SNARE=3.0, CLAP=3.0, RIM=4.5, HAT=3.0, OHAT=3.0, RIDE=3.0, SHAKER=3.0, PERC=6.0, CONGA=6.0,
            TOM=6.0, COWBELL=6.0, CRASH=0.0)


def _siblings(part, ones, i, far):
    """the other one-bar patterns that can answer pattern i: the nearest first (a denser one a little before a
    sparser: the second bar is where a phrase turns), none further than `far` hits"""
    a = ones[i]
    c = []
    for j, b in enumerate(ones):
        d = dist(a, b)
        if j != i and 0.2 <= d <= far:
            c.append((d + (0.0 if density(b) >= density(a) else 1.0), j))
    return [ones[j] for _, j in sorted(c)]


def drum_phrases(part, ones, triplets):
    out, fills = [], []
    if part == 'CRASH':
        return [cat(a, REST) for a in ones]              # (a crash opens the phrase: nothing in its second bar)
    if part == 'TOM':                                    # a tom closes the phrase: a fill in the second bar - but the
        for a in ones:                                   # toms that are the groove (gqom, baile funk) play in both
            if density(a) <= 3.0:
                fills.append(cat(REST, a))
    far = PAIR.get(part, 4.0)
    second = []
    for i, a in enumerate(ones):
        sib = _siblings(part, ones, i, far)
        if part == 'TOM' and density(a) <= 3.0:
            continue
        if part == 'KICK' and i == 0 and four_floor(a):
            out.append(cat(a, a))                        # the genre's kick, on every beat: the same in both bars
        if sib:
            out.append(cat(a, sib[0]))
            if len(sib) > 1:
                second.append(cat(a, sib[1]))
        else:
            out.append(cat(a, turn(part, a, triplets)))
    if part == 'TOM' and ones and density(ones[0]) <= 3.0:
        return fills + out + second                      # (the genre's first tom is a fill: the fills first)
    return out + fills + second


def chord_phrases(part, ones):
    """CHORD, STAB, PIANO: a figure of one bar is too much said twice - the figure and then only its first chord (the
    second bar is the echo's); the figure spread, its first half in bar one and its second in bar two; a figure and a
    sibling as its answer"""
    out, pairs = [], []
    for i, a in enumerate(ones):
        h = _hits(split(a)[0])
        if len(h) >= 2:
            out.append(cat(a, only(a, h[:1] if len(h) <= 3 else h[:2])))
        first, last = [x for x in h if x < 8], [x for x in h if x >= 8]
        if first and last:
            out.append(cat(only(a, first), only(a, last)))
        elif len(h) == 1:
            out.append(cat(a, rest_bar(a)))
        sib = _siblings(part, ones, i, 8.0)
        if sib:
            pairs.append(cat(a, sib[0]))
    return out + pairs


def answer(part, a):
    """bar two of a line: the riff again with another ending - where it leaves room, a pick-up on the last 8th leads
    back to the one (on the riff's top note); a riff full to the end loses its last note instead (a breath) and the
    note before it moves"""
    r, n = split(a)
    r, n = list(r), list(n)
    h = _hits(r)
    if not h:
        return a
    used = sorted(set(n[i] for i in h), key=lambda c: int(c, 16))
    last = h[-1]
    if last <= 11 and r[14] == '.' and r[13] != '-':
        r[14] = 'x'
        n[14] = used[-1] if len(used) > 1 else ('7' if used[0] == '0' else '0')
    else:
        r[last] = '.'
        n[last] = '.'
        k = last + 1
        while k < 16 and r[k] == '-':
            r[k] = '.'
            k += 1
        if len(h) >= 2:
            p = h[-2]
            alt = [c for c in used if c != n[p]]
            if alt:
                n[p] = alt[-1]
    return (''.join(r), ''.join(n))


def mono_phrases(part, ones):
    """a line: the riff and its nearest sibling as the answer, the riff and its turnaround; a voice says its word and
    leaves the second bar free (or waits for the second bar to say it)"""
    out, late = [], []
    for i, a in enumerate(ones):
        if part == 'VOX':
            out.append(cat(a, rest_bar(a)))
            late.append(cat(rest_bar(a), a))
            continue
        sib = _siblings(part, ones, i, 7.0)
        if sib:
            out.append(cat(a, sib[0]))
        late.append(cat(a, answer(part, a)))
    return out + late


def phrases(genre, part, seeds, triplets):
    """0.34: the seeds of a part as phrases of two bars (or four): those written by hand on two bars first
    (tools/beat_two.py), then the first of the phrases made from the genre's one-bar patterns, the genre's own long
    patterns as they were written, and the rest of the made ones (not one that is another but for a ghost or the
    colour of a chord). A crash and a tom have phrases common to every genre (a crash opens, a tom closes): first -
    but after the genre's own where it has its own toms (gqom, baile funk, footwork: the toms are the groove)."""
    seen, ones, longs = set(), [], []
    for e in seeds:
        if e in seen or not ok(part, e):
            continue
        seen.add(e)
        r, n = split(e)
        if len(r) == 16:
            ones.append(e)
        else:                                               # (a pattern of four bars: two phrases, the second with its fill)
            for i in range(0, len(r), 32):
                longs.append((r[i:i + 32], n[i:i + 32]) if n is not None else r[i:i + 32])
    k = kind(part)
    if k == 'drum':
        made = drum_phrases(part, ones, triplets)
    elif part == 'PAD':
        made = [stretch(a) for a in ones]
    elif k == 'chord':
        made = chord_phrases(part, ones)
    elif part == 'SUB':
        made = mono_phrases(part, ones) + [stretch(a) for a in ones if '-' in split(a)[0]]
    else:
        made = mono_phrases(part, ones)
    out = []
    twins = k == 'chord' and part != 'PAD'                 # (a riff of chords again with another kind of chord is no news)

    def add(e, gap=0.0):
        if e in out or swap(e) in out or not ok2(part, e) or (gap and any(dist(e, o) < gap for o in out)):
            return
        if gap and twins and any(split(o)[0] == split(e)[0] for o in out):
            return
        out.append(e)
    common = [] if (genre, part) in TWO else TWO_COMMON.get(part, [])
    own = (genre, part) in OWN
    for e in TWO.get((genre, part), []) + ([] if own else common):
        add(e)
    for e in made[:1] + longs:
        add(e)
    for e in (common if own else []):
        add(e, 0.4)
    for e in made[1:]:
        add(e, 0.4)
    return out


# ---- the small changes
def _weak_rests(r, part):
    """rests a hit may go to, weighted: 16ths most, "and"s, beats least (none for a kick's one)"""
    out = []
    for i, c in enumerate(r):
        if c != '.':
            continue
        w = 3 if i % 2 else (2 if i % 4 == 2 else 0.5)
        if part == 'KICK' and i % 16 == 0:
            continue
        out.append((i, w))
    return out


def _pick(rng, items):
    tot = sum(w for _, w in items)
    if tot <= 0:
        return None
    x = rng.random() * tot
    for i, w in items:
        x -= w
        if x <= 0:
            return i
    return items[-1][0]


def _note_for(part, nt, rng, near):
    if part in CHORDS:
        return rng.choice('mmnnNs') if near is None else near
    tones = '0000000013' if part == 'RUMBLE' else '0037a75c'       # (0.34: a rumble is the kick's tail: it stays on the root)
    return rng.choice(tones) if near is None else (near if rng.random() < 0.6 else rng.choice(tones))


def mutate(part, e, rng, triplets):
    r, nt = split(e)
    r, nt = list(r), (list(nt) if nt else None)
    hits = [i for i, c in enumerate(r) if c not in '.-']
    op = rng.choice(['add', 'add', 'add', 'remove', 'shift', 'shift', 'shift', 'accent', 'ratchet', 'fill'] +
                    (['note', 'note', 'hold', 'hold', 'unhold', 'octave'] if nt else ['ghost', 'double']))
    if op == 'add':
        i = _pick(rng, _weak_rests(r, part))
        if i is None:
            return None
        r[i] = rng.choice('xo' if part in ('KICK', 'BASS', 'SUB') else 'xog' if part in ('SNARE', 'CLAP', 'RIM') else 'xxo')
        if nt:
            prev = next((nt[j] for j in range(i, -1, -1) if nt[j] not in '.-'), None)
            nt[i] = _note_for(part, nt, rng, prev)
    elif op == 'remove':
        cand = [(i, 3 if i % 2 else 2 if i % 4 == 2 else 0.4) for i in hits if not (part == 'KICK' and i % 16 == 0) and i != 0]
        i = _pick(rng, cand)
        if i is None:
            return None
        r[i] = '.'
        if nt:
            nt[i] = '.'
        j = i + 1
        while j < len(r) and r[j] == '-':
            r[j] = '.'
            j += 1
    elif op == 'shift':
        cand = [i for i in hits if i != 0 and not (part == 'KICK' and i % 4 == 0)]
        if not cand:
            return None
        i = rng.choice(cand)
        j = i + rng.choice((-1, 1))
        if not 0 < j < len(r) or r[j] != '.':
            return None
        r[j], r[i] = r[i], '.'
        if nt:
            nt[j], nt[i] = nt[i], '.'
        k = i + 1                                      # (a held note does not move with it: it ends)
        while k < len(r) and r[k] == '-':
            r[k] = '.'
            k += 1
    elif op == 'accent':
        if not hits:
            return None
        i = rng.choice(hits)
        r[i] = {'x': 'X', 'X': 'x', 'o': 'x', 'g': 'o'}.get(r[i], r[i])
    elif op == 'ratchet':
        nb = len(r) // 16
        bar = (nb - 1 if rng.random() < 0.7 else rng.randrange(nb)) * 16     # (0.34: mostly where the phrase ends)
        last = [i for i in hits if bar + 12 <= i < bar + 16]
        if not last or part in ('PAD', 'SUB', 'CRASH'):
            return None
        r[last[-1]] = '3' if triplets else '2'
    elif op == 'fill':
        if part in ('PAD', 'SUB', 'CRASH', 'KICK'):
            return None
        bar = (len(r) // 16 - 1) * 16
        i = bar + rng.choice((13, 14, 15))
        if r[i] != '.':
            return None
        r[i] = 'x'
        if nt:
            prev = next((nt[j] for j in range(i, -1, -1) if nt[j] not in '.-'), None)
            nt[i] = _note_for(part, nt, rng, prev)
    elif op == 'ghost':
        i = _pick(rng, [(i, w) for i, w in _weak_rests(r, part) if i % 2])
        if i is None or part in ('KICK', 'CRASH'):
            return None
        r[i] = 'g'
    elif op == 'double':
        if part not in ('HAT', 'SHAKER', 'RIDE', 'OHAT'):
            return None
        r = [c if c != '.' or i % 2 == 0 else 'o' for i, c in enumerate(r)]
    elif op == 'note':
        if not hits:
            return None
        i = rng.choice(hits)
        nt[i] = _note_for(part, nt, rng, None)
    elif op == 'hold':
        cand = [i for i in hits if i + 1 < len(r) and r[i + 1] == '.']
        if not cand or part in ('ARP', 'STAB', 'VOX'):
            return None
        i = rng.choice(cand)
        j = i + 1
        stop = rng.choice((2, 3, 4, 8))
        while j < len(r) and r[j] == '.' and j - i < stop:
            r[j] = '-'
            j += 1
    elif op == 'unhold':
        cand = [i for i, c in enumerate(r) if c == '-']
        if not cand:
            return None
        i = rng.choice(cand)
        while i < len(r) and r[i] == '-':
            r[i] = '.'
            i += 1
    elif op == 'octave':
        if part in CHORDS or not hits:
            return None
        i = rng.choice(hits)
        nt[i] = {'0': 'c', 'c': '0', '7': '0', '3': 'f', '5': '0'}.get(nt[i], '0')
    out = ''.join(r)
    return (out, ''.join(nt)) if nt else out


def variations(genre, part, seeds, count, extra, triplets):
    """count variations (the first the first seed), ordered by likeness; then `extra` more for the Pi"""
    _GENRE[0] = genre                                       # (0.38: ok() asks it - DUB's kick may leave the one)
    rng = random.Random(zlib.crc32(('%s/%s' % (genre, part)).encode()))
    seeds = phrases(genre, part, seeds, triplets)           # 0.34: two bars (or four), never one
    want = count + extra
    pool, seen = [], set()
    for s in seeds:
        if s not in seen:
            seen.add(s)
            pool.append(s)
    front = list(pool)
    for _ in range(4):                                  # four generations of small changes
        nxt = []
        for e in front:
            for _ in range(10):
                m = mutate(part, e, rng, triplets)
                if m is not None and m not in seen and ok2(part, m):
                    seen.add(m)
                    nxt.append(m)
        pool += nxt
        front = nxt
        if len(pool) > 8 * want:
            break
    s0 = pool[0]
    seeds = [e for e in pool if e in set(seeds)]           # (once each, in their order)
    near = {e: min(dist(e, s) for s in seeds) for e in pool}
    ranked = sorted(pool, key=lambda e: (near[e], e))

    def take(into, n, avoid, gap):
        """0.34: a seed at a time, in turn, its nearest candidate that is not yet taken (and `gap` from every one
        taken): every phrase of the part gets its variation, not the nearest phrase all of them"""
        by = {s: sorted((e for e in ranked if e not in seeds), key=lambda e: (dist(e, s), e)) for s in seeds}
        at = {s: 0 for s in seeds}
        moved = True
        while len(into) < n and moved:
            moved = False
            for s in seeds:
                if len(into) >= n:
                    break
                lst = by[s]
                while at[s] < len(lst):
                    e = lst[at[s]]
                    at[s] += 1
                    if e in into or e in avoid or any(dist(e, c) < gap for c in into + avoid):
                        continue
                    if swap(e) in into or swap(e) in avoid:    # (the same loop, begun a bar later)
                        continue
                    into.append(e)
                    moved = True
                    break

    flash = seeds[:count]                                   # the patterns written by hand all go in the FM-1
    for gap in (0.5, 0.25, 0.1):                            # then the nearest that differ by a hit or more (0.34: a hit in
        take(flash, count, [], gap)                         # a phrase of two bars is half a hit a bar)
    pi = [e for e in seeds[count:]][:extra]                 # (0.34: the phrases the FM-1 had no room for: the Pi's first)
    for gap in (0.5, 0.25, 0.1):
        take(pi, extra, flash, gap)

    def chain(start, items):
        """each next the closest (0.34: whatever its first bar - on a track of one bar, where only the first bar of a
        phrase is heard, BEAT goes on to the next that begins with another: sq_beat_next)"""
        order, left = [], list(items)
        prev = start
        while left:
            best = min(left, key=lambda c: (dist(prev, c) + 0.6 * dist(c, s0) + 0.5 * max(0.0, density(prev) - density(c)), c))
            order.append(best)
            left.remove(best)
            prev = best
        return order
    flash = [s0] + chain(s0, [e for e in flash if e != s0])
    return flash, chain(flash[-1], pi)


def parse_band(spec):
    out = []
    for tok in spec.split():
        out.append((tok.rstrip('*'), tok.endswith('*')))
    return out
