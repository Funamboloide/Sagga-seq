/* SPDX-License-Identifier: GPL-3.0-only */
#ifndef SAGGA_THEORY_H
#define SAGGA_THEORY_H

#include "sagga_seq_core.h"
#include "sagga_beats.h"

/* SAGGA SEQ 0.23: the THEORY engines. A part is not loaded from the library: it is MADE from the
 * rules of a style - what is always there, what never is, how likely a hit is on each 16th, which 16ths come together,
 * how the bass relates to the kick, which notes a line and a motif use, how the roots of the chords move - and written
 * as the library writes a pattern (the same text: sagga_beats.h), so everything after it is what it was: the steps,
 * the key, the HARMONY and FOLLOW, COOK, SAVE.
 *
 * One SEED is one band: the same seed gives the same parts, whatever else was made before. ENERGY fills a part or
 * thins it without changing what is already there (a choice is a number against a threshold: a higher threshold only
 * adds). A VARIATION makes a share of the choices again (`vary` %), the rest stays: the same part, a little or a lot
 * different. FREE is a style with no genre in it: the metre and the families of the parts, nothing else.
 *
 * Nothing here knows the FM-1: it is the core (the simulator, the Pi's tools and the firmware share it). */
/* A style is a genre of the library, or FREE (SQ_TH_FREE: sagga_seq_core.h, with what a project keeps of a pattern the
 * engines made). Six have rules written by hand (0.29: REGGAETON and BALANI too); the others have rules counted from
 * the library itself (tools/theory/gen_rules.py -> sagga_theory_data.h). */
#define SQ_TH_TECHNO  SQ_GENRE_TECHNO
#define SQ_TH_HOUSE   SQ_GENRE_HOUSE
#define SQ_TH_DNB     SQ_GENRE_DNB
#define SQ_TH_DUBSTEP SQ_GENRE_DUBSTEP
#define SQ_TH_REGGAETON SQ_GENRE_REGGAETON
#define SQ_TH_BALANI  SQ_GENRE_BALANI

typedef struct {
    uint8_t style;               /* SQ_TH_* */
    uint8_t energy;              /* 0..100: how full */
    uint8_t vary;                /* 0..100: the share of its choices a variation makes again */
    uint8_t scale;               /* SQ_SC_*: the key's scale (the notes are written in it) */
    uint32_t seed;               /* the band */
    uint32_t var;                /* which variation (0: the seed's own) */
    const uint8_t *kick;         /* the kick that plays with it: its level on each 16th of the pattern (SQ_STEPS of them: 0
                                  * none, 1 a ghost, 2 soft, 3 a hit, 4 an accent). 0: the seed's own kick. A rumble is never
                                  * where it is, a sub leans on it. */
    const uint8_t *mate;         /* 0.25 THE PARTS LISTEN: the part this one ANSWERS, its levels as `kick` (0: nobody). Where
                                  * the other attacks, a hit of this one stays away two times in three; right after an
                                  * attack of the other (the next 16th, or the one after) it is likelier: the answer comes
                                  * after the call. What a part always plays stays (it is still itself). Who answers whom:
                                  * sq_th_mate_family; a part that answers nobody takes no notice of it. */
    /* 0.26 (all 0: the engines of 0.25, bit for bit) */
    uint8_t gen;                 /* 1: the engines of 0.26 - the part is made IN the bar of the metre (bar_steps, bar_beats;
                                  * until 0.25 it was made in sixteens and re-barred by whoever asked), and an answer has
                                  * NOTES (mate_nt). 0: as 0.25 - what a project keeps of a pattern says which made it
                                  * (SQ_THP_V26), so that it is made again the way it was */
    uint8_t bar_steps;           /* the bar in 16ths (0, or 16 with four quarters: 4/4) ... */
    uint32_t bar_beats;          /* ... and its beats: a bit a step that begins one (0: the bar's usual way) */
    const uint8_t *mate_nt;      /* the NOTES of the part it answers, a step each as sq_th_notes gives them (0: none: the
                                  * answer is of rhythm alone). A line under a tune takes the tune's notes, an 8th or a beat
                                  * after it; a tune over chords outlines the chord that has just been struck. */
} sq_th_t;
/* the family (SQ_FUNC_KICK .. SQ_FUNC_ARP) of the part that part `func` answers; 255: it answers nobody. An arpeggio, a
 * lead, a voice: the chords (the stab, the pad, the piano). The percussion: the snare, the clap. A bass: the lead. */
uint8_t sq_th_mate_family(uint8_t func);
/* the rhythm of a part alone, a level a 16th (as `kick` and `mate` want it): lev holds SQ_STEPS; the len 16ths are
 * the part's, the rest of the SQ_STEPS the same again */
