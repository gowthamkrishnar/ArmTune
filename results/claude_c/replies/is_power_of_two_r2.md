```c
#include <stdint.h>

/* Exactly one bit set. x & (x - 1) clears the lowest set bit; it is 0 only for powers
   of two and for 0, which x != 0 excludes. Branchless. */
int32_t is_power_of_two(uint32_t x) {
    return (x != 0) & ((x & (x - 1)) == 0);
}
```
