```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_collatz_steps
	.p2align	2
_collatz_steps:
	mov	w8, w0
	rbit	x9, x8
	clz	x9, x9
	lsr	x8, x8, x9
	mov	w0, w9
	cmp	x8, #1
	b.eq	Ldone
Lloop:
	add	x8, x8, x8, lsl #1
	add	x8, x8, #1
	rbit	x9, x8
	clz	x9, x9
	lsr	x8, x8, x9
	add	w0, w0, w9
	add	w0, w0, #1
	cmp	x8, #1
	b.ne	Lloop
Ldone:
	ret
.subsections_via_symbols
```
