	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_median3                        ; -- Begin function median3
	.p2align	2
_median3:                               ; @median3
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #32
	.cfi_def_cfa_offset 32
	str	w0, [sp, #24]
	str	w1, [sp, #20]
	str	w2, [sp, #16]
	ldr	w8, [sp, #24]
	ldr	w9, [sp, #20]
	subs	w8, w8, w9
	b.le	LBB0_7
	b	LBB0_1
LBB0_1:
	ldr	w8, [sp, #20]
	ldr	w9, [sp, #16]
	subs	w8, w8, w9
	b.le	LBB0_3
	b	LBB0_2
LBB0_2:
	ldr	w8, [sp, #20]
	str	w8, [sp, #28]
	b	LBB0_13
LBB0_3:
	ldr	w8, [sp, #24]
	ldr	w9, [sp, #16]
	subs	w8, w8, w9
	b.le	LBB0_5
	b	LBB0_4
LBB0_4:
	ldr	w8, [sp, #16]
	str	w8, [sp, #12]                   ; 4-byte Folded Spill
	b	LBB0_6
LBB0_5:
	ldr	w8, [sp, #24]
	str	w8, [sp, #12]                   ; 4-byte Folded Spill
	b	LBB0_6
LBB0_6:
	ldr	w8, [sp, #12]                   ; 4-byte Folded Reload
	str	w8, [sp, #28]
	b	LBB0_13
LBB0_7:
	ldr	w8, [sp, #24]
	ldr	w9, [sp, #16]
	subs	w8, w8, w9
	b.le	LBB0_9
	b	LBB0_8
LBB0_8:
	ldr	w8, [sp, #24]
	str	w8, [sp, #28]
	b	LBB0_13
LBB0_9:
	ldr	w8, [sp, #20]
	ldr	w9, [sp, #16]
	subs	w8, w8, w9
	b.le	LBB0_11
	b	LBB0_10
LBB0_10:
	ldr	w8, [sp, #16]
	str	w8, [sp, #8]                    ; 4-byte Folded Spill
	b	LBB0_12
LBB0_11:
	ldr	w8, [sp, #20]
	str	w8, [sp, #8]                    ; 4-byte Folded Spill
	b	LBB0_12
LBB0_12:
	ldr	w8, [sp, #8]                    ; 4-byte Folded Reload
	str	w8, [sp, #28]
	b	LBB0_13
LBB0_13:
	ldr	w0, [sp, #28]
	add	sp, sp, #32
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
