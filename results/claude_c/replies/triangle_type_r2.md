```c
#include <stdint.h>

/* Branchless, with fewer operations:
   - all sides positive: (uint32)x - 1 < 2^31 exactly when 1 <= x <= INT32_MAX, so OR the
     three values and test the top bit once;
   - for positive sides the three triangle inequalities are equivalent to
     2 * max(a, b, c) < a + b + c (64-bit, no overflow).
   The type comes from the number of equal pairs e = (a==b) + (b==c) + (a==c) in {0, 1, 3}:
   e = 0 -> 3, 1 -> 2, 3 -> 1, read from the constant 0x1023 (4 bits per entry). */
int32_t triangle_type(int32_t a, int32_t b, int32_t c) {
    uint32_t pos = ((uint32_t)a - 1u) | ((uint32_t)b - 1u) | ((uint32_t)c - 1u);
    int32_t m = a > b ? a : b;
    m = m > c ? m : c;
    int64_t s = (int64_t)a + b + c;
    int valid = (pos < 0x80000000u) & (2 * (int64_t)m < s);
    uint32_t e = (uint32_t)(a == b) + (uint32_t)(b == c) + (uint32_t)(a == c);
    int32_t type = (int32_t)((0x1023u >> (4 * e)) & 15u);
    return valid ? type : 0;
}
```
