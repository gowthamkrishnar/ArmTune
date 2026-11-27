	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_avg_floor                      ; -- Begin function avg_floor
	.p2align	2
_avg_floor:                             ; @avg_floor
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #32
	.cfi_def_cfa_offset 32
	str	w0, [sp, #24]
	str	w1, [sp, #20]
	ldrsw	x8, [sp, #24]
	ldrsw	x9, [sp, #20]
	add	x8, x8, x9
	str	x8, [sp, #8]
	ldr	x8, [sp, #8]
	tbz	x8, #63, LBB0_3
	b	LBB0_1
LBB0_1:
	ldr	x8, [sp, #8]
                                        ; kill: def $w8 killed $w8 killed $x8
	tbz	w8, #0, LBB0_3
	b	LBB0_2
LBB0_2:
	ldr	x8, [sp, #8]
	subs	x8, x8, #1
	mov	x9, #2                          ; =0x2
	sdiv	x8, x8, x9
                                        ; kill: def $w8 killed $w8 killed $x8
	str	w8, [sp, #28]
	b	LBB0_4
LBB0_3:
	ldr	x8, [sp, #8]
	mov	x9, #2                          ; =0x2
	sdiv	x8, x8, x9
                                        ; kill: def $w8 killed $w8 killed $x8
	str	w8, [sp, #28]
	b	LBB0_4
LBB0_4:
	ldr	w0, [sp, #28]
	add	sp, sp, #32
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
