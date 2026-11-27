.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic_fls
	.p2align	4
_generic_fls:
	mov	w1, #32
	clz	w8, w0
	sub	w0, w1, w8
	ret
