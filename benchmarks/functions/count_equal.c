#include <stdint.h>

/* Number of elements equal to x. */
int32_t count_equal(const int32_t *a, int32_t n, int32_t x) {
    int32_t c = 0;
    for (int32_t i = 0; i < n; i++)
        if (a[i] == x)
            c++;
    return c;
}
