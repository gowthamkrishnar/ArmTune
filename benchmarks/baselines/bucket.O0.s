	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bucket                         ; -- Begin function bucket
	.p2align	2
_bucket:                                ; @bucket
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #8]
	ldr	w8, [sp, #8]
	tbz	w8, #31, LBB0_2
	b	LBB0_1
LBB0_1:
	str	wzr, [sp, #12]
	b	LBB0_9
LBB0_2:
	ldr	w8, [sp, #8]
	subs	w8, w8, #10
	b.ge	LBB0_4
	b	LBB0_3
LBB0_3:
	mov	w8, #1                          ; =0x1
	str	w8, [sp, #12]
	b	LBB0_9
LBB0_4:
	ldr	w8, [sp, #8]
	subs	w8, w8, #100
	b.ge	LBB0_6
	b	LBB0_5
LBB0_5:
	mov	w8, #2                          ; =0x2
	str	w8, [sp, #12]
	b	LBB0_9
LBB0_6:
	ldr	w8, [sp, #8]
	subs	w8, w8, #1000
	b.ge	LBB0_8
	b	LBB0_7
LBB0_7:
	mov	w8, #3                          ; =0x3
	str	w8, [sp, #12]
	b	LBB0_9
LBB0_8:
	mov	w8, #4                          ; =0x4
	str	w8, [sp, #12]
	b	LBB0_9
LBB0_9:
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
