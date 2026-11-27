```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_avg_floor
	.p2align	2
_avg_floor:
	sxtw	x8, w0
	add	x8, x8, w1, sxtw
	asr	x0, x8, #1
	ret
.subsections_via_symbols
```
