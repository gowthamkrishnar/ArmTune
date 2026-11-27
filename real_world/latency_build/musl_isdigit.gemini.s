.section	__TEXT,__text,regular,pure_instructions
	.globl	_musl_isdigit
	.p2align	2
_musl_isdigit:
	sub	w0, w0, #48
	cmp	w0, #10
	cset	w0, lo
	ret
