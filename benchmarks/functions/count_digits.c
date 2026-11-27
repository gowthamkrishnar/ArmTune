#include <stdint.h>

/* Decimal digits in n; count_digits(0) == 1. */
int32_t count_digits(uint32_t n) {
    int32_t c = 0;
    do {
        c++;
        n /= 10;
    } while (n != 0);
    return c;
}
