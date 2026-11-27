```c
#include <stdint.h>

/* No digit loop, two independent halves:
   (1) R = reversal of n written as a zero-padded 10-digit string. Split
       n = a*10^8 + b*10^4 + c (a < 43, b, c < 10^4):
       R = rev4(c) * 10^6 + rev4(b) * 100 + rev2(a)   (zero-padded reversal tables).
   (2) d = number of digits of n (1..10), from the bit length (no loop).
   n's 10 - d leading pad zeros become the lowest 10 - d digits of R, so R is an exact
   multiple of 10^k, k = 10 - d, and the answer is R / 10^k. An exact division by
   10^k = 2^k * 5^k is a shift by k and a multiply by the inverse of 5^k mod 2^64.
   Tables are built on the first call. */
#define D(d) ((uint64_t)(d) << 32)
static const uint64_t entry[32] = {
    D(1), D(1), D(1), D(2) - 10, D(2), D(2), D(3) - 100, D(3), D(3), D(4) - 1000,
    D(4), D(4), D(4), D(5) - 10000, D(5), D(5), D(6) - 100000, D(6), D(6), D(7) - 1000000,
    D(7), D(7), D(7), D(8) - 10000000, D(8), D(8), D(9) - 100000000, D(9), D(9),
    D(10) - 1000000000, D(10), D(10),
};
static uint16_t REV4[10000];          /* zero-padded 4-digit reversal */
static uint8_t REV2[100];             /* zero-padded 2-digit reversal */
static uint64_t INV5[10];             /* (5^k)^-1 mod 2^64 */
static int ready;

static void init(void) {
    for (uint32_t x = 0; x < 10000; x++)
        REV4[x] = (uint16_t)((x % 10) * 1000 + (x / 10 % 10) * 100 + (x / 100 % 10) * 10 + x / 1000);
    for (uint32_t x = 0; x < 100; x++)
        REV2[x] = (uint8_t)((x % 10) * 10 + x / 10);
    uint64_t p = 1;
    for (int k = 0; k < 10; k++) {
        uint64_t v = p;                       /* odd; Newton doubles the correct bits */
        for (int j = 0; j < 6; j++)
            v *= 2 - p * v;
        INV5[k] = v;
        p *= 5;
    }
    ready = 1;
}

uint64_t reverse_digits(uint32_t n) {
    if (__builtin_expect(!ready, 0))
        init();
    uint32_t a = n / 100000000u;                                /* < 43 */
    uint32_t r = n - a * 100000000u;                            /* < 10^8 */
    uint32_t b = r / 10000u, c = r % 10000u;
    uint64_t R = (uint64_t)REV4[c] * 1000000u + (uint64_t)REV4[b] * 100u + REV2[a];
    uint32_t i = 31 - (uint32_t)__builtin_clz(n | 1);
    uint32_t k = 10 - (uint32_t)(((uint64_t)n + entry[i]) >> 32);   /* 0..9 */
    return (R >> k) * INV5[k];
}
```
