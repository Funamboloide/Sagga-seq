#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-only
"""SAGGA SEQ 0.42: THE PILOT (il pilota) - the arc of a whole piece, led by the Pi on the FM-1.

The idea is HUMUS's ARCO (a twin of SAGGA's, December 2026): for the time chosen (5 to 60 minutes) the pilot leads the
form of the piece, phrase after phrase - two phrases GROOVE, two DROP, then rounds of BREAK, BUILD and three
DROP, and at the end GROOVE and OUTRO, where the piece stops.

0.47: THE SECTIONS HAVE THE NAMES EVERYBODY USES - GROOVE, DROP, BREAK, BUILD, OUTRO (0.42-0.46: ESSENZIALE, PIENO,
RESPIRO, TENSIONE, FINE). What each does is as it was; a state kept by 0.46 is taken up again under the new names. The
grid's view is called AUTO (REGIA until 0.46), the move that goes back BACK (it was INDIETRO in these notes: the
FM-1's screen always said BACK), and SAVE + white 16 SAVE THE SET (SALVA VIAGGIO here).

0.44: IT PLAYS THE JOURNEY'S OWN MOVES, through the regista's MOSSA (SysEx 59, the FM-1 of 0.44; docs/SAGGA-SEQ.md):
the tracks of a group go OUT and come back IN in the journey's queue (SEZIONE), with FILL, RISER and DROP - at the
phrase's boundary, to the tick, by the FM-1 itself; they are in the queue (the player sees them, and may cancel
them), and in the trail: BACK goes back through a piloted piece, and SAVE THE SET makes scenes and a song of it.
(0.42-0.43 set the groups' SOLOS, taps on the remote's channel 12 timed from the Pi 40 ms before the boundary, and the
moves on channel 13: it needed the remote on 13 + 14, the trail did not know a solo, and a late message moved the
section by ear.) Nothing of the remote is needed any more.

It runs inside the grid bridge (tools/sagga_grid_bridge.py) as a regista (SysEx 50-5A): the FM-1 says where it is at
every bar line (STATO: the bar since PLAY, the bar of the phrase, how long the phrase is, playing or not), and the
grid's AUTO view has the pilot on its row 1. The sections, made of the FM-1's own moves:

  GROOVE  the drums and the bass (the melodic tracks out), energy 35: how the piece opens, and its last phrase but one
  DROP    everything: it comes with the move of the same name, DROP (a fill, the tracks taken out back in, energy
          85); a DROP phrase that goes on into the next ends with a FILL, and so does one that goes into another section
  BREAK   the breakdown: only the melodic tracks (the drums and the bass out), the energy down to 40. (The MOVE called
          BREAK is another thing - a bar with the selected track alone, or two bars of silence: the pilot does not use it)
  BUILD   the build-up: the drums and the melodic tracks (the bass out), energy 60, a RISER (the snare rolls, the
          energy climbs in the last 4 bars) - and then DROP, always
  OUTRO   only the melodic tracks, the energy down to 0; the transport stops at the end of the phrase

0.46.3 (the FM-1's): THE OUTRO IS IN THE SONG. The stop at the end of OUTRO's phrase is on the phrase's line, and the
FM-1 stopped there before it wrote the phrase in the trail: SAVE THE SET saved a piloted piece without its OUTRO.
The FM-1 of 0.46.3 writes the phrase the stop ends; nothing changes here. (An FM-1 before 0.46.3: as it was.)

0.46.1: THE ENERGY IS GIVEN BACK (the FM-1 of 0.46.1, protocol 6). The sections set the journey's energy; the FM-1
keeps the one the player had before the pilot first set it - and what the hands set meanwhile - and the pilot asks for
it back (ENERGIA 127) when it has done leading: at once when it is turned off; after an OUTRO four bars after the stop
(the last notes ring out as OUTRO left them) - or at the next PLAY, if that comes first. Until 0.46.0 the energy stayed where the last section had put it - at 0
after an OUTRO, and the next thing played sounded thin. (An FM-1 before 0.46.1: as it was.)

0.47.2: A SECTION'S PAD ALWAYS DOES WHAT IT SAYS, AND THE PLAYER'S DROP IS THE PILOT'S (HUMUS's author's, who measured
0.47.1). The pad of the section that is on already says it again, whole: DROP's is a new DROP, BREAK's takes the drums
and the bass out even when the hands, or a DROP, have brought them back in. And a DROP of the player's own - the MOVES
page's, the grid's fourth row, the remote's - is the section DROP, as if its pad had been tapped: the plan goes on after
it, with no BREAK at the same boundary and no RISER under it. The last word is the player's: a section's pad tapped
after the DROP, or a DROP after the pad; a DROP taken back out of the queue leaves everything as it was. (The FM-1 of
0.47.1 says of its DROPs; with one before it the pads are heard, and the player's DROP is only the player's.)

0.47.3: SECOND THOUGHTS (HUMUS's author's, who measured 0.47.2; the last two seen in front of the real firmware). The FM-1
says of a DROP at the bar lines: a section's pad tapped right after the DROP, in the same bar, was taken for the first of
the two, and the DROP came. Now the pilot asks (DIMMI: the FM-1 says its STATO at once). A DROP taken back out of the queue
in the last bar left a DROP where a DROP's plan had its BREAK, and an OUTRO that did not stop: the BREAK comes at the next
bar, the piece stops a bar later - or goes on with the section whose pad is tapped in that same bar. The queue is taken
back from its end: with the DROP go the moves of a section whose pad came after it, and that section is said again. BUILD's
pad in the last phrase but two put its DROP in the OUTRO's place, and nobody ended the piece: GROOVE and OUTRO come after
it. (What the FM-1 does not say: a DROP asked for again while one waits already - after a section's pad that pad's section
comes.)

When: everything goes at the start of the phrase's last bar, into the queue: it runs at the boundary whatever MOVES AT
says (the phrase, or every bar), and a DROP or a FILL still fills that bar. The energy moves from then (ENERGIA).
What the hands do stays until the next change of section, or until a section is asked for with its pad: a track brought
in or taken out is the journey's, as the pilot's are. A DROP brings back every track that is out - the player's too.

The AUTO view, row 1 (LEDs: 0 off, 1 lit, 2 passing):
   1        the pilot on / off (passing: on, and waiting - for the phrase it starts at, or for PLAY)
   2-7      how long: 5, 10, 15, 20, 30, 60 minutes (counted from now when it is already running)
   9-13     GROOVE, DROP, BREAK, BUILD, OUTRO: lit the one playing, passing the one coming (the one playing too, when it
            is asked for again; DROP whenever a DROP waits in the queue, whoever asked for it). A tap: that
            section at the next phrase (in the phrase's last bar, once the boundary is prepared: at the one after),
            then the plan goes on; with the pilot off a section stays until another is tapped (a BUILD goes into
            DROP, an OUTRO stops)
   14-16    where the arc is: the intro, the body, the end
Pad 8 does nothing. Turning the pilot off brings back, at the next bar, the tracks its section had taken out.

The bridge can be restarted under it (a Launchpad's cable, the service): the pilot keeps its state in a file and takes
it up again where the FM-1 is (the phrases that went by meanwhile counted); what its section asks of the tracks is
said again - the same moves twice change nothing.
"""

