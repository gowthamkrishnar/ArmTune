.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH64_avalanche
	.p2align	2
_XXH64_avalanche:
	ldr	x1, Lprime2
	ldr	x2, Lprime3
	eor	x0, x0, x0, lsr #33
	mul	x0, x0, x1
	eor	x0, x0, x0, lsr #29
	mul	x0, x0, x2
	eor	x0, x0, x0, lsr #32
	ret

	.p2align	3
Lprime2:
	.quad	0xC2B2AE3D27D4EB4F
Lprime3:
	.quad	0x165667B19E3779F9
