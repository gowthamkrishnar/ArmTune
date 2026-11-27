	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_reverse_bits                   ; -- Begin function reverse_bits
	.p2align	2
_reverse_bits:                          ; @reverse_bits
	.cfi_startproc
; %bb.0:
	rbit	w0, w0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
