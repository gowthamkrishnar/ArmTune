#include <stdint.h>

/* Largest element; INT32_MIN for an empty array. */
int32_t max_array(const int32_t *a, int32_t n) {
    int32_t m = INT32_MIN;
    for (int32_t i = 0; i < n; i++)
        if (a[i] > m)
            m = a[i];
    return m;
}
