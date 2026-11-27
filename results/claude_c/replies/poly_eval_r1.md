```c
#include <stdint.h>

/* Horner: x * (3x - 5) + 7. With |x| <= 10^6, 3x - 5 fits in int32 (no overflow), so the
   product can be a 32x32->64 signed multiply-add (smaddl) and no sign extension of x
   is needed. */
int64_t poly_eval(int32_t x) {
    int32_t t = 3 * x - 5;
    return (int64_t)t * x + 7;
}
```
