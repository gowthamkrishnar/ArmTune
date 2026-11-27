	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_char_class                     ; -- Begin function char_class
	.p2align	2
_char_class:                            ; @char_class
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	ldr	w8, [sp, #8]
	subs	w8, w8, #48
	b.lt	LBB0_3
	b	LBB0_1
LBB0_1:
	ldr	w8, [sp, #8]
	subs	w8, w8, #57
	b.gt	LBB0_3
	b	LBB0_2
LBB0_2:
	mov	w8, #1                          ; =0x1
	str	w8, [sp, #12]
	b	LBB0_15
LBB0_3:
	ldr	w8, [sp, #8]
	subs	w8, w8, #65
	b.lt	LBB0_6
	b	LBB0_4
LBB0_4:
	ldr	w8, [sp, #8]
	subs	w8, w8, #90
	b.gt	LBB0_6
	b	LBB0_5
LBB0_5:
	mov	w8, #2                          ; =0x2
	str	w8, [sp, #12]
	b	LBB0_15
LBB0_6:
	ldr	w8, [sp, #8]
	subs	w8, w8, #97
	b.lt	LBB0_9
	b	LBB0_7
LBB0_7:
	ldr	w8, [sp, #8]
	subs	w8, w8, #122
	b.gt	LBB0_9
	b	LBB0_8
LBB0_8:
	mov	w8, #3                          ; =0x3
	str	w8, [sp, #12]
	b	LBB0_15
LBB0_9:
	ldr	w8, [sp, #8]
	subs	w8, w8, #32
	b.eq	LBB0_13
	b	LBB0_10
LBB0_10:
	ldr	w8, [sp, #8]
	subs	w8, w8, #9
	b.eq	LBB0_13
	b	LBB0_11
LBB0_11:
	ldr	w8, [sp, #8]
	subs	w8, w8, #10
	b.eq	LBB0_13
	b	LBB0_12
LBB0_12:
	ldr	w8, [sp, #8]
	subs	w8, w8, #13
	b.ne	LBB0_14
	b	LBB0_13
LBB0_13:
	mov	w8, #4                          ; =0x4
	str	w8, [sp, #12]
	b	LBB0_15
LBB0_14:
	str	wzr, [sp, #12]
	b	LBB0_15
LBB0_15:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
