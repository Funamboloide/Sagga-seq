/* SPDX-License-Identifier: GPL-3.0-only */
/*
 * SAGGA SEQ 0.35 THEORY LIVE - the parts as they are written, bent while they play. Included by dinghy.c after
 * sagga_viaggio.c (sagga_theory.h: what one track does with its own pattern; here, the tracks together and when).
 *
 * SEQ 8 and (0.39) GLO 5 (the panel), channel 12 CC 56-59 (the tablet's SAGGA Live): four knobs for every track of the
 * project at once -
 *   K1 DENSITY  50 as written. Down, a part loses its light hits (the softest of the lightest places first, never its
 *               backbone); up, it plays where its genre plays it most (the rules counted from the library), a place it
 *               already plays in another bar first. One order for each part: what is there at 60 is there at 70.
 *               The ENERGY of the MOVES moves the same order, a FILL too - in its bar, its second half the most
 *               (until 0.34 they added and took hits at random, another choice every loop).
 *   K2 LISTEN   0: every part by itself. Up, a part leaves room to the one it answers where that one plays, and
 *               answers it in the 16th or two after (the hat and the bass answer the kick, the percussion the snare,
 *               a tune the chords, an arpeggio the tune); a tune's answer to a tune takes its note. Its choices stay
 *               the same for a phrase and are others in the next.
 *   K3 MUTATE   0: the parts as written (what drifted comes back, a change a bar or two). Up, a change now and then
 *               - a hit a 16th earlier or later, one more, one less, a note of a tune a step of the key away - never
 *               the backbone; at most eight a track, the oldest goes back when there are more. WRITE LIVE keeps them.
 *   K4 TENSION  50 as written. Down, the notes go to the chord playing (a FOLLOW track's) or to the key's tonic chord
 *               - the strong notes first -; up, they leave it: passing notes, neighbours, a chord's seventh and ninth.
 *   SEL + K1    the tracks the four act on: ALL, DRUMS, BASS, MELODIC, or two of them (the ENERGY: every track)
 *   SEL + K3    the drift goes now, every track
 * A track whose rhythm is not its pattern's (EUCLID, an algorithm's rhythm), a TAPE and a BREAK track are left alone.
 */

#define TL_MUTS 8u
static sq_tl_mut_t tl_mut[SQ_TRACKS][TL_MUTS];   /* MUTATE: the changes of each track, the oldest first */
static uint8_t tl_mut_n[SQ_TRACKS];
static uint8_t tl_mut_pat[SQ_TRACKS];            /* ... of that pattern (another one plays: they are gone) */
/* LISTEN: the step of each track that begins on this clock tick, as THEORY decided it before the tracks played
 * (tl_prepass: the parts that are answered first) */
static uint32_t tl_at[SQ_TRACKS];                /* the tick it was decided for (+1: none yet) */
static uint8_t tl_j[SQ_TRACKS], tl_res[SQ_TRACKS], tl_lev[SQ_TRACKS], tl_srcj[SQ_TRACKS], tl_ansnote[SQ_TRACKS];
static uint32_t tl_hitclk[SQ_TRACKS];            /* the tick of each track's last hit */
static uint8_t tl_hit_any[SQ_TRACKS];            /* ... there was one since PLAY */
static uint8_t tl_lastnote[SQ_TRACKS];           /* the written note each track played last (a tune's answer to it) */
/* what live_hit leaves for live_step: the hit is THEORY's own, on an empty step - where its notes come from, its level,
 * its note when it answers a tune (255: none of these) */
static uint8_t tl_add_src[SQ_TRACKS], tl_add_lev[SQ_TRACKS], tl_add_note[SQ_TRACKS];
static uint8_t tl_writing;                       /* WRITE LIVE asks: THEORY's own knobs only, not the ENERGY nor a FILL */
static sq_tl_plan_t tl_plans[SQ_TRACKS];         /* the plan of what each track plays: made again when what it is made of
                                                  * changes (a step, the knobs, the genre, a FILL's half ...), read a step at a time */

static uint8_t tl_group_of(uint32_t t)
{
    return track_drum(t) ? (uint8_t)SQ_TG_DRUMS : sq_role_family(project.track[t].role) == SQ_ROLE_BASS ? (uint8_t)SQ_TG_BASS : (uint8_t)SQ_TG_MELODIC;
}
static uint8_t tl_scoped(uint32_t t) { return (uint8_t)((project.tl.scope >> tl_group_of(t)) & 1u); }
/* a track whose rhythm is its pattern's: not TAPE nor BREAK, no EUCLID, no algorithm that makes its rhythm; not a
 * pattern the engines of 0.23 made (they make it again themselves) */
