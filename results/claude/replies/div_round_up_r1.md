```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_div_round_up
	.p2align	2
_div_round_up:
	sub	w8, w0, #1
	udiv	w8, w8, w1
	cmp	w0, #0
	csinc	w0, wzr, w8, eq
	ret
.subsections_via_symbols
```
