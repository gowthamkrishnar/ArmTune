#include <stdint.h>

/* 0 invalid, 1 equilateral, 2 isosceles, 3 scalene. */
int32_t triangle_type(int32_t a, int32_t b, int32_t c) {
    if (a <= 0 || b <= 0 || c <= 0)
        return 0;
    if ((int64_t)a + b <= c || (int64_t)a + c <= b || (int64_t)b + c <= a)
        return 0;
    if (a == b && b == c)
        return 1;
    if (a == b || b == c || a == c)
        return 2;
    return 3;
}
