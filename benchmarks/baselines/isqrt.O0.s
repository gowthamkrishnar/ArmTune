	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_isqrt                          ; -- Begin function isqrt
	.p2align	2
_isqrt:                                 ; @isqrt
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	wzr, [sp, #8]
	mov	w8, #1073741824                 ; =0x40000000
	str	w8, [sp, #4]
	b	LBB0_1
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	ldr	w8, [sp, #4]
	ldr	w9, [sp, #12]
	subs	w8, w8, w9
	b.ls	LBB0_3
	b	LBB0_2
LBB0_2:                                 ;   in Loop: Header=BB0_1 Depth=1
	ldr	w8, [sp, #4]
	lsr	w8, w8, #2
	str	w8, [sp, #4]
	b	LBB0_1
LBB0_3:
	b	LBB0_4
LBB0_4:                                 ; =>This Inner Loop Header: Depth=1
	ldr	w8, [sp, #4]
	cbz	w8, LBB0_9
	b	LBB0_5
LBB0_5:                                 ;   in Loop: Header=BB0_4 Depth=1
	ldr	w8, [sp, #12]
	ldr	w9, [sp, #8]
	ldr	w10, [sp, #4]
	add	w9, w9, w10
	subs	w8, w8, w9
	b.lo	LBB0_7
	b	LBB0_6
LBB0_6:                                 ;   in Loop: Header=BB0_4 Depth=1
	ldr	w8, [sp, #8]
	ldr	w9, [sp, #4]
	add	w9, w8, w9
	ldr	w8, [sp, #12]
	subs	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w9, [sp, #8]
	ldr	w8, [sp, #4]
	add	w8, w8, w9, lsr #1
	str	w8, [sp, #8]
	b	LBB0_8
LBB0_7:                                 ;   in Loop: Header=BB0_4 Depth=1
	ldr	w8, [sp, #8]
	lsr	w8, w8, #1
	str	w8, [sp, #8]
	b	LBB0_8
LBB0_8:                                 ;   in Loop: Header=BB0_4 Depth=1
	ldr	w8, [sp, #4]
	lsr	w8, w8, #2
	str	w8, [sp, #4]
	b	LBB0_4
LBB0_9:
	ldr	w0, [sp, #8]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
