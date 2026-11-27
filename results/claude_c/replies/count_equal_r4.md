```c
#include <stdint.h>
#include <arm_neon.h>

/* NEON count of matching lanes (cmeq gives -1 per match; subtract to count).
   32 per step (pairs of compares summed first), then 16, then whole 4-blocks, then one overlapping 4-block with its
   already-counted lanes masked off. No scalar loop for n >= 4. */
int32_t count_equal(const int32_t *a, int32_t n, int32_t x) {
    if (n < 4) {
        int32_t c = 0;
        for (int32_t i = 0; i < n; i++)
            c += a[i] == x;
        return c;
    }
    int32x4_t vx = vdupq_n_s32(x);
    uint32x4_t c0 = vdupq_n_u32(0), c1 = c0, c2 = c0, c3 = c0;
    int32_t i = 0;
    for (; i + 32 <= n; i += 32) {
        uint32x4_t e0 = vaddq_u32(vceqq_s32(vld1q_s32(a + i), vx), vceqq_s32(vld1q_s32(a + i + 16), vx));
        uint32x4_t e1 = vaddq_u32(vceqq_s32(vld1q_s32(a + i + 4), vx), vceqq_s32(vld1q_s32(a + i + 20), vx));
        uint32x4_t e2 = vaddq_u32(vceqq_s32(vld1q_s32(a + i + 8), vx), vceqq_s32(vld1q_s32(a + i + 24), vx));
        uint32x4_t e3 = vaddq_u32(vceqq_s32(vld1q_s32(a + i + 12), vx), vceqq_s32(vld1q_s32(a + i + 28), vx));
        c0 = vsubq_u32(c0, e0);
        c1 = vsubq_u32(c1, e1);
        c2 = vsubq_u32(c2, e2);
        c3 = vsubq_u32(c3, e3);
    }
    for (; i + 16 <= n; i += 16) {   /* at most once */
        c0 = vsubq_u32(c0, vceqq_s32(vld1q_s32(a + i), vx));
        c1 = vsubq_u32(c1, vceqq_s32(vld1q_s32(a + i + 4), vx));
        c2 = vsubq_u32(c2, vceqq_s32(vld1q_s32(a + i + 8), vx));
        c3 = vsubq_u32(c3, vceqq_s32(vld1q_s32(a + i + 12), vx));
    }
    for (; i + 4 <= n; i += 4)
        c1 = vsubq_u32(c1, vceqq_s32(vld1q_s32(a + i), vx));
    if (i < n) {
        static const int32_t idx[4] = {0, 1, 2, 3};
        int32x4_t keep = vcgeq_s32(vld1q_s32(idx), vdupq_n_s32(i - (n - 4)));
        c2 = vsubq_u32(c2, vandq_u32(vceqq_s32(vld1q_s32(a + n - 4), vx), vreinterpretq_u32_s32(keep)));
    }
    return (int32_t)vaddvq_u32(vaddq_u32(vaddq_u32(c0, c1), vaddq_u32(c2, c3)));
}
```
