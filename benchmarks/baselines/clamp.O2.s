	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_clamp                          ; -- Begin function clamp
	.p2align	2
_clamp:                                 ; @clamp
	.cfi_startproc
; %bb.0:
	cmp	w0, w2
	csel	w8, w0, w2, lt
	cmp	w0, w1
	csel	w0, w1, w8, lt
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
