/* SPDX-License-Identifier: GPL-3.0-only */
/*
 * SAGGA LINK (0.15) - the Pi's web editor follows the music and plays what you touch. Included by dinghy.c after
 * sagga_store.c (whose app_sysex hands it 30 and 32). Every frame is F0 7D 53 47 CMD ... F7, every byte 7-bit:
 *
 *   30 ON                    (from the Pi) 1: send the positions for the next LINK_SUB_MS (the Pi asks again while a
 *                            page watches), 0: stop
 *   31 PLAY SCENE SONG CLK*3 BPM*2 (STEP PAT)*16          (to the Pi) where everything is: every 16th while asked (and
 *                            at START / STOP). SONG 127: no song; CLK: the clock ticks since START (24 a beat, 21 bits:
 *                            a TAPE track's place in its loop); then each track's step (0..63) and the pattern it plays
 *   32 T VEL GATE FLAGS N NOTE*N                          (from the Pi) play these notes on track T as the track plays
 *                            a step (its channel, key, CHORD, voicing) for GATE * 10 ms; FLAGS bit 0: a TAPE note (the
 *                            key only)
 *
 * Nothing goes out unless the Pi asked (a computer on the port sees no SysEx it did not want); a position that finds
 * the USB busy is skipped (sysex_try_send: the sequencer never waits for the host).
 *
 * 0.36 PATTERNS FROM THE PI WHILE IT PLAYS: the editor writes patterns into the project that plays - never into the
 * pattern a track is playing - and may launch them at the QUANTISE:
 *   33 T P IDX CNT SZ S L DATA... SUM   (from the Pi) piece IDX (0 .. CNT-1) of pattern P of track T: its 64 steps and
 *                            the engines' record of it (sq_thpat_t), raw (the layout of the core both sides are built
 *                            from: SZ = sizeof (sq_step_t)), LP_PIECE bytes a piece (the last: what is left), packed
 *                            8-to-7 LSB first; S L: the track's loop start and length in the Pi's project (its copies
 *                            were made for them); SUM: the sum of the DATA bytes & 7F. The pieces come in order, each
 *                            answered; the pattern is the FM-1's at the last (UNDO takes it back: the patterns of one
 *                            sending are one edit)
 *   34 CODE T P IDX          (to the Pi) the answer: 0 kept, 1 the track plays that pattern (not written), 2 a TAPE
 *                            track (no patterns), 3 a bad piece (sum, length, order: the pattern again from piece 0),
 *                            4 busy (a project coming in, a RELOAD), 5 not the same steps (SZ, CNT: the Pi's software and
 *                            this firmware are not of one version). To a launch: T 127, IDX the tracks it queued
 *   35 P M M                 (from the Pi) pattern P on the tracks of M (14 bits, track 1 the lowest) at the QUANTISE,
 *                            as HOME + a black key queues it (QUANTISE NOW, or stopped: at once)
 */
enum { SX_POS_SUB = 0x30, SX_POS = 0x31, SX_PREVIEW = 0x32, SX_LP_PUT = 0x33, SX_LP_ANS = 0x34, SX_LP_GO = 0x35 };
enum { LPA_OK = 0, LPA_PLAYS, LPA_TAPE, LPA_BAD, LPA_BUSY, LPA_SIZE };
#define LP_PIECE 256u
#define LP_STEPS_BYTES ((uint32_t)SQ_STEPS * (uint32_t)sizeof(sq_step_t))
#define LP_BYTES (LP_STEPS_BYTES + (uint32_t)sizeof(sq_thpat_t))
#define LP_CNT ((LP_BYTES + LP_PIECE - 1u) / LP_PIECE)
#define LP_ONE_EDIT_MS 3000u                      /* the patterns of one sending: within this of each other, one UNDO */
#define LINK_SUB_MS 6000u

