/* SPDX-License-Identifier: GPL-3.0-only
 * SAGGA SEQ 0.14: a project image (.sgq) <-> what the web editor reads and writes, built with the firmware's own core.
 * 0.15: the project's name (ext name, 16 characters as numbers), the GROOVE (chain groove / groove_amt), the TAPE
 * tracks' events (read: "tape"; a patch: the tape lines below) and their loop (track tape_bars / tape_quant).
 * 0.19: the MIDI FX chain of each track (mfxc on: a bit per effect, 1 << SQ_MFX_*; amt / time / fb [effect - 1]); the
 * track's mfx .. mfx_fb are its first, set by sanitize (a patch of them alone is undone).
 * 0.20: the five new MIDI FX and the order of the nine (mfxd on: a bit per new effect, 1 << (SQ_MFX_* - 5); order: the
 * nine effects; amt / time / fb [effect - 5]); each LFO's envelope (lfoe a d s r); the MOD MATRIX (mod src src_i dst
 * dst_i amt).
 * 0.23: the THEORY engines - th (src: 1 the patterns are MADE; seed: the next one, 0-998) and thp, what the engines know
 * of each pattern they made (index: track * 8 + pattern; style 0: not theirs, else the style + 1 with the length in bits
 * 5-6; seed, func, var, vary, energy). The editor shows it and forgets it (style 0) when it empties or moves a pattern.
 * 0.24: the COPIES - a step's flag 64 says it is one (the pattern going round again in a track longer than it, or the
 * mark of a pattern's end after the loop: sagga_seq_core.h). A patch is put in order as the FM-1 would: a track whose
 * length (or loop start) changes has its eight patterns FIT it (sq_row_fit: copies made, taken away, the mark); a
 * pattern whose own steps change has its copies made again; a pattern with a COPY changed keeps all its copies as
 * steps (flag 64 off). The editor only shows them.
 * 0.25: THE METRE - metre (bar_steps: the bar in 16ths, 3-32, 0 = sixteen; bar_beats 0-3: the four bytes of the mask of
 * the steps that begin a beat, low byte first, all 0 = the usual way) - put right by sanitize; "metre_now" says what it
 * is (steps, beats, sig, split, id) and names.metre every way every bar divides ([mask, sig, split] by the bar's
 * steps). A patch of the bar alone moves no track: the editor writes the lengths it wants with it. thp has the metre a
 * pattern of the engines was made in (metre: 0 = 4/4). A TAPE's loop is bars of the metre (tape_len).
 * 0.26: ext has THE CLICK (click 0 off / 1 while recording / 2 while it plays; count_in 0-2 bars; click_out 0 the
 * FM-1's own sound, else the MIDI channel; click_note; click_level 1-10) and the SCENES' METRES (scene_metre_on;
 * scene_metre[scene]: 0 the scene leaves the metre alone, else the metre's number + 1). kb_mode goes to 4 (3 CHORDS,
 * 4 CHORDS below C3), a track's follow_mode to 4 (SMOOTH). thp: style's bit 7 (128) says the pattern was made IN the
 * bar of its metre (its length bits: one, two, four bars of it), vary's bit 7 that its answers have notes - a patch
 * that moves a pattern's record moves them with it.
 * 0.27: ext evo_ret, EVOLVE's RETURN + 1 (1-101: 0 % - 100 % of the way back to the seed; 0: not set, DRIFT's switch
 *   says which).
 * 0.28: twelve tracks (track, chain, mfxc, mfxd 0-11; thp 0-95; a step "t,p,s" with t 0-11), a step's notes six (note
 *   0-5), the lanes eight (lane 0-7; a track's lane_cc / lane_base / lane_flags / lane_hi 0-7). Every size is the core's:
 *   the schema says them. A project of 0.27 or before is read with its first twelve tracks.
 *
 *   sagga_sgqjson read IN.sgq                    the project as JSON on stdout: every field the editor knows, by name;
 *                                                the steps only where they differ from a new project's (sparse), the
 *                                                schema (each group's fields, sizes, signs) and a new project's step
 *   sagga_sgqjson apply BASE.sgq|new|set PATCH OUT.sgq   BASE (or a blank project, or the set) with the changes of PATCH, put through
 *                                                the firmware's sanitize, written as an image: what the FM-1 loads
 *   sagga_sgqjson new OUT.sgq                    a blank project (what an image is read onto: track N on channel N)
 *   sagga_sgqjson set OUT.sgq                    0.47: a NEW PROJECT as the FM-1 makes it, the set (project_set below);
 *                                                apply takes "set" as BASE too: the page's Nuovo
 *   sagga_sgqjson patterns IN.sgq T,P ...        0.36: patterns as the FM-1 holds them (raw, hex), for the editor to send
 *                                                into the project that plays (cmd_patterns)
 *
 * A PATCH is text, a change a line:   GROUP INDEXES FIELD ELEM VALUE
 *   GROUP    project key track step scene lfo lfox chain song song_e live ext mfxc mfxd lfoe mod th thp metre (and tape, below)
 *   INDEXES  "-" for project / song / live / ext, else the index (track, scene ...), "t,p,s" for a step
 *   FIELD    a field of the group (the names of the C structs); ELEM: "-", or which element of an array field
 *   VALUE    an integer in the field's type (u8, s8, u16)
 * e.g.  project - bpm - 140  /  track 3 length - 32  /  step 3,0,12 note 0 60  /  song_e 5 bars - 8
 * 0.15, the TAPE tracks' events (a track's are all written again when one changes):
 *   tape T clear - 0              track T's events gone
 *   tape T,ON,DUR,NOTE add - VEL  an event: ON and DUR in tape ticks (384 a beat), the loop's (track tape_bars) taken
 *                                 when it is checked, after the whole patch: one that does not fit is dropped
 * The editor never builds an image: the layout is this program's (offsetof), the limits are sanitize's. The
 * snapshots and VIAGGIO are not touched by a patch: they stay as BASE has them.
 * Exit: 0 done, 1 bad arguments, 2 cannot read / not a project, 3 cannot write, 4 a patch line not understood (its
 * number and why on stderr; nothing is written). */
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sagga_seq_core.h"
#include "sagga_beats.h"

