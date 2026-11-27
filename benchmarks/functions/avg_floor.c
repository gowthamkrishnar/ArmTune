#include <stdint.h>

/* floor((a + b) / 2) without overflow. */
int32_t avg_floor(int32_t a, int32_t b) {
    int64_t sum = (int64_t)a + (int64_t)b;
    if (sum < 0 && (sum & 1))
        return (int32_t)((sum - 1) / 2);
    return (int32_t)(sum / 2);
}
