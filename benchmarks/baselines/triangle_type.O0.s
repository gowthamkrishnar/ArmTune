	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_triangle_type                  ; -- Begin function triangle_type
	.p2align	2
_triangle_type:                         ; @triangle_type
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	str	w1, [sp, #4]
	str	w2, [sp]
	ldr	w8, [sp, #8]
	subs	w8, w8, #0
	b.le	LBB0_3
	b	LBB0_1
LBB0_1:
	ldr	w8, [sp, #4]
	subs	w8, w8, #0
	b.le	LBB0_3
	b	LBB0_2
LBB0_2:
	ldr	w8, [sp]
	subs	w8, w8, #0
	b.gt	LBB0_4
	b	LBB0_3
LBB0_3:
	str	wzr, [sp, #12]
	b	LBB0_16
LBB0_4:
	ldrsw	x8, [sp, #8]
	ldrsw	x9, [sp, #4]
	add	x8, x8, x9
	ldrsw	x9, [sp]
	subs	x8, x8, x9
	b.le	LBB0_7
	b	LBB0_5
LBB0_5:
	ldrsw	x8, [sp, #8]
	ldrsw	x9, [sp]
	add	x8, x8, x9
	ldrsw	x9, [sp, #4]
	subs	x8, x8, x9
	b.le	LBB0_7
	b	LBB0_6
LBB0_6:
	ldrsw	x8, [sp, #4]
	ldrsw	x9, [sp]
	add	x8, x8, x9
	ldrsw	x9, [sp, #8]
	subs	x8, x8, x9
	b.gt	LBB0_8
	b	LBB0_7
LBB0_7:
	str	wzr, [sp, #12]
	b	LBB0_16
LBB0_8:
	ldr	w8, [sp, #8]
	ldr	w9, [sp, #4]
	subs	w8, w8, w9
	b.ne	LBB0_11
	b	LBB0_9
LBB0_9:
	ldr	w8, [sp, #4]
	ldr	w9, [sp]
	subs	w8, w8, w9
	b.ne	LBB0_11
	b	LBB0_10
LBB0_10:
	mov	w8, #1                          ; =0x1
	str	w8, [sp, #12]
	b	LBB0_16
LBB0_11:
	ldr	w8, [sp, #8]
	ldr	w9, [sp, #4]
	subs	w8, w8, w9
	b.eq	LBB0_14
	b	LBB0_12
LBB0_12:
	ldr	w8, [sp, #4]
	ldr	w9, [sp]
	subs	w8, w8, w9
	b.eq	LBB0_14
	b	LBB0_13
LBB0_13:
	ldr	w8, [sp, #8]
	ldr	w9, [sp]
	subs	w8, w8, w9
	b.ne	LBB0_15
	b	LBB0_14
LBB0_14:
	mov	w8, #2                          ; =0x2
	str	w8, [sp, #12]
	b	LBB0_16
LBB0_15:
	mov	w8, #3                          ; =0x3
	str	w8, [sp, #12]
	b	LBB0_16
LBB0_16:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
