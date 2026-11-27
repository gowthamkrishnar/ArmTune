```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_char_class
	.p2align	2
_char_class:
	mov	x9, #9728
	movk	x9, #1, lsl #32
	lsr	x10, x9, x0
	cmp	w0, #32
	ubfiz	w10, w10, #2, #1
	csel	w10, w10, wzr, ls
	sub	w8, w0, #97
	cmp	w8, #26
	mov	w11, #3
	csel	w11, w11, wzr, lo
	sub	w14, w0, #65
	cmp	w14, #26
	mov	w12, #2
	csel	w12, w12, wzr, lo
	sub	w15, w0, #48
	cmp	w15, #10
	cset	w13, lo
	orr	w10, w10, w11
	orr	w12, w12, w13
	orr	w0, w10, w12
	ret
.subsections_via_symbols
```
