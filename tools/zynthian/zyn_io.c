/* SPDX-License-Identifier: GPL-3.0-only */
/* SAGGA SEQ on a Zynthian: Linux for the platform (sagga_zyn.c). The time, the ALSA sequencer and its two ports, the
 * Launchpads held before JACK can take them, the panel on the web, the files. A translation unit of its own: the
 * system's headers never meet the app's code.
 *
 * Why the Launchpads are held. Zynthian starts JACK with "-X raw": JACK opens every USB MIDI device's raw port, and a raw
 * port has one owner. The bridge (sagga_grid_bridge.py) reaches the Launchpads through the ALSA sequencer: it would find
 * them busy. A device subscribed through the sequencer is the sequencer's instead, and the sequencer shares it: held from
 * before JACK starts (the service is ordered before jack2), JACK skips it and the bridge opens it as on the RaspiMIDIHub.
 * Zynthian then never sees the Launchpads: no driver of its own on them, no pads turned into notes in its chains.
 *
 * Why port 1 has the type PORT and port 2 the capability NO_EXPORT. a2jmidid (Zynthian runs it without -e) shows JACK the
 * ALSA ports that are not hardware, and marks "physical" those whose type has PORT; Zynthian lists only physical sources
 * among its MIDI devices. So "SAGGA SEQ 1" becomes one of Zynthian's MIDI devices, and "SAGGA SEQ 2" (the grid's SysEx)
 * is never shown to JACK at all.
 */
#define _GNU_SOURCE
#include "zyn_io.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <errno.h>
#include <unistd.h>
#include <fcntl.h>
#include <signal.h>
#include <time.h>
#include <pthread.h>
#include <sched.h>
#include <regex.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <sys/un.h>
#include <stddef.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#ifndef ZIO_NOALSA
#include <alsa/asoundlib.h>
#endif

static zio_cfg_t cfg;
static char st_dir[512], www_dir[512];
static uint64_t t0;
static volatile sig_atomic_t quit_flag;

void zio_log(const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    fputs("sagga-zyn: ", stderr);
    vfprintf(stderr, fmt, ap);
    fputc('\n', stderr);
    va_end(ap);
}

/* ---- the time */
static uint64_t mono_ns(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000u + (uint64_t)t.tv_nsec;
}
uint64_t zio_ns(void) { return mono_ns() - t0; }
void zio_wait_until(uint64_t ns)
{
    uint64_t at = ns + t0;
    struct timespec ts;
    ts.tv_sec = (time_t)(at / 1000000000u);
    ts.tv_nsec = (long)(at % 1000000000u);
    while (clock_nanosleep(CLOCK_MONOTONIC, TIMER_ABSTIME, &ts, NULL) == EINTR && !quit_flag) { }
}
int zio_quit(void) { return quit_flag != 0; }
static void on_signal(int s) { (void)s; quit_flag = 1; }

void zio_rt(void)
{
    struct sched_param sp;
    int e;
    if (cfg.rt_prio <= 0) return;
    memset(&sp, 0, sizeof sp);
    sp.sched_priority = cfg.rt_prio;
    if ((e = pthread_setschedparam(pthread_self(), SCHED_FIFO, &sp)))
        zio_log("no real-time priority (%s): the sequencer runs as an ordinary program", strerror(e));
    if (mlockall(MCL_CURRENT))
        zio_log("memory not locked (%s)", strerror(errno));
}

/* mutexes that lend their priority: the sequencer's loop (real time) and the panel's threads share two of them */
static pthread_mutex_t fb_mx, st_mx, job_mx;
static void mx_init(pthread_mutex_t *m)
{
    pthread_mutexattr_t a;
    pthread_mutexattr_init(&a);
    pthread_mutexattr_setprotocol(&a, PTHREAD_PRIO_INHERIT);
    pthread_mutex_init(m, &a);
    pthread_mutexattr_destroy(&a);
}

/* ---- MIDI: the ALSA sequencer */
static FILE *mlog;
/* the tests' MIDI (--test-midi): what /in hands over, given out before what ALSA has */
#define TQ_N 32u
#define TQ_MAX 1024u
static struct { uint8_t b[TQ_MAX]; uint32_t n; uint8_t cable; } tq[TQ_N];
static uint32_t tq_r, tq_w;
static int test_get(uint8_t *msg, uint32_t cap, uint32_t *n, uint8_t *cable)
{
    int got = 0;
    if (!cfg.test_midi) return 0;
    pthread_mutex_lock(&st_mx);
    if (tq_r != tq_w) {
        uint32_t i = tq_r % TQ_N;
        if (tq[i].n <= cap) { memcpy(msg, tq[i].b, tq[i].n); *n = tq[i].n; *cable = tq[i].cable; got = 1; }
        tq_r++;
    }
    pthread_mutex_unlock(&st_mx);
    return got;
}
static uint32_t drops;
uint32_t zio_midi_drops(void) { return drops; }
static char held_list[512];                     /* the devices held now, for /info */
static int alsa_on;