import json
import os
import time

GROOVE, DROP, BREAK, BUILD, OUTRO = "GROOVE", "DROP", "BREAK", "BUILD", "OUTRO"
SECTIONS = (GROOVE, DROP, BREAK, BUILD, OUTRO)
OLD_NAMES = {"ESSENZIALE": GROOVE, "PIENO": DROP, "RESPIRO": BREAK, "TENSIONE": BUILD, "FINE": OUTRO}   # 0.42-0.46: a state kept by them is read

# HUMUS's club arc, in phrases: the middle block repeats as long as the time asked for has room
INTRO = ((GROOVE, 2), (DROP, 2))
BODY = ((BREAK, 1), (BUILD, 1), (DROP, 3))
ENDING = ((GROOVE, 1), (OUTRO, 1))
MIN_PHRASES = 6

MINUTES = (5, 10, 15, 20, 30, 60)                     # pads 2-7
DEFAULT_MINUTES = 20

ENERGY = {GROOVE: 35, BREAK: 40, BUILD: 60, OUTRO: 0}     # (the section DROP: the move DROP's own 85)
DRUMS, BASS, MELODIC = 1, 2, 4                        # the groups, as MOSSA SEZIONE takes them
GROUPS = {GROOVE: DRUMS | BASS, DROP: DRUMS | BASS | MELODIC, BREAK: MELODIC, BUILD: DRUMS | MELODIC, OUTRO: MELODIC}
ALL = DRUMS | BASS | MELODIC

# the regista's MOSSA (firmware/src/sagga_viaggio.c): the journey's own moves, and the regista's
MV_FILL, MV_RISER, MV_DROP = 4, 6, 7
MV_SEZIONE, MV_STOP, MV_ADESSO, MV_ENERGIA, MV_DIMMI = 0x40, 0x41, 0x43, 0x44, 0x47
MIN_PROTOCOL = 3                                      # the FM-1 of 0.44 (STATO's version): MOSSA came with it
V_ENERGIA = 6                                         # 0.46.1: the FM-1 keeps the player's energy and gives it back (ENERGIA 127)
V_DROP = 7                                            # 0.47.1: STATO says a DROP that waits in the queue (1) and one that has run in the phrase (2)
ENERGY_BACK = 127                                     # ... ENERGIA's A for it
ENERGY_BACK_BARS = 4.0                                # ... after OUTRO's end it comes back this many bars later (or at PLAY)

DEFAULT_BAR_S = 60.0 * 4 / 128                        # a bar before one was heard: 128 BPM
SILENT_BARS = 2.5                                     # no bar line for this many bars: the transport stopped
STATE_FILE = "/run/sagga-pilota.json"
STATE_FRESH_S = 900.0                                 # a state older than this is not taken up again



def expand(blocks):
    """((section, phrases), ...) -> one section a phrase"""
    return [s for s, n in blocks for _ in range(n)]


def _body_and_rest(n):
    """n phrases of the middle: rounds of the body, then what is left (3 or more: a break, a build and DROP)"""
    body = expand(BODY)
    k = max(0, n) // len(body)
    out = body * k
    rest = n - k * len(body)
    if rest >= 3:
        out += [BREAK, BUILD] + [DROP] * (rest - 2)
    elif rest > 0:
        out += [DROP] * rest
    return out


def plan(phrases):
    """HUMUS's arc for so many phrases (at least 6): the intro, as many rounds of the body as fit, what is left, the
    end -> a list of sections, one a phrase"""
    n = max(MIN_PHRASES, int(phrases))
    intro, outro = expand(INTRO), expand(ENDING)
    return intro + _body_and_rest(n - len(intro) - len(outro)) + outro


