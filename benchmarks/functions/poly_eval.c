#include <stdint.h>

/* 3x^2 - 5x + 7 in 64 bits; |x| <= 10^6 keeps it in range. */
int64_t poly_eval(int32_t x) {
    int64_t v = x;
    return 3 * v * v - 5 * v + 7;
}
