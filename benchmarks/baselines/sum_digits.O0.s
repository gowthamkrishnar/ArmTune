	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_digits                     ; -- Begin function sum_digits
	.p2align	2
_sum_digits:                            ; @sum_digits
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	wzr, [sp, #8]
	b	LBB0_1
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	ldr	w8, [sp, #12]
	cbz	w8, LBB0_3
	b	LBB0_2
LBB0_2:                                 ;   in Loop: Header=BB0_1 Depth=1
	ldr	w8, [sp, #12]
	mov	w9, #10                         ; =0xa
	udiv	w10, w8, w9
	mul	w10, w10, w9
	subs	w10, w8, w10
	ldr	w8, [sp, #8]
	add	w8, w8, w10
	str	w8, [sp, #8]
	ldr	w8, [sp, #12]
	udiv	w8, w8, w9
	str	w8, [sp, #12]
	b	LBB0_1
LBB0_3:
	ldr	w0, [sp, #8]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
