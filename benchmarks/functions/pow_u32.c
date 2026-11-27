#include <stdint.h>

/* base^exp mod 2^32 by square-and-multiply. */
uint32_t pow_u32(uint32_t base, uint32_t exp) {
    uint32_t r = 1;
    while (exp != 0) {
        if (exp & 1u)
            r *= base;
        base *= base;
        exp >>= 1;
    }
    return r;
}
