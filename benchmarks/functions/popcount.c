#include <stdint.h>

/* Number of set bits, one bit at a time. */
int32_t popcount(uint32_t x) {
    int32_t c = 0;
    while (x != 0) {
        c += x & 1u;
        x >>= 1;
    }
    return c;
}
