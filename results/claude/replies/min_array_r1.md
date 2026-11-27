```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_min_array
	.p2align	2
_min_array:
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
	smin	v0.4s, v0.4s, v4.4s
	smin	v1.4s, v1.4s, v5.4s
	smin	v2.4s, v2.4s, v6.4s
	smin	v3.4s, v3.4s, v7.4s
	b	Lloop
Ltail16:
	ldp	q4, q5, [x11]
	ldp	q6, q7, [x11, #32]
	smin	v0.4s, v0.4s, v4.4s
	smin	v1.4s, v1.4s, v5.4s
	smin	v2.4s, v2.4s, v6.4s
	smin	v3.4s, v3.4s, v7.4s
	smin	v0.4s, v0.4s, v1.4s
	smin	v2.4s, v2.4s, v3.4s
	smin	v0.4s, v0.4s, v2.4s
	sminv	s0, v0.4s
	fmov	w0, s0
	ret
Lmid:
	ldr	q0, [x0]
	ldur	q1, [x12, #-16]
	smin	v0.4s, v0.4s, v1.4s
	cmp	w9, #8
	b.lo	Lmidred
	ldr	q1, [x0, #16]
	ldur	q2, [x12, #-32]
	smin	v1.4s, v1.4s, v2.4s
	smin	v0.4s, v0.4s, v1.4s
Lmidred:
	sminv	s0, v0.4s
	fmov	w0, s0
	ret
Lsmall:
	cmp	w1, #1
	b.lt	Lempty
	mov	w9, w1
	lsr	w10, w9, #1
	sub	w11, w9, #1
	ldr	w8, [x0]
	ldr	w12, [x0, x10, lsl #2]
	ldr	w13, [x0, x11, lsl #2]
	cmp	w8, w12
	csel	w8, w8, w12, lt
	cmp	w8, w13
	csel	w0, w8, w13, lt
	ret
Lempty:
	mov	w0, #2147483647
	ret
.subsections_via_symbols
```
