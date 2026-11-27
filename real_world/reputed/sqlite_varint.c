/* SQLite (public domain). Source: sqlite.org, src/util.c, sqlite3VarintLen.
   The assert(i<10) in the loop is left out (it never fires for a 64-bit value). */
#include <stdint.h>
typedef uint64_t u64;

/* Number of bytes the varint encoding of v takes. */
int sqlite3VarintLen(u64 v) {
    int i;
    for (i = 1; (v >>= 7) != 0; i++) {
    }
    return i;
}
