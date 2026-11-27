/* Linux kernel generic bit helpers (GPL-2.0), used here only as a benchmark.
   Source: include/asm-generic/bitops/fls.h, __ffs.h, lib/hweight.c */
#include <stdint.h>

/* Find last (most significant) set bit, 1-based; 0 for x == 0. */
int generic_fls(unsigned int x) {
    int r = 32;

    if (!x)
        return 0;
    if (!(x & 0xffff0000u)) { x <<= 16; r -= 16; }
    if (!(x & 0xff000000u)) { x <<= 8;  r -= 8;  }
    if (!(x & 0xf0000000u)) { x <<= 4;  r -= 4;  }
    if (!(x & 0xc0000000u)) { x <<= 2;  r -= 2;  }
    if (!(x & 0x80000000u)) { x <<= 1;  r -= 1;  }
    return r;
}

/* Find first set bit, 0-based (64-bit word; result is meaningless for 0). */
unsigned long generic___ffs(unsigned long word) {
    unsigned long num = 0;

    if ((word & 0xffffffff) == 0) { num += 32; word >>= 32; }
    if ((word & 0xffff) == 0) { num += 16; word >>= 16; }
    if ((word & 0xff) == 0)   { num += 8;  word >>= 8;  }
    if ((word & 0xf) == 0)    { num += 4;  word >>= 4;  }
    if ((word & 0x3) == 0)    { num += 2;  word >>= 2;  }
    if ((word & 0x1) == 0)    { num += 1; }
    return num;
}

/* Population count, the classic SWAR way. */
unsigned int __sw_hweight32(unsigned int w) {
    w -= (w >> 1) & 0x55555555;
    w = (w & 0x33333333) + ((w >> 2) & 0x33333333);
    w = (w + (w >> 4)) & 0x0f0f0f0f;
    return (w * 0x01010101) >> 24;
}