static uint8_t tl_plain(uint32_t t)
{
    const sq_track_cfg_t *c = &project.track[t];
    uint8_t k;
    if (t >= SQ_TRACKS || track_tape(t) || track_break(t) || (c->flags & SQ_TF_EUC)) return 0u;
    if (project.th.pat[t][tr[t].pattern].style) return 0u;
    for (k = 0; k < SQ_ALGO_SLOTS; k++) {
        const sq_algo_t *a = SQ_ALGO_AT((sq_track_cfg_t *)c, k);
        if (a->algo == SQ_ALGO_CELL || a->algo == SQ_ALGO_DENSITY || (a->algo == SQ_ALGO_TURING && a->c != SQ_TM_NOTES)) return 0u;
    }
    return 1u;
}
static uint8_t tl_func(uint32_t t)
{
    uint8_t f = sq_role_func(gen_role(t));
    return f < SQ_FUNCS ? f : 255u;
}
static void tl_sync(uint32_t t)
{
    if (tl_mut_pat[t] != tr[t].pattern) { tl_mut_n[t] = 0u; tl_mut_pat[t] = tr[t].pattern; }
}
/* the MOVES page's FILL bar: 1 its first half, 2 its second (0: not now) */
static uint8_t tl_fill(void)
{
    if (tl_writing || !vg_on() || !vg_fill || !vg_bars() || vg_bar + 1u < vg_bars()) return 0u;
    return bar_into() * 2u >= bar_ticks() ? 2u : 1u;
}
/* 0.37: the drums that a charge and a FILL make busier: the snare's family, the hats', the percussion's - never the
 * kick, the crash, a bass, a chord, a tune (0.35-0.36: every part, and a busier bass and chords were a racket) */
static uint8_t tl_busy_part(uint8_t func)
{
    uint8_t fam;
    if (func >= SQ_FUNCS || func == SQ_FUNC_CRASH) return 0u;
    fam = sq_func_family(func);
    return (uint8_t)(fam == SQ_FUNC_SNARE || fam == SQ_FUNC_HAT || fam == SQ_FUNC_PERC);
}
/* the ENERGY's hits: under 50 every part thinner (-40 at 0; never the kick); over 50 the hats and the percussion busier
 * (+40 at 100), the snare and the clap a ghost or two (+10), the rest as written */
static int32_t tl_energy_density(uint32_t t, uint8_t func)   /* (0.45: track t's energy - the journey's and the track's own VIGOUR) */
{
    int32_t e = vg_on() ? (int32_t)vg_energy_of(t) - 50 : 0;
    uint8_t fam = func < SQ_FUNCS ? sq_func_family(func) : 255u;
    if (e < 0) return func == SQ_FUNC_KICK ? 0 : e * 40 / 50;
    if (!tl_busy_part(func)) return 0;
    return fam == SQ_FUNC_SNARE ? e * 10 / 50 : e * 40 / 50;
}
/* the density a track plays at now: DENSITY's (in the scope), the ENERGY's, a FILL's */
static int32_t tl_density(uint32_t t, uint8_t func)
{
    int32_t d = tl_scoped(t) ? (int32_t)project.tl.density - 50 : 0;
    uint8_t f;
    if (tl_writing) return d;
    d += tl_energy_density(t, func);
    f = tl_fill();                                       /* the FILL bar: the drums more - its second half all the more */
    if (f && tl_busy_part(func) && d < (f == 2u ? 50 : 25)) d = f == 2u ? 50 : 25;
    return clamp_i32(d, -50, 50);
}
/* 0.39: the genre whose rules bend track t - the one its part was loaded from. A part written by hand has none: the
 * genre most of the band was loaded from, and with no part loaded at all the metre and the families (FREE).
 * (0.35-0.38: the genre on the knob, SEQ + PRESETS - so only turning it past other genres, loading nothing, changed what
 * every track played as soon as DENSITY, LISTEN or the ENERGY were not in the middle)
 * 0.40: the genre of the PATTERN that plays (pat_genre_now). 0.39 had one genre a track, its last load's: a pattern of
 * another genre loaded where the track does not play (SEL + PRESETS, a proposal) changed the rules of the one playing */
