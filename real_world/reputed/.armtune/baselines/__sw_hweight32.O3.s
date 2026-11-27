	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	___sw_hweight32                 ; -- Begin function __sw_hweight32
	.p2align	2
___sw_hweight32:                        ; @__sw_hweight32
	.cfi_startproc
; %bb.0:
	fmov	s0, w0
	cnt.8b	v0, v0
	addv.8b	b0, v0
	fmov	w0, s0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
