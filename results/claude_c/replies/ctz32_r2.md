```c
#include <stdint.h>

/* rbit + clz; ARM64 clz gives 32 for 0, so clang folds the zero check away. */
int32_t ctz32(uint32_t x) {
    return x ? __builtin_ctz(x) : 32;
}
```