static uint8_t tl_style(uint32_t t)
{
    uint8_t g = pat_genre_now(t), n[SQ_GENRES], best = 255u;
    uint32_t k;
    if (project.gen.genre_mode == SQ_GM_FREE) return (uint8_t)SQ_TH_FREE;
    if (g < SQ_GENRES) return sq_th_style(g);
    for (k = 0; k < SQ_GENRES; k++) n[k] = 0u;
    for (k = 0; k < SQ_TRACKS; k++) {
        g = pat_genre_now(k);
        if (g >= SQ_GENRES) continue;
        n[g]++;
        if (best == 255u || n[g] > n[best]) best = g;
    }
    return best < SQ_GENRES ? sq_th_style(best) : (uint8_t)SQ_TH_FREE;
}
static void tl_in(uint32_t t, sq_tl_t *x)
{
    const sq_track_cfg_t *c = &project.track[t];
    x->row = project.step[t][tr[t].pattern];
    x->start = c->start; x->len = c->length;
    x->ticks = eff_div_ticks(t);
    x->style = tl_style(t);
    x->func = tl_func(t);
    x->bar16 = bar_st(); x->beats = bar_bt();
    x->density = (int8_t)tl_density(t, x->func);
    x->fill = tl_fill();
}
static const sq_tl_plan_t *tl_plan_of(uint32_t t, const sq_tl_t *x)
{
    sq_tl_plan_t *p = &tl_plans[t];
    if (p->key != sq_tl_key(x)) sq_tl_plan(x, p);
    return p;
}
/* the step j of a plain track as THEORY plays it (no LISTEN): 0 silent, 1 as written, 2 a hit on an empty step - *src
 * the step its notes come from, *lev its level (0: the velocity of its source) */
