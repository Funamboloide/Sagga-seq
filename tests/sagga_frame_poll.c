/* SPDX-License-Identifier: GPL-3.0-only
 * SAGGA SEQ 0.41.1: the frame the USB has ready, and whose it is (firmware/src/frame_poll.h), on a computer:
 *   cc -O2 -Ifirmware/src -Ifirmware/hal tests/sagga_frame_poll.c -o build/sagga_frame_poll && build/sagga_frame_poll
 * The USB's own code (usb.c: the packets, the SysEx put together, the flag) and the updater's own (ota.c: the frame
 * taken, the handshake answered) with the firmware's frame_poll() and, beside it, the two looks of 0.41.0 and before.
 * The interrupt is fired by hand at EVERY look the main loop takes at the flag:
 * a frame of the app's (the PC test's BOOT, as the host sends it: three USB-MIDI packets in one transfer) must reach
 * the app whenever it comes. With the two looks it is lost when it comes between them - received, whole, and counted
 * nowhere (the user's FM-1: 1 BOOT in 73 with 0.41.0, 3 in 71 with 0.38.0; then rx_pkts was one more than the frames
 * the test had taken, sx_missed 0).
 * And the installer's handshake, which is NOT the app's, is answered as it was, whenever it comes: the FM-1 must go on
 * taking an update (the way back to another version). */
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#define RING_PUBLISH() __asm__ volatile("" ::: "memory")
#define FELUCCA_OTA 1
static uint32_t ota_now_ms(void) { return 0; }
static void ota_idle(void) {}
static volatile uint32_t fm1_ms;
#include "usb.c"
/* the updater as the firmware has it; the flash, the screen and the reset it is never asked for here */
#define FELUCCA_ID "FM-1_TEST"
static uint32_t flash_asked;
static int ota_erase(uint32_t off) { (void)off; flash_asked++; return 0; }
static int ota_prog(uint32_t off, const void *p, uint32_t n) { (void)off; (void)p; (void)n; flash_asked++; return 0; }
static int ota_fread(uint32_t off, void *p, uint32_t n) { (void)off; (void)p; (void)n; flash_asked++; return 0; }
static void ota_show(uint32_t step, int32_t code) { (void)step; (void)code; }
static void ota_commit(const uint8_t *parm) { (void)parm; flash_asked++; }
#include "ota.c"

static int fails, checks;
static void check(int c, const char *what) { checks++; if (!c) { fails++; printf("  FAIL: %s\n", what); } }

/* ---- the interrupt: one USB transfer taken (usb.c's own ep1_take: the packets, sysex_byte, the flag) */
static const uint8_t BOOT[7] = {0xF0, 0x7D, 0x53, 0x47, 0x70, 0x02, 0xF7};      /* the PC test's BOOT, on port 2 */
static const uint8_t NOBODYS[5] = {0xF0, 0x00, 0x59, 0x11, 0xF7};               /* not the app's (no 7D), and no message of the updater's */
static uint8_t HANDSHAKE[16];                                                   /* the installer's "who are you": built in main */
static uint32_t handshake_len;
static uint32_t packets(const uint8_t *m, uint32_t n, uint8_t cable, uint8_t *out)
{
    uint32_t i = 0, o = 0;
    while (i < n) {
        uint32_t k = n - i >= 3u ? 3u : n - i;
        uint32_t cin = k == 3u && i + 3u < n ? 4u : k == 3u ? 7u : 4u + k;       /* 4 goes on; 5, 6, 7 end */
        out[o++] = (uint8_t)(cin | cable << 4);
        out[o++] = m[i];
        out[o++] = k > 1u ? m[i + 1] : 0u;
        out[o++] = k > 2u ? m[i + 2] : 0u;
        i += k;
    }
    return o;
}
static const uint8_t *irq_frame;
static uint32_t irq_len, irq_at, looks, irq_fired;
static void irq(void)
{
    uint8_t pk[64];
    uint32_t n = packets(irq_frame, irq_len, 1u, pk);
    irq_fired++;
    check(ep1_take(pk, n) == 1, "the transfer is taken");
}
/* a look of the main loop at the flag: its value now - and the interrupt, if this is its moment, right after it */
static uint8_t look(void)
{
    uint8_t v = sx_ready;
    if (++looks == irq_at)
        irq();
    return v;
}

