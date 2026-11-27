```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_mul_hi_u32
	.p2align	2
_mul_hi_u32:
	umull	x8, w1, w0
	lsr	x0, x8, #32
	ret
.subsections_via_symbols
```