static uint8_t tl_decide(uint32_t t, uint32_t j, uint8_t *lev, uint8_t *src)
{
    sq_tl_t x;
    const sq_tl_plan_t *p;
    uint8_t res, k;
    tl_in(t, &x);
    p = tl_plan_of(t, &x);
    *lev = 0u; *src = (uint8_t)j;
    res = sq_tl_at(p, j, lev);
    if (res == 2u) { *src = sq_tl_source(&x, j); if (*src >= SQ_STEPS) res = 0u; }
    if (!tl_scoped(t)) return res;
    tl_sync(t);
    for (k = 0; k < tl_mut_n[t]; k++) {
        const sq_tl_mut_t *m = &tl_mut[t][k];
        uint8_t la, ra, sa;
        switch (m->kind) {
        case SQ_TLM_MOVE:
            if (j == m->step) res = 0u;
            else if (j == m->to && !res && m->step < x.len) {
                ra = sq_tl_at(p, m->step, &la);
                sa = ra == 2u ? sq_tl_source(&x, m->step) : m->step;
                if (ra && sa < SQ_STEPS) { res = 2u; *src = sa; *lev = ra == 2u ? la : 0u; }
            }
            break;
        case SQ_TLM_ADD:
            if (j == m->step && !res) { sa = sq_tl_source(&x, j); if (sa < SQ_STEPS) { res = 2u; *src = sa; *lev = m->deg == TH_G ? (uint8_t)TH_G : (uint8_t)TH_O; } }
            break;
        case SQ_TLM_DROP:
            if (j == m->step) res = 0u;
            break;
        default: break;
        }
    }
    return res;
}
/* LISTEN: the track the part of track t answers - the first audible one of that group (-1: nobody) */
static int32_t tl_mate(uint32_t t)
{
    uint8_t g = sq_tl_answers(tl_func(t));
    uint32_t k;
    if (g >= SQ_TL_GROUPS) return -1;
    for (k = 0; k < SQ_TRACKS; k++) if (k != t && sq_tl_group(tl_func(k)) == g && track_audible(k) && !track_tape(k)) return (int32_t)k;
    return -1;
}
/* the step that begins on this tick for track t (RETRIG puts it at the start) */
static uint8_t tl_step_now(uint32_t t)
{
    const sq_track_cfg_t *c = &project.track[t];
    if (retrig_mask & (1u << t)) return c->direction == SQ_DIR_REV ? (uint8_t)(c->length - 1u) : c->start;
    return tr[t].step;
}
static void tl_decide_now(uint32_t t)
{
    uint8_t j = tl_step_now(t), lev = 0u, src = j, res, fix = 0u;
    int32_t m;
    tl_ansnote[t] = 255u;
    if (tl_plain(t)) res = tl_decide(t, j, &lev, &src);
    else res = (project.step[t][tr[t].pattern][j].flags & SQ_STEP_ON) ? 1u : 0u;   /* (an EUCLID's, an algorithm's: as written, near enough) */
    m = tl_plain(t) && tl_scoped(t) ? tl_mate(t) : -1;
    if (m >= 0 && project.tl.listen) {
        sq_tl_t x;
        const sq_tl_plan_t *p;
        uint32_t L = project.tl.listen, ago = tl_hit_any[m] ? global_clock - tl_hitclk[m] : 0xFFFFu;
        uint8_t mnow = (uint8_t)(tl_at[m] == global_clock && tl_res[m]), w;
        tl_in(t, &x);
        p = tl_plan_of(t, &x);
        /* 0.39: no dice. The one it answers plays here: room for it - the lighter the place the sooner (a 16th between
         * two beats from 19, an '&' from 37, a beat from 61; the backbone never). It played an 8th ago, and this part has
         * been silent since: the answer, where the part's genre has it (a place it plays often from 10, a rare one from
         * 88) - a 16th after it only where the genre plays the part most. The same every bar: what LISTEN does is a
         * rhythm, not hits here and there. (0.35-0.38: a chance for every step, drawn again each phrase) */
        if (res && mnow) {
            w = sq_tl_weight(&x, p, j, &fix);
            if (!fix && !(project.step[t][tr[t].pattern][j].flags & SQ_STEP_LOCK) && L > (uint32_t)w * 6u) res = 0u;
        } else if (!res && !mnow && (ago == 6u || ago == 12u) && !(tl_hit_any[t] && (int32_t)(tl_hitclk[t] - tl_hitclk[m]) > 0) &&
                   sq_tl_room(&x, p, j, &w) && w >= (ago == 6u ? 10u : 2u) && L + (uint32_t)w * 6u >= (ago == 6u ? 130u : 100u)) {
            uint8_t s2 = sq_tl_source(&x, j);
            if (s2 < SQ_STEPS) {
                res = 3u; src = s2; lev = TH_O;
                if (!track_drum(t) && !track_drum((uint32_t)m) && tl_lastnote[m] < 128u) tl_ansnote[t] = tl_lastnote[m];
            }
        }
    }
    tl_at[t] = global_clock; tl_j[t] = j; tl_res[t] = res; tl_lev[t] = lev; tl_srcj[t] = src;
    if (res && track_audible(t)) { tl_hitclk[t] = global_clock; tl_hit_any[t] = 1u; }
}
/* every clock tick, before the tracks play (with LISTEN up): the steps that begin now, the answered parts first */
static void tl_prepass(void)
{
    uint32_t t, pass;
    uint16_t todo = 0u;
    if (!project.tl.listen || !playing) return;
    for (t = 0; t < SQ_TRACKS; t++) {
        if (track_tape(t) || track_tuplet(t)) continue;
        if ((uint32_t)tr[t].div_accum + 1u < eff_div_ticks(t)) continue;   /* (no step of it begins on this tick) */
        todo |= (uint16_t)(1u << t);
    }
    for (pass = 0; pass < 3u && todo; pass++)
        for (t = 0; t < SQ_TRACKS; t++) {
            int32_t m;
            if (!(todo & (1u << t))) continue;
            m = tl_mate(t);
            if (m >= 0 && (todo & (1u << m)) && pass < 2u) continue;        /* (the one it answers first) */
            tl_decide_now(t);
            todo &= (uint16_t)~(1u << t);
        }
}
/* live_hit's: step `step` of track t with THEORY (on: what EUCLID and the algorithms left, for a plain track the
 * written step). What THEORY adds is told to live_step through tl_add_* */
static uint8_t tl_live_hit(uint32_t t, uint8_t step, uint8_t on)
{
    uint8_t res, lev = 0u, src = step;
    tl_add_src[t] = 255u; tl_add_note[t] = 255u;
    if (!tl_plain(t)) return on;
    if (tl_at[t] == global_clock && tl_j[t] == step) { res = tl_res[t]; lev = tl_lev[t]; src = tl_srcj[t]; tl_add_note[t] = tl_ansnote[t]; }
    else res = tl_decide(t, step, &lev, &src);
    if (res >= 2u) { tl_add_src[t] = src; tl_add_lev[t] = lev; return 1u; }
    return res;
}
/* the step THEORY plays on an empty step: the notes and gate of step `src`, softer by the level; nothing else of it.
 * note < 128: LISTEN's answer to a tune - that note, in this one's octave */