static sq_project_t proj, blank;
static uint8_t img[1u << 16];

/* 0.47: THE SET - the project the FM-1's own NEW PROJECT makes (firmware/src/sagga_gen.c: project_std, then
 * std_genre_roles in the genre a blank project has). Until 0.46 the page's Nuovo was the blank image the core reads
 * projects onto: sixteen steps, track N on channel N, no instrument - not what the FM-1 starts from, and BEAT, KIT and
 * BAND had no home to write on. This is those two functions for a project with nothing written (the home of class cl is
 * track cl + 1: the kick 1, the snare's 2, the hat 3, the percussion 4, the top 5, the bass 6, the second bass 7, the
 * lead 8, the chords 9, the pad 10, the arp 11, a spare 12), each instrument on the channel it has there. The
 * simulator's tests hold the two together: the FM-1's new project, exported, is this one field for field
 * (tests/sagga_sim_tests.py) */
static void project_set(sq_project_t *p)
{
    static const uint8_t ROLE[11] = {SQ_ROLE_KICK, SQ_ROLE_SNARE, SQ_ROLE_HAT, SQ_ROLE_PERC, SQ_ROLE_OHAT, SQ_ROLE_BASS,
        SQ_ROLE_SUB, SQ_ROLE_LEAD, SQ_ROLE_CHORD, SQ_ROLE_PAD, SQ_ROLE_ARP};
    static const uint8_t CHANNEL[SQ_TRACKS] = {0u, 3u, 4u, 5u, 6u, 1u, 2u, 7u, 8u, 9u, 10u, 11u};
    static const uint8_t CLASS[SQ_ROLE_COUNT] = {255u, 0u /* KICK */, 1u /* SNARE */, 2u /* HAT */, 3u /* PERC */, 5u /* BASS */,
        8u /* CHORD */, 10u /* ARP */, 1u /* CLAP */, 4u /* OPEN HAT */, 4u /* RIDE */, 3u /* SHAKER */, 3u /* CONGA */, 3u /* TOM */,
        1u /* RIM */, 4u /* CRASH */, 3u /* COWBELL */, 6u /* RUMBLE */, 6u /* SUB */, 6u /* LOG DRUM */, 8u /* STAB */, 9u /* PAD */,
        8u /* PIANO */, 7u /* LEAD */, 7u /* VOX */, 7u /* BALAFON */};
    uint32_t t;
    uint8_t cl;
    sq_project_init(p);
    for (t = 0; t < SQ_TRACKS; t++) {
        sq_track_cfg_t *c = &p->track[t];
        c->length = 32u;
        c->role = t < 11u ? ROLE[t] : SQ_ROLE_NONE;
        c->channel = CHANNEL[t];
        c->flags = (uint8_t)((c->flags & ~(SQ_TF_SCALE | SQ_TF_DRUM | SQ_TF_FOLLOW)) |
                             (c->role && sq_role_melodic(c->role) ? SQ_TF_SCALE | SQ_TF_FOLLOW : SQ_TF_DRUM));
    }
    p->gen.lib_len = SQ_LL_PHRASE;
    for (cl = 0; cl < 11u; cl++) {                         /* each home named as the genre plays it (techno: the CLAP on 2, the RUMBLE on 7, the STAB on 9) */
        uint8_t parts[SQ_PARTS_MAX], n = sq_genre_parts(p->gen.genre, parts), i, q = 255u;
        for (i = 0; i < n; i++) {
            uint8_t role = sq_func_role(parts[i]);
            if (CLASS[role < SQ_ROLE_COUNT ? role : 0u] != cl) continue;
            if (sq_part_main(p->gen.genre, parts[i])) { q = parts[i]; break; }
            if (q == 255u) q = parts[i];
        }
        p->track[cl].role = q != 255u ? sq_func_role(q) : ROLE[cl];
    }
}

typedef struct { const char *name; uint32_t off; uint8_t size, sign, n; } fd_t;     /* n: elements (1: a scalar) */
typedef struct {
    const char *name;
    uint32_t off;                /* where the group's first element is in sq_project_t */
    uint32_t stride[3];          /* bytes from one index to the next (dims used: those with count > 0) */
    uint32_t count[3];
    const fd_t *f;
    uint32_t nf;
} grp_t;

#define F(T, m, sg)        {#m, (uint32_t)offsetof(T, m), (uint8_t)sizeof(((T *)0)->m), sg, 1u}
#define A(T, m, el, sg, k) {#m, (uint32_t)offsetof(T, m), (uint8_t)sizeof(el), sg, (uint8_t)(k)}
#define NF(a) ((uint32_t)(sizeof a / sizeof a[0]))

