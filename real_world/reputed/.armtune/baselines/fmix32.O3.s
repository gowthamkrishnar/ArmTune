	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_fmix32                         ; -- Begin function fmix32
	.p2align	2
_fmix32:                                ; @fmix32
	.cfi_startproc
; %bb.0:
	eor	w8, w0, w0, lsr #16
	mov	w9, #51819                      ; =0xca6b
	movk	w9, #34283, lsl #16
	mul	w8, w8, w9
	eor	w8, w8, w8, lsr #13
	mov	w9, #44597                      ; =0xae35
	movk	w9, #49842, lsl #16
	mul	w8, w8, w9
	eor	w0, w8, w8, lsr #16
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
