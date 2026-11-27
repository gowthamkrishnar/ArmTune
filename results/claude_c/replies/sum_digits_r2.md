```c
#include <stdint.h>

/* No digit loop: split n = a*10^8 + b*10^4 + c (a < 43, b, c < 10^4) with
   constant divisions (multiply + shift), then add three lookups in a table of digit sums
   of 0..9999 (built on the first call). Leading zeros add nothing. */
static uint8_t DS4[10000];
static int ready;

static void init(void) {
    for (uint32_t x = 0; x < 10000; x++)
        DS4[x] = (uint8_t)(x % 10 + x / 10 % 10 + x / 100 % 10 + x / 1000);
    ready = 1;
}

uint32_t sum_digits(uint32_t n) {
    if (__builtin_expect(!ready, 0))
        init();
    uint32_t a = n / 100000000u;
    uint32_t r = n - a * 100000000u;
    uint32_t b = r / 10000u, c = r % 10000u;
    return (uint32_t)DS4[a] + DS4[b] + DS4[c];
}
```
