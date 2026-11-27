```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_gcd
	.p2align	2
_gcd:
	cbz	w0, Lretb
	cbz	w1, Lreta
	orr	w8, w0, w1
	rbit	w8, w8
	clz	w8, w8
	rbit	w9, w0
	clz	w9, w9
	lsr	w0, w0, w9
	rbit	w9, w1
	clz	w9, w9
	lsr	w1, w1, w9
Lloop:
	subs	w10, w1, w0
	b.eq	Ldone
	rbit	w11, w10
	clz	w11, w11
	csel	w0, w1, w0, lo
	cneg	w1, w10, lo
	lsr	w1, w1, w11
	b	Lloop
Ldone:
	lsl	w0, w0, w8
	ret
Lretb:
	mov	w0, w1
Lreta:
	ret
.subsections_via_symbols
```
