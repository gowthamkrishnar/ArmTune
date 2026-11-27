```c
#include <stdint.h>

/* Two Euclid steps first (a hardware divide is fast and removes large quotients that
   binary GCD would need many subtractions for), then binary GCD (Stein) with a short
   dependency chain: with a, b odd, d = a - b gives ctz(d) = ctz(|d|), |d| and min(a, b)
   in parallel, then (a, b) = (|d| >> ctz(d), min). gcd(x, 0) = x. */
uint32_t gcd(uint32_t a, uint32_t b) {
    if (a < b) {                     /* order so that a >= b; gcd is symmetric */
        uint32_t t = a; a = b; b = t;
    }
    if (b == 0)
        return a;
    a %= b;                          /* gcd(a, b) = gcd(b, a % b), now a < b */
    if (a == 0)
        return b;
    b %= a;                          /* second step, now b < a */
    if (b == 0)
        return a;
    int shift = __builtin_ctz(a | b);
    a >>= __builtin_ctz(a);
    b >>= __builtin_ctz(b);
    for (;;) {
        uint32_t d = a - b;
        if (d == 0)
            break;
        int s = __builtin_ctz(d);
        uint32_t m = a < b ? a : b;
        uint32_t ad = a < b ? 0u - d : d;
        a = ad >> s;
        b = m;
    }
    return a << shift;
}
```
