/* SPDX-License-Identifier: GPL-3.0-only */
/*
 * SAGGA VIAGGIO (0.9) - the set from the blank page. Included by dinghy.c after sagga_live.c.
 *
 * The set is made of phrases (4, 8 or 16 bars). What you decide goes into the QUEUE and happens at the next phrase
 * boundary, NOW at the next bar. Every track is EMPTY, PROPOSED (it has phrases that do not play), IN or OUT. "Tira"
 * makes a proposal for a track from the set's genre, in the key, with the role the track has in the genre and the
 * energy of the moment; the proposals are the track's patterns after the one that plays. The ENERGY (0..100) moves the
 * velocity, the filter, the gates, the density of the hits, the depth of the LFOs and the colour of the chords, gliding
 * along the phrase. The MOVES: FILL BREAK RISER DROP HALF DOUBLE THIN SWELL SWAP LOOP, TRANSPOSE, PROG, GENRE, KEY,
 * ENERGY, and BACK through the TRAIL, which keeps every phrase. The grid's VIAGGIO view (sagga_grid.c), the remote
 * on channel 13. The profiles: what the firmware shows and allows (FULL, STAGE; 0.27: SIMPLE).
 *
 * 0.17: no VIAGGIO mode any more: the journey always runs (at energy 50 with nothing queued it changes nothing), the
 * trail always keeps the phrases (SAVE + white 16 makes them scenes and the song), the MOVES are on the black keys of
 * PERF's third page (the MOVES: SEL + GLO opens it), and a PROPOSAL is made in SEQ (BEAT held) and queued with PRESETS.
 */

/* ---- the profiles */
typedef struct {
    const char *name;
    uint8_t home_pages;          /* bit per HOME page 0..7 */
    uint32_t moves;              /* bit per SQ_MV_* */
    uint8_t edit_keys;           /* 1: SEQ tools, EDIT / ENV pages, step keys; 0: the panel plays the set only */
    uint8_t viaggio_on;          /* 0.17: PERF on the MOVES page when the profile is chosen */
    uint8_t remote_mode;         /* SQ_RM_* the profile prefers */
    uint8_t seq_hide;            /* 0.27: bit per SEQ page 0..7 that is hidden while what it starts is not playing */
} vg_profile_t;
#define VG_ALL_MOVES 0xFFFFFFFFu
static const vg_profile_t VG_PROFILE[SQ_PROFILES] = {
    { "FULL",  0xFFu, VG_ALL_MOVES, 1u, 0u, SQ_RM_14, 0u },
    /* STAGE: the set is played, not edited: no SEQ tools, no EDIT / ENV pages; HOME pages 1 (the channel), 3 (the key)
     * and 8 (VIAGGIO); every move; the MOVES from the start; the remote on 13 + 14. (The grid's views are not gated.) */
    { "STAGE", 0x05u, VG_ALL_MOVES, 0u, 1u, SQ_RM_13_14, 0u },   /* 0.12: VIAGGIO's page is GLO 3, always allowed */
    /* 0.27 SIMPLE: everything of FULL, but the pages of the lab's generators are hidden - SEQ 2 (the four algorithms)
     * and SEQ 3 (EVOLVE). Nothing is switched off: a page comes back while what it starts plays (an algorithm on the
     * selected track; EVOLVE) */
    { "SIMPLE", 0xFFu, VG_ALL_MOVES, 1u, 0u, SQ_RM_14, 0x06u },   /* (0.47: the profiles PALCO and SEMPLICE are called STAGE and SIMPLE on the screen) */
};
static uint8_t vg_profile = SQ_PROF_FULL;   /* kept in the settings (sagga_store.c) */
static const vg_profile_t *vg_prof(void) { return &VG_PROFILE[vg_profile < SQ_PROFILES ? vg_profile : 0u]; }
static const char *vg_profile_name(void) { return vg_prof()->name; }
static uint8_t vg_allows_move(uint8_t kind) { return (vg_prof()->moves >> (kind & 31u)) & 1u; }
static uint8_t vg_allows_home(uint8_t page) { return (vg_prof()->home_pages >> (page & 7u)) & 1u; }
static uint8_t vg_edit_keys(void) { return vg_prof()->edit_keys; }
static uint8_t vg_seq_shown(uint8_t page)                 /* 0.27: SIMPLE hides SEQ 2 and 3 while nothing of theirs plays */
{
    uint32_t k;
    if (page == 6u) return (modes_legacy || track_break(selected_track)) ? 1u : 0u;   /* 0.37: SEQ 7 BREAK, for a BREAK track only */
    if (page >= 8u || !((vg_prof()->seq_hide >> page) & 1u)) return 1u;
    if (page == 2u) return evo_run ? 1u : 0u;
    for (k = 0; k < SQ_ALGO_SLOTS; k++) if (SQ_ALGO_AT(&project.track[selected_track], k)->algo != SQ_ALGO_OFF) return 1u;
    return 0u;
}

static void vg_profile_service(void);

/* ---- the state */
static sq_queue_t vg_q;
static sq_trail_t vg_trail;
static sq_phrase_t vg_ring[SQ_TRAIL] __attribute__((section(".pool")));
static uint8_t vg_bar;                      /* the bar of the phrase, 0..phrase_bars-1 */
static uint8_t vg_ended;                    /* 0.46.3: stopped on a phrase's line: the phrase that ended is the trail's head (vg_stop_line) */
/* the phrases BACK can go back to: the trail's - but stopped on a phrase's line its head is the phrase that stands */
static uint8_t vg_back_max(void) { return (uint8_t)(vg_trail.n - ((vg_ended && vg_trail.n) ? 1u : 0u)); }
static uint8_t vg_now;                      /* NOW: the queue runs at the next bar */
static uint8_t vg_energy_from;              /* the energy the phrase started from (it glides to project.viaggio.energy) */
static uint8_t vg_energy_cur;               /* the energy applied now */
static uint8_t vg_energy_now(void) { return vg_energy_cur; }   /* 0.20: the MOD MATRIX's ENERGY */
static uint8_t vg_riser;                    /* RISER in this phrase */
static uint8_t vg_roll_t = 255u;            /* 0.37: ... the track that plays its snare roll (255: none) */
static uint8_t vg_fill;                     /* FILL in the last bar (fill_active) */
static uint8_t vg_break_left;               /* BREAK: bars to go, 0 none */
static uint16_t vg_break_keep;              /* ... the mutes to put back (the moves of the break write here) */
static int8_t vg_speed;                     /* HALF (-1) / DOUBLE (+1) in this phrase: eff_div_ticks (dinghy.c) reads it */
static uint8_t vg_rec_t = 255u;             /* LOOP: the track recording this phrase */
static uint8_t vg_rec_arm = 255u, vg_rec_short;   /* ... armed for the next phrase (255: none), 4 bars repeated */
static uint8_t vg_prop[SQ_TRACKS];          /* the proposal browsed on each track (a pattern), 255 none */
/* 0.10: every proposal keeps its settings and its role in its slot (0.9 kept one per track and lost it when the
 * encoder browsed: a kick browsed came back as a bass) */
static beat_cfg_t vg_pcfg[SQ_TRACKS][SQ_PATTERNS];
static uint8_t vg_pcfg_has[SQ_TRACKS];      /* bit per pattern: vg_pcfg is valid, the slot is a proposal */
static uint8_t vg_pcfg_role[SQ_TRACKS][SQ_PATTERNS];
static uint8_t vg_pcfg_age[SQ_TRACKS][SQ_PATTERNS];   /* when it was made (the oldest goes first when the slots are full) */
static uint8_t vg_age_n;
static uint8_t vg_loop_has[SQ_TRACKS];      /* LOOP: a hand phrase lives in patterns chain_base .. +chain-1 */
static uint8_t vg_chain[SQ_TRACKS];         /* ... over 4 patterns (16 bars) or 1 */
static uint8_t vg_chain_base[SQ_TRACKS];
static uint8_t vg_chain_on[SQ_TRACKS];      /* ... and the track plays it now (its 64 steps, 1/16, in key) */
typedef struct { uint8_t length, start, division, flags; } vg_tcfg_t;
static vg_tcfg_t vg_loop_cfg[SQ_TRACKS], vg_pre_cfg[SQ_TRACKS];   /* the track as the loop wants it, and as it was before */
static uint8_t vg_pre_pattern[SQ_TRACKS];   /* ... and the pattern it played before the loop */
static uint16_t vg_exit;                    /* tracks leaving at the boundary: the last bar fades */
static uint8_t vg_tira_n[SQ_TRACKS];        /* proposals made on the track (the dice's memory) */
static sq_energy_fx_t vg_fx;                /* what the energy does now */
/* 0.45 THE VIGOUR OF A TRACK: its own share of the energy. The journey's ENERGY is one for the whole band; a track's
 * vigour (SQ_VIG_MIN .. SQ_VIG_MAX) is added to it for that track alone, wherever the energy acts: THEORY's DENSITY
 * (fewer hits - the backbone last, never the kick), the velocity, the filter (lane 1), the gate, EXPO's hits. It glides
 * along the phrase as the energy does: a voice that comes in small and grows, one that withers before it leaves. The
 * regista orders it (VIGORE, below), phrase by phrase; the hands never have to mind it: a track nobody orders goes
 * back to its full voice within a phrase, one that comes in - by hand, a DROP, a section - comes in at full voice unless
 * an order says where it starts, and a track a hand changes or launches a pattern on is at full voice at once. The
 * trail keeps it: BACK puts it back, for the phrase it brings back. */
static int8_t vg_vig_to[SQ_TRACKS];         /* where this phrase takes it */
static int8_t vg_vig_from[SQ_TRACKS];       /* ... from where */
static int8_t vg_vig_cur[SQ_TRACKS];        /* applied now */
static uint8_t vg_vig_next[SQ_TRACKS];      /* the order that waits for the boundary: VIGORE's byte + 1 (0: none) */
static uint16_t vg_vig_was;                 /* the tracks that were to be heard at the last bar line */
static uint8_t vg_vig_held;                 /* BACK has just put a phrase back: its vigours are that phrase's, held for it */
static sq_energy_fx_t vg_tfx[SQ_TRACKS];    /* what the energy does on each track now */
#define VG_HOLD_MS 450u

/* ---- small helpers */
static uint8_t vg_on(void) { return project.viaggio.on; }
static uint8_t vg_bars(void) { return project.viaggio.phrase_bars ? project.viaggio.phrase_bars : 16u; }
static uint8_t vg_state(uint32_t t) { return project.viaggio.state[t]; }
static void vg_set_state(uint32_t t, uint8_t s) { project.viaggio.state[t] = s; }
static uint8_t vg_track_in(uint32_t t) { return (vg_state(t) == SQ_TS_IN) ? 1u : 0u; }
/* 0.10: the genre of the set IS the project's genre (SEQ + PRESETS, HOME 8 K3) */
static const sq_set_genre_t *vg_genre(void) { return sq_set_genre(project.gen.genre < SQ_SET_GENRES ? project.gen.genre : 0u); }
static uint8_t vg_lib_genre(void) { return vg_genre()->genre; }
static uint8_t vg_set_genre_cur(void) { return project.gen.genre < SQ_SET_GENRES ? project.gen.genre : 0u; }

static uint8_t pattern_empty(uint32_t t, uint8_t pat)
{
    uint32_t i;
    for (i = 0; i < SQ_STEPS; i++) if (project.step[t][pat][i].flags & SQ_STEP_ON) return 0u;
    return 1u;
}
static uint8_t track_has_notes(uint32_t t)
{
    uint8_t pat;
    for (pat = 0; pat < SQ_PATTERNS; pat++) if (!pattern_empty(t, pat)) return 1u;
    return 0u;
}

/* the role a track has: its notes say it (kick, snare, hat, perc, bass, chord, arp), an empty track takes the next
 * free role of the ladder */
/* 0.10: the role the player gave the track (HOME 4 K2) comes first; then a proposal's slot says its role; then the
 * track's drum flag and pen */
static uint8_t vg_role_of(uint32_t t)
{
    uint8_t drum = track_drum(t), note = PEN(t), pat = vg_prop[t] < SQ_PATTERNS ? vg_prop[t] : tr[t].pattern;
    if (project.track[t].role) return (uint8_t)(sq_role_family(project.track[t].role) - 1u);   /* (0.11: a CLAP is on the SNARE's rung) */
    if (vg_pcfg_has[t] & (1u << pat)) return vg_pcfg_role[t][pat];
    return sq_role_for_track(vg_set_genre_cur(), drum, note, 1u, 0u, 0u);
}
static uint8_t vg_track_role(uint32_t t)
{
    uint8_t taken = 0u, i, k = 0u;
    if (project.track[t].role) return (uint8_t)(sq_role_family(project.track[t].role) - 1u);
    if (track_has_notes(t)) return vg_role_of(t);
    if (track_drum(t)) return sq_role_for_track(vg_set_genre_cur(), 1u, PEN(t), 1u, 0u, 0u);   /* a drum set by hand */
    for (i = 0; i < SQ_TRACKS; i++) {
        if (i == t) { k = (uint8_t)(i % SQ_ROLES); continue; }
        if (project.track[i].role) { taken |= (uint8_t)(1u << (sq_role_family(project.track[i].role) - 1u)); continue; }
        if (vg_state(i) == SQ_TS_EMPTY || !track_has_notes(i)) continue;
        taken |= (uint8_t)(1u << vg_role_of(i));
    }
    return sq_role_for_track(vg_set_genre_cur(), 0u, 0u, 0u, k, taken);
}
static uint8_t vg_track_energy(uint32_t t) { return sq_role_energy(vg_set_genre_cur(), vg_track_role(t)); }

static void vg_msg2(const char *a, const char *b)
{
    char *p = msg_buf;
    p = put_s(p, a); p = put_s(p, b); finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}
static void vg_msg_t(const char *a, uint32_t t, const char *b)
{
    char *p = msg_buf;
    p = put_s(p, a); p = put_s(p, "T"); p = put_u(p, t + 1u); p = put_s(p, b); finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}

/* ---- the states of the tracks from what the project holds (VIAGGIO switched on, a project loaded): a track with
 * notes only outside the pattern that plays is a proposal, not a track that plays */
static uint16_t vg_mutes_to_keep(void);
static void vg_state_sync(uint32_t t);
static void vg_states_from_project(void)
{
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++) vg_state_sync(t);
}
/* a mute the journey sets: during a BREAK it goes to the mask the break puts back, the break itself stays whole */
static void vg_mute_set(uint32_t t, uint8_t on)
{
    uint16_t bit = (uint16_t)(1u << t);
    if (vg_break_left) { if (on) vg_break_keep |= bit; else vg_break_keep &= (uint16_t)~bit; if (on) mute_mask |= bit; }
    else if (on) mute_mask |= bit;
    else mute_mask &= (uint16_t)~bit;
}
static uint16_t vg_mutes_to_keep(void)      /* the mutes as they are meant (a save, a snapshot): not a break's */
{
    return vg_break_left ? vg_break_keep : mute_mask;
}
static void vg_break_end(void)
{
    if (!vg_break_left) return;
    vg_break_left = 0u;
    mute_mask = vg_break_keep;
    ui_dirty = grid_dirty = 1u;
}

/* ---- the energy as it sounds */
static void vg_energy_apply(uint8_t e)
{
    sq_energy_fx_t was = vg_fx;
    uint32_t t;
    uint8_t moved;
    vg_energy_cur = e > 100u ? 100u : e;
    if (!vg_on()) { memset(&vg_fx, 0, sizeof vg_fx); vg_fx.density = 100u; vg_fx.lfo_pct = 100u; }
    else sq_energy_map(vg_energy_cur, &vg_fx);
    moved = (uint8_t)(vg_fx.filt != was.filt);
    for (t = 0; t < SQ_TRACKS; t++) {                    /* 0.45: every track's own - the journey's energy and its vigour */
        int8_t f = vg_tfx[t].filt;
        if (!vg_on() || !vg_vig_cur[t]) vg_tfx[t] = vg_fx;
        else sq_energy_map(sq_energy_track(vg_energy_cur, vg_vig_cur[t]), &vg_tfx[t]);
        if (vg_tfx[t].filt != f) moved = 1u;
    }
    if (moved) { filt_dirty = 1u; filt_t = 0u; }
    ui_dirty = grid_dirty = 1u;
}
/* 0.45: the energy track t plays at */
static uint8_t vg_energy_of(uint32_t t) { return (vg_on() && t < SQ_TRACKS) ? sq_energy_track(vg_energy_cur, vg_vig_cur[t]) : vg_energy_cur; }
/* ... a track's vigour at once (a hand's doing, BACK, another project): nothing waits for it any more */
static void vg_vig_now(uint32_t t, int32_t v)
{
    if (t >= SQ_TRACKS) return;
    vg_vig_to[t] = vg_vig_from[t] = vg_vig_cur[t] = (int8_t)v;
    vg_vig_next[t] = 0u;
}
/* ... a byte of VIGORE taken: bits 4-6 where the track starts (0: from where it is; 1..7: -40 -30 -20 -10 0 +10 +20),
 * bits 0-3 where the phrase takes it (a signed nibble, in fives) */
static void vg_vig_take(uint32_t t, uint8_t b)
{
    uint8_t st = (uint8_t)((b >> 4) & 7u);
    vg_vig_from[t] = (st && st < 7u) ? (int8_t)(10 * (int32_t)st - 50) : vg_vig_cur[t];    /* (7: kept for 126, 127 - as 0) */
    vg_vig_cur[t] = vg_vig_from[t];
    vg_vig_to[t] = sq_vig_level(b);
    vg_vig_next[t] = 0u;
}
/* ... the tracks meant to be heard: with notes, not muted (a BREAK's mutes are not meant) */
static uint16_t vg_sounding(void);
/* ... a track a hand changed, or launched a pattern on (regia_touched, rg_hand_launch): at full voice, now */
static void vg_vig_hand(uint32_t t)
{
    if (t >= SQ_TRACKS || !(vg_vig_cur[t] || vg_vig_to[t] || vg_vig_next[t])) return;
    vg_vig_now(t, 0);
    vg_energy_apply(vg_energy_cur);
}
/* what the player adds: velocity (the energy, a track fading out in its last bar), filter, gate, the density */
static int32_t vg_vel_adj(uint32_t t)
{
    int32_t v = vg_tfx[t < SQ_TRACKS ? t : 0u].vel;
    if (!vg_on()) return 0;
    if ((vg_exit & (1u << t)) && vg_bars() && vg_bar + 1u >= vg_bars()) {         /* the last bar: 0 .. -60 over the bar */
        uint32_t into = bar_into() * 60u / bar_ticks();              /* (0.25: over the metre's bar) */
        v -= (int32_t)into;
    }
    return v;
}
static int32_t vg_filt_adj(uint32_t t) { return vg_tfx[t < SQ_TRACKS ? t : 0u].filt; }
static int32_t vg_gate_adj(uint32_t t) { return vg_tfx[t < SQ_TRACKS ? t : 0u].gate; }
/* (0.35: the energy's hits - vg_density_hit until 0.34, at random - are THEORY's DENSITY now: sagga_tlive.c) */
static uint8_t vg_color7(void) { return vg_on() ? vg_fx.color7 : 0u; }
static uint8_t vg_lfo_pct(void) { return vg_on() ? vg_fx.lfo_pct : 100u; }
static uint8_t vg_expo_hits(uint32_t t, uint8_t h) { return vg_on() ? sq_expo_energy_hits(h, vg_energy_of(t)) : h; }   /* 0.10: the energy on EXPO (0.45: the track's) */

/* ---- 0.37 THE BUILD AND THE DROP, as the parts play them.
 * RISER, in its bars (the last 4 of a phrase of 8 or 16, the last 2 of one of 4): the energy climbs to 100 (the hats and
 * the percussion busier, the filter opening, louder), and the snare - the first track IN that is a SNARE, else a CLAP,
 * else a RIM, a drum of 1/16 - leaves its pattern for a roll that runs faster bar after bar: quarters, eighths, 16ths,
 * the last beat in 32nds (a riser of 2: eighths, then 16ths and the 32nds), from soft to loud.
 * THE LIFT: in the last half of the last bar before a RISER's or a DROP's boundary the kick and the bass rest, so that
 * the one of the next phrase lands. (0.10-0.36: RISER only climbed the energy; DROP filled and brought in every track
 * with notes, proposals too, at energy 100.) */