static const fd_t F_PROJECT[] = {
    F(sq_project_t, bpm, 0), F(sq_project_t, clock_mode, 0), F(sq_project_t, key_root, 0), F(sq_project_t, key_scale, 0),
    F(sq_project_t, key_shift, 1), F(sq_project_t, key_cur, 0), A(sq_project_t, device, uint8_t, 0, SQ_CHANNELS),
};
static const fd_t F_KEY[] = { F(sq_key_t, root, 0), F(sq_key_t, scale, 0), F(sq_key_t, shift, 1) };
static const fd_t F_TRACK[] = {
    F(sq_track_cfg_t, channel, 0), F(sq_track_cfg_t, length, 0), F(sq_track_cfg_t, start, 0), F(sq_track_cfg_t, division, 0),
    F(sq_track_cfg_t, direction, 0), F(sq_track_cfg_t, transpose, 1), F(sq_track_cfg_t, initial_pattern, 0),
    F(sq_track_cfg_t, chord_mode, 0), F(sq_track_cfg_t, swing, 0), F(sq_track_cfg_t, vel_offset, 1),
    F(sq_track_cfg_t, hum_time, 0), F(sq_track_cfg_t, hum_vel, 0),
    A(sq_track_cfg_t, lane_cc, uint8_t, 0, SQ_LANES), A(sq_track_cfg_t, lane_base, uint8_t, 0, SQ_LANES),
    A(sq_track_cfg_t, lane_flags, uint8_t, 0, SQ_LANES), A(sq_track_cfg_t, lane_hi, uint8_t, 0, SQ_LANES),
    F(sq_track_cfg_t, flags, 0), A(sq_track_cfg_t, plen, uint8_t, 0, 3), F(sq_track_cfg_t, voicing, 0),
    F(sq_track_cfg_t, strum, 1), F(sq_track_cfg_t, mfx, 0), F(sq_track_cfg_t, mfx_amt, 1), F(sq_track_cfg_t, mfx_time, 0),
    F(sq_track_cfg_t, mfx_fb, 0), F(sq_track_cfg_t, euc_pulses, 0), F(sq_track_cfg_t, euc_rot, 0), F(sq_track_cfg_t, algo, 0),
    F(sq_track_cfg_t, algo_a, 0), F(sq_track_cfg_t, algo_b, 0), F(sq_track_cfg_t, algo_c, 0), F(sq_track_cfg_t, pen, 0),
    F(sq_track_cfg_t, role, 0), F(sq_track_cfg_t, chord, 0), F(sq_track_cfg_t, octave, 1), F(sq_track_cfg_t, key_slot, 0),
    F(sq_track_cfg_t, euc_fam, 0), F(sq_track_cfg_t, arp_rate, 0), F(sq_track_cfg_t, arp_flags, 0),
    F(sq_track_cfg_t, delay_ms, 1), F(sq_track_cfg_t, chord_key, 0), F(sq_track_cfg_t, follow_mode, 0),
    F(sq_track_cfg_t, brk_chop, 0), F(sq_track_cfg_t, brk_cfg, 0),
    {"tape_bars", (uint32_t)(offsetof(sq_track_cfg_t, tape) + offsetof(sq_tape_cfg_t, bars)), 1u, 0u, 1u},     /* 0.15 */
    {"tape_quant", (uint32_t)(offsetof(sq_track_cfg_t, tape) + offsetof(sq_tape_cfg_t, quant)), 1u, 0u, 1u},
};
static const fd_t F_STEP[] = {
    A(sq_step_t, note, uint8_t, 0, SQ_POLY), F(sq_step_t, velocity, 0), F(sq_step_t, length, 0), F(sq_step_t, chance, 0),
    F(sq_step_t, ratchet, 0), F(sq_step_t, condition, 0), F(sq_step_t, flags, 0), A(sq_step_t, lane, uint8_t, 0, SQ_LANES),
    F(sq_step_t, nudge, 1), F(sq_step_t, ramp, 1),
};
static const fd_t F_SCENE[] = {
    A(sq_scene_t, pattern, uint8_t, 0, SQ_TRACKS), F(sq_scene_t, mute_mask, 0), A(sq_scene_t, pc, uint8_t, 0, SQ_CHANNELS),
    F(sq_scene_t, key_slot, 0),
};
static const fd_t F_LFO[] = {
    F(sq_lfo_t, enabled, 0), F(sq_lfo_t, shape, 0), F(sq_lfo_t, rate, 0), F(sq_lfo_t, depth, 0), F(sq_lfo_t, center, 0),
    F(sq_lfo_t, phase, 0), F(sq_lfo_t, dest, 0), F(sq_lfo_t, target, 0), F(sq_lfo_t, param, 0), F(sq_lfo_t, flags, 0),
};
static const fd_t F_LFOX[] = {
    F(sq_lfox_t, seq_n, 0), F(sq_lfox_t, seq_every, 0), A(sq_lfox_t, seq_rate, uint8_t, 0, SQ_RSEQ_MAX), F(sq_lfox_t, trig, 0),
};
static const fd_t F_CHAIN[] = {
    F(sq_trackx_t, chain_on, 0), F(sq_trackx_t, chain_n, 0), A(sq_trackx_t, chain_pat, uint8_t, 0, SQ_CHAIN_MAX),
    A(sq_trackx_t, chain_rep, uint8_t, 0, SQ_CHAIN_MAX), F(sq_trackx_t, groove, 0), F(sq_trackx_t, groove_amt, 0),   /* 0.15 GROOVE */
};
static const fd_t F_SONG[] = { F(sq_song_t, len, 0), F(sq_song_t, loop, 0) };
static const fd_t F_SONG_E[] = { F(sq_song_entry_t, scene, 0), F(sq_song_entry_t, bars, 0), F(sq_song_entry_t, bpm, 0) };
static const fd_t F_LIVE[] = {
    F(sq_live_t, quant, 0), F(sq_live_t, mute_q, 0), F(sq_live_t, morph_b, 0), F(sq_live_t, master_fn, 0),
    F(sq_live_t, snap_tempo, 0), F(sq_live_t, remote_mode, 0), A(sq_live_t, mac, int8_t, 1, 4),
    F(sq_live_t, cc_lead_ms, 0), F(sq_live_t, song_tempo, 0), F(sq_live_t, mute_lo, 0), F(sq_live_t, mute_hi, 0),
};
static const fd_t F_MFXC[] = {                                                                                       /* 0.19 */
    F(sq_mfxc_t, on, 0), A(sq_mfxc_t, amt, int8_t, 1, SQ_MFX_N), A(sq_mfxc_t, time, uint8_t, 0, SQ_MFX_N), A(sq_mfxc_t, fb, uint8_t, 0, SQ_MFX_N),
};
static const fd_t F_MFXD[] = {                                                                                       /* 0.20 */
    F(sq_mfxd_t, on, 0), A(sq_mfxd_t, order, uint8_t, 0, SQ_MFX_ALLN), A(sq_mfxd_t, amt, int8_t, 1, SQ_MFX_NEW),
    A(sq_mfxd_t, time, uint8_t, 0, SQ_MFX_NEW), A(sq_mfxd_t, fb, uint8_t, 0, SQ_MFX_NEW),
};
static const fd_t F_LFOE[] = { F(sq_lfoe_t, a, 0), F(sq_lfoe_t, d, 0), F(sq_lfoe_t, s, 0), F(sq_lfoe_t, r, 0) };   /* 0.20 */
static const fd_t F_MOD[] = {                                                                                        /* 0.20 */
    F(sq_mod_t, src, 0), F(sq_mod_t, src_i, 0), F(sq_mod_t, dst, 0), F(sq_mod_t, dst_i, 0), F(sq_mod_t, amt, 1),
};
static const fd_t F_TH[] = { F(sq_theory_t, src, 0), F(sq_theory_t, seed, 0) };                                    /* 0.23 */
static const fd_t F_THP[] = {
    F(sq_thpat_t, seed, 0), F(sq_thpat_t, style, 0), F(sq_thpat_t, func, 0), F(sq_thpat_t, var, 0), F(sq_thpat_t, vary, 0), F(sq_thpat_t, energy, 0),
    F(sq_thpat_t, metre, 0),                                                                                        /* 0.25 */
};
static const fd_t F_METRE[] = { F(sq_gen_t, bar_steps, 0), A(sq_gen_t, bar_beats, uint8_t, 0, 4) };                 /* 0.25 */
static const fd_t F_EXT[] = {
    F(sq_ext_t, motion_bars, 0), F(sq_ext_t, kb_mode, 0), F(sq_ext_t, kb_ch, 0), F(sq_ext_t, in_thru, 0),
    A(sq_ext_t, name, uint8_t, 0, SQ_NAME_LEN),                                                                     /* 0.15 */
    F(sq_ext_t, click, 0), F(sq_ext_t, count_in, 0), F(sq_ext_t, click_out, 0), F(sq_ext_t, click_note, 0),         /* 0.26 THE CLICK */
    F(sq_ext_t, click_level, 0), F(sq_ext_t, scene_metre_on, 0), A(sq_ext_t, scene_metre, uint8_t, 0, SQ_SCENES),   /* 0.26 the scenes' metres */
    F(sq_ext_t, evo_ret, 0),                                                                                        /* 0.27 EVOLVE's RETURN */
};

