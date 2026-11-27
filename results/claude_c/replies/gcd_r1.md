```c
#include <stdint.h>

/* Binary GCD (Stein): no divides. Common factors of two are counted once with ctz;
   afterwards a stays odd, and each step strips all twos from b with ctz, then replaces
   (a, b) by (min, |a - b|) with selects. gcd(x, 0) = x. */
uint32_t gcd(uint32_t a, uint32_t b) {
    if (a == 0)
        return b;
    if (b == 0)
        return a;
    int shift = __builtin_ctz(a | b);
    a >>= __builtin_ctz(a);
    do {
        b >>= __builtin_ctz(b);                  /* b != 0 here */
        uint32_t m = a < b ? a : b;
        uint32_t d = a < b ? b - a : a - b;      /* even (both odd), or 0 */
        a = m;
        b = d;
    } while (b != 0);
    return a << shift;
}
```
