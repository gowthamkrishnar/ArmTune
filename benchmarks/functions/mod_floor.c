#include <stdint.h>

/* a mod b with the sign of b, for b > 0 (result in [0, b)). */
int32_t mod_floor(int32_t a, int32_t b) {
    int32_t r = a % b;
    if (r < 0)
        r += b;
    return r;
}
