; Dereferences NULL.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount
	.p2align	2
_popcount:
	mov	x1, #0
	ldr	w0, [x1]
	ret
