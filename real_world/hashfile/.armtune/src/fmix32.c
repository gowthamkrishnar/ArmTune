/* fmix32, extracted by armtune from real_world/hashfile/murmur3.c */
#include <stdint.h>
#include <string.h>
#include "/Users/gowthamkrishnar/ArmTune/real_world/hashfile/murmur3.h"

uint32_t fmix32(uint32_t h) {
    h ^= h >> 16;
    h *= 0x85ebca6b;
    h ^= h >> 13;
    h *= 0xc2b2ae35;
    h ^= h >> 16;
    return h;
}
