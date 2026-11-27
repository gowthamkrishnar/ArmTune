.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_avalanche
	.p2align	2
_XXH32_avalanche:
	mov	w9, #51831
	mov	w10, #44605
	eor	w0, w0, w0, lsr #15
	movk	w9, #34283, lsl #16
	movk	w10, #49842, lsl #16
	mul	w0, w0, w9
	eor	w0, w0, w0, lsr #13
	mul	w0, w0, w10
	eor	w0, w0, w0, lsr #16
	ret
