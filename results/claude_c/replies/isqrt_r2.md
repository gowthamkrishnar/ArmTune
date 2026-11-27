```c
#include <stdint.h>

/* Single-precision sqrt (shorter latency than double), then an exact fix-up.
   (float)n has relative error <= 2^-24 and sqrtf adds <= 2^-24 more, so the estimate
   is within ~0.01 of sqrt(n) < 2^16: truncation is off by at most 1 either way.
   r <= 65536, so the 64-bit squares are exact. */
uint32_t isqrt(uint32_t n) {
    uint32_t r = (uint32_t)__builtin_sqrtf((float)n);
    uint64_t r2 = (uint64_t)r * r;
    r -= r2 > n;                                        /* estimate one too big */
    r += (uint64_t)(r + 1) * (r + 1) <= n;              /* estimate one too small */
    return r;
}
```
