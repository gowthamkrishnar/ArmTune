	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_ctz32                          ; -- Begin function ctz32
	.p2align	2
_ctz32:                                 ; @ctz32
	.cfi_startproc
; %bb.0:
	cbz	w0, LBB0_5
; %bb.1:
	mov	x8, x0
	tbnz	w0, #0, LBB0_6
; %bb.2:
	mov	w0, #0                          ; =0x0
LBB0_3:                                 ; =>This Inner Loop Header: Depth=1
	mov	x9, x8
	lsr	w8, w8, #1
	add	w0, w0, #1
	tbz	w9, #1, LBB0_3
; %bb.4:
	ret
LBB0_5:
	mov	w0, #32                         ; =0x20
	ret
LBB0_6:
	mov	w0, #0                          ; =0x0
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
