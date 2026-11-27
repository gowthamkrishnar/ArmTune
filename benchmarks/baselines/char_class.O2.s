	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_char_class                     ; -- Begin function char_class
	.p2align	2
_char_class:                            ; @char_class
	.cfi_startproc
; %bb.0:
	sub	w8, w0, #48
	cmp	w8, #10
	b.hs	LBB0_2
; %bb.1:
	mov	w0, #1                          ; =0x1
	ret
LBB0_2:
	sub	w8, w0, #65
	cmp	w8, #26
	b.hs	LBB0_4
; %bb.3:
	mov	w0, #2                          ; =0x2
	ret
LBB0_4:
	sub	w8, w0, #97
	cmp	w8, #26
	b.hs	LBB0_6
; %bb.5:
	mov	w0, #3                          ; =0x3
	ret
LBB0_6:
	cmp	w0, #32
	b.hi	LBB0_9
; %bb.7:
	mov	w8, w0
	mov	w9, #1                          ; =0x1
	lsl	x8, x9, x8
	mov	x9, #9728                       ; =0x2600
	movk	x9, #1, lsl #32
	tst	x8, x9
	b.eq	LBB0_9
; %bb.8:
	mov	w0, #4                          ; =0x4
	ret
LBB0_9:
	mov	w0, #0                          ; =0x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
