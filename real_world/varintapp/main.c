/* varintapp MODE [N]: a small database-style workload built on SQLite's varint code.
   size: sum the encoded size of N values (how SQLite sizes a record header).
   pack: encode N values into a buffer (sizing each, then writing the bytes).
   Values mimic table data: mostly small numbers, some large. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "varint.h"

static u64 next(u64 *s) { *s ^= *s << 13; *s ^= *s >> 7; *s ^= *s << 17; return *s; }

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: varintapp size|pack [N]\n"); return 2; }
    long n = argc > 2 ? atol(argv[2]) : 20000000;
    u64 *vals = malloc(n * sizeof *vals), s = 88172645463325252ULL;
    for (long i = 0; i < n; i++) {
        u64 r = next(&s);
        int bits = (r & 3) ? (int)(r >> 2) % 16 : (int)(r >> 2) % 64; /* 3/4 small, 1/4 any size */
        vals[i] = next(&s) >> (63 - bits);
    }
    unsigned char *buf = malloc(n * 10);
    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    u64 total = 0;
    if (!strcmp(argv[1], "size")) {
        for (long i = 0; i < n; i++) total += sqlite3VarintLen(vals[i]);
    } else {
        unsigned char *p = buf;
        for (long i = 0; i < n; i++) p += putVarint(p, vals[i]);
        total = p - buf;
    }
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double ms = (t1.tv_sec - t0.tv_sec) * 1e3 + (t1.tv_nsec - t0.tv_nsec) / 1e6;
    printf("%s: %llu bytes, %.1f ms\n", argv[1], (unsigned long long)total, ms);
    return 0;
}
