```c
#include <stdint.h>

/* (x > 0) - (x < 0): one compare feeding cset and csinv, branchless. */
int32_t sign(int32_t x) {
    return (x > 0) - (x < 0);
}
```
