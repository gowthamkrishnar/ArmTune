```c
#include <stdint.h>

/* clang's two compare/select pairs are already minimal (the inner select does not wait
   on the outer compare); keep the same semantics, lo checked first. */
int32_t clamp(int32_t x, int32_t lo, int32_t hi) {
    int32_t t = x > hi ? hi : x;
    return x < lo ? lo : t;
}
```
