	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_isqrt                          ; -- Begin function isqrt
	.p2align	2
_isqrt:                                 ; @isqrt
	.cfi_startproc
; %bb.0:
	mov	w8, #1073741824                 ; =0x40000000
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	mov	x9, x8
	lsr	w8, w8, #2
	cmp	w9, w0
	b.hi	LBB0_1
; %bb.2:
	mov	w8, #0                          ; =0x0
	cbz	w9, LBB0_4
LBB0_3:                                 ; =>This Inner Loop Header: Depth=1
	add	w10, w9, w8
	cmp	w0, w10
	csel	w10, wzr, w10, lo
	csel	w11, wzr, w9, lo
	sub	w0, w0, w10
	add	w8, w11, w8, lsr #1
	cmp	w9, #3
	lsr	w9, w9, #2
	b.hi	LBB0_3
LBB0_4:
	mov	x0, x8
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
