```c
#include <stdint.h>

/* XOR-fold the word onto itself: after folding by 16, 8, 4, 2 and 1, bit 0 is the XOR
   of all 32 bits. Five shift-XORs, no loop, no branch. */
int32_t parity(uint32_t x) {
    x ^= x >> 16;
    x ^= x >> 8;
    x ^= x >> 4;
    x ^= x >> 2;
    x ^= x >> 1;
    return (int32_t)(x & 1u);
}
```
