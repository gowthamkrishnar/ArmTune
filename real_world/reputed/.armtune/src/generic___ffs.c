/* generic___ffs, extracted by armtune from real_world/reputed/linux_bits.c */
#include <stdint.h>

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
