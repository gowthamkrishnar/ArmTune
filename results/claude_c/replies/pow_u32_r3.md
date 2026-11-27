```c
#include <stdint.h>

/* base^exp mod 2^32 without a long squaring chain for odd bases.
   base = 2^k * b with b odd: the result is 0 once k*exp >= 32, otherwise
   b^exp << (k*exp), so every base takes the same branch-free odd path. Odd b: the odd residues mod 2^32 are {+1, -1} x <5>, 5 of order 2^30. Pick
   s = +-1 and t < 64 with s*5^t == b (mod 256), and let u = b * (s*5^t)^-1, so
   u == 1 (mod 256), u = 1 + w with 2^8 | w. Then
     b^e = s^e * 5^(t*e mod 2^30) * (1 + w)^e,
     (1 + w)^e = 1 + e*w + C(e,2)*w^2 + C(e,3)*w^3   (mod 2^32, since 2^32 | w^4),
   with e reduced mod 2^30 (the group exponent). 5^n comes from three tables of
   5^(i), 5^(1024 i), 5^(2^20 i). Tables are built on the first call. */
static uint8_t T[256];          /* t for each odd residue mod 256 */
static uint8_t NEG[256];        /* 1 if s = -1 */
static uint32_t INV[256];       /* (s * 5^t)^-1 mod 2^32 */
static uint32_t P0[1024], P1[1024], P2[1024];
static int ready;

static uint32_t inverse(uint32_t v) {        /* v odd; Newton: each step doubles the bits */
    uint32_t x = v;                          /* correct to 3 bits */
    for (int i = 0; i < 5; i++)
        x *= 2u - v * x;
    return x;
}

static void init(void) {
    uint32_t p = 1;
    for (uint32_t t = 0; t < 64; t++) {      /* p = 5^t */
        uint32_t r = p & 255u, q = (0u - p) & 255u;
        T[r] = (uint8_t)t; NEG[r] = 0; INV[r] = inverse(p);
        T[q] = (uint8_t)t; NEG[q] = 1; INV[q] = inverse(0u - p);
        p *= 5u;
    }
    uint32_t a = 1, b1 = 1, c = 1;
    uint32_t f1 = 1, f2 = 1;
    for (int i = 0; i < 1024; i++) f1 *= 5u;          /* 5^1024 */
    for (int i = 0; i < 1024; i++) f2 *= f1;          /* 5^(2^20) */
    for (int i = 0; i < 1024; i++) {
        P0[i] = a; P1[i] = b1; P2[i] = c;
        a *= 5u; b1 *= f1; c *= f2;
    }
    ready = 1;
}

uint32_t pow_u32(uint32_t base, uint32_t exp) {
    if (base == 0)
        return exp == 0;                           /* 0^0 = 1, 0^e = 0 */
    uint32_t k = (uint32_t)__builtin_ctz(base);    /* base = 2^k * odd */
    uint64_t sh = (uint64_t)k * exp;
    if (sh >= 32)
        return 0;
    base >>= k;                                    /* odd; base^exp = odd^exp << (k*exp) */
    if (__builtin_expect(!ready, 0))
        init();
    uint32_t e = exp & ((1u << 30) - 1);
    uint32_t r8 = base & 255u;
    uint32_t w = base * INV[r8] - 1u;              /* divisible by 2^8 */
    uint32_t n = ((uint32_t)T[r8] * e) & ((1u << 30) - 1);
    uint32_t p5 = P0[n & 1023u] * P1[(n >> 10) & 1023u] * P2[n >> 20];
    uint32_t c2 = (uint32_t)(((uint64_t)e * (e - 1u)) >> 1);   /* C(e,2), exact (e < 2^30) */
    uint32_t c3 = c2 * (e - 2u) * 0xAAAAAAABu;     /* C(e,3): exact division by 3 */
    uint32_t w2 = w * w;
    uint32_t bin = 1u + e * w + c2 * w2 + c3 * w2 * w;
    uint32_t res = p5 * bin;
    res = (NEG[r8] & e) ? 0u - res : res;
    return res << sh;                              /* sh < 32 */
}
```
