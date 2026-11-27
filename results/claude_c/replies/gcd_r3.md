```c
#include <stdint.h>

/* Binary GCD (Stein) after one Euclid step, shorter dependency chain per step: with a, b both odd,
   d = a - b; its trailing zeros equal those of |d|, so ctz(d), |d| and min(a, b) are all
   computed in parallel from the same subtraction, then (a, b) = (|d| >> ctz(d), min).
   gcd(x, 0) = x. */
uint32_t gcd(uint32_t a, uint32_t b) {
    /* One Euclid step first (a hardware divide is fast): it removes a large quotient
       that binary GCD would need many subtractions for. gcd(a, b) = gcd(b, a % b). */
    if (b == 0)
        return a;
    if (a >= b) {
        a %= b;
        if (a == 0)
            return b;
    } else if (a == 0) {
        return b;
    } else {
        b %= a;
        if (b == 0)
            return a;
    }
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
