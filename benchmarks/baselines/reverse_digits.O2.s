	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_reverse_digits                 ; -- Begin function reverse_digits
	.p2align	2
_reverse_digits:                        ; @reverse_digits
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_4
; %bb.1:
	mov	x8, x0
	mov	x0, #0                          ; =0x0
	mov	w9, #10                         ; =0xa
	mov	w10, #52429                     ; =0xcccd
	movk	w10, #52428, lsl #16
LBB0_2:                                 ; =>This Inner Loop Header: Depth=1
	umull	x11, w8, w10
	lsr	x11, x11, #35
	msub	w12, w11, w9, w8
	madd	x0, x0, x9, x12
	cmp	w8, #9
	mov	x8, x11
	b.hi	LBB0_2
; %bb.3:
	ret
LBB0_4:
	mov	x0, #0                          ; =0x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
