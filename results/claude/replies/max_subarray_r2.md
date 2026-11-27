```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max_subarray
	.p2align	2
_max_subarray:
	mov	x8, #0
	cmp	w1, #1
	b.lt	Ldone
	mov	x10, #0
	mov	w7, w1
	and	x1, x7, #7
	lsr	x9, x7, #3
	cbz	x9, Lb4
Lblock8:
	ldpsw	x11, x12, [x0, #0]
	mov	x15, x11
	mov	x2, x11
	bic	x3, x11, x11, asr #63
	mov	x4, x3
	add	x15, x15, x12
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x12
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	ldpsw	x11, x12, [x0, #8]
	add	x15, x15, x11
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x11
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	add	x15, x15, x12
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x12
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	ldpsw	x11, x12, [x0, #16]
	add	x15, x15, x11
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x11
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	add	x15, x15, x12
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x12
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	ldpsw	x11, x12, [x0, #24]
	add	x15, x15, x11
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x11
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	add	x15, x15, x12
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x12
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	add	x0, x0, #32
	add	x5, x10, x2
	cmp	x5, x4
	csel	x5, x5, x4, gt
	cmp	x5, x8
	csel	x8, x5, x8, gt
	add	x6, x10, x15
	cmp	x6, x3
	csel	x10, x6, x3, gt
	subs	x9, x9, #1
	b.ne	Lblock8
Lb4:
	tbz	x1, #2, Ltail
	ldpsw	x11, x12, [x0, #0]
	mov	x15, x11
	mov	x2, x11
	bic	x3, x11, x11, asr #63
	mov	x4, x3
	add	x15, x15, x12
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x12
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	ldpsw	x11, x12, [x0, #8]
	add	x15, x15, x11
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x11
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	add	x15, x15, x12
	cmp	x2, x15
	csel	x2, x2, x15, gt
	add	x3, x3, x12
	bic	x3, x3, x3, asr #63
	cmp	x4, x3
	csel	x4, x4, x3, gt
	add	x0, x0, #16
	add	x5, x10, x2
	cmp	x5, x4
	csel	x5, x5, x4, gt
	cmp	x5, x8
	csel	x8, x5, x8, gt
	add	x6, x10, x15
	cmp	x6, x3
	csel	x10, x6, x3, gt
	and	x1, x1, #3
Ltail:
	cbz	x1, Ldone
Ltloop:
	ldrsw	x11, [x0], #4
	add	x10, x10, x11
	bic	x10, x10, x10, asr #63
	cmp	x10, x8
	csel	x8, x10, x8, gt
	subs	x1, x1, #1
	b.ne	Ltloop
Ldone:
	mov	x0, x8
	ret
.subsections_via_symbols
```
