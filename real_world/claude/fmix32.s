.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix32
	.p2align	4
_fmix32:
	mov	w9, #0xca6b
	mov	w10, #0xae35
	eor	w8, w0, w0, lsr #16
	movk	w9, #0x85eb, lsl #16
	movk	w10, #0xc2b2, lsl #16
	mul	w8, w8, w9
	eor	w8, w8, w8, lsr #13
	mul	w8, w8, w10
	eor	w0, w8, w8, lsr #16
	ret
