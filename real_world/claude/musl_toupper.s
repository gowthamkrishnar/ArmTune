.section	__TEXT,__text,regular,pure_instructions
	.globl	_musl_toupper
	.p2align	4
; for c in 'a'..'z', c & 0x5f == c - 32 (no constant to build)
_musl_toupper:
	sub	w8, w0, #97
	sub	w9, w0, #32
	cmp	w8, #26
	csel	w0, w9, w0, lo
	ret
