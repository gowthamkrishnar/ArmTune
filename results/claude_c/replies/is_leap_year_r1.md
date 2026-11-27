```c
#include <stdint.h>

/* If 100 | y then 25 | y, so 400 | y  <=>  16 | y. Hence
     leap  <=>  (y divisible by 100 ? 16 | y : 4 | y)
   and both cases are a bit test on y (two's complement keeps divisibility by
   powers of two for negative y). One divisibility test, a select, no branches. */
int32_t is_leap_year(int32_t y) {
    uint32_t mask = (y % 100 == 0) ? 15u : 3u;
    return ((uint32_t)y & mask) == 0;
}
```
