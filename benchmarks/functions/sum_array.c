#include <stdint.h>

/* Sum in 64 bits so no input of length < 2^31 overflows. */
int64_t sum_array(const int32_t *a, int32_t n) {
    int64_t s = 0;
    for (int32_t i = 0; i < n; i++)
        s += a[i];
    return s;
}
