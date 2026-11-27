	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_musl_toupper                   ; -- Begin function musl_toupper
	.p2align	2
_musl_toupper:                          ; @musl_toupper
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	ldr	w8, [sp, #8]
	subs	w8, w8, #97
	subs	w8, w8, #26
	b.hs	LBB0_2
	b	LBB0_1
LBB0_1:
	ldr	w8, [sp, #8]
	mov	w9, #95                         ; =0x5f
	and	w8, w8, w9
	str	w8, [sp, #12]
	b	LBB0_3
LBB0_2:
	ldr	w8, [sp, #8]
	str	w8, [sp, #12]
	b	LBB0_3
LBB0_3:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
