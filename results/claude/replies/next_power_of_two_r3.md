```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_next_power_of_two
	.p2align	2
_next_power_of_two:
	sub	w8, w0, #1
	clz	w8, w8
	neg	w8, w8
	mov	w9, #1
	lsl	w0, w9, w8
	ret
.subsections_via_symbols
```