static void mlog_put(uint32_t cable, const uint8_t *p, uint32_t n)
{
    uint64_t ns = zio_ns();
    uint32_t i;
    fprintf(mlog, "%llu.%03llu %u", (unsigned long long)(ns / 1000000u), (unsigned long long)(ns / 1000u % 1000u), cable + 1u);
    if (p[0] == 0xF0) fprintf(mlog, " SX %u", n);
    else for (i = 0; i < n; i++) fprintf(mlog, " %02X", p[i]);
    fputc('\n', mlog);
}

#ifndef ZIO_NOALSA
static snd_seq_t *sq;
static int sq_me = -1, sq_port[2] = {-1, -1}, sq_hold = -1;
static snd_midi_event_t *sq_dec[2], *sq_enc;
static uint8_t sx_buf[2][ZIO_SX_MAX];
static uint32_t sx_n[2];
static uint8_t sx_bad[2];
static regex_t hold_rx;
static int hold_set;

static int make_port(const char *name, unsigned caps, unsigned type, int num)
{
    snd_seq_port_info_t *pi;
    snd_seq_port_info_alloca(&pi);
    snd_seq_port_info_set_name(pi, name);
    snd_seq_port_info_set_capability(pi, caps);
    snd_seq_port_info_set_type(pi, type);
    snd_seq_port_info_set_midi_channels(pi, 16);
    snd_seq_port_info_set_port_specified(pi, 1);
    snd_seq_port_info_set_port(pi, num);
    if (snd_seq_create_port(sq, pi) < 0) return -1;
    return snd_seq_port_info_get_port(pi);
}

static int alsa_open(void)
{
    char nm[96];
    int e;
    const unsigned rw = SND_SEQ_PORT_CAP_READ | SND_SEQ_PORT_CAP_SUBS_READ | SND_SEQ_PORT_CAP_WRITE |
                        SND_SEQ_PORT_CAP_SUBS_WRITE | SND_SEQ_PORT_CAP_DUPLEX;
    if ((e = snd_seq_open(&sq, "default", SND_SEQ_OPEN_DUPLEX, SND_SEQ_NONBLOCK)) < 0) {
        zio_log("no ALSA sequencer (%s): no MIDI", snd_strerror(e));
        sq = NULL;
        return -1;
    }
    snd_seq_set_client_name(sq, cfg.client);
    snd_seq_set_client_pool_output(sq, 2000);
    snd_seq_set_client_pool_input(sq, 1000);
    sq_me = snd_seq_client_id(sq);
    snprintf(nm, sizeof nm, "%s 1", cfg.client);
    sq_port[0] = make_port(nm, rw, SND_SEQ_PORT_TYPE_MIDI_GENERIC | SND_SEQ_PORT_TYPE_APPLICATION | SND_SEQ_PORT_TYPE_PORT, 0);
    snprintf(nm, sizeof nm, "%s 2", cfg.client);
    sq_port[1] = make_port(nm, rw | SND_SEQ_PORT_CAP_NO_EXPORT, SND_SEQ_PORT_TYPE_MIDI_GENERIC | SND_SEQ_PORT_TYPE_APPLICATION, 1);
    snprintf(nm, sizeof nm, "%s hold", cfg.client);
    sq_hold = make_port(nm, SND_SEQ_PORT_CAP_READ | SND_SEQ_PORT_CAP_WRITE | SND_SEQ_PORT_CAP_NO_EXPORT, SND_SEQ_PORT_TYPE_APPLICATION, 2);
    if (sq_port[0] < 0 || sq_port[1] < 0 || snd_midi_event_new(ZIO_SX_MAX, &sq_dec[0]) < 0 ||
        snd_midi_event_new(ZIO_SX_MAX, &sq_dec[1]) < 0 || snd_midi_event_new(16, &sq_enc) < 0) {
        zio_log("ALSA: the ports could not be made: no MIDI");
        snd_seq_close(sq);
        sq = NULL;
        return -1;
    }
    snd_midi_event_no_status(sq_dec[0], 1);
    snd_midi_event_no_status(sq_dec[1], 1);
    snd_midi_event_no_status(sq_enc, 1);
    zio_log("ALSA: client %d \"%s\", ports %d (\"%s 1\": the tracks, to Zynthian) and %d (\"%s 2\": the grid)",
            sq_me, cfg.client, sq_port[0], cfg.client, sq_port[1], cfg.client);
    alsa_on = 1;
    return 0;
}