void sq_th_levels(const sq_th_t *t, uint8_t func, uint8_t len, uint8_t *lev);
/* 0.26: ... and its notes (what `mate_nt` wants): a step each - a line, a tune: the semitones above the root, 0..15;
 * chords: 16 + the kind (0 major, 1 minor, 2 a dominant seventh, 3 a major seventh, 4 a minor seventh, 5 a sus4, 6 a
 * power chord); 255 where nothing begins. sq_th_heard: the levels and the notes of a part made once (lev may be 0). */
void sq_th_notes(const sq_th_t *t, uint8_t func, uint8_t len, uint8_t *nts);
void sq_th_heard(const sq_th_t *t, uint8_t func, uint8_t len, uint8_t *lev, uint8_t *nts);
/* 0.26: the steps a part of `bars` bars is (1, 2 or 4: three count as two, more as four; as many as fit SQ_STEPS): in
 * 4/4 16, 32, 64; in the bar of t (gen 1) so many of its bars. The `len` sq_th_part and the others take. */
uint8_t sq_th_steps(const sq_th_t *t, uint8_t bars);

uint8_t sq_th_style(uint8_t genre);          /* the style of a library genre (255: not a genre) */
uint8_t sq_th_genre(uint8_t style);          /* ... and back: the genre whose band and feel a style uses (FREE: 255) */
const char *sq_th_name(uint8_t style);
#define SQ_TH_BAND_MAX SQ_BAND_MAX   /* the parts of a style's band, at most */
uint8_t sq_th_band(uint8_t style, uint8_t *funcs);   /* the parts of its band, in order (the genre's own; FREE: a band of its own); returns how many */
uint8_t sq_th_scale(const sq_th_t *t);       /* a scale the style likes, by the seed */
uint8_t sq_th_root(const sq_th_t *t);        /* ... and a root, 0..11 */
/* The part `func` (SQ_FUNC_*) of the style, `len` steps (16, 32 or 64), as the library writes one: r the hits ('.', 'x',
 * 'X', 'o', 'g', '2'-'4', '-'), nt the notes (hex semitones above the root, or the kind of chord; a drum: nt[0] = 0).
 * Both hold len + 1 characters. Returns len, 0 if the part cannot be made (PROG, KIT). A part the style has no rules
 * for is made by FREE's rules for its family. 0.26 (gen 1, a bar that is not 4/4): `len` is one to four bars of that
 * bar (sq_th_steps), and the part is made in it - no re-barring after. */
uint8_t sq_th_part(const sq_th_t *t, uint8_t func, uint8_t len, char *r, char *nt);
/* ... and straight into a row, as sq_beat_load_text does (`note`: the track's own note) */
uint8_t sq_th_load(sq_step_t *row, const sq_th_t *t, uint8_t func, uint8_t len, uint8_t note);
/* A pattern the engines made, made again another way (`from` -> `to`: another energy, another variation, another
 * style): only the steps that are not the same in the two are written into `row` - what the player changed elsewhere
 * stays. A part that minds a kick that plays (to->kick: a rumble, a sub) is written whole: the kick may have changed
 * under it. `a`, `b`: two rows to work in (SQ_STEPS). Returns how many steps of `row` changed. */
uint8_t sq_th_remake(sq_step_t *row, const sq_th_t *from, const sq_th_t *to, uint8_t func, uint8_t len, uint8_t note, sq_step_t *a, sq_step_t *b);
/* 0.25: ... of a pattern that was made in the metre's bars (sq_rebar: `len` is still the sixteens it was made in) */
uint8_t sq_th_remake_bar(sq_step_t *row, const sq_th_t *from, const sq_th_t *to, uint8_t func, uint8_t len, uint8_t note, sq_step_t *a, sq_step_t *b,
                         uint8_t bar_steps, uint32_t bar_beats);
uint8_t sq_th_minds_kick(const sq_th_t *t, uint8_t func);   /* 1: the part minds a kick that plays with it (t->kick): a rumble, a sub */
/* a progression of the style: the steps of the key its roots are on, their colours, the bars a chord lasts */
void sq_th_prog(sq_uprog_t *u, const sq_th_t *t);


/* ---- 0.35 THEORY LIVE (sagga_theory.c): the parts as they are written, bent while they play. One track with its own
 * pattern here; the tracks together are the firmware's (sagga_tlive.c). */
typedef struct {
    const sq_step_t *row;        /* the pattern that plays */
    uint8_t start, len;          /* its loop: steps start .. len - 1 */
    uint8_t ticks;               /* a step in clock ticks (6: a 16th) */
    uint8_t style;               /* the genre's style (SQ_TH_*); SQ_TH_FREE: no genre - the metre and the families */
    uint8_t func;                /* the track's part (SQ_FUNC_*); 255: none (the metre alone) */
    uint8_t bar16;               /* the metre's bar in 16ths (0: 16) */
    uint32_t beats;              /* ... its beats, a bit a 16th that begins one (0: 4/4) */
    int8_t density;              /* -50 .. +50: fewer hits .. more. DENSITY, the ENERGY and a FILL together */
    uint8_t fill;                /* the MOVES page's FILL bar: 1 its first half, 2 its second (0: none). The hits are added in
                                  * the bar the step is in (2: in that half) - not where the loop would add them first -,
                                  * and every part but a crash and a pad takes more of them */
} sq_tl_t;
/* THE PLAN of a whole loop under DENSITY: which steps play, made once and read a step at a time (the firmware keeps
 * one a track and makes it again when its key - everything it is made from - changes). Fewer: the hits of the lightest
 * places go first, the softest of them first, never the backbone, never a LOCKed one; more: the empty steps the part's
 * genre plays most, a place the pattern plays in another bar first. Every hit there at a density is there at every
 * higher one: the knob moves through one order (a FILL ranks the steps of its bar - its half - alone). */
