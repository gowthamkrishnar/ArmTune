#include <stdint.h>

/* Trailing zero bits; ctz32(0) == 32. */
int32_t ctz32(uint32_t x) {
    if (x == 0)
        return 32;
    int32_t n = 0;
    while ((x & 1u) == 0) {
        x >>= 1;
        n++;
    }
    return n;
}
