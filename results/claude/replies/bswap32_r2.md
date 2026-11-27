```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bswap32
	.p2align	2
_bswap32:
	rev	w0, w0
	ret
.subsections_via_symbols
```
