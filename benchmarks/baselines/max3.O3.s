	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max3                           ; -- Begin function max3
	.p2align	2
_max3:                                  ; @max3
	.cfi_startproc
; %bb.0:
	cmp	w1, w0
	csel	w8, w1, w0, gt
	cmp	w2, w8
	csel	w0, w2, w8, gt
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
