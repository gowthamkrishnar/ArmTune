```c
#include <stdint.h>

/* clang already emits a single rbit; nothing is cheaper. */
uint32_t reverse_bits(uint32_t x) {
    return __builtin_bitreverse32(x);
}
```
