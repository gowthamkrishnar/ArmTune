```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sat_add
	.p2align	2
_sat_add:
	asr	w9, w0, #31
	adds	w8, w0, w1
	eor	w9, w9, #0x7fffffff
	csel	w0, w9, w8, vs
	ret
.subsections_via_symbols
```
