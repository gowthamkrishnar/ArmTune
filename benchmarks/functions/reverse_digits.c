#include <stdint.h>

/* Decimal digits of n reversed (1200 -> 21); 64-bit result. */
uint64_t reverse_digits(uint32_t n) {
    uint64_t r = 0;
    while (n != 0) {
        r = r * 10 + n % 10;
        n /= 10;
    }
    return r;
}
