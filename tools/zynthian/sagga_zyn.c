/* SPDX-License-Identifier: GPL-3.0-only */
/* SAGGA SEQ on a Zynthian (docs/SAGGA-ZYNTHIAN.md): the FM-1's app, unchanged, on the Raspberry Pi that makes the sounds.
 * firmware/src/platform.c includes this file in place of the FM-1 when SAGGA_ZYN is set (tools/zynthian/build.sh, which
 * also sets DINGHY_HOST: the app's code for a machine without the FM-1's hardware, as in the simulator, tests/host.c).
 * What the FM-1's hardware did, done here with Linux (zyn_io.c, compiled apart):
 *
 *   the time      CLOCK_MONOTONIC: fm1_ms, and the 24 MHz ticks the sequencer counts (wrapping as TIMER4 does). One
 *                 pass of the main loop a millisecond at most; the loop runs SCHED_FIFO
 *   MIDI          the FM-1's two USB ports become the ALSA client "SAGGA SEQ": "SAGGA SEQ 1" (the tracks, the clock, the
 *                 transport: Zynthian takes it as one of its MIDI devices) and "SAGGA SEQ 2" (the grid, the remote, the
 *                 SysEx: the bridge). Two ports from the first start (the settings: USB PORTS 2)
 *   the panel     a web page (http://zynthian.local:8091/): the screen, the 14 buttons, the 7 knobs, the MASTER, the
 *                 27 keys with their lights
 *   the flash     the nine project slots in a file (slots.bin), the settings in another (settings.bin), in --dir
 *   no sound      the FM-1's own click (the metronome on its jack) has no jack here: a MIDI click, on a channel, does
 *
 * Everything else - the sequencer, the generators, the grid, VIAGGIO, THEORY, the store - is the FM-1's code as it is.
 */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "zyn_io.h"

#ifndef APP_NAME
#define APP_NAME "DINGHY"
#endif
#ifndef APP_VER
#define APP_VER "0.0"
#endif
#define FS 44100u
#define HALF_FRAMES 256u

static volatile uint32_t fm1_ms;
static struct { uint32_t notes, buttons; } fm1_in;
static uint32_t zp_edges;                                    /* buttons pressed since the app last looked */
static int32_t zp_enc[8];
static volatile uint32_t fm1_knob = 512;                     /* the MASTER, 0..1023 (the panel's slider) */
static volatile int32_t sq_batt_raw = 600;                   /* no battery: the screen shows it full */
static uint32_t host_std = 1u;                               /* a new project is the FM-1's (the set), never the tests' blank one */
static uint32_t fm1_input_edges(uint32_t *released) { uint32_t b = zp_edges; zp_edges = 0; *released = 0; return b; }
static uint32_t fm1_input_note_edges(void) { return 0; }    /* (the app reads the keys held: fm1_in.notes) */
static int32_t fm1_enc_take(uint32_t e) { int32_t v = zp_enc[e & 7u]; zp_enc[e & 7u] = 0; return v; }
static uint32_t midi_tx_room(void) { return 64u; }          /* (ALSA's pool is large: the senders never have to wait) */

static uint8_t zl_led[41], zl_sent[41];                      /* the key LEDs as the app sets them: 0 off, 1 glow, 2 lit */
static void fm1_led_key(uint32_t id, int on) { if (id < 41u) { if (on) zl_led[id] = 2u; else if (zl_led[id] == 2u) zl_led[id] = 0u; } }
static void fm1_led_key_dim(uint32_t id, int on) { if (id < 41u) { if (on) { if (zl_led[id] != 2u) zl_led[id] = 1u; } else if (zl_led[id] == 1u) zl_led[id] = 0u; } }

