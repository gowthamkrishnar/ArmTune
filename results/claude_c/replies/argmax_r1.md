```c
#include <stdint.h>
#include <arm_neon.h>

/* Two passes: find the maximum value with NEON, then the first index holding it. */
int32_t argmax(const int32_t *a, int32_t n) {
    if (n <= 0)
        return -1;
    int32_t i = 0;
    int32_t m;
    if (n >= 16) {
        int32x4_t m0 = vld1q_s32(a), m1 = vld1q_s32(a + 4);
        int32x4_t m2 = vld1q_s32(a + 8), m3 = vld1q_s32(a + 12);
        for (i = 16; i + 16 <= n; i += 16) {
            m0 = vmaxq_s32(m0, vld1q_s32(a + i));
            m1 = vmaxq_s32(m1, vld1q_s32(a + i + 4));
            m2 = vmaxq_s32(m2, vld1q_s32(a + i + 8));
            m3 = vmaxq_s32(m3, vld1q_s32(a + i + 12));
        }
        m = vmaxvq_s32(vmaxq_s32(vmaxq_s32(m0, m1), vmaxq_s32(m2, m3)));
    } else {
        m = a[0];
        i = 1;
    }
    for (; i < n; i++)
        if (a[i] > m)
            m = a[i];

    int32_t j = 0;
    int32x4_t vm = vdupq_n_s32(m);
    for (; j + 16 <= n; j += 16) {
        uint32x4_t e0 = vceqq_s32(vld1q_s32(a + j), vm);
        uint32x4_t e1 = vceqq_s32(vld1q_s32(a + j + 4), vm);
        uint32x4_t e2 = vceqq_s32(vld1q_s32(a + j + 8), vm);
        uint32x4_t e3 = vceqq_s32(vld1q_s32(a + j + 12), vm);
        uint32x4_t any = vorrq_u32(vorrq_u32(e0, e1), vorrq_u32(e2, e3));
        if (vmaxvq_u32(any))
            break;
    }
    for (; j < n; j++)
        if (a[j] == m)
            return j;
    return -1; /* unreachable: m is an element of a */
}
```
