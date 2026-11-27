	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sign                           ; -- Begin function sign
	.p2align	2
_sign:                                  ; @sign
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	ldr	w8, [sp, #8]
	subs	w8, w8, #0
	b.le	LBB0_2
	b	LBB0_1
LBB0_1:
	mov	w8, #1                          ; =0x1
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_2:
	ldr	w8, [sp, #8]
	tbz	w8, #31, LBB0_4
	b	LBB0_3
LBB0_3:
	mov	w8, #-1                         ; =0xffffffff
	str	w8, [sp, #12]
	b	LBB0_5
LBB0_4:
	str	wzr, [sp, #12]
	b	LBB0_5
LBB0_5:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
