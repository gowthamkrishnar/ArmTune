.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_round
	.p2align	2
_XXH32_round:
	mov	w8, #51831
	mov	w9, #31153
	movk	w8, #34283, lsl #16
	movk	w9, #40503, lsl #16
	madd	w0, w1, w8, w0
	ror	w0, w0, #19
	mul	w0, w0, w9
	ret
