```c
#include <stdint.h>

/* Fast doubling, O(log n) instead of O(n). With a = F(k), b = F(k+1):
     F(2k)   = a * (2b - a)
     F(2k+1) = a^2 + b^2
   Unsigned arithmetic wraps mod 2^32, which is exactly the required result.
   The top T bits of n are looked up in a table of F(0..2^T) mod 2^32 (built on the
   first call), so n <= 10^5 (17 bits) needs at most 17 - T doublings.
   Each step picks its result with selects instead of a branch. */
#define T 10
static uint32_t F[(1u << T) + 1];
static int ready;

static void init(void) {
    uint32_t a = 0, b = 1;
    for (uint32_t i = 0; i <= (1u << T); i++) {
        F[i] = a;
        uint32_t c = a + b;
        a = b;
        b = c;
    }
    ready = 1;
}

uint32_t fib_mod(uint32_t n) {
    if (__builtin_expect(!ready, 0))
        init();
    int32_t len = 32 - __builtin_clz(n | 1);       /* bit length of n (1 for n = 0) */
    int32_t s = len > T ? len - T : 0;             /* bits left to double through */
    uint32_t t = n >> s;                           /* t < 2^T */
    uint32_t a = F[t], b = F[t + 1];
    for (int32_t bit = s - 1; bit >= 0; bit--) {
        uint32_t c = a * (2 * b - a);              /* F(2k)   */
        uint32_t d = a * a + b * b;                /* F(2k+1) */
        int odd = (n >> bit) & 1;
        a = odd ? d : c;
        b = odd ? c + d : d;
    }
    return a;
}
```
