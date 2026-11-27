```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_leap_year
	.p2align	2
_is_leap_year:
	mov	w8, #23593
	movk	w8, #49807, lsl #16
	mov	w9, #47184
	movk	w9, #1310, lsl #16
	madd	w8, w0, w8, w9
	mov	w10, #28832
	movk	w10, #2621, lsl #16
	cmp	w8, w10
	mov	w11, #3
	mov	w12, #15
	csel	w11, w12, w11, ls
	tst	w0, w11
	cset	w0, eq
	ret
.subsections_via_symbols
```
