```c
#include <stdint.h>

/* Hardware double sqrt. n < 2^32 converts to double exactly, and sqrt is correctly
   rounded. If n is a perfect square k^2 the result is exactly k. Otherwise
   k < sqrt(n) < k + 1 with (k+1) - sqrt(n) >= 1 / (2(k+1)) >= 2^-17, far more than the
   rounding error (< 2^-36 near 2^16), so the result never rounds up to k + 1 and
   truncation gives floor(sqrt(n)). */
uint32_t isqrt(uint32_t n) {
    return (uint32_t)__builtin_sqrt((double)n);
}
```
