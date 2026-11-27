/* A small project for testing `armtune scan` / `armtune optimize`. */
#include <stdint.h>
#include "include/util.h"

#define LOW_MASK 0xffu

static int helper(int x) { return x + 1; }

int counter;

/* Qualifies: a loop over the bits. */
uint32_t count_bits(uint32_t x) {
    uint32_t c = 0;
    while (x != 0) {
        c += x & 1u;
        x >>= 1;
    }
    return c;
}

/* Qualifies: uses a project typedef and a macro from this file. */
u32 rotl7_low(u32 x) { return ((x << 7) | (x >> 25)) & ~LOW_MASK; }

int uses_global(int x) { return x + counter; }

int calls_helper(int x) { return helper(x) * 2; }

double scale(double x) { return x * 1.5; }

short narrow(short x) { return x; }
