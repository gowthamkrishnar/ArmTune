```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_abs
	.p2align	2
_sum_abs:
	movi	v0.2d, #0
	movi	v1.2d, #0
	movi	v2.2d, #0
	movi	v3.2d, #0
	mov	w9, w1
	cmp	w9, #16
	b.lo	Lsmall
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
	sub	w9, w9, #16
	cmp	w9, #16
	b.hs	L16
Lsmall:
	cmp	w9, #4
	b.lo	Ltail
L4:
	ldr	q4, [x0], #16
	abs	v4.4s, v4.4s
	uadalp	v0.2d, v4.4s
	sub	w9, w9, #4
	cmp	w9, #4
	b.hs	L4
Ltail:
	add	v0.2d, v0.2d, v1.2d
	add	v2.2d, v2.2d, v3.2d
	add	v0.2d, v0.2d, v2.2d
	addp	d0, v0.2d
	fmov	x8, d0
	cbz	w9, Lret
L1:
	ldrsw	x10, [x0], #4
	cmp	x10, #0
	cneg	x10, x10, lt
	add	x8, x8, x10
	subs	w9, w9, #1
	b.ne	L1
Lret:
	mov	x0, x8
	ret
.subsections_via_symbols
```
