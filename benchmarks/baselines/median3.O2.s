	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_median3                        ; -- Begin function median3
	.p2align	2
_median3:                               ; @median3
	.cfi_startproc
; %bb.0:
	cmp	w0, w1
	csel	w8, w0, w1, lt
	csel	w9, w0, w1, gt
	cmp	w9, w2
	csel	w9, w9, w2, lt
	cmp	w8, w2
	csel	w0, w8, w9, gt
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
