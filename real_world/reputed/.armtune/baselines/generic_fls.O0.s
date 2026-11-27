	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic_fls                    ; -- Begin function generic_fls
	.p2align	2
_generic_fls:                           ; @generic_fls
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	mov	w8, #32                         ; =0x20
	str	w8, [sp, #4]
	ldr	w8, [sp, #8]
	cbnz	w8, LBB0_2
	b	LBB0_1
LBB0_1:
	str	wzr, [sp, #12]
	b	LBB0_13
LBB0_2:
	ldr	w8, [sp, #8]
	and	w8, w8, #0xffff0000
	cbnz	w8, LBB0_4
	b	LBB0_3
LBB0_3:
	ldr	w8, [sp, #8]
	lsl	w8, w8, #16
	str	w8, [sp, #8]
	ldr	w8, [sp, #4]
	subs	w8, w8, #16
	str	w8, [sp, #4]
	b	LBB0_4
LBB0_4:
	ldr	w8, [sp, #8]
	and	w8, w8, #0xff000000
	cbnz	w8, LBB0_6
	b	LBB0_5
LBB0_5:
	ldr	w8, [sp, #8]
	lsl	w8, w8, #8
	str	w8, [sp, #8]
	ldr	w8, [sp, #4]
	subs	w8, w8, #8
	str	w8, [sp, #4]
	b	LBB0_6
LBB0_6:
	ldr	w8, [sp, #8]
	and	w8, w8, #0xf0000000
	cbnz	w8, LBB0_8
	b	LBB0_7
LBB0_7:
	ldr	w8, [sp, #8]
	lsl	w8, w8, #4
	str	w8, [sp, #8]
	ldr	w8, [sp, #4]
	subs	w8, w8, #4
	str	w8, [sp, #4]
	b	LBB0_8
LBB0_8:
	ldr	w8, [sp, #8]
	and	w8, w8, #0xc0000000
	cbnz	w8, LBB0_10
	b	LBB0_9
LBB0_9:
	ldr	w8, [sp, #8]
	lsl	w8, w8, #2
	str	w8, [sp, #8]
	ldr	w8, [sp, #4]
	subs	w8, w8, #2
	str	w8, [sp, #4]
	b	LBB0_10
LBB0_10:
	ldr	w8, [sp, #8]
	tbnz	w8, #31, LBB0_12
	b	LBB0_11
LBB0_11:
	ldr	w8, [sp, #8]
	lsl	w8, w8, #1
	str	w8, [sp, #8]
	ldr	w8, [sp, #4]
	subs	w8, w8, #1
	str	w8, [sp, #4]
	b	LBB0_12
LBB0_12:
	ldr	w8, [sp, #4]
	str	w8, [sp, #12]
	b	LBB0_13
LBB0_13:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
