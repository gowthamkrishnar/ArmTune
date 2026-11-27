```c
#include <stdint.h>

/* Two compare/select pairs is the minimum; clang already emits it. */
int32_t max3(int32_t a, int32_t b, int32_t c) {
    int32_t m = b > a ? b : a;
    return c > m ? c : m;
}
```
