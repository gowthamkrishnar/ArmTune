/* XXH64_avalanche, extracted by armtune from real_world/reputed/xxhash.c */
#include <stdint.h>
#define XXH_PRIME32_1 0x9E3779B1U
#define XXH_PRIME32_2 0x85EBCA77U
#define XXH_PRIME32_3 0xC2B2AE3DU
#define XXH_PRIME64_2 0xC2B2AE3D27D4EB4FULL
#define XXH_PRIME64_3 0x165667B19E3779F9ULL
#define XXH_rotl32(x, r) (((x) << (r)) | ((x) >> (32 - (r))))

uint64_t XXH64_avalanche(uint64_t hash) {
    hash ^= hash >> 33;
    hash *= XXH_PRIME64_2;
    hash ^= hash >> 29;
    hash *= XXH_PRIME64_3;
    hash ^= hash >> 32;
    return hash;
}
