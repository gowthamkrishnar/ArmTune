```c
#include <stdint.h>

/* ARM64 `clz` returns 32 for 0, so clang folds the zero check into one instruction. */
int32_t clz32(uint32_t x) {
    return x ? __builtin_clz(x) : 32;
}
```
