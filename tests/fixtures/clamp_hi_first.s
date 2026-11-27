; max(min(x, hi), lo): equal to clamp() only when lo <= hi.
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_clamp
	.p2align	2
_clamp:
	cmp	w0, w2
	csel	w0, w2, w0, gt
	cmp	w0, w1
	csel	w0, w1, w0, lt
	ret