static void tl_build(uint32_t t, uint8_t src, uint8_t lev, uint8_t note, sq_step_t *buf)
{
    static const uint8_t PCT[5] = {100u, 45u, 70u, 90u, 100u};   /* (as its source; a ghost, soft, a hit, an accent) */
    const sq_step_t *s = &project.step[t][tr[t].pattern][src < SQ_STEPS ? src : 0u];
    uint32_t n;
    *buf = *s;
    /* 0.39: a share of the loudest hit of the pattern (0.35-0.38: of its source's - a "hit" after a ghost was a ghost) */
    if (lev && lev < 5u) buf->velocity = (uint8_t)clamp_i32((int32_t)(tl_plans[t].vref ? tl_plans[t].vref : s->velocity) * PCT[lev] / 100, 1, 127);
    if (buf->length > 100u) buf->length = 100u;
    buf->chance = 100u; buf->condition = SQ_COND_ALWAYS; buf->ratchet = 1u; buf->nudge = 0; buf->ramp = 0;
    buf->flags = (uint8_t)(SQ_STEP_ON | SQ_STEP_SET);
    for (n = 0; n < SQ_LANES; n++) buf->lane[n] = SQ_LANE_NONE;
    if (note < 128u && s->note[0] < 128u) {
        int32_t v = (int32_t)s->note[0] - (int32_t)(s->note[0] % 12u) + (int32_t)(note % 12u);
        if (v - (int32_t)s->note[0] > 6) v -= 12;
        if ((int32_t)s->note[0] - v > 6) v += 12;
        buf->note[0] = clamp_note(v);
        for (n = 1; n < SQ_POLY; n++) buf->note[n] = SQ_NOTE_NONE;
    }
}
static const sq_step_t *tl_added_step(uint32_t t, sq_step_t *buf)
{
    tl_build(t, tl_add_src[t], tl_add_lev[t], tl_add_note[t], buf);
    return buf;
}
/* WRITE LIVE: the step THEORY plays step i of track t from - a hit on an empty step, a hit MUTATE moved there - and its
 * level (255: none - it plays as written, or nothing) */
static uint8_t tl_from(uint32_t t, uint8_t i, uint8_t *lev)
{
    uint8_t src = i, res;
    *lev = 0u;
    if (!tl_plain(t)) return 255u;
    res = tl_decide(t, i, lev, &src);
    return res >= 2u && src < SQ_STEPS ? src : 255u;
}
/* MUTATE's degrees on step idx of track t (a note of a tune a step of the key away) */
static int32_t tl_note_deg(uint32_t t, uint8_t idx)
{
    int32_t d = 0;
    uint8_t k;
    if (t >= SQ_TRACKS || !tl_scoped(t) || track_drum(t) || !(project.track[t].flags & (SQ_TF_SCALE | SQ_TF_FOLLOW))) return 0;
    if (tl_func(t) == SQ_FUNC_SUB || tl_func(t) == SQ_FUNC_RUMBLE) return 0;   /* (0.39: the floor holds its note) */
    tl_sync(t);
    for (k = 0; k < tl_mut_n[t]; k++) if (tl_mut[t][k].kind == SQ_TLM_NOTE && tl_mut[t][k].step == idx) d += tl_mut[t][k].deg;
    return d;
}
/* the chord that will play `ahead` 16ths from now (0: the HARMONY is off) */
static uint8_t tl_chord_ahead(sq_hchord_t *c, uint32_t ahead)
{
    sq_hprog_t h;
    if (kb_chord_on && SQ_KB_IS_CHORD(project.ext.kb_mode)) { *c = kb_chord; return 1u; }
    if (!project.gen.harm_on) return 0u;
    harm_hprog_of(project.gen.harm_prog, &h);
    sq_hprog_at(&h, harm_pos() + ahead, c);
    return 1u;
}
static uint8_t step_strong(uint32_t t, const sq_step_t *s, uint8_t idx);
/* the note step nx of track t will play, `ahead` 16ths from now: in the key, and on a FOLLOW track moved to the chord
 * that will play then, the way step_notes_x moves a single note (key: the key's own scale) */
