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
	and	x1, x7, #3
	lsr	x9, x7, #2
	cbz	x9, Ltail
Lblock:
	ldpsw	x11, x12, [x0]
	ldpsw	x13, x14, [x0, #8]
	add	x0, x0, #16
	add	x15, x11, x12
	add	x16, x15, x13
	add	x17, x16, x14
	cmp	x11, x15
	csel	x2, x11, x15, gt
	cmp	x2, x16
	csel	x2, x2, x16, gt
	cmp	x2, x17
	csel	x2, x2, x17, gt
	bic	x3, x11, x11, asr #63
	add	x5, x3, x12
	bic	x5, x5, x5, asr #63
	cmp	x3, x5
	csel	x4, x3, x5, gt
	add	x6, x5, x13
	bic	x6, x6, x6, asr #63
	cmp	x4, x6
	csel	x4, x4, x6, gt
	add	x7, x6, x14
	bic	x7, x7, x7, asr #63
	cmp	x4, x7
	csel	x4, x4, x7, gt
	add	x5, x10, x2
	cmp	x5, x4
	csel	x5, x5, x4, gt
	cmp	x5, x8
	csel	x8, x5, x8, gt
	add	x6, x10, x17
	cmp	x6, x7
	csel	x10, x6, x7, gt
	subs	x9, x9, #1
	b.ne	Lblock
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
