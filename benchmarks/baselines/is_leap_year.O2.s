	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_is_leap_year                   ; -- Begin function is_leap_year
	.p2align	2
_is_leap_year:                          ; @is_leap_year
	.cfi_startproc
; %bb.0:
	tst	w0, #0x3
	b.eq	LBB0_2
; %bb.1:
	mov	w0, #0                          ; =0x0
	ret
LBB0_2:
	mov	w8, #23593                      ; =0x5c29
	movk	w8, #49807, lsl #16
	mov	w9, #47184                      ; =0xb850
	movk	w9, #1310, lsl #16
	madd	w8, w0, w8, w9
	ror	w9, w8, #2
	mov	w10, #23592                     ; =0x5c28
	movk	w10, #655, lsl #16
	cmp	w9, w10
	b.ls	LBB0_4
; %bb.3:
	mov	w0, #1                          ; =0x1
	ret
LBB0_4:
	ror	w8, w8, #4
	mov	w9, #55051                      ; =0xd70b
	movk	w9, #163, lsl #16
	cmp	w8, w9
	cset	w0, lo
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
