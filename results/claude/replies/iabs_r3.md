```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_iabs
	.p2align	2
_iabs:
	cmp	w0, #0
	cneg	w0, w0, mi
	ret
.subsections_via_symbols
```
