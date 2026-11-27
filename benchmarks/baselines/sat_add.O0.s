	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sat_add                        ; -- Begin function sat_add
	.p2align	2
_sat_add:                               ; @sat_add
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
	mov	x9, #2147483647                 ; =0x7fffffff
	subs	x8, x8, x9
	b.le	LBB0_2
	b	LBB0_1
LBB0_1:
	mov	w8, #2147483647                 ; =0x7fffffff
	str	w8, [sp, #28]
	b	LBB0_5
LBB0_2:
	ldr	x8, [sp, #8]
	mov	x9, #-2147483648                ; =0xffffffff80000000
	subs	x8, x8, x9
	b.ge	LBB0_4
	b	LBB0_3
LBB0_3:
	mov	w8, #-2147483648                ; =0x80000000
	str	w8, [sp, #28]
	b	LBB0_5
LBB0_4:
	ldr	x8, [sp, #8]
                                        ; kill: def $w8 killed $w8 killed $x8
	str	w8, [sp, #28]
	b	LBB0_5
LBB0_5:
	ldr	w0, [sp, #28]
	add	sp, sp, #32
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