static uint8_t vg_family(uint32_t t)        /* the 0.10 family of the track's part (SQ_FUNC_KICK .. SQ_FUNC_ARP), 255 none */
{
    uint8_t f = sq_role_func(gen_role(t));
    return f < SQ_FUNCS ? sq_func_family(f) : 255u;
}
static uint8_t vg_riser_bars(void) { return sq_riser_bars(vg_bars()); }
static uint8_t vg_roll_pick(void)           /* the riser's snare: SNARE, CLAP, RIM - IN, a drum, 1/16 */
{
    static const uint8_t PREF[3] = {SQ_FUNC_SNARE, SQ_FUNC_CLAP, SQ_FUNC_RIM};
    uint32_t k, t;
    for (k = 0; k < 3u; k++)
        for (t = 0; t < SQ_TRACKS; t++)
            if (vg_track_in(t) && track_drum(t) && !track_tape(t) && !track_break(t) && eff_div_ticks(t) == 6u &&
                sq_role_func(gen_role(t)) == PREF[k]) return (uint8_t)t;
    return 255u;
}
/* the lift: the kick and the bass rest in the last half of the last bar before a RISER's or a DROP's boundary */
static uint8_t vg_lift(uint32_t t)
{
    uint32_t i, vb = (uint32_t)vg_bar + dec_next_bar();          /* the bar of the phrase the step's slot is in */
    uint8_t f, last = (uint8_t)(vb + 1u >= vg_bars()), due = 0u;
    if (!vg_on() || !playing || !vg_bars() || vb >= vg_bars() || dec_into() * 2u < bar_ticks()) return 0u;   /* (the next phrase: its one) */
    f = vg_family(t);
    if (f != SQ_FUNC_KICK && f != SQ_FUNC_BASS) return 0u;
    if (vg_riser && last) due = 1u;
    if (!due && (last || vg_now || project.viaggio.quant == SQ_VQ_BAR) && project.viaggio.quant != SQ_VQ_BEAT)
        for (i = 0; i < vg_q.n; i++) if (vg_q.m[i].kind == SQ_MV_DROP) due = 1u;   /* (the moves at the next bar: this one) */
    return due;
}
/* the riser's roll: the step track t plays now in its place (1: *buf is it, a hit; 0: a rest), or 2: not the roll's */
static uint8_t vg_roll_step(uint32_t t, sq_step_t *buf)
{
    uint32_t rb = vg_riser_bars(), bars = vg_bars(), rbar, p, st = bar_st(), every, pos, span, n, vb = (uint32_t)vg_bar + dec_next_bar();
    if (!vg_on() || !vg_riser || t != vg_roll_t || !playing || bars < rb || vb + rb < bars || vb >= bars) return 2u;   /* (vb: the slot's bar) */
    rbar = vb + rb - bars;                                         /* 0 .. rb - 1 */
    p = dec_into() / 6u;                                           /* the 16th of the bar */
    n = (rbar + 1u) * 4u / rb - 1u;                                /* 0 quarters, 1 eighths, 2 16ths, 3 16ths and 32nds (of 2: 1, 3) */
    every = n == 0u ? 4u : n == 1u ? 2u : 1u;
    if (p % every) return 0u;
    pos = rbar * st + p; span = rb * st;
    sq_step_default(buf);                                          /* (no lane locked: the track's lanes as they are) */
    buf->note[0] = PEN(t);
    buf->velocity = (uint8_t)(45u + 80u * pos / (span ? span : 1u));   /* 45 .. 125 */
    buf->length = 40u; buf->chance = 100u; buf->condition = SQ_COND_ALWAYS;
    buf->ratchet = (uint8_t)(n >= 3u && p + 4u >= st ? 2u : 1u);       /* the last beat in 32nds */
    buf->flags = SQ_STEP_ON | SQ_STEP_SET;
    return 1u;
}

/* ---- the queue */
static int vg_queue(uint8_t kind, uint8_t a, uint8_t b)
{
    uint8_t pis = 0u;
    if (!vg_allows_move(kind)) { vg_msg2("NOT IN THIS PROFILE: ", sq_move_name(kind)); return -1; }
    if (kind == SQ_MV_RISER && vg_bars() < 4u) { status_msg("RISER NEEDS A PHRASE OF 4 BARS OR MORE"); ui_dirty = 1u; return -1; }   /* (0.37: 4 too) */
    if ((kind == SQ_MV_IN || kind == SQ_MV_SWAP) && a < SQ_TRACKS && rg_qpat[a]) {
        /* 0.45: the very move the Pi queued for the track, asked again: it is the asker's from now - a hand's, and what a
         * hand brings in ends a solo as ever (the Pi marks its own again after this: rg_mossa_in) */
        int i = sq_queue_find(&vg_q, kind, a);
        pis = (uint8_t)(i >= 0 && vg_q.m[i].b == (uint8_t)(rg_qpat[a] - 1u));
    }
    if (sq_queue_push(&vg_q, kind, a, b) < 0) { status_msg("QUEUE FULL (16)"); ui_dirty = grid_dirty = 1u; return -1; }
    if (pis) rg_qpat[a] = 0u;
    if ((kind == SQ_MV_IN || kind == SQ_MV_OUT) && a < SQ_TRACKS) rg_sez_in &= (uint16_t)~(1u << a);   /* 0.46.1: (an IN asked again is the
                                                          * asker's, with the pattern it names; a SEZIONE marks its own after this) */
    if ((kind == SQ_MV_FILL || kind == SQ_MV_DROP) && playing && vg_bar + 1u >= vg_bars()) vg_fill = 1u;   /* asked in the last bar: now */
    ui_dirty = grid_dirty = 1u;
    return 0;
}
static void vg_cancel_last(void)
{
    if (!vg_q.n) { status_msg("QUEUE EMPTY"); ui_dirty = 1u; return; }
    vg_msg2("CANCELLED ", sq_move_name(vg_q.m[vg_q.n - 1u].kind));
    sq_queue_drop_last(&vg_q);
}

/* ---- "tira": a proposal for a track. kind 0: the first one (the genre's first variant that fits the energy), 1: the
 * dice (another variant, maybe the second genre); the proposal goes into a free pattern after the one that plays. */
static uint8_t vg_slot_held(uint32_t t, uint8_t c)              /* (0.44) a slot something holds: it plays, is written, loops, is queued */
{
    int i;
    if (c == tr[t].pattern || c == tr[t].pending_pattern) return 1u;
    if (wr_silent(t) && c == pat_w(t)) return 1u;                 /* 0.36: the pattern the player writes, not played */
    if (vg_loop_has[t] && c >= vg_chain_base[t] && c < vg_chain_base[t] + vg_chain[t]) return 1u;
    i = sq_queue_find(&vg_q, SQ_MV_IN, (uint8_t)t); if (i >= 0 && vg_q.m[i].b == c) return 1u;
    i = sq_queue_find(&vg_q, SQ_MV_SWAP, (uint8_t)t); if (i >= 0 && vg_q.m[i].b == c) return 1u;
    return 0u;
}
static uint8_t vg_slot_busy(uint32_t t, uint8_t c)              /* a slot a proposal may not take */
{
    int i;
    if (c == tr[t].pattern || c == vg_prop[t]) return 1u;
    if (wr_silent(t) && c == pat_w(t)) return 1u;                 /* 0.36: the pattern the player writes, not played */
    if (vg_loop_has[t] && c >= vg_chain_base[t] && c < vg_chain_base[t] + vg_chain[t]) return 1u;
    i = sq_queue_find(&vg_q, SQ_MV_IN, (uint8_t)t); if (i >= 0 && vg_q.m[i].b == c) return 1u;
    i = sq_queue_find(&vg_q, SQ_MV_SWAP, (uint8_t)t); if (i >= 0 && vg_q.m[i].b == c) return 1u;
    return 0u;
}
/* 0.44 THE GARDEN (the regista, below): where its next pattern for track t goes - one of its own that never played
 * (`rg_fresh`: the child that still waits, a sending that stopped halfway) and that nothing holds; else an empty
 * pattern. Never a pattern the player wrote, changed or kept: whatever goes on UNDO ends `rg_made` (undo_add_row), and
 * so does TIENI. 255: no room.
 * 0.46 THE JOURNEY'S MEMORY. A project holds eight patterns a track, and a garden that only writes where nothing
 * played stops inventing at its seventh birth. With `recycle`, a full track gives the new pattern the place of one
 * the garden made that nothing holds (it does not play, it is not the proposal, nothing in the queue brings it in),
 * that no scene of the project plays (a scene saved by hand, the scenes of SAVE THE SET: what was saved stays what it
 * was), and that none of the last `keep` phrases of the trail heard - and of those the one HEARD LONGEST AGO (one the
 * trail never heard first; the same: the first after the one playing, the round they were filled in). *cut is then
 * how many phrases of the trail stay true - the ones after the last that heard it; the caller makes THE TRAIL FORGET
 * the older ones (sq_trail_keep) when the pattern starts coming in: what BACK brings back and what SAVE THE SET
 * saves is what was heard, never an old phrase with a newer pattern in it (until 0.45 `recycle` took the first of the
 * round and left the trail as it was). SQ_TRAIL_NEVER: nothing to forget (rg_garden_begin does it) */
static uint8_t rg_scene_held(uint32_t t)                         /* the patterns of track t that a scene of the project plays */
{
    uint8_t m = 0u;
    uint32_t k;
    for (k = 0; k < SQ_SCENES; k++) {
        const sq_scene_t *sc = &project.scene[k];
        if (sc->pattern[t] < SQ_PATTERNS && !(sc->mute_mask & (1u << t)) && !sq_scene_empty(sc)) m |= (uint8_t)(1u << sc->pattern[t]);
    }
    return m;
}
static uint8_t rg_slot_for(uint32_t t, uint8_t recycle, uint8_t keep, uint8_t *cut)
{
    uint8_t k, p = tr[t].pattern, c, best = 255u, held;
    uint16_t rank, top = 0u;
    *cut = SQ_TRAIL_NEVER;
    for (k = 1; k < SQ_PATTERNS; k++) {
        c = (uint8_t)((p + k) % SQ_PATTERNS);
        if ((rg_made[t] & rg_fresh[t] & (1u << c)) && !vg_slot_held(t, c)) return c;
    }
    for (k = 1; k < SQ_PATTERNS; k++) {
        c = (uint8_t)((p + k) % SQ_PATTERNS);
        if (!vg_slot_busy(t, c) && tr[t].pending_pattern != c && pattern_empty(t, c)) return c;
    }
    if (!recycle) return 255u;
    held = rg_scene_held(t);
    for (k = 1; k < SQ_PATTERNS; k++) {
        uint8_t last;
        c = (uint8_t)((p + k) % SQ_PATTERNS);
        if (!(rg_made[t] & (1u << c)) || vg_slot_busy(t, c) || tr[t].pending_pattern == c || ((held >> c) & 1u)) continue;
        last = sq_trail_last(&vg_trail, vg_ring, t, c);
        if (last != SQ_TRAIL_NEVER && last < keep) continue;        /* (of the journey's memory) */
        rank = (uint16_t)(last == SQ_TRAIL_NEVER ? 256u : last);
        if (best == 255u || rank > top) { best = c; top = rank; *cut = last; }
    }
    return best;
}
static uint8_t vg_free_pattern(uint32_t t)
{
    uint8_t k, p = tr[t].pattern, best = 255u;
    for (k = 1; k < SQ_PATTERNS; k++) {
        uint8_t c = (uint8_t)((p + k) % SQ_PATTERNS);
        if (vg_slot_busy(t, c)) continue;
        if (pattern_empty(t, c)) return c;
    }
    for (k = 1; k < SQ_PATTERNS; k++) {                           /* none empty: the oldest proposal is replaced (never a pattern written by hand) */
        uint8_t c = (uint8_t)((p + k) % SQ_PATTERNS);
        if (vg_slot_busy(t, c) || !(vg_pcfg_has[t] & (1u << c))) continue;
        if (best == 255u || (uint8_t)(vg_pcfg_age[t][c] - vg_age_n) > (uint8_t)(vg_pcfg_age[t][best] - vg_age_n)) best = c;
    }
    if (best != 255u) return best;
    for (k = 1; k < SQ_PATTERNS; k++) {                           /* all written by hand: the one after the playing one */
        uint8_t c = (uint8_t)((p + k) % SQ_PATTERNS);
        if (!vg_slot_busy(t, c)) return c;
    }
    return (uint8_t)((p + 1u) % SQ_PATTERNS);
}

/* the proposals a track has: its patterns with notes other than the one playing (bit per pattern) */
static uint8_t vg_proposals(uint32_t t)
{
    uint8_t m = 0u, pat;
    for (pat = 0; pat < SQ_PATTERNS; pat++)
        if (pat != tr[t].pattern && !pattern_empty(t, pat)) m |= (uint8_t)(1u << pat);
    return m;
}

static void vg_tira(uint8_t t, uint8_t dice)
{
    const sq_set_genre_t *g = vg_genre();
    uint8_t role, pat, genre, n = 0u, nv, var, fn;
    beat_cfg_t cfg;
    char *p;
    if (t >= SQ_TRACKS) return;
    role = vg_track_role(t);
    pat = vg_free_pattern(t);
    genre = (dice && (grand(3u) == 0u)) ? g->genre2 : g->genre;
    {   /* 0.11: the part: the track's own role's if the genre has it, else its family's */
        uint8_t want = project.track[t].role ? sq_role_func(project.track[t].role) : role;
        fn = sq_genre_part_for(genre, want);
        if (fn == 255u) fn = sq_genre_part_for(genre, role);
        if (fn == 255u) return;
    }
    if (!track_has_notes(t)) {                           /* an empty track: the pen of its role (the kit's drum, or an octave) */
        if (role < SQ_FUNC_BASS) { }                     /* 0.33: a drum's note stays the track's (C4 at first: a sampler's sample; until
                                                          * 0.32 the kit's General MIDI drum) */
        else PEN(t) = start_note(fn, role == SQ_FUNC_BASS ? 36u : role == SQ_FUNC_CHORD ? 55u : 67u);   /* (0.27: with no key, on the root) */
    }
    if (role == SQ_FUNC_PERC && g->afro && (!dice || grand(2u))) {    /* the AFRO / LATIN family for the percussion */
        const sq_afro_t *a = sq_afro((uint8_t)(dice ? grand(SQ_AFRO_N) : vg_tira_n[t] % SQ_AFRO_N));
        n = sq_beat_load_text(project.step[t][pat], a->text, 0, SQ_FUNC_PERC, PEN(t));
        if (n) {
            th_forget(t, pat);                          /* 0.23 */
            made_fit(t, pat, n);                        /* 0.24: for the track as long as it is */
            beat_cfg_for(&project.track[t], genre, SQ_FUNC_PERC, n, PEN(t), &cfg);
            if (a->steps == 12u) cfg.length = 12u;      /* (the bembe' is twelve steps: the track is made twelve when it enters) */
        }
    }
    if (!n) {
        nv = sq_beat_variants(genre, fn);
        if (!nv) return;
        /* the energy chooses the variant: low energy the first (the simplest), high the last; the dice any */
        var = dice ? (uint8_t)grand(nv) : (uint8_t)(((uint32_t)vg_energy_cur * nv) / 101u);
        if (!dice && vg_tira_n[t]) var = (uint8_t)((var + vg_tira_n[t]) % nv);
        if (th_style_now(genre) != 255u) var = dice ? (uint8_t)(1u + grand(250u)) : vg_tira_n[t];   /* 0.23 THEORY: a seed (the energy is the engines' own matter) */
        n = beat_onto_x(t, pat, genre, fn, var, 0u, &cfg);
        if (!n) return;
    }
    vg_prop[t] = pat;
    rg_made[t] &= (uint8_t)~(1u << pat);                 /* 0.44: (the player asked for this proposal: if the place was the
                                                          * garden's it is not any more - it never writes there again) */
    rg_fresh[t] &= (uint8_t)~(1u << pat);
    vg_pcfg[t][pat] = cfg;
    vg_pcfg_role[t][pat] = role;
    vg_pcfg_age[t][pat] = ++vg_age_n;
    vg_pcfg_has[t] |= (uint8_t)(1u << pat);
    vg_tira_n[t]++;
    if (vg_state(t) == SQ_TS_EMPTY) vg_set_state(t, SQ_TS_PROPOSED);
    {   /* "T1 KICK P4 (3/3) READY" (the count: the proposals the track has, this one's place among them) */
        uint8_t m = vg_proposals(t), n = 0u, i = 0u, c;
        for (c = 0; c < SQ_PATTERNS; c++) if (m & (1u << c)) { n++; if (c == pat) i = n; }
        p = msg_buf;
        p = put_s(p, "T"); p = put_u(p, (uint32_t)t + 1u); p = put_s(p, " "); p = put_s(p, sq_func_name(fn));
        p = put_s(p, " P"); p = put_u(p, (uint32_t)pat + 1u);
        if (n > 1u) { p = put_s(p, " ("); p = put_u(p, i); p = put_s(p, "/"); p = put_u(p, n); p = put_s(p, ")"); }
        p = put_s(p, dice ? " DICE" : "");
        p = put_s(p, " READY");                          /* (0.17: the grid, the remote or PRESETS bring it in) */
        finish(p);
        status_msg(msg_buf);
    }
    ui_dirty = grid_dirty = 1u;
}
static void vg_browse(uint8_t t, int32_t d)             /* the ALG encoder: the next / previous proposal */
{
    uint8_t m = vg_proposals(t), k, cur = vg_prop[t] < SQ_PATTERNS ? vg_prop[t] : tr[t].pattern;
    if (!m) { status_msg("NO PROPOSALS: TAP THE TRACK"); ui_dirty = 1u; return; }
    for (k = 1; k <= SQ_PATTERNS; k++) {
        uint8_t c = (uint8_t)((cur + SQ_PATTERNS + (d > 0 ? k : SQ_PATTERNS - k)) % SQ_PATTERNS);
        if (m & (1u << c)) { vg_prop[t] = c; break; }
    }
    {   /* "T1 KICK P5 (3/7)" */
        uint8_t n = 0u, i = 0u, c;
        char *p = msg_buf;
        for (c = 0; c < SQ_PATTERNS; c++) if (m & (1u << c)) { n++; if (c == vg_prop[t]) i = n; }
        p = put_s(p, "T"); p = put_u(p, (uint32_t)t + 1u); p = put_s(p, " "); p = put_s(p, sq_func_name(vg_role_of(t)));
        p = put_s(p, " P"); p = put_u(p, (uint32_t)vg_prop[t] + 1u); p = put_s(p, " ("); p = put_u(p, i); p = put_s(p, "/"); p = put_u(p, n); p = put_s(p, ")");
        finish(p);
        status_msg(msg_buf);
        ui_dirty = grid_dirty = 1u;
    }
}

/* ---- a LOOP's patterns want the track long (64 steps, 1/16, in key); any other pattern wants it as it was.
 * Returns the pattern to play (a pattern inside a 4-pattern loop: its first one). */
static void vg_tcfg_get(uint32_t t, vg_tcfg_t *o) { const sq_track_cfg_t *c = &project.track[t]; o->length = c->length; o->start = c->start; o->division = c->division; o->flags = c->flags; }
static void vg_tcfg_put(uint32_t t, const vg_tcfg_t *o)
{
    sq_track_cfg_t *c = &project.track[t];
    c->length = o->length; c->start = o->start; c->division = o->division; c->flags = o->flags;
    if (tr[t].step >= c->length) tr[t].step = c->start;
}
static uint8_t vg_in_loop(uint32_t t, uint8_t pat) { return (vg_loop_has[t] && pat >= vg_chain_base[t] && pat < vg_chain_base[t] + vg_chain[t]) ? 1u : 0u; }
static uint8_t vg_loop_sync(uint32_t t, uint8_t pat)
{
    if (vg_in_loop(t, pat)) {
        if (!vg_chain_on[t]) { vg_tcfg_get(t, &vg_pre_cfg[t]); vg_tcfg_put(t, &vg_loop_cfg[t]); vg_chain_on[t] = 1u; if (playing) track_realign(t); }
        return vg_chain_base[t];
    }
    if (vg_chain_on[t]) {                                  /* 0.11: the track's own loop back, in time (the explorer) */
        vg_tcfg_put(t, &vg_pre_cfg[t]); vg_chain_on[t] = 0u;
        if (playing) track_realign(t);
    }
    return pat;
}

