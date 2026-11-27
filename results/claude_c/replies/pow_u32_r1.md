```c
#include <stdint.h>

/* Use the structure of arithmetic mod 2^32:
   - Even base = 2^k * odd (k >= 1): base^exp has at least k*exp factors of two, so it is
     0 mod 2^32 once k*exp >= 32. Otherwise exp < 32 and the loop is short.
   - Odd base: the group of odd residues mod 2^32 has exponent 2^30, so
     base^exp = base^(exp mod 2^30): at most 30 square-and-multiply steps instead of 32.
   Then ordinary square-and-multiply, which stops after the top set bit of exp. */
uint32_t pow_u32(uint32_t base, uint32_t exp) {
    if (base & 1u) {
        exp &= (1u << 30) - 1;
    } else if (base == 0) {
        return exp == 0;                         /* 0^0 = 1, 0^e = 0 */
    } else if ((uint64_t)__builtin_ctz(base) * exp >= 32) {
        return 0;
    }
    uint32_t r = 1;
    while (exp != 0) {
        r *= (exp & 1u) ? base : 1u;
        base *= base;
        exp >>= 1;
    }
    return r;
}
```