/* the screen: 240 x 240 RGB565, as the ST7789 gets it (gfx.c sends the bytes swapped); the panel reads it */
static uint16_t fb[240 * 240];
static void lcd_sync(void) {}
static int lcd_idle(void) { return 1; }                      /* (no SPI here: a piece of the screen costs nothing) */
static void lcd_fill(uint32_t x, uint32_t y, uint32_t w, uint32_t h, uint16_t c)
{
    uint32_t i, j;
    zio_fb_lock();
    for (j = y; j < y + h && j < 240u; j++)
        for (i = x; i < x + w && i < 240u; i++)
            fb[j * 240u + i] = c;
    zio_fb_unlock();
    zio_fb_changed();
}
static void lcd_blit(uint32_t x, uint32_t y, uint32_t w, uint32_t h, const uint16_t *px)
{
    uint32_t i, j;
    zio_fb_lock();
    for (j = 0; j < h; j++)
        for (i = 0; i < w; i++)
            if (x + i < 240u && y + j < 240u) {
                uint16_t c = px[j * w + i];
                fb[(y + j) * 240u + x + i] = (uint16_t)(c >> 8 | c << 8);
            }
    zio_fb_unlock();
    zio_fb_changed();
}
#define CV_MAX (240u * 64u)
#include "gfx.c"

/* the settings (USB ports, profile): settings.bin. The first start on this machine has none: two ports, so that the grid
 * has SAGGA SEQ 2 to itself and Zynthian hears the tracks only; the profile stays the FM-1's first one */
static int settings_load(void *p, uint32_t n)
{
    uint8_t b[256];
    int k;
    if (n > sizeof b) return -1;
    k = zio_load("settings.bin", b, sizeof b);
    if (k < 0) {
        if (n < 3u) return -1;
        memset(p, 0, n);
        ((uint8_t *)p)[0] = 2u; ((uint8_t *)p)[1] = 2u; ((uint8_t *)p)[2] = 0xFFu;   /* (ver 2, 2 ports, the profile: as it is) */
        return 0;
    }
    if (k < (int)n) return -1;
    memcpy(p, b, n);
    return 0;
}
static int settings_save(const void *p, uint32_t n)
{
    if (fl_app_lock) return -1;
    return zio_save("settings.bin", p, n) ? -1 : 0;
}

/* the flash: 1 MB, 0xFF when erased; programming only clears bits (a write over a byte not erased fails, as on the NOR).
 * Only the project slots can be touched; they live in slots.bin, written a second after the last change */
static uint8_t flash_ok = 1;
static uint8_t zf[0x100000];
static uint8_t zf_dirty;
static uint32_t zf_dirty_ms;
static int zf_in(uint32_t off, uint32_t n)
{
    if (fl_app_lock) return 0;
    return off >= SQ_SLOT_BASE && off <= SQ_SLOT_END && n <= SQ_SLOT_END - off;
}
static int st_read(uint32_t off, void *dst, uint32_t n)
{
    if (off > sizeof zf || n > sizeof zf - off) return -1;
    memcpy(dst, zf + off, n);
    return 0;
}
static int fl_erase4k(uint32_t off, uint32_t *took_us)
{
    if (!zf_in(off, 0x1000u) || (off & 0xFFFu)) return -1;
    memset(zf + off, 0xFF, 0x1000u);
    *took_us = 0u;
    zf_dirty = 1u;
    zf_dirty_ms = fm1_ms;
    return 0;
}
static int fl_write(uint32_t off, const uint8_t *src, uint32_t n)
{
    uint32_t i;
    if (!zf_in(off, n)) return -1;
    for (i = 0; i < n; i++)
        if ((uint8_t)(zf[off + i] & src[i]) != src[i]) return -5;      /* not erased */
    for (i = 0; i < n; i++) zf[off + i] = (uint8_t)(zf[off + i] & src[i]);
    zf_dirty = 1u;
    zf_dirty_ms = fm1_ms;
    return 0;
}
static void zf_save(void)
{
    zf_dirty = 0u;
    if (zio_save("slots.bin", zf + SQ_SLOT_BASE, SQ_SLOT_END - SQ_SLOT_BASE)) fputs("sagga-zyn: slots.bin not queued\n", stderr);
}

