	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_count_digits                   ; -- Begin function count_digits
	.p2align	2
_count_digits:                          ; @count_digits
	.cfi_startproc
; %bb.0:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
	mov	w9, #52429                      ; =0xcccd
	movk	w9, #52428, lsl #16
LBB0_1:                                 ; =>This Inner Loop Header: Depth=1
	add	w0, w0, #1
	umull	x10, w8, w9
	cmp	w8, #9
	lsr	x8, x10, #35
                                        ; kill: def $w8 killed $w8 killed $x8
	b.hi	LBB0_1
; %bb.2:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
