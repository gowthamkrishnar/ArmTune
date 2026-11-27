.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_avalanche
	.p2align	4
_XXH32_avalanche:
	mov	w9, #0xca77
	mov	w10, #0xae3d
	eor	w8, w0, w0, lsr #15
	movk	w9, #0x85eb, lsl #16
	movk	w10, #0xc2b2, lsl #16
	mul	w8, w8, w9
	eor	w8, w8, w8, lsr #13
	mul	w8, w8, w10
	eor	w0, w8, w8, lsr #16
	ret
