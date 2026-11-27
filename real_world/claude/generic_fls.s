.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic_fls
	.p2align	4
; 32 - clz(x): 1-based index of the top set bit, 0 for x == 0
_generic_fls:
	clz	w8, w0
	mov	w9, #32
	sub	w0, w9, w8
	ret
