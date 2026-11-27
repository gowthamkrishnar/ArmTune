```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_ctz32
	.p2align	2
_ctz32:
	rbit	w0, w0
	clz	w0, w0
	ret
.subsections_via_symbols
```
