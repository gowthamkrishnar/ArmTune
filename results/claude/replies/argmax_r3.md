```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_argmax
	.p2align	2
_argmax:
	cmp	w1, #1
	b.lt	Lempty
	mov	w9, w1
	cmp	w9, #16
	b.lo	Lsmall
	ld1	{v0.4s, v1.4s, v2.4s, v3.4s}, [x0]
	mov	v17.16b, v0.16b
	mov	v18.16b, v1.16b
	mov	v19.16b, v2.16b
	mov	v20.16b, v3.16b
	mov	x10, #16
Lvmax32:
	add	x11, x10, #32
	cmp	x11, x9
	b.hi	Lvmax
	add	x12, x0, x10, lsl #2
	ld1	{v4.4s, v5.4s, v6.4s, v7.4s}, [x12], #64
	ld1	{v21.4s, v22.4s, v23.4s, v24.4s}, [x12]
	smax	v0.4s, v0.4s, v4.4s
	smax	v1.4s, v1.4s, v5.4s
	smax	v2.4s, v2.4s, v6.4s
	smax	v3.4s, v3.4s, v7.4s
	smax	v17.4s, v17.4s, v21.4s
	smax	v18.4s, v18.4s, v22.4s
	smax	v19.4s, v19.4s, v23.4s
	smax	v20.4s, v20.4s, v24.4s
	mov	x10, x11
	b	Lvmax32
Lvmax:
	add	x11, x10, #16
	cmp	x11, x9
	b.hi	Lvmaxtail
	add	x12, x0, x10, lsl #2
	ld1	{v4.4s, v5.4s, v6.4s, v7.4s}, [x12]
	smax	v0.4s, v0.4s, v4.4s
	smax	v1.4s, v1.4s, v5.4s
	smax	v2.4s, v2.4s, v6.4s
	smax	v3.4s, v3.4s, v7.4s
	mov	x10, x11
Lvmaxtail:
	sub	x12, x9, #16
	add	x12, x0, x12, lsl #2
	ld1	{v4.4s, v5.4s, v6.4s, v7.4s}, [x12]
	smax	v0.4s, v0.4s, v4.4s
	smax	v1.4s, v1.4s, v5.4s
	smax	v2.4s, v2.4s, v6.4s
	smax	v3.4s, v3.4s, v7.4s
	smax	v0.4s, v0.4s, v17.4s
	smax	v1.4s, v1.4s, v18.4s
	smax	v2.4s, v2.4s, v19.4s
	smax	v3.4s, v3.4s, v20.4s
	smax	v0.4s, v0.4s, v1.4s
	smax	v2.4s, v2.4s, v3.4s
	smax	v0.4s, v0.4s, v2.4s
	smaxv	s0, v0.4s
	fmov	w12, s0
	dup	v16.4s, w12
	mov	x10, #0
Lvfind:
	add	x11, x10, #16
	cmp	x11, x9
	b.hi	Lfind
	add	x13, x0, x10, lsl #2
	ld1	{v4.4s, v5.4s, v6.4s, v7.4s}, [x13]
	cmeq	v4.4s, v4.4s, v16.4s
	cmeq	v5.4s, v5.4s, v16.4s
	cmeq	v6.4s, v6.4s, v16.4s
	cmeq	v7.4s, v7.4s, v16.4s
	orr	v4.16b, v4.16b, v5.16b
	orr	v6.16b, v6.16b, v7.16b
	orr	v4.16b, v4.16b, v6.16b
	shrn	v4.4h, v4.4s, #16
	fmov	x13, d4
	cbnz	x13, Lfind
	mov	x10, x11
	b	Lvfind
Lsmall:
	ldr	w12, [x0]
	mov	x10, #1
Lsmax:
	cmp	x10, x9
	b.hs	Lsmalldone
	ldr	w13, [x0, x10, lsl #2]
	cmp	w13, w12
	csel	w12, w13, w12, gt
	add	x10, x10, #1
	b	Lsmax
Lsmalldone:
	mov	x10, #0
Lfind:
	ldr	w13, [x0, x10, lsl #2]
	cmp	w13, w12
	b.eq	Ldone
	add	x10, x10, #1
	b	Lfind
Ldone:
	mov	w0, w10
	ret
Lempty:
	mov	w0, #-1
	ret
.subsections_via_symbols
```
