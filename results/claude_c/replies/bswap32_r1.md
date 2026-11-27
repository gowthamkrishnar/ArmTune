```c
#include <stdint.h>

/* clang -O3 already compiles this to a single `rev`; nothing is cheaper. */
uint32_t bswap32(uint32_t x) {
    return __builtin_bswap32(x);
}
```
