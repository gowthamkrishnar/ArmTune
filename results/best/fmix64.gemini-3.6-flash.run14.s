.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix64
	.p2align	2
_fmix64:
	ldr	x9, Lc1
	ldr	x10, Lc2
	eor	x0, x0, x0, lsr #33
	mul	x0, x0, x9
	eor	x0, x0, x0, lsr #33
	mul	x0, x0, x10
	eor	x0, x0, x0, lsr #33
	ret

	.p2align	3
Lc1:
	.quad	0xff51afd7ed558ccd
Lc2:
	.quad	0xc4ceb9fe1a85ec53
	.subsections_via_symbols
