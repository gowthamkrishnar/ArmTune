```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_triangle_type
	.p2align	2
_triangle_type:
	mov	w9, w0
	mov	w10, w1
	mov	w11, w2
	add	x12, x9, x10
	add	x13, x9, x11
	add	x14, x10, x11
	cmp	w0, w2
	ccmp	w0, w1, #4, ne
	ccmp	w1, w2, #4, ne
	mov	w7, #2
	cinc	w7, w7, ne
	cmp	w0, w1
	ccmp	w1, w2, #0, eq
	csinc	w7, w7, wzr, ne
	cmp	w0, #0
	ccmp	w1, #0, #4, gt
	ccmp	w2, #0, #4, gt
	ccmp	x12, x11, #4, gt
	ccmp	x13, x10, #4, hi
	ccmp	x14, x9, #4, hi
	csel	w0, w7, wzr, hi
	ret
.subsections_via_symbols
```
