#include <stdint.h>

uint32_t sum_digits(uint32_t n) {
    uint32_t s = 0;
    while (n != 0) {
        s += n % 10;
        n /= 10;
    }
    return s;
}
