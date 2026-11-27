#include <stdint.h>

/* Index of the first largest element; -1 for an empty array. */
int32_t argmax(const int32_t *a, int32_t n) {
    int32_t best = -1;
    for (int32_t i = 0; i < n; i++)
        if (best < 0 || a[i] > a[best])
            best = i;
    return best;
}