/* ---- what the frame is handed to */
static uint32_t to_app, app_boot;
static void app_sysex(const uint8_t *p, uint32_t n)
{
    to_app++;
    if (n == 5u && !memcmp(p, BOOT + 1, 5u))
        app_boot++;
}
/* did the updater take this frame? (ota_take: ota_dec is what it last unpacked; reset() fills it with what no frame is) */
static int updater_had(const uint8_t *frame, uint32_t len)
{
    uint8_t d[64];
    uint32_t n = ota_unpack7(frame + 1, len - 2u, d, sizeof d);
    return n && !memcmp(ota_dec, d, n);
}
/* the answer the updater queued for the host (usb.c's SysEx ring), put back into bytes: "" if none */
static uint32_t answer(uint8_t *out, uint32_t max)
{
    uint32_t i, k, n = 0;
    for (i = so_r; i != so_w; i++) {
        uint32_t pkt = sx_out_q[i % SXQ], cin = pkt & 15u, nb = cin == 4u || cin == 7u ? 3u : cin == 6u ? 2u : 1u;
        for (k = 0; k < nb && n < max; k++)
            out[n++] = (uint8_t)(pkt >> (8u * (k + 1u)));
    }
    return n;
}
/* did the updater answer the handshake with its identity? (F0, pack7 of 00 59 11 27 00 00 <27 bytes of the name> chk, F7) */
static int identity_answered(void)
{
    uint8_t w[80], d[48];
    uint32_t n = answer(w, sizeof w), m;
    if (n < 3u || w[0] != 0xF0u || w[n - 1u] != 0xF7u)
        return 0;
    m = ota_unpack7(w + 1, n - 2u, d, sizeof d);
    return m >= 34u && d[0] == 0 && d[1] == 0x59 && d[2] == 0x11 && d[3] == 27 && !memcmp(d + 6, "FM-1_TEST", 9u);
}

/* the main loop's two ways. The flag is looked at through look() here, so that the interrupt can come at any look
 * (ota_frame_get's own look, in usb.c, is the one after) */
#define sx_ready look()
#include "frame_poll.h"                               /* 0.41.1 */
static void frame_poll_0410(void)                     /* 0.8 - 0.41.0, as platform_poll had it */
{
    if (sx_ready && sx_frame_len && sx_frame[0] == 0x7Du) {
        RING_PUBLISH();
        app_sysex(sx_frame, sx_frame_len);
        ota_frame_done();
    }
    ota_service();
}
#undef sx_ready

static void reset(void)
{
    memset(&usb, 0, sizeof usb);
    usb_midi_ports = 2;
    sx_ready = sx_collect = 0;
    sx_frame_len = 0;
    mi_r = mi_w = 0;
    so_r = so_w = 0;
    sx_open = 0;
    flash_asked = 0;
    memset(ota_dec, 0xEE, sizeof ota_dec);
    to_app = app_boot = looks = irq_fired = 0;
}

/* six passes of the main loop, the interrupt with this frame once: before the pass `k` (between = 1: the main loop is
 * anywhere but at the flag) or right after the look at the flag of pass `k` (between = 0) */
static void run(void (*poll)(void), const uint8_t *frame, uint32_t len, int between, uint32_t k)
{
    uint32_t i;
    reset();
    irq_frame = frame; irq_len = len;
    irq_at = between ? 0u : k;                        /* (a look a pass, in both ways) */
    for (i = 1; i <= 6; i++) {
        if (between && i == k)
            irq();
        poll();
    }
}

