	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_bswap32                        ; -- Begin function bswap32
	.p2align	2
_bswap32:                               ; @bswap32
	.cfi_startproc
; %bb.0:
	sub	sp, sp, #16
	.cfi_def_cfa_offset 16
	str	w0, [sp, #12]
	ldrb	w9, [sp, #12]
	ldr	w8, [sp, #12]
	and	w8, w8, #0xff00
	lsl	w8, w8, #8
	orr	w8, w8, w9, lsl #24
	ldr	w9, [sp, #12]
	and	w9, w9, #0xff0000
	orr	w8, w8, w9, lsr #8
	ldr	w9, [sp, #12]
	and	w9, w9, #0xff000000
	orr	w0, w8, w9, lsr #24
	add	sp, sp, #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
