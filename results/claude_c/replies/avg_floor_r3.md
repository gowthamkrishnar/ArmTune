```c
#include <stdint.h>

/* An arithmetic right shift is a floor division by 2 (clang shifts signed values
   arithmetically), and the 64-bit sum cannot overflow. */
int32_t avg_floor(int32_t a, int32_t b) {
    return (int32_t)(((int64_t)a + (int64_t)b) >> 1);
}
```
