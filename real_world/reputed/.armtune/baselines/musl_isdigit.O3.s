	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_musl_isdigit                   ; -- Begin function musl_isdigit
	.p2align	2
_musl_isdigit:                          ; @musl_isdigit
	.cfi_startproc
; %bb.0:
	sub	w8, w0, #48
	cmp	w8, #10
	cset	w0, lo
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