/* ---- a track enters, leaves, swaps (at the boundary) */
static void vg_enter(uint8_t t, uint8_t pat)
{
    if (t >= SQ_TRACKS) return;
    if (pat >= SQ_PATTERNS) pat = vg_prop[t] < SQ_PATTERNS ? vg_prop[t] : tr[t].pattern;
    if (pattern_empty(t, pat) && vg_proposals(t)) {      /* an empty slot asked: the first proposal */
        uint8_t m = vg_proposals(t), k;
        for (k = 0; k < SQ_PATTERNS; k++) if (m & (1u << k)) { pat = k; break; }
    }
    pat = vg_loop_sync(t, pat);
    if (vg_pcfg_has[t] & (1u << pat)) {                  /* (its settings come with it, once) */
        beat_cfg_apply(t, pat, &vg_pcfg[t][pat]);
        if (!project.track[t].role && vg_pcfg_role[t][pat] < SQ_ROLES)   /* 0.33: and its role, on a track that had none - a drum's note
                                                                          * says nothing of it any more (every drum starts on C4) */
            project.track[t].role = (uint8_t)(vg_pcfg_role[t][pat] + 1u);
        vg_pcfg_has[t] &= (uint8_t)~(1u << pat);
    }
    {   /* 0.44: a track that was heard already (a SWAP on one that is in, a solo on it or none) changes nothing of who
         * plays: a solo stays. A track that comes in is to be heard: no solo left (as ever) */
        uint8_t heard = (uint8_t)(vg_track_in(t) && track_audible(t));
        if (pat != tr[t].pattern) { tr[t].pattern = pat; tr[t].pending_pattern = SQ_NO_PENDING; }
        if (playing) track_restart(t);
        vg_mute_set(t, 0u);
        pending_mute &= (uint16_t)~(1u << t);
        if (!heard) solo_mask = 0u;
    }
    vg_set_state(t, SQ_TS_IN);
    if (vg_prop[t] == pat) vg_prop[t] = 255u;
    rg_fresh[t] &= (uint8_t)~(1u << pat);                /* 0.44: the garden's child plays: it is of the trail now */
    rg_rest &= (uint16_t)~(1u << t);                     /* 0.45: whoever brought it in, it rests no more */
    rg_rest_pend &= (uint16_t)~(1u << t);
}
static void vg_leave(uint8_t t)
{
    if (t >= SQ_TRACKS) return;
    vg_mute_set(t, 1u);
    pending_mute &= (uint16_t)~(1u << t);
    if (vg_state(t) == SQ_TS_IN) vg_set_state(t, SQ_TS_OUT);
}

/* ---- HALF / DOUBLE: every track's steps twice as long / short for one phrase (eff_div_ticks reads vg_speed, as it
 * reads the FX HALF / DOUBLE; the project's divisions are not touched). Called on a bar line: every track starts
 * its loop there, so the phrase after is on the grid again. */
static void vg_speed_set(int8_t speed)
{
    uint32_t t;
    if (speed == vg_speed) return;
    vg_speed = speed;
    if (playing) for (t = 0; t < SQ_TRACKS; t++) track_restart(t);
}

/* ---- THIN and SWELL */
static void vg_thin(void)
{
    uint32_t k, t;
    for (k = 0; k < 2u; k++) {
        uint8_t best = 255u, in_n = 0u;
        for (t = 0; t < SQ_TRACKS; t++) if (vg_track_in(t)) in_n++;
        if (in_n <= 1u) break;                           /* never the last one */
        for (t = 0; t < SQ_TRACKS; t++)
            if (vg_track_in(t) && (best == 255u || vg_track_energy(t) > vg_track_energy(best))) best = (uint8_t)t;
        if (best == 255u) break;
        vg_leave(best);
    }
}
static void vg_swell(uint8_t regista)                    /* (0.45: the regista's leaves a voice that rests asleep) */
{
    uint32_t k, t;
    for (k = 0; k < 2u; k++) {
        uint8_t best = 255u;
        int32_t bd = 1000;
        for (t = 0; t < SQ_TRACKS; t++) {
            int32_t d;
            if (vg_track_in(t) || vg_state(t) == SQ_TS_EMPTY) continue;
            if (regista && (rg_rest & (1u << t))) continue;
            if (!vg_proposals(t) && pattern_empty(t, tr[t].pattern)) continue;
            d = (int32_t)vg_track_energy(t) - (int32_t)vg_energy_cur;
            if (d < 0) d = -d;
            if (d < bd) { bd = d; best = (uint8_t)t; }
        }
        if (best == 255u) break;
        vg_enter(best, 255u);
    }
}

/* ---- the trail */
static void vg_phrase_now(sq_phrase_t *ph)
{
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++) ph->pattern[t] = tr[t].pattern;
    ph->mute = mute_mask;
    for (t = 0; t < SQ_TRACKS; t++) if (!vg_track_in(t)) ph->mute |= (uint16_t)(1u << t);
    ph->energy = project.viaggio.energy;
    ph->key_root = project.key_root; ph->key_scale = project.key_scale;
    ph->set_genre = vg_set_genre_cur();
    ph->prog = project.gen.harm_prog;
    ph->flags = (uint8_t)((project.gen.harm_on ? SQ_PF_HARM : 0u) | (vg_speed < 0 ? SQ_PF_HALF : vg_speed > 0 ? SQ_PF_DOUBLE : 0u) | SQ_PF_BARS_FLAG(vg_bars()));
    ph->bpm = project.bpm;
    memset(ph->vig, 0, sizeof ph->vig);                  /* 0.45: where the phrase took every track's vigour */
    for (t = 0; t < SQ_TRACKS; t++) sq_vig_put(ph->vig, t, vg_vig_to[t]);
}
static uint16_t vg_sounding(void)
{
    uint16_t m = 0u, keep = vg_mutes_to_keep();
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++) if (!(keep & (1u << t)) && track_has_notes(t)) m |= (uint16_t)(1u << t);
    return m;
}
static void vg_set_genre_apply(uint8_t g);
static void vg_phrase_restore(const sq_phrase_t *ph)      /* BACK: the phrase as it was (the tempo stays yours) */
{
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++) {
        uint8_t p = vg_loop_sync(t, ph->pattern[t] < SQ_PATTERNS ? ph->pattern[t] : 0u);
        if (p != tr[t].pattern) { tr[t].pattern = p; tr[t].pending_pattern = SQ_NO_PENDING; if (playing) track_restart(t); }
        if (!track_has_notes(t)) { vg_mute_set(t, 0u); vg_set_state(t, SQ_TS_EMPTY); }   /* (nothing to mute) */
        else if (ph->mute & (1u << t)) { vg_mute_set(t, 1u); if (vg_state(t) == SQ_TS_IN) vg_set_state(t, SQ_TS_OUT); }
        else { vg_mute_set(t, 0u); vg_set_state(t, SQ_TS_IN); }
    }
    pending_mute = 0u; solo_mask = 0u;
    project.key_root = ph->key_root > 11u ? 0u : ph->key_root;
    project.key_scale = ph->key_scale < SQ_SCALES ? ph->key_scale : SQ_SC_CHROMATIC;
    key_sync_slot();
    if (ph->set_genre != vg_set_genre_cur()) vg_set_genre_apply(ph->set_genre);
    project.gen.harm_prog = ph->prog < SQ_PROGS_ALL ? ph->prog : 0u;
    project.gen.harm_on = (ph->flags & SQ_PF_HARM) ? 1u : 0u;
    project.viaggio.energy = ph->energy > 100u ? 100u : ph->energy;
    vg_energy_from = project.viaggio.energy;
    for (t = 0; t < SQ_TRACKS; t++) vg_vig_now(t, sq_vig_get(ph->vig, t));   /* 0.45: every track's vigour as that phrase left it */
    vg_vig_was = vg_sounding();                          /* (... the ones it brings back too: not "at full voice") */
    vg_vig_held = 1u;                                    /* (... and held for the phrase that plays again) */
    vg_energy_apply(project.viaggio.energy);
}

/* ---- the genre, the seed */
static void gen_genre_changed(uint8_t g, uint8_t act);       /* sagga_gen.c: the one genre of the machine */
static void vg_set_genre_apply(uint8_t g)
{
    if (g >= SQ_SET_GENRES) return;
    gen_genre_changed(g, 1u);                                 /* (sets gen.genre and viaggio.set_genre, reloads what follows the genre; the harmony follows unless locked) */
    vg_msg2("GENRE ", vg_genre()->name);
}
static void vg_seed(void)                                   /* SEL + PLAY, stopped: the dice on genre, key and tempo */
{
    uint16_t lo, hi;
    uint8_t g = (uint8_t)grand(SQ_SET_GENRES);
    char *p = msg_buf;
    if (playing) { status_msg("THE SEED IS THROWN IN THE SILENCE: STOP FIRST"); ui_dirty = 1u; return; }
    vg_set_genre_apply(g);
    project.key_root = (uint8_t)grand(12u);
    project.key_scale = sq_genre_scale(vg_lib_genre(), (uint8_t)grand(3u));
    if (project.key_scale == SQ_SC_CHROMATIC) project.key_scale = SQ_SC_MINOR;
    key_sync_slot();
    sq_genre_bpm(vg_lib_genre(), &lo, &hi);
    if (project.clock_mode == SQ_CLOCK_MASTER) { project.bpm = (uint16_t)(lo + grand((uint32_t)(hi - lo + 1u))); knob_live = 0u; knob_ref = fm1_knob; }
    p = put_s(p, "SEED: "); p = put_s(p, vg_genre()->name); p = put_s(p, " "); p = put_s(p, sq_root_name(project.key_root));
    p = put_s(p, " "); p = put_s(p, sq_scale_name(project.key_scale)); p = put_s(p, " "); p = put_u(p, project.bpm); finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}

/* ---- LOOP: a track records the next phrase with the hands */
static void vg_loop_begin(uint8_t t)
{
    uint8_t pat, k;
    vg_tcfg_t cfg;
    if (vg_chain_on[t]) vg_loop_sync(t, 255u);               /* an older loop of this track: its settings go back first */
    vg_loop_has[t] = 0u;
    vg_pre_pattern[t] = tr[t].pattern;
    pat = vg_free_pattern(t);
    if (!vg_rec_short && vg_bars() >= 8u) {                /* the whole phrase: four patterns in a chain (16 bars) */
        uint8_t base = 255u;
        for (k = 0; k + 4u <= SQ_PATTERNS; k++) {
            uint8_t j, ok = 1u;
            for (j = 0; j < 4u; j++) if ((uint8_t)(k + j) == tr[t].pattern || !pattern_empty(t, (uint8_t)(k + j))
                                         || (wr_silent(t) && (uint8_t)(k + j) == pat_w(t))) ok = 0u;   /* (0.36: nor the one written) */
            if (ok) { base = k; break; }
        }
        if (base == 255u) base = tr[t].pattern < 4u ? 4u : 0u;   /* none free: the half the playing pattern is not in */
        for (k = 0; k < 4u; k++) { sq_row_clear(project.step[t][base + k]); vg_pcfg_has[t] &= (uint8_t)~(1u << (base + k)); }
        vg_chain[t] = 4u; vg_chain_base[t] = base;
        pat = base;
    } else { vg_chain[t] = 1u; vg_chain_base[t] = pat; sq_row_clear(project.step[t][pat]); vg_pcfg_has[t] &= (uint8_t)~(1u << pat); }
    vg_loop_has[t] = 1u;
    vg_tcfg_get(t, &cfg);                                  /* what the loop wants: 64 steps of 1/16 (4 bars), in key */
    cfg.length = 64u; cfg.start = 0u; cfg.division = SQ_DIV_1_16;
    if (!track_drum(t)) cfg.flags |= SQ_TF_SCALE;
    vg_loop_cfg[t] = cfg;
    pat = vg_loop_sync(t, pat);
    tr[t].pattern = pat; tr[t].pending_pattern = SQ_NO_PENDING;
    if (playing) track_restart(t);
    vg_mute_set(t, 0u);
    vg_set_state(t, SQ_TS_IN);
    vg_rec_t = t;
    record_arm = 1u;
    select_track(t);
    vg_msg_t("LOOP: PLAY ", t, " NOW");
}
static void vg_loop_close(void)
{
    uint8_t t = vg_rec_t;
    if (t >= SQ_TRACKS) return;
    record_arm = 0u;
    vg_rec_t = 255u;
    {   /* nothing played into the loop's patterns: the loop is forgotten, the track goes back to what it was */
        uint8_t k, any = 0u;
        for (k = 0; k < vg_chain[t]; k++) if (!pattern_empty(t, (uint8_t)(vg_chain_base[t] + k))) any = 1u;
        if (!any) {
            uint8_t pat = vg_pre_pattern[t];
            vg_loop_has[t] = 0u;
            vg_loop_sync(t, pat);
            if (pat != tr[t].pattern) { tr[t].pattern = pat; tr[t].pending_pattern = SQ_NO_PENDING; if (playing) track_restart(t); }
            if (!track_has_notes(t)) vg_set_state(t, SQ_TS_EMPTY);
            else if (pattern_empty(t, pat)) vg_set_state(t, SQ_TS_PROPOSED);
            vg_msg_t("LOOP: NOTHING PLAYED ON ", t, "");
            return;
        }
    }
    activate_row(t, project.step[t][tr[t].pattern]);
    vg_set_state(t, SQ_TS_IN);
    vg_msg_t("LOOP CLOSED: ", t, " LOOPS");
}
static void vg_chain_tick(void)                             /* every 4 bars a chained track moves to its next pattern */
{
    uint32_t t;
    for (t = 0; t < SQ_TRACKS; t++)                        /* a hand (PERF, the grid) took the track off its loop: let it go */
        if (vg_chain_on[t] && !vg_in_loop(t, tr[t].pattern)) vg_loop_sync(t, tr[t].pattern);
    if (vg_bar % 4u) return;
    for (t = 0; t < SQ_TRACKS; t++) {
        uint8_t p;
        if (!vg_chain_on[t] || vg_chain[t] <= 1u) continue;
        p = (uint8_t)(vg_chain_base[t] + ((vg_bar / 4u) % vg_chain[t]));
        if (p >= SQ_PATTERNS || p == tr[t].pattern) continue;
        tr[t].pattern = p; tr[t].pending_pattern = SQ_NO_PENDING;
        if (playing) track_restart(t);
    }
}

/* ---- the boundary: the queue runs */
static uint8_t vg_silence_guard(uint16_t was_in)
{
    uint32_t t;
    uint8_t best = 255u;
    for (t = 0; t < SQ_TRACKS; t++) if (vg_track_in(t)) return 0u;
    for (t = 0; t < SQ_TRACKS; t++)
        if ((was_in & (1u << t)) && (best == 255u || vg_track_energy(t) > vg_track_energy(best))) best = (uint8_t)t;
    if (best == 255u) return 0u;
    vg_enter(best, tr[best].pattern);
    vg_msg_t("NO SILENCE BY MISTAKE: ", best, " STAYS");
    return 1u;
}

/* 0.24 LONGER / SHORTER (SEL + DOUBLE / SEL + HALF on the MOVES, SHIFT + the pad on the grid): the LENGTH of every
 * track at once, twice or half - not the speed. Longer: each pattern goes round again in what its track has more
 * (track_fit: its copies - or what was written there, or what a SHORTER had left waiting). Shorter: the tracks play
 * their first half, the rest waits after the loop and comes back with LONGER. A track that cannot (twice would pass
 * 64 steps; an odd number of steps has no half) stays as it is, with its own loop; a TAPE track has no steps; a track
 * in a LOOP of the journey has that loop's length. Every track lands where the clock says (length_apply). */
static void vg_lengths(int32_t dir)
{
    uint32_t t, n = 0u, stay = 0u;
    char *p = msg_buf;
    for (t = 0; t < SQ_TRACKS; t++) {
        const sq_track_cfg_t *c = &project.track[t];
        uint32_t span = c->length > c->start ? (uint32_t)c->length - c->start : 1u, want;
        if (track_tape(t) || vg_chain_on[t]) continue;
        if (dir > 0) want = c->start + 2u * span;
        else want = (span & 1u) ? 0u : c->start + span / 2u;
        if (!want || want > SQ_STEPS) { stay++; continue; }
        len_pend[t] = 0u;
        length_apply((uint8_t)t, (uint8_t)want);
        n++;
    }
    p = put_s(p, dir > 0 ? "LONGER: " : "SHORTER: "); p = put_u(p, n); p = put_s(p, dir > 0 ? " TRACKS TWICE AS LONG" : " TRACKS HALF AS LONG");
    if (stay) { p = put_s(p, ", "); p = put_u(p, stay); p = put_s(p, " STAY"); }
    finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}

