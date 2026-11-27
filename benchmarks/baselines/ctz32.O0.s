	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_ctz32                          ; -- Begin function ctz32
	.p2align	2
_ctz32:                                 ; @ctz32
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	ldr	w8, [sp, #8]
	cbnz	w8, LBB0_2
	b	LBB0_1
LBB0_1:
	mov	w8, #32                         ; =0x20
	str	w8, [sp, #12]
	b	LBB0_6
LBB0_2:
	str	wzr, [sp, #4]
	b	LBB0_3
LBB0_3:                                 ; =>This Inner Loop Header: Depth=1
	ldr	w8, [sp, #8]
	tbnz	w8, #0, LBB0_5
	b	LBB0_4
LBB0_4:                                 ;   in Loop: Header=BB0_3 Depth=1
	ldr	w8, [sp, #8]
	lsr	w8, w8, #1
	str	w8, [sp, #8]
	ldr	w8, [sp, #4]
	add	w8, w8, #1
	str	w8, [sp, #4]
	b	LBB0_3
LBB0_5:
	ldr	w8, [sp, #4]
	str	w8, [sp, #12]
	b	LBB0_6
LBB0_6:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
