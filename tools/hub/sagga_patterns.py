#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.11: the patterns the Pi keeps for the FM-1 (the grid bridge serves them, the SAGGA HUB page lists them).

One text file a genre in <the projects folder>/patterns (TECHNO.txt ...): a line a pattern, PART <tab> pattern <tab>
notes ('-' for a drum); '#' starts a comment. The first time a genre is changed, its file is started from the stock
one (tools/hub/patterns, written by tools/gen_beats.py: the variations that come after the FM-1's). A part's patterns
are numbered in the order of the file, from 0: the FM-1 shows pattern k as the variation after its own (k + 13 of a
main part). Standard library only.

0.37.2, THE LIVE'S VOCABULARY: patterns written by hand for the set (tools/hub/patterns/vocabolario/<GENRE>.txt: the
dub bass, the skank, the cascara, the guira and the tambora, footwork, balani, the hyperpop arpeggios and hooks). A
genre's stock is its file with the vocabulary FIRST - after the file's header, before every pattern -, so on the FM-1
it comes right after the FM-1's own variations (DUB TECHNO's BASS #13 ...), wherever a file of yours is at. Once,
vocabolario() puts it into the files of yours too, in the same place; VOCAB_END closes it there and says it is in.
"""
import os

# the genres in the FM-1's order (sagga_beats.h SQ_GENRE_*), as the files are named (0.29: 22; 0.38: DUB and HYPERPOP
# where EXPERIMENTAL and ELECTRO were)
GENRES = ['TECHNO', 'HARDTECHNO', 'DUBTECHNO', 'HOUSE', 'UKGARAGE', 'UKFUNKY', 'DUBSTEP', 'JUNGLE',
          'REGGAETON', 'BATIDA', 'GQOM', 'DUB', 'HYPERPOP', 'DNB', 'BALANI', 'FOOTWORK', 'TRANCE',
          'UKDRILL', 'HARDCORE', 'PHONK', 'BAILEFUNK', 'MERENGUE']
# 0.29: the genres that left the library and the one each went into; patterns/retired: their stock files (0.29's four
# as 0.28 gave them, 0.38's two as 0.37 and the versions before gave them: a line of a file of yours that is not there
# is one you kept yourself)
RETIRED = {'AMAPIANO': 'REGGAETON', 'BASSLINE': 'UKGARAGE', 'GRIME': 'DUBSTEP', 'AFROHOUSE': 'GQOM',
           'EXPERIMENTAL': 'FOOTWORK', 'ELECTRO': 'TECHNO'}   # (0.38: DUB and HYPERPOP took their places; each to the genre its dice drew from)
# the parts in SQ_FUNC_* order (PROG and KIT have no patterns of their own; 0.40: PROG is the place of a number only -
# the FM-1 has no PROG any more)
PARTS = ['KICK', 'SNARE', 'HAT', 'PERC', 'BASS', 'CHORD', 'ARP', 'PROG', 'KIT',
         'CLAP', 'OHAT', 'RIDE', 'SHAKER', 'CONGA', 'TOM', 'RIM', 'CRASH', 'COWBELL',
         'RUMBLE', 'SUB', 'LOGDRUM', 'STAB', 'PAD', 'PIANO', 'LEAD', 'VOX', 'BALAFON']   # (0.29: the balafon)
DRUM = {'KICK', 'SNARE', 'HAT', 'PERC', 'CLAP', 'OHAT', 'RIDE', 'SHAKER', 'CONGA', 'TOM', 'RIM', 'CRASH', 'COWBELL'}
CHORDS = {'CHORD', 'STAB', 'PAD', 'PIANO'}
HITS = set('xXog234')
# a part's family (tools/beat_parts.py FAMILY): a part the genre has not is taken as its family's part
FAMILY = dict(KICK='KICK', SNARE='SNARE', HAT='HAT', PERC='PERC', BASS='BASS', CHORD='CHORD', ARP='ARP',
              CLAP='SNARE', OHAT='HAT', RIDE='HAT', SHAKER='HAT', CONGA='PERC', TOM='PERC', RIM='SNARE', CRASH='PERC',
              COWBELL='PERC', RUMBLE='BASS', SUB='BASS', LOGDRUM='BASS', STAB='CHORD', PAD='CHORD', PIANO='CHORD',
              LEAD='ARP', VOX='ARP', BALAFON='ARP')
MAX_STEPS = 64
STOCK = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'patterns')
RETIRED_MARK = '# 0.29: the patterns you kept in %s (a genre that left the library) are here, after these'
# 0.34: the library became phrases of two bars (tools/beat_two.py), and the stock patterns with it. BEFORE_034: the stock
# files as they were until 0.33 (a line of a file of yours that is not there is one you kept yourself)
BEFORE_034 = 'before-0.34'
RESTOCK_MARK = '# 0.34: the stock patterns above are the phrases of two bars of 0.34; the ones you kept yourself are here, after them'
# 0.37.2: the live's vocabulary, a file a genre in this folder of the stock; VOCAB_END follows it wherever it goes
VOCAB = 'vocabolario'
VOCAB_END = '# 0.37.2: qui finisce il vocabolario del live; sotto, i pattern di prima'


def kind(part):
    return 'drum' if part in DRUM else 'chord' if part in CHORDS else 'mono'


def valid(part, text, notes):
    """None if (text, notes) is a pattern of the part, else why not"""
    if part not in PARTS or part in ('PROG', 'KIT'):
        return 'no such part'
    if not text or len(text) > MAX_STEPS or any(c not in '.-' and c not in HITS for c in text):
        return 'the pattern: 1 to 64 of . x X o g 2 3 4 -'
    if text[0] == '-' or all(c in '.-' for c in text):
        return 'nothing plays'
    if kind(part) == 'drum':
        return None if notes in (None, '', '-') else 'a drum has no notes'
    if not notes or len(notes) != len(text):
        return 'the notes: one a step'
    ok = '0123456789abcdef' if kind(part) == 'mono' else 'mMnN7s5'
    for c, k in zip(text, notes):
        if c in HITS and k not in ok:
            return 'a note that is not one: %r' % k
        if c not in HITS and k not in '.-':
            return 'a note where nothing plays'
    return None


def _read(path):
    """a file's lines; None if it cannot be read"""
    try:
        with open(path, encoding='utf-8') as f:
            return f.read().splitlines()
    except (OSError, TypeError, UnicodeDecodeError):
        return None


