	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_round                    ; -- Begin function XXH32_round
	.p2align	2
_XXH32_round:                           ; @XXH32_round
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	w1, [sp, #8]
	ldr	w8, [sp, #8]
	mov	w9, #51831                      ; =0xca77
	movk	w9, #34283, lsl #16
	mul	w9, w8, w9
	ldr	w8, [sp, #12]
	add	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w9, [sp, #12]
	ldr	w8, [sp, #12]
	lsr	w8, w8, #19
	orr	w8, w8, w9, lsl #13
	str	w8, [sp, #12]
	ldr	w8, [sp, #12]
	mov	w9, #31153                      ; =0x79b1
	movk	w9, #40503, lsl #16
	mul	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
