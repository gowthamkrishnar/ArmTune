```asm
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bucket
	.p2align	2
_bucket:
	cmp	w0, #10
	cset	w8, ge
	cmp	w0, #100
	cinc	w8, w8, ge
	cmp	w0, #1000
	cinc	w8, w8, ge
	cmp	w0, #0
	csinc	w0, wzr, w8, lt
	ret
.subsections_via_symbols
```
