```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_reverse_digits
	.p2align	2
_reverse_digits:
	mov	w8, w0
	adr	x9, Ltab
	clz	w6, w0
	mov	w7, #32
	sub	w6, w7, w6
	mov	w7, #1233
	mul	w6, w6, w7
	lsr	w6, w6, #12
	adr	x7, Lpow32
	ldr	w7, [x7, x6, lsl #2]
	cmp	w8, w7
	cinc	x6, x6, hs
	adr	x7, Linv
	ldr	x7, [x7, x6, lsl #3]
	ldp	x10, x11, [x9]
	ldp	x12, x13, [x9, #16]
	ldp	x14, x15, [x9, #32]
	ldp	x16, x17, [x9, #48]
	ldr	x1, [x9, #64]
	ldp	x2, x3, [x9, #72]
	ldp	x4, x5, [x9, #88]
	umulh	x10, x8, x10
	umulh	x11, x8, x11
	umulh	x12, x8, x12
	umulh	x13, x8, x13
	umulh	x14, x8, x14
	umulh	x15, x8, x15
	umulh	x16, x8, x16
	umulh	x17, x8, x17
	umulh	x1, x8, x1
	mul	x2, x10, x2
	madd	x2, x11, x3, x2
	madd	x2, x12, x4, x2
	ldp	x3, x4, [x9, #104]
	mul	x5, x13, x5
	madd	x5, x14, x3, x5
	madd	x5, x15, x4, x5
	mov	x3, #100
	mov	x4, #10
	mul	x3, x16, x3
	madd	x3, x17, x4, x3
	add	x3, x3, x1
	add	x2, x2, x5
	add	x2, x2, x3
	mov	w4, #0xca00
	movk	w4, #0x3b9a, lsl #16
	mul	x4, x8, x4
	mov	x5, #99
	msub	x4, x2, x5, x4
	mov	w9, #10
	sub	w6, w9, w6
	lsr	x4, x4, x6
	mul	x0, x4, x7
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
	.quad	100000000
	.quad	10000000
	.quad	1000000
	.quad	100000
	.quad	10000
	.quad	1000
Lpow32:
	.long	1
	.long	10
	.long	100
	.long	1000
	.long	10000
	.long	100000
	.long	1000000
	.long	10000000
	.long	100000000
	.long	1000000000
	.p2align	3
Linv:
	.quad	5739826786856214345
	.quad	10252389860571520109
	.quad	14368461155438497313
	.quad	16502073556063831717
	.quad	8723391485480952121
	.quad	6723469279985657373
	.quad	15170602326218735249
	.quad	2066035336255469781
	.quad	10330176681277348905
	.quad	14757395258967641293
	.quad	1
.subsections_via_symbols
```