int main(void)
{
    uint32_t k, lost_old = 0, lost_new = 0, kept_old = 0, tried = 0;
    int between;
    char b[200];
    /* the app's frame, the interrupt at every moment of the first three passes */
    for (between = 0; between <= 1; between++)
        for (k = 1; k <= 3; k++) {
            run(frame_poll, BOOT, sizeof BOOT, between, k);
            check(irq_fired == 1, "the interrupt came once");
            tried++;
            if (to_app != 1 || app_boot != 1 || updater_had(BOOT, sizeof BOOT) || usb.sx_missed || sx_ready || so_w != so_r)
                lost_new++;
            run(frame_poll_0410, BOOT, sizeof BOOT, between, k);
            check(irq_fired == 1, "the interrupt came once (0.41.0)");
            if (between) {
                kept_old += to_app == 1 && !updater_had(BOOT, sizeof BOOT);
            } else if (to_app == 0) {
                lost_old++;
                /* ... as on the real FM-1: received and whole - the updater had it - and missed by no count */
                check(updater_had(BOOT, sizeof BOOT) && usb.sx_missed == 0 && usb.rx_xport == 0 && usb.rx_bad == 0 && !sx_ready && so_w == so_r,
                      "0.41.0: the frame lost went to the updater (ota.c's own ota_take), which let it go without a word, and no count of the USB's says so");
            }
        }
    snprintf(b, sizeof b, "0.41.1: the app's frame reaches the app whenever the interrupt brings it (%u moments, %u lost)", (unsigned)tried, (unsigned)lost_new);
    check(tried == 6 && lost_new == 0, b);
    snprintf(b, sizeof b, "0.41.0 and before: lost when the interrupt comes between its two looks (%u of 3), and only then (%u of 3 taken elsewhere)",
             (unsigned)lost_old, (unsigned)kept_old);
    check(lost_old == 3 && kept_old == 3, b);
    /* the installer's handshake (not the app's): answered with the identity by the updater's own code, whenever it
     * comes - in both ways (the two looks never lost one of the updater's: the second look was its own) */
    {
        static const uint8_t msg[7] = {0x00, 0x59, 0x11, 0x00, 0x00, 0x00, 0xFF};   /* 00 59, cmd 11, no body, the checksum of nothing */
        uint32_t ans_new = 0, ans_old = 0;
        HANDSHAKE[0] = 0xF0;
        handshake_len = 1u + ota_pack7(msg, sizeof msg, HANDSHAKE + 1);
        HANDSHAKE[handshake_len++] = 0xF7;
        for (between = 0; between <= 1; between++)
            for (k = 1; k <= 3; k++) {
                run(frame_poll, HANDSHAKE, handshake_len, between, k);
                ans_new += irq_fired == 1 && to_app == 0 && identity_answered() && !sx_ready && !flash_asked && usb.sx_missed == 0;
                run(frame_poll_0410, HANDSHAKE, handshake_len, between, k);
                ans_old += irq_fired == 1 && to_app == 0 && identity_answered() && !sx_ready && !flash_asked;
            }
        snprintf(b, sizeof b, "0.41.1: the installer's handshake is answered with the identity whenever it comes (%u of 6; 0.41.0: %u of 6)",
                 (unsigned)ans_new, (unsigned)ans_old);
        check(ans_new == 6 && ans_old == 6, b);
    }
    /* a frame that is nobody's (no 7D, no message of the updater's): the updater takes it and lets it go, no answer */
    for (between = 0; between <= 1; between++) {
        run(frame_poll, NOBODYS, sizeof NOBODYS, between, 2);
        check(to_app == 0 && updater_had(NOBODYS, sizeof NOBODYS) && !sx_ready && so_w == so_r && !flash_asked,
              "0.41.1: a frame that does not start with 7D goes to the updater, and is let go, whenever it comes");
    }
    /* two of the app's, a pass apart: both taken, the flag down after each */
    run(frame_poll, BOOT, sizeof BOOT, 1, 1);
    irq();
    frame_poll();
    check(to_app == 2 && app_boot == 2 && !updater_had(BOOT, sizeof BOOT) && !sx_ready && usb.sx_missed == 0, "two frames a pass apart: both the app's");
    /* a second one while the first still waits: the USB does not take it and says so (as ever: the host sends it again) */
    reset();
    irq_frame = BOOT; irq_len = sizeof BOOT;
    irq();
    irq();
    frame_poll();
    check(to_app == 1 && usb.sx_missed == 1 && !sx_ready, "a frame that comes while one waits: not taken, and counted (sx_missed)");
    /* nothing ready: nothing done, nothing waiting */
    reset();
    frame_poll();
    check(to_app == 0 && so_w == so_r && looks == 1, "no frame: one look, nothing else");
    /* the app's frame and then the handshake, a pass apart: each to its own */
    run(frame_poll, BOOT, sizeof BOOT, 1, 1);
    irq_frame = HANDSHAKE; irq_len = handshake_len;
    irq();
    frame_poll();
    check(to_app == 1 && app_boot == 1 && identity_answered() && !sx_ready && usb.sx_missed == 0, "the app's frame, then the handshake: each to its own");
    printf("sagga frame poll: %d checks, %d failures\n", checks, fails);
    return fails ? 1 : 0;
}
