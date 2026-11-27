#include <stdint.h>

/* Leading zero bits; clz32(0) == 32. */
int32_t clz32(uint32_t x) {
    int32_t n = 0;
    for (uint32_t m = 0x80000000u; m != 0 && (x & m) == 0; m >>= 1)
        n++;
    return n;
}
