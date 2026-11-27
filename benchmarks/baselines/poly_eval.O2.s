	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_poly_eval                      ; -- Begin function poly_eval
	.p2align	2
_poly_eval:                             ; @poly_eval
	.cfi_startproc
; %bb.0:
                                        ; kill: def $w0 killed $w0 def $x0
	sxtw	x8, w0
	add	x9, x8, w0, sxtw #1
	sub	x9, x9, #5
	mov	x10, #7                         ; =0x7
	madd	x0, x9, x8, x10
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
