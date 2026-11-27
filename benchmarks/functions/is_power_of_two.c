#include <stdint.h>

/* 1 if x is a power of two, else 0. */
int32_t is_power_of_two(uint32_t x) {
    if (x == 0)
        return 0;
    while ((x & 1u) == 0)
        x >>= 1;
    return x == 1;
}
