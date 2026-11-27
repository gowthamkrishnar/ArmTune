```c
#include <stdint.h>
#include <arm_neon.h>

/* |a[i]| in 32-bit lanes with abs (INT32_MIN stays 0x80000000 = 2^31 read as unsigned,
   which is the right magnitude), then uadalp (vpadalq_u32) adds adjacent pairs into
   64-bit lanes and accumulates: two instructions per four elements.
   The tail is one overlapping 4-block whose already-summed lanes are zeroed, so there is
   no scalar loop for n >= 4. 256 * 2^31 fits easily in 64 bits. */
int64_t sum_abs(const int32_t *a, int32_t n) {
    if (n < 4) {
        int64_t s = 0;
        for (int32_t i = 0; i < n; i++) {
            int64_t x = a[i];
            s += x < 0 ? -x : x;
        }
        return s;
    }
    uint64x2_t s0 = vdupq_n_u64(0), s1 = s0, s2 = s0, s3 = s0;
    uint64x2_t s4 = s0, s5 = s0, s6 = s0, s7 = s0;     /* 8 chains hide uadalp latency */
    int32_t i = 0;
    for (; i + 32 <= n; i += 32) {
        s0 = vpadalq_u32(s0, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i))));
        s1 = vpadalq_u32(s1, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 4))));
        s2 = vpadalq_u32(s2, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 8))));
        s3 = vpadalq_u32(s3, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 12))));
        s4 = vpadalq_u32(s4, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 16))));
        s5 = vpadalq_u32(s5, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 20))));
        s6 = vpadalq_u32(s6, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 24))));
        s7 = vpadalq_u32(s7, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 28))));
    }
    s0 = vaddq_u64(s0, s4); s1 = vaddq_u64(s1, s5); s2 = vaddq_u64(s2, s6); s3 = vaddq_u64(s3, s7);
    for (; i + 16 <= n; i += 16) {   /* at most once */
        s0 = vpadalq_u32(s0, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i))));
        s1 = vpadalq_u32(s1, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 4))));
        s2 = vpadalq_u32(s2, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 8))));
        s3 = vpadalq_u32(s3, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i + 12))));
    }
    for (; i + 4 <= n; i += 4)
        s0 = vpadalq_u32(s0, vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + i))));
    if (i < n) {
        static const int32_t idx[4] = {0, 1, 2, 3};
        uint32x4_t keep = vcgeq_s32(vld1q_s32(idx), vdupq_n_s32(i - (n - 4)));
        uint32x4_t v = vandq_u32(vreinterpretq_u32_s32(vabsq_s32(vld1q_s32(a + n - 4))), keep);
        s1 = vpadalq_u32(s1, v);
    }
    return (int64_t)vaddvq_u64(vaddq_u64(vaddq_u64(s0, s1), vaddq_u64(s2, s3)));
}
```
