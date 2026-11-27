.section	__TEXT,__text,regular,pure_instructions
	.globl	___sw_hweight32
	.p2align	2
___sw_hweight32:
	mov	w1, #0x01010101
	fmov	s0, w0
	cnt.8b	v0, v0
	fmov	w0, s0
	mul	w0, w0, w1
	lsr	w0, w0, #24
	ret
