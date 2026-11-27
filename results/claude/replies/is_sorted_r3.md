```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_sorted
	.p2align	2
_is_sorted:
	cmp	w1, #5
	b.lt	Lsmall
	mov	w9, w1
	sub	x9, x9, #1
	mov	x8, x0
Lvec16:
	cmp	x9, #16
	b.lo	Lvec8
	ldp	q0, q2, [x8]
	ldp	q4, q6, [x8, #32]
	ldur	q1, [x8, #4]
	ldur	q3, [x8, #20]
	ldur	q5, [x8, #36]
	ldur	q7, [x8, #52]
	cmgt	v0.4s, v0.4s, v1.4s
	cmgt	v2.4s, v2.4s, v3.4s
	cmgt	v4.4s, v4.4s, v5.4s
	cmgt	v6.4s, v6.4s, v7.4s
	orr	v0.16b, v0.16b, v2.16b
	orr	v4.16b, v4.16b, v6.16b
	orr	v0.16b, v0.16b, v4.16b
	shrn	v0.4h, v0.4s, #16
	fmov	x10, d0
	cbnz	x10, Lno
	add	x8, x8, #64
	sub	x9, x9, #16
	b	Lvec16
Lvec8:
	cmp	x9, #8
	b.lo	Lvec
	ldp	q0, q2, [x8]
	ldur	q1, [x8, #4]
	ldur	q3, [x8, #20]
	cmgt	v0.4s, v0.4s, v1.4s
	cmgt	v2.4s, v2.4s, v3.4s
	orr	v0.16b, v0.16b, v2.16b
	shrn	v0.4h, v0.4s, #16
	fmov	x10, d0
	cbnz	x10, Lno
	add	x8, x8, #32
	sub	x9, x9, #8
	b	Lvec8
Lvec:
	cmp	x9, #4
	b.lo	Lvtail
	ldr	q0, [x8]
	ldr	q1, [x8, #4]
	cmgt	v0.4s, v0.4s, v1.4s
	shrn	v0.4h, v0.4s, #16
	fmov	x10, d0
	cbnz	x10, Lno
	add	x8, x8, #16
	sub	x9, x9, #4
	b	Lvec
Lvtail:
	cbz	x9, Lyes
	mov	w9, w1
	add	x8, x0, x9, lsl #2
	ldur	q0, [x8, #-20]
	ldur	q1, [x8, #-16]
	cmgt	v0.4s, v0.4s, v1.4s
	shrn	v0.4h, v0.4s, #16
	fmov	x10, d0
	cbnz	x10, Lno
Lyes:
	mov	w0, #1
	ret
Lsmall:
	cmp	w1, #2
	b.lt	Lyes
	mov	w9, w1
	sub	x9, x9, #1
	mov	x8, x0
Lsloop:
	ldp	w10, w11, [x8]
	cmp	w10, w11
	b.gt	Lno
	add	x8, x8, #4
	subs	x9, x9, #1
	b.ne	Lsloop
	b	Lyes
Lno:
	mov	w0, #0
	ret
.subsections_via_symbols
```
