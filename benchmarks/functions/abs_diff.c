#include <stdint.h>

/* |a - b| without signed overflow. */
uint32_t abs_diff(int32_t a, int32_t b) {
    if (a > b)
        return (uint32_t)a - (uint32_t)b;
    return (uint32_t)b - (uint32_t)a;
}
