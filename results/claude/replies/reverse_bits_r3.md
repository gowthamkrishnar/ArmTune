```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_reverse_bits
	.p2align	2
_reverse_bits:
	rbit	w0, w0
	ret
.subsections_via_symbols
```
