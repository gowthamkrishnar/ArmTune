	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_mul_hi_u32                     ; -- Begin function mul_hi_u32
	.p2align	2
_mul_hi_u32:                            ; @mul_hi_u32
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	str	w1, [sp, #8]
	ldr	w8, [sp, #12]
                                        ; kill: def $x8 killed $w8
	ldr	w9, [sp, #8]
                                        ; kill: def $x9 killed $w9
                                        ; kill: def $w9 killed $w9 killed $x9
                                        ; kill: def $w8 killed $w8 killed $x8
	umull	x8, w8, w9
	lsr	x8, x8, #32
	mov	x0, x8
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
