```c
#include <stdint.h>

/* Sum of independent comparisons: no serial csel chain. Negatives fail all four. */
int32_t bucket(int32_t x) {
    return (int32_t)(x >= 0) + (int32_t)(x >= 10) + (int32_t)(x >= 100) + (int32_t)(x >= 1000);
}
```
