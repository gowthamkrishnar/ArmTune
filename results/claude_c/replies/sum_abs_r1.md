```c
#include <stdint.h>
#include <arm_neon.h>

/* sabal / sabal2 (vabal_s32 / vabal_high_s32) compute |b - c| exactly (up to 2^32 - 1),
   widen it to 64 bits and accumulate, in one instruction per two lanes. With c = 0 that
   is |a[i]| added into int64 lanes, including |INT32_MIN| = 2^31. This replaces
   sign-extend + abs + add (three instructions per two lanes) in clang's loop.
   256 elements of at most 2^31 each cannot overflow int64. */
int64_t sum_abs(const int32_t *a, int32_t n) {
    int64x2_t s0 = vdupq_n_s64(0), s1 = s0, s2 = s0, s3 = s0, s4 = s0, s5 = s0, s6 = s0, s7 = s0;
    int32x2_t z2 = vdup_n_s32(0);
    int32x4_t z4 = vdupq_n_s32(0);
    int32_t i = 0;
    for (; i + 16 <= n; i += 16) {
        int32x4_t v0 = vld1q_s32(a + i), v1 = vld1q_s32(a + i + 4);
        int32x4_t v2 = vld1q_s32(a + i + 8), v3 = vld1q_s32(a + i + 12);
        s0 = vabal_s32(s0, vget_low_s32(v0), z2);  s1 = vabal_high_s32(s1, v0, z4);
        s2 = vabal_s32(s2, vget_low_s32(v1), z2);  s3 = vabal_high_s32(s3, v1, z4);
        s4 = vabal_s32(s4, vget_low_s32(v2), z2);  s5 = vabal_high_s32(s5, v2, z4);
        s6 = vabal_s32(s6, vget_low_s32(v3), z2);  s7 = vabal_high_s32(s7, v3, z4);
    }
    for (; i + 4 <= n; i += 4) {
        int32x4_t v = vld1q_s32(a + i);
        s0 = vabal_s32(s0, vget_low_s32(v), z2);
        s1 = vabal_high_s32(s1, v, z4);
    }
    int64x2_t t = vaddq_s64(vaddq_s64(vaddq_s64(s0, s1), vaddq_s64(s2, s3)),
                            vaddq_s64(vaddq_s64(s4, s5), vaddq_s64(s6, s7)));
    int64_t s = vaddvq_s64(t);
    for (; i < n; i++) {
        int64_t x = a[i];
        s += x < 0 ? -x : x;
    }
    return s;
}
```
