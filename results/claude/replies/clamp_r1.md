```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_clamp
	.p2align	2
_clamp:
	cmp	w0, w2
	csel	w8, w0, w2, lt
	cmp	w0, w1
	csel	w0, w1, w8, lt
	ret
.subsections_via_symbols
```
