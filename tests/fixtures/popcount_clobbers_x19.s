; Right answer, but overwrites x19, which the caller expects to be preserved.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount
	.p2align	2
_popcount:
	mov	w19, w0
	fmov	s0, w19
	cnt	v0.8b, v0.8b
	addv	b0, v0.8b
	fmov	w0, s0
	ret