#define PO(m) ((uint32_t)offsetof(sq_project_t, m))
static const grp_t G[] = {
    {"project", 0u, {0}, {0}, F_PROJECT, NF(F_PROJECT)},
    {"key", PO(key), {sizeof(sq_key_t)}, {SQ_KEYS}, F_KEY, NF(F_KEY)},
    {"track", PO(track), {sizeof(sq_track_cfg_t)}, {SQ_TRACKS}, F_TRACK, NF(F_TRACK)},
    {"scene", PO(scene), {sizeof(sq_scene_t)}, {SQ_SCENES}, F_SCENE, NF(F_SCENE)},
    {"lfo", PO(lfo), {sizeof(sq_lfo_t)}, {SQ_LFOS}, F_LFO, NF(F_LFO)},
    {"lfox", PO(ext) + (uint32_t)offsetof(sq_ext_t, lfo), {sizeof(sq_lfox_t)}, {SQ_LFOS}, F_LFOX, NF(F_LFOX)},
    {"chain", PO(ext) + (uint32_t)offsetof(sq_ext_t, track), {sizeof(sq_trackx_t)}, {SQ_TRACKS}, F_CHAIN, NF(F_CHAIN)},
    {"song", PO(song), {0}, {0}, F_SONG, NF(F_SONG)},
    {"song_e", PO(song) + (uint32_t)offsetof(sq_song_t, e), {sizeof(sq_song_entry_t)}, {SQ_SONG_LEN}, F_SONG_E, NF(F_SONG_E)},
    {"live", PO(live), {0}, {0}, F_LIVE, NF(F_LIVE)},
    {"ext", PO(ext), {0}, {0}, F_EXT, NF(F_EXT)},
    {"mfxc", PO(ext) + (uint32_t)offsetof(sq_ext_t, mfxc), {sizeof(sq_mfxc_t)}, {SQ_TRACKS}, F_MFXC, NF(F_MFXC)},   /* 0.19 the MIDI FX chain */
    {"mfxd", PO(ext) + (uint32_t)offsetof(sq_ext_t, mfxd), {sizeof(sq_mfxd_t)}, {SQ_TRACKS}, F_MFXD, NF(F_MFXD)},   /* 0.20 the new five, the order */
    {"lfoe", PO(ext) + (uint32_t)offsetof(sq_ext_t, lfoe), {sizeof(sq_lfoe_t)}, {SQ_LFOS}, F_LFOE, NF(F_LFOE)},     /* 0.20 the envelopes */
    {"mod", PO(ext) + (uint32_t)offsetof(sq_ext_t, mod), {sizeof(sq_mod_t)}, {SQ_MODS}, F_MOD, NF(F_MOD)},          /* 0.20 the MOD MATRIX */
    {"th", PO(th), {0}, {0}, F_TH, NF(F_TH)},                                                                       /* 0.23 the THEORY engines: the SOURCE, the next seed */
    {"thp", PO(th) + (uint32_t)offsetof(sq_theory_t, pat), {sizeof(sq_thpat_t)}, {SQ_TRACKS * SQ_PATTERNS}, F_THP, NF(F_THP)},   /* ... a pattern's record: track * 8 + pattern */
    {"metre", PO(gen), {0}, {0}, F_METRE, NF(F_METRE)},                                                             /* 0.25 THE METRE: the bar, its beats */
    {"step", PO(step), {sizeof(sq_step_t) * SQ_PATTERNS * SQ_STEPS, sizeof(sq_step_t) * SQ_STEPS, sizeof(sq_step_t)},
     {SQ_TRACKS, SQ_PATTERNS, SQ_STEPS}, F_STEP, NF(F_STEP)},
};
#define NG NF(G)