static uint8_t vg_drop_ran;                             /* 0.47.1: a DROP has run in the phrase that plays: STATO says it */
static void vg_run_queue(uint8_t boundary)              /* boundary 0: NOW, or stopped: the phrase playing is not in the trail yet */
{
    uint32_t i, t;
    uint16_t was_in = 0u;
    uint8_t had_break = vg_break_left ? 1u : 0u, had_moves = vg_q.n ? 1u : 0u;
    uint8_t went_back = 0u;                                  /* 0.46.1: a BACK of this queue has brought a phrase back */
    uint8_t hand_drop = 0u;                                  /* 0.47.1: the player's own DROP is in this queue (the regista's has B 1) */
    vg_states_from_project();                                /* 0.17: the states as the hands left them (PERF, scenes, patterns) */
    for (t = 0; t < SQ_TRACKS; t++) if (vg_track_in(t)) was_in |= (uint16_t)(1u << t);
    for (i = 0; i < vg_q.n; i++) if (vg_q.m[i].kind == SQ_MV_DROP && !vg_q.m[i].b) hand_drop = 1u;
    for (i = 0; i < vg_q.n; i++) {
        const sq_move_t *m = &vg_q.m[i];
        switch (m->kind) {
        case SQ_MV_IN: case SQ_MV_SWAP:
            if (m->kind == SQ_MV_SWAP && !(vg_track_in(m->a) || vg_state(m->a) == SQ_TS_OUT)) break;
            /* 0.46.1: THE WAY BACK IS THE PLAYER'S. A BACK before it in this queue has brought a phrase back: the
             * Pi's own move for the track (the garden's next pattern, queued in the phrase's last bar) is not run on
             * top of it - the phrase comes back as it was heard, and the Pi, whose pattern did not come in, asks again
             * at the next boundary. (One before the BACK in the queue has run and is undone by it; the same move
             * asked again by hand is the hand's - vg_queue - and runs.) Until 0.46.0 the garden's pattern took the
             * place of the one called back, on that track */
            if (went_back && m->a < SQ_TRACKS && rg_qpat[m->a] && m->b == (uint8_t)(rg_qpat[m->a] - 1u)) break;
            if (m->kind == SQ_MV_IN && m->a < SQ_TRACKS && (rg_sez_in & (1u << m->a))) {
                /* 0.46.1: a SEZIONE's IN - the track comes back in as it is now: with the pattern a BACK or a
                 * scene before it in the queue gave it, not the one it had when the section was asked for */
                rg_sez_in &= (uint16_t)~(1u << m->a);
                vg_enter(m->a, tr[m->a].pattern);
                break;
            }
            if (solo_mask && m->a < SQ_TRACKS && rg_qpat[m->a] && m->b == (uint8_t)(rg_qpat[m->a] - 1u)) {
                /* 0.45: the Pi's own, while a solo is on - the solo is the player's and nothing of the regista's ends it
                 * (as ever, a track that comes in by hand does). A track that is in changes its pattern under the solo; one
                 * that is not is not brought in now: the Pi asks again (a voice that rests rests on while it is kept) */
                if (vg_track_in(m->a)) { uint16_t solo = solo_mask; vg_enter(m->a, m->b); solo_mask = solo; }
                else vg_msg_t("", m->a, " WAITS: A SOLO IS ON");
                break;
            }
            vg_enter(m->a, m->b);
            break;
        case SQ_MV_OUT:
            if ((went_back || hand_drop) && m->a < SQ_TRACKS && (rg_rest_pend & (1u << m->a))) {   /* 0.46.1: (... nor the rest the Pi
                                                                                   * asked for that track: the voice lives on - the Pi sees it.
                                                                                   * 0.47.1: nor into the player's own DROP) */
                rg_rest_pend &= (uint16_t)~(1u << m->a);
                break;
            }
            vg_leave(m->a);
            if (m->a < SQ_TRACKS && (rg_rest_pend & (1u << m->a))) {   /* 0.45: a RIPOSO's: it rests from here (a DROP after it in this
                                                                        * same queue finds it resting) */
                rg_rest_pend &= (uint16_t)~(1u << m->a);
                if (vg_state(m->a) == SQ_TS_OUT) rg_rest |= (uint16_t)(1u << m->a);
            }
            break;
        case SQ_MV_BREAK: {
            uint8_t bars = m->b ? m->b : 1u;
            if (!vg_break_left) vg_break_keep = mute_mask;   /* (a break in a break: the first one's mutes come back) */
            for (t = 0; t < SQ_TRACKS; t++) if (t != m->a) mute_mask |= (uint16_t)(1u << t);
            if (bars > vg_break_left) vg_break_left = bars;
            break;
        }
        case SQ_MV_DROP: {                               /* 0.37: the tracks taken out come back (not the proposals), energy 85 at once */
            uint32_t back = 0u;
            for (t = 0; t < SQ_TRACKS; t++) if (vg_state(t) == SQ_TS_OUT) {
                if (m->b && (rg_rest & (1u << t))) continue;     /* 0.45: the regista's DROP (B 1) - a voice that rests sleeps on;
                                                                  * the hands' DROP wakes every one */
                vg_enter((uint8_t)t, 255u); back++;
            }
            rg_dropped();
            vg_drop_ran = 1u;
            if (!m->b) for (t = 0; t < SQ_TRACKS; t++) vg_vig_hand(t);   /* 0.47.1: into the player's DROP everybody whole */
            if (m->b && rg_energy_own == 255u) rg_energy_own = project.viaggio.energy;   /* 0.46.1: (the regista's DROP sets the energy:
                                                                                            * the player's is kept - rg_mossa_in, ENERGIA) */
            if (project.viaggio.energy < 85u) project.viaggio.energy = 85u;
            vg_energy_from = project.viaggio.energy;
            { char *p = msg_buf; p = put_s(p, "DROP: "); p = put_u(p, back); p = put_s(p, back == 1u ? " TRACK BACK, ENERGY " : " TRACKS BACK, ENERGY ");
              p = put_u(p, project.viaggio.energy); finish(p); status_msg(msg_buf); }
            break;
        }
        case SQ_MV_HALF: vg_speed_set(-1); break;
        case SQ_MV_DOUBLE: vg_speed_set(1); break;
        case SQ_MV_LONGER: vg_lengths(1); break;         /* 0.24 */
        case SQ_MV_SHORTER: vg_lengths(-1); break;
        case SQ_MV_TRANSPOSE: ktrans_apply((int32_t)m->a - SQ_KTRANS_MAX); break;
        case SQ_MV_PROG:                                 /* (0.17: the HARMONY stays as the hands left it: queued only when it was on) */
            project.gen.harm_prog = m->a < SQ_PROGS_ALL ? m->a : 0u;
            break;
        case SQ_MV_GENRE: vg_set_genre_apply(m->a); break;
        case SQ_MV_THIN: vg_thin(); break;
        case SQ_MV_SWELL: vg_swell(m->b); break;
        case SQ_MV_LOOP: vg_rec_arm = m->a; vg_rec_short = m->b; break;
        case SQ_MV_KEY:
            if (m->a < 12u) project.key_root = m->a;
            if (m->b < SQ_SCALES) project.key_scale = m->b;
            key_sync_slot();
            break;
        case SQ_MV_ENERGY: project.viaggio.energy = m->a > 100u ? 100u : m->a; break;
        case SQ_MV_BACK: {                               /* the phrase n before the one playing: it plays again, and the
                                                          * dead ends after it are forgotten. At a boundary the phrase that
                                                          * ended is index 0 of the trail; before one it is not there yet */
            uint32_t n = (m->a ? m->a : 1u) - ((boundary || vg_ended) ? 0u : 1u);   /* (0.46.3: stopped on a phrase's line: as at one) */
            const sq_phrase_t *ph = sq_trail_get(&vg_trail, vg_ring, n);
            if (ph) { sq_phrase_t keep = *ph; sq_trail_drop(&vg_trail, n); vg_phrase_restore(&keep); went_back = 1u; }
            vg_ended = 0u;                                 /* (what stands now is the phrase called back, or what the hands made) */
            break;
        }
        default: break;
        }
    }
    {   /* 0.10: a run before the boundary (QUANTISE BAR / BEAT, NOW) leaves the moves of the phrase itself waiting: a RISER */
        sq_move_t keep[SQ_MOVES];
        uint8_t nk = 0u;
        if (!boundary) for (i = 0; i < vg_q.n; i++) if (vg_q.m[i].kind == SQ_MV_RISER) keep[nk++] = vg_q.m[i];
        sq_queue_clear(&vg_q);
        for (i = 0; i < nk; i++) sq_queue_push(&vg_q, keep[i].kind, keep[i].a, keep[i].b);
    }
    if (had_moves && !had_break && !vg_break_left) vg_silence_guard(was_in);   /* (0.17: only a silence the moves made: the hands may want one) */
    vg_exit = 0u;
    vg_fill = 0u; if (boundary) vg_riser = 0u;
}

/* the moves that act before the boundary: the last bar (FILL, the exits), the last four (RISER) */
static void vg_prepare_last_bars(void)
{
    uint32_t i, t;
    uint8_t last = (uint8_t)(vg_bars() - 1u);
    if (vg_bar == last) {
        for (i = 0; i < vg_q.n; i++) {
            const sq_move_t *m = &vg_q.m[i];
            if (m->kind == SQ_MV_FILL || m->kind == SQ_MV_DROP) vg_fill = 1u;
            if (m->kind == SQ_MV_OUT && m->a < SQ_TRACKS) vg_exit |= (uint16_t)(1u << m->a);
            if (m->kind == SQ_MV_THIN) {                   /* the two that will go: they fade too */
                uint8_t k, in_n = 0u, gone = 0u;
                for (t = 0; t < SQ_TRACKS; t++) if (vg_track_in(t)) in_n++;
                for (k = 0; k < 2u && (uint32_t)in_n > (uint32_t)gone + 1u; k++) {
                    uint8_t best = 255u;
                    for (t = 0; t < SQ_TRACKS; t++)
                        if (vg_track_in(t) && !(vg_exit & (1u << t)) && (best == 255u || vg_track_energy(t) > vg_track_energy(best))) best = (uint8_t)t;
                    if (best == 255u) break;
                    vg_exit |= (uint16_t)(1u << best); gone++;
                }
            }
        }
        if (vg_break_left) vg_exit = 0u;                   /* in a BREAK the exits are not soft */
    }
    if (vg_bar + vg_riser_bars() >= vg_bars() && !vg_riser)    /* (0.37: a phrase of 4 too) */
        for (i = 0; i < vg_q.n; i++) if (vg_q.m[i].kind == SQ_MV_RISER && !vg_riser) {
            vg_riser = 1u; vg_roll_t = vg_roll_pick();
            if (vg_roll_t < SQ_TRACKS) vg_msg_t("RISER: ", vg_roll_t, " ROLLS, ENERGY UP");   /* 0.37: what it does, said */
            else status_msg("RISER: ENERGY UP (NO SNARE IN TO ROLL)");
        }
}

/* 0.46.3: THE PHRASE THAT ENDED AT THE STOP IS IN THE TRAIL. STOP AT THE END OF THE BAR - the hand's (FX + black 10,
 * the grid, the tablet) and the pilot's at the end of its OUTRO - stops the transport ON the bar line, before the line's
 * own work (dinghy.c: seq_clock_tick). When that line is a phrase's boundary, the phrase that had just been heard whole
 * was never pushed onto the trail: SAVE + white 16 after a pilot's OUTRO saved the piece WITHOUT ITS LAST PHRASE (the
 * song ended on the phrase before the OUTRO), and the journey's memory did not know that phrase's patterns had been
 * heard. It is pushed here, as the boundary pushes it - as it was heard: before the stop applies what was queued.
 * Nothing else of the boundary happens: the queue stays as it is, for the next PLAY. A stop inside a phrase is as it
 * was: that phrase was not heard whole, and is not in the trail.
 * vg_ended: while it stands stopped there the trail's head is the phrase that ended, and everything else is as it was
 * before 0.46.3 - a BACK run while stopped (NOW) counts from it as a boundary does (BACK 1: the phrase before it,
 * and it is forgotten: what it did when that phrase was not in the trail); there is one phrase less to go back to
 * (vg_back_max: the grid's trail, THE TRAIL IS EMPTY); a CONTINUE, whose first tick is this line again, does not push
 * it twice (vg_bar_tick). PLAY begins a phrase that is not in the trail: the flag is gone. */
static void vg_stop_line(void)
{
    sq_phrase_t ph;
    if (!vg_on() || (uint8_t)(vg_bar + 1u) < vg_bars()) return;      /* (not a phrase's line) */
    if (vg_break_left == 1u) vg_break_end();               /* (a BREAK that ends on this line: over before the push, as at the boundary) */
    vg_states_from_project();                              /* (the phrase as it was heard) */
    vg_phrase_now(&ph);
    sq_trail_push(&vg_trail, vg_ring, &ph);
    project.viaggio.phrase_count = (uint8_t)((project.viaggio.phrase_count + 1u) % SQ_TRAIL);
    vg_ended = 1u;
}

/* ---- every bar line (dinghy.c: seq_clock_tick), before the tracks move */
static void vg_bar_tick(void)
{
    uint8_t bars = vg_bars(), phrase_new = 0u;
    uint8_t ended = vg_ended;                              /* 0.46.3: a CONTINUE after a stop on a phrase's line: this line again */
    if (!vg_on()) return;
    vg_ended = 0u;
    if (vg_break_left && --vg_break_left == 0u) { vg_break_left = 1u; vg_break_end(); }
    vg_bar++;
    if (vg_bar >= bars || vg_now || (project.viaggio.quant != SQ_VQ_PHRASE && vg_q.n)) {   /* 0.10: QUANTISE BAR / BEAT: every bar too */
        uint8_t boundary = vg_bar >= bars ? 1u : 0u;
        vg_now = 0u;
        if (boundary) {
            if (!ended) {                                  /* (0.46.3: the phrase a stop on this line ended is in the trail already) */
                sq_phrase_t ph;
                vg_states_from_project();                  /* 0.17: the phrase as it was heard */
                vg_phrase_now(&ph);
                sq_trail_push(&vg_trail, vg_ring, &ph);
                project.viaggio.phrase_count = (uint8_t)((project.viaggio.phrase_count + 1u) % SQ_TRAIL);
            }
            if (vg_rec_t < SQ_TRACKS) vg_loop_close();
            if (vg_speed) vg_speed_set(0);                 /* HALF / DOUBLE last one phrase */
            vg_energy_from = vg_riser ? project.viaggio.energy : vg_energy_cur;   /* (a riser's peak is not where the next phrase starts) */
        }
        if (boundary) vg_drop_ran = 0u;                    /* (0.47.1: of the phrase that ended) */
        vg_run_queue(boundary);
        if (boundary) {
            rg_rest_boundary();                            /* 0.45: (a rest nobody kept is over) */
            vg_bar = 0u; phrase_new = 1u;
            if (vg_rec_arm < SQ_TRACKS) { vg_loop_begin(vg_rec_arm); vg_rec_arm = 255u; }
            if (project.viaggio.energy == 100u && vg_energy_from == 100u) vg_energy_apply(100u);
        }
    }
    {   /* 0.45: the vigour. A track that was not to be heard and is now (the queue, a hand since the last bar line) comes in
         * at full voice - or where the regista's order for it says, taken with it. At a boundary every order is taken:
         * the phrase that begins glides each track from where it is (or where the order starts it) to where it says -
         * and a track with no order goes back to its full voice by the end of the phrase: a vigour lasts as long as the
         * regista goes on ordering it (a Pi that goes away, a garden switched off leave nobody small) */
        uint16_t now = vg_sounding(), came = (uint16_t)(now & (uint16_t)~vg_vig_was);
        uint32_t t;
        for (t = 0; t < SQ_TRACKS; t++) {
            if (phrase_new) {
                vg_vig_from[t] = vg_vig_cur[t] = vg_vig_to[t];                    /* (the phrase that ended got there) */
                if (!vg_vig_next[t] && !vg_vig_held) vg_vig_to[t] = 0;
            }
            if (came & (1u << t)) { uint8_t o = vg_vig_next[t]; vg_vig_now(t, 0); vg_vig_next[t] = o; }
            if (vg_vig_next[t] && (phrase_new || (came & (1u << t)))) vg_vig_take(t, (uint8_t)(vg_vig_next[t] - 1u));
            vg_vig_cur[t] = sq_vig_glide(vg_vig_from[t], vg_vig_to[t], vg_bar, bars);
        }
        vg_vig_was = now;
        vg_vig_held = 0u;
    }
    vg_prepare_last_bars();
    vg_chain_tick();
    {   /* the energy of this bar: the glide, or the riser */
        uint8_t e = sq_energy_glide(vg_energy_from, project.viaggio.energy, vg_bar, bars);
        if (vg_riser) e = sq_energy_riser(e, vg_bar, bars);
        vg_energy_apply(e);
    }
    ui_dirty = grid_dirty = 1u;
}

/* 0.10 QUANTISE BEAT: every beat that is not a bar line (dinghy.c: seq_clock_tick) the queue runs */
static void vg_beat_tick(void)
{
    if (!vg_on() || project.viaggio.quant != SQ_VQ_BEAT || !vg_q.n) return;
    vg_run_queue(0u);
    ui_dirty = grid_dirty = 1u;
}
static const char *const VG_QN[SQ_VQS] = {"AT THE PHRASE BOUNDARY", "AT EVERY BAR", "AT EVERY BEAT"};
static void vg_quant_turn(int32_t d)
{
    project.viaggio.quant = change_u8(project.viaggio.quant, d, 0u, SQ_VQS - 1u);
    vg_msg2("MOVES ", VG_QN[project.viaggio.quant]);
}
static void vg_quant_set(uint8_t q)                     /* 0.32: the grid's MOVES row 6, pads 9-11 */
{
    project.viaggio.quant = q < SQ_VQS ? q : 0u;
    vg_msg2("MOVES ", VG_QN[project.viaggio.quant]);
    ui_dirty = grid_dirty = 1u;
}
static void vg_bars_set(uint8_t b)                      /* 0.32: the grid's MOVES row 4, pads 12-14: a phrase of 4, 8, 16 bars */
{
    project.viaggio.phrase_bars = b;
    if (vg_bar >= b) vg_bar = (uint8_t)(b - 1u);
    status_num("PHRASE: BARS ", b);
    ui_dirty = grid_dirty = 1u;
}

/* the transport starts: the phrase starts with it */
static void vg_transport_start(void)
{
    vg_bar = 0u; vg_now = 0u;
    vg_ended = 0u;                                         /* (0.46.3: a phrase begins: it is not in the trail yet) */
    vg_fill = 0u; vg_exit = 0u; vg_riser = 0u;
    vg_break_end();
    vg_speed = 0;
    vg_energy_from = project.viaggio.energy;
    {   /* 0.45: the vigour as it stands, steady (what was to be heard at the stop comes in as it is) */
        uint32_t t;
        for (t = 0; t < SQ_TRACKS; t++) { if (vg_vig_next[t]) vg_vig_take(t, (uint8_t)(vg_vig_next[t] - 1u)); vg_vig_from[t] = vg_vig_cur[t] = vg_vig_to[t]; }
        vg_vig_was = vg_sounding();
    }
    vg_energy_apply(project.viaggio.energy);
    if (vg_rec_arm < SQ_TRACKS && vg_on()) { vg_loop_begin(vg_rec_arm); vg_rec_arm = 255u; }
}
static void vg_transport_stop(void)
{
    if (vg_rec_t < SQ_TRACKS) vg_loop_close();
    vg_break_end();
    vg_speed = 0;
    vg_exit = 0u; vg_fill = 0u; vg_riser = 0u;
    vg_drop_ran = 0u;                                      /* (0.47.1: a DROP made while it is stopped is of the phrase PLAY begins) */
}

/* 0.17 the MOVES: PERF's third page (SEL + GLO; the profile STAGE starts there). The journey itself always runs. */
static uint8_t vg_mosse_shown(void) { return (perf_mode || (in_held() & (1u << BTN_GLO))) && perf_page == 2u ? 1u : 0u; }
static void vg_mosse_open(void)
{
    win_close();
    perf_mode = 1u; perf_page = 2u;
    status_msg("MOVES: BLACK KEYS AT THE PHRASE, WHITE = MUTES");   /* (0.47: the page is called MOVES - "MOSSE: BLACK = MOVES AT THE PHRASE, WHITE = MUTES" until 0.46) */
    ui_dirty = grid_dirty = 1u;
}

/* a project loaded or new: nothing is queued, the trail starts again */
static void vg_reset(void)
{
    uint32_t t;
    sq_queue_clear(&vg_q);
    sq_trail_init(&vg_trail);
    vg_bar = 0u; vg_now = 0u; vg_riser = 0u; vg_fill = 0u; vg_ended = 0u;
    vg_break_left = 0u; vg_speed = 0; vg_rec_t = 255u; vg_rec_arm = 255u; vg_exit = 0u;
    record_arm = 0u;
    for (t = 0; t < SQ_TRACKS; t++) { vg_prop[t] = 255u; vg_pcfg_has[t] = 0u; vg_loop_has[t] = 0u; vg_chain_on[t] = 0u; vg_chain[t] = 1u; vg_chain_base[t] = 0u; vg_tira_n[t] = 0u; }
    project.viaggio.set_genre = vg_set_genre_cur();
    project.viaggio.on = 1u;                                  /* 0.17: always */
    vg_states_from_project();
    vg_energy_from = project.viaggio.energy;
    for (t = 0; t < SQ_TRACKS; t++) vg_vig_now(t, 0);          /* 0.45: nobody's vigour */
    vg_vig_was = vg_sounding();
    vg_energy_apply(project.viaggio.energy);
    rg_project_new();                                         /* 0.44: the regista is told (TRACCE's GEN); nothing is the garden's */
}

/* ---- SAVE THE SET: the phrases that lasted longest become scenes, in a row, as the song */
static void vg_save_journey(void)
{
    uint8_t sel[SQ_SCENES], bars[SQ_SCENES], n, k;
    char *p = msg_buf;
    n = (uint8_t)sq_trail_scenes(&vg_trail, vg_ring, vg_bars(), SQ_SCENES, sel, bars);
    if (!n) { status_msg("NOTHING IN THE HISTORY YET"); ui_dirty = 1u; return; }
    for (k = 0; k < n; k++) {
        const sq_phrase_t *ph = sq_trail_get(&vg_trail, vg_ring, vg_trail.n - 1u - sel[k]);
        sq_scene_t *sc = &project.scene[k];
        uint32_t t, l;
        if (!ph) continue;
        sc->mute_mask = ph->mute;
        for (t = 0; t < SQ_TRACKS; t++) {
            sc->pattern[t] = ph->pattern[t] < SQ_PATTERNS ? ph->pattern[t] : 0u;
            for (l = 0; l < SQ_LANES; l++) sc->lane[t][l] = project.track[t].lane_base[l];
        }
        project.song.e[k].scene = k;
        project.song.e[k].bars = bars[k];
    }
    project.song.len = n;
    project.song.loop = 0u;
    p = put_s(p, "SET SAVED: "); p = put_u(p, n); p = put_s(p, " SCENES AND THE SONG (NOW SAVE THE PROJECT)");   /* (0.30: was JOURNEY) */
    finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}

/* ---- the panel in VIAGGIO mode: the white keys are the tracks, the black keys the moves */
static const uint8_t VG_BLACK_MOVE[11] = {SQ_MV_FILL, SQ_MV_BREAK, SQ_MV_RISER, SQ_MV_DROP, SQ_MV_HALF, SQ_MV_DOUBLE,
                                          SQ_MV_THIN, SQ_MV_SWELL, SQ_MV_SWAP, SQ_MV_LOOP, 0u /* NOW */};
