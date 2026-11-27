```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_fib_mod
	.p2align	2
_fib_mod:
	cbz	w0, Lzero
	clz	w9, w0
	mov	w10, #30
	subs	w9, w10, w9
	mov	w8, #1
	mov	w11, #1
	b.mi	Ldone
Lloop:
	sub	w12, w8, w11, lsl #1
	mneg	w12, w12, w8
	mul	w13, w8, w8
	mul	w14, w11, w11
	add	w13, w13, w14
	lsr	w15, w0, w9
	tst	w15, #1
	add	w14, w12, w13
	csel	w8, w13, w12, ne
	csel	w11, w14, w13, ne
	subs	w9, w9, #1
	b.pl	Lloop
Ldone:
	mov	w0, w8
	ret
Lzero:
	mov	w0, #0
	ret
.subsections_via_symbols
```
