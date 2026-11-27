	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_div_round_up                   ; -- Begin function div_round_up
	.p2align	2
_div_round_up:                          ; @div_round_up
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	w1, [sp, #8]
	ldr	w8, [sp, #12]
	ldr	w9, [sp, #8]
	udiv	w8, w8, w9
	ldr	w9, [sp, #12]
	ldr	w11, [sp, #8]
	udiv	w10, w9, w11
	mul	w10, w10, w11
	subs	w9, w9, w10
	subs	w9, w9, #0
	cinc	w0, w8, ne
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
