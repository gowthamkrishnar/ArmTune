	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_power_of_two                ; -- Begin function is_power_of_two
	.p2align	2
_is_power_of_two:                       ; @is_power_of_two
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_3
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	mov	x8, x0
	lsr	w0, w0, #1
	tbz	w8, #0, LBB0_1
; %bb.2:
	cmp	w8, #1
	cset	w0, eq
LBB0_3:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