/* MIDI in: what came on the two ports, as the FM-1's USB gave it to the app (the cable: 1 = port 2) */
#define MQ_N 512u
static uint8_t mq[MQ_N][4];
static uint32_t mq_w, mq_r, mq_lost;
static uint8_t zm_rx_cable, zm_ports = 1u;
static int midi_get(uint8_t *st, uint8_t *d1, uint8_t *d2)
{
    if (mq_r == mq_w) return 0;
    *st = mq[mq_r % MQ_N][0]; *d1 = mq[mq_r % MQ_N][1]; *d2 = mq[mq_r % MQ_N][2]; zm_rx_cable = mq[mq_r % MQ_N][3];
    mq_r++;
    return 1;
}
static uint8_t midi_cable(void) { return zm_rx_cable; }
static uint32_t zm_tx_ev, zm_drops;
static void midi_send_c(uint32_t cable, uint32_t st, uint32_t d1, uint32_t d2)
{
    uint8_t b[3];
    uint32_t n, hi = st & 0xF0u;
    sq_midi_out_n++;
    if (cable >= zm_ports) cable = 0u;
    sq_out_count(cable, st, d2);
    b[0] = (uint8_t)st; b[1] = (uint8_t)(d1 & 0x7Fu); b[2] = (uint8_t)(d2 & 0x7Fu);
    n = (st >= 0xF8u || st == 0xF6u) ? 1u : (hi == 0xC0u || hi == 0xD0u || st == 0xF1u || st == 0xF3u) ? 2u : 3u;
    if (zio_midi_send(cable, b, n)) zm_drops++; else zm_tx_ev++;
}
static void midi_send(uint32_t st, uint32_t d1, uint32_t d2) { midi_send_c(0u, st, d1, d2); }

/* the USB numbers of the diagnostics page: a link that is always up */
static void usb_stats(sq_usb_stats_t *s)
{
    memset(s, 0, sizeof *s);
    s->up = 1; s->config = 1u;
    s->dropped = zm_drops;
    s->resets = 1u;
}
static void usb_reconnect(void) { }                          /* (SEL + K1 twice: nothing to pull out here) */
static void usb_set_ports(uint8_t n) { zm_ports = n > 1u ? 2u : 1u; }
#define USB_DIAG_N 13u
static void usb_diag(uint32_t d[USB_DIAG_N])
{
    memset(d, 0, USB_DIAG_N * sizeof d[0]);
    d[0] = 1u; d[1] = 1u;
    d[12] = zm_drops;
}
#define USB_DIAG2_N 4u
static void usb_diag2(uint32_t d[USB_DIAG2_N]) { d[0] = zm_tx_ev; d[1] = 0u; d[2] = 0u; d[3] = 0u; }

static void app_audio(int32_t *out, uint32_t n);
static void app_main(void);
static void app_sysex(const uint8_t *p, uint32_t n);

/* SysEx: one whole frame F0 .. F7 on the control port (2 with two ports), as the FM-1's sysex_send */
static int sysex_send(const uint8_t *p, uint32_t n)
{
    uint32_t cab = zm_ports > 1u ? 1u : 0u;
    if (zio_midi_send(cab, p, n)) return -1;
    sq_out_cnt[cab][5] += n;
    return 0;
}
static int sysex_try_send(const uint8_t *p, uint32_t n) { return sysex_send(p, n); }
static int sysex_ring_empty(void) { return 1; }             /* (0.44: the FM-1's ring of SysEx packets - here a frame is out at once) */

