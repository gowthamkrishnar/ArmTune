```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_fib_mod
	.p2align	2
_fib_mod:
	cbz	w0, Lzero
	clz	w9, w0
	mov	w10, #31
	sub	w9, w10, w9
	mov	w8, #0
	mov	w11, #1
Lloop:
	lsl	w12, w11, #1
	sub	w12, w12, w8
	mul	w12, w12, w8
	mul	w13, w8, w8
	madd	w13, w11, w11, w13
	lsr	w14, w0, w9
	tst	w14, #1
	add	w15, w12, w13
	csel	w8, w13, w12, ne
	csel	w11, w15, w13, ne
	subs	w9, w9, #1
	b.pl	Lloop
	mov	w0, w8
	ret
Lzero:
	mov	w0, #0
	ret
.subsections_via_symbols
```
