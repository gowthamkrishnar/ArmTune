	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_next_power_of_two              ; -- Begin function next_power_of_two
	.p2align	2
_next_power_of_two:                     ; @next_power_of_two
	.cfi_startproc
; %bb.0:
	mov	w9, #1                          ; =0x1
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	mov	x8, x9
	lsl	w9, w9, #1
	cmp	w8, w0
	b.lo	LBB0_1
; %bb.2:
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
