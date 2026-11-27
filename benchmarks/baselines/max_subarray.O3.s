	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_max_subarray                   ; -- Begin function max_subarray
	.p2align	2
_max_subarray:                          ; @max_subarray
	.cfi_startproc
; %bb.0:
	cmp	w1, #1
	b.lt	LBB0_4
; %bb.1:
	mov	x10, #0                         ; =0x0
	mov	x8, #0                          ; =0x0
	mov	w9, w1
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	ldrsw	x11, [x0], #4
	add	x10, x10, x11
	cmp	x10, x8
	bic	x10, x10, x10, asr #63
	csel	x8, x10, x8, gt
	subs	x9, x9, #1
	b.ne	LBB0_2
; %bb.3:
	mov	x0, x8
	ret
LBB0_4:
	mov	x8, #0                          ; =0x0
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