static void vg_now_tap(void)                              /* NOW: the queue at the next bar (stopped: at once) */
{
    if (!vg_q.n) { status_msg("QUEUE EMPTY: NOTHING TO DO NOW"); ui_dirty = 1u; return; }
    if (!playing) { vg_run_queue(0u); vg_energy_from = project.viaggio.energy; vg_energy_apply(project.viaggio.energy); status_msg("NOW: DONE"); }
    else { vg_now = 1u; status_msg("NOW: AT THE NEXT BAR"); }
    ui_dirty = grid_dirty = 1u;
}
static void vg_track_tap(uint8_t t)
{
    if (t >= SQ_TRACKS) return;
    select_track(t);
    switch (vg_state(t)) {
    case SQ_TS_EMPTY: vg_tira(t, 0u); break;
    case SQ_TS_PROPOSED:                                 /* 0.10: a tap selects it and says what it has; the hold throws the dice */
        if (vg_proposals(t)) vg_browse(t, 0); else vg_tira(t, 0u);
        break;
    default:                                             /* IN or OUT: the track and its proposals */
        if (!vg_proposals(t)) vg_msg_t("", t, vg_track_in(t) ? " IN" : " OUT");
        else vg_msg_t("", t, vg_track_in(t) ? " IN, WITH PROPOSALS" : " OUT, WITH PROPOSALS");
        break;
    }
}
static void vg_track_queue(uint8_t t)                     /* SEL + a white key: in or out at the boundary */
{
    if (t >= SQ_TRACKS) return;
    if (vg_track_in(t)) { if (!vg_queue(SQ_MV_OUT, t, 0u)) vg_msg_t("QUEUED: ", t, " OUT"); }
    else if (vg_state(t) == SQ_TS_EMPTY) { vg_tira(t, 0u); if (!vg_queue(SQ_MV_IN, t, 255u)) vg_msg_t("QUEUED: ", t, " IN"); }
    else if (!vg_queue(SQ_MV_IN, t, vg_prop[t])) vg_msg_t("QUEUED: ", t, " IN");
}
static void vg_black(uint8_t bi, uint8_t sel_held)
{
    uint8_t kind;
    if (bi >= 11u) return;
    kind = VG_BLACK_MOVE[bi];
    if (!kind) { vg_now_tap(); return; }
    switch (kind) {
    case SQ_MV_BREAK: if (!vg_queue(kind, sel_held ? 255u : selected_track, sel_held ? 2u : 1u)) vg_msg2("QUEUED: BREAK ", sel_held ? "ALL, 2 BARS" : "1 BAR, THIS TRACK STAYS"); break;
    case SQ_MV_SWAP:
        if (vg_prop[selected_track] >= SQ_PATTERNS) { vg_msg_t("NO PROPOSAL ON ", selected_track, ": TAP IT FIRST"); break; }
        if (!vg_queue(kind, selected_track, vg_prop[selected_track])) vg_msg_t("QUEUED: SWAP ", selected_track, "");
        break;
    case SQ_MV_LOOP: if (!vg_queue(kind, selected_track, sel_held)) vg_msg_t("QUEUED: LOOP ", selected_track, sel_held ? " 4 BARS" : ""); break;
    case SQ_MV_HALF: case SQ_MV_DOUBLE:                  /* 0.24: with SEL not the speed: the LENGTH of every track (SHORTER / LONGER) */
        if (sel_held) kind = kind == SQ_MV_HALF ? SQ_MV_SHORTER : SQ_MV_LONGER;
        if (!playing && sel_held) { vg_lengths(kind == SQ_MV_LONGER ? 1 : -1); break; }   /* (stopped: at once, as the LENGTH knob) */
        {   /* (its opposite waiting in the queue: the two are no more, and the screen says so) */
            uint8_t opp = kind == SQ_MV_HALF ? SQ_MV_DOUBLE : kind == SQ_MV_DOUBLE ? SQ_MV_HALF : kind == SQ_MV_LONGER ? SQ_MV_SHORTER : SQ_MV_LONGER;
            uint8_t had = (uint8_t)(sq_queue_find(&vg_q, opp, 0u) >= 0);
            if (!vg_queue(kind, 0u, 0u)) vg_msg2(had ? "CANCELLED: " : "QUEUED: ", sq_move_name(had ? opp : kind));
        }
        break;
    case SQ_MV_THIN: if (!vg_queue(kind, 0u, 0u)) vg_msg2("QUEUED: THIN - ", "THE WHOLE SET, 2 TRACKS OUT"); break;   /* 0.27: who it works on */
    case SQ_MV_SWELL: if (!vg_queue(kind, 0u, 0u)) vg_msg2("QUEUED: SWELL - ", "THE WHOLE SET, 2 TRACKS IN"); break;
    default: if (!vg_queue(kind, 0u, 0u)) vg_msg2("QUEUED: ", sq_move_name(kind)); break;
    }
}
static void vg_service(void) { vg_profile_service(); }
static void vg_back(void)                                  /* OCT-: BACK, in the queue */
{
    int i = sq_queue_find(&vg_q, SQ_MV_BACK, 0u);
    uint8_t n = i >= 0 ? (uint8_t)(vg_q.m[i].a + 1u) : 1u;
    if (!vg_back_max()) { status_msg("THE HISTORY IS EMPTY"); ui_dirty = 1u; return; }
    if (n > vg_back_max()) n = vg_back_max();
    if (!vg_queue(SQ_MV_BACK, n, 0u)) { char *p = msg_buf; p = put_s(p, "QUEUED: BACK "); p = put_u(p, n); p = put_s(p, n == 1u ? " PHRASE" : " PHRASES"); finish(p); status_msg(msg_buf); }
}
/* 0.17 the MOVES page's key lights: a move waiting in the queue lit (9: BACK; 10: anything to cancel), NOW blinking
 * while it waits for the bar */
static uint8_t vg_move_lit(int bi, uint8_t blink)
{
    uint32_t i;
    uint8_t kind = bi >= 0 && bi < 8 ? VG_BLACK_MOVE[bi] : bi == 8 ? SQ_MV_BACK : 0u;
    if (bi == 9) return vg_q.n ? 1u : 0u;
    if (bi == 10) return vg_now ? blink : 0u;
    for (i = 0; kind && i < vg_q.n; i++)
        if (vg_q.m[i].kind == kind || (kind == SQ_MV_HALF && vg_q.m[i].kind == SQ_MV_SHORTER) || (kind == SQ_MV_DOUBLE && vg_q.m[i].kind == SQ_MV_LONGER)) return 1u;
    return 0u;
}
/* 0.17 the MOVES on the panel (PERF page 3, or GLO held on page 3): black 1 FILL, 2 BREAK (SEL: all, 2 bars), 3 RISER,
 * 4 DROP, 5 HALF, 6 DOUBLE, 7 THIN, 8 SWELL, 9 BACK, 10 the last move cancelled, 11 NOW */
static void vg_move_black(int bi, uint8_t sel_held)
{
    if (bi < 0 || bi > 10) return;
    if (bi < 8) vg_black((uint8_t)bi, sel_held);
    else if (bi == 8) vg_back();
    else if (bi == 9) vg_cancel_last();
    else vg_now_tap();
}
/* 0.27: the screen says what the ENERGY works on - the whole set (velocity, filter, gate, how many hits), and the
 * patterns the engines made, which fill and empty with it ("MORE FULL, MORE EMPTY": four hands, the map) */
static void vg_energy_say(void)
{
    char *p = msg_buf;
    uint32_t t, n = 0u;
    for (t = 0; t < SQ_TRACKS; t++) if (project.th.pat[t][tr[t].pattern].style && !track_tape(t) && !track_break(t)) n++;
    p = put_s(p, "ENERGY "); p = put_u(p, project.viaggio.energy); p = put_s(p, ": THE WHOLE SET");
    if (n) { p = put_s(p, " + "); p = put_u(p, n); p = put_s(p, n == 1u ? " ENGINE PART" : " ENGINE PARTS"); }
    finish(p);
    status_msg(msg_buf);
}
static void vg_energy_turn(int32_t d)                       /* K1 on HOME page 0: the target */
{
    project.viaggio.energy = (uint8_t)clamp_i32((int32_t)project.viaggio.energy + d, 0, 100);
    if (rg_energy_own != 255u) rg_energy_own = project.viaggio.energy;   /* 0.46.1: (set by hand while the regista has it: this comes back) */
    if (!playing) { vg_energy_from = project.viaggio.energy; vg_energy_apply(project.viaggio.energy); }
    vg_energy_say();
    ui_dirty = grid_dirty = 1u;
}
static void vg_energy_set(uint8_t e)                       /* the remote, the grid: glides from here */
{
    project.viaggio.energy = e > 100u ? 100u : e;
    if (rg_energy_own != 255u) rg_energy_own = project.viaggio.energy;   /* 0.46.1: (as the knob: the regista's ENERGIA puts its own back) */
    if (!playing) { vg_energy_from = project.viaggio.energy; vg_energy_apply(project.viaggio.energy); }
    ui_dirty = grid_dirty = 1u;
}
static void vg_bars_turn(int32_t d)
{
    uint8_t b = vg_bars();
    if (d > 0) b = b < 8u ? 8u : 16u; else b = b > 8u ? 8u : 4u;
    project.viaggio.phrase_bars = b;
    if (vg_bar >= b) vg_bar = (uint8_t)(b - 1u);
    status_num("PHRASE: BARS ", b);
    ui_dirty = grid_dirty = 1u;
}
static void vg_genre_turn(int32_t d)
{
    int i = sq_queue_find(&vg_q, SQ_MV_GENRE, 0u);
    uint8_t cur = i >= 0 ? vg_q.m[i].a : vg_set_genre_cur();
    cur = (uint8_t)(((int32_t)cur + d % (int32_t)SQ_SET_GENRES + (int32_t)SQ_SET_GENRES) % (int32_t)SQ_SET_GENRES);   /* (0.32.1: round the list, however far) */
    if (cur == vg_set_genre_cur()) { if (i >= 0) sq_queue_remove(&vg_q, (uint32_t)i); vg_msg2("GENRE STAYS ", vg_genre()->name); return; }
    if (!playing) { vg_set_genre_apply(cur); return; }
    if (!vg_queue(SQ_MV_GENRE, cur, 0u)) vg_msg2("QUEUED: GENRE ", sq_set_genre(cur)->name);
}
static int32_t vg_genre_shown(void) { int i = sq_queue_find(&vg_q, SQ_MV_GENRE, 0u); return i >= 0 ? (int32_t)vg_q.m[i].a : (int32_t)vg_set_genre_cur(); }   /* 0.12 PICK */
static int32_t vg_key_shown(void) { int i = sq_queue_find(&vg_q, SQ_MV_KEY, 0u); return i >= 0 ? (int32_t)vg_q.m[i].a : (int32_t)project.key_root; }
static void vg_key_turn(int32_t d)
{
    int i = sq_queue_find(&vg_q, SQ_MV_KEY, 0u);
    uint8_t root = i >= 0 ? vg_q.m[i].a : project.key_root;
    root = (uint8_t)(((int32_t)root + d % 12 + 12) % 12);   /* (0.32.1: round the twelve, however far - "+ 24" held for two
                                                              *  turns of the twelve down: past them the root was no note, 244-255,
                                                              *  and went to the page as a byte MIDI has not. No hand turns that far
                                                              *  in one go: the explorer's knob all the way did) */
    if (!playing) { project.key_root = root; key_sync_slot(); key_toast(); return; }
    if (!vg_queue(SQ_MV_KEY, root, project.key_scale)) vg_msg2("QUEUED: KEY ", sq_root_name(root));
}
static void vg_prog_turn(int32_t d)                         /* the PRESETS encoder: the progression, in the queue */
{
    int i = sq_queue_find(&vg_q, SQ_MV_PROG, 0u);
    uint8_t cur = i >= 0 ? vg_q.m[i].a : project.gen.harm_prog;
    char name[24];
    cur = (uint8_t)(((int32_t)cur + d % (int32_t)SQ_PROGS_ALL + (int32_t)SQ_PROGS_ALL) % (int32_t)SQ_PROGS_ALL);   /* (0.32.1: as above) */
    /* (0.29: DICE/PI is the fifth slot, the Pi's - its own chords and its own name: it read the first user slot's) */
    if (cur >= SQ_PROGS) sq_uprog_name(&project.uprog[cur - SQ_PROGS], project.key_scale, name, sizeof name);
    else sq_prog_name(vg_lib_genre(), cur, project.key_scale, name, sizeof name);
    if (!project.gen.harm_on) { project.gen.harm_prog = cur; harm_say("READY ", ": ARP 3 K1 ON"); ui_dirty = grid_dirty = 1u; return; }   /* 0.17: the HARMONY off: READY, as in 0.16 (0.9-0.16 here: switched on) */
    if (!playing) { project.gen.harm_prog = cur; vg_msg2(cur == SQ_PROG_PI ? "DICE/PI " : cur >= SQ_PROGS ? "USER PROG " : "PROG ", name); return; }
    if (!vg_queue(SQ_MV_PROG, cur, 0u)) vg_msg2(cur == SQ_PROG_PI ? "QUEUED: DICE/PI " : "QUEUED: PROG ", name);
}

/* ---- the remote on channel 13: CC 1-16 tap on the track, 17-27 the moves, 28 BACK, 29 cancel, 30 the phrase,
 * 31 the progression; the energy is CC 3 of channel 14 (sagga_live.c) */
static void remote13_cc(uint8_t cc, uint8_t v);           /* sagga_remote2.c: 0.12, CC 33 and up */
static void vg_remote_cc(uint8_t cc, uint8_t v)
{
    uint8_t on = v >= 64u ? 1u : 0u;
    if (cc >= 33u) { remote13_cc(cc, v); return; }           /* 0.12: the Pi's new pages (with or without the journey) */
    if (!vg_on()) return;
    if (cc >= 1u && cc <= 16u) { if (on) vg_track_tap((uint8_t)(cc - 1u)); return; }
    if (cc >= 17u && cc <= 27u) { if (on) vg_black((uint8_t)(cc - 17u), 0u); return; }
    if (cc == 32u) { uint8_t t = (uint8_t)(v / 8u); if (t < SQ_TRACKS) vg_track_queue(t); return; }   /* 32: queue track v / 8 (any value) */
    if (!on) return;
    switch (cc) {
    case 28u: vg_back(); break;
    case 29u: vg_cancel_last(); break;
    case 30u: vg_bars_turn(v >= 96u ? 1 : -1); break;
    case 31u: vg_prog_turn(1); break;
    default: break;
    }
}

static uint8_t vg_remote_ch(uint8_t ch) { return (project.live.remote_mode == SQ_RM_13_14 && ch == 12u) ? 1u : 0u; }

/* the profile: chosen with SAVE + K4 (kept in the settings when SAVE is let go, or at the next STOP) */
static uint8_t vg_profile_dirty;
static void vg_profile_note(void)
{
    const vg_profile_t *pr = vg_prof();
    vg_profile_dirty = 1u;
    if (pr->viaggio_on) { perf_mode = 1u; perf_page = 2u; }      /* 0.17: the MOVES */
    if (project.live.remote_mode != pr->remote_mode && pr->remote_mode == SQ_RM_13_14) {
        project.live.remote_mode = SQ_RM_13_14; project.live.remote_ch = 13u;
    }
    if (!vg_allows_home(home_page)) home_page = 0u;
    if (vg_profile == SQ_PROF_SEMPLICE) vg_msg2("PROFILE SIMPLE: ", "SEQ 2 AND 3 HIDDEN WHILE OFF");   /* 0.27 (0.47: SIMPLE - "SEMPLICE" until 0.46) */
    else vg_msg2("PROFILE ", pr->name);
}
static void vg_profile_boot(void)
{
    const vg_profile_t *pr = vg_prof();
    if (pr->viaggio_on) { perf_mode = 1u; perf_page = 2u; }      /* 0.17: the MOVES */
    if (!vg_allows_home(home_page)) home_page = 0u;
}
static void vg_profile_service(void)                       /* the settings, when it is safe (nothing plays) */
{
    if (vg_profile_dirty && !playing && !save_down) { vg_profile_dirty = 0u; settings_store(); }
}


#ifdef DINGHY_HOST
/* the tests (tests/sagga_sim_tests.py, Log.viaggio): one line with the journey's state */
static void vg_host_dump(void)
{
    uint32_t k;
    printf("%6u ms  viaggio %u bar %u/%u energy %u/%u genre %u mute %04X speed %d rec %d STATES:", fm1_ms, (unsigned)vg_mosse_shown(),
           (unsigned)vg_bar, (unsigned)vg_bars(), (unsigned)vg_energy_cur, (unsigned)project.viaggio.energy,
           (unsigned)vg_set_genre_cur(), (unsigned)mute_mask, (int)vg_speed, vg_rec_t < SQ_TRACKS ? (int)vg_rec_t : -1);
    for (k = 0; k < SQ_TRACKS; k++) putchar("EPIO"[vg_state(k) & 3u]);
    printf(" QUEUE:");
    for (k = 0; k < vg_q.n; k++) printf(" %s/%u/%u", sq_move_name(vg_q.m[k].kind), (unsigned)vg_q.m[k].a, (unsigned)vg_q.m[k].b);
    printf(" TRAIL %u PATTERNS:", (unsigned)vg_trail.n);
    for (k = 0; k < SQ_TRACKS; k++) printf("%u", (unsigned)tr[k].pattern + 1u);
    printf(" SCENES %u SONG %u JRN %u\n", (unsigned)SQ_SCENES, (unsigned)project.song.len, (unsigned)project.viaggio.on);
    /* 0.45: every track's vigour - applied now / where the phrase takes it - and who rests */
    printf("%6u ms  vvig", fm1_ms);
    for (k = 0; k < SQ_TRACKS; k++) printf(" %d/%d", (int)vg_vig_cur[k], (int)vg_vig_to[k]);
    printf(" rest %03X pend %03X sez %03X keep %03X\n", (unsigned)rg_rest, (unsigned)rg_rest_pend, (unsigned)rg_sez_out, (unsigned)rg_rest_keep);
    /* 0.44 (the tests of the garden): the trail's phrases, oldest first, and the song as SAVE THE SET left it */
    for (k = 0; k < vg_trail.n; k++) {
        const sq_phrase_t *ph = sq_trail_get(&vg_trail, vg_ring, vg_trail.n - 1u - k);
        uint32_t t;
        if (!ph) continue;
        printf("%6u ms  vtrail %u mute %04X patterns:", fm1_ms, (unsigned)k, (unsigned)ph->mute);
        for (t = 0; t < SQ_TRACKS; t++) printf("%u", (unsigned)ph->pattern[t] + 1u);
        printf("\n");
        printf("%6u ms  vtvig %u", fm1_ms, (unsigned)k);  /* 0.45 */
        for (t = 0; t < SQ_TRACKS; t++) printf(" %d", (int)sq_vig_get(ph->vig, t));
        printf("\n");
    }
    for (k = 0; k < project.song.len && k < SQ_SONG_LEN; k++) {
        uint8_t sn = project.song.e[k].scene;
        const sq_scene_t *sc = &project.scene[sn < SQ_SCENES ? sn : 0u];
        uint32_t t;
        printf("%6u ms  vsong %u scene %u bars %u mute %04X patterns:", fm1_ms, (unsigned)k, (unsigned)sn, (unsigned)project.song.e[k].bars, (unsigned)sc->mute_mask);
        for (t = 0; t < SQ_TRACKS; t++) printf("%u", (unsigned)sc->pattern[t] + 1u);
        printf("\n");
    }
}
#endif