static uint8_t tl_note_ahead(uint32_t t, uint8_t nx, uint32_t ahead, uint8_t root, uint8_t key)
{
    const sq_track_cfg_t *c = &project.track[t];
    const sq_step_t *s = &project.step[t][tr[t].pattern][nx];
    uint8_t v[SQ_POLY_OUT], k;
    sq_hchord_t h2;
    v[0] = key_note(t, (int32_t)s->note[0]);
    for (k = 1; k < SQ_POLY_OUT; k++) v[k] = SQ_NOTE_NONE;
    if ((c->flags & SQ_TF_FOLLOW) && !(c->flags & SQ_TF_DRUM) && tl_chord_ahead(&h2, ahead)) {
        if (c->follow_mode == SQ_FM_MELODY) { if (step_strong(t, s, nx)) v[0] = sq_harm_melody(v[0], root, key, &h2); }
        else if (c->follow_mode == SQ_FM_SMOOTH) sq_harm_smooth(v, 1u, root, key, &h2);
        else sq_harm_apply_chord(v, 1u, root, key, &h2, 0u);
    }
    return v[0];
}
/* TENSION on the notes of step idx of track t (in step_notes_x, after FOLLOW): a melodic track IN KEY or FOLLOW, in the
 * scale the harmony counts in (no key: minor, as FOLLOW's) */
