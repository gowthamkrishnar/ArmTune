; generic_fls: proved equal to the C in linux_bits.c by armtune (Z3), 1.78x faster than clang -O3 in isolation.
; Apple arm64 only.
.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic_fls
	.p2align	4
_generic_fls:
	mov	w1, #32
	clz	w8, w0
	sub	w0, w1, w8
	ret