static uint8_t link_on, link_play_last = 255u;
static uint32_t link_until;
#define LINK_TRACKS 16u                          /* 0.28: the message keeps sixteen places (the last four 0): a Pi of 0.27 reads it */
static uint8_t link_out[5u + 3u + 3u + 2u + 2u * LINK_TRACKS + 1u];
static uint8_t aud_note[SQ_POLY_OUT], aud_ch, aud_n;   /* the notes the editor asked to hear, sounding */
static uint32_t aud_off_ms;
static uint32_t link_sent;                              /* (the simulator's dump: positions sent) */

static void link_pos_send(void)
{
    uint8_t *q = link_out;
    uint32_t t, clk = (global_clock - bar_origin) & 0x1FFFFFu, bpm = project.bpm;   /* (0.25: counted from the bar line the metre began on - a tape's loop too) */
    *q++ = 0xF0u; *q++ = 0x7Du; *q++ = 0x53u; *q++ = 0x47u; *q++ = SX_POS;
    *q++ = playing ? 1u : 0u;
    *q++ = (uint8_t)(scene_cursor & 127u);
    *q++ = song_on ? (uint8_t)(song_pos & 127u) : 127u;
    *q++ = (uint8_t)(clk & 127u); *q++ = (uint8_t)((clk >> 7) & 127u); *q++ = (uint8_t)((clk >> 14) & 127u);
    *q++ = (uint8_t)(bpm & 127u); *q++ = (uint8_t)((bpm >> 7) & 127u);
    for (t = 0; t < LINK_TRACKS; t++) {                /* playing: the step sounding (tr[].step is the next one by now) */
        *q++ = t < SQ_TRACKS ? (uint8_t)((playing ? ev[t].step_index : tr[t].step) & 127u)
             : t == LINK_TRACKS - 1u && song_on ? 1u : 0u;   /* 0.32.1: the sixteenth place says the song is on - since 0.30 a
                                                              * song has 128 entries, and its last one is 127, as "no song" is */
        *q++ = t < SQ_TRACKS ? (uint8_t)(tr[t].pattern & 127u) : 0u;
    }
    *q++ = 0xF7u;
    link_play_last = playing;                          /* (START / STOP: this one says it) */
    if (sysex_try_send(link_out, (uint32_t)(q - link_out)) == 0) link_sent++;
}

/* every 16th (the clock's) */
static void link_16th(void)
{
    if (link_on) link_pos_send();
}

static void aud_stop(void)
{
    uint32_t k;
    for (k = 0; k < aud_n; k++) midi_send(0x80u | aud_ch, aud_note[k], 0u);
    aud_n = 0u;
}

/* once a pass of the main loop */
static void link_tick(void)
{
    if (link_on && time_due(fm1_ms, link_until)) link_on = 0u;
    if (link_on && playing != link_play_last) { link_play_last = playing; link_pos_send(); }
    if (aud_n && time_due(fm1_ms, aud_off_ms)) aud_stop();
}

static void link_preview(const uint8_t *p, uint32_t n)
{
    uint8_t out[SQ_POLY_OUT], t, cnt, m = 0u, vel, k;
    if (n < 5u) return;
    t = p[0];
    cnt = p[4] > SQ_POLY ? (uint8_t)SQ_POLY : p[4];
    if (t >= SQ_TRACKS || !cnt || n < 5u + cnt) return;
    aud_stop();
    if (p[3] & 1u) {                                   /* a TAPE note: as the tape plays it */
        for (k = 0; k < cnt; k++) out[m++] = key_note(t, (int32_t)p[5u + k]);
    } else {                                           /* a step: as the track plays it */
        sq_step_t st;
        sq_step_default(&st);
        for (k = 0; k < SQ_POLY; k++) st.note[k] = k < cnt ? (uint8_t)(p[5u + k] & 127u) : (uint8_t)SQ_NOTE_NONE;
        st.flags |= SQ_STEP_ON | SQ_STEP_SET;
        m = step_notes_x(t, &st, out, 0u, 255u);              /* (0.25 FOLLOW MELODY: a note of the tune as it is written) */
    }
    if (!m) return;
    aud_ch = track_ch(t);
    vel = (uint8_t)clamp_i32(p[1], 1, 127);
    for (k = 0; k < m && k < SQ_POLY_OUT; k++) { midi_send(0x90u | aud_ch, out[k], vel); aud_note[k] = out[k]; }
    aud_n = k;
    aud_off_ms = fm1_ms + (uint32_t)clamp_i32(p[2], 1, 100) * 10u;
}

