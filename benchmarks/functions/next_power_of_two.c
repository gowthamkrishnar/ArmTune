#include <stdint.h>

/* Smallest power of two >= x (1 for x <= 1); x <= 2^31. */
uint32_t next_power_of_two(uint32_t x) {
    uint32_t p = 1;
    while (p < x)
        p <<= 1;
    return p;
}
