.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_round
	.p2align	4
_XXH32_round:
	mov	w8, #0xca77
	mov	w9, #0x79b1
	movk	w8, #0x85eb, lsl #16
	movk	w9, #0x9e37, lsl #16
	madd	w8, w1, w8, w0
	ror	w8, w8, #19
	mul	w0, w8, w9
	ret
