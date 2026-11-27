```c
#include <stdint.h>

/* adds + overflow select: on overflow the sum's sign is flipped, so the saturated value
   is (wrapped >> 31) ^ INT32_MIN. Same 4 instructions clang emits; moving to the NEON
   sqadd would cost two register-file transfers. */
int32_t sat_add(int32_t a, int32_t b) {
    int32_t s;
    if (__builtin_add_overflow(a, b, &s))
        return (s >> 31) ^ INT32_MIN;
    return s;
}
```
