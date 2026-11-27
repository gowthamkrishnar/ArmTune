	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_argmax                         ; -- Begin function argmax
	.p2align	2
_argmax:                                ; @argmax
	.cfi_startproc
; %bb.0:
	cmp	w1, #1
	b.lt	LBB0_6
; %bb.1:
	mov	x9, #0                          ; =0x0
	mov	w10, w1
	mov	w8, #-1                         ; =0xffffffff
	b	LBB0_4
LBB0_2:                                 ;   in Loop: Header=BB0_4 Depth=1
	mov	w8, w9
LBB0_3:                                 ;   in Loop: Header=BB0_4 Depth=1
	add	x9, x9, #1
	cmp	x10, x9
	b.eq	LBB0_7
LBB0_4:                                 ; =>This Inner Loop Header: Depth=1
	tbnz	w8, #31, LBB0_2
; %bb.5:                                ;   in Loop: Header=BB0_4 Depth=1
	ldr	w11, [x0, x9, lsl #2]
	ldr	w12, [x0, x8, lsl #2]
	cmp	w11, w12
	b.gt	LBB0_2
	b	LBB0_3
LBB0_6:
	mov	w8, #-1                         ; =0xffffffff
LBB0_7:
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
