	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_pow_u32                        ; -- Begin function pow_u32
	.p2align	2
_pow_u32:                               ; @pow_u32
	.cfi_startproc
; %bb.0:
	cbz	w1, LBB0_4
; %bb.1:
	mov	x8, x0
	mov	w0, #1                          ; =0x1
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	tst	w1, #0x1
	csinc	w9, w8, wzr, ne
	mul	w0, w9, w0
	mul	w8, w8, w8
	cmp	w1, #1
	lsr	w1, w1, #1
	b.hi	LBB0_2
; %bb.3:
	ret
LBB0_4:
	mov	w0, #1                          ; =0x1
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
