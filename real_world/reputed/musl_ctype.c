/* musl libc (MIT). Source: src/ctype/isdigit.c, toupper.c (islower inlined, as musl defines it). */

int musl_isdigit(int c) {
    return (unsigned)c - '0' < 10;
}

int musl_toupper(int c) {
    if ((unsigned)c - 'a' < 26) return c & 0x5f;
    return c;
}
