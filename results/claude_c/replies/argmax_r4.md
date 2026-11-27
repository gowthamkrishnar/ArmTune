```c
#include <stdint.h>
#include <arm_neon.h>

/* 64-bit mask with 4 bits per lane of 16 compare lanes (lane k -> bits 4k..4k+3). */
static inline uint64_t mask16(uint32x4_t e0, uint32x4_t e1, uint32x4_t e2, uint32x4_t e3) {
    uint16x8_t h0 = vcombine_u16(vmovn_u32(e0), vmovn_u32(e1));
    uint16x8_t h1 = vcombine_u16(vmovn_u32(e2), vmovn_u32(e3));
    uint8x16_t b = vcombine_u8(vmovn_u16(h0), vmovn_u16(h1));
    return vget_lane_u64(vreinterpret_u64_u8(vshrn_n_u16(vreinterpretq_u16_u8(b), 4)), 0);
}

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
    if (n >= 16) {
        int32x4_t m0 = vld1q_s32(a + n - 16), m1 = vld1q_s32(a + n - 12);
        int32x4_t m2 = vld1q_s32(a + n - 8), m3 = vld1q_s32(a + n - 4);
        int32x4_t m4 = m0, m5 = m1, m6 = m2, m7 = m3;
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
        m0 = vmaxq_s32(m0, m4); m1 = vmaxq_s32(m1, m5);
        m2 = vmaxq_s32(m2, m6); m3 = vmaxq_s32(m3, m7);
        int32x4_t vm = vdupq_n_s32(vmaxvq_s32(vmaxq_s32(vmaxq_s32(m0, m1), vmaxq_s32(m2, m3))));
        int32_t j = 0;
        for (;;) {
            if (j + 16 > n)
                j = n - 16; /* earlier blocks hold no match, so the first match is in the last 16 */
            uint64_t mk = mask16(vceqq_s32(vld1q_s32(a + j), vm), vceqq_s32(vld1q_s32(a + j + 4), vm),
                                 vceqq_s32(vld1q_s32(a + j + 8), vm), vceqq_s32(vld1q_s32(a + j + 12), vm));
            if (mk)
                return j + (int32_t)(__builtin_ctzll(mk) >> 2);
            j += 16;
        }
    }
    int32x4_t vmx = vld1q_s32(a + n - 4);
    for (int32_t i = 0; i + 4 <= n; i += 4)
        vmx = vmaxq_s32(vmx, vld1q_s32(a + i));
    int32_t m = vmaxvq_s32(vmx);
    for (int32_t j = 0;; j++)
        if (a[j] == m)
            return j;
}
```
