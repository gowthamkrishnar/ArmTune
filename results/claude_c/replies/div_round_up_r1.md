```c
#include <stdint.h>

/* For a > 0, ceil(a / b) = (a - 1) / b + 1, so after the divide only one add and a
   select remain (no multiply-subtract and compare on the divide's result). */
uint32_t div_round_up(uint32_t a, uint32_t b) {
    return a ? (a - 1) / b + 1 : 0;
}
```
