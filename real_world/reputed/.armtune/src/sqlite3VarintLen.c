/* sqlite3VarintLen, extracted by armtune from real_world/reputed/sqlite_varint.c */
#include <stdint.h>
typedef uint64_t u64;

int sqlite3VarintLen(u64 v) {
    int i;
    for (i = 1; (v >>= 7) != 0; i++) {
    }
    return i;
}
