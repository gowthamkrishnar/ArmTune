#include <stdint.h>

/* Gregorian leap-year rule; 1 if leap, else 0. */
int32_t is_leap_year(int32_t y) {
    if (y % 4 != 0)
        return 0;
    if (y % 100 != 0)
        return 1;
    return y % 400 == 0;
}
