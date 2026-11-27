	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH64_avalanche                ; -- Begin function XXH64_avalanche
	.p2align	2
_XXH64_avalanche:                       ; @XXH64_avalanche
	.cfi_startproc
; %bb.0:
	eor	x8, x0, x0, lsr #33
	mov	x9, #60239                      ; =0xeb4f
	movk	x9, #10196, lsl #16
	movk	x9, #44605, lsl #32
	movk	x9, #49842, lsl #48
	mul	x8, x8, x9
	eor	x8, x8, x8, lsr #29
	mov	x9, #31225                      ; =0x79f9
	movk	x9, #40503, lsl #16
	movk	x9, #26545, lsl #32
	movk	x9, #5718, lsl #48
	mul	x8, x8, x9
	eor	x0, x8, x8, lsr #32
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
