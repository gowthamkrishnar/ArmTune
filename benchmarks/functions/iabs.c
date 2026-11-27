#include <stdint.h>

/* |x| as unsigned, defined for INT32_MIN. */
uint32_t iabs(int32_t x) {
    if (x < 0)
        return 0u - (uint32_t)x;
    return (uint32_t)x;
}
