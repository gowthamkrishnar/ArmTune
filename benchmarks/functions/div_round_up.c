#include <stdint.h>

/* ceil(a / b) for b > 0, without overflow. */
uint32_t div_round_up(uint32_t a, uint32_t b) {
    return a / b + (a % b != 0);
}
