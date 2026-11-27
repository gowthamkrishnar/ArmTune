	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_XXH64_avalanche                ; -- Begin function XXH64_avalanche
	.p2align	2
_XXH64_avalanche:                       ; @XXH64_avalanche
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	x0, [sp, #8]
	ldr	x9, [sp, #8]
	ldr	x8, [sp, #8]
	eor	x8, x8, x9, lsr #33
	str	x8, [sp, #8]
	ldr	x8, [sp, #8]
	mov	x9, #60239                      ; =0xeb4f
	movk	x9, #10196, lsl #16
	movk	x9, #44605, lsl #32
	movk	x9, #49842, lsl #48
	mul	x8, x8, x9
	str	x8, [sp, #8]
	ldr	x9, [sp, #8]
	ldr	x8, [sp, #8]
	eor	x8, x8, x9, lsr #29
	str	x8, [sp, #8]
	ldr	x8, [sp, #8]
	mov	x9, #31225                      ; =0x79f9
	movk	x9, #40503, lsl #16
	movk	x9, #26545, lsl #32
	movk	x9, #5718, lsl #48
	mul	x8, x8, x9
	str	x8, [sp, #8]
	ldr	x9, [sp, #8]
	ldr	x8, [sp, #8]
	eor	x8, x8, x9, lsr #32
	str	x8, [sp, #8]
	ldr	x0, [sp, #8]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