static int dims(const grp_t *g) { return g->count[2] ? 3 : g->count[1] ? 2 : g->count[0] ? 1 : 0; }

static long get_v(const sq_project_t *p, uint32_t at, const fd_t *f)
{
    const uint8_t *b = (const uint8_t *)p + at;
    if (f->size == 2) { uint16_t v; memcpy(&v, b, 2); return f->sign ? (long)(int16_t)v : (long)v; }
    return f->sign ? (long)(int8_t)*b : (long)*b;
}
static void set_v(sq_project_t *p, uint32_t at, const fd_t *f, long v)
{
    uint8_t *b = (uint8_t *)p + at;
    if (f->size == 2) { uint16_t u = (uint16_t)v; memcpy(b, &u, 2); }
    else *b = (uint8_t)v;
}

static void put_field(const sq_project_t *p, uint32_t base, const fd_t *f)
{
    uint32_t e;
    printf("\"%s\":", f->name);
    if (f->n == 1u) { printf("%ld", get_v(p, base + f->off, f)); return; }
    putchar('[');
    for (e = 0; e < f->n; e++) printf("%s%ld", e ? "," : "", get_v(p, base + f->off + e * f->size, f));
    putchar(']');
}
static void put_elem(const sq_project_t *p, const grp_t *g, uint32_t base)
{
    uint32_t i;
    putchar('{');
    for (i = 0; i < g->nf; i++) { if (i) putchar(','); put_field(p, base, &g->f[i]); }
    putchar('}');
}

/* the core's names of a list, for the editor's menus (the page's own lists - divisions, LFO shapes ... - are the
 * panel's, from dinghy.c: tests/sagga_editor_tests.py checks them) */
static void put_names(const char *key, const char *(*fn)(uint8_t), uint32_t n, int comma)
{
    uint32_t i;
    printf("%s\"%s\":[", comma ? "," : "", key);
    for (i = 0; i < n; i++) {
        const char *s = fn((uint8_t)i);
        putchar(i ? ',' : ' ');
        putchar('"');
        for (; *s; s++) { if (*s == '"' || *s == '\\') putchar('\\'); putchar(*s); }
        putchar('"');
    }
    putchar(']');
}

static int read_image(const char *path, sq_project_t *p)
{
    FILE *f = fopen(path, "rb");
    size_t n;
    if (!f) { fprintf(stderr, "cannot read %s\n", path); return 2; }
    n = fread(img, 1, sizeof img, f);
    fclose(f);
    if (!n || sq_deserialize(p, img, (uint32_t)n)) { fprintf(stderr, "%s is not a SAGGA project image\n", path); return 2; }
    return 0;
}

