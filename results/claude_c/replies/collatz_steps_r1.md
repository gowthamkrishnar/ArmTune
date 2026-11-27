```c
#include <stdint.h>

/* Work on odd values only: strip all factors of two at once with ctz,
   so each loop iteration does one 3x+1 step plus every halving after it. */
int32_t collatz_steps(uint32_t n) {
    uint64_t x = n;                       /* n >= 1, so ctz is defined */
    int32_t t = __builtin_ctzll(x);
    x >>= t;
    int32_t steps = t;
    while (x != 1) {                      /* x is odd here */
        x = 3 * x + 1;                    /* even and nonzero */
        t = __builtin_ctzll(x);
        x >>= t;
        steps += 1 + t;
    }
    return steps;
}
```
