	.build_version macos, 26, 0	sdk_version 27, 0
	.section	__TEXT,__text,regular,pure_instructions
	.globl	_collatz_steps                  ; -- Begin function collatz_steps
	.p2align	2
_collatz_steps:                         ; @collatz_steps
	.cfi_startproc
; %bb.0:
	cmp	w0, #1
	b.ne	LBB0_2
; %bb.1:
	mov	w0, #0                          ; =0x0
	ret
LBB0_2:
	mov	x8, x0
	mov	w0, #0                          ; =0x0
	mov	w8, w8
LBB0_3:                                 ; =>This Inner Loop Header: Depth=1
	add	x9, x8, x8, lsl #1
	lsr	x10, x8, #1
	tst	x8, #0x1
	csinc	x8, x10, x9, eq
	add	w0, w0, #1
	cmp	x8, #1
	b.ne	LBB0_3
; %bb.4:
	ret
	.cfi_endproc
                                        ; -- End function
.subsections_via_symbols
