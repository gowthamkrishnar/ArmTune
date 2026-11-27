	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_avg_floor                      ; -- Begin function avg_floor
	.p2align	2
_avg_floor:                             ; @avg_floor
	.cfi_startproc
; %bb.0:
                                        ; kill: def $w1 killed $w1 def $x1
	sxtw	x8, w1
	add	x8, x8, w0, sxtw
	mov	x9, #-9223372036854775807       ; =0x8000000000000001
	bics	xzr, x9, x8
	add	x9, x8, x8, lsr #63
	asr	x9, x9, #1
	mov	x10, #8589934591                ; =0x1ffffffff
	add	x8, x8, x10
	lsr	x8, x8, #1
	csel	x0, x9, x8, ne
                                        ; kill: def $w0 killed $w0 killed $x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
