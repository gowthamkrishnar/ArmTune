```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_count_digits
	.p2align	2
_count_digits:
	orr	w13, w0, #1
	clz	w8, w13
	mov	w9, #32
	sub	w8, w9, w8
	mov	w10, #1233
	mul	w8, w8, w10
	lsr	w8, w8, #12
	adr	x11, Lpow10
	ldr	w12, [x11, w8, uxtw #2]
	cmp	w13, w12
	cinc	w0, w8, hs
	ret
	.p2align	2
Lpow10:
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
.subsections_via_symbols
```
