.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic___ffs
	.p2align	2
_generic___ffs:
	rbit	x0, x0
	clz	x0, x0
	sub	x0, x0, x0, lsr #6
	ret