/* one subscription that keeps a device's port open through the sequencer (JACK's raw driver then finds it busy) */
static struct { int c, p, dir; } hold_said[64];
static uint32_t hold_said_n;
static int hold_one(snd_seq_port_subscribe_t *sub, const snd_seq_addr_t *from, const snd_seq_addr_t *to, const char *nm, int dev_c, int dev_p, int dir)
{
    uint32_t i;
    int e;
    snd_seq_port_subscribe_set_sender(sub, from);
    snd_seq_port_subscribe_set_dest(sub, to);
    if (snd_seq_get_port_subscription(sq, sub) == 0) return 1;      /* held already */
    if ((e = snd_seq_subscribe_port(sq, sub)) == 0) {
        zio_log("held %s %d:%d (%s): JACK cannot take it, the bridge can", nm, dev_c, dev_p, dir == 1 ? "in" : "out");
        return 1;
    }
    for (i = 0; i < hold_said_n; i++)
        if (hold_said[i].c == dev_c && hold_said[i].p == dev_p && hold_said[i].dir == dir) return 0;
    if (hold_said_n < 64u) { hold_said[hold_said_n].c = dev_c; hold_said[hold_said_n].p = dev_p; hold_said[hold_said_n].dir = dir; hold_said_n++; }
    zio_log("could not hold %s %d:%d (%s: %s) - JACK has it already? (sagga-zyn must start before JACK: docs/SAGGA-ZYNTHIAN.md)",
            nm, dev_c, dev_p, dir == 1 ? "in" : "out", snd_strerror(e));
    return 0;
}

void zio_hold_service(void)
{
    snd_seq_client_info_t *ci;
    snd_seq_port_info_t *pi;
    snd_seq_port_subscribe_t *sub;
    snd_seq_addr_t me, a;
    char list[sizeof held_list];
    size_t ln = 0;
    if (!sq || !hold_set || sq_hold < 0) return;
    snd_seq_client_info_alloca(&ci);
    snd_seq_port_info_alloca(&pi);
    snd_seq_port_subscribe_alloca(&sub);
    me.client = (unsigned char)sq_me;
    me.port = (unsigned char)sq_hold;
    list[0] = 0;
    snd_seq_client_info_set_client(ci, -1);
    while (snd_seq_query_next_client(sq, ci) >= 0) {
        int c = snd_seq_client_info_get_client(ci), got = 0;
        const char *nm = snd_seq_client_info_get_name(ci);
        if (c == sq_me || regexec(&hold_rx, nm, 0, NULL, 0)) continue;
        snd_seq_port_info_set_client(pi, c);
        snd_seq_port_info_set_port(pi, -1);
        while (snd_seq_query_next_port(sq, pi) >= 0) {
            unsigned caps = snd_seq_port_info_get_capability(pi);
            int p = snd_seq_port_info_get_port(pi);
            a.client = (unsigned char)c;
            a.port = (unsigned char)p;
            if ((caps & (SND_SEQ_PORT_CAP_READ | SND_SEQ_PORT_CAP_SUBS_READ)) == (SND_SEQ_PORT_CAP_READ | SND_SEQ_PORT_CAP_SUBS_READ))
                got |= hold_one(sub, &a, &me, nm, c, p, 1);
            if ((caps & (SND_SEQ_PORT_CAP_WRITE | SND_SEQ_PORT_CAP_SUBS_WRITE)) == (SND_SEQ_PORT_CAP_WRITE | SND_SEQ_PORT_CAP_SUBS_WRITE))
                got |= hold_one(sub, &me, &a, nm, c, p, 2);
        }
        if (got && ln + strlen(nm) + 16u < sizeof list)
            ln += (size_t)snprintf(list + ln, sizeof list - ln, "%s%s [%d]", ln ? ", " : "", nm, c);
    }
    pthread_mutex_lock(&st_mx);
    memcpy(held_list, list, sizeof list);
    pthread_mutex_unlock(&st_mx);
}

