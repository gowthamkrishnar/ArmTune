```c
#include <stdint.h>

/* One table lookup for 0..127 (all classified characters are ASCII), 0 outside. */
static const uint8_t cls[128] = {
    ['0' ... '9'] = 1,
    ['A' ... 'Z'] = 2,
    ['a' ... 'z'] = 3,
    [' '] = 4, ['\t'] = 4, ['\n'] = 4, ['\r'] = 4,
};

int32_t char_class(int32_t c) {
    uint32_t u = (uint32_t)c;
    return u < 128 ? cls[u] : 0;
}
```
