	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bswap32                        ; -- Begin function bswap32
	.p2align	2
_bswap32:                               ; @bswap32
	.cfi_startproc
; %bb.0:
	rev	w0, w0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
