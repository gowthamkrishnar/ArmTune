```c
#include <stdint.h>
#include <arm_neon.h>

/* Two passes: maximum value with NEON, then the first index holding it.
   Tails are handled with one overlapping vector block instead of a scalar loop. */
int32_t argmax(const int32_t *a, int32_t n) {
    if (n <= 0)
        return -1;
    if (n < 4) {
        int32_t b = 0;
        for (int32_t i = 1; i < n; i++)
            if (a[i] > a[b])
                b = i;
        return b;
    }
    int32_t m;
    if (n >= 16) {
        int32x4_t m0 = vld1q_s32(a + n - 16), m1 = vld1q_s32(a + n - 12);
        int32x4_t m2 = vld1q_s32(a + n - 8), m3 = vld1q_s32(a + n - 4);
        for (int32_t i = 0; i + 16 <= n; i += 16) {
            m0 = vmaxq_s32(m0, vld1q_s32(a + i));
            m1 = vmaxq_s32(m1, vld1q_s32(a + i + 4));
            m2 = vmaxq_s32(m2, vld1q_s32(a + i + 8));
            m3 = vmaxq_s32(m3, vld1q_s32(a + i + 12));
        }
        m = vmaxvq_s32(vmaxq_s32(vmaxq_s32(m0, m1), vmaxq_s32(m2, m3)));
        int32x4_t vm = vdupq_n_s32(m);
        int32_t j = 0;
        for (; j + 16 <= n; j += 16) {
            uint32x4_t e0 = vceqq_s32(vld1q_s32(a + j), vm);
            uint32x4_t e1 = vceqq_s32(vld1q_s32(a + j + 4), vm);
            uint32x4_t e2 = vceqq_s32(vld1q_s32(a + j + 8), vm);
            uint32x4_t e3 = vceqq_s32(vld1q_s32(a + j + 12), vm);
            if (vmaxvq_u32(vorrq_u32(vorrq_u32(e0, e1), vorrq_u32(e2, e3))))
                break;
        }
        if (j + 16 > n)
            j = n - 16; /* earlier blocks hold no match, so the first match is in the last 16 */
        for (;; j++)
            if (a[j] == m)
                return j;
    }
    int32x4_t vmx = vld1q_s32(a + n - 4);
    for (int32_t i = 0; i + 4 <= n; i += 4)
        vmx = vmaxq_s32(vmx, vld1q_s32(a + i));
    m = vmaxvq_s32(vmx);
    for (int32_t j = 0;; j++)
        if (a[j] == m)
            return j;
}
```
