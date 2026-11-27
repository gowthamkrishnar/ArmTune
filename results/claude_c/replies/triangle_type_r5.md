```c
#include <stdint.h>

/* Branchless. All the validity tests are independent compares combined with bitwise &
   (no short-circuit branches to mispredict on random sides). The type comes from the
   number of equal pairs e = (a==b) + (b==c) + (a==c), which is 0, 1 or 3:
   e = 0 -> 3 (scalene), 1 -> 2 (isosceles), 3 -> 1 (equilateral); a 4-bit-per-entry
   constant 0x1023 maps e to the type. Sums are done in 64 bits (no overflow). */
int32_t triangle_type(int32_t a, int32_t b, int32_t c) {
    int64_t A = a, B = b, C = c;
    int valid = (a > 0) & (b > 0) & (c > 0) & (A + B > C) & (A + C > B) & (B + C > A);
    uint32_t e = (uint32_t)(a == b) + (uint32_t)(b == c) + (uint32_t)(a == c);
    int32_t type = (int32_t)((0x1023u >> (4 * e)) & 15u);
    return valid ? type : 0;
}
```
