```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_char_class
	.p2align	2
_char_class:
	cmp	w0, #122
	b.hi	Lzero
	mov	x9, #9728
	movk	x9, #1, lsl #32
	lsr	x10, x9, x0
	and	w10, w10, #1
	cmp	w0, #32
	csel	w10, w10, wzr, ls
	lsl	w10, w10, #2
	sub	w8, w0, #97
	cmp	w8, #26
	mov	w11, #3
	csel	w10, w11, w10, lo
	sub	w8, w0, #65
	cmp	w8, #26
	mov	w11, #2
	csel	w10, w11, w10, lo
	sub	w8, w0, #48
	cmp	w8, #10
	csinc	w0, w10, wzr, hs
	ret
Lzero:
	mov	w0, #0
	ret
.subsections_via_symbols
```
