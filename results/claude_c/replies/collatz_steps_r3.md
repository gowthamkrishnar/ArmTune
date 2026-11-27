```c
#include <stdint.h>

/* Jump K steps of the shortcut map T(x) = x/2 (even) or (3x+1)/2 (odd) at once.
   Write x = 2^K*h + l. While the coefficient of h stays even, the parity of each value
   depends only on l, so after K shortcut steps x = 3^c[l]*h + d[l], and those K shortcut
   steps are K + c[l] real Collatz steps (each odd step is two). Every shortcut step at
   least halves x, so from x > 2^K no value in the jump reaches 1. Values <= 2^K use a
   table of exact step counts. Tables are built once, on the first call. */

#define K 12
#define M (1u << K)

struct jump { uint32_t mul, add; };   /* 3^c[l] and d[l], side by side in one load */
static struct jump tab[M];
static uint8_t cnt[M];       /* K + c[l] */
static uint16_t small[M + 1];
static int ready;

static void init(void) {
    for (uint32_t l = 0; l < M; l++) {
        uint64_t v = l;
        uint32_t p = 1, c = 0;
        for (int j = 0; j < K; j++) {
            if (v & 1) { v = (3 * v + 1) / 2; p *= 3; c++; }
            else v /= 2;
        }
        tab[l].mul = p;
        tab[l].add = (uint32_t)v;
        cnt[l] = (uint8_t)(K + c);
    }
    for (uint32_t s = 1; s <= M; s++) {
        uint64_t v = s;
        uint32_t steps = 0;
        while (v != 1) { v = (v & 1) ? 3 * v + 1 : v / 2; steps++; }
        small[s] = (uint16_t)steps;
    }
    ready = 1;
}

int32_t collatz_steps(uint32_t n) {
    if (__builtin_expect(!ready, 0))
        init();
    uint64_t x = n;
    int32_t steps = 0;
    while (x > M) {
        uint32_t l = (uint32_t)(x & (M - 1));
        x = (uint64_t)tab[l].mul * (x >> K) + tab[l].add;
        steps += cnt[l];
    }
    return steps + small[x];
}
```
