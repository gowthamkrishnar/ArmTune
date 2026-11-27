```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_isqrt
	.p2align	2
_isqrt:
	ucvtf	d0, w0
	fsqrt	d0, d0
	fcvtzu	w0, d0
	ret
.subsections_via_symbols
```
