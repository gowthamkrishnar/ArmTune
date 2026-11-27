	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sat_add                        ; -- Begin function sat_add
	.p2align	2
_sat_add:                               ; @sat_add
	.cfi_startproc
; %bb.0:
	adds	w8, w0, w1
	asr	w9, w8, #31
	eor	w9, w9, #0x80000000
	csel	w0, w9, w8, vs
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
