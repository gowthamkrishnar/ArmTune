.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH64_avalanche
	.p2align	4
_XXH64_avalanche:
	mov	x9, #0xeb4f
	mov	x10, #0x79f9
	movk	x9, #0x27d4, lsl #16
	movk	x10, #0x9e37, lsl #16
	movk	x9, #0xae3d, lsl #32
	movk	x10, #0x67b1, lsl #32
	movk	x9, #0xc2b2, lsl #48
	movk	x10, #0x1656, lsl #48
	eor	x8, x0, x0, lsr #33
	mul	x8, x8, x9
	eor	x8, x8, x8, lsr #29
	mul	x8, x8, x10
	eor	x0, x8, x8, lsr #32
	ret
