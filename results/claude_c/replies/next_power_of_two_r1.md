```c
#include <stdint.h>

/* v = max(x, 1) - 1 is in [0, 2^31 - 1]; the answer is 2^(bit length of v).
   lz = clz(v) with clz(0) = 32 (one ARM64 clz instruction), so the shift
   32 - lz is in [0, 31]: no undefined shift. Branchless. */
uint32_t next_power_of_two(uint32_t x) {
    uint32_t v = (x > 1 ? x : 1) - 1;
    int lz = v ? __builtin_clz(v) : 32;
    return 1u << (32 - lz);
}
```
