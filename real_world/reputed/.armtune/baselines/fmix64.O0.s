	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix64                         ; -- Begin function fmix64
	.p2align	2
_fmix64:                                ; @fmix64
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
	mov	x9, #36045                      ; =0x8ccd
	movk	x9, #60757, lsl #16
	movk	x9, #45015, lsl #32
	movk	x9, #65361, lsl #48
	mul	x8, x8, x9
	str	x8, [sp, #8]
	ldr	x9, [sp, #8]
	ldr	x8, [sp, #8]
	eor	x8, x8, x9, lsr #33
	str	x8, [sp, #8]
	ldr	x8, [sp, #8]
	mov	x9, #60499                      ; =0xec53
	movk	x9, #6789, lsl #16
	movk	x9, #47614, lsl #32
	movk	x9, #50382, lsl #48
	mul	x8, x8, x9
	str	x8, [sp, #8]
	ldr	x9, [sp, #8]
	ldr	x8, [sp, #8]
	eor	x8, x8, x9, lsr #33
	str	x8, [sp, #8]
	ldr	x0, [sp, #8]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
