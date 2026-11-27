#include <stdint.h>

int32_t sign(int32_t x) {
    if (x > 0)
        return 1;
    if (x < 0)
        return -1;
    return 0;
}
