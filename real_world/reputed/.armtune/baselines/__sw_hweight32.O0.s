	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	___sw_hweight32                 ; -- Begin function __sw_hweight32
	.p2align	2
___sw_hweight32:                        ; @__sw_hweight32
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	ldr	w8, [sp, #12]
	lsr	w8, w8, #1
	and	w9, w8, #0x55555555
	ldr	w8, [sp, #12]
	subs	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w8, [sp, #12]
	and	w8, w8, #0x33333333
	ldr	w9, [sp, #12]
	lsr	w9, w9, #2
	and	w9, w9, #0x33333333
	add	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w8, [sp, #12]
	ldr	w9, [sp, #12]
	add	w8, w8, w9, lsr #4
	and	w8, w8, #0xf0f0f0f
	str	w8, [sp, #12]
	ldr	w8, [sp, #12]
	mov	w9, #16843009                   ; =0x1010101
	mul	w8, w8, w9
	lsr	w0, w8, #24
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
