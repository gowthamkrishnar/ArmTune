```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_count_equal
	.p2align	2
_count_equal:
	cmp	w1, #4
	b.lt	Lsmall
	mov	w9, w1
	dup	v0.4s, w2
	movi	v1.2d, #0
	movi	v2.2d, #0
	movi	v3.2d, #0
	movi	v4.2d, #0
	mov	x10, x0
	lsr	x11, x9, #4
	cbz	x11, L4
	lsr	x13, x9, #5
	cbz	x13, L16
L32:
	ldp	q5, q6, [x10]
	ldp	q7, q16, [x10, #32]
	ldp	q21, q22, [x10, #64]
	ldp	q23, q24, [x10, #96]
	add	x10, x10, #128
	cmeq	v5.4s, v5.4s, v0.4s
	cmeq	v6.4s, v6.4s, v0.4s
	cmeq	v7.4s, v7.4s, v0.4s
	cmeq	v16.4s, v16.4s, v0.4s
	cmeq	v21.4s, v21.4s, v0.4s
	cmeq	v22.4s, v22.4s, v0.4s
	cmeq	v23.4s, v23.4s, v0.4s
	cmeq	v24.4s, v24.4s, v0.4s
	add	v5.4s, v5.4s, v21.4s
	add	v6.4s, v6.4s, v22.4s
	add	v7.4s, v7.4s, v23.4s
	add	v16.4s, v16.4s, v24.4s
	sub	v1.4s, v1.4s, v5.4s
	sub	v2.4s, v2.4s, v6.4s
	sub	v3.4s, v3.4s, v7.4s
	sub	v4.4s, v4.4s, v16.4s
	subs	x13, x13, #1
	b.ne	L32
	tbz	x9, #4, Lafter16
	mov	x11, #1
L16:
	ldp	q5, q6, [x10]
	ldp	q7, q16, [x10, #32]
	add	x10, x10, #64
	cmeq	v5.4s, v5.4s, v0.4s
	cmeq	v6.4s, v6.4s, v0.4s
	cmeq	v7.4s, v7.4s, v0.4s
	cmeq	v16.4s, v16.4s, v0.4s
	sub	v1.4s, v1.4s, v5.4s
	sub	v2.4s, v2.4s, v6.4s
	sub	v3.4s, v3.4s, v7.4s
	sub	v4.4s, v4.4s, v16.4s
	subs	x11, x11, #1
	b.ne	L16
Lafter16:
	ands	x11, x9, #15
	b.eq	Lreduce
	add	x12, x0, x9, lsl #2
	sub	x12, x12, #64
	ldp	q5, q6, [x12]
	ldp	q7, q16, [x12, #32]
	cmeq	v5.4s, v5.4s, v0.4s
	cmeq	v6.4s, v6.4s, v0.4s
	cmeq	v7.4s, v7.4s, v0.4s
	cmeq	v16.4s, v16.4s, v0.4s
	mov	x13, #16
	sub	x13, x13, x11
	dup	v17.4s, w13
	movz	x14, #1, lsl #32
	fmov	d18, x14
	mov	x15, #2
	movk	x15, #3, lsl #32
	mov	v18.d[1], x15
	movi	v19.4s, #4
	cmhs	v20.4s, v18.4s, v17.4s
	and	v5.16b, v5.16b, v20.16b
	add	v18.4s, v18.4s, v19.4s
	cmhs	v20.4s, v18.4s, v17.4s
	and	v6.16b, v6.16b, v20.16b
	add	v18.4s, v18.4s, v19.4s
	cmhs	v20.4s, v18.4s, v17.4s
	and	v7.16b, v7.16b, v20.16b
	add	v18.4s, v18.4s, v19.4s
	cmhs	v20.4s, v18.4s, v17.4s
	and	v16.16b, v16.16b, v20.16b
	sub	v1.4s, v1.4s, v5.4s
	sub	v2.4s, v2.4s, v6.4s
	sub	v3.4s, v3.4s, v7.4s
	sub	v4.4s, v4.4s, v16.4s
	b	Lreduce
L4:
	and	x11, x9, #12
	cbz	x11, Ltail
L4loop:
	ldr	q5, [x10], #16
	cmeq	v5.4s, v5.4s, v0.4s
	sub	v1.4s, v1.4s, v5.4s
	subs	x11, x11, #4
	b.ne	L4loop
Ltail:
	ands	x11, x9, #3
	b.eq	Lreduce
	add	x12, x0, x9, lsl #2
	ldr	q5, [x12, #-16]
	cmeq	v5.4s, v5.4s, v0.4s
	mov	x13, #4
	sub	x13, x13, x11
	dup	v6.4s, w13
	movz	x14, #1, lsl #32
	fmov	d7, x14
	mov	x15, #2
	movk	x15, #3, lsl #32
	mov	v7.d[1], x15
	cmhs	v6.4s, v7.4s, v6.4s
	and	v5.16b, v5.16b, v6.16b
	sub	v1.4s, v1.4s, v5.4s
Lreduce:
	add	v1.4s, v1.4s, v2.4s
	add	v3.4s, v3.4s, v4.4s
	add	v1.4s, v1.4s, v3.4s
	addv	s1, v1.4s
	fmov	w0, s1
	ret
Lsmall:
	mov	w8, #0
	cmp	w1, #1
	b.lt	Lsdone
	mov	w9, w1
Lsloop:
	ldr	w10, [x0], #4
	cmp	w10, w2
	cinc	w8, w8, eq
	subs	x9, x9, #1
	b.ne	Lsloop
Lsdone:
	mov	w0, w8
	ret
.subsections_via_symbols
```
