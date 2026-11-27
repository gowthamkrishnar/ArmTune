	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_reverse_bits                   ; -- Begin function reverse_bits
	.p2align	2
_reverse_bits:                          ; @reverse_bits
	.cfi_startproc
; %bb.0:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
	mov	w9, #32                         ; =0x20
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	lsr	w10, w8, #1
	bfi	w8, w0, #1, #31
	mov	x0, x8
	mov	x8, x10
	subs	w9, w9, #1
	b.ne	LBB0_1
; %bb.2:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
