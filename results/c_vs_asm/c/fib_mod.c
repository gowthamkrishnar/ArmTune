#include <stdint.h>

/* Fast doubling: F(2k) = F(k)(2F(k+1) - F(k)), F(2k+1) = F(k)^2 + F(k+1)^2, all mod 2^32. */
uint32_t fib_mod(uint32_t n) {
    if (n == 0)
        return 0;
    uint32_t a = 0, b = 1; /* F(k), F(k+1) */
    for (int i = 31 - __builtin_clz(n); i >= 0; i--) {
        uint32_t c = a * (2 * b - a);
        uint32_t d = a * a + b * b;
        if ((n >> i) & 1) { a = d; b = c + d; }
        else              { a = c; b = d; }
    }
    return a;
}
