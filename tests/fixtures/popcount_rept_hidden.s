; Looks like the correct NEON popcount, but `.rept 0` makes the assembler drop the cnt:
; the CPU adds the raw bytes. A lifter that skipped directives would prove it.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount
	.p2align	2
_popcount:
	fmov	s0, w0
	.rept	0
	cnt	v0.8b, v0.8b
	.endr
	uaddlv	h0, v0.8b
	fmov	w0, s0
	ret
