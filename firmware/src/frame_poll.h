/* SPDX-License-Identifier: GPL-3.0-only */
/* SAGGA SEQ 0.41.1: the SysEx frame the USB has ready, once a pass of the main loop - whose it is, by ONE look at the
 * flag. The app's start with 7D (sagga_store.c: app_sysex); any other is the installer's handshake (ota.c).
 *
 * Until 0.41.0 platform_poll looked twice: the app took its frame if one was ready, then ota_service() was called
 * whatever had happened - and it takes ANY frame that is ready. The USB's interrupt (2 kHz) can finish a frame between
 * the two looks: an app's frame then went to the updater, was found not to be one of its own and was let go. No count
 * of the USB's saw it (it was received, and whole).
 * What the user's FM-1 showed: the PC test's BOOT lost 1 time in 73 with 0.41.0 and 3 in 71 with 0.38.0 - received
 * (rx_pkts one more than the frames the test had handled; sx_missed, rx_xport, rx_bad, rx_held all 0), never handled,
 * and the session after it ran on a machine that had not restarted; and of the test's own frames 3 to 8 in 10000 sent
 * again, every one a frame never handled the first time (its event came 406-417 ms late: the second of waiting less
 * the 600 ms of advance; an answer lost on the way back would have left it on time). These two looks are the one
 * path found in the firmware where a frame received whole is neither handled nor counted. That it is the path the
 * test's frames took the real FM-1 has said: 0.41.1 on it, 15 December 2026, the same plan of 39 sessions - none of
 * 30860 events sent again (9 with 0.41.0), the latest taken 11 ms late (409 ms). No BOOT lost either, which 39 in a
 * row do not prove (it was 4 in 215); why the BOOT was lost more often than the other frames is not explained.
 * In a live it is a pattern asked of the Pi that never comes.
 *
 * Now: no frame ready at the look, nothing is done, and one that comes in a moment later is there at the next pass
 * (the interrupt never writes over a frame that waits: usb.c, sx_collect). tests/sagga_frame_poll.c does both ways
 * with usb.c's and ota.c's own code and the interrupt at every point: the app's frame reaches the app, the installer's
 * handshake has its answer. */
#ifndef FRAME_POLL_H
#define FRAME_POLL_H
static void frame_poll(void)
{
    if (!sx_ready)
        return;
    RING_PUBLISH();                             /* the frame only after the flag (as ota_frame_get) */
    if (sx_frame_len && sx_frame[0] == 0x7Du) {
        app_sysex(sx_frame, sx_frame_len);
        ota_frame_done();
    } else
        ota_service();                          /* (it takes the frame: the handshake answered, anything else let go) */
}
#endif