static uint8_t tl_tension(uint32_t t, uint8_t idx, uint8_t *raw, uint8_t n, uint8_t root, uint8_t scale, uint8_t strong)
{
    sq_hchord_t hc = {0, SQ_HC_TRIAD, 255u, 0u};       /* (the key's tonic chord) */
    const sq_track_cfg_t *c = &project.track[t];
    int8_t ten = (int8_t)((int32_t)project.tl.tension - 50), dnext = 0;
    uint8_t what = strong ? (uint8_t)SQ_TLN_STRONG : 0u, key = scale;
    if (!ten || idx >= SQ_STEPS || !tl_scoped(t) || track_drum(t) || track_tape(t) || track_break(t)) return n;
    if (!(c->flags & (SQ_TF_SCALE | SQ_TF_FOLLOW))) return n;
    scale = sq_harm_scale(scale);
    if (c->flags & SQ_TF_FOLLOW) harm_chord(&hc, 0);   /* (FOLLOW: the chord playing; nothing playing - the tonic) */
    if (sq_role_family(gen_role(t)) == SQ_ROLE_BASS) what |= (uint8_t)SQ_TLN_BASS;
    if (n == 1u && ten > 0) {                          /* a line: where the note stands in its bar, the note it goes to */
        const sq_step_t *row = project.step[t][tr[t].pattern];
        uint8_t fn = tl_func(t), nx;
        sq_tl_t x;
        if (fn == SQ_FUNC_SUB || fn == SQ_FUNC_RUMBLE) return n;   /* (a sub and a rumble are the floor: they hold their note) */
        tl_in(t, &x);
        what |= sq_tl_line(&x, idx, &nx);
        if (nx < SQ_STEPS && x.len > x.start && row[nx].note[0] < 128u) {   /* (the note it goes to, as it will play: under the chord of then) */
            uint32_t steps = ((uint32_t)nx + (uint32_t)(x.len - x.start) - idx) % (uint32_t)(x.len - x.start);
            uint8_t to = tl_note_ahead(t, nx, steps * (x.ticks ? x.ticks : 6u) / 6u, root, key);
            dnext = (int8_t)clamp_i32(sq_scale_index(to, root, scale) - sq_scale_index(raw[0], root, scale), -100, 100);
            what |= (uint8_t)SQ_TLN_NEXT;
        }
    }
    return sq_tl_tension(raw, n, root, scale, &hc, ten, what, dnext, ((uint32_t)t << 16) + ((uint32_t)tr[t].pattern << 8) + idx);
}
static void tl_drop_oldest(uint32_t t)
{
    uint8_t k;
    if (!tl_mut_n[t]) return;
    for (k = 1; k < tl_mut_n[t]; k++) tl_mut[t][k - 1u] = tl_mut[t][k];
    tl_mut_n[t]--;
}
/* the bar line: MUTATE - a change, or one goes back */
static void tl_bar_tick(void)
{
    uint32_t t, r;
    uint8_t M = project.tl.mutate;
    for (t = 0; t < SQ_TRACKS; t++) {
        tl_sync(t);
        if (!tl_plain(t) || !tl_scoped(t)) { tl_mut_n[t] = 0u; continue; }
        if (!M && !tl_mut_n[t]) continue;                /* (nothing to do: nothing drawn - a project with MUTATE at 0 plays as it always did) */
        r = M ? grand(200u) : 100u - grand(2u) * 51u;    /* (at 0: one back every other bar, on average) */
        if (r < M) {
            sq_tl_t x;
            sq_tl_mut_t m;
            tl_in(t, &x);
            if (sq_tl_mutate(&x, tl_plan_of(t, &x), (uint8_t)!track_drum(t), sq_rng_next(&sq_rng_state), &m)) {   /* (of the pattern as written) */
                /* 0.39: a change for every four hits written, one at least (0.35-0.38: eight for any part - a kick of
                 * four hits with eight changes was another kick) */
                uint32_t hits = 0u, cap, i;
                for (i = x.start; i < x.len && i < SQ_STEPS; i++) if (x.row[i].flags & SQ_STEP_ON) hits++;
                cap = hits / 4u < 1u ? 1u : hits / 4u > TL_MUTS ? TL_MUTS : hits / 4u;
                while (tl_mut_n[t] >= cap) tl_drop_oldest(t);
                tl_mut[t][tl_mut_n[t]++] = m;
                if (t == selected_track) ui_dirty = grid_dirty = 1u;
            }
        } else if (r < 100u && tl_mut_n[t]) {            /* back: the oldest change goes */
            tl_drop_oldest(t);
            if (t == selected_track) ui_dirty = grid_dirty = 1u;
        }
    }
}
static void tl_drift_clear(void)
{
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++) tl_mut_n[t] = 0u;
}
/* THEORY changes what track t plays (the screen and the grid show it; WRITE LIVE writes it) */
static uint8_t tl_changes(uint32_t t)
{
    if (!tl_plain(t)) return 0u;
    tl_sync(t);
    return (uint8_t)(tl_density(t, tl_func(t)) != 0 || (tl_scoped(t) && tl_mut_n[t]));
}
/* what step `step` plays under THEORY, as the screen shows it (no LISTEN: it is decided as the steps come) */
static uint8_t tl_preview(uint32_t t, uint8_t step, uint8_t on)
{
    uint8_t lev, src;
    if (!tl_plain(t)) return on;
    return tl_decide(t, step, &lev, &src) ? 1u : 0u;
}
static const char *tl_scope_name(uint8_t s)
{
    static const char *const N[8] = {"ALL", "DRUMS", "BASS", "DRUMS+BASS", "MELODIC", "DRUMS+MELODIC", "BASS+MELODIC", "ALL"};
    return N[s & 7u];
}
static void tl_say(const char *what, int32_t v, uint8_t sign, const char *tail)
{
    char *p = msg_buf;
    p = put_s(p, what); p = put_s(p, " "); p = sign ? put_i(p, v) : put_u(p, (uint32_t)v); p = put_s(p, tail);
    finish(p);
    status_msg(msg_buf);
}
/* what a knob says when it moves (0 DENSITY, 1 LISTEN, 2 MUTATE, 3 TENSION) */
static void tl_show(uint8_t which)
{
    const sq_tlive_t *l = &project.tl;
    if (which == 0u) tl_say("DENSITY", (int32_t)l->density - 50, 1u, l->density == 50u ? ": AS WRITTEN" : l->density < 50u ? ": THE LIGHT HITS GO" : ": THE PARTS PLAY WHERE THEIR GENRE WOULD");
    else if (which == 1u) tl_say("LISTEN", l->listen, 0u, l->listen ? ": THE PARTS LEAVE ROOM AND ANSWER" : ": EVERY PART BY ITSELF");
    else if (which == 2u) tl_say("MUTATE", l->mutate, 0u, l->mutate ? ": THE PARTS DRIFT, A BAR AT A TIME" : ": WHAT DRIFTED COMES BACK");
    else tl_say("TENSION", (int32_t)l->tension - 50, 1u, l->tension == 50u ? ": AS WRITTEN" : l->tension < 50u ? ": THE NOTES GO TO THE CHORD" : ": THE NOTES LEAVE THE CHORD");
}
/* the tracks the four act on: ALL, DRUMS, BASS, MELODIC, then two of them (SEQ 8: SEL + K1; GLO 5: the ALG knob) */
static void tl_scope_turn(int32_t d)
{
    static const uint8_t ORDER[7] = {7u, 1u, 2u, 4u, 3u, 6u, 5u};   /* ALL, DRUMS, BASS, MELODIC, DRUMS+BASS, BASS+MELODIC, DRUMS+MELODIC */
    sq_tlive_t *l = &project.tl;
    uint8_t i, at = 0u;
    char *p = msg_buf;
    for (i = 0; i < 7u; i++) if (ORDER[i] == l->scope) at = i;
    l->scope = ORDER[change_u8(at, d, 0u, 6u)];
    p = put_s(p, "THEORY ACTS ON: "); p = put_s(p, tl_scope_name(l->scope)); finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}
