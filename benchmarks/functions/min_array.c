#include <stdint.h>

/* Smallest element; INT32_MAX for an empty array. */
int32_t min_array(const int32_t *a, int32_t n) {
    int32_t m = INT32_MAX;
    for (int32_t i = 0; i < n; i++)
        if (a[i] < m)
            m = a[i];
    return m;
}
