```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_abs
	.p2align	2
_sum_abs:
	movi	v0.2d, #0
	movi	v1.2d, #0
	movi	v2.2d, #0
	movi	v3.2d, #0
	cmp	w1, #16
	b.lo	Lshort
	cmp	w1, #32
	b.lo	L16
	movi	v24.2d, #0
	movi	v25.2d, #0
	movi	v26.2d, #0
	movi	v27.2d, #0
	lsr	w9, w1, #5
L32:
	ldp	q4, q5, [x0], #32
	ldp	q6, q7, [x0], #32
	ldp	q16, q17, [x0], #32
	ldp	q18, q19, [x0], #32
	abs	v4.4s, v4.4s
	abs	v5.4s, v5.4s
	abs	v6.4s, v6.4s
	abs	v7.4s, v7.4s
	abs	v16.4s, v16.4s
	abs	v17.4s, v17.4s
	abs	v18.4s, v18.4s
	abs	v19.4s, v19.4s
	uadalp	v0.2d, v4.4s
	uadalp	v1.2d, v5.4s
	uadalp	v2.2d, v6.4s
	uadalp	v3.2d, v7.4s
	uadalp	v24.2d, v16.4s
	uadalp	v25.2d, v17.4s
	uadalp	v26.2d, v18.4s
	uadalp	v27.2d, v19.4s
	subs	w9, w9, #1
	b.ne	L32
	add	v0.2d, v0.2d, v24.2d
	add	v1.2d, v1.2d, v25.2d
	add	v2.2d, v2.2d, v26.2d
	add	v3.2d, v3.2d, v27.2d
	tbz	w1, #4, Lafter16
L16:
	ldp	q4, q5, [x0], #32
	ldp	q6, q7, [x0], #32
	abs	v4.4s, v4.4s
	abs	v5.4s, v5.4s
	abs	v6.4s, v6.4s
	abs	v7.4s, v7.4s
	uadalp	v0.2d, v4.4s
	uadalp	v1.2d, v5.4s
	uadalp	v2.2d, v6.4s
	uadalp	v3.2d, v7.4s
Lafter16:
	ands	w10, w1, #15
	b.eq	Lreduce
	sub	x0, x0, #64
	add	x0, x0, x10, lsl #2
	mov	w12, #16
	sub	w12, w12, w10
	b	Lmask
Lshort:
	cbz	w1, Lzero
	and	x12, x0, #0xfff
	cmp	x12, #4032
	b.hi	Lscalar
	mov	w10, w1
	mov	w12, #0
Lmask:
	adr	x11, Lidx
	ld1	{v20.4s, v21.4s, v22.4s, v23.4s}, [x11]
	ldp	q4, q5, [x0]
	ldp	q6, q7, [x0, #32]
	dup	v17.4s, w12
	dup	v18.4s, w10
	sub	v20.4s, v20.4s, v17.4s
	sub	v21.4s, v21.4s, v17.4s
	sub	v22.4s, v22.4s, v17.4s
	sub	v23.4s, v23.4s, v17.4s
	abs	v4.4s, v4.4s
	abs	v5.4s, v5.4s
	abs	v6.4s, v6.4s
	abs	v7.4s, v7.4s
	cmhi	v20.4s, v18.4s, v20.4s
	cmhi	v21.4s, v18.4s, v21.4s
	cmhi	v22.4s, v18.4s, v22.4s
	cmhi	v23.4s, v18.4s, v23.4s
	and	v4.16b, v4.16b, v20.16b
	and	v5.16b, v5.16b, v21.16b
	and	v6.16b, v6.16b, v22.16b
	and	v7.16b, v7.16b, v23.16b
	uadalp	v0.2d, v4.4s
	uadalp	v1.2d, v5.4s
	uadalp	v2.2d, v6.4s
	uadalp	v3.2d, v7.4s
Lreduce:
	add	v0.2d, v0.2d, v1.2d
	add	v2.2d, v2.2d, v3.2d
	add	v0.2d, v0.2d, v2.2d
	addp	d0, v0.2d
	fmov	x0, d0
	ret
Lscalar:
	mov	x8, #0
	mov	w9, w1
L1:
	ldrsw	x10, [x0], #4
	cmp	x10, #0
	cneg	x10, x10, lt
	add	x8, x8, x10
	subs	w9, w9, #1
	b.ne	L1
	mov	x0, x8
	ret
Lzero:
	mov	x0, #0
	ret
	.p2align	4
Lidx:
	.long	0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15
.subsections_via_symbols
```
