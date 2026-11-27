	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_poly_eval                      ; -- Begin function poly_eval
	.p2align	2
_poly_eval:                             ; @poly_eval
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	ldrsw	x8, [sp, #12]
	str	x8, [sp]
	ldr	x9, [sp]
	mov	x8, #3                          ; =0x3
	mul	x8, x8, x9
	ldr	x9, [sp]
	mul	x8, x8, x9
	ldr	x10, [sp]
	mov	x9, #5                          ; =0x5
	mul	x9, x9, x10
	subs	x8, x8, x9
	add	x0, x8, #7
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
