```c
#include <stdint.h>
#include <arm_neon.h>

/* max is idempotent, so blocks may overlap: reading an element twice does not change
   the result. Every size class is covered by a fixed set of (possibly overlapping)
   loads, with no data-dependent loop below 16 elements. */
int32_t max_array(const int32_t *a, int32_t n) {
    if (n >= 16) {
        int32x4_t m0 = vld1q_s32(a + n - 16), m1 = vld1q_s32(a + n - 12);
        int32x4_t m2 = vld1q_s32(a + n - 8), m3 = vld1q_s32(a + n - 4);
        int32x4_t m4 = m0, m5 = m1, m6 = m2, m7 = m3;   /* 8 independent max chains */
        int32_t i = 0;
        for (; i + 32 <= n; i += 32) {
            m0 = vmaxq_s32(m0, vld1q_s32(a + i));
            m1 = vmaxq_s32(m1, vld1q_s32(a + i + 4));
            m2 = vmaxq_s32(m2, vld1q_s32(a + i + 8));
            m3 = vmaxq_s32(m3, vld1q_s32(a + i + 12));
            m4 = vmaxq_s32(m4, vld1q_s32(a + i + 16));
            m5 = vmaxq_s32(m5, vld1q_s32(a + i + 20));
            m6 = vmaxq_s32(m6, vld1q_s32(a + i + 24));
            m7 = vmaxq_s32(m7, vld1q_s32(a + i + 28));
        }
        if (i + 16 <= n) {
            m0 = vmaxq_s32(m0, vld1q_s32(a + i));
            m1 = vmaxq_s32(m1, vld1q_s32(a + i + 4));
            m2 = vmaxq_s32(m2, vld1q_s32(a + i + 8));
            m3 = vmaxq_s32(m3, vld1q_s32(a + i + 12));
        }
        m0 = vmaxq_s32(vmaxq_s32(m0, m4), vmaxq_s32(m1, m5));
        m2 = vmaxq_s32(vmaxq_s32(m2, m6), vmaxq_s32(m3, m7));
        return vmaxvq_s32(vmaxq_s32(m0, m2));
    }
    if (n >= 8) {          /* a[0..7] and a[n-8..n-1] cover 8..15 elements */
        int32x4_t m = vmaxq_s32(vmaxq_s32(vld1q_s32(a), vld1q_s32(a + 4)),
                                vmaxq_s32(vld1q_s32(a + n - 8), vld1q_s32(a + n - 4)));
        return vmaxvq_s32(m);
    }
    if (n >= 4)            /* a[0..3] and a[n-4..n-1] cover 4..7 elements */
        return vmaxvq_s32(vmaxq_s32(vld1q_s32(a), vld1q_s32(a + n - 4)));
    if (n <= 0)
        return INT32_MIN;
    /* 1..3 elements: a[0], a[n/2], a[n-1] are all of them */
    int32_t x = a[0], y = a[n >> 1], z = a[n - 1];
    int32_t m = x > y ? x : y;
    return m > z ? m : z;
}
```
