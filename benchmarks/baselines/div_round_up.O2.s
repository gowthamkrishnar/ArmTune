	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_div_round_up                   ; -- Begin function div_round_up
	.p2align	2
_div_round_up:                          ; @div_round_up
	.cfi_startproc
; %bb.0:
	udiv	w8, w0, w1
	msub	w9, w8, w1, w0
	cmp	w9, #0
	cinc	w0, w8, ne
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