/* the panel's hands: a button / key changes once a pass at most, so a tap shorter than a pass is still seen */
static zio_in_t zp_pend;
static uint8_t zp_has_pend;
static void zyn_panel(void)
{
    uint32_t touched_b = 0, touched_k = 0;
    zio_in_t e;
    for (;;) {
        if (zp_has_pend) { e = zp_pend; zp_has_pend = 0u; }
        else if (!zio_panel_take(&e)) break;
        if (e.kind == 'b' && e.id < 14u) {
            uint32_t bit = 1u << e.id;
            if (touched_b & bit) { zp_pend = e; zp_has_pend = 1u; break; }
            touched_b |= bit;
            if (e.v) { if (!(fm1_in.buttons & bit)) zp_edges |= bit; fm1_in.buttons |= bit; }
            else fm1_in.buttons &= ~bit;
        } else if (e.kind == 'k' && e.id < 27u) {
            uint32_t bit = 1u << e.id;
            if (touched_k & bit) { zp_pend = e; zp_has_pend = 1u; break; }
            touched_k |= bit;
            if (e.v) fm1_in.notes |= bit; else fm1_in.notes &= ~bit;
        } else if (e.kind == 'e' && e.id < 7u) {
            zp_enc[e.id] += e.v;
        } else if (e.kind == 'm') {
            fm1_knob = (uint32_t)(e.v < 0 ? 0 : e.v > 1023 ? 1023 : e.v);
        } else if (e.kind == 'x') {                          /* (the page went away: nothing stays held) */
            fm1_in.buttons = 0u;
            fm1_in.notes = 0u;
        }
    }
}

static tst_noinit_t tst_noinit;
static void zyn_quit(void)
{
    uint32_t ch;
    for (ch = 0; ch < 16u; ch++) midi_send_c(0u, 0xB0u | ch, 123u, 0u);   /* all notes off: nothing hangs in Zynthian */
    midi_send_c(0u, 0xFCu, 0u, 0u);
    if (zf_dirty) zf_save();
    zio_flush();
    zio_log("stopped");
    exit(0);
}
/* 0.11 the PC test reboots the FM-1: here the program ends (systemd starts it again). Nothing survives it */
static void platform_test_reboot(void) { zio_log("the PC test asked for a reboot"); zyn_quit(); }

static void platform_poll(void)                 /* one pass of the main loop: at most one a millisecond */
{
    static uint64_t next_ns;
    static uint32_t last_ms, owed, hold_next = 2000u;
    static int32_t blk[2u * HALF_FRAMES];
    uint64_t now = zio_ns();
    uint32_t dt;
    uint8_t m[ZIO_SX_MAX], cab;
    uint32_t n;
    if (next_ns > now) { zio_wait_until(next_ns); now = zio_ns(); }
    next_ns = (now / 1000000u + 1u) * 1000000u;
    fm1_ms = (uint32_t)(now / 1000000u);
    dt = fm1_ms - last_ms;
    last_ms = fm1_ms;
    if (zio_quit()) zyn_quit();
    while (zio_midi_get(m, sizeof m, &n, &cab)) {
        if (m[0] == 0xF0) { if (n >= 2u && m[n - 1u] == 0xF7) app_sysex(m + 1, n - 2u); }
        else if (mq_w - mq_r < MQ_N) {
            mq[mq_w % MQ_N][0] = m[0]; mq[mq_w % MQ_N][1] = n > 1u ? m[1] : 0u; mq[mq_w % MQ_N][2] = n > 2u ? m[2] : 0u;
            mq[mq_w % MQ_N][3] = cab;
            mq_w++;
        } else mq_lost++;
    }
    zyn_panel();
    if (memcmp(zl_led, zl_sent, sizeof zl_led)) { memcpy(zl_sent, zl_led, sizeof zl_led); zio_leds(zl_led, sizeof zl_led); }
    if ((int32_t)(fm1_ms - hold_next) >= 0) { zio_hold_service(); hold_next = fm1_ms + 2000u; }
    if (zf_dirty && fm1_ms - zf_dirty_ms >= 1000u) zf_save();
    owed += FS * (dt > 50u ? 50u : dt);          /* the FM-1's audio interrupt, as the simulator runs it (the click's state) */
    while (owed >= 1000u * HALF_FRAMES) {
        owed -= 1000u * HALF_FRAMES;
        memset(blk, 0, sizeof blk);
        app_audio(blk, HALF_FRAMES);
    }
}