int zio_midi_get(uint8_t *msg, uint32_t cap, uint32_t *n, uint8_t *cable)
{
    snd_seq_event_t *ev;
    uint8_t tmp[16];
    if (test_get(msg, cap, n, cable)) return 1;
    for (;;) {
        int r;
        long k;
        uint8_t cab;
        if (!sq) return 0;
        r = snd_seq_event_input(sq, &ev);
        if (r == -ENOSPC) { zio_log("ALSA: MIDI in overrun (events lost)"); continue; }
        if (r < 0 || !ev) return 0;                          /* (-EAGAIN: nothing more now) */
        if (ev->dest.port == sq_hold) continue;              /* (what the held devices play: the bridge has it too) */
        cab = ev->dest.port == sq_port[1] ? 1u : 0u;
        if (ev->type == SND_SEQ_EVENT_SYSEX) {               /* a SysEx, whole or in pieces: F0 starts it, F7 ends it */
            const uint8_t *p = (const uint8_t *)ev->data.ext.ptr;
            uint32_t len = ev->data.ext.len, i;
            for (i = 0; i < len; i++) {
                uint8_t b = p[i];
                if (b == 0xF0) { sx_n[cab] = 0; sx_bad[cab] = 0; }
                if (sx_n[cab] < ZIO_SX_MAX) sx_buf[cab][sx_n[cab]++] = b; else sx_bad[cab] = 1;
                if (b == 0xF7) {
                    uint32_t m = sx_n[cab];
                    int ok = !sx_bad[cab] && sx_buf[cab][0] == 0xF0 && m <= cap;
                    sx_n[cab] = 0;
                    sx_bad[cab] = 0;
                    if (ok) {
                        memcpy(msg, sx_buf[cab], m);
                        *n = m;
                        *cable = cab;
                        return 1;                            /* (the bytes after an F7 in the same event: none in practice) */
                    }
                }
            }
            continue;
        }
        k = snd_midi_event_decode(sq_dec[cab], tmp, sizeof tmp, ev);
        if (k <= 0 || (uint32_t)k > cap) continue;           /* (not a MIDI message: a port's news and the like) */
        memcpy(msg, tmp, (size_t)k);
        *n = (uint32_t)k;
        *cable = cab;
        return 1;
    }
}

int zio_midi_send(uint32_t cable, const uint8_t *p, uint32_t n)
{
    snd_seq_event_t ev;
    if (!n || cable > 1u) return -1;
    if (mlog) mlog_put(cable, p, n);
    if (!sq) return 0;
    snd_seq_ev_clear(&ev);
    if (p[0] == 0xF0) snd_seq_ev_set_sysex(&ev, n, (void *)p);
    else {
        long k;
        snd_midi_event_reset_encode(sq_enc);
        k = snd_midi_event_encode(sq_enc, p, (long)n, &ev);
        if (k < (long)n || ev.type == SND_SEQ_EVENT_NONE) { drops++; return -1; }
    }
    snd_seq_ev_set_source(&ev, sq_port[cable]);
    snd_seq_ev_set_subs(&ev);
    snd_seq_ev_set_direct(&ev);
    if (snd_seq_event_output_direct(sq, &ev) < 0) { drops++; return -1; }
    return 0;
}
#else
static int alsa_open(void) { zio_log("built without ALSA: no MIDI"); return -1; }
void zio_hold_service(void) { }
int zio_midi_get(uint8_t *msg, uint32_t cap, uint32_t *n, uint8_t *cable) { return test_get(msg, cap, n, cable); }
int zio_midi_send(uint32_t cable, const uint8_t *p, uint32_t n)
{
    if (!n || cable > 1u) return -1;
    if (mlog) mlog_put(cable, p, n);
    return 0;
}
#endif

/* ---- the files: written whole by a thread of their own (a new file, synced, then renamed over the old one) */
typedef struct { char name[64]; uint8_t *data; uint32_t n, cap; int want; } job_t;
static job_t jobs[4];
static pthread_cond_t job_cv = PTHREAD_COND_INITIALIZER, job_done_cv = PTHREAD_COND_INITIALIZER;
static int job_busy;

int zio_load(const char *name, void *p, uint32_t n)
{
    char path[640];
    FILE *f;
    size_t k;
    snprintf(path, sizeof path, "%s/%s", st_dir, name);
    if (!(f = fopen(path, "rb"))) return -1;
    k = fread(p, 1, n, f);
    fclose(f);
    return (int)k;
}

int zio_save(const char *name, const void *p, uint32_t n)
{
    int i, slot = -1;
    pthread_mutex_lock(&job_mx);
    for (i = 0; i < 4; i++) if (jobs[i].name[0] && !strcmp(jobs[i].name, name)) slot = i;
    for (i = 0; i < 4 && slot < 0; i++) if (!jobs[i].name[0]) slot = i;
    if (slot < 0 || strlen(name) >= sizeof jobs[0].name) { pthread_mutex_unlock(&job_mx); return -1; }
    if (jobs[slot].cap < n) {
        uint8_t *d = realloc(jobs[slot].data, n);
        if (!d) { pthread_mutex_unlock(&job_mx); return -1; }
        jobs[slot].data = d;
        jobs[slot].cap = n;
    }
    strcpy(jobs[slot].name, name);
    memcpy(jobs[slot].data, p, n);
    jobs[slot].n = n;
    jobs[slot].want = 1;
    pthread_cond_signal(&job_cv);
    pthread_mutex_unlock(&job_mx);
    return 0;
}

static int write_file(const char *name, const uint8_t *p, uint32_t n)
{
    char path[640], tmp[660];
    int fd, ok;
    snprintf(path, sizeof path, "%s/%s", st_dir, name);
    snprintf(tmp, sizeof tmp, "%s.new", path);
    if ((fd = open(tmp, O_WRONLY | O_CREAT | O_TRUNC, 0644)) < 0) return -1;
    ok = write(fd, p, n) == (ssize_t)n && fsync(fd) == 0;
    if (close(fd)) ok = 0;
    if (!ok || rename(tmp, path)) { unlink(tmp); return -1; }
    if ((fd = open(st_dir, O_RDONLY | O_DIRECTORY)) >= 0) { fsync(fd); close(fd); }   /* (the rename itself, on the card) */
    return 0;
}

