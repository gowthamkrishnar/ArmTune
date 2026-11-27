#include <stdint.h>
typedef uint64_t u64;
int sqlite3VarintLen(u64 v);
int putVarint(unsigned char *p, u64 v);
