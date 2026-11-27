/* __sw_hweight32, extracted by armtune from real_world/reputed/linux_bits.c */
#include <stdint.h>

unsigned int __sw_hweight32(unsigned int w) {
    w -= (w >> 1) & 0x55555555;
    w = (w & 0x33333333) + ((w >> 2) & 0x33333333);
    w = (w + (w >> 4)) & 0x0f0f0f0f;
    return (w * 0x01010101) >> 24;
}
