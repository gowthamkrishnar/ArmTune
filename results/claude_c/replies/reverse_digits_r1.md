```c
#include <stdint.h>

/* No digit loop. Let d = number of decimal digits of n (1..10). Left-align n to exactly
   10 digits: m = n * 10^(10 - d) < 10^10 (64-bit). Reversing m as a zero-padded
   10-digit string gives the answer: m's trailing zeros become leading zeros, and n's own
   trailing zeros become leading zeros too (1200 -> 0021 = 21).
   Split m = a*10^8 + b*10^4 + c (a < 100, b, c < 10^4); then
     rev10(m) = rev4(c) * 10^6 + rev4(b) * 100 + rev2(a)
   with zero-padded reversal tables (built on the first call).
   d comes from the bit length: entry[i] makes (n + entry[i]) >> 32 the digit count. */
#define D(d) ((uint64_t)(d) << 32)
static const uint64_t entry[32] = {
    D(1), D(1), D(1), D(2) - 10, D(2), D(2), D(3) - 100, D(3), D(3), D(4) - 1000,
    D(4), D(4), D(4), D(5) - 10000, D(5), D(5), D(6) - 100000, D(6), D(6), D(7) - 1000000,
    D(7), D(7), D(7), D(8) - 10000000, D(8), D(8), D(9) - 100000000, D(9), D(9),
    D(10) - 1000000000, D(10), D(10),
};
static const uint64_t scale[11] = {   /* 10^(10 - d) for d = 0..10 */
    10000000000ull, 1000000000, 100000000, 10000000, 1000000, 100000, 10000, 1000, 100, 10, 1,
};
static uint16_t REV4[10000];          /* zero-padded 4-digit reversal */
static uint8_t REV2[100];             /* zero-padded 2-digit reversal */
static int ready;

static void init(void) {
    for (uint32_t x = 0; x < 10000; x++)
        REV4[x] = (uint16_t)((x % 10) * 1000 + (x / 10 % 10) * 100 + (x / 100 % 10) * 10 + x / 1000);
    for (uint32_t x = 0; x < 100; x++)
        REV2[x] = (uint8_t)((x % 10) * 10 + x / 10);
    ready = 1;
}

uint64_t reverse_digits(uint32_t n) {
    if (__builtin_expect(!ready, 0))
        init();
    uint32_t i = 31 - (uint32_t)__builtin_clz(n | 1);
    uint32_t d = (uint32_t)(((uint64_t)n + entry[i]) >> 32);   /* 1..10 */
    uint64_t m = (uint64_t)n * scale[d];                       /* < 10^10 */
    uint32_t a = (uint32_t)(m / 100000000u);                   /* < 100 */
    uint32_t r = (uint32_t)(m - (uint64_t)a * 100000000u);     /* < 10^8 */
    uint32_t b = r / 10000u, c = r % 10000u;
    return (uint64_t)REV4[c] * 1000000u + (uint64_t)REV4[b] * 100u + REV2[a];
}
```
