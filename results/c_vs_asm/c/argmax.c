#include <stdint.h>

/* Two passes: the maximum (a plain reduction clang can vectorise), then its first index. */
int32_t argmax(const int32_t *a, int32_t n) {
    if (n <= 0)
        return -1;
    int32_t m = a[0];
    for (int32_t i = 1; i < n; i++)
        m = a[i] > m ? a[i] : m;
    int32_t i = 0;
    while (a[i] != m)
        i++;
    return i;
}
