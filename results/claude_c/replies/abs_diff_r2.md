```c
#include <stdint.h>

uint32_t abs_diff(int32_t a, int32_t b) {
    uint32_t d = (uint32_t)a - (uint32_t)b;
    return a > b ? d : 0u - d;
}
```