typedef struct {
    uint32_t key;                /* sq_tl_key of the description it was made from (0: none yet) */
    const void *rule;            /* the part's rule (0: the metre alone) */
    uint64_t cov;                /* the steps a written note holds over */
    uint64_t on, add;            /* the steps that play; of them, the ones DENSITY plays on an empty step */
    uint32_t lev[4];             /* ... their level (TH: 1 a ghost, 2 soft, 3 a hit), 2 bits a step */
    uint8_t vref;                /* 0.39: the loudest written hit of the loop: what the level of a hit THEORY plays is a share of */
} sq_tl_plan_t;
uint32_t sq_tl_key(const sq_tl_t *x);
void sq_tl_plan(const sq_tl_t *x, sq_tl_plan_t *p);
/* step j in the plan: 0 silent, 1 as written, 2 a hit on an empty step (*lev its level) */
uint8_t sq_tl_at(const sq_tl_plan_t *p, uint32_t j, uint8_t *lev);
/* the weight 0..15 of a hit on step j - how likely the genre has the part there - and whether it is the part's
 * backbone there (*fix: always there; DENSITY never takes it away, MUTATE never moves it) */
uint8_t sq_tl_weight(const sq_tl_t *x, const sq_tl_plan_t *p, uint32_t j, uint8_t *fix);
/* an empty step j a hit may be played on (the part has a weight there, *w; no written note holds over it, not LOCKed,
 * a part whose notes stand apart not beside one of its hits) */
uint8_t sq_tl_room(const sq_tl_t *x, const sq_tl_plan_t *p, uint32_t j, uint8_t *w);
/* the step a hit played on an empty step j takes its notes from: the written hit of its bar before it (none: the first
 * of its bar after it; an empty bar: the last one before it, round the loop). 255: none */
uint8_t sq_tl_source(const sq_tl_t *x, uint32_t j);
/* 0.39: where step j stands in the line its track plays, for TENSION and MUTATE: SQ_TLN_FIRST the first written note
 * of its bar, SQ_TLN_LAST the last one; *next the written step the line goes to, when it begins within a beat (255:
 * none). The other bits are the firmware's to add: a strong note, a bass, and that there is a `next` */
enum { SQ_TLN_STRONG = 1, SQ_TLN_BASS = 2, SQ_TLN_FIRST = 4, SQ_TLN_LAST = 8, SQ_TLN_NEXT = 16 };
uint8_t sq_tl_line(const sq_tl_t *x, uint32_t j, uint8_t *next);
/* LISTEN: the group of the parts a part answers (255: nobody - it leads), and the group a part leads */
enum { SQ_TL_KICK = 0, SQ_TL_SNARE, SQ_TL_CHORDS, SQ_TL_TUNE, SQ_TL_GROUPS };
uint8_t sq_tl_answers(uint8_t func);
uint8_t sq_tl_group(uint8_t func);
/* MUTATE: one change of a pattern - a light hit MOVEs to the empty step beside it (step -> to), one is ADDed (deg: its
 * level, a ghost or soft), a light one DROPped, a single note of a tune steps by `deg` degrees of the key (never on a
 * beat, never the first of its bar). Never the backbone, never a hit that carries the part, never a LOCKed step.
 * Returns 0 when there is nothing to change. */
enum { SQ_TLM_NONE = 0, SQ_TLM_MOVE, SQ_TLM_ADD, SQ_TLM_DROP, SQ_TLM_NOTE };
typedef struct { uint8_t kind, step, to; int8_t deg; } sq_tl_mut_t;
uint8_t sq_tl_mutate(const sq_tl_t *x, const sq_tl_plan_t *p, uint8_t melodic, uint32_t rnd, sq_tl_mut_t *m);
/* TENSION -50..+50 on the notes of a step (in the key: root, scale) against the chord c: notes holds SQ_POLY_OUT,
 * returns how many. what: SQ_TLN_* (STRONG: on a beat, or long; BASS: a bass part; where it stands in its bar; NEXT: the
 * line goes on to a note `dnext` steps of the key away); h: a number of the step (the same each loop) */
uint8_t sq_tl_tension(uint8_t *notes, uint8_t n, uint8_t root, uint8_t scale, const sq_hchord_t *c, int8_t tension,
                      uint8_t what, int8_t dnext, uint32_t h);

#endif
