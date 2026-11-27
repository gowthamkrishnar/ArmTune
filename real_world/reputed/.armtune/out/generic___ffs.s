; generic___ffs: proved equal to the C in linux_bits.c by armtune (Z3), 1.71x faster than clang -O3 in isolation.
; Apple arm64 only.
.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic___ffs
	.p2align	2
_generic___ffs:
	rbit	x0, x0
	clz	x0, x0
	sub	x0, x0, x0, lsr #6
	ret
