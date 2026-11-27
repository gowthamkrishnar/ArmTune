#include <stdint.h>

/* A double holds every uint32 exactly and its square root is correctly rounded,
   so truncating gives floor(sqrt(n)). */
uint32_t isqrt(uint32_t n) {
    return (uint32_t)__builtin_sqrt((double)n);
}
