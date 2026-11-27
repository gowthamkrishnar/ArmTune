```c
#include <stdint.h>

/* Constant time with two small tables, using the addition formula
     F(x + y) = F(x) * F(y + 1) + F(x - 1) * F(y),   F(-1) = 1,
   which holds mod 2^32 as well (unsigned arithmetic wraps).
   Split n = 512*h + l with l < 512 and h <= 10^5 / 512 = 195:
     F(n) = F(512h) * F(l + 1) + F(512h - 1) * F(l).
   Tables (built on the first call): HI0[h] = F(512h), HIM[h] = F(512h - 1),
   LO[l] = F(l) for l <= 512. */
#define S 9
#define L (1u << S)
#define H (100000u >> S)                     /* 195 */
static uint32_t HI0[H + 1], HIM[H + 1], LO[L + 1];
static int ready;

static void init(void) {
    uint32_t prev = 1, cur = 0;              /* F(-1), F(0) */
    for (uint32_t i = 0; i <= H * L; i++) {
        if (i <= L)
            LO[i] = cur;
        if ((i & (L - 1)) == 0) {
            HI0[i >> S] = cur;
            HIM[i >> S] = prev;
        }
        uint32_t next = prev + cur;
        prev = cur;
        cur = next;
    }
    ready = 1;
}

uint32_t fib_mod(uint32_t n) {
    if (__builtin_expect(!ready, 0))
        init();
    uint32_t h = n >> S, l = n & (L - 1);
    return HI0[h] * LO[l + 1] + HIM[h] * LO[l];
}
```
