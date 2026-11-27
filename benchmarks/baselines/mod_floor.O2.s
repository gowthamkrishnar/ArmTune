	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_mod_floor                      ; -- Begin function mod_floor
	.p2align	2
_mod_floor:                             ; @mod_floor
	.cfi_startproc
; %bb.0:
	sdiv	w8, w0, w1
	msub	w8, w8, w1, w0
	and	w9, w1, w8, asr #31
	add	w0, w9, w8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
