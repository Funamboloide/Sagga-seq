/* SPDX-License-Identifier: GPL-3.0-only */
/* 0.41: what each pattern was loaded as, and whether it waits to be heard, is chunk 9 of the image (SQ_CHUNK_PS), which
 * 0.40.0 - as every firmware before it - skips. So:
 *   - a project of 0.41 goes 0.41 -> 0.40.0 -> 0.41 and comes back with no pattern's part known and none waiting, the
 *     rest - the patterns' genres of chunk 8 too - as it was: a pattern that waited there enters as steps, in 0.40.0
 *     and after it;
 *   - a project in which no pattern says its part is saved by 0.40.0 and by 0.41 byte for byte;
 *   - 0.40.0's own projects open in 0.41 and are saved again byte for byte.
 * Built twice by tests/sagga_compat40.sh: against this core ("write", "check") and against 0.40.0's as released
 * ("relay", -DOLD40).
 *   write DIR   0.41's projects (c41_N), what must come back after 0.40.0 (e41_N), which 0.40.0 can hold whole
 *   relay DIR   0.40.0 opens c41_N and saves it again (c40_N), the same with e41_N (q40_N); its own projects (o40_N)
 *   check DIR   0.41 opens c40_N: e41_N's project; q40_N is e41_N byte for byte; o40_N saved again by 0.41 byte for byte */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "sagga_seq_core.h"

#define PROJECTS 40u
static sq_project_t a, b;
static uint8_t img[600000], img2[600000];
static uint32_t rs;
static uint32_t rnd(void) { rs = rs * 1103515245u + 12345u; return rs >> 8; }

static int put(const char *dir, const char *what, uint32_t k, const uint8_t *p, uint32_t n)
{
    char path[512];
    FILE *f;
    snprintf(path, sizeof path, "%s/%s_%u", dir, what, k);
    if (!(f = fopen(path, "wb")) || fwrite(p, 1, n, f) != n) { printf("compat: cannot write %s\n", path); return -1; }
    fclose(f);
    return 0;
}
static long get(const char *dir, const char *what, uint32_t k, uint8_t *p, uint32_t cap)
{
    char path[512];
    FILE *f;
    long n;
    snprintf(path, sizeof path, "%s/%s_%u", dir, what, k);
    if (!(f = fopen(path, "rb"))) { printf("compat: cannot read %s\n", path); return -1; }
    n = (long)fread(p, 1, cap, f);
    fclose(f);
    return n;
}
/* a project of chance bytes, put right by the sanitiser (k: which), as the core it is built for has it */
static void chance(sq_project_t *p, uint32_t k)
{
    uint8_t *q = (uint8_t *)p;
    uint32_t i, t, every = 3u + k % 9u;
    rs = (k + 11u) * 2246822519u;
    sq_project_init(p);
    for (i = 0; i < sizeof *p; i++) if (rnd() % (every * 4u) == 0u) q[i] = (uint8_t)rnd();
    for (t = 0; t < SQ_TRACKS; t++) for (i = 0; i < SQ_PATTERNS * SQ_STEPS; i++) p->step[t][i / SQ_STEPS][i % SQ_STEPS].flags &= (uint8_t)~SQ_STEP_GHOST;
    sq_project_sanitize(p);
}