static int cmd_read(const char *in)
{
    uint32_t gi, i, t, pt, s, first = 1u;
    int r = read_image(in, &proj);
    if (r) return r;
    printf("{\"version\":1,\"tape_n\":%u", (unsigned)proj.tape_n);
    printf(",\"tape_cnt\":[");
    for (t = 0; t < SQ_TRACKS; t++) printf("%s%u", t ? "," : "", (unsigned)proj.tape_cnt[t]);
    printf("],\"tape_len\":[");
    for (t = 0; t < SQ_TRACKS; t++) printf("%s%u", t ? "," : "", (unsigned)sq_tape_len_p(&proj, (uint8_t)t));   /* (0.25: bars of the metre) */
    printf("],\"tape\":[");                                  /* 0.15: [track, on, dur, note, vel], track by track, by start */
    for (t = 0; t < SQ_TRACKS; t++) {
        uint16_t first, cnt;
        uint32_t k;
        sq_tape_range(&proj, (uint8_t)t, &first, &cnt);
        for (k = first; k < (uint32_t)first + cnt; k++) {
            const sq_tape_ev_t *e = &proj.tape_ev[k];
            printf("%s[%u,%u,%u,%u,%u]", k ? "," : "", (unsigned)t, (unsigned)e->on, (unsigned)e->dur, (unsigned)e->note, (unsigned)e->vel);
        }
    }
    printf("],\"snaps\":[");
    for (t = 0; t < SQ_SNAPS; t++) printf("%s%u", t ? "," : "", (unsigned)proj.snap[t].used);
    printf("]");
    printf(",\"schema\":{");
    for (gi = 0; gi < NG; gi++) {
        const grp_t *g = &G[gi];
        printf("%s\"%s\":{\"dims\":[", gi ? "," : "", g->name);
        for (i = 0; i < (uint32_t)dims(g); i++) printf("%s%u", i ? "," : "", (unsigned)g->count[i]);
        printf("],\"fields\":[");
        for (i = 0; i < g->nf; i++) printf("%s[\"%s\",%u,%u,%u]", i ? "," : "", g->f[i].name, g->f[i].size, g->f[i].sign, g->f[i].n);
        printf("]}");
    }
    printf("}");
    for (gi = 0; gi < NG; gi++) {
        const grp_t *g = &G[gi];
        int d = dims(g);
        if (d == 3) continue;
        printf(",\"%s\":", g->name);
        if (d == 0) { put_elem(&proj, g, g->off); continue; }
        putchar('[');
        for (i = 0; i < g->count[0]; i++) { if (i) putchar(','); put_elem(&proj, g, g->off + i * g->stride[0]); }
        putchar(']');
    }
    /* the steps that differ from a new project's (each with its place) */
    printf(",\"step_default\":");
    put_elem(&blank, &G[NG - 1u], G[NG - 1u].off);
    printf(",\"steps\":[");
    for (t = 0; t < SQ_TRACKS; t++)
        for (pt = 0; pt < SQ_PATTERNS; pt++)
            for (s = 0; s < SQ_STEPS; s++) {
                if (!memcmp(&proj.step[t][pt][s], &blank.step[t][pt][s], sizeof(sq_step_t))) continue;
                printf("%s[%u,%u,%u,", first ? "" : ",", (unsigned)t, (unsigned)pt, (unsigned)s);
                put_elem(&proj, &G[NG - 1u], G[NG - 1u].off + t * G[NG - 1u].stride[0] + pt * G[NG - 1u].stride[1] + s * G[NG - 1u].stride[2]);
                putchar(']');
                first = 0u;
            }
    printf("],\"names\":{");
    put_names("role", sq_role_name, SQ_ROLE_COUNT, 0);
    put_names("chord", sq_chord_shape_name, SQ_CH_COUNT, 1);
    put_names("chord_key", sq_chord_key_name, SQ_CK_COUNT, 1);
    put_names("condition", sq_cond_name, SQ_COND_COUNT, 1);
    put_names("scale", sq_scale_long_name, SQ_SCALES, 1);
    put_names("root", sq_root_name, 12u, 1);
    put_names("device", sq_device_name, SQ_DEV_COUNT, 1);
    put_names("euc_fam", sq_rhythm_name, SQ_RF_COUNT, 1);
    put_names("groove", sq_groove_name, SQ_GROOVES, 1);
    printf(",\"metre\":{");                                /* 0.25: every way every bar divides: [mask, "7/8", "2+2+3"] */
    for (i = SQ_BAR_MIN; i <= SQ_BAR_MAX; i++) {
        uint8_t k, n = sq_metre_options((uint8_t)i);
        printf("%s\"%u\":[", i > SQ_BAR_MIN ? "," : "", (unsigned)i);
        for (k = 0; k < n; k++) {
            char sig[8], spl[SQ_SPLIT_TEXT];
            uint32_t m = sq_metre_option((uint8_t)i, k);
            sq_metre_sig((uint8_t)i, m, sig); sq_metre_split((uint8_t)i, m, spl);
            printf("%s[%lu,\"%s\",\"%s\"]", k ? "," : "", (unsigned long)m, sig, spl);
        }
        putchar(']');
    }
    printf("}}");
    {   /* ... and what the project's is */
        char sig[8], spl[SQ_SPLIT_TEXT];
        uint8_t st = sq_bar_steps(&proj.gen);
        uint32_t m = sq_bar_beats(&proj.gen);
        sq_metre_sig(st, m, sig); sq_metre_split(st, m, spl);
        printf(",\"metre_now\":{\"steps\":%u,\"beats\":%lu,\"sig\":\"%s\",\"split\":\"%s\",\"id\":%u}", (unsigned)st, (unsigned long)m, sig, spl,
               (unsigned)sq_metre_id(st, m));
    }
    printf("}\n");
    return 0;
}

static unsigned long tape_far_on, tape_far_dur;      /* the latest start, the longest length a patch's tape lines asked for ... */
static unsigned tape_far_no, tape_far_dno;           /* ... and the lines that did */
/* 0.15: tape T clear - 0  /  tape T,ON,DUR,NOTE add - VEL */
static int tape_line(char **tok, unsigned no)
{
    unsigned long x[4] = {0, 0, 0, 0};
    char *q = tok[1], *e;
    int k, n = !strcmp(tok[2], "add") ? 4 : !strcmp(tok[2], "clear") ? 1 : 0;
    long v;
    if (!n || strcmp(tok[3], "-")) { fprintf(stderr, "patch line %u: tape T clear - 0 / tape T,ON,DUR,NOTE add - VEL\n", no); return 4; }
    for (k = 0; k < n; k++) {
        x[k] = strtoul(q, &e, 10);
        if (e == q || (k < n - 1 ? *e != ',' : *e != '\0')) { fprintf(stderr, "patch line %u: tape %s\n", no, tok[1]); return 4; }
        q = e + 1;
    }
    v = strtol(tok[4], &e, 10);
    if (e == tok[4] || *e) { fprintf(stderr, "patch line %u: %s is not a number\n", no, tok[4]); return 4; }
    if (x[0] >= SQ_TRACKS) { fprintf(stderr, "patch line %u: no track %lu\n", no, x[0]); return 4; }
    if (n == 1) { sq_tape_clear(&proj, (uint8_t)x[0]); return 0; }
    if (x[1] >= SQ_TAPE_BARS_MAX * SQ_BAR_MAX * (SQ_TAPE_PPQ / 4u) || x[2] < 1u || x[2] > SQ_TAPE_BARS_MAX * SQ_BAR_MAX * (SQ_TAPE_PPQ / 4u) || x[3] > 127u || v < 1 || v > 127) {
        fprintf(stderr, "patch line %u: a tape event out of range\n", no); return 4;
    }
    /* (0.25: the longest loop of ANY metre here - the patch may set the metre on a later line; the longest loop of the
     *  metre the project ends up with is checked when the patch is through: tape_far) */
    if (!tape_far_no || x[1] > tape_far_on) { tape_far_on = x[1]; tape_far_no = no; }
    if (!tape_far_dno || x[2] > tape_far_dur) { tape_far_dur = x[2]; tape_far_dno = no; }
    /* (added at the end of the track's events, in the patch's order; written before the loop is known: the order and
     * the loop are the core's to sort out when the patch is through) */
    if (proj.tape_n >= SQ_TAPE_MAX) { fprintf(stderr, "patch line %u: the tape is full (%u events)\n", no, (unsigned)SQ_TAPE_MAX); return 4; }
    {
        uint16_t first, cnt;
        uint32_t i, at;
        sq_tape_ev_t ev;
        ev.on = (uint16_t)x[1]; ev.dur = (uint16_t)x[2]; ev.note = (uint8_t)x[3]; ev.vel = (uint8_t)v;
        sq_tape_range(&proj, (uint8_t)x[0], &first, &cnt);
        at = (uint32_t)first + cnt;
        while (at > first && proj.tape_ev[at - 1u].on > ev.on) at--;
        for (i = proj.tape_n; i > at; i--) proj.tape_ev[i] = proj.tape_ev[i - 1u];
        proj.tape_ev[at] = ev;
        proj.tape_n++;
        proj.tape_cnt[x[0]]++;
    }
    return 0;
}

