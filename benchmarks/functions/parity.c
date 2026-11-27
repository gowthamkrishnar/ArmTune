#include <stdint.h>

/* 1 if x has an odd number of set bits, else 0. */
int32_t parity(uint32_t x) {
    int32_t p = 0;
    while (x != 0) {
        p ^= x & 1u;
        x >>= 1;
    }
    return p;
}
