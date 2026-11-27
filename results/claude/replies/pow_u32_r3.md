```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_pow_u32
	.p2align	2
_pow_u32:
	tbnz	w0, #0, Lodd
	rbit	w8, w0
	clz	w8, w8
	umull	x9, w8, w1
	cmp	x9, #32
	b.hs	Lzero
	b	Lgeneric
Lodd:
	and	w1, w1, #0x3fffffff
Lgeneric:
	mov	w8, w0
	mov	w0, #1
	cbz	w1, Lret
Lloop:
	tst	w1, #0x1
	csinc	w9, w8, wzr, ne
	mul	w0, w9, w0
	mul	w8, w8, w8
	cmp	w1, #1
	lsr	w1, w1, #1
	b.hi	Lloop
Lret:
	ret
Lzero:
	mov	w0, #0
	ret
.subsections_via_symbols
```
