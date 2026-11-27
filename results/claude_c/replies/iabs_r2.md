```c
#include <stdint.h>

/* clang's cmp + cneg is already minimal; same semantics, no signed overflow. */
uint32_t iabs(int32_t x) {
    uint32_t u = (uint32_t)x;
    return x < 0 ? 0u - u : u;
}
```