/* ================================================================ 0.9 the REGISTA: SysEx with the Pi (docs/SAGGA-SEQ.md)
 * Every frame F0 7D 53 47 CMD ... F7, 7-bit bytes. Sent without waiting (sysex_try_send): what does not fit goes at
 * the next bar; the sequencer never waits for the host.
 *   50 STATO    FM-1 -> Pi  BAR*2 SCENE SNAP ROOT SCALE DEG+64 COL HARM PBAR PBARS ENERGY GENRE QUEUE PLAY
 *                           at every bar line, at a change of scene, snapshot or chord. BAR: bars since PLAY (14 bits);
 *                           SNAP 127 = none; DEG+64: the chord's step of the key; PBAR: the bar of the phrase (0..);
 *                           GENRE: the set genre; QUEUE: moves waiting
 *   51 FRASE    Pi -> FM-1  T BARS N (STEP NOTE VEL LEN)*N: a phrase onto track T's playing pattern at the next bar
 *                           (UNDO takes it back). BARS 1-4 = the pattern's length in bars of 16 steps; LEN 1..100 the
 *                           gate %, 0 = the whole step and the next (a long note). 0.43: a phrase waits on EVERY track
 *                           (until 0.42 one in all: another track's in the same bar was told busy); entries of one step
 *                           are a chord (up to SQ_POLY notes; until 0.42 the last one stayed alone); LEN 101 = 1.5 steps,
 *                           102..164 = 2..64 steps (a step's own lengths); BARS | 0x10: not on UNDO (a regista that
 *                           writes all the time would fill it: the player's UNDO would take back the Pi's phrase)
 *   52 RISPOSTA FM-1 -> Pi  T CODE: 0 written, 1 busy (one is waiting on that track), 2 the track is locked (LOOP records
 *                           on it, or every step is STEP LOCK), 3 the frame is broken
 *   53 TOCCATA  FM-1 -> Pi  T: the track was changed by hand (its generation goes back to 0)
 *   54 REGIA LED Pi -> FM-1 L*16: 0 off, 1 on, 2 passing: the AUTO view of the grid. 0.43: L*32 - two rows of rules
 *                           (rows 1 and 2; the MOVES page's rows 3-8 under them); 16 again: one row, as until 0.42
 *   55 REGIA TASTO FM-1 -> Pi  R: rule R tapped on the grid (0.43: 16-31 the second row)
 * 0.43: STATO ends with one byte more, the regista's protocol: 2 (0.9-0.42 had none: 1)
 *
 * 0.44, protocol 3 - THE HUMUS OF THE SET: the Pi sees what every track plays, reads a pattern while it plays, gives
 * the FM-1 a pattern of its own as a PROPOSAL of the journey and queues the journey's moves - so that what it does is
 * in the queue, at the phrase's boundary, in the trail (BACK, SAVE THE SET), as the hands' own moves are:
 *   56 TRACCE   FM-1 -> Pi  GEN (B0 B1 LEN-1 START DIV PEN)*12, when it changed (looked at after every bar line, a track a
 *                           pass: it comes some ms after the STATO of its bar): GEN counts
 *                           the projects loaded (0-127, round); B0 = the pattern playing | the journey's state << 3 (0
 *                           EMPTY, 1 PROPOSED, 2 IN, 3 OUT) | 32 if it is not heard (a mute, another's solo, a KILL) | 64
 *                           if it has no patterns (TAPE, BREAK); B1 = the group (0 DRUMS, 1 BASS, 2 MELODIC) | the role's
 *                           family << 2 (0 KICK 1 SNARE 2 HAT 3 PERC 4 BASS 5 CHORD 6 ARP) | 32 if the pattern playing has
 *                           notes; then the track's loop - its length - 1, its start, its division - and its own
 *                           note (PEN: a drum track's drum)
 *   57 LEGGI    Pi -> FM-1  T P: send me pattern P of track T (127: the one playing)
 *   58 PATTERN  FM-1 -> Pi  T P IDX CNT SZ S L DIV DATA... SUM: piece IDX of CNT - the bytes SysEx 33 carries (the 64 steps
 *                           and the engines' record, raw, 8-to-7), RD_PIECE a piece (whole steps: a pattern changed
 *                           while it is read is steps of the old and of the new, each whole); S L DIV: the track's loop.
 *                           A piece goes when the SysEx ring is empty and RD_GAP_MS after the one before: the notes are
 *                           never kept waiting more than one piece. CNT 0: it cannot be read (no such pattern, a TAPE)
 *   33 with P = 126, 127    (sagga_link.c) the GARDEN's pattern: the FM-1 chooses where it goes (rg_slot_for: never over
 *                           what the player wrote), does not put it on UNDO, and it is the track's proposal; the answer
 *                           (34) says the pattern chosen | 64; code 6: no room on that track, 4: another pattern is
 *                           on its way in (the editor's: later). P 126: only where nothing of the trail is - an empty
 *                           pattern, or one of the garden's own that never played; P 127: else the oldest of its own
 *                           (what played there is gone: the trail's phrases that had it find the new one)
 *   59 MOSSA    Pi -> FM-1  KIND A B: into the journey's queue, as the hands queue it - KIND the journey's own: 1 IN (A
 *                           the track, B the pattern, 127: its proposal), 2 OUT (A), 3 SWAP (A, B: a pattern of the
 *                           garden's that never played gives way to one launched on that track before the boundary:
 *                           rg_hand_launch), 4 FILL, 5 BREAK (A the
 *                           track that stays, 127 none; B bars), 6 RISER, 7 DROP, 13 THIN, 14 SWELL, 17 ENERGY (A 0-100);
 *                           and the regista's own: 64 SEZIONE (A: the groups that play, 1 DRUMS + 2 BASS + 4 MELODIC -
 *                           an OUT for every track in of the others, an IN for every track of these that a SEZIONE
 *                           had taken out: a track the hands took out stays out), 65 STOP at
 *                           the end of the bar (A 1, 0 not any more), 66 TIENI (pattern B of track A is the player's:
 *                           the garden never writes there again), 67 ADESSO (the queue at the next bar, as NOW),
 *                           68 ENERGIA (A 0-100: the energy from now, as the remote's)
 *   5A ESITO    FM-1 -> Pi  KIND A CODE: 0 done (queued), 1 refused (the queue is full, the profile does not allow it,
 *                           nothing to do; an IN or a SWAP for a track where a launch waits or that has an OUT in the
 *                           queue), 2 an IN or a SWAP to a pattern that is empty, 3 the frame is broken
 *
 * 0.45, protocol 4 - THE LIFE OF A VOICE: the Pi lets a voice rest and wake, asks the journey for a proposal where
 * there is nothing yet, and gives every track its own share of the energy - small when it is born, less before it goes:
 *   50 STATO                ends with seven bytes more after the protocol: THE LADDER of the set's genre, the energy
 *                           0-100 at which each role comes in (KICK SNARE HAT PERC BASS CHORD ARP - the families of
 *                           TRACCE's B1)
 *   56 TRACCE               B1 | 64: the track RESTS (a RIPOSO took it out and nothing has brought it back)
 *   59 MOSSA                69 RIPOSO (A the track): an OUT in the queue, as OUT - and once out the track RESTS: the
 *                           regista's own DROP and SWELL (this MOSSA's: B 1 in the queue) and a SEZIONE leave it out.
 *                           The rest ends when the track comes in: an IN or a SWAP (the Pi's, the hands'), the hands'
 *                           DROP, a mute taken off by hand - or BY ITSELF, at the first phrase boundary the regista
 *                           does not tell it to rest on (5B's 126; the boundary a RIPOSO runs at is its own): the
 *                           track comes back as it was, at full voice (a SEZIONE keeps its group out: it is that
 *                           section's from then on; a solo is on: when it is over). On a track that is out already:
 *                           it rests from now. While a SEZIONE keeps the track's group out, the Pi's IN or SWAP for a
 *                           track that is not in is refused (ESITO 1): the section's silence is the pilot's.
 *                           2 OUT for a track that rests: it is out and rests no more - nobody wakes it.
 *                           1 IN, 3 SWAP and A SOLO: nothing of the Pi's ends a solo of the player's (vg_run_queue) - at
 *                           the boundary its SWAP on a track that is in changes the pattern under the solo, its IN
 *                           (or SWAP) for a track that is not in is not run ("T3 WAITS: A SOLO IS ON": the Pi asks
 *                           again). The same move asked again by hand is the hand's, and ends the solo as ever;
 *                           70 PROPONI (A the track): a proposal of the set's genre for the track's role, as a tap on
 *                           the track in the MOVES makes one (vg_tira) - only into an EMPTY pattern (never over
 *                           anything), the regista's own place from then on; ESITO's CODE is 64 + the pattern it went
 *                           to (1: nothing made - no part for that role, no empty pattern, a TAPE). MOSSA IN with B
 *                           127 brings it in
 *   5B VIGORE   Pi -> FM-1  V*12, one a track: bits 0-3 the vigour the track reaches at the end of the NEXT phrase (a
 *                           signed nibble, in fives: -40 .. +20) and bits 4-6 where it starts at that boundary (0: from
 *                           where it is; 1-6: -40 -30 -20 -10 0 +10); 127 = no order for that track; 126 = the track
 *                           RESTS ON through the boundary to come (it says nothing of its vigour). Taken at the next
 *                           phrase boundary (stopped: at once, no glide); a later one before it replaces the bytes
 *                           that are neither. WHAT THE REGISTA ORDERS HOLDS ONLY AS LONG AS IT GOES ON ORDERING IT,
 *                           a phrase at a time: at a boundary a track with no order goes back to its full voice (0)
 *                           by the end of that phrase, and a track that rests and was not told to rest on comes back
 *                           in (59, RIPOSO) - a Pi that goes away, a garden switched off leave nobody small and
 *                           nobody out. No answer. (The vigour: above, "THE VIGOUR OF A TRACK")
 *
 * 0.46, protocol 5 - THE JOURNEY'S MEMORY: a full track goes on being written, and the trail stays true (rg_slot_for):
 *   33 with P = 64..125     (sagga_link.c) the GARDEN's pattern, as P 127: where there is no empty place, the place of
 *                           one the garden made - that nothing holds, that no scene plays, that none of the last
 *                           (P - 64) * 2 phrases of the trail heard: the one heard longest ago - and the trail forgets
 *                           the phrases up to the last that heard it. P 127: the same with 32 phrases (a Pi of 0.44 or
 *                           0.45 that asks to recycle). P 126: as ever, never over what played. Code 6: no room
 *   50 STATO                one byte more after the ladder: the phrases the trail holds (0-127)
 *
 * 0.46.1, protocol 6 - THE ENERGY IS LENT, SAY IT AGAIN, THE STOP IS SAID, THE WAY BACK IS THE PLAYER'S:
 *   59 MOSSA                68 ENERGIA with A 127: the energy the player had before the regista first set it (an ENERGIA,
 *                           an ENERGY, the regista's own DROP) - and what the hands set meanwhile - comes back, from now.
 *                           Nothing kept (the regista never set it, another project came): nothing is done. CODE 0
 *                           71 DIMMI: say it again - a STATO and a TRACCE now, playing or stopped, whatever was sent
 *                           last (a bridge that starts again under an FM-1 that already talks to a regista). CODE 0
 *   50 STATO                also when the transport stops (PLAY 0): until 0.46.0 the Pi was not told
 *   the queue               a BACK in the queue: the Pi's own IN or SWAP for a track, and the OUT of a RIPOSO, that
 *                           come after it are not run at that boundary (vg_run_queue) - the phrase comes back as it was
 *                           heard; the Pi sees that its pattern did not come in, and asks again. A SEZIONE's IN brings
 *                           the track in with the pattern it has at the boundary */
enum { SX_STATO = 0x50, SX_FRASE = 0x51, SX_RISPOSTA = 0x52, SX_TOCCATA = 0x53, SX_REGIA_LED = 0x54, SX_REGIA_KEY = 0x55,
       SX_TRACCE = 0x56, SX_LEGGI = 0x57, SX_PATTERN = 0x58, SX_MOSSA = 0x59, SX_ESITO = 0x5A, SX_VIGORE = 0x5B };
static uint8_t rg_active;                   /* the Pi has spoken as the regista (a FRASE or a REGIA LED came): we talk */
static uint8_t rg_stato_due;                /* a STATO waits to go */
static uint8_t rg_last_scene = 255u, rg_last_snap = 255u, rg_last_chord = 255u;
static uint16_t rg_touched;                 /* TOCCATA to send, bit per track */
static uint16_t rg_bar;                     /* bars since PLAY */
#define RG_VERSION   7u                     /* the regista's protocol, said in STATO (0.9-0.42: 1, no byte; 0.43: 2; 0.44: 3; 0.45: 4; 0.46: 5; 0.46.1: 6; 0.47.1: 7) */
#define RG_MV_SEZIONE 0x40u                 /* 0.44: MOSSA's own kinds */
#define RG_MV_STOP    0x41u
#define RG_MV_TIENI   0x42u
#define RG_MV_ADESSO  0x43u
#define RG_MV_ENERGIA 0x44u
#define RG_MV_RIPOSO  0x45u                 /* 0.45 */
#define RG_MV_PROPONI 0x46u
#define RG_MV_DIMMI   0x47u                 /* 0.46.1 */
#define RD_PIECE 66u                        /* 0.44: three steps a piece of a PATTERN: a frame of 91 bytes, 31 USB-MIDI packets (the ring: 64) */
#define RD_GAP_MS 5u
static uint8_t rg_gen;                      /* 0.44: TRACCE's GEN - the projects loaded */
/* (rg_qpat - the SWAP / IN a MOSSA queued for a track; rg_sez_out, rg_sez_pend - who is out by a SEZIONE's doing; rg_rest,
 * rg_rest_pend, rg_rest_keep: dinghy.c, with rg_made) */
static uint8_t rg_tracce_due;               /* ... a look at the tracks waits */
static uint32_t rg_tracce_sum = 1u;         /* ... what the TRACCE sent last summed to (never 1: the first always goes) */
static uint8_t rgr_on, rgr_t, rgr_p, rgr_idx;   /* 0.44: a PATTERN going out, piece by piece */
static uint32_t rgr_ms;
static uint8_t rg_esito_n, rg_esito[4][3];  /* 0.44: ESITOs to send (four: the moves of one bar; one more: the oldest is not said) */
static uint8_t rg_tr_i;                     /* 0.44: TRACCE - the track being looked at (one a pass) */
static uint32_t rg_tracce_ms;               /* ... stopped: when the tracks were looked at last */
static uint8_t rg_tr_buf[1u + 6u * SQ_TRACKS];
#define RG_FL_NOUNDO 0x10u                  /* 0.43: FRASE's BARS | this: the phrase is not put on UNDO */
#define RG_FRASE_MAX 64u
static uint16_t rg_frase_wait;              /* 0.43: the tracks with a FRASE waiting for the bar line (until 0.42: one) */
static uint8_t rg_frase_bars[SQ_TRACKS], rg_frase_n[SQ_TRACKS], rg_frase_fl[SQ_TRACKS];
static uint8_t rg_frase[SQ_TRACKS][RG_FRASE_MAX][4];   /* 0.43: 3 KB of the RAM (the pool has no room; it held one: 256 B) */
static uint8_t rg_key_pend = 255u;          /* a REGIA TASTO to send */
static uint16_t rg_risp_mask;               /* 0.43: a RISPOSTA to send, per track (the newest code; until 0.42 one in all) */
static uint8_t rg_risp_code[SQ_TRACKS];

static int rg_send1(uint8_t cmd, uint8_t a, uint8_t b, uint8_t nb)
{
    uint8_t *q = sx_head(cmd);
    *q++ = (uint8_t)(a & 127u);
    if (nb > 1u) *q++ = (uint8_t)(b & 127u);
    *q++ = 0xF7u;
    return sysex_try_send(sx_out, (uint32_t)(q - sx_out));
}
static int rg_send3(uint8_t cmd, uint8_t a, uint8_t b, uint8_t c)
{
    uint8_t *q = sx_head(cmd);
    *q++ = (uint8_t)(a & 127u); *q++ = (uint8_t)(b & 127u); *q++ = (uint8_t)(c & 127u);
    *q++ = 0xF7u;
    return sysex_try_send(sx_out, (uint32_t)(q - sx_out));
}
static void rg_risposta(uint8_t t, uint8_t code)          /* sent by regia_service: it waits for room, never lost */
{
    if (t >= SQ_TRACKS) t = 0u;
    if (!(rg_risp_mask & (1u << t)) && rg_send1(SX_RISPOSTA, t, code, 2u) == 0) return;
    rg_risp_mask |= (uint16_t)(1u << t); rg_risp_code[t] = code;     /* (0.43: a track's own; its newest code) */
}

static void rg_stato_send(void)
{
    uint8_t *q = sx_head(SX_STATO);
    int8_t deg = 0;
    uint8_t col = 0u, harm = harm_now(&deg, &col);
    sx_put7(&q, rg_bar, 2u);
    *q++ = (uint8_t)(scene_cursor & 127u);
    *q++ = snap_cur < SQ_SNAPS ? snap_cur : 127u;
    *q++ = project.key_root;
    *q++ = project.key_scale;
    *q++ = (uint8_t)((deg + 64) & 127);
    *q++ = col;
    *q++ = harm;
    *q++ = vg_bar;
    *q++ = vg_bars();
    *q++ = vg_energy_cur;
    *q++ = vg_set_genre_cur();
    *q++ = vg_q.n;
    *q++ = playing ? 1u : 0u;
    *q++ = RG_VERSION;                                  /* 0.43: what this FM-1 takes (a bridge before 0.43 reads 15 bytes) */
    {   /* 0.45: the ladder of the set's genre - at what energy each role comes in (a bridge of 0.44 reads 16 bytes) */
        uint8_t r;
        for (r = 0; r < SQ_ROLES; r++) *q++ = (uint8_t)(sq_role_energy(vg_set_genre_cur(), r) & 127u);
    }
    *q++ = (uint8_t)(vg_trail.n > 127u ? 127u : vg_trail.n);   /* 0.46: the phrases the trail holds (a bridge of 0.45 reads 23 bytes) */
    {   /* 0.47.1: a DROP: bit 0 one waits in the queue, bit 1 one has run in the phrase that plays (a bridge of 0.47.0 reads 24 bytes) */
        uint32_t i;
        uint8_t d = vg_drop_ran ? 2u : 0u;
        for (i = 0; i < vg_q.n; i++) if (vg_q.m[i].kind == SQ_MV_DROP) d |= 1u;
        *q++ = d;
    }
    *q++ = 0xF7u;
    if (sysex_try_send(sx_out, (uint32_t)(q - sx_out)) == 0) rg_stato_due = 0u;
}

/* a FRASE from the Pi: kept until the bar line (0.43: one waits on every track) */
static void rg_frase_in(const uint8_t *p, uint32_t n)
{
    uint32_t i, cnt;
    uint8_t t, bars, fl;
    if (n < 3u) return;
    t = p[0]; bars = (uint8_t)(p[1] & 7u); fl = (uint8_t)(p[1] & 0x78u);
    if (t >= SQ_TRACKS || bars < 1u || bars > 4u || (fl & (uint8_t)~RG_FL_NOUNDO) || p[2] > RG_FRASE_MAX || n < 3u + 4u * (uint32_t)p[2]) {
        rg_risposta(t < SQ_TRACKS ? t : 0u, 3u); return;
    }
    if (rg_frase_wait & (1u << t)) { rg_risposta(t, 1u); return; }
    if (vg_rec_t == t) { rg_risposta(t, 2u); return; }
    cnt = p[2];
    for (i = 0; i < cnt; i++) {
        const uint8_t *e = p + 3u + 4u * i;
        if (e[0] >= 16u * bars || e[1] > 127u || e[2] > 127u || e[3] > 164u) { rg_risposta(t, 3u); return; }   /* (0.43: up to 64 steps long) */
        rg_frase[t][i][0] = e[0]; rg_frase[t][i][1] = e[1]; rg_frase[t][i][2] = e[2] ? e[2] : 100u; rg_frase[t][i][3] = e[3];
    }
    rg_frase_bars[t] = bars; rg_frase_n[t] = (uint8_t)cnt; rg_frase_fl[t] = fl;
    rg_frase_wait |= (uint16_t)(1u << t);
    if (!playing) rg_frase_apply(t);
}
static void rg_frase_apply(uint8_t t)
{
    uint8_t pat, len, i, locked = 1u;
    sq_step_t *row;
    sq_track_cfg_t *c;
    if (t >= SQ_TRACKS || !(rg_frase_wait & (1u << t))) return;
    rg_frase_wait &= (uint16_t)~(1u << t);
    pat = tr[t].pattern;
    row = project.step[t][pat];
    c = &project.track[t];
    len = (uint8_t)(16u * rg_frase_bars[t]);
    for (i = 0; i < len; i++) if (!(row[i].flags & SQ_STEP_LOCK)) locked = 0u;
    if (locked || vg_rec_t == t) { rg_risposta(t, 2u); return; }
    if (!(rg_frase_fl[t] & RG_FL_NOUNDO)) {             /* (0.43: a regista that writes all the time asks for no UNDO) */
        undo_begin();
        undo_add(t, pat);
    }
    th_forget(t, pat);                                  /* 0.23 */
    for (i = 0; i < len; i++) if (!(row[i].flags & SQ_STEP_LOCK)) sq_step_default(&row[i]);
    for (i = 0; i < rg_frase_n[t]; i++) {
        const uint8_t *e = rg_frase[t][i];
        sq_step_t *s = &row[e[0]];
        uint8_t ln = e[3] ? e[3] : 102u, k;             /* 0: two steps long */
        if (s->flags & SQ_STEP_LOCK) continue;
        if (!(s->flags & SQ_STEP_SET)) {                /* the step's first note */
            s->note[0] = e[1];
            s->velocity = e[2];
            s->length = ln;
            s->flags |= SQ_STEP_ON | SQ_STEP_SET;
            continue;
        }
        /* 0.43: one more note on the step - a chord, up to SQ_POLY notes (the step has one velocity and one length:
         * the loudest's and the longest's) */
        for (k = 0; k < SQ_POLY && s->note[k] != SQ_NOTE_NONE && s->note[k] != e[1]; k++) {}
        if (k < SQ_POLY && s->note[k] == SQ_NOTE_NONE) s->note[k] = e[1];
        if (e[2] > s->velocity) s->velocity = e[2];
        if (ln > s->length) s->length = ln;             /* (1..100 a gate, 101 1.5 steps, 102.. 2.. steps: in order) */
    }
    {   /* 0.24: the phrase is steps of its own and brings its bars: the track's other patterns fit them, in time */
        uint8_t old = c->length, st = c->start;
        sq_row_keep(row);
        c->length = len; c->start = 0u;
        if (old != len || st) { track_fit(t, old, st, pat); track_loaded(t); }
    }
    if (c->division != SQ_DIV_1_16) c->division = SQ_DIV_1_16;
    if (tr[t].step >= c->length) tr[t].step = 0u;
    if (vg_on() && vg_state(t) == SQ_TS_EMPTY) vg_set_state(t, (mute_mask & (1u << t)) ? SQ_TS_PROPOSED : SQ_TS_IN);
    rg_risposta(t, 0u);
    ui_dirty = grid_dirty = 1u;
}

