	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_mul_hi_u32                     ; -- Begin function mul_hi_u32
	.p2align	2
_mul_hi_u32:                            ; @mul_hi_u32
	.cfi_startproc
; %bb.0:
	umull	x8, w1, w0
	lsr	x0, x8, #32
                                        ; kill: def $w0 killed $w0 killed $x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
