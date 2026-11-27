	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH32_avalanche                ; -- Begin function XXH32_avalanche
	.p2align	2
_XXH32_avalanche:                       ; @XXH32_avalanche
	.cfi_startproc
; %bb.0:
	eor	w8, w0, w0, lsr #15
	mov	w9, #51831                      ; =0xca77
	movk	w9, #34283, lsl #16
	mul	w8, w8, w9
	eor	w8, w8, w8, lsr #13
	mov	w9, #44605                      ; =0xae3d
	movk	w9, #49842, lsl #16
	mul	w8, w8, w9
	eor	w0, w8, w8, lsr #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
