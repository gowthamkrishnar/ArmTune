	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_abs_diff                       ; -- Begin function abs_diff
	.p2align	2
_abs_diff:                              ; @abs_diff
	.cfi_startproc
; %bb.0:
	sub	w8, w1, w0
	subs	w9, w0, w1
	csel	w0, w9, w8, gt
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
