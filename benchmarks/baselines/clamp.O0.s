	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_clamp                          ; -- Begin function clamp
	.p2align	2
_clamp:                                 ; @clamp
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	str	w1, [sp, #4]
	str	w2, [sp]
	ldr	w8, [sp, #8]
	ldr	w9, [sp, #4]
	subs	w8, w8, w9
	b.ge	LBB0_2
	b	LBB0_1
LBB0_1:
	ldr	w8, [sp, #4]
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_2:
	ldr	w8, [sp, #8]
	ldr	w9, [sp]
	subs	w8, w8, w9
	b.le	LBB0_4
	b	LBB0_3
LBB0_3:
	ldr	w8, [sp]
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_4:
	ldr	w8, [sp, #8]
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_5:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
