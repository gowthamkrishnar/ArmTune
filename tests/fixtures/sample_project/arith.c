#include <stdint.h>

/* Signed overflow for large inputs: needs narrower ranges. */
int32_t add_three(int32_t a, int32_t b, int32_t c) { return a + b + c; }

/* Qualifies: an array with a length. */
int32_t max_of(const int32_t *a, int32_t n) {
    int32_t m = INT32_MIN;
    for (int32_t i = 0; i < n; i++)
        if (a[i] > m)
            m = a[i];
    return m;
}

/* Writes through its pointer: skipped. */
int clear(int *a, int n) {
    for (int i = 0; i < n; i++)
        a[i] = 0;
    return n;
}

int remember(int x) {
    static int last;
    int prev = last;
    last = x;
    return prev;
}
