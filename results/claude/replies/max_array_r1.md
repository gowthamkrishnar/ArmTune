```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max_array
	.p2align	2
_max_array:
	cmp	w1, #4
	b.lt	Lsmall
	mov	w9, w1
	add	x12, x0, x9, lsl #2
	cmp	w9, #16
	b.lo	Lmid
	ldp	q0, q1, [x0]
	ldp	q2, q3, [x0, #32]
	add	x10, x0, #64
	sub	x11, x12, #64
Lloop:
	cmp	x10, x11
	b.hs	Ltail16
	ldp	q4, q5, [x10]
	ldp	q6, q7, [x10, #32]
	add	x10, x10, #64
	smax	v0.4s, v0.4s, v4.4s
	smax	v1.4s, v1.4s, v5.4s
	smax	v2.4s, v2.4s, v6.4s
	smax	v3.4s, v3.4s, v7.4s
	b	Lloop
Ltail16:
	ldp	q4, q5, [x11]
	ldp	q6, q7, [x11, #32]
	smax	v0.4s, v0.4s, v4.4s
	smax	v1.4s, v1.4s, v5.4s
	smax	v2.4s, v2.4s, v6.4s
	smax	v3.4s, v3.4s, v7.4s
	smax	v0.4s, v0.4s, v1.4s
	smax	v2.4s, v2.4s, v3.4s
	smax	v0.4s, v0.4s, v2.4s
	smaxv	s0, v0.4s
	fmov	w0, s0
	ret
Lmid:
	ldr	q0, [x0]
	add	x10, x0, #16
	sub	x11, x12, #16
Lmidloop:
	cmp	x10, x11
	b.hs	Lmidtail
	ldr	q1, [x10], #16
	smax	v0.4s, v0.4s, v1.4s
	b	Lmidloop
Lmidtail:
	ldr	q1, [x11]
	smax	v0.4s, v0.4s, v1.4s
	smaxv	s0, v0.4s
	fmov	w0, s0
	ret
Lsmall:
	mov	w8, #-2147483648
	cmp	w1, #1
	b.lt	Lsdone
	mov	w9, w1
Lsloop:
	ldr	w10, [x0], #4
	cmp	w10, w8
	csel	w8, w10, w8, gt
	subs	x9, x9, #1
	b.ne	Lsloop
Lsdone:
	mov	w0, w8
	ret
.subsections_via_symbols
```