/* ---- 0.36: the Pi's patterns while it plays */
static struct { uint8_t on, t, p, next; } lp;            /* the pattern coming in */
static uint16_t lp_txn;                                  /* the UNDO edit of the sending */
static uint32_t lp_last_ms;
static uint32_t lp_done_n, lp_go_n;                      /* (the probe: patterns written, launches) */
static uint8_t lp_code = 255u;                           /* (... the last answer) */
static uint8_t lp_fin_t = 255u, lp_fin_p;               /* the pattern that came in last (its last piece again: kept already) */

static void lp_answer(uint8_t code, uint8_t t, uint8_t p, uint8_t idx)
{
    uint8_t *q = sx_head(SX_LP_ANS);
    *q++ = code; *q++ = (uint8_t)(t & 127u); *q++ = (uint8_t)(p & 127u); *q++ = (uint8_t)(idx & 127u); *q++ = 0xF7u;
    lp_code = code;
    sysex_send(sx_out, (uint32_t)(q - sx_out));
}

/* the last piece is in (every piece is put in its ranges as it comes): the copies made for the track as the FM-1 has it */
static void lp_done(uint8_t t, uint8_t p, uint8_t s0, uint8_t l0)
{
    sq_step_t *row = project.step[t][p];
    const sq_track_cfg_t *c = &project.track[t];
    char *q = msg_buf;
    if (s0 == c->start && l0 >= 1u && l0 <= SQ_STEPS) sq_row_fit(row, c->start, l0, c->length);   /* (made for the Pi's loop) */
    else sq_row_keep(row);                                /* (another loop start: the copies are steps) */
    th_kept[t] &= (uint8_t)~(1u << p);                    /* (the engines look at it afresh) */
    if (gh_wr_t == t) gh_wr.pat = 255u;
    lp_done_n++;
    lp_last_ms = fm1_ms;
    q = put_s(q, "PI: T"); q = put_u(q, (uint32_t)t + 1u); q = put_s(q, " P"); q = put_u(q, (uint32_t)p + 1u);
    q = put_s(q, " IN, P"); q = put_u(q, (uint32_t)tr[t].pattern + 1u); q = put_s(q, " PLAYS"); finish(q);
    status_msg(msg_buf);
    ui_dirty = grid_dirty = 1u;
}

