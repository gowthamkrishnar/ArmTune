#include <stdint.h>

/* 1 if non-decreasing (empty counts as sorted), else 0. */
int32_t is_sorted(const int32_t *a, int32_t n) {
    for (int32_t i = 1; i < n; i++)
        if (a[i - 1] > a[i])
            return 0;
    return 1;
}