static void *saver_main(void *arg)
{
    static uint8_t *buf;
    static uint32_t cap;
    (void)arg;
    pthread_mutex_lock(&job_mx);
    for (;;) {
        int i, any = -1;
        char name[64];
        uint32_t n;
        for (i = 0; i < 4; i++) if (jobs[i].want) { any = i; break; }
        if (any < 0) { pthread_cond_broadcast(&job_done_cv); pthread_cond_wait(&job_cv, &job_mx); continue; }
        if (cap < jobs[any].n) { uint8_t *d = realloc(buf, jobs[any].n); if (!d) { jobs[any].want = 0; continue; } buf = d; cap = jobs[any].n; }
        n = jobs[any].n;
        memcpy(buf, jobs[any].data, n);
        strcpy(name, jobs[any].name);
        jobs[any].want = 0;
        job_busy = 1;
        pthread_mutex_unlock(&job_mx);
        if (write_file(name, buf, n)) zio_log("could not write %s/%s (%s)", st_dir, name, strerror(errno));
        pthread_mutex_lock(&job_mx);
        job_busy = 0;
    }
    return NULL;
}

void zio_flush(void)
{
    int i, wait;
    pthread_mutex_lock(&job_mx);
    for (;;) {
        for (wait = job_busy, i = 0; i < 4; i++) wait |= jobs[i].want;
        if (!wait) break;
        pthread_cond_wait(&job_done_cv, &job_mx);
    }
    pthread_mutex_unlock(&job_mx);
}

/* ---- the panel on the web: pannello.html, the screen and the lights (/f), the hands (/in), the state (/info) */
static uint16_t *fb_px;
static uint32_t fb_seq = 1u;
static uint8_t led_now[64];
static uint32_t led_n, led_seq = 1u;
static zio_in_t inq[1024];
static uint32_t inq_r, inq_w;
static int web_conns;

void zio_fb_lock(void) { pthread_mutex_lock(&fb_mx); }
void zio_fb_unlock(void) { pthread_mutex_unlock(&fb_mx); }
void zio_fb_changed(void) { __atomic_add_fetch(&fb_seq, 1u, __ATOMIC_RELAXED); }

void zio_leds(const uint8_t *led, uint32_t n)
{
    if (n > sizeof led_now) n = sizeof led_now;
    pthread_mutex_lock(&st_mx);
    if (n != led_n || memcmp(led_now, led, n)) { memcpy(led_now, led, n); led_n = n; led_seq++; }
    pthread_mutex_unlock(&st_mx);
}

int zio_panel_take(zio_in_t *e)
{
    int got = 0;
    pthread_mutex_lock(&st_mx);
    if (inq_r != inq_w) { *e = inq[inq_r % 1024u]; inq_r++; got = 1; }
    pthread_mutex_unlock(&st_mx);
    return got;
}
static void panel_put(char kind, int id, int v)
{
    pthread_mutex_lock(&st_mx);
    if (inq_w - inq_r < 1024u) {
        zio_in_t *e = &inq[inq_w % 1024u];
        e->kind = kind;
        e->id = (uint8_t)id;
        e->v = (int16_t)(v < -32768 ? -32768 : v > 32767 ? 32767 : v);
        inq_w++;
    }
    pthread_mutex_unlock(&st_mx);
}

static int send_all(int fd, const void *p, size_t n)
{
    const char *c = p;
    while (n) {
        ssize_t k = send(fd, c, n, MSG_NOSIGNAL);
        if (k < 0) { if (errno == EINTR) continue; return -1; }
        c += k;
        n -= (size_t)k;
    }
    return 0;
}
static int reply(int fd, int code, const char *type, const void *body, size_t n, int keep)
{
    char h[320];
    const char *why = code == 200 ? "OK" : code == 204 ? "No Content" : code == 404 ? "Not Found" : "Bad Request";
    int hl = snprintf(h, sizeof h, "HTTP/1.1 %d %s\r\nContent-Type: %s\r\nContent-Length: %zu\r\nCache-Control: no-store\r\n"
                      "Connection: %s\r\n\r\n", code, why, type, n, keep ? "keep-alive" : "close");
    if (send_all(fd, h, (size_t)hl)) return -1;
    return n ? send_all(fd, body, n) : 0;
}

