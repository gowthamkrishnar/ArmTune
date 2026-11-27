```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_poly_eval
	.p2align	2
_poly_eval:
	add	w9, w0, w0, lsl #1
	mov	x10, #7
	sub	w9, w9, #5
	smaddl	x0, w9, w0, x10
	ret
.subsections_via_symbols
```
