```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_abs_diff
	.p2align	2
_abs_diff:
	subs	w8, w0, w1
	cneg	w0, w8, le
	ret
.subsections_via_symbols
```
