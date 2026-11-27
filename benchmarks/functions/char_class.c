#include <stdint.h>

/* 1 digit, 2 upper, 3 lower, 4 whitespace, 0 other. */
int32_t char_class(int32_t c) {
    if (c >= '0' && c <= '9')
        return 1;
    if (c >= 'A' && c <= 'Z')
        return 2;
    if (c >= 'a' && c <= 'z')
        return 3;
    if (c == ' ' || c == '\t' || c == '\n' || c == '\r')
        return 4;
    return 0;
}
