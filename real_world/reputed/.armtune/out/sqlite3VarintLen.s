; sqlite3VarintLen: proved equal to the C in sqlite_varint.c by armtune (Z3), 3.47x faster than clang -O3 in isolation.
; Apple arm64 only.
.section	__TEXT,__text,regular,pure_instructions
	.globl	_sqlite3VarintLen
	.p2align	2
_sqlite3VarintLen:
	orr	x0, x0, #1
	clz	x0, x0
	mov	w1, #37
	mov	w2, #2590
	msub	w0, w0, w1, w2
	lsr	w0, w0, #8
	ret
