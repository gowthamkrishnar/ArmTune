#include <stdint.h>

/* 0 for negatives, then 1..4 by number of decimal digits (capped). */
int32_t bucket(int32_t x) {
    if (x < 0)
        return 0;
    if (x < 10)
        return 1;
    if (x < 100)
        return 2;
    if (x < 1000)
        return 3;
    return 4;
}
