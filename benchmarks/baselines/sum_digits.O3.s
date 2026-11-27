	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_sum_digits                     ; -- Begin function sum_digits
	.p2align	2
_sum_digits:                            ; @sum_digits
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_3
; %bb.1:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
	mov	w9, #52429                      ; =0xcccd
	movk	w9, #52428, lsl #16
	mov	w10, #10                        ; =0xa
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	umull	x11, w8, w9
	lsr	x11, x11, #35
	msub	w12, w11, w10, w8
	add	w0, w0, w12
	cmp	w8, #9
	mov	x8, x11
	b.hi	LBB0_2
LBB0_3:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
