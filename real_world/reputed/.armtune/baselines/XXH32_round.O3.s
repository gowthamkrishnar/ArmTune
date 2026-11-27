	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_round                    ; -- Begin function XXH32_round
	.p2align	2
_XXH32_round:                           ; @XXH32_round
	.cfi_startproc
; %bb.0:
	mov	w8, #51831                      ; =0xca77
	movk	w8, #34283, lsl #16
	madd	w8, w1, w8, w0
	ror	w8, w8, #19
	mov	w9, #31153                      ; =0x79b1
	movk	w9, #40503, lsl #16
	mul	w0, w8, w9
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
