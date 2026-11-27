```c
#include <stdint.h>

/* ceil(a / b) = (a + b - 1) / b, done in 64 bits so a + b - 1 cannot wrap:
   add, subtract, one divide, nothing after it. */
uint32_t div_round_up(uint32_t a, uint32_t b) {
    return (uint32_t)(((uint64_t)a + b - 1) / b);
}
```
