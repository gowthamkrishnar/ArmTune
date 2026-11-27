```c
#include <stdint.h>

/* Branchless digit count from the bit length. For i = floor(log2 n), n lies in
   [2^i, 2^(i+1)). That range holds at most one power of ten 10^k:
   - none: every n in it has the same digit count d, entry = d << 32;
   - 10^k: n has k digits below 10^k and k+1 from it on, entry = ((k+1) << 32) - 10^k,
     so (n + entry) >> 32 is k+1 when n >= 10^k and k when n < 10^k (n < 2^32).
   Powers of ten: 10 in i=3, 100 in i=6, 1e3 in i=9, 1e4 in i=13, 1e5 in i=16,
   1e6 in i=19, 1e7 in i=23, 1e8 in i=26, 1e9 in i=29. */
#define D(d) ((uint64_t)(d) << 32)
static const uint64_t entry[32] = {
    D(1), D(1), D(1), D(2) - 10,                                     /* i = 0..3   */
    D(2), D(2), D(3) - 100,                                          /* i = 4..6   */
    D(3), D(3), D(4) - 1000,                                         /* i = 7..9   */
    D(4), D(4), D(4), D(5) - 10000,                                  /* i = 10..13 */
    D(5), D(5), D(6) - 100000,                                       /* i = 14..16 */
    D(6), D(6), D(7) - 1000000,                                      /* i = 17..19 */
    D(7), D(7), D(7), D(8) - 10000000,                               /* i = 20..23 */
    D(8), D(8), D(9) - 100000000,                                    /* i = 24..26 */
    D(9), D(9), D(10) - 1000000000,                                  /* i = 27..29 */
    D(10), D(10),                                                    /* i = 30..31 */
};

int32_t count_digits(uint32_t n) {
    uint32_t i = 31 - (uint32_t)__builtin_clz(n | 1);   /* n | 1 != 0; count_digits(0) = 1 */
    return (int32_t)(((uint64_t)n + entry[i]) >> 32);
}
```