/* 0.24: what a patch touched, for the copies: the steps of each pattern (a bit a step), and what the tracks were */
static uint64_t touched[SQ_TRACKS][SQ_PATTERNS], ghost_was[SQ_TRACKS][SQ_PATTERNS];
static uint8_t len_was[SQ_TRACKS], start_was[SQ_TRACKS];

static void copies_before(void)
{
    uint32_t t, pt, i;
    memset(touched, 0, sizeof touched);
    memset(ghost_was, 0, sizeof ghost_was);
    for (t = 0; t < SQ_TRACKS; t++) {
        len_was[t] = proj.track[t].length; start_was[t] = proj.track[t].start;
        for (pt = 0; pt < SQ_PATTERNS; pt++)
            for (i = 0; i < SQ_STEPS; i++) if (proj.step[t][pt][i].flags & SQ_STEP_GHOST) ghost_was[t][pt] |= (uint64_t)1u << i;
    }
}
/* after the patch (and sanitize: the lengths are lengths): every pattern in order, as the FM-1 keeps them */
static void copies_after(void)
{
    uint32_t t, pt;
    for (t = 0; t < SQ_TRACKS; t++) {
        const sq_track_cfg_t *c = &proj.track[t];
        uint8_t moved = (uint8_t)(c->length != len_was[t] || c->start != start_was[t]);
        for (pt = 0; pt < SQ_PATTERNS; pt++) {
            sq_step_t *row = proj.step[t][pt];
            if (touched[t][pt] & ghost_was[t][pt]) sq_row_keep(row);                 /* a copy was written: they are steps now */
            if (c->start != start_was[t]) sq_row_keep(row);                           /* (another loop start: nothing mirrors it) */
            if (moved) sq_row_fit(row, c->start, len_was[t], c->length);
            else if (touched[t][pt]) sq_row_fit(row, c->start, c->length, c->length); /* the pattern changed: its copies again */
        }
    }
}

static int patch_line(char *line, unsigned no)
{
    char *tok[6];
    int nt = 0, d, k;
    uint32_t gi, fi, idx[3] = {0, 0, 0}, at, elem = 0u;
    long v, lo, hi;
    const grp_t *g = 0;
    const fd_t *f = 0;
    char *p = strtok(line, " \t\r\n");
    while (p && nt < 6) { tok[nt++] = p; p = strtok(0, " \t\r\n"); }
    if (!nt || tok[0][0] == '#') return 0;
    if (nt != 5 || p) { fprintf(stderr, "patch line %u: five words: GROUP INDEXES FIELD ELEM VALUE\n", no); return 4; }
    if (!strcmp(tok[0], "tape")) return tape_line(tok, no);
    for (gi = 0; gi < NG; gi++) if (!strcmp(tok[0], G[gi].name)) g = &G[gi];
    if (!g) { fprintf(stderr, "patch line %u: no group %s\n", no, tok[0]); return 4; }
    d = dims(g);
    if (d == 0) { if (strcmp(tok[1], "-")) { fprintf(stderr, "patch line %u: %s has no index\n", no, g->name); return 4; } }
    else {
        char *q = tok[1];
        for (k = 0; k < d; k++) {
            char *e;
            unsigned long x = strtoul(q, &e, 10);
            if (e == q || x >= g->count[k] || (k < d - 1 ? *e != ',' : *e != '\0')) { fprintf(stderr, "patch line %u: index %s out of %s\n", no, tok[1], g->name); return 4; }
            idx[k] = (uint32_t)x;
            q = e + 1;
        }
    }
    for (fi = 0; fi < g->nf; fi++) if (!strcmp(tok[2], g->f[fi].name)) f = &g->f[fi];
    if (!f) { fprintf(stderr, "patch line %u: %s has no field %s\n", no, g->name, tok[2]); return 4; }
    if (f->n > 1u) {
        char *e;
        unsigned long x = strtoul(tok[3], &e, 10);
        if (e == tok[3] || *e || x >= f->n) { fprintf(stderr, "patch line %u: %s.%s has %u elements\n", no, g->name, f->name, f->n); return 4; }
        elem = (uint32_t)x;
    } else if (strcmp(tok[3], "-")) { fprintf(stderr, "patch line %u: %s.%s is not an array\n", no, g->name, f->name); return 4; }
    {
        char *e;
        v = strtol(tok[4], &e, 10);
        if (e == tok[4] || *e) { fprintf(stderr, "patch line %u: %s is not a number\n", no, tok[4]); return 4; }
    }
    lo = f->sign ? (f->size == 2 ? -32768L : -128L) : 0L;
    hi = f->sign ? (f->size == 2 ? 32767L : 127L) : (f->size == 2 ? 65535L : 255L);
    if (v < lo || v > hi) { fprintf(stderr, "patch line %u: %ld out of %ld..%ld\n", no, v, lo, hi); return 4; }
    at = g->off;
    for (k = 0; k < d; k++) at += idx[k] * g->stride[k];
    set_v(&proj, at + f->off + elem * f->size, f, v);
    if (!strcmp(g->name, "step")) touched[idx[0]][idx[1]] |= (uint64_t)1u << idx[2];   /* 0.24 */
    return 0;
}

