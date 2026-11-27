; Wrong on one input out of 2^32 (x = 0xdeadbeef returns 0): fuzzing misses it, Z3 finds it.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_popcount
	.p2align	2
_popcount:
	mov	w8, #0xbeef
	movk	w8, #0xdead, lsl #16
	cmp	w0, w8
	b.eq	1f
	fmov	s0, w0
	cnt	v0.8b, v0.8b
	addv	b0, v0.8b
	fmov	w0, s0
	ret
1:	mov	w0, #0
	ret