static void lp_piece(const uint8_t *p, uint32_t n)
{
    static uint8_t buf[LP_PIECE];
    uint8_t t, pt, idx, cnt;
    uint32_t i, sum = 0u, k, want, off;
    if (n < 9u) return;
    t = p[0]; pt = p[1]; idx = p[2]; cnt = p[3];
    if (t >= SQ_TRACKS || pt >= SQ_PATTERNS) { lp_answer(LPA_BAD, t, pt, idx); return; }
    if (p[4] != sizeof(sq_step_t) || cnt != LP_CNT) { lp.on = 0u; lp_answer(LPA_SIZE, t, pt, idx); return; }
    if (imp_on || rl_state) { lp.on = 0u; lp_answer(LPA_BUSY, t, pt, idx); return; }
    if (track_tape(t)) { lp.on = 0u; lp_answer(LPA_TAPE, t, pt, idx); return; }
    if (pt == tr[t].pattern) { lp.on = 0u; lp_answer(LPA_PLAYS, t, pt, idx); return; }   /* (what plays is never written from outside) */
    for (i = 7u; i + 1u < n; i++) sum += p[i];
    if ((sum & 127u) != p[n - 1u]) { lp_answer(LPA_BAD, t, pt, idx); return; }        /* (the Pi sends it again) */
    if (lp.on && lp.t == t && lp.p == pt && idx + 1u == lp.next) { lp_answer(LPA_OK, t, pt, idx); return; }   /* our answer was lost: again */
    if (!lp.on && idx + 1u == cnt && lp_fin_t == t && lp_fin_p == pt && (uint32_t)(fm1_ms - lp_last_ms) < LP_ONE_EDIT_MS) {
        lp_answer(LPA_OK, t, pt, idx);                    /* (... the last one's: the pattern is in) */
        return;
    }
    if (idx == 0u) {
        lp_fin_t = 255u;
        if (!lp_txn || lp_txn != u_cur || (uint32_t)(fm1_ms - lp_last_ms) > LP_ONE_EDIT_MS) { undo_begin(); lp_txn = u_cur; }
        undo_add(t, pt);                                  /* (UNDO: the pattern as it was) */
        lp.on = 1u; lp.t = t; lp.p = pt; lp.next = 0u;
    }
    if (!lp.on || lp.t != t || lp.p != pt || idx != lp.next) { lp.on = 0u; lp_answer(LPA_BAD, t, pt, idx); return; }
    want = LP_BYTES - (uint32_t)idx * LP_PIECE;
    if (want > LP_PIECE) want = LP_PIECE;
    k = sx_unpack7(p + 7, n - 8u, buf, LP_PIECE);
    if (k != want) { lp.on = 0u; lp_answer(LPA_BAD, t, pt, idx); return; }
    off = (uint32_t)idx * LP_PIECE;
    for (i = 0; i < k; i++) {
        uint32_t o = off + i;
        if (o < LP_STEPS_BYTES) ((uint8_t *)project.step[t][pt])[o] = buf[i];
        else ((uint8_t *)&project.th.pat[t][pt])[o - LP_STEPS_BYTES] = buf[i];
    }
    for (i = 0; i < SQ_STEPS; i++) sq_step_sanitize(&project.step[t][pt][i]);   /* (in its ranges after every piece: a sending that
                                                                                 *  stops halfway leaves a pattern that plays as any) */
    if (off + k > LP_STEPS_BYTES) sq_thpat_sanitize(&project.th.pat[t][pt]);
    lp.next++;
    lp_last_ms = fm1_ms;
    if (lp.next == cnt) { lp.on = 0u; lp_fin_t = t; lp_fin_p = pt; lp_done(t, pt, p[5], p[6]); }
    lp_answer(LPA_OK, t, pt, idx);
}

/* pattern P on the tracks of the mask, at the QUANTISE */
static void lp_go(const uint8_t *p, uint32_t n)
{
    uint32_t t, m, k = 0u;
    uint8_t pt;
    char *q = msg_buf;
    if (n < 3u) return;
    pt = p[0];
    m = (uint32_t)(p[1] & 127u) | ((uint32_t)(p[2] & 127u) << 7);
    if (pt >= SQ_PATTERNS) { lp_answer(LPA_BAD, 127u, pt, 0u); return; }
    for (t = 0; t < SQ_TRACKS; t++) {
        if (!(m & (1u << t)) || track_tape(t)) continue;
        queue_pattern((uint8_t)t, pt);
        k++;
    }
    lp_go_n++;
    q = put_s(q, "PI: P"); q = put_u(q, (uint32_t)pt + 1u); q = put_s(q, " ON "); q = put_u(q, k); q = put_s(q, k == 1u ? " TRACK" : " TRACKS");
    q = put_s(q, playing && project.live.quant != SQ_Q_NOW ? " AT THE QUANTISE" : " NOW"); finish(q);
    status_msg(msg_buf);
    lp_answer(k ? LPA_OK : LPA_BAD, 127u, pt, (uint8_t)k);
}

static void link_sysex_in(uint8_t cmd, const uint8_t *p, uint32_t n)
{
    if (cmd == SX_LP_PUT) { lp_piece(p, n); return; }
    if (cmd == SX_LP_GO) { lp_go(p, n); return; }
    if (cmd == SX_POS_SUB) {
        uint8_t was = link_on;
        link_on = n && p[0] ? 1u : 0u;
        link_until = fm1_ms + LINK_SUB_MS;
        if (link_on && !was) { link_play_last = playing; link_pos_send(); }    /* (where it is, at once) */
    } else if (cmd == SX_PREVIEW) link_preview(p, n);
}
