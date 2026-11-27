	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_musl_toupper                   ; -- Begin function musl_toupper
	.p2align	2
_musl_toupper:                          ; @musl_toupper
	.cfi_startproc
; %bb.0:
	sub	w8, w0, #97
	mov	w9, #95                         ; =0x5f
	and	w9, w0, w9
	cmp	w8, #26
	csel	w0, w9, w0, lo
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
