#include <stdint.h>

static const uint32_t P10[10] = {1u, 10u, 100u, 1000u, 10000u, 100000u, 1000000u,
                                 10000000u, 100000000u, 1000000000u};
static const uint64_t DIV[11] = {10000000000ull, 1000000000ull, 100000000ull, 10000000ull,
                                 1000000ull, 100000ull, 10000ull, 1000ull, 100ull, 10ull, 1ull};

/* 10-digit reversal R = n*10^9 - 99 * sum q_j 10^(9-j) (q_j = n / 10^j), then drop the
   10 - D trailing zeros that n's leading zeros became (D = number of digits of n). */
uint64_t reverse_digits(uint32_t n) {
    uint64_t s = (uint64_t)(n / 10u) * 100000000u + (uint64_t)(n / 100u) * 10000000u
               + (uint64_t)(n / 1000u) * 1000000u + (uint64_t)(n / 10000u) * 100000u
               + (uint64_t)(n / 100000u) * 10000u + (uint64_t)(n / 1000000u) * 1000u
               + (uint64_t)(n / 10000000u) * 100u + (uint64_t)(n / 100000000u) * 10u
               + (uint64_t)(n / 1000000000u);
    uint64_t r10 = (uint64_t)n * 1000000000u - 99u * s;
    uint32_t bits = 32 - __builtin_clz(n | 1u);
    uint32_t t = (bits * 1233u) >> 12;
    uint32_t d = t + (n >= P10[t]);
    return r10 / DIV[d];
}
