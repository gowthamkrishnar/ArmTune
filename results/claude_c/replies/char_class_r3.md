```c
#include <stdint.h>

/* One table lookup for 0..127 (all classified characters are ASCII). Out-of-range values
   are redirected to entry 0 (class 0) with a select, so there is no branch to mispredict. */
static const uint8_t cls[128] = {
    ['0' ... '9'] = 1,
    ['A' ... 'Z'] = 2,
    ['a' ... 'z'] = 3,
    [' '] = 4, ['\t'] = 4, ['\n'] = 4, ['\r'] = 4,
};

int32_t char_class(int32_t c) {
    uint32_t u = (uint32_t)c;
    uint32_t idx = u < 128 ? u : 0;
    return cls[idx];
}
```
