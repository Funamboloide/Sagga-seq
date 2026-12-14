/* SPDX-License-Identifier: GPL-3.0-only */
/* SAGGA SEQ on a Zynthian: what the platform (sagga_zyn.c, compiled inside the app) asks of Linux (zyn_io.c, compiled
 * apart, so that none of the system's headers reaches the app's code). docs/SAGGA-ZYNTHIAN.md says what it is for. */
#pragma once
#include <stdint.h>

typedef struct {
    const char *version;      /* what the panel's /info says */
    const char *dir;          /* the machine's state: the project slots, the settings (made if missing) */
    const char *www;          /* the folder of pannello.html */
    const char *client;       /* the ALSA client's name ("SAGGA SEQ"): its ports are "<client> 1" and "<client> 2" */
    const char *hold;         /* regex of the ALSA clients to hold before JACK takes them ("" = none) */
    const char *held_flag;    /* a file made once the first hold is done: the service waits for it, then JACK starts */
    const char *midi_log;     /* tests: every MIDI message out, with its time, to this file */
    int web_port;             /* the panel's port (0 = no panel) */
    int rt_prio;              /* SCHED_FIFO priority of the sequencer's loop (0 = an ordinary thread) */
    int no_alsa;              /* tests: no ALSA at all */
    int test_midi;            /* tests: the panel's /in takes MIDI too ("M 2 BF 76 7F", "S 2 F0 .. F7"), as if a port got it */
} zio_cfg_t;

int zio_init(const zio_cfg_t *c, uint16_t *fb);  /* 0: ready (without ALSA too: then the MIDI goes nowhere, said once) */
uint64_t zio_ns(void);                           /* nanoseconds since zio_init (CLOCK_MONOTONIC) */
void zio_wait_until(uint64_t ns);                /* sleep until that moment (a signal ends the wait) */
int zio_quit(void);                              /* 1 once SIGTERM / SIGINT came */
void zio_rt(void);                               /* the calling thread: SCHED_FIFO rt_prio; the memory used so far locked */
void zio_log(const char *fmt, ...) __attribute__((format(printf, 1, 2)));

/* MIDI. Cable 0 is the port "<client> 1" (the tracks, the clock: Zynthian sees it through a2jmidid), cable 1 the port
 * "<client> 2" (the grid, the remote, the SysEx: the bridge; never shown to JACK). */
#define ZIO_SX_MAX 8192u
int zio_midi_send(uint32_t cable, const uint8_t *p, uint32_t n);   /* one message, or one whole SysEx F0..F7: 0 sent */
int zio_midi_get(uint8_t *msg, uint32_t cap, uint32_t *n, uint8_t *cable);   /* 1: a message (a SysEx whole, F0..F7) */
void zio_hold_service(void);                     /* the devices that match `hold`: held (call it every few seconds) */
uint32_t zio_midi_drops(void);                   /* messages ALSA did not take */

/* the panel on the web */
typedef struct { char kind; uint8_t id; int16_t v; } zio_in_t;   /* 'b' button, 'k' key, 'e' encoder, 'm' MASTER, 'x' all up */
int zio_panel_take(zio_in_t *e);                 /* 1: an event of the panel, in order */
void zio_fb_lock(void);                          /* the screen: drawn under this lock, read by the panel under it */
void zio_fb_unlock(void);
void zio_fb_changed(void);
void zio_leds(const uint8_t *led, uint32_t n);   /* 0 off, 1 glow, 2 lit (n <= 64) */

/* files in `dir`: written whole, in the background (a new file, then renamed over the old one) */
int zio_load(const char *name, void *p, uint32_t n);         /* bytes read, -1: no file */
int zio_save(const char *name, const void *p, uint32_t n);   /* 0: queued (the data is copied) */
void zio_flush(void);                                        /* every save queued, written now */
