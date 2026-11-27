```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bucket
	.p2align	2
_bucket:
	cmp	w0, #100
	cset	w8, ge
	cmp	w0, #1000
	cset	w9, ge
	cmp	w0, #10
	cinc	w8, w8, ge
	cmp	w0, #0
	cinc	w9, w9, ge
	add	w0, w8, w9
	ret
.subsections_via_symbols
```
