/* sqlite3VarintLen and sqlite3PutVarint from SQLite (public domain), src/util.c.
   With -DARMTUNE_ASM, sqlite3VarintLen comes from ArmTune's proved assembly instead. */
#include "varint.h"

#ifndef ARMTUNE_ASM
int sqlite3VarintLen(u64 v) {
    int i;
    for (i = 1; (v >>= 7) != 0; i++) {
    }
    return i;
}
#endif

/* Write v as a big-endian varint (7 bits per byte, high bit = more follows).
   Simplified from SQLite: no special 9-byte form. Returns the number of bytes written. */
int putVarint(unsigned char *p, u64 v) {
    int n = sqlite3VarintLen(v);
    for (int i = n - 1; i >= 0; i--) {
        p[i] = (unsigned char)((v & 0x7f) | (i == n - 1 ? 0 : 0x80));
        v >>= 7;
    }
    return n;
}
