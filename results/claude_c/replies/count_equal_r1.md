```c
#include <stdint.h>
#include <arm_neon.h>

/* NEON count of matching lanes (cmeq gives -1 per match; subtract to count).
   The tail is one overlapping block whose already-counted lanes are masked off,
   instead of a 4-wide loop plus a scalar loop. */
int32_t count_equal(const int32_t *a, int32_t n, int32_t x) {
    int32x4_t vx = vdupq_n_s32(x);
    if (n >= 16) {
        uint32x4_t c0 = vdupq_n_u32(0), c1 = c0, c2 = c0, c3 = c0;
        int32_t i = 0;
        for (; i + 16 <= n; i += 16) {
            c0 = vsubq_u32(c0, vceqq_s32(vld1q_s32(a + i), vx));
            c1 = vsubq_u32(c1, vceqq_s32(vld1q_s32(a + i + 4), vx));
            c2 = vsubq_u32(c2, vceqq_s32(vld1q_s32(a + i + 8), vx));
            c3 = vsubq_u32(c3, vceqq_s32(vld1q_s32(a + i + 12), vx));
        }
        if (i < n) {
            /* lanes of the block at n-16 with index < i were counted already */
            const int32_t *t = a + n - 16;
            int32_t skip = i - (n - 16);              /* 1..15 lanes to drop */
            static const int32_t idx[16] = {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15};
            int32x4_t vs = vdupq_n_s32(skip);
            c0 = vsubq_u32(c0, vandq_u32(vceqq_s32(vld1q_s32(t), vx), vcgeq_s32(vld1q_s32(idx), vs)));
            c1 = vsubq_u32(c1, vandq_u32(vceqq_s32(vld1q_s32(t + 4), vx), vcgeq_s32(vld1q_s32(idx + 4), vs)));
            c2 = vsubq_u32(c2, vandq_u32(vceqq_s32(vld1q_s32(t + 8), vx), vcgeq_s32(vld1q_s32(idx + 8), vs)));
            c3 = vsubq_u32(c3, vandq_u32(vceqq_s32(vld1q_s32(t + 12), vx), vcgeq_s32(vld1q_s32(idx + 12), vs)));
        }
        return (int32_t)vaddvq_u32(vaddq_u32(vaddq_u32(c0, c1), vaddq_u32(c2, c3)));
    }
    int32_t c = 0;
    int32_t i = 0;
    if (n >= 4) {
        uint32x4_t cv = vdupq_n_u32(0);
        for (; i + 4 <= n; i += 4)
            cv = vsubq_u32(cv, vceqq_s32(vld1q_s32(a + i), vx));
        c = (int32_t)vaddvq_u32(cv);
    }
    for (; i < n; i++)
        c += a[i] == x;
    return c;
}
```