int main(int argc, char **argv)
{
    uint32_t k, n, bad = 0u;
    long m;
    if (argc != 3) { printf("usage: write|relay|check DIR\n"); return 2; }
#ifdef OLD40
    if (strcmp(argv[1], "relay")) return 2;
    for (k = 0; k < PROJECTS; k++) {
        if ((m = get(argv[2], "c41", k, img, sizeof img)) < 0) return 1;
        if (sq_image_ok(img, (uint32_t)m) || sq_deserialize(&a, img, (uint32_t)m)) { printf("compat: 0.40.0 refuses project %u\n", k); bad++; continue; }
        n = sq_serialize(&a, img, sizeof img);
        if (!n || put(argv[2], "c40", k, img, n)) return 1;
        if ((m = get(argv[2], "e41", k, img, sizeof img)) < 0) return 1;
        if (sq_image_ok(img, (uint32_t)m) || sq_deserialize(&a, img, (uint32_t)m)) { printf("compat: 0.40.0 refuses plain project %u\n", k); bad++; continue; }
        n = sq_serialize(&a, img, sizeof img);
        if (!n || put(argv[2], "q40", k, img, n)) return 1;
        chance(&a, k + 100u);
        n = sq_serialize(&a, img, sizeof img);
        if (!n || put(argv[2], "o40", k, img, n)) return 1;
    }
    printf("compat 0.40.0: %u projects of 0.41 opened and saved again by 0.40.0, %u refused; %u of its own saved\n", PROJECTS - bad, bad, PROJECTS);
    return bad ? 1 : 0;
#else
    if (!strcmp(argv[1], "write")) {
        uint32_t parts = 0u, waits = 0u;
        for (k = 0; k < PROJECTS; k++) {
            uint32_t t2, p2, w = 0u;
            chance(&a, k);
            if (k % 4u != 3u) {                           /* in three of four, most patterns say their genre, their part - and some wait */
                for (t2 = 0; t2 < SQ_TRACKS; t2++) for (p2 = 0; p2 < SQ_PATTERNS; p2++) {
                    a.pat_genre[t2][p2] = (uint8_t)(rnd() % (SQ_SET_GENRES + 1u));
                    a.pat_src[t2][p2].func = (uint8_t)(rnd() % 4u ? rnd() % 27u : 255u);
                    a.pat_src[t2][p2].var = (uint8_t)(rnd() % 250u);
                    a.pat_src[t2][p2].flags = (uint8_t)(rnd() % 2u ? SQ_PS_WAITS | (rnd() & SQ_PS_ALL) : 0u);
                }
                sq_project_sanitize(&a);
            }
            for (t2 = 0; t2 < SQ_TRACKS; t2++) for (p2 = 0; p2 < SQ_PATTERNS; p2++) if (a.pat_src[t2][p2].flags & SQ_PS_WAITS) w++;
            n = sq_serialize(&a, img, sizeof img);
            if (!n || put(argv[2], "c41", k, img, n)) return 1;
            if (sq_image_chunk_at(img, n, SQ_CHUNK_PS)) parts++;
            if (w) waits++;
            memset(&b, 0x5A, sizeof b);                   /* (0.41 itself: all of it, round its own image) */
            if (sq_deserialize(&b, img, n) || memcmp(&a, &b, sizeof a)) { printf("compat: 0.41 loses something of project %u\n", k); bad++; }
            for (t2 = 0; t2 < SQ_TRACKS; t2++)            /* what 0.40.0 keeps of it: all but chunk 9 */
                for (p2 = 0; p2 < SQ_PATTERNS; p2++) { a.pat_src[t2][p2].func = 255u; a.pat_src[t2][p2].var = 0u; a.pat_src[t2][p2].flags = 0u; }
            n = sq_serialize(&a, img, sizeof img);
            if (!n || sq_image_chunk_at(img, n, SQ_CHUNK_PS) || put(argv[2], "e41", k, img, n)) return 1;
        }
        printf("compat 0.41: %u projects written (%u with what their patterns were loaded as - chunk 9 -, %u with patterns that wait), %u that this firmware does not keep whole\n",
               PROJECTS, parts, waits, bad);
        return bad || parts < PROJECTS / 2u || waits < PROJECTS / 2u ? 1 : 0;
    }
    if (!strcmp(argv[1], "check")) {
        uint32_t same = 0u, own = 0u;
        for (k = 0; k < PROJECTS; k++) {
            long m2;
            if ((m = get(argv[2], "e41", k, img, sizeof img)) < 0 || sq_deserialize(&a, img, (uint32_t)m)) return 1;
            if ((m = get(argv[2], "c40", k, img, sizeof img)) < 0) return 1;
            memset(&b, 0x5A, sizeof b);
            if (sq_deserialize(&b, img, (uint32_t)m) || memcmp(&a, &b, sizeof a)) {
                const uint8_t *x = (const uint8_t *)&a, *y = (const uint8_t *)&b;
                uint32_t i;
                for (i = 0; i < sizeof a && x[i] == y[i]; i++) ;
                printf("compat: project %u is not what 0.40.0 keeps of it (first byte %u differs)\n", k, i);
                bad++;
            }
            if ((m = get(argv[2], "e41", k, img, sizeof img)) < 0 || (m2 = get(argv[2], "q40", k, img2, sizeof img2)) < 0) return 1;
            if (m == m2 && !memcmp(img, img2, (size_t)m)) same++;
            else { printf("compat: plain project %u is not saved byte for byte by 0.40.0 (%ld / %ld bytes)\n", k, m, m2); bad++; }
            if ((m = get(argv[2], "o40", k, img, sizeof img)) < 0 || sq_deserialize(&b, img, (uint32_t)m)) { printf("compat: 0.41 refuses 0.40.0's project %u\n", k); bad++; continue; }
            n = sq_serialize(&b, img2, sizeof img2);
            if (n == (uint32_t)m && !memcmp(img, img2, n)) own++;
            else { printf("compat: 0.40.0's project %u is saved otherwise by 0.41 (%ld / %u bytes)\n", k, m, n); bad++; }
        }
        printf("compat 0.41 -> 0.40.0 -> 0.41: %u projects, %u not right; %u saved byte for byte by both; 0.40.0's own %u saved again as they were (%s)\n",
               PROJECTS, bad, same, own, bad ? "FAIL" : "ok");
        return bad ? 1 : 0;
    }
    return 2;
#endif
}
