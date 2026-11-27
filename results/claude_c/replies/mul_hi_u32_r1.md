```c
#include <stdint.h>

/* umull + lsr is already minimal. */
uint32_t mul_hi_u32(uint32_t a, uint32_t b) {
    return (uint32_t)(((uint64_t)a * b) >> 32);
}
```
