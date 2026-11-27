#include <stdint.h>

/* Largest sum of a contiguous (possibly empty) subarray, Kadane. */
int64_t max_subarray(const int32_t *a, int32_t n) {
    int64_t best = 0, cur = 0;
    for (int32_t i = 0; i < n; i++) {
        cur += a[i];
        if (cur < 0)
            cur = 0;
        if (cur > best)
            best = cur;
    }
    return best;
}