static void rg_regia_led_in(const uint8_t *p, uint32_t n)
{
    uint32_t i;
    g_regia_rows = n >= 32u ? 2u : 1u;                  /* 0.43: 32 LEDs, two rows of rules; 16, one (as until 0.42) */
    for (i = 0; i < 32u; i++) g_regia_led[i] = i < n && p[i] <= 2u ? p[i] : 0u;
    grid_dirty = 1u;
}
static void regia_key_send(uint8_t rule) { rg_key_pend = (uint8_t)(rule & 31u); }
/* 0.12: a track the hand touched while the journey is on takes the state its contents and its mute say: EMPTY, IN, OUT
 * (PROPOSED when the playing pattern is empty but others are not); THIN, SWELL, the energy and the proposals see it */
static void vg_state_sync(uint32_t t)
{
    if (t >= SQ_TRACKS) return;
    if (!track_has_notes(t)) vg_set_state(t, SQ_TS_EMPTY);
    else if (vg_mutes_to_keep() & (1u << t)) { if (vg_state(t) != SQ_TS_PROPOSED) vg_set_state(t, SQ_TS_OUT); }   /* (0.17: not a BREAK's mutes) */
    else if (pattern_empty(t, tr[t].pattern)) vg_set_state(t, SQ_TS_PROPOSED);
    else vg_set_state(t, SQ_TS_IN);
}
static void vg_states_sync_all(void) { vg_states_from_project(); }
static void regia_touched(uint8_t t) { if (t < SQ_TRACKS) { rg_touched |= (uint16_t)(1u << t); vg_state_sync(t); rg_tracce_due = 1u; vg_vig_hand(t); } }

/* 0.17 SEL + GLO, a tap: PERF on the MOVES page; again: the studio (the steps) */
static void vg_panel_toggle(void)
{
    if (perf_mode && perf_page == 2u) { perf_mode = 0u; status_msg("STUDIO (SEL+GLO: THE MOVES)"); ui_dirty = grid_dirty = 1u; }
    else vg_mosse_open();
}

static uint8_t vg_pattern_brings(uint32_t t, uint8_t pat)   /* 0.32.6: that pattern, when it comes in, brings its settings */
{
    return (uint8_t)(t < SQ_TRACKS && pat < SQ_PATTERNS && (vg_pcfg_has[t] & (1u << pat)));
}
/* 0.17: a track's pattern changed by the hands (PRESETS, at the QUANTISE, at the loop's end): a proposal entering
 * brings its settings, once (as when the journey brings it in) */
static void vg_pattern_in(uint32_t t)
{
    uint8_t pat;
    if (t >= SQ_TRACKS) return;
    pat = tr[t].pattern;
    if (pat < SQ_PATTERNS && (vg_pcfg_has[t] & (1u << pat))) {
        uint8_t st = project.track[t].start, len = project.track[t].length;
        beat_cfg_apply((uint8_t)t, pat, &vg_pcfg[t][pat]);
        vg_pcfg_has[t] &= (uint8_t)~(1u << pat);
        if (project.track[t].start != st || project.track[t].length != len)
            track_changed((uint8_t)t);                  /* 0.28.1: another loop (a proposal starts on step 1): where the bar
                                                         * says, from the next tick - the explorer found a track with START 2
                                                         * a step off (put in line here, inside the tick that wrapped: a tick off) */
        else if (tr[t].step >= project.track[t].length) tr[t].step = project.track[t].start;
    }
    if (vg_prop[t] == pat) vg_prop[t] = 255u;
    rg_fresh[t] &= (uint8_t)~(1u << pat);               /* 0.44 */
    vg_state_sync(t);
}

/* 0.17 PRESETS with nothing held: a proposal waiting on the track is queued first (it plays at the QUANTISE) */
static uint8_t vg_prop_queue(uint8_t t)
{
    uint8_t pp = t < SQ_TRACKS ? vg_prop[t] : 255u;
    char *p = msg_buf;
    if (pp >= SQ_PATTERNS || pp == tr[t].pattern || tr[t].pending_pattern < SQ_PATTERNS || pattern_empty(t, pp)) return 0u;
    queue_pattern(t, pp);
    p = put_s(p, "T"); p = put_u(p, (uint32_t)t + 1u); p = put_s(p, " PROPOSAL P"); p = put_u(p, (uint32_t)pp + 1u);
    p = put_s(p, playing && project.live.quant != SQ_Q_NOW ? " QUEUED" : " PLAYS"); finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
    return 1u;
}

/* 0.17 SEQ + BEAT held 0.6 s: a PROPOSAL. What BEAT would write on the selected track (SEQ's genre, part and variation)
 * goes into a free pattern of it (an empty one, else its oldest proposal; never one written by hand), the pattern
 * playing untouched; its settings wait for it. PRESETS queues it; held again: the next variation. */
static void beat_propose(void)
{
    uint8_t t = selected_track, fn = beat_func, nv, v, pat = 255u, k, n;
    beat_cfg_t cfg;
    char *p = msg_buf;
    if (track_tape(t) || track_break(t)) { status_msg("NO PROPOSALS ON A TAPE OR BREAK TRACK"); ui_dirty = 1u; return; }
    if (fn == SQ_FUNC_KIT || fn == SQ_FUNC_PROG || fn >= SQ_FUNCS) { status_msg("A PROPOSAL IS ONE PART (SEQ + SEL ENC: THE PART)"); ui_dirty = 1u; return; }
    nv = sq_beat_variants(beat_genre, fn);
    if (!nv) { status_msg("NO PATTERN"); ui_dirty = 1u; return; }
    v = (uint8_t)(beat_var % nv);
    for (k = 1; k < SQ_PATTERNS && pat == 255u; k++) {         /* an empty pattern after the one playing */
        uint8_t c = (uint8_t)((tr[t].pattern + k) % SQ_PATTERNS);
        if (!vg_slot_busy(t, c) && tr[t].pending_pattern != c && pattern_empty(t, c)) pat = c;
    }
    if (pat == 255u) {                                          /* none: the oldest proposal */
        uint8_t best = 255u;
        for (k = 1; k < SQ_PATTERNS; k++) {
            uint8_t c = (uint8_t)((tr[t].pattern + k) % SQ_PATTERNS);
            if (vg_slot_busy(t, c) || tr[t].pending_pattern == c || !(vg_pcfg_has[t] & (1u << c))) continue;
            if (best == 255u || (uint8_t)(vg_pcfg_age[t][c] - vg_age_n) > (uint8_t)(vg_pcfg_age[t][best] - vg_age_n)) best = c;
        }
        pat = best;
    }
    if (pat == 255u) { status_msg("NO FREE PATTERN ON THIS TRACK FOR A PROPOSAL"); ui_dirty = 1u; return; }
    undo_begin();
    undo_add(t, pat);
    sq_row_clear(project.step[t][pat]);
    n = beat_onto_x(t, pat, beat_genre, fn, v, 0u, &cfg);
    if (!n) { status_msg("NO PATTERN"); ui_dirty = 1u; return; }
    vg_prop[t] = pat;
    vg_pcfg[t][pat] = cfg;
    vg_pcfg_role[t][pat] = (uint8_t)(sq_role_family(sq_func_role(fn)) - 1u);
    vg_pcfg_age[t][pat] = ++vg_age_n;
    vg_pcfg_has[t] |= (uint8_t)(1u << pat);
    vg_state_sync(t);
    beat_var = (uint8_t)((v + 1u) % nv);
    p = put_s(p, "PROPOSAL "); p = put_s(p, sq_func_name(fn)); p = put_s(p, " #"); p = put_u(p, (uint32_t)v + 1u);
    p = put_s(p, " IN P"); p = put_u(p, (uint32_t)pat + 1u); p = put_s(p, ": PRESETS QUEUES IT"); finish(p);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}

/* ---- 0.44 THE HUMUS OF THE SET (the header above: TRACCE, LEGGI / PATTERN, the garden's pattern, MOSSA / ESITO) */
static void rg_project_new(void)                         /* vg_reset: another project */
{
    rg_gen = (uint8_t)((rg_gen + 1u) & 127u);
    memset(rg_made, 0, sizeof rg_made);
    memset(rg_fresh, 0, sizeof rg_fresh);
    memset(rg_qpat, 0, sizeof rg_qpat);
    rg_sez_out = rg_sez_pend = rg_sez_in = 0u;
    rg_energy_own = 255u;                                /* 0.46.1: (another project: its own energy) */
    rg_rest = rg_rest_pend = rg_rest_keep = 0u;          /* 0.45 */
    rgr_on = 0u;
    rg_tracce_due = 1u;
}
/* a pattern of the garden's starts coming in (sagga_link.c: lp_piece, its first piece): the place is the garden's own
 * from now - a sending that stops halfway leaves a pattern it takes again, not one that looks the player's - and no
 * proposal until it is whole. 0.46: `cut` (rg_slot_for) - what played there is going, so the trail forgets the phrases
 * up to the last one that heard it, and keeps the `cut` after it; 1: it did */
static uint8_t rg_garden_begin(uint8_t t, uint8_t pat, uint8_t cut)
{
    if (t >= SQ_TRACKS || pat >= SQ_PATTERNS) return 0u;
    rg_made[t] |= (uint8_t)(1u << pat);
    rg_fresh[t] |= (uint8_t)(1u << pat);
    vg_pcfg_has[t] &= (uint8_t)~(1u << pat);
    if (vg_prop[t] == pat) { vg_prop[t] = 255u; vg_state_sync(t); }
    if (cut == SQ_TRAIL_NEVER) return 0u;
    sq_trail_keep(&vg_trail, cut);
    ui_dirty = grid_dirty = 1u;
    return 1u;
}
static uint8_t rg_trail_len(void) { return vg_trail.n; }
/* ... and it is in (lp_done): it is the track's proposal - nothing of an older proposal's settings comes with it - and
 * the garden's own until a hand changes it */
static void rg_garden_in(uint8_t t, uint8_t pat)
{
    if (t >= SQ_TRACKS || pat >= SQ_PATTERNS) return;
    rg_made[t] |= (uint8_t)(1u << pat);
    rg_fresh[t] |= (uint8_t)(1u << pat);
    vg_pcfg_has[t] &= (uint8_t)~(1u << pat);
    vg_prop[t] = pat;
    vg_state_sync(t);
    rg_tracce_due = 1u;
}
/* TRACCE: what every track plays - sent when it is not what was sent last. A track is looked at a pass (the main
 * loop serves the clock between passes: nothing long in one). 1: it is at work, or a frame went - nothing else this pass */
static uint8_t rg_tracce_step(void)
{
    uint8_t *q, i;
    uint32_t sum = 2166136261u;
    if (rg_tr_i < SQ_TRACKS) {
        uint32_t t = rg_tr_i;
        const sq_track_cfg_t *c = &project.track[t];
        uint8_t pat = tr[t].pattern < SQ_PATTERNS ? tr[t].pattern : 0u;
        uint8_t nopat = (uint8_t)(track_tape(t) || track_break(t));
        uint8_t grp = track_drum(t) ? (uint8_t)SQ_TG_DRUMS : sq_role_family(c->role) == SQ_ROLE_BASS ? (uint8_t)SQ_TG_BASS : (uint8_t)SQ_TG_MELODIC;
        uint8_t fam = c->role ? (uint8_t)(sq_role_family(c->role) - 1u) : sq_role_for_track(vg_set_genre_cur(), track_drum(t), PEN(t), 1u, 0u, 0u);
        uint8_t *o = rg_tr_buf + 1u + 6u * t;
        o[0] = (uint8_t)(pat | ((vg_state(t) & 3u) << 3) | (track_audible(t) ? 0u : 32u) | (nopat ? 64u : 0u));
        o[1] = (uint8_t)(grp | ((fam < SQ_ROLES ? fam : 0u) << 2) | (!nopat && !pattern_empty(t, pat) ? 32u : 0u)
                         | ((rg_rest & (1u << t)) ? 64u : 0u));                    /* (0.45: it rests) */
        o[2] = (uint8_t)((c->length ? c->length - 1u : 0u) & 63u);
        o[3] = (uint8_t)(c->start & 63u);
        o[4] = (uint8_t)(c->division & 127u);
        o[5] = (uint8_t)(PEN(t) & 127u);
        rg_tr_i++;
        return 1u;
    }
    rg_tr_buf[0] = rg_gen;
    for (i = 0; i < sizeof rg_tr_buf; i++) sum = (sum ^ rg_tr_buf[i]) * 16777619u;
    if (sum == 1u) sum = 2u;
    if (sum == rg_tracce_sum) { rg_tracce_due = 0u; rg_tr_i = 0u; return 0u; }
    q = sx_head(SX_TRACCE);
    memcpy(q, rg_tr_buf, sizeof rg_tr_buf); q += sizeof rg_tr_buf;
    *q++ = 0xF7u;
    if (sysex_try_send(sx_out, (uint32_t)(q - sx_out)) == 0) { rg_tracce_sum = sum; rg_tracce_due = 0u; rg_tr_i = 0u; }
    return 1u;
}
/* LEGGI: a pattern asked for. One goes at a time: a new one takes the place of the one going */
static void rg_leggi_in(const uint8_t *p, uint32_t n)
{
    uint8_t t, pt;
    if (n < 2u) return;
    t = p[0];
    pt = (uint8_t)(p[1] == 127u && t < SQ_TRACKS ? tr[t].pattern : p[1]);
    if (t >= SQ_TRACKS || pt >= SQ_PATTERNS || track_tape(t)) {          /* it cannot be read: CNT 0 */
        uint8_t *q = sx_head(SX_PATTERN);
        *q++ = (uint8_t)(t & 127u); *q++ = (uint8_t)(p[1] & 127u); *q++ = 0u; *q++ = 0u; *q++ = (uint8_t)sizeof(sq_step_t);
        *q++ = 0u; *q++ = 0u; *q++ = 0u; *q++ = 0u; *q++ = 0xF7u;
        sysex_try_send(sx_out, (uint32_t)(q - sx_out));
        return;
    }
    rgr_on = 1u; rgr_t = t; rgr_p = pt; rgr_idx = 0u;
    rgr_ms = fm1_ms - RD_GAP_MS;
}
#define RD_BYTES ((uint32_t)SQ_STEPS * (uint32_t)sizeof(sq_step_t) + (uint32_t)sizeof(sq_thpat_t))
#define RD_CNT ((RD_BYTES + RD_PIECE - 1u) / RD_PIECE)
static uint8_t rg_read_service(void)                     /* 1: a piece went, or waits its turn (nothing else goes this pass) */
{
    uint8_t buf[RD_PIECE], *q, *d;
    const sq_track_cfg_t *c;
    uint32_t off, k, i, sum = 0u;
    if (!rgr_on) return 0u;
    if ((uint32_t)(fm1_ms - rgr_ms) < RD_GAP_MS || !sysex_ring_empty()) return 1u;
    c = &project.track[rgr_t];
    off = (uint32_t)rgr_idx * RD_PIECE;
    k = RD_BYTES - off; if (k > RD_PIECE) k = RD_PIECE;
    for (i = 0; i < k; i++) {
        uint32_t o = off + i, steps = (uint32_t)SQ_STEPS * (uint32_t)sizeof(sq_step_t);
        buf[i] = o < steps ? ((const uint8_t *)project.step[rgr_t][rgr_p])[o] : ((const uint8_t *)&project.th.pat[rgr_t][rgr_p])[o - steps];
    }
    q = sx_head(SX_PATTERN);
    *q++ = rgr_t; *q++ = rgr_p; *q++ = rgr_idx; *q++ = (uint8_t)RD_CNT; *q++ = (uint8_t)sizeof(sq_step_t);
    *q++ = (uint8_t)(c->start & 63u); *q++ = (uint8_t)(c->length & 127u); *q++ = (uint8_t)(c->division & 127u);
    d = q;
    q += sx_pack7(buf, k, q);
    while (d < q) sum += *d++;
    *q++ = (uint8_t)(sum & 127u);
    *q++ = 0xF7u;
    if (sysex_try_send(sx_out, (uint32_t)(q - sx_out)) == 0) {
        rgr_ms = fm1_ms;
        if (++rgr_idx >= RD_CNT) rgr_on = 0u;
    }
    return 1u;
}
static void rg_esito_drop(void)                          /* the oldest ESITO goes (it was sent, or there is no room) */
{
    uint8_t i, k;
    if (!rg_esito_n) return;
    for (i = 1; i < rg_esito_n; i++) for (k = 0; k < 3u; k++) rg_esito[i - 1u][k] = rg_esito[i][k];
    rg_esito_n--;
}
static void rg_esito_put(uint8_t kind, uint8_t a, uint8_t code)
{
    if (rg_esito_n >= 4u) rg_esito_drop();                                                  /* (full: the oldest is not said) */
    rg_esito[rg_esito_n][0] = (uint8_t)(kind & 127u); rg_esito[rg_esito_n][1] = (uint8_t)(a & 127u); rg_esito[rg_esito_n][2] = code;
    rg_esito_n++;
}
static uint8_t rg_will_play(uint8_t t)                   /* the track after the queue has run: in or out */
{
    if (sq_queue_find(&vg_q, SQ_MV_OUT, t) >= 0) return 0u;
    if (sq_queue_find(&vg_q, SQ_MV_IN, t) >= 0) return 1u;
    return (uint8_t)(vg_state(t) == SQ_TS_IN);
}
/* which tracks are out because a SEZIONE took them out: an OUT of its own that is not in the queue any more has run
 * (the track is out) or was taken back; a track that is not out any more - a SEZIONE, a DROP, the hands brought it in -
 * is nobody's. Looked at on every bar line (after the queue has run) and before a SEZIONE is taken */
