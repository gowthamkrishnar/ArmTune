	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sign                           ; -- Begin function sign
	.p2align	2
_sign:                                  ; @sign
	.cfi_startproc
; %bb.0:
	asr	w8, w0, #31
	cmp	w0, #1
	csinc	w0, w8, wzr, lt
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