def tail(phrases, after=None):
    """the rest of an arc of so many phrases, after a phrase of section `after`: rounds of the body, then the end (a
    BUILD always goes into DROP)"""
    n = max(1, int(phrases))
    out = []
    if after == BUILD and n > 1:
        out.append(DROP)
        n -= 1
    if n == 1:
        return out + [OUTRO]
    return out + _body_and_rest(n - len(expand(ENDING))) + expand(ENDING)


def phrases_for(minutes, bar_s, bars):
    """how many phrases of `bars` bars of bar_s seconds make that many minutes (at least one)"""
    return max(1, int(round(minutes * 60.0 / (max(0.1, bar_s) * max(1, bars)))))


def summary(sections):
    """['DROP', 'DROP', 'BREAK'] -> 'DROP 2, BREAK 1'"""
    out, last, n = [], None, 0
    for s in sections:
        if s == last:
            n += 1
            continue
        if last is not None:
            out.append("%s %d" % (last, n))
        last, n = s, 1
    if last is not None:
        out.append("%s %d" % (last, n))
    return ", ".join(out)


class Pilota:
    """The pilot. mossa(kind, a, b) queues a move on the FM-1 (the bridge's Regista.mossa), led(list16) lights the AUTO
    view's row 1. The bridge calls on_stato with every STATO, on_key with a pad of the row and tick(now) at every turn
    of its loop; wait(now) says how soon tick wants to run."""

    def __init__(self, mossa, led, log=print, minutes=DEFAULT_MINUTES, state_path=None, clock=time.monotonic, wall=time.time):
        self.mossa, self.led_out, self.log, self.clock, self.wall = mossa, led, log, clock, wall
        self.state_path = state_path
        self.minutes = minutes if minutes in MINUTES else DEFAULT_MINUTES
        self.on = False                 # the plan leads
        self.armed = False              # on, its first phrase not begun yet
        self.plan = []                  # one section a phrase
        self.pos = -1                   # the plan's phrase that plays (-1: none yet)
        self.replan = False             # the plan is made again from the bars heard while the intro plays
        self.section = None             # what sounds now (the plan's, or a pad's)
        self.request = None             # a pad's section, the pilot off, for the next phrase not prepared yet
        self.coming = None              # the section the coming boundary brings, once it is prepared (the last bar)
        self.prepared = False           # the coming boundary is prepared (coming may be None: the end)
        self.groups = ALL               # the groups the pilot asked to play last
        self.again = False              # after a restart of the bridge: what the section asks is said again
        self.old_fm1 = False            # the FM-1 is before 0.44: it takes no MOSSA
        self.st = None                  # the last STATO
        self.playing = False
        self.bar_s = None               # a bar, as heard
        self.bar_at = None              # (the bar since PLAY, when its STATO came)
        self.on_line = False            # 0.46.1: ... and that STATO came at the bar's line (not one asked for in its middle)
        self.phrase_bar0 = None         # the bar since PLAY where the phrase playing began
        self.due = []                   # [(when, kind, what)]: "finish" the piece
        self.stop_sent = False          # OUTRO: the stop at the end of the bar is asked
        self.lent = False               # 0.46.1: the pilot has set the energy: the player's is to be given back
        self.asked = 0                  # 0.47.2: a section's pad was tapped for the boundary to come (1), for the one after it (2)
        self.last_word = False          # 0.47.2: ... after a DROP of the player's that waits in the queue: the pad's section comes, not DROP
        self.tell = False               # 0.47.3: ... a DROP made in the same bar as the pad: the FM-1 is asked, and has not answered yet
        self.drop_under = False         # 0.47.2: ... and that DROP has run in the phrase that plays: it is not the section
        self.undrop = None              # 0.47.2: a DROP is on its way: (the groups before it, the section that was to come): if it does not come
        self.shown = None               # the LEDs sent last
        self.part = 0                   # for the LEDs: 0 the intro, 1 the body, 2 the end
        self._load()

    # ---- the outside ------------------------------------------------------------------------------------------
    def leds(self):
        v = [0] * 16
        if self.on:
            v[0] = 2 if (self.armed or not self.playing) else 1
        if self.minutes in MINUTES:
            v[1 + MINUTES.index(self.minutes)] = 1
        if self.section in SECTIONS:
            v[8 + SECTIONS.index(self.section)] = 1
        nxt = self._next_said()                           # (0.47.2: the one that plays passes too, when it is asked for again
        again = self.asked == 1 or (nxt == DROP and int((self.st or {}).get("drop") or 0) & 1)      # ... or a DROP waits)
        if nxt in SECTIONS and (nxt != self.section or again):
            v[8 + SECTIONS.index(nxt)] = 2
        if self.on and not self.armed:
            v[13 + self.part] = 1
        return v

    def show(self, force=False):
        v = self.leds()
        if force or v != self.shown:
            self.shown = v
            self.led_out(v)

    def status(self):
        """what the hub's page shows (the bridge writes it into /run/sagga-grid.json)"""
        return dict(on=self.on, armed=self.armed, minutes=self.minutes, section=self.section, coming=self._next_said(),
                    phrase=self.pos + 1 if self.on else 0, phrases=len(self.plan) if self.on else 0, playing=self.playing,
                    old_fm1=self.old_fm1, drop=self.drop_in())

    def drop_in(self):
        """0.47.1: in how many phrases a DROP LANDS (a DROP that goes on lands nowhere) - 1: at the boundary to come, 2: at
        the one after it, 0: at none of the two, as far as can be told now. The garden asks (giardino.py: THE DROP CALLS
        EVERYBODY - HUMUS's author's)"""
        s0, s1 = (None if self.armed else self.section), self.next_section()
        if self.on:
            i = (0 if self.armed else self.pos + 1) + 1
            s2 = self.plan[i] if 0 <= i < len(self.plan) else None
        else:                                             # (the pilot off, the sections asked for with their pads: one stays until
            if s1 is None:                                # another is tapped, one tapped in the phrase's last bar comes after the
                s1 = s0                                   # boundary prepared, and a BUILD goes into DROP)
            s2 = self.request if self.prepared and self.request else DROP if s1 == BUILD else None
        if s1 == DROP and (s0 != DROP or self.asked == 1):   # (0.47.2: ... or one asked for while DROP is on)
            return 1
        return 2 if s2 == DROP and (s1 != DROP or self.asked == 2) else 0

    def wait(self, now):
        """seconds until tick() has something to send (None: nothing waits)"""
        if not self.due:
            return None
        return max(0.0, min(d[0] for d in self.due) - now)

    def tick(self, now=None):
        now = self.clock() if now is None else now
        if self.due:
            go = sorted((d for d in self.due if d[0] <= now), key=lambda d: d[0])
            if go:
                self.due = [d for d in self.due if d[0] > now]
                for _, kind, what in go:
                    if kind == "finish":
                        self._finish()
                    elif kind == "energy":
                        self._energy_back()
                        self._save()
        if self.playing and self.bar_at is not None and now - self.bar_at[1] > SILENT_BARS * (self.bar_s or DEFAULT_BAR_S):
            self._stopped()                               # (the FM-1 sends no STATO when it stops: no bar line came)

    # ---- the sections ---------------------------------------------------------------------------------------------
    def next_section(self):
        """the section the next phrase brings (None: the piece ends, or nothing changes)"""
        if self.prepared:
            return self.coming
        if self.on:
            if self.armed:
                return self.plan[0] if self.plan else None
            i = self.pos + 1
            return self.plan[i] if 0 <= i < len(self.plan) else None
        if self.request:
            return self.request
        if self.section == BUILD:
            return DROP
        return None

    # 0.47.2, WHAT IS ASKED FOR IS DONE, AND THE PLAYER'S DROP IS THE PILOT'S (HUMUS's author's proposal, after measuring 0.47.1,
    # and what the real firmware showed of it). Since 0.44 the pilot sent what a section needs only when the section
    # CHANGED, as it thought. So the pad of the section it thought was on did nothing: with the pilot off, DROP's pad made one
    # DROP and no other (a FILL) until another section's pad had been tapped; and BREAK's pad did nothing once the player had
    # brought the drums back in, or had made a DROP of his own. A section asked for with its pad is now said whole (`asked`):
    # its groups, its energy; DROP's is a DROP.
    # The other half: a DROP of the player's own - the MOVES page's, the grid's fourth row, the remote's - was no DROP to the
    # pilot. In the last phrase of a DROP the plan's BREAK came at the same boundary, after it in the queue: only the melodic
    # tracks landed. In a BREAK the DROP landed whole, and the pilot, sure it was a BUILD, put its RISER under it. The FM-1 of
    # 0.47.1 says that a DROP waits in the queue, and that one has run in the phrase that plays (STATO's last byte): one that
    # waits when the phrase's last bar begins is the section DROP, as if its pad had been tapped (it is in the queue already:
    # no second one is sent); one that has run without the pilot knowing - asked for in the last bar, or with NOW, or with
    # MOVES AT on the bar - is what plays: the section is DROP from there. The plan goes on after it. The last word is the
    # player's: a section's pad tapped after the DROP
    def _drop_waits(self, nxt):
        """a DROP of the player's waits in the queue, and the boundary to come was to bring something else (nxt)"""
        return bool(int((self.st or {}).get("drop") or 0) & 1 and not self.prepared and not self.last_word
                    and nxt != DROP and (nxt or self.section))

    def _next_said(self):
        """next_section() for the LEDs and the page: with a DROP of the player's that waits, DROP (0.47.3: and with nothing
        else to come, no section on and the pilot off, too: the light says what the FM-1 will do)"""
        nxt = self.next_section()
        return DROP if self._drop_waits(nxt) or (nxt is None and int((self.st or {}).get("drop") or 0) & 1) else nxt

    def _dropped(self, boundary):
        """a DROP of the player's has run in the phrase that plays (boundary: at the line of the one that begins now) ->
        True when the pilot had something else in mind: from here the section is DROP"""
        nxt = self.next_section() if boundary else None   # (what this line brings - prepared, or not: the last bar's STATO lost)
        if self.stop_sent or (nxt or self.section) in (None, DROP):
            return False
        i = self.pos + (1 if boundary else 0)
        if self.on and 0 <= i < len(self.plan):
            self.plan = self.plan[:i] + [DROP] + self.plan[i + 1:]
            if i + 1 >= len(self.plan):
                self.plan += expand(ENDING)
            self.replan = False
        self.groups = ALL                                 # (it has brought every track in)
        if nxt is None:
            self.section = DROP
        elif self.prepared:
            self.coming = DROP
        elif not self.on:
            self.request = DROP
        self.log("pilot: your DROP - the section is DROP")
        return True

    def _set_groups(self, sec, now=False):
        """the groups of section sec play: an OUT for every track in of the others, an IN for every track out of these,
        into the journey's queue (the same asked twice changes nothing). now: the queue at the next bar (stopped: at
        once) - else it runs at the phrase's boundary"""
        self.groups = GROUPS.get(sec, ALL)
        self.mossa(MV_SEZIONE, self.groups, 0)
        if now:
            self.mossa(MV_ADESSO, 0, 0)

    def _energy(self, sec):
        if sec in ENERGY:
            self._energy_mine()
            self.mossa(MV_ENERGIA, ENERGY[sec], 0)

    def _energy_mine(self):
        """0.46.1: the pilot is about to set the energy (a section's, a DROP's 85): the FM-1 keeps the player's own, to
        be given back when the pilot has done - and one that waited to be given back does not come any more"""
        self.due = [d for d in self.due if d[1] != "energy"]
        self.lent = True

    def _energy_back(self, after=None):
        """0.46.1: the pilot has done leading - the energy the player had before it comes back (after: in so many
        seconds - the end of OUTRO: the last notes ring out first). The FM-1 of 0.46.1 kept it; an older one has
        nothing to give back"""
        if not self.lent:
            return
        self.due = [d for d in self.due if d[1] != "energy"]
        if after is not None:
            self.due.append((self.clock() + after, "energy", None))
            return
        if self.st is None:                               # (the bridge has just started: which FM-1 it is, is not known yet)
            self.due.append((self.clock() + 1.0, "energy", None))
            return
        self.lent = False
        if int(self.st.get("version", 1)) >= V_ENERGIA:
            self.mossa(MV_ENERGIA, ENERGY_BACK, 0)
            self.log("pilot: the energy is the player's again")
        else:
            self.log("pilot: the FM-1 is before 0.46.1 - the energy stays where the last section left it")

    def _prepare(self, prev, nxt, t_b, now):
        """the phrase's last bar began: what the boundary at t_b brings, from section prev to nxt"""
        was, waits = nxt, int((self.st or {}).get("drop") or 0) & 1
        if self._drop_waits(nxt):                         # (0.47.2: THE PLAYER'S DROP IS THE PILOT'S)
            self.log("pilot: your DROP - the section DROP comes with it")
            self.ask(DROP)
            nxt = DROP
        asked = self.asked == 1                           # (0.47.2: WHAT IS ASKED FOR IS DONE)
        self.prepared, self.coming = True, nxt
        if not self.on and nxt is not None and nxt == self.request:
            self.request = None                           # (taken: a pad tapped from now on is for the phrase after)
        if nxt is None:
            if prev == OUTRO and not self.stop_sent:       # the end: OUTRO stops at the end of this bar
                self._stop(t_b)
            return
        if nxt == DROP and (prev != DROP or asked):
            self._energy_mine()                           # (0.46.1: the DROP's 85)
            if not waits:                                 # (0.47.2: the player's own is in the queue: it stays the player's)
                self.mossa(MV_DROP, 0, 0)                 # (the DROP brings every track that is out back in: no SEZIONE)
            self.undrop = (self.groups, was)
            self.groups = ALL
        else:
            if prev == DROP:
                self.mossa(MV_FILL, 0, 0)
            if GROUPS[nxt] != self.groups or nxt != prev or asked:
                self._set_groups(nxt)                     # (in the queue: at the boundary, by the FM-1)
        if nxt != prev or nxt == OUTRO or asked:
            self._energy(nxt)

    def _stop(self, t_b):
        """the end of OUTRO: the transport stops at the end of the bar that plays, at t_b"""
        self.stop_sent = True
        self.mossa(MV_STOP, 1, 0)
        self.due.append((t_b + 0.3, "finish", None))
        self.log("pilot: OUTRO - the transport stops at the end of the bar")

    def _enter(self, sec, late=False):
        """the phrase of section sec began (late: its boundary was not prepared - what it needs goes now)"""
        prev = self.section
        if late and sec is not None:
            if sec == DROP and prev != DROP:            # (a DROP now would wait for the end of this phrase: its energy)
                self._energy_mine()
                self.mossa(MV_ENERGIA, 85, 0)
            elif sec != prev:
                self._energy(sec)
            if GROUPS[sec] != self.groups or self.again:
                self._set_groups(sec, now=True)           # (at the next bar: the boundary is gone)
        self.again = False
        self.section = sec
        self.prepared, self.coming = False, None
        if sec == BUILD:
            self.mossa(MV_RISER, 0, 0)
        if sec is not None:
            self.log("pilot: %s%s" % (sec, (" (phrase %d of %d)" % (self.pos + 1, len(self.plan))) if self.on else ""))

    # ---- the FM-1's STATO -----------------------------------------------------------------------------------------
    def on_stato(self, st, now=None):
        now = self.clock() if now is None else now
        self.st = st
        if self.tell:                                     # (0.47.3: the first STATO after the pad: a DROP that waits was there before it)
            self.tell = False
            self.last_word = self.last_word or (not self.prepared and bool(int(st.get("drop") or 0) & 1))
        self.old_fm1 = int(st.get("version", 1)) < MIN_PROTOCOL
        if self.old_fm1:                                  # (it takes no MOSSA: the pilot waits for the FM-1 of 0.44)
            if self.on or self.section is not None:
                self.log("pilot: the FM-1 is before 0.44 - it takes no moves from the Pi: update it (the pilot off)")
                self.on = self.armed = False
                self.section, self.plan, self.pos = None, [], -1
            self.playing = bool(st.get("playing"))
            self.show()
            return
        if not st.get("playing"):
            if self.playing:
                self._stopped()
            self.show()
            return
        bar, pbar, bars = int(st["bar"]), int(st["phrase_bar"]), max(1, int(st["phrase_bars"]))
        started = not self.playing or (self.bar_at is not None and bar < self.bar_at[0])
        if not started and self.bar_at is not None and bar == self.bar_at[0]:
            self.show()
            return                                        # (a STATO for a scene, a snapshot, a chord: not a bar line)
        if not started and self.bar_at is not None and bar == self.bar_at[0] + 1:
            d = now - self.bar_at[1]
            if self.on_line and 0.25 < d < 8.0:           # (0.46.1: a bar is measured from a line to the next: the first STATO a
                self.bar_s = d if self.bar_s is None else 0.5 * self.bar_s + 0.5 * d   # bridge that starts again hears is the one
            self.on_line = True                           # it asked for - DIMMI -, in the middle of a bar)
        elif started:
            self.on_line = bar == 0 and pbar == 0         # (PLAY: its STATO comes at the start; taken up again: wherever)
        self.bar_at = (bar, now)
        self.playing = True
        bar0 = bar - pbar
        if started and not (self.on or self.section) and any(d[1] == "energy" for d in self.due):
            self._energy_back()                           # (0.46.1: PLAY before the energy came back after an OUTRO: now)
        ran = int(st.get("drop") or 0) & 2                # (0.47.2: a DROP has run in the phrase that plays, whoever asked for it)
        if started:
            gone = (bar0 - self.phrase_bar0) // bars if (self.phrase_bar0 is not None and bar > 0) else 0
            self.phrase_bar0 = bar0
            self.drop_under = bool(ran) and int(st.get("energy", 100)) < 85     # (one made with NOW while it was stopped is what
            self.last_word, self.undrop = False, None     # plays - unless a section came after it: its energy tells)
            if gone > 0 and self.on and not self.armed:
                self._skipped(gone)                       # (the bridge was away and the music went on)
            elif self.section is not None and self.again:
                self.again = False
                self._set_groups(self.section, now=True)  # (taken up again: what the section asks, said once more)
            if ran and not self.drop_under:
                self._dropped(False)
        elif bar0 != self.phrase_bar0:
            self.phrase_bar0 = bar0
            self.drop_under = bool(ran and self.last_word)
            yours = ran and not self.drop_under and self._dropped(True)
            ends = False
            if self.undrop and not ran and int(st.get("version", 1)) >= V_DROP and (int(st.get("energy", 100)) < 85 or self.section == DROP):
                # (0.47.2: no DROP came - taken back out of the queue in the last bar, or refused: the boundary was not
                # prepared, and what the phrase needs is said now. The energy tells one that ran a bar earlier, MOVES AT the beat
                # - 0.47.3: not while the section is DROP, where it is 85 already: what the plan had for this line was lost)
                self.log("pilot: the DROP did not come")
                self.groups, was = self.undrop
                i = 0 if self.armed else self.pos + 1
                after = self.asked == 2                   # (a pad tapped in the last bar, for the phrase after the DROP)
                if self.on and i < len(self.plan):        # (0.47.3: where the piece was to end, only what that pad asks for goes on)
                    rest = self.plan[i + 1:] if after or was not in (None, OUTRO) else []
                    self.plan = self.plan[:i] + ([was] if was is not None else []) + rest
                elif not self.on:
                    self.request = self.request or was
                self.prepared, self.coming = False, None
                if after and (was is None or not self.on):
                    self.asked = 1                        # (... and it comes now)
                ends = was is None and not after and self.section == OUTRO
            self.undrop = None
            again = self.drop_under or (self.last_word and self.prepared)
            if ends:                                      # (0.47.3: OUTRO was to stop at this line, and with the DROP in the queue
                self._stop(now + (self.bar_s or DEFAULT_BAR_S))      # the stop was not asked for: it stops a bar later)
            else:
                self._boundary()
            if yours:
                self._set_groups(DROP, now=True)          # (an OUT of the section's that came after it in the queue: back at the next bar)
            elif again and self.section is not None:
                self._energy(self.section)                # (the DROP under it has set 85, and has brought back the tracks that were
                self._set_groups(self.section, now=True)  # out already: the FM-1 queues no OUT for those. 0.47.3: ... and one taken
                                                          # back in the last bar took with it what the section had put after it)
        elif ran and not self.drop_under:
            self._dropped(False)
        if not int(st.get("drop") or 0) & 1:
            self.last_word = False
        if pbar == bars - 1 and not self.prepared and not self.stop_sent:
            self._prepare(self.section, self.next_section(), now + (self.bar_s or DEFAULT_BAR_S), now)
        self.show()
        self._save()

    def _boundary(self):
        """a new phrase began"""
        self.asked = max(0, self.asked - 1)
        prepared = self.prepared
        if self.on:
            if self.armed:
                self.armed = False
                self.pos = 0
            else:
                self.pos += 1
            if not (0 <= self.pos < len(self.plan)):
                self._finish()
                return
            self._enter(self.plan[self.pos], late=not prepared)
            self._replan_intro()
            self._part()
            return
        if prepared:
            sec = self.coming
        else:
            sec = self.request or (DROP if self.section == BUILD else None)
            self.request = None
        if sec is not None:
            self._enter(sec, late=not prepared)
        elif self.section == OUTRO and self.stop_sent:
            self._finish()
        else:
            self.prepared, self.coming = False, None

    def _skipped(self, n):
        """n phrases went by without the pilot (the bridge restarted): the plan moves on that much, and what the phrase
        playing needs is said now"""
        self.pos = min(len(self.plan) - 1, self.pos + n)
        sec = self.plan[self.pos] if 0 <= self.pos < len(self.plan) else None
        self.log("pilot: %d phrase(s) went by while the bridge was away: now %s" % (n, sec))
        self.prepared, self.coming = False, None
        self._enter(sec, late=True)
        self._part()

    def _stopped(self):
        """the transport stopped: at the end of OUTRO the piece is over; otherwise the pilot waits for PLAY (the phrase
        that was playing begins again)"""
        self.playing = False
        self.due = [d for d in self.due if d[1] in ("finish", "energy")]
        if self.section == OUTRO and self.stop_sent:
            self._finish()
            return
        if self.prepared and not self.on and self.coming is not None and self.request is None:
            self.request = self.coming                    # (a pad's section still to come)
        if not self.on:
            self.asked = min(self.asked, 1)
        self.prepared, self.coming = False, None
        self.show()

    def _finish(self):
        if not (self.on or self.section is not None or self.groups != ALL):
            return
        self.log("pilot: the piece is over")
        ended = self.stop_sent                            # (OUTRO's stop was asked: the transport stops, the last notes ring out)
        self.on = self.armed = False
        self.section = self.coming = self.request = None
        self.asked, self.undrop = 0, None
        self.prepared = self.stop_sent = False
        self.pos = -1
        self.plan = []
        self.due = []
        self._set_groups(DROP, now=True)                 # (every track it took out comes back)
        # 0.46.1: ... and the energy the player had before the pilot: after OUTRO not at once - OUTRO left it at 0, and
        # what still rings would open up with it
        self._energy_back(after=ENERGY_BACK_BARS * (self.bar_s or DEFAULT_BAR_S) if ended else None)
        self.show()
        self._save()

    def _part(self):
        if self.pos < len(expand(INTRO)):
            self.part = 0
        elif self.pos >= len(self.plan) - len(expand(ENDING)):
            self.part = 2
        else:
            self.part = 1

    def _replan_intro(self):
        """while the intro plays the plan is made again from the bars heard (the tempo may be set after the start)"""
        if not (self.on and self.replan and self.bar_s and self.st):
            return
        if self.pos >= len(expand(INTRO)) - 1:
            self.replan = False
        new = plan(phrases_for(self.minutes, self.bar_s, self.st["phrase_bars"]))
        if len(new) != len(self.plan) and new[:self.pos + 1] == self.plan[:self.pos + 1]:
            self.plan = new
            self.log("pilot: the tempo heard: %d phrases - %s" % (len(self.plan), summary(self.plan)))

    # ---- the pads --------------------------------------------------------------------------------------------------
    def on_key(self, r, now=None):
        now = self.clock() if now is None else now
        if self.old_fm1:                                  # (it takes no MOSSA: nothing to lead it with)
            self.log("pilot: the FM-1 is before 0.44 - it takes no moves from the Pi: update it (the pilot off)")
            self.show(force=True)
            return
        if r == 0:
            if self.on:
                self.stop_pilot()
            else:
                self.start(now)
        elif 1 <= r <= len(MINUTES):
            self.set_minutes(MINUTES[r - 1])
        elif 8 <= r < 8 + len(SECTIONS):
            if not self.prepared:                         # (once it is, the pad is for the phrase after)
                self.last_word = bool(int((self.st or {}).get("drop") or 0) & 1)      # (0.47.2: a DROP of the player's waits: this comes after it)
                if self.playing and not self.last_word and int((self.st or {}).get("version", 1)) >= V_DROP:
                    self.tell = True                      # (0.47.3: ... or one made in this very bar, which no bar line has said yet:
                    self.mossa(MV_DIMMI, 0, 0)            # the FM-1 says its STATO now)
            self.ask(SECTIONS[r - 8])
        self.show(force=True)                             # (the FM-1 lit the pad at once: what it really is)
        self._save()

    def start(self, now=None):
        now = self.clock() if now is None else now
        bars = self.st["phrase_bars"] if self.st else 16
        self.plan = plan(phrases_for(self.minutes, self.bar_s or DEFAULT_BAR_S, bars))
        self.on, self.replan, self.stop_sent, self.request = True, True, False, None
        self.asked, self.undrop = 0, None
        self.prepared, self.coming = False, None
        self.due = []
        self.log("pilot: on, %d minutes - %d phrases: %s" % (self.minutes, len(self.plan), summary(self.plan)))
        if not self.playing:                              # stopped: its first section at once, the plan from PLAY
            self.armed = False
            self.pos = 0
            self._energy(self.plan[0])
            self._set_groups(self.plan[0], now=True)
            self.section = None
            self._enter(self.plan[0])
            self._part()
        else:                                             # playing: from the next phrase
            self.armed = True
            self.pos = -1
            st = self.st
            if st and st["phrase_bar"] == st["phrase_bars"] - 1 and self.bar_at is not None:
                t_b = self.bar_at[1] + (self.bar_s or DEFAULT_BAR_S)
                if t_b > now + 0.25:                      # (in the last bar already, with time left: this boundary)
                    self._prepare(self.section, self.plan[0], t_b, now)
        self.show()

    def stop_pilot(self):
        self.log("pilot: off")
        self.on = self.armed = False
        self.pos = -1
        self.plan = []
        self.due = []
        self.prepared, self.coming, self.request = False, None, None
        self.asked, self.undrop = 0, None
        self.stop_sent = False
        self.section = None
        self._set_groups(DROP, now=True)                 # the tracks its section took out come back, at the next bar
        self._energy_back()                               # 0.46.1: ... and the energy the player had, from now
        self.show()

    def set_minutes(self, m):
        self.minutes = m
        if not self.on:
            return
        bars = self.st["phrase_bars"] if self.st else 16
        n = phrases_for(m, self.bar_s or DEFAULT_BAR_S, bars)
        self.replan = False
        if self.armed:
            self.plan = plan(n)
        else:
            ready = 1 if (self.prepared and self.coming is not None) else 0     # (the next phrase, prepared: part of "from now")
            done = self.plan[:self.pos + 1 + ready]
            self.plan = done + tail(max(1, n - ready), after=done[-1] if done else None)
        self.log("pilot: %d minutes from now - %d phrases in all: %s" % (m, len(self.plan), summary(self.plan)))
        self._part()

    def ask(self, sec):
        """a section pad: that section at the next phrase (in the phrase's last bar, once the boundary is prepared: at
        the phrase after)"""
        self.asked = (2 if self.prepared else 1) if self.playing else 0      # (0.47.2: it is said whole, even if it is on already)
        if self.on:
            i = (0 if self.armed else self.pos + 1) + (1 if self.prepared else 0)
            if sec == OUTRO:
                self.plan = self.plan[:i] + [OUTRO]
            else:
                self.plan = self.plan[:i] + [sec] + self.plan[i + 1:]
                if i + 1 >= len(self.plan):
                    self.plan += expand(ENDING)
                if sec == BUILD and self.plan[i + 1] != DROP:
                    self.plan[i + 1] = DROP
                    if i + 2 >= len(self.plan):           # (0.47.3: that was the OUTRO - BUILD tapped in the last phrase but two: the
                        self.plan += expand(ENDING)       # piece went on after its DROP with nobody to end it)
            self.replan = False
            self.log("pilot: %s asked for - %s" % (sec, summary(self.plan)))
            self._part()
            return
        if not self.playing:                              # stopped: at once
            self.request = None
            self._energy(sec)
            self._set_groups(sec, now=True)
            self.section = sec
            if sec == BUILD:                               # (the RISER waits in the queue for the phrase's last bars)
                self.mossa(MV_RISER, 0, 0)
            self.log("pilot (off): %s" % sec)
            return
        self.request = sec
        self.log("pilot (off): %s at the next phrase%s" % (sec, " after this one" if self.prepared else ""))

    # ---- kept across a restart of the bridge ------------------------------------------------------------------------
    def _save(self):
        if not self.state_path:
            return
        d = dict(t=self.wall(), on=self.on, armed=self.armed, minutes=self.minutes, plan=self.plan, pos=self.pos,
                 section=self.section, groups=self.groups, phrase_bar0=self.phrase_bar0, stop_sent=self.stop_sent,
                 bar_s=self.bar_s, request=self.request, lent=self.lent)
        try:
            with open(self.state_path + ".part", "w") as f:
                f.write(json.dumps(d))
            os.replace(self.state_path + ".part", self.state_path)
        except OSError:
            pass

    def _load(self):
        if not self.state_path:
            return
        try:
            with open(self.state_path) as f:
                d = json.load(f)
        except (OSError, ValueError):
            return
        try:
            if not isinstance(d, dict) or not (0 <= self.wall() - float(d.get("t", 0)) < STATE_FRESH_S):
                return
            self.minutes = d.get("minutes") if d.get("minutes") in MINUTES else self.minutes
            if isinstance(d.get("plan"), list):           # 0.47: a state 0.46 kept (the bridge restarts with the update): its names
                d["plan"] = [OLD_NAMES.get(x, x) if isinstance(x, str) else x for x in d["plan"]]
            for k in ("section", "request"):
                if isinstance(d.get(k), str):
                    d[k] = OLD_NAMES.get(d[k], d[k])
            self.plan = [s for s in d.get("plan") or [] if s in SECTIONS]
            self.on, self.armed = bool(d.get("on")) and bool(self.plan), bool(d.get("armed"))
            self.pos = int(d.get("pos", -1))
            self.section = d.get("section") if d.get("section") in SECTIONS else None
            self.groups = d.get("groups") if isinstance(d.get("groups"), int) and 1 <= d.get("groups") <= ALL else ALL
            self.phrase_bar0 = d.get("phrase_bar0") if isinstance(d.get("phrase_bar0"), int) else None
            self.stop_sent = bool(d.get("stop_sent"))
            self.bar_s = float(d["bar_s"]) if isinstance(d.get("bar_s"), (int, float)) else None
            self.request = d.get("request") if d.get("request") in SECTIONS else None
            self.lent = bool(d.get("lent"))               # 0.46.1
        except (TypeError, ValueError):
            self.on = self.armed = False
            self.plan, self.section, self.groups = [], None, ALL
            self.lent = False
            return
        if self.lent and not (self.on or self.section):
            self._energy_back(after=0.0)                  # (0.46.1: it had done leading and the energy was still to give back)
        if self.on or self.section:
            self.log("pilot: taken up again - %s" % (("%s, phrase %d of %d" % (self.section, self.pos + 1, len(self.plan)))
                                                     if self.on else "%s (the pilot off)" % self.section))
            self.again = True                             # (what was due when the bridge went may never have gone out: said again)
            if self.stop_sent:                            # (OUTRO's stop was asked: the piece ends - no STATO comes when it stops)
                self.due.append((self.clock() + 2 * (self.bar_s or DEFAULT_BAR_S), "finish", None))
        self._part()
