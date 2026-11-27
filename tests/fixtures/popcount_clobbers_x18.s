; Right answer, but writes x18, the platform register Apple reserves.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount
	.p2align	2
_popcount:
	mov	w18, w0
	fmov	s0, w18
	cnt	v0.8b, v0.8b
	addv	b0, v0.8b
	fmov	w0, s0
	ret