static uint32_t rle(const uint16_t *px, uint32_t n, uint8_t *out)   /* runs of one colour: [length 1-255][low][high] */
{
    uint32_t i = 0, o = 0;
    while (i < n) {
        uint16_t c = px[i];
        uint32_t r = 1;
        while (i + r < n && r < 255u && px[i + r] == c) r++;
        out[o++] = (uint8_t)r;
        out[o++] = (uint8_t)c;
        out[o++] = (uint8_t)(c >> 8);
        i += r;
    }
    return o;
}

#define FB_PX (240u * 240u)
#define FRAME_MAX (16u + 64u + 3u * FB_PX)
static void put32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }

/* /f?s=SCREEN&l=LIGHTS: what changed since those numbers (waiting up to 150 ms for something to change). The answer:
 * "SGQ1", the screen's number, the lights' number, 1 if the screen follows, the lights' count, the lights, the screen */
static int web_frame(int fd, const char *q, uint16_t *cpy, uint8_t *out, int keep)
{
    uint32_t s = 0, l = 0, fs = 0, ls = 0, n, i, nl;
    const char *a;
    if ((a = strstr(q, "s="))) s = (uint32_t)strtoul(a + 2, NULL, 10);
    if ((a = strstr(q, "l="))) l = (uint32_t)strtoul(a + 2, NULL, 10);
    for (i = 0; i < 10u; i++) {
        fs = __atomic_load_n(&fb_seq, __ATOMIC_RELAXED);
        pthread_mutex_lock(&st_mx);
        ls = led_seq;
        pthread_mutex_unlock(&st_mx);
        if (fs != s || ls != l || quit_flag) break;
        usleep(15000);
    }
    memcpy(out, "SGQ1", 4);
    put32(out + 4, fs);
    put32(out + 8, ls);
    out[12] = fs != s ? 1u : 0u;
    pthread_mutex_lock(&st_mx);
    nl = led_n;
    out[13] = (uint8_t)nl;
    memcpy(out + 14, led_now, nl);
    pthread_mutex_unlock(&st_mx);
    n = 14u + nl;
    if (out[12]) {
        pthread_mutex_lock(&fb_mx);
        memcpy(cpy, fb_px, FB_PX * 2u);
        pthread_mutex_unlock(&fb_mx);
        n += rle(cpy, FB_PX, out + n);
    }
    return reply(fd, 200, "application/octet-stream", out, n, keep);
}

static void web_in(const char *body)               /* lines "b 12 1", "k 7 0", "e 2 -1", "m 640", "x" */
{
    const char *p = body;
    while (*p) {
        char k = 0;
        int id = 0, v = 0, got = sscanf(p, " %c %d %d", &k, &id, &v);
        if (cfg.test_midi && (k == 'M' || k == 'S')) {         /* (the tests: "M 2 BF 76 7F", "S 2 F0 7D .. F7") */
            const char *q = p;
            unsigned cab = 1, v8;
            int used = 0;
            while (*q == ' ') q++;
            q++;
            if (sscanf(q, " %u%n", &cab, &used) == 1 && cab >= 1u && cab <= 2u) {
                pthread_mutex_lock(&st_mx);
                if (tq_w - tq_r < TQ_N) {
                    uint32_t i = tq_w % TQ_N;
                    tq[i].n = 0;
                    tq[i].cable = (uint8_t)(cab - 1u);
                    q += used;
                    while (tq[i].n < TQ_MAX && sscanf(q, " %x%n", &v8, &used) == 1) { tq[i].b[tq[i].n++] = (uint8_t)v8; q += used; }
                    if (tq[i].n) tq_w++;
                }
                pthread_mutex_unlock(&st_mx);
            }
        }
        else if (got >= 1 && k == 'x') panel_put('x', 0, 0);
        else if (got >= 2 && k == 'm') panel_put('m', 0, id);
        else if (got == 3 && (k == 'b' || k == 'k' || k == 'e') && id >= 0 && id < 64) panel_put(k, id, v);
        while (*p && *p != '\n') p++;
        if (*p) p++;
    }
}

static void json_str(char *o, size_t cap, const char *s)   /* (a string for /info, quoted) */
{
    size_t n = 0;
    if (cap < 3) return;
    o[n++] = '"';
    for (; *s && n + 3 < cap; s++) if (*s != '"' && *s != '\\' && (unsigned char)*s >= 32u) o[n++] = *s;
    o[n++] = '"';
    o[n] = 0;
}

static int web_info(int fd, int keep)
{
    char b[1400], v[96], c[96], h[600];
    int n;
    json_str(v, sizeof v, cfg.version ? cfg.version : "?");
    json_str(c, sizeof c, cfg.client);
    pthread_mutex_lock(&st_mx);
    json_str(h, sizeof h, held_list);
    pthread_mutex_unlock(&st_mx);
    n = snprintf(b, sizeof b, "{\"app\":\"SAGGA SEQ\",\"version\":%s,\"client\":%s,\"alsa\":%d,\"held\":%s,\"midi_drops\":%u}\n",
                 v, c, alsa_on, h, drops);
    return reply(fd, 200, "application/json", b, (size_t)n, keep);
}

