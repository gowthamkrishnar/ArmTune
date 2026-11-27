```c
#include <stdint.h>

/* median = max(min(a, b), min(max(a, b), c)): branchless, and min(a, b), max(a, b)
   come from the same compare. This is what clang already emits. */
int32_t median3(int32_t a, int32_t b, int32_t c) {
    int32_t lo = a < b ? a : b;
    int32_t hi = a < b ? b : a;
    int32_t t = hi < c ? hi : c;
    return lo > t ? lo : t;
}
```
