.section	__TEXT,__text,regular,pure_instructions
	.globl	_musl_isdigit
	.p2align	4
; (unsigned)c - '0' < 10, as the borrow out of a 64-bit subtract
_musl_isdigit:
	sub	w8, w0, #58
	add	x8, x8, #10
	lsr	x0, x8, #32
	ret
