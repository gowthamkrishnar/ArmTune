/* musl_isdigit, extracted by armtune from real_world/reputed/musl_ctype.c */


int musl_isdigit(int c) {
    return (unsigned)c - '0' < 10;
}
