```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_digits
	.p2align	2
_sum_digits:
	mov	w8, w0
	adr	x9, Ltab
	ldp	x10, x11, [x9]
	ldp	x12, x13, [x9, #16]
	ldp	x14, x15, [x9, #32]
	ldp	x16, x17, [x9, #48]
	ldr	x1, [x9, #64]
	umulh	x10, x8, x10
	umulh	x11, x8, x11
	umulh	x12, x8, x12
	umulh	x13, x8, x13
	umulh	x14, x8, x14
	umulh	x15, x8, x15
	umulh	x16, x8, x16
	umulh	x17, x8, x17
	umulh	x1, x8, x1
	add	x10, x10, x11
	add	x12, x12, x13
	add	x14, x14, x15
	add	x16, x16, x17
	add	x10, x10, x12
	add	x14, x14, x16
	add	x10, x10, x1
	add	x10, x10, x14
	sub	x8, x8, x10, lsl #3
	sub	x0, x8, x10
	ret
	.p2align	3
Ltab:
	.quad	1844674407370955162
	.quad	184467440737095517
	.quad	18446744073709552
	.quad	1844674407370956
	.quad	184467440737096
	.quad	18446744073710
	.quad	1844674407371
	.quad	184467440738
	.quad	18446744074
.subsections_via_symbols
```
