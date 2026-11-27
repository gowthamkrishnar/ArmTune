.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic___ffs
	.p2align	4
; count trailing zeros; setting bit 63 first makes word == 0 give 63, as the C does
_generic___ffs:
	orr	x8, x0, #0x8000000000000000
	rbit	x8, x8
	clz	x0, x8
	ret
