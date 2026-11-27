.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_avalanche
	.p2align	4
_XXH32_avalanche:
	ldr	w9, Lprime2
	ldr	w10, Lprime3
	eor	w0, w0, w0, lsr #15
	mul	w0, w0, w9
	eor	w0, w0, w0, lsr #13
	mul	w0, w0, w10
	eor	w0, w0, w0, lsr #16
	ret

	.p2align	2
Lprime2:
	.long	0x85EBCA77
Lprime3:
	.long	0xC2B2AE3D
