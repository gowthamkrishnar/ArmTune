```c
#include <stdint.h>
#include <arm_neon.h>

/* sadalp (vpadalq_s32) adds adjacent int32 pairs into int64 lanes and accumulates:
   one instruction per four elements, where clang uses saddw + saddw2 (two).
   The tail is one overlapping 4-block whose already-summed lanes are zeroed, so there is
   no scalar loop for n >= 4. 256 * 2^31 fits easily in int64. */
int64_t sum_array(const int32_t *a, int32_t n) {
    if (n < 4) {
        int64_t s = 0;
        for (int32_t i = 0; i < n; i++)
            s += a[i];
        return s;
    }
    int64x2_t s0 = vdupq_n_s64(0), s1 = s0, s2 = s0, s3 = s0;
    int32_t i = 0;
    for (; i + 16 <= n; i += 16) {
        s0 = vpadalq_s32(s0, vld1q_s32(a + i));
        s1 = vpadalq_s32(s1, vld1q_s32(a + i + 4));
        s2 = vpadalq_s32(s2, vld1q_s32(a + i + 8));
        s3 = vpadalq_s32(s3, vld1q_s32(a + i + 12));
    }
    for (; i + 4 <= n; i += 4)
        s0 = vpadalq_s32(s0, vld1q_s32(a + i));
    if (i < n) {
        static const int32_t idx[4] = {0, 1, 2, 3};
        uint32x4_t keep = vcgeq_s32(vld1q_s32(idx), vdupq_n_s32(i - (n - 4)));
        int32x4_t v = vandq_s32(vld1q_s32(a + n - 4), vreinterpretq_s32_u32(keep));
        s1 = vpadalq_s32(s1, v);
    }
    return vaddvq_s64(vaddq_s64(vaddq_s64(s0, s1), vaddq_s64(s2, s3)));
}
```
