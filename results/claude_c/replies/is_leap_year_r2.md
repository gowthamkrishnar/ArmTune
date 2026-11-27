```c
#include <stdint.h>

/* If 100 | y then 25 | y, so 400 | y  <=>  16 | y. Hence
     leap  <=>  (y divisible by 100 ? 16 | y : 4 | y).
   Both masks test bits 0-1, so when 4 does not divide y the choice of mask does not
   matter, and "divisible by 100" can be weakened to "divisible by 25": one multiply by
   the inverse of 25 and a compare (no rotate), a select, and a bit test. */
int32_t is_leap_year(int32_t y) {
    uint32_t mask = (y % 25 == 0) ? 15u : 3u;
    return ((uint32_t)y & mask) == 0;
}
```
