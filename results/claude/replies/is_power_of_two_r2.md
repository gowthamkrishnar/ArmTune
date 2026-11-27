```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_power_of_two
	.p2align	2
_is_power_of_two:
	sub	w8, w0, #1
	tst	w0, w8
	ccmp	w0, #0, #4, eq
	cset	w0, ne
	ret
.subsections_via_symbols
```
