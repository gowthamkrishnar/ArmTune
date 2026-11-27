	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_iabs                           ; -- Begin function iabs
	.p2align	2
_iabs:                                  ; @iabs
	.cfi_startproc
; %bb.0:
	cmp	w0, #0
	cneg	w0, w0, mi
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
