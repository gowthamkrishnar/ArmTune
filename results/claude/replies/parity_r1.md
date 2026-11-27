```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_parity
	.p2align	2
_parity:
	eor	w8, w0, w0, lsr #16
	eor	w8, w8, w8, lsr #8
	eor	w8, w8, w8, lsr #4
	eor	w8, w8, w8, lsr #2
	eor	w8, w8, w8, lsr #1
	and	w0, w8, #1
	ret
.subsections_via_symbols
```
