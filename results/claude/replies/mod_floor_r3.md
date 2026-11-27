```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_mod_floor
	.p2align	2
_mod_floor:
	sdiv	w8, w0, w1
	msub	w8, w8, w1, w0
	and	w9, w1, w8, asr #31
	add	w0, w9, w8
	ret
.subsections_via_symbols
```
