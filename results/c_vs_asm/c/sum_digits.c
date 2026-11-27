#include <stdint.h>

/* With q_j = n / 10^j, digit j is q_j - 10 q_{j+1}, so the digit sum is n - 9 * sum(q_j). */
uint32_t sum_digits(uint32_t n) {
    uint32_t s = n / 10u + n / 100u + n / 1000u + n / 10000u + n / 100000u
               + n / 1000000u + n / 10000000u + n / 100000000u + n / 1000000000u;
    return n - 9u * s;
}
