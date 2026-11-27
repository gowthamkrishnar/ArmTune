```c
#include <stdint.h>

/* Fast doubling, O(log n) instead of O(n). With a = F(k), b = F(k+1):
     F(2k)   = a * (2b - a)
     F(2k+1) = a^2 + b^2
   Unsigned arithmetic wraps mod 2^32, which is exactly the required result.
   The top 5 bits of n are looked up in a table of F(0..32) instead of doubled,
   and each step picks its result with selects instead of a branch. */
static const uint32_t F[33] = {
    0, 1, 1, 2, 3, 5, 8, 13, 21, 34, 55, 89, 144, 233, 377, 610, 987, 1597, 2584,
    4181, 6765, 10946, 17711, 28657, 46368, 75025, 121393, 196418, 317811, 514229,
    832040, 1346269, 2178309,
};

uint32_t fib_mod(uint32_t n) {
    int32_t len = 32 - __builtin_clz(n | 1);       /* bit length of n (1 for n = 0) */
    int32_t s = len > 5 ? len - 5 : 0;             /* bits left to double through */
    uint32_t t = n >> s;                           /* t < 32 */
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
