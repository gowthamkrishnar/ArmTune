```c
#include <stdint.h>

/* The divide sets the cost; clang's sdiv + msub + one fused and/add fix-up is already
   minimal. Same semantics: a % b is in (-b, b), add b when negative. */
int32_t mod_floor(int32_t a, int32_t b) {
    int32_t r = a % b;
    return r + (b & (r >> 31));
}
```
