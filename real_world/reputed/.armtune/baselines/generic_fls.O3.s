	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_generic_fls                    ; -- Begin function generic_fls
	.p2align	2
_generic_fls:                           ; @generic_fls
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_2
; %bb.1:
	lsl	w8, w0, #16
	cmp	w0, #16, lsl #12                ; =65536
	csel	w8, w8, w0, lo
	mov	w9, #32                         ; =0x20
	mov	w10, #16                        ; =0x10
	csel	w9, w10, w9, lo
	lsl	w10, w8, #8
	sub	w11, w9, #8
	lsr	w12, w8, #24
	cmp	w12, #0
	csel	w8, w10, w8, eq
	csel	w9, w11, w9, eq
	lsl	w10, w8, #4
	sub	w11, w9, #4
	lsr	w12, w8, #28
	cmp	w12, #0
	csel	w8, w10, w8, eq
	csel	w9, w11, w9, eq
	lsl	w10, w8, #2
	sub	w11, w9, #2
	lsr	w12, w8, #30
	cmp	w12, #0
	csel	w8, w10, w8, eq
	csel	w9, w11, w9, eq
	mvn	w8, w8
	add	w0, w9, w8, asr #31
LBB0_2:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
