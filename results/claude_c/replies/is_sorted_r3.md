```c
#include <stdint.h>
#include <arm_neon.h>

/* Compare 16 adjacent pairs per step with NEON (a[i..i+15] > a[i+1..i+16]) and stop at
   the first block with a descent. Short arrays use 4-pair blocks. The tail is one overlapping block ending at n-1. */
static inline uint32x4_t block(const int32_t *p) {
    uint32x4_t g0 = vcgtq_s32(vld1q_s32(p), vld1q_s32(p + 1));
    uint32x4_t g1 = vcgtq_s32(vld1q_s32(p + 4), vld1q_s32(p + 5));
    uint32x4_t g2 = vcgtq_s32(vld1q_s32(p + 8), vld1q_s32(p + 9));
    uint32x4_t g3 = vcgtq_s32(vld1q_s32(p + 12), vld1q_s32(p + 13));
    return vorrq_u32(vorrq_u32(g0, g1), vorrq_u32(g2, g3));
}

static inline int block_ok(const int32_t *p) {
    return vmaxvq_u32(block(p)) == 0;
}

int32_t is_sorted(const int32_t *a, int32_t n) {
    if (n < 17) {
        if (n < 5) {
            for (int32_t i = 1; i < n; i++)
                if (a[i - 1] > a[i])
                    return 0;
            return 1;
        }
        /* 4 pairs per step, the last block overlapping and ending at n-1 */
        uint32x4_t g = vcgtq_s32(vld1q_s32(a + n - 5), vld1q_s32(a + n - 4));
        for (int32_t i = 0; i + 5 <= n; i += 4)
            g = vorrq_u32(g, vcgtq_s32(vld1q_s32(a + i), vld1q_s32(a + i + 1)));
        return vmaxvq_u32(g) == 0;
    }
    int32_t i = 0;
    for (; i + 33 <= n; i += 32)   /* 32 pairs per early-exit test */
        if (vmaxvq_u32(vorrq_u32(block(a + i), block(a + i + 16))))
            return 0;
    for (; i + 17 <= n; i += 16)
        if (!block_ok(a + i))
            return 0;
    if (i + 1 < n && !block_ok(a + n - 17))
        return 0;
    return 1;
}
```