static int write_image(const char *out)
{
    uint32_t n;
    FILE *f;
    sq_project_sanitize(&proj);
    n = sq_serialize(&proj, img, sizeof img);
    if (!n) { fprintf(stderr, "the project does not fit an image\n"); return 3; }
    f = fopen(out, "wb");
    if (!f || fwrite(img, 1, n, f) != n) { fprintf(stderr, "cannot write %s\n", out); if (f) fclose(f); return 3; }
    fclose(f);
    return 0;
}

static int cmd_apply(const char *base, const char *patch, const char *out)
{
    static char line[512];
    unsigned no = 0u;
    FILE *f;
    int r;
    if (!strcmp(base, "new")) sq_project_init(&proj);
    else if (!strcmp(base, "set")) project_set(&proj);     /* 0.47: the FM-1's new project */
    else if ((r = read_image(base, &proj)) != 0) return r;
    copies_before();
    f = fopen(patch, "r");
    if (!f) { fprintf(stderr, "cannot read %s\n", patch); return 2; }
    while (fgets(line, sizeof line, f)) {
        no++;
        if ((r = patch_line(line, no)) != 0) { fclose(f); return r; }
    }
    fclose(f);
    {   /* a tape event past the sixteen bars of the metre the project has now: refused, as ever */
        unsigned long lim = (unsigned long)SQ_TAPE_BARS_MAX * sq_bar_steps(&proj.gen) * (SQ_TAPE_PPQ / 4u);
        if (tape_far_no && tape_far_on >= lim) { fprintf(stderr, "patch line %u: a tape event out of range\n", tape_far_no); return 4; }
        if (tape_far_dno && tape_far_dur > lim) { fprintf(stderr, "patch line %u: a tape event out of range\n", tape_far_dno); return 4; }
    }
    sq_project_sanitize(&proj);
    copies_after();
    return write_image(out);
}

/* 0.36: patterns of a project as the FM-1 holds them in its memory - for the Pi's editor, which sends them into the
 * project that plays (SysEx 33, firmware/src/sagga_link.c): each "T,P" (track 0-11, pattern 0-7) its 64 steps and the
 * engines' record of it, raw (this program is built from the firmware's own core: the same layout), as hex, with the
 * track's loop (start, length) and the size of a step. A TAPE track has no patterns: "tape":1 and no bytes */
static int cmd_patterns(const char *in, int n, char **which)
{
    int r, k;
    uint32_t first = 1u;
    for (k = 0; k < n; k++) {                                /* (every one checked before anything is said) */
        unsigned t, pt;
        if (sscanf(which[k], "%u,%u", &t, &pt) != 2 || t >= SQ_TRACKS || pt >= SQ_PATTERNS) {
            fprintf(stderr, "not a pattern: %s (TRACK,PATTERN from 0)\n", which[k]);
            return 1;
        }
    }
    r = read_image(in, &proj);
    if (r) return r;
    printf("{\"step_size\":%u,\"thp_size\":%u,\"patterns\":[", (unsigned)sizeof(sq_step_t), (unsigned)sizeof(sq_thpat_t));
    for (k = 0; k < n; k++) {
        unsigned t = 0u, pt = 0u, i;
        const uint8_t *b;
        if (sscanf(which[k], "%u,%u", &t, &pt) != 2) return 1;
        printf("%s{\"t\":%u,\"p\":%u,\"start\":%u,\"length\":%u,\"tape\":%u,\"hex\":\"", first ? "" : ",", t, pt,
               (unsigned)proj.track[t].start, (unsigned)proj.track[t].length, (unsigned)((proj.track[t].flags & SQ_TF_TAPE) != 0u));
        first = 0u;
        if (!(proj.track[t].flags & SQ_TF_TAPE)) {
            b = (const uint8_t *)proj.step[t][pt];
            for (i = 0; i < SQ_STEPS * sizeof(sq_step_t); i++) printf("%02x", b[i]);
            b = (const uint8_t *)&proj.th.pat[t][pt];
            for (i = 0; i < sizeof(sq_thpat_t); i++) printf("%02x", b[i]);
        }
        printf("\"}");
    }
    printf("]}\n");
    return 0;
}

int main(int argc, char **argv)
{
    sq_project_init(&blank);
    if (argc == 3 && !strcmp(argv[1], "read")) return cmd_read(argv[2]);
    if (argc == 5 && !strcmp(argv[1], "apply")) return cmd_apply(argv[2], argv[3], argv[4]);
    if (argc == 3 && !strcmp(argv[1], "new")) { sq_project_init(&proj); return write_image(argv[2]); }
    if (argc == 3 && !strcmp(argv[1], "set")) { project_set(&proj); return write_image(argv[2]); }      /* 0.47 */
    if (argc >= 4 && !strcmp(argv[1], "patterns")) return cmd_patterns(argv[2], argc - 3, argv + 3);
    fprintf(stderr, "usage: sagga_sgqjson read IN.sgq | apply BASE.sgq|new|set PATCH OUT.sgq | new OUT.sgq | set OUT.sgq | patterns IN.sgq T,P...\n");
    return 1;
}