/* SAGGA SEQ's time base, as the FM-1's (hal/fm1_time.h): TIMER4 counts at 24 MHz on 32 bits, fm1_micros() = ticks / 24
 * wraps at 2^32 / 24 us; sq_micros (dinghy.c) builds the one that wraps at 2^32 us from the ticks */
#define FM1_TICKS_PER_US 24u
static uint32_t fm1_ticks(void) { return (uint32_t)(zio_ns() * 3u / 125u); }
static uint32_t fm1_micros(void) { return fm1_ticks() / FM1_TICKS_PER_US; }

static const char *zyn_arg(int argc, char **argv, const char *name, const char *def)
{
    int i;
    for (i = 1; i + 1 < argc; i++) if (!strcmp(argv[i], name)) return argv[i + 1];
    return def;
}
static int zyn_flag(int argc, char **argv, const char *name)
{
    int i;
    for (i = 1; i < argc; i++) if (!strcmp(argv[i], name)) return 1;
    return 0;
}

int main(int argc, char **argv)
{
    static char www[512];
    zio_cfg_t c;
    const char *slash;
    int k;
    if (zyn_flag(argc, argv, "--help") || zyn_flag(argc, argv, "-h")) {
        printf("sagga-zyn %s: SAGGA SEQ on a Zynthian (docs/SAGGA-ZYNTHIAN.md)\n"
               "  --dir DIR        the projects and the settings (default /zynthian/sagga/state)\n"
               "  --web PORT       the panel (default 8091; 0: none)\n"
               "  --www DIR        where pannello.html is (default: beside this program)\n"
               "  --name NAME      the ALSA client (default \"SAGGA SEQ\": ports \"SAGGA SEQ 1\" and \"SAGGA SEQ 2\")\n"
               "  --hold REGEX     the devices held before JACK takes them (default \"Launchpad|BeatStep\"; \"\": none)\n"
               "  --held-flag FILE made once they are held (default /run/sagga-zyn.held)\n"
               "  --rt PRIO        real-time priority of the sequencer (default 60; 0: none)\n"
               "  --no-alsa        no MIDI at all (tests)\n"
               "  --midi-log FILE  every MIDI message out, with its time (tests)\n"
               "  --test-midi      the panel's /in takes MIDI as if a port got it (tests)\n", SQ_VERSION);
        return 0;
    }
    slash = strrchr(argv[0], '/');
    if (slash) snprintf(www, sizeof www, "%.*s", (int)(slash - argv[0]), argv[0]); else strcpy(www, ".");
    memset(&c, 0, sizeof c);
    c.version = SQ_VERSION;
    c.dir = zyn_arg(argc, argv, "--dir", "/zynthian/sagga/state");
    c.www = zyn_arg(argc, argv, "--www", www);
    c.client = zyn_arg(argc, argv, "--name", "SAGGA SEQ");
    c.hold = zyn_arg(argc, argv, "--hold", "Launchpad|BeatStep");     /* (the grid's, and SAGGA BeatStep's: sagga_pagine.py) */
    c.held_flag = zyn_arg(argc, argv, "--held-flag", "/run/sagga-zyn.held");
    c.midi_log = zyn_arg(argc, argv, "--midi-log", NULL);
    c.web_port = atoi(zyn_arg(argc, argv, "--web", "8091"));
    c.rt_prio = atoi(zyn_arg(argc, argv, "--rt", "60"));
    c.no_alsa = zyn_flag(argc, argv, "--no-alsa");
    c.test_midi = zyn_flag(argc, argv, "--test-midi");
    if (zio_init(&c, fb)) return 1;
    memset(zf, 0xFF, sizeof zf);
    k = zio_load("slots.bin", zf + SQ_SLOT_BASE, SQ_SLOT_END - SQ_SLOT_BASE);
    zio_log("SAGGA SEQ %s, state in %s (%s)", SQ_VERSION, c.dir, k < 0 ? "a new machine" : "the projects found");
    zio_rt();
    app_main();
    return 0;
}
