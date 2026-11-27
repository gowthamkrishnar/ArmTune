	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix32                         ; -- Begin function fmix32
	.p2align	2
_fmix32:                                ; @fmix32
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	ldr	w9, [sp, #12]
	ldr	w8, [sp, #12]
	eor	w8, w8, w9, lsr #16
	str	w8, [sp, #12]
	ldr	w8, [sp, #12]
	mov	w9, #51819                      ; =0xca6b
	movk	w9, #34283, lsl #16
	mul	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w9, [sp, #12]
	ldr	w8, [sp, #12]
	eor	w8, w8, w9, lsr #13
	str	w8, [sp, #12]
	ldr	w8, [sp, #12]
	mov	w9, #44597                      ; =0xae35
	movk	w9, #49842, lsl #16
	mul	w8, w8, w9
	str	w8, [sp, #12]
	ldr	w9, [sp, #12]
	ldr	w8, [sp, #12]
	eor	w8, w8, w9, lsr #16
	str	w8, [sp, #12]
	ldr	w0, [sp, #12]
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