def with_vocab(lines, vocab):
    """0.37.2: a genre file's lines with the vocabulary after its header (the comments and blank lines it begins
    with), before every pattern, and VOCAB_END after it; no vocabulary: the lines as they are"""
    if not vocab:
        return list(lines)
    i = 0
    while i < len(lines) and (not lines[i].strip() or lines[i].strip().startswith('#')):
        i += 1
    return list(lines[:i]) + list(vocab) + [VOCAB_END] + list(lines[i:])


def parse(lines):
    """[(line number, part, text, notes)] of a genre file's lines, in their order: the lines that are patterns"""
    out = []
    for i, ln in enumerate(lines):
        s = ln.strip()
        if not s or s.startswith('#'):
            continue
        f = s.split('\t') if '\t' in s else s.split()
        if len(f) < 2:
            continue
        part, text = f[0].upper(), f[1]
        notes = f[2] if len(f) > 2 and f[2] != '-' else None
        if valid(part, text, notes) is None:
            out.append((i, part, text, notes))
    return out


class Patterns:
    """the files of one folder; writer(path, data) writes a file (the BootWriter's write: the folder may be on a
    partition kept read-only)"""

    def __init__(self, folder, stock=STOCK, writer=None):
        self.folder, self.stock = folder, stock
        self.writer = writer

    def vocab(self, genre):
        """0.37.2: the lines of the genre's vocabulary (its comments too); [] if it has none"""
        if not self.stock:
            return []
        return _read(os.path.join(self.stock, VOCAB, '%s.txt' % genre)) or []

    def stock_lines(self, genre):
        """the genre's stock: its file with the vocabulary first (0.37.2); [] if there is none"""
        lines = _read(os.path.join(self.stock, '%s.txt' % genre)) if self.stock else None
        return with_vocab(lines, self.vocab(genre)) if lines is not None else []

    def lines(self, genre):
        mine = os.path.join(self.folder, '%s.txt' % genre)
        if os.path.isfile(mine):
            return _read(mine) or []
        return self.stock_lines(genre)

    def entries(self, genre):
        """[(line number, part, text, notes)] of a genre, in the file's order"""
        return parse(self.lines(genre))

    def of(self, genre, part):
        return [(t, n) for _, p, t, n in self.entries(genre) if p == part]

    def summary(self):
        """{genre: {part: count}}"""
        out = {}
        for g in GENRES:
            c = {}
            for _, p, _, _ in self.entries(g):
                c[p] = c.get(p, 0) + 1
            out[g] = c
        return out

    def _write(self, genre, lines):
        path = os.path.join(self.folder, '%s.txt' % genre)
        data = ('\n'.join(lines) + '\n').encode('utf-8')
        if self.writer:
            self.writer(path, data)
        else:
            os.makedirs(self.folder, exist_ok=True)
            tmp = path + '.part'
            with open(tmp, 'wb') as f:
                f.write(data)
            os.replace(tmp, path)

    def add(self, genre, part, text, notes):
        """keeps a new pattern at the end of the genre's file; returns its number among the part's"""
        if genre not in GENRES:
            raise ValueError('no such genre')
        why = valid(part, text, notes)
        if why:
            raise ValueError(why)
        lines = self.lines(genre) or ['# SAGGA SEQ 0.11 pattern library, %s: PART, the pattern, its notes (- for a drum).' % genre]
        lines.append('%s\t%s\t%s' % (part, text, notes if kind(part) != 'drum' else '-'))
        self._write(genre, lines)
        return len(self.of(genre, part)) - 1

    def retire(self):
        """0.29: the patterns you kept yourself in a genre that left the library (SEQ + SAVE, or the page) go to the end of
        the genre it went into, each under its part (one that genre has not: the part of the same family it has; none:
        it stays in the old file, which is left as it was). Once: the genre's file says so. -> how many moved"""
        moved = 0
        for old, new in RETIRED.items():
            if not os.path.isfile(os.path.join(self.folder, '%s.txt' % old)):
                continue
            mark = RETIRED_MARK % old
            lines = self.lines(new)
            if any(ln.startswith(mark) for ln in lines):
                continue
            stock = set()
            path = os.path.join(self.stock, 'retired', '%s.txt' % old) if self.stock else None
            if path and os.path.isfile(path):
                stock = {(p, t, n) for _, p, t, n in Patterns(os.path.join(self.stock, 'retired'), stock=None).entries(old)}
            yours = [(p, t, n) for _, p, t, n in Patterns(self.folder, stock=None).entries(old) if (p, t, n) not in stock]
            if not yours:
                continue
            have = {p for _, p, _, _ in self.entries(new)}
            lines = lines or ['# SAGGA SEQ 0.11 pattern library, %s: PART, the pattern, its notes (- for a drum).' % new]
            lines.append(mark)
            for part, text, notes in yours:
                to = part if part in have else next((q for q in PARTS if q in have and FAMILY.get(q) == FAMILY.get(part)), None)
                if to is None or valid(to, text, notes):
                    continue
                lines.append('%s\t%s\t%s' % (to, text, notes if kind(to) != 'drum' else '-'))
                moved += 1
            self._write(new, lines)
        return moved

    def restock(self):
        """0.34: a genre's file of yours began as a copy of the stock of its day (the first pattern you kept in it), and
        still holds those stock patterns - bars of sixteen steps. They give way to the stock of 0.34, the phrases of two
        bars; the patterns you kept yourself (every line that is not of the stock before 0.34) follow them, in their
        order: their numbers on the FM-1 are the ones they had (after the stock's). Once: the file says so. A stock
        pattern you deleted comes back as its phrase (the page deletes it again). -> how many files were made again"""
        made = 0
        if not self.stock:
            return 0
        before = os.path.join(self.stock, BEFORE_034)
        for g in GENRES:
            mine, new = os.path.join(self.folder, '%s.txt' % g), os.path.join(self.stock, '%s.txt' % g)
            if not os.path.isfile(mine) or not os.path.isfile(new):
                continue
            lines = _read(mine)
            if lines is None or any(ln.startswith(RESTOCK_MARK) for ln in lines):   # (0.37.2: one that cannot be read stays)
                continue
            key = lambda e: (e[1], e[2], e[3])
            old = {key(e) for e in Patterns(before, stock=None).entries(g)} if os.path.isdir(before) else set()
            out = self.stock_lines(g)                                    # (0.37.2: the vocabulary first, as in the stock)
            now = {key(e) for e in parse(out)}
            yours, seen = [], set()
            for e in Patterns(self.folder, stock=None).entries(g):
                k = key(e)
                if k in old or k in now or k in seen:
                    continue
                seen.add(k)
                yours.append(k)
            out.append(RESTOCK_MARK)
            keep = [ln for ln in lines if ln.startswith(RETIRED_MARK.split('%s')[0])]       # (0.29's note stays: it is read at every start)
            out += keep
            for part, text, notes in yours:
                out.append('%s\t%s\t%s' % (part, text, notes if kind(part) != 'drum' else '-'))
            self._write(g, out)
            made += 1
        return made

    def vocabolario(self):
        """0.37.2: the live's vocabulary goes into the genre files of yours as it is in the stock: after the file's
        header, before every pattern, VOCAB_END after it. Your patterns follow it in their order (on the FM-1 their
        numbers move on by the vocabulary's; the vocabulary's are the same as everyone's). Once a file: VOCAB_END says
        it is in. A file that cannot be read is left as it is. -> how many files"""
        made = 0
        for g in GENRES:
            mine = os.path.join(self.folder, '%s.txt' % g)
            vocab = self.vocab(g)
            if not vocab or not os.path.isfile(mine):
                continue
            lines = _read(mine)
            if lines is None or any(ln.startswith(VOCAB_END) for ln in lines):
                continue
            self._write(g, with_vocab(lines, vocab))
            made += 1
        return made

    def delete(self, genre, part, k):
        """takes pattern k of a part away; True if there was one"""
        ents = [e for e in self.entries(genre) if e[1] == part]
        if genre not in GENRES or not 0 <= k < len(ents):
            return False
        drop = ents[k][0]
        lines = [ln for i, ln in enumerate(self.lines(genre)) if i != drop]
        self._write(genre, lines)
        return True
