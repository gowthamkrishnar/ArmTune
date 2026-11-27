	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_reverse_digits                 ; -- Begin function reverse_digits
	.p2align	2
_reverse_digits:                        ; @reverse_digits
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	xzr, [sp]
	b	LBB0_1
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	ldr	w8, [sp, #12]
	cbz	w8, LBB0_3
	b	LBB0_2
LBB0_2:                                 ;   in Loop: Header=BB0_1 Depth=1
	ldr	x8, [sp]
	mov	x9, #10                         ; =0xa
	mul	x8, x8, x9
	ldr	w10, [sp, #12]
	mov	w9, #10                         ; =0xa
	udiv	w11, w10, w9
	mul	w11, w11, w9
	subs	w10, w10, w11
	mov	w10, w10
                                        ; kill: def $x10 killed $w10
	add	x8, x8, x10
	str	x8, [sp]
	ldr	w8, [sp, #12]
	udiv	w8, w8, w9
	str	w8, [sp, #12]
	b	LBB0_1
LBB0_3:
	ldr	x0, [sp]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
