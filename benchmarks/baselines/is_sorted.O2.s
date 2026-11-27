	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_sorted                      ; -- Begin function is_sorted
	.p2align	2
_is_sorted:                             ; @is_sorted
	.cfi_startproc
; %bb.0:
	cmp	w1, #2
	b.lt	LBB0_4
; %bb.1:
	mov	w9, w1
	add	x8, x0, #4
	sub	x9, x9, #1
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	ldp	w10, w11, [x8, #-4]
	cmp	w10, w11
	b.gt	LBB0_5
; %bb.3:                                ;   in Loop: Header=BB0_2 Depth=1
	add	x8, x8, #4
	subs	x9, x9, #1
	b.ne	LBB0_2
LBB0_4:
	mov	w0, #1                          ; =0x1
	ret
LBB0_5:
	mov	w0, #0                          ; =0x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
