```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max3
	.p2align	2
_max3:
	cmp	w1, w0
	csel	w8, w1, w0, gt
	cmp	w2, w8
	csel	w0, w2, w8, gt
	ret
.subsections_via_symbols
```
