# popcount: 9.59x faster than clang -O3

Model `gemini-3.8-flash`, run 4, round 1 (0.68 vs 6.48 ns/call). Verification: proved equal by Z3.

## C source

```c
#include <stdint.h>

/* Number of set bits, one bit at a time. */
int32_t popcount(uint32_t x) {
    int32_t c = 0;
    while (x != 0) {
        c += x & 1u;
        x >>= 1;
    }
    return c;
}
```

## Side by side

| clang -O3 | agent |
|---|---|
| `_popcount:` | `_popcount:` |
| `cbz w0, LBB0_3` | `fmov s0, w0` |
| `mov x8, x0` | `cnt v0.8b, v0.8b` |
| `mov w0, #0` | `uaddlv h0, v0.8b` |
| `LBB0_2:` | `fmov w0, s0` |
| `and w9, w8, #0x1` | `ret` |
| `add w0, w0, w9` | `` |
| `cmp w8, #1` | `` |
| `lsr w8, w8, #1` | `` |
| `b.hi LBB0_2` | `` |
| `LBB0_3:` | `` |
| `ret` | `` |
