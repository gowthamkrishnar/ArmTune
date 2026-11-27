```c
#include <stdint.h>
#include <arm_neon.h>

/* max is idempotent, so the tail can be one overlapping vector block: reading an element
   twice does not change the result. No 4-wide loop and no scalar loop for n >= 4. */
int32_t max_array(const int32_t *a, int32_t n) {
    if (n >= 16) {
        int32x4_t m0 = vld1q_s32(a + n - 16), m1 = vld1q_s32(a + n - 12);
        int32x4_t m2 = vld1q_s32(a + n - 8), m3 = vld1q_s32(a + n - 4);
        for (int32_t i = 0; i + 16 <= n; i += 16) {
            m0 = vmaxq_s32(m0, vld1q_s32(a + i));
            m1 = vmaxq_s32(m1, vld1q_s32(a + i + 4));
            m2 = vmaxq_s32(m2, vld1q_s32(a + i + 8));
            m3 = vmaxq_s32(m3, vld1q_s32(a + i + 12));
        }
        return vmaxvq_s32(vmaxq_s32(vmaxq_s32(m0, m1), vmaxq_s32(m2, m3)));
    }
    if (n >= 4) {
        int32x4_t m = vld1q_s32(a + n - 4);
        for (int32_t i = 0; i + 4 <= n; i += 4)
            m = vmaxq_s32(m, vld1q_s32(a + i));
        return vmaxvq_s32(m);
    }
    int32_t m = INT32_MIN;
    for (int32_t i = 0; i < n; i++)
        m = a[i] > m ? a[i] : m;
    return m;
}
```
