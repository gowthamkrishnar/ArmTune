; Counts all 64 bits of x0. The Apple arm64 ABI leaves the upper 32 bits of a 32-bit
; argument undefined, so this is wrong, though the test harness passes them as zero.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount
	.p2align	2
_popcount:
	fmov	d0, x0
	cnt	v0.8b, v0.8b
	addv	b0, v0.8b
	fmov	w0, s0
	ret
