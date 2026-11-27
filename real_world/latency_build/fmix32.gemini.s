.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix32
	.p2align	2
_fmix32:
	mov	w8, #51819
	movk	w8, #34283, lsl #16
	mov	w9, #44597
	movk	w9, #49842, lsl #16
	eor	w0, w0, w0, lsr #16
	mul	w0, w0, w8
	eor	w0, w0, w0, lsr #13
	mul	w0, w0, w9
	eor	w0, w0, w0, lsr #16
	ret
