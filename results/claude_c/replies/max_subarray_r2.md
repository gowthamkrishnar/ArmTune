```c
#include <stdint.h>

/* Kadane has a 2-cycle loop-carried chain per element (add, then clamp at 0).
   Split the array into 4 contiguous chunks and run 4 independent chains interleaved.
   Per chunk keep: best (max subarray inside), cur (max suffix sum >= 0 = Kadane's cur at
   the end), s (total) and pre (max prefix sum >= 0). Combine left to right:
     best = max(best, best_q, cur + pre_q),  cur = max(cur_q, cur + s_q).
   All sums fit in int64 (|sum| <= 256 * 2^31). */
#define MAX(x, y) ((x) > (y) ? (x) : (y))

int64_t max_subarray(const int32_t *a, int32_t n) {
    if (n <= 0)
        return 0;
    int32_t q = n >> 2;
    const int32_t *p0 = a, *p1 = a + q, *p2 = a + 2 * q, *p3 = a + 3 * q;
    int64_t c0 = 0, c1 = 0, c2 = 0, c3 = 0;      /* Kadane cur  */
    int64_t b0 = 0, b1 = 0, b2 = 0, b3 = 0;      /* Kadane best */
    int64_t s1 = 0, s2 = 0, s3 = 0;              /* running totals (chunk 0 needs none) */
    int64_t r1 = 0, r2 = 0, r3 = 0;              /* max prefix sums */
    for (int32_t i = 0; i < q; i++) {
        int64_t x0 = p0[i], x1 = p1[i], x2 = p2[i], x3 = p3[i];
        c0 = MAX(c0 + x0, 0); b0 = MAX(b0, c0);
        c1 = MAX(c1 + x1, 0); b1 = MAX(b1, c1); s1 += x1; r1 = MAX(r1, s1);
        c2 = MAX(c2 + x2, 0); b2 = MAX(b2, c2); s2 += x2; r2 = MAX(r2, s2);
        c3 = MAX(c3 + x3, 0); b3 = MAX(b3, c3); s3 += x3; r3 = MAX(r3, s3);
    }
    for (int32_t i = 4 * q; i < n; i++) {         /* last chunk's extra 0..3 elements */
        int64_t x3 = a[i];
        c3 = MAX(c3 + x3, 0); b3 = MAX(b3, c3); s3 += x3; r3 = MAX(r3, s3);
    }
    int64_t best = b0, cur = c0;
    best = MAX(best, MAX(b1, cur + r1)); cur = MAX(c1, cur + s1);
    best = MAX(best, MAX(b2, cur + r2)); cur = MAX(c2, cur + s2);
    best = MAX(best, MAX(b3, cur + r3));
    return best;
}
```
