.section	__TEXT,__text,regular,pure_instructions
	.globl	___sw_hweight32
	.p2align	4
___sw_hweight32:
	fmov	s0, w0
	cnt	v0.8b, v0.8b
	uaddlv	h0, v0.8b
	fmov	w0, s0
	ret