/* SEQ 8 and (0.39) GLO 5: K1 DENSITY, K2 LISTEN, K3 MUTATE, K4 TENSION; SEL + K1 the tracks they act on, SEL + K3 the
 * drift goes now */
static void tl_knobs(int32_t d1, int32_t d2, int32_t d3, int32_t d4, int32_t f1, int32_t f2, int32_t f3, int32_t f4, uint8_t sel)
{
    sq_tlive_t *l = &project.tl;
    if (sel) {
        if (d1) tl_scope_turn(d1);
        if (d3) { tl_drift_clear(); status_msg("MUTATE: THE PARTS AS WRITTEN AGAIN"); }
        ui_dirty = grid_dirty = 1u;
        return;
    }
    if (d1) { l->density = (uint8_t)kstep(l->density, d1, 2 * f1, 0, 100); tl_show(0u); }
    if (d2) { l->listen = (uint8_t)kstep(l->listen, d2, 2 * f2, 0, 100); tl_show(1u); }
    if (d3) { l->mutate = (uint8_t)kstep(l->mutate, d3, 2 * f3, 0, 100); tl_show(2u); }
    if (d4) { l->tension = (uint8_t)kstep(l->tension, d4, 2 * f4, 0, 100); tl_show(3u); }
    ui_dirty = grid_dirty = 1u;
}
/* the tablet (channel 12 CC 56-59): the value itself, 0..100 (more: 100) */
static void tl_set(uint8_t which, uint8_t v)
{
    uint8_t *k = which == 0u ? &project.tl.density : which == 1u ? &project.tl.listen : which == 2u ? &project.tl.mutate : &project.tl.tension;
    if (v > 100u) v = 100u;
    if (v == *k) return;
    *k = v;
    tl_show(which);
    ui_dirty = grid_dirty = 1u;
}
/* the grid's pad (BEAT, genre page 2, pad 12): the four as new, the drift gone */
static void tl_reset(void)
{
    sq_tlive_t d;
    sq_tlive_default(&d);
    d.scope = project.tl.scope;
    project.tl = d;
    tl_drift_clear();
    status_msg("THEORY: EVERY PART AS WRITTEN");
    ui_dirty = grid_dirty = 1u;
}
static uint8_t tl_neutral(void)
{
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++) if (tl_mut_n[t]) return 0u;
    return (uint8_t)(project.tl.density == 50u && !project.tl.listen && !project.tl.mutate && project.tl.tension == 50u);
}
static uint8_t tl_added(uint32_t t) { return (uint8_t)(t < SQ_TRACKS && tl_add_src[t] < SQ_STEPS); }
static void tl_heard(uint32_t t, const sq_step_t *s) { if (t < SQ_TRACKS) tl_lastnote[t] = s->note[0]; }
/* PLAY (boot 0): LISTEN starts from nothing. Another project (1): nothing drifted; and the SOURCE of 0.23-0.34 is the
 * library - its knobs are gone: a pattern the engines made stays as it is, a pattern like the others */
static void tl_run_reset(uint8_t boot)
{
    uint32_t t, p;
    for (t = 0; t < SQ_TRACKS; t++) { tl_at[t] = 0xFFFFFFFFu; tl_hit_any[t] = 0u; tl_add_src[t] = 255u; tl_add_note[t] = 255u; }
    if (!boot) return;
    tl_drift_clear();
    if (th_legacy) return;                               /* (the simulator's old tests: the engines' patterns as they were) */
    project.th.src = SQ_SRC_LIBRARY;
    for (t = 0; t < SQ_TRACKS; t++) { tl_lastnote[t] = 255u; for (p = 0; p < SQ_PATTERNS; p++) project.th.pat[t][p].style = 0u; }
}
/* WRITE LIVE: what THEORY's own knobs make is written (not the ENERGY's density, nor a FILL's); then the written tracks
 * have no drift, and DENSITY is back in the middle - else it would add to what it wrote */
static void tl_write_begin(void) { tl_writing = 1u; }
static void tl_write_end(uint16_t written, char *p)
{
    uint32_t t;
    uint8_t dens = 0u;
    tl_writing = 0u;
    for (t = 0; t < SQ_TRACKS; t++) {
        if (!(written & (1u << t))) continue;
        if (tl_scoped(t) && project.tl.density != 50u && tl_plain(t)) dens = 1u;
        tl_mut_n[t] = 0u;
    }
    if (dens) project.tl.density = 50u;
    if (p) { if (dens) p = put_s(p, ", DENSITY BACK TO 0"); finish(p); status_msg(msg_buf); }
}
