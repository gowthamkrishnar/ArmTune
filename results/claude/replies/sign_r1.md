```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sign
	.p2align	2
_sign:
	asr	w8, w0, #31
	cmp	w0, #1
	csinc	w0, w8, wzr, lt
	ret
.subsections_via_symbols
```
