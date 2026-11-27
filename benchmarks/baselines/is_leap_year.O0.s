	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_leap_year                   ; -- Begin function is_leap_year
	.p2align	2
_is_leap_year:                          ; @is_leap_year
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	ldr	w8, [sp, #8]
	mov	w10, #4                         ; =0x4
	sdiv	w9, w8, w10
	mul	w9, w9, w10
	subs	w8, w8, w9
	cbz	w8, LBB0_2
	b	LBB0_1
LBB0_1:
	str	wzr, [sp, #12]
	b	LBB0_5
LBB0_2:
	ldr	w8, [sp, #8]
	mov	w10, #100                       ; =0x64
	sdiv	w9, w8, w10
	mul	w9, w9, w10
	subs	w8, w8, w9
	cbz	w8, LBB0_4
	b	LBB0_3
LBB0_3:
	mov	w8, #1                          ; =0x1
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_4:
	ldr	w8, [sp, #8]
	mov	w10, #400                       ; =0x190
	sdiv	w9, w8, w10
	mul	w9, w9, w10
	subs	w8, w8, w9
	subs	w8, w8, #0
	cset	w8, eq
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_5:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
