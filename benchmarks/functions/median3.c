#include <stdint.h>

int32_t median3(int32_t a, int32_t b, int32_t c) {
    if (a > b) {
        if (b > c)
            return b;
        return a > c ? c : a;
    }
    if (a > c)
        return a;
    return b > c ? c : b;
}
