```c
#include <stdint.h>

/* Fast doubling, O(log n) instead of O(n). With a = F(k), b = F(k+1):
     F(2k)   = a * (2b - a)
     F(2k+1) = a^2 + b^2
   Unsigned arithmetic wraps mod 2^32, which is exactly the required result.
   Walk the bits of n from the top (n <= 10^5 has at most 17 bits). */
uint32_t fib_mod(uint32_t n) {
    if (n == 0)
        return 0;
    uint32_t a = 0, b = 1;                       /* F(0), F(1) */
    for (int32_t bit = 31 - __builtin_clz(n); bit >= 0; bit--) {
        uint32_t c = a * (2 * b - a);            /* F(2k)   */
        uint32_t d = a * a + b * b;              /* F(2k+1) */
        if ((n >> bit) & 1) {
            a = d;
            b = c + d;
        } else {
            a = c;
            b = d;
        }
    }
    return a;
}
```