static int web_file(int fd, const char *name, const char *type, int keep)
{
    char path[640];
    static const char NONE[] = "pannello.html non trovato: va messo accanto a sagga-zyn (o in --www)\n";
    FILE *f;
    char *d;
    long n;
    int rc;
    snprintf(path, sizeof path, "%s/%s", www_dir, name);
    if (!(f = fopen(path, "rb"))) return reply(fd, 404, "text/plain; charset=utf-8", NONE, sizeof NONE - 1u, keep);
    fseek(f, 0, SEEK_END);
    n = ftell(f);
    fseek(f, 0, SEEK_SET);
    if (n < 0 || n > (1L << 20) || !(d = malloc((size_t)n + 1u))) { fclose(f); return reply(fd, 404, "text/plain", "", 0, keep); }
    n = (long)fread(d, 1, (size_t)n, f);
    fclose(f);
    rc = reply(fd, 200, type, d, (size_t)n, keep);
    free(d);
    return rc;
}

#define REQ_MAX 16384u
static void *web_conn_main(void *arg)
{
    int fd = (int)(intptr_t)arg, one = 1;
    char *req = malloc(REQ_MAX + 1u);
    uint16_t *cpy = malloc(FB_PX * 2u);
    uint8_t *out = malloc(FRAME_MAX);
    size_t have = 0;
    struct timeval tv;
    tv.tv_sec = 30;
    tv.tv_usec = 0;
    setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof tv);
    setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof one);
    while (req && cpy && out && !quit_flag) {
        char method[8], path[512], *end, *cl, *body;
        size_t hlen, clen = 0;
        int keep = 1, rc;
        while (!(end = memmem(req, have, "\r\n\r\n", 4))) {
            ssize_t k;
            if (have >= REQ_MAX) goto done;
            k = recv(fd, req + have, REQ_MAX - have, 0);
            if (k <= 0) goto done;
            have += (size_t)k;
        }
        hlen = (size_t)(end - req) + 4u;
        req[hlen - 2u] = 0;                                  /* (the headers as one string; the body starts at hlen) */
        if (sscanf(req, "%7s %511s", method, path) != 2) goto done;
        if ((cl = strcasestr(req, "\r\nContent-Length:"))) clen = (size_t)strtoul(cl + 17, NULL, 10);
        if (strcasestr(req, "\r\nConnection: close") || strstr(req, " HTTP/1.0\r\n")) keep = 0;
        if (clen > 8192u) goto done;
        while (have < hlen + clen) {
            ssize_t k = recv(fd, req + have, REQ_MAX - have, 0);
            if (k <= 0) goto done;
            have += (size_t)k;
        }
        body = req + hlen;
        {
            char save = body[clen];
            body[clen] = 0;
            if (!strcmp(method, "GET") && (!strcmp(path, "/") || !strcmp(path, "/pannello.html")))
                rc = web_file(fd, "pannello.html", "text/html; charset=utf-8", keep);
            else if (!strcmp(method, "GET") && !strncmp(path, "/f", 2) && (path[2] == 0 || path[2] == '?'))
                rc = web_frame(fd, path + 2, cpy, out, keep);
            else if (!strcmp(method, "POST") && !strcmp(path, "/in")) { web_in(body); rc = reply(fd, 204, "text/plain", "", 0, keep); }
            else if (!strcmp(method, "GET") && !strcmp(path, "/info")) rc = web_info(fd, keep);
            else rc = reply(fd, 404, "text/plain", "", 0, keep);
            body[clen] = save;
        }
        memmove(req, req + hlen + clen, have - hlen - clen);
        have -= hlen + clen;
        if (rc || !keep) break;
    }
done:
    close(fd);
    free(req);
    free(cpy);
    free(out);
    __atomic_sub_fetch(&web_conns, 1, __ATOMIC_RELAXED);
    return NULL;
}

static void *web_accept_main(void *arg)
{
    int lfd = (int)(intptr_t)arg;
    pthread_attr_t at;
    pthread_attr_init(&at);
    pthread_attr_setdetachstate(&at, PTHREAD_CREATE_DETACHED);
    pthread_attr_setstacksize(&at, 256u * 1024u);
    for (;;) {
        pthread_t th;
        int c = accept(lfd, NULL, NULL);
        if (c < 0) { if (errno != EINTR) usleep(100000); continue; }
        if (__atomic_add_fetch(&web_conns, 1, __ATOMIC_RELAXED) > 32 ||
            pthread_create(&th, &at, web_conn_main, (void *)(intptr_t)c)) {
            __atomic_sub_fetch(&web_conns, 1, __ATOMIC_RELAXED);
            close(c);
        }
    }
    return NULL;
}

