#include <stdint.h>

/* Steps for n to reach 1 under the Collatz map; n >= 1. */
int32_t collatz_steps(uint32_t n) {
    uint64_t x = n;
    int32_t steps = 0;
    while (x != 1) {
        x = (x & 1) ? 3 * x + 1 : x / 2;
        steps++;
    }
    return steps;
}
