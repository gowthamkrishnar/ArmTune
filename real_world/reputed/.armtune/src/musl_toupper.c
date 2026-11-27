/* musl_toupper, extracted by armtune from real_world/reputed/musl_ctype.c */


int musl_toupper(int c) {
    if ((unsigned)c - 'a' < 26) return c & 0x5f;
    return c;
}