static int web_start(int port)
{
    int fd, one = 1, zero = 0;
    pthread_t th;
    struct sockaddr_in6 a6;
    struct sockaddr_in a4;
    if ((fd = socket(AF_INET6, SOCK_STREAM, 0)) >= 0) {             /* both IPv6 and IPv4 when the system allows */
        setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
        setsockopt(fd, IPPROTO_IPV6, IPV6_V6ONLY, &zero, sizeof zero);
        memset(&a6, 0, sizeof a6);
        a6.sin6_family = AF_INET6;
        a6.sin6_addr = in6addr_any;
        a6.sin6_port = htons((uint16_t)port);
        if (bind(fd, (struct sockaddr *)&a6, sizeof a6) || listen(fd, 16)) { close(fd); fd = -1; }
    }
    if (fd < 0 && (fd = socket(AF_INET, SOCK_STREAM, 0)) >= 0) {
        setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
        memset(&a4, 0, sizeof a4);
        a4.sin_family = AF_INET;
        a4.sin_addr.s_addr = htonl(INADDR_ANY);
        a4.sin_port = htons((uint16_t)port);
        if (bind(fd, (struct sockaddr *)&a4, sizeof a4) || listen(fd, 16)) { close(fd); fd = -1; }
    }
    if (fd < 0) { zio_log("the panel's port %d could not be opened (%s): no panel", port, strerror(errno)); return -1; }
    if (pthread_create(&th, NULL, web_accept_main, (void *)(intptr_t)fd)) { close(fd); return -1; }
    pthread_detach(th);
    zio_log("the panel: http://<this machine>:%d/", port);
    return 0;
}

/* ---- the start */
/* systemd (Type=notify): ready once the devices are held - JACK, ordered after this service, starts only then */
static void sd_ready(void)
{
    const char *p = getenv("NOTIFY_SOCKET");
    struct sockaddr_un a;
    size_t n;
    int fd;
    if (!p || !p[0] || (n = strlen(p)) >= sizeof a.sun_path) return;
    memset(&a, 0, sizeof a);
    a.sun_family = AF_UNIX;
    memcpy(a.sun_path, p, n);
    if (a.sun_path[0] == '@') a.sun_path[0] = 0;                 /* (an abstract socket) */
    if ((fd = socket(AF_UNIX, SOCK_DGRAM | SOCK_CLOEXEC, 0)) < 0) return;
    if (sendto(fd, "READY=1", 7, 0, (struct sockaddr *)&a, (socklen_t)(offsetof(struct sockaddr_un, sun_path) + n)) < 0)
        zio_log("systemd not told (%s)", strerror(errno));
    close(fd);
}

static void mkdirs(const char *dir)
{
    char p[512];
    size_t i;
    snprintf(p, sizeof p, "%s", dir);
    for (i = 1; p[i]; i++)
        if (p[i] == '/') { p[i] = 0; mkdir(p, 0755); p[i] = '/'; }
    mkdir(p, 0755);
}

int zio_init(const zio_cfg_t *c, uint16_t *fb)
{
    struct sigaction sa;
    pthread_t th;
    t0 = mono_ns();
    cfg = *c;
    fb_px = fb;
    mx_init(&fb_mx);
    mx_init(&st_mx);
    mx_init(&job_mx);
    memset(&sa, 0, sizeof sa);
    sa.sa_handler = on_signal;
    sigaction(SIGTERM, &sa, NULL);
    sigaction(SIGINT, &sa, NULL);
    signal(SIGPIPE, SIG_IGN);
    snprintf(st_dir, sizeof st_dir, "%s", c->dir);
    snprintf(www_dir, sizeof www_dir, "%s", c->www ? c->www : ".");
    mkdirs(st_dir);
    if (c->midi_log && !(mlog = fopen(c->midi_log, "w"))) zio_log("cannot write %s", c->midi_log);
    if (mlog) setvbuf(mlog, NULL, _IOLBF, 0);
    if (c->held_flag) unlink(c->held_flag);
    if (!c->no_alsa) alsa_open();
#ifndef ZIO_NOALSA
    if (sq && c->hold && c->hold[0]) {
        if (regcomp(&hold_rx, c->hold, REG_EXTENDED | REG_ICASE | REG_NOSUB)) zio_log("--hold: not a regex: %s", c->hold);
        else hold_set = 1;
    }
#endif
    zio_hold_service();                                  /* first: the devices held before JACK, then the flag */
    if (c->held_flag) {
        FILE *f = fopen(c->held_flag, "w");
        if (f) { fputs("held\n", f); fclose(f); }
    }
    sd_ready();
    if (pthread_create(&th, NULL, saver_main, NULL)) { zio_log("no thread for the files"); return -1; }
    pthread_detach(th);
    if (c->web_port > 0) web_start(c->web_port);
    return 0;
}
