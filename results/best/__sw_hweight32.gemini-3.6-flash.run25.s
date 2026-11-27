.section	__TEXT,__text,regular,pure_instructions
	.globl	___sw_hweight32
	.p2align	2
___sw_hweight32:
	mov	w3, #0x01010101
	and	w1, w0, #0xaaaaaaaa
	sub	w0, w0, w1, lsr #1
	and	w1, w0, #0x33333333
	and	w2, w0, #0xcccccccc
	add	w0, w1, w2, lsr #2
	add	w0, w0, w0, lsr #4
	and	w0, w0, #0x0f0f0f0f
	mul	w0, w0, w3
	lsr	w0, w0, #24
	ret
