/* hashlines: hash every line of a file with MurmurHash3, like building a hash index.
   Prints the line count and a checksum of all the hashes (so two builds can be compared).

     hashlines FILE [PASSES]     PASSES re-hashes the file in memory, for timing */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "murmur3.h"

int main(int argc, char **argv) {
    if (argc < 2) {
        fprintf(stderr, "usage: %s FILE [PASSES]\n", argv[0]);
        return 2;
    }
    int passes = argc > 2 ? atoi(argv[2]) : 1;
    FILE *f = fopen(argv[1], "rb");
    if (!f) { perror(argv[1]); return 1; }
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    char *buf = malloc((size_t)size + 1);
    if (!buf || fread(buf, 1, (size_t)size, f) != (size_t)size) { perror("read"); return 1; }
    fclose(f);

    struct timespec t0, t1;
    clock_gettime(CLOCK_MONOTONIC, &t0);
    unsigned long lines = 0;
    uint32_t check = 0;
    for (int p = 0; p < passes; p++) {
        const char *s = buf, *end = buf + size;
        while (s < end) {
            const char *nl = memchr(s, '\n', (size_t)(end - s));
            size_t n = nl ? (size_t)(nl - s) : (size_t)(end - s);
            check ^= murmur3_32(s, n, (uint32_t)p) + (uint32_t)lines;
            lines++;
            s += n + 1;
        }
    }
    clock_gettime(CLOCK_MONOTONIC, &t1);
    double secs = (double)(t1.tv_sec - t0.tv_sec) + (double)(t1.tv_nsec - t0.tv_nsec) / 1e9;
    printf("lines %lu  checksum %08x  seconds %.4f\n", lines, check, secs);
    free(buf);
    return 0;
}
