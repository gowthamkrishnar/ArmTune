.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH64_avalanche
	.p2align	2
_XXH64_avalanche:
	movz	w1, #0xeb4f
	movz	w2, #0xae3d
	eor	x0, x0, x0, lsr #33
	movk	w1, #0x27d4, lsl #16
	movk	w2, #0xc2b2, lsl #16
	orr	x1, x1, x2, lsl #32
	mul	x0, x0, x1
	movz	w2, #0x79f9
	movz	w3, #0x67b1
	movk	w2, #0x9e37, lsl #16
	movk	w3, #0x1656, lsl #16
	orr	x2, x2, x3, lsl #32
	eor	x0, x0, x0, lsr #29
	mul	x0, x0, x2
	eor	x0, x0, x0, lsr #32
	ret
