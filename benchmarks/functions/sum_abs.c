#include <stdint.h>

/* Sum of absolute values in 64 bits. */
int64_t sum_abs(const int32_t *a, int32_t n) {
    int64_t s = 0;
    for (int32_t i = 0; i < n; i++)
        s += a[i] < 0 ? -(int64_t)a[i] : (int64_t)a[i];
    return s;
}