static void rg_sez_sync(void)
{
    uint8_t t;
    uint16_t keep = vg_mutes_to_keep(), rest = rg_rest;
    for (t = 0; t < SQ_TRACKS; t++) {
        uint16_t bit = (uint16_t)(1u << t);
        if ((rg_sez_pend & bit) && sq_queue_find(&vg_q, SQ_MV_OUT, t) < 0) {
            rg_sez_pend &= (uint16_t)~bit;
            if (vg_state(t) == SQ_TS_OUT) rg_sez_out |= bit;
        }
        /* 0.45: a RIPOSO's OUT that is not in the queue any more has run (vg_run_queue: the track rests) or was taken
         * back; a track that rests and is not out any more - an IN, the hands' DROP, a mute taken off by hand - rests no
         * more. A track that rests, or is about to, and that a SEZIONE holds out stays that section's until it plays */
        if ((rg_rest_pend & bit) && sq_queue_find(&vg_q, SQ_MV_OUT, t) < 0) {
            rg_rest_pend &= (uint16_t)~bit;
            if (vg_state(t) == SQ_TS_OUT) rg_rest |= bit;
        }
        if ((rg_rest & bit) && (vg_state(t) != SQ_TS_OUT || !(keep & bit))) rg_rest &= (uint16_t)~bit;
        if ((rg_sez_out & bit) && vg_state(t) != SQ_TS_OUT && !(rg_rest_pend & bit)) rg_sez_out &= (uint16_t)~bit;
    }
    if (rest != rg_rest) rg_tracce_due = 1u;
}
/* 0.45: a DROP has run (vg_run_queue): no section holds a voice that rests any more - the Pi may wake it */
static void rg_dropped(void) { rg_sez_out &= (uint16_t)~(rg_rest | rg_rest_pend); }
static uint8_t rg_section_rests(uint32_t t);
/* 0.45: a phrase boundary, the queue has run. A REST LASTS AS LONG AS THE REGISTA KEEPS IT - VIGORE's 126 for the phrase
 * to come, a phrase at a time; a RIPOSO keeps the boundary it runs at by itself. A track that rests and that nobody told
 * to rest on comes back in as it was, at full voice: a bridge started again, a garden switched off, a Pi unplugged
 * leave nobody out. If a SEZIONE keeps its group out it stays out with it - that section's from now on, back when the
 * group is. While a solo is on: not now (a track that comes in ends a solo, and the solo is the player's) - looked at
 * again at the next boundary */
static void rg_rest_boundary(void)
{
    uint8_t t;
    for (t = 0; t < SQ_TRACKS; t++) {
        uint16_t bit = (uint16_t)(1u << t);
        if (!(rg_rest & bit) || (rg_rest_keep & bit)) continue;
        if (vg_state(t) == SQ_TS_OUT && solo_mask) continue;
        rg_rest &= (uint16_t)~bit;
        rg_tracce_due = 1u;
        if (vg_state(t) != SQ_TS_OUT) continue;
        if (rg_section_rests(t)) { rg_sez_out |= bit; continue; }
        vg_enter(t, tr[t].pattern);
        vg_msg_t("", t, " BACK: ITS REST IS OVER");
    }
    rg_rest_keep = 0u;
}
static uint8_t rg_group_of(uint32_t t)
{
    return track_drum(t) ? (uint8_t)SQ_TG_DRUMS : sq_role_family(project.track[t].role) == SQ_ROLE_BASS ? (uint8_t)SQ_TG_BASS : (uint8_t)SQ_TG_MELODIC;
}
/* ... a SEZIONE keeps the group of track t out: a track of that group is out by its doing, or about to be, and nothing
 * in the queue brings it back (the section that ends at the boundary holds nobody any more). 0.47.1: a DROP that waits in
 * the queue brings every one back: the section that is on ends with it, and only one asked for after it - its OUTs wait -
 * holds its group at that boundary. (Until 0.47.0 the garden's voices that rested since before a GROOVE were refused
 * there: the pilot's first DROP landed without them) */
static uint8_t rg_section_rests(uint32_t t)
{
    uint8_t g = rg_group_of(t), k;
    uint16_t held = (uint16_t)(sq_queue_find(&vg_q, SQ_MV_DROP, 0u) >= 0 ? rg_sez_pend : (rg_sez_out | rg_sez_pend));
    for (k = 0; held && k < SQ_TRACKS; k++) if ((held & (1u << k)) && rg_group_of(k) == g && !rg_will_play(k)) return 1u;
    return 0u;
}
/* a pattern launched on track t (the keys, a pad, the remote, the tablet, the Pi's editor): the SWAP or the IN a MOSSA
 * of the Pi's had put in the queue for that track (`rg_qpat`: its pattern + 1) gives way - the last word is the
 * player's. A child of the garden's stays where it is, the track's proposal */
static void rg_hand_launch(uint8_t t, uint8_t p)
{
    static const uint8_t KINDS[2] = {SQ_MV_SWAP, SQ_MV_IN};
    uint8_t k;
    vg_vig_hand(t);                                      /* 0.45: (what a hand launches plays at full voice) */
    if (t >= SQ_TRACKS || !rg_qpat[t]) return;
    for (k = 0; k < 2u; k++) {
        int i = sq_queue_find(&vg_q, KINDS[k], t);
        if (i >= 0 && vg_q.m[i].b == rg_qpat[t] - 1u && vg_q.m[i].b != p) {
            sq_queue_remove(&vg_q, (uint32_t)i);
            ui_dirty = grid_dirty = 1u;
        }
    }
    rg_qpat[t] = 0u;
}
/* MOSSA: a move into the journey's queue, as the hands queue it (vg_track_queue, vg_black) */
static void rg_mossa_in(const uint8_t *p, uint32_t n)
{
    uint8_t kind, a, b, code = 3u;
    uint32_t t;
    if (n < 3u) return;
    kind = p[0]; a = p[1]; b = p[2];
    switch (kind) {
    case SQ_MV_IN: case SQ_MV_SWAP:                      /* B: the pattern, 127 the track's proposal. An empty pattern: ESITO 2
                                                          * (a track would come in silent: what the Pi knew of it is old) */
        if (a < SQ_TRACKS && (b < SQ_PATTERNS || b == 127u)) {
            uint8_t pt = b == 127u ? vg_prop[a] : b;
            if (pt >= SQ_PATTERNS || track_tape(a) || pattern_empty(a, pt)) code = 2u;
            else if (tr[a].pending_pattern < SQ_PATTERNS && tr[a].pending_pattern != pt) code = 1u;   /* (a launch waits there: the player's) */
            else if (sq_queue_find(&vg_q, SQ_MV_OUT, a) >= 0) code = 1u;   /* (the track goes out at the boundary - the hands, the pilot's
                                                                            * section: a SWAP after the OUT would bring it back in) */
            else if (!rg_will_play(a) && rg_section_rests(a)) code = 1u;   /* 0.45: (a SEZIONE keeps its group out and nothing
                                                                            * brings the track in: not now - the silence is the pilot's) */
            else if (vg_queue(kind, a, pt)) code = 1u;
            else { code = 0u; rg_qpat[a] = (uint8_t)(pt + 1u); }
        }
        break;
    case SQ_MV_OUT:
        if (a < SQ_TRACKS) {
            uint16_t bit = (uint16_t)(1u << a);
            rg_sez_sync();
            if ((rg_rest & bit) && vg_state(a) == SQ_TS_OUT && sq_queue_find(&vg_q, SQ_MV_IN, a) < 0 && sq_queue_find(&vg_q, SQ_MV_SWAP, a) < 0) {
                /* 0.45: a track that rests: it is out, and from now it rests no more - nobody wakes it (a set that ends) */
                rg_rest &= (uint16_t)~bit; rg_rest_keep &= (uint16_t)~bit;
                rg_tracce_due = 1u; code = 0u;
            } else code = vg_queue(kind, a, 0u) ? 1u : 0u;
        }
        break;
    case SQ_MV_BREAK:
        if ((a < SQ_TRACKS || a == 127u) && (b == 1u || b == 2u || b == 4u)) code = vg_queue(kind, a == 127u ? 255u : a, b) ? 1u : 0u;
        break;
    case SQ_MV_FILL: case SQ_MV_RISER: case SQ_MV_DROP: case SQ_MV_THIN: case SQ_MV_SWELL:
        /* (0.45: the regista's DROP and SWELL say so - B 1: they leave a voice that rests asleep) */
        code = vg_queue(kind, 0u, (uint8_t)(kind == SQ_MV_DROP || kind == SQ_MV_SWELL ? 1u : 0u)) ? 1u : 0u;
        break;
    case SQ_MV_ENERGY:
        if (a <= 100u) {
            code = vg_queue(kind, a, 0u) ? 1u : 0u;
            if (!code && rg_energy_own == 255u) rg_energy_own = project.viaggio.energy;   /* 0.46.1: (ENERGIA, below) */
        }
        break;
    case RG_MV_SEZIONE:                                  /* the groups of A play: the others' tracks out, and the tracks of these
                                                          * that a SEZIONE had taken out back in - not the ones the hands took out */
        if (a >= 1u && a <= 7u) {
            code = 0u;
            rg_sez_sync();
            for (t = 0; t < SQ_TRACKS; t++) {
                uint8_t g = rg_group_of(t);
                uint8_t plays = (uint8_t)((a >> g) & 1u), st = vg_state((uint32_t)t), k;
                uint16_t bit = (uint16_t)(1u << t);
                if (st != SQ_TS_IN && st != SQ_TS_OUT) continue;
                if ((rg_rest | rg_rest_pend) & bit) {        /* 0.45: a voice that rests (or is about to) is not the section's to
                                                              * bring in - but it is its section's: held out while the group is */
                    if (plays) rg_sez_out &= (uint16_t)~bit; else rg_sez_out |= bit;
                    continue;
                }
                if (plays && !((rg_sez_out | rg_sez_pend) & bit)) continue;   /* (in already, or out by the hands: as it is) */
                /* what the queue makes of the track already: one going out is out, one coming in is in. An IN takes an
                 * OUT that waits out of the queue, and the other way (sq_queue_push): looked at again, once */
                for (k = 0; k < 2u && rg_will_play((uint8_t)t) != plays; k++) {
                    if (vg_queue(plays ? SQ_MV_IN : SQ_MV_OUT, (uint8_t)t, plays ? tr[t].pattern : 0u)) { code = 1u; break; }
                    if (!plays && sq_queue_find(&vg_q, SQ_MV_OUT, (uint8_t)t) >= 0) rg_sez_pend |= bit;
                    if (plays && sq_queue_find(&vg_q, SQ_MV_IN, (uint8_t)t) >= 0) rg_sez_in |= bit;   /* 0.46.1: (its own IN: the track
                                                                  * comes in as it is at the boundary - vg_run_queue) */
                }
                if (plays) rg_sez_pend &= (uint16_t)~bit;    /* (its own OUT that waited is out of the queue) */
            }
            {   /* "QUEUED: DRUMS + BASS PLAY" */
                char *m = msg_buf;
                uint8_t g, k = 0u;
                m = put_s(m, "QUEUED: ");
                if (a == 7u) m = put_s(m, "ALL");
                else for (g = 0; g < 3u; g++) if ((a >> g) & 1u) { if (k++) m = put_s(m, " + "); m = put_s(m, tgroup_name(g)); }
                m = put_s(m, a == 7u || k > 1u || a == 1u ? " PLAY" : " PLAYS"); finish(m);
                status_msg(msg_buf);
            }
        }
        break;
    case RG_MV_STOP:
        if (a <= 1u) { code = (uint8_t)(playing ? 0u : 1u); if (playing && stop_at_bar != a) stop_bar_toggle(); }
        break;
    case RG_MV_TIENI:
        if (a < SQ_TRACKS && b < SQ_PATTERNS) {
            code = 0u;
            rg_made[a] &= (uint8_t)~(1u << b);
            rg_fresh[a] &= (uint8_t)~(1u << b);
        }
        break;
    case RG_MV_ADESSO:                                   /* the queue at the next bar (stopped: at once), as NOW; nothing queued: nothing to do */
        code = 0u;
        if (vg_q.n) vg_now_tap();
        rg_sez_sync();                                   /* (stopped: the queue has run) */
        break;
    case RG_MV_ENERGIA:                                  /* the energy from now, as the remote's and the grid's (the move ENERGY: at the boundary) */
        /* 0.46.1, protocol 6: THE ENERGY IS LENT. The first time the regista sets the energy (this, its ENERGY, its own DROP)
         * the FM-1 keeps the one the player had - and, while the regista has it, whatever the hands set since (the knob, the
         * grid, the remote); A 127 GIVES IT BACK, from now (nothing kept: nothing done). Until 0.46.0 a piece the pilot had
         * ended left the energy where its last section had put it: at 0 after an OUTRO */
        if (a <= 100u) {
            uint8_t own = rg_energy_own != 255u ? rg_energy_own : project.viaggio.energy;
            code = 0u; vg_energy_set(a); rg_energy_own = own;
        } else if (a == 127u) {
            code = 0u;
            if (rg_energy_own != 255u) { uint8_t own = rg_energy_own; rg_energy_own = 255u; vg_energy_set(own); }
        }
        break;
    case RG_MV_RIPOSO:                                   /* 0.45: the track goes out and RESTS (out already: it rests from now) */
        if (a < SQ_TRACKS) {
            uint16_t bit = (uint16_t)(1u << a);
            rg_sez_sync();
            if (vg_state(a) == SQ_TS_OUT && sq_queue_find(&vg_q, SQ_MV_IN, a) < 0 && sq_queue_find(&vg_q, SQ_MV_SWAP, a) < 0) {
                code = 0u; rg_rest |= bit; rg_tracce_due = 1u;
            } else if (vg_state(a) == SQ_TS_IN) {
                code = vg_queue(SQ_MV_OUT, a, 0u) ? 1u : 0u;
                if (!code && sq_queue_find(&vg_q, SQ_MV_OUT, a) >= 0) rg_rest_pend |= bit;
            } else code = 1u;                            /* (nothing plays there) */
            if (!code) rg_rest_keep |= bit;              /* (it rests through the boundary to come: after it, as long as 5B says so) */
        }
        break;
    case RG_MV_DIMMI:                                    /* 0.46.1: SAY IT AGAIN - a bridge that has just started (the page's "Riavvia il
                                                          * grid", a Launchpad's cable) knows nothing: STATO and TRACCE go once more,
                                                          * playing or stopped, whatever was sent last. Until 0.46.0 only the first
                                                          * regista after the FM-1 was switched on was told; the next one heard a STATO
                                                          * at the next bar line and the tracks only when one of them changed - its
                                                          * garden stood still until then */
        code = 0u;
        rg_stato_due = 1u; rg_tracce_due = 1u; rg_tracce_sum = 1u;
        break;
    case RG_MV_PROPONI:                                  /* 0.45: the journey's own proposal for the track's role - into an empty pattern only */
        if (a < SQ_TRACKS) {
            uint8_t was = vg_tira_n[a], pt;
            code = 1u;
            if (track_tape(a) || track_break(a) || !pattern_empty(a, vg_free_pattern(a))) break;
            vg_tira(a, 0u);
            pt = vg_prop[a];
            if (vg_tira_n[a] != was && pt < SQ_PATTERNS && !pattern_empty(a, pt)) {
                rg_made[a] |= (uint8_t)(1u << pt);       /* (the regista's own place: one that never played gives way to its next) */
                rg_fresh[a] |= (uint8_t)(1u << pt);
                rg_tracce_due = 1u;
                code = (uint8_t)(64u | pt);
            }
        }
        break;
    default: break;
    }
    rg_esito_put(kind, a, code);
}
/* 0.45 VIGORE: every track's vigour for the phrase to come (127: as it is) - at the boundary; stopped: at once */
static void rg_vigore_in(const uint8_t *p, uint32_t n)
{
    uint32_t t;
    if (n < SQ_TRACKS) return;
    for (t = 0; t < SQ_TRACKS; t++) {
        if (p[t] == 126u) { rg_rest_keep |= (uint16_t)(1u << t); continue; }   /* (it rests on: rg_rest_boundary) */
        if (p[t] >= 127u) continue;
        if (playing && vg_on()) vg_vig_next[t] = (uint8_t)(p[t] + 1u);
        else { vg_vig_take(t, p[t]); vg_vig_from[t] = vg_vig_cur[t] = vg_vig_to[t]; }
    }
    if (!playing || !vg_on()) vg_energy_apply(vg_energy_cur);
}

/* the SysEx of the regista that come in (sagga_store.c: app_sysex) */
static void regia_sysex_in(uint8_t cmd, const uint8_t *p, uint32_t n)
{
    if (!rg_active) { rg_active = 1u; rg_stato_due = 1u; rg_tracce_due = 1u; rg_tracce_sum = 1u; }
    if (cmd == SX_FRASE) rg_frase_in(p, n);
    else if (cmd == SX_REGIA_LED) rg_regia_led_in(p, n);
    else if (cmd == SX_LEGGI) rg_leggi_in(p, n);
    else if (cmd == SX_MOSSA) rg_mossa_in(p, n);
    else if (cmd == SX_VIGORE) rg_vigore_in(p, n);       /* 0.45 */
}

/* every bar line (dinghy.c: seq_clock_tick): the phrase that waited, a STATO */
static void regia_bar(void)
{
    uint8_t t;
    rg_bar++;
    for (t = 0; rg_frase_wait && t < SQ_TRACKS; t++) if (rg_frase_wait & (1u << t)) rg_frase_apply(t);   /* (0.43: every track's) */
    rg_stato_due = 1u;
    rg_tracce_due = 1u;                                  /* 0.44 */
    for (t = 0; t < SQ_TRACKS; t++)                      /* (a MOSSA's SWAP or IN that is not in the queue any more: it ran, or was cancelled) */
        if (rg_qpat[t] && sq_queue_find(&vg_q, SQ_MV_SWAP, t) < 0 && sq_queue_find(&vg_q, SQ_MV_IN, t) < 0) rg_qpat[t] = 0u;
    for (t = 0; rg_sez_in && t < SQ_TRACKS; t++)         /* 0.46.1: (... and a SEZIONE's IN) */
        if ((rg_sez_in & (1u << t)) && sq_queue_find(&vg_q, SQ_MV_IN, t) < 0) rg_sez_in &= (uint16_t)~(1u << t);
    rg_sez_sync();
}
static void regia_transport_start(void) { rg_bar = 0u; rg_stato_due = 1u; rg_tracce_due = 1u; }
/* 0.46.1: THE STOP IS SAID. Until 0.46.0 no STATO came when the transport stopped (the next one came with the next PLAY,
 * or a scene): the Pi's garden went on believing the music played - its page said so, and its humus was not written
 * "when the music stops" - and the pilot found out by the silence, two bars and a half later */
static void regia_transport_stop(void) { rg_stato_due = 1u; rg_tracce_due = 1u; }

/* every pass: what waits to go out, one frame a pass */
static void regia_service(void)
{
    uint8_t ch = 255u;
    int8_t deg;
    uint8_t col;
    if (!rg_active) { rg_touched = 0u; rg_key_pend = 255u; rg_stato_due = 0u; rg_tracce_due = 0u; rgr_on = 0u; rg_esito_n = 0u; return; }   /* no regista: silence */
    if (harm_now(&deg, &col)) ch = (uint8_t)(deg + 64);
    if (scene_cursor != rg_last_scene || snap_cur != rg_last_snap || ch != rg_last_chord) {
        rg_last_scene = scene_cursor; rg_last_snap = snap_cur; rg_last_chord = ch;
        rg_stato_due = 1u;
        rg_tracce_due = 1u;                             /* 0.44: (a scene: other patterns) */
    }
    if (rg_esito_n) {                                   /* 0.44: what a MOSSA came to */
        if (rg_send3(SX_ESITO, rg_esito[0][0], rg_esito[0][1], rg_esito[0][2]) == 0) rg_esito_drop();
        return;
    }
    if (rg_risp_mask) {                                 /* (0.43: a track's each) */
        uint8_t t;
        for (t = 0; t < SQ_TRACKS; t++) if (rg_risp_mask & (1u << t)) { if (rg_send1(SX_RISPOSTA, t, rg_risp_code[t], 2u) == 0) rg_risp_mask &= (uint16_t)~(1u << t); return; }
    }
    if (rg_key_pend < 32u) { if (rg_send1(SX_REGIA_KEY, rg_key_pend, 0u, 1u) == 0) rg_key_pend = 255u; return; }
    if (rg_touched) {
        uint8_t t;
        for (t = 0; t < SQ_TRACKS; t++) if (rg_touched & (1u << t)) { if (rg_send1(SX_TOCCATA, t, 0u, 1u) == 0) rg_touched &= (uint16_t)~(1u << t); return; }
    }
    if (!playing && (uint32_t)(fm1_ms - rg_tracce_ms) >= 500u) { rg_tracce_ms = fm1_ms; rg_tracce_due = 1u; }   /* 0.44: stopped, no bar line
                                                         * comes: a look at the tracks twice a second (sent when they changed) */
    if (rg_stato_due) { rg_stato_send(); return; }      /* (the STATO of a bar first, at its time as ever) */
    if (rg_tracce_due && rg_tracce_step()) return;      /* 0.44: then a look at the tracks: a TRACCE if they changed */
    rg_read_service();                                  /* 0.44: a PATTERN's next piece, when nothing else waits */
}
