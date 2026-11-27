.section	__TEXT,__text,regular,pure_instructions
	.globl	_sqlite3VarintLen
	.p2align	4
; bytes = ceil(bits / 7) with bits = 64 - clz(v); equals (640 - 9*clz(v)) >> 6 for clz in 0..64
_sqlite3VarintLen:
	clz	x8, x0
	mov	w9, #640
	add	w8, w8, w8, lsl #3
	sub	w8, w9, w8
	lsr	w0, w8, #6
	ret
